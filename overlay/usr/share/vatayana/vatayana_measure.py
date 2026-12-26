"""Network's pages for measuring a connection and for sharing the Wi-Fi's password. Only loaded by those who open them."""
import ctypes
import os
import re
import statistics
import subprocess
import threading
import time
import urllib.request
from collections import deque
from pathlib import Path

from PyQt6.QtCore import QMimeData, QPointF, QProcess, QProcessEnvironment, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMessageBox, QSizePolicy, QToolTip, QVBoxLayout

from vatayana_ui import _, Box, Button, Line as Field, every, heading, later, much, page, quiet, row, words
from vatayana_world import colours

SECONDS = 60                                    # how far back the lines go
ALONG = 5                                       # how long the download is measured
MOST = 150_000_000                              # and how much it may be


def percent(signal):
    """dBm, as the radio says it, as the usual share: -50 is as good as it gets, at -100 there's nothing."""
    return max(0, min(100, 2 * (signal + 100)))


def replies(text):
    """What `ping` got: (the usual time in milliseconds or None, how many were sent, how many got lost)."""
    times = sorted(float(x) for x in re.findall(r"time=([\d.]+)", text))
    sent = re.search(r"(\d+) packets transmitted", text)
    sent = int(sent.group(1)) if sent else 0
    return times[len(times) // 2] if times else None, sent, max(0, sent - len(times))


def verdict(signal, router, internet, wifi):
    """What the numbers mean. router and internet are lists of (time, sent, lost), signal of shares."""
    def slow(those, limit):
        times = [x[0] for x in those if x[0] is not None]
        return not times or statistics.median(times) > limit or sum(x[2] for x in those) > .05 * sum(x[1] for x in those)
    answers = any(x[0] is not None for x in router)             # some routers never answer to this
    if not any(x[0] is not None for x in internet):
        return _("Nothing comes back from the internet. Go back and press Check again.")
    if not slow(internet, 100) and not (signal and statistics.median(signal) < 40):
        return _("Your connection answers quickly and loses nothing. That's good for calls and games too.") if not slow(internet, 50) else \
            _("Your connection is fine. Only fast games may notice a delay.")
    if signal and statistics.median(signal) < 40:
        return _("The Wi-Fi is weak here. Go closer to the router, or put it higher and away from walls and metal.")
    if answers and slow(router, 30):
        return _("The Wi-Fi is the slow part. Try the 5 GHz network if the router has one, move away from microwaves and other radios, or use a cable.") if wifi else \
            _("The way to the router is the slow part. Try another cable or another socket on the router.")
    if not answers:
        return _("Answers from the internet are slow or get lost. Try it again next to the router, to find out if it's the Wi-Fi.") if wifi else \
            _("Answers from the internet are slow or get lost. Restart the router. If it stays like this, ask your internet company.")
    return _("Your own network is fine. The slow part comes after the router: somebody else may be using the connection now, or it's the internet company.")


class Line(Box):
    """One measured thing over the last minute: its name, how it is now, and a line. Lost answers leave a gap and a mark below."""

    def __init__(self, name, unit, top):
        super().__init__()
        self.unit, self.top, self.values = unit, top, deque(maxlen=SECONDS + 1)
        self.now, self.more = heading("–", 13), quiet(words(""))
        self.now.setAlignment(Qt.AlignmentFlag.AlignRight)
        texts = QVBoxLayout(self)
        texts.setContentsMargins(18, 12, 18, 12)
        first = QHBoxLayout()
        first.addWidget(heading(name, 11), 1)
        first.addWidget(self.now)
        texts.addLayout(first)
        texts.addWidget(self.more)
        texts.addStretch()
        self.setMinimumHeight(128)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self.setAccessibleName(name)

    def add(self, value, lost=False):
        self.values.append((value, lost))
        self.now.setText("–" if value is None else self.say(value))
        real = [x for x, _lost in self.values if x is not None]
        if real:
            self.more.setText(_("Usually {middle}, from {least} to {most}").format(middle=self.say(statistics.median(real)), least=self.say(min(real)), most=self.say(max(real))))
        self.update()

    def say(self, value):
        return f"{value:.0f} {self.unit}" if value >= 10 or self.unit == "%" else f"{value:.1f} {self.unit}"

    def place(self):
        return QRectF(18, 64, self.width() - 36, self.height() - 80)

    def paintEvent(self, event):
        super().paintEvent(event)
        p, where, c = QPainter(self), self.place(), colours()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(c.rim, 1))
        p.drawLine(where.bottomLeft(), where.bottomRight())
        real = [x for x, _lost in self.values if x is not None]
        top = max([self.top] + [x * 1.1 for x in real])
        ink, below = QPen(c.main, 2), QColor(c.main)
        below.setAlpha(28)
        ink.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        part = QPolygonF()
        for number, (value, lost) in enumerate([*self.values, (None, False)]):
            x = where.right() - (len(self.values) - 1 - number) * where.width() / SECONDS
            if value is not None:
                part.append(QPointF(x, where.bottom() - value / top * where.height()))
            else:
                p.setPen(ink)
                if part.size() == 1:
                    p.drawPoint(part.first())
                p.drawPolyline(part)
                if part.size() > 1:             # a pale face below the line
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(below)
                    p.drawPolygon(QPolygonF([*part, QPointF(part.last().x(), where.bottom()), QPointF(part.first().x(), where.bottom())]))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                part = QPolygonF()
            if lost:
                p.setPen(QPen(c.bad, 3))
                p.drawLine(QPointF(x, where.bottom() - 9), QPointF(x, where.bottom()))
        p.end()

    def mouseMoveEvent(self, event):
        where = self.place()
        number = len(self.values) - 1 - round((where.right() - event.position().x()) / where.width() * SECONDS)
        if 0 <= number < len(self.values):
            value, lost = self.values[number]
            QToolTip.showText(event.globalPosition().toPoint(), _("Got lost") if value is None else self.say(value) + (f" ({_('some got lost')})" if lost else ""), self)


