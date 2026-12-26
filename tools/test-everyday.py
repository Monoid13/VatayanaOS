"""Run with python3 tools/test-everyday.py. Plain app names, what a Windows installer leads to, the password boxes,
sign-in pages of public Wi-Fi, reading text off the screen, a forgotten password, shortcuts, swipes and USB drives."""
import contextlib
import ctypes
import http.server
import importlib.util
import json
import os
import re
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"


class PlainNames(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        (self.top / "from").mkdir()
        text = (OVERLAY / "usr/libexec/vatayana/plain-names").read_text()
        self.apps = re.findall(r"^([\w.-]+)\|", text, re.M)
        text = text.replace("from=/usr/share/applications", f"from={self.top}/from").replace(
            "to=/usr/local/share/applications", f"to={self.top}/to")
        self.script = self.top / "plain-names"
        self.script.write_text(text)
        for app in self.apps:
            (self.top / "from" / f"{app}.desktop").write_text(
                "[Desktop Entry]\nName=Old\nName[de]=Alt\nName[nl]=Oud\nExec=old\nKeywords=one;two\nKeywords[de]=eins;\n"
                "\n[Desktop Action new]\nName=New window\nName[de]=Neues Fenster\n")

    def run_it(self, *args):
        return subprocess.run(["sh", self.script, *args], capture_output=True, text=True)

    def made(self, app):
        return (self.top / "to" / f"{app}.desktop").read_text()

    def test_names_and_words(self):
        self.assertEqual(self.run_it("install").returncode, 0)
        lines = self.made("org.kde.dolphin").splitlines()
        for line in ("Name=Files", "Name[de]=Dateien", "Name[zh_CN]=文件", "Name[nl]=Oud", "Name=New window", "Name[de]=Neues Fenster"):
            self.assertEqual(lines.count(line), 1, line)
        self.assertNotIn("Name[de]=Alt", lines)
        for start in ("Keywords=one;two;", "Keywords[de]=eins;"):
            words = next(x for x in lines if x.startswith(start)).split("=")[1].split(";")
            self.assertIn("Old", words)                                 # its own name still finds it

    def test_an_app_without_words_gets_them(self):
        file = self.top / "from/org.kde.kwrite.desktop"
        file.write_text("[Desktop Entry]\nName=KWrite\nExec=kwrite\n\n[Desktop Action new]\nName=New\n")
        self.run_it("install")
        main, action = self.made("org.kde.kwrite").split("[Desktop Action new]")
        self.assertIn("Keywords=KWrite;", main)
        self.assertNotIn("Keywords", action)

    def test_a_missing_app(self):
        (self.top / "from/org.kde.kolourpaint.desktop").unlink()
        self.assertNotEqual(self.run_it("install").returncode, 0)       # a mistake while building
        self.assertEqual(self.run_it().returncode, 0)                   # taken off by its owner
        self.assertFalse((self.top / "to/org.kde.kolourpaint.desktop").exists())
        self.assertTrue((self.top / "to/org.kde.dolphin.desktop").exists())

    def test_an_app_taken_off_later(self):
        """Its entry goes too, or the Start menu would keep one that does nothing."""
        self.run_it("install")
        (self.top / "from/org.kde.kamoso.desktop").unlink()
        self.assertEqual(self.run_it().returncode, 0)
        self.assertFalse((self.top / "to/org.kde.kamoso.desktop").exists())
        self.assertTrue((self.top / "to/org.kde.dolphin.desktop").exists())

    def test_addresses_go_through_the_app_store(self):
        one = self.top / "from/org.kde.discover.snap.desktop"
        one.write_text("[Desktop Entry]\nExec=plasma-discover %U\nMimeType=x-scheme-handler/snap;\n\n[Desktop Action Updates]\nExec=plasma-discover --mode update\n")
        self.assertEqual(self.run_it("install").returncode, 0)
        self.assertEqual(self.made("org.kde.discover.snap"), one.read_text().replace("plasma-discover %U", "/usr/libexec/vatayana/app-store %U"))
        one.unlink()
        self.assertEqual(self.run_it().returncode, 0)
        self.assertFalse((self.top / "to/org.kde.discover.snap.desktop").exists())

    def test_kcalc_is_only_hidden_once(self):
        there, copy, ours = (self.top / x for x in ("from/org.kde.kcalc.desktop", "to/org.kde.kcalc.desktop", "from/vatayana-calculator.desktop"))
        ours.write_text((OVERLAY / "usr/share/applications/vatayana-calculator.desktop").read_text())
        there.write_text("[Desktop Entry]\nName=KCalc\nExec=kcalc\nX-KDE-Shortcuts=Calculator\n")
        self.assertEqual(self.run_it().returncode, 0)
        self.assertFalse(copy.exists())                                 # someone installed it on purpose
        copy.write_text("[Desktop Entry]\nName=Calculator\nExec=kcalc\n")    # Vatayana 2.0
        for _ in range(2):
            self.assertEqual(self.run_it().returncode, 0)
            self.assertIn("NoDisplay=true\n", copy.read_text())
            self.assertIn("Exec=vatayana-calculator\n", copy.read_text())
            self.assertNotIn("X-KDE-Shortcuts", copy.read_text())
        there.unlink()
        self.assertEqual(self.run_it().returncode, 0)
        self.assertFalse(copy.exists())
        there.write_text("[Desktop Entry]\nName=KCalc\nExec=kcalc\n")
        self.assertEqual(self.run_it().returncode, 0)
        self.assertFalse(copy.exists())

    def test_twice_is_the_same_as_once(self):
        self.run_it()
        once = {p.name: p.read_text() for p in (self.top / "to").iterdir()}
        self.run_it()
        self.assertEqual(once, {p.name: p.read_text() for p in (self.top / "to").iterdir()})


class WindowsPrograms(unittest.TestCase):
    def ask(self, name, answer):
        """Opens a file of that name, gives that answer, and returns what was run."""
        with tempfile.TemporaryDirectory() as top:
            Path(top, name).touch()
            for program in ("kdialog", "app-store", "wine", "firefox", "vatayana-office", "libreoffice", "vatayana-onedrive", "vatayana-updates",
                            "okular", "ark", "systemsettings", "xdg-open"):
                Path(top, "bin").mkdir(exist_ok=True)
                file = Path(top, "bin", program)
                file.write_text(f'#!/bin/sh\necho "{program} $*" >> "{top}/log"\n' + (f"exit {answer}\n" if program == "kdialog" else ""))
                file.chmod(0o755)
            script = Path(top, "bin/vatayana-run-exe")
            script.write_text((OVERLAY / "usr/bin/vatayana-run-exe").read_text().replace("/usr/libexec/vatayana/app-store", "app-store"))
            subprocess.run(["sh", script, Path(top, name)], check=True, timeout=20,
                           env={**os.environ, "PATH": f"{top}/bin:{os.environ['PATH']}", "LANGUAGE": "en", "HOME": top})
            return Path(top, "log").read_text()

    def test_the_version_for_this_system(self):
        for name, page in (("ChromeSetup.exe", "com.google.Chrome"), ("SpotifySetup.exe", "com.spotify.Client"),
                           ("ZoomInstallerFull.exe", "us.zoom.Zoom"), ("vlc-3.0.21-win64.exe", "org.videolan.VLC"),
                           ("Thunderbird Setup 140.0.exe", "org.mozilla.thunderbird"), ("BraveBrowserSetup-ABC123.exe", "com.brave.Browser"),
                           ("inkscape-1.4.2.msi", "org.inkscape.Inkscape"), ("krita-x64-5.2.9-setup.exe", "org.kde.krita"),
                           ("DropboxInstaller.exe", "com.dropbox.Client"), ("AnyDesk.exe", "com.anydesk.Anydesk"),
                           ("signal-desktop-win-7.80.0.exe", "org.signal.Signal"), ("Bitwarden-Installer-2026.11.0.exe", "com.bitwarden.desktop"),
                           ("FileZilla_3.69.3_win64-setup.exe", "org.filezillaproject.Filezilla")):
            self.assertIn(f"app-store app {page}\n", self.ask(name, 0), name)

    def test_what_is_here_already(self):
        for names, opens in ((("OneDriveSetup.exe",), "vatayana-onedrive "), (("WhatsApp Installer.exe", "WhatsAppSetup.exe"), "xdg-open https://web.whatsapp.com/"),
                             (("AcroRdrDC2600120345_en_US.exe", "Reader_en_install.exe", "readerdc64_de_xa_crd_install.exe"), "okular "),
                             (("7z2601-x64.exe", "7z2601-x64.msi", "winrar-x64-720.exe", "wrar720.exe"), "ark "),
                             (("HPEasyStart_17_4.exe", "win-mg3600-1_1-mcd.exe", "win-mg3600-1_1-mcd (1).exe", "MFC-L2710DW-inst-C1.EXE", "HL-L2350DW-inst-B1-EU.EXE", "HL-1110-inst-B1.EXE",
                               "Epson_ET-2850_Setup.exe"), "systemsettings kcm_printer_manager"),
                             (("avast_free_antivirus_setup_online.exe", "MBSetup.exe", "eset_internet_security_live_installer.exe",
                               "eset_home_security_essential_live_installer.exe", "avg_internet_security_setup.exe", "Norton360.exe"), "vatayana-updates ")):
            for name in names:
                said = self.ask(name, 0).splitlines()
                self.assertEqual(said[-1], opens, name)
                self.assertNotIn("wine", " ".join(said[1:]), name)
                self.assertIn("--no-label Run the Windows file anyway", said[0], name)

    def test_names_that_only_look_like_it(self):
        for name in ("FileZilla_Server_1.10.1_win64-setup.exe", "Brotherhood.exe", "setupdf.exe", "essential.exe", "reader.exe", "winmine.exe", "SprinterSetup.exe",
                     "Blueprinter Setup.exe", "PDFPrinterSetup.exe", "MFCLibraryInstaller.exe", "HL2-Installer.exe", "Printer Simulator.exe", "Signal Generator.exe",
                     "SophosConnect_2.3.1_IPsec.msi", "avast_secure_browser_setup.exe", "setup.exe"):
            self.assertIn("wine start /unix", self.ask(name, 0), name)

    def start(self, home, scale="1", reg=None, name="setup.exe", wine_works=True):
        """Starts a program with that scale and that user.reg, and returns what Wine was asked and what was said."""
        home, prefix, bin_ = Path(home), Path(home, ".wine"), Path(home, "bin")
        bin_.mkdir(exist_ok=True)
        if reg is not None:
            prefix.mkdir(exist_ok=True)
            (prefix / "user.reg").write_bytes(reg)
        for program, does in (("kreadconfig6", f"printf '%s\\n' '{scale}'"), ("qdbus6", ""),
                              ("kdialog", 'case $* in *--progressbar*) echo "org.kde.kdialog-7 /ProgressDialog" ;; esac'),
                              ("wine", 'case $1 in reg) ' + (f'mkdir -p "{prefix}"' if wine_works else "exit 1") + " ;; esac")):
            (bin_ / program).write_text(f'#!/bin/sh\nprintf "%s\\n" "{program} $*" >> "{home}/log"\n{does}\n')
            (bin_ / program).chmod(0o755)
        (home / name).touch()
        (home / "log").unlink(missing_ok=True)
        ran = subprocess.run(["sh", OVERLAY / "usr/bin/vatayana-run-exe", home / name], timeout=20, capture_output=True, text=True,
                             env={**{k: v for k, v in os.environ.items() if k != "WINEPREFIX"}, "PATH": f"{bin_}:{os.environ['PATH']}",
                                  "LANGUAGE": "en", "HOME": str(home)})
        self.assertEqual((ran.returncode, ran.stderr), (0, ""))
        said = (home / "log").read_text()
        self.assertTrue(said.endswith(f"wine start /unix {home / name}\n"), said)
        return [int(x) for x in re.findall(r"^wine reg add .* /d (\S+) /f$", said, re.M)], said

    @staticmethod
    def reg(value=None, elsewhere=""):
        line = "" if value is None else f'"LogPixels"=dword:{value:08x}\n'
        return (f'WINE REGISTRY Version 2\n\n[Control Panel\\\\Colors] 17\n"LogPixels"=dword:00000001\n{elsewhere}\n'
                f'[Control Panel\\\\Desktop] 1766600000\n#time=1dc\n"FontSmoothing"="2"\n{line}\n'
                '[Control Panel\\\\Desktop\\\\WindowMetrics] 17\n"LogPixels"=dword:00000002\n').encode()

    def test_the_size_follows_the_screen(self):
        with tempfile.TemporaryDirectory() as home:
            self.assertEqual(self.start(home, "1", self.reg())[0], [])          # nothing to do, so Wine isn't asked
            self.assertEqual(self.start(home, "1.5", self.reg())[0], [144])
            self.assertEqual(self.start(home, "1.5", self.reg())[0], [144])     # not in the file yet
            self.assertEqual(self.start(home, "1.5", self.reg(144))[0], [])
            self.assertEqual(self.start(home, "2", self.reg(144))[0], [192])
            self.assertEqual(self.start(home, "1.25", self.reg(144))[0], [120])  # changed again before it was in the file
            self.assertEqual(self.start(home, "1.25", self.reg(120))[0], [])
            self.assertEqual(self.start(home, "1", self.reg(120))[0], [96])

    def test_their_own_size_stays(self):
        with tempfile.TemporaryDirectory() as home:
            self.assertEqual(self.start(home, "2", self.reg(120))[0], [])       # chosen before we ever set it
            self.assertEqual(self.start(home, "1.5", self.reg())[0], [144])
            self.assertEqual(self.start(home, "1.5", self.reg(144))[0], [])
            self.assertEqual(self.start(home, "1.5", self.reg(96))[0], [])      # chosen after it
            self.assertEqual(self.start(home, "2", self.reg(96))[0], [])

    def test_the_first_time_says_so(self):
        with tempfile.TemporaryDirectory() as home:
            asked, said = self.start(home, "1.75")
            self.assertEqual(asked, [168])
            self.assertRegex(said, r"(?s)--progressbar Getting ready.*showCancelButton false.*wine reg add.*ProgressDialog\.close.*wine start")
            self.assertNotIn("progressbar", self.start(home, "1.75", self.reg(168))[1])

    def test_a_scale_or_a_file_that_makes_no_sense(self):
        for scale in ("", "0", "-2", "abc", "1.5; reboot", "1,5", "nan", "$(touch bad)", "1e9"):
            with tempfile.TemporaryDirectory() as home:
                self.assertEqual(self.start(home, scale, self.reg())[0], [], scale)
        with tempfile.TemporaryDirectory() as home:
            self.assertEqual(self.start(home, "99999999", self.reg())[0], [480])
        for reg in (b"", b"\0\xff\xfe" * 500, b'[Control Panel\\\\Desktop]\n"LogPixels"=dword:zz\n', b'[Control Panel\\\\Desktop]\n"LogPixels"="$(reboot)"\n'):
            with tempfile.TemporaryDirectory() as home:
                self.assertEqual(self.start(home, "2", reg)[0], [192], reg)
        with tempfile.TemporaryDirectory() as home:         # Windows' own line ends
            self.assertEqual(self.start(home, "2", self.reg(120).replace(b"\n", b"\r\n"))[0], [])
        with tempfile.TemporaryDirectory() as home:         # a broken Wine still gets to say so itself
            self.assertEqual(self.start(home, "2", self.reg(), wine_works=False)[0], [192])
            self.assertFalse(Path(home, ".wine/.vatayana-scale").exists())

    def test_strange_file_names(self):
        for name in ("-rf.exe", "a b  c.exe", "$(touch bad).exe", "`id`.exe", "it's \"new\".exe", "Übung 練習.exe", "%u;reboot.exe", "a\\nb.exe"):
            with tempfile.TemporaryDirectory() as home:
                self.start(home, "1.5", self.reg(), name)
                self.assertFalse(Path(home, "bad").exists(), name)

    def test_the_windows_one_anyway(self):
        said = self.ask("krita-x64-5.2.9-setup.exe", 2)
        self.assertNotIn("wine", said)
        self.assertIn("wine start /unix", self.ask("setup.exe", 0))
        self.assertNotIn("app-store", self.ask("setup.exe", 0))


class PasswordBoxes(unittest.TestCase):
    def test_a_password_is_always_asked(self):
        """The same as in check-system.sh, which only runs at the end of a build."""
        for file in (OVERLAY / "usr/share/polkit-1/actions").glob("org.vatayana.*.policy"):
            for action in ET.parse(file).iter("action"):
                allowed = [action.find(f"defaults/{who}").text for who in ("allow_any", "allow_inactive", "allow_active")]
                if file.name == "org.vatayana.windows-beside.policy":
                    self.assertEqual(allowed[:2], ["no", "no"], file.name)
                else:
                    self.assertNotIn("yes", allowed, file.name)

    def test_each_asks_the_administrator_for_one_thing(self):
        for name, wanted in (("go-back", {("/usr/bin/vatayana-update", "--undo")}),
                             ("start-first", {("/usr/libexec/vatayana/windows-beside", "first")})):
            found = set()
            for action in ET.parse(OVERLAY / f"usr/share/polkit-1/actions/org.vatayana.{name}.policy").iter("action"):
                notes = {a.get("key").rsplit(".", 1)[1]: a.text for a in action.iter("annotate")}
                found.add((notes["path"], notes["argv1"]))
                self.assertEqual([action.find(f"defaults/{who}").text for who in ("allow_any", "allow_inactive", "allow_active")],
                                 ["no", "no", "auth_admin"])
            self.assertLessEqual(wanted, found)
            self.assertLessEqual({a for _path, a in found}, {"--undo", "--again", "first"})


class DeletedAccounts(unittest.TestCase):
    def test_the_pin_goes_too(self):
        """Or it would open a new account that gets the same name and number."""
        with tempfile.TemporaryDirectory() as top:
            for name, text in (("1001", '{"salt": "a", "name": "ann"}'), ("1002", '{"salt": "a", "name": "annette"}'), ("1003", '{"salt": "a", "name": "joann"}'),
                               ("1001.lock", ""), ("0", '{"salt": "a"}'), ("987654", '{"salt": "a"}')):
                Path(top, name).write_text(text)
            script = (OVERLAY / "etc/shadow-maint/userdel-post.d/vatayana-pin").read_text().replace("/var/lib/vatayana/pins", top)
            done = subprocess.run(["sh", "-c", script], env={"PATH": os.environ["PATH"], "ACTION": "userdel", "SUBJECT": "ann"}, capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            # Two are from before the name was written down. One of those belongs to somebody.
            self.assertEqual(sorted(os.listdir(top)), ["0", "1001.lock", "1002", "1003"])
            script = script.replace(top, top + "/none")
            self.assertEqual(subprocess.run(["sh", "-c", script], env={"PATH": os.environ["PATH"], "SUBJECT": "ann"}).returncode, 0)

    def test_userdel_can_run_it(self):
        """If not, userdel would say that the account couldn't be deleted."""
        self.assertTrue(os.access(OVERLAY / "etc/shadow-maint/userdel-post.d/vatayana-pin", os.X_OK))

class PublicWifi(unittest.TestCase):
    """The Network app, with a pretend nmcli and pretend websites. It needs no Qt for this."""

    @classmethod
    def setUpClass(cls):
        def pretend(name, **has):
            module = types.ModuleType(name)
            module.__dict__.update(has, __getattr__=lambda what: type(what, (), {}))
            return module
        qt = {name: pretend(name) for name in ("PyQt6", "PyQt6.QtGui", "PyQt6.QtWidgets", "vatayana_ui")}
        qt["PyQt6.QtCore"] = pretend("PyQt6.QtCore", pyqtSignal=lambda *_: None)
        cls.app = types.ModuleType("network")
        path = list(sys.path)
        with patch.dict(sys.modules, qt):
            exec(compile((OVERLAY / "usr/bin/vatayana-network").read_text(), "vatayana-network", "exec"), cls.app.__dict__)
        sys.path[:] = path

    def diagnose(self, connectivity="full", site="", numbers="", looked="b false"):
        def ask(*command, **_):
            if command[0] == "busctl":
                return looked
            return connectivity if command[-2:] == ("connectivity", "check") else "enabled"
        with patch.multiple(self.app, ask=ask, opens_a_site=lambda: site, answers=lambda *_: numbers,
                            connections=lambda: [("Wi-Fi", "wlan0", {"address": "10.0.0.2"})]):
            return self.app.diagnose()

    def test_what_it_says(self):
        self.assertEqual(self.diagnose("portal", "real")[0], "sign-in")
        self.assertEqual(self.diagnose("full", "other")[0], "sign-in")          # also when nobody checks for sign-in pages
        self.assertEqual(self.diagnose("limited", "other", looked="b true")[0], "sign-in")
        # Ubuntu's page came through: a filter or a wrong name lookup answers, and there's no page to sign in on.
        self.assertIn("website names", self.diagnose("full", "other", "real", "b true")[1])
        self.assertIn("can't reach the internet", self.diagnose("full", "other", "other", "b true")[1])
        self.assertEqual(self.diagnose("limited", "real")[:2], (True, "Your internet is working."))
        self.assertIn("website names", self.diagnose("full", "", "real")[1])
        for numbers in ("", "other"):
            self.assertIn("can't reach the internet", self.diagnose("full", "", numbers)[1])

    def test_step_by_step(self):
        """The first part that doesn't work is found, also when the router itself has gone or a VPN is in the way."""
        def look(neighbour, vpn="", numbers=""):
            steps = {}

            def ask(*command, **_):
                return {"ip": f"192.168.1.1 {neighbour}", "ping": ""}.get(command[0], f"802-3-ethernet:Cable\n{vpn}" if "TYPE,NAME" in command else "limited" if command[-1] == "check" else "enabled")
            with patch.multiple(self.app, ask=ask, opens_a_site=lambda: "", answers=lambda *_: numbers,
                                connections=lambda: [("Wi-Fi", "wlan0", {"address": "192.168.1.5", "router": "192.168.1.1"})]):
                return self.app.diagnose(steps.__setitem__)[1], steps
        self.assertEqual(look("lladdr 02:00:00:00:00:01 REACHABLE"), ("This computer reaches your network, but the network can't reach the internet.", {0: True, 1: True, 2: False}))
        for gone in ("FAILED", "INCOMPLETE"):
            self.assertEqual(look(gone), ("The router doesn't answer.", {0: True, 1: False}))
        self.assertEqual(look("STALE", "wireguard:Work: Berlin")[0], "A VPN is switched on, and nothing comes through it.")
        self.assertEqual(look("STALE", "wireguard:Work", "real"), ("The internet works, but looking up website names doesn't.", {0: True, 1: True, 2: True, 3: False}))

    def test_what_kind_of_wifi(self):
        said = " :90:2412 MHz:130 Mbit/s:WPA2\n*:58:5955 MHz:1201 Mbit/s:WPA3\n"
        with patch.object(self.app, "ask", lambda *_, **_m: said):
            self.assertEqual(self.app.about_wifi("wlan0"), (58, "58 % · 6 GHz · 1201 Mbit/s · WPA3"))
        with patch.object(self.app, "ask", lambda *_, **_m: "*::::"):
            self.assertIsNone(self.app.about_wifi("wlan0"))

    def test_news_from_the_system(self):
        def news(*kinds):
            return b"".join(struct.pack("=IHHII", 18, kind, 0, 0, 0) + b"ab" + bytes(2) for kind in kinds)
        self.assertEqual(self.app.message_kinds(news(16, 20, 24)), {16, 20, 24})
        self.assertEqual(self.app.message_kinds(news(16)[:9] + b"x"), set())
        self.assertEqual(self.app.message_kinds(bytes(40)), {0})        # a length of nothing doesn't go on for ever

    def test_the_page_is_not_https(self):
        """Or the network couldn't put its own page in its place."""
        self.assertEqual(self.app.SIGN_IN, "http://connectivity-check.ubuntu.com/")

    @contextlib.contextmanager
    def website(self, answer):
        """Everything on port 443 ends up at a server here."""
        with socket.create_server(("127.0.0.1", 0)) as server:
            def serve():
                while True:
                    try:
                        line = server.accept()[0]
                    except OSError:
                        return
                    with contextlib.suppress(OSError), line:
                        answer(line)
            threading.Thread(target=serve, daemon=True).start()
            real = socket.create_connection
            with patch.object(socket, "create_connection", lambda _where, timeout: real(server.getsockname(), timeout)):
                yield
            server.shutdown(socket.SHUT_RDWR)

    @unittest.skipUnless(shutil.which("openssl"), "needs openssl")
    def test_only_the_real_website_counts(self):
        with tempfile.TemporaryDirectory() as top:
            def certificate(name, *more):
                subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", f"{top}/{name}.key", "-out", f"{top}/{name}.pem",
                                "-subj", "/CN=ubuntu.com", "-addext", "subjectAltName=DNS:ubuntu.com", *more], check=True, capture_output=True)
                here = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                here.load_cert_chain(f"{top}/{name}.pem", f"{top}/{name}.key")
                return lambda line: here.wrap_socket(line, server_side=True).close()
            good, fake = certificate("good"), certificate("fake")
            trust = ssl.create_default_context
            with patch.object(ssl, "create_default_context", lambda: trust(cafile=f"{top}/good.pem")):
                for answer, name, wanted in ((good, "ubuntu.com", "real"), (good, "wikipedia.org", "other"), (fake, "ubuntu.com", "other"),
                                             (lambda line: line.recv(9), "ubuntu.com", "")):
                    with self.website(answer):
                        self.assertEqual(self.app.answers("192.0.2.1", name), wanted)
        with patch.object(socket, "create_connection", side_effect=OSError):
            self.assertEqual(self.app.answers("192.0.2.1", "ubuntu.com"), "")

    def test_a_wrong_clock_is_not_a_sign_in_page(self):
        problem = ssl.SSLCertVerificationError(1, "expired")
        for code, wanted in ((9, "real"), (10, "real"), (18, "other"), (62, "other")):
            problem.verify_code = code
            with patch.object(socket, "create_connection"), patch.object(ssl, "create_default_context") as context:
                context.return_value.wrap_socket.side_effect = problem
                self.assertEqual(self.app.answers("192.0.2.1", "ubuntu.com"), wanted)

    def test_who_answers_for_the_names(self):
        def found(name, *_args, **_more):
            return [(socket.AF_INET, 1, 6, "", (name, 443))]
        for said, wanted in (({"ubuntu.com": "real", "wikipedia.org": "other"}, "real"), ({"ubuntu.com": "other", "wikipedia.org": ""}, "other"),
                             ({"ubuntu.com": "", "wikipedia.org": ""}, "")):
            with patch.object(socket, "getaddrinfo", found), patch.object(self.app, "answers", lambda address, _name, said=said: said[address]):
                self.assertEqual(self.app.opens_a_site(), wanted)

    def test_an_update_rereads_the_settings(self):
        """Never by starting NetworkManager again, which would cut the connection."""
        text = (OVERLAY / "usr/libexec/vatayana/after-update").read_text()
        # Only the memory guard may be started again: nothing depends on it.
        others = text.replace("systemctl try-restart earlyoom.service", "")
        self.assertNotRegex(others, r"systemctl [a-z-]*restart|(systemctl|service).*NetworkManager|nmcli networking")
        for there, answer, wanted in (("old", 0, "general reload conf\n"), ("old", 1, "general reload conf\n"), ("", 0, "")):
            with tempfile.TemporaryDirectory() as top:
                Path(top, "packages").write_text("network-manager-config-connectivity-ubuntu  # why\n")
                for name, does in (("dpkg-query", "[ -n '%s' ] || echo installed" % there), ("dpkg", ":"), ("apt-get", ":"),
                                   ("nmcli", f'echo "$*" >> {top}/log; exit {answer}')):
                    Path(top, name).write_text(f"#!/bin/sh\n{does}\n")
                    Path(top, name).chmod(0o755)
                Path(top, "log").touch()
                part = text.split("/usr/libexec/vatayana/switch-on")[0].replace("PATH=/usr/sbin", f"PATH={top}:/usr/sbin")
                part = part.replace("/usr/share/vatayana/packages", f"{top}/packages") + "\nexit $failed\n"
                self.assertEqual(subprocess.run(["sh", "-c", part]).returncode, 0)
                self.assertEqual(Path(top, "log").read_text(), wanted)

    def test_a_limited_connection_is_no_news(self):
        text = (OVERLAY / "etc/xdg/networkmanagement.notifyrc").read_text()
        self.assertIn("[Event/LimitedConnectivity]\nAction=None\n", text)
        self.assertNotIn("[Event/CaptivePortal]", text)


