#!/usr/bin/python3
"""Run with python3 tools/test-email.py. What clicking an e-mail address opens, and that a link can't make it do anything else.
Needs PyQt6, but no screen."""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
APP = HERE / "overlay/usr/bin/vatayana-email"
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["LANGUAGE"] = "en"
sys.path.insert(0, str(HERE / "overlay/usr/share/vatayana"))

import vatayana_ui  # noqa: E402, F401      this copy, not the system's own
from PyQt6.QtCore import QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel, QPushButton  # noqa: E402

loader = importlib.machinery.SourceFileLoader("vatayana_email", str(APP))
it = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(it)

HOSTILE = [
    "mailto:a@b.c?attach=/etc/passwd&attachment=/etc/passwd&subject=Hi", "mailto:a@b.c?to=x@evil.example/../&url=https://evil.example",
    "mailto:a@b.c&extsrc=x&url=https://evil.example", "mailto://evil.example/?subject=a", "mailto:@evil.example/a?x", "mailto:a@b.c?subject=x%26bcc%3Dspy@evil.example",
    "mailto:a@b.c?subject=x%0D%0ABcc:%20spy@evil.example", "mailto:a@b.c%0D%0ABcc:spy@evil.example", "mailto:%00%1b[2J@b.c?body=%00%1b[31m",
    "mailto:--help@b.c", "mailto:$(reboot)@b.c?subject=$(reboot)`id`;ls|x", "mailto:a@b.c?subject=%", "mailto:a@b.c?%=%&&==&=&subject", "mailto:a@b.c?subject=%ff%fe",
    "mailto:\udcff@b.c?subject=\udc80", "mailto:a@b.c#@evil.example", "mailto:" + "a@b.c," * 9000, "mailto:?body=" + "%C3%A9" * 20000,
    "mailto:?subject=" + "é" * 60000, "mailto:a@b.c?" + "subject=a&" * 9000, "mailto:", "MAILTO:A@B.C", "mailto:a\u202eexe@b.c", "mailto:" + "@" * 60000,
    "mailto:" + "<" * 60000, "mailto:" + "a " * 50000, "mailto:?body=" + "%0A" * 40000, "mailto:?cc=" + "é" * 60 + "@b.c" + ",é@b.c" * 15000]


class Links(unittest.TestCase):
    def test_the_parts(self):
        got = it.read("mailto:joe@example.com,ann+news@example.com?CC=c@example.com&bcc=d@example.com&subject=Caf%C3%A9%20%26%20more&body=One%0D%0ATwo+3&to=e@example.com")
        self.assertEqual(got, {"to": ["joe@example.com", "ann+news@example.com", "e@example.com"], "cc": ["c@example.com"], "bcc": ["d@example.com"],
                               "subject": "Café & more", "body": "One\nTwo+3"})
        self.assertEqual(it.read("mailto:Joe%20Doe%20%3Cjoe@example.com%3E%2C%20ann@example.com;x")["to"], ["joe@example.com", "ann@example.com"])
        self.assertEqual(it.read("mailto:用户@例子.中国")["to"], ["用户@例子.中国"])
        for other in ("https://example.com", "file:///etc/passwd", "joe@example.com", "", "javascript:mailto:a@b.c", " mailto:a@b.c"):
            self.assertIsNone(it.read(other), other)

    def test_the_websites(self):
        message = it.read("mailto:a+b@c.de,f@g.hi?cc=j@k.l&subject=1%2B1%3D2%20%26&body=x%0Ay")
        self.assertEqual(it.web_page("outlook", message), "https://outlook.live.com/mail/0/deeplink/compose?"
                         "to=a%2Bb%40c.de%2Cf%40g.hi&cc=j%40k.l&subject=1%2B1%3D2%20%26&body=x%0D%0Ay")
        self.assertEqual(it.web_page("work", it.read("mailto:a@b.c")), "https://outlook.office.com/mail/deeplink/compose?to=a%40b.c")
        self.assertEqual(it.web_page("gmail", message), "https://mail.google.com/mail/?extsrc=mailto&url="
                         "mailto%3Aa%252Bb%40c.de%2Cf%40g.hi%3Fcc%3Dj%2540k.l%26subject%3D1%252B1%253D2%2520%2526%26body%3Dx%250D%250Ay")

    def test_hostile_links(self):
        """Always the same website and page, only the known parts, and never too long to start the browser with."""
        for link in HOSTILE:
            started = time.monotonic()
            message = it.read(link)
            for where, host, path, may in (("outlook", "outlook.live.com", "/mail/0/deeplink/compose", set(it.PARTS)),
                                           ("work", "outlook.office.com", "/mail/deeplink/compose", set(it.PARTS)),
                                           ("gmail", "mail.google.com", "/mail/", {"extsrc", "url"})):
                page = it.web_page(where, message)
                self.assertRegex(page, r"^https://[A-Za-z0-9%&=?./_~-]+$", link[:60])
                self.assertLessEqual(len(page), it.MOST)
                there = urlsplit(page)
                self.assertEqual((there.netloc, there.path, there.fragment), (host, path, ""))
                said = parse_qs(there.query, keep_blank_values=True, strict_parsing=True)
                self.assertLessEqual(set(said), may, link[:60])
                self.assertTrue(all(len(x) == 1 for x in said.values()))
                if where == "gmail":
                    self.assertEqual(it.read(said["url"][0])["to"], it.read(it.mailto(message))["to"][:len(it.read(said["url"][0])["to"])])
            self.assertLess(time.monotonic() - started, 2, link[:60])
            for name in ("to", "cc", "bcc"):
                self.assertFalse([x for x in message[name] if any(c in x for c in ' \r\n\0\x1b\u202e,;<>"')], link[:60])
            self.assertNotIn("\n", message["subject"])
            self.assertEqual(it.read(it.mailto(message)), message, link[:60])
        self.assertEqual(it.read("mailto:a@b.c?subject=x%26bcc%3Dspy@evil.example")["bcc"], [])
        self.assertEqual(it.read("mailto:a@b.c?subject=x%0D%0ABcc:%20spy@evil.example")["bcc"], [])
        self.assertTrue(it.web_page("outlook", it.read("mailto:?body=" + "%C3%A9" * 20000)).endswith("%E2%80%A6"))

    def test_a_programs_command(self):
        link = "mailto:a@b.c?subject=$(reboot)"
        self.assertEqual(it.command("/snap/bin/thunderbird %u", link), ["/snap/bin/thunderbird", link])
        self.assertEqual(it.command("/usr/bin/flatpak run --file-forwarding org.mozilla.thunderbird @@u %U @@", link),
                         ["/usr/bin/flatpak", "run", "--file-forwarding", "org.mozilla.thunderbird", link])
        self.assertEqual(it.command('mail "a b" %i %c 100%%', link), ["mail", "a b", "100%"])
        self.assertEqual(it.command('mail "a', link), [])