def servers():
    """Where this computer gets its updates from: the list of all files there is large, and the same for everyone."""
    text = ""
    for file in ("/etc/apt/sources.list.d/ubuntu.sources", "/etc/os-release"):
        try:
            text += Path(file).read_text() + "\n"
        except OSError:
            pass
    where = re.search(r"^URIs:\s*(https?://\S+)", text, re.M)
    name = re.search(r"^VERSION_CODENAME=(\w+)", text, re.M)
    return (where.group(1).rstrip("/") if where else "http://archive.ubuntu.com/ubuntu") + f"/dists/{name.group(1) if name else 'resolute'}/Contents-amd64.gz"


class Speed:
    """Downloads with four connections for a few seconds and throws everything away."""

    def __init__(self, address):
        self.address, self.got, self.stopped, self.began, self.lock = address, 0, False, None, threading.Lock()

    def take(self):
        while not self.over():
            with urllib.request.urlopen(self.address, timeout=5) as answer:
                while not self.over():
                    part = answer.read1(1 << 18)
                    if not part:
                        break
                    with self.lock:
                        self.began = self.began or time.monotonic()
                        self.got += len(part)

    def over(self):
        return self.stopped or self.got > MOST or self.began is not None and time.monotonic() - self.began > ALONG

    def measure(self):
        """Bits in a second, or None. The first second doesn't count: a connection starts slowly."""
        def quietly():
            try:
                self.take()
            except (OSError, ValueError):
                pass
        those = [threading.Thread(target=quietly, daemon=True) for _number in range(4)]
        for each in those:
            each.start()
        early = None
        while any(each.is_alive() for each in those) and not self.over():
            time.sleep(.05)
            if early is None and self.began and time.monotonic() - self.began >= 1:
                early = time.monotonic(), self.got
        end, got = time.monotonic(), self.got
        if self.stopped or not self.began or got < 10_000:
            return None
        since, before = early if early and end - early[0] > 1 else (self.began, 0)
        return (got - before) * 8 / max(.05, end - since)


