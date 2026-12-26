#!/usr/bin/python3
"""Tries what someone who means harm would try. Each of these worked once.

  test-attacks.py [<test>...]     as root, in a disposable system: some need programs that only Vatayana has
"""
import os
import pwd
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

OVERLAY = Path(__file__).resolve().parent.parent / "overlay"
sys.dont_write_bytecode = True


def run(*command, **more):
    return subprocess.run([str(x) for x in command], **{"capture_output": True, "text": True, "errors": "replace", "timeout": 120, **more})


class Folder(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.top = Path(place.name)
        self.top.chmod(0o755)
        self.did = self.top / "it-ran"


@unittest.skipUnless(shutil.which("bup"), "needs bup")
class BackupDrive(Folder):
    """A drive that someone else had in their hands. git runs what a repository tells it to, and a backup is one."""

    def setUp(self):
        super().setUp()
        self.files, self.drive = self.top / "home", self.top / "drive"
        self.files.mkdir()
        (self.files / "letter").write_text("one")
        self.bup = OVERLAY / "usr/local/bin/bup"
        self.bup_does("init")
        self.save()

    def bup_does(self, *what, good=True, program=None):
        done = run(program or self.bup, "-d", self.drive, *what, env={**os.environ, "HOME": str(self.top)})
        if good:
            self.assertEqual(done.returncode, 0, done.stderr)
        return done

    def save(self, **more):
        self.bup_does("index", "-u", self.files, **more)
        return self.bup_does("save", "-n", "kup", self.files, **more)

    def program(self, name):
        name.parent.mkdir(exist_ok=True)
        name.write_text(f"#!/bin/sh\necho yes >> {self.did}\n")
        name.chmod(0o755)
        return name

    def test_a_program_on_the_drive(self):
        self.program(self.drive / "hooks/reference-transaction")
        self.save(program="/usr/bin/bup")
        self.assertTrue(self.did.exists(), "bup alone doesn't run it any more, so this test shows nothing")
        self.did.unlink()
        (self.files / "letter").write_text("two")
        self.save()
        self.assertFalse(self.did.exists())
        self.assertIn("letter", self.bup_does("ls", f"kup/latest{self.files}").stdout)

    def test_a_command_in_its_settings(self):
        for key, value in (("core.repositoryformatversion", "1"), ("extensions.partialClone", "x"), ("remote.x.promisor", "true"),
                           ("remote.x.url", f"ext::{self.program(self.top / 'server')}"), ("protocol.ext.allow", "always")):
            run("git", "config", "-f", self.drive / "config", key, value, check=True)
        (self.drive / "refs/heads/other").write_text("7" * 40 + "\n")       # it isn't there, so git would fetch it
        self.bup_does("ls", "other", good=False, program="/usr/bin/bup")
        self.assertTrue(self.did.exists(), "bup alone doesn't run it any more, so this test shows nothing")
        self.did.unlink()
        self.bup_does("ls", "other", good=False)
        self.bup_does("save", "-n", "other", self.files, good=False)
        self.save(good=False)
        self.assertFalse(self.did.exists())

    def test_everything_kup_does_still_works(self):
        (self.files / "letter").write_text("two")
        self.save()
        self.bup_does("fsck", "--quick")
        back = self.top / "back"
        self.bup_does("restore", "-C", back, f"kup/latest{self.files}/letter")
        self.assertEqual((back / "letter").read_text(), "two")
        self.assertEqual(len(self.bup_does("ls", "kup").stdout.split()), 3)         # two days, and "latest"
        self.bup_does("prune-older", "--keep-all-for", "1h", "--unsafe", "kup")
        self.bup_does("gc", "--unsafe")


if __name__ == "__main__":
    unittest.main()
