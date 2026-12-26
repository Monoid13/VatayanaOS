"""Run with python3 tools/test-waiting.py. When updates wait for a cable or another connection, and that the manuals match."""
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"
DAY = 86400


class GoodTime(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        self.state = self.top / "state"
        self.state.mkdir()
        self.answers(connection=4, battery=False)
        busctl = self.top / "busctl"                    # stands in for NetworkManager and UPower
        busctl.write_text(f'#!/bin/sh\nfor name; do :; done\n[ -s "{self.top}/$name" ] && cat "{self.top}/$name"\n')
        busctl.chmod(0o755)
        self.file("machine-id", 0)
        text = (OVERLAY / "usr/libexec/vatayana/good-time").read_text()
        for old, new in (("PATH=/usr/sbin", f"PATH={self.top}:/usr/sbin"), ("state=/var/lib/vatayana", f"state={self.state}"),
                         ("/etc/machine-id", f"{self.top}/machine-id"), ("/var/lib/apt/periodic/upgrade-stamp", f"{self.top}/none"),
                         ("> /run/", f"> {self.top}/")):
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        (self.top / "good-time").write_text(text)

    def answers(self, connection=None, battery=None, level=80):
        if connection is not None:
            (self.top / "Metered").write_text(f"u {connection}\n" if connection != "" else "")
        if battery is not None:
            (self.top / "OnBattery").write_text(f"b {str(battery).lower()}\n")
            (self.top / "Percentage").write_text(f"d {level}\n")

    def file(self, name, days):
        path = self.top / name
        path.touch()
        os.utime(path, (time.time() - days * DAY,) * 2)

    def ran(self, days, *whats):
        for what in whats:
            self.file(f"state/ran-{what}", days)

    def ask(self, what="system", *more):
        done = subprocess.run(["sh", self.top / "good-time", what, *more], capture_output=True, text=True, timeout=20)
        self.assertEqual(done.stderr, "")
        self.assertEqual(done.returncode == 0, not done.stdout.strip() if not more else done.returncode == 0)
        return done.stdout.strip() or ("go" if done.returncode == 0 else "no")

    def test_plugged_in_at_home(self):
        self.assertEqual(self.ask(), "go")

    def test_a_phone(self):
        for connection, answer in ((1, "metered"), (3, "metered"), (2, "go"), (4, "go"), (0, "go")):
            self.answers(connection)
            self.assertEqual(self.ask(), answer, connection)
        self.answers(1)
        for days, answer in ((8, "metered"), (29.9, "metered"), (30.1, "go")):
            self.ran(days, "system")
            self.assertEqual(self.ask(), answer, days)

    def test_the_battery(self):
        for days, level, answer in ((0, 100, "battery"), (6.9, 100, "battery"), (7.1, 40, "go"), (7.1, 39.5, "battery"), (60, 12, "battery")):
            self.ran(days, "system")
            self.answers(battery=True, level=level)
            self.assertEqual(self.ask(), answer, (days, level))

    def test_both(self):
        self.answers(1, True)
        self.ran(10, "system")
        self.assertEqual(self.ask(), "metered")
        self.ran(31, "system")
        self.assertEqual(self.ask(), "go")

    def test_without_answers_nothing_is_held_back(self):
        self.answers("", None)
        (self.top / "OnBattery").unlink()
        self.assertEqual(self.ask(), "go")
        self.assertEqual(self.ask("apps", "start"), "go")

    def test_asking_changes_nothing(self):
        self.ask()
        self.assertEqual(list(self.state.iterdir()), [])
        self.assertFalse((self.top / "vatayana-apt.conf").exists())

    def test_once_a_day(self):
        self.assertEqual(self.ask("apps", "start"), "go")
        self.assertEqual(self.ask("apps", "start"), "no")
        self.assertEqual(self.ask("vatayana", "start"), "go")       # each on its own
        self.ran(0.9, "apps")
        self.assertEqual(self.ask("apps", "start"), "go")
        self.ran(-400, "apps")                                      # the clock was wrong
        self.assertEqual(self.ask("apps", "start"), "go")
        self.file("state/updated", 0)                               # Update now has just done it all
        self.ran(5, "apps")
        self.assertEqual(self.ask("apps", "start"), "no")

    def test_a_missed_try_is_made_up_for(self):
        self.answers(battery=True)
        self.assertEqual(self.ask("apps", "start"), "battery")
        self.answers(battery=False)
        self.assertEqual(self.ask("apps", "start"), "go")

    def test_looking_comes_before_installing(self):
        self.assertEqual(self.ask("system", "start"), "no")
        self.assertEqual(self.ask("lists", "start"), "go")
        self.assertEqual(self.ask("system", "start"), "go")
        self.ran(1.5, "system")
        self.ran(1.6, "lists")
        self.assertEqual(self.ask("system", "start"), "no")
        self.ran(1.4, "lists")
        self.assertEqual(self.ask("system", "start"), "go")

    def test_not_online_yet(self):
        self.answers(0)
        self.assertEqual(self.ask("apps", "start"), "no")
        self.assertFalse((self.state / "ran-apps").exists())
        self.ran(8, "apps")
        self.assertEqual(self.ask("apps", "start"), "go")

    def test_ubuntus_updater_is_told(self):
        rules = self.top / "vatayana-apt.conf"
        self.ask("lists", "start")
        self.assertEqual(rules.read_text().strip(), "")             # its own rules hold, so it stops when unplugged
        self.answers(battery=True)
        self.ran(8, "lists")
        self.ask("lists", "start")
        self.assertIn('OnlyOnACPower "false"', rules.read_text())
        self.assertNotIn("Metered", rules.read_text())
        self.answers(1, False)
        self.ran(31, "lists")
        self.ask("lists", "start")
        self.assertIn('Skip-Updates-On-Metered-Connections "false"', rules.read_text())
        self.assertNotIn("ACPower", rules.read_text())

    def test_every_service_asks(self):
        folder = OVERLAY / "usr/lib/systemd/system"
        for file, what in (("apt-daily.service.d/50-vatayana.conf", "lists"), ("apt-daily-upgrade.service.d/50-vatayana.conf", "system"),
                           ("vatayana-app-updates.service", "apps"), ("vatayana-update.service", "vatayana")):
            self.assertIn(f"ExecCondition=/usr/libexec/vatayana/good-time {what} start\n", (folder / file).read_text(), file)
        self.assertNotIn("good-time", (folder / "vatayana-update-everything.service").read_text())      # Update now always works
        self.assertNotIn("good-time", (OVERLAY / "usr/libexec/vatayana/update-everything").read_text())


class Shortcuts(unittest.TestCase):
    def test_disc_mount_failure_only_releases_our_own_disc(self):
        with tempfile.TemporaryDirectory() as top:
            image = Path(top, "my disc.iso")
            image.touch()
            for program, script in {
                "losetup": 'echo "$EXISTING"',
                "udisksctl": 'echo "$1" >> "$LOG"; case "$1" in loop-setup) echo "Mapped image as /dev/loop2.";; mount) exit 1;; esac',
                "blkid": "echo udf", "udevadm": "exit 0", "findmnt": "exit 1", "ark": 'echo "$1"'
            }.items():
                Path(top, program).write_text("#!/bin/sh\n" + script + "\n")
                Path(top, program).chmod(0o755)
            for disc in ("/dev/loop1", ""):
                log = Path(top, "calls")
                log.write_text("")
                result = subprocess.run(["sh", OVERLAY / "usr/bin/vatayana-open-disc", image], capture_output=True, text=True, check=True,
                                        env={**os.environ, "PATH": f"{top}:{os.environ['PATH']}", "LOG": str(log), "EXISTING": disc})
                self.assertEqual(result.stdout.strip(), str(image))
                self.assertEqual(log.read_text().splitlines(), ["mount"] if disc else ["loop-setup", "mount", "loop-delete"])

    def open(self, name, text):
        with tempfile.TemporaryDirectory() as top:
            for program in ("kdialog", "xdg-open", "kwrite"):
                Path(top, program).write_text(f'#!/bin/sh\necho "{program} $*"\n')
                Path(top, program).chmod(0o755)
            Path(top, name).write_bytes(text if isinstance(text, bytes) else text.encode())
            return subprocess.run(["sh", OVERLAY / "usr/bin/vatayana-open-link", Path(top, name)], capture_output=True, text=True, check=True,
                                  env={**os.environ, "PATH": f"{top}:{os.environ['PATH']}", "LANGUAGE": "en"}).stdout

    def test_what_each_leads_to(self):
        self.assertEqual(self.open("a.URL", "[InternetShortcut]\r\nURL=https://example.org/\r\n"), "xdg-open https://example.org/\n")
        self.assertTrue(self.open("a.url", "URL=file:///usr/bin/true\n").startswith("kwrite "))
        self.assertIn("only a shortcut", self.open("Report.LNK", "L\nURL=https://example.org/\n"))

    def test_unicode_shortcuts(self):
        page = "https://example.org/東京"
        for encoding in ("utf-16", "utf-8-sig"):
            self.assertEqual(self.open("news.url", f"URL={page}\r\n".encode(encoding)), f"xdg-open {page}\n")

    def test_files_that_only_windows_opens(self):
        for name, said in (("a.one", "onenote.com"), ("A B.CHM", "KchmViewer"), ("a.accdb", "Excel files"), ("a.MDB", "Excel files")):
            self.assertIn(said, self.open(name, "x"), name)
        self.assertIn("forward you", self.open("a.msg", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1\0"))
        self.assertTrue(self.open("de.msg", "::msgcat::mcset de Yes Ja\n").startswith("kwrite "))      # ordinary text

    def test_an_app_for_them_wins(self):
        """KDE asks an app for the exact type before one for the type above it. So we may only have the one above."""
        ours = "application/x-vatayana-only-windows"
        kinds = {kind.get("type"): kind for kind in ET.parse(OVERLAY / "usr/share/mime/packages/vatayana.xml").getroot()}
        above = {name: [x.get("type") for x in kind if x.tag.endswith("sub-class-of")] for name, kind in kinds.items()}
        self.assertEqual({name for name in above if ours in above[name]}, set(kinds) - {ours})
        opened = (OVERLAY / "usr/share/applications/vatayana-only-windows.desktop").read_text().splitlines()
        self.assertIn(f"MimeType={ours};", opened)
        chosen = (OVERLAY / "etc/xdg/mimeapps.list").read_text()
        self.assertEqual([name for name in kinds if name + "=" in chosen], [])


class Manuals(unittest.TestCase):
    def test_they_match(self):
        spec = importlib.util.spec_from_file_location("translate", ROOT / "tools/translate.py")
        translate = importlib.util.module_from_spec(spec)
        sys.dont_write_bytecode = True
        spec.loader.exec_module(translate)
        self.assertEqual(translate.manuals(), [])
        # And a step, a row or a heading too few is noticed.
        text = (OVERLAY / "usr/share/vatayana/manual.md").read_text()
        for start in (r"^3\. ", r"^\| Windows\+E ", r"^### ", r"^- \*\*Pin"):
            less = re.sub(start + r".*\n", "", text, count=1, flags=re.M)
            self.assertNotEqual(less, text)
            self.assertNotEqual(translate.shape(less), translate.shape(text), start)


if __name__ == "__main__":
    unittest.main()