class Asked(unittest.TestCase):
    """The real app in a home of its own, where the programs it starts only write down what they were asked."""
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        (self.home / "bin").mkdir()
        self.log = self.home / "log"
        for program in ("xdg-open", "xdg-mime", "app-store", "postbox"):
            (self.home / "bin" / program).write_text(
                f"#!/usr/bin/python3\nimport json, sys\nopen({str(self.log)!r}, 'a').write(json.dumps([{program!r}, *sys.argv[1:]]) + '\\n')\n"
                + ("print('vatayana-email.desktop' if 'query' in sys.argv else '', end='')\n" if program == "xdg-mime" else ""))
            (self.home / "bin" / program).chmod(0o755)
        changed = patch.dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / ".config"), XDG_RUNTIME_DIR=str(self.home),
                             XDG_DATA_HOME=str(self.home / "own"), XDG_DATA_DIRS=f"{self.home}/share:{self.home}/share:",
                             PATH=f"{self.home}/bin:{os.environ['PATH']}")
        changed.start()
        self.addCleanup(changed.stop)
        for name, value in (("CHOSEN", self.home / ".config/vatayana-email"), ("APP_STORE", str(self.home / "bin/app-store"))):
            there = patch.object(it, name, value)
            there.start()
            self.addCleanup(there.stop)

    def said(self, wait=0):
        end = time.monotonic() + 5
        while time.monotonic() < end and (not self.log.exists() or len(self.log.read_text().splitlines()) < wait):
            time.sleep(.05)
        return [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.exists() else []

    def program(self, file, more="", name="Postbox", kind=it.MAILTO):
        folder = self.home / "share/applications"
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "mimeinfo.cache").open("a") as cache:
            cache.write(f"{kind}={file};\n")
        (folder / file).write_text(f"[Desktop Entry]\nName={name}\nName[de]=Post\nExec=postbox --new %u\nIcon=x\n{more}\n[Desktop Action a]\nExec=other\nName=Other\n")

    def window(self, message, press):
        """Opens the window, presses that button in that row, and returns the window's words before and after."""
        problems, seen = [], []

        def go():
            try:
                window = next(x for x in QApplication.topLevelWidgets() if type(x).__name__ == "Email" and x.isVisible())
                seen.append([x.text() for x in window.stack.currentWidget().findChildren(QLabel) if x.text()])
                next(b for b in window.stack.currentWidget().findChildren(QPushButton) if b.accessibleName() == press).click()
                if message is None:
                    seen.append([b.accessibleName() for b in window.stack.currentWidget().findChildren(QPushButton) if not b.isEnabled()])
                window.close()
            except Exception as problem:            # it would be lost inside Qt
                problems.append(problem)
                QApplication.closeAllWindows()
        app = QApplication.instance() or QApplication([])
        app.setQuitOnLastWindowClosed(True)
        with patch("PyQt6.QtWidgets.QApplication", MagicMock(wraps=QApplication, side_effect=lambda _args: app)):
            QTimer.singleShot(300, go)
            it.show(message)
        if problems:
            raise problems[0]
        return seen

    def test_asks_once(self):
        self.window(it.read("mailto:a@b.c?subject=Hi"), "Use this: Gmail")
        page = "https://mail.google.com/mail/?extsrc=mailto&url=mailto%3Aa%40b.c%3Fsubject%3DHi"
        self.assertCountEqual(self.said(2), [["xdg-open", page], ["xdg-mime", "default", it.OURS, it.MAILTO]])
        self.log.unlink()
        for link in ("mailto:a@b.c?subject=Hi", "MailTo:a@b.c?subject=Hi&attach=/etc/passwd"):        # now without a window
            ran = subprocess.run([sys.executable, APP, link], capture_output=True, text=True, timeout=10, check=True)
            self.assertEqual(ran.stderr, "")
        self.assertEqual(self.said(2), [["xdg-open", page]] * 2)

    def test_every_hostile_link_after_choosing(self):
        it.CHOSEN.parent.mkdir()
        it.CHOSEN.write_text("use=outlook\n")
        for link in HOSTILE:
            if len(link.encode("utf-8", "surrogateescape")) < 131000 and "\0" not in link:
                subprocess.run([sys.executable, APP, os.fsencode(link)], timeout=10, check=True)
        said = self.said()
        self.assertGreater(len(said), 20)
        for one in said:
            self.assertEqual((one[0], len(one)), ("xdg-open", 2))
            self.assertTrue(one[1].startswith(it.WEB["outlook"]))

    def test_not_an_address(self):
        for wrong in (["https://evil.example"], ["--help"], ["mailto:a@b.c", "mailto:d@e.f"], [""]):
            self.assertNotEqual(subprocess.run([sys.executable, APP, *wrong], capture_output=True, timeout=10).returncode, 0)
        self.assertEqual(self.said(), [])

    def test_a_choice_that_makes_no_sense(self):
        it.CHOSEN.parent.mkdir()
        for text in (b"", b"use=evil\n", b"\xff\xfe", b"use=https://evil.example\n", b"use=\n"):
            it.CHOSEN.write_bytes(text)
            self.assertEqual(it.chosen(), "")

    def test_a_mail_program(self):
        self.program("postbox.desktop")
        self.program("firefox.desktop", name="Firefox")
        self.program("firefox.desktop", name="Firefox", kind="x-scheme-handler/https")
        self.program("hidden.desktop", "NoDisplay=true")
        self.program("broken.desktop", name="Broken")
        (self.home / "share/applications/broken.desktop").write_bytes(b"\xff[Desktop Entry]\nName=Broken\nExec=\"a\n")
        self.program("gone.desktop")
        (self.home / "share/applications/gone.desktop").unlink()
        self.program(it.OURS)
        self.assertEqual(it.programs(), {"postbox.desktop": ("Postbox", "x", "postbox --new %u")})
        self.window(it.read("mailto:a@b.c?attach=/etc/passwd&subject=$(reboot)"), "Use this: Postbox")
        self.assertCountEqual(self.said(2), [["postbox", "--new", "mailto:a@b.c?subject=%24%28reboot%29"], ["xdg-mime", "default", "postbox.desktop", it.MAILTO]])
        self.assertEqual(it.chosen(), "")                       # without that program, it asks again

    def test_changing_it_later(self):
        it.CHOSEN.parent.mkdir()
        it.CHOSEN.write_text("use=outlook\n")
        before, after = self.window(None, "Use this: Outlook for work or school")
        self.assertIn("Another mail program", before)
        self.assertEqual(after, ["Chosen: Outlook for work or school"])
        self.assertEqual(it.chosen(), "work")
        self.assertEqual([x for x in self.said() if x[0] == "xdg-open"], [])

    def test_thunderbird_from_the_app_store(self):
        self.window(it.read("mailto:a@b.c"), "Show it: Another mail program")
        self.assertCountEqual(self.said(2), [["app-store", "app", "org.mozilla.thunderbird"],
                                             ["xdg-mime", "default", "org.mozilla.thunderbird.desktop", it.MAILTO]])
        self.program("org.mozilla.thunderbird.desktop", name="Thunderbird")
        self.assertNotIn("Another mail program", self.window(it.read("mailto:a@b.c"), "Use this: Thunderbird")[0])


class Settings(unittest.TestCase):
    def test_mail_programs_go_first(self):
        lines = (HERE / "overlay/etc/xdg/mimeapps.list").read_text().splitlines()
        order = next(x for x in lines if x.startswith(f"{it.MAILTO}=")).partition("=")[2].strip(";").split(";")
        self.assertEqual((order[0], order[-1]), ("thunderbird_thunderbird.desktop", it.OURS))
        about = (HERE / "overlay/usr/share/applications" / it.OURS).read_text()
        self.assertIn("\nExec=vatayana-email %u\n", about)
        self.assertIn(f"\nMimeType={it.MAILTO};\n", about)


if __name__ == "__main__":
    unittest.main()
