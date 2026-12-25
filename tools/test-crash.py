"""Run with python3 tools/test-crash.py. When something closes by itself: the setting that keeps the taskbar from crashing on
slow computers, and one calm message in place of those for developers."""
import configparser
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"
HELPER = OVERLAY / "usr/libexec/vatayana/closed-unexpectedly"
UNITS = OVERLAY / "usr/lib/systemd/user"


class Setting(unittest.TestCase):
    def test_the_session_and_the_lock_screen(self):
        file = OVERLAY / "etc/xdg/plasma-workspace/env/vatayana-qml.sh"
        out = subprocess.run(["sh", "-euc", f". '{file}'; env"], capture_output=True, text=True, env={"PATH": os.environ["PATH"]})
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        limit = int(re.search(r"^QV4_GC_TIMELIMIT=(.*)$", out.stdout, re.M)[1])
        self.assertGreaterEqual(limit, 1000)        # 5 is Qt's own. 0 crashes in Qt 6.10.2 too
        self.assertEqual(limit, 10000)

    def test_the_sign_in_screen(self):
        config = configparser.ConfigParser()
        config.read(OVERLAY / "etc/sddm.conf.d/zz-vatayana.conf")
        self.assertIn("QV4_GC_TIMELIMIT=10000", config["General"]["GreeterEnvironment"].split(","))
        lines = (OVERLAY / "usr/libexec/vatayana/sign-in-screen").read_text().splitlines()
        self.assertLess(lines.index(". /etc/xdg/plasma-workspace/env/vatayana-qml.sh"), next(i for i, x in enumerate(lines) if x.startswith("exec ")))


