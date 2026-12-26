"""Run with python3 tools/test-background.py. What happens by itself: the rules that keep apps apart are ready before the
first start, the weekly message about updates, an update that works after all, and switching off."""
import configparser
import importlib.util
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"
UNITS = OVERLAY / "usr/lib/systemd"
DAY = 86400


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / f"tools/{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        (self.top / "bin").mkdir()

    def program(self, name, text):
        file = self.top / "bin" / name
        file.write_text("#!/bin/sh\n" + text)
        file.chmod(0o755)


@unittest.skipUnless(shutil.which("zstd"), "needs zstd")
class ReadyRules(Folder):
    BASE = 0xFFFFFFFF81000000

    def setUp(self):
        super().setUp()
        self.tool = load("ready-rules")
        self.boot = self.top / "boot"
        self.boot.mkdir()

    def kernel(self, tree):
        """A pretend kernel with that list in it. {name: yes/no, 1/0, text, number or a folder}"""
        data = bytearray(b"\0" * 64)

        def text(word):
            data.extend(word.encode() + b"\0")
            return self.BASE + len(data) - len(word.encode()) - 1

        def table(entries):
            rows = b""
            for name, (kind, value) in entries.items():
                value = table(value) if kind == 5 else text(value) if kind == 2 else value
                rows += struct.pack("<QQHxxIQQ", text(name), 0, 0o444, kind, value, 0)
            data.extend(b"\0" * (-len(data) % 8))
            data.extend(rows + b"\0" * 40)
            return self.BASE + len(data) - len(rows) - 40

        top = table(tree)
        program = struct.pack("<IIQQQQQQ", 1, 5, 120, self.BASE, 0, len(data), len(data), 4096)
        elf = b"\x7fELF\2\1\1".ljust(16, b"\0") + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0, 64, 0, 0, 64, 56, 1, 0, 0, 0) + program + data
        packed = subprocess.run(["zstd", "-qc"], input=elf, capture_output=True, check=True).stdout + struct.pack("<I", len(elf))
        head = bytearray(1024)
        head[0x1F1], head[0x202:0x206] = 1, b"HdrS"
        struct.pack_into("<II", head, 0x248, 0, len(packed))
        (self.boot / "vmlinuz-9-generic").write_bytes(head + packed)
        (self.boot / "System.map-9-generic").write_text(f"{self.BASE:016x} T _text\n{top:016x} t aa_sfs_entry_features\n")

    LIST = {"policy": (5, {"set_load": (0, 1), "outofband": (3, 1), "userns": (1, 1), "gone": (0, 0)}),
            "network_v9": (5, {"tcp-fast-open": (0, 1)}), "file": (5, {"mask": (2, "create read")}), "capability": (3, 0x1FFFFFFFFFF)}

    def test_what_the_kernel_can_do(self):
        self.kernel(self.LIST)
        self.tool.features(self.top, self.top / "features")
        self.assertEqual({str(x.relative_to(self.top / "features")): x.read_text() for x in (self.top / "features").rglob("*") if x.is_file()},
                         {"policy/set_load": "yes\n", "policy/outofband": "0x000001\n", "policy/userns": "1\n", "policy/gone": "no\n",
                          "network_v9/tcp-fast-open": "yes\n", "file/mask": "create read\n", "capability": "0x1ffffffffff\n"})
        self.assertEqual(self.tool.written(self.top / "features"),
                         "capability {0x1ffffffffff\n}\nfile {mask {create read\n}\n}\nnetwork_v9 {tcp-fast-open {yes\n}\n}\n"
                         "policy {gone {no\n}\noutofband {0x000001\n}\nset_load {yes\n}\nuserns {1\n}\n}\n")

    def test_a_kernel_it_doesnt_know(self):
        """It stops the build. It never guesses."""
        self.kernel(self.LIST | {"new": (9, 0)})
        with self.assertRaises(SystemExit):
            self.tool.features(self.top, self.top / "features")
        (self.boot / "System.map-9-generic").write_text("")
        with self.assertRaises(SystemExit):
            self.tool.features(self.top, self.top / "other")

    @unittest.skipIf(os.getuid(), "needs the administrator")
    def test_the_check(self):
        self.kernel(self.LIST)
        self.tool.features(self.top, self.top / "features")
        cache = self.top / "var/cache/apparmor/12345678.0"
        rules = [self.top / "etc/apparmor.d/one", self.top / "var/lib/snapd/apparmor/profiles/snap.two"]
        for file in (*rules, self.top / "etc/apparmor.d/tunables/global", cache / "one", cache / "snap.two"):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("x")
            os.utime(file, (1000, 1000))
        (cache / ".features").write_text(self.tool.written(self.top / "features"))
        check = lambda: self.tool.check(str(self.top))
        self.assertEqual(check(), "")
        os.utime(self.top / "etc/apparmor.d/tunables/global")
        os.utime(cache / ".features", (2000, 2000))
        self.assertIn("changed after", check())
        os.utime(cache / ".features")
        self.assertEqual(check(), "")
        os.utime(rules[1], (1500, 1500))
        self.assertIn("snap.two isn't ready", check())
        os.utime(rules[1], (1000, 1000))
        (cache / "one").chmod(0o666)
        self.assertIn("someone else", check())
        (cache / "one").chmod(0o600)
        self.kernel(self.LIST | {"more": (0, 1)})
        self.assertIn("another kernel", check())