@unittest.skipUnless(importlib.util.find_spec("PyQt6"), "needs PyQt6")
class Measuring(unittest.TestCase):
    """Network's page for measuring, and the code for phones."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(OVERLAY / "usr/share/vatayana"))
        try:
            import vatayana_measure
        finally:
            sys.path.pop(0)
        cls.it = vatayana_measure

    def test_what_ping_says(self):
        some = "64 bytes from 1.1.1.1: icmp_seq=1 ttl=57 time=12.3 ms\n64 bytes from 1.1.1.1: icmp_seq=3 ttl=57 time=0.941 ms\n\n3 packets transmitted, 2 received, 33.3% packet loss, time 402ms\n"
        self.assertEqual(self.it.replies(some), (12.3, 3, 1))
        self.assertEqual(self.it.replies("3 packets transmitted, 0 received, 100% packet loss, time 402ms"), (None, 3, 3))
        self.assertEqual(self.it.replies("ping: connect: Network is unreachable"), (None, 0, 0))
        self.assertEqual([self.it.percent(x) for x in (-30, -50, -75, -100, -110)], [100, 100, 50, 0, 0])

    def test_where_the_slow_part_is(self):
        good, slow, lost, none = [(3, 3, 0)] * 8, [(180, 3, 0)] * 8, [(3, 3, 0)] * 5 + [(4, 3, 2)] * 3, [(None, 3, 3)] * 8
        for signal, router, internet, wifi, said in (
                ([80], good, good, True, "answers quickly"), ([80], none, good, True, "answers quickly"), ([80], good, [(70, 3, 0)] * 8, True, "Only fast games"),
                ([25], good, good, True, "weak here"), ([25], lost, slow, True, "weak here"), ([80], lost, lost, True, "The Wi-Fi is the slow part"),
                ([], slow, slow, False, "The way to the router"), ([80], good, slow, True, "Your own network is fine"), ([], good, lost, False, "Your own network is fine"),
                ([80], none, slow, True, "next to the router"), ([], [], slow, False, "Restart the router"), ([80], good, none, True, "Nothing comes back")):
            self.assertIn(said, self.it.verdict(signal, router, internet, wifi))

    @contextlib.contextmanager
    def server(self, size, code=200):
        """Sends that many bytes, 50 kB every hundredth of a second to each who asks."""
        class Answer(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(code)
                self.send_header("Content-Length", str(size))
                self.end_headers()
                with contextlib.suppress(OSError):
                    for _part in range(size // 50_000):
                        self.wfile.write(bytes(50_000))
                        time.sleep(.01)

            def log_message(self, *_):
                pass
        there = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answer)
        there.daemon_threads = True
        threading.Thread(target=there.serve_forever, daemon=True).start()
        with patch.dict(os.environ, {"no_proxy": "127.0.0.1"}):
            yield f"http://127.0.0.1:{there.server_port}/"
        there.shutdown()
        there.server_close()

    def test_how_fast(self):
        self.assertLessEqual(self.it.MOST, 150_000_000)             # other people use that server too
        self.assertLessEqual(self.it.ALONG, 5)
        with self.server(1_000_000) as address, patch.object(self.it, "ALONG", 2.5):      # it's asked for again and again
            fast = self.it.Speed(address)
            bits = fast.measure()
            self.assertTrue(.5 < bits / (fast.got * 8 / 2.5) < 2, (bits, fast.got))       # how much that is depends on this computer
            with patch.object(self.it, "MOST", 3_000_000):
                few = self.it.Speed(address)
                self.assertTrue(few.measure())
                self.assertLess(few.got, 6_000_000)
            stopped = self.it.Speed(address)
            threading.Timer(.4, setattr, (stopped, "stopped", True)).start()
            began = time.monotonic()
            self.assertIsNone(stopped.measure())
            self.assertLess(time.monotonic() - began, 1.5)
        with self.server(9, 404) as address:
            self.assertIsNone(self.it.Speed(address).measure())
        self.assertIsNone(self.it.Speed("http://127.0.0.1:9/").measure())

    def test_the_code_can_be_read(self):
        """With odd names and passwords, by another program than the one that made it."""
        from PyQt6.QtGui import QGuiApplication, QImage
        try:
            reader = ctypes.CDLL("libZXing.so.3")
            ctypes.CDLL("libqrencode.so.4")
        except OSError as missing:
            self.skipTest(str(missing))
        self.app = QGuiApplication.instance() or QGuiApplication(["test", "-platform", "offscreen"])
        for name in ("ZXing_ImageView_new", "ZXing_ReadBarcodes", "ZXing_Barcodes_at"):
            getattr(reader, name).restype = ctypes.c_void_p
        reader.ZXing_ImageView_new.argtypes = [ctypes.c_void_p] + [ctypes.c_int] * 5
        reader.ZXing_ReadBarcodes.argtypes = [ctypes.c_void_p] * 2
        reader.ZXing_Barcodes_at.argtypes = [ctypes.c_void_p, ctypes.c_int]
        reader.ZXing_Barcode_text.argtypes, reader.ZXing_Barcode_text.restype = [ctypes.c_void_p], ctypes.c_char_p
        for name, password in (("Home", "correct horse"), ('Bo; "5G"', 'a\\b:c;d,"'), ("Größe 客厅", "ü" * 31), ("Café", "")):
            text = self.it.for_phones(name, "wpa-psk", password)
            picture = self.it.code(text).toImage().convertToFormat(QImage.Format.Format_Grayscale8)
            bits = picture.constBits()
            bits.setsize(picture.sizeInBytes())
            data = bytes(bits)
            view = reader.ZXing_ImageView_new(data, picture.width(), picture.height(), 0x01000000, picture.bytesPerLine(), 1)
            found = reader.ZXing_ReadBarcodes(view, None)
            self.assertEqual(reader.ZXing_Barcode_text(reader.ZXing_Barcodes_at(found, 0)).decode(), text)
        self.assertEqual(self.it.for_phones('B;o', "wpa-psk", "x:y"), r"WIFI:T:WPA;S:B\;o;P:x\:y;;")
        self.assertEqual(self.it.for_phones("Café", "", ""), "WIFI:T:nopass;S:Café;;")


class SharedPython(unittest.TestCase):
    def test_a_changed_file_is_never_ignored(self):
        """switch-on works out Python files ahead. After an update, or something odd, the file itself still counts."""
        line = next(x for x in (OVERLAY / "usr/libexec/vatayana/switch-on").read_text().splitlines() if "compileall" in x)
        with tempfile.TemporaryDirectory() as top:
            file, line = Path(top, "part.py"), line.replace("/usr/share/vatayana", top)

            def says():
                return subprocess.run([sys.executable, "-I", "-B", "-c", f"import sys; sys.path.insert(0, {top!r}); import part; print(part.x)"],
                                      capture_output=True, text=True, check=True).stdout.strip()
            file.write_text("x = 1\n")
            when = file.stat()
            subprocess.run(["sh", "-euc", line], check=True)
            ready, = Path(top, "__pycache__").iterdir()
            self.assertEqual(says(), "1")
            file.write_text("x = 2\n")                      # just as long, and as old
            os.utime(file, ns=(when.st_atime_ns, when.st_mtime_ns))
            self.assertEqual(says(), "2")
            for odd in (b"", b"\0" * 5000):                 # after a power cut
                ready.write_bytes(odd)
                self.assertEqual(says(), "2")
            subprocess.run(["sh", "-euc", line], check=True)
            self.assertGreater(len(ready.read_bytes().strip(b"\0")), 16)
            file.write_text("x = (\n")                      # a mistake doesn't keep the rest of switch-on from being done
            self.assertEqual(subprocess.run(["sh", "-euc", line + "\necho more"], capture_output=True, text=True).stdout.splitlines()[-1], "more")


class ForgottenPassword(unittest.TestCase):
    """The line in the recovery menu, with a pretend whiptail and passwd, and pretend accounts."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = top = Path(folder.name)
        (top / "etc").mkdir()
        (top / "l10n.sh").write_text("")
        self.people("ann:x:1000:1000:Ann:/home/ann:/bin/bash", "bo x:x:1001:1001::/h:/bin/sh", "-rf:x:1002:1002::/h:/bin/sh",
                    "a\\nb:x:1003:1003::/h:/bin/sh", "jörg:x:1004:1004::/h:/bin/sh", "service:x:1005:1005::/:/usr/sbin/nologin")
        self.shadow("*")
        # Each window takes the next line of "answers": "cancel", or what was chosen or typed.
        self.program("whiptail", 'printf "%s\\n" "$*" >> TOP/shown\nanswer=$(head -n 1 TOP/answers); sed -i 1d TOP/answers\n'
                                 '[ "$answer" != cancel ] || exit 1\ncase "$*" in *--menu*|*--passwordbox*) printf %s "$answer" >&2 ;; esac')
        self.program("passwd", 'read -r new; printf "%s|" "$@" "$new" >> TOP/log\n'
                               'if [ -e TOP/refuse ]; then exit 0; fi\nfor name; do :; done\n'       # the real one can say 0 too
                               'NAME=$name awk -F: -v OFS=: \'$1 == ENVIRON["NAME"] { $2 = "new" } 1\' TOP/etc/shadow > TOP/s; cat TOP/s > TOP/etc/shadow')
        for name in ("systemctl", "sync", "sleep", "clear"):
            self.program(name, f'[ {name} != systemctl ] || echo "$*" >> TOP/log')
        text = (OVERLAY / "usr/lib/recovery-mode/options/vatayana-password").read_text()
        for old, new in (("PATH=/usr/sbin", f"PATH={top}:/usr/sbin"), ("/lib/recovery-mode/l10n.sh", f"{top}/l10n.sh"),
                         ("/etc/shadow", f"{top}/etc/shadow"), ("/etc/passwd", f"{top}/etc/passwd"), ("/etc/.vatayana", f"{top}/etc/.vatayana")):
            self.assertIn(old, text)
            text = text.replace(old, new)
        self.script = top / "option"
        self.script.write_text(text)

    def program(self, name, does):
        (self.top / name).write_text("#!/bin/sh\n" + does.replace("TOP", str(self.top)) + "\n")
        (self.top / name).chmod(0o755)

    def people(self, *lines):
        self.names = [x.split(":")[0] for x in lines]
        (self.top / "etc/passwd").write_text("\n".join(("root:x:0:0:root:/root:/bin/bash", "nobody:x:65534:65534::/:/bin/sh", *lines)) + "\n")

    def shadow(self, root):
        (self.top / "etc/shadow").write_text("".join(f"{n}:{p}:20000:0:99999:7:::\n" for n, p in [("root", root), *((n, "old") for n in self.names)]))

    def run_it(self, *answers, arguments=(), **more):
        for name in ("log", "shown"):
            (self.top / name).write_text("")
        (self.top / "answers").write_text("".join(f"{a}\n" for a in answers))
        done = subprocess.run(["sh", self.script, *arguments], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL,
                              env={"PATH": os.environ["PATH"], "LANG": "C.UTF-8", **more})
        self.assertEqual(sorted(p.name for p in (self.top / "etc").iterdir()), ["passwd", "shadow"])
        return done.returncode, (self.top / "log").read_text(), (self.top / "shown").read_text()

    def changed(self):
        return [x.split(":")[0] for x in (self.top / "etc/shadow").read_text().splitlines() if x.split(":")[1] == "new"]

    def test_the_menu_can_ask_about_it(self):
        self.assertTrue(os.access(OVERLAY / "usr/lib/recovery-mode/options/vatayana-password", os.X_OK))
        done = subprocess.run(["sh", self.script, "test"], capture_output=True, text=True, env={"PATH": os.environ["PATH"]})
        self.assertEqual((done.returncode, done.stdout), (0, "Set a new sign-in password\n"))
        self.assertTrue(done.stdout.isascii())
        self.assertEqual(self.run_it(arguments=("test", "mode")), (0, "", ""))         # 0: the menu makes the disk writable first

    def test_it_opens_nothing_that_was_closed(self):
        for root, code in (("*", 0), ("!", 0), ("!$y$abc", 0), ("", 0), ("$y$abc", 1)):
            self.shadow(root)
            self.assertEqual(self.run_it("cancel", arguments=("test",))[0], code, root)
            self.assertEqual(self.run_it("cancel")[0], code, root)

    def test_a_new_password(self):
        for number, name in enumerate(self.names[:-1], 1):
            self.shadow("*")
            code, log, shown = self.run_it(number, "a $x\\n%s", "a $x\\n%s", "cancel")
            self.assertEqual((code, log), (0, f"--stdin|--|{name}|a $x\\n%s|"), name)
            self.assertEqual(self.changed(), [name])
            self.assertNotIn("$x", shown)
            self.assertNotIn("service", shown)
            self.assertIn("j??rg", shown)
        self.assertTrue(self.run_it(1, "a", "a", "")[1].endswith("|reboot\n"))

    def test_stopping_changes_nothing(self):
        for answers in (("cancel",), (1, "cancel"), (1, "a", "cancel"), (1, "a", "b", "cancel"), (1, "", "", "cancel"), ("",), (99,)):
            self.assertEqual(self.run_it(*answers)[:2], (0, ""), answers)
        self.assertEqual(self.changed(), [])
        self.assertEqual(self.run_it(1, "a", "b", "", "c", "c", "cancel")[1], "--stdin|--|ann|c|")

    def test_a_refused_password(self):
        (self.top / "refuse").touch()
        code, _log, shown = self.run_it(1, "a", "a", "cancel")
        self.assertEqual(code, 0)
        self.assertIn("The password wasn't changed", shown)
        self.assertNotIn("The password is changed", shown)

    def test_no_accounts(self):
        self.people("service:x:1005:1005::/:/usr/sbin/nologin", "far:x:60001:60001::/:/bin/sh")
        code, log, shown = self.run_it("")
        self.assertEqual((code, log), (0, ""))
        self.assertIn("There are no accounts", shown)

    def test_a_disk_that_cant_be_written(self):
        self.program("mktemp", "exit 1")
        code, log, shown = self.run_it("")
        self.assertEqual((code, log), (0, ""))
        self.assertIn("nothing was changed", shown)

    def test_a_full_disk(self):
        """It still takes an empty file."""
        self.program("mktemp", "echo /dev/full")
        self.program("rm", ":")
        code, log, shown = self.run_it("")
        self.assertEqual((code, log), (0, ""))
        self.assertIn("nothing was changed", shown)

    def test_a_locked_account_asks_first(self):
        for lock in ("!", "!$y$abc", "*"):
            text = f"root:*:20000::::::\nann:{lock}:20000::::::\n"
            (self.top / "etc/shadow").write_text(text)
            code, log, shown = self.run_it(1, "cancel")
            self.assertEqual((code, log), (0, ""))
            self.assertIn("--defaultno", shown)
            self.assertEqual((self.top / "etc/shadow").read_text(), text)
            self.run_it(1, "", "a", "a", "cancel")
            self.assertEqual(self.changed(), ["ann"])
        self.shadow("*")
        self.assertNotIn("--defaultno", self.run_it(1, "cancel")[2])

    def test_other_letters_only_where_they_can_be_shown(self):
        self.program("gettext", 'printf %s "$LANGUAGE|$LANG"')
        for said, wanted in (({"LANG": "de_DE.UTF-8"}, "|de_DE.UTF-8"), ({"LANG": "zh_CN.UTF-8"}, "en|C.UTF-8"),
                             ({"LANG": "en_GB.UTF-8", "LANGUAGE": "zh_CN:en"}, "en|C.UTF-8"), ({"LANG": "fr_FR.UTF-8", "LANGUAGE": "fr:en"}, "fr:en|fr_FR.UTF-8")):
            self.assertIn(wanted, self.run_it("cancel", **said)[2])


