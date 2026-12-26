#!/usr/bin/python3
"""Backups with the real Kup, bup and rsync, onto a pretend drive. Only in a disposable system: it makes a person.

The disk service is a stand-in, so drives can be "plugged in" and pulled out. If this system may mount, the drive is a
real NTFS or exFAT image; otherwise it's a folder, and the tests of a full and a pulled out drive are left out.
"""
import contextlib
import importlib.machinery
import json
import os
import pwd
import random
import shutil
import signal
import subprocess
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TOP = Path("/tmp/vatayana-backup-test")
NAME, HOME = "backuptester", Path("/home/backuptester")
MEDIA = Path("/media") / NAME

SERVICE = '''
import json, os, subprocess, sys
import dbus, dbus.service, dbus.mainloop.glib
from gi.repository import GLib
dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
U = "org.freedesktop.UDisks2"
P = "org.freedesktop.DBus.Properties"
bus = dbus.SystemBus()
def path(text): return dbus.Array(text.encode() + b"\\\\0", signature="y")
class Thing(dbus.service.Object):
    def __init__(self, where, kinds):
        self.where, self.kinds = where, kinds
        super().__init__(bus, where)
    @dbus.service.method(P, in_signature="s", out_signature="a{sv}")
    def GetAll(self, kind): return self.kinds.get(kind, {})
    @dbus.service.method(P, in_signature="ss", out_signature="v")
    def Get(self, kind, key): return self.kinds[kind][key]
    @dbus.service.signal(P, signature="sa{sv}as")
    def PropertiesChanged(self, kind, new, old): pass
    @dbus.service.method(U + ".Filesystem", in_signature="a{sv}", out_signature="s")
    def Mount(self, options):
        now = self.kinds[U + ".Filesystem"]["MountPoints"]
        if now: raise dbus.DBusException("already", name=U + ".Error.AlreadyMounted")
        done = subprocess.run([sys.argv[1], "mount", self.where.rsplit("/", 1)[1]], capture_output=True, text=True)
        if done.returncode: raise dbus.DBusException(done.stderr, name=U + ".Error.Failed")
        self.set([done.stdout.strip()])
        return done.stdout.strip()
    def set(self, places):
        value = dbus.Array([path(p) for p in places], signature="ay")
        self.kinds[U + ".Filesystem"]["MountPoints"] = value
        self.PropertiesChanged(U + ".Filesystem", {"MountPoints": value}, [])
things = {}
class Top(dbus.service.Object):
    @dbus.service.method("org.freedesktop.DBus.ObjectManager", out_signature="a{oa{sa{sv}}}")
    def GetManagedObjects(self): return {dbus.ObjectPath(k): v.kinds for k, v in things.items()}
    @dbus.service.signal("org.freedesktop.DBus.ObjectManager", signature="oa{sa{sv}}")
    def InterfacesAdded(self, where, kinds): pass
    @dbus.service.signal("org.freedesktop.DBus.ObjectManager", signature="oas")
    def InterfacesRemoved(self, where, kinds): pass
    @dbus.service.method("test.Test", in_signature="s")
    def Plug(self, text):
        d = json.loads(text)
        drive, block = f"/org/freedesktop/UDisks2/drives/{d['name']}", f"/org/freedesktop/UDisks2/block_devices/{d['name']}"
        made = {drive: {U + ".Drive": {"ConnectionBus": d.get("bus", "usb"), "Vendor": "Test", "Model": "Disk", "Media": d.get("media", ""),
                    "MediaCompatibility": dbus.Array([], signature="s"), "Optical": False, "Removable": True, "MediaRemovable": False,
                    "Size": dbus.UInt64(d["size"]), "ConnectionBus": d.get("bus", "usb")}},
                block: {U + ".Block": {"Device": path("/dev/" + d["name"]), "PreferredDevice": path("/dev/" + d["name"]),
                    "Drive": dbus.ObjectPath(drive), "CryptoBackingDevice": dbus.ObjectPath("/"), "IdUsage": "filesystem", "IdType": d.get("type", "ntfs"),
                    "IdUUID": d["name"].upper(), "IdLabel": d.get("label", ""), "Size": dbus.UInt64(d["size"]), "ReadOnly": d.get("readonly", False),
                    "HintIgnore": False, "HintSystem": d.get("system", False), "HintName": "", "HintAuto": True},
                    U + ".Filesystem": {"MountPoints": dbus.Array([path(p) for p in d.get("places", [])], signature="ay")}}}
        for where, kinds in made.items():
            things[where] = Thing(where, kinds)
            self.InterfacesAdded(where, kinds)
    @dbus.service.method("test.Test", in_signature="s")
    def Pull(self, name):
        for folder in ("block_devices", "drives"):
            where = f"/org/freedesktop/UDisks2/{folder}/{name}"
            if where in things:
                thing = things.pop(where)
                self.InterfacesRemoved(where, list(thing.kinds))
                thing.remove_from_connection()
name = dbus.service.BusName(U, bus)
top = Top(bus, "/org/freedesktop/UDisks2")
GLib.MainLoop().run()
'''

