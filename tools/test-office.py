"""Run with python3 tools/test-office.py. What may the Windows that runs Office see? Every other program is a stand-in."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "overlay/usr/bin/vatayana-office"
STANDINS = {
    "kdialog": 'echo "$@" > "$HOME/said"',
    "vatayana-local-office": 'echo "$0" > "$HOME/set-up"',
    "xdg-user-dir": 'case $1 in DOCUMENTS) echo "$HOME/Dokumente" ;; DOWNLOAD) echo "$HOME/Downloads" ;; *) echo "$HOME" ;; esac',
}


class OfficeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve() / "home"
        for folder in ("Dokumente/a b", "Downloads", "OneDrive", ".ssh", "Projects", ".config/winapps", "bin",
                       ".local/share/vatayana-local-office/winapps/bin"):
            (self.home / folder).mkdir(parents=True)
        (self.home / ".config/winapps/vatayana-ready").touch()
        self.conf = self.home / ".config/winapps/winapps.conf"
        self.conf.write_text('REMOVABLE_MEDIA="${office_usb:-nothing}"\nRDP_FLAGS="/sound $office_folders"\n')
        self.owner = self.home / "owner"
        self.owner.write_text(f"{os.getuid()}\n")
        for name, text in STANDINS.items():
            self.program(self.home / "bin" / name, text)
        self.program(self.home / ".local/share/vatayana-local-office/winapps/bin/winapps",
                     '. "$HOME/.config/winapps/winapps.conf"; printf "%s\\n" "$RDP_FLAGS" "$REMOVABLE_MEDIA" "$@"')

        self.runs(True)
        self.program(self.home / "bin/pkexec", 'echo "$@" >> "$HOME/asked"; exit "$(cat "$HOME/password" 2>/dev/null || echo 0)"')

    def runs(self, yes):
        """Does the box with Windows run? Docker answers at its port then."""
        self.program(self.home / "bin/nc", f'[ "$*" = "-z -w 2 127.0.0.1 3389" ] || exit 9; exit {0 if yes else 1}')

    def asked(self):
        file = self.home / "asked"
        said = file.read_text().splitlines() if file.exists() else []
        file.unlink(missing_ok=True)
        return [line.removeprefix("/usr/libexec/vatayana/office-box ") for line in said]

    def program(self, path, text):
        path.write_text("#!/bin/sh\n" + text + "\n")
        path.chmod(0o755)

    def open(self, *file):
        result = subprocess.run(["sh", SCRIPT, "word", *file], capture_output=True, text=True,
                                env={"HOME": str(self.home), "PATH": f"{self.home}/bin:{os.environ['PATH']}", "LANGUAGE": "en",
                                     "VATAYANA_OFFICE_OWNER": str(self.owner)})
        return result.returncode, result.stdout.splitlines(), result.stderr

    def test_only_some_folders(self):
        code, (flags, usb, app), problems = self.open()
        self.assertEqual((code, problems), (0, ""))
        # The desktop is switched off here, so it's the home folder itself: that must not be shared.
        self.assertEqual(flags.split(), ["/sound", f"/drive:docs,{self.home}/Dokumente", f"/drive:loads,{self.home}/Downloads",
                                         f"/drive:cloud,{self.home}/OneDrive"])
        self.assertEqual((usb, app), ("nothing", "word-o365"))

    def test_names_for_windows(self):
        for file, name in ((self.home / "Dokumente/a b/x, 1.docx", r"\\tsclient\docs\a b\x, 1.docx"),
                           (self.home / "OneDrive/über.docx", r"\\tsclient\cloud\über.docx")):
            file.touch()
            self.assertEqual(self.open(file)[1][-1], name)

    def test_other_places(self):
        (self.home / "Downloads/link.docx").symlink_to(self.home / ".ssh/key")
        for file in (".ssh/key", "Projects/x.docx", "Dokumente/../x.docx", "Downloads/link.docx"):
            (self.home / "said").unlink(missing_ok=True)
            code, out, _problems = self.open(self.home / file)
            self.assertEqual((code, out), (1, []), file)
            self.assertIn("Copy this one there first", (self.home / "said").read_text())

    def test_strange_or_hidden_folders(self):
        """WinApps splits its settings at spaces, so a folder's name could turn into an option. A link stands in for it."""
        link = self.home / ".local/share/vatayana-local-office/folders/docs"
        for folder in ("Doku /drive:all,", "a*", "a,b", "[x]", "My Documents", ".hidden", ".hid den"):
            target = self.home / folder
            target.mkdir(parents=True)
            (target / "x y.docx").touch()
            (self.home / "Dokumente").rename(self.home / "old")
            (self.home / "Dokumente").symlink_to(target)
            code, said, _problems = self.open(self.home / "Dokumente/x y.docx")
            if folder.startswith("."):
                self.assertEqual((code, said), (1, []), folder)
                self.assertNotIn("docs", self.open()[1][0], folder)
            else:
                self.assertEqual(said[0].split(), ["/sound", f"/drive:docs,{link}", f"/drive:loads,{self.home}/Downloads",
                                                   f"/drive:cloud,{self.home}/OneDrive"], folder)
                self.assertEqual((link.resolve(), said[-1]), (target, r"\\tsclient\docs\x y.docx"))
            (self.home / "Dokumente").unlink()
            (self.home / "old").rename(self.home / "Dokumente")

    def test_another_program(self):
        """One that was chosen in vatayana-local-office. It sees the same folders as Office."""
        def ask(*what):
            result = subprocess.run(["sh", SCRIPT, "program", *what], capture_output=True, text=True,
                                    env={"HOME": str(self.home), "PATH": f"{self.home}/bin:{os.environ['PATH']}", "LANGUAGE": "en",
                                         "VATAYANA_OFFICE_OWNER": str(self.owner)})
            return result.returncode, result.stdout.splitlines()
        (self.home / "Dokumente/x.spv").touch()
        self.assertEqual(ask("0123456789ab")[1][2:], ["vatayana-0123456789ab"])
        self.assertEqual(ask("0123456789ab", str(self.home / "Dokumente/x.spv"))[1][2:], ["vatayana-0123456789ab", r"\\tsclient\docs\x.spv"])
        self.assertIn(f"/drive:docs,{self.home}/Dokumente", ask("0123456789ab")[1][0])
        for wrong in ((), ("",), ("../x",), ("word-o365",), ("a b",)):
            self.assertEqual(ask(*wrong), (2, []), wrong)
        (self.home / ".config/winapps/vatayana-ready").unlink()
        self.assertEqual(ask("0123456789ab"), (0, []))
        self.assertTrue((self.home / "set-up").exists())

    def test_not_theirs(self):
        """Set up before office-box existed, or by someone else: the window that explains it opens instead."""
        for owner in ("", f"{os.getuid() + 1}\n"):
            (self.home / "set-up").unlink(missing_ok=True)
            self.owner.write_text(owner)
            self.assertEqual(self.open(), (0, [], ""))
            self.assertTrue((self.home / "set-up").exists())

    def test_what_winapps_gets_instead_of_docker(self):
        """Only what the WinApps we install asks for, word for word, and only about our own box."""
        docker = SCRIPT.parents[1] / "libexec/vatayana/winapps/docker"
        file = f"{self.home}/.config/winapps/compose.yaml"

        def ask(*words):
            # In a shell of its own, as WinApps is one: that's what gets stopped.
            result = subprocess.run(["bash", "-c", 'sh "$@"; went=$?; echo "WinApps goes on"; exit $went', "bash", docker, *words], capture_output=True,
                                    text=True, env={"HOME": str(self.home), "PATH": f"{self.home}/bin:{os.environ['PATH']}", "LANGUAGE": "en"})
            return result.returncode, result.stdout.splitlines(), self.asked()
        on = "WinApps goes on"
        for words, asked in ((["start"], ["start"]), (["unpause"], ["start"]), (["up", "-d"], ["start"]), (["down"], [])):
            self.assertEqual(ask("compose", "--file", file, *words), (0, [on], asked))
        for runs, state in ((True, "running"), (False, "exited")):          # without a password
            self.runs(runs)
            self.assertEqual(ask("inspect", "--format={{.State.Status}}", "WinApps"), (0, [state, on], []))
        for went, told in ((126, False), (1, True)):                        # no password typed, or it didn't work
            (self.home / "password").write_text(str(went))
            (self.home / "said").unlink(missing_ok=True)
            self.assertEqual(ask("compose", "--file", file, "start"), (-15, [], ["start"]))
            self.assertEqual((self.home / "said").exists(), told)
        for words in (["compose", "--file", file, "pause"], ["run", "-v", "/:/host", "alpine"], ["inspect", "--format={{.State.Status}}", "other"], ["compose", "--file", file, "exec", "x"], []):
            self.assertEqual(ask(*words), (2, [on], []))

    def test_windows_stays_awake(self):
        """An older set-up let it rest. It's woken up once, and doesn't rest again."""
        self.conf.write_text(self.conf.read_text() + 'AUTOPAUSE="on"\nAUTOPAUSE_TIME="300"\n')
        (self.home / "password").write_text("126")
        self.assertEqual(self.open()[:2], (1, []))                          # no password typed: the same the next time
        self.assertIn('AUTOPAUSE="on"', self.conf.read_text())
        (self.home / "password").write_text("0")
        self.asked()
        self.assertEqual(self.open()[0], 0)
        self.assertEqual(self.asked(), ["start"])
        self.assertIn('\nAUTOPAUSE="off"\nAUTOPAUSE_TIME="300"\n', self.conf.read_text())
        self.assertEqual(self.open()[0], 0)
        self.assertEqual(self.asked(), [])
        self.conf.write_text(self.conf.read_text().replace('AUTOPAUSE="off"', 'AUTOPAUSE="on"'))
        self.runs(False)                                                    # WinApps starts it itself
        self.assertEqual(self.open()[0], 0)
        self.assertEqual(self.asked(), [])
        self.assertIn('AUTOPAUSE="off"', self.conf.read_text())

    @unittest.skipUnless(os.access("/media", os.W_OK), "needs to write in /media")
    def test_usb_drive(self):
        with tempfile.TemporaryDirectory(dir="/media") as person:
            stick = Path(person, "MY STICK")
            (stick / "in").mkdir(parents=True)
            _code, (flags, usb, _app, file), _problems = self.open(stick / "in/x.docx")
            self.assertEqual((usb, file), (str(stick), r"\\tsclient\media\in\x.docx"))
            self.assertNotIn("/media", flags)

    # What WinApps does with a file's name, word for word. sed takes the drive's name for a part of its commands.
    SED = """. "$HOME/.config/winapps/winapps.conf"
FILE_PATH=$(echo "$2" | sed \\
                -e 's|^'"${HOME}"'|\\\\\\\\tsclient\\\\home|' \\
                -e 's|^'"${REMOVABLE_MEDIA}"'|\\\\\\\\tsclient\\\\media|' \\
                -e 's|/|\\\\|g')
printf "%s\\n" "$REMOVABLE_MEDIA" "$FILE_PATH"
"""

    @unittest.skipUnless(os.access("/media", os.W_OK), "needs to write in /media")
    def test_a_usb_drive_whose_name_is_a_command(self):
        winapps = self.home / ".local/share/vatayana-local-office/winapps/bin/winapps"
        self.program(winapps, self.SED)
        winapps.write_text(winapps.read_text().replace("#!/bin/sh", "#!/bin/bash"))
        link = self.home / ".local/share/vatayana-local-office/folders/usb"
        with tempfile.TemporaryDirectory(dir="/media") as person:
            for name in ("x|x|;1e cd; touch it-ran #", "a[b", "Müller", "a\\"):
                stick = Path(person, name)
                stick.mkdir()
                (stick / "x.docx").touch()
                code, said, problems = self.open(stick / "x.docx")
                self.assertFalse((self.home / "it-ran").exists(), "the drive's name was run as a command")
                self.assertEqual((code, said, problems), (0, [str(link), r"\\tsclient\media\x.docx"], ""))
                self.assertTrue(Path(link, "x.docx").samefile(stick / "x.docx"))

    def test_a_name_that_adds_options(self):
        """Word would take what comes after a quote for something it's told to do. Windows has no names with one."""
        file = self.home / 'Downloads/a" -lx.wll ".docx'
        file.touch()
        self.assertEqual(self.open(file)[1][-1], r"\\tsclient\loads\a_ -lx.wll _.docx")

    def test_older_setup(self):
        self.conf.write_text('REMOVABLE_MEDIA="/media"\nRDP_SCALE="100"\nRDP_FLAGS="/cert:tofu /sound +home-drive"\n')
        self.assertIn("/drive:docs", self.open()[1][0])
        self.assertEqual(self.conf.read_text(), 'REMOVABLE_MEDIA="${office_usb:-$HOME/.local/share/vatayana-local-office/shared}"\n'
                         'RDP_SCALE="100"\nRDP_FLAGS="/cert:tofu /sound $office_folders"\n')