class Shortcuts(unittest.TestCase):
    def setUp(self):
        self.keys, group = {}, ""
        for line in (OVERLAY / "etc/skel/.config/kglobalshortcutsrc").read_text().splitlines():
            if line.startswith("["):
                group = line
            elif "=" in line and not line.startswith("#"):
                name, value = line.split("=", 1)
                if "[services]" not in group:       # "what it's set to,what it was,its name"
                    value = value.replace("\\\\,", "comma")          # the key itself: Meta+\\,
                    self.assertEqual(value.count(","), 2, line)
                    value = value.split(",")[0]
                self.keys[group, name] = [k for k in value.split("\\t") if k != "none"]

    def test_none_is_used_twice(self):
        used = [k for keys in self.keys.values() for k in keys]
        self.assertEqual([k for k in used if used.count(k) > 1], [])

    def test_search(self):
        """KDE gives Windows+Q to something else, unless that's taken away."""
        self.assertEqual(self.keys["[plasmashell]", "activate application launcher"], ["Meta", "Alt+F1", "Meta+S", "Meta+Q", "Meta+Shift+F23"])
        self.assertEqual(self.keys["[plasmashell]", "manage activities"], [])


    def test_keys_of_the_desktop_entry_are_free(self):
        entry = (OVERLAY / "usr/share/kglobalaccel/vatayana-keys.desktop").read_text()
        keys = [k for line in re.findall(r"^X-KDE-Shortcuts=(.*)$", entry, re.M) for k in line.split(",")]
        script = (OVERLAY / "usr/share/kwin/scripts/vatayana-keys/contents/ui/main.qml").read_text()
        keys += [k for name, k in re.findall(r'name: "(.*?)"; sequence: "(.*?)"', script) if ("[kwin]", name) not in self.keys]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual([k for k in keys if k in sum(self.keys.values(), [])], [])
        actions = re.search(r"^Actions=(.*)$", entry, re.M)[1].split(";")
        self.assertEqual(actions, re.findall(r"^\[Desktop Action (.*)\]$", entry, re.M))

    def test_the_start_button_hears_the_keys(self):
        """KWin only names these keys. The names have to be the same in both files."""
        script = (OVERLAY / "usr/share/kwin/scripts/vatayana-keys/contents/ui/main.qml").read_text()
        start = (OVERLAY / "usr/share/plasma/plasmoids/org.vatayana.start/contents/ui/main.qml").read_text()
        heard = re.findall(r'name === "(.*?)"', start)
        self.assertEqual(len(heard), 3)
        for name in heard:
            self.assertIn(f'name: "{name}"', script)


