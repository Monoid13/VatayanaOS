"""The parts Vatayana's own apps share, so they look and behave the same.

The words given to heading(), words() and action() are translated here. Anything else visible needs _().
The translations are in po/, and tools/translate.py puts them in place.
"""
import gettext
import os
import shutil
import subprocess
import time
import traceback
from pathlib import Path
from urllib.parse import quote, unquote

from PyQt6.QtCore import QEvent, QEventLoop, QFileSystemWatcher, QLocale, QProcess, QRectF, QSettings, Qt, QThread, QTimer
from PyQt6.QtGui import QFont, QPainter, QPalette, QPen
from PyQt6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout, QListView, QMessageBox, QScrollArea, QVBoxLayout,
                             QWidget)

from vatayana_controls import Arrow, Bar, Button, Check, Choice, Entry, Flow, Line, Radio, Slider, Switch, Toggle  # noqa: F401
from vatayana_world import Band, Picture, Scene, by_keys, clear, colours, glass, margin, sign

translation = gettext.translation("vatayana", "/usr/share/locale", fallback=True)
# "English, then German" would give German, because there's no file for English.
if next(filter(None, map(os.environ.get, ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"))), "").startswith("en"):
    translation = gettext.NullTranslations()


def _(text):
    return translation.gettext(text) if text else ""        # gettext answers "" with facts about the translation


def setting(file, group, key, default=""):
    result = subprocess.run(["kreadconfig6", "--file", file, "--group", group, "--key", key, "--default", default],
                            capture_output=True, text=True)
    return result.stdout.strip()


def save(file, group, key, value):
    subprocess.run(["kwriteconfig6", "--file", file, "--group", group, "--key", key, "--", value])


def desktops(what):
    """Asks KDE to do something for the desktop of each screen, called d there. Gives back what it printed, or nothing."""
    return subprocess.run(["busctl", "--user", "call", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript",
                           "s", "desktops().forEach(function (d) {" + what + "})"], capture_output=True, text=True).stdout


def waves():
    """Does the desktop show the sea that moves?"""
    return "org.vatayana.sea" in desktops("print(d.wallpaperPlugin)")


def use_waves(on):
    desktops('d.wallpaperPlugin = "org.vatayana.sea";' if on else """d.wallpaperPlugin = "org.kde.image";
        d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"]; d.writeConfig("Image", "file:///usr/share/wallpapers/Vatayana/");""")


started = {}


def start(*command):
    # Someone impatient clicks again before the window appears: that shouldn't open it twice.
    if time.monotonic() - started.get(command, -9) < 4:
        return
    started[command] = time.monotonic()
    if not shutil.which(command[0]) or not QProcess.startDetached(command[0], list(command[1:]))[0]:
        QMessageBox.warning(None, "Vatayana", _(
            "Couldn't open {app}. Restart the computer and try again. If it still doesn't open, look for it in the App Store "
            "and install it again.").format(app=command[0]))
        return
    # The pointer shows that something is on its way.
    QApplication.setOverrideCursor(Qt.CursorShape.BusyCursor)
    QTimer.singleShot(4000, QApplication.restoreOverrideCursor)


class Work(QThread):
    def __init__(self, work):
        super().__init__()
        self.work, self.result, self.problem = work, None, None

    def run(self):
        try:
            self.result = self.work()
        except Exception as problem:            # it's raised again in meanwhile()
            self.problem = problem


def meanwhile(window, work):
    """Do something slow without freezing the window, and give back its result. Nothing in the window can be pressed until then."""
    job, wait = Work(work), QEventLoop()
    job.finished.connect(wait.quit)
    window.setEnabled(False)
    job.start()
    wait.exec()
    job.wait()                                  # if the window was closed, the work is still finished
    window.setEnabled(True)
    if job.problem:
        raise job.problem
    return job.result


beside = {}


def later(window, work, then):
    """Do something slow beside the window, which stays as it is, and call then(result) when it's done."""
    job = Work(work)
    job.gone = False
    window.destroyed.connect(lambda: setattr(job, "gone", True))

    def finished():
        beside.pop(job)
        if job.problem:
            traceback.print_exception(job.problem)      # raising it here would end the whole app
        elif not job.gone:
            then(job.result)
    # Kept here until it's done, also if the app is closed in the meantime.
    beside[job] = QApplication.instance().aboutToQuit.connect(job.wait)
    job.finished.connect(finished)
    job.start()


def every(window, seconds, run):
    """A clock that calls run, but rests while nobody can see the window."""
    def tick():
        whole = window.window().windowHandle()
        if window.isVisible() and whole and whole.isExposed():
            run()
    clock = QTimer(window, interval=int(seconds * 1000))
    clock.timeout.connect(tick)
    return clock


def end():
    """The work is done and its window was closed long ago. Inside Settings, that may still be open."""
    if not any(w.isVisible() for w in QApplication.topLevelWidgets()):
        QApplication.quit()


def only_one(window, name, wanted="", heard=None):
    """Opened again, from Settings for example: the window that's there comes to the front. What's wanted, such as a file, goes to its heard()."""
    from PyQt6.QtNetwork import QLocalServer, QLocalSocket      # only a few apps need it
    if not os.environ.get("XDG_RUNTIME_DIR"):
        return False
    place = os.environ["XDG_RUNTIME_DIR"] + f"/vatayana-{name}"
    if window is None:
        there = QLocalSocket()
        there.connectToServer(place)
        if not there.waitForConnected(1000):
            return False
        # KWin only lets a window come forward with this token, which belongs to the click.
        there.write(os.environ.get("XDG_ACTIVATION_TOKEN", "").encode() + b"\t" + quote(wanted).encode() + b"\n")
        return there.waitForBytesWritten(1000)
    server = QLocalServer(window)
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)

    def asked():
        there = server.nextPendingConnection()

        def forward():
            if there.canReadLine():
                token, _tab, wanted = bytes(there.readLine()).decode(errors="replace").strip("\n").partition("\t")
                os.environ["XDG_ACTIVATION_TOKEN"] = token
                window.show()
                window.raise_()
                window.activateWindow()
                if heard:
                    heard(unquote(wanted))
        there.readyRead.connect(forward)
        there.disconnected.connect(there.deleteLater)
        forward()
    server.newConnection.connect(asked)
    QLocalServer.removeServer(place)
    server.listen(place)
    return False


def show(window, name):
    """Shows an app's window as large as it was the last time, but never larger than the screen."""
    kept = QSettings(str(Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "vatayana-windows"), QSettings.Format.IniFormat)
    try:
        width, height = (int(x) for x in str(kept.value(name, "")).split("x"))
    except ValueError:
        width, height = window.width(), window.height()
    space = window.screen().availableGeometry()             # with the taskbar: Wayland doesn't tell how high it is
    window.resize(min(max(width, 360), space.width() - 20), min(max(height, 300), space.height() - 90))
    window.setWindowState(Qt.WindowState.WindowMaximized if kept.value(name + "-full") == "true" else Qt.WindowState.WindowNoState)
    window.show()

    def keep():
        full = window.isMaximized()
        kept.setValue(name + "-full", "true" if full else "false")
        if not full:
            kept.setValue(name, f"{window.width()}x{window.height()}")
    QApplication.instance().aboutToQuit.connect(keep)


def online():
    try:
        return subprocess.run(["nmcli", "-t", "-f", "STATE", "general"], capture_output=True, text=True, timeout=3,
                              env=dict(os.environ, LC_ALL="C", LANGUAGE="C")).stdout.startswith("connected")
    except (OSError, subprocess.TimeoutExpired):
        return False


def much(size):
    """How big something is, as people say it: 12.3 GB."""
    return QLocale().formattedDataSize(int(size), 0 if size < 1e6 else 1, QLocale.DataSizeFormat.DataSizeSIFormat)


def time_left(seconds):
    if seconds < 90:
        return _("About a minute left")
    if seconds < 5400:
        return _("About {minutes} minutes left").format(minutes=round(seconds / 60))
    return _("About {hours} hours left").format(hours=round(seconds / 3600))


def on_taskbar(app, part=None):
    """Shows how far a long job is, from 0 to 1, on the app's button on the taskbar. Without a number, that goes away."""
    from PyQt6.QtDBus import QDBusConnection, QDBusMessage      # only a few apps need it
    says = QDBusMessage.createSignal("/org/vatayana", "com.canonical.Unity.LauncherEntry", "Update")
    says.setArguments([f"application://{app}.desktop", {"progress": float(part or 0), "progress-visible": part is not None}])
    QDBusConnection.sessionBus().send(says)


def when_drives_change(window, run):
    """Calls run a moment after a drive was plugged in or pulled out, unless the window is busy."""
    watch, soon = QFileSystemWatcher(["/dev/disk/by-uuid"], window), QTimer(window, interval=1500, singleShot=True)
    watch.directoryChanged.connect(lambda: soon.start())
    soon.timeout.connect(lambda: run() if window.isEnabled() else soon.start())


def version():
    try:
        return Path("/usr/share/vatayana/version").read_text().strip()
    except OSError:
        return ""


def heading(text, size=17):
    label = QLabel(_(text))
    font = label.font()
    font.setPointSize(size)
    font.setWeight(QFont.Weight.DemiBold)
    label.setFont(font)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)            # it can be the name of a drive, with < in it
    label.is_title, label.big = size == 17, size
    return label


def words(text):
    label = QLabel(_(text))
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


def quiet(label):
    """Less important words, in a softer colour that follows light and dark."""
    label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
    return label


class Inside(QWidget):
    """What a page scrolls. In a wide window it stays in the middle. `below`: the room under everything."""
    below = 26

    def resizeEvent(self, event):
        side = margin(self.width() + 14)
        self.layout().setContentsMargins(side, 18, max(side - 14, 14), self.below)          # the bar at the right has the rest
        super().resizeEvent(event)


def page(*widgets, about=None):
    """A page of an app. Its title, if it comes first, stands on the picture above, and `about` under it."""
    title = widgets[0] if getattr(widgets[0], "is_title", False) else None
    if title:
        widgets = widgets[1:]
    inside = Inside()
    column = QVBoxLayout(inside)
    column.setSpacing(6)
    for number, w in enumerate(widgets):
        if isinstance(w, QLayout):
            w.setContentsMargins(0, 4, 0, 4)
            column.addLayout(w)
            continue
        if type(w) is QLabel:                               # a heading keeps away from what's above it
            w.setContentsMargins(2, 16 if hasattr(w, "big") and number else 2, 2, 4)
        column.addWidget(w)
    column.addStretch()
    scroll = QScrollArea(widgetResizable=True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setVerticalScrollBar(Slider())
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setWidget(inside)
    clear(scroll)
    whole = Scene() if title else Scene(0)
    lines = QVBoxLayout(whole)
    lines.setContentsMargins(0, 0, 0, 0)
    lines.setSpacing(0)
    if title:
        lines.addWidget(Band(title, about))
    lines.addWidget(scroll, 1)
    return whole


def replace_page(stack, new):
    old = stack.currentWidget()
    stack.addWidget(new)
    stack.setCurrentWidget(new)
    if old is not None:
        stack.removeWidget(old)
        old.deleteLater()


def row(*widgets):
    line = Flow()
    for w in widgets:
        line.addWidget(w)
    return line


class Box(QWidget):
    """A card. It draws itself, so it follows light, dark and accent colours as they change."""

    view = None                             # its list, if it has one

    def eventFilter(self, _view, event):
        if event.type() in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            self.update()
        return False

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        glass(self, p, edge=QPen(colours().main, 2) if self.view and by_keys(self.view) else None)


def listed(view, high=0):
    """A list or a table on a card."""
    box = Box()
    line = QVBoxLayout(box)
    line.setContentsMargins(8, 7, 5, 9)
    line.addWidget(view)
    view.setFrameShape(QFrame.Shape.NoFrame)
    view.setVerticalScrollBar(Slider())
    view.installEventFilter(box)
    view.own_ring, box.view = True, view
    clear(view)
    if high:
        view.setMinimumHeight(high)
    if isinstance(view, QListView):
        view.setItemDelegate(Entry(view))
        view.setMouseTracking(True)
        view.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
    return box


class Facts(Box):
    """A card with lines of a table, and fine lines between them. `tall`: how many rows belong together."""
    tall = 1

    def __init__(self, space=20):
        super().__init__()
        self.table = QGridLayout(self)
        self.table.setContentsMargins(18, 8, 14, 11)
        self.table.setHorizontalSpacing(space)
        self.table.setVerticalSpacing(13)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        lines = [[x.geometry() for x in (self.table.itemAtPosition(line, column) for column in range(self.table.columnCount())) if x]
                 for line in range(self.table.rowCount())]
        lines = [sum(lines[i:i + self.tall], []) for i in range(0, len(lines), self.tall)]
        lines = [line for line in lines if line]
        for above, here in zip(lines, lines[1:]):
            p.fillRect(14, (max(x.bottom() for x in above) + min(x.top() for x in here)) // 2, self.width() - 28, 1, colours().rim)


class Status(Box):
    """The card that says how things are, before anything else: a large sign, and beside it whatever belongs to it."""

    def __init__(self, *parts, state="", icon=""):
        super().__init__()
        self.sign = Picture(icon, 40, state) if icon else Sign(state)
        line, self.parts = QHBoxLayout(self), QVBoxLayout()
        line.setContentsMargins(18, 14, 18, 17)
        line.setSpacing(16)
        self.parts.setSpacing(8)
        line.addWidget(self.sign, 0, Qt.AlignmentFlag.AlignTop)
        for part in parts:
            if isinstance(part, QLayout):
                part.setContentsMargins(-3, 0, 0, 0)        # the buttons' own edge isn't seen
                self.parts.addLayout(part)
            else:
                self.parts.addWidget(part)
        line.addLayout(self.parts, 1)

    def show_state(self, state):
        self.sign.show_state(state)


class Sign(Picture):
    def __init__(self, state="", size=40):
        super().__init__("", size, state)

    def paintEvent(self, _event):
        sign(QPainter(self), QRectF(self.rect()).adjusted(2, 2, -2, -2), self.state)


def nothing(icon, text):
    """What stands in place of a list that's still empty."""
    whole = QWidget()
    lines, label = QVBoxLayout(whole), quiet(words(text))
    lines.setContentsMargins(0, 26, 0, 18)
    lines.setSpacing(12)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lines.addWidget(Picture(icon, 72), 0, Qt.AlignmentFlag.AlignCenter)
    lines.addWidget(label)
    return whole


class Action(Box):
    """One line in a list: an icon, what it is, and a button. In a narrow window, the button goes below the words."""

    def __init__(self, icon, title, about, state=""):
        super().__init__()
        line, self.text, self.folded = QHBoxLayout(self), QVBoxLayout(), None
        line.setContentsMargins(16, 12, 16, 15)
        line.setSpacing(16)
        self.text.setSpacing(2)
        self.picture = Picture(icon, 40, state)
        self.text.addWidget(heading(title, 11))
        if about:
            self.text.addWidget(quiet(words(about)))
        line.addWidget(self.picture)
        line.addLayout(self.text, 1)

    def add(self, button):
        """Another button before the last one, or the first."""
        line = self.layout()
        line.insertWidget(2, button)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        line, narrow = self.layout(), self.width() < 470
        if narrow and not self.folded and line.count() > 2 and not isinstance(line.itemAt(2).widget(), Toggle):
            self.folded = row()
            self.folded.setContentsMargins(0, 8, 0, 0)
            while line.count() > 2:
                self.folded.addWidget(line.takeAt(2).widget())
            self.text.addLayout(self.folded)
            line.setAlignment(self.picture, Qt.AlignmentFlag.AlignTop)
        elif not narrow and self.folded:
            while self.folded.count():
                line.addWidget(self.folded.takeAt(0).widget())
            self.text.removeItem(self.folded)
            self.folded = None
            line.setAlignment(self.picture, Qt.AlignmentFlag.AlignVCenter)


def action(icon, title, about, button_text=None, run=None, main=False, state=""):
    """One line in a list: an icon, what it is, and a button. The state puts a sign on the icon: good, warn, bad or busy."""
    box = Action(icon, title, about, state)
    if button_text:
        button = Button(_(button_text), main)
        button.setMinimumWidth(110)
        button.setAccessibleName(f"{_(button_text)}: {_(title)}")
        button.clicked.connect(run)
        box.layout().addWidget(button)
    return box