class InTheStartMenu(unittest.TestCase):
    """office-apps: Word and the others only show for someone who wants them."""
    APPS = ("word", "excel", "powerpoint", "outlook", "onedrive", "teams")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.own, self.everyone, self.system = (Path(temp.name) / name for name in ("data/applications", "local", "usr"))
        self.system.mkdir()
        for app in self.APPS:
            (self.system / f"vatayana-{app}.desktop").write_text(f"[Desktop Entry]\nName={app}\nExec=vatayana-office {app}\n")
        self.env = {"HOME": temp.name, "XDG_DATA_HOME": f"{temp.name}/data", "VATAYANA_LOCAL_APPS": str(self.everyone),
                    "VATAYANA_APPS": str(self.system), "PATH": "/usr/bin:/bin"}

    def office(self, *change, code=0):
        result = subprocess.run(["sh", SCRIPT.parents[1] / "libexec/vatayana/office-apps", *change], capture_output=True, text=True, env=self.env)
        self.assertEqual((result.returncode, bool(result.stderr)), (code, code != 0), result.stderr)
        return result.stdout.strip()

    def seen(self):
        """What KDE would show: the first file with that name counts. One that says Hidden doesn't count, so there mustn't be any."""
        found = []
        for app in self.APPS:
            file = next((folder / f"vatayana-{app}.desktop" for folder in (self.own, self.everyone)
                         if (folder / f"vatayana-{app}.desktop").exists()), None)
            text = file.read_text() if file else ""
            self.assertNotIn("\nHidden", text)
            if file and "\nNoDisplay=true\n" not in text:
                self.assertIn(f"Exec=vatayana-office {app}", text)
                found.append(app)
        return found

    def test_without_the_tick(self):
        self.office("ticked")
        self.assertEqual((self.office(), self.seen()), ("on", list(self.APPS)))        # as it was until now, also after an update
        person, self.env = self.env, {name: value for name, value in self.env.items() if name not in ("HOME", "XDG_DATA_HOME")}
        self.office("not-ticked")               # the installer has no home folder
        self.env = person
        self.assertEqual((self.office(), self.seen()), ("off", []))
        self.assertFalse(self.own.exists())

    def test_with_the_tick(self):
        self.office("ticked")                   # so it is on the disc
        self.office("not-ticked")               # the installer always does this first
        self.assertEqual(list(self.everyone.iterdir()), [])
        (self.everyone / "vatayana-word.desktop").write_text("[Desktop Entry]\nName=Mine\nExec=vatayana-office word\n")
        self.office("ticked")
        self.assertEqual((self.office(), self.seen()), ("on", list(self.APPS)))
        self.assertEqual([file.name for file in self.everyone.iterdir() if not file.is_symlink()], ["vatayana-word.desktop"])
        self.assertFalse(any(file.readlink().is_absolute() for file in self.everyone.iterdir() if file.is_symlink()))
        self.assertFalse(self.own.exists())

    def test_changing_ones_mind(self):
        for ticked in (True, False):
            self.office("ticked" if ticked else "not-ticked")
            for change, shown in (("on", list(self.APPS)), ("on", list(self.APPS)), ("off", []), ("off", []), ("on", list(self.APPS))):
                self.office(change)
                self.assertEqual((self.office(), self.seen()), (change, shown))
        # An update brings new files, and they show.
        (self.system / "vatayana-word.desktop").write_text("[Desktop Entry]\nName=New\nExec=vatayana-office word\n")
        self.assertIn("Name=New", (self.own / "vatayana-word.desktop").read_text())

    def test_what_someone_changed_stays(self):
        self.own.mkdir(parents=True)
        file, text = self.own / "vatayana-word.desktop", "[Desktop Entry]\nName=My Word\nExec=vatayana-office word %f\n[Desktop Action x]\nName=x\n"
        file.write_text(text)
        self.office("not-ticked")
        self.assertEqual((self.office(), self.seen()), ("on", ["word"]))               # Office on this computer has been set up
        self.office("off")
        self.assertEqual((self.office(), self.seen()), ("off", []))
        self.office("on")
        self.assertEqual((file.read_text(), self.seen()), (text, list(self.APPS)))
        self.office("ticked")
        self.office("off")
        self.assertEqual((self.office(), self.seen()), ("off", []))
        self.office("on")
        self.assertEqual((file.read_text(), self.seen()), (text, list(self.APPS)))

    def test_nothing_else_is_understood(self):
        self.office("maybe", code=2)
        self.assertFalse(self.own.exists() or self.everyone.exists())


if __name__ == "__main__":
    unittest.main()
