"""Run with python3 tools/test-light.py. What makes Vatayana light: packages that are left out, helpers that only start when
they're wanted, lighter settings for slower computers, and empty space on an encrypted SSD."""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"
HELPERS = OVERLAY / "usr/libexec/vatayana"
DISK = "UUID=0f5e2c1a-1111-2222-3333-444455556666"


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)

    def program(self, name, text):
        (self.top / "bin").mkdir(exist_ok=True)
        file = self.top / "bin" / name
        file.write_text("#!/bin/sh\n" + text)
        file.chmod(0o755)


class Lighter(Folder):
    """Which settings a computer gets when somebody signs in."""
    def sign_in(self, memory=16000000, card=True, dirs="/etc/xdg"):
        top = self.top
        shutil.rmtree(top / "dri", ignore_errors=True)
        (top / "dri").mkdir()
        (top / "dri/card0").touch()
        if card:
            (top / "dri/renderD128").touch()
        (top / "meminfo").unlink(missing_ok=True)
        if memory:
            (top / "meminfo").write_text(f"MemTotal:       {memory} kB\nMemFree:  1 kB\n")
        text = (OVERLAY / "etc/xdg/plasma-workspace/env/vatayana-lighter.sh").read_text()
        for old, new in (("/proc/meminfo", top / "meminfo"), ("/dev/dri", top / "dri")):
            self.assertIn(old, text)
            text = text.replace(old, str(new))
        (top / "lighter.sh").write_text(text)
        (top / "after.sh").write_text("AFTER=yes; export AFTER\n")
        # As KDE does it: plasma-sourceenv.sh reads one after the other in the same shell. -e and -u as if another script had
        # left them on: a mistake here would keep everybody from signing in.
        for how in ("-c", "-uc", "-euc") if memory else ("-c",):
            out = subprocess.run(["sh", how, 'for i in $@; do . $i >/dev/null; done; set | grep "^vatayana_" || true; env', "x", top / "lighter.sh", top / "after.sh"],
                                 env={"PATH": os.environ["PATH"], **({"XDG_CONFIG_DIRS": dirs} if dirs else {})}, capture_output=True, text=True, timeout=10)
            self.assertIn("AFTER=yes", out.stdout)
            if memory:
                self.assertEqual(out.stderr, "")
            self.assertNotIn("vatayana_", out.stdout)
            found = re.search("^XDG_CONFIG_DIRS=(.*)", out.stdout, re.M)
            found = found[1].split(":") if found else []
            # Without a graphics card, Qt waits longer for a picture before it takes a window for hidden. Nowhere else.
            self.assertEqual("QT_WAYLAND_FRAME_CALLBACK_TIMEOUT=2000" in out.stdout.splitlines(), any(x.endswith("/still") for x in found))
        for folder in found:
            if "vatayana" in folder:
                self.assertTrue((OVERLAY / folder[1:]).is_dir(), folder)
        return [x.rpartition("/")[2] if "vatayana" in x else x for x in found]

    def test_a_good_computer_stays_as_it_is(self):
        self.assertEqual(self.sign_in(), ["/etc/xdg"])
        self.assertEqual(self.sign_in(memory=7300000), ["/etc/xdg"])                    # 8 GB, and the graphics take some
        self.assertEqual(self.sign_in(dirs=None), [])
        self.assertEqual(self.sign_in(memory=None), ["/etc/xdg"])                       # not known

    def test_little_memory(self):
        self.assertEqual(self.sign_in(memory=3900000), ["effects", "/etc/xdg"])
        self.assertEqual(self.sign_in(memory=3900000, dirs="/a:/b"), ["effects", "/a", "/b"])
        self.assertEqual(self.sign_in(memory=3900000, dirs=None), ["effects", "/etc/xdg"])

    def test_no_graphics_card(self):
        self.assertEqual(self.sign_in(card=False), ["still", "/etc/xdg"])
        self.assertEqual(self.sign_in(card=False, memory=3900000), ["still", "effects", "/etc/xdg"])    # comes before the half speed

    @unittest.skipUnless(shutil.which("kreadconfig6"), "needs KDE")
    def test_a_persons_own_setting_wins(self):
        env = {**os.environ, "HOME": str(self.top), "XDG_CONFIG_HOME": str(self.top / "own"), "LC_ALL": "C.UTF-8",
               "XDG_CONFIG_DIRS": ":".join(str(OVERLAY / x) for x in ("usr/share/vatayana/lighter/effects", "etc/xdg"))}

        def read(file, group, key):
            return subprocess.run(["kreadconfig6", "--file", file, "--group", group, "--key", key], env=env, capture_output=True, text=True).stdout.strip()
        self.assertEqual(read("kdeglobals", "KDE", "AnimationDurationFactor"), "0.5")
        self.assertEqual(read("kdeglobals", "KDE", "SingleClick"), "false")             # Vatayana's others are still there
        self.assertEqual(read("kwinrc", "Plugins", "blurEnabled"), "false")
        self.assertEqual(read("kwinrc", "Plugins", "wobblywindowsEnabled"), "false")
        subprocess.run(["kwriteconfig6", "--file", "kdeglobals", "--group", "KDE", "--key", "AnimationDurationFactor", "1"], env=env, check=True, capture_output=True)
        self.assertEqual(read("kdeglobals", "KDE", "AnimationDurationFactor"), "1")
        subprocess.run(["kwriteconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", "blurEnabled", "true"], env=env, check=True, capture_output=True)
        self.assertEqual(read("kwinrc", "Plugins", "blurEnabled"), "true")


