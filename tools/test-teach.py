"""Teach a key: which keys may be taught, what listening gives away, and remembering it.

  python3 tools/test-teach.py                       what works anywhere. With systemd-hwdb it also asks the real one
  sudo python3 tools/test-teach.py machine <iso> [<folder> [<test>]]
                                                    starts the ISO's own system in small pretend computers, with pretend keyboards
                                                    on a cable, on USB and in a laptop (needs QEMU, xorriso and mksquashfs; about 20 minutes)
  python3 tools/test-teach.py desktop               inside a Plasma session of a test system whose KWin was started with
                                                    KWIN_WAYLAND_NO_PERMISSION_CHECKS=1: KDE's shortcuts, really pressed
"""
import fcntl
import json
import os
import random
import re
import select
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SHARE, HELPER = ROOT / "overlay/usr/share/vatayana", ROOT / "overlay/usr/libexec/vatayana/teach-key"
sys.path.insert(0, str(SHARE))
import vatayana_teach as teach  # noqa: E402


def load(path, name):
    loader = SourceFileLoader(name, str(path))
    module = module_from_spec(spec_from_loader(name, loader))
    path_before = list(sys.path)
    loader.exec_module(module)
    sys.path[:] = path_before
    return module


helper = load(HELPER, "helper")
ORDINARY = [*range(1, 84), *range(85, 113), 116, 117, 118, 119, 121, *range(122, 128), 143, 179, 180, *range(512, 528), 434, 435, 464]


