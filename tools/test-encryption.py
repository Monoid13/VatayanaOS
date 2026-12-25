#!/usr/bin/python3
"""Run as the administrator, in a disposable system: python3 tools/test-encryption.py -v

The disk password and the recovery key, with the real cryptsetup on a file made the way the installer makes the disk
(kpmcore, src/fs/luks2.cpp), and the installer's words in the form Qt reads.
"""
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
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
HELPER = HERE / "overlay/usr/libexec/vatayana/disk-password"
HOOK = HERE / "overlay/usr/share/initramfs-tools/hooks/vatayana-disk-password"
REAL = shutil.which("cryptsetup", path="/usr/sbin:/usr/bin")
FIRST, SECOND = "Käse und Brot 1", "a new password"
# Notes everything others could see of a command, makes slow passwords quick to test, and can fail from one call on.
STAND_IN = """#!/bin/bash
tr '\\0' '\\n' < /proc/$$/environ >> "$LOG"; echo "$*" >> "$LOG"
case $* in *luksAddKey*|*luksKillSlot*|*"token import"*|*"token remove"*)
    echo x >> "$COUNT"
    if [ "$(wc -l < "$COUNT")" -ge "$FAIL" ]; then exit 1; fi ;;
esac
case $* in *pbkdf2*) ;; *luksAddKey*) set -- "$@" --pbkdf-memory 32 --pbkdf-parallel 1 --pbkdf-force-iterations 4 ;; esac
exec REAL "$@"
"""


def load(file):
    loader = importlib.machinery.SourceFileLoader(file.name.replace("-", "_"), str(file))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


