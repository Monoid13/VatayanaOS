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
        """WinApps splits its settings at spaces, so a folder's name could turn into an option."""
        for folder in ("Doku /drive:all,", "a*", "a,b", ".hidden"):
            target = self.home / folder
            target.mkdir(parents=True)
            (self.home / "Dokumente").rename(self.home / "old")
            (self.home / "Dokumente").symlink_to(target)
            self.assertNotIn("docs", self.open()[1][0], folder)
            (self.home / "Dokumente").unlink()
            (self.home / "old").rename(self.home / "Dokumente")

    def test_not_theirs(self):
        """Set up before office-box existed, or by someone else: the window that explains it opens instead."""
        for owner in ("", f"{os.getuid() + 1}\n"):
            (self.home / "set-up").unlink(missing_ok=True)
            self.owner.write_text(owner)
            self.assertEqual(self.open(), (0, [], ""))
            self.assertTrue((self.home / "set-up").exists())

    def test_what_winapps_gets_instead_of_docker(self):
        """Only what the WinApps we install asks for, word for word, and only about our own box."""
        self.program(self.home / "bin/pkexec", '[ "$1" = /usr/libexec/vatayana/office-box ] && echo "$2" >> "$HOME/asked"; echo running; echo done')
        docker = SCRIPT.parents[1] / "libexec/vatayana/winapps/docker"
        file = f"{self.home}/.config/winapps/compose.yaml"

        def ask(*words):
            (self.home / "asked").unlink(missing_ok=True)
            result = subprocess.run(["sh", docker, *words], capture_output=True, text=True,
                                    env={"HOME": str(self.home), "PATH": f"{self.home}/bin:{os.environ['PATH']}"})
            asked = self.home / "asked"
            return result.returncode, asked.read_text().split() if asked.exists() else []
        for words, asked in ((["start"], ["start"]), (["unpause"], ["start"]), (["up", "-d"], ["start"]), (["pause"], ["pause"]), (["down"], [])):
            self.assertEqual(ask("compose", "--file", file, *words), (0, asked))
        self.assertEqual(ask("inspect", "--format={{.State.Status}}", "WinApps"), (0, ["status"]))
        for words in (["run", "-v", "/:/host", "alpine"], ["inspect", "--format={{.State.Status}}", "other"], ["compose", "--file", file, "exec", "x"], []):
            self.assertEqual(ask(*words), (2, []))

    @unittest.skipUnless(os.access("/media", os.W_OK), "needs to write in /media")
    def test_usb_drive(self):
        with tempfile.TemporaryDirectory(dir="/media") as person:
            stick = Path(person, "MY STICK")
            (stick / "in").mkdir(parents=True)
            _code, (flags, usb, _app, file), _problems = self.open(stick / "in/x.docx")
            self.assertEqual((usb, file), (str(stick), r"\\tsclient\media\in\x.docx"))
            self.assertNotIn("/media", flags)

    def test_older_setup(self):
        self.conf.write_text('REMOVABLE_MEDIA="/media"\nRDP_SCALE="100"\nRDP_FLAGS="/cert:tofu /sound +home-drive"\n')
        self.assertIn("/drive:docs", self.open()[1][0])
        self.assertEqual(self.conf.read_text(), 'REMOVABLE_MEDIA="${office_usb:-$HOME/.local/share/vatayana-local-office/shared}"\n'
                         'RDP_SCALE="100"\nRDP_FLAGS="/cert:tofu /sound $office_folders"\n')


if __name__ == "__main__":
    unittest.main()