class Anywhere(unittest.TestCase):
    def setUp(self):
        self.now = 0

    def ear(self, meanings=None):
        return helper.Ear(lambda _board, scan: (meanings or {}).get(scan))

    def test_ordinary_keys_are_never_special(self):
        self.assertFalse(set(ORDINARY) & teach.SPECIAL)
        self.assertFalse(set(teach.BECOMES.values()) & set(ORDINARY))
        self.assertFalse({*teach.POWER, *teach.FN, *teach.F_KEYS, *teach.HELD} & teach.SPECIAL)
        self.assertTrue(set(teach.QT) <= teach.SPECIAL)
        self.assertTrue(all(teach.BECOMES[x] in teach.QT for x in teach.SPARE))

    def test_nothing_is_said_about_an_ordinary_key(self):
        said = set()
        for code in ORDINARY:
            if code in (*teach.POWER, *teach.FN, *teach.HELD, *teach.F_KEYS):
                continue
            ear = self.ear({7: code})
            ear.packet("k", 7, [(code, 1)], 0)
            said.add(json.dumps(ear.best))
        self.assertEqual(said, {'{"kind": "ordinary"}'})
        for code in teach.F_KEYS:
            ear = self.ear()
            ear.packet("k", 7, [(code, 1)], 0)
            self.assertEqual(ear.best, {"kind": "function"})
        # Shift and a letter, Windows and a letter, and a held letter that only repeats its number.
        ear = self.ear()
        ear.packet("k", 1, [(42, 1)], 0)
        self.assertIsNone(ear.best)
        ear.packet("k", 2, [(30, 1)], 0)
        self.assertEqual(ear.best, {"kind": "ordinary"})
        ear = self.ear()
        ear.packet("k", 1, [(125, 1)], 0)
        ear.packet("k", 2, [(25, 1)], 0)
        self.assertEqual(ear.best, {"kind": "windows"})
        ear = self.ear({30: 30})
        ear.packet("k", 30, [], 0)
        self.assertIsNone(ear.best)

    def test_the_better_of_two_signals_counts(self):
        ear = self.ear({0xd6: 0, 9: 113})
        ear.packet("k", 0xd6, [], 0)
        self.assertEqual((ear.best["kind"], ear.best["scan"], ear.best["can"]), ("unknown", "d6", True))
        ear.packet("other", 9, [(113, 1)], .1)
        self.assertEqual((ear.best["kind"], ear.best["keyboard"], ear.until), ("special", "other", .3))
        ear = self.ear()
        ear.driver(0)
        ear.packet("k", 5, [(240, 1)], 0)           # a laptop's driver that has no place for it
        self.assertEqual((ear.best["kind"], ear.best["can"]), ("unknown", False))
        self.assertNotIn("scan", ear.best)

    def test_a_copilot_key(self):
        ear = self.ear({0x6e: 193})
        for scan, code in ((0xdb, 125), (0x2a, 42), (0x6e, 193)):
            ear.packet("k", scan, [(code, 1)], 0)
        self.assertEqual(ear.best, {"kind": "special", "code": 193, "with": ["meta", "shift"], "can": True, "keyboard": "k", "scan": "6e"})

    def test_a_modifier_alone(self):
        ear = self.ear()
        ear.packet("k", 1, [(29, 1)], 0)
        ear.packet("k", 1, [(29, 0)], .1)
        self.assertEqual(ear.best, {"kind": "ordinary"})

    def test_a_key_that_never_came_up(self):
        """Some laptop keys never say that they came up again. Every later press is then only a repeat (2), but it did arrive."""
        ear = self.ear({0xa0: 113})
        ear.packet("k", 0xa0, [(113, 2)], 0)
        self.assertEqual((ear.best["kind"], ear.best["code"]), ("special", 113))
        ear = self.ear({28: 28})
        ear.packet("k", 28, [(28, 2)], 0)           # Enter, still held
        self.assertIsNone(ear.best)

    def test_what_drivers_say(self):
        for line, wanted in ((b"4,900,1,-;hp_wmi: Unknown key code - 0x21a8\n", True),
                             (b"6,900,1,-;dell_wmi: Unknown key with type 0x0010 and code 0x0150 pressed\n", True),
                             (b"6,900,1,-;asus_wmi: Unknown key code 0x7a\n", True),
                             (b"5,900,1,-;ideapad_acpi VPC2004:00: Unknown event: 1\n", True),
                             (b"5,900,1,-;thinkpad_acpi: unhandled HKEY event 0x6041\n", True),
                             (b"12,900,1,-;hp_wmi: Unknown key code - 0x21a8\n", False),        # not the kernel
                             (b"6,900,1,-;usb 1-1: new high-speed USB device\n", False), (b"\xff\xfe", False), (b"", False)):
            self.assertEqual(helper.driver_said(line), wanted, line)

    def test_keys_a_device_has(self):
        self.assertEqual(helper.bits("1 0"), {64})
        self.assertEqual(helper.bits("3"), {0, 1})
        self.assertEqual(helper.bits(""), set())

    def test_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            helper.FILE = f"{folder}/deep/keys.hwdb"
            entries = [{"scan": 0xd6, "was": 0, "on": "AT Translated Set 2 keyboard", "match": "evdev:atkbd:dmi:*:svnA?B:pnC D:*", "name": "mute"},
                       {"scan": 0xc0252, "was": 240, "on": "A # name", "match": "evdev:input:b0003v046DpC31C*", "name": "f14"}]
            helper.write(entries)
            text = Path(helper.FILE).read_text()
            self.assertEqual(teach.read(text), entries)
            self.assertEqual(helper.ours(), entries)
            self.assertIn(" KEYBOARD_KEY_d6=!mute\n", text)         # a laptop's own keys may never say that they came up
            self.assertIn(" KEYBOARD_KEY_c0252=f14\n", text)
            self.assertEqual(os.stat(helper.FILE).st_mode & 0o777, 0o644)
            for wrong in (text + "x", text[:-9], "hello", text.replace("=!mute", "=!a"), text.replace("KEY_d6", "KEY_1e"),
                          text + "evdev:input:*\n KEYBOARD_KEY_1e=mute\n"):
                self.assertIsNone(teach.read(wrong), wrong[-40:])
                Path(helper.FILE).write_text(wrong)
                with self.assertRaises(helper.Stop):
                    helper.ours()
            os.unlink(helper.FILE)
            os.symlink("/etc/passwd", helper.FILE)
            with self.assertRaises(helper.Stop):
                helper.ours()

    def test_a_change_that_fails_leaves_everything(self):
        entry = {"scan": 0xd6, "was": 0, "on": "x", "match": "evdev:input:b0011v0001p0001*", "name": "mute"}
        with tempfile.TemporaryDirectory() as folder, patch.object(helper, "FILE", f"{folder}/keys.hwdb"), patch.object(helper, "back") as back, \
                patch.object(helper, "apply"), patch.object(helper, "mates", return_value=[]), patch.object(helper, "say"):
            helper.write([entry])
            with patch.object(helper, "collect", return_value=False), self.assertRaises(helper.Stop):       # a full disk, for example
                helper.remove(["all"])
            self.assertEqual(helper.ours(), [entry])
            back.assert_not_called()
            with patch.object(helper, "collect", return_value=True):
                helper.remove(["all"])
            self.assertFalse(os.path.exists(helper.FILE))
            # Too long to be read again: it isn't written at all.
            with self.assertRaises(helper.Stop):
                helper.write([{**entry, "match": "evdev:atkbd:dmi:*:svn" + "A" * 255 + ":pn" + "B" * 255 + ":*"}])
            self.assertEqual(os.listdir(folder), [])
        with patch.object(helper.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 60)):
            self.assertFalse(helper.run("x"))       # so that it's put back, too

    def board(self, folder, dmi=None, name="AT Translated Set 2 keyboard", at=True, ids=("0011", "0001", "0001")):
        device = Path(folder, "event3/device")
        shutil.rmtree(device.parent, ignore_errors=True)
        (device / "id").mkdir(parents=True)
        (device / "capabilities").mkdir()
        (device / "capabilities/key").write_text("402000000 3803078f800d001 feffffdfffefffff fffffffffffffffe\n")
        (device / "name").write_text(name + "\n")
        for file, value in zip(("bustype", "vendor", "product"), ids):
            (device / "id" / file).write_text(value + "\n")
        (device / "device").mkdir()
        os.symlink("/x/atkbd" if at else "/x/hid-generic", device / "device/driver")
        helper.INPUT, helper.DMI = Path(folder), Path(folder, "modalias")
        helper.DMI.unlink(missing_ok=True)
        if dmi is not None:
            helper.DMI.write_text(dmi + "\n")
        return helper.Keyboard("event3")

    MODELS = {"dmi:bvnLENOVO:bvrN22ET78W(1.55):bd01/01/2024:br1.55:svnLENOVO:pn20L8S02E00:pvrThinkPadT480s:rvnLENOVO:": "evdev:atkbd:dmi:*:svnLENOVO:pn20L8S02E00:*",
              "dmi:bvnX:svnA*[b]?:pnC#d\\e\"f:pvr1:": "evdev:atkbd:dmi:*:svnA??b??:pnC?d?e?f:*",
              "dmi:bvnX:svnTobefilledbyO.E.M.:pnTobefilledbyO.E.M.:pvr:": "evdev:atkbd:dmi:*:svnTobefilledbyO.E.M.:pnTobefilledbyO.E.M.:*",
              "dmi:bvnX:svnA$k%k%%:pn{1}:pvr:": "evdev:atkbd:dmi:*:svnA?k?k??:pn?1?:*",
              "dmi:bvnX:svnO'Brien:pnBob's:": "evdev:input:b0011v0001p0001*",
              "dmi:bvnX:svn:pn:pvr:": "evdev:input:b0011v0001p0001*", "": "evdev:input:b0011v0001p0001*", None: "evdev:input:b0011v0001p0001*"}

    def test_odd_computers(self):
        with tempfile.TemporaryDirectory() as folder:
            for model, wanted in self.MODELS.items():
                self.assertEqual(self.board(folder, model).match(), wanted)
            usb = dict(at=False, ids=("0003", "046d", "c31c"))
            self.assertEqual(self.board(folder, "dmi:svnA:pnB:", **usb).match(), "evdev:input:b0003v046DpC31C*")
            wmi = dict(at=False, ids=("0019", "0000", "0000"))
            self.assertEqual(self.board(folder, "dmi:svnA:pnB:", "HP WMI hotkeys", **wmi).match(), "evdev:name:HP WMI hotkeys:*")
            for name in ("Bob's keys", "Ключи", ""):
                self.assertIsNone(self.board(folder, "dmi:svnA:pnB:", name, **wmi).match())
            self.assertIsNone(self.board(folder, "dmi:svnA:pnB:", at=False, ids=("00\n1", "x", "")).match())

    @unittest.skipUnless(shutil.which("systemd-hwdb"), "no systemd-hwdb here")
    def test_systemd_finds_them_again(self):
        """The real systemd-hwdb, on files of its own: every match we write fits this computer, and only the taught key is in it."""
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as system:
            helper.FILE = f"{system}/etc/udev/hwdb.d/99-vatayana-taught-keys.hwdb"
            for model, wanted in self.MODELS.items():
                helper.write([{"scan": 0xd6, "was": 0, "on": "x", "match": self.board(folder, model).match(), "name": "mute"}])
                subprocess.run(["systemd-hwdb", "--strict", "--root", system, "update"], check=True, capture_output=True)
                asked = f"evdev:atkbd:{model}" if "atkbd" in wanted else "evdev:input:b0011v0001p0001eAB41-e0,1,4,11,14,"
                query = subprocess.run(["systemd-hwdb", "--root", system, "query", asked], capture_output=True, text=True).stdout
                self.assertEqual(query, "KEYBOARD_KEY_d6=!mute\n", model)
                other = subprocess.run(["systemd-hwdb", "--root", system, "query", "evdev:atkbd:dmi:bvnX:svnOther:pnThing:"], capture_output=True, text=True).stdout
                self.assertEqual(other, "")

    def test_ctrl_z(self):
        """It would stop the helper with the keyboard in its hands, for ever."""
        listen = "import sys, time; sys.path.insert(0, sys.argv[1]); t = __import__('test-teach'); " \
                 "t.helper.listen = lambda: (print('ready', flush=True), time.sleep(20)); t.helper.main(['listen'])"
        job = subprocess.Popen([sys.executable, "-B", "-c", listen, str(ROOT / "tools")], stdout=subprocess.PIPE, process_group=0)
        self.assertEqual(job.stdout.readline(), b"ready\n")
        job.send_signal(signal.SIGTSTP)
        time.sleep(.5)
        state = Path(f"/proc/{job.pid}/stat").read_text().split(")")[1].split()[0]
        job.kill()
        job.communicate()
        self.assertNotEqual(state, "T")

    def test_hostile_questions(self):
        with tempfile.TemporaryDirectory() as folder:
            helper.FILE = f"{folder}/keys.hwdb"
            helper.INPUT = Path(folder)
            good = "event3-" + "0" * 12
            for asked in ([], ["give"], ["give", good, "d6"], ["give", good, "d6", "mute", "more"], ["listen", "x"], ["finish", "x"], ["remove"], ["", ""],
                          ["give", "../../etc", "d6", "mute"], ["give", "event3/../event4-" + "0" * 12, "d6", "mute"], ["give", good, "d6\n", "mute"],
                          ["give", good + "\n", "d6", "mute"], ["give", good, "-1", "mute"], ["give", good, "D6", "mute"], ["give", good, "123456789", "mute"],
                          ["give", good, "d6", "a"], ["give", good, "d6", "power"], ["give", good, "d6", "leftctrl"], ["give", good, "d6", "mute\n KEYBOARD_KEY_1e=mute"],
                          ["give", good, "d6", "!mute"], ["give", good, "d6", "MUTE"], ["remove", "everything"], ["remove", "zz", "x"], ["remove", "d6", "x", "y"]):
                with self.subTest(asked):
                    done = subprocess.run([sys.executable, "-I", str(HELPER), *asked], capture_output=True, timeout=20) if os.geteuid() == 0 and os.path.exists(
                        "/usr/share/vatayana/vatayana_teach.py") else None
                    if done:
                        self.assertEqual((done.returncode, done.stdout), (2, b""), done.stderr)
                    elif len(asked) == 4 and asked[0] == "give":
                        with self.assertRaises(helper.Stop) as stopped:
                            helper.give(*asked[1:])
                        self.assertEqual(stopped.exception.args[0], helper.WRONG)
            self.assertEqual(os.listdir(folder), [])