# Writes down every message, and answers what the file "answer" says.
NOTES = '''
import json, os, sys
import dbus, dbus.service, dbus.mainloop.glib
from gi.repository import GLib
dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
N = "org.freedesktop.Notifications"
class Notes(dbus.service.Object):
    count = 0
    @dbus.service.method(N, in_signature="susssasa{sv}i", out_signature="u")
    def Notify(self, app, old, icon, title, body, actions, hints, timeout):
        self.count += 1
        with open(sys.argv[1], "a") as out: out.write(json.dumps([str(app), str(title), str(body), [str(a) for a in actions]]) + "\\n")
        answer = open(sys.argv[2]).read().strip()
        def reply(number=self.count):
            if answer in actions: self.ActionInvoked(number, answer)
            self.NotificationClosed(number, 2)
        GLib.timeout_add(300, reply)
        return self.count
    @dbus.service.method(N, out_signature="as")
    def GetCapabilities(self): return ["actions", "body", "persistence", "body-markup"]
    @dbus.service.method(N, out_signature="ssss")
    def GetServerInformation(self): return ("test", "test", "1", "1.2")
    @dbus.service.method(N, in_signature="u")
    def CloseNotification(self, number): pass
    @dbus.service.signal(N, signature="us")
    def ActionInvoked(self, number, key): pass
    @dbus.service.signal(N, signature="uu")
    def NotificationClosed(self, number, why): pass
name = dbus.service.BusName(N, bus)
Notes(bus, "/org/freedesktop/Notifications")
GLib.MainLoop().run()
'''


def run(*command, **more):
    return subprocess.run([str(part) for part in command], capture_output=True, text=True, **more)


# Opens the real window, presses its buttons, and prints what stands in it each time.
WINDOW = '''
import importlib.machinery, importlib.util, sys, time
from PyQt6.QtWidgets import QApplication, QLabel, QMessageBox, QPushButton
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("backup", sys.argv[1])
it = importlib.util.module_from_spec(importlib.util.spec_from_loader("backup", loader))
loader.exec_module(it)
app = QApplication([])
QMessageBox.warning = lambda *said, **more: print("warning:", said[2])
window = it.Backup()
def says(): return " ".join(label.text() for label in window.shown.findChildren(QLabel)).replace("\\n", " ")
def wait(ready):
    until = time.time() + 90
    while time.time() < until and not ready():
        app.processEvents()
        time.sleep(.02)
    print(says(), flush=True)
def press(name): next(b for b in window.shown.findChildren(QPushButton) if b.accessibleName().startswith(name)).click()
wait(lambda: "All copies" in says())
if sys.argv[2:] != ["check"]:
    press("Back up now:")
    wait(lambda: "being copied" in says())
    wait(lambda: "being copied" not in says())
press("Check:")
print("Stop:" in " ".join(b.accessibleName() for b in window.shown.findChildren(QPushButton)))
wait(lambda: window.news)
'''