class Measure:
    """The page with the signal, the answers of the router and the internet, and the speed. It rests while nobody sees it."""

    def __init__(self, window, found, leave):
        kind, self.device, facts = found
        self.window, self.wifi, self.leave, self.running, self.speed = window, kind == "Wi-Fi", leave, {}, None
        self.costs = kind == "Mobile" or facts.get("costs")
        self.router, self.said = facts["router"], heading("Measuring…", 13)
        self.signal, self.near, self.far = [], [], []
        self.lines = {"signal": Line(_("Wi-Fi signal"), "%", 100), "near": Line(_("Answers from the router"), "ms", 20), "far": Line(_("Answers from the internet"), "ms", 50)}
        self.lines["signal"].setVisible(self.wifi)
        self.lines["near"].setVisible(bool(self.router))
        self.fast, self.result, self.go = Box(), heading("", 15), Button(_("Measure"), main=True)
        text, line = QVBoxLayout(), QHBoxLayout(self.fast)
        line.setContentsMargins(18, 12, 16, 15)
        text.addWidget(heading("Download speed", 11))
        text.addWidget(self.result)
        self.about = words("Downloads from the server for updates for 5 seconds, up to 150 MB. Nothing is kept.")
        text.addWidget(quiet(self.about))
        self.result.hide()
        line.addLayout(text, 1)
        line.addWidget(self.go)
        self.go.setMinimumWidth(110)
        self.go.clicked.connect(self.how_fast)
        away = Button(_("Back"))
        away.setMinimumWidth(110)
        away.clicked.connect(self.end)
        self.page = page(heading("Measure the connection"), self.said,
                         words("Walk around with the laptop and watch how the signal changes.") if self.wifi else words("The lines show the last minute."),
                         *self.lines.values(), self.fast, row(away))
        self.clock = every(self.page, 1, self.look)
        self.clock.start()
        self.look()

    def look(self):
        if self.speed:
            passed = time.monotonic() - self.speed.began if self.speed.began else 0
            if passed > 1:
                self.show_speed(self.speed.got * 8 / passed)
        if self.wifi:
            self.ask("signal", "/usr/sbin/iw", "dev", self.device, "link")
        if self.router:
            self.ask("near", "ping", "-n", "-c", "3", "-i", "0.2", "-W", "2", self.router)
        self.ask("far", "ping", "-n", "-c", "3", "-i", "0.2", "-W", "2", "1.1.1.1")

    def ask(self, what, *command):
        if what in self.running:                    # the last answer is still on its way
            return
        self.running[what] = one = QProcess(self.page)
        plain = QProcessEnvironment.systemEnvironment()
        plain.insert("LC_ALL", "C")
        one.setProcessEnvironment(plain)

        def done(*_how):
            if self.running.pop(what, None):
                self.answer(what, bytes(one.readAllStandardOutput()).decode(errors="replace"))
                one.deleteLater()
        one.finished.connect(done)
        one.errorOccurred.connect(lambda problem: problem == QProcess.ProcessError.FailedToStart and done())
        one.start(command[0], list(command[1:]))

    def answer(self, what, text):
        if what == "signal":
            found = re.search(r"signal: (-?\d+) dBm", text)
            value = percent(int(found.group(1))) if found else None
            self.lines[what].add(value)
            if value is not None:
                self.signal = [*self.signal, value][-10:]
        else:
            value = replies(text)
            self.lines[what].add(value[0], bool(value[2]))
            if self.speed:                          # a full line answers slowly: that says nothing about how it usually is
                return
            those = self.near if what == "near" else self.far
            those.append(value if value[1] else (None, 3, 3))
            del those[:-20]
        if len(self.far) >= 4:
            self.said.setText(verdict(self.signal, self.near, self.far, self.wifi))

    def show_speed(self, bits):
        self.result.show()
        self.result.setText(_("{speed} Mbit/s").format(speed=f"{bits / 1e6:.0f}" if bits >= 1e7 else f"{bits / 1e6:.1f}"))

    def how_fast(self):
        if self.speed:
            self.speed.stopped = True
            return
        if self.costs and QMessageBox.question(self.window, _("Network"), _("This connection may cost money or have a limit. Download up to 150 MB anyway?")) != QMessageBox.StandardButton.Yes:
            return
        self.speed = Speed(servers())
        self.go.setText(_("Stop"))
        self.result.show()
        self.result.setText("…")

        def done(bits):
            stopped, got, self.speed = self.speed.stopped, self.speed.got, None
            self.go.setText(_("Measure"))
            if bits:
                self.show_speed(bits)
                self.about.setText(_("That's {size} in a second. A file of 1 GB takes about {time}. The server can be the slow part, so your connection may be even faster.").format(
                    size=much(bits / 8), time=self.how_long(8e9 / bits)))
            else:
                self.result.hide()
                self.about.setText(_("Stopped.") if stopped else _("The server for updates didn't answer. Try again later.") if not got else _("Too little arrived to say how fast it is."))
        later(self.page, self.speed.measure, done)

    @staticmethod
    def how_long(seconds):
        return _("{count} seconds").format(count=max(1, round(seconds))) if seconds < 90 else _("{count} minutes").format(count=round(seconds / 60)) if seconds < 5400 else \
            _("{count} hours").format(count=round(seconds / 3600))

    def end(self):
        self.clock.stop()
        if self.speed:
            self.speed.stopped = True
        those, self.running = self.running, {}
        for one in those.values():
            one.kill()
        self.leave()


