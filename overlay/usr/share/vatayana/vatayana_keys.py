"""What the calculator's parts share: its keys, the lines to type in, and how numbers and colours are chosen."""

from PyQt6.QtCore import QLocale, QRectF, QSettings, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QKeySequence, QLinearGradient, QPainter, QPalette, QPen
from PyQt6.QtWidgets import QAbstractButton, QGridLayout, QHBoxLayout, QLineEdit, QSizePolicy, QWidget

import vatayana_calculator as sums
from vatayana_ui import _
from vatayana_world import GOLD

WIDE = 640                      # from here on, there's a place beside the keys

# What a screen reader says for each key, and what's shown when the pointer rests on it.
NAMES = {
    "MC": "Clear the memory", "MR": "Take the number from the memory", "M+": "Add to the memory", "M−": "Take away from the memory", "MS": "Keep in the memory",
    "%": "Per cent", "CE": "Clear this number", "C": "Clear everything", "⌫": "Delete the last digit", "1/x": "One divided by it", "⁻¹": "One divided by it",
    "²": "Square", "³": "Cube", "√": "Square root", "∛": "Cube root", "÷": "Divide", "×": "Multiply", "−": "Minus", "+": "Plus", "±": "Change the sign",
    ".": "Decimal point", ",": "Decimal point", "=": "Equals", "π": "Pi", "e": "Euler's number", " mod ": "What's left after dividing",
    " MOD ": "What's left after dividing", "F-E": "Show numbers with powers of ten", "2nd": "More functions", "sin": "Sine", "cos": "Cosine", "tan": "Tangent",
    "asin": "Inverse sine", "acos": "Inverse cosine", "atan": "Inverse tangent", "|x|": "Without its minus sign", "E": "Times ten to the power of",
    "(": "Open bracket", ")": "Close bracket", "!": "Factorial", "^": "To the power of", "root": "Another root", "10ˣ": "Ten to the power of",
    "2ˣ": "Two to the power of", "eˣ": "e to the power of", "log": "Logarithm", "log₂": "Logarithm to base 2", "ln": "Natural logarithm", " LSH ": "Move left",
    " RSH ": "Move right", "in": "Zoom in", "out": "Zoom out", "fit": "Fit the height to the curves", "home": "Back to the start"}


def style():
    """How this person's language writes numbers."""
    here = QLocale()
    point = here.decimalPoint() if here.decimalPoint() in (".", ",") else "."
    group = here.groupSeparator()
    if group == point or not group or group in ".," and group == point:
        group = "." if point == "," else ","
    return sums.Style(point, group, 5 if here.name() in ("es_ES", "pl_PL") else 4)


def tell(problem):
    return _(problem.what).format(**problem.facts)


def blend(a, b, share):
    return QColor(*(round(x * (1 - share) + y * share) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))


def settings():
    return QSettings("vatayana", "calculator")


def chosen(key, among, otherwise):
    """A setting, if it still makes sense."""
    value = settings().value(key)
    return value if value in among else otherwise


def quiet(label):
    """Less important words, in a softer colour that follows light and dark."""
    label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
    return label