class NewShortcuts(unittest.TestCase):
    """What an account from before the new shortcuts gets. Keys are kept as text here instead of KDE's numbers."""
    def setUp(self):
        qt = types.ModuleType("PyQt6.QtGui")
        qt.QKeySequence = None
        typing = types.ModuleType("vatayana_typing")
        typing.CONFIG, typing.bus, typing.read = Path("/nowhere"), None, None
        self.helper = types.ModuleType("new_shortcuts")
        with patch.dict(sys.modules, {"PyQt6": types.ModuleType("PyQt6"), "PyQt6.QtGui": qt, "vatayana_typing": typing}), \
                patch.object(sys, "path", list(sys.path)):
            exec((OVERLAY / "usr/libexec/vatayana/new-shortcuts").read_text(), self.helper.__dict__)
        self.helper.number = lambda key: key
        # An account as Vatayana made it: (keys, KDE's own keys)
        self.old = {(part, action): (list(earlier[0]) if earlier else ["free " + action], list(earlier[0]) if earlier else ["free " + action])
                    for part, action, _, earlier in self.helper.CHANGES}
        self.old["plasmashell", "next activity"] = (["Meta+A"], ["Meta+A"])
        self.old["org_kde_powerdevil", "powerProfile"] = (["Battery", "Meta+B"], ["Battery", "Meta+B"])

    def apply(self, now, steps=None):
        for name, keys in list(self.helper.change(now).items())[:steps]:
            for other, (held, default) in now.items():      # KDE takes a key from whatever had it
                now[other] = ([k for k in held if k not in keys], default)
            now[name] = (keys, now[name][1])
        return now

    def test_the_same_as_a_new_account(self):
        new = Shortcuts()
        new.setUp()
        now = self.apply(dict(self.old))
        for part, action, keys, _ in self.helper.CHANGES:
            self.assertEqual(now[part, action][0], keys, action)
            group = "[services][systemsettings.desktop]" if part == "systemsettings.desktop" else f"[{part}]"
            self.assertEqual([k.replace("comma", ",") for k in new.keys[group, action]], keys, action)

    def test_someones_own_choice_stays(self):
        self.old["kwin", "Window Maximize"] = (["Meta+K"], ["Meta+PgUp"])
        self.old["konsole", "_launch"] = (["Meta+T"], [])
        self.old["files", "_launch"] = (["Meta+Up"], [])
        now = self.apply(dict(self.old))
        self.assertEqual(now["kwin", "Window Maximize"][0], ["Meta+K"])
        self.assertEqual(now["konsole", "_launch"][0], ["Meta+T"])
        self.assertEqual(now["files", "_launch"][0], ["Meta+Up"])
        self.assertEqual(now["plasmashell", "cycle-panels"][0], ["Meta+Alt+P"])
        self.assertEqual(now["kwin", "Vatayana Snap Up"][0], [])

    def test_a_key_taken_off_stays_off(self):
        """KDE's own choice isn't Vatayana's here, so it's a person's: Windows+M was taken off, or everything reset."""
        self.old["kwin", "Show Desktop"] = (["Meta+D"], ["Meta+D"])
        self.old["kwin", "Window Minimize"] = (["Meta+PgDown"], ["Meta+PgDown"])
        self.old["kwin", "Switch to Desktop 1"] = ([], ["Meta+F1", "Ctrl+F1"])
        now = self.apply(dict(self.old))
        self.assertEqual(now["kwin", "Show Desktop"][0], ["Meta+D"])
        self.assertEqual(now["kwin", "Window Minimize"][0], ["Meta+PgDown"])
        self.assertEqual(now["kwin", "Switch to Desktop 1"][0], [])

    def test_an_account_from_2_0(self):
        """It had no Windows+S yet."""
        name = ("plasmashell", "activate application launcher")
        self.old[name] = (["Meta", "Alt+F1"], ["Meta", "Alt+F1"])
        self.assertIn("Meta+S", self.apply(dict(self.old))[name][0])

    def test_only_done_when_it_is_in_the_file(self):
        """With a full disk, KDE's service has the new keys but the file doesn't."""
        with tempfile.TemporaryDirectory() as top:
            done = self.helper.DONE = Path(top, "done")
            self.helper.time = types.SimpleNamespace(sleep=lambda _: None)
            for written in (False, True):
                states = iter([dict(self.old), self.apply(dict(self.old))])
                self.helper.ready = self.helper.state = lambda: next(states)
                self.helper.bus = lambda *args: None
                self.helper.read = lambda file, part, action: "Meta+A\tMeta+B,none,x" if written else "Meta+A,none,x"
                self.helper.main()
                self.assertEqual(done.exists(), written)

    def test_reading_the_file(self):
        for text, keys in (("Meta+D\tMeta+\\,,Meta+D,Peek", ["Meta+D", "Meta+,"]), ("none,Meta+T,x", []), (",none,x", []), ("", [])):
            self.helper.read = lambda *_: text
            self.assertEqual(self.helper.saved(("kwin", "x")), keys)

    def test_cut_off_anywhere(self):
        whole = self.apply(dict(self.old))
        for steps in range(len(self.helper.CHANGES)):
            now = self.apply(self.apply(dict(self.old), steps))
            self.assertEqual({k: v[0] for k, v in now.items()}, {k: v[0] for k, v in whole.items()}, steps)
        self.assertEqual(self.helper.change(whole), {})