class Presses:
    """Presses keys as KWin gets them from a real keyboard: its own "fake input", spoken by hand."""

    def __init__(self):
        self.there = socket.socket(socket.AF_UNIX)
        self.there.connect(os.path.join(os.environ["XDG_RUNTIME_DIR"], os.environ["WAYLAND_DISPLAY"]))
        self.send(1, 1, struct.pack("<I", 2))
        self.send(1, 0, struct.pack("<I", 3))
        got, place = b"", None
        while place is None:
            got += self.there.recv(65536)
            place = re.search(rb"(....)\x18\0\0\0org_kde_kwin_fake_input\0(....)", got, re.S)
        self.send(2, 0, place[1] + self.text("org_kde_kwin_fake_input") + struct.pack("<II", min(struct.unpack("<I", place[2])[0], 4), 4))
        self.send(4, 0, self.text("test") * 2)

    @staticmethod
    def text(words):
        data = words.encode() + b"\0"
        return struct.pack("<I", len(data)) + data + b"\0" * (-len(data) % 4)

    def send(self, thing, what, data=b""):
        self.there.sendall(struct.pack("<II", thing, (len(data) + 8) << 16 | what) + data)

    def press(self, *codes):
        for down, order in ((1, codes), (0, codes[::-1])):
            for code in order:
                self.send(4, 10, struct.pack("<II", code, down))
                time.sleep(.02)