def load(file):
    loader = importlib.machinery.SourceFileLoader(file.name.replace("-", "_"), str(file))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


class EmptySpace(Folder):
    # As the installer writes it (its module fstab), with a space at the end of the line
    TABLE = "# /etc/crypttab: mappings for encrypted partitions.\n#\n# <name>               <device>      <password> <options>\n" \
            + "{:21} {:<45} {} {}\n".format("luks-0f5e2c1a", DISK, "none", "")

    def setUp(self):
        super().setUp()
        self.helper = load(HELPERS / "trim-encrypted")
        self.table, self.helper.TABLE, self.helper.DONE = self.top / "crypttab", self.top / "crypttab", self.top / "var/done"

    def run_it(self, text, mode=0o600):
        self.table.write_text(text)
        self.table.chmod(mode)
        self.helper.DONE.unlink(missing_ok=True)
        self.assertEqual(self.helper.main(), 0)
        self.assertEqual(self.table.stat().st_mode & 0o777, mode)
        self.assertEqual([x.name for x in self.top.iterdir() if "new" in x.name], [])
        return self.table.read_text()

    def test_the_installers_line(self):
        new = self.run_it(self.TABLE)
        self.assertEqual(new.splitlines()[-1].split(), ["luks-0f5e2c1a", DISK, "none", "discard"])
        self.assertEqual(new.splitlines()[:-1], self.TABLE.splitlines()[:-1])
        self.assertTrue(new.endswith("discard\n"))
        self.assertEqual(self.run_it(f"a {DISK} none luks\nb\t{DISK}\tnone"), f"a {DISK} none luks,discard\nb\t{DISK}\tnone discard")

    def test_every_other_line_stays(self):
        for line in (f"a {DISK} none luks,discard", f"a {DISK} none discard", f"a {DISK} none luks,no-read-workqueue", f"a {DISK} /key luks",
                     "a /dev/sda3 none luks", f"#a {DISK} none", f"  a {DISK} none", "swap /dev/sda4 /dev/urandom swap", "a", "", f"a {DISK}", f"a {DISK} none luks # mine",
                     f"a {DISK} none luks,swap", f"a {DISK} none -", f"a PART{DISK} none luks", f'a "{DISK}" none luks'):
            self.assertEqual(self.run_it(line + "\n"), line + "\n")

    def test_several_disks(self):
        other = DISK.replace("0f5e", "aaaa")
        text = f"# mine\n\nswap /dev/sda4 /dev/urandom swap,cipher=aes-xts-plain64\n\ta {DISK} none luks\nb {other} none\nc {other} /etc/key luks\nd {other} none luks,no-discard"
        self.assertEqual(self.run_it(text), text.replace(f"b {other} none", f"b {other} none discard"))

    def test_odd_letters(self):
        """A comment in an old encoding is allowed. It mustn't stop the update every day."""
        old = b"# Schl\xfcssel\n" + f"a {DISK} none luks\n".encode()
        self.table.write_bytes(old)
        self.assertEqual(self.helper.main(), 0)
        self.assertEqual(self.table.read_bytes(), old.replace(b"none luks", b"none luks,discard"))

    def test_windows_line_ends_stay(self):
        old = f"a {DISK} none luks\r\n".encode()
        self.table.write_bytes(old)
        self.assertEqual(self.helper.main(), 0)
        self.assertEqual(self.table.read_bytes(), old)

    def test_a_shortcut_stays(self):
        self.table.with_name("real").write_text(self.TABLE)
        self.table.symlink_to("real")
        self.assertEqual(self.helper.main(), 0)
        self.assertTrue(self.table.is_symlink())
        self.assertEqual(self.table.read_text(), self.TABLE)

    def test_cut_off_anywhere(self):
        """crypttab is always the old or the new one, and the next try finishes it."""
        new = self.helper.with_trim(self.TABLE)
        for name in ("fchmod", "fchown", "fsync", "replace", "open"):
            for problem in (OSError(28, "No space left on device"), KeyboardInterrupt()):
                self.table.write_text(self.TABLE)
                self.helper.DONE.unlink(missing_ok=True)
                with mock.patch.object(self.helper.os, name, side_effect=problem), contextlib.redirect_stderr(io.StringIO()):
                    try:
                        self.assertEqual(self.helper.main(), 1)
                        self.assertEqual([x.name for x in self.top.iterdir() if "new" in x.name], [])
                    except (OSError, KeyboardInterrupt):
                        pass
                self.assertIn(self.table.read_text(), (self.TABLE, new))
                self.assertFalse(self.helper.DONE.exists())
                self.assertEqual(self.helper.main(), 0)
                self.assertEqual(self.table.read_text(), new)

    def test_only_once(self):
        self.run_it(self.TABLE)
        self.table.write_text(self.TABLE)                               # somebody took it out again
        self.assertEqual(self.helper.main(), 0)
        self.assertEqual(self.table.read_text(), self.TABLE)

    def test_nothing_to_do(self):
        self.assertEqual(self.helper.main(), 0)                         # no crypttab at all
        self.assertFalse(self.table.exists())

    def test_a_mistake_never_gets_in(self):
        good = self.TABLE.replace("none ", "none discard")
        self.assertTrue(self.helper.same_but_for_trim(self.TABLE, good))
        for bad in (good.replace("luks-", "luks"), good.replace("0f5e", "0f5f"), good.replace("none", "None"), good + "x\n", good.replace("discard", "discard,x"), "", good.replace("#", "", 1)):
            self.assertFalse(self.helper.same_but_for_trim(self.TABLE, bad), bad)
        self.helper.with_trim = lambda text: text.replace("none", "nine")
        self.table.write_text(self.TABLE)
        real, sys.stderr = sys.stderr, open(os.devnull, "w")
        try:
            self.assertEqual(self.helper.main(), 1)
        finally:
            sys.stderr.close()
            sys.stderr = real
        self.assertEqual(self.table.read_text(), self.TABLE)
        self.assertFalse(self.helper.DONE.exists())                     # so it's tried again

    @unittest.skipUnless(Path("/usr/lib/cryptsetup/functions").exists() and Path("/usr/sbin/cryptsetup").exists() and os.getuid() == 0, "needs cryptsetup")
    def test_the_start_up_files_understand_it(self):
        """With the very functions that open the disk at start-up."""
        with open(self.top / "disk", "wb") as file:
            file.truncate(32 << 20)
        self.program("cryptsetup", 'echo "$@"\n')
        subprocess.run(["/usr/sbin/cryptsetup", "-q", "luksFormat", "--type", "luks2", "--pbkdf", "pbkdf2", "--pbkdf-force-iterations", "1000", self.top / "disk", "-"],
                       input=b"a password", check=True)
        self.run_it(self.TABLE)
        text = Path("/usr/lib/cryptsetup/functions").read_text().replace("/sbin/cryptsetup -T1", f"{self.top}/bin/cryptsetup -T1")
        (self.top / "functions").write_text(text)
        said = subprocess.run(["sh", "-c", f'. {self.top}/functions; TABFILE={self.table}\n'
                               f'one() {{ CRYPTTAB_SOURCE={self.top}/disk; crypttab_parse_options || exit 1; echo "type $CRYPTTAB_TYPE"; unlock_mapping; }}\n'
                               'crypttab_foreach_entry one'], capture_output=True, text=True)
        self.assertEqual(said.stderr, "")
        self.assertIn("type luks\n", said.stdout)
        self.assertIn("--allow-discards", said.stdout)
        self.assertRegex(said.stdout, "open -- .*/disk luks-0f5e2c1a")

    def test_the_start_up_files_are_made_again(self):
        text = (HELPERS / "after-update").read_text()
        self.assertLess(text.index("trim-encrypted"), text.index("update-initramfs"))
        self.assertRegex(text, r"find [^\n]*/etc/crypttab -newer \"/boot/initrd")
        # Before the installer makes them
        self.assertIn("trim-encrypted\"' >> root/etc/calamares/modules/shellprocess_fixconkeys_part2.conf", (ROOT / "build.sh").read_text())


