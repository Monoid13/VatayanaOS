"""Run with python3 tools/test-update.py. All system files live in a temporary folder."""
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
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
        self.before = u.STATE / "previous"
        self.enterContext(patch.object(u.os, "sync"))
        self.write(self.base, "1")
        self.write(self.new, "2")

    def write(self, root, version):
        lines = []
        for name in (CONFIG, APP, self.u.VERSION):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(version)
            if name == APP:
                path.chmod(0o755)
            lines.append(f"{self.u.fingerprint(path)}  {name}\n")
        (root / self.u.MANIFEST).write_text("".join(lines))

    def apply(self):
        self.u.apply(self.new, self.before)
        self.u.finish()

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