class Message(unittest.TestCase):
    """What is said after something closed by itself."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        for name in ("bin", "share/applications"):
            (self.top / name).mkdir(parents=True)

    def program(self, name, text=""):
        file = self.top / "bin" / name
        file.write_text("#!/bin/sh\n" + text)
        file.chmod(0o755)
        return str(file)

    def closed(self, unit, exe="", states=("inactive",), answer="", kdialog=1, **more):
        """What was said and done, one line for each."""
        done = self.top / "done"
        done.write_text("")
        (self.top / "states").write_text("\n".join(states) + "\n")
        for name in ("notify-send", "gio", "drkonqi-coredump-gui", "kdialog"):
            self.program(name, f'echo "{name} $*" >> {done}\n' + {"notify-send": f"echo '{answer}'\n", "kdialog": f"exit {kdialog}\n"}.get(name, ""))
        # Each time it's asked, one state further. The last one stays.
        self.program("systemctl", f'''case "$*" in *is-active*) head -1 {self.top}/states
            [ $(wc -l < {self.top}/states) = 1 ] || sed -i 1d {self.top}/states ;; *) echo "systemctl $*" >> {done} ;; esac\n''')
        self.program("kreadconfig6", 'sed -n "s/^$6=//p" "$2" | head -1\n')
        ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)     # as KDE sends it, in pieces
        noted = json.dumps({"COREDUMP_USER_UNIT": unit, "COREDUMP_EXE": exe, "_DRKONQI_SD_CURSOR": "s=1;i=2", "COREDUMP_PROC_MAPS": "x" * 20000, **more}).encode()
        for i in range(0, len(noted), 8192):
            ours.send(noted[i:i + 8192])
        ours.close()
        out = subprocess.run([sys.executable, HELPER], stdin=theirs, capture_output=True, text=True, timeout=30, env={
            "PATH": f"{self.top}/bin:{os.environ['PATH']}", "XDG_DATA_HOME": f"{self.top}/none", "XDG_DATA_DIRS": f"{self.top}/share",
            "XDG_RUNTIME_DIR": str(self.top), "HOME": "/none", "LANGUAGE": "en"})
        theirs.close()
        self.assertEqual((out.returncode, out.stdout, out.stderr), (0, "", ""))
        return done.read_text().splitlines()

    def app(self, name="org.kde.dolphin", said="Files"):
        exe = self.program(name.rpartition(".")[2])
        (self.top / f"share/applications/{name}.desktop").write_text(f"[Desktop Entry]\nName={said}\nIcon=folder\nExec={exe} %u\n")
        return exe

    def test_a_program(self):
        exe = self.app()
        for unit in ("app-org.kde.dolphin@0a1b2c.service", "app-org.kde.dolphin-1234.scope", "app-flatpak-org.kde.dolphin-77.scope", "dbus-:1.2-org.kde.dolphin@0.service"):
            said = self.closed(unit, exe)
            self.assertEqual(len(said), 1, unit)
            self.assertIn("Files closed unexpectedly What happened is noted on this computer. Nothing was sent to anyone.", said[0])

    def test_names_with_a_dash(self):
        exe = self.app("google-chrome", "Chrome")
        for unit in (r"app-google\x2dchrome@1f.service", "app-google-chrome-12.scope"):
            self.assertIn("Chrome closed unexpectedly", self.closed(unit, exe)[0], unit)

    def test_the_buttons(self):
        exe = self.app()
        self.assertEqual(self.closed("app-org.kde.dolphin@1.service", exe, answer="again")[1:], [f"gio launch {self.top}/share/applications/org.kde.dolphin.desktop"])
        self.assertEqual(self.closed("app-org.kde.dolphin@1.service", exe, answer="details")[1:], ["drkonqi-coredump-gui s=1;i=2"])

    def test_only_what_really_closed(self):
        self.app()
        self.assertEqual(self.closed("app-org.kde.dolphin@1.service", "/usr/lib/a-helper", states=("active",)), [])
        self.assertEqual(len(self.closed("app-org.kde.dolphin@1.service", "/usr/bin/python3.14")), 1)      # a script: its window is gone

    def test_silent_for_what_nobody_opened(self):
        self.app()
        for unit in ("", "init.scope", "plasma-kded6.service", "app-org.kde.dolphin@autostart.service", "app-no.such.thing@1.service", "app-../../etc/x@1.service"):
            self.assertEqual(self.closed(unit, "/usr/bin/x"), [], unit)
        self.assertEqual(self.closed("app-org.kde.dolphin@1.service", _DRKONQI_PICKUP="TRUE"), [])     # from an earlier day

    def test_the_taskbar_comes_back_silently(self):
        for states in (("active",), ("deactivating", "activating", "activating", "active"), ("inactive",)):
            self.assertEqual(self.closed("plasma-plasmashell.service", states=states), [], states)

    def test_the_taskbar_gave_up(self):
        said = self.closed("plasma-plasmashell.service", states=("activating", "failed"), kdialog=0)
        self.assertIn("Your open programs are still there.", said[0])
        self.assertEqual(said[1:], ["systemctl --user reset-failed plasma-plasmashell.service", "systemctl --user start plasma-plasmashell.service"])
        self.assertEqual(len(self.closed("plasma-plasmashell.service", states=("failed",), kdialog=2)), 1)

    def test_nothing_is_sent(self):
        code = HELPER.read_text()
        self.assertIsNone(re.search(r"http|urllib|sentry|apport|libexec/drkonqi\b", code.split('"""', 2)[2]))
        self.assertIn("\nExecStart=\nExecStart=/usr/libexec/vatayana/closed-unexpectedly\nStandardInput=socket\n",
                      (UNITS / "drkonqi-coredump-launcher@.service.d/50-vatayana.conf").read_text())
        config = configparser.ConfigParser()
        config.optionxform = str
        config.read(OVERLAY / "etc/xdg/notificationhelper")
        self.assertEqual({s: dict(config[s]) for s in config.sections()}, {"Event": {"hideApportNotifier": "true"}})     # and no other message


if __name__ == "__main__":
    unittest.main()
