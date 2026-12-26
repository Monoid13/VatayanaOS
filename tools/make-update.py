#!/usr/bin/python3
"""Lists Vatayana's own files in a finished system, and packs them up as an update.

  tools/make-update.py list <system folder>            write the list the updater compares with
  tools/make-update.py pack <system folder> <folder>   make vatayana-update-<Ubuntu version>.json and the update itself
  tools/make-update.py check-public                    is the public half of the signing key there?
  tools/make-update.py check-key                       ... and does the private half belong to it?
  tools/make-update.py sign <folder>                   sign the .json, which has the version and the checksum of the update
  tools/make-update.py verify <folder>                 check the signed files before making a release

build.sh runs the first three. check-key and sign take the private half from UPDATE_SIGNING_KEY, and are run by the release
button on GitHub. Attach the three files to a GitHub release, and computers with an older Vatayana fetch them within a day.
"""
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
MANIFEST = "usr/share/vatayana/manifest"
# Made while building, so not in overlay/
MADE = ["usr/local/share/applications/*.desktop", "etc/xdg/kcm-about-distrorc", "etc/default/earlyoom",
        "usr/share/locale/*/LC_MESSAGES/vatayana.mo", "usr/share/sddm/themes/vatayana/Words.js"]
# Belongs to the installer or to one computer
SKIP = ("etc/calamares/", "etc/skel/")
KEYS = HERE / "overlay/usr/share/vatayana/update-key.pub"
HELP = "README.md says how, under The signing key."


def check_public():
    """The file must have a line for each key: the word vatayana, then what ssh-keygen wrote in the .pub file."""
    if not KEYS.is_file():
        sys.exit(f"There's no key for signing updates yet: {KEYS.relative_to(HERE)} is missing. {HELP}")
    text = KEYS.read_text(errors="replace")
    if "PRIVATE KEY" in text:
        sys.exit(f"{KEYS.relative_to(HERE)} holds the PRIVATE half of the key. Never use that key again: make a new one. {HELP}")
    lines = [x for x in text.splitlines() if x.strip() and not x.startswith("#")]
    for line in lines:
        found = re.fullmatch(r"vatayana ssh-ed25519 ([A-Za-z0-9+/]+=*)( .*)?", line.strip())
        blob = base64.b64decode(found[1] + "==") if found else b""
        if len(blob) != 51 or not blob.startswith(b"\0\0\0\x0bssh-ed25519"):
            sys.exit(f"This line in {KEYS.relative_to(HERE)} isn't right: {line[:60]}\n"
                     f"It must look like: vatayana ssh-ed25519 AAAA... {HELP}")
    if not lines:
        sys.exit(f"{KEYS.relative_to(HERE)} is empty. {HELP}")


def valid_signature(data, signature):
    return subprocess.run(["ssh-keygen", "-Y", "verify", "-f", KEYS, "-I", "vatayana", "-n", "vatayana-update",
                           "-s", signature], input=data, capture_output=True).returncode == 0


