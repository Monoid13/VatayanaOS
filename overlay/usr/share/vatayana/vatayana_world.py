"""The world behind Vatayana's own apps: the one on the taskbar, with golden clouds, green peaks and planets.

Each app looks at a place of its own. Its name stands on the picture, and everything to read stands on calm ground below.
tools/make-taskbar.cpp paints the pictures in world/, one by day and one by night.
"""
from pathlib import Path

from PyQt6.QtCore import QPoint, QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QLinearGradient, QPainter, QPalette, QPen, QPixmap
from PyQt6.QtWidgets import QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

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
GOLD = {False: QColor(176, 120, 24), True: QColor(217, 164, 65)}
kept = {}


def dark(widget):
    return widget.palette().color(QPalette.ColorRole.Window).lightness() < 128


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


def paint_world(widget, p, band=BAND):
    """The picture from the top. Below the band it fades into the window's colour."""
    night, base = dark(widget), widget.palette().color(QPalette.ColorRole.Window)
    p.fillRect(widget.rect(), base)
    photo = picture(night)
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
    for at, much in ((0, .85), (.45, .91), (1, 1)):
        shade = QColor(base)
        shade.setAlphaF(much)
        veil.setColorAt(at, shade)
    p.fillRect(QRect(0, band, widget.width(), widget.height() - band), veil)
    if band:                        # a fine golden line under it
        p.fillRect(QRect(0, band - 1, widget.width(), 1), GOLD[night])


def shadow(widget):
    """White words with a dark glow around them: they can be read on every part of the picture."""
    colours = widget.palette()
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text):
        colours.setColor(role, QColor("white"))
    widget.setPalette(colours)
    glow = QGraphicsDropShadowEffect(widget)
    glow.setBlurRadius(10)
    glow.setOffset(0, 1)
    glow.setColor(QColor(20, 8, 0, 235))
    widget.setGraphicsEffect(glow)


class Band(QWidget):
    """The app's picture and what its page is about, on the part of the world that nothing covers."""

    def __init__(self, title, about=None):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        line, texts = QHBoxLayout(self), QVBoxLayout()
        line.setContentsMargins(28, 8, 24, 10)
        line.setSpacing(16)
        texts.setSpacing(2)
        self.picture, self.about = QLabel(), about
        self.use(BAND)
        texts.addStretch()
        for label in (title, about):
            if label:
                shadow(label)
                texts.addWidget(label)
        texts.addStretch()
        line.addWidget(self.picture)
        line.addLayout(texts, 1)

    def use(self, height):
        self.setFixedHeight(height)
        self.picture.setFixedSize(*[56 if height == BAND else 40] * 2)
        if self.about:
            self.about.setVisible(height == BAND)
        if self.isVisible():
            self.show_icon()

    def showEvent(self, _event):
        self.show_icon()

    def show_icon(self):
        icon = QIcon.fromTheme(PLACES.get(app_of(self)[0], ("vatayana-start", 0))[0])
        self.picture.setPixmap(icon.pixmap(self.picture.width()))
        self.picture.setVisible(not icon.isNull())

    def paintEvent(self, _event):
        # A little darker behind the words, whatever the picture shows there
        p = QPainter(self)
        shade = QLinearGradient(0, 0, self.width() * .8, 0)
        shade.setColorAt(0, QColor(30, 12, 0, 150))
        shade.setColorAt(1, QColor(30, 12, 0, 0))
        p.fillRect(self.rect().adjusted(0, 0, 0, -1), shade)


class Scene(QWidget):
    """A page in front of the world."""

    def __init__(self, band=BAND):
        super().__init__()
        self.band = band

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


def glass(widget, p, radius=9, edge=None):
    """A card: nearly solid, with a soft shadow and a golden edge, or an edge of another colour."""
    night = dark(widget)
    whole = QRectF(widget.rect()).adjusted(2, 1, -2, -3)
    p.setPen(Qt.PenStyle.NoPen)
    for far, much in ((2, 10), (1, 16)):
        p.setBrush(QColor(60, 30, 0, much) if not night else QColor(0, 0, 0, much * 3))
        p.drawRoundedRect(whole.adjusted(-far, 0, far, far + 1), radius + far, radius + far)
    face = QColor(widget.palette().color(QPalette.ColorRole.Base))
    face.setAlpha(236)
    light = QLinearGradient(whole.topLeft(), whole.bottomLeft())
    light.setColorAt(0, face.lighter(108) if night else face)
    light.setColorAt(1, face)
    if not edge:
        edge = QColor(GOLD[night])
        edge.setAlpha(110 if night else 95)
        edge = QPen(edge, 1)
    p.setPen(edge)
    p.setBrush(light)
    p.drawRoundedRect(whole.adjusted(.5, .5, -.5, -.5), radius, radius)


def clear(area):
    """A scrolling area that lets the world be seen behind it."""
    area.setAutoFillBackground(False)
    area.viewport().setAutoFillBackground(False)
    if isinstance(area, QScrollArea) and area.widget():
        area.widget().setAutoFillBackground(False)
