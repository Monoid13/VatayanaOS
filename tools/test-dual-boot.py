"""Run with python3 tools/test-dual-boot.py. Windows on the same computer: pretend disks in files, and stand-ins for
every program that would touch the computer's start-up list."""
import contextlib
import importlib.machinery
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
HELPERS = ROOT / "overlay/usr/libexec/vatayana"
WINDOWS, SECOND, OWN = "11111111-aaaa-4bbb-8ccc-000000000001", "22222222-aaaa-4bbb-8ccc-000000000002", "33333333-aaaa-4bbb-8ccc-000000000003"
ENTRIES = f"""BootCurrent: 0003
Timeout: 0 seconds
BootOrder: 0001,0003,0002
Boot0001* Windows Boot Manager\tHD(1,GPT,{WINDOWS.upper()},0x800,0x32000)/File(\\EFI\\MICROSOFT\\BOOT\\BOOTMGFW.EFI)57494e
Boot0002* Windows Boot Manager\tHD(1,GPT,{SECOND},0x800,0x32000)/\\EFI\\Microsoft\\Boot\\bootmgfw.efi
Boot0003* ubuntu\tHD(1,GPT,{OWN},0x800,0x32000)/\\EFI\\ubuntu\\shimx64.efi
Boot0004* EFI USB Device\tPciRoot(0x0)/Pci(0x14,0x0)/USB(3,0)
"""
# Keeps what it was asked to do, and remembers BootNext like real firmware.
EFIBOOTMGR = '''[ -e "$T/no-efi" ] && { echo "EFI variables are not supported on this system." >&2; exit 2; }
if [ $# = 0 ]; then cat "$T/entries"; exit; fi
echo "$@" >> "$T/changes"
if [ "$2" = --bootnext ] && [ ! -e "$T/forgets" ]; then echo "BootNext: $3" >> "$T/entries"; fi'''


class Computer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.top = Path(temp.name).resolve()
        (self.top / "bin").mkdir()

    def program(self, name, text):
        file = self.top / "bin" / name
        file.write_text("#!/bin/sh\n" + text + "\n")
        file.chmod(0o755)

    def write(self, name, text=""):
        file = self.top / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
        return file

    def read(self, name):
        file = self.top / name
        return file.read_text() if file.exists() else ""

    def helper(self, name, *args, moved=()):
        """Runs one of our helpers, with the places in it moved into the pretend computer."""
        text = (HELPERS / name).read_text().replace("PATH=/usr/sbin", f"PATH={self.top}/bin:/usr/sbin")
        for place in moved:
            text = re.sub(rf"(?<![\w}}]){re.escape(place)}", f"{self.top}{place}", text)
        file = self.write(f"run/{name}", text)
        file.chmod(0o755)
        return subprocess.run([file, *map(str, args)], capture_output=True, text=True,
                              env={**os.environ, "T": str(self.top), "PATH": f"{self.top}/bin:/usr/sbin:/usr/bin:/sbin:/bin"})


