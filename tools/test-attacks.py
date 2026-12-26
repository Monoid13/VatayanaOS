#!/usr/bin/python3
"""Tries what someone who means harm would try. Each of these worked once.

  test-attacks.py [<test>...]     as root, in a disposable system: some need programs that only Vatayana has
"""
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

OVERLAY = Path(__file__).resolve().parent.parent / "overlay"
sys.dont_write_bytecode = True


def run(*command, **more):
    return subprocess.run([str(x) for x in command], **{"capture_output": True, "text": True, "errors": "replace", "timeout": 120, **more})


class Folder(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.top = Path(place.name)
        self.top.chmod(0o755)
        self.did = self.top / "it-ran"


@unittest.skipUnless(shutil.which("bup"), "needs bup")
class BackupDrive(Folder):
    """A drive that someone else had in their hands. git runs what a repository tells it to, and a backup is one."""

    def setUp(self):
        super().setUp()
        self.files, self.drive = self.top / "home", self.top / "drive"
        self.files.mkdir()
        (self.files / "letter").write_text("one")
        self.bup = OVERLAY / "usr/local/bin/bup"
        self.bup_does("init")
        self.save()

    def bup_does(self, *what, good=True, program=None):
        done = run(program or self.bup, "-d", self.drive, *what, env={**os.environ, "HOME": str(self.top)})
        if good:
            self.assertEqual(done.returncode, 0, done.stderr)
        return done

    def save(self, **more):
        self.bup_does("index", "-u", self.files, **more)
        return self.bup_does("save", "-n", "kup", self.files, **more)

    def program(self, name):
        name.parent.mkdir(exist_ok=True)
        name.write_text(f"#!/bin/sh\necho yes >> {self.did}\n")
        name.chmod(0o755)
        return name

    def test_a_program_on_the_drive(self):
        self.program(self.drive / "hooks/reference-transaction")
        self.save(program="/usr/bin/bup")
        self.assertTrue(self.did.exists(), "bup alone doesn't run it any more, so this test shows nothing")
        self.did.unlink()
        (self.files / "letter").write_text("two")
        self.save()
        self.assertFalse(self.did.exists())
        self.assertIn("letter", self.bup_does("ls", f"kup/latest{self.files}").stdout)

    def bad_settings(self):
        for key, value in (("core.repositoryformatversion", "1"), ("extensions.partialClone", "x"), ("remote.x.promisor", "true"),
                           ("remote.x.url", f"ext::{self.program(self.top / 'server')}"), ("protocol.ext.allow", "always")):
            run("git", "config", "-f", self.drive / "config", key, value, check=True)

    def test_a_command_in_its_settings(self):
        self.bad_settings()
        (self.drive / "refs/heads/other").write_text("7" * 40 + "\n")       # it isn't there, so git would fetch it
        self.bup_does("ls", "other", good=False, program="/usr/bin/bup")
        self.assertTrue(self.did.exists(), "bup alone doesn't run it any more, so this test shows nothing")
        self.did.unlink()
        self.bup_does("ls", "other", good=False)
        self.bup_does("save", "-n", "other", self.files, good=False)
        self.save(good=False)
        self.assertFalse(self.did.exists())

    def test_looking_for_earlier_versions(self):
        """Backup's page of older copies reads the drive with bup's own parts, so nothing stands in front of that."""
        look = OVERLAY / "usr/libexec/vatayana/look-in-backup"
        asked = "".join(json.dumps(x) + "\n" for x in ({"do": "saves"}, {"do": "list", "save": "latest", "path": "/"}, {"do": "versions", "path": f"{self.files}/letter"},
                                                       {"do": "find", "text": "letter"}))
        self.assertIn(f'"{self.files}/letter"', run("/usr/bin/python3", look, self.drive, input=asked).stdout)
        whole = look.read_text()
        bare = self.top / "bare"                # without the lines that keep git from it
        bare.write_text(re.sub(r"(?s)os\.environ\.update\(.*?\)\n", "", whole, count=1))
        self.assertNotEqual(bare.read_text(), whole)
        self.bad_settings()
        for branch in ("kup", "other"):         # what's looked at isn't there, so git would fetch it
            (self.drive / "refs/heads" / branch).write_text("7" * 40 + "\n")
        run("/usr/bin/python3", bare, self.drive, input=asked)
        self.assertTrue(self.did.exists(), "bup's parts alone don't run it any more, so this test shows nothing")
        self.did.unlink()
        run("/usr/bin/python3", look, self.drive, input=asked)
        self.assertFalse(self.did.exists())

    def test_names_that_lead_somewhere_else(self):
        """bup writes a file wherever its name leads. Bringing back a folder could so add a program that starts by itself."""
        def git(*what, inside=b""):
            who = {f"GIT_{role}_{what}": "1700000000 +0000" if what == "DATE" else "x" for role in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL", "DATE")}
            return run("git", f"--git-dir={self.drive}", *what, input=inside, text=False, errors=None, env={**os.environ, **who}, check=True).stdout.decode().strip()

        def tree(mode, name, number):
            return git("hash-object", "-t", "tree", "-w", "--stdin", "--literally", inside=f"{mode} {name}\0".encode() + bytes.fromhex(number))
        planted, target = git("hash-object", "-w", "--stdin", inside=b"planted"), self.top / "autostart"
        target.mkdir()
        for name, sound in ((f"{target}/planted", False), ("../../autostart/planted", False), ("..", False), ("twice", False), ("letter ..txt", True)):
            with self.subTest(name):
                folder = tree("100644", name, planted)
                if name == "twice":             # two of the same name could hide one behind the other
                    inside = subprocess.run(["git", f"--git-dir={self.drive}", "cat-file", "tree", folder], capture_output=True, check=True).stdout
                    folder = git("hash-object", "-t", "tree", "-w", "--stdin", "--literally", inside=inside * 2)
                for part in reversed((self.files / "Photos").relative_to("/").parts):
                    folder = tree("40000", part, folder)
                git("update-ref", "refs/heads/kup", git("commit-tree", folder, "-m", "x"))
                into = self.top / "back/room"
                shutil.rmtree(into, ignore_errors=True)
                into.mkdir(parents=True)
                self.bup_does("restore", "-C", into, f"/kup/latest{self.files}/Photos", good=False)
                if name[0] == "/":
                    self.assertTrue((target / "planted").exists(), "bup looks at the names itself now, so this test shows nothing")
                look = OVERLAY / "usr/libexec/vatayana/look-in-backup"
                day = json.loads(run("/usr/bin/python3", look, self.drive, input='{"do": "saves"}\n').stdout)["saves"][0]
                said = json.loads(run("/usr/bin/python3", look, self.drive, input=json.dumps({"do": "sound", "save": day, "path": f"{self.files}/Photos"}) + "\n").stdout)
                self.assertEqual(said.get("sound", False), sound, said)

    def test_everything_kup_does_still_works(self):
        (self.files / "letter").write_text("two")
        self.save()
        self.bup_does("fsck", "--quick")
        back = self.top / "back"
        self.bup_does("restore", "-C", back, f"kup/latest{self.files}/letter")
        self.assertEqual((back / "letter").read_text(), "two")
        self.assertEqual(len(self.bup_does("ls", "kup").stdout.split()), 3)         # two days, and "latest"
        self.bup_does("prune-older", "--keep-all-for", "1h", "--unsafe", "kup")
        self.bup_does("gc", "--unsafe")


class Disc(Folder):
    """A file called .iso can be any kind of disk, and Linux has drivers for kinds that nobody looks after."""

    def opened(self, image):
        """What was mounted, and as what."""
        tools, log = self.top / "tools", self.top / "log"
        tools.mkdir(exist_ok=True)
        log.write_text("")
        for name, script in {"losetup": "", "udevadm": "", "findmnt": "", "ark": "", "dolphin": "",
                             "udisksctl": f'echo "$@" >> {log}; [ "$1" != loop-setup ] || echo "Mapped image as /dev/loop2."'}.items():
            (tools / name).write_text(f"#!/bin/sh\n{script}\n")
            (tools / name).chmod(0o755)
        run("sh", OVERLAY / "usr/bin/vatayana-open-disc", image, env={**os.environ, "PATH": f"{tools}:/usr/sbin:/usr/bin:/sbin:/bin"})
        return [line for line in log.read_text().splitlines() if line.startswith("mount")]

    def test_another_kind_of_disk(self):
        image = self.top / "film.iso"
        for kind, *make in (("ext4", "mkfs.ext4", "-q"), ("jfs", "mkfs.jfs", "-q"), ("xfs", "mkfs.xfs", "-q"), ("vfat", "mkfs.vfat")):
            if shutil.which(make[0]):
                with self.subTest(kind):
                    image.unlink(missing_ok=True)
                    with image.open("wb") as file:
                        file.truncate(320 << 20)
                    run(*make, image, check=True)
                    self.assertEqual(self.opened(image), [])

    @unittest.skipUnless(shutil.which("genisoimage"), "needs genisoimage")
    def test_real_discs(self):
        (self.top / "in").mkdir()
        (self.top / "in/readme.txt").write_text("hello")
        for kind, *how in (("iso9660", "-J", "-R"), ("udf", "-udf", "-J")):         # Windows' own discs are both, and UDF counts
            with self.subTest(kind):
                image = self.top / f"{kind} -n disc.iso"
                run("genisoimage", "-quiet", *how, "-o", image, self.top / "in", check=True)
                self.assertEqual(self.opened(image), [f"mount --filesystem-type {kind} --block-device /dev/loop2"])


class WindowsDrive(Folder):
    """A drive from a stranger, in Files from Windows. The child gets little memory and time, so that it can't hurt us either."""

    LOOK = """
import importlib.machinery, importlib.util, resource, signal, sys
from pathlib import Path
signal.alarm(20)
resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
sys.path.insert(0, sys.argv[1] + "/usr/share/vatayana")
import vatayana_ui                          # this one, and not one that's installed
loader = importlib.machinery.SourceFileLoader("windows", sys.argv[1] + "/usr/bin/vatayana-from-windows")
windows = importlib.util.module_from_spec(importlib.util.spec_from_loader("windows", loader))
loader.exec_module(windows)
person = Path(sys.argv[2])
files, online, unreadable = windows.look_over(person)
print(len(files), unreadable, windows.bookmarks(person)[1])
for folder, name, _size in files:
    windows.copy(person / folder / name, person.parent / "here" / name, lambda: False)
"""

    def look(self):
        done = run(sys.executable, "-c", self.LOOK, OVERLAY, self.person, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, timeout=60)
        if "No module named 'PyQt6'" in done.stderr:
            self.skipTest("needs PyQt6")
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        return done.stdout.split()

    def setUp(self):
        super().setUp()
        self.person = self.top / "drive"
        (self.person / "Documents").mkdir(parents=True)
        (self.person / "Documents/letter.txt").write_text("hello")
        self.edge = self.person / "AppData/Local/Microsoft/Edge/User Data/Default"
        self.edge.mkdir(parents=True)

    def test_bookmarks(self):
        (self.edge / "Bookmarks").write_text('{"roots": {"bar": {"type": "folder", "children": [{"type": "url", "name": "A", "url": "https://example.org/"}]}}}')
        self.assertEqual(self.look(), ["1", "0", "1"])

    def test_bookmarks_without_an_end(self):
        (self.edge / "Bookmarks").symlink_to("/dev/zero")
        self.assertEqual(self.look(), ["1", "0", "0"])

    def test_a_pipe_that_nobody_fills(self):
        os.mkfifo(self.person / "Documents/essay.docx")
        self.assertEqual(self.look(), ["1", "1", "0"])


@unittest.skipUnless(os.geteuid() == 0, "needs root")
class RestorePoint(Folder):
    """A restore point keeps the old sudo, with the administrator's rights and with mistakes that are repaired since."""

    def setUp(self):
        super().setUp()
        self.points = self.top / "timeshift/snapshots"
        self.old = self.points / "2026-12-01_10-00-00/localhost/usr/bin/id"
        self.old.parent.mkdir(parents=True)
        shutil.copy("/usr/bin/id", self.old)                # it says whose rights it has
        self.old.chmod(0o4755)
        text = (OVERLAY / "usr/libexec/vatayana/restore-point").read_text().replace('Path("/timeshift/snapshots")', f'Path("{self.points}")')
        self.assertTrue(text.endswith("\nmain()\n"))
        self.program = self.top / "restore-point"
        self.program.write_text(text[:-len("main()\n")] + "timeshift = lambda *what: None\nmain()\n")

    def runs(self, **who):
        try:
            return run(self.old, "-u", **who).stdout.strip() == "0"
        except PermissionError:
            return False

    def test_an_old_program_with_a_mistake(self):
        nobody, sudo = pwd.getpwnam("nobody"), run("getent", "group", "sudo").stdout.split(":")
        who = {"user": nobody.pw_uid, "group": nobody.pw_gid, "extra_groups": []}
        self.assertTrue(self.runs(**who))
        done = run(sys.executable, "-I", self.program, "room")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(self.runs(**who))
        # Timeshift's own button opens the folder as the person, so an administrator can still look.
        self.assertTrue(self.runs(**{**who, "extra_groups": [int(sudo[2])]}))
        self.assertEqual(self.old.stat().st_mode & 0o7777, 0o4755)       # going back needs it as it was

    def test_a_choice_of_ones_own(self):
        top = self.points.parent
        top.chmod(0o700)
        run(sys.executable, "-I", self.program, "room", check=True)
        self.assertEqual((top.stat().st_mode & 0o777, top.stat().st_gid), (0o700, 0))


@unittest.skipUnless(os.geteuid() == 0, "needs root")
class KupsLine(Folder):
    """Kup says how it's getting on in a place where every account can write. Another account may be there first."""

    SERVER = """
import os, socket, sys, time
os.setuid(int(sys.argv[3]))
line = socket.socket(socket.AF_UNIX)
line.bind(sys.argv[1])
os.chmod(sys.argv[1], 0o777)
line.listen(0)
print("ready", flush=True)
if sys.argv[2] == "nothing":                # nobody ever answers, and there's no room to wait
    first = socket.socket(socket.AF_UNIX)
    first.connect(sys.argv[1])
else:
    there = line.accept()[0]
    there.sendall(b"[" * 100_000 if sys.argv[2] == "endless" else sys.argv[2].encode())
print("said", flush=True)
time.sleep(60)
"""
    WINDOW = """
import importlib.machinery, importlib.util, signal, sys, time
signal.alarm(20)
sys.path.insert(0, sys.argv[1] + "/usr/share/vatayana")
import vatayana_ui                          # this one, and not one that's installed
loader = importlib.machinery.SourceFileLoader("backup", sys.argv[1] + "/usr/bin/vatayana-backup")
backup = importlib.util.module_from_spec(importlib.util.spec_from_loader("backup", loader))
loader.exec_module(backup)
app = backup.QApplication([])
backup.Backup.refresh = lambda self: None
window = backup.Backup()
window.call_kup()
until = time.monotonic() + 1.5
while time.monotonic() < until:
    app.processEvents()
    time.sleep(.02)
print("copying" if window.copying else "quiet")
"""

    def window_says(self, words, account=0):
        shared = self.top / "tmp"
        shared.mkdir()
        shared.chmod(0o1777)
        there = subprocess.Popen([sys.executable, "-c", self.SERVER, str(shared / "kup-daemon-somebody"), words, str(account)],
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(there.stdout.close)
        self.addCleanup(there.wait)
        self.addCleanup(there.kill)
        self.assertEqual(there.stdout.readline(), "ready\n")
        if words == "nothing":
            self.assertEqual(there.stdout.readline(), "said\n")
        done = run(sys.executable, "-c", self.WINDOW, OVERLAY,
                   env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "TMPDIR": str(shared), "USER": "somebody"}, timeout=60)
        if "No module named 'PyQt6'" in done.stderr:
            self.skipTest("needs PyQt6")
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        return done.stdout.strip()

    OTHER = pwd.getpwnam("nobody").pw_uid
    BUSY = '{"plans": [{"busy": true}]}'

    def test_kup_itself(self):
        self.assertEqual(self.window_says(self.BUSY), "copying")

    def test_another_account_says_that_it_copies(self):
        self.assertEqual(self.window_says(self.BUSY, account=self.OTHER), "quiet")

    def test_another_account_talks_nonsense(self):
        self.assertEqual(self.window_says("endless", account=self.OTHER), "quiet")

    def test_another_account_never_answers(self):
        self.assertEqual(self.window_says("nothing", account=self.OTHER), "quiet")


if __name__ == "__main__":
    unittest.main()