class Desktop(unittest.TestCase):
    """The window and KWin's shortcuts. The part of the administrator is a pretend one here: the Machine tests have the real one."""

    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication(["vatayana-teach-key"])
        cls.code = load(ROOT / "overlay/usr/bin/vatayana-teach-key", "window")
        cls.folder = Path(tempfile.mkdtemp())
        cls.code.teach.FILE = str(cls.folder / "keys.hwdb")
        helper.FILE = cls.code.teach.FILE
        cls.pressed = cls.folder / "pressed"
        apps = Path.home() / ".local/share/applications"
        apps.mkdir(parents=True, exist_ok=True)
        program = cls.folder / "press"
        program.write_text(f"#!/bin/sh\necho x >> {cls.pressed}\n")
        program.chmod(0o755)
        (apps / "org.test.pressed.desktop").write_text(f"[Desktop Entry]\nType=Application\nName=Pressed\nExec={program}\n")
        subprocess.run(["kbuildsycoca6"], capture_output=True)
        cls.keys = Presses()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder)

    def setUp(self):
        self.window = self.code.TeachKey()
        self.window.administrator = self.administrator
        self.asked = []
        self.pressed.unlink(missing_ok=True)

    def administrator(self, task, then):
        self.asked.append(task)
        entries = [] if task[-1] == "all" else helper.ours()
        if task[0] == "give":
            entries.append({"scan": int(task[2], 16), "was": 0, "on": "AT", "match": "evdev:input:b0011v0001p0001*", "name": task[3]})
        elif task[0] == "remove":
            entries = [x for x in entries if f"{x['scan']:x}" != task[1]]
        helper.write(entries)
        then({"done": True, "now": True})
        self.window.show_first()

    def times(self, *codes):
        before = self.pressed.read_text().count("x") if self.pressed.exists() else 0
        self.keys.press(*codes)
        for _ in range(20):
            now = self.pressed.read_text().count("x") if self.pressed.exists() else 0
            if now > before:
                break
            time.sleep(.1)
        return now - before

    def test_a_key_that_kde_sees(self):
        self.assertEqual(self.times(148), 0)
        self.window.show_result({"kind": "special", "code": 148, "with": [], "can": True, "keyboard": "event1-0", "scan": "d6"})
        self.window.give("app", "org.test.pressed.desktop")
        self.assertEqual((self.times(148), self.times(148), self.asked), (1, 1, []))        # no password needed
        time.sleep(3)
        self.assertIn("Launch (1)", (Path.home() / ".config/kglobalshortcutsrc").read_text().split("[org.test.pressed.desktop]")[1].split("[")[0])
        # Taught again, and with a second key for the same app.
        self.window.show_result({"kind": "special", "code": 149, "with": [], "can": False})
        self.window.give("app", "org.test.pressed.desktop")
        self.assertEqual((self.times(148), self.times(149)), (1, 1))
        self.window.taught = self.code.Taught()             # as after a restart
        self.assertEqual(len(self.window.taught.list), 2)
        self.window.remove(None, self.window.taught.find(0x10000a3))
        self.assertEqual((self.times(148), self.times(149)), (0, 1))
        self.window.remove(None, self.window.taught.find(0x10000a4))
        self.assertEqual((self.times(149), self.window.taught.list), (0, []))

    def test_a_key_that_only_the_kernel_can_change(self):
        self.window.show_result({"kind": "unknown", "code": 0, "with": [], "can": True, "keyboard": "event1-0", "scan": "d6"})
        self.window.give("app", "org.test.pressed.desktop")
        self.assertEqual(self.asked, [["give", "event1-0", "d6", "f14"]])
        self.assertEqual(self.times(184), 1)
        # A second one gets another place.
        self.window.show_result({"kind": "unknown", "code": 0, "with": [], "can": True, "keyboard": "event1-0", "scan": "d7"})
        self.window.give("app", "org.test.pressed.desktop")
        self.assertEqual(self.asked[-1][-1], "f15")
        self.assertEqual((self.times(184), self.times(185)), (1, 1))
        self.assertEqual(len(self.window.lines()[0]), 2)
        with patch.object(self.code.QMessageBox, "question", return_value=self.code.QMessageBox.StandardButton.Yes):
            self.window.remove_all()
        self.assertEqual((self.times(184), self.times(185), self.window.taught.list, self.window.lines()[0]), (0, 0, [], []))

    def test_a_copilot_key(self):
        self.assertEqual(self.times(125, 42, 193), 0)
        self.window.show_result({"kind": "special", "code": 193, "with": ["meta", "shift"], "can": True, "keyboard": "event1-0", "scan": "6e"})
        self.window.give("app", "org.test.pressed.desktop")
        code = teach.BECOMES[self.asked[-1][-1]]
        self.assertEqual((self.times(125, 42, code), self.times(code)), (1, 0))
        self.window.remove(teach.read(Path(helper.FILE).read_text())[0], self.window.taught.list[0])
        self.assertEqual(self.times(125, 42, code), 0)

    def test_windows_space_on_an_older_account(self):
        """It works at once, not only after the next sign-in."""
        import vatayana_typing
        file = Path.home() / ".local/share/applications/org.test.space.desktop"
        file.write_text((file.parent / "org.test.pressed.desktop").read_text())
        subprocess.run(["kbuildsycoca6"], capture_output=True)
        with patch.object(vatayana_typing, "NEXT", file.name), patch.object(vatayana_typing, "META_SPACE", 0x10000000 | 0x59):     # Windows+Y is free
            vatayana_typing.set_shortcut()
        self.assertEqual(self.times(125, 21), 1)
        self.code.set_shortcuts([file.name, "_launch"], [])

    def test_every_choice_exists_in_kde(self):
        """After KDE's own parts have started, each of the choices is known to it, and does what it says."""
        for choice, target in self.code.ACTIONS.items():
            known = self.code.bus(self.code.KEYS, "defaultShortcutKeys", "as", 4, *target, "", "")
            taught = self.window.taught
            self.assertTrue(taught.add(0x10000a5, choice), (choice, known))
            taught.remove(taught.list[-1])
            self.assertIsNone(self.code.answers(0x10000a5), choice)
        for name in ("mute", "volumedown", "volumeup", "micmute", "brightnessdown", "brightnessup", "kbdillumtoggle", "touchpad_toggle", "switchvideomode",
                     "print", "screenlock", "sleep", "calc"):
            self.assertTrue(self.code.answers(teach.QT[teach.BECOMES[name]]), name)       # these need nothing of this person's own

    def test_listening(self):
        """The window's side of it: the countdown, an answer, Cancel, and closing the window in the middle."""
        from PyQt6.QtCore import QEventLoop, QTimer
        from PyQt6.QtWidgets import QPushButton

        def spin(done, most=8000):
            loop, look = QEventLoop(), QTimer(interval=20)
            look.timeout.connect(lambda: done() and loop.quit())
            look.start()
            QTimer.singleShot(most, loop.quit)
            loop.exec()
            self.assertTrue(done())
        ended = self.folder / "ended"
        (self.folder / "pkexec").write_text("#!/bin/sh\nshift\nexec \"$@\"\n")
        pretend = self.folder / "listen"
        pretend.write_text(f"""#!/bin/sh
echo '{{"state": "ready", "seconds": 10}}'
if [ -e {self.folder}/answer ]; then sleep 1; cat {self.folder}/answer; else cat > /dev/null; fi
echo x > {ended}
""")
        for each in (self.folder / "pkexec", pretend):
            each.chmod(0o755)
        shown = lambda: self.window.pages.currentWidget().findChildren(self.code.heading("x").__class__)[0].text()      # noqa: E731
        with patch.object(self.code, "HELPER", str(pretend)), patch.dict(os.environ, PATH=f"{self.folder}:{os.environ['PATH']}"):
            self.window.show()
            self.window.listen()
            spin(lambda: shown() == self.code._("Press the key now"))
            spin(lambda: self.window.number.text() == "8")
            cancel, = self.window.pages.currentWidget().findChildren(QPushButton)
            cancel.click()
            spin(lambda: self.window.job is None and ended.exists())
            self.assertEqual(shown(), self.code._("Teach a key"))
            (self.folder / "answer").write_text('{"kind": "none"}\n')
            self.window.listen()
            spin(lambda: self.window.job is None)
            self.assertEqual(shown(), self.code._("Nothing arrived"))
            (self.folder / "answer").unlink()
            ended.unlink()
            self.window.listen()
            spin(lambda: shown() == self.code._("Press the key now"))
            self.window.close()
            spin(lambda: self.window.job is None and ended.exists())

    def test_apps(self):
        found = self.code.apps()
        self.assertIn("org.test.pressed.desktop", [x[2] for x in found])
        self.assertGreater(len(found), 20)


# Pretend computers

class Cable:
    """A laptop's own keyboard: the kernel's real driver (atkbd) talks to it, through /dev/userio."""

    def __init__(self):
        self.there = os.open("/dev/userio", os.O_RDWR)
        self.running = True
        threading.Thread(target=self.answer, daemon=True).start()
        os.write(self.there, bytes([1, 6]))         # translated, as every PC does it
        os.write(self.there, bytes([0, 0]))

    def send(self, *numbers):
        for number in numbers:
            os.write(self.there, bytes([2, number]))

    def answer(self):
        last = 0
        while self.running:
            if not select.select([self.there], [], [], .2)[0]:
                continue
            for asked in os.read(self.there, 16):
                self.send(0xfa)
                if asked == 0xf2 and last not in (0xed, 0xf3):
                    self.send(0xab, 0x41)
                last = asked

    def press(self, scan, up=True):
        extra = [0xe0] if scan & 0x80 else []
        self.send(*extra, scan & 0x7f)
        time.sleep(.03)
        if up:
            self.release(scan)

    def release(self, scan):
        self.send(*([0xe0] if scan & 0x80 else []), scan | 0x80)
        time.sleep(.03)

    def close(self):
        self.running = False
        time.sleep(.3)
        os.close(self.there)