class Encryption(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir="/var/tmp")      # /tmp allows no devices, and one test makes some
        self.addCleanup(temp.cleanup)
        self.top = Path(temp.name)
        self.disk = self.top / "disk"
        with open(self.disk, "wb") as file:
            file.truncate(64 << 20)
        self.made = subprocess.run([REAL, "-s", "512", "--batch-mode", "--force-password", "--type", "luks2", "--pbkdf-memory", "32",
                                    "--pbkdf-parallel", "1", "--pbkdf-force-iterations", "4", "luksFormat", self.disk],
                                   input=FIRST + "\n", text=True, capture_output=True)
        self.assertEqual(self.made.returncode, 0, self.made.stderr)
        (self.top / "bin").mkdir()
        stand_in = self.top / "bin/cryptsetup"
        stand_in.write_text(STAND_IN.replace("REAL", REAL))
        stand_in.chmod(0o755)
        self.log, self.count = self.top / "log", self.top / "count"
        self.it = load(HELPER)
        self.it.ENV = {**self.it.ENV, "PATH": f"{self.top}/bin:{self.it.ENV['PATH']}", "LOG": str(self.log), "COUNT": str(self.count),
                       "FAIL": "999"}
        self.it.system_disk = lambda: str(self.disk)
        self.it.MADE = self.top / "made/when"

    def run_it(self, how, *lines):
        out, err = io.StringIO(), io.StringIO()
        sys.stdin, sys.argv = io.StringIO("".join(line + "\n" for line in lines)), ["disk-password", how]
        with redirect_stdout(out), redirect_stderr(err):
            code = self.it.main()
        sys.stdin = sys.__stdin__
        return code, out.getvalue().strip()

    def opens(self, key):
        """Typed at start-up: cryptsetup-initramfs gives what askpass read to "cryptsetup --key-file=-"."""
        return subprocess.run([REAL, "-T1", "--type=luks", "--key-file=-", "--test-passphrase", "open", "--", self.disk, "x"],
                              input=key.encode(), capture_output=True).returncode == 0

    def places(self):
        found = json.loads(subprocess.run([REAL, "luksDump", "--dump-json-metadata", self.disk], capture_output=True, text=True).stdout)
        return sorted(found["keyslots"]), found["tokens"]

    def test_change(self):
        self.assertTrue(self.opens(FIRST))
        self.assertEqual(self.run_it("change", "wrong password", SECOND)[0], self.it.WRONG)
        for bad in ("short", "", "pass wörter", "has\ttab in it", " space first", "密码密码密码密码"):
            self.assertEqual(self.run_it("change", FIRST, bad)[0], self.it.UNSUITABLE, bad)
        self.assertTrue(self.opens(FIRST))
        self.assertEqual(self.run_it("change", FIRST, SECOND), (0, ""))
        self.assertTrue(self.opens(SECOND))
        self.assertFalse(self.opens(FIRST))
        self.assertEqual(len(self.places()[0]), 1)
        self.assertEqual(self.run_it("change", SECOND, SECOND)[0], 0)       # the same again
        self.assertTrue(self.opens(SECOND))

    def test_recovery_key(self):
        self.assertEqual(self.run_it("recover", "wrong password"), (self.it.WRONG, ""))
        self.assertEqual(len(self.places()[0]), 1)
        code, key = self.run_it("recover", FIRST)
        self.assertEqual(code, 0)
        self.assertRegex(key, r"^(\d{6} ){7}\d{6}$")
        for form in (key, key.replace(" ", "")):
            self.assertTrue(self.opens(form))
        self.assertTrue(self.opens(FIRST))
        # A new one replaces it, and nothing else.
        code, newer = self.run_it("recover", FIRST)
        self.assertNotEqual(key, newer)
        self.assertTrue(self.opens(newer) and self.opens(newer.replace(" ", "")) and self.opens(FIRST))
        self.assertFalse(self.opens(key) or self.opens(key.replace(" ", "")))
        places, tokens = self.places()
        self.assertEqual((len(places), len(tokens)), (3, 1))
        # Changing the password leaves it alone. And with it, a forgotten password is replaced.
        self.assertEqual(self.run_it("change", FIRST, SECOND)[0], 0)
        self.assertTrue(self.opens(newer) and not self.opens(FIRST))
        self.assertEqual(self.run_it("change", newer, "a third password")[0], 0)
        self.assertTrue(self.opens(newer) and self.opens("a third password") and not self.opens(SECOND))
        self.assertEqual(len(self.places()[0]), 3)
        self.assertRegex(self.it.MADE.read_text(), r"^\d{4}-\d\d-\d\d$")

    def test_no_room_to_note_the_date(self):
        """The disk is full: the key works, and nobody is told otherwise."""
        (self.top / "made").write_text("a file, where the folder should be")
        code, key = self.run_it("recover", FIRST)
        self.assertEqual(code, 0)
        self.assertTrue(self.opens(key))

    def test_someone_elses_key_stays(self):
        subprocess.run([REAL, "luksAddKey", "--batch-mode", "--pbkdf", "pbkdf2", "--pbkdf-force-iterations", "1000", self.disk],
                       input=f"{FIRST}\nanother person\n", text=True, check=True, capture_output=True)
        self.assertTrue(self.opens("another person"))
        key = self.run_it("recover", FIRST)[1]
        self.assertEqual(self.run_it("change", key, SECOND)[0], 0)          # which one was forgotten isn't clear, so none goes
        self.assertTrue(self.opens(FIRST) and self.opens("another person") and self.opens(SECOND))

    def test_cut_off_anywhere(self):
        """Whatever fails, the password still works, and so does the recovery key until there's a new one."""
        fresh = self.disk.read_bytes()
        for fail in range(1, 9):
            for how, new in (("change", SECOND), ("recover", None)):
                self.disk.write_bytes(fresh)
                self.count.unlink(missing_ok=True)
                self.it.ENV["FAIL"] = "999"
                key = self.run_it("recover", FIRST)[1]
                self.count.unlink(missing_ok=True)
                self.it.ENV["FAIL"] = str(fail)
                code, answer = self.run_it(how, *filter(None, (FIRST, new)))
                self.assertTrue(self.opens(FIRST) or (new and self.opens(new)), (how, fail))
                self.assertTrue(self.opens(key) or self.opens(key.replace(" ", "")) or answer and self.opens(answer), (how, fail))
                if answer:
                    self.assertIn(code, (0, self.it.OLD_STAYS))
                    self.assertTrue(self.opens(answer))
                if code == 0 and new:
                    self.assertTrue(self.opens(new))
                if code and not answer:
                    self.assertEqual(self.places()[1] != {}, True)

    def test_never_the_last_key(self):
        with self.assertRaises(self.it.Stop):
            self.it.remove(str(self.disk), 0, FIRST)
        with self.assertRaises(self.it.Stop):
            self.it.remove(str(self.disk), 0, "not a key")
        self.assertTrue(self.opens(FIRST))

    def test_nothing_secret_can_be_seen(self):
        key = self.run_it("recover", FIRST)[1]
        self.run_it("change", FIRST, SECOND)
        seen = self.log.read_text() + self.it.MADE.read_text()
        self.assertIn("luksAddKey", seen)
        for secret in (FIRST, SECOND, key, key.replace(" ", ""), key[:13]):
            self.assertNotIn(secret, seen)
        self.assertNotIn(key[:13].encode(), self.disk.read_bytes())

    def test_not_encrypted(self):
        it = load(HELPER)
        for tree in ("/dev/sda2 ext4\n/dev/sda \n", "/dev/mapper/a ext4\n/dev/sda3 crypto_LUKS\n/dev/sdb1 crypto_LUKS\n", ""):
            it.output = lambda *command, tree=tree: "/dev/sda2" if command[0] == "findmnt" else tree
            with self.assertRaises(it.Stop) as problem:
                it.system_disk()
            self.assertEqual(problem.exception.code, it.NOT_ENCRYPTED)
        it.output = lambda *command: "/dev/mapper/luks-1\n" if command[0] == "findmnt" else f"/dev/mapper/luks-1 ext4\n{self.disk} crypto_LUKS\n/dev/sda \n"
        self.assertEqual(it.system_disk(), str(self.disk))

    def test_question_at_start_up(self):
        """Ubuntu's own programs as they're packed for start-up, with our words in front, in a system of their own."""
        root = self.top / "start"
        for program in (REAL, "/bin/sh", "/usr/lib/cryptsetup/askpass"):
            libraries = re.findall(r"(/\S+) \(0x", subprocess.run(["ldd", program], capture_output=True, text=True).stdout)
            for file in (program, *libraries):
                place = root / file.lstrip("/")
                place.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(file, place)
        for folder in ("dev", "tmp", "run/cryptsetup", "lib/cryptsetup"):
            (root / folder).mkdir(parents=True, exist_ok=True)
        for name, minor in (("null", 3), ("urandom", 9), ("random", 8)):
            device = root / "dev" / name
            try:
                os.mknod(device, 0o20666, os.makedev(1, minor))
            except PermissionError:  # Rootless containers can use the devices they already have.
                device.touch()
                subprocess.run(["mount", "--bind", f"/dev/{name}", device], check=True)
                self.addCleanup(subprocess.run, ["umount", device], check=True)
        functions = root / "usr/lib/cryptsetup/functions"
        shutil.copy("/usr/lib/cryptsetup/functions", functions)
        subprocess.run(["sh", HOOK], env={**os.environ, "DESTDIR": str(root)}, check=True)
        subprocess.run(["sh", HOOK], env={**os.environ, "DESTDIR": str(root)}, check=True)      # twice does no harm
        ask = (root / "usr/lib/cryptsetup/askpass").read_text()
        self.assertEqual(ask.count("askpass.own"), 1)
        self.assertNotRegex(ask, r"luks-|[`\\]")
        # What Ubuntu's own function puts on the screen: real problems, but not the lines that only repeat it in technical words.
        shown = re.search(r"^ *(case .*plymouth message.*esac)$", functions.read_text(), re.M)[1]
        for words, seen in (("ERROR: luks-1: cryptsetup failed, bad password or options?", ""), ("luks-1: set up successfully", ""),
                            ("ERROR: luks-1: maximum number of tries exceeded", "message --text=cryptsetup: ERROR: luks-1: maximum number of tries exceeded\n")):
            said = subprocess.run(["sh", "-c", 'plymouth() { echo "$*"; }; ' + shown, "x", words], capture_output=True, text=True)
            self.assertEqual((said.stdout, said.stderr), (seen, ""))
        key = self.run_it("recover", FIRST)[1]
        shutil.copy(self.disk, root / "disk")
        for typed, right in ((FIRST, True), (key, True), (key.replace(" ", ""), True), ("wrong password", False), (key[:-1], False)):
            fifo = root / "lib/cryptsetup/passfifo"
            asked = subprocess.Popen(["chroot", root, "/bin/sh", "-c", "CRYPTTAB_TRIED=0 /usr/lib/cryptsetup/askpass 'Please unlock disk luks-1: ' | "
                                      f"{REAL} -T1 --type=luks --key-file=- --test-passphrase open -- /disk x"],
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)

            def answer(fifo=fifo, typed=typed):
                for _ in range(100):
                    if fifo.exists():
                        fifo.write_text(typed)
                        return
                    threading.Event().wait(.1)
            threading.Thread(target=answer, daemon=True).start()
            said = asked.communicate(timeout=60)[0].decode(errors="replace")
            self.assertEqual(asked.returncode == 0, right, (typed == FIRST, said))
            self.assertNotIn("luks-1", said)

    def test_installer_words(self):
        """Every one of ours is found by Qt, and all others still come from the installer's own file."""
        try:
            from PyQt6.QtCore import QCoreApplication, QResource, QTranslator
        except ImportError:
            self.skipTest("PyQt6 isn't here")
        tree = self.top / "tree"
        shutil.copytree(HERE / "overlay", tree, symlinks=True)
        subprocess.run([sys.executable, "-B", HERE / "tools/translate.py", "install", tree], check=True)
        text = (HERE / "tools/translate.py").read_text()
        spoken = {"__file__": str(HERE / "tools/translate.py")}
        exec(text.rsplit("\nmain()", 1)[0], spoken)
        everything, languages = spoken["INSTALLER"], {"en": {}, **spoken["languages"]()}
        rcc = shutil.which("rcc", path="/usr/lib/qt6/libexec")
        if not rcc:
            self.skipTest("rcc isn't here")
        # A stand-in for the installer's own files, which are inside the program.
        inside = self.top / "inside"
        spoken["INSTALLER"] = (("ChoicePage", "Something else", ("from the installer",)),)
        for language in languages:
            file = inside / f"calamares_{language}.qm"
            spoken["write_qm"](language, {}, file)
            whole = file.read_bytes()
            file.write_bytes(whole[:16] + whole[21 + int.from_bytes(whole[17:21], "big"):])     # it needs no other file
        (inside / "all.qrc").write_text('<RCC><qresource prefix="/lang">' + "".join(
            f"<file>calamares_{language}.qm</file>" for language in languages) + "</qresource></RCC>")
        subprocess.run([rcc, "--binary", "all.qrc", "-o", "all.rcc"], cwd=inside, check=True)
        app = QCoreApplication([])
        self.assertTrue(QResource.registerResource(str(inside / "all.rcc")))
        for language, said in languages.items():
            words = QTranslator()
            self.assertTrue(words.load(str(tree / f"usr/share/calamares/lang/calamares_{language}")))
            app.installTranslator(words)
            self.assertEqual(app.translate("ChoicePage", "Something else"), "from the installer")
            for where, its, ours in everything:
                for comment in (None, "@tooltip"):
                    self.assertEqual(app.translate(where, its, comment), "<br/>".join(said.get(part, part) for part in ours))
            app.removeTranslator(words)


if __name__ == "__main__":
    if os.getuid():
        sys.exit("Run this as the administrator.")
    unittest.main()
