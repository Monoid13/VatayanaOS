"""Run with python3 tools/test-update.py. All system files live in a temporary folder.
It needs ssh-keygen (the package openssh-client), to try good and bad signatures."""
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
SCRIPT = HERE / "overlay/usr/bin/vatayana-update"
CONFIG = "etc/xdg/example"
APP = "usr/bin/example"


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.base, self.new = folder / "root", folder / "new"
        u = self.u = ModuleType("updater")
        exec(compile(SCRIPT.read_bytes(), SCRIPT, "exec"), vars(u))
        u.root = lambda: self.base
        u.STATE = folder / "state"
        u.STATE.mkdir()
        u.UNFINISHED = u.STATE / "unfinished"
        u.PLACED = u.STATE / "placed"
        u.TARGET, u.UNDONE = u.STATE / "target", u.STATE / "undone-versions"
        self.before = u.STATE / "previous"
        self.enterContext(patch.object(u.os, "sync"))
        self.write(self.base, "1")
        self.write(self.new, "2")

    def write(self, root, version, keys=None):
        lines = []
        for name in (CONFIG, APP, self.u.VERSION, *([self.u.KEYS] if keys else [])):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(keys if name == self.u.KEYS else version)
            if name == APP:
                path.chmod(0o755)
            lines.append(f"{self.u.fingerprint(path)}  {name}\n")
        (root / self.u.MANIFEST).write_text("".join(lines))

    def apply(self):
        self.u.apply(self.new, self.before)
        self.u.finish()

    # Signatures. The keys are made here and thrown away.

    def keys(self, *names):
        """The text of a key file with these keys."""
        for name in names:
            if not (self.web / name).exists():
                subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", self.web / name], check=True)
        return "".join("vatayana " + (self.web / f"{name}.pub").read_text() for name in names)

    def offer(self, version, key="maker", inside=("maker",), space="vatayana-update"):
        """Put a signed update where the updater looks. It brings a key file with the keys in "inside"."""
        folder = self.web / f"files-{version}"
        self.write(folder, version, self.keys(*inside))
        package = self.web / f"vatayana-update-{version}-for-26.04.tar.xz"
        with tarfile.open(package, "w:xz") as tar:
            for file in sorted(folder.rglob("*")):
                if file.is_file():
                    tar.add(file, str(file.relative_to(folder)))
        self.about = self.web / "vatayana-update-26.04.json"
        self.signature = self.web / "vatayana-update-26.04.json.sig"
        self.about.write_text(json.dumps({"version": version, "ubuntu": "26.04", "file": package.name,
                                          "sha256": self.u.fingerprint(package)}))
        self.keys(key)
        self.signature.unlink(missing_ok=True)
        subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", self.web / key, "-n", space, self.about], check=True, capture_output=True)
        return package

    def go_online(self, *keys):
        """A computer with these keys, and a pretend Releases page."""
        self.web = self.u.STATE.parent / "web"
        self.web.mkdir()

        def fetch(name, limit):
            if not (self.web / name).exists():
                raise self.u.urllib.error.HTTPError(name, 404, "Not Found", {}, None)
            return (self.web / name).read_bytes()
        self.u.fetch = fetch
        self.enterContext(patch.object(self.u.platform, "freedesktop_os_release", lambda: {"VERSION_ID": "26.04"}))
        self.write(self.base, "1", self.keys(*keys or ("maker",)))

    def refused(self, words):
        with self.assertRaisesRegex(SystemExit, words):
            self.u.update()
        self.whole("1")
        self.assertFalse(self.u.UNFINISHED.exists())

    def whole(self, version):
        """Everything is from this version, and nothing is half done."""
        self.assertEqual({self.u.installed(), (self.base / APP).read_text(), (self.base / CONFIG).read_text()}, {version})

    def test_signed(self):
        self.go_online()
        self.offer("2")
        self.assertEqual(self.u.latest()["version"], "2")
        self.u.update()
        self.whole("2")

    def test_wrong_key(self):
        self.go_online()
        self.offer("2", key="stranger", inside=("stranger",))
        self.refused("isn't signed by Vatayana's maker")

    def test_altered_archive(self):
        self.go_online()
        with open(self.offer("2"), "ab") as f:
            f.write(b"x")
        self.refused("doesn't match its checksum")

    def test_changed_version(self):
        self.go_online()
        self.offer("2")
        self.about.write_text(self.about.read_text().replace('"version": "2"', '"version": "9"'))
        self.refused("isn't signed by Vatayana's maker")

    def test_missing_signature(self):
        self.go_online()
        self.offer("2")
        self.signature.write_bytes(b"")
        self.refused("isn't signed by Vatayana's maker")
        self.signature.unlink()
        self.refused("isn't signed")

    def test_signed_for_something_else(self):
        self.go_online()
        self.offer("2", space="file")
        self.refused("isn't signed by Vatayana's maker")

    def test_other_ubuntu(self):
        self.go_online()
        self.offer("2")
        self.enterContext(patch.object(self.u.platform, "freedesktop_os_release", lambda: {"VERSION_ID": "28.04"}))
        for file in (self.about, self.signature):
            file.rename(file.with_name(file.name.replace("26.04", "28.04")))
        self.refused("another version of Ubuntu")

    def test_no_key_on_computer(self):
        self.go_online()
        self.offer("2")
        (self.base / self.u.KEYS).unlink()
        self.refused("no key to check updates with")

    def test_two_keys(self):
        for key in ("maker", "spare"):
            with self.subTest(key=key):
                if key == "maker":
                    self.go_online("maker", "spare")
                self.offer({"maker": "2", "spare": "3"}[key], key=key, inside=("maker", "spare"))
                self.u.update()
        self.whole("3")

    def test_replaced_key(self):
        self.go_online()
        self.offer("2", inside=("maker", "new"))
        self.u.update()
        self.offer("3", key="new", inside=("new",))
        self.u.update()
        self.whole("3")
        self.offer("4")
        with self.assertRaisesRegex(SystemExit, "isn't signed by Vatayana's maker"):
            self.u.update()
        self.u.undo()                       # the old key doesn't come back with the old files
        self.whole("2")
        with self.assertRaisesRegex(SystemExit, "isn't signed by Vatayana's maker"):
            self.u.update()
        self.offer("4", key="new", inside=("new",))
        self.u.update()
        self.whole("4")

    def test_downgrade(self):
        self.go_online()
        self.offer("0.9")
        self.u.update()
        self.whole("1")

    # Going back

    def check(self):
        said = io.StringIO()
        with patch.object(sys, "argv", ["vatayana-update", "--check"]), redirect_stdout(said):
            self.u.main()
        return said.getvalue().strip()

    def test_undone_version_stays_away(self):
        self.go_online()
        self.offer("2")
        self.assertEqual(self.check(), "2")
        self.u.update()
        self.u.undo()
        self.whole("1")
        self.assertEqual(self.check(), "")
        self.u.update()
        self.whole("1")
        with self.assertRaisesRegex(SystemExit, "no earlier version"):
            self.u.undo()
        self.offer("3")
        self.assertEqual(self.check(), "3")
        self.u.update()
        self.whole("3")
        self.u.undo()
        self.offer("2")                     # 3 was withdrawn: 2 is still unwanted
        self.u.update()
        self.whole("1")

    def test_undone_version_again(self):
        self.go_online()
        self.offer("2")
        self.u.update()
        self.u.undo()
        with open(self.web / "vatayana-update-2-for-26.04.tar.xz", "ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(SystemExit, "checksum"):
            self.u.update(again=True)       # it's checked like any other
        self.whole("1")
        self.offer("2")
        self.u.update(again=True)
        self.whole("2")
        self.assertEqual(self.u.undone(), set())
        self.u.undo()
        self.whole("1")
        self.u.update()
        self.whole("1")

    def test_cut_off_update_then_undo(self):
        """The unwanted version is the one that was coming, not the one that was there."""
        self.go_online()
        self.offer("2")
        with patch.object(self.u, "put", side_effect=OSError), self.assertRaises(OSError):
            self.u.update()
        self.u.undo()
        self.whole("1")
        self.assertEqual(self.u.undone(), {"2"})

    def test_cut_off_by_older_updater(self):
        """It didn't write down which version was coming."""
        self.go_online()
        self.offer("2")
        with patch.object(self.u, "put", side_effect=OSError), self.assertRaises(OSError):
            self.u.update()
        self.u.TARGET.unlink()
        self.u.undo()
        self.whole("1")
        self.assertEqual(self.u.undone(), set())

    def test_lost_backup(self):
        """If going back was cut off and the backup is gone, a newer version puts it right, but not the unwanted one."""
        self.go_online()
        self.offer("2")
        self.u.update()
        with patch.object(self.u, "put", side_effect=OSError), self.assertRaises(OSError):
            self.u.undo()
        shutil.rmtree(self.before)
        with self.assertRaises(SystemExit):
            self.u.update()
        self.offer("3")
        self.u.update()
        self.whole("3")

    def test_cut_off_anywhere(self):
        """Stop at each step on the disk in turn. The next daily update must finish what was begun."""
        class Cut(BaseException):
            pass
        self.go_online()
        self.offer("2")
        start = self.u.STATE.parent / "start"
        for going in ("update", "undo", "again"):
            # Each round starts where the one before ended.
            self.assertEqual(self.u.installed(), {"update": "1", "undo": "2", "again": "1"}[going])
            shutil.rmtree(start, ignore_errors=True)
            shutil.copytree(self.base, start / "base")
            shutil.copytree(self.u.STATE, start / "state")
            for stop in range(1, 1000):
                left = [stop]

                def step(real):
                    def cut(*args, **more):
                        left[0] -= 1
                        if left[0] <= 0:
                            raise Cut
                        return real(*args, **more)
                    return cut
                patches = [patch.object(self.u.os, name, step(getattr(self.u.os, name)))
                           for name in ("replace", "rename", "unlink", "mkdir", "chmod", "sync")]
                for p in patches:
                    p.start()
                try:
                    self.u.update(again=True) if going == "again" else getattr(self.u, going)()
                    cut = False
                except Cut:
                    cut = True
                finally:
                    for p in patches:
                        p.stop()
                with self.subTest(going=going, stop=stop):
                    begun = self.u.UNFINISHED.exists()
                    self.u.update()
                    self.assertFalse(self.u.UNFINISHED.exists())
                    if going == "undo":
                        self.whole("1" if begun else self.u.installed())
                        if self.u.installed() == "2":
                            self.u.undo()
                        self.whole("1")
                    else:
                        if self.u.undone():         # cut off before the wish was written down
                            self.whole("1")
                            self.u.update(again=True)
                        self.whole("2")
                if not cut:
                    break
                for folder, copy in ((self.base, "base"), (self.u.STATE, "state")):
                    shutil.rmtree(folder)
                    shutil.copytree(start / copy, folder)
            self.assertGreater(stop, 20)

    # Files

    def test_edit_and_undo(self):
        (self.base / CONFIG).write_text("local")
        self.apply()
        self.assertEqual(self.before.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.base / APP).stat().st_mode & 0o777, 0o755)
        self.u.undo()
        self.assertEqual(self.u.installed(), "1")
        self.assertEqual((self.base / CONFIG).read_text(), "local")
        self.assertEqual((self.base / APP).read_text(), "1")

    def test_deleted_setting(self):
        (self.base / CONFIG).unlink()
        self.apply()
        self.u.undo()
        self.assertFalse((self.base / CONFIG).exists())

    def test_linked_setting(self):
        config = self.base / CONFIG
        config.unlink()
        config.symlink_to("absent")
        self.apply()
        self.u.undo()
        self.assertTrue(config.is_symlink())

    def test_linked_folder(self):
        folder = self.base / "etc"
        folder.rename(self.base / "settings")
        folder.symlink_to("settings")
        with self.assertRaises(ValueError):
            self.apply()
        self.assertEqual(self.u.installed(), "1")

    def test_interrupted_install(self):
        put = self.u.put

        def interrupted(source, target):
            if target == self.base / APP:
                raise OSError("interrupted")
            put(source, target)

        with patch.object(self.u, "put", interrupted), self.assertRaises(OSError):
            self.apply()
        self.assertEqual((self.base / CONFIG).read_text(), "2")
        (self.base / CONFIG).write_text("local")
        self.apply()
        self.u.undo()
        self.assertEqual((self.base / CONFIG).read_text(), "local")
        self.assertEqual(self.u.installed(), "1")

    def test_backup_error(self):
        self.apply()
        self.write(self.new, "3")
        with patch.object(shutil, "copy2", side_effect=OSError), self.assertRaises(OSError):
            self.apply()
        self.u.undo()
        self.assertEqual(self.u.installed(), "1")

    def test_corrupt_backup(self):
        self.apply()
        (self.before / APP).write_text("damaged")
        with self.assertRaises(SystemExit):
            self.u.undo()
        self.assertEqual(self.u.installed(), "2")
        self.assertEqual((self.base / APP).read_text(), "2")

    def test_missing_backup_file(self):
        self.apply()
        (self.before / APP).unlink()
        with self.assertRaises(SystemExit):
            self.u.undo()
        self.assertEqual((self.base / APP).read_text(), "2")

    def test_interrupted_undo(self):
        self.apply()
        put = self.u.put
        for stop in (CONFIG, APP, self.u.VERSION, self.u.MANIFEST):
            def interrupted(source, target):
                if target == self.base / stop:
                    raise OSError("interrupted")
                put(source, target)

            with patch.object(self.u, "put", interrupted), self.assertRaises(OSError):
                self.u.undo()
        self.u.undo()
        self.assertEqual(self.u.installed(), "1")
        self.assertEqual((self.base / CONFIG).read_text(), "1")
        self.assertEqual((self.base / APP).read_text(), "1")

    def test_low_space(self):
        with patch.object(self.u, "SPARE", 10**20), self.assertRaises(SystemExit):
            self.apply()
        self.assertFalse(self.u.UNFINISHED.exists())
        self.assertEqual(self.u.installed(), "1")

    def test_damaged_file(self):
        (self.new / APP).write_text("damaged")
        with self.assertRaises(SystemExit):
            self.apply()
        self.assertEqual((self.base / CONFIG).read_text(), "1")

    def test_bad_manifest(self):
        manifest = self.new / self.u.MANIFEST
        original = manifest.read_text()
        for name in ("etc/../file", "usr//file", CONFIG, self.u.MANIFEST):
            manifest.write_text(original + "0" * 64 + "  " + name + "\n")
            with self.subTest(name=name), self.assertRaises(SystemExit):
                self.apply()

    def test_bad_archive(self):
        package = self.u.STATE / "test.tar.xz"
        for kind in ("link", "duplicate", "oversize"):
            with tarfile.open(package, "w:xz") as tar:
                entry = tarfile.TarInfo(APP)
                if kind == "link":
                    entry.type = tarfile.SYMTYPE
                    entry.linkname = "other"
                entry.size = 1 if kind == "oversize" else 0
                tar.addfile(entry, io.BytesIO(b"x"))
                if kind == "duplicate":
                    tar.addfile(entry)
            with self.subTest(kind=kind), patch.object(self.u, "LIMIT", 0), self.assertRaises(ValueError):
                self.u.unpack(package, self.new, "2")
            self.assertEqual((self.new / APP).read_text(), "2")

    def test_failed_finish_with_newer_update(self):
        self.u.apply(self.new, self.before)
        (self.base / CONFIG).write_text("local")
        self.write(self.new, "3")
        self.apply()
        self.assertEqual((self.base / CONFIG).read_text(), "local")

    def test_interrupted_downgrade_refused(self):
        self.u.apply(self.new, self.before)
        self.u.UNFINISHED.write_text("files")
        self.u.latest = lambda: {"version": "1"}
        with self.assertRaises(SystemExit):
            self.u.update()
        self.assertEqual(self.u.installed(), "2")

    def test_release_round_trip(self):
        system = self.u.STATE / "system"
        shutil.copytree(HERE / "overlay", system)
        (system / "usr/lib/os-release").write_text('VERSION_ID="26.04"\n')
        tool = [sys.executable, HERE / "tools/make-update.py"]
        subprocess.run([*tool, "list", system], check=True)
        subprocess.run([*tool, "pack", system, self.u.STATE], check=True)
        news = json.loads((self.u.STATE / "vatayana-update-26.04.json").read_text())
        package = self.u.STATE / news["file"]
        with self.assertRaises(ValueError):
            self.u.unpack(package, self.u.STATE / "wrong", "999")
        self.u.latest = lambda: news
        self.u.fetch = lambda name, limit: package.read_bytes()
        self.u.update()
        self.assertEqual(self.u.installed(), news["version"])
        self.assertEqual((self.base / self.u.MANIFEST).read_bytes(), (system / self.u.MANIFEST).read_bytes())
        self.u.undo()
        self.assertEqual(self.u.installed(), "1")


if __name__ == "__main__":
    unittest.main()