class LeftOut(unittest.TestCase):
    def test_the_lists_fit(self):
        """What's left out when the ISO is built is what check-system.sh looks for, and nothing Vatayana asks for."""
        names = re.search('^unneeded="(.*)"$', (ROOT / "customise.sh").read_text(), re.M)[1].split()
        checked = re.search(r'left out" "\$\(installed ([^)]*)\)', (ROOT / "tools/check-system.sh").read_text())[1].split()
        self.assertEqual(set(names) - set(checked), set())
        wanted = " ".join(x.split("#")[0] for x in (OVERLAY / "usr/share/vatayana/packages").read_text().splitlines()).split()
        self.assertEqual(set(names) & set(wanted), set())

    def test_an_update_takes_nothing_away(self):
        """Somebody may be using it. What works in the background for nobody is only switched off."""
        self.assertNotRegex((HELPERS / "after-update").read_text(), r"apt[^\n]*\b(purge|remove|autoremove)\b")


class SwitchedOff(Folder):
    def test_only_once_and_not_what_someone_installed(self):
        text = (HELPERS / "after-update").read_text()
        text = text[text.index("if [ ! -e /var/lib/vatayana/sysstat-off"):text.index("# An encrypted SSD")]
        self.program("systemctl", f'echo "$@" >> {self.top}/log\n')
        mark, log = self.top / "sysstat-off", self.top / "log"
        (self.top / "part").write_text("set -eu\nfailed=0\n" + text.replace("/var/lib/vatayana", str(self.top)) + "\nexit $failed\n")

        def run(auto):
            self.program("apt-mark", f"{auto}\n")
            log.write_text("")
            subprocess.run(["sh", self.top / "part"], env={"PATH": f"{self.top}/bin:{os.environ['PATH']}"}, check=True)
            return log.read_text()
        self.assertIn("disable -q --now sysstat-collect.timer", run("echo sysstat"))
        self.assertEqual(run("echo sysstat"), "")               # someone switched it on again
        for auto in ("true", "echo 'E: No packages found' >&2; exit 100"):      # installed by name, or not there
            mark.unlink()
            self.assertEqual(run(auto), "")
        self.assertTrue((self.top / "quicker-start").exists())
        (self.top / "quicker-start").unlink()
        self.assertEqual(re.findall(r"^disable -q (\S+)", run("true"), re.M), ["rsyslog.service", "lm-sensors.service", "e2scrub_reap.service"])
        self.assertEqual(run("true"), "")