class Swipes(unittest.TestCase):
    FOLDER = OVERLAY / "usr/share/kwin/scripts/vatayana-gestures"

    def test_kwin_finds_it(self):
        about = json.loads((self.FOLDER / "metadata.json").read_text())
        self.assertEqual((about["KPackageStructure"], about["X-Plasma-API"], about["KPlugin"]["Id"]),
                         ("KWin/Script", "declarativescript", self.FOLDER.name))
        self.assertTrue((self.FOLDER / "contents/ui/main.qml").exists())
        plugins = (OVERLAY / "etc/xdg/kwinrc").read_text().split("[Plugins]")[1].split("\n[")[0]
        self.assertIn(f"\n{self.FOLDER.name}Enabled=true\n", plugins)


class Keys(Swipes):
    FOLDER = OVERLAY / "usr/share/kwin/scripts/vatayana-keys"

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_from_a_quarter_to_the_other_side(self):
        """KDE stops at the whole upper or lower half on the way."""
        text = (self.FOLDER / "contents/ui/main.qml").read_text()
        moved = re.search(r"function moved\(\) \{\n.*?\n    \}\n", text, re.S)[0]
        script = moved + """
            let before, now, did;
            const Workspace = { slotWindowQuickTileLeft: () => did = "left", slotWindowQuickTileRight: () => did = "right" };
            const remember = () => before = now;
            const at = (left, wide, top, bottom) => ({ left, wide, top, bottom });
            const go = (a, b) => { before = a; now = b; did = ""; moved(); return did; };
            console.log([
                go(at(false, false, false, true), at(true, true, false, true)),     // right quarter, Windows+Left
                go(at(true, false, true, false), at(true, true, true, false)),      // left quarter, Windows+Right
                go(at(true, false, true, true), at(true, false, true, false)),      // left half, Windows+Up
                go(null, at(true, true, true, false)),                              // someone's own key for the upper half
                go(at(true, false, true, false), null),
            ].join());"""
        said = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(said.stdout.strip(), "left,right,,,", said.stderr)