class OwnApps(Folder):
    """update-own-apps, with stand-ins for apt and Ubuntu's updater. These are all the packages there are:"""
    HERE = ["elisa", "haruna", "libreoffice-writer", "libreoffice-core", "nano", "linux-generic"]

    def update(self, names="# apps\n\nelisa\nharuna\nkwrite\nlibreoffice*\nbad name; x\n", waiting=None, look=0):
        """`waiting`: {app: what its update would do, as apt says it}"""
        self.program("dpkg-query", f"""for x in {" ".join(self.HERE)}; do case "$x" in $4) echo "ii  $x";; esac; done
                                       case kwrite in $4) echo "rc  kwrite";; esac\n""")
        lines = "".join(f"case \" $* \" in *' {app} '*) printf '%s\\n' '{does}';; esac\n" for app, does in (waiting or {}).items())
        self.program("apt-get", f"""case "$*" in "-s --only-upgrade --no-install-recommends install "*) ;; *) exit 9;; esac
                                    echo "$*" >> {self.top}/asked\n{lines}exit {look}\n""")
        self.program("unattended-upgrade", f"cat \"$APT_CONFIG\" > {self.top}/rules\n")
        for name in ("rules", "asked", "made"):
            (self.top / name).unlink(missing_ok=True)
        (self.top / "list").write_text(names) if names is not None else (self.top / "list").unlink(missing_ok=True)
        (self.top / "times").write_text('Unattended-Upgrade::OnlyOnACPower "false";\n')
        text = (OVERLAY / "usr/libexec/vatayana/update-own-apps").read_text()
        for old, new in (("list=/usr/share/vatayana/own-apps", f"list={self.top}/list"), ("/run/vatayana-own-apps.conf", f"{self.top}/made"),
                         ("cat /run/vatayana-apt.conf", f"cat {self.top}/times")):
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        subprocess.run(["sh", "-c", text], capture_output=True, timeout=20, env={"PATH": f"{self.top}/bin:{os.environ['PATH']}"})
        rules = self.top / "rules"
        return rules.read_text() if rules.exists() else None

    def allowed(self, **how):
        rules = self.update(**how)
        return rules and re.findall(r'^    "(.*)";$', rules, re.M)

    def test_only_these_and_what_they_need(self):
        waiting = {"elisa": "Inst elisa [1] (2 Ubuntu)\nInst libnew++1.0 (1 Ubuntu)\nConf elisa (2)", "libreoffice-core": "Inst libreoffice-core:amd64 [1] (2)"}
        rules = self.update(waiting=waiting)
        self.assertEqual(re.findall(r'^    "(.*)";$', rules, re.M), ["elisa$", "libnew[+][+]1[.]0$", "libreoffice-core$"])
        # Without "strict", Ubuntu's updater lets everything through.
        self.assertIn('Unattended-Upgrade::Package-Whitelist-Strict "true";', rules)
        self.assertIn('{ "${distro_id}:${distro_codename}-updates"; }', rules)
        self.assertIn('OnlyOnACPower "false"', rules)
        self.assertEqual((self.top / "asked").read_text().split("install ")[1].split(), ["elisa", "haruna", "libreoffice-writer", "libreoffice-core"])       # and not kwrite

    def test_the_system_is_left_alone(self):
        """One that would change it waits for Update now. The others go on."""
        for bad in ("Inst linux-generic [1] (2)", "Remv nano [1]", "Inst plasma-workspace [1] (2)", "Inst kwin-wayland [1] (2)", "Inst systemd [1] (2)"):
            self.assertEqual(self.allowed(waiting={"elisa": f"Inst elisa [1] (2)\n{bad}", "haruna": "Inst haruna [1] (2)"}), ["haruna$"], bad)

    def test_nothing_to_do(self):
        for how in ({}, {"names": None}, {"names": ""}, {"names": "# nothing\n"}, {"names": "*\n"}, {"names": "kwrite\n"}):
            self.assertIsNone(self.update(**how), how)
        self.assertIsNone(self.update(waiting={"elisa": "Inst elisa [1] (2)"}, look=100))       # an update was cut off

    def test_the_list(self):
        names = [x for x in (OVERLAY / "usr/share/vatayana/own-apps").read_text().splitlines() if x and not x.startswith("#")]
        self.assertIn("elisa", names)
        for name in names:
            self.assertRegex(name, r"^[a-z0-9][a-z0-9+.-]+\*?$")