class Helpers(unittest.TestCase):
    def test_only_when_wanted(self):
        """The names are the ones systemd gives to what's in /etc/xdg/autostart."""
        for name in ("org.kde.kdeconnect.daemon", "org.kde.kclockd-autostart"):
            unit = "app-" + name.replace("-", "\\x2d") + "@autostart.service"
            if shutil.which("systemd-escape"):
                self.assertEqual(unit, "app-" + subprocess.run(["systemd-escape", name], capture_output=True, text=True, check=True).stdout.strip() + "@autostart.service")
            self.assertIn("\n[Unit]\nCondition", (OVERLAY / f"usr/lib/systemd/user/{unit}.d/50-vatayana.conf").read_text())
        self.assertIn("touch /var/lib/vatayana/phone-let-in", (HELPERS / "let-phone-in").read_text())



class Phone(Folder):
    """KDE's icon and helper for phones, only for people with a phone."""
    ICON = '{\n    "KPlugin": {\n        "Id": "org.kde.kdeconnect"\n    },\n    "X-Plasma-NotificationArea": "true"\n}\n'

    def icon(self, text):
        file = self.top / "metadata.json"
        if text is not None:
            file.write_text(text)
        script = (HELPERS / "phone-icon").read_text()
        real = "/usr/share/plasma/plasmoids/org.kde.kdeconnect/metadata.json"
        self.assertIn(real, script)
        code = subprocess.run(["sh", "-c", script.replace(real, str(file))], capture_output=True).returncode
        self.assertFalse((self.top / "metadata.json.new").exists())
        return code, file.read_text() if file.exists() else None

    def test_the_icon(self):
        code, once = self.icon(self.ICON)
        self.assertEqual((code, json.loads(once)), (0, {**json.loads(self.ICON), "X-Plasma-DBusActivationService": "org.kde.kdeconnect"}))
        self.assertEqual(self.icon(None), (0, once))                # a second time
        for strange in ("{}\n", "", '{ "X-Plasma-NotificationArea": '):     # KDE changed it: left as it is
            code, after = self.icon(strange)
            self.assertNotEqual(code, 0)
            self.assertEqual(after, strange)
        (self.top / "metadata.json").unlink()
        self.assertEqual(self.icon(None), (0, None))

    def test_it_is_put_right_again(self):
        self.assertIn("\n/usr/libexec/vatayana/phone-icon || true\n", (HELPERS / "switch-on").read_text())
        self.assertRegex((OVERLAY / "etc/apt/apt.conf.d/52vatayana").read_text(), r"\nDPkg::Post-Invoke [^\n]*phone-icon \|\| true")

    def test_the_helper(self):
        script = (HELPERS / "start-phone-helper").read_text()
        for old, new in (("/var/lib/vatayana", self.top), ("/usr/bin/kdeconnectd", "echo started")):
            self.assertIn(old, script)
            script = script.replace(old, str(new))

        def started():
            done = subprocess.run(["sh", "-c", script], env={"PATH": f"{self.top}/bin:{os.environ['PATH']}", "HOME": str(self.top)}, capture_output=True, text=True)
            self.assertEqual(done.returncode == 0, done.stdout == "started\n")
            return done.returncode == 0
        self.program("pgrep", "exit 1\n")
        self.assertFalse(started())
        self.program("pgrep", "exit 0\n")                       # Phone Connect is open
        self.assertTrue(started())
        self.program("pgrep", "exit 1\n")
        trusted = self.top / ".config/kdeconnect/trusted_devices"
        trusted.parent.mkdir(parents=True)
        trusted.touch()                                         # KDE makes an empty one
        self.assertFalse(started())
        trusted.write_text("[abc]\n")
        self.assertTrue(started())
        trusted.unlink()
        (self.top / "phone-let-in").touch()                     # Welcome has let phones in
        self.assertTrue(started())


if __name__ == "__main__":
    unittest.main()
