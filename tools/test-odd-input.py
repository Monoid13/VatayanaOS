#!/usr/bin/python3
"""Run in a disposable system: python3 tools/test-odd-input.py -v

Strange names, drives that are pulled out, and windows closed at a bad moment. An app that doesn't expect them just
disappears from the screen, so each test runs the real app, without a screen.
"""
import base64
import http.client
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
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["LANGUAGE"] = "en"
sys.path.insert(0, str(HERE / "overlay/usr/share/vatayana"))

from PyQt6.QtCore import QTimer  # noqa: E402
from PyQt6.QtGui import QImage  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel, QMessageBox, QScrollArea  # noqa: E402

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

    # Every window

    def test_the_size_of_a_window(self):
        """As large as the last time, but never larger than the screen. On a short one, the picture at the top makes room."""
        import vatayana_ui
        import vatayana_world
        from PyQt6.QtCore import QRect
        it = self.load("updates")

        class Screen:
            room = QRect(0, 0, 1366, 768)

            def availableGeometry(self):
                return self.room

        def opened():
            window = it.Updates()
            window.screen = Screen
            window.closeEvent = lambda _event: None
            vatayana_ui.show(window, "updates")
            app.processEvents()
            return window
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.home / "state")), patch.object(it.subprocess, "run", return_value=SimpleNamespace(stdout="", returncode=1)):
            window = opened()
            self.assertEqual((window.width(), window.height()), (680, 540))
            self.assertEqual(window.findChild(vatayana_world.Band).height(), vatayana_world.BAND)
            window.resize(800, 640)
            app.aboutToQuit.emit()
            app.aboutToQuit.disconnect()
            window.close()
            self.assertEqual((opened().width(), opened().height()), (800, 640))
            app.aboutToQuit.disconnect()
            Screen.room = QRect(0, 0, 683, 384)             # a small laptop at 200%
            window = opened()
            self.assertEqual((window.width(), window.height()), (663, 294))
            self.assertEqual(window.findChild(vatayana_world.Band).height(), vatayana_world.LOW)
            app.aboutToQuit.disconnect()
            (self.home / "state/vatayana-windows").write_text("[General]\nupdates=axb\n")
            Screen.room = QRect(0, 0, 1366, 768)
            self.assertEqual(opened().width(), 680)
            app.aboutToQuit.disconnect()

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

    def test_import_matching_times(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/work.txt": "new"})
        here = self.home / "Documents"
        here.mkdir()
        (here / "work.txt").write_text("old")
        for path in (ann / "Documents/work.txt", here / "work.txt"):
            os.utime(path, (1500000000, 1500000000))
        for _ in range(2):
            self.copy(it, ann)
        self.assertEqual(sorted(f.read_text() for f in here.iterdir()), ["new", "old"])

    def test_import_keeps_temporary_names(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/item": "new"})
        here = self.home / "Documents"
        here.mkdir()
        (here / ".vatayana-copying").write_text("mine")
        self.copy(it, ann)
        self.assertEqual((here / ".vatayana-copying").read_text(), "mine")
        self.assertEqual((here / "item").read_text(), "new")
        (here / "made here").touch()            # it may be read by the same people as any other file
        self.assertEqual((here / "item").stat().st_mode, (here / "made here").stat().st_mode)

    def test_import_missing_optional_folders(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/work.txt": "new"})
        files, online, unreadable = it.look_over(ann)
        self.assertEqual((len(files), online, unreadable), (1, 0, 0))

    def test_import_empty_firefox_profile(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/work.txt": "new"})
        profile = ann / "AppData/Roaming/Mozilla/Firefox/Profiles/empty"
        profile.mkdir(parents=True)
        with it.sqlite3.connect(profile / "places.sqlite") as db:
            db.executescript("CREATE TABLE moz_bookmarks(id,parent,type,title,fk,guid,position); CREATE TABLE moz_places(id,url);")
        db.close()
        self.assertEqual(self.copy(it, ann).copied, 1)

    def test_import_bookmark_name(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/work.txt": "new"})
        (self.home / "Documents").mkdir()
        (self.home / "Documents/Bookmarks from Windows.html").write_text("old")
        with patch.object(it, "bookmarks", return_value=([("News", "https://example.org")], 1)):
            job = self.copy(it, ann)
        self.assertEqual(job.bookmark_name, "Bookmarks from Windows (from Windows).html")
        self.assertIn("News", (self.home / "Documents" / job.bookmark_name).read_text())

    def test_import_bad_bookmark_values(self):
        items = [{"type": "url", "name": 42, "url": []}, {"type": "url", "name": None, "url": "https://a.example/"}]
        ann = self.person({"Documents/a.txt": "a", "AppData/Local/Google/Chrome/User Data/Default/Bookmarks": json.dumps(
            {"roots": {"bar": {"type": "folder", "children": items}}})})
        job = self.copy(self.load("from-windows"), ann)
        self.assertEqual((job.copied, job.marks), (1, 1))
        self.assertIn("https://a.example/", (self.home / "Documents" / job.bookmark_name).read_text())

    def test_import_without_links(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/item": "new"})
        with patch.object(it.os, "link", side_effect=OSError("no hard links")):
            self.assertEqual(self.copy(it, ann).copied, 1)
        self.assertEqual((self.home / "Documents/item").read_text(), "new")

    def test_import_file_appears_while_copying(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/item": "new"})

        def arrived(part, wanted):
            wanted.write_text("mine")
            raise FileExistsError(wanted)
        with patch.object(it.os, "link", arrived):
            self.assertEqual(self.copy(it, ann).failed, ["Documents/item"])
        self.assertEqual([path.read_text() for path in (self.home / "Documents").iterdir()], ["mine"])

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

    def test_import_comparison_can_be_stopped(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/a.txt": "x" * (3 << 20)})
        here = self.home / "Documents"
        here.mkdir()
        shutil.copy2(ann / "Documents/a.txt", here)
        with patch.object(it, "free_name", side_effect=AssertionError("unnecessary comparison")), \
                patch.object(it.shutil, "disk_usage", return_value=shutil._ntuple_diskusage(0, 0, it.SPARE + (4 << 20))):
            window = it.FromWindows()
            self.addCleanup(window.close)
            window.ask(ann)
        self.assertIsNone(it.copy(ann / "Documents/a.txt", here / "a.txt", lambda: True))
        self.assertEqual(list(here.iterdir()), [here / "a.txt"])

    def test_carrying_on_with_little_room(self):
        """What was copied before it was stopped takes no more room."""
        it = self.load("from-windows")
        ann = self.person({"Documents/a.txt": "a" * 900, "Documents/b.txt": "b" * 100})
        os.utime(ann / "Documents/a.txt", (1500000000, 1500000000))
        (self.home / "Documents").mkdir()
        shutil.copy2(ann / "Documents/a.txt", self.home / "Documents/a.txt")
        window = it.FromWindows()
        self.addCleanup(window.close)
        for free, enough in ((it.SPARE + 500, True), (it.SPARE + 50, False)):
            with patch.object(it.shutil, "disk_usage", lambda _place, free=free: shutil._ntuple_diskusage(0, 0, free)):
                window.ask(ann)
            self.assertEqual(window.go.isEnabled(), enough)

    def test_only_some_folders(self):
        """What isn't ticked needs no room and isn't copied."""
        it = self.load("from-windows")
        ann = self.person({"Documents/a.txt": "a" * 100, "Pictures/big.jpg": "b" * 5000, "OneDrive - Work/c.txt": "c",
                           "AppData/Local/Google/Chrome/User Data/Default/Bookmarks": json.dumps(
                               {"roots": {"bar": {"type": "folder", "children": [{"type": "url", "name": "n", "url": "https://a.example/"}]}}})})
        window = it.FromWindows()
        self.addCleanup(window.close)
        with patch.object(it.shutil, "disk_usage", return_value=shutil._ntuple_diskusage(0, 0, it.SPARE + 1000)), \
                patch.object(it, "on_taskbar", lambda *_: None):
            window.ask(ann)
            self.assertEqual(list(window.ticks), ["Documents", "Pictures", "OneDrive - Work", None])
            self.assertFalse(window.go.isEnabled())
            window.ticks["Pictures"].setChecked(False)
            window.ticks[None].setChecked(False)
            self.assertTrue(window.go.isEnabled())
            window.go.click()
            self.assertEqual((window.job.total, len(window.job.files)), (101, 2))
            until = time.monotonic() + 20
            while window.job and time.monotonic() < until:
                app.processEvents()
        self.assertIsNone(window.job)
        self.assertEqual(sorted(str(file.relative_to(self.home)) for file in self.home.rglob("*.*") if file.is_file() and "Users" not in file.parts
                                and not file.name.startswith(".")), ["Documents/OneDrive - Work/c.txt", "Documents/a.txt"])
        window.ask(ann)
        for tick in window.ticks.values():
            tick.setChecked(False)
        self.assertFalse(window.go.isEnabled())             # nothing chosen, nothing to do

    def test_how_far_it_is(self):
        """Files that are here already count as done, but not for how long the rest takes."""
        it = self.load("from-windows")
        ann = self.person({"Documents/a.txt": "a" * 3000, "Documents/b.txt": "b" * 1000})
        self.copy(it, ann)
        (self.home / "Documents/b.txt").unlink()
        job = self.copy(it, ann)
        self.assertEqual((job.number, job.done, job.skipped, job.total), (2, 4000, 3000, 4000))

    def test_somebody_without_files(self):
        it = self.load("from-windows")
        ann = self.person({"Documents/desktop.ini": "x"})
        window = it.FromWindows()
        self.addCleanup(window.close)
        window.ask(ann)
        self.assertIn("There's nothing to copy here.", [label.text() for label in window.shown.findChildren(QLabel)])

    def test_copying_in_two_windows(self):
        """Both would use the same name for the file they're halfway through, and one could end up with the other's contents."""
        ann, it = self.person({"Documents/a.txt": "a"}), self.load("from-windows")
        first, second, third = it.FromWindows(), it.FromWindows(), it.FromWindows()
        lock = self.home / ".vatayana-from-windows"
        lock.write_text("keep")
        files = it.look_over(ann)[0]
        with patch.object(it.Copying, "start", lambda _job: None):
            first.copy(ann, files, 0, 0)
            second.copy(ann, files, 0, 0)
            self.assertIsNone(second.job)
            self.assertTrue(second.only.closed)
            self.assertEqual(lock.read_text(), "keep")
            self.assertEqual(len(self.told), 1)
            first.finished(0, 0)
            third.copy(ann, files, 0, 0)
            self.assertIsNotNone(third.job)
            third.finished(0, 0)

    def test_a_name_that_is_not_proper_text(self):
        """Windows allows half an emoji in a file's name, and older drives have names in another writing."""
        ann = self.person({"Documents/a.txt": "a"})
        names = [os.fsencode(ann / "Documents") + b"/" + name for name in (b"caf\xe9.txt", b"cut \xed\xa0\xbd.txt", b"\xe9" * 100 + b".txt")]
        for name in names:
            Path(os.fsdecode(name)).write_text("b")
        it = self.load("from-windows")
        window = it.FromWindows()
        self.addCleanup(window.close)
        window.ask(ann)
        self.assertTrue(window.go.isEnabled())
        window.show_page(it.words(os.fsdecode(names[0])))           # as in the list of what couldn't be read
        for _again in range(2):
            job = self.copy(it, ann)
            self.assertEqual((job.copied, job.failed), (4, []))
            self.assertEqual({os.path.basename(name) for name in names} | {b"a.txt"}, set(os.listdir(os.fsencode(self.home / "Documents"))))

    # Sign-in options

    def test_a_pin_that_was_not_saved(self):
        """126 means the question for the password was closed. Anything else must be said."""
        it = self.load("sign-in")
        window = it.SignIn()
        for code, told in ((126, []), (127, ["Something unexpected went wrong."])):
            with patch.object(it.subprocess, "run", lambda *_a, code=code, **_k: subprocess.CompletedProcess([], code, "", "Error executing command\n\nNot authorized\n")):
                window.send("1379")
            self.assertEqual(self.told, told)

    def test_a_pin_on_a_full_disk(self):
        it = self.load("sign-in")
        window = it.SignIn()
        for said, told in (("Traceback\n  File\nOSError: No space left", "Something unexpected went wrong."), ("That PIN is too easy to guess.\n",) * 2):
            with patch.object(it.subprocess, "run", lambda *_a, said=said, **_k: subprocess.CompletedProcess([], 1, "", said)):
                window.send("1379")
            self.assertEqual(self.told.pop(), told.strip())

    def test_what_is_said_about_a_pin(self):
        """Whether there's one, and what's wrong with a new one before the password is asked for."""
        import ast
        it = self.load("sign-in")
        helper = ast.parse((HERE / "overlay/usr/libexec/vatayana/set-pin").read_text())
        real = {}
        exec(compile(ast.Module([x for x in helper.body if getattr(x, "name", "") == "easy"], []), "set-pin", "exec"), real)
        for pin in (*(f"{x:04}" for x in range(10000)), "112233", "123321", "121212", "121213", "98765432"):
            self.assertEqual(it.easy(pin), real["easy"](pin), pin)
        for state, shown, button, remove in (("set", "You have a PIN. To change it, type a new one.", "Change PIN", True), ("none", "You don't have a PIN yet.", "Save PIN", False),
                                             ("", "", "Save PIN", True), ("off", "Your PIN is switched off after too many wrong tries. Type a new one, or sign in with your password.", "Change PIN", True)):
            with patch.object(it, "pin_now", lambda state=state: state):
                window = it.SignIn()
                window.show()
                until = time.time() + 5
                while time.time() < until and window.now.text() != shown:
                    app.processEvents()
                    time.sleep(.01)
                app.processEvents()
            self.assertEqual((window.now.text(), window.save_button.text(), window.remove.isVisible()), (shown, button, remove))
        asked = []
        with patch.object(it.SignIn, "send", lambda _self, pin: asked.append(pin)):
            for pin, again, hint, told in (("13", "", "", "A PIN is 4 to 12 digits."), ("1379", "13", "", "The two PINs aren't the same."), ("1379", "14", "The two PINs aren't the same.", None),
                                           ("1234", "", "That PIN is too easy to guess.", None), ("1379", "1379", "", "")):
                window.pin.setText(pin)
                window.again.setText(again)
                self.assertEqual(window.hint.text(), hint, (pin, again))
                window.save()
                if told is not None:
                    self.assertEqual(self.told[-1:] if told else asked, [told] if told else ["1379"])
        self.assertEqual(asked, ["1379"])
        window.look.setChecked(True)
        self.assertEqual({x.echoMode() for x in (window.pin, window.again)}, {it.QLineEdit.EchoMode.Normal})
        window.look.setChecked(False)
        self.assertEqual({x.echoMode() for x in (window.pin, window.again)}, {it.QLineEdit.EchoMode.Password})
        # Nobody answers, or something from before this question was known.
        with patch.object(it.socket, "socket", side_effect=OSError):
            self.assertEqual(it.pin_now(), "")

    # Updates

    def test_updating_that_does_not_begin(self):
        it = self.load("updates")
        helpers = self.home / "bin"
        helpers.mkdir()
        nothing = lambda *_a, **_k: subprocess.CompletedProcess([], 1, "", "")  # noqa: E731
        with patch.object(it.subprocess, "run", nothing), patch.object(it.Updates, "tell_why", lambda _window: None), \
                patch.dict(os.environ, PATH=f"{helpers}:{os.environ['PATH']}"):
            window = it.Updates()
            self.addCleanup(window.close)
            for code, told in ((126, 0), (1, 1), (127, 2)):             # 126: they closed the question for the password
                (helpers / "pkexec").write_text(f"#!/bin/sh\nexit {code}\n")
                (helpers / "pkexec").chmod(0o755)
                window.begin()
                self.assertTrue(window.job.waitForFinished(10000))
                app.processEvents()
                self.assertEqual(len(self.told), told, code)
                self.assertTrue(window.go.isEnabled())

    def test_what_is_waiting(self):
        it = self.load("updates")
        found, fixes, size = it.waiting_ones(
            "Inst tar [1.35-3] (1.35-4 Ubuntu:26.04/resolute-updates, Ubuntu:26.04/resolute-security [amd64])\n"
            "Inst libdrm2:i386 [2.4] (2.5 Ubuntu:26.04/resolute-updates [i386]) []\n"
            "Inst linux-image-7.0.0-9-generic (7.0.0-9.9 Ubuntu:26.04/resolute-updates [amd64])\nInst odd\n"
            "'http://a.example/tar.deb' tar.deb 1500 SHA256:0\n'http://a.example/x.deb' x.deb 500 SHA256:0\n'broken\n")
        self.assertEqual(found, [("tar", "1.35-3", "1.35-4"), ("libdrm2", "2.4", "2.5"), ("linux-image-7.0.0-9-generic", "", "7.0.0-9.9")])
        self.assertEqual((fixes, size), ({"tar"}, 2000))
        self.assertEqual(it.waiting_ones(""), ([], set(), 0))

    def test_update_history(self):
        """apt's own notes, some of them packed, one cut off; an app from Flathub; and Vatayana."""
        import gzip
        it, logs, flatpaks, before = self.load("updates"), self.home / "apt", self.home / "flatpak", self.home / "previous"
        logs.mkdir()
        before.mkdir()
        entry = "\nStart-Date: {}  10:00:00\nCommandline: x\n{}\nEnd-Date: {}  10:00:09\n"
        (logs / "history.log").write_text(
            entry.format("2026-12-24", "Upgrade: one:amd64 (1, 2), one-tools:amd64 (1, 2), other:i386 (5:3, 5:4)\nInstall: new-kernel:amd64 (9, automatic)", "2026-12-24")
            + entry.format("2026-12-24", "Install: game:amd64 (1)", "2026-12-24") + "\nStart-Date: 2026-12-25  1")
        (logs / "history.log.1.gz").write_bytes(gzip.compress(entry.format("2026-11-02", "Upgrade: one:amd64 (0.9, 1)", "2026-11-02").encode()))
        (logs / "history.log.2.gz").write_bytes(b"\x1f\x8bbroken")
        app_folder = flatpaks / "app/org.example.App/current"
        app_folder.mkdir(parents=True)
        (app_folder / "active").symlink_to("abc")
        (flatpaks / "app/org.example.Gone").mkdir()
        (flatpaks / "exports/share/applications").mkdir(parents=True)
        (flatpaks / "exports/share/applications/org.example.App.desktop").write_text("[Desktop Entry]\nName=Example\nName[de]=Beispiel\n")
        noon = time.mktime((2026, 12, 23, 12, 0, 0, 0, 0, -1))
        os.utime(app_folder / "active", (noon, noon), follow_symlinks=False)
        os.utime(before, (noon, noon))
        said = "one\tone\tthe first thing\none-tools\tone\ttools for it\nother\tother\tAnother thing\nbad line\n"
        with patch.multiple(it, LOGS=logs, FLATPAKS=flatpaks, BEFORE=before, version=lambda: "2.1"), \
                patch.object(it.subprocess, "run", return_value=SimpleNamespace(stdout=said, returncode=0)):
            days = it.history()
            self.assertEqual({str(day): lines for day, lines in days.items()}, {
                "2026-12-24": [("Another thing", "5:3", "5:4"), ("New-kernel", "", "9"), ("The first thing", "1", "2")],
                "2026-12-23": [("Vatayana 2.1", "", ""), ("Example", "", "")], "2026-11-02": [("The first thing", "0.9", "1")]})
            self.assertEqual(list(map(str, days)), ["2026-12-24", "2026-12-23", "2026-11-02"])
            window = it.Updates()
            self.addCleanup(window.close)
            window.show_history()
            window.show_history()                               # again: the older page goes
            self.assertEqual(window.stack.count(), 2)
        with patch.multiple(it, LOGS=self.home / "none", FLATPAKS=self.home / "none", BEFORE=self.home / "none"):
            self.assertEqual(it.history(), {})
            window.show_history()
            self.assertIn("Nothing has been updated yet.", [label.text() for label in window.stack.currentWidget().findChildren(QLabel)])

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

    def test_office_that_was_half_installed_before(self):
        """Begun by Vatayana 2.0: Windows still says in the person's own folder that it's done."""
        config, shared = self.home / ".config/winapps", self.home / ".local/share/vatayana-local-office/shared"
        for folder in (config, shared):
            folder.mkdir(parents=True)
        (config / "vatayana-started").touch()
        with patch.object(Path, "home", lambda: self.home):
            it = self.load("local-office")
        for old, new, installed in (("done \r\n", "", True), ("windows", "done", True), ("failed", "", False), ("failed", "done", True)):
            (shared / "status").write_text(old)
            (self.home / "status").write_text(new)
            with patch.object(it, "STATUS", self.home / "status"), patch.object(it, "answers", lambda: True), patch.object(it, "box", self.fail):
                job = it.Setup()
                job.stop.set()                      # one look is enough
                if installed:
                    self.assertTrue(job.wait_for_office(), old)
                else:
                    self.assertRaises(it.Trouble, job.wait_for_office)

    def test_looking_at_office_asks_for_no_password(self):
        it = self.load("local-office")
        status = self.home / "status"
        with patch.object(it, "STATUS", status), patch.object(it, "SHARED", self.home / "none"), patch.object(it, "box", self.fail):
            for said, heard in ((b"done \r\n", "done"), (b"windows", "windows"), (b"", ""), (b"\x1b]0;x\x07 done\xff" * 999, ""), (b" " * 100 + b"done", "")):
                status.write_bytes(said)
                self.assertEqual(it.said_last(), heard)
            status.unlink()
            self.assertEqual(it.said_last(), "")
            (self.home / "elsewhere").write_text("done")
            status.symlink_to(self.home / "elsewhere")
            self.assertEqual(it.said_last(), "")
            status.unlink()
            os.mkfifo(status)
            self.assertEqual(it.said_last(), "")
            with patch.object(it, "answers", lambda: False), patch.object(it, "_", lambda text: text):
                job = it.Setup()
                with patch.object(job.stop, "wait", lambda _seconds: False), self.assertRaisesRegex(it.Trouble, "Save a report"):
                    job.wait_for_office()

    def test_no_password_typed_for_office(self):
        it = self.load("local-office")
        for code, said in ((126, "needs your password"), (127, "needs your password"), (1, "couldn't be started")):
            with patch.object(it, "box", lambda *_a, code=code, **_k: subprocess.CompletedProcess([], code, "", "x")), self.assertRaisesRegex(it.Trouble, said):
                it.must("start")

    def test_office_that_does_not_do_as_told(self):
        it = self.load("local-office")
        window = it.Window()
        self.addCleanup(window.close)
        for code, told in ((0, 1), (126, 1), (1, 2)):               # the first one is the question
            self.told.clear()
            with patch.object(it, "box", lambda *_a, code=code, **_k: subprocess.CompletedProcess([], code, "", "docker: no")):
                window.turn_off()
            self.assertEqual(len(self.told), told, code)
            self.assertIsNone(QApplication.overrideCursor())
        self.told.clear()
        with patch.object(it, "report", lambda: open("/dev/full/x", "w")):
            window.save_report()
        self.assertEqual(len(self.told), 1)
        self.assertIsNone(QApplication.overrideCursor())

    def test_programs_from_windows(self):
        """What that Windows says about its programs isn't trusted: it ends up in files that start something."""
        it = self.load("local-office")
        picture = it.QImage(8, 8, it.QImage.Format.Format_ARGB32)
        picture.fill(0xff00ff00)
        picture.save(str(self.home / "x.png"))
        good = base64.b64encode((self.home / "x.png").read_bytes()).decode()

        def line(name, path, icon=""):
            return json.dumps({"name": name, "path": path, "icon": icon})
        spss = r"C:\Program Files\IBM\stats & more\stats.exe"
        found = it.understood([
            line("IBM SPSS", spss, good), line("Übung (x64)", "D:\\ü'b $(touch x)`.exe", "not a picture"), line("A\nExec=evil", r"C:\a.exe"), line('$(evil)"', r"C:\b.exe"),
            line("Comma", r"C:\a,cmd:evil.exe"), line("Quote", 'C:\\a".exe'), line("Script", r"C:\a.bat"), line("Elsewhere", r"\\tsclient\docs\a.exe"), line("", r"C:\c.exe"),
            line("Uninstall it", r"C:\d.exe"), line("Word", r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE"), "{", "[]", "7", '{"name": 1}', "\0"])
        self.assertEqual([one["name"] for one in found.values()], ["(evil)", "A Exec evil", "IBM SPSS", "Übung (x64)"])
        self.assertEqual([not one["picture"].isNull() for one in found.values()], [False, False, True, False])
        self.assertEqual(it.understood([line("x" * 999, "C:\\x.exe")] * 9999).popitem()[1]["name"], "x" * 60)
        with patch.object(it, "run"):
            it.put_on_menu(found)
            self.assertEqual(it.programs(), {number: {"name": one["name"], "path": one["path"]} for number, one in found.items()})
            for number, one in found.items():
                # WinApps reads this file as a program
                said = subprocess.run(["bash", "-c", '. "$1"; printf "%s\\n" "$FULL_NAME" "$WIN_EXECUTABLE"', "bash", it.STARTS / f"vatayana-{number}/info"],
                                      capture_output=True, text=True, cwd=self.home)
                self.assertEqual((said.stdout.splitlines(), said.stderr), ([one["name"], one["path"]], ""))
                entry = (it.MENU / f"vatayana-windows-{number}.desktop").read_text().splitlines()
                self.assertEqual((len(entry), [x for x in entry if x.startswith("Exec=")]), (8, [f"Exec=vatayana-office program {number} %f"]))
            self.assertFalse((self.home / "x").exists())
            one = next(number for number, one in found.items() if one["name"] == "IBM SPSS")
            it.put_on_menu({one: found[one]})
            self.assertEqual([file.name for file in it.MENU.glob("vatayana-windows-*")], [f"vatayana-windows-{one}.desktop"])
            self.assertIn(f"Icon={it.PROGRAMS / one}.png", (it.MENU / f"vatayana-windows-{one}.desktop").read_text())
            it.put_on_menu({})
            self.assertEqual((list(it.MENU.glob("vatayana-windows-*")), list(it.STARTS.iterdir()), it.programs()), ([], [], {}))
            (it.PROGRAMS / "list.json").write_text('{"../../x": {"name": "a", "path": "b"}, "0123456789ab": 7}')
            self.assertEqual(it.programs(), {})

    def test_watching_windows(self):
        """The password for the screen is copied, the same as office-box made, and it's in no command."""
        it, box = self.load("local-office"), {"__name__": "box"}
        it.CONFIG.mkdir(parents=True, exist_ok=True)
        it.PASSWORD.write_text("Va1secret0secret")
        exec((HERE / "overlay/usr/libexec/vatayana/office-box").read_text(), box)
        theirs = box["settings"]({"password": "Va1secret0secret", "region": "en-US", "keyboard": "en-US", "disc": "/x"})["services"]["windows"]["environment"]["PASS"]
        self.assertEqual(it.screen_password(), theirs)
        window, opened, said = it.Window(), [], []
        with patch.object(it, "start", lambda *what: opened.append(what)), patch.object(it.QMessageBox, "information", lambda *what: said.append(what[2])):
            window.watch_it()
            self.assertEqual(it.QApplication.clipboard().text(), theirs)
            self.assertEqual(bytes(it.QApplication.clipboard().mimeData().data("x-kde-passwordManagerHint")), b"secret")
            it.PASSWORD.unlink()
            window.watch_it()
        self.assertEqual((opened, len(said)), ([("xdg-open", "http://127.0.0.1:8006/")] * 2, 1))

    def test_asking_windows_for_its_programs(self):
        """At first it lets nobody in, then it answers. The password is in no command."""
        it = self.load("local-office")
        for folder in (it.CONFIG, it.DATA, self.home / "bin"):
            folder.mkdir(parents=True, exist_ok=True)
        it.PASSWORD.write_text("Va1secret")
        freerdp = self.home / "bin/xfreerdp3"
        freerdp.write_text("""#!/bin/sh
printf '%s\\n' "$*" >> "$HOME/asked"; [ "$($FREERDP_ASKPASS)" = Va1secret ] || exit 9
[ "$(wc -l < "$HOME/asked")" -ge 2 ] || exit 1
for what; do case $what in /drive:vatayana,*) room=${what#*,} ;; esac; done
[ -s "$room/find.bat" ] && [ -s "$room/find.ps1" ] || exit 8
printf '\\357\\273\\277{"name": "SPSS", "path": "C:\\\\\\\\a.exe", "icon": ""}\\r\\n' > "$room/found.new"; mv "$room/found.new" "$room/found"
exec sleep 60
""")
        freerdp.chmod(0o755)
        search, told = it.Search(), []
        search.found.connect(told.append)
        search.trouble.connect(told.append)
        wait = search.stop.wait
        with patch.dict(os.environ, {"PATH": f"{self.home}/bin:{os.environ['PATH']}", "HOME": str(self.home)}), patch.object(it, "answers", lambda: True), \
                patch.object(search.stop, "wait", lambda seconds: wait(min(seconds, .05))):
            search.run()
        self.assertEqual([one["name"] for one in told[0].values()], ["SPSS"], told)
        self.assertNotIn("secret", (self.home / "asked").read_text())
        self.assertEqual(sorted(it.DATA.iterdir()), [])         # nothing is left behind

    def test_pages_of_the_hidden_windows(self):
        it = self.load("local-office")
        window = it.Window()
        self.addCleanup(window.close)
        with patch.object(it, "SIZE", self.home / "size.json"), patch.object(it, "answers", lambda: False):
            for said in (None, "{", '{"memory": 4, "cores": 2}', '{"memory": "x", "cores": 2}'):
                if said:
                    it.SIZE.write_text(said)
                window.show_page(window.size_page())
                with patch.object(it, "box", return_value=SimpleNamespace(returncode=0, stderr="")) as asked:
                    next(x for x in window.pages.currentWidget().findChildren(it.Button) if x.text() == "Save").click()
                self.assertEqual(json.loads(asked.call_args.kwargs["input"]), {"memory": 4, "cores": 2} if said and '"memory": 4' in said else {"memory": 0, "cores": 0})
            for page in (window.programs_page(), window.found_page({}), window.found_page(it.understood(['{"name": "A&B", "path": "C:\\\\a.exe", "icon": ""}']))):
                window.show_page(page)
                window.show()
                app.processEvents()

    def test_all_buttons_fit(self):
        """In German they are long, and the page doesn't scroll sideways."""
        it = self.load("local-office")
        long = {"Watch Windows": "Windows ansehen", "Office is installed": "Office ist installiert", "Try again": "Erneut versuchen",
                "Cancel and remove": "Abbrechen und entfernen", "Save a report": "Bericht speichern"}
        with patch.object(it, "_", lambda text: long.get(text, text)), patch.object(it.Setup, "start", lambda _job: None):
            window = it.Window()
            window.begin()
            window.show()
            for button in (window.fixed, window.again, window.cancel, window.report):
                button.show()
            app.processEvents()
            area = window.pages.currentWidget().findChild(QScrollArea)
            self.assertLessEqual(area.widget().minimumSizeHint().width(), area.viewport().width())
            window.close()

    # Languages

    def languages(self):
        it = self.load("languages")
        it.typing.LIST = HERE / "overlay/usr/share/vatayana/languages"
        it.RECORD = self.home / "languages.json"
        window = it.Languages()
        self.addCleanup(window.close)
        return it, window

    def test_no_language_has_that_name(self):
        it, window = self.languages()
        window.show()
        window.show_search()
        search, results = window.findChildren(it.Line)[-1], window.findChildren(it.QListWidget)[-1]
        nothing = next(x for x in window.findChildren(QLabel) if x.text().startswith("No language here"))
        for text, some in (("klingonese", False), ("pinyin", True), ("", True)):
            search.setText(text)
            app.processEvents()
            self.assertEqual((results.isVisible(), nothing.isVisible()), (some, not some), text)

    def test_how_to_type(self):
        """Every way of typing is explained, and what's shown can be tried at once."""
        it, window = self.languages()
        self.assertEqual({way for language in window.person.table.values() for way in language.ways}, set(it.HOW))
        window.show()
        for code, ways, typed, wanted, not_wanted in (("zh_TW", ["chewing", "cangjie3"], ["en_US", "zh_TW"], ("Zhuyin", "part of the character", "Windows+Space", "倉頡"), ("nihao",)),
                                                      ("ja", ["mozc"], ["ja"], ("nihon",), ("Windows+Space", "日本語\n")), ("de", [], ["en_US", "de"], ("whatever is printed",), ("number",))):
            with patch.object(window.person, "ways", lambda _code, ways=ways: ways), patch.object(window.person, "typed", lambda typed=typed: typed), patch.object(it.shutil, "which", lambda _name: "/x"), \
                    patch.object(it, "start") as started:
                window.show_how(code)
                page = window.pages.currentWidget()
                text = "\n".join(x.text() for x in page.findChildren(QLabel)) + "\n"
                for part in wanted:
                    self.assertIn(part, text)
                for part in not_wanted:
                    self.assertNotIn(part, text)
                show = [x for x in page.findChildren(it.Button) if x.text() == "Show the keyboard"]
                self.assertEqual(len(show), 0 if ways else 1)
                if show:
                    show[0].click()
                    self.assertEqual(started.call_args.args, ("tastenbrett", "--model", "pc105", "--layout", "de", "--variant", ""))

    def test_a_way_of_typing_that_cannot_be_installed(self):
        """Only half of the lists of packages came through."""
        it, window = self.languages()
        nothing, some = ({"packages": x, "missing": x, "download": 1} for x in ([], ["x"]))
        parts = {"words": some, "typing": nothing, "spelling": nothing, "pictures": some, "fonts": nothing}
        window.ask = lambda _code: {"parts": parts, "lists": True, "shared": False, "added": None}
        window.show_search()
        for kind in (it.Line, it.QListWidget):             # for a screen reader
            self.assertTrue(window.findChildren(kind)[-1].accessibleName())
        window.show_choice("zh_TW")
        self.assertEqual(set(window.boxes), {"words", "pictures"})

    def test_a_language_that_cannot_be_removed(self):
        """Without an answer from the helper it isn't removed, so nobody says so."""
        it, window = self.languages()
        it.RECORD.write_text(json.dumps({"languages": {"it": ["words"]}, "added": ["x"]}))
        window.ask = lambda _code: None
        window.remove("it")
        self.assertEqual(len(self.told), 2)
        self.assertEqual(window.news, "")
        window.remove("fr")                     # nothing was installed for this one
        self.assertIn("was removed", window.news)

    # Backup

    def test_backup_probe_preserves_existing_file(self):
        it = self.load("backup")
        place = self.home / it.FOLDER / f"{it.HOME.name} on {it.socket.gethostname()}"
        (place / "objects/pack").mkdir(parents=True)
        (place / "vatayana-test").write_text("mine")
        with patch.object(it, "opened", return_value=self.home), patch.object(it, "folders", return_value=[]), \
                patch.object(it, "save"), patch.object(it, "is_on", return_value=True), patch.object(it, "remember"), patch.object(it, "kup"):
            it.set_up(dict(name="USB", label="USB", uuid="drive", size=100))
        self.assertEqual((place / "vatayana-test").read_text(), "mine")

    def test_backup_start_failure_is_reported(self):
        it = self.load("backup")
        for replies in ([False], [True, False]):
            with patch.object(it, "opened", return_value=self.home), patch.object(it, "folders", return_value=[]), \
                    patch.object(it, "save"), patch.object(it, "is_on", return_value=True), patch.object(it, "remember"), patch.object(it, "kup", side_effect=replies), \
                    self.assertRaisesRegex(it.Problem, "couldn't be started"):
                it.set_up(dict(name="USB", label="USB", uuid="drive", size=100))

    def test_backup_folder_name_taken(self):
        it = self.load("backup")
        place = self.home / it.FOLDER / f"{it.HOME.name} on {it.socket.gethostname()}"
        place.parent.mkdir()
        place.write_text("mine")
        with patch.object(it, "opened", return_value=self.home), patch.object(it, "folders", return_value=[]), \
                patch.object(it, "save"), patch.object(it, "is_on", return_value=True), patch.object(it, "remember"), patch.object(it, "kup"):
            it.set_up(dict(name="USB", label="USB", uuid="drive", size=100))
        self.assertEqual(place.read_text(), "mine")
        self.assertTrue(place.with_name(place.name + " 2").is_dir())

    def test_a_full_computer(self):
        """Nothing can be written down here: it's said, and no window ends."""
        it = self.load("backup")
        with patch.object(it, "opened", return_value=self.home), patch.object(it, "folders", return_value=[]), patch.object(it, "save"), \
                patch.object(it, "is_on", return_value=False), patch.object(it, "remember"), patch.object(it, "kup") as kup, \
                self.assertRaisesRegex(it.Problem, "enough room on this computer"):
            it.set_up(dict(name="USB", label="USB", uuid="drive", size=100))
        kup.assert_not_called()
        import vatayana_versions as versions
        full = OSError(28, "No space left on device")
        page = MagicMock(chosen=("a.txt", False, 1, 1, "/home/ann/a.txt", "2026-12-25-183000"), version=lambda: ("2026-12-25-183000", 1.0))
        page.fetch.side_effect = full
        with patch.object(versions, "OLD", self.home / "old"), patch.object(versions.QMessageBox, "warning") as said:
            versions.Copies.look_at(page)
        self.assertIn("enough room", said.call_args.args[2])
        it, window = self.languages()
        with patch.object(window.person, "type_in", side_effect=full), patch.object(window.person, "stop_typing", side_effect=full), \
                patch.object(window.person, "keep") as keep, patch.object(it.QMessageBox, "warning") as said:
            window.wishes = ("de", ["typing"], False, False, "")
            window.added()
            self.assertNotIn("then type", window.news)
            keep.reset_mock()
            window.going = "de"
            window.removed()
            keep.assert_not_called()
        self.assertEqual(said.call_count, 2)

    def test_backup_full_drive_keeps_existing_empty_folder(self):
        it = self.load("backup")
        place = self.home / it.FOLDER / f"{it.HOME.name} on {it.socket.gethostname()}"
        place.mkdir(parents=True)
        with patch.object(it, "opened", return_value=self.home), patch.object(it, "folders", return_value=[]), \
                patch.object(it, "needed", return_value=10**18), self.assertRaises(it.Problem):
            it.set_up(dict(name="USB", label="USB", uuid="drive", size=100))
        self.assertTrue(place.is_dir())

    def test_a_list_that_cannot_be_made_again(self):
        """The person hears of it, even if they heard of something else this week."""
        it, told = self.load("backup"), []
        log = self.home / "kup_plan1.log"
        log.write_text("failed to index everything\nKup did not successfully complete")
        known = {"Wrong": "gone", "Told wrong": str(int(time.time()) - 86400)}

        def fail(*_):
            raise it.Problem("the drive")
        with patch.object(it, "LOGS", self.home), patch.object(it, "RUN", self.home), patch.object(it, "our_drive", lambda: {"path": "/x"}), \
                patch.object(it, "opened", fail), patch.object(it, "remember", lambda key, value: known.update({key: str(value)})), \
                patch.object(it, "remembered", lambda key: known.get(key, "")), patch.object(it, "notify", lambda title, *_a, **_k: told.append(title)):
            it.finished()
            self.assertEqual(told, ["Your files couldn't be backed up"])
            it.finished()
            os.utime(log, (1, 1))                   # the next day it's the same: that isn't news
            it.finished()
        self.assertEqual(len(told), 1)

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
                for press in (window.get_back, lambda window=window: window.do(lambda: it.back_up_now({}))):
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

    def test_onedrive_without_the_internet(self):
        it = self.load("onedrive")
        for problem, said in ((urllib.error.URLError(OSError(-2, "Name or service not known")), "Check your internet connection"),
                              (TimeoutError("timed out"), "Check your internet connection"), (http.client.IncompleteRead(b""), "Check your internet connection"),
                              (urllib.error.HTTPError("https://x", 403, "Forbidden", {}, None), "Some work and school accounts"),
                              (urllib.error.HTTPError("https://x", 503, "Busy", {}, None), "Check your internet connection"),
                              (KeyError("driveType"), "Something unexpected")):
            def fail(_job, problem=problem):
                raise problem
            answers = []
            with patch.object(it.Connect, "work", fail):
                job = it.Connect()
                job.done.connect(lambda *answer, answers=answers: answers.append(answer))
                job.run()
            with patch.object(it, "connected", lambda: False):
                window = it.OneDrive()
                self.addCleanup(window.close)
                self.assertTrue(window.more.isHidden())
                window.refresh(*answers[0])
            self.assertIn(said, window.state.text())
            self.assertNotIn(str(problem), window.state.text())
            self.assertFalse(window.more.isHidden())
            self.told.clear()
            window.more.click()
            self.assertIn(str(problem), self.told[0])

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
            self.assertEqual(run("rclone", "config", "create", "vatayana-onedrive", "crypt", f"remote={self.home / name}", "filename_encryption=off",
                                 "directory_name_encryption=false", f"password={secret}").returncode, 0)     # it may begin with a dash
            self.mount(exec_start, folder)
        with patch.object(it, "run", service):
            window = it.OneDrive()
            account("ann")
            (folder / "thesis.txt").write_text("important")
            self.answer = NO
            window.disconnect_drive()
            self.assertIn("One file you changed hasn't been sent", self.told[-1])
            self.assertTrue(it.connected() and os.path.ismount(folder))

            def shown(part):                            # the page says how it is by itself
                until = time.monotonic() + 30
                while part not in window.facts[0].text() and time.monotonic() < until:
                    window.look()
                    app.processEvents()
                    time.sleep(.05)
                return [x.text() for x in window.facts]
            window.refresh()
            self.assertIn("One file is still being sent.", shown("being sent")[0])
            self.assertFalse(it.switch_off())           # changed after the question
            self.assertTrue(it.connected() and os.path.ismount(folder))
            until = time.monotonic() + 30
            while it.unsent() and time.monotonic() < until:
                time.sleep(.5)
            self.assertEqual([file.name for file in (self.home / "ann").iterdir()], ["thesis.txt.bin"])
            window.refresh()
            sent, room = shown("All your changes")
            self.assertIn("All your changes have been sent.", sent)
            self.assertRegex(room, r"^[\d.]+ .B of [\d.]+ .B is used\. .* also kept on this computer")
            disk = shutil.disk_usage(self.home / "ann")         # what stands in for Microsoft
            self.assertAlmostEqual(it.room()[1] / disk.total, 1, 2)
            self.assertGreater(it.kept_here(), 0)
            (folder / "last.txt").write_text("too late")
            self.answer = YES
            window.disconnect_drive()
            self.assertFalse(it.connected() or folder.exists())
            folder.mkdir()
            account("ben")
            time.sleep(8)                               # it sends what's waiting after five seconds
            self.assertEqual(list((self.home / "ben").iterdir()), [])

    # Welcome > Keyboard, and Where is it?

    def test_searching_welcomes_lists(self):
        it = self.load("welcome")
        with patch.object(it.shutil, "which", lambda name: None if name == "remmina" else "/x"), patch.object(it.Welcome, "use_colours", lambda *_: None), patch.object(it, "start") as started:
            window = it.Welcome("where")
            self.addCleanup(window.close)
            window.show()

            def found(typed):
                table = window.pages.currentWidget().findChild(it.Table)
                table.search.setText(typed)
                app.processEvents()
                lines = [widgets[0].text() for widgets, _found in table.lines if widgets[0].isVisible()]
                self.assertEqual(table.nothing.isVisible(), not lines)
                places = [table.table.itemAt(i).widget().geometry() for i in range(table.table.count())]
                self.assertFalse(any(a.intersects(b) for i, a in enumerate(places) for b in places[:i]))         # nothing on top of something else
                return lines
            self.assertEqual(len(found("")), len(it.WHERE) - 1)         # someone took Remote Desktop off
            self.assertEqual(found("bitlock"), ["BitLocker, device encryption"])
            self.assertEqual(found("  MANAGEMENT disk "), ["Disk Management"])
            self.assertEqual(found("task man"), ["Task Manager"])
            self.assertEqual(found("remote desktop"), [])
            self.assertEqual(found("under fonts font"), ["Fonts"])
            button = next(x for x in window.pages.currentWidget().findChildren(it.Button) if x.isVisible())
            button.click()
            self.assertEqual(started.call_args.args, ("systemsettings", "kcm_fontinst"))
            found("windows security")
            next(x for x in window.pages.currentWidget().findChildren(it.Button) if x.isVisible()).click()
            self.assertEqual(window.menu.currentRow(), window.PAGES.index("safety"))
            window.menu.setCurrentRow(window.PAGES.index("keyboard"))
            app.processEvents()
            self.assertEqual(len(found("")), len(it.KEYS))
            self.assertEqual(found("shift+s"), ["Windows+Shift+S"])
            self.assertEqual(found("picture part"), ["Print Screen", "Windows+Shift+S"])
            self.assertEqual(found("nonsense"), [])
        # In another language, the names from an English Windows still find it, and accents don't matter.
        with patch.object(it, "_", lambda text: {"Task Manager": "Gestionnaire des tâches"}.get(text, text)), patch.object(it.shutil, "which", lambda _name: "/x"), \
                patch.object(it, "words", lambda text: QLabel(it._(text))), patch.object(it.Welcome, "use_colours", lambda *_: None):
            window = it.Welcome("where")
            window.show()
            self.assertEqual((found("des taches"), found("task manager")), (["Gestionnaire des tâches"], ["Gestionnaire des tâches"]))

    def test_each_word_finds_the_app(self):
        """KDE's search wants a keyword at the start of each word typed, so the parts of "file history" have to be there too."""
        for file in (HERE / "overlay/usr/share/applications").glob("*.desktop"):
            for line in file.read_text().splitlines():
                if line.startswith("Keywords="):
                    known = [x.casefold() for x in line[9:].split(";") if x]
                    self.assertEqual([part for x in known for part in x.split() if not any(y.startswith(part) for y in known)], [], file.name)

    def test_the_message_shows_the_link_it_opens(self):
        """A QR code can have reassuring words in front, and the message only has room for those."""
        from vatayana_reading import links, said_first
        text = "Your bank: https:bank.example" + " " * 90 + "https://example.org/x"
        self.assertEqual(said_first(text, links(text)[0]), "https://example.org/x")
        self.assertEqual(said_first("See https://example.org/x", "https://example.org/x"), "See https://example.org/x")
        self.assertEqual(said_first("a\n" + "b" * 200), "a " + "b" * 88 + "…")
        long = "https://example.org/" + "x" * 200
        self.assertEqual(said_first("Menu: " + long, long), "Menu: " + long[:84] + "…")

    def test_the_words_of_copy_text_get_the_free_room(self):
        import vatayana_reading
        picture = QImage(300, 60, QImage.Format.Format_RGB32)
        picture.fill(0xffffff)
        picture.save(str(self.home / "seen.png"))
        with patch.object(vatayana_reading, "codes", lambda _picture: []):
            window = vatayana_reading.show_window(str(self.home / "seen.png"), "one\ntwo", [])
        self.addCleanup(window.close)
        tall = []
        for height in (560, 860):
            window.resize(720, height)
            app.processEvents()
            tall.append(window.parts["edit"].height())
        self.assertGreater(tall[1] - tall[0], 280)

    # Graphics effects

    def test_graphics_effects(self):
        """Pretend settings: what's shown is how it is, a wallpaper of one's own stays, and slow computers get their own usual back."""
        it = self.load("graphics")
        own, usual = {}, {"AnimationDurationFactor": "0.5", "blurEnabled": "false"}         # a computer with little memory
        desk, sent = {"plugin": "org.vatayana.sea", "always": "false"}, []

        def run(command, **_more):
            if command[0] == "kwriteconfig6":
                own.pop(command[command.index("--key") + 1], None)
            sent.append(command)
            return SimpleNamespace(returncode=0, stdout="")

        def desktops(what):
            if "print" in what:
                return f"{desk['plugin']} {desk['always']}\n"
            if "writeConfig" in what:
                desk["always"] = "true" if ", true" in what else "false"
            elif desk["plugin"] == "ours, still":
                desk["plugin"] = "org.vatayana.sea"
        top = self.home / "power"
        for name, facts in (("AC", {"type": "Mains", "online": "0"}), ("BAT0", {"type": "Battery"}), ("mouse", {"type": "Battery", "scope": "Device"})):
            (top / name).mkdir(parents=True)
            for fact, value in facts.items():
                (top / name / fact).write_text(value + "\n")
        (self.home / "renderD128").touch()
        with patch.object(it, "setting", lambda _file, _group, key, _otherwise="": own.get(key, usual[key])), patch.object(it, "save", lambda _f, _g, key, value: own.update({key: value})), \
                patch.object(it, "desktops", desktops), patch.object(it, "tell", lambda *_: None), patch.object(it.subprocess, "run", run), patch.object(it, "POWER", top), \
                patch.object(it, "CARDS", self.home), patch.object(it, "waves", lambda: desk["plugin"] == "org.vatayana.sea"), patch.object(it, "use_waves", lambda on: desk.update(plugin="org.vatayana.sea" if on else "ours, still")):
            window = it.Graphics()
            self.addCleanup(window.close)
            window.show()
            self.assertFalse(window.water.isEnabled())                      # nothing can be pressed before it's known

            def settled():
                until = time.time() + 5
                window.now = None
                window.do(lambda: None)
                while (window.todo or not window.now) and time.time() < until:
                    app.processEvents()
                    time.sleep(.005)
                return window.water.isChecked(), window.speed.currentText(), window.blur.isChecked(), window.why.text() if window.why.isVisible() else ""
            on_battery, off = "It keeps still now, because the computer runs on its battery.", "It keeps still while animations are off."
            self.assertEqual(settled(), (True, "Quick", False, on_battery))
            window.battery.click()
            self.assertEqual((settled(), desk["always"]), ((True, "Quick", False, ""), "true"))
            window.blur.click()
            window.speed.setCurrentIndex(0)
            window.speed.activated.emit(0)
            self.assertEqual((settled(), own), ((True, "Off", True, off), {"AnimationDurationFactor": "0", "blurEnabled": "true"}))
            self.assertIn(["qdbus6", "org.kde.KWin", "/Effects", "loadEffect", "blur"], sent)
            window.none.click()
            self.assertEqual(settled(), (False, "Off", False, ""))
            self.assertFalse(window.battery.isEnabled())
            window.usual.click()
            self.assertEqual((settled(), own), ((True, "Quick", False, on_battery), {}))
            desk["plugin"] = "somebody's photo"
            for button in (window.none, window.usual):
                button.click()
                self.assertEqual((settled()[0], desk["plugin"]), (False, "somebody's photo"))
            (top / "AC/online").write_text("1")
            self.assertEqual(it.power(), (True, False))
            shutil.rmtree(top / "BAT0")                                     # only the mouse has one
            settled()
            self.assertEqual((it.power(), window.battery.isVisible()), ((False, False), False))
            (self.home / "renderD128").unlink()
            desk["plugin"] = "org.vatayana.sea"
            self.assertIn("no graphics chip", settled()[3])
        for speed, name in ((0, "Off"), (.1, "Quick"), (.71, "Quick"), (1, "Normal"), (1.41, "Normal"), (4, "Slow")):
            self.assertEqual(it.SPEEDS[it.nearest(speed)][1], name)

    # Welcome > Look

    def test_a_look_that_could_not_be_changed(self):
        """The card and the tick show what's there, not what was pressed."""
        it, saved, code = self.load("welcome"), {}, 0
        with patch.object(it, "save", lambda file, group, key, value: saved.update({key: value})), \
                patch.object(it, "setting", lambda file, group, key, otherwise="": saved.get(key, otherwise)), \
                patch.object(it, "meanwhile", lambda _window, _work: code), patch.object(it.Welcome, "use_colours", lambda *_: None):
            window = it.Welcome()
            looks = window.look_page()          # kept, or Qt takes it away  # noqa: F841

            def chosen():
                self.assertEqual(sum(card.isChecked() for card in window.layouts.buttons()), 1)
                return window.layouts.checkedId()
            first = chosen()
            window.layouts.button(1).click()
            self.assertEqual((chosen(), saved["Layout"], self.told), (1, it.LAYOUTS[1][0], []))
            code = 1
            for pressed in (2, 0, 2):
                window.layouts.button(pressed).click()
                self.assertEqual((chosen(), saved["Layout"]), (1, it.LAYOUTS[1][0]))
            self.assertEqual((first, len(self.told)), (0, 3))
            window.every_screen.click()
            self.assertEqual((window.every_screen.isChecked(), saved["EveryScreen"], len(self.told)), (False, "false", 4))
            code = 0
            window.every_screen.click()
            self.assertEqual((window.every_screen.isChecked(), saved["EveryScreen"], len(self.told)), (True, "true", 4))

    def test_a_taskbar_on_every_screen(self):
        """The script that adds them, with a pretend desktop: never two on a screen, nobody's own taskbar taken, and off is off."""
        try:
            from PyQt6.QtQml import QJSEngine
        except ImportError:
            self.skipTest("python3-pyqt6.qtqml isn't here")
        engine = QJSEngine()

        def run(code):
            result = engine.evaluate(code)
            self.assertFalse(result.isError(), result.toString())
            return result.toVariant()
        run(r"""
            var all = [], next = 1, screenCount = 1, wanted = "true";
            function Thing() { this.id = next++; this.kept = {}; this.currentConfigGroup = []; }
            Thing.prototype = {
                group: function () { var g = this.currentConfigGroup.join("/"); return this.kept[g] = this.kept[g] || {}; },
                readConfig: function (key, other) { var g = this.group(); return key in g ? g[key] : other; },
                writeConfig: function (key, value) { this.group()[key] = value; },
                get configGroups() { return Object.keys(this.kept).filter(function (x) { return x; }); },
                get configKeys() { return Object.keys(this.group()); }
            };
            function Panel() {
                Thing.call(this); this.parts = []; this.at = -1; this.lengthMode = "fill"; this.location = "bottom"; all.push(this);
            }
            Panel.prototype = Object.create(Thing.prototype, {
                screen: { get: function () { return this.at < screenCount ? this.at : -1; },
                          set: function (n) { this.at = n; this.kept[""] = { lastScreen: String(n) }; } }
            });
            Panel.prototype.widgets = function () { return this.parts.slice(); };
            Panel.prototype.addWidget = function (type) { var w = new Thing; w.type = type; this.parts.push(w); return w; };
            Panel.prototype.remove = function () { all.splice(all.indexOf(this), 1); };
            function panels() { return all.slice(); }
            function ConfigFile() { return { readEntry: function () { return wanted; } }; }
            function bar(screen, location) {
                var panel = new Panel; panel.location = location || "bottom";
                var start = panel.addWidget("org.vatayana.start");
                start.currentConfigGroup = ["Shortcuts"]; start.writeConfig("global", "Alt+F1"); start.currentConfigGroup = [];
                var apps = panel.addWidget("org.kde.plasma.icontasks");
                apps.currentConfigGroup = ["General"];
                apps.writeConfig("launchers", "applications:a.desktop,file:///b\\,c"); apps.writeConfig("groupingAppIdBlacklist", "");
                apps.currentConfigGroup = [];
                panel.addWidget("org.kde.plasma.systemtray");
                panel.screen = screen;
                return panel;
            }
            function where() { return all.map(function (p) { return p.at; }); }
            var main = bar(0);
        """)
        script = (HERE / "overlay/usr/share/plasma/layout-templates/org.vatayana.everyscreen/contents/layout.js").read_text()

        def bars(change=""):
            run(change)
            for _again in range(3):                 # it runs again whenever a taskbar comes
                run("(function () {" + script + "\n})()")
            return [int(x) for x in run("where()")]
        self.assertEqual(bars(), [0])
        self.assertEqual(bars("screenCount = 2"), [0, 1])
        extra = "all[1].parts"
        self.assertEqual(run(f"{extra}.map(function (w) {{ return w.type; }})"), ["org.vatayana.start", "org.kde.plasma.icontasks"])
        self.assertEqual(run(f"{extra}[0].kept.General.pinnedWith === main.parts[0].id && !{extra}[0].kept.Shortcuts"), True)
        self.assertEqual(run(f"{extra}[1].kept.General"), {"launchers": ["applications:a.desktop", "file:///b,c"], "groupingAppIdBlacklist": []})
        self.assertEqual(bars("screenCount = 1"), [0, 1])           # unplugged: kept for when it comes back
        self.assertEqual(bars("screenCount = 2"), [0, 1])
        self.assertEqual(bars("screenCount = 3"), [0, 1, 2])
        self.assertEqual(bars("screenCount = 1; wanted = 'false'"), [0])
        self.assertEqual(bars("screenCount = 3; bar(1, 'left'); wanted = 'true'"), [0, 1, 2])       # their own stays the only one
        self.assertEqual(bars("wanted = ''"), [0, 1])

    # Start menu

    def test_searching_with_quick_fingers(self):
        """The Start menu's list of results, with a pretend search that answers bit by bit, late, and for letters long gone.
        No row of an earlier search may stay behind, and Enter opens nothing that wasn't asked for."""
        import random
        try:
            from PyQt6.QtCore import QAbstractListModel, QEventLoop, QModelIndex, QObject, Qt, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
            from PyQt6.QtQuick import QQuickView
        except ImportError:
            self.skipTest("python3-pyqt6.qtquick isn't here")
        from PyQt6.QtTest import QSignalSpy
        chance = random.Random(4)
        roles = {Qt.ItemDataRole.DisplayRole: b"display", Qt.ItemDataRole.DecorationRole: b"decoration", 300: b"description", 301: b"favoriteId", 302: b"group", 303: b"url"}

        class Matches(QAbstractListModel):
            changed = pyqtSignal()
            lines, working = [], False
            querying = pyqtProperty(bool, lambda self: self.working, notify=changed)
            roleNames = lambda self: roles  # noqa: E731
            rowCount = lambda self, _parent=None: len(self.lines)  # noqa: E731

            def data(self, index, role):
                name = self.lines[index.row()]
                return {b"display": name, b"decoration": "x-" + name, b"favoriteId": name}.get(roles.get(role, b""), "")

            def become(self, wanted):               # as KDE's: rows go, come and move one by one
                for i in range(len(self.lines) - 1, -1, -1):
                    if self.lines[i] not in wanted:
                        self.beginRemoveRows(QModelIndex(), i, i)
                        self.lines.pop(i)
                        self.endRemoveRows()
                for i, name in enumerate(wanted):
                    if i < len(self.lines) and self.lines[i] == name:
                        continue
                    if name in self.lines:
                        at = self.lines.index(name)
                        self.beginMoveRows(QModelIndex(), at, at, QModelIndex(), i)
                        self.lines.insert(i, self.lines.pop(at))
                        self.endMoveRows()
                    else:
                        self.beginInsertRows(QModelIndex(), i, i)
                        self.lines.insert(i, name)
                        self.endInsertRows()

            def work(self, on):
                self.working = on
                self.changed.emit()

        matches = Matches()

        class Search(QObject):
            changed = pyqtSignal()
            count = pyqtProperty(int, lambda _self: 1, notify=changed)

            @pyqtSlot(int, result=QObject)
            def modelForRow(self, _row):
                return matches

        class Words(QObject):
            @pyqtSlot(str, str, result=str)
            @pyqtSlot(str, str, str, result=str)
            def i18nd(self, _where, text, *_more):
                return text.replace("%1", "\n")
        ui = HERE / "overlay/usr/share/plasma/plasmoids/org.vatayana.start/contents/ui"
        for file in ui.iterdir():
            shutil.copy(file, self.home)
        (self.home / "Try.qml").write_text("""import QtQuick
            Item { id: top; width: 600; height: 620
                readonly property bool sorting: results.again.running
                property alias typed: results.typed; property alias shown: results.visible; property var ran: []
                function go() { results.open(); }
                function rows() { return below(results.contentItem, []); }
                function below(from, all) { for (const x of from.children) { if (x.visible) { x.title === undefined ? below(x, all) : all.push([x.title, x.y, x.height]); } } return all; }
                Results { id: results; anchors.fill: parent; source: search; searching: typed !== ""; onRun: (model, row) => top.ran = [...top.ran, model.data(model.index(row, 0), Qt.DisplayRole)] } }""")
        view, search, words = QQuickView(), Search(), Words()
        matches.setParent(search)       # QML must not collect the model returned by modelForRow between searches
        self.addCleanup(view.destroy)
        view.rootContext().setContextObject(words)
        view.rootContext().setContextProperty("search", search)
        view.setSource(QUrl.fromLocalFile(str(self.home / "Try.qml")))
        self.assertEqual([x.toString() for x in view.errors()], [])
        view.show()
        top = view.rootObject()

        def rest(seconds):
            loop = QEventLoop()                     # a real one: rows are only thrown away there
            QTimer.singleShot(int(seconds * 1000), loop.quit)
            loop.exec()
        rest(.1)
        names = {"word": ["Word", "Writer Word", "Saved Passwords", "Keywords", "Sign-in Word", "Spell Word"],
                 "windows": ["Windows Files", "Windows Update", "Restart in Windows", "Terminal Windows", "Word", *(f"Windows {x}" for x in range(14))], "w": ["Web", "Word", "Welcome", "Windows Files", "Writer Word"]}
        for turn in range(int(os.environ.get("TURNS", 80))):
            for typed in chance.choices(list(names), k=chance.randint(2, 5)):
                top.setProperty("typed", typed)
                matches.work(True)
                for _part in range(chance.randint(0, 4)):
                    matches.become(chance.sample(names[typed], chance.randint(0, len(names[typed]))))
                    if chance.random() < .5:
                        rest(chance.choice((0, .005, .02)))
                if chance.random() < .3:
                    top.setProperty("typed", "")
                if chance.random() < .3:
                    top.setProperty("shown", not top.property("shown"))
            top.setProperty("shown", True)
            top.setProperty("typed", typed)
            matches.become(names[typed])
            matches.work(False)
            rest(.06)
            if top.property("sorting"):             # a busy computer may not have drawn the frame that runs the timer yet
                self.assertTrue(QSignalSpy(top.sortingChanged).wait(1000))
                self.assertFalse(top.property("sorting"))
            rows = sorted(top.rows().toVariant(), key=lambda x: x[1])
            self.assertEqual(len({x[0] for x in rows}), len(rows), (turn, rows))
            self.assertTrue(all(x[0] in names[typed] for x in rows), (turn, typed, rows))
            self.assertEqual(len(rows), len(names[typed]))
            for a, b in zip(rows, rows[1:]):
                self.assertGreaterEqual(b[1], a[1] + a[2], (turn, rows))
        # Enter before the search has ended: not what the letters before had found.
        top.setProperty("typed", "paint")
        top.go()
        rest(.02)
        self.assertEqual(top.property("ran").toVariant(), [])
        matches.work(True)
        rest(.05)
        matches.become(["Kolour", "Paint"])
        rest(.03)
        self.assertEqual(top.property("ran").toVariant(), [])
        matches.work(False)
        self.assertTrue(QSignalSpy(top.ranChanged).wait(1000))     # before the 1.5 second fallback
        self.assertEqual(top.property("ran").toVariant(), ["Paint"])
        # The name begins with it: at once. And a search that never ends is not waited for.
        top.setProperty("typed", "pai")
        top.go()
        self.assertEqual(top.property("ran").toVariant(), ["Paint", "Paint"])
        top.setProperty("typed", "draw")
        matches.work(True)
        top.go()
        rest(.2)
        self.assertEqual(len(top.property("ran").toVariant()), 2)
        rest(1.6)
        self.assertEqual(len(top.property("ran").toVariant()), 3)

    def test_the_arrow_keys(self):
        """From the search box through the pinned apps and on into all of them, and the same way back."""
        try:
            from PyQt6.QtQml import QJSEngine
        except ImportError:
            self.skipTest("python3-pyqt6.qtqml isn't here")
        engine = QJSEngine()
        script = (HERE / "overlay/usr/share/plasma/plasmoids/org.vatayana.start/contents/ui/steps.js").read_text().replace(".pragma library", "")
        self.assertFalse(engine.evaluate(script).isError())

        def go(at, *ways, pinned=11, others=20, columns=9):
            for way in ways:
                result = engine.evaluate(f"step({at}, '{way}', {pinned}, {others}, {columns})")
                self.assertFalse(result.isError(), result.toString())
                at = int(result.toNumber())
            return at
        down, up, left, right = "down", "up", "left", "right"
        self.assertEqual([go(-1, x) for x in (down, up, left, right)], [0, -1, -1, -1])
        self.assertEqual([go(3, *[down] * n) for n in range(1, 6)], [10, 12, 21, 30, 30])       # the last lines are short
        self.assertEqual([go(30, *[up] * n) for n in range(1, 6)], [21, 12, 10, 1, -1])
        self.assertEqual((go(10, right), go(11, left), go(0, left), go(30, right)), (11, 10, 0, 30))
        self.assertEqual((go(-1, down, pinned=0), go(0, up, pinned=0), go(0, down, pinned=0)), (0, -1, 9))
        self.assertEqual((go(0, down, others=0), go(1, down, others=0), go(9, down, others=0)), (9, 10, 9))
        self.assertEqual((go(-1, down, pinned=0, others=0), go(5, right, pinned=0, others=0)), (-1, -1))
        self.assertEqual(go(40, left), 29)                      # an app was removed while the keys were on it
        for columns in range(1, 10):
            for pinned, others in ((0, 5), (1, 1), (7, 30), (18, 56), (3, 0)):
                everything = pinned + others
                for at in range(everything):
                    self.assertTrue(all(-1 <= go(at, way, pinned=pinned, others=others, columns=columns) < everything for way in (down, up, left, right)))
                self.assertEqual(go(-1, *[down] * everything, *[up] * (everything + 1), pinned=pinned, others=others, columns=columns), -1)

    def test_the_order_of_what_was_found(self):
        """An exact name first, whether app or setting, no page twice, and otherwise KDE's own order."""
        try:
            from PyQt6.QtQml import QJSEngine
        except ImportError:
            self.skipTest("python3-pyqt6.qtqml isn't here")
        engine = QJSEngine()
        script = (HERE / "overlay/usr/share/plasma/plasmoids/org.vatayana.start/contents/ui/rank.js").read_text().replace(".pragma library", "")
        self.assertFalse(engine.evaluate(script).isError())

        def order(query, *found):
            """Each is (name, description, icon, kind)."""
            those = [{"name": name, "note": note, "icon": icon, "app": "x.desktop" if kind == "app" else "", "setting": kind in ("setting", "ours"), "page": kind == "setting", "store": kind == "store"}
                     for name, note, icon, kind in found]
            result = engine.evaluate(f"order({json.dumps(query)}, {json.dumps(those)})")
            self.assertFalse(result.isError(), result.toString())
            return [(found[int(row)][0], found[int(row)][3]) for row in result.toVariant()]
        self.assertEqual(order("wallpaper", ("Graphics effects", "Moving water", "g", "app"), ("Wallpaper", "Configure the wallpaper", "w", "setting"), ("Graphics effects", "Moving water", "g", "ours")),
                         [("Wallpaper", "setting"), ("Graphics effects", "app")])
        self.assertEqual(order("pin", ("Snipping Tool", "Takes pictures", "s", "app"), ("Paint", "", "p", "app"), ("Sign-in options", "Use a PIN or a fingerprint", "i", "app"), ("Pinta", "", "q", "app"))[:2],
                         [("Pinta", "app"), ("Sign-in options", "app")])
        self.assertEqual(order("Wi-Fi", ("Network", "", "n", "app"), ("Wi-Fi & Networking", "", "f", "setting"), ("Other", "", "n", "ours"))[0], ("Wi-Fi & Networking", "setting"))
        self.assertEqual(order("cafe", ("Le Café", "", "c", "app"), ("cafe.txt", "", "t", "file"), ("Cafeteria", "", "d", "app")), [("Cafeteria", "app"), ("Le Café", "app"), ("cafe.txt", "file")])
        self.assertEqual(order("sicher", ("Datei", "", "f", "file"), ("Network", "", "n", "ours"), ("Sicherung", "", "b", "ours")), [("Sicherung", "ours"), ("Datei", "file"), ("Network", "ours")])     # its app wasn't found
        self.assertEqual(order("krita", ("Get Krita…", "", "k", "store"), ("Get Pencil…", "like Krita", "p", "store")), [("Get Krita…", "store")])
        self.assertEqual(order("词", ("词典", "", "d", "app"), ("x", "", "", "file")), [("词典", "app"), ("x", "file")])
        self.assertEqual(order("a", *[("same", "", "i", "file")] * 3), [("same", "file")] * 3)       # files with one name in several folders

    # Manual

    def test_searching_the_manual(self):
        it = self.load("manual")
        text = it.plain("Zurück zu Ihren Dateien\nGelöschte Dateien kommen zurück\n客厅的备份 😀 x")
        self.assertEqual(len(text), len("Zurück zu Ihren Dateien\nGelöschte Dateien kommen zurück\n客厅的备份 😀 x") + 1)        # as Qt counts
        self.assertEqual([x[:2] for x in it.search(text, "ZURUCK")], [(0, 6), (49, 55)])
        self.assertEqual(it.search(text, " zurück   gelöschte"), [(24, 33, [(24, 33), (49, 55)])])      # in any order, but in one paragraph
        self.assertEqual(it.search(text, "gelöschte ihren"), [])
        self.assertEqual([len(it.search(text, x)) for x in ("", " ", "z", "备", "备份", "(", "a.*b")], [0, 0, 0, 1, 1, 0, 0])
        with patch.object(it, "FOLDER", HERE / "overlay/usr/share/vatayana"):
            window = it.Manual()
        self.addCleanup(window.close)
        window.show()
        app.processEvents()
        page = window.page.document()
        self.assertEqual(page.characterCount() - 1, len(window.plain))
        window.search.setText("Get files back")
        count = len(window.found)
        self.assertGreater(count, 1)
        seen = set()
        for number in range(count):
            self.assertEqual(window.count.text(), f"{window.at + 1} of {count}")
            cursor = it.QTextCursor(page)
            cursor.setPosition(window.found[window.at][0])
            self.assertTrue(window.page.viewport().rect().contains(window.page.cursorRect(cursor).center()))
            self.assertIn("get files back", cursor.block().text().lower())
            seen.add(window.at)
            window.go(1)
        self.assertEqual((len(seen), window.at), (count, min(seen, key=lambda x: (x - window.at) % count)))
        self.assertEqual(sum(int(window.contents.item(i).text().rsplit("(", 1)[-1].rstrip(")") or 0) for i in range(window.contents.count()) if "  (" in window.contents.item(i).text()), count)
        top = window.page.cursorForPosition(window.page.viewport().rect().topLeft()).block().text()
        window.zoom(3)
        app.processEvents()
        self.assertEqual(window.page.cursorForPosition(window.page.viewport().rect().topLeft()).block().text(), top)
        window.zoom(-99)
        self.assertEqual(window.larger, -3)
        window.search.setText("xyzzy")
        self.assertEqual((window.count.text(), window.page.extraSelections()), ("Nothing found", []))
        window.search.clear()
        self.assertFalse(window.hits.isVisible())
        window.show_part(5)
        app.processEvents()
        self.assertEqual(window.contents.currentRow(), 5)


if __name__ == "__main__":
    unittest.main()
