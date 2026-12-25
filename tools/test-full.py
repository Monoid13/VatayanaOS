"""Run with python3 tools/test-full.py. When the memory or the disk is full: who is told what, and who isn't."""
import configparser
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"
HELPERS = OVERLAY / "usr/libexec/vatayana"
UNITS = OVERLAY / "usr/lib/systemd"
SAID = "Files was closed because the memory was full. Close programs or tabs you don't need, then open it again."
GONE = "4194305"        # a number that no program can have


def group(unit, who="1000"):
    return f"0::/user.slice/user-{who}.slice/user@{who}.service/app.slice/{unit}\n"


class Full(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        for name in ("bin", "share/applications", "notes", "proc", "home-1000", "home-1001"):
            (self.top / name).mkdir(parents=True)
        self.helper = self.top / "memory-full"
        self.helper.write_text((HELPERS / "memory-full").read_text().replace('"/proc/$', f'"{self.top}/proc/$'))
        self.done = self.top / "done"
        self.done.write_text("")
        for name, more in {"notify-send": f"cat {self.top}/answer 2>/dev/null", "kstart": ":", "drkonqi-coredump-gui": ":"}.items():
            self.program(name, f'echo "{name} $*" >> {self.done}\n{more}\n')
        self.program("kreadconfig6", 'sed -n "s/^$6=//p" "$2" | head -1\n')
        (self.top / "open").mkdir()         # the units that are still there
        self.program("systemctl", f'for unit; do :; done\n[ "$unit" = graphical-session.target ] || [ -e "{self.top}/open/$unit" ] && echo active || echo inactive\n')
        self.app("org.kde.dolphin", "Files")

    def program(self, name, text):
        file = self.top / "bin" / name
        file.write_text("#!/bin/sh\n" + text)
        file.chmod(0o755)

    def app(self, name, said):
        (self.top / f"share/applications/{name}.desktop").write_text(f"[Desktop Entry]\nName={said}\nIcon=folder\nExec=x %u\n")

    def end(self, where, number=GONE, name="x", **more):
        """What earlyoom does before it ends a program. What's in the notes afterwards."""
        (self.top / f"proc/{number}").mkdir(exist_ok=True)
        (self.top / f"proc/{number}/cgroup").write_text(where)
        out = subprocess.run(["/bin/sh", self.helper], capture_output=True, text=True, timeout=5, env={
            "PATH": "/nowhere", "RUNTIME_DIRECTORY": str(self.top / "notes"), "EARLYOOM_PID": number, "EARLYOOM_UID": "1000",
            "EARLYOOM_NAME": name, "EARLYOOM_CMDLINE": name, **more})
        self.assertEqual((out.returncode, out.stdout, out.stderr), (0, "", ""))
        return {x.name: x.read_text(errors="replace") for x in (self.top / "notes").iterdir()}

    def tell(self, who="1000", said=None):
        """What was said and done since the last time."""
        self.done.write_text("")
        out = subprocess.run([sys.executable, HELPERS / "closed-unexpectedly", "memory-full", self.top / "notes" / who],
                             capture_output=True, text=True, timeout=60, env={
            "PATH": f"{self.top}/bin:{os.environ['PATH']}", "XDG_DATA_HOME": f"{self.top}/none", "XDG_DATA_DIRS": f"{self.top}/share",
            "XDG_RUNTIME_DIR": str(self.top / f"home-{who}"), "HOME": "/none", "LANGUAGE": "en"})
        self.assertEqual((out.returncode, out.stdout, out.stderr), (0, "", ""))
        return self.done.read_text().splitlines()

    def test_a_program(self):
        self.end(group("app-org.kde.dolphin@0a.service"))
        said = self.tell()
        self.assertEqual(len(said), 1)
        self.assertIn(SAID, said[0])
        self.assertIn("-A again=Open again --", said[0])
        self.assertEqual(self.tell(), [])                       # the same note isn't read twice

    def test_the_button(self):
        (self.top / "answer").write_text("again\n")
        self.end(group("app-org.kde.dolphin@0a.service"))
        self.assertEqual(self.tell()[1:], ["kstart --application org.kde.dolphin"])

    def test_kinds_of_units(self):
        self.app("firefox_firefox", "Firefox")
        self.app("some-store_some-store", "Store")
        for unit, name in (("app-org.kde.dolphin-1234.scope", "Files"), ("app-flatpak-org.kde.dolphin-77.scope", "Files"),
                           ("app-org.kde.dolphin@1.service/its/own.group", "Files"), ("dbus-:1.2-org.kde.dolphin@0.service", "Files"),
                           ("snap.firefox.firefox-0a1b2c3d-1111-2222-3333-444455556666.scope", "Firefox"),
                           (r"snap.some\x2dstore.some\x2dstore-0a1b2c3d-1111-2222-3333-444455556666.scope", "Store"),
                           ("snap.some-store.some-store-0a1b2c3d-1111-2222-3333-444455556666.scope", "Store")):
            (self.top / "home-1000/vatayana-memory-full").unlink(missing_ok=True)
            (self.top / "notes/1000").unlink(missing_ok=True)
            self.end(group(unit))
            said = self.tell()
            self.assertEqual(len(said), 1, unit)
            self.assertIn(f"{name} was closed because", said[0], unit)

    def test_only_a_page_in_a_browser(self):
        self.end(group("app-org.kde.dolphin@1.service"))
        (self.top / "open/app-org.kde.dolphin@1.service").touch()
        self.assertEqual(self.tell(), [])

    def test_a_program_that_wont_close(self):
        self.end(group("app-org.kde.dolphin@1.service"), str(os.getpid()))
        (self.top / "open/app-org.kde.dolphin@1.service").touch()
        begin = time.monotonic()
        self.assertEqual(self.tell(), [])
        self.assertGreater(time.monotonic() - begin, 14)        # it had time to save its work

    def test_one_that_takes_a_moment(self):
        unit = self.top / "open/app-org.kde.dolphin@1.service"
        unit.touch()
        self.end(group(unit.name))
        threading.Timer(2, unit.unlink).start()
        self.assertEqual(len(self.tell()), 1)

    def test_once_a_minute(self):
        self.app("vlc", "Videos")
        for i in range(5):
            self.end(group(f"app-org.kde.dolphin@{i}.service"))
            time.sleep(0.02)
        self.end(group("app-vlc@1.service"))
        self.assertEqual([x.split(" was closed")[0].split(" -- ")[1] for x in self.tell()], ["Files", "Videos"])
        self.end(group("app-org.kde.dolphin@9.service"))
        self.assertEqual(self.tell(), [])
        memory = self.top / "home-1000/vatayana-memory-full"    # a minute later
        memory.write_text(re.sub(r"(?m)^\S+ (?=.*dolphin)", lambda m: f"{float(m[0]) - 61} ", memory.read_text()))
        time.sleep(0.02)
        self.end(group("app-org.kde.dolphin@10.service"))
        self.assertEqual(len(self.tell()), 1)

    def test_closed_while_a_message_shows(self):
        self.app("vlc", "Videos")
        note = f"{time.clock_gettime(time.CLOCK_BOOTTIME) + 0.5:.2f} {GONE} app-vlc@1.service"
        self.program("notify-send", f'echo "$*" >> {self.done}\nsleep 1\ngrep -q vlc {self.top}/notes/1000 || echo "{note}" >> {self.top}/notes/1000\n')
        self.end(group("app-org.kde.dolphin@1.service"))
        self.assertEqual(len(self.tell()), 2)

    def test_two_people(self):
        self.end(group("app-org.kde.dolphin@1.service", "1001"))        # EARLYOOM_UID says 1000, as for a program with other rights
        self.assertEqual(self.tell("1000"), [])
        self.assertEqual(len(self.tell("1001")), 1)
        for i in range(300):                                            # one keeps the computer busy, the other still hears
            notes = self.end(group(f"app-x@{i}.service", "1001"))
        self.assertLess(len(notes["1001"].splitlines()), 102)
        self.end(group("app-org.kde.dolphin@1.service", "1000"))
        self.assertEqual(len(self.tell("1000")), 1)

    def test_nothing_of_a_person(self):
        for where in ("0::/system.slice/cups.service\n", "0::/user.slice/user-1000.slice/session-2.scope\n", "0::/\n", "", "\n", "1:name=x:/y\n",
                      "0::/user.slice/user-1000.slice/user@1001.service/app.slice/app-org.kde.dolphin@1.service\n",
                      "0::/user.slice/user-../../x.slice/user@../../x.service/app-org.kde.dolphin@1.service\n",
                      "0::/user.slice/user-.slice/user@.service/app-org.kde.dolphin@1.service\n",
                      "0::/user.slice/user-1000.slice/user@1000.service\n", "0::/user.slice/user-1000.slice/user@1000.service/app.slice\n",
                      "0::/x/user.slice/user-1000.slice/user@1000.service/app-org.kde.dolphin@1.service\n"):
            self.assertEqual(self.end(where), {}, where)
        for number in ("", "x", "1/../2", "-1", "99999999"):
            self.assertEqual(self.end(group("app-org.kde.dolphin@1.service"), **{"EARLYOOM_PID": number}), {}, number)

    def test_hostile_names(self):
        for name in ("$(touch gone)", "`touch gone`", "a\n1.0 1 app-org.kde.dolphin@1.service", "../../etc/passwd", "-n", "%s%n", "\\0"):
            for unit in (f"app-{name}@1.service", f"{name}.scope", f"app-x@1.service/{name}/{name}"):
                self.assertNotIn("dolphin", self.end(group(unit), name=name).get("1000", ""), unit)
        self.end(group(r"app-..\x2f..\x2forg.kde.dolphin@1.service"))
        self.end(group(r"app-\x24\x28touch\x20gone\x29@1.service"))
        self.end(group("app-org.kde.dolphin@autostart.service"))
        self.assertEqual(self.tell(), [])
        self.assertEqual({x.name for x in (self.top / "notes").iterdir()}, {"1000"})
        self.assertTrue(all(re.fullmatch(r"[0-9]+\.[0-9]+ [0-9]+ [\w.@:\\-]+", x) for x in (self.top / "notes/1000").read_text().split("\n")[:-1]))

    def test_notes_that_make_no_sense(self):
        self.assertEqual(self.tell(), [])                       # there are none
        now = time.clock_gettime(time.CLOCK_BOOTTIME)
        (self.top / "notes/1000").write_bytes(b"\xff\n\nx y z\n1 2\n" + b"".join(b"%.2f 4194305 app-org.kde.dolphin@1.service\n" % x for x in (now - 121, now + 500))
                                              + b"%.2f 4194305 --help\n%.2f 4194305 app-org.kde.dol" % (now, now))
        self.assertEqual(self.tell(), [])                       # too old, not yet, not a unit, and half a line
        (self.top / "home-1000/vatayana-memory-full").write_text("what\n?")
        time.sleep(0.02)
        self.end(group("app-org.kde.dolphin@1.service"))        # joined to the half line
        self.end(group("app-org.kde.dolphin@2.service"))
        self.assertEqual(len(self.tell()), 1)

    def test_not_said_twice(self):
        """A program that stumbles while it's being closed also leaves a crash."""
        code = (HELPERS / "closed-unexpectedly").read_text()
        self.assertIn('MEMORY_FULL = f"/run/vatayana-memory-full/{os.getuid()}"\n', code)
        copy = self.top / "copy"
        copy.write_text(re.sub(r"(?m)^MEMORY_FULL = .*$", f'MEMORY_FULL = "{self.top}/notes/1000"', code))
        self.end(group("app-org.kde.dolphin@1.service"))
        for unit, times in (("app-org.kde.dolphin@1.service", 0), ("app-org.kde.dolphin@2.service", 1)):
            self.done.write_text("")
            subprocess.run([sys.executable, copy], input=f'{{"COREDUMP_USER_UNIT": "{unit}"}}', text=True, check=True, env={
                "PATH": f"{self.top}/bin:{os.environ['PATH']}", "XDG_DATA_DIRS": f"{self.top}/share", "HOME": "/none", "LANGUAGE": "en"})
            self.assertEqual(len(self.done.read_text().splitlines()), times, unit)


class Disk(unittest.TestCase):
    """KDE is silent about a disk that was nearly full before someone signed in, so disk-full speaks instead."""
    def said(self, *rooms, size=100000, more=""):
        with tempfile.TemporaryDirectory() as top:
            Path(top, "rooms").write_text("".join(f"{room} {size}\n" for room in rooms))
            for name, does in {"df": f'echo "Avail 1M-blocks"; head -1 {top}/rooms; sed -i 1d {top}/rooms',
                               "sleep": f"[ -s {top}/rooms ] || kill $PPID", "kstart": f'echo "kstart $*" >> {top}/log',
                               "kreadconfig6": f'case $* in {more} *minimumSpace\\ *) echo 2048 ;; *) for x; do :; done; echo "$x" ;; esac',
                               "notify-send": f'for x; do :; done; echo "$x" >> {top}/log; echo open'}.items():
                Path(top, name).write_text(f"#!/bin/sh\n{does}\n")
                Path(top, name).chmod(0o755)
            Path(top, "log").touch()
            out = subprocess.run([HELPERS / "disk-full"], capture_output=True, text=True, timeout=20,
                                 env={"PATH": f"{top}:{os.environ['PATH']}", "LANGUAGE": "en"})
            self.assertEqual(out.stderr, "")
            return Path(top, "log").read_text().splitlines()

    def test_already_full(self):
        self.assertEqual(self.said(1500, 1400, 9000), ["Only 1500 MB is left. Delete files you don't need, then empty the Recycle Bin.",
                                                       "kstart --application org.kde.filelight"])
        self.assertEqual(len(self.said(1500, 800, 700, 300, 0, 0)), 8)      # again when half of it is gone

    def test_room_enough(self):
        self.assertEqual(self.said(2048, 10), [])                           # KDE notices the rest
        self.assertEqual(self.said(600, size=10000), [])                    # a small disk: 5%
        self.assertEqual(len(self.said(400, size=10000)), 2)
        self.assertEqual(self.said("-", 10), [])

    def test_switched_off(self):
        self.assertEqual(self.said(100, more="*kded6rc*) echo false ;;"), [])


class Settings(unittest.TestCase):
    def test_older_versions_get_it(self):
        text = (HELPERS / "after-update").read_text()
        part = text[text.index('if grep -q "^EARLYOOM_ARGS'):].split("\nfi\n")[0] + "\nfi\n"
        new = next(x for x in (ROOT / "customise.sh").read_text().splitlines() if x.startswith("EARLYOOM_ARGS="))
        old, own = new.replace(" -P /usr/libexec/vatayana/memory-full", ""), "EARLYOOM_ARGS=\"-m 9 --avoid 'x'\""
        self.assertNotEqual(old, new)
        for before, after, said in ((old, new, "try-restart earlyoom.service\n"), (new, new, ""), (own, own, "")):
            with tempfile.TemporaryDirectory() as top:
                Path(top, "earlyoom").write_text(before + "\n")
                out = subprocess.run(["sh", "-c", 'systemctl() { echo "$*"; }\n' + part.replace("/etc/default/earlyoom", f"{top}/earlyoom")],
                                     capture_output=True, text=True)
                self.assertEqual((out.stdout, out.stderr, Path(top, "earlyoom").read_text()), (said, "", after + "\n"))

    def test_everything_fits_together(self):
        self.assertIn(" -P /usr/libexec/vatayana/memory-full --avoid ", (ROOT / "customise.sh").read_text())
        self.assertTrue(os.access(HELPERS / "memory-full", os.X_OK))
        self.assertIn("\nRuntimeDirectory=vatayana-memory-full\n", (UNITS / "system/earlyoom.service.d/50-vatayana.conf").read_text())
        self.assertIn("\nPathChanged=/run/vatayana-memory-full/%U\n", (UNITS / "user/vatayana-memory-full.path").read_text())
        self.assertIn("\nExecStart=/usr/libexec/vatayana/closed-unexpectedly memory-full /run/vatayana-memory-full/%U\n",
                      (UNITS / "user/vatayana-memory-full.service").read_text())
        self.assertRegex((HELPERS / "switch-on").read_text(), r"(?m)^systemctl --global enable .*\bvatayana-memory-full\.path vatayana-disk-full\.service\b")

    def test_the_disk(self):
        config = configparser.ConfigParser()
        config.optionxform = str
        config.read(OVERLAY / "etc/xdg/freespacenotifierrc")
        self.assertEqual({s: dict(config[s]) for s in config.sections()}, {"General": {"minimumSpace": "2048"}})


if __name__ == "__main__":
    unittest.main()