# Goes through the page with the older versions as a person would.
LOOKING = '''
import importlib.machinery, importlib.util, json, sys, time
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1] + "/usr/share/vatayana")
loader = importlib.machinery.SourceFileLoader("backup", sys.argv[1] + "/usr/bin/vatayana-backup")
it = importlib.util.module_from_spec(importlib.util.spec_from_loader("backup", loader))
loader.exec_module(it)
import vatayana_versions
vatayana_versions.LOOK = sys.argv[1] + "/usr/libexec/vatayana/look-in-backup"
app, said = QApplication([]), {}
QMessageBox.warning = lambda *text, **more: print("warning:", text[2])
window = it.Backup()
window.show()
def wait(ready=lambda: False, most=20):
    until = time.time() + most
    while time.time() < until and not ready():
        app.processEvents()
        time.sleep(.01)
def names(): return [line[0] for line in c.model.lines]
def pick(name):
    c.tree.setCurrentIndex(c.model.index(names().index(name), 0))
    wait(lambda: c.see.isEnabled())
def answer(word):
    """What someone presses when the file is still there."""
    QMessageBox.exec = lambda box: next(b for b in box.buttons() if b.text() == word).click()
def bring(button):
    button.click()
    wait(lambda: c.job is None)
window.get_back()
c = window.copies
wait(lambda: c.model.lines)
said["days"], said["first"] = c.days.count(), names()
pick("Documents")
c.look_at()
wait(lambda: "letter.txt" in names())
said["documents"] = names()
pick("letter.txt")
sizes = []
for width, height in ((760, 600), (640, 420)):          # the room goes to the list, not between the lines above it
    window.resize(width, height)
    wait(lambda: window.height() == height, 2)
    wait(most=.3)
    sizes.append([c.versions.height(), c.facts.y() - c.about.geometry().bottom()])
said["sizes"] = sizes
said["versions"] = [int(c.versions.item(i).text().split("\\n")[1].split()[0]) for i in range(c.versions.count())]
c.versions.setCurrentRow(1)
bring(c.see)
answer("Keep both")
bring(c.back)
c.versions.setCurrentRow(0)
answer("Replace")
bring(c.back)
c.search.setText("Ü.TXT")
wait(lambda: names() == ["ß, ü.txt"])
said["found"] = names()
wait(lambda: c.see.isEnabled())
said["gone"] = c.facts.text()
bring(c.back)
c.search.setText("no such file")
wait(lambda: not names())
said["nothing"] = c.state.text()
c.search.setText("Stuff I")
wait(lambda: names())
wait(lambda: c.see.isEnabled())
bring(c.back)
c.search.setText("")
c.path = c.home
c.look()
wait(lambda: "Desktop" in names())
pick("Desktop")
QFileDialog.getExistingDirectory = lambda *_: str(vatayana_versions.Path.home() / "elsewhere")
bring(c.elsewhere)
warned = []
QMessageBox.warning = lambda *text, **more: warned.append(text[2])
ask = c.ask                             # a folder that would lead somewhere else, see test-attacks.py
c.ask = lambda what, then: then({"sound": False}) if what["do"] == "sound" else ask(what, then)
pick("Desktop")
wait(c.elsewhere.isEnabled)
bring(c.elsewhere)
said["refused"], c.ask = warned, ask
c.path = c.home + "/Documents"
c.look()
wait(lambda: "link" in names())
pick("link")
bring(c.see)
window.close()
print(json.dumps(said))
'''


