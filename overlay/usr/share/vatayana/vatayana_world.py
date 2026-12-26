"""The world behind Vatayana's own apps: the one on the taskbar, with golden clouds, green peaks and planets.

Each app looks at a place of its own. Its name stands on the picture, and everything to read stands on calm ground below.
tools/make-taskbar.cpp paints the pictures in world/, one by day and one by night. The colours are in vatayana_colours.py.
"""
from pathlib import Path
from types import SimpleNamespace

from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QLinearGradient, QPainter, QPalette, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QFocusFrame, QHBoxLayout, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from vatayana_colours import ACCENT, DAY, HAZE, MIXED, NIGHT, ROUND, SCHEMES, SIDE, WIDEST, contrast

WORLD = Path("/usr/share/vatayana/world")
BAND, LOW, SHORT = 104, 64, 480     # how high the picture is that nothing covers, and in a window that's shorter than the last one
# Each app's picture, and where it looks, from the left end of the panorama (0) to the right (1).
# The planets are at .112, .335, .664 and .905, the sun and the moon at .5.
PLACES = {
    "vatayana-email": ("internet-mail", .055), "vatayana-backup": ("vatayana-backup", .1), "vatayana-from-windows": ("vatayana-windows", .17),
    "vatayana-local-office": ("vatayana-word", .205), "vatayana-sign-in": ("vatayana-sign-in", .275), "vatayana-languages": ("preferences-desktop-locale", .31),
    "vatayana-teach-key": ("preferences-desktop-keyboard-shortcut", .43), "vatayana-welcome": ("vatayana-welcome", .48),
    "vatayana-graphics": ("preferences-desktop-effects", .57), "vatayana-copy-text": ("vatayana-copy-text", .37),
    "vatayana-calculator": ("accessories-calculator", .655),
    "vatayana-updates": ("vatayana-updates", .64), "vatayana-onedrive-folder": ("vatayana-onedrive", .77), "vatayana-manual": ("vatayana-manual", .81),
    "vatayana-network": ("vatayana-network", .84), "vatayana-encryption": ("security-high", .885)}
GOLD = {False: QColor(DAY["gold"]), True: QColor(NIGHT["gold"])}
ROLE, GROUP = QPalette.ColorRole, QPalette.ColorGroup
kept, made = {}, {}


def mix(a, b, share):
    return QColor(*(round(x * (1 - share) + y * share) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))


def colours():
    """The colours to use now, by their names in vatayana_colours.py. Someone who has chosen another colour scheme sees that one."""
    theirs = QGuiApplication.palette()
    window, accent = theirs.color(GROUP.Active, ROLE.Window), theirs.color(GROUP.Active, ROLE.Highlight)
    if (window.rgb(), accent.rgb()) in made:
        return made[window.rgb(), accent.rgb()]
    night, ours = window.lightness() < 128, window.getRgb()[:3] in SCHEMES
    c = SimpleNamespace(night=night, ours=ours, **{name: QColor(value) for name, value in (NIGHT if night else DAY).items()})
    if not ours:
        c.ground, c.card, c.ink, c.face = (theirs.color(GROUP.Active, x) for x in (ROLE.Window, ROLE.Base, ROLE.WindowText, ROLE.Button))
        c.quiet, c.edge, c.rim, c.pale = mix(c.ground, c.ink, .75), mix(c.ground, c.ink, .55), mix(c.ground, c.ink, .25), mix(c.card, accent, .2)
    if not ours or accent.getRgb()[:3] not in {ACCENT, *MIXED}:
        c.main = accent
        for _step in range(20):         # one that's hardly seen here comes nearer to the words' colour
            if contrast(c.main.getRgb()[:3], c.card.getRgb()[:3]) < 3:
                c.main = mix(c.main, c.ink, .1)
        c.on = max((QColor("white"), QColor("black")), key=lambda x: contrast(x.getRgb()[:3], c.main.getRgb()[:3]))
        c.over = mix(c.main, c.ink, .12) if c.on.lightness() > 128 and not night else mix(c.main, QColor("white"), .15) if c.on.lightness() < 128 else mix(c.main, QColor("black"), .12)
        c.pale = mix(c.card, c.main, .2)
    made[window.rgb(), accent.rgb()] = c
    return c


