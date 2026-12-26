#!/usr/bin/python3
"""Run as the administrator in a disposable system: python3 tools/test-office-box.py -v

What can someone make office-box do, which runs as the administrator? Docker is a stand-in.
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REAL = HERE / "overlay/usr/libexec/vatayana/office-box"
DOCKER = r'''#!/bin/sh
top=$(dirname "$(dirname "$0")")
echo "$*" >> "$top/asked"
state() { echo "$1" > "$top/state"; }
case "$*" in
    "inspect --format {{.State.Status}} WinApps") cat "$top/state" 2>/dev/null ;;
    "inspect --format {{json .Config.Env}} WinApps") cat "$top/env" 2>/dev/null ;;
    inspect*) cat "$top/label" 2>/dev/null ;;
    "pull "*) [ ! -e "$top/offline" ] || { echo "no network" >&2; exit 1; } ;;
    "compose --file "*" up --detach") cp "$3" "$top/used"; echo "$3" > "$top/label"; state running ;;
    "compose --file "*" up --no-start") cp "$3" "$top/used"; echo "$3" > "$top/label"; state created ;;
    "compose --file "*" down"*) rm -f "$top/state" ;;
    "start WinApps"|"unpause WinApps") state running ;;
    "stop WinApps") state exited ;;
    ps*|logs*) echo "said $1" ;;
    *) echo "not expected: $*" >&2; exit 9 ;;
esac
'''
GOOD = {"password": "Va1" + "x" * 24, "region": "de-DE", "keyboard": "en-US"}


@unittest.skipUnless(os.getuid() == 0, "needs an administrator")
class OfficeBox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name in ("office-ann", "office-ben"):
            subprocess.run(["userdel", name], capture_output=True)
            subprocess.run(["useradd", "--no-create-home", "--home-dir", "/nowhere", name], check=True)
            cls.addClassCleanup(subprocess.run, ["userdel", name], capture_output=True)
        cls.ann, cls.ben = (int(subprocess.check_output(["id", "-u", name])) for name in ("office-ann", "office-ben"))

    def setUp(self):
        self.top = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.top, ignore_errors=True)
        self.top.chmod(0o755)
        self.lib, self.run_dir, self.home = self.top / "lib", self.top / "run/office", self.top / "home"
        (self.top / "bin").mkdir()
        (self.top / "run").mkdir()
        self.lib.mkdir()
        docker = self.top / "bin/docker"
        docker.write_text(DOCKER)
        docker.chmod(0o755)
        text = REAL.read_text()
        for old, new in (("/var/lib/vatayana-office", self.lib), ("/run/vatayana-office/", f"{self.run_dir}/"),
                         ("/run/vatayana-office.lock", self.top / "run/lock"), ('"PATH": "', f'"PATH": "{self.top}/bin:')):
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, str(new))
        self.program = self.top / "office-box"
        self.program.write_text(text)
        (self.lib / "owner").write_text(f"{self.ann}\n")
        subprocess.run(["usermod", "--home", self.home, "office-ann"], check=True)
        self.oem = self.home / ".local/share/vatayana-local-office/oem"
        self.oem.mkdir(parents=True)
        (self.oem / "install.bat").write_text("ours")
        self.disc = self.home / "win dows.iso"
        with self.disc.open("wb") as file:
            file.seek(32769)
            file.write(b"CD001")
            file.truncate(5 * 1000 ** 3)                # takes no room
        subprocess.run(["chown", "-R", f"{self.ann}:{self.ann}", self.home], check=True)
        self.home.chmod(0o700)
        self.addCleanup(subprocess.run, ["umount", "-l", self.run_dir / "custom.iso"], capture_output=True)

    def ask(self, *what, who=None, wishes=None):
        done = subprocess.run(["python3", "-I", self.program, *what], capture_output=True, text=True,
                              input=wishes if isinstance(wishes, str) else json.dumps(wishes) if wishes else "",
                              env={"PATH": os.environ["PATH"], "PKEXEC_UID": str(who or self.ann)})
        self.assertNotIn("Traceback", done.stderr)
        return done

    def good(self, *what, **more):
        done = self.ask(*what, **more)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def asked(self):
        file = self.top / "asked"
        said = file.read_text().splitlines() if file.exists() else []
        file.unlink(missing_ok=True)
        return [line for line in said if not line.startswith("inspect")]

    def disc_in(self):
        return f" {self.run_dir}/custom.iso " in Path("/proc/self/mountinfo").read_text()

    def state(self):
        return (self.top / "state").read_text().strip()

    def rest(self):
        """As Vatayana did before."""
        (self.top / "state").write_text("paused\n")

    def install(self, **changed):
        return self.ask("install", wishes={**GOOD, "disc": str(self.disc), **changed})

    def test_from_beginning_to_end(self):
        self.assertEqual(self.install().returncode, 0)
        used = json.loads((self.top / "used").read_text())["services"]["windows"]
        self.assertEqual(used["environment"]["PASSWORD"], GOOD["password"])
        # Windows' screen in the browser has a password, and it isn't the one for Windows.
        self.assertIn("127.0.0.1:8006:8006", used["ports"])
        self.assertRegex(used["environment"]["PASS"], "^[0-9a-f]{24}$")
        self.assertNotIn(GOOD["password"][:12], used["environment"]["PASS"])
        self.assertTrue(all(port.startswith("127.0.0.1:") for port in used["ports"]))
        self.assertNotIn("privileged", used)
        self.assertTrue(all(part["bind"] == {"create_host_path": False} for part in used["volumes"][1:]))
        shown = [part["source"] for part in used["volumes"] if isinstance(part, dict)]
        self.assertEqual(shown, [str(self.lib / "shared"), str(self.lib / "oem"), str(self.run_dir / "custom.iso")])
        with (self.run_dir / "custom.iso").open("rb") as file:
            file.seek(32769)
            self.assertEqual(file.read(5), b"CD001")
        for name in ("wishes.json", "compose.yaml"):
            self.assertEqual((self.lib / name).stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.state(), "running")
        self.good("finish")
        self.assertFalse(self.disc_in() or (self.lib / "oem").exists())
        self.assertNotIn("8006", (self.top / "used").read_text())
        self.asked()
        self.good("finish")                             # again: Windows isn't disturbed
        self.good("start")
        self.assertEqual(self.asked(), [])
        for what, now in (("start", "running"), ("stop", "exited"), ("start", "running")):
            self.rest()
            self.good(what)
            self.assertEqual(self.state(), now)
        self.assertEqual(self.asked(), ["unpause WinApps", "unpause WinApps", "stop WinApps", "unpause WinApps"])
        self.assertIn("said logs", self.good("log"))
        self.asked()
        self.good("remove")
        self.assertEqual(self.asked(), [f"compose --file {self.lib}/compose.yaml down --volumes"])
        self.assertFalse(self.lib.exists())
        self.assertEqual(self.ask("start").returncode, 3)

    def test_how_much_it_may_use(self):
        """Within what the computer has, only for its owner, and Windows stays as it was: on or off."""
        def used():
            inside = json.loads((self.top / "used").read_text())["services"]["windows"]["environment"]
            return inside["RAM_SIZE"], inside["CPU_CORES"]
        self.install()
        usual = used()
        self.assertEqual(self.ask("size", wishes={"memory": 4, "cores": 2}).returncode, 1)     # Windows is still being installed
        self.good("finish")
        self.asked()
        self.good("size", wishes={"memory": 4, "cores": 2})
        self.assertEqual((used(), self.state()), (("4G", "2"), "running"))
        self.assertEqual((self.lib / "size.json").stat().st_mode & 0o777, 0o644)
        self.assertEqual(self.asked(), [f"compose --file {self.lib}/compose.yaml up --detach"])
        self.good("stop")
        self.asked()
        self.good("size", wishes={"memory": 0, "cores": 0})
        self.assertEqual((used(), self.state()), (usual, "created"))
        self.good("start")
        self.assertEqual(self.asked(), [f"compose --file {self.lib}/compose.yaml up --no-start", "start WinApps"])
        for wrong in ({"memory": 9999, "cores": 2}, {"memory": 1, "cores": 2}, {"memory": 4, "cores": 9999}, {"memory": -4, "cores": 2}, {"memory": "4", "cores": 2},
                      {"memory": True, "cores": 2}, {"memory": 4.5, "cores": 2}, {"memory": 4}, {"memory": 4, "cores": 2, "image": "x"}, [4, 2], "null", "4"):
            self.assertEqual(self.ask("size", wishes=wrong).returncode, 2, wrong)
        self.assertNotEqual(self.ask("size", wishes="{").returncode, 0)
        self.assertEqual(self.ask("size", who=self.ben, wishes={"memory": 4, "cores": 2}).returncode, 3)
        self.assertEqual(self.asked(), [])
        for odd in ("{", '{"memory": 9999, "cores": 1}', "[]"):            # the file was damaged, or memory was taken out
            (self.lib / "size.json").write_text(odd)
            self.good("stop")
            (self.top / "label").write_text("another")
            self.good("start")
            self.good("size", wishes={"memory": 0, "cores": 0})
            self.assertEqual(used(), usual)

    def test_someone_else(self):
        self.install()
        self.asked()
        for what in ("install", "finish", "start", "stop", "log", "remove"):
            self.assertEqual(self.ask(what, who=self.ben).returncode, 3, what)
        (self.lib / "owner").unlink()
        self.assertEqual(self.ask("log").returncode, 3)
        self.assertEqual(self.asked(), [])

    def test_odd_questions(self):
        for what in ([], ["log", "more"], ["exec"], ["pause"], ["status"], ["--help"]):
            self.assertEqual(self.ask(*what).returncode, 2)
        for changed in ({"password": 'x", "privileged": true, "a": "' + "b" * 9}, {"password": "short"}, {"region": "de-DE\n"}, {"region": 5},
                        {"keyboard": "../.."}, {"disc": "relative.iso"}, {"privileged": "true"}):
            self.assertEqual(self.install(**changed).returncode, 2, changed)
        for text in ("", "[]", "{", '"x"', "null"):
            self.assertNotEqual(self.ask("install", wishes=text).returncode, 0)
        self.assertNotEqual(self.install(disc="").returncode, 0)
        self.assertEqual(self.asked(), [])

    def test_a_disc_that_is_not_theirs(self):
        hidden = self.top / "hidden"
        hidden.mkdir(mode=0o700)
        secret = hidden / "secret.iso"
        with secret.open("wb") as file:
            file.seek(32769)
            file.write(b"CD001")
            file.truncate(5 * 1000 ** 3)
        secret.chmod(0o600)
        link, pipe, small = self.home / "link.iso", self.home / "pipe.iso", self.home / "small.iso"
        link.symlink_to(secret)
        os.mkfifo(pipe)
        os.chown(pipe, self.ann, self.ann)
        small.write_bytes(b"x")
        small.chmod(0o644)
        for disc in (secret, link, pipe, small, self.home, "/dev/zero", self.home / "gone.iso"):
            self.assertEqual(self.install(disc=str(disc)).returncode, 4, disc)
            self.assertFalse(self.disc_in())
        self.assertEqual(self.asked(), [])

    def test_the_disc_is_swapped_afterwards(self):
        """After a restart the disc is looked at again, with the person's rights, and nothing else is shown instead."""
        self.install()
        self.good("stop")
        subprocess.run(["umount", "-l", self.run_dir / "custom.iso"], check=True)
        self.disc.rename(self.home / "old")
        self.disc.symlink_to("/etc/shadow")
        (self.run_dir / "custom.iso").unlink()
        (self.run_dir / "custom.iso").mkdir()           # Docker makes one when it starts by itself, and the file is missing
        self.assertEqual(self.ask("start").returncode, 4)
        self.assertEqual(self.state(), "exited")
        self.disc.unlink()
        (self.home / "old").rename(self.disc)
        self.good("start")
        self.assertTrue(self.disc_in())

    def test_files_for_windows(self):
        """Only small, ordinary files of that person are copied."""
        (self.oem / "shadow").symlink_to("/etc/shadow")
        self.assertNotEqual(self.install().returncode, 0)
        self.assertFalse((self.lib / "oem/shadow").exists())
        (self.oem / "shadow").unlink()
        (self.oem / "folder").mkdir()
        self.assertNotEqual(self.install().returncode, 0)
        shutil.rmtree(self.oem / "folder")
        shutil.rmtree(self.oem)
        self.oem.symlink_to("/root")
        self.assertNotEqual(self.install().returncode, 0)
        self.assertFalse((self.top / "used").exists())

    def test_what_the_person_can_read(self):
        """How Windows is getting on, without a password. Not how the box is made: Windows' password is in there."""
        self.lib.chmod(0o755)                           # as install-winapps-tools makes it
        self.install()
        (self.lib / "shared/status").write_text("done \r\n")

        def read(name):
            return subprocess.run(["setpriv", f"--reuid={self.ann}", f"--regid={self.ann}", "--clear-groups", "cat", self.lib / name],
                                  capture_output=True, text=True, cwd="/")
        self.assertIn("done", read("shared/status").stdout)
        for name in ("wishes.json", "compose.yaml"):
            self.assertNotEqual(read(name).returncode, 0, name)

    def test_no_internet(self):
        (self.top / "offline").touch()
        done = self.install()
        self.assertEqual((done.returncode, done.stderr), (1, "no network\n"))
        (self.top / "offline").unlink()
        self.assertEqual(self.install().returncode, 0)

    def test_from_before_this_helper(self):
        """The Windows that's there stays, and isn't restarted while it's in use."""
        (self.top / "state").write_text("running\n")
        (self.top / "label").write_text(f"{self.home}/.config/winapps/compose.yaml\n")
        (self.top / "env").write_text(json.dumps(["PATH=/bin", *(f"{key.upper()}={text}" for key, text in GOOD.items())]))
        self.assertEqual(self.install().returncode, 3)
        self.good("finish")
        self.assertEqual(json.loads((self.lib / "wishes.json").read_text()), {**GOOD, "disc": ""})
        self.good("start")
        self.assertEqual(self.asked(), [])
        self.good("stop")
        self.good("start")
        self.assertEqual(self.asked(), ["stop WinApps", f"compose --file {self.lib}/compose.yaml up --detach"])
        self.assertIn('"name": "winapps"', (self.top / "used").read_text())          # so it's the same data

    def test_two_at_once(self):
        self.install()
        self.rest()
        jobs = [subprocess.Popen(["python3", "-I", self.program, "start"], env={"PATH": os.environ["PATH"], "PKEXEC_UID": str(self.ann)})
                for _ in range(5)]
        self.assertEqual([job.wait() for job in jobs], [0] * 5)
        self.assertEqual(self.asked().count("unpause WinApps"), 1)


if __name__ == "__main__":
    unittest.main()
