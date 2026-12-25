#!/usr/bin/python3 -I
"""Works out the rules that keep apps apart (AppArmor) while the ISO is made, so that the first start doesn't have to.

  ready-rules.py                  inside the unpacked system, as the administrator. customise.sh runs it
  ready-rules.py check <folder>   is everything ready in that unpacked system? tools/check-system.sh asks

The rules are worked out for one kernel: the finished ones are kept in a folder named after what that kernel can do.
Kubuntu's ISO brings a folder for its own kernel, which is no use to the newer one that Vatayana installs. A running
kernel shows what it can do in /sys/kernel/security/apparmor/features. Ours isn't running yet, but the same list is
inside its file, and this reads it there.

Nothing gets less safe. The same program makes the rules with the same settings, and it makes them again at the start if
the kernel turns out to be another one, or if a file with rules is newer than the finished ones.
"""
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

CACHE = "/var/cache/apparmor"
SNAPS, SYSTEM = "/var/lib/snapd/apparmor/profiles", "/etc/apparmor.d"
# As in the kernel's security/apparmor/include/apparmorfs.h
YES_NO, ONE_ZERO, TEXT, NUMBER, SPECIAL, FOLDER = range(6)
ENTRY = struct.Struct("<QQHxxIQQ")          # name, dentry, mode, type, value, file_ops


class Kernel:
    """The unpacked kernel, read by the addresses it uses itself."""

    def __init__(self, file):
        packed = Path(file).read_bytes()
        if packed[0x202:0x206] != b"HdrS":
            sys.exit(f"{file} isn't a kernel.")
        begin = (packed[0x1F1] or 4) * 512 + 512 + struct.unpack_from("<I", packed, 0x248)[0]
        size = struct.unpack_from("<I", packed, 0x24C)[0]
        # The last four bytes only say how long it is unpacked.
        self.data = subprocess.run(["zstd", "-dcq"], input=packed[begin:begin + size - 4], capture_output=True, check=True).stdout
        if self.data[:5] != b"\x7fELF\2":
            sys.exit(f"The kernel in {file} is packed in a way this doesn't know.")
        first, = struct.unpack_from("<Q", self.data, 0x20)
        each, count = struct.unpack_from("<HH", self.data, 0x36)
        parts = [struct.unpack_from("<IIQQQQ", self.data, first + each * n) for n in range(count)]
        self.parts = [(address, start, length) for kind, _, start, address, _, length in parts if kind == 1 and length]

    def place(self, address):
        for begin, start, length in self.parts:
            if begin <= address < begin + length:
                return start + address - begin
        raise ValueError(hex(address))

    def text(self, address):
        start = self.place(address)
        return self.data[start:self.data.index(b"\0", start)].decode("ascii")

    def table(self, address):
        """One folder of the list: (name, type, value) for each entry"""
        start, found = self.place(address), []
        while len(found) < 200:
            name, dentry, _, kind, value, _ = ENTRY.unpack_from(self.data, start + ENTRY.size * len(found))
            if not name:
                return found
            word = self.text(name)
            if dentry or kind > FOLDER or not re.fullmatch(r"[\w.-]+", word):
                break
            found.append((word, kind, value))
        raise ValueError(hex(address))

    def write(self, address, folder):
        folder.mkdir()
        for name, kind, value in self.table(address):
            if kind == FOLDER:
                self.write(value, folder / name)
            elif kind != SPECIAL:
                (folder / name).write_text({YES_NO: lambda: "yes" if value & 0xFF else "no", ONE_ZERO: lambda: "1" if value & 0xFF else "0",
                                            TEXT: lambda: self.text(value), NUMBER: lambda: f"{value:#08x}"}[kind]() + "\n")


def rules(folder):
    """The files the parser takes from a folder"""
    return sorted(x for x in Path(folder).iterdir() if x.is_file() and
                  not re.search(r"^\.|(~|\.dpkg-\w+|\.rpm\w+|\.orig|\.rej)$|^README$", x.name))


def features(system, folder):
    """The same files as in /sys/kernel/security/apparmor/features, once that system's kernel runs"""
    file, = Path(system, "boot").glob("vmlinuz-*")
    names = file.with_name(file.name.replace("vmlinuz", "System.map")).read_text()
    address = re.search(r"^([0-9a-f]{16}) \w aa_sfs_entry_features$", names, re.M)
    if not address:
        sys.exit("The kernel no longer has its list where it was. See security/apparmor/apparmorfs.c.")
    try:
        Kernel(file).write(int(address[1], 16), folder)
    except (ValueError, struct.error) as why:
        sys.exit(f"The list of what the kernel can do looks different now ({why}). See security/apparmor/apparmorfs.c.")


def written(folder, name=None):
    """What the kernel can do, as the parser writes it in .features"""
    inside = "".join(written(x, x.name) for x in sorted(folder.iterdir())) if folder.is_dir() else folder.read_text()
    return f"{name} {{{inside}}}\n" if name else inside


def make():
    for old in Path(CACHE).iterdir():           # Kubuntu's, for a kernel that isn't here
        shutil.rmtree(old) if old.is_dir() else old.unlink()
    with tempfile.TemporaryDirectory() as folder:
        can = Path(folder, "features")
        features("/", can)
        # Exactly what snapd and /usr/lib/apparmor/rc.apparmor.functions use, but nothing is given to a kernel.
        parser = ["apparmor_parser", "--kernel-features", str(can), "--skip-kernel-load", "--replace", "--write-cache", f"--cache-loc={CACHE}"]
        newest = next(x for x in ("5.0", "3.0") if Path(SYSTEM, "abi", x).exists())
        for more in ([SYSTEM], ["--policy-features", f"{SYSTEM}/abi/{newest}", *map(str, rules(SNAPS))]):
            subprocess.run([*parser, "--quiet", *more], check=True)
        place = Path(subprocess.run([*parser, "--print-cache-dir"], capture_output=True, text=True, check=True).stdout.strip())
    print(f"{len(list(place.iterdir())) - 1} sets of rules are ready in {place}")


def check(system):
    """Says what's wrong, or nothing"""
    with tempfile.TemporaryDirectory() as folder:
        features(system, Path(folder, "features"))
        wanted = written(Path(folder, "features"))
    here = [x for x in Path(system + CACHE).iterdir()]
    if len(here) != 1 or (here[0] / ".features").read_text() != wanted:
        return "the finished rules are for another kernel"
    begun = (here[0] / ".features").stat().st_mtime
    for x in (y for z in (SYSTEM, str(Path(SNAPS).parent)) for y in Path(system + z).rglob("*")):
        if x.is_file() and x.stat().st_mtime > begun:
            return f"{x} was changed after the rules were made"
    for x in (*rules(system + SNAPS), *(y for y in rules(system + SYSTEM) if not Path(system + SYSTEM, "disable", y.name).is_symlink())):
        made = here[0] / x.name
        if not made.is_file() or not made.stat().st_size or made.stat().st_mtime < x.stat().st_mtime:
            return f"{x.name} isn't ready"
    for x in (here[0], *here[0].iterdir()):
        if x.is_symlink() or x.stat().st_uid or x.stat().st_mode & 0o022:
            return f"{x} could be changed by someone else"
    return ""


if __name__ == "__main__":
    if len(sys.argv) == 1:
        make()
    elif len(sys.argv) == 3 and sys.argv[1] == "check":
        sys.exit(check(sys.argv[2].rstrip("/")) or 0)
    else:
        sys.exit(__doc__)