class CopilotKey(unittest.TestCase):
    def test_the_option_is_there(self):
        """With Windows and Shift held, F23 is something else in the usual layouts. Only our own option changes that."""
        env = OVERLAY / "etc/xdg/plasma-workspace/env/vatayana-copilot.sh"
        for before, after in (({}, ""), ({"XKB_DEFAULT_OPTIONS": "grp:alt_shift_toggle"}, "grp:alt_shift_toggle,")):
            said = subprocess.run(["sh", "-euc", f'. "{env}"; printf %s "$XKB_DEFAULT_OPTIONS"'], env=before, capture_output=True, text=True)
            self.assertEqual(said.stdout, after + "fkeys:basic_13-24,vatayana:copilot", said.stderr)
        rules = (OVERLAY / "etc/xkb/rules/evdev").read_text()
        self.assertLess(rules.index("! include %S/evdev"), rules.index("vatayana:copilot = +vatayana(copilot)"))
        self.assertRegex((OVERLAY / "etc/xkb/symbols/vatayana").read_text(), r'"copilot" \{\n +replace key <FK23> \{ type\[Group1\] = "ONE_LEVEL", \[ F23 \]')


class TaskView(unittest.TestCase):
    def test_words(self):
        """KDE shows this name in the button's menu, and only makes a tip by itself for a button with a pop-up."""
        folder = OVERLAY / "usr/share/plasma/plasmoids/org.vatayana.taskview"
        names = json.loads((folder / "metadata.json").read_text())["KPlugin"]
        for language in ("de", "es", "fr", "zh_CN"):
            self.assertTrue(names[f"Name[{language}]"] and names[f"Description[{language}]"])
        text = (folder / "contents/ui/main.qml").read_text()
        for part in ("PlasmaCore.ToolTipArea", 'toolTipSubText: "Windows+Tab"', 'internalAction("remove")'):
            self.assertIn(part, text)