@unittest.skipUnless(all(map(shutil.which, ("mkntfs", "ntfscp", "ntfsinfo", "ntfsresize", "blkid"))), "needs ntfs-3g")
class Drives(Computer):
    def drive(self, sleeping=None):
        disk = self.top / "windows.img"
        with disk.open("wb") as file:
            file.truncate(64 * 1024 ** 2)
        subprocess.run(["mkntfs", "-q", "-F", disk], check=True, capture_output=True)
        if sleeping is not None:
            self.write("hiberfil.sys", sleeping + "\0" * 8192)
            subprocess.run(["ntfscp", disk, self.top / "hiberfil.sys", "hiberfil.sys"], check=True, capture_output=True)
        return disk

    def state(self, disk):
        before = disk.read_bytes()
        found = self.helper("windows-drive", disk).stdout.strip()
        self.assertTrue(disk.read_bytes() == before, "looking must not change anything")
        return found

    def resize(self, disk, *args):
        (self.top / "real").unlink(missing_ok=True)
        self.program("real", f'touch "$T/real"; exec {shutil.which("ntfsresize")} "$@"')
        text = (HELPERS / "ntfsresize").read_text()
        self.helper("windows-drive", disk)
        text = text.replace("/usr/libexec/vatayana/windows-drive", f"{self.top}/run/windows-drive")
        file = self.write("run/ntfsresize", text.replace("/usr/sbin/ntfsresize.real", f"{self.top}/bin/real"))
        file.chmod(0o755)
        # The words kpmcore uses (src/fs/ntfs.cpp).
        return subprocess.run([file, "--no-progress-bar", "--force", disk, *args], capture_output=True, text=True, env={**os.environ, "T": str(self.top)})

    def test_no_shrinking_when_in_doubt(self):
        unreadable = self.write("unreadable.img", "\0" * 1024 ** 2)
        for size in (["--size", "500000"], ["--size=500000"], ["-s500000"], ["--siz", "500000"], ["-bs", "500000"], []):
            refused = self.resize(unreadable, *size)
            self.assertEqual(refused.returncode, 1)
            self.assertIn("couldn't tell", refused.stdout)
            self.assertFalse((self.top / "real").exists(), "the real one must not run")
        self.resize(unreadable, "--info")
        self.assertTrue((self.top / "real").exists(), "only looking is fine")

    def test_shut_down_properly(self):
        self.assertEqual(self.state(self.drive()), "ready")

    def test_a_used_hibernation_file_is_no_sleeping_windows(self):
        self.assertEqual(self.state(self.drive("wake")), "ready")

    def test_fast_startup(self):
        for start in ("hibr", "HIBR"):
            self.assertEqual(self.state(self.drive(start)), "asleep")

    def test_not_windows(self):
        self.assertEqual(self.state(self.write("empty.img", "\0" * 1024 ** 2)), "unknown")

    def test_bitlocker(self):
        disk = bytearray(64 * 1024 ** 2)
        disk[0:11] = b"\xeb\x58\x90-FVE-FS-"
        disk[176:184] = (1024 ** 2).to_bytes(8, "little")
        disk[1024 ** 2:1024 ** 2 + 12] = b"-FVE-FS-" + b"\x40\0\2\0"
        file = self.top / "locked.img"
        file.write_bytes(disk)
        self.assertEqual(self.state(file), "locked")

    def test_a_sleeping_windows_is_never_made_smaller(self):
        disk = self.drive("hibr")
        before = disk.read_bytes()
        for words in (["--info"], ["--size", "50000000", "--no-action"], ["--size", "50000000"]):
            result = self.resize(disk, *words)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Fast Startup", result.stdout)
        self.assertTrue(disk.read_bytes() == before)
        self.assertFalse((self.top / "real").exists())

    def test_the_usual_way_still_works(self):
        disk = self.drive()
        for words in (["--info"], ["--size", "50000000", "--no-action"], ["--size", "50000000"]):
            self.assertEqual(self.resize(disk, *words).returncode, 0, words)
        self.assertEqual(self.state(disk), "unchecked")                 # it asks Windows to check
        self.assertEqual(self.resize(disk, "--info").returncode, 0)     # the installer looks once more
        self.assertEqual(self.resize(disk, "--size", "45000000").returncode, 1)