# Sharing the Wi-Fi

def secret(name):
    """(the network's name, its password or None, how it's protected), or nothing if this person may not know it."""
    try:
        done = subprocess.run(["nmcli", "-s", "-t", "-e", "no", "-g", "802-11-wireless.ssid,802-11-wireless-security.key-mgmt,802-11-wireless-security.psk", "connection", "show", "id", name],
                              capture_output=True, text=True, timeout=30, env=dict(os.environ, LC_ALL="C", LANGUAGE="C"), errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = (done.stdout.rstrip("\n").split("\n") + ["", "", ""])[:3]
    return tuple(lines) if done.returncode == 0 and lines[0] else None


def for_phones(name, kind, password):
    """What a phone's camera understands."""
    def safe(text):
        return re.sub(r'([\\;,:"])', r"\\\1", text)
    return f"WIFI:T:WPA;S:{safe(name)};P:{safe(password)};;" if password else f"WIFI:T:nopass;S:{safe(name)};;"


def code(text, size=220):
    """The text as a QR code, black on white in every mode, or None."""
    class Code(ctypes.Structure):
        _fields_ = [("version", ctypes.c_int), ("width", ctypes.c_int), ("data", ctypes.POINTER(ctypes.c_ubyte))]
    try:
        tool = ctypes.CDLL("libqrencode.so.4")
    except OSError:
        return None
    tool.QRcode_encodeString8bit.restype = ctypes.POINTER(Code)
    tool.QRcode_encodeString8bit.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
    tool.QRcode_free.argtypes = [ctypes.POINTER(Code)]
    made = tool.QRcode_encodeString8bit(text.encode(), 0, 1)
    if not made:
        return None
    width = made.contents.width
    small = QImage(width + 8, width + 8, QImage.Format.Format_RGB32)
    small.fill(Qt.GlobalColor.white)
    for y in range(width):
        for x in range(width):
            if made.contents.data[y * width + x] & 1:
                small.setPixel(x + 4, y + 4, 0xff000000)
    tool.QRcode_free(made)
    each = max(1, size // (width + 8))
    return QPixmap.fromImage(small.scaled(QSize(width + 8, width + 8) * each))


class Share:
    """The Wi-Fi's password, and a code for a phone's camera."""

    def __init__(self, window, name, leave):
        self.state, self.box, self.leave = words("One moment…"), Box(), leave
        self.picture, self.password, self.name = QLabel(), Field(readOnly=True), heading("", 13)
        self.copy = Button(_("Copy"), main=True)
        self.copy.clicked.connect(self.copy_it)
        self.password.setAccessibleName(_("Password"))
        away = Button(_("Back"))
        away.setMinimumWidth(110)
        away.clicked.connect(leave)
        line, text = QHBoxLayout(self.box), QVBoxLayout()
        line.setContentsMargins(18, 18, 18, 18)
        line.setSpacing(20)
        line.addWidget(self.picture)
        text.addWidget(self.name)
        self.title = quiet(words("Password"))
        text.addWidget(self.title)
        text.addLayout(row(self.password, self.copy))
        text.addWidget(quiet(words("Only show this to people who may use your network.")))
        text.addStretch()
        line.addLayout(text, 1)
        self.box.hide()
        self.page = page(heading("Share this Wi-Fi"), self.state, self.box, row(away))
        later(self.page, lambda: secret(name), self.show)

    def show(self, found):
        if not found:
            self.state.setText(_("The password couldn't be read. Only an administrator of this computer may see it."))
            return
        name, kind, password = found
        if kind not in ("", "owe") and not password:             # "owe" is an open network that is protected anyway
            self.state.setText(_("Everyone signs in to this network with their own name, so there's no password to share."))
            return
        self.state.setText(_("Point a phone's camera at the code to connect it."))
        self.name.setText(name)
        self.password.setText(password)
        for part in (self.title, self.password, self.copy):
            part.setVisible(bool(password))
        picture = code(for_phones(name, kind, password))
        if picture:
            self.picture.setPixmap(picture)
        else:
            self.state.setText(_("Type this password on the other device."))
        self.picture.setVisible(bool(picture))
        self.box.show()

    def copy_it(self):
        data = QMimeData()
        data.setText(self.password.text())
        data.setData("x-kde-passwordManagerHint", b"secret")        # so the clipboard's history doesn't keep it
        QApplication.clipboard().setMimeData(data)
        self.copy.setText(_("Copied"))