class WeeklyMessage(Folder):
    SECURITY = "Inst a [1] (2 Ubuntu:26.04/resolute-updates, Ubuntu:26.04/resolute-security [amd64])\n"
    ORDINARY = "Inst b [1] (2 Ubuntu:26.04/resolute-updates [amd64])\n"
    EDGE = "Inst microsoft-edge-stable [1] (2 edge stable:stable [amd64])\n"

    def tell(self, waiting=ORDINARY, answer="open", groups="ann sudo", held="", busy="inactive", kde="", look=0, told=None, updated=None, restart=False):
        for name, text in (("id", f'echo "{groups}"'), ("kreadconfig6", f'echo "{kde}"'), ("systemctl", f'echo {busy}'),
                           ("good-time", f'echo "{held}"; [ -z "{held}" ]'), ("apt-get", f"printf '%s' '{waiting}'; exit {look}"),
                           ("notify-send", f'echo "$*" >> "{self.top}/said"; echo "{answer}"'), ("kstart", f'[ "$*" = "--application vatayana-updates" ] && touch "{self.top}/opened"')):
            self.program(name, text + "\n")
        for name in ("said", "opened", "restart", "updated", "state/vatayana-told-updates"):
            (self.top / name).unlink(missing_ok=True)
        (self.top / "state").mkdir(exist_ok=True)
        for name, days in (("state/vatayana-told-updates", told), ("updated", updated)):
            if days is not None:
                (self.top / name).touch()
                os.utime(self.top / name, (time.time() - days * DAY,) * 2)
        if restart:
            (self.top / "restart").touch()
        text = (OVERLAY / "usr/libexec/vatayana/tell-updates").read_text()
        for old, new in (("/usr/libexec/vatayana/good-time", "good-time"), ("/run/reboot-required", f"{self.top}/restart"),
                         ("/usr/share/vatayana/own-apps", str(OVERLAY / "usr/share/vatayana/own-apps")),
                         ("/var/lib/vatayana/updated", f"{self.top}/updated")):
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        done = subprocess.run(["sh", "-c", text], capture_output=True, text=True, timeout=20,
                              env={"PATH": f"{self.top}/bin:{os.environ['PATH']}", "XDG_STATE_HOME": f"{self.top}/state", "HOME": "/none", "LANGUAGE": "en"})
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))
        said = self.top / "said"
        return (said.read_text() if said.exists() else ""), (self.top / "opened").exists()

    def test_it_opens_updates(self):
        for answer in ("open", "default"):
            said, opened = self.tell(answer=answer)
            self.assertIn("Updates are ready", said)
            self.assertTrue(opened)
        self.assertEqual(self.tell(answer="")[1], False)        # closed
        code = [x for x in (OVERLAY / "usr/libexec/vatayana/tell-updates").read_text().splitlines() if not x.startswith("#")]
        self.assertNotIn("discover", "\n".join(code))

    def test_only_if_something_waits_for_someone(self):
        self.assertEqual(self.tell(waiting="")[0], "")
        self.assertEqual(self.tell(waiting=self.SECURITY + self.EDGE)[0], "")       # they install by themselves
        self.assertIn("ready", self.tell(waiting=self.SECURITY + self.ORDINARY)[0])
        self.assertIn("ready", self.tell(waiting="", look=100)[0])          # cut off: Update now puts it right
        self.assertIn("Restart to finish", self.tell(waiting="", restart=True)[0])

    def test_apps_that_update_themselves(self):
        """update-own-apps has them within a day."""
        own = "".join(self.ORDINARY.replace(" b ", f" {name} ") for name in ("elisa", "libreoffice-writer", "libreoffice"))
        self.assertEqual(self.tell(waiting=own + self.SECURITY)[0], "")
        self.assertIn("ready", self.tell(waiting=own + self.ORDINARY)[0])
        for name in ("elisa-data", "xelisa", "libreoffic", "plasma-discover"):
            self.assertIn("ready", self.tell(waiting=self.ORDINARY.replace(" b ", f" {name} "))[0], name)

    def test_once_a_week(self):
        self.assertEqual(self.tell(told=6.9)[0], "")
        self.assertIn("ready", self.tell(told=7.1)[0])
        self.assertLess(time.time() - (self.top / "state/vatayana-told-updates").stat().st_mtime, 60)
        self.assertEqual(self.tell(told=30, updated=2)[0], "")
        self.assertIn("ready", self.tell(told=-300)[0])         # the clock was wrong
        self.assertEqual(self.tell(told=1, updated=-300)[0], "")
        self.tell(waiting="")
        self.assertFalse((self.top / "state/vatayana-told-updates").exists())       # nothing said yet

    def test_not_now(self):
        for how in ({"held": "metered"}, {"held": "battery"}, {"busy": "activating"}, {"busy": "inactive; echo activating"}, {"groups": "child users"}, {"kde": "true"}):
            self.assertEqual(self.tell(**how)[0], "", how)
        self.assertIn("ready", self.tell(kde="false")[0])

    def test_not_right_after_signing_in(self):
        timer = (UNITS / "user/vatayana-tell-updates.timer").read_text()
        self.assertIn("\nOnStartupSec=20min\n", timer)
        self.assertNotIn("\nOnCalendar", timer)         # it could be due a second after signing in

    def test_kdes_own_steps_aside(self):
        ours = (UNITS / "user/app-org.kde.discover.notifier@autostart.service.d/50-vatayana.conf").read_text()
        condition = re.search(r"^ExecCondition=/bin/sh -c '(.*)'$", ours, re.M)[1]
        for said, runs in (("true", True), ("false", False), ("", False)):
            self.program("kreadconfig6", f"echo {said}\n")
            done = subprocess.run(["sh", "-c", condition], env={"PATH": f"{self.top}/bin:{os.environ['PATH']}"})
            self.assertEqual(done.returncode, 0 if runs else 1, said)       # 1 skips it. Above 254, it would be a failure
        self.assertIn("vatayana-tell-updates.timer", (OVERLAY / "usr/libexec/vatayana/switch-on").read_text())