class Beside(Computer):
    MOVED = ("/boot/grub", "/var/lib/vatayana", "/usr/local/share", "/usr/share/applications", "/dev/disk", "/cdrom")

    def setUp(self):
        super().setUp()
        self.write("entries", ENTRIES)
        self.program("efibootmgr", EFIBOOTMGR)
        self.program("update-grub", 'echo x >> "$T/menus"')
        self.program("timedatectl", 'echo "$@" >> "$T/clock"')
        self.program("udevadm", ":")
        self.program("findmnt", f"echo {OWN.upper()}")
        shutil.copytree(ROOT / "overlay/usr/share/applications", self.top / "usr/share/applications")
        self.menu("menuentry 'Windows Boot Manager (on /dev/sda1)' --class windows $menuentry_id_option 'osprober-efi-ABCD-1234' {\n}\n")
        for name in (f"by-partuuid/{WINDOWS}", f"by-partuuid/{SECOND}", f"by-partuuid/{OWN}", "by-uuid/ABCD-1234"):
            self.write(f"dev/disk/{name}")

    def menu(self, text):
        self.write("boot/grub/grub.cfg", text)

    def beside(self, *args):
        return self.helper("windows-beside", *args, moved=self.MOVED)

    def shown(self):
        return (self.top / "usr/local/share/applications/vatayana-restart-windows.desktop").exists()

    def test_nothing_to_do(self):
        self.assertEqual(self.beside().returncode, 0)
        self.assertTrue(self.shown())
        self.assertEqual((self.read("menus"), self.read("changes")), ("", ""))
        self.assertEqual(self.read("clock"), "set-local-rtc 1\n")
        self.beside()
        self.assertEqual(self.read("clock"), "set-local-rtc 1\n", "only once")

    def test_a_deleted_windows_leaves_its_entry_behind(self):
        for part in (WINDOWS, SECOND):
            (self.top / f"dev/disk/by-partuuid/{part}").unlink()
        self.menu("")
        self.assertEqual(self.beside().returncode, 0)
        self.assertFalse(self.shown())
        self.assertEqual((self.read("menus"), self.read("clock")), ("", ""))
        self.assertEqual(self.beside("next").returncode, 1)
        self.assertEqual(self.read("changes"), "")

    def test_windows_added_later_or_gone(self):
        self.menu("")
        self.beside()
        self.assertEqual(self.read("menus"), "x\n")
        self.menu("menuentry 'Windows Boot Manager' 'osprober-efi-DEAD-BEEF' {\n}\n")
        self.beside()
        self.assertEqual(self.read("menus"), "x\nx\n")

    def test_not_looking_for_it_at_every_start(self):
        self.menu("")
        self.beside()
        self.beside()
        self.assertEqual(self.read("menus"), "x\n", "nothing has changed")
        self.write("dev/disk/by-partuuid/55555555-aaaa-4bbb-8ccc-000000000005")
        self.beside()
        self.assertEqual(self.read("menus"), "x\nx\n", "a new drive")

    def test_an_older_computer(self):
        self.write("no-efi")
        self.menu("menuentry 'Windows 10 (on /dev/sda1)' 'osprober-chain-AB12' {\n}\n")
        self.assertEqual(self.beside().returncode, 0)
        self.assertFalse(self.shown())
        self.assertEqual((self.read("menus"), self.read("clock")), ("", "set-local-rtc 1\n"))
        for word in ("next", "first"):
            self.assertEqual(self.beside(word).returncode, 1)

    def test_only_trying_it_out(self):
        self.write("cdrom/casper")
        self.beside()
        self.assertEqual((self.read("menus"), self.read("clock"), self.shown()), ("", "", False))

    def test_next(self):
        self.assertEqual(self.beside("next").returncode, 0)
        self.assertEqual(self.read("changes"), "-q --bootnext 0001\n")

    def test_next_takes_the_windows_that_is_really_there(self):
        (self.top / f"dev/disk/by-partuuid/{WINDOWS}").unlink()
        self.assertEqual(self.beside("next").returncode, 0)
        self.assertEqual(self.read("changes"), "-q --bootnext 0002\n")

    def test_next_on_a_forgetful_computer(self):
        self.write("forgets")
        self.assertEqual(self.beside("next").returncode, 1)

    def test_first(self):
        self.assertEqual(self.beside("first").returncode, 0)
        self.assertEqual(self.read("changes"), "-q --bootorder 0003,0001,0002\n")

    def test_first_leaves_another_ubuntu_alone(self):
        self.program("findmnt", "echo 44444444-aaaa-4bbb-8ccc-000000000004")
        self.assertEqual(self.beside("first").returncode, 1)
        self.program("findmnt", "exit 1")
        self.assertEqual(self.beside("first").returncode, 1)
        self.assertEqual(self.read("changes"), "")

    def test_the_order_is_never_changed_by_itself(self):
        self.menu("")
        self.beside()
        self.assertEqual(self.read("changes"), "")


class UnsafeList(Computer):
    """Windows ties its PIN and BitLocker to Secure Boot's list of unsafe start-up files."""
    FILE = ROOT / "overlay/usr/lib/systemd/system/secureboot-db.service.d/50-vatayana.conf"

    def changes_it(self, entries):
        self.write("entries", entries)
        self.program("efibootmgr", EFIBOOTMGR)
        command = re.search(r"^ExecCondition=/bin/sh -c '(.*)'$", self.FILE.read_text(), re.M)[1]
        return subprocess.run(["/bin/sh", "-c", command], env={"T": str(self.top), "PATH": f"{self.top}/bin:/usr/bin:/bin"}).returncode

    def test_beside_windows_it_stays_as_it_is(self):
        self.assertEqual(self.changes_it(ENTRIES), 2, "with 1, systemd would go on: the unit has SuccessExitStatus=1")

    def test_without_windows_it_is_kept_up_to_date(self):
        self.assertEqual(self.changes_it("".join(line for line in ENTRIES.splitlines(True) if "Windows" not in line)), 0)

    def test_only_trying_it_out(self):
        self.assertIn("\n[Unit]\nConditionPathExists=!/cdrom/casper\n", self.FILE.read_text())


