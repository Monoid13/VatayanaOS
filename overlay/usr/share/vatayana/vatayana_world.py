"""The world behind Vatayana's own apps: the one on the taskbar, with golden clouds, green peaks and planets.

Each app looks at a place of its own. The painting fills the window. Its name stands on the sky, and everything to read on frosted
glass below: the painting still shines through, but blurred, so it doesn't disturb the words.
tools/make-scenes.py paints the pictures in world/: five by day, and the same five at night. The colours are in vatayana_colours.py.
"""
from pathlib import Path
from types import SimpleNamespace

from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QFocusFrame, QHBoxLayout, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from vatayana_colours import ACCENT, DAY, GLASS, HAZE, MIXED, NIGHT, ROUND, SCHEMES, SIDE, WIDEST, contrast

WORLD = Path("/usr/share/vatayana/world")
BAND, LOW, SHORT = 104, 64, 480     # how high the picture is that nothing covers, and in a window that's shorter than the last one
SKY = 140                           # how much of the painting is above the window's upper edge
# Each app's picture, which painting it has, and where in the window its planet, sun or moon stands, from left (0) to right (1).
# 1 is the golden planet with a ring, 2 a small moon, 3 the sun or the moon, 4 the big blue planet, 5 snowy peaks with a ringed blue planet.
PLACES = {
    "vatayana-email": ("internet-mail", 2, .7), "vatayana-backup": ("vatayana-backup", 1, .74), "vatayana-from-windows": ("vatayana-windows", 4, .84),
    "vatayana-local-office": ("vatayana-word", 5, .72), "vatayana-sign-in": ("vatayana-sign-in", 2, .8), "vatayana-languages": ("preferences-desktop-locale", 1, .84),
    "vatayana-teach-key": ("preferences-desktop-keyboard-shortcut", 2, .6), "vatayana-welcome": ("vatayana-welcome", 3, .8),
    "vatayana-graphics": ("preferences-desktop-effects", 1, .66), "vatayana-copy-text": ("vatayana-copy-text", 5, .8),
    "vatayana-calculator": ("accessories-calculator", 4, .5), "vatayana-notes": ("vatayana-notes", 5, .72), "org.kde.discover": ("plasmadiscover", 1, .82),
    "vatayana-updates": ("vatayana-updates", 4, .76), "vatayana-onedrive-folder": ("vatayana-onedrive", 3, .72), "vatayana-manual": ("vatayana-manual", 5, .8),
    "vatayana-network": ("vatayana-network", 5, .76), "vatayana-encryption": ("security-high", 5, .84)}
GOLD = {False: QColor(DAY["gold"]), True: QColor(NIGHT["gold"])}
ROLE, GROUP = QPalette.ColorRole, QPalette.ColorGroup
kept, made, shown = {}, {}, {}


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


def picture(night, number=3, frosted=False):
    if (night, number, frosted) not in kept:
        for old in [x for x in kept if x[2] == frosted]:        # only one of each is ever needed at a time
            del kept[old]
        kept[night, number, frosted] = QPixmap(str(WORLD / f"{'night' if night else 'day'}-{number}{'-glass' if frosted else ''}.jpg"))
    return kept[night, number, frosted]


def view(name, wide, high, dense, frosted):
    """The painting as this app sees it, in the size of its window: clear, or as through frosted glass. Kept until the size changes."""
    c = colours()
    key = (name, wide, high, dense, frosted, c.ground.rgb(), c.night)
    if key not in shown:
        for old in [x for x in shown if x[4] == frosted]:
            del shown[old]
        _icon, number, where = PLACES.get(name, ("", 3, .75))
        photo = picture(c.night, number, frosted)
        if photo.isNull():
            return photo
        full = photo.width() / 1920         # the frosted one has half the size
        scale = max(wide / 1920, high / (1200 - SKY), .5, min(1.15, where * wide / 960))
        across, down = wide / scale, high / scale
        left = max(0, min(960 - where * across, 1920 - across))
        part, size = QPixmap(round(wide * dense), round(high * dense)), QRectF(0, 0, round(wide * dense), round(high * dense))
        p = QPainter(part)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(size, photo, QRectF(left * full, SKY * full, across * full, down * full))
        if frosted and not c.ours:  # someone's own colour scheme: only a hint of the painting
            veil = QColor(c.ground)
            veil.setAlphaF(.94)
            p.fillRect(size, veil)
        p.end()
        part.setDevicePixelRatio(dense)
        shown[key] = part
    return shown[key]


