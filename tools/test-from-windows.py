"""Tries moving in from Windows (vatayana-from-windows) with a real NTFS drive. Needs an administrator, ntfs-3g and a loop device."""
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "overlay/usr/share/vatayana"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
CLOUD = {"online": 0x9000701A, "folder": 0x9000601A}


def run(*command):
    return subprocess.run([str(part) for part in command], capture_output=True, text=True)


def ready():
    return os.getuid() == 0 and os.path.exists("/dev/fuse") and shutil.which("ntfs-3g") and shutil.which("mkfs.ntfs") and run("losetup", "-f").returncode == 0


@unittest.skipUnless(ready(), "needs an administrator, ntfs-3g and a loop device")
class FromWindows(unittest.TestCase):
    def setUp(self):
        self.top = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.top)
        self.home, self.drive, self.image = self.top / "home", self.top / "drive", self.top / "windows.img"
        self.home.mkdir()
        self.drive.mkdir()
        os.environ.update(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / ".config"))
        loader = importlib.machinery.SourceFileLoader("from_windows", str(HERE / "overlay/usr/bin/vatayana-from-windows"))
        self.app = importlib.util.module_from_spec(importlib.util.spec_from_loader("from_windows", loader))
        loader.exec_module(self.app)
        with self.image.open("wb") as image:
            image.truncate(200000000)
        self.assertEqual(run("mkfs.ntfs", "-qFf", self.image).returncode, 0)
        self.mount("rw")
        self.anna = self.drive / "Users/Änne 王"
        self.big = os.urandom(5000000)
        self.make({"Documents/letter.txt": b"from Windows", "Documents/Größe/ß.txt": b"s", "Documents/" + "文" * 200 + ".txt": b"long",
                   "Pictures/北京/照片.jpg": self.big, "Desktop/desktop.ini": b"x", "Desktop/Word.lnk": b"x", "Desktop/note.txt": b"n",
                   "Music/m.mp3": b"m", "Videos/v.mp4": b"v", "Downloads/d.zip": b"d", "AppData/Roaming/secret": b"no", "Documents/online.docx": b"",
                   "OneDrive/kept/old.txt": b"old", "OneDrive/kept/online.txt": b""})
        for person in ("Public/Documents", "Default/Documents"):
            (self.drive / "Users" / person).mkdir(parents=True)
        self.reparse(self.anna / "Documents/online.docx", CLOUD["online"])
        self.reparse(self.anna / "OneDrive/kept/online.txt", CLOUD["online"])
        (self.anna / "OneDrive/Bilder").mkdir()
        self.reparse(self.anna / "OneDrive/Bilder", CLOUD["folder"])
        self.browsers()

    def mount(self, how):
        self.assertEqual(run("ntfs-3g", "-o", how, self.image, self.drive).returncode, 0)
        self.addCleanup(run, "umount", "-l", self.drive)

    def make(self, files):
        for name, inside in files.items():
            file = self.anna / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(inside)
            os.utime(file, (1500000000, 1500000000))

    @staticmethod
    def reparse(path, tag):
        inside = b"\1\0\0\0"
        os.setxattr(path, "system.ntfs_reparse_data", tag.to_bytes(4, "little") + len(inside).to_bytes(2, "little") + b"\0\0" + inside)

    def browsers(self):
        page = {"roots": {"bookmark_bar": {"type": "folder", "name": "Bar", "children": [
            {"type": "url", "name": "A & <B>", "url": "https://example.org/?a=1&b=\"2\""},
            {"type": "folder", "name": "新闻", "children": [{"type": "url", "name": "n", "url": "https://example.com/"}]}]}, "sync_transaction_version": "1"}}
        self.make({"AppData/Local/Microsoft/Edge/User Data/Default/Bookmarks": json.dumps(page).encode(),
                   "AppData/Local/Google/Chrome/User Data/Profile 1/Bookmarks": b"broken",
                   "AppData/Local/Google/Chrome/User Data/Default/Login Data": b"passwords"})
        profile = self.anna / "AppData/Roaming/Mozilla/Firefox/Profiles/x.default"
        profile.mkdir(parents=True)
        # Firefox was open when Windows stopped: the newest bookmark is still in the file beside it.
        with tempfile.TemporaryDirectory() as folder:
            base = sqlite3.connect(Path(folder, "places.sqlite"))
            base.executescript("""PRAGMA journal_mode=WAL; CREATE TABLE moz_places(id INTEGER PRIMARY KEY, url TEXT);
                CREATE TABLE moz_bookmarks(id INTEGER PRIMARY KEY, type INTEGER, fk INTEGER, parent INTEGER, position INTEGER, title TEXT, guid TEXT);
                INSERT INTO moz_places VALUES (1, 'https://firefox.example/'), (2, 'place:sort=8');
                INSERT INTO moz_bookmarks VALUES (1,2,NULL,0,0,'','root________'),(2,2,NULL,1,0,'menu','menu________'),(3,2,NULL,1,1,'tags','tags________'),
                    (4,1,1,2,0,'Fuchs','a'),(5,1,2,2,1,'often','b'),(6,2,NULL,3,0,'tag','c'),(7,1,1,6,0,NULL,'d');""")
            base.commit()
            for part in Path(folder).glob("places.sqlite*"):
                shutil.copyfile(part, profile / part.name)
            base.close()

    def read_only(self):
        self.assertEqual(run("umount", self.drive).returncode, 0)
        self.before = hashlib.sha256(self.image.read_bytes()).digest()
        self.mount("ro")
        return self.app.people_on(self.drive)

    def copy(self, person, stop_at=None):
        files, online, unreadable = self.app.look_over(person)
        job = self.app.Copying(person, files)
        if stop_at is not None:
            job.went_on.connect(lambda done: setattr(job, "stop", done >= stop_at))
        job.run()
        return job, online, unreadable

    def test_everything(self):
        (person,) = self.read_only()
        self.assertEqual(person.name, "Änne 王")
        (self.home / "Documents").mkdir()
        (self.home / "Documents/letter.txt").write_text("mine")
        job, online, unreadable = self.copy(person)
        self.assertEqual((online, unreadable, job.failed, job.full), (3, 0, [], False))
        self.assertEqual((self.home / "Documents/letter.txt").read_text(), "mine")
        self.assertEqual((self.home / "Documents/letter (from Windows).txt").read_text(), "from Windows")
        self.assertEqual((self.home / "Pictures/北京/照片.jpg").read_bytes(), self.big)
        self.assertEqual((self.home / "Pictures/北京/照片.jpg").stat().st_mtime, 1500000000)
        self.assertEqual((self.home / "Documents/OneDrive/kept/old.txt").read_text(), "old")
        self.assertEqual((self.home / "Desktop/note.txt").read_text(), "n")
        (long,) = (self.home / "Documents").glob("文*.txt")
        self.assertEqual(long.read_text(), "long")
        names = {file.name for file in self.home.rglob("*")}
        self.assertFalse(names & {"desktop.ini", "Word.lnk", "secret", "Login Data", "online.docx", ".vatayana-copying"}, names)
        # Again: nothing comes twice
        def everything():
            return {file: file.stat().st_mtime_ns for file in self.home.rglob("*") if file.is_file()}
        first = everything()
        self.copy(person)
        self.assertEqual(everything(), first)
        # Not one byte of the Windows drive has changed
        self.assertEqual(run("umount", self.drive).returncode, 0)
        self.assertEqual(hashlib.sha256(self.image.read_bytes()).digest(), self.before)

    def test_bookmarks(self):
        (person,) = self.read_only()
        job, _online, _unreadable = self.copy(person)
        self.assertEqual(job.marks, 3)
        links, folders = [], []

        class Page(HTMLParser):
            tag = ""

            def handle_starttag(self, tag, attrs):
                self.tag = tag
                if tag == "a":
                    links.append([dict(attrs)["href"], ""])

            def handle_data(self, text):
                if self.tag == "a" and text.strip():
                    links[-1][1] += text.strip("\n")
                if self.tag == "h3" and text.strip():
                    folders.append(text)
        text = (self.home / "Documents/Bookmarks from Windows.html").read_text()
        Page().feed(text)
        self.assertEqual(links, [['https://example.org/?a=1&b="2"', "A & <B>"], ["https://example.com/", "n"], ["https://firefox.example/", "Fuchs"]])
        self.assertEqual(folders, ["Edge", "Bar", "新闻", "Firefox", "menu"])
        self.assertEqual(text.count("<DL><p>"), text.count("</DL><p>"))

    def test_stopped_and_started_again(self):
        (person,) = self.read_only()
        job, *_rest = self.copy(person, stop_at=1)
        self.assertTrue(job.stop)
        self.assertFalse(list(self.home.rglob(".vatayana-copying*")))
        self.copy(person)
        self.assertEqual((self.home / "Pictures/北京/照片.jpg").read_bytes(), self.big)
        self.assertFalse(list(self.home.rglob("*(from Windows)*")))

    def test_full(self):
        (person,) = self.read_only()
        self.assertEqual(run("mount", "-t", "tmpfs", "-o", "size=3m", "none", self.home).returncode, 0)
        self.addCleanup(run, "umount", "-l", self.home)
        job, *_rest = self.copy(person)
        self.assertTrue(job.full)
        self.assertFalse(list(self.home.rglob(".vatayana-copying*")) + list(self.home.rglob("照片.jpg")))

    def test_locked(self):
        """A drive locked by Windows is explained, and has no button."""
        from PyQt6.QtWidgets import QApplication, QPushButton
        app = QApplication.instance() or QApplication([])
        drive = {"path": "/dev/none", "fstype": "BitLocker", "label": None, "size": 1e11, "mountpoint": None}
        self.app.windows_drives = lambda: [drive]
        window = self.app.FromWindows()
        self.assertEqual(window.shown.findChildren(QPushButton), [])
        drive["fstype"] = "ntfs"
        window.choose_drive()
        self.assertEqual(len(window.shown.findChildren(QPushButton)), 1)
        app.processEvents()


if __name__ == "__main__":
    unittest.main()