class WindowsItself(Computer):
    """The start-up menu lets the computer start Windows itself, so its PIN and BitLocker notice nothing."""
    WAY = "function windows_itself {\ninsmod part_gpt\nlinux /vmlinuz quiet vatayana.windows\ninitrd /initrd.img\n}\n"

    @staticmethod
    def windows(id="ABCD-1234", file="/EFI/Microsoft/Boot/bootmgfw.efi"):
        return ("if [ \"$grub_platform\" = \"efi\" ]; then\nmenuentry 'Windows Boot Manager (on /dev/sda1)' --class windows --class os "
                f"$menuentry_id_option 'osprober-efi-{id}' {{\n\tinsmod part_gpt\n\tif [ x$feature_platform_search_hint = xy ]; then\n"
                f"\t  search --no-floppy --fs-uuid --set=root {id}\n\tfi\n\tchainloader {file}\n}}\nfi\n")

    def after(self, menu, checked=0):
        self.program("grub-script-check", f"exit {checked}")
        file = self.write("menu", menu)
        text = (HELPERS / "start-up-windows").read_text().replace("python3 -I", "python3")
        run = self.write("run/start-up-windows", text)
        done = subprocess.run([sys.executable, run, file], env={"PATH": f"{self.top}/bin:/usr/bin:/bin"}, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return file.read_text()

    def test_only_one_line_changes(self):
        before = self.WAY + self.windows() + "### END ###\n"
        after = self.after(before)
        self.assertEqual(len(after), len(before))
        changed = [(a, b.rstrip()) for a, b in zip(before.split("\n"), after.split("\n")) if a != b]
        self.assertEqual(changed, [("\tchainloader /EFI/Microsoft/Boot/bootmgfw.efi", "\twindows_itself")])

    def test_when_in_doubt_nothing_changes(self):
        one = self.windows()
        for menu in (one, self.WAY, self.WAY + one + self.windows("BEEF-0002"), self.WAY + self.windows(file="/EFI/debian/shimx64.efi"),
                     self.WAY + one.replace("osprober-efi", "osprober-chain"), self.WAY * 2 + one):
            self.assertEqual(self.after(menu), menu)
        self.assertEqual(self.after(self.WAY + one, checked=1), self.WAY + one)

    def test_is_there_a_windows_to_start(self):
        self.write("entries", ENTRIES)
        self.program("efibootmgr", EFIBOOTMGR)
        self.assertEqual(self.helper("windows-beside", "here", moved=("/dev/disk",)).returncode, 1, "its disk is gone")
        self.write(f"dev/disk/by-partuuid/{WINDOWS}")
        self.assertEqual(self.helper("windows-beside", "here", moved=("/dev/disk",)).returncode, 0)
        self.write("no-efi")
        self.assertEqual(self.helper("windows-beside", "here", moved=("/dev/disk",)).returncode, 1)
        self.assertEqual(self.read("changes"), "")

    def test_nothing_happens_at_an_ordinary_start(self):
        script = (ROOT / "overlay/usr/share/initramfs-tools/scripts/init-premount/vatayana-windows").read_text()
        for words, told in (("quiet splash", ""), ("quiet vatayana.windows", "next\n")):
            self.write("cmdline", words)
            self.write("told")
            self.program("beside", 'echo "$@" >> "$T/told"')
            self.program("mount", ":")
            self.program("reboot", 'kill $PPID')
            text = script.replace("/proc/cmdline", f"{self.top}/cmdline").replace("/usr/libexec/vatayana/windows-beside", f"{self.top}/bin/beside")
            subprocess.run(["sh", self.write("script", text)], env={"T": str(self.top), "PATH": f"{self.top}/bin:/usr/bin:/bin"}, timeout=20)
            self.assertEqual(self.read("told"), told)


class StartUpFiles(Computer):
    INSTALL = ["--target=x86_64-efi", "--efi-directory=/boot/efi", "--bootloader-id=ubuntu", "--force"]

    def setUp(self):
        super().setUp()
        for name, path in (("nvme0n1", "pci0000:00/0000:00:06.0/nvme/nvme0/nvme0n1"), ("sdb", "pci0000:00/0000:00:14.0/usb2/2-1/host4/block/sdb"),
                           ("nvme1n1", "pci0000:00/0000:00:07.0/0000:20:00.0/nvme/nvme1/nvme1n1")):
            self.write(f"sys/devices/{path}/removable", "0\n")
            (self.top / "sys/class/block").mkdir(parents=True, exist_ok=True)
            (self.top / f"sys/class/block/{name}").symlink_to(self.top / "sys/devices" / path)
        self.write("sys/devices/pci0000:00/0000:00:07.0/0000:20:00.0/removable", "removable\n")
        self.write("entries", ENTRIES)
        self.program("efibootmgr", EFIBOOTMGR)
        self.program("findmnt", f'case "$*" in *PARTUUID*) echo {OWN} ;; */boot/efi) echo "$EFI" ;; *) echo "$ROOTFS" ;; esac'
                     .replace("*/boot/efi", f"*{self.top}/boot/efi"))
        self.program("lsblk", 'for last; do :; done; [ -n "$last" ] || exit 1; echo "part part"; echo "${last#/dev/} disk"')
        # What Ubuntu's own does: the helper goes to EFI/BOOT too.
        self.program("grub-install", 'echo "$@" >> "$T/installed"; mkdir -p "$T/boot/efi/EFI/ubuntu" "$T/boot/efi/EFI/Boot"\n'
                     'echo menu > "$T/boot/efi/EFI/ubuntu/grubx64.efi"; echo shim > "$T/boot/efi/EFI/Boot/bootx64.efi"; echo helper > "$T/boot/efi/EFI/Boot/fbx64.efi"')

    def run_on(self, root, efi, *args):
        os.environ.update(ROOTFS=f"/dev/{root}", EFI=f"/dev/{efi}")
        return self.helper("start-up-files", *args, moved=("/boot/efi", "/sys/class"))

    def folder(self):
        return {f.name: f.read_text().strip() for f in (self.top / "boot/efi/EFI/Boot").iterdir()}

    def test_own_disk_is_left_to_ubuntu(self):
        self.assertEqual(self.run_on("nvme0n1", "nvme0n1", *self.INSTALL).returncode, 0)
        self.assertEqual(self.read("installed"), " ".join(self.INSTALL) + "\n")
        self.run_on("nvme0n1", "nvme0n1", "tidy")
        self.assertIn("fbx64.efi", self.folder())
        self.assertEqual(self.read("changes"), "")

    def test_external_drives_are_complete_in_themselves(self):
        for disk in ("sdb", "nvme1n1"):
            with self.subTest(disk):
                self.write("installed")
                self.write("changes")
                result = self.run_on(disk, disk, *self.INSTALL)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--no-nvram", self.read("installed"))
                self.assertEqual(self.folder(), {"bootx64.efi": "shim", "grubx64.efi": "menu"})
                # Only its own entry goes, never one of Windows.
                self.assertEqual(self.read("changes"), "-q --bootnum 0003 --delete-bootnum\n")

    def test_after_an_update(self):
        subprocess.run([self.top / "bin/grub-install"], env={**os.environ, "T": str(self.top)}, check=True)
        self.run_on("sdb", "sdb", "tidy")
        self.assertEqual(self.folder(), {"bootx64.efi": "shim", "grubx64.efi": "menu"})
        self.write("changes")
        self.run_on("sdb", "sdb", "tidy")
        self.assertEqual(self.read("changes"), "", "nothing to do the second time")

    def test_never_an_external_vatayana_that_starts_from_the_inside_disk(self):
        result = self.run_on("sdb", "nvme0n1", *self.INSTALL)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Erase disk", result.stderr)
        self.assertEqual(self.read("installed"), "")

    def test_older_computers(self):
        self.assertEqual(self.run_on("sdb", "", "--target=i386-pc", "--recheck", "--force", "/dev/sdb").returncode, 0)
        self.assertEqual(self.read("installed"), "--target=i386-pc --recheck --force /dev/sdb\n")

    def test_when_unsure(self):
        self.run_on("", "", "tidy")
        self.assertEqual(self.read("changes"), "")


class BeforeInstall(Computer):
    def setUp(self):
        super().setUp()
        loader = importlib.machinery.SourceFileLoader("before_install", str(HELPERS / "before-install"))
        self.check = importlib.util.module_from_spec(importlib.util.spec_from_loader("before_install", loader))
        loader.exec_module(self.check)
        self.check.SYSTEM = self.top
        self.states, self.room = {}, 60
        self.check.output = lambda *command: self.states.get(command[-1], "ready")
        self.check.free_megabytes = lambda partition: self.room

    def part(self, number, fstype="ntfs", parttype="basic", flags=None):
        return {"path": f"/dev/x{number}", "type": "part", "size": 10 ** 10, "ro": False, "tran": None, "fstype": fstype, "pttype": None,
                "parttype": parttype, "partflags": flags, "partn": number, "mountpoints": [None]}

    def disk(self, *parts, table="gpt", size=512 * 10 ** 9, tran="nvme", fstype=None):
        return {"path": "/dev/x", "type": "disk", "size": size, "ro": False, "tran": tran, "fstype": fstype, "pttype": table,
                "parttype": None, "partflags": None, "partn": None, "mountpoints": [None], "children": list(parts)}

    def windows(self, **about):
        return self.disk(self.part(1, "vfat", self.check.EFI), self.part(2, None, self.check.RESERVED), self.part(3), self.part(4), **about)

    def look(self, *disks, uefi=True):
        return self.check.look(list(disks), uefi)

    def test_nothing_to_say(self):
        self.assertEqual(self.look(self.windows()), [])
        self.assertEqual(self.look(self.disk()), [])
        self.assertEqual(self.look(self.disk(), uefi=False), [])

    def test_states_of_windows(self):
        for state in ("locked", "asleep", "unchecked"):
            self.states["/dev/x3"] = state
            self.assertEqual(self.look(self.windows()), [state])
        self.assertEqual(self.look(self.disk(self.part(3), tran="usb"), self.disk()), [], "a drive that's plugged in")

    def test_a_drive_that_does_not_answer(self):
        def slow(*command):
            raise subprocess.TimeoutExpired(command, 60)
        self.check.output = slow
        self.assertEqual(self.look(self.windows()), ["unknown"])

    def test_no_answer_at_all(self):
        """It says so, and the installer doesn't open."""
        said = []

        class Box:
            @staticmethod
            def critical(_parent, _title, text):
                said.append(text)
        window = {"PyQt6": types.ModuleType("PyQt6"), "PyQt6.QtWidgets": types.SimpleNamespace(QApplication=lambda _: types.SimpleNamespace(
            setDesktopFileName=lambda _: None), QMessageBox=Box), "vatayana_ui": types.SimpleNamespace(_=lambda text: text)}
        for problem in (subprocess.TimeoutExpired("lsblk", 60), FileNotFoundError("lsblk"), ValueError("no JSON")):
            with patch.dict(sys.modules, window), patch.object(self.check, "disks", side_effect=problem), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(self.check.main(), 3)
            self.assertIn("couldn't be checked", said.pop())

    def test_hidden_disks(self):
        self.assertEqual(self.look(), ["nothing"])
        self.assertEqual(self.look(self.disk(size=8 * 10 ** 9)), ["nothing"])
        self.write("bus/pci/drivers/ahci/0000:00:17.0/remapped_nvme", "0\n")
        self.assertEqual(self.look(self.disk()), [])
        self.write("bus/pci/drivers/ahci/0000:00:17.0/remapped_nvme", "1\n")
        self.assertEqual(self.look(), ["hidden"])
        self.assertEqual(self.look(self.disk(fstype="isw_raid_member")), ["hidden", "raid"])

    def test_a_full_start_up_partition(self):
        self.room = 4
        self.assertEqual(self.look(self.windows()), ["full"])
        self.room = None
        self.assertEqual(self.look(self.windows()), [])

    def test_four_partitions(self):
        parts = [self.part(1, flags="0x80", parttype="0x7"), *(self.part(n, parttype="0x7") for n in (2, 3, 4))]
        self.assertEqual(self.look(self.disk(*parts, table="dos"), uefi=False), ["four"])
        self.assertEqual(self.look(self.disk(*parts[:3], table="dos"), uefi=False), ["three"])
        self.assertEqual(self.look(self.disk(*parts[:2], table="dos"), uefi=False), [])
        more = [*parts[:3], self.part(4, None, "0xf"), self.part(5), self.part(6)]
        self.assertEqual(self.look(self.disk(*more, table="dos"), uefi=False), [])
        self.assertEqual(self.look(self.disk(*parts[:2], *more[3:], table="dos"), uefi=False), [])

    def test_the_stick_was_started_the_wrong_way(self):
        self.assertEqual(self.look(self.windows(), uefi=False), ["old-way"])
        old = self.disk(self.part(1, flags="0x80", parttype="0x7"), self.part(2, parttype="0x7"), table="dos")
        self.assertEqual(self.look(old), ["new-way"])
        self.assertEqual(self.look(old, self.windows()), [])

    def test_the_real_lsblk_is_understood(self):
        spec = importlib.util.spec_from_loader("fresh", importlib.machinery.SourceFileLoader("fresh", str(HELPERS / "before-install")))
        fresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fresh)
        self.assertIsInstance(fresh.look(fresh.disks(), True), list)

    def test_only_not_now_keeps_the_installer_away(self):
        line = next(x for x in (ROOT / "build.sh").read_text().splitlines() if "before-install |" in x)
        for code, opened in ((0, True), (1, True), (3, False)):
            launcher = self.write("launch", "#!/bin/bash\ncalamares -D8;\n")
            subprocess.run(["sh", "-c", line.replace("root/usr/bin/calamares-launch-normal", str(launcher))], check=True)
            launcher.write_text(launcher.read_text().replace("/usr/libexec/vatayana/before-install", f"{self.top}/bin/check"))
            self.program("check", f"exit {code}")
            self.program("pgrep", "exit 1")
            self.program("calamares", "echo opened")
            result = subprocess.run(["bash", launcher], capture_output=True, text=True, env={**os.environ, "PATH": f"{self.top}/bin:{os.environ['PATH']}"})
            self.assertEqual("opened" in result.stdout, opened, code)


