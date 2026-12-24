#!/usr/bin/python3
"""Run in a disposable system: python3 tools/test-odd-input.py -v

Strange names, drives that are pulled out, and windows closed at a bad moment. An app that doesn't expect them just
disappears from the screen, so each test runs the real app, without a screen.
"""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["LANGUAGE"] = "en"
sys.path.insert(0, str(HERE / "overlay/usr/share/vatayana"))

from PyQt6.QtCore import QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel, QMessageBox  # noqa: E402

app = QApplication([])
YES, NO = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No


class OddInput(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        changed = patch.dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / ".config"), XDG_CACHE_HOME=str(self.home / ".cache"),
                             XDG_RUNTIME_DIR=str(self.home))
        changed.start()
        self.addCleanup(changed.stop)
        self.told, self.answer = [], YES
        for kind in ("information", "warning", "question"):
            box = patch.object(QMessageBox, kind, lambda *said, **_more: (self.told.append(said[2]), self.answer)[1])
            box.start()
            self.addCleanup(box.stop)

    @staticmethod
    def load(name):
        loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(HERE / f"overlay/usr/bin/vatayana-{name}"))
        module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
        loader.exec_module(module)
        return module

    # Encryption

    def test_closed_while_a_recovery_key_is_made(self):
        """The older key is gone by then, so the new one must be seen."""
        it, key, seen = self.load("encryption"), " ".join(["123456"] * 8), []

        def helper(*_lines, how):
            time.sleep(.6)
            return subprocess.CompletedProcess([], 0, key + "\n", "")

        def look(box):
            seen.extend(label.text() for label in box.findChildren(QLabel))
            return 1
        with patch.object(it, "helper", helper), patch.object(it, "encrypted", lambda: True), patch.object(it.Key, "exec", look), \
                patch.object(it.QInputDialog, "getText", lambda *_: ("password", True)):
            window = it.Encryption()
            window.show()
            QTimer.singleShot(200, window.close)
            window.recover()
            self.assertTrue(window.isVisible())
            self.assertTrue(any(text.startswith("123456") for text in seen))
            window.close()
            self.assertFalse(window.isVisible())

    def test_a_computer_without_a_name(self):
        it, read = self.load("encryption"), Path.read_text

        def gone(path, *how, **more):
            if str(path) == "/etc/hostname":
                raise FileNotFoundError(path)
            return read(path, *how, **more)
        with patch.object(Path, "read_text", gone):
            self.assertIn("123456", it.Key(None, " ".join(["123456"] * 8)).text)

    # Files from Windows

    def copy(self, it, person):
        job = it.Copying(person, it.look_over(person)[0])
        job.run()
        return job

    def person(self, files):
        for name, text in files.items():
            file = self.home / "Users/ann" / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text)
        return self.home / "Users/ann"

    def test_half_a_picture_in_a_bookmark(self):
        """Chrome's file can hold half an emoji, where a long title was cut off."""
        ann = self.person({"Documents/a.txt": "a", "AppData/Local/Google/Chrome/User Data/Default/Bookmarks": json.dumps(
            {"roots": {"bar": {"type": "folder", "children": [{"type": "url", "name": "cut \ud83d", "url": "https://a.example/"}]}}})})
        job = self.copy(self.load("from-windows"), ann)
        self.assertEqual((job.copied, job.marks, job.failed), (1, 1, []))
        self.assertIn("cut ?", (self.home / "Documents/Bookmarks from Windows.html").read_text())

    @unittest.skipUnless(os.path.exists("/dev/fuse") and shutil.which("rclone") and os.getuid() == 0, "needs an administrator, FUSE and rclone")
    def test_a_folder_that_cannot_link(self):
        """Someone's Documents can be on a drive shared with Windows. rclone stands in for one: it can't link files either."""
        real, there = self.home / "real", self.home / "Documents"
        real.mkdir()
        there.mkdir()
        self.mount(["rclone", "mount", str(real), str(there), "--vfs-cache-mode", "full", "--vfs-write-back", "0s"], there)
        (there / "a.txt").write_text("mine")
        ann = self.person({"Documents/a.txt": "from Windows", "Documents/b.txt": "b"})
        it = self.load("from-windows")
        with self.assertRaises(OSError):
            os.link(there / "a.txt", there / "c.txt")
        for _again in range(2):
            job = self.copy(it, ann)
            self.assertEqual((job.copied, job.failed), (2, []))
            self.assertEqual({file.name: file.read_text() for file in there.iterdir()},
                             {"a.txt": "mine", "a (from Windows).txt": "from Windows", "b.txt": "b"})

    def test_carrying_on_with_little_room(self):
        """What was copied before it was stopped takes no more room."""
        it = self.load("from-windows")
        ann = self.person({"Documents/a.txt": "a" * 900, "Documents/b.txt": "b" * 100})
        os.utime(ann / "Documents/a.txt", (1500000000, 1500000000))
        (self.home / "Documents").mkdir()
        shutil.copy2(ann / "Documents/a.txt", self.home / "Documents/a.txt")
        window, asked = it.FromWindows(), []
        self.addCleanup(window.close)
        for free, enough in ((it.SPARE + 500, True), (it.SPARE + 50, False)):
            self.told.clear()
            with patch.object(it.shutil, "disk_usage", lambda _place, free=free: shutil._ntuple_diskusage(0, 0, free)), \
                    patch.object(QMessageBox, "exec", lambda _box: asked.append(1)):
                window.ask(ann)
            self.assertEqual((len(asked), len(self.told)), (1, 0 if enough else 1))

    # Sign-in options

    def test_a_pin_on_a_full_disk(self):
        it = self.load("sign-in")
        window = it.SignIn()
        for said, told in (("Traceback\n  File\nOSError: No space left", "Something unexpected went wrong."), ("That PIN is too easy to guess.\n",) * 2):
            with patch.object(it.subprocess, "run", lambda *_a, said=said, **_k: subprocess.CompletedProcess([], 1, "", said)):
                window.send("1379")
            self.assertEqual(self.told.pop(), told.strip())

    # Office on this computer

    def test_office_that_was_set_up_before(self):
        """Vatayana 2.0 had no office-box. Its password is asked once, and the Windows that's there is kept."""
        self.person({})
        config = self.home / ".config/winapps"
        config.mkdir(parents=True)
        for name in ("vatayana-started", "vatayana-ready", "password", "winapps.conf"):
            (config / name).write_text("# Made by Vatayana's local Office setup.\n")
        with patch.object(Path, "home", lambda: self.home):
            it = self.load("local-office")
        it.OWNER, asked = self.home / "owner", []

        def helper(*command, **_more):
            asked.append(" ".join(str(part).removeprefix("/usr/libexec/vatayana/") for part in command[1:]))
            if "install-winapps-tools" in str(command[1]):
                it.OWNER.write_text(f"{os.getuid()}\n")
            return subprocess.CompletedProcess(command, 0, "", "")
        read = Path.read_text

        def words(path, *how, **more):          # the entries for the Start menu aren't installed where this runs
            return read(HERE / f"overlay{path}" if str(path).startswith("/usr/share/applications/") else path, *how, **more)
        with patch.object(it, "run", helper), patch.object(it.Path, "read_text", words):
            window = it.Window()
            self.addCleanup(window.close)
            window.job.wait()
            app.processEvents()
            self.assertEqual(asked[:2], ["install-winapps-tools", "office-box finish"])
            self.assertEqual(window.windowTitle(), "Office on this computer")
            self.assertTrue(any(label.text() == "Office is installed" for label in window.pages.currentWidget().findChildren(QLabel)))
            asked.clear()
            it.Window()                             # the next time nothing is asked
            self.assertEqual(asked, [])
            window.remove()
            self.assertEqual(asked, ["office-box remove"])
            self.assertFalse(it.STARTED.exists() or it.CONF.exists() or it.DATA.exists())

    # Backup

    def test_a_name_from_an_old_computer(self):
        """Files unpacked from an old zip can have names that aren't in today's writing."""
        it = self.load("backup")
        Path(os.fsdecode(os.fsencode(self.home) + b"/caf\xe9.zip")).write_bytes(b"x" * 1000)
        with patch.object(it, "HOME", self.home):
            self.assertGreaterEqual(it.needed([self.home]), 1000)

    def test_a_drive_that_breaks(self):
        it = self.load("backup")
        for problem in (OSError(5, "Input/output error"), it.Problem("the drive")):
            def fail(*_, problem=problem):
                raise problem
            with patch.object(it, "opened", fail), patch.object(it, "our_drive", lambda: {"path": "/x"}):
                window = it.Backup()
                for press in (window.get_back, lambda window=window: window.do(lambda: it.back_up_now({}), "done")):
                    self.told.clear()
                    press()
                    self.assertEqual(self.told, ["the drive" if isinstance(problem, it.Problem) else
                                                 "The drive couldn't be opened. Unplug it, plug it in again and try once more."])

    def test_a_drives_name(self):
        """It's shown as it is, and kept as it is."""
        import vatayana_ui as ui
        name = "<u>MY</u> <b>DISK</b>, 64 GB"
        label = ui.heading(name)
        label.setWordWrap(False)
        self.assertGreaterEqual(label.sizeHint().width(), label.fontMetrics().horizontalAdvance(name))
        ui.save("testrc", "Group", "Drive", "-DISK, 64 GB")
        self.assertEqual(ui.setting("testrc", "Group", "Drive"), "-DISK, 64 GB")

    # OneDrive

    def mount(self, command, folder):
        job = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(job.wait)
        self.addCleanup(subprocess.run, ["fusermount3", "-uzq", str(folder)])
        until = time.monotonic() + 20
        while not os.path.ismount(folder) and time.monotonic() < until:
            time.sleep(.1)
        self.assertTrue(os.path.ismount(folder))

    @unittest.skipUnless(os.path.exists("/dev/fuse") and shutil.which("rclone") and os.getuid() == 0, "needs an administrator, FUSE and rclone")
    def test_disconnected_before_all_was_sent(self):
        """Nothing is lost without a word, and nothing of one account ever reaches another."""
        it, folder = self.load("onedrive"), self.home / "OneDrive"
        folder.mkdir()
        run = it.run
        exec_start = next(line for line in (HERE / "overlay/usr/lib/systemd/user/vatayana-onedrive.service").read_text().splitlines()
                          if line.startswith("ExecStart=")).removeprefix("ExecStart=").replace("%h", str(self.home)).split()

        def service(*command, **more):          # stands in for systemd
            if command[0] != "systemctl":
                return run(*command, **more)
            if "enable" in command:
                self.mount(exec_start, folder)
            elif "disable" in command:
                subprocess.run(["fusermount3", "-u", str(folder)], check=True)
                time.sleep(.5)
            return subprocess.CompletedProcess(command, 0, "active", "")

        def account(name):                      # a folder stands in for Microsoft
            (self.home / name).mkdir(exist_ok=True)
            secret = run("rclone", "obscure", "x").stdout.strip()
            self.assertEqual(run("rclone", "config", "create", "vatayana-onedrive", "crypt", "remote", str(self.home / name),
                                 "filename_encryption", "off", "directory_name_encryption", "false", "password", secret).returncode, 0)
            self.mount(exec_start, folder)
        with patch.object(it, "run", service):
            window = it.OneDrive()
            account("ann")
            (folder / "thesis.txt").write_text("important")
            self.answer = NO
            window.disconnect_drive()
            self.assertIn("1 files you changed haven't been sent", self.told[-1])
            self.assertTrue(it.connected() and os.path.ismount(folder))
            self.assertFalse(it.switch_off())           # changed after the question
            self.assertTrue(it.connected() and os.path.ismount(folder))
            until = time.monotonic() + 30
            while it.unsent() and time.monotonic() < until:
                time.sleep(.5)
            self.assertEqual([file.name for file in (self.home / "ann").iterdir()], ["thesis.txt.bin"])
            (folder / "last.txt").write_text("too late")
            self.answer = YES
            window.disconnect_drive()
            self.assertFalse(it.connected() or folder.exists())
            folder.mkdir()
            account("ben")
            time.sleep(8)                               # it sends what's waiting after five seconds
            self.assertEqual(list((self.home / "ben").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