def tint(widget):
    """Gives a window's page, and everything in it, these colours. Again when they've changed."""
    c = colours()
    if getattr(widget, "tinted", None) is c:
        return
    if not getattr(tint, "watches", False):
        tint.watches = True
        QApplication.instance().focusChanged.connect(without_second_ring)
    widget.tinted, new = c, QPalette()
    if c.ours:
        for role, colour in ((ROLE.Window, c.ground), (ROLE.WindowText, c.ink), (ROLE.Base, c.card), (ROLE.AlternateBase, c.ground), (ROLE.Text, c.ink),
                             (ROLE.Button, c.face), (ROLE.ButtonText, c.ink), (ROLE.Highlight, c.main), (ROLE.HighlightedText, c.on),
                             (ROLE.PlaceholderText, c.quiet), (ROLE.Link, c.blue), (ROLE.Mid, mix(c.rim, c.edge, .5))):
            new.setColor(role, colour)
        for role in (ROLE.WindowText, ROLE.Text, ROLE.ButtonText):
            new.setColor(GROUP.Disabled, role, mix(c.card, c.ink, .5))
        new.setColor(GROUP.Inactive, ROLE.Highlight, c.pale)
        new.setColor(GROUP.Inactive, ROLE.HighlightedText, c.ink)
    widget.setPalette(new)


def dark(_widget=None):
    return colours().night


def app_of(widget):
    """The app's name and its whole window. Inside Settings, that's a part of a bigger one."""
    whole, name = widget, QGuiApplication.desktopFileName()
    while whole.parentWidget() and not whole.isWindow():
        own = type(whole).__module__.replace("_", "-")
        if own in PLACES:
            return own, whole
        whole = whole.parentWidget()
    own = type(whole).__module__.replace("_", "-")
    return own if own in PLACES else name, whole


def picture(night):
    if night not in kept:
        kept.clear()                # only one is ever needed at a time
        kept[night] = QPixmap(str(WORLD / ("night.jpg" if night else "day.jpg")))
    return kept[night]


def by_keys(widget):
    """Whether the keyboard is on it, and got there by keys. After a click nobody needs a ring around the button."""
    return widget.hasFocus() and widget.window().testAttribute(Qt.WidgetAttribute.WA_KeyboardFocusChange)


def without_second_ring(_before, now):
    """KDE draws a frame around whatever the keyboard is on. These have a clearer one of their own."""
    if getattr(now, "own_ring", False):
        for frame in now.window().findChildren(QFocusFrame):
            frame.setWidget(None)


def paint_world(widget, p, band=BAND):
    """The picture from the top. Below the band it fades into the ground."""
    tint(widget)
    c = colours()
    p.fillRect(widget.rect(), c.ground)
    photo = picture(c.night)
    if photo.isNull():
        return
    name, whole = app_of(widget)
    wide, top = whole.width(), 5                            # without the taskbar's edge of light
    scale = max(1, wide / photo.width())
    left = PLACES.get(name, ("", .5))[1] * photo.width() - wide / scale / 2
    left = max(0, min(left, photo.width() - wide / scale)) + widget.mapTo(whole, QPoint(0, 0)).x() / scale
    height = round((photo.height() - top) * scale)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.drawPixmap(QRectF(0, 0, widget.width(), height), photo, QRectF(left, top, widget.width() / scale, photo.height() - top))
    veil = QLinearGradient(0, band, 0, max(height, band + 1))
    for at, much, colour in ((0, .91, mix(c.ground, c.haze, .75)), (.35, .955, mix(c.ground, c.haze, .2)), (1, 1, c.ground)):
        shade = QColor(colour)
        shade.setAlphaF(much)
        veil.setColorAt(at, shade)
    p.fillRect(QRect(0, band, widget.width(), widget.height() - band), veil)
    if band:                        # a fine golden line under it
        p.fillRect(QRect(0, band - 2, widget.width(), 2), c.gold)