def sign(data):
    """The signature for some bytes, checked the way every computer will check it."""
    check_public()
    key = os.environ.pop("UPDATE_SIGNING_KEY", "").replace("\r", "").strip()
    if not key:
        sys.exit(f"The secret UPDATE_SIGNING_KEY is missing or empty on GitHub. {HELP}")

    def keygen(*args, **more):
        return subprocess.run(["ssh-keygen", *map(str, args)], capture_output=True, **({"stdin": subprocess.DEVNULL} | more))
    with tempfile.TemporaryDirectory() as folder:       # only for us, and gone afterwards
        private, signature = Path(folder, "key"), Path(folder, "signature")
        with os.fdopen(os.open(private, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
            f.write(key + "\n")
        if keygen("-y", "-P", "", "-f", private).returncode:
            sys.exit(f"The secret UPDATE_SIGNING_KEY isn't a whole private key, or it has a passphrase. {HELP}")
        made = keygen("-Y", "sign", "-f", private, "-n", "vatayana-update", stdin=None, input=data)
        signature.write_bytes(made.stdout)
        if made.returncode or not valid_signature(data, signature):
            sys.exit(f"The secret UPDATE_SIGNING_KEY doesn't belong to any key in {KEYS.relative_to(HERE)}. {HELP}")
        return made.stdout


def checked_update(folder, verify):
    descriptions = list(folder.glob("vatayana-update-*.json"))
    if len(descriptions) != 1:
        sys.exit("There must be exactly one update description in the folder.")
    about, = descriptions
    signature = about.with_name(about.name + ".sig")
    data = about.read_bytes()
    if verify:
        check_public()
        if not signature.is_file() or not valid_signature(data, signature):
            sys.exit("The update is missing a valid signature. Check it and run tools/make-update.py sign again.")
    news = json.loads(data)
    version = (HERE / "overlay/usr/share/vatayana/version").read_text().strip()
    ubuntu = news["ubuntu"]
    if not re.fullmatch(r"[0-9]+(\.[0-9]+){0,3}", version) or not re.fullmatch(r"[0-9]+\.[0-9]+", ubuntu):
        sys.exit("Invalid version in the update.")
    name = f"vatayana-update-{version}-for-{ubuntu}.tar.xz"
    if news["version"] != version or news["file"] != name or about.name != f"vatayana-update-{ubuntu}.json":
        sys.exit("The update doesn't match this release.")
    package = folder / name
    if not package.is_file() or hashlib.sha256(package.read_bytes()).hexdigest() != news["sha256"]:
        sys.exit("The update is missing or has changed since it was made.")
    if verify and set(folder.glob("vatayana-update*")) != {about, signature, package}:
        sys.exit("There are extra update files in the release folder.")
    return data, signature, version


def files(system):
    names = {str(f.relative_to(HERE / "overlay")) for f in (HERE / "overlay").rglob("*") if f.is_file()}
    for pattern in MADE:
        names |= {str(f.relative_to(system)) for f in system.glob(pattern) if not f.is_symlink()}     # the links are office-apps' choice
    return sorted(n for n in names if n != MANIFEST and not n.startswith(SKIP))


def main():
    if sys.argv[1] == "check-public":
        return check_public()
    if sys.argv[1] == "check-key":
        sign(b"only a test")
        return print("The two halves of the key belong together.")
    if sys.argv[1] in ("sign", "verify"):
        data, signature, version = checked_update(Path(sys.argv[2]), sys.argv[1] == "verify")
        if sys.argv[1] == "verify":
            return print(f"Verified the update to version {version}.")
        signature.write_bytes(sign(data))
        return print(f"Signed the update to version {version}.")
    system = Path(sys.argv[2])
    if sys.argv[1] == "list":
        (system / MANIFEST).write_text("".join(
            f"{hashlib.sha256((system / n).read_bytes()).hexdigest()}  {n}\n" for n in files(system)))
        (system / MANIFEST).chmod(0o644)
        return
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    version = (system / "usr/share/vatayana/version").read_text().strip()
    ubuntu = re.search(r'^VERSION_ID="?([0-9.]+)', (system / "usr/lib/os-release").read_text(), re.M)[1]
    package = out / f"vatayana-update-{version}-for-{ubuntu}.tar.xz"

    def plain(entry):
        entry.uid = entry.gid = entry.mtime = 0
        entry.uname = entry.gname = "root"
        return entry
    with tarfile.open(package, "w:xz") as tar:
        for name in [*files(system), MANIFEST]:
            tar.add(system / name, name, recursive=False, filter=plain)
    (out / f"vatayana-update-{ubuntu}.json").write_text(json.dumps(
        {"version": version, "ubuntu": ubuntu, "file": package.name, "sha256": hashlib.sha256(package.read_bytes()).hexdigest()}, indent=1) + "\n")


main()
