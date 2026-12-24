"""Run with python3 tools/test-languages.py, as the administrator of a container that's thrown away (test-docker.sh does it).
Languages: adding and removing with a small pretend package source, wrong questions, and the files for typing."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SHARE = ROOT / "overlay/usr/share/vatayana"
HELPER = Path("/usr/libexec/vatayana/install-language")
RECORD = Path("/var/lib/vatayana/languages.json")
SOURCE = Path("/tmp/pretend-packages")
sys.path.insert(0, str(SHARE))
import vatayana_names as names  # noqa: E402
import vatayana_typing as typing  # noqa: E402

typing.LIST = SHARE / "languages"
PACKAGES = {"language-pack-it": "language-pack-it-base", "language-pack-it-base": "", "hunspell-it": "", "tesseract-ocr-ita": "",
            "language-pack-ja": "", "fcitx5-mozc": "mozc-server", "mozc-server": "", "fcitx5-chewing": "", "fcitx5-table-cangjie3": "", "language-pack-pt": "", "hunspell-pt-br": "",
            "hunspell-pt-pt": "", "language-pack-es": "", "hunspell-de-de": "", "hunspell-de-de-frami": "", "language-pack-de": "",
            "someone-elses-app": "tesseract-ocr-ita"}


def run(*command, **more):
    return subprocess.run(command, capture_output=True, text=True, **more)


def helper(*words):
    return run(str(HELPER), *words)


def installed():
    listed = run("dpkg-query", "-W", "-f", "${Package} ${db:Status-Status}\n").stdout.splitlines()
    return {x.split()[0] for x in listed if x.endswith(" installed")} & set(PACKAGES)


class List(unittest.TestCase):
    def test_every_language_is_complete(self):
        table = typing.table()
        self.assertGreater(len(table), 130)
        ways = {"zh_CN": ["pinyin"], "zh_TW": ["chewing", "cangjie3", "pinyin"], "zh_HK": ["cangjie3", "quick-classic", "jyutping"],
                "yue": ["jyutping"], "ja": ["mozc"], "ko": ["hangul"], "vi": ["unikey"]}
        self.assertEqual({x.code: list(x.ways) for x in table.values() if x.ways}, ways)
        self.assertEqual({x.code: x.engine for x in table.values() if x.engine}, {code: names[0] for code, names in ways.items()})
        for language in table.values():
            self.assertRegex(language.code, r"^[a-z]{2,3}(_[A-Z]{2}|@latin)?$")
            self.assertRegex(language.locale, r"^[a-z]{2,3}(_[A-Z]{2})?\.UTF-8(@latin)?$")
            self.assertRegex(language.keyboard[0], r"^[a-z]{2,5}$")
        self.assertEqual(table["sr@latin"].locale, "sr_RS.UTF-8@latin")

    def test_names(self):
        self.assertIsNotNone(names.library())
        self.assertEqual([names.name("de", x) for x in ("de", "en", "fr")], ["Deutsch", "German", "Allemand"])
        self.assertEqual(names.name("zh_TW", "en"), "Chinese (Traditional)")
        for code in typing.table():
            self.assertNotEqual(names.name(code, code), code)


class Typing(unittest.TestCase):
    """Fcitx's profile and KDE's layouts, with nothing running."""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)
        self.helpers = []
        for change in (patch.object(typing, "PROFILE", self.home / "fcitx5/profile"), patch.object(typing, "RUNTIME", self.home),
                       patch.object(typing, "set_helper", self.helpers.append), patch.object(typing, "fcitx_runs", lambda: False),
                       patch.object(typing, "write", lambda *_: None), patch.object(typing, "read", lambda *_: "us"),
                       patch.object(typing.subprocess, "run"), patch.object(typing.subprocess, "Popen")):
            change.start()
            self.addCleanup(change.stop)

    def set(self, engines, *pairs):
        typing.set_engines(engines, typing.table(), [(x, "") for x in pairs])
        return [(x["Name"], x["Layout"]) for x in typing.items(typing.read_profile())]

    def test_one_keyboard(self):
        self.assertEqual(self.set(["pinyin"], "us"), [("keyboard-us", ""), ("pinyin", "us")])
        self.assertEqual(self.helpers, ["", typing.FCITX])
        text = typing.PROFILE.read_text()
        self.assertIn("[Groups/0]\nName=Default\nDefault Layout=us\nDefaultIM=pinyin\n", text)
        self.assertIn("[GroupOrder]\n0=Default\n", text)
        self.assertEqual(typing.engines(), ["pinyin"])

    def test_keys_that_suit_the_language(self):
        # Korean goes by the place of a key, so also on a German keyboard it's typed as on an American one.
        self.assertEqual(self.set(["mozc", "hangul"], "de"), [("keyboard-de", ""), ("mozc", "de"), ("hangul", "us")])
        self.assertEqual(self.set(["pinyin"], "ru"), [("keyboard-ru", ""), ("pinyin", "us")])
        # With several keyboards, the group's own one mustn't be one that something is typed on.
        self.assertEqual(self.set(["pinyin"], "us", "ru"), [("keyboard-ru", ""), ("pinyin", "us")])
        self.assertEqual(self.set(["mozc", "hangul"], "fr", "us"), [("keyboard-gb", ""), ("mozc", "fr"), ("hangul", "us")])

    def test_traditional_characters(self):
        file = self.home / "fcitx5/conf/chttrans.conf"
        for before in ("", "Engine=OpenCC\nEnabledIM=\nOther=1\n\n[Hotkey]\n0=F9\n", "[EnabledIM]\n0=wbx\n1=pinyin\n\n[Hotkey]\n0=F9\n"):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(before)
            for _ in range(2):
                typing.traditional(True)
                self.assertEqual(file.read_text().count("[EnabledIM]\n0=pinyin\n"), 1)
            self.assertNotIn("EnabledIM=", file.read_text())
            typing.traditional(False)
            self.assertNotIn("EnabledIM", file.read_text())
            self.assertEqual("0=F9" in file.read_text(), "F9" in before)

    def test_shared_keyboards(self):
        table = typing.table()
        for pair, code in ((("us", ""), "en_US"), (("us", "intl"), "en_US"), (("za", ""), "en_ZA"), (("latam", ""), "es_MX"), (("ch", ""), "de_CH"),
                           (("ng", "yoruba"), "yo"), (("de", ""), "de"), (("fr", ""), "fr"), (("de", "nodeadkeys"), "de"), (("in", ""), "hi"),
                           (("cn", ""), ""), (("iq", ""), "")):
            self.assertEqual(typing.spoken(pair, table), code, pair)

    def test_last_one_gone(self):
        self.set(["pinyin"], "us")
        self.helpers.clear()
        self.set([], "us")
        self.assertFalse(typing.PROFILE.exists())
        self.assertEqual(self.helpers, ["", None])

    def test_other_groups_are_kept(self):
        typing.PROFILE.parent.mkdir()
        typing.PROFILE.write_text("[Groups/0]\nName=Mine\nDefault Layout=us\nDefaultIM=wbx\n\n[Groups/0/Items/0]\nName=wbx\nLayout=\n\n"
                                  "[Groups/1]\nName=Default\nDefault Layout=us\nDefaultIM=pinyin\n\n[Groups/1/Items/0]\nName=pinyin\nLayout=\n\n"
                                  "[GroupOrder]\n0=Default\n1=Mine\n")
        self.assertEqual(typing.engines(), ["pinyin"])
        self.set(["pinyin", "mozc"], "us")
        self.assertEqual(typing.engines(), ["pinyin", "mozc"])
        self.assertEqual(typing.read_profile()["Groups/0/Items/0"]["Name"], "wbx")


@unittest.skipUnless(Path("/.dockerenv").exists() and os.geteuid() == 0, "only as the administrator of a container: it changes the packages")
class Installing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for file in ("libexec/vatayana/install-language", "share/vatayana/languages", "share/vatayana/packages", "share/vatayana/vatayana_typing.py"):
            Path("/usr", file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / "overlay/usr" / file, Path("/usr", file))
        SOURCE.mkdir(exist_ok=True)
        entries = []
        for name, needs in PACKAGES.items():
            build = SOURCE / "build"
            (build / "DEBIAN").mkdir(parents=True)
            control = (f"Package: {name}\nVersion: 1\nArchitecture: all\nMaintainer: Nobody <nobody@example.org>\nDescription: pretend\n"
                       + (f"Depends: {needs}\n" if needs else "") + ("Conflicts: hunspell-de-de\n" if name == "hunspell-de-de-frami" else ""))
            (build / "DEBIAN/control").write_text(control)
            file = SOURCE / f"{name}.deb"
            subprocess.run(["dpkg-deb", "--root-owner-group", "-b", build, file], check=True, stdout=subprocess.DEVNULL)
            shutil.rmtree(build)
            entries.append(control + f"Filename: ./{file.name}\nSize: {file.stat().st_size}\nSHA256: {hashlib.sha256(file.read_bytes()).hexdigest()}\n")
        (SOURCE / "Packages").write_text("\n".join(entries))
        for old in Path("/etc/apt/sources.list.d").iterdir():
            old.unlink()
        cls.source("file:" + str(SOURCE))

    @staticmethod
    def source(place):
        Path("/etc/apt/sources.list").write_text(f"deb [trusted=yes] {place} ./\n")
        shutil.rmtree("/var/lib/apt/lists", ignore_errors=True)
        Path("/var/lib/apt/lists/partial").mkdir(parents=True)

    def setUp(self):
        self.tidy()
        self.addCleanup(self.tidy)

    def tidy(self):
        self.source("file:" + str(SOURCE))
        if installed():
            subprocess.run(["dpkg", "--purge", *installed()], check=True, capture_output=True)
        RECORD.unlink(missing_ok=True)

    def record(self):
        return json.loads(RECORD.read_text())

    def test_wrong_questions(self):
        for words in ((), ("add",), ("add", "it"), ("add", "it", ""), ("add", "it", "words,rm"), ("add", "it", "words", "more"), ("remove", "it", "words"),
                      ("add", "../it", "words"), ("add", "it;id", "words"), ("add", "xx", "words"), ("add", "--help", "words"), ("purge", "it"),
                      ("add", "language-pack-it", "words"), ("plan", "it", "words"), ("add", "IT", "words"), ("add", "it\n", "words"),
                      ("add", "zh_TW", "typing:mozc"), ("add", "zh_TW", "typing:chewing"), ("add", "zh_TW", "typing:"), ("add", "it", "typing:pinyin")):
            self.assertEqual(helper(*words).returncode, 2, words)
        self.assertEqual(run("setpriv", "--reuid=1000", "--clear-groups", str(HELPER), "add", "it", "words").returncode, 1)
        self.assertFalse(installed())

    def test_add_and_remove(self):
        done = helper("add", "it", "words,spelling,pictures")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        italian = {"language-pack-it", "language-pack-it-base", "hunspell-it", "tesseract-ocr-ita"}
        self.assertEqual(installed(), italian)
        self.assertEqual(set(self.record()["added"]), italian)
        plan = json.loads(helper("plan", "it").stdout)
        self.assertEqual(plan["added"], ["words", "spelling", "pictures"])
        self.assertEqual(plan["parts"]["words"]["missing"], [])
        self.assertIn("it_IT.utf8", run("locale", "-a").stdout)
        # Again: nothing to do, also without the internet.
        self.source("http://127.0.0.1:9/")
        self.assertEqual(helper("add", "it", "words").returncode, 0)
        self.assertEqual(helper("remove", "it").returncode, 0)
        self.assertFalse(installed())
        self.assertEqual(self.record(), {"languages": {}, "added": []})
        self.assertEqual(helper("remove", "it").returncode, 0)

    def test_another_way_to_type(self):
        self.assertEqual(helper("add", "zh_TW", "typing:cangjie3").returncode, 0)
        self.assertEqual(installed(), {"fcitx5-table-cangjie3"})
        self.assertEqual(helper("add", "zh_TW", "typing").returncode, 0)
        self.assertEqual(self.record()["languages"], {"zh_TW": ["typing", "typing:cangjie3"]})
        self.assertEqual(helper("remove", "zh_TW").returncode, 0)
        self.assertFalse(installed())

    def test_what_is_needed_stays(self):
        # It came with Vatayana.
        subprocess.run(["apt-get", "-q", "update"], check=True, capture_output=True)
        subprocess.run(["apt-get", "-qy", "install", "language-pack-es"], check=True, capture_output=True)
        self.assertEqual(helper("add", "es", "words").returncode, 0)
        self.assertEqual(helper("remove", "es").returncode, 0)
        self.assertIn("language-pack-es", installed())
        # Another language needs it.
        self.assertEqual(helper("add", "pt", "words").returncode, 0)
        self.assertEqual(helper("add", "pt_BR", "words").returncode, 0)
        self.assertEqual(helper("remove", "pt").returncode, 0)
        self.assertIn("language-pack-pt", installed())
        self.assertEqual(helper("remove", "pt_BR").returncode, 0)
        self.assertNotIn("language-pack-pt", installed())
        # Another app needs it.
        self.assertEqual(helper("add", "it", "words,pictures").returncode, 0)
        subprocess.run(["apt-get", "-qy", "install", "someone-elses-app"], check=True, capture_output=True)
        self.assertEqual(helper("remove", "it").returncode, 0)
        self.assertEqual(installed(), {"language-pack-es", "someone-elses-app", "tesseract-ocr-ita"})

    def test_nothing_is_pushed_out(self):
        subprocess.run(["apt-get", "-q", "update"], check=True, capture_output=True)
        subprocess.run(["apt-get", "-qy", "install", "hunspell-de-de"], check=True, capture_output=True)
        self.assertEqual(helper("add", "de", "words,spelling").returncode, 0)
        self.assertIn("hunspell-de-de", installed())
        self.assertNotIn("hunspell-de-de-frami", installed())

    def test_two_at_once(self):
        jobs = [subprocess.Popen([str(HELPER), "add", code, parts], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for code, parts in (("it", "words"), ("ja", "words,typing"))]
        self.assertEqual([job.wait() for job in jobs], [0, 0])
        self.assertEqual(set(self.record()["languages"]), {"it", "ja"})
        self.assertLessEqual({"language-pack-it", "fcitx5-mozc", "mozc-server"}, installed())

    def test_waits_for_another_installation(self):
        busy = subprocess.Popen([sys.executable, "-c", "import fcntl, time; f = open('/var/lib/dpkg/lock-frontend', 'w'); "
                                 "fcntl.lockf(f, fcntl.LOCK_EX); print(1, flush=True); time.sleep(6)"], stdout=subprocess.PIPE)
        busy.stdout.readline()
        begun = time.monotonic()
        self.assertEqual(helper("add", "it", "words").returncode, 0)
        self.assertGreater(time.monotonic() - begun, 4)
        busy.communicate()

    def test_window_closed_half_way(self):
        job = subprocess.Popen([str(HELPER), "add", "ja", "words,typing"], stdout=subprocess.PIPE)
        job.stdout.readline()
        job.stdout.close()
        self.assertEqual(job.wait(), 0)
        self.assertIn("fcitx5-mozc", installed())

    def test_no_internet(self):
        self.source("http://127.0.0.1:9/")
        self.assertEqual(helper("add", "it", "words").returncode, 3)
        self.assertFalse(installed())
        self.assertFalse(json.loads(helper("plan", "it").stdout)["lists"])


if __name__ == "__main__":
    unittest.main()