def margin(width):
    """The room at each side of a page. In a wide window, its lines don't get too long to read."""
    return max(SIDE if width > 480 else 16, (width - WIDEST) // 2)


SIGNS = {"good": ((-.42, .02), (-.12, .32), (.44, -.3)), "bad": ((-.3, -.3), (.3, .3), None, (.3, -.3), (-.3, .3)),
         "warn": ((0, -.46), (0, .1), None, (0, .42), (0, .425)), "busy": ((-.42, 0), (-.415, 0), None, (0, 0), (.005, 0), None, (.42, 0), (.425, 0))}


def sign(p, box, state):
    """A round sign: good, bad, warn or busy. Anything else is an empty ring. Its shape says the same as its colour."""
    c = colours()
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if state not in SIGNS:
        p.setPen(QPen(c.edge, max(1.5, box.width() * .08)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(box.adjusted(1.5, 1.5, -1.5, -1.5))
        p.restore()
        return
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(getattr(c, "teal" if state == "busy" else state))
    p.drawEllipse(box)
    p.setPen(QPen(c.sign, box.width() * .125, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    middle, half, line = box.center(), box.width() / 2, []
    for point in (*SIGNS[state], None):
        if point:
            line.append(QPointF(middle.x() + point[0] * half, middle.y() + point[1] * half))
        else:
            p.drawPolyline(line)
            line = []
    p.restore()


class Picture(QWidget):
    """An icon that follows light and dark, with a sign in its corner if there's something to say about it."""

    def __init__(self, icon="", size=40, state=""):
        super().__init__()
        self.icon, self.state = icon, state
        self.setFixedSize(size, size)

    def show_state(self, state):
        if state != self.state:
            self.state = state
            self.update()

    def paintEvent(self, _event):
        p, wide = QPainter(self), self.width()
        QIcon.fromTheme(self.icon).paint(p, self.rect())
        if self.state:
            size = max(18, wide * .42)
            corner = QRectF(wide - size, wide - size, size, size)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(colours().card)
            p.drawEllipse(corner)
            sign(p, corner.adjusted(2, 2, -2, -2), self.state)


class Band(QWidget):
    """The app's picture and what its page is about, on the part of the world that nothing covers."""

    def __init__(self, title, about=None):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        line, texts = QHBoxLayout(self), QVBoxLayout()
        line.setSpacing(16)
        texts.setSpacing(2)
        self.picture, self.title, self.about = Picture(size=56), title, about
        self.use(BAND)
        texts.addStretch()
        for label in (title, about):
            if label:
                texts.addWidget(label)
        texts.addStretch()
        line.addWidget(self.picture)
        line.addLayout(texts, 1)

    def use(self, height):
        self.setFixedHeight(height)
        self.picture.setFixedSize(*[56 if height == BAND else 40] * 2)
        if self.about:
            self.about.setVisible(height == BAND)

    def resizeEvent(self, _event):
        side = margin(self.width())
        self.layout().setContentsMargins(side, 8, side, 10)

    def showEvent(self, _event):
        self.picture.icon = PLACES.get(app_of(self)[0], ("vatayana-start", 0))[0]
        self.picture.setVisible(not QIcon.fromTheme(self.picture.icon).isNull())

    def paintEvent(self, _event):
        # Haze behind the words, as far as they reach, so they can be read on every part of the picture. Further right it clears up.
        p, c = QPainter(self), colours()
        left = self.title.x()
        end = max(left + label.fontMetrics().horizontalAdvance(label.text()) for label in (self.title, self.about) if label)
        end = min(end, self.width()) + 12
        shade = QLinearGradient(0, 0, end + 240, 0)
        for at, much in ((0, HAZE), (end / (end + 240), HAZE), (1, 0)):
            haze = QColor(c.haze)
            haze.setAlphaF(much)
            shade.setColorAt(at, haze)
        p.fillRect(self.rect().adjusted(0, 0, 0, -2), shade)


class Scene(QWidget):
    """A page in front of the world."""

    def __init__(self, band=BAND):
        super().__init__()
        self.band = band
        tint(self)

    def resizeEvent(self, event):
        # On a small screen, the picture leaves more room for the rest.
        fits = LOW if self.height() < SHORT else BAND
        if self.band and self.band != fits:
            self.band = fits
            for picture in self.findChildren(Band):
                picture.use(fits)
        super().resizeEvent(event)

    def paintEvent(self, _event):
        paint_world(self, QPainter(self), self.band)


def glass(widget, p, radius=ROUND, edge=None, face=None):
    """A card with a soft shadow and a fine edge, or an edge (a pen) or a face of another colour."""
    c, whole = colours(), QRectF(widget.rect()).adjusted(2, 1, -2, -3)
    p.setPen(Qt.PenStyle.NoPen)
    for far, much in ((2, 7), (1, 12)):
        p.setBrush(QColor(0, 0, 0, much * 4) if c.night else QColor(20, 50, 110, much))
        p.drawRoundedRect(whole.adjusted(-far, 0, far, far + 1), radius + far, radius + far)
    p.setPen(edge or QPen(c.rim, 1))
    p.setBrush(face or c.card)
    p.drawRoundedRect(whole.adjusted(.5, .5, -.5, -.5), radius, radius)


def clear(area):
    """A scrolling area that lets the world be seen behind it."""
    area.setAutoFillBackground(False)
    area.viewport().setAutoFillBackground(False)
    if isinstance(area, QScrollArea) and area.widget():
        area.widget().setAutoFillBackground(False)
    # KDE's style paints behind the scroll bar with whatever colour this role has.
    through, view = QPalette(), area.viewport()
    through.setColor(ROLE.Midlight, QColor(0, 0, 0, 0))
    view.setPalette(through)
    view.setBackgroundRole(ROLE.Midlight)