class WorksAfterAll(Folder):
    def fixed(self, state, step, look=0, snaps="", busy="inactive"):
        for name, text in (("apt-get", f"exit {look}"), ("snap", f'printf "%s" "{snaps}"'), ("systemctl", f"echo {busy}")):
            self.program(name, text + "\n")
        file = self.top / "state"
        file.unlink(missing_ok=True)
        if state is not None:
            file.write_text(state + "\n")
        text = (OVERLAY / "usr/libexec/vatayana/update-everything").read_text()
        for old, new in (("state=/run/vatayana-updates", f"state={file}"), ("PATH=/usr/sbin", f"PATH={self.top}/bin:/usr/sbin")):
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        done = subprocess.run(["sh", "-c", text, "update-everything", "fixed", step], capture_output=True, text=True, timeout=20)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))
        return file.read_text().split() if file.exists() else None

    def test_what_works_again_is_forgotten(self):
        self.assertIsNone(self.fixed("failed apps", "apps"))
        self.assertEqual(self.fixed("failed system apps vatayana", "apps"), ["failed", "system", "vatayana"])
        self.assertIsNone(self.fixed("failed system", "system"))
        self.assertIsNone(self.fixed("failed vatayana", "vatayana"))

    def test_what_doesnt_stays(self):
        self.assertEqual(self.fixed("failed system", "vatayana"), ["failed", "system"])
        self.assertEqual(self.fixed("failed system", "system", look=100), ["failed", "system"])
        self.assertEqual(self.fixed("failed apps", "apps", snaps="Name Version"), ["failed", "apps"])
        self.assertEqual(self.fixed("failed", "apps"), ["failed"])

    def test_nothing_else_is_touched(self):
        for state in ("system", "done", None):
            self.assertEqual(self.fixed(state, "system"), state and [state])
        self.assertEqual(self.fixed("failed apps", "apps", busy="activating"), ["failed", "apps"])

    def test_every_service_tells(self):
        for file, step in (("apt-daily-upgrade.service.d/50-vatayana.conf", "system"), ("vatayana-app-updates.service", "apps"), ("vatayana-update.service", "vatayana")):
            self.assertIn(f"ExecStartPost=-/usr/libexec/vatayana/update-everything fixed {step}\n", (UNITS / "system" / file).read_text(), file)


class SwitchingOff(unittest.TestCase):
    def test_seconds(self):
        settings = configparser.ConfigParser()
        settings.read(UNITS / "system.conf.d/50-vatayana.conf")
        self.assertEqual(settings["Manager"]["DefaultTimeoutStopSec"], "20s")

    def test_what_installs_things_gets_longer(self):
        """check-system.sh asks the same of Ubuntu's own services, in the finished system."""
        for file in (UNITS / "system").rglob("*"):
            if file.is_file() and re.search(r"^ExecStart=.*(vatayana-update|update-apps|update-everything|restore-point)", file.read_text(), re.M):
                self.assertRegex(file.read_text(), r"(?m)^TimeoutStopSec=(90|30min)$", file.name)


if __name__ == "__main__":
    unittest.main()