def by_keys(widget):
    """Whether the keyboard is on it, and got there by keys. After a click nobody needs a ring around the button."""
    return widget.hasFocus() and widget.window().testAttribute(Qt.WidgetAttribute.WA_KeyboardFocusChange)


def without_second_ring(_before, now):
    """KDE draws a frame around whatever the keyboard is on. These have a clearer one of their own."""
    if getattr(now, "own_ring", False):
        for frame in now.window().findChildren(QFocusFrame):
            frame.setWidget(None)


def paint_world(widget, p, band=BAND, sheet=None):
    """The painting, and from below the band a sheet of frosted glass for the words, or only where `sheet` says."""
    tint(widget)
    c = colours()
    name, whole = app_of(widget)
    size, dense, corner = whole.size(), widget.devicePixelRatioF(), widget.mapTo(whole, QPoint(0, 0))
    clear_view = view(name, size.width(), size.height(), dense, False)
    if clear_view.isNull():
        p.fillRect(widget.rect(), c.ground)
        return
    p.drawPixmap(-corner, clear_view)
    around = QPainterPath()
    if sheet:
        around.addRoundedRect(QRectF(sheet), 12, 12)
    else:
        around.addRect(QRectF(0, band, widget.width(), widget.height() - band))
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setClipPath(around)
    p.drawPixmap(-corner, view(name, size.width(), size.height(), dense, True))
    p.setClipping(False)
    if sheet:                       # its edge catches the light
        light = QColor("#ffe9b8" if c.night else "#ffffff")
        light.setAlphaF(.30 if c.night else .85)
        p.setPen(QPen(light, 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(sheet).adjusted(.5, .5, -.5, -.5), 12, 12)
    p.restore()
    if band and not sheet:          # a fine golden line under the sky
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
        for at, much in ((0, HAZE[c.night]), (end / (end + 240), HAZE[c.night]), (1, 0)):
            haze = QColor(c.haze)
            haze.setAlphaF(much)
            shade.setColorAt(at, haze)
        p.fillRect(self.rect(), shade)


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

    def sheet(self):
        """Where the words are: as wide as the page, and down to where they end. Below that, the painting is clear."""
        edge = 10 if self.width() > 300 else 4
        full = QRect(edge, self.band + (4 if self.band else edge), self.width() - 2 * edge, self.height() - self.band - edge - (4 if self.band else edge))
        for area in self.findChildren(QScrollArea):
            inside = area.widget()
            if area.parent() is self and inside and inside.layout():
                ends = [x.geometry().bottom() for x in inside.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly) if x.isVisible()]
                if ends:
                    full.setBottom(min(full.bottom(), max(inside.mapTo(self, QPoint(0, max(ends))).y() + 16, full.top() + 60)))
        return full

    def paintEvent(self, _event):
        paint_world(self, QPainter(self), self.band, self.sheet())


def glass(widget, p, radius=ROUND, edge=None, face=None):
    """A card with a soft shadow and a fine edge, or an edge (a pen) or a face of another colour."""
    c, whole = colours(), QRectF(widget.rect()).adjusted(2, 1, -2, -3)
    p.setPen(Qt.PenStyle.NoPen)
    for far, much in ((2, 7), (1, 12)):
        p.setBrush(QColor(0, 0, 0, much * 4) if c.night else QColor(20, 50, 110, much))
        p.drawRoundedRect(whole.adjusted(-far, 0, far, far + 1), radius + far, radius + far)
    p.setPen(edge or QPen(c.rim, 1))
    face = QColor(face or c.card)
    if c.ours:                      # a little of the painting shines through
        face.setAlphaF(GLASS[c.night])
    p.setBrush(face)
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
