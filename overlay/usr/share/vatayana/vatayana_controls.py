"""Buttons, ticks, switches and the like, as Vatayana's own apps draw them: with edges that can be seen, and one clear main button on a page.

They're Qt's own, only drawn differently, so the keyboard and screen readers work as with any others.
"""
from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QFont, QIcon, QPainter, QPainterPath, QPalette, QPen
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QLayout, QLineEdit, QProgressBar, QPushButton, QRadioButton, QScrollBar, QSizePolicy, QStyle,
                             QStyledItemDelegate, QStyleOptionSlider)

from vatayana_world import by_keys, colours, glass, mix, tint

HIGH = 36           # buttons and boxes
WRAP = Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft


def ring(p, box, radius, colour):
    """Around what the keyboard is on."""
    p.setPen(QPen(colour, 2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(box, radius, radius)


def chevron(p, middle, colour, up=False):
    p.setPen(QPen(colour, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    way = -2.2 if up else 2.2
    p.drawPolyline([middle + QPointF(-4.5, -way), middle + QPointF(0, way), middle + QPointF(4.5, -way)])


class Button(QPushButton):
    """A calm button. With main, it's the one that most people want on this page."""
    own_ring = True                         # not KDE's as well

    def __init__(self, text="", main=False, icon=None):
        super().__init__(text)
        self.main = main
        if icon:
            self.setIcon(icon)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

    def set_main(self, main):
        if main != self.main:
            self.main = main
            self.updateGeometry()
            self.update()

    def letters(self):
        font = QFont(self.font())
        font.setWeight(QFont.Weight.DemiBold if self.main else QFont.Weight.Medium)
        return font

    def sizeHint(self):
        from PyQt6.QtGui import QFontMetrics
        measure = QFontMetrics(self.letters())
        wide = measure.size(Qt.TextFlag.TextShowMnemonic, self.text()).width() if self.text() else 0
        picture = 0 if self.icon().isNull() else self.iconSize().width()
        return QSize(max(HIGH, wide + picture + (8 if wide and picture else 0) + (38 if wide else 14)), max(HIGH, measure.height() + 16))

    def minimumSizeHint(self):
        return self.sizeHint()

    def paintEvent(self, _event):
        p, c, on = QPainter(self), colours(), self.isEnabled()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box, over = QRectF(self.rect()).adjusted(2.5, 2.5, -2.5, -2.5), self.underMouse() and on
        if self.main and on:
            face, edge, ink = c.over if over else c.main, None, c.on
            if self.isDown():
                face = mix(c.main, c.card, .2)
        else:
            face, edge, ink = c.pale if over else c.face, c.edge, c.ink
            if self.isDown():
                face = mix(c.pale, c.ink, .1)
            if not on:
                face, edge, ink = mix(c.card, c.ground, .5), c.rim, mix(c.card, c.ink, .5)
        p.setPen(QPen(edge, 1) if edge else Qt.PenStyle.NoPen)
        p.setBrush(face)
        p.drawRoundedRect(box, 6, 6)
        if by_keys(self):
            ring(p, QRectF(self.rect()).adjusted(1, 1, -1, -1), 7.5, c.ink if self.main else c.main)
        font, text = self.letters(), self.text()
        p.setFont(font)
        measure, picture = p.fontMetrics(), 0 if self.icon().isNull() else self.iconSize().width()
        wide = measure.size(Qt.TextFlag.TextShowMnemonic, text).width() if text else 0
        left = max(4, (self.width() - wide - picture - (8 if wide and picture else 0)) / 2)
        if picture:
            self.icon().paint(p, QRect(round(left), (self.height() - picture) // 2, picture, picture), Qt.AlignmentFlag.AlignCenter,
                              QIcon.Mode.Normal if on else QIcon.Mode.Disabled)
            left += picture + 8
        p.setPen(ink)
        p.drawText(QRectF(left, 0, self.width() - left - 2, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextShowMnemonic, text)


class Arrow(Button):
    """A small button with an arrow up or down."""

    def __init__(self, up):
        super().__init__()
        self.up = up

    def paintEvent(self, event):
        super().paintEvent(event)
        p, c = QPainter(self), colours()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        chevron(p, QRectF(self.rect()).center(), c.ink if self.isEnabled() else mix(c.card, c.ink, .5), self.up)


class Tick:
    """What boxes to tick and round ones share: a sign, perhaps a picture, and words that go on in the next line."""
    own_ring = True
    SIZE, round = 20, False

    def prepare(self):
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        rule = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        rule.setHeightForWidth(True)
        self.setSizePolicy(rule)

    def before(self):
        """How much room there is before the words."""
        return self.SIZE + 14 + (0 if self.icon().isNull() else self.iconSize().width() + 8)

    def shown(self):
        return self.text().replace("&&", "&")

    def heightForWidth(self, wide):
        words = self.fontMetrics().boundingRect(QRect(0, 0, max(40, wide - self.before() - 4), 10000), WRAP, self.shown())
        return max(30, words.height() + 10, 0 if self.icon().isNull() else self.iconSize().height() + 6)

    def sizeHint(self):
        wide = self.before() + self.fontMetrics().size(0, self.shown()).width() + 8
        return QSize(wide, self.heightForWidth(wide))

    def minimumSizeHint(self):
        return QSize(min(self.sizeHint().width(), 200), 30)

    def hitButton(self, place):
        return self.rect().contains(place)

    def paintEvent(self, _event):
        p, c, on = QPainter(self), colours(), self.isEnabled()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(3, (self.height() - self.SIZE) / 2, self.SIZE, self.SIZE).adjusted(.75, .75, -.75, -.75)
        radius = box.width() / 2 if self.round else 4.5
        if self.isChecked():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush((c.over if self.underMouse() else c.main) if on else mix(c.card, c.ink, .4))
            p.drawRoundedRect(box, radius, radius)
            if self.round:
                p.setBrush(c.on if on else c.card)
                p.drawEllipse(box.center(), 4, 4)
            else:
                p.setPen(QPen(c.on if on else c.card, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolyline([box.center() + QPointF(x, y) for x, y in ((-4.4, .2), (-1.2, 3.4), (4.6, -3))])
        else:
            p.setPen(QPen(c.edge if on else c.rim, 1.5))
            p.setBrush(c.pale if self.underMouse() and on else c.card)
            p.drawRoundedRect(box, radius, radius)
        if by_keys(self):
            ring(p, box.adjusted(-2.5, -2.5, 2.5, 2.5), radius + 2, c.main)
        if not self.icon().isNull():
            size = self.iconSize()
            self.icon().paint(p, QRect(self.SIZE + 11, (self.height() - size.height()) // 2, size.width(), size.height()))
        p.setPen(c.ink if on else mix(c.card, c.ink, .5))
        p.drawText(self.rect().adjusted(self.before(), 0, -2, 0), WRAP, self.shown())


class Check(Tick, QCheckBox):
    def __init__(self, text=""):
        super().__init__(text)
        self.prepare()


class Radio(Tick, QRadioButton):
    round = True

    def __init__(self, text=""):
        super().__init__(text)
        self.prepare()


class Switch(Tick, QCheckBox):
    """A setting that's on or off: a card with its words on the left and a switch on the right. All of it can be pressed."""

    def __init__(self, text=""):
        super().__init__(text)
        self.prepare()

    def heightForWidth(self, wide):
        return max(56, self.fontMetrics().boundingRect(QRect(0, 0, max(40, wide - 100), 10000), WRAP, self.shown()).height() + 30)

    def sizeHint(self):
        wide = self.fontMetrics().size(0, self.shown()).width() + 104
        return QSize(wide, self.heightForWidth(wide))

    def paintEvent(self, _event):
        p, c, on = QPainter(self), colours(), self.isEnabled()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        glass(self, p, face=mix(c.card, c.pale, .45) if self.underMouse() and on else None)
        self.track(p, c, on, QRectF(self.width() - 64, (self.height() - 24) / 2, 44, 22))
        if by_keys(self):
            ring(p, QRectF(self.rect()).adjusted(3, 2, -3, -4), 7, c.main)
        p.setPen(c.ink if on else mix(c.card, c.ink, .5))
        p.drawText(self.rect().adjusted(18, 0, -82, -2), WRAP, self.shown())

    def track(self, p, c, on, box):
        track = box.adjusted(1, 1, -1, -1)
        if self.isChecked():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.main if on else mix(c.card, c.ink, .35))
        else:
            p.setPen(QPen(c.edge if on else c.rim, 1.5))
            p.setBrush(c.card)
        p.drawRoundedRect(track, 10, 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush((c.on if on else c.card) if self.isChecked() else c.edge if on else c.rim)
        p.drawEllipse(QPointF(track.right() - 10 if self.isChecked() else track.left() + 10, track.center().y()), 6.5, 6.5)


class Toggle(Switch):
    """Only the switch, for a card that has words of its own."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(54, 32)

    def paintEvent(self, _event):
        p, c = QPainter(self), colours()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.track(p, c, self.isEnabled(), QRectF(5, 5, 44, 22))
        if by_keys(self):
            ring(p, QRectF(1.5, 1.5, 51, 29), 14, c.main)


def field(widget, p, c):
    """A box to type or choose in."""
    box, on = QRectF(widget.rect()).adjusted(1, 1, -1, -1), widget.isEnabled()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(c.main, 2) if widget.hasFocus() else QPen(c.edge if on else c.rim, 1))
    p.setBrush(c.card if on else mix(c.card, c.ground, .5))
    p.drawRoundedRect(box if widget.hasFocus() else box.adjusted(.5, .5, -.5, -.5), 6, 6)


class Line(QLineEdit):
    def __init__(self, *text, **more):
        super().__init__(*text, **more)
        self.setFrame(False)
        self.setMinimumHeight(HIGH)
        self.setTextMargins(9, 0, 5, 0)
        clear = QPalette()
        nothing = clear.color(QPalette.ColorRole.Base)
        nothing.setAlpha(0)
        clear.setColor(QPalette.ColorRole.Base, nothing)
        self.setPalette(clear)

    def paintEvent(self, event):
        p = QPainter(self)
        field(self, p, colours())
        p.end()
        super().paintEvent(event)


class Choice(QComboBox):
    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def sizeHint(self):
        measure = self.fontMetrics()
        return QSize(max([90, *(measure.horizontalAdvance(self.itemText(i)) + 48 for i in range(self.count()))]), max(HIGH, measure.height() + 16))

    def minimumSizeHint(self):
        return QSize(min(130, self.sizeHint().width()), self.sizeHint().height())

    def showPopup(self):
        if not isinstance(self.view().itemDelegate(), Entry):       # only for those who open it
            self.setItemDelegate(Entry(self))
        tint(self.view())
        super().showPopup()

    def paintEvent(self, _event):
        p, c = QPainter(self), colours()
        field(self, p, c)
        ink = c.ink if self.isEnabled() else mix(c.card, c.ink, .5)
        chevron(p, QPointF(self.width() - 17, self.height() / 2), ink)
        p.setPen(ink)
        room = self.rect().adjusted(12, 0, -30, 0)
        p.drawText(room, Qt.AlignmentFlag.AlignVCenter, p.fontMetrics().elidedText(self.currentText(), Qt.TextElideMode.ElideRight, room.width()))


class Bar(QProgressBar):
    """How far something is. Without an end in sight, a piece of it goes along."""
    own_ring = True

    def __init__(self, maximum=100):
        super().__init__(maximum=maximum)
        self.step, self.clock = 0, 0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        return QSize(160, self.fontMetrics().height() + 8)

    minimumSizeHint = sizeHint

    def busy(self):
        return self.maximum() == self.minimum()

    def hideEvent(self, _event):
        if self.clock:
            self.killTimer(self.clock)
            self.clock = 0

    def timerEvent(self, _event):
        self.step += 1
        self.update()

    def paintEvent(self, _event):
        p, c = QPainter(self), colours()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        busy, words = self.busy(), "" if self.busy() else self.text()
        moves = busy and self.style().styleHint(QStyle.StyleHint.SH_Widget_Animate, None, self)
        if moves and not self.clock:
            self.clock = self.startTimer(40)
        elif not busy and self.clock:
            self.killTimer(self.clock)
            self.clock = 0
        track = QRectF(1, self.height() / 2 - 4, self.width() - 2 - (p.fontMetrics().horizontalAdvance("100 %") + 12 if words else 0), 8)
        whole = QPainterPath()
        whole.addRoundedRect(track, 4, 4)
        p.fillPath(whole, c.card)
        p.setClipPath(whole)
        if busy:
            long = track.width() * .3
            left = track.left() - long + (self.step * 6 % int(track.width() + long)) if moves else track.center().x() - long / 2
            part = QRectF(left, track.top(), long, 8)
        else:
            part = QRectF(track.left(), track.top(), track.width() * (self.value() - self.minimum()) / (self.maximum() - self.minimum()), 8)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c.main)
        p.drawRoundedRect(part, 4, 4)
        p.setClipping(False)
        p.setPen(QPen(c.edge, 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(track.adjusted(.5, .5, -.5, -.5), 3.5, 3.5)
        if words:
            p.setPen(c.ink)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, words)


class Slider(QScrollBar):
    """The bar at the side of a page: narrow, without a line beside it. Or the one below it."""

    def __init__(self, direction=Qt.Orientation.Vertical):
        super().__init__(direction)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)        # what's behind it can be seen

    def sizeHint(self):
        return QSize(14, 60) if self.orientation() == Qt.Orientation.Vertical else QSize(60, 14)

    def paintEvent(self, _event):
        if self.maximum() == self.minimum():
            return
        p, c, what = QPainter(self), colours(), QStyleOptionSlider()
        self.initStyleOption(what)
        part = QRectF(self.style().subControlRect(QStyle.ComplexControl.CC_ScrollBar, what, QStyle.SubControl.SC_ScrollBarSlider, self))
        wide = 8 if self.underMouse() or self.isSliderDown() else 5
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c.quiet if wide == 8 else c.edge)
        if self.orientation() == Qt.Orientation.Vertical:
            p.drawRoundedRect(QRectF(self.width() - wide - 3, part.top() + 3, wide, part.height() - 6), wide / 2, wide / 2)
        else:
            p.drawRoundedRect(QRectF(part.left() + 3, self.height() - wide - 3, part.width() - 6, wide), wide / 2, wide / 2)


class Entry(QStyledItemDelegate):
    """A line in a list to choose from: a pale card with a mark at its left, so its words and its icon stay as they are."""

    def paint(self, p, option, index):
        c, state = colours(), option.state
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box, chosen = QRectF(option.rect).adjusted(3, 1, -3, -1), bool(state & QStyle.StateFlag.State_Selected)
        can = index.flags() & Qt.ItemFlag.ItemIsEnabled
        if chosen or (state & QStyle.StateFlag.State_MouseOver and can):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.pale if chosen else mix(c.card, c.pale, .5))
            p.drawRoundedRect(box, 6, 6)
        if chosen:
            high = min(18, box.height() - 8)
            p.setBrush(c.main)
            p.drawRoundedRect(QRectF(box.left(), box.center().y() - high / 2, 3.5, high), 1.75, 1.75)
        if state & QStyle.StateFlag.State_HasFocus and state & QStyle.StateFlag.State_KeyboardFocusChange:
            ring(p, box.adjusted(1, 1, -1, -1), 5, c.main)
        left, icon = option.rect.left() + 14, index.data(Qt.ItemDataRole.DecorationRole)
        if icon:
            size = option.decorationSize.width()
            icon.paint(p, QRect(left, option.rect.center().y() - size // 2 + 1, size, size))
            left += size + 12
        font = index.data(Qt.ItemDataRole.FontRole)
        if font:
            p.setFont(font)
        ink = index.data(Qt.ItemDataRole.ForegroundRole)
        p.setPen(ink.color() if ink else c.ink if can else c.quiet)
        p.drawText(QRect(left, option.rect.top(), option.rect.right() - left - 8, option.rect.height()), WRAP, index.data() or "")
        p.restore()

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        return QSize(size.width(), max(size.height(), 29))


class Flow(QLayout):
    """Things side by side, going on below where there's no more room."""

    def __init__(self, space=10):
        super().__init__()
        self.things = []
        self.setSpacing(space)

    def addItem(self, thing):
        self.things.append(thing)

    def count(self):
        return len(self.things)

    def itemAt(self, number):
        return self.things[number] if 0 <= number < len(self.things) else None

    def takeAt(self, number):
        return self.things.pop(number) if 0 <= number < len(self.things) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, wide):
        return self.place(QRect(0, 0, wide, 0), False)

    def setGeometry(self, room):
        super().setGeometry(room)
        self.place(room, True)

    def sizeHint(self):
        shown = [x.sizeHint() for x in self.things if not x.isEmpty()]
        edge = self.contentsMargins()
        return QSize(sum(x.width() + self.spacing() for x in shown) + edge.left() + edge.right(),
                     max([x.height() for x in shown], default=0) + (edge.top() + edge.bottom() if shown else 0))

    def minimumSize(self):
        shown = [x.minimumSize() for x in self.things if not x.isEmpty()]
        edge = self.contentsMargins()
        return QSize(max([x.width() for x in shown], default=0) + edge.left() + edge.right(),
                     max([x.height() for x in shown], default=0) + (edge.top() + edge.bottom() if shown else 0))

    def place(self, room, really):
        edge, lines, line, wide = self.contentsMargins(), [], [], 0
        width = room.width() - edge.left() - edge.right()
        for thing in self.things:
            if thing.isEmpty():
                continue
            size = thing.sizeHint().boundedTo(QSize(max(width, thing.minimumSize().width()), 1 << 20))
            if line and wide + size.width() > width:
                lines.append(line)
                line, wide = [], 0
            line.append((thing, size))
            wide += size.width() + self.spacing()
        lines += [line] if line else []
        if not lines:
            return 0
        y = room.y() + edge.top()
        for line in lines:
            high, x = max(size.height() for _thing, size in line), room.x() + edge.left()
            for thing, size in line:
                if really:
                    thing.setGeometry(QRect(QPoint(x, y + (high - size.height()) // 2), size))
                x += size.width() + self.spacing()
            y += high + self.spacing()
        return y - self.spacing() + edge.bottom() - room.y()
