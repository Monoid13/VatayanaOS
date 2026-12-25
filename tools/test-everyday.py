"""Run with python3 tools/test-everyday.py. Plain app names, what a Windows installer leads to, the password boxes, shortcuts, swipes and USB drives."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"


class PlainNames(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        (self.top / "from").mkdir()
        text = (OVERLAY / "usr/libexec/vatayana/plain-names").read_text()
        self.apps = re.findall(r"^([\w.-]+)\|", text, re.M)
        text = text.replace("from=/usr/share/applications", f"from={self.top}/from").replace(
            "to=/usr/local/share/applications", f"to={self.top}/to")
        self.script = self.top / "plain-names"
        self.script.write_text(text)
        for app in self.apps:
            (self.top / "from" / f"{app}.desktop").write_text(
                "[Desktop Entry]\nName=Old\nName[de]=Alt\nName[nl]=Oud\nExec=old\nKeywords=one;two\nKeywords[de]=eins;\n"
                "\n[Desktop Action new]\nName=New window\nName[de]=Neues Fenster\n")

    def run_it(self, *args):
        return subprocess.run(["sh", self.script, *args], capture_output=True, text=True)

    def made(self, app):
        return (self.top / "to" / f"{app}.desktop").read_text()

    def test_names_and_words(self):
        self.assertEqual(self.run_it("install").returncode, 0)
        lines = self.made("org.kde.dolphin").splitlines()
        for line in ("Name=Files", "Name[de]=Dateien", "Name[zh_CN]=文件", "Name[nl]=Oud", "Name=New window", "Name[de]=Neues Fenster"):
            self.assertEqual(lines.count(line), 1, line)
        self.assertNotIn("Name[de]=Alt", lines)
        for start in ("Keywords=one;two;", "Keywords[de]=eins;"):
            words = next(x for x in lines if x.startswith(start)).split("=")[1].split(";")
            for word in ("Old", "File Explorer", "Explorer", "This", "PC", "此电脑"):
                self.assertIn(word, words)

    def test_an_app_without_words_gets_them(self):
        file = self.top / "from/org.kde.kwrite.desktop"
        file.write_text("[Desktop Entry]\nName=KWrite\nExec=kwrite\n\n[Desktop Action new]\nName=New\n")
        self.run_it("install")
        main, action = self.made("org.kde.kwrite").split("[Desktop Action new]")
        self.assertIn("Keywords=KWrite;Notepad;", main)
        self.assertNotIn("Keywords", action)

    def test_a_missing_app(self):
        (self.top / "from/org.kde.kolourpaint.desktop").unlink()
        self.assertNotEqual(self.run_it("install").returncode, 0)       # a mistake while building
        self.assertEqual(self.run_it().returncode, 0)                   # taken off by its owner
        self.assertFalse((self.top / "to/org.kde.kolourpaint.desktop").exists())
        self.assertTrue((self.top / "to/org.kde.dolphin.desktop").exists())

    def test_twice_is_the_same_as_once(self):
        self.run_it()
        once = {p.name: p.read_text() for p in (self.top / "to").iterdir()}
        self.run_it()
        self.assertEqual(once, {p.name: p.read_text() for p in (self.top / "to").iterdir()})


class WindowsPrograms(unittest.TestCase):
    def ask(self, name, answer):
        """Opens a file of that name, gives that answer, and returns what was run."""
        with tempfile.TemporaryDirectory() as top:
            Path(top, name).touch()
            for program in ("kdialog", "plasma-discover", "wine", "firefox", "vatayana-office", "libreoffice"):
                Path(top, "bin").mkdir(exist_ok=True)
                file = Path(top, "bin", program)
                file.write_text(f'#!/bin/sh\necho "{program} $*" >> "{top}/log"\n' + (f"exit {answer}\n" if program == "kdialog" else ""))
                file.chmod(0o755)
            subprocess.run(["sh", OVERLAY / "usr/bin/vatayana-run-exe", Path(top, name)], check=True, timeout=20,
                           env={**os.environ, "PATH": f"{top}/bin:{os.environ['PATH']}", "LANGUAGE": "en"})
            return Path(top, "log").read_text()

    def test_the_version_for_this_system(self):
        for name, page in (("ChromeSetup.exe", "com.google.Chrome"), ("SpotifySetup.exe", "com.spotify.Client"),
                           ("ZoomInstallerFull.exe", "us.zoom.Zoom"), ("vlc-3.0.21-win64.exe", "org.videolan.VLC"),
                           ("Thunderbird Setup 140.0.exe", "org.mozilla.thunderbird"), ("BraveBrowserSetup-ABC123.exe", "com.brave.Browser"),
                           ("inkscape-1.4.2.msi", "org.inkscape.Inkscape"), ("krita-x64-5.2.9-setup.exe", "org.kde.krita")):
            self.assertIn(f"plasma-discover --application appstream://{page}\n", self.ask(name, 0), name)

    def test_the_windows_one_anyway(self):
        said = self.ask("krita-x64-5.2.9-setup.exe", 2)
        self.assertNotIn("wine", said)
        self.assertIn("wine start /unix", self.ask("setup.exe", 0))
        self.assertNotIn("discover", self.ask("setup.exe", 0))


class PasswordBoxes(unittest.TestCase):
    def test_a_password_is_always_asked(self):
        """The same as in check-system.sh, which only runs at the end of a build."""
        for file in (OVERLAY / "usr/share/polkit-1/actions").glob("org.vatayana.*.policy"):
            for action in ET.parse(file).iter("action"):
                allowed = [action.find(f"defaults/{who}").text for who in ("allow_any", "allow_inactive", "allow_active")]
                if file.name == "org.vatayana.windows-beside.policy":
                    self.assertEqual(allowed[:2], ["no", "no"], file.name)
                else:
                    self.assertNotIn("yes", allowed, file.name)

    def test_each_asks_the_administrator_for_one_thing(self):
        for name, wanted in (("go-back", {("/usr/bin/vatayana-update", "--undo")}),
                             ("start-first", {("/usr/libexec/vatayana/windows-beside", "first")})):
            found = set()
            for action in ET.parse(OVERLAY / f"usr/share/polkit-1/actions/org.vatayana.{name}.policy").iter("action"):
                notes = {a.get("key").rsplit(".", 1)[1]: a.text for a in action.iter("annotate")}
                found.add((notes["path"], notes["argv1"]))
                self.assertEqual([action.find(f"defaults/{who}").text for who in ("allow_any", "allow_inactive", "allow_active")],
                                 ["no", "no", "auth_admin"])
            self.assertLessEqual(wanted, found)
            self.assertLessEqual({a for _path, a in found}, {"--undo", "--again", "first"})


class DeletedAccounts(unittest.TestCase):
    def test_the_pin_goes_too(self):
        """Or it would open a new account that gets the same name and number."""
        with tempfile.TemporaryDirectory() as top:
            for name, text in (("1001", '{"salt": "a", "name": "ann"}'), ("1002", '{"salt": "a", "name": "annette"}'), ("1003", '{"salt": "a", "name": "joann"}'),
                               ("1001.lock", ""), ("0", '{"salt": "a"}'), ("987654", '{"salt": "a"}')):
                Path(top, name).write_text(text)
            script = (OVERLAY / "etc/shadow-maint/userdel-post.d/vatayana-pin").read_text().replace("/var/lib/vatayana/pins", top)
            done = subprocess.run(["sh", "-c", script], env={"PATH": os.environ["PATH"], "ACTION": "userdel", "SUBJECT": "ann"}, capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            # Two are from before the name was written down. One of those belongs to somebody.
            self.assertEqual(sorted(os.listdir(top)), ["0", "1001.lock", "1002", "1003"])
            script = script.replace(top, top + "/none")
            self.assertEqual(subprocess.run(["sh", "-c", script], env={"PATH": os.environ["PATH"], "SUBJECT": "ann"}).returncode, 0)

    def test_userdel_can_run_it(self):
        """If not, userdel would say that the account couldn't be deleted."""
        self.assertTrue(os.access(OVERLAY / "etc/shadow-maint/userdel-post.d/vatayana-pin", os.X_OK))