class UsbDrives(unittest.TestCase):
    RULES = OVERLAY / "usr/lib/udev/rules.d/91-vatayana-usb.rules"

    def test_only_usb(self):
        """SUBSYSTEMS!="usb" would be true for a USB drive too: one of the things it hangs on is always something else."""
        rules = [x for x in self.RULES.read_text().splitlines() if not x.startswith("#")]
        self.assertIn('SUBSYSTEMS=="usb"', rules[0])
        for rule in rules[1:]:
            self.assertIn('ENV{VATAYANA_USB}=="1"', rule)

    @unittest.skipUnless(shutil.which("udevadm"), "no udevadm")
    def test_udev_understands_it(self):
        if subprocess.run(["udevadm", "verify", "--help"], capture_output=True).returncode:
            self.skipTest("udevadm is too old")
        done = subprocess.run(["udevadm", "verify", self.RULES], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class AppStore(unittest.TestCase):
    """The Flatpak store, the Snap store or both. Every program is a stand-in."""
    FLATHUB, SNAP = "store --backends flatpak-backend", "store --backends snap-backend"
    BOTH = "store --backends flatpak-backend,snap-backend"
    ALL = BOTH + ",packagekit-backend"              # with Ubuntu's packages, and so with updates for them
    LIST = " --category All Applications"           # and not Discover's first page, which recommends apps

    def open(self, *args, already=None, answer=0, stays=False, snaps=("firefox_firefox",)):
        """`already`: how the one that's open was started. `answer`: 0 closes it."""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "snaps").mkdir()
            for name in snaps:
                (Path(folder) / f"snaps/{name}.desktop").touch()
            script = (OVERLAY / "usr/libexec/vatayana/app-store").read_text()
            self.assertEqual(script.count("/var/lib/snapd/desktop/applications/"), 1)
            script = script.replace("/var/lib/snapd/desktop/applications/", f"{folder}/snaps/")
            if already is not None:
                (Path(folder) / "open").touch()
            for name, text in (("busctl", f"""case "$*" in
                                    "--user status org.kde.discover") [ -e {folder}/open ] && printf "PID=7\\nComm=plasma-discover\\nCommandLine=plasma-discover {already}\\n" ;;
                                    "--user call org.kde.discover /MainApplication org.qtproject.Qt.QCoreApplication quit") echo closed; {":" if stays else f"rm {folder}/open"} ;;
                                    *) exit 9 ;; esac"""),
                               ("vatayana-app-store", 'echo "first page $*"'), ("plasma-discover", 'echo "store $*"'), ("sleep", ":"),
                               ("kdialog", f"echo asks; exit {answer}")):
                (Path(folder) / name).write_text("#!/bin/sh\n" + text + "\n")
                (Path(folder) / name).chmod(0o755)
            return subprocess.run(["sh", "-c", script, "app-store", *args], capture_output=True, text=True,
                                  env={"PATH": f"{folder}:/usr/bin:/bin", "LANGUAGE": "en"}).stdout.strip()

    def test_each_store(self):
        self.assertEqual(self.open(), "first page")
        for already in (None, "--backends snap-backend", "--backends flatpak-backend"):
            self.assertEqual(self.open("snap", already=already), "first page snap")         # Discover can't list its apps
        for which, opens in (("flathub", self.FLATHUB), ("snap", self.SNAP), ("both", self.BOTH)):
            if which != "snap":
                self.assertEqual(self.open(which), opens + self.LIST)
                self.assertEqual(self.open(which, ""), opens + self.LIST)
            self.assertEqual(self.open(which, "my  words"), opens + " --search my  words")

    def test_the_rest(self):
        self.assertEqual(self.open("app", "org.x.Y"), self.FLATHUB + " --application appstream://org.x.Y")
        # Snap's Firefox came with the system, and would show its updates
        for snaps in ((), ("firefox_firefox",)):
            self.assertEqual(self.open("installed", snaps=snaps), self.FLATHUB + " --mode installed")
        self.assertEqual(self.open("installed", snaps=("firefox_firefox", "krita_krita")), self.BOTH + " --mode installed")
        self.assertEqual(self.open("/a/x.flatpakref"), self.FLATHUB + " /a/x.flatpakref")
        self.assertEqual(self.open("snap://x"), self.SNAP + " snap://x")
        for what in ("/a b/x.deb", "appstream://org.x.Y", "apt://x"):
            self.assertEqual(self.open(what), f"{self.ALL} {what}")
        self.assertEqual(self.open("built-in"), self.ALL + " --mode installed")

    def test_one_is_open_already(self):
        flathub, snap, everything = (x.removeprefix("store ") for x in (self.FLATHUB, self.SNAP, self.ALL))
        self.assertEqual(self.open(already=snap), "first page")
        # What it knows, it shows.
        self.assertEqual(self.open("flathub", already=flathub + " --search z"), "store" + self.LIST)
        self.assertEqual(self.open("snap", "x", already=snap), "store --search x")
        for already in (flathub, everything):
            self.assertEqual(self.open("app", "org.x.Y", already=already), "store --application appstream://org.x.Y")
        self.assertEqual(self.open("snap://x", already=everything), "store snap://x")
        self.assertEqual(self.open("/a b/x.deb", already=everything), "store /a b/x.deb")
        self.assertEqual(self.open("built-in", already=everything), "store --mode installed")
        self.assertEqual(self.open("installed", already=flathub), "store --mode installed")

    def test_switching_asks_first(self):
        """Closing it could stop something it's installing."""
        flathub, snap, everything = (x.removeprefix("store ") for x in (self.FLATHUB, self.SNAP, self.ALL))
        for args, already, opens in ((["snap", "y"], flathub, self.SNAP + " --search y"), (["flathub", "x"], snap, self.FLATHUB + " --search x"),
                                     (["both"], snap, self.BOTH + self.LIST), (["installed"], snap, self.FLATHUB + " --mode installed"),
                                     (["built-in"], flathub, self.ALL + " --mode installed"), (["/a b/x.deb"], flathub, self.ALL + " /a b/x.deb"),
                                     (["app", "org.x.Y"], snap, self.FLATHUB + " --application appstream://org.x.Y"),
                                     # Ubuntu's packages, or started by something else: they'd show their updates
                                     (["snap", "y"], everything, self.SNAP + " --search y"), (["installed"], everything, self.FLATHUB + " --mode installed"),
                                     (["flathub"], "", self.FLATHUB + self.LIST), (["both"], "--mode update", self.BOTH + self.LIST)):
            self.assertEqual(self.open(*args, already=already), f"asks\nclosed\n{opens}")
            for no in (1, 2):
                self.assertEqual(self.open(*args, already=already, answer=no), "asks")
        self.assertEqual(self.open("snap", "y", already=flathub, stays=True), "asks\nclosed")          # it didn't close: leave it


@unittest.skipIf(os.geteuid(), "needs the administrator")
class PinService(unittest.TestCase):
    """The real program, asked by a pretend person through a real socket."""

    def test_is_there_a_pin(self):
        text = (OVERLAY / "usr/libexec/vatayana/pin-service").read_text()
        with tempfile.TemporaryDirectory() as top:
            Path(top, "pins").mkdir(mode=0o700)
            Path(top, "service").write_text(text.replace("/var/lib/vatayana/pins", f"{top}/pins"))
            mine = Path(top, "pins/1")
            name = "daemon"                         # number 1 on every Debian

            def ask(words, who=1):
                """The one who connects is who it's asked by, so that's done as them."""
                os.chmod(top, 0o711)
                with socket.socket(socket.AF_UNIX) as door:
                    place = f"{top}/door{time.monotonic_ns()}"
                    door.bind(place)
                    os.chmod(place, 0o666)
                    door.listen()
                    asker = subprocess.Popen([sys.executable, "-I", "-c", "import socket, sys; s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); "
                                              "s.sendall(sys.argv[2].encode()); print(s.recv(10).decode())", place, words], stdout=subprocess.PIPE, text=True, user=who, group=1, extra_groups=[])
                    line = door.accept()[0]
                    subprocess.run([sys.executable, "-I", Path(top, "service")], stdin=line, timeout=20)
                    line.close()
                    return asker.communicate(timeout=20)[0].strip()
            self.assertEqual(ask(f"{name}\t\n"), "none")
            key = {"salt": "00" * 16, "key": "00" * 64, "wrong": 0, "name": name}
            for change, wanted in (({}, "set"), ({"wrong": 4}, "set"), ({"wrong": 5, "when": time.time()}, "off"), ({"wrong": 5, "when": time.time() - 4000}, "set"),
                                   ({"wrong": 10}, "off"), ({"name": "somebody"}, "none")):
                mine.write_text(json.dumps(key | change))
                before = mine.read_text()
                self.assertEqual(ask(f"{name}\t\n"), wanted, change)
                self.assertEqual(mine.read_text(), before)          # asking isn't a try
            mine.write_text(json.dumps(key))
            self.assertEqual(ask(f"{name}\t\n", who=2), "no")      # nobody hears about someone else
            self.assertEqual(ask("root\t\n"), "no")
            self.assertEqual(ask(f"{name}\t1379\n"), "no")
            self.assertEqual(json.loads(mine.read_text())["wrong"], 1)          # and a try is still one