class Menu(Computer):
    def menu(self, before):
        """Like grub-mkconfig: every part writes to the same file."""
        file = self.write("grub.cfg.new", before)
        with file.open("a") as stream:
            subprocess.run(["sh", ROOT / "overlay/etc/grub.d/31_vatayana"], stdout=stream, check=True)
        if shutil.which("grub-script-check"):
            subprocess.run(["grub-script-check", file], check=True)
        return file.read_text()

    def test_windows_on_an_older_computer_shows_the_menu(self):
        self.assertIn("set timeout=10", self.menu("menuentry 'Windows 10 (on /dev/sda1)' --class windows $menuentry_id_option 'osprober-chain-AB12' {\n\tchainloader +1\n}\n"))

    def test_otherwise_it_stays_hidden(self):
        text = self.menu("set timeout=0\n")
        self.assertNotIn("set timeout=10", text)
        self.assertIn("set timeout=1", text)

    def test_a_stick_adds_no_commands(self):
        """What another Linux on a USB stick says about how it starts ends up in our menu, word for word."""
        good = "/dev/sdb2:/dev/sdb1:Fedora (6.1) 40; it's:/boot/vmlinuz-6.1:/boot/ucode.img /boot/initrd.img:root=UUID=1-2 ro resume=/dev/sdb3 ip=::1 $vt_handoff"
        lines = {good: good,
                 "/dev/sdb1:/dev/sdb1:L:/boot/k:/boot/i:quiet ; } ; set timeout=0 ; a$(b) x;y {z} \"q ro": "/dev/sdb1:/dev/sdb1:L:/boot/k:/boot/i:quiet set timeout=0 ro",
                 "/dev/sdb1:/dev/sdb1:L:/boot/k::": "/dev/sdb1:/dev/sdb1:L:/boot/k::",
                 "/dev/sdb1:/dev/sdb1:L:/boot/k;x:/boot/i:ro": None, "/dev/sdb1:/dev/sdb1:L:/boot/k:/boot/i }:ro": None, "nonsense": None}
        self.write("said", "\n".join(lines) + "\n")
        self.write("usr/bin/linux-boot-prober", '#!/bin/sh\n[ "$*" = "btrfs 1 2" ] && cat "$T/said"\n').chmod(0o755)
        result = self.helper("start-up-menu/linux-boot-prober", "btrfs", 1, 2, moved=("/usr/bin/linux-boot-prober",))
        self.assertEqual(result.stdout.splitlines(), [x for x in lines.values() if x])

    def test_ours_is_asked_first(self):
        """Only while the menu is made: other programs read the same settings."""
        for name, first in (("grub-mkconfig", "/usr/libexec/vatayana/start-up-menu"), ("grub-install", "/usr/bin")):
            file = self.write(name, f'. "{ROOT}/overlay/etc/default/grub.d/50-vatayana.cfg"; echo "$PATH"\n')
            said = subprocess.run(["/bin/sh", file], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"}, check=True).stdout
            self.assertEqual(said.split(":")[0], first)

    def test_no_file_no_waiting(self):
        result = subprocess.run(["sh", ROOT / "overlay/etc/grub.d/31_vatayana"], capture_output=True, text=True, timeout=10)
        self.assertIn("set timeout=1", result.stdout)


class Order(Computer):
    """Vatayana and Windows first in the start-up menu. The file must keep its length, and any surprise leaves it alone."""
    ENTRY = "\trecordfail\n\tlinux\t/boot/vmlinuz-%s root=UUID=1 ro %s\n\tinitrd\t/boot/initrd.img-%s\n"

    def sample(self, windows=("Windows Boot Manager (on /dev/sda1)",), advanced="Advanced options for Vatayana GNU/Linux", comma="with"):
        def part(name, text):
            return f"### BEGIN /etc/grub.d/{name} ###\n{text}### END /etc/grub.d/{name} ###\n\n"
        inside = ""
        for version in ("7.0.0-56-generic", "7.0.0-14-generic"):
            for kind, words, title in (("advanced", "quiet splash", ""), ("recovery", "recovery nomodeset", " (recovery mode)")):
                inside += (f"\tmenuentry 'Vatayana GNU/Linux, {comma} Linux {version}{title}' --class vatayana --class os $menuentry_id_option "
                           f"'gnulinux-{version}-{kind}-1' {{\n" + self.ENTRY % (version, words, version) + "\t}\n")
        linux = ("function gfxmode {\n\tset gfxpayload=\"${1}\"\n}\nexport linux_gfx_mode\nmenuentry 'Vatayana GNU/Linux' --class vatayana --class os $menuentry_id_option 'gnulinux-simple-1' {\n"
                 + self.ENTRY % ("7.0.0-56-generic", "quiet splash", "7.0.0-56-generic") + f"}}\nsubmenu '{advanced}' $menuentry_id_option 'gnulinux-advanced-1' {{\n{inside}}}\n\n")
        others = "".join(f"# This menu entry is supported only on EFI platforms.\nif [ \"$grub_platform\" = \"efi\" ]; then\nmenuentry '{name}' --class windows --class os "
                         f"$menuentry_id_option 'osprober-efi-{n}' {{\n\tchainloader /EFI/Microsoft/Boot/bootmgfw.efi\n}}\nfi\n" for n, name in enumerate(windows))
        firmware = ("if [ \"$grub_platform\" = \"efi\" ]; then\n\tfwsetup --is-supported\n\tif [ \"$?\" = 0 ]; then\n\t\tmenuentry 'UEFI Firmware Settings' "
                    "$menuentry_id_option 'uefi-firmware' {\n\t\t\tfwsetup\n\t\t}\n\tfi\nfi\n")
        return (part("00_header", "set timeout=0\n") + part("10_linux", linux) + part("20_linux_xen", "") + part("30_os-prober", others)
                + part("30_uefi-firmware", firmware) + "### BEGIN /etc/grub.d/31_vatayana ###\n")

    def order(self, text):
        file = self.write("grub.cfg.new", text)
        if shutil.which("grub-script-check"):
            subprocess.run(["grub-script-check", file], check=True)
        else:
            self.program("grub-script-check", "exit 0")
        # As it's called: through a file that's still being written to.
        with file.open("a") as stream:
            result = subprocess.run(["sh", "-c", '"$0" /proc/$$/fd/1 || exit; echo after', ROOT / "overlay/usr/libexec/vatayana/start-up-order"], stdout=stream,
                                    stderr=subprocess.PIPE, text=True, env={**os.environ, "PATH": f"{self.top / 'bin'}:{os.environ['PATH']}"})
        self.assertEqual(result.returncode, 0, result.stderr)
        new = file.read_text()
        self.assertTrue(new.endswith("after\n"))
        self.assertNotIn("\0", new)
        self.assertEqual(len(new.encode()), len(text.encode()) + 6)
        return new[:-6]

    @staticmethod
    def names(text):
        return re.findall(r"^(\s*)(?:menuentry|submenu) '([^']*)'", text, re.M)

    def test_the_two_systems_come_first(self):
        old = self.sample()
        new = self.order(old)
        self.assertEqual(self.names(new), [("", "Vatayana OS"), ("", "Windows Boot Manager"), ("", "Advanced options for Vatayana"),
                                           ("\t", "Linux 7.0.0-56"), ("\t", "Linux 7.0.0-56 (recovery mode)"), ("\t", "Linux 7.0.0-14"),
                                           ("\t", "Linux 7.0.0-14 (recovery mode)"), ("\t\t", "Firmware settings")])
        # Nothing but names and places has changed.
        def rest(text):
            return sorted(line.strip() for line in text.splitlines() if not re.match(r"\s*(menuentry|submenu) ", line))
        self.assertEqual(rest(new), rest(old))
        self.assertEqual(sorted(re.findall(r"option '([^']*)'", new)), sorted(re.findall(r"option '([^']*)'", old)))
        self.assertIn("--class more $menuentry_id_option 'gnulinux-advanced-1'", new)

    def test_other_languages(self):
        new = self.order(self.sample(["Windows Boot Manager (sur /dev/nvme0n1p1)"], "Options avancées pour Vatayana GNU/Linux", "avec"))
        self.assertEqual([name for deep, name in self.names(new)][:4], ["Vatayana OS", "Windows Boot Manager", "Options avancées pour Vatayana", "Linux 7.0.0-56"])

    def test_two_of_them_can_be_told_apart(self):
        both = ["Windows Boot Manager (on /dev/sda1)", "Windows Boot Manager (on /dev/sdb1)"]
        self.assertEqual([name for deep, name in self.names(self.order(self.sample(both)))][1:3], both)

    def test_no_windows(self):
        self.assertEqual([name for deep, name in self.names(self.order(self.sample([]))) if not deep], ["Vatayana OS", "Advanced options for Vatayana"])

    def test_surprises_leave_it_alone(self):
        good = self.sample()
        for text in ("set a=1\n### BEGIN /etc/grub.d/31_vatayana ###\n", good.replace("submenu ", "menuentry "), good.replace("gnulinux-advanced", "something"),
                     good.replace("### END /etc/grub.d/10_linux ###", "#"), good.replace("30_uefi-firmware", "30_other"), good + good, good + "set a=1\n"):
            self.assertEqual(self.order(text), text)

    def test_what_grub_does_not_like_is_not_used(self):
        text = self.sample()
        file = self.write("grub.cfg.new", text)
        self.program("grub-script-check", "exit 1")
        subprocess.run([ROOT / "overlay/usr/libexec/vatayana/start-up-order", file], check=True, env={**os.environ, "PATH": f"{self.top / 'bin'}:{os.environ['PATH']}"})
        self.assertEqual(file.read_text(), text)


if __name__ == "__main__":
    unittest.main()