class Shortcuts(unittest.TestCase):
    def setUp(self):
        self.keys, group = {}, ""
        for line in (OVERLAY / "etc/skel/.config/kglobalshortcutsrc").read_text().splitlines():
            if line.startswith("["):
                group = line
            elif "=" in line and not line.startswith("#"):
                name, value = line.split("=", 1)
                if "[services]" not in group:       # "what it's set to,what it was,its name"
                    self.assertEqual(value.count(","), 2, line)
                    value = value.split(",")[0]
                self.keys[group, name] = [k for k in value.split("\\t") if k != "none"]

    def test_none_is_used_twice(self):
        used = [k for keys in self.keys.values() for k in keys]
        self.assertEqual([k for k in used if used.count(k) > 1], [])

    def test_search(self):
        """KDE gives Windows+Q to something else, unless that's taken away."""
        self.assertEqual(self.keys["[plasmashell]", "activate application launcher"], ["Meta", "Alt+F1", "Meta+S", "Meta+Q"])
        self.assertEqual(self.keys["[plasmashell]", "manage activities"], [])


class Swipes(unittest.TestCase):
    FOLDER = OVERLAY / "usr/share/kwin/scripts/vatayana-gestures"

    def test_kwin_finds_it(self):
        about = json.loads((self.FOLDER / "metadata.json").read_text())
        self.assertEqual((about["KPackageStructure"], about["X-Plasma-API"], about["KPlugin"]["Id"]),
                         ("KWin/Script", "declarativescript", self.FOLDER.name))
        self.assertTrue((self.FOLDER / "contents/ui/main.qml").exists())
        plugins = (OVERLAY / "etc/xdg/kwinrc").read_text().split("[Plugins]")[1].split("\n[")[0]
        self.assertIn(f"\n{self.FOLDER.name}Enabled=true\n", plugins)


class UsbDrives(unittest.TestCase):
    RULES = OVERLAY / "usr/lib/udev/rules.d/91-vatayana-usb.rules"

    def test_only_usb(self):
        """SUBSYSTEMS!="usb" would be true for a USB drive too: one of the things it hangs on is always something else."""
        rules = [x for x in self.RULES.read_text().splitlines() if not x.startswith("#")]
        self.assertIn('SUBSYSTEMS=="usb"', rules[0])
        for rule in rules[1:]:
            self.assertIn('ENV{VATAYANA_USB}=="1"', rule)

    @unittest.skipUnless(shutil.which("udevadm"), "no udevadm")
    def test_udev_understands_it(self):
        if subprocess.run(["udevadm", "verify", "--help"], capture_output=True).returncode:
            self.skipTest("udevadm is too old")
        done = subprocess.run(["udevadm", "verify", self.RULES], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