class Key(QAbstractButton):
    """A key of the calculator. It draws itself, so it follows light, dark and accent colours as they change."""

    def __init__(self, text, name, kind="number", size=13):
        super().__init__()
        self.kind = kind
        self.setText(text)
        self.setAccessibleName(name)
        if name != text:
            self.setToolTip(name)
        font = self.font()
        font.setPointSizeF(size)
        if kind == "number":
            font.setWeight(QFont.Weight.DemiBold)
        self.setFont(font)
        # A click leaves the cursor where it was. The Tab key does come here.
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding if kind != "small" else QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        measure = self.fontMetrics()
        return QSize(max(30, measure.horizontalAdvance(self.text()) + 14), measure.height() + (12 if self.kind == "small" else 14))

    def minimumSizeHint(self):
        return self.sizeHint()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):       # always means =
            event.ignore()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        colour = self.palette().color
        # The ordinary ink, also for a key that's off: it's made fainter below, and twice would hide it in dark colours.
        ink, ground = self.palette().color(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText), colour(QPalette.ColorRole.Window)
        main = self.kind == "main" or self.isChecked()
        face = colour(QPalette.ColorRole.Highlight) if main else {
            "number": blend(ground, colour(QPalette.ColorRole.Base), 1) if ground.lightness() > 127 else blend(ground, ink, .13),
            "small": QColor(0, 0, 0, 0), "sky": QColor(24, 12, 4, 120)}.get(self.kind, blend(ground, ink, .055))
        if self.kind == "sky":              # it stands on the picture
            ground, ink = QColor(60, 34, 14), QColor("white")
        elif face.alpha() == 0 and (self.isDown() or self.underMouse()):
            face = ground
        if self.isDown():
            face = blend(face, ink, .16)
        elif self.underMouse() and self.isEnabled():
            face = blend(face, ink, .08)
        box = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        gold, light = QColor(GOLD[ground.lightness() < 128]), QLinearGradient(box.topLeft(), box.bottomLeft())
        gold.setAlpha(80 if self.kind == "number" else 150 if self.kind == "sky" else 50)
        if self.kind in ("small", "sky"):
            light.setColorAt(0, face)
        else:                               # rounded a little, with light from above
            light.setColorAt(0, blend(face, QColor("white"), .16 if main else .05))
            box.adjust(0, 0, 0, -1)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(50, 25, 0, 26 if ground.lightness() > 127 else 90))
            p.drawRoundedRect(box.translated(0, 1), 6, 6)
        light.setColorAt(1, face)
        p.setPen(QPen(gold, 1) if self.kind != "small" and not main else Qt.PenStyle.NoPen)
        p.setBrush(light)
        p.drawRoundedRect(box, 6, 6)
        if self.hasFocus():
            p.setPen(QPen(ink if main else colour(QPalette.ColorRole.Highlight), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(box.adjusted(1, 1, -1, -1), 4, 4)
        p.setPen(colour(QPalette.ColorRole.HighlightedText) if main else ink if self.isEnabled() else blend(ground, ink, .4))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())


def see_through(field):
    """No box around it, in any colour scheme."""
    colours = field.palette()
    colours.setColor(QPalette.ColorRole.Base, QColor(0, 0, 0, 0))
    field.setPalette(colours)
    field.setAutoFillBackground(False)


class Typed(QLineEdit):
    """A line to type a sum in. Enter works it out, and Escape clears it."""
    equals, cleared, begins = pyqtSignal(), pyqtSignal(), pyqtSignal(str)
    PRETTY = str.maketrans("*/-", "×÷−")

    def __init__(self, name, size=14, frame=False):
        super().__init__(frame=frame, maxLength=sums.LONGEST)
        self.setAccessibleName(name)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        font = self.font()
        font.setPointSizeF(size)
        self.setFont(font)
        self.textEdited.connect(self.tidy)
        if not frame:
            see_through(self)

    def tidy(self, text):
        better = text.translate(self.PRETTY)
        if better != text:
            at = self.cursorPosition()
            self.setText(better)
            self.setCursorPosition(at)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) or event.text() == "=":
            self.equals.emit()
        elif event.key() == Qt.Key.Key_Escape:
            self.cleared.emit()
        elif event.matches(QKeySequence.StandardKey.Copy) and not self.hasSelectedText():
            event.ignore()
        else:
            if event.text().isprintable() and event.text():
                self.begins.emit(event.text())
            super().keyPressEvent(event)


class Pad(QWidget):
    """Rows of keys. Each key is (what's on it, what it does, how it looks)."""

    def __init__(self, rows, press, size=13):
        super().__init__()
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(3)
        self.keys = {}
        for r, line in enumerate(rows):
            grid.setRowStretch(r, 1)
            for c, (text, what, kind) in enumerate(line):
                grid.setColumnStretch(c, 1)
                key = Key(text, _(NAMES[what]) if what in NAMES else text, kind, size)
                key.clicked.connect(lambda _on, what=what: press(what))
                grid.addWidget(key, r, c)
                self.keys[what] = key


def small_row(*items, press):
    line = QHBoxLayout()
    line.setSpacing(2)
    keys = {}
    for text, what in items:
        key = keys[what] = Key(text, _(NAMES[what]) if what in NAMES else text, "small", 10)
        key.clicked.connect(lambda _on, what=what: press(what))
        line.addWidget(key)
    return line, keys


def numbers(*line):
    return [(d, d, "number") for d in line]