class Usb:
    """A USB keyboard, with the kernel's real driver for it (hid-generic), through /dev/uhid."""
    PARTS = bytes.fromhex("05010906a1018501050719e029e71500250175019508810219002965150026650075089506810 0c0".replace(" ", "")
                          + "050c0901a1018502150026ff0319002aff037510950181 00c0".replace(" ", ""))

    # Keys for sleep instead of letters, as many keyboards have it in their second half. The kernel makes two devices of that.
    HALF = bytes.fromhex("05010980a1018501198129831500250175019503810295058101c0") + PARTS[PARTS.index(b"\x05\x0c"):]

    def __init__(self, name, vendor, product, parts=PARTS):
        self.there = os.open("/dev/uhid", os.O_RDWR | os.O_NONBLOCK)
        os.write(self.there, struct.pack("<I128s64s64sHHIIII4096s", 11, name.encode(), b"", b"", len(parts), 3, vendor, product, 1, 0, parts))

    def report(self, data):
        os.write(self.there, struct.pack("<IH4096s", 12, len(data), data))
        time.sleep(.03)

    def special(self, usage):
        self.report(struct.pack("<BH", 2, usage))
        self.report(struct.pack("<BH", 2, 0))

    def ordinary(self, usage):
        self.report(bytes([1, 0, usage, 0, 0, 0, 0, 0]))
        self.report(bytes([1, 0, 0, 0, 0, 0, 0, 0]))

    def close(self):
        os.close(self.there)


class Loose:
    """Any other device, through /dev/uinput: a laptop's hotkeys, a mouse or a power button."""

    def __init__(self, name, keys, bus=0x19, moves=False):
        self.there = os.open("/dev/uinput", os.O_RDWR)
        for kind in (1, 4, *([2] if moves else [])):
            fcntl.ioctl(self.there, 0x40045564, kind)
        fcntl.ioctl(self.there, 0x40045568, 4)
        for key in keys:
            fcntl.ioctl(self.there, 0x40045565, key)
        if moves:
            fcntl.ioctl(self.there, 0x40045566, 0)
        fcntl.ioctl(self.there, 0x405c5503, struct.pack("<HHHH80sI", bus, 0, 0, 0, name.encode(), 0))
        fcntl.ioctl(self.there, 0x5501)

    def say(self, *events):
        os.write(self.there, b"".join(struct.pack("<qqHHi", 0, 0, *x) for x in (*events, (0, 0, 0))))
        time.sleep(.02)

    def press(self, code, scan=None):
        self.say(*([(4, 4, scan)] if scan is not None else []), (1, code, 1))
        self.say((1, code, 0))

    def close(self):
        os.close(self.there)


def udev(action="add"):
    subprocess.run(["udevadm", "trigger", f"--action={action}", "--subsystem-match=input", "--settle"], check=True)


def node(name, key=None):
    """The event device whose name begins like this, and that has this key."""
    for _ in range(50):
        for file in Path("/sys/class/input").glob("event*"):
            if (file / "device/name").read_text().startswith(name) and (key is None or key in helper.bits((file / "device/capabilities/key").read_text())):
                return file.name
        time.sleep(.1)
    raise AssertionError(f"no {name}")


class Watch:
    """What the desktop would get from a keyboard."""

    def __init__(self, name):
        self.there = os.open(f"/dev/input/{name}", os.O_RDWR | os.O_NONBLOCK)

    def keys(self, wait=.4):
        found, end = [], time.monotonic() + wait
        while time.monotonic() < end:
            if select.select([self.there], [], [], .05)[0]:
                found += [(code, value) for _s, _u, kind, code, value in struct.iter_unpack("@llHHi", os.read(self.there, 24 * 64)) if kind == 1]
        return found

    def meaning(self, scan):
        return helper.meaning(self.there, scan)

    def close(self):
        os.close(self.there)