class OpenPdf(unittest.TestCase):
    """Firefox may only read ordinary files in someone's own folders, so everything else gets there as a copy."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name).resolve()
        self.home = self.top / "home"
        for place in ("home/Documents", "home/.cache/mail", "home/snap/app", "programs", "stick"):
            (self.top / place).mkdir(parents=True)
        for app in ("firefox", "okular"):
            (self.top / "programs" / app).write_text(f'#!/bin/sh\necho "{app} $#"\nprintf %s "$1"\n')
            (self.top / "programs" / app).chmod(0o755)

    def open(self, file):
        script = self.top / "open-pdf"
        script.write_text((OVERLAY / "usr/bin/vatayana-open-pdf").read_text().replace("/snap/bin/", f"{self.top}/programs/"))
        done = subprocess.run(["sh", script, file], capture_output=True, text=True, cwd=self.home,
                              env={"HOME": str(self.home), "PATH": f"{self.top}/programs:/usr/bin:/bin"})
        self.assertEqual(done.stderr, "")
        app, path = done.stdout.split("\n", 1)
        return app, Path(path)

    def test_where_it_opens(self):
        mine = self.home / "Documents/50% #1 -my file.pdf"
        mine.write_text("one")
        self.assertEqual(self.open(mine), ("firefox 1", mine))
        link = self.home / "Documents/link.pdf"
        for place in (self.top / "stick/-a b.pdf", self.home / ".cache/mail/x.pdf", self.home / "snap/app/x.pdf"):
            place.write_text("two")
            link.unlink(missing_ok=True)
            link.symlink_to(place)
            for way in (place, link):
                app, copy = self.open(way)
                self.assertEqual((app, copy.name, copy.read_text()), ("firefox 1", place.name, "two"))
                self.assertTrue(copy.is_relative_to(self.home / "snap/firefox/common"))
                self.assertEqual(copy.parent.stat().st_mode & 0o777, 0o700)

    def test_copies_go_after_a_day(self):
        (self.top / "stick/x.pdf").write_text("x")
        old, new = self.open(self.top / "stick/x.pdf")[1], self.open(self.top / "stick/x.pdf")[1]
        os.utime(old.parent, (1, 1))
        self.open(self.top / "stick/x.pdf")
        self.assertFalse(old.parent.exists())
        self.assertTrue(new.exists())

    def test_without_firefox(self):
        (self.top / "programs/firefox").unlink()
        (self.top / "stick/x.pdf").write_text("x")
        self.assertEqual(self.open(self.top / "stick/x.pdf"), ("okular 1", self.top / "stick/x.pdf"))


class CopyText(unittest.TestCase):
    def test_what_it_says(self):
        """Nothing to read isn't the same as not being able to read."""
        text = (OVERLAY / "usr/bin/vatayana-copy-text").read_text()

        def said(read, codes=(), pressed=""):
            told = []
            with tempfile.TemporaryDirectory() as folder, patch.object(tempfile, "TemporaryDirectory", lambda: contextlib.nullcontext(folder)):
                def run(command, **_more):
                    if command[0] == "spectacle":
                        Path(folder, "shot.png").write_text("x")
                    if command[0] == "notify-send":
                        told.append(command[-1])
                        return subprocess.CompletedProcess(command, 0, pressed if any(x.startswith(f"--action={pressed}=") for x in command) else "", "")
                    if command[0] == "xdg-open":
                        told.append("opens " + command[1])
                    if command[0] == "tesseract" and "--list-langs" not in command:
                        if isinstance(read, OSError):
                            raise read
                        Path(folder, "read.txt").write_text(read[1])
                        return subprocess.CompletedProcess(command, read[0], "", read[2])
                    return subprocess.CompletedProcess(command, 0, "", "")
                qt = {name: MagicMock() for name in ("PyQt6", "PyQt6.QtCore", "PyQt6.QtGui")}
                qt["PyQt6.QtGui"].QImage.return_value.isNull.return_value = False
                shared = types.ModuleType("vatayana_ui")
                shared._ = lambda x: x
                reading = self.reading()
                reading.codes, reading.rules = lambda _picture: list(codes), lambda _picture: ([], [])
                path = list(sys.path)
                with patch.dict(sys.modules, {**qt, "vatayana_ui": shared, "vatayana_reading": reading}), patch.object(subprocess, "run", run), patch.dict(os.environ):
                    exec(compile(text, "vatayana-copy-text", "exec"), {"__name__": "__main__"})
                sys.path[:] = path
            return told[-1]
        self.assertEqual(said((0, "hello\n", "")), "Copied: hello")
        self.assertEqual(said((0, " \n", "Estimating resolution as 300\n")), "No text was found there.")
        self.assertIn("went wrong: Could not initialize tesseract.", said((1, "", "Error opening data file\nCould not initialize tesseract.\n")))
        self.assertIn("went wrong: tesseract: -9", said((-9, "", "")))
        self.assertIn("No such file", said(FileNotFoundError(2, "No such file or directory")))
        # A code comes before letters. Only a website can be opened, and only by a press of the button.
        self.assertEqual(said((0, "scan me", ""), ["https://example.org/a?b=1"]), "Copied: https://example.org/a?b=1")
        self.assertEqual(said((0, "", ""), ["https://example.org/a?b=1"], "open"), "opens https://example.org/a?b=1")
        for other in ("file:///etc/passwd", "WIFI:T:WPA;S:x;P:y;;", "javascript:alert(1)"):
            self.assertEqual(said((0, "", ""), [other], "open"), "Copied: " + other)

    @staticmethod
    def reading():
        module = types.ModuleType("vatayana_reading")
        exec(compile((OVERLAY / "usr/share/vatayana/vatayana_reading.py").read_text(), "vatayana_reading", "exec"), module.__dict__)
        return module

    def test_text_in_other_shapes(self):
        it = self.reading()
        self.assertEqual(it.joined("The vil-\nlage by the\nsea.\n\nAnother\npart. 1990-\n1995"), "The village by the sea.\n\nAnother part. 1990- 1995")
        self.assertEqual(it.joined("按名称\n搜索"), "按名称搜索")
        self.assertEqual(it.tidy("选择 一 个 版本 in Word 里 看"), "选择一个版本 in Word 里看")
        self.assertEqual(it.links("See https://a.org/x_(1). Or (http://b.org), not ftp://c or file:///d"), ["https://a.org/x_(1", "http://b.org"])
        self.assertEqual(it.as_table([["a<b", "1"]]), "<table><tr><td>a&lt;b</td><td>1</td></tr></table>")
        self.assertEqual(it.as_lines([["a\tb", ""], ["", "c"]]), "a b\t\n\tc")

        def lines(*rows, high=30):
            """Each word is (from the left, word), each letter 20 wide."""
            return it.words_of("level\tpage_num\n" + "\n".join(f"5\t1\t1\t1\t{y}\t{n}\t{x}\t{y * 60}\t{20 * len(word)}\t{high}\t90\t{word}" for y, row in enumerate(rows) for n, (x, word) in enumerate(row)))
        table = lines([(0, "Name"), (300, "Mark")], [(0, "New"), (80, "Delhi"), (300, "1")], [(0, "Rome"), (300, "2"), (360, "|")])
        self.assertEqual(it.cells(table, it.gaps(table)), [["Name", "Mark"], ["New Delhi", "1"], ["Rome", "2"]])
        self.assertEqual(it.gaps(lines([(0, "one"), (75, "two")], [(0, "ein"), (75, "zwei")])), [])             # just a space
        self.assertEqual(it.gaps(lines([(0, "one")], [(300, "two")], [(0, "three")])), [])                      # never side by side
        self.assertEqual(it.gaps([]), [])
        titled = lines([(0, "Marks"), (120, "of"), (180, "this"), (280, "year")], [(0, "Name"), (300, "Mark")], [(0, "Wellington"), (300, "1")], [(0, "Rome"), (300, "2")])
        self.assertEqual(it.cells(titled, it.gaps(titled)), [["Marks of this year", ""], ["Name", "Mark"], ["Wellington", "1"], ["Rome", "2"]])
        code = lines([(0, "def"), (80, "double(x):")], [(80, "return"), (220, "2"), (260, "*"), (300, "x")], [(0, "print(double(4))")])
        self.assertEqual(it.spaced(code), "def double(x):\n    return 2 * x\nprint(double(4))")
        self.assertEqual(it.boxed(lines([(0, "a"), (300, "b")]), [200], []), [])                                # the edge of a list

    @unittest.skipUnless(shutil.which("tesseract") and importlib.util.find_spec("PyQt6") and importlib.util.find_spec("PIL"), "needs tesseract, PyQt6 and PIL")
    def test_real_pictures(self):
        """The whole app reads what's drawn here. Only the pointer, the clipboard and the message are pretended."""
        from PIL import Image, ImageDraw, ImageFont

        def letters(size, name="Inter"):
            return ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True).stdout, size)
        rows = [["Country", "Capital", "People"], ["France", "Paris", "68 million"], ["New Zealand", "Wellington", "5 million"], ["Chile", "Santiago", "19 million"]]
        with tempfile.TemporaryDirectory() as top:
            for name, does in (("spectacle", f'for f; do :; done; cp {top}/in.png "$f"'), ("wl-copy", f"cat > {top}/copied"), ("notify-send", ":")):
                Path(top, name).write_text(f"#!/bin/sh\n{does}\n")
                Path(top, name).chmod(0o755)

            def read(picture):
                picture.save(top + "/in.png")
                done = subprocess.run([sys.executable, OVERLAY / "usr/bin/vatayana-copy-text"], capture_output=True, text=True,
                                      env={**os.environ, "PATH": f"{top}:{os.environ['PATH']}", "LANG": "en_US.UTF-8", "PYTHONPATH": str(OVERLAY / "usr/share/vatayana")})
                self.assertEqual(done.stderr, "")
                return Path(top, "copied").read_text()

            def table(ink, paper, drawn):
                picture = Image.new("RGB", (400, 120), paper)
                pen = ImageDraw.Draw(picture)
                for y, row in enumerate(rows):
                    for x, cell in zip((8, 150, 280), row):
                        pen.text((x, 8 + y * 27), cell, font=letters(14), fill=ink)
                for at in range(5) if drawn else ():
                    pen.line((0, 3 + at * 27, 399, 3 + at * 27), fill="#888")
                    pen.line(((0, 142, 272, 399, 399)[at], 3, (0, 142, 272, 399, 399)[at], 111), fill="#888")
                return picture
            wanted = "\n".join("\t".join(row) for row in rows)
            for look in (("#111", "white", False), ("#eee", "#202020", False), ("#111", "white", True), ("#eee", "#202020", True)):
                self.assertEqual(read(table(*look)), wanted, look)
            picture = Image.new("RGB", (640, 190), "white")
            pen = ImageDraw.Draw(picture)
            left = ["The people of the village met every", "evening under the old tree and spoke", "about the harvest and the weather.", "Nobody wrote anything down."]
            right = ["Many years later a traveller asked", "about the tree. It had been cut for a", "new road, but the stories were still", "told in every house of the village."]
            pen.text((12, 8), "The tree of the village and its many stories told", font=letters(20), fill="black")
            for x, those in ((12, left), (335, right)):
                for y, line in enumerate(those):
                    pen.text((x, 50 + y * 24), line, font=letters(14), fill="black")
            self.assertEqual(read(picture).split("\n\n"), ["The tree of the village and its many stories told", "\n".join(left), "\n".join(right)])
            code = "for name in names:\n    if name:\n        print(name)\n\nfinish(names)"
            picture = Image.new("RGB", (300, 130), "#202020")
            for y, line in enumerate(code.split("\n")):
                ImageDraw.Draw(picture).text((10, 8 + y * 22), line, font=letters(15, "monospace"), fill="#eee")
            self.assertEqual(read(picture), code)


if __name__ == "__main__":
    unittest.main()