class Machine:
    """A person's session: two message buses, a stand-in disk service and message area, and the real Kup."""

    def __init__(self):
        shutil.rmtree(TOP, ignore_errors=True)
        shutil.rmtree(MEDIA, ignore_errors=True)
        if NAME not in [person.pw_name for person in pwd.getpwall()]:
            subprocess.run(["useradd", "-m", "-u", "4321", NAME], check=True)
        self.uid = pwd.getpwnam(NAME).pw_uid
        for folder in (TOP, TOP / "run", TOP / "bin"):
            folder.mkdir()
        os.chown(TOP / "run", self.uid, self.uid)
        MEDIA.mkdir(parents=True)               # the person can't write here, just as on a real computer
        # systemd isn't there: say so, and Kup is started directly. The person sits at the screen.
        for name, script in {"systemctl": "exit 1", "loginctl": 'case $2 in show-user) echo 1;; esac; case $1 in show-user) echo 1;; *) echo yes;; esac',
                             "systemd-run": '[ "$*" = "--user --quiet --collect kup-daemon" ] || exit 1\nkup-daemon </dev/null >/dev/null 2>&1 &',
                             "mount-it": f'exec {sys.executable} {__file__} mount "$2"'}.items():
            (TOP / "bin" / name).write_text(f"#!/bin/sh\n{script}\n")
            (TOP / "bin" / name).chmod(0o755)
        (TOP / "service.py").write_text(SERVICE.replace("\\\\0", "\\0"))
        (TOP / "notes.py").write_text(NOTES)
        (TOP / "bus.conf").write_text(f'<busconfig><type>system</type><listen>unix:path={TOP}/system</listen><auth>EXTERNAL</auth><policy context="default">'
                                      '<allow user="*"/><allow own="*"/><allow send_destination="*"/><allow eavesdrop="true"/></policy></busconfig>')
        self.env = {"HOME": str(HOME), "USER": NAME, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "XDG_RUNTIME_DIR": str(TOP / "run"),
                    "PATH": f"{TOP}/bin:{HERE}/overlay/usr/local/bin:/usr/bin:/bin", "QT_QPA_PLATFORM": "offscreen", "XDG_CURRENT_DESKTOP": "KDE", "KDE_FULL_SESSION": "true",
                    "DBUS_SYSTEM_BUS_ADDRESS": f"unix:path={TOP}/system", "DBUS_SESSION_BUS_ADDRESS": f"unix:path={TOP}/run/bus", "TZ": "Asia/Tokyo"}
        self.jobs = [subprocess.Popen(["dbus-daemon", f"--config-file={TOP}/bus.conf", "--nofork"])]
        self.jobs.append(self.start("dbus-daemon", "--session", "--nofork", f"--address=unix:path={TOP}/run/bus"))
        self.wait(lambda: (TOP / "system").exists() and (TOP / "run/bus").exists())
        self.notes, self.answer = TOP / "run/notes", TOP / "run/answer"
        self.notes.write_text("")
        os.chown(self.notes, self.uid, self.uid)
        self.say("")
        self.jobs.append(subprocess.Popen(["/usr/bin/python3", TOP / "service.py", TOP / "bin/mount-it"], env={**os.environ, **self.env, "HOME": "/root"}))
        self.jobs.append(self.start("/usr/bin/python3", TOP / "notes.py", self.notes, self.answer))
        self.wait(lambda: "UDisks2" in self.do("busctl", "--system", "list").stdout and "Notifications" in self.do("busctl", "--user", "list").stdout)

    def as_person(self, *command):
        return ["setpriv", f"--reuid={self.uid}", f"--regid={self.uid}", "--clear-groups", *map(str, command)]

    def start(self, *command):
        return subprocess.Popen(self.as_person(*command), env=self.env, cwd="/", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def do(self, *command, **more):
        return run(*self.as_person(*command), env=self.env, cwd="/", timeout=200, **more)

    def backup(self, *how):
        return self.do("/usr/bin/python3", HERE / "overlay/usr/bin/vatayana-backup", *how)

    def say(self, answer):
        self.answer.write_text(answer)

    def told(self):
        found = [json.loads(line) for line in self.notes.read_text().splitlines()]
        self.notes.write_text("")
        return found

    @staticmethod
    def wait(ready, limit=60):
        until = time.time() + limit
        while not ready():
            if time.time() > until:
                raise TimeoutError
            time.sleep(.2)

    def ask_disks(self, *what):
        done = self.do("busctl", "--system", "call", "org.freedesktop.UDisks2", "/org/freedesktop/UDisks2", "test.Test", *what)
        assert done.returncode == 0, done.stderr

    def stop(self):
        for one in run("pgrep", "-u", self.uid).stdout.split():
            try:
                if os.path.samefile(f"/proc/{one}/root", "/"):          # this test may run in another system on this computer too
                    os.kill(int(one), signal.SIGTERM)
            except OSError:                     # it has ended by itself
                pass
        for job in reversed(self.jobs):
            job.kill()
            job.wait()


def may_mount():
    return os.path.exists("/dev/fuse") and shutil.which("ntfs-3g") and shutil.which("mkfs.ntfs") and run("losetup", "-f").returncode == 0 and \
        run("unshare", "-m", "true").returncode == 0


def mount(name):
    """What the disk service does when a drive is opened."""
    place, image = MEDIA / name, TOP / f"{name}.img"
    place.mkdir(exist_ok=True)
    if image.exists():
        subprocess.run(["ntfs-3g", "-o", "uid=4321,gid=4321,windows_names", image, place], check=True)
    else:
        if not any(place.iterdir()):
            subprocess.run(["cp", "-a", f"{TOP}/{name}.dir/.", place], check=True)
        os.chown(place, 4321, 4321)
    print(place)


if sys.argv[1:2] == ["mount"]:
    mount(sys.argv[2])
    sys.exit()

REAL = may_mount()


@unittest.skipUnless(os.getuid() == 0 and shutil.which("kup-daemon") and shutil.which("bup"), "needs Kup, bup and an administrator")
class Backups(unittest.TestCase):
    def setUp(self):
        self.pc = Machine()
        self.addCleanup(self.pc.stop)
        shutil.rmtree(HOME, ignore_errors=True)
        self.addCleanup(lambda: [run("umount", "-l", place) for place in MEDIA.glob("*")])
        self.fill(HOME, {"Documents/letter.txt": "first", "Documents/Größe/ß, ü.txt": "ü", "Pictures/北京/照片.jpg": os.urandom(2000000),
                         "Desktop/a:b?.txt": "odd name", "Stuff I made/x": "x", "Documents/.hidden": "seen", ".config/secret": "s",
                         "OneDrive/cloud.txt": "cloud", "snap/firefox/x": "app", "Music/m": "m", "Videos/v": "v", "Downloads/d": "d"})
        os.symlink("letter.txt", HOME / "Documents/link")

    def fill(self, top, files):
        for name, inside in files.items():
            file = top / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(inside if isinstance(inside, bytes) else inside.encode())
        run("chown", "-R", f"{self.pc.uid}:{self.pc.uid}", top)

    def new_drive(self, name="sdx1", megabytes=300, **facts):
        if REAL:
            with (TOP / f"{name}.img").open("wb") as image:
                image.truncate(megabytes * 1000000)
            subprocess.run(["mkfs.ntfs", "-qFf", TOP / f"{name}.img"], check=True, capture_output=True)
        else:
            (TOP / f"{name}.dir").mkdir()
        self.plug(name, **facts)

    def plug(self, name="sdx1", **facts):
        self.pc.ask_disks("Plug", "s", json.dumps({"name": name, "size": int(1e11), "label": "My <Disk>", **facts}))

    def pull(self, name="sdx1"):
        """Out it goes, whatever is being written."""
        run("pkill", "-9", "-f", f"ntfs-3g .*{MEDIA / name}")
        self.pc.ask_disks("Pull", "s", name)
        run("umount", "-l", MEDIA / name)
        time.sleep(.3)
        if not REAL and (MEDIA / name).exists():    # an ordinary folder stands in for the drive
            shutil.rmtree(TOP / f"{name}.dir")
            subprocess.run(["cp", "-a", MEDIA / name, TOP / f"{name}.dir"], check=True)
            shutil.rmtree(MEDIA / name)
        if REAL and (MEDIA / name).exists():
            self.assertEqual(list((MEDIA / name).iterdir()), [], "written into an ordinary folder")
            (MEDIA / name).rmdir()

    def log(self):
        with contextlib.suppress(OSError):
            return (HOME / ".cache/kup/kup_plan1.log").read_text()
        return ""

    def done(self, before=""):
        """Wait for Kup, and let vatayana-backup see how it went, as the .path file does."""
        self.pc.wait(lambda: self.log() != before and ("Kup successfully completed" in self.log() or "did not successfully" in self.log()), 120)
        time.sleep(1.5)                         # Kup adds up the size, and writes down the date
        result = self.pc.backup("--finished")
        self.assertEqual(result.stderr, "")
        return "Kup successfully completed" in self.log()

    def set_up(self, **facts):
        self.new_drive(**facts)
        self.pc.say("yes")
        result = self.pc.backup("--plugged")
        self.assertEqual(result.stderr, "")
        self.assertTrue(self.done(), self.log())
        return self.pc.told()

    def setting(self, group, key, value=None, file="kuprc"):
        if value is not None:
            self.pc.do("kwriteconfig6", "--file", file, "--group", group, "--key", key, value)
        return self.pc.do("kreadconfig6", "--file", file, "--group", group, "--key", key).stdout.strip()

    def repository(self, name="sdx1"):
        found = list((MEDIA / name / "Vatayana Backup").iterdir())
        self.assertEqual(len(found), 1)
        return found[0]

    def get_back(self, version, what, name="sdx1"):
        """What Kup's window does when Restore is pressed."""
        versions = self.pc.do("bup", "-d", self.repository(name), "ls", "kup").stdout.split()
        shutil.rmtree(HOME / "back", ignore_errors=True)
        (HOME / "back").mkdir()
        os.chown(HOME / "back", self.pc.uid, self.pc.uid)
        done = self.pc.do("bup", "-d", self.repository(name), "restore", "-vv", "-C", HOME / "back", f"/kup/{versions[version]}{HOME}/{what}")
        self.assertEqual(done.returncode, 0, done.stderr)
        return HOME / "back"

    def same(self, one, other):
        self.assertEqual(run("diff", "-r", "--no-dereference", one, other).stdout, "")

    def test_question(self):
        """Asked once, about the right drive only, and never again after either answer."""
        for facts in ({"size": int(3e10)}, {"bus": ""}, {"system": True}, {"readonly": True}, {"media": "flash_sd"}, {"type": "iso9660"},
                      {"places": ["/boot/efi"]}):
            self.plug("sdy1", **facts)
            self.pc.backup("--plugged")
            self.assertEqual(self.pc.told(), [], facts)
            self.pc.ask_disks("Pull", "s", "sdy1")
        self.new_drive()
        self.pc.say("no")
        self.pc.backup("--plugged")
        (question,) = self.pc.told()
        self.assertEqual(question[1], "Use this drive to back up your files?")
        self.assertIn("My &lt;Disk&gt;, 100 GB", question[2])
        self.assertEqual(question[3], ["yes", "Yes", "no", "Not now"])
        for how in ("--plugged", "--check"):
            self.pc.backup(how)
            self.assertEqual(self.pc.told(), [])
        self.assertFalse((HOME / ".config/kuprc").exists())
        self.assertFalse((MEDIA / "sdx1/Vatayana Backup").exists())

    def test_deleted_and_overwritten(self):
        shutil.copytree(HOME / "Documents", TOP / "Documents", symlinks=True)
        shutil.copytree(HOME / "Pictures", TOP / "Pictures")
        told = self.set_up()
        self.assertEqual([note[1] for note in told], ["Use this drive to back up your files?", "Your files are backed up"])
        repository = self.repository()
        kept = self.pc.do("bup", "-d", repository, "ls", "-a", f"kup/latest{HOME}").stdout.split("\n")
        self.assertEqual(sorted(filter(None, kept)), sorted([".", "..", "Desktop", "Documents", "Downloads", "Music", "Pictures", "Stuff I made", "Videos"]))
        # A day later the drive is plugged in again
        (HOME / "Documents/letter.txt").write_text("overwritten")
        shutil.rmtree(HOME / "Pictures/北京")
        self.pull()
        before = self.log()
        self.setting("Plan/1", "Last complete backup", time.strftime("%Y,%m,%d,%H,%M,%S", time.gmtime(time.time() - 86400)))
        self.pc.do("busctl", "--user", "call", "org.kde.kupdaemon", "/DaemonControl", "org.kde.kupdaemon.KupDaemon", "reloadConfig")
        self.plug()
        self.pc.backup("--plugged")
        self.assertTrue(self.done(before), self.log())
        self.assertEqual([note[1] for note in self.pc.told()], ["Your files are backed up"])
        self.same(TOP / "Documents", self.get_back(0, "Documents") / "Documents")
        self.same(TOP / "Pictures", self.get_back(0, "Pictures") / "Pictures")
        self.assertEqual((self.get_back(1, "Documents/letter.txt") / "letter.txt").read_text(), "overwritten")

    def test_the_window(self):
        """It shows by itself that Kup is busy, then how much room the copies take, and whether they're whole."""
        self.set_up()
        (HOME / "Music/big").write_bytes(os.urandom(60000000))
        window = TOP / "run/window.py"
        window.write_text(WINDOW)
        said = self.pc.do("/usr/bin/python3", window, HERE / "overlay/usr/bin/vatayana-backup").stdout.splitlines()
        self.assertEqual((len(said), said[3]), (5, "True"), said)
        self.assertRegex(said[0], r"Your files are backed up to a drive.*All copies together take .* MB, and .*B are free on the drive\. .*Check the copies")
        self.assertIn("Your files are being copied", said[1])
        self.assertRegex(said[2], r"Your files are backed up to a drive.*All copies together take [6-9]\d\.\d MB")
        self.assertIn("The copies on the drive are whole.", said[4])

    def test_a_damaged_copy(self):
        self.set_up()
        for pack in (self.repository() / "objects/pack").glob("*.pack"):
            inside = bytearray(pack.read_bytes())
            inside[len(inside) // 2] ^= 255
            pack.chmod(0o644)
            pack.write_bytes(inside)
        window = TOP / "run/window.py"
        window.write_text(WINDOW)
        said = self.pc.do("/usr/bin/python3", window, HERE / "overlay/usr/bin/vatayana-backup", "check").stdout.splitlines()
        self.assertIn("Some of the copies on the drive are damaged", said[-1])

    def test_get_files_back(self):
        """An older version and a deleted file are found by name, looked at, and brought back without losing anything."""
        self.set_up()
        letter, day = HOME / "Documents/letter.txt", 86400
        (HOME / "Documents/letter.txt").write_text("second one")
        (HOME / "Documents/Größe/ß, ü.txt").unlink()
        os.utime(letter, (1700000000, 1700000000))
        before = self.log()
        self.pc.do("busctl", "--user", "call", "org.kde.kupdaemon", "/DaemonControl", "org.kde.kupdaemon.KupDaemon", "saveNewBackup", "i", "1")
        self.assertTrue(self.done(before), self.log())
        letter.write_text("third")
        shutil.rmtree(HOME / "Stuff I made")
        self.fill(HOME, {".local/share/x": "everyone who has signed in has this folder"})
        script = TOP / "run/window.py"
        script.write_text(LOOKING)
        for name in ("xdg-open", "dolphin"):
            (TOP / "bin" / name).write_text(f'#!/bin/sh\necho "{name} $*" >> {TOP}/run/opened\n')
            (TOP / "bin" / name).chmod(0o755)
        done = self.pc.do("/usr/bin/python3", script, HERE / "overlay")
        self.assertEqual(done.stderr.replace("This plugin does not support propagateSizeHints()\n", ""), "")
        said = json.loads(done.stdout.splitlines()[-1])
        self.assertEqual(said["days"], 2)
        self.assertEqual(said["first"], ["Desktop", "Documents", "Downloads", "Music", "Pictures", "Stuff I made", "Videos"])
        self.assertEqual(said["documents"], ["Größe", ".hidden", "letter.txt", "link"])
        self.assertEqual(said["versions"], [10, 5])
        (tall, above), (short, above_too) = said["sizes"]
        self.assertGreaterEqual(tall, 150)
        self.assertGreaterEqual(short, 100)
        self.assertLess(max(above, above_too), 12)
        self.assertEqual(said["found"], ["ß, ü.txt"])               # deleted, so only an older day has it
        self.assertEqual(said["gone"], "It isn't on this computer any more.")
        self.assertEqual(said["nothing"], "Nothing with this name was found.")
        self.assertEqual(said["refused"], ["It couldn't be brought back. Check that the drive is still plugged in, or try another version."])
        looked = Path((TOP / "run/opened").read_text().splitlines()[0].removeprefix("xdg-open "))
        self.assertEqual((looked.read_text(), looked.stat().st_mode & 0o777), ("first", 0o400))
        self.assertRegex(looked.name, r"letter \(.+\)\.txt")
        # Keep both, then replace: the one from now is in the Recycle Bin.
        both = [file for file in (HOME / "Documents").glob("letter (*).txt")]
        self.assertEqual([file.read_text() for file in both], ["first"])
        self.assertEqual(letter.read_text(), "second one")
        self.assertEqual(int(letter.stat().st_mtime), 1700000000)
        self.assertEqual((HOME / ".local/share/Trash/files/letter.txt").read_text(), "third")
        self.assertEqual((HOME / "Documents/Größe/ß, ü.txt").read_text(), "ü")
        self.assertEqual((HOME / "Stuff I made/x").read_text(), "x")
        self.assertEqual((HOME / "elsewhere/Desktop/a:b?.txt").read_text(), "odd name")
        self.assertEqual(list(HOME.rglob(".vatayana-back-*")), [])
        self.assertEqual(run("pgrep", "-u", self.pc.uid, "-f", "look-in-backup").stdout, "")

    def test_someone_else_had_the_drive(self):
        """They put a program on it. The next copy starts by itself when it's plugged in, and mustn't start that too."""
        self.set_up()
        (hooks := self.repository() / "hooks").mkdir(exist_ok=True)
        ran = Path("/tmp/vatayana-backup-ran")
        ran.unlink(missing_ok=True)
        (hooks / "reference-transaction").write_text(f"#!/bin/sh\ntouch {ran}\n")
        (hooks / "reference-transaction").chmod(0o755)
        (HOME / "Documents/new.txt").write_text("new")
        self.pull()
        before = self.log()
        self.setting("Plan/1", "Last complete backup", time.strftime("%Y,%m,%d,%H,%M,%S", time.gmtime(time.time() - 86400)))
        self.pc.do("busctl", "--user", "call", "org.kde.kupdaemon", "/DaemonControl", "org.kde.kupdaemon.KupDaemon", "reloadConfig")
        self.plug()
        self.pc.backup("--plugged")
        self.assertTrue(self.done(before), self.log())
        self.assertFalse(ran.exists())

    def test_no_drive(self):
        """Nothing is written anywhere while the drive is away, and after a month it's said once."""
        self.set_up()
        self.pull()
        before = self.log()
        self.pc.backup("--check")
        self.assertEqual(self.pc.told(), [])
        long_ago = time.time() - 31 * 86400
        self.setting("Plan/1", "Last complete backup", time.strftime("%Y,%m,%d,%H,%M,%S", time.gmtime(long_ago)))
        self.setting("Backup", "Since", str(int(long_ago)), "vatayanarc")
        self.pc.do("busctl", "--user", "call", "org.kde.kupdaemon", "/DaemonControl", "org.kde.kupdaemon.KupDaemon", "saveNewBackup", "i", "1")
        for _again in range(2):
            self.pc.backup("--check")
        (note,) = self.pc.told()
        self.assertEqual(note[1:3], ["Your files haven't been backed up for a month", "Plug in My &lt;Disk&gt;, 100 GB, and it happens by itself."])
        self.assertEqual(self.log(), before)
        self.assertEqual(list(MEDIA.iterdir()), [])

    @unittest.skipUnless(REAL, "this system can't mount")
    def test_full(self):
        (HOME / "Music/big").write_bytes(os.urandom(40000000))
        self.set_up(megabytes=110)
        (MEDIA / "sdx1/mine.txt").write_text("mine")
        for n, good in ((1, True), (2, False)):
            before = self.log()
            (HOME / "Music/big").write_bytes(os.urandom(40000000))
            (HOME / "Documents/letter.txt").write_text(str(n))
            self.pc.do("busctl", "--user", "call", "org.kde.kupdaemon", "/DaemonControl", "org.kde.kupdaemon.KupDaemon", "saveNewBackup", "i", "1")
            self.assertEqual(self.done(before), good, self.log())
        (note,) = self.pc.told()
        self.assertEqual(note[1:3], ["Your files couldn't be backed up", "The drive is full. Make room on it, or use a bigger one."])
        self.assertEqual((self.get_back(-2, "Documents/letter.txt") / "letter.txt").read_text(), "1")
        self.assertEqual((MEDIA / "sdx1/mine.txt").read_text(), "mine")

    @unittest.skipUnless(REAL, "this system can't mount")
    def test_too_small(self):
        (HOME / "Music/big").write_bytes(os.urandom(120000000))
        self.new_drive(megabytes=60)
        self.pc.say("yes")
        self.pc.backup("--plugged")
        self.assertIn("There isn't enough room", self.pc.told()[1][2])
        self.assertFalse((HOME / ".config/kuprc").exists())

    @unittest.skipUnless(REAL, "this system can't mount")
    def test_pulled_out(self):
        """Pulled out at any moment: it's said, the next backup is whole, and older ones are still there."""
        self.set_up(megabytes=900)
        random.seed(4)
        missed = 0
        for n in range(6):
            (HOME / "Music/big").write_bytes(os.urandom(50000000))
            (HOME / "Documents/letter.txt").write_text(str(n))
            before = self.log()
            self.setting("Plan/1", "Last complete backup", time.strftime("%Y,%m,%d,%H,%M,%S", time.gmtime(time.time() - 86400)))
            self.pc.backup("--check")
            time.sleep(random.uniform(0, 2))
            self.pull()
            if self.done(before):
                missed += 1                     # it was quicker
            else:
                self.assertIn("unplugged before it was finished", self.pc.told()[-1][2])
            before = self.log()
            self.plug()
            self.setting("vatayana", "x", "x")
            self.setting("Plan/1", "Last complete backup", time.strftime("%Y,%m,%d,%H,%M,%S", time.gmtime(time.time() - 86400)))
            self.pc.backup("--plugged")
            self.assertTrue(self.done(before), self.log())
            self.pc.told()
            self.same(HOME / "Music", self.get_back(-1, "Music") / "Music")
            self.assertEqual((HOME / "Documents/letter.txt").read_text(), (self.get_back(-1, "Documents/letter.txt") / "letter.txt").read_text())
        self.assertEqual((self.get_back(0, "Documents/letter.txt") / "letter.txt").read_text(), "first")
        self.assertLess(missed, 6)

    @unittest.skipUnless(REAL, "this system can't mount")
    def test_not_ours_to_write(self):
        self.new_drive()
        self.pull()
        (MEDIA / "sdx1").mkdir()
        subprocess.run(["ntfs-3g", "-o", "ro,uid=4321,gid=4321", TOP / "sdx1.img", MEDIA / "sdx1"], check=True)
        self.plug(places=[str(MEDIA / "sdx1")])
        self.pc.say("yes")
        self.pc.backup("--plugged")
        self.assertIn("can't write to this drive", self.pc.told()[1][2])
        self.assertFalse((HOME / ".config/kuprc").exists())


if __name__ == "__main__":
    unittest.main()