class Listening:
    def __init__(self):
        self.job = subprocess.Popen([str(HELPER_THERE), "listen"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.first = self.job.stdout.readline()
        assert json.loads(self.first)["state"] == "ready", self.first

    def answer(self):
        out = self.job.stdout.read()                # closing its input first would be Cancel
        self.job.wait(10)
        assert self.job.stderr.read() == b""
        for each in (self.job.stdin, self.job.stdout, self.job.stderr):
            each.close()
        return json.loads(out) if out else None


HELPER_THERE = Path("/usr/libexec/vatayana/teach-key")


def teach_key(*asked):
    done = subprocess.run([str(HELPER_THERE), *asked], capture_output=True, text=True, timeout=120)
    return done.returncode, json.loads(done.stdout) if done.stdout else None


class Machine(unittest.TestCase):
    """Runs inside the pretend computer, as its administrator."""

    @classmethod
    def setUpClass(cls):
        cls.cable = Cable()
        for _ in range(50):
            at = [x for x in map(helper.Keyboard, sorted(x.name for x in Path("/sys/class/input").glob("event*"))) if x.at and "i8042" not in os.path.realpath(x.device)]
            if at:
                break
            time.sleep(.2)
        cls.name = at[0].name
        udev()
        watch = Watch(cls.name)
        cls.unknown = [x for x in range(0x81, 0xfa) if watch.meaning(x) == 0 and x & 0x7f not in (0x2a, 0x36, 0x46)]
        watch.close()

    @classmethod
    def tearDownClass(cls):
        cls.cable.close()

    def tearDown(self):
        subprocess.run([str(HELPER_THERE), "remove", "all"], capture_output=True)

    def hear(self, press):
        listening = Listening()
        press()
        return listening.answer()

    def test_a_key_the_kernel_does_not_know(self):
        scan = self.unknown[0]
        watch = Watch(self.name)
        found = self.hear(lambda: self.cable.press(scan))
        self.assertEqual((found["kind"], found["scan"], found["can"]), ("unknown", f"{scan:x}", True))
        self.assertEqual(teach_key("give", found["keyboard"], found["scan"], "mute"), (0, {"done": True, "now": True}))
        watch.keys(.1)
        self.cable.press(scan, up=False)            # this kind never says that it came up
        self.assertEqual(watch.keys(), [(113, 1), (113, 0)])
        self.cable.press(scan, up=False)
        self.cable.release(scan)
        self.assertEqual(watch.keys(), [(113, 1), (113, 0)])
        # It's found again by the key it has become now, and can change once more.
        found = self.hear(lambda: self.cable.press(scan))
        self.assertEqual((found["kind"], found["code"]), ("special", 113))
        code, said = teach_key("give", found["keyboard"], found["scan"], "touchpad_toggle")
        self.assertEqual((code, said["done"]), (0, True))
        self.assertEqual(watch.meaning(scan), 530)
        entry, = teach.read(Path(teach.FILE).read_text())
        self.assertEqual((entry["was"], entry["name"]), (0, "touchpad_toggle"))
        # A restart: a new udev, and a keyboard that the kernel meets for the first time.
        watch.close()
        type(self).cable.close()
        start_udev()
        type(self).setUpClass()
        watch = Watch(self.name)
        self.assertEqual(watch.meaning(scan), 530)
        self.assertEqual(teach_key("remove", f"{scan:x}", entry["match"])[0], 0)
        self.assertEqual(watch.meaning(scan), 0)
        self.assertFalse(os.path.exists(teach.FILE))
        self.cable.press(scan)
        self.assertEqual(watch.keys(), [])
        watch.close()

    def test_the_desktop_misses_a_new_kind_of_key_until_it_starts_again(self):
        """libinput asks once which keys there are. The helper says so, and the window tells people."""
        import ctypes
        library = ctypes.CDLL("libevdev.so.2")
        usb = Usb("Other USB", 0x1234, 0x0001)
        there = node("Other USB", 30)
        udev()
        found = self.hear(lambda: self.cable.press(self.unknown[1]))
        for wanted in (False, True):
            has = helper.Keyboard(self.name).keys
            name = next(x for x, code in teach.BECOMES.items() if (code in has) == wanted and x != "unknown")
            handle, before = os.open(f"/dev/input/{self.name}", os.O_RDWR | os.O_NONBLOCK), ctypes.c_void_p()
            self.assertEqual(library.libevdev_new_from_fd(handle, ctypes.byref(before)), 0)
            self.assertEqual(teach_key("give", found["keyboard"], found["scan"], name), (0, {"done": True, "now": wanted}))
            self.assertEqual(bool(library.libevdev_has_event_code(before, 1, teach.BECOMES[name])), wanted)
            # What it then does with a press: it's kept back, or passed on.
            self.cable.press(self.unknown[1])
            passed, event = set(), ctypes.create_string_buffer(24)
            while library.libevdev_next_event(before, 2, event) >= 0:
                kind, code = struct.unpack("@HH", event.raw[16:20])
                if kind == 1:
                    passed.add(code)
            self.assertEqual(teach.BECOMES[name] in passed, wanted)
            os.close(handle)
        usb.close()
        self.assertTrue(there)

    def test_a_key_that_never_came_up(self):
        watch = Watch(self.name)
        scan = next(x for x in (0xa0, 0xae, 0xb0) if watch.meaning(x) in (113, 114, 115))
        self.cable.press(scan, up=False)            # before anyone listens
        time.sleep(1)
        found = self.hear(lambda: self.cable.press(scan, up=False))
        self.cable.release(scan)
        watch.close()
        self.assertEqual((found["kind"], found.get("scan")), ("special", f"{scan:x}"))

    def test_a_usb_key_gets_its_meaning_back(self):
        """One USB keyboard is several devices for the kernel, which know of each other's keys. They're changed in any order."""
        usb = Usb("Third USB", 0x046d, 0xc31d, Usb.HALF)
        names = node("Third USB", 142), node("Third USB", 113)
        self.assertNotEqual(*names)
        other, special = map(helper.Keyboard, names)
        entry = {"scan": 0xc00e2, "was": 113, "on": "x", "match": special.match(), "name": "f14"}
        for each in (special, other):
            there = each.open()
            helper.make(there, 0xc00e2, 184)
            os.close(there)
        with patch.object(helper, "mates", return_value=[other, special]):
            helper.back(entry)
        watch = Watch(special.name)
        usb.special(0xe2)
        self.assertEqual(watch.keys(), [(113, 1), (113, 0)])
        watch.close()
        usb.close()

    def test_it_never_keeps_the_keyboard(self):
        """An answer that nobody reads, for a program that has switched off the alarm."""
        watch = Watch(self.name)
        full, end = os.pipe()
        os.set_blocking(end, False)
        try:
            while os.write(end, b"x" * 4096):
                pass
        except BlockingIOError:
            os.set_blocking(end, True)

        def before():
            signal.signal(signal.SIGALRM, signal.SIG_IGN)
            signal.pthread_sigmask(signal.SIG_BLOCK, [signal.SIGALRM])
        job = subprocess.Popen([str(HELPER_THERE), "listen"], stdin=subprocess.PIPE, stdout=end, preexec_fn=before)
        try:
            self.assertEqual(job.wait(40), -signal.SIGALRM)
        finally:
            job.kill()
            job.wait()
            job.stdin.close()
            os.close(full)
            os.close(end)
        self.cable.press(0x30)
        self.assertEqual(watch.keys(), [(48, 1), (48, 0)])
        watch.close()

    def test_the_same_new_kind_of_key_twice(self):
        """The desktop still doesn't know it the second time, so it isn't called done then either."""
        found = self.hear(lambda: self.cable.press(self.unknown[0]))
        has = helper.Keyboard(self.name).keys
        name = next(x for x in ("touchpad_toggle", "prog4", "f18", "micmute") if teach.BECOMES[x] not in has)
        for _ in range(2):
            self.assertEqual(teach_key("give", found["keyboard"], found["scan"], name), (0, {"done": True, "now": False}))

    def test_aeroplane_mode(self):
        """Only offered where the kernel listens for it. On a built-in keyboard it doesn't, also after a restart."""
        subprocess.run(["modprobe", "mac80211_hwsim", "radios=1"], check=True)
        switch = next(x for x in Path("/sys/class/rfkill").glob("*/soft") if "hwsim" in os.path.realpath(x))

        def switches(press):
            before = switch.read_text()
            press()
            time.sleep(1.5)
            return switch.read_text() != before
        buttons = Loose("Radio buttons", (247,))
        self.assertTrue(teach.radios(node("Radio buttons")))
        self.assertTrue(switches(lambda: buttons.press(247)))
        buttons.close()
        scan = self.unknown[0]
        self.assertFalse(teach.radios(self.name))
        self.assertEqual(teach_key("give", helper.Keyboard(self.name).token(), f"{scan:x}", "rfkill")[0], 0)
        type(self).cable.close()
        type(self).setUpClass()
        watch = Watch(self.name)
        self.assertEqual(watch.meaning(scan), 247)
        watch.close()
        self.assertFalse(teach.radios(self.name))
        self.assertFalse(switches(lambda: self.cable.press(scan)))

    def test_two_usb_keyboards(self):
        first, second = Usb("First USB", 0x046d, 0xc31c), Usb("Second USB", 0x04f2, 0x0116)
        one, two = Watch(node("First USB", 113)), Watch(node("Second USB", 113))
        udev()
        found = self.hear(lambda: first.special(0x252))
        self.assertEqual((found["kind"], found["scan"], found["can"]), ("unknown", "c0252", True))
        self.assertEqual(teach_key("give", found["keyboard"], found["scan"], "f14")[0], 0)
        self.assertEqual((one.meaning(0xc0252), two.meaning(0xc0252)), (184, 240))
        first.special(0x252)
        self.assertEqual([x for x in one.keys() if x[0] != 240], [(184, 1), (184, 0)])
        # A key that works can change too, and gets its own meaning back.
        found = self.hear(lambda: second.special(0xe2))
        self.assertEqual((found["kind"], found["code"]), ("special", 113))
        self.assertEqual(teach_key("give", found["keyboard"], found["scan"], "unknown")[0], 0)
        self.assertEqual((one.meaning(0xc00e2), two.meaning(0xc00e2)), (113, 240))
        self.assertEqual(len(teach.read(Path(teach.FILE).read_text())), 2)
        # Unplugged and in again.
        one.close()
        first.close()
        time.sleep(1)
        self.assertEqual(teach_key("give", found["keyboard"].split("-")[0] + "-" + "0" * 12, "c0252", "mute"), (3, None))
        first = Usb("First USB", 0x046d, 0xc31c)
        one = Watch(node("First USB", 113))
        for _ in range(50):
            if one.meaning(0xc0252) == 184:
                break
            time.sleep(.1)
        self.assertEqual(one.meaning(0xc0252), 184)
        self.assertEqual(teach_key("remove", "all")[0], 0)
        self.assertEqual((one.meaning(0xc0252), two.meaning(0xc00e2)), (240, 113))
        for each in (one, two, first, second):
            each.close()

    def test_a_password_typed_by_mistake(self):
        watch = Watch(self.name)

        def password():
            for scan in (0x23, 0x16, 0x31, 0x14, 0x12, 0x13, 0x03, 0x1c):       # hunter2, Enter
                self.cable.press(scan)
        listening = Listening()
        password()
        self.assertEqual(listening.answer(), {"kind": "ordinary"})
        self.assertNotIn((35, 1), watch.keys())      # the first letter reached nobody else either
        self.cable.press(0x1e)
        self.assertEqual(watch.keys(), [(30, 1), (30, 0)])
        watch.close()

    def test_a_held_enter_is_left_alone(self):
        watch = Watch(self.name)
        self.cable.press(0x1c, up=False)
        threading.Timer(.8, lambda: self.cable.release(0x1c)).start()
        listening = Listening()
        self.assertIn((28, 0), watch.keys())
        listening.job.stdin.close()
        self.assertIsNone(listening.answer())
        watch.close()

    def test_cancel_time_and_a_sudden_end(self):
        watch = Watch(self.name)
        for end in ("cancel", "kill"):
            listening = Listening()
            begin = time.monotonic()
            if end == "cancel":
                listening.job.stdin.close()
            else:
                listening.job.kill()
            listening.job.wait(5)
            self.assertLess(time.monotonic() - begin, 4)
            listening.job.stdout.close()
            listening.job.stderr.close()
            self.cable.press(0x30)
            self.assertEqual(watch.keys(), [(48, 1), (48, 0)], end)
        begin = time.monotonic()
        self.assertEqual(self.hear(lambda: None), {"kind": "none"})
        self.assertLess(time.monotonic() - begin, 16)
        self.assertFalse(subprocess.run(["pgrep", "-f", "teach-key"], capture_output=True).stdout)
        watch.close()

    def test_other_devices(self):
        """A laptop's hotkeys are heard, also if they can't be changed. A mouse and a power button aren't."""
        hotkeys = Loose("HP WMI hotkeys", (113, 148, 240))
        mouse, power = Loose("Gaming mouse", (0x110, 0x111, 113), 3, True), Loose("Power Button", (116,))
        for name in ("HP WMI hotkeys", "Gaming mouse", "Power Button"):
            node(name)
        udev()
        self.assertEqual({x.called for x in helper.keyboards()} & {"HP WMI hotkeys", "Gaming mouse", "Power Button"}, {"HP WMI hotkeys"})
        self.assertEqual(self.hear(lambda: hotkeys.press(148, 5)), {"kind": "special", "code": 148, "with": [], "can": False})
        self.assertEqual(self.hear(lambda: hotkeys.press(240, 6)), {"kind": "unknown", "code": 0, "with": [], "can": False})
        self.assertEqual(self.hear(lambda: (mouse.press(113), power.press(116), hotkeys.press(113, 7)))["code"], 113)
        # udev finds such a device by its name.
        helper.FILE = teach.FILE
        helper.write([{"scan": 5, "was": 148, "on": "HP WMI hotkeys", "match": helper.Keyboard(node("HP WMI hotkeys")).match(), "name": "mute"}])
        helper.collect()
        udev("change")
        self.assertIn("KEYBOARD_KEY_5=mute", subprocess.run(["udevadm", "info", f"/sys/class/input/{node('HP WMI hotkeys')}"], capture_output=True, text=True).stdout)
        for each in (hotkeys, mouse, power):
            each.close()

    def test_a_copilot_key(self):
        def copilot():
            for scan in (0xdb, 0x2a, 0x6e):
                self.cable.press(scan, up=False)
            for scan in (0x6e, 0x2a, 0xdb):
                self.cable.release(scan)
        found = self.hear(copilot)
        self.assertEqual((found["kind"], found["code"], found["with"], found["scan"]), ("special", 193, ["meta", "shift"], "6e"))
        watch = Watch(self.name)
        self.assertEqual(teach_key("give", found["keyboard"], found["scan"], "f14")[0], 0)
        copilot()
        self.assertEqual([x for x in watch.keys() if x[1] == 1], [(125, 1), (42, 1), (184, 1)])
        watch.close()

    def test_hostile_questions(self):
        board = helper.Keyboard(self.name)
        token = board.token()
        for scan in ("1e", "10", "2", "1c", "1", "e", "1d", "38", "2a", "9d", "db", "39", "de", "3b", "c8"):
            self.assertEqual(teach_key("give", token, scan, "mute"), (4, None), scan)       # letters, Enter, Esc, Ctrl, Windows, power...
        for scan in ("ffffffff", "200"):
            self.assertIn(teach_key("give", token, scan, "mute")[0], (4, 6), scan)
        for asked in (("give", "event9999-" + token[-12:], "d6", "mute"), ("give", token[:-1] + "x", "d6", "mute"), ("remove", "d6", "evdev:*")):
            self.assertIn(teach_key(*asked)[0], (2, 3))
        self.assertFalse(os.path.exists(teach.FILE))
        # Someone else's file, or a link to one, is left alone.
        Path(teach.FILE).write_text("evdev:input:*\n KEYBOARD_KEY_1e=b\n")
        self.assertEqual(teach_key("give", token, f"{self.unknown[0]:x}", "mute")[0], 5)
        self.assertEqual(teach_key("remove", "all")[0], 5)
        self.assertIn("KEY_1e=b", Path(teach.FILE).read_text())
        os.unlink(teach.FILE)
        Path("/tmp/victim").write_text("mine")
        os.symlink("/tmp/victim", teach.FILE)
        self.assertEqual(teach_key("give", token, f"{self.unknown[0]:x}", "mute")[0], 5)
        os.unlink(teach.FILE)
        os.symlink("/tmp/victim", "/etc/udev/hwdb.d/.vatayana-taught-keys.new")
        self.assertEqual(teach_key("give", token, f"{self.unknown[0]:x}", "mute")[0], 0)
        self.assertEqual(Path("/tmp/victim").read_text(), "mine")
        # Two at the same time: both are kept.
        jobs = [subprocess.Popen([str(HELPER_THERE), "give", token, f"{x:x}", "volumeup"], stdout=subprocess.DEVNULL) for x in self.unknown[1:3]]
        self.assertEqual([x.wait(120) for x in jobs], [0, 0])
        self.assertEqual(len(teach.read(Path(teach.FILE).read_text())), 3)

    def test_cut_off_at_any_point(self):
        token, chance = helper.Keyboard(self.name).token(), random.Random(7)
        begin = time.monotonic()
        self.assertEqual(teach_key("give", token, f"{self.unknown[0]:x}", "mute")[0], 0)
        whole = time.monotonic() - begin
        for turn in range(10):
            scan = f"{self.unknown[1 + turn % 3]:x}"
            asked = ["give", token, scan, "calc"] if turn % 2 == 0 else ["remove", "all"]
            job = subprocess.Popen([str(HELPER_THERE), *asked], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            time.sleep(chance.uniform(0, whole))
            try:
                os.killpg(job.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            job.wait()
            text = Path(teach.FILE).read_text() if os.path.exists(teach.FILE) else ""
            self.assertIsNotNone(teach.read(text), text)
            self.assertEqual(teach_key("finish")[0], 0)
            known = subprocess.run(["systemd-hwdb", "query", f"evdev:atkbd:{helper.text(helper.DMI)}"], capture_output=True, text=True).stdout
            known += subprocess.run(["systemd-hwdb", "query", "evdev:input:b0011v0001p0001eAB41-"], capture_output=True, text=True).stdout
            self.assertEqual(set(re.findall(r"KEYBOARD_KEY_(\w+)=!", known)), {f"{x['scan']:x}" for x in teach.read(text)})
        # The usual ways of stopping a program don't interrupt a change.
        job = subprocess.Popen([str(HELPER_THERE), "give", token, f"{self.unknown[4]:x}", "calc"], stdout=subprocess.DEVNULL)
        time.sleep(whole / 2)
        job.terminate()
        self.assertEqual(job.wait(120), 0)


def start_udev():
    subprocess.run(["pkill", "-x", "systemd-udevd"])
    time.sleep(.5)
    shutil.rmtree("/run/udev", ignore_errors=True)
    subprocess.run(["/usr/lib/systemd/systemd-udevd", "--daemon"], check=True)


COMPUTERS = (("LENOVO", "20L8S02E00"), ("O'Brien #1", "Bob's *laptop*"), ("A [b]?* #$%k \\x", 'Pro "15" {x}/é'))
START = """
export PATH=/usr/sbin:/usr/bin
mount -t proc proc /proc; mount -t sysfs sysfs /sys; mount -t tmpfs tmpfs /run
modprobe overlay
mkdir -p /run/up /run/work /run/root /run/more
mount -t squashfs -o ro /dev/vdb /run/more
mkdir /run/t; mount -t tmpfs tmpfs /run/t; mkdir /run/t/up /run/t/work
mount -t overlay overlay -o lowerdir=/run/more/overlay:/,upperdir=/run/t/up,workdir=/run/t/work /run/root
cd /run/root
for d in proc sys dev; do mount --rbind /$d $d; done
mount -t tmpfs tmpfs run; mount -t tmpfs tmpfs tmp; mkdir -p run/w; mount --bind /run/more run/w
exec chroot . /usr/bin/python3 /run/w/tools/test-teach.py inside
"""


def inside():
    for each in ("userio", "uhid", "uinput", "hid-generic"):
        subprocess.run(["modprobe", each], check=True)
    start_udev()
    print("MODEL", helper.text(helper.DMI), "->", flush=True)
    wanted = re.search(r"teach=(\S+)", Path("/proc/cmdline").read_text())[1]
    some = ["Machine.test_a_key_the_kernel_does_not_know", "Machine.test_hostile_questions"]
    done = unittest.main(argv=["x", "-v", *(some if wanted == "some" else wanted.split(","))], exit=False)
    print("RESULT", "good" if done.result.wasSuccessful() and done.result.testsRun else "bad", flush=True)
    Path("/proc/sysrq-trigger").write_text("o")
    time.sleep(60)


def machine(iso, folder=None, only=None):
    folder = tempfile.mkdtemp(prefix="teach-", dir=folder)
    places = subprocess.run(["xorriso", "-indev", iso, "-find", "/casper", "-type", "f", "-exec", "report_lba"], capture_output=True, text=True).stdout
    found = {}
    for start, size, name in re.findall(r"lba:\s*\d+ ,\s*(\d+) ,\s*\d+ ,\s*(\d+) , '(.*?)'", places):
        found.setdefault(name, (int(start) * 2048, int(size)))      # a file over 4 GB has several lines, and is in one piece
    start, size = found["/casper/vmlinuz"]
    with open(iso, "rb") as file:
        file.seek(start)
        Path(folder, "vmlinuz").write_bytes(file.read(size))
    Path(folder, "start").write_text(START)
    subprocess.run(["mksquashfs", str(ROOT / "overlay"), str(ROOT / "tools"), f"{folder}/start", f"{folder}/more", "-quiet", "-no-progress", "-all-root"],
                   check=True, stdout=subprocess.DEVNULL)
    start, size = found["/casper/filesystem.squashfs"]
    good = True
    for number, (made, model) in enumerate(COMPUTERS):
        fast = ["-enable-kvm", "-cpu", "host"] if os.access("/dev/kvm", os.W_OK) else ["-cpu", "Nehalem"]
        first = "mkdir -p /run/x; mount -t tmpfs t /run; mkdir /run/x; mount -t squashfs /dev/vdb /run/x; . /run/x/start"
        job = subprocess.Popen(["nice", "qemu-system-x86_64", *fast, "-m", "1200", "-smp", "1", "-display", "none", "-vga", "none", "-nic", "none", "-no-reboot",
                              "-monitor", "none", "-serial", "stdio", "-kernel", f"{folder}/vmlinuz",
                              "-append", f"console=ttyS0 PYTHON_COLORS=0 quiet panic=1 root=/dev/vda rootfstype=squashfs ro teach={only or ('Machine' if number == 0 else 'some')} init=/bin/sh -- -c \"{first}\"",
                              "-smbios", f"type=1,manufacturer={made.replace(',', ',,')},product={model.replace(',', ',,')}",
                              "-blockdev", f"driver=raw,node-name=system,read-only=on,offset={start},size={size},file.driver=file,file.filename={os.path.abspath(iso)}",
                              "-device", "virtio-blk-pci,drive=system",
                              "-drive", f"file={folder}/more,format=raw,if=virtio,readonly=on"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(f"== {made} / {model}", flush=True)
        clock = threading.Timer(1500, job.kill)
        clock.start()
        said = ""
        for line in job.stdout:
            said += line.decode(errors="replace")
            print(line.decode(errors="replace").rstrip(), flush=True)
        job.wait()
        clock.cancel()
        good = good and "RESULT good" in said
    shutil.rmtree(folder)
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    if sys.argv[1:2] == ["machine"]:
        machine(*sys.argv[2:])
    elif sys.argv[1:] == ["inside"]:
        inside()
    elif sys.argv[1:2] == ["desktop"]:
        unittest.main(argv=[sys.argv[0], "Desktop", *sys.argv[2:]])
    else:
        unittest.main(argv=[sys.argv[0], "Anywhere", *sys.argv[1:]])
