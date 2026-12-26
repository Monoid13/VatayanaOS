"""The calculator's Graphing page: the list of lines with sliders and tables, and everything around the graph.

vatayana_graph.py understands the lines, and vatayana_plot.py draws them. The page for 3D shares the list.
"""
import json
import math
import re
import time
from decimal import Decimal
from pathlib import Path

from PyQt6.QtCore import QPoint, QRectF, QStandardPaths, Qt, QTimer
from PyQt6.QtGui import QAction, QColor, QIcon, QKeySequence, QPainter, QPalette, QPen, QPixmap, QShortcut
from PyQt6.QtWidgets import (QAbstractButton, QApplication, QBoxLayout, QCheckBox, QColorDialog, QComboBox, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu, QMessageBox,
                             QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSlider, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget)

import vatayana_calculator as sums
import vatayana_graph as graph
from vatayana_calculator import Problem
from vatayana_keys import WIDE, Key, Typed, quiet, settings, tell
from vatayana_plot import CURVES, Item, Plot, night, tint
from vatayana_ui import _, setting, words
from vatayana_world import clear, glass

MOST = 60                       # lines in one graph
BIGGEST = 2 * 1024 * 1024       # bytes in a file
COLOURS = ["Blue", "Orange", "Green", "Yellow", "Pink", "Dark green", "Violet", "Red", "Brown", "Grey"]
LINES = [("line", "Solid"), ("dashes", "Dashes"), ("dots", "Dots")]
WIDTHS = [(1.3, "Thin"), (2.0, "Normal"), (3.4, "Thick")]
FITS = [("", "No curve through them"), ("line", "Straight line"), ("parabola", "Parabola"), ("cubic", "Curve with x³"), ("fourth", "Curve with x⁴"), ("exponential", "Exponential curve"), ("power", "Power curve"),
        ("logarithm", "Logarithm"), ("sine", "Wave"), ("logistic", "S-shaped curve")]
# What the small keys type, how many letters back the cursor goes then, and what they're called
KEYS_ = [("x²", "²", 0, "Square"), ("xⁿ", "^", 0, "To the power of"), ("√", "√()", 1, "Square root"), ("π", "π", 0, "Pi"), ("θ", "θ", 0, "theta"), ("|x|", "||", 1, "Absolute value"), ("≤", " ≤ ", 0, "At most"), ("≥", " ≥ ", 0, "At least"),
         ("{ }", " {}", 1, "Only where this is true"), ("f′", "f'(x)", 0, "Derivative"), ("∫", "∫(; x=0…1)", 7, "Integral"), ("∑", "∑(; n=1…5)", 7, "Sum"), ("[ ]", "[]", 1, "List of numbers"), ("( , )", "(, )", 3, "Point"), ("…", "…", 0, "From here to there")]


def number_text(value, style, count=7):
    """A number to type, without groups of digits."""
    return sums.show(Decimal(repr(graph.neat(value))), style, count, groups=False)


def pi_text(value, style):
    """2π rather than 6.283185, where that's what it is."""
    share = value / math.pi
    for below in (1, 2, 3, 4, 6):
        if share and abs(share * below - round(share * below)) < 1e-9 and abs(share) < 1000:
            above = round(share * below)
            return ("−" if above < 0 else "") + ("" if abs(above) == 1 else str(abs(above))) + "π" + (f"÷{below}" if below > 1 else "")
    return number_text(value, style)


def usable(*values):
    """A file can hold anything: words, nan, or a number with 400 digits."""
    return all(isinstance(v, (int, float)) and abs(v) < 1e300 for v in values)


class Dot(QAbstractButton):
    """The colour of a line. Press it to hide what the line draws."""

    def __init__(self):
        super().__init__(checkable=True, checked=True)
        self.colour = 0
        self.setFixedSize(26, 28)
        self.setAccessibleName(_("Show this curve"))
        self.setToolTip(_("Show this curve"))

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        colour = tint(self.colour, night(self))
        p.setPen(QPen(self.palette().color(QPalette.ColorRole.WindowText) if self.hasFocus() else colour, 2))
        p.setBrush(colour if self.isChecked() else Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(5, 6, 16, 16))


class Text(Typed):
    """A line of the graph. Enter goes on with the next one, and words such as pi become signs."""
    SOON = [(re.compile(pattern), sign) for pattern, sign in ((r"<=$", "≤"), (r">=$", "≥"), (r"(?<![a-zA-Z])theta$", "θ"), (r"(?<![a-zA-Z])pi$", "π"), (r"sqrt$", "√"), (r"cbrt$", "∛"), (r"\.\.$", "…"), (r"infinity$", "∞"))]

    def __init__(self, name, row):
        super().__init__(name, 11.5)
        self.row = row
        self.setMaxLength(graph.LONGEST)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft)

    def tidy(self, text):
        at = self.cursorPosition()
        before, after = text[:at].translate(self.PRETTY), text[at:].translate(self.PRETTY)
        for pattern, sign in self.SOON:
            before = pattern.sub(sign, before)
        before = re.sub(r"(?<=[a-zA-Z])_(\d)$", lambda m: m[1].translate(graph.LOW), before)
        if before + after != text:
            self.setText(before + after)
            self.setCursorPosition(len(before))

    def keyPressEvent(self, event):
        page, key = self.row.page, event.key()
        if event.matches(QKeySequence.StandardKey.Undo):
            page.undo()
        elif event.matches(QKeySequence.StandardKey.Redo):
            page.redo()
        elif event.text() == "=":
            QLineEdit.keyPressEvent(self, event)
        elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down) and event.modifiers() & Qt.KeyboardModifier.AltModifier:
            page.shift(self.row, -1 if key == Qt.Key.Key_Up else 1)
        elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            page.beside(self.row, -1 if key == Qt.Key.Key_Up else 1)
        elif key == Qt.Key.Key_Backspace and not self.text() and len(page.rows) > 1:
            page.remove(self.row)
        else:
            super().keyPressEvent(event)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.row.page.focused(self.row, self)


class Row(QFrame):
    """What every kind of line in the list has."""
    kind = "line"

    def __init__(self, page, colour):
        super().__init__()
        self.page, self.colour, self.style_, self.wide, self.values, self.marks = page, colour, "line", 2.0, False, []
        self.dot = Dot()
        self.dot.colour = colour
        self.dot.toggled.connect(page.edited)
        keeps = self.dot.sizePolicy()
        keeps.setRetainSizeWhenHidden(True)
        self.dot.setSizePolicy(keeps)
        self.menu_button = QToolButton(text="⋯", autoRaise=True)
        self.menu_button.setAccessibleName(_("Colour and more"))
        self.menu_button.setToolTip(_("Colour and more"))
        self.menu_button.clicked.connect(self.show_menu)
        self.away = QToolButton(text="✕", autoRaise=True)
        self.away.setAccessibleName(_("Remove this line"))
        self.away.setToolTip(_("Remove this line"))
        self.away.clicked.connect(lambda: page.remove(self))
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(6, 4, 5, 7)
        self.column.setSpacing(3)

    def first(self):
        """What gets the cursor."""
        return self.dot

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        glass(self, p, edge=QPen(self.palette().color(QPalette.ColorRole.Highlight), 1.6) if self.page.current is self else None)

    def set_colour(self, colour):
        self.colour = self.dot.colour = colour
        self.dot.update()
        self.page.edited()

    def look(self, what, value):
        setattr(self, what, value)
        self.page.edited()

    def other_colour(self):
        colour = QColorDialog.getColor(tint(self.colour, night(self)), self, _("Another colour"))
        if colour.isValid():
            self.set_colour(colour.name())

    def show_menu(self):
        menu = QMenu(self)
        if not isinstance(self, Note):
            self.looks(menu)
        menu.addAction(_("Make a copy"), lambda: self.page.double(self))
        at = self.page.rows.index(self)
        up, down = menu.addAction(_("Move up"), lambda: self.page.shift(self, -1)), menu.addAction(_("Move down"), lambda: self.page.shift(self, 1))
        up.setShortcut(QKeySequence("Alt+Up"))
        down.setShortcut(QKeySequence("Alt+Down"))
        up.setEnabled(at > 0)
        down.setEnabled(at < len(self.page.rows) - 1)
        menu.addAction(_("Remove"), lambda: self.page.remove(self))
        menu.exec(self.menu_button.mapToGlobal(self.menu_button.rect().bottomLeft()))
        menu.deleteLater()

    def looks(self, menu):
        """Its colour, and how it's drawn."""
        colours = menu.addMenu(_("Colour"))
        for i, name in enumerate(COLOURS):
            square = QPixmap(16, 16)
            square.fill(tint(i, night(self)))
            self.choice(colours, _(name), self.colour == i, lambda i=i: self.set_colour(i)).setIcon(QIcon(square))
        colours.addSeparator()
        colours.addAction(_("Another colour…"), self.other_colour)
        if not self.page.space:
            looks = menu.addMenu(_("Kind of line"))
            for style, name in LINES:
                self.choice(looks, _(name), self.style_ == style, lambda style=style: self.look("style_", style))
        wide = menu.addMenu(_("Thickness"))
        for value, name in WIDTHS:
            self.choice(wide, _(name), self.wide == value, lambda value=value: self.look("wide", value))
        self.more_choices(menu)
        menu.addSeparator()

    @staticmethod
    def choice(menu, text, on, work):
        action = QAction(text, menu, checkable=True, checked=on)
        action.triggered.connect(work)
        menu.addAction(action)
        return action

    def more_choices(self, menu):
        pass

    def state(self):
        return {"kind": self.kind, "colour": self.colour, "shown": self.dot.isChecked(), "style": self.style_, "wide": self.wide, "values": self.values, "marks": self.marks}

    def take_state(self, given):
        colour = given.get("colour")
        self.colour = self.dot.colour = colour if isinstance(colour, int) and 0 <= colour < 100 or isinstance(colour, str) and QColor(colour).isValid() else self.colour
        self.dot.setChecked(bool(given.get("shown", True)))
        self.style_ = given.get("style") if given.get("style") in [style for style, _name in LINES] else "line"
        self.wide = given.get("wide") if given.get("wide") in [wide for wide, _name in WIDTHS] else 2.0
        self.values = bool(given.get("values"))
        self.marks = [m for m in given.get("marks", []) if isinstance(m, list) and len(m) >= 2 and usable(*m[:2])][:50] if isinstance(given.get("marks"), list) else []


class Small(QLineEdit):
    """A little field for one number, such as an end of a slider."""

    def __init__(self, name, wide=52):
        super().__init__()
        self.setAccessibleName(name)
        self.setToolTip(name)
        self.setFixedWidth(wide)
        self.setMaxLength(60)
        font = self.font()
        font.setPointSizeF(max(8, font.pointSizeF() - 1))
        self.setFont(font)


class LineRow(Row):
    """A curve, an equation, a point, a value with its slider …"""

    def __init__(self, page, colour, text=""):
        super().__init__(page, colour)
        self.entry, self.low, self.high, self.step, self.ends, self.way, self.late, self.busy = graph.Entry(), -10.0, 10.0, 0.0, None, 1, False, False
        self.text = Text(_("Line"), self)
        self.text.setPlaceholderText(_("for example {sum}").format(sum="z = x² − y²" if page.space else "y = x² − 2"))
        self.text.textChanged.connect(self.typed)
        self.text.equals.connect(lambda: page.after(self))
        self.text.cleared.connect(self.text.clear)
        self.text.editingFinished.connect(self.explain)
        line = QHBoxLayout()
        line.setSpacing(2)
        line.addWidget(self.dot)
        line.addWidget(self.text, 1)
        line.addWidget(self.menu_button)
        line.addWidget(self.away)
        self.problem = words("")
        self.problem.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.problem.setContentsMargins(30, 0, 0, 0)
        self.problem.hide()
        self.column.addLayout(line)
        self.column.addWidget(self.problem)
        self.missing = self.slider = self.range = None              # made when they're needed
        self.text.setText(text)

    def first(self):
        return self.text

    def typed(self):
        self.marks = []
        self.ends = None if self.entry.kind not in ("path", "polar", "surface") else self.ends
        self.page.edited()

    def explain(self):
        """Only when someone has stopped typing: until then, everything looks wrong."""
        self.say(True)

    def say(self, finished=False):
        entry, style = self.entry, self.page.style
        problem, said = entry.problem, ""
        if problem:
            said = tell(problem) if finished or not problem.unfinished and not self.text.hasFocus() or entry.missing else ""
        elif self.late:
            said = _("This takes too long to draw")
        elif entry.kind == "value" and not entry.slider or entry.kind == "shade":
            said = "= " + ("[" + ", ".join(number_text(v, style, 6) for v in entry.value[:12]) + (", …" if len(entry.value) > 12 else "") + "]" if isinstance(entry.value, list) else number_text(entry.value, style, 10))
        elif entry.kind == "truth":
            said = _("This is always true") if entry.value else _("This is never true")
        elif entry.kind == "points" and re.search(r"[^\d\s.,;()+−\-\[\]]", self.text.text()):
            said = "= " + ", ".join("(" + (";" if style.point == "," else ",").join((" " if i else "") + number_text(v, style, 6) for i, v in enumerate(point)) + ")" for point in entry.value[:6]) + (", …" if len(entry.value) > 6 else "")
        elif entry.kind == "fit":
            given, share = entry.fit
            said = ",  ".join(f"{name} = {number_text(value, style, 6)}" for name, value in given.items()) + f"\nR² = {number_text(share, style, 5)}"
        self.problem.setText(said)
        self.problem.setVisible(bool(said))
        self.text.setAccessibleDescription(said)

    def refresh(self, entry):
        """What the line means has changed."""
        self.entry = entry
        self.dot.setVisible(entry.kind not in ("value", "truth"))            # a number has nothing to show
        self.say()
        if entry.missing and self.missing is None:
            self.missing = QPushButton()
            self.missing.setAutoDefault(False)
            self.missing.clicked.connect(lambda: self.page.give_values(self.entry.missing, self))
            self.column.addWidget(self.missing)
        if self.missing is not None:
            self.missing.setText(_("Add a slider for {letters}").format(letters=", ".join(entry.missing)))
            self.missing.setVisible(bool(entry.missing))
        slides = bool(entry.slider) and not entry.problem
        if slides and self.slider is None:
            self.make_slider()
        if self.slider is not None:
            self.slider_part.setVisible(slides)
            if slides and not self.busy:
                self.place_slider()
        ranged = entry.kind in ("path", "polar", "surface") and not entry.limited and bool(entry.ends)
        if ranged and self.range is None:
            self.make_range()
        if self.range is not None:
            self.range.setVisible(ranged)
            if ranged:
                self.place_range()

    # A value with its slider

    def make_slider(self):
        self.slider_part = QWidget()
        line = QHBoxLayout(self.slider_part)
        line.setContentsMargins(2, 0, 2, 0)
        line.setSpacing(4)
        self.play = QToolButton(text="▶", autoRaise=True, checkable=True)
        self.play.setAccessibleName(_("Let it move by itself"))
        self.play.setToolTip(_("Let it move by itself"))
        self.play.toggled.connect(self.playing)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setAccessibleName(_("Slider"))
        self.slider.valueChanged.connect(self.slid)
        self.low_field, self.high_field, self.step_field = Small(_("Smallest value")), Small(_("Largest value")), Small(_("Step"), 44)
        self.step_field.setPlaceholderText(_("Step"))
        for field in (self.low_field, self.high_field, self.step_field):
            field.editingFinished.connect(self.bounded)
        for part in (self.play, self.low_field, self.slider, self.high_field, self.step_field):
            line.addWidget(part, int(part is self.slider))
        self.column.addWidget(self.slider_part)

    def value(self):
        return self.entry.value if self.entry.slider else None

    def stride(self):
        """How far one step goes: what was asked for, or a round number."""
        if self.step > (self.high - self.low) * 1e-15:           # a smaller one gets lost in the rounding
            return self.step
        return graph.ticks(0, max(1e-9, self.high - self.low), 150)[0]

    def place_slider(self):
        value, style = self.value(), self.page.style
        if not self.low <= value <= self.high:
            self.low, self.high = min(self.low, value), max(self.high, value)
        self.busy = True
        count = max(1, min(100000, round((self.high - self.low) / self.stride())))
        self.slider.setRange(0, count)
        self.slider.setPageStep(max(1, count // 10))
        self.slider.setValue(round((value - self.low) / (self.high - self.low) * count) if self.high > self.low else 0)
        for field, at in ((self.low_field, self.low), (self.high_field, self.high)):
            if not field.hasFocus():
                field.setText(pi_text(at, style))
        if not self.step_field.hasFocus():
            self.step_field.setText(number_text(self.step, style) if self.step else "")
        self.busy = False

    def bounded(self):
        low, high, step = self.page.read_number(self.low_field.text()), self.page.read_number(self.high_field.text()), self.page.read_number(self.step_field.text())
        if low is not None and high is not None and low < high:
            self.low, self.high = low, high
        self.step = step if step and 0 < step < self.high - self.low else 0.0
        value = self.value()
        if value is not None and not self.low <= value <= self.high:
            self.set_value(min(self.high, max(self.low, value)))
        self.place_slider()
        self.page.changed_later()

    def slid(self, at):
        if not self.busy and self.entry.slider:
            self.set_value(self.low + at * (self.high - self.low) / max(1, self.slider.maximum()))

    def set_value(self, value, exactly=False):
        """Writes it into the line, rounded to the step."""
        if not exactly:
            step = self.stride()
            value = self.low + round((value - self.low) / step) * step if step == self.step else round(value / step) * step
            value = min(self.high, max(self.low, float(f"{value:.12g}")))
        self.busy = True
        name = self.text.text().partition("=")[0].rstrip()
        self.text.blockSignals(True)
        self.text.setText(f"{name} = {number_text(value, self.page.style, 12)}")
        self.text.blockSignals(False)
        self.busy = False
        self.page.edited(True)

    def playing(self, on):
        self.play.setText("❚❚" if on else "▶")
        self.page.playing(self, on)

    def go_on(self, seconds, still):
        """One moment of moving by itself: to the end and back, in eight seconds."""
        value = self.value()
        if value is None:
            self.play.setChecked(False)
            return
        room = self.high - self.low
        value += self.way * (self.stride() * (1 if self.step else 5) if still else max(self.step, room * seconds / 8))
        if value >= self.high or value <= self.low:
            self.way, value = -1 if value >= self.high else 1, min(self.high, max(self.low, value))
        self.set_value(value, not self.step)

    # Where t begins and ends

    def make_range(self):
        self.range = QWidget()
        self.range_lines = QGridLayout(self.range)
        self.range_lines.setContentsMargins(30, 0, 2, 0)
        self.range_lines.setSpacing(4)
        self.fields = []
        for row in range(2):
            name, middle, low, high = QLabel(), QLabel("…"), Small(_("From"), 70), Small(_("Up to"), 70)
            for field in (low, high):
                field.editingFinished.connect(self.ranged)
            for column, part in enumerate((name, low, middle, high)):
                self.range_lines.addWidget(part, row, column)
            self.fields.append((name, middle, low, high))
        self.range_lines.setColumnStretch(4, 1)
        self.column.addWidget(self.range)

    def both(self):
        """The letters, and where each begins and ends."""
        letters = self.entry.letter if isinstance(self.entry.letter, tuple) else (self.entry.letter,)
        return letters, self.entry.ends if isinstance(self.entry.letter, tuple) else (self.entry.ends,)

    def place_range(self):
        letters, ends = self.both()
        for at, (name, middle, low, high) in enumerate(self.fields):
            for part in (name, middle, low, high):
                part.setVisible(at < len(letters))
            if at < len(letters):
                name.setText(f"{letters[at]} =")
                for field, value in ((low, ends[at][0]), (high, ends[at][1])):
                    if not field.hasFocus():
                        field.setText(pi_text(value, self.page.style))

    def ranged(self):
        letters, ends = self.both()
        out = []
        for (_name, _middle, low, high), old in zip(self.fields, ends):
            a, b = self.page.read_number(low.text()), self.page.read_number(high.text())
            out.append((a, b) if a is not None and b is not None and a < b else old)
        self.ends = tuple(out) if isinstance(self.entry.letter, tuple) else out[0]
        self.page.edited()

    # Dragging a point

    def coordinates(self):
        """The pieces of (a, b) or P = (1, 2), if each is a number or a letter with a slider."""
        found = re.fullmatch(r"(\s*(?:[^\W\d_][₀-₉]*\s*=)?\s*\()(.+)(\)\s*)", self.text.text())
        if not found:
            return None
        mark = ";" if ";" in found[2] else "," if self.page.style.point != "," else None
        parts = found[2].split(mark) if mark else re.split(r",\s+", found[2]) if ", " in found[2] else re.split(r",", found[2], maxsplit=1)
        return (found[1], parts, found[3], mark or ",") if len(parts) == 2 else None

    def can_move(self, _i):
        found = self.coordinates()
        return bool(found) and any(self.mover(part) for part in found[1])

    def mover(self, part):
        part = part.strip()
        if re.fullmatch(r"[−-]?[\d.,]+", part):
            return "number"
        return next((row for row in self.page.rows if isinstance(row, LineRow) and row.entry.slider == part and part), None)

    def move(self, x, y):
        found = self.coordinates()
        if not found:
            return
        start, parts, end, mark = found
        new = []
        for part, value in zip(parts, (x, y)):
            how = self.mover(part)
            if how == "number":
                part = number_text(value, self.page.style)
            elif how:
                how.low, how.high = min(how.low, value), max(how.high, value)
                how.set_value(value, True)
            new.append(part.strip())
        text = f"{start}{mark} ".join([]) + start + f"{mark} ".join(new) + end
        if text != self.text.text():
            self.text.blockSignals(True)
            self.text.setText(text)
            self.text.blockSignals(False)
        self.page.edited(True)

    # Its menu, and how it's kept

    def formula(self):
        """What it draws, to be used in another line."""
        text = self.text.text().strip()
        if self.entry.kind == "function" and self.entry.name:
            return f"{self.entry.name}({self.entry.letter})"
        return re.sub(r"^\s*(?:y|[^\W\d_][₀-₉]*)\s*=\s*", "", text)

    def more_choices(self, menu):
        entry, page = self.entry, self.page
        menu.addSeparator()
        if entry.kind in ("points", "path") and not page.space:
            self.choice(menu, _("Show the numbers"), self.values, lambda: self.look("values", not self.values))
        if entry.kind in ("curve", "function") and len(entry.parts) == 1:
            x = entry.letter
            menu.addAction(_("Show its slope"), lambda: page.after(self, f"d/d{x} ({self.formula()})" if len(x) == 1 else ""))
            menu.addAction(_("Area under it"), lambda: page.after(self, f"∫({self.formula()}; {x}=0…1)", (-4, 3)))
            menu.addAction(_("Table of its values"), lambda: page.table_of(self))
        if self.marks:
            menu.addAction(_("Take its labels away"), lambda: self.look("marks", []))

    def items(self, at):
        entry = self.entry
        name = f"{entry.name}({entry.letter})" if entry.kind == "function" and isinstance(entry.letter, str) else "y" + str(at + 1).translate(graph.LOW)
        return [Item(entry.parts, self.colour, name, self.style_, self.wide, self.page.current is self, self.values, self.marks, self)]

    def state(self):
        out = super().state() | {"text": self.text.text()}
        if self.entry.slider:
            out |= {"low": self.low, "high": self.high, "step": self.step}
        return out | ({"ends": self.ends} if self.ends else {})

    def take_state(self, given):
        for name in ("low", "high", "step"):
            if usable(given.get(name)):
                setattr(self, name, float(given[name]))
        if not self.low < self.high:
            self.low, self.high = -10.0, 10.0
        ends = given.get("ends")

        def pair(p):
            return isinstance(p, (list, tuple)) and len(p) == 2 and usable(*p) and p[0] < p[1]
        self.ends = tuple(ends) if pair(ends) else tuple(map(tuple, ends)) if isinstance(ends, (list, tuple)) and len(ends) == 2 and all(map(pair, ends)) else None
        self.text.blockSignals(True)
        self.text.setText(str(given.get("text", ""))[:graph.LONGEST])
        self.text.blockSignals(False)
        super().take_state(given)


class Note(Row):
    """A few words in between."""
    kind = "note"

    def __init__(self, page, colour, text=""):
        super().__init__(page, colour)
        self.text = QPlainTextEdit(text)
        self.text.setAccessibleName(_("Note"))
        self.text.setPlaceholderText(_("Your note"))
        self.text.setTabChangesFocus(True)
        self.text.setFrameShape(QFrame.Shape.NoFrame)
        self.text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text.document().documentLayout().documentSizeChanged.connect(self.fit)
        self.text.textChanged.connect(page.changed_later)
        colours = self.text.palette()
        colours.setColor(QPalette.ColorRole.Base, QColor(0, 0, 0, 0))
        self.text.setPalette(colours)
        line = QHBoxLayout()
        line.addWidget(self.text, 1)
        line.addWidget(self.menu_button, 0, Qt.AlignmentFlag.AlignTop)
        line.addWidget(self.away, 0, Qt.AlignmentFlag.AlignTop)
        self.dot.hide()
        self.column.addLayout(line)
        self.fit()

    def first(self):
        return self.text

    def fit(self, *_size):
        self.text.setFixedHeight(int(self.text.fontMetrics().lineSpacing() * max(1, self.text.document().size().height())) + 10)

    def items(self, _at):
        return []

    def state(self):
        return {"kind": self.kind, "text": self.text.toPlainText()}

    def take_state(self, given):
        self.text.blockSignals(True)
        self.text.setPlainText(str(given.get("text", ""))[:5000])
        self.text.blockSignals(False)
        self.fit()


class Grid(QTableWidget):
    """The cells of a table. Enter goes down, and a table can be pasted from elsewhere."""

    def __init__(self, row):
        super().__init__(7, 2)
        self.row_ = row
        self.setAccessibleName(_("Table"))
        self.horizontalHeader().hide()
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(25)
        self.horizontalHeader().setDefaultSectionSize(92)
        self.setTabKeyNavigation(True)

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.StandardKey.Paste):
            self.row_.paste()
        elif event.matches(QKeySequence.StandardKey.Copy):
            chosen = self.selectedIndexes()
            lines = {}
            for cell in chosen:
                lines.setdefault(cell.row(), []).append(cell.data() or "")
            QApplication.clipboard().setText("\n".join("\t".join(line) for _r, line in sorted(lines.items())))
        elif event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            for cell in self.selectedItems():
                cell.setText("")
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.currentRow() == self.rowCount() - 1:
                self.insertRow(self.rowCount())
            self.setCurrentCell(self.currentRow() + 1, self.currentColumn())
        elif event.key() == Qt.Key.Key_Tab and self.currentColumn() == self.columnCount() - 1 and self.currentRow() == self.rowCount() - 1:
            self.focusNextChild()                               # the way out
        elif event.key() == Qt.Key.Key_Escape:
            self.row_.fits.setFocus()
        else:
            super().keyPressEvent(event)


class TableRow(Row):
    """A table of x and y. Its columns are lists, and a curve can be laid through its points."""
    kind = "table"

    def __init__(self, page, colour):
        super().__init__(page, colour)
        self.known, self.results, self.parts, self.busy = {}, [], [], True
        n = 1
        while any(f"x{str(n).translate(graph.LOW)}" in row.names() for row in page.rows if isinstance(row, TableRow)):
            n += 1
        self.grid = Grid(self)
        for c, name in enumerate("xy"):
            self.name_cell(c, name + str(n).translate(graph.LOW))
        self.grid.itemChanged.connect(self.typed)
        self.fits = QComboBox()
        self.fits.setAccessibleName(_("Curve through the points"))
        for kind, name in FITS:
            self.fits.addItem(_(name), kind)
        self.fits.currentIndexChanged.connect(page.edited)
        self.joined = QCheckBox(_("Join the points"))
        self.joined.toggled.connect(page.edited)
        more, less = QToolButton(text="+", autoRaise=True), QToolButton(text="−", autoRaise=True)
        for button, name, work in ((more, _("One more column"), lambda: self.columns(1)), (less, _("One column less"), lambda: self.columns(-1))):
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.clicked.connect(work)
        self.said = words("")
        self.said.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.use = QPushButton(_("Use this curve in a line"))
        self.use.setAutoDefault(False)
        self.use.clicked.connect(self.use_curve)
        self.use.hide()
        self.said.hide()
        top, below = QHBoxLayout(), QHBoxLayout()
        top.addWidget(self.dot)
        top.addWidget(quiet(QLabel(_("Table"))), 1)
        for part in (more, less, self.menu_button, self.away):
            top.addWidget(part)
        below.addWidget(self.fits, 1)
        below.addWidget(self.joined)
        self.column.addLayout(top)
        self.column.addWidget(self.grid)
        self.column.addLayout(below)
        self.column.addWidget(self.said)
        self.column.addWidget(self.use)
        self.busy = False
        self.fit_height()

    def first(self):
        return self.grid

    def name_cell(self, column, text):
        cell = QTableWidgetItem(text)
        font = cell.font()
        font.setBold(True)
        cell.setFont(font)
        cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.grid.setItem(0, column, cell)

    def cell(self, r, c):
        found = self.grid.item(r, c)
        return found.text().strip() if found else ""

    def names(self):
        return [graph.tidy_name(self.cell(0, c)) for c in range(self.grid.columnCount())]

    def fit_height(self):
        few = self.grid.columnCount() < 4
        self.grid.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch if few else QHeaderView.ResizeMode.Interactive)
        self.grid.setFixedHeight(min(9, self.grid.rowCount()) * 25 + 6 + (self.grid.horizontalScrollBar().sizeHint().height() if self.grid.columnCount() > 3 else 0))

    def columns(self, more):
        count = self.grid.columnCount()
        if not 2 <= count + more <= 8:
            return
        self.busy = True
        self.grid.setColumnCount(count + more)
        if more > 0:
            last = self.names()[count - 1]
            taken = {name for row in self.page.rows if isinstance(row, TableRow) for name in row.names()}
            n = 1
            while f"y{str(n).translate(graph.LOW)}" in taken:
                n += 1
            self.name_cell(count, f"y{str(n).translate(graph.LOW)}" if last else "y₁")
        self.busy = False
        self.fit_height()
        self.page.edited()

    def typed(self, cell):
        if self.busy:
            return
        if cell.row() == self.grid.rowCount() - 1 and cell.text().strip():
            self.busy = True
            self.grid.insertRow(self.grid.rowCount())
            self.busy = False
            self.fit_height()
        self.page.edited()

    def paste(self):
        """Rows from a spreadsheet, or numbers with commas between them."""
        lines = QApplication.clipboard().text().strip("\n")[:200000].splitlines()[:graph.MOST]
        split = "\t" if any("\t" in line for line in lines) else ";" if any(";" in line for line in lines) else "," if self.page.style.point != "," and any("," in line for line in lines) else None
        r0, c0 = max(0, self.grid.currentRow()), max(0, self.grid.currentColumn())
        self.busy = True
        rows = [[part.strip() for part in line.split(split)] for line in lines]
        self.grid.setColumnCount(min(8, max(self.grid.columnCount(), c0 + max(map(len, rows), default=1))))
        self.grid.setRowCount(max(self.grid.rowCount(), r0 + len(rows) + 2))
        for r, row in enumerate(rows):
            for c, text in enumerate(row[:8 - c0]):
                if r0 + r == 0 and self.page.read_number(text) is not None:           # numbers aren't names
                    r0 = 1
                self.name_cell(c0 + c, text) if r0 + r == 0 else self.grid.setItem(r0 + r, c0 + c, QTableWidgetItem(text))
        self.busy = False
        self.fit_height()
        self.page.edited()

    def set_values(self, columns):
        """[(name, [1, 2, 3])]"""
        self.busy = True
        self.grid.setColumnCount(max(2, min(8, len(columns))))
        self.grid.setRowCount(max(7, max(len(values) for _name, values in columns) + 2))
        for c, (name, values) in enumerate(columns[:8]):
            self.name_cell(c, name)
            for r, value in enumerate(values):
                self.grid.setItem(r + 1, c, QTableWidgetItem(value))
        self.busy = False
        self.fit_height()

    def number(self, text):
        if text not in self.known:
            if len(self.known) > 5000:
                self.known.clear()
            value = self.page.read_number(text) if text else None
            self.known[text] = math.nan if value is None else value
        return self.known[text]

    def lists(self):
        """Its columns by name. A column with a formula as its name is worked out from the others."""
        self.values_ = []
        last = max((r for r in range(1, self.grid.rowCount()) if any(self.cell(r, c) for c in range(self.grid.columnCount()))), default=0)
        for c, name in enumerate(self.names()):
            plain = bool(re.fullmatch(graph.LETTER + "[₀-₉]*", name))
            self.values_.append((name if plain else "", None if name and not plain else [self.number(self.cell(r, c)) for r in range(1, last + 1)]))
        return {name: values for name, values in self.values_ if name and values}

    def formulas(self):
        return [name for (plain, values), name in zip(self.values_, self.names()) if values is None]

    def refresh(self, entries):
        """entries: what the columns with a formula came to."""
        entries, columns = iter(entries), []
        self.busy = True
        for c, (_name, values) in enumerate(self.values_):
            if values is None:
                entry = next(entries)
                values = entry.value if isinstance(entry.value, list) else []
                for r, value in enumerate(values):
                    cell = QTableWidgetItem(number_text(value, self.page.style, 6) if value == value else "")
                    cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    cell.setForeground(self.palette().color(QPalette.ColorRole.PlaceholderText))
                    self.grid.setItem(r + 1, c, cell)
            columns.append(values)
        self.busy = False
        self.parts, self.results, said = [], [], []
        kind = self.fits.currentData()
        for c, ys in enumerate(columns[1:], 1):
            points = [(x, y) for x, y in zip(columns[0], ys) if x == x and y == y]
            parts = [graph.Part("points", tuple(points), None, {})] if points else []
            if kind and points:
                try:
                    tree, given, share = graph.fit(kind, points)
                    parts.insert(0, graph.Part("curve", (graph.Quick(tree, ("x",), graph.TOOLS),)))
                    text = self.written(kind, given)
                    self.results.append(text)
                    said.append(f"{self.names()[c] or 'y'} = {text}\nR² = {number_text(share, self.page.style, 5)}")
                except Problem as problem:
                    said.append(tell(problem))
            self.parts.append(parts)
        self.said.setText("\n".join(said))
        self.said.setVisible(bool(said))
        self.use.setVisible(bool(self.results))

    def written(self, kind, given):
        """The curve as a line that can be typed."""
        style = self.page.style
        n = lambda v: number_text(v, style, 6)                     # noqa: E731

        def summed(parts):
            out = ""
            for value, rest in parts:
                if float(f"{value:.6g}") or not rest and not out:
                    out += (" − " if value < 0 else " + ") + ("" if rest and n(abs(value)) == "1" else n(abs(value))) + rest if out else ("−" if value < 0 else "") + ("" if rest and n(abs(value)) == "1" else n(abs(value))) + rest
            return out or "0"
        powers = ["", "x", "x²", "x³", "x⁴"]
        if kind in ("line", "parabola", "cubic", "fourth"):
            return summed([(given[k], powers[k]) for k in range(len(given) - 1, -1, -1)])
        a, b, *more = given
        if kind == "exponential":
            return f"{n(a)}·e^({n(b)}x)"
        if kind == "power":
            return f"{n(a)}·x^({n(b)})"
        if kind == "logarithm":
            return summed([(b, "·ln(x)"), (a, "")])
        if kind == "sine":
            return summed([(a, f"·sin({summed([(b, 'x'), (more[0], '')])})"), (more[1], "")])
        return f"{n(more[0])}÷(1 + {n(a)}·e^({n(-b)}x))"

    def use_curve(self):
        for text in reversed(self.results):
            self.page.after(self, f"y = {text}")

    def items(self, _at):
        out = []
        for c, parts in enumerate(self.parts):
            colour = self.colour + c if isinstance(self.colour, int) else self.colour
            out.append(Item(parts, colour % len(CURVES[False]) if isinstance(colour, int) else colour, self.names()[c + 1] or "y", self.style_, self.wide, self.page.current is self, self.values, self.marks, self, self.joined.isChecked()))
        return out

    def more_choices(self, menu):
        self.choice(menu, _("Show the numbers"), self.values, lambda: self.look("values", not self.values))

    def state(self):
        rows = self.grid.rowCount()
        while rows > 1 and not any(self.cell(rows - 1, c) for c in range(self.grid.columnCount())):
            rows -= 1
        return super().state() | {"cells": [[self.cell(r, c) for c in range(self.grid.columnCount())] for r in range(rows)], "fit": self.fits.currentData(), "joined": self.joined.isChecked()}

    def take_state(self, given):
        cells = given.get("cells")
        if isinstance(cells, list) and cells and all(isinstance(line, list) for line in cells):
            wide = max(map(len, cells))
            columns = [[str(line[c])[:100] if c < len(line) else "" for line in cells[:graph.MOST + 1]] for c in range(min(8, wide))]
            if columns:
                self.set_values([(column[0], column[1:]) for column in columns])
        for box in (self.fits, self.joined):
            box.blockSignals(True)
        self.fits.setCurrentIndex(max(0, self.fits.findData(str(given.get("fit")))))
        self.joined.setChecked(bool(given.get("joined")))
        for box in (self.fits, self.joined):
            box.blockSignals(False)
        super().take_state(given)


class Graphs(QWidget):
    """The list of lines beside a graph. Graphing draws them flat, and there's one for space."""
    can_paste, space, KEPT = False, False, "graph"

    def __init__(self, window):
        super().__init__()
        self.main, self.style, self.rows, self.current, self.field, self.loading = window, window.style_, [], None, None, True
        self.sheet, self.past, self.future, self.moving, self.shown_ = None, [], [], [], None
        self.angle_box = QComboBox()
        self.angle_box.setAccessibleName(_("Angles"))
        for key, title in (("radians", _("Radians")), ("degrees", _("Degrees"))):
            self.angle_box.addItem(title, key)
        self.angle_box.currentIndexChanged.connect(self.edited)
        self.plot = self.make_plot()
        self.plot.chose.connect(self.choose)
        self.plot.changed_view.connect(self.changed_later)
        self.more = QPushButton(_("Add a line"))
        self.more.clicked.connect(lambda: self.add().first().setFocus())
        self.note = QPushButton(_("Note"))
        self.note.setToolTip(_("Add a note"))
        self.note.clicked.connect(lambda: self.add("note").first().setFocus())
        self.list = QVBoxLayout()
        self.list.setSpacing(4)
        inside = QWidget()
        column = QVBoxLayout(inside)
        column.setContentsMargins(0, 0, 4, 0)
        column.addLayout(self.list)
        adding = QHBoxLayout()
        adding.addWidget(self.more, 1)
        if not self.space:
            self.table = QPushButton(_("Table"))
            self.table.setToolTip(_("Add a table"))
            self.table.clicked.connect(lambda: self.add("table").first().setFocus())
            adding.addWidget(self.table)
        adding.addWidget(self.note)
        column.addLayout(adding)
        column.addWidget(self.angle_box)
        column.addWidget(quiet(words(self.ABOUT)))
        column.addStretch()
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(inside)
        clear(self.scroll)
        left = QVBoxLayout()
        left.setSpacing(4)
        left.addWidget(self.scroll, 1)
        left.addLayout(self.small_keys())
        right = QVBoxLayout()
        right.addWidget(self.plot, 1)
        right.addLayout(self.tools())
        self.whole = QBoxLayout(QBoxLayout.Direction.RightToLeft, self)
        self.whole.setContentsMargins(10, 2, 10, 8)
        self.whole.setSpacing(10)
        self.whole.addLayout(right, 5)
        self.whole.addLayout(left, 3)
        self.beat = QTimer(self, interval=33)
        self.beat.timeout.connect(self.next_moment)
        self.later = QTimer(self, singleShot=True, interval=700)
        self.later.timeout.connect(self.remember)
        for keys, work in ((QKeySequence.StandardKey.Undo, self.undo), (QKeySequence.StandardKey.Redo, self.redo), (QKeySequence.StandardKey.Open, self.open_file), (QKeySequence.StandardKey.Save, self.save_file),
                           (QKeySequence("Ctrl+Shift+C"), self.copy_picture)):
            QShortcut(QKeySequence(keys), self, work, context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.begin()

    def begin(self):
        """As it was last time."""
        try:
            kept = json.loads(settings().value(self.KEPT) or "null")
        except (ValueError, TypeError):
            kept = None
        if not isinstance(kept, dict):
            kept = {"rows": self.older()}
        self.take(kept)
        self.past = [json.dumps(self.state())]

    @staticmethod
    def older():
        """Curves from before there was more than curves."""
        try:
            return [{"kind": "line", "text": str(text)} for text in json.loads(settings().value("curves") or "[]")][:MOST]
        except (ValueError, TypeError):
            return []

    def small_keys(self):
        grid = QGridLayout()
        grid.setSpacing(2)
        for at, (shown, typed, back, name) in enumerate(self.keys()):
            key = Key(shown, _(name), "number", 9.5)
            key.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            key.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            key.clicked.connect(lambda _on, typed=typed, back=back: self.put(typed, back))
            grid.addWidget(key, at // 8, at % 8)
        return grid

    def keys(self):
        return KEYS_

    def tools(self):
        line = QHBoxLayout()
        line.setSpacing(2)
        self.buttons = {}
        for text, name, work in self.TOOLS:
            if text is None:
                line.addStretch()
                continue
            key = self.buttons[work] = Key(_(text), _(name), "small", 10)
            key.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            key.clicked.connect(lambda _on, work=work: self.press(work))
            line.addWidget(key)
        return line

    def press(self, what):
        {"in": lambda: self.plot.zoom(.7), "out": lambda: self.plot.zoom(1 / .7), "fit": lambda: self.plot.fit(), "home": lambda: self.plot.home(), "equal": lambda: self.plot.equal(),
         "box": lambda: self.plot.set_boxing(not self.plot.boxing), "undo": self.undo, "redo": self.redo, "view": self.show_view, "file": self.file_menu}[what]()

    def put(self, typed, back):
        """A small key writes into the line where the cursor was last."""
        field = self.field if self.field in [row.text for row in self.rows if isinstance(row, LineRow)] else next((row.text for row in self.rows if isinstance(row, LineRow)), None) or self.add().text
        if self.style.point != "," and typed not in ("²", "^"):
            typed = typed.replace("; ", ", ").replace(";", ",")
        elif ", " in typed:                      # 1,5 is a number there
            typed = typed.replace(", ", "; ")
        picked = field.selectedText()
        field.insert(typed[:len(typed) - back] + picked + typed[len(typed) - back:] if back else typed)
        field.setCursorPosition(field.cursorPosition() - back)
        field.setFocus()

    def setFocus(self):
        # With a focus proxy, the Tab key would jump over everything made before it.
        (self.current or self.rows[0]).first().setFocus()

    def resizeEvent(self, _event):
        self.whole.setDirection(QBoxLayout.Direction.RightToLeft if self.width() >= WIDE else QBoxLayout.Direction.TopToBottom)

    # The list

    def free_colour(self):
        used = [row.colour for row in self.rows if not isinstance(row, Note)]
        return next((n for n in range(len(COLOURS)) if n not in used), len(self.rows) % len(COLOURS))

    def add(self, kind="line", text="", at=None, state=None):
        if len(self.rows) >= MOST:
            return self.rows[-1]
        made = {"note": Note, "table": TableRow}.get(kind if not (self.space and kind == "table") else "", LineRow)
        new = made(self, self.free_colour(), text) if made is not TableRow else TableRow(self, self.free_colour())
        if state:
            new.take_state(state)
        at = len(self.rows) if at is None else at
        self.rows.insert(at, new)
        self.list.insertWidget(at, new)
        self.more.setEnabled(len(self.rows) < MOST)
        self.edited()
        return new

    def remove(self, row):
        at = self.rows.index(row)
        self.stop(row)
        self.rows.remove(row)
        row.hide()
        row.deleteLater()
        if self.current is row:
            self.current = None
        if not self.rows:
            self.add()
        self.rows[max(0, min(at, len(self.rows) - 1) if at == 0 else at - 1)].first().setFocus()
        self.more.setEnabled(True)
        self.edited()

    def after(self, row, text="", chosen=None):
        """A new line under this one, or the next if that's empty."""
        at = self.rows.index(row) + 1
        if text or at == len(self.rows) or not (isinstance(self.rows[at], LineRow) and not self.rows[at].text.text().strip()):
            if len(self.rows) >= MOST:
                return
            if self.style.point != ",":
                text = text.replace("; ", ", ")
            self.add("line", text, at)
        new = self.rows[at].first()
        new.setFocus()
        if chosen:                              # the part that's most likely changed
            new.setSelection(len(text) + chosen[0], chosen[1])
        QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(new))

    def beside(self, row, way):
        at = self.rows.index(row) + way
        if 0 <= at < len(self.rows):
            self.rows[at].first().setFocus()

    def shift(self, row, way):
        at = self.rows.index(row)
        if 0 <= at + way < len(self.rows):
            self.rows.insert(at + way, self.rows.pop(at))
            self.list.removeWidget(row)
            self.list.insertWidget(at + way, row)
            row.first().setFocus()
            self.edited()

    def double(self, row):
        state = row.state()
        state.pop("colour", None)
        self.add(row.kind, at=self.rows.index(row) + 1, state=state)

    def give_values(self, letters, row):
        """A slider for each letter that has no number yet."""
        for letter in letters:
            self.add("line", f"{letter} = 1", self.rows.index(row) + 1)
        row.text.setFocus()

    def table_of(self, row):
        """Values of a curve, for whole numbers near the middle of the graph."""
        work, a = row.entry.parts[0].work[0], self.plot.scale()[0]
        step = graph.ticks(0, max(a * self.plot.width() * .6, 1e-6), 10)[0]
        middle = round(self.plot.x / step) if not any(self.plot.options["log"]) else 5
        xs = [(middle + i) * step for i in range(-5, 6)]
        new = self.add("table", at=self.rows.index(row) + 1)
        names = new.names()
        new.set_values([(names[0], [number_text(x, self.style) for x in xs]), (names[1], [number_text(y, self.style, 8) if (y := work(x)) == y else "" for x in xs])])
        self.edited()

    def focused(self, row, field):
        self.field = field
        self.choose(row, False)

    def choose(self, row, focus=True):
        if row is not None and row not in self.rows:
            return
        if row is not self.current:
            old, self.current, self.shown_ = self.current, row, None
            for one in filter(None, (old, row)):
                one.update()
            self.plot.changed()
        if row is not None and focus and isinstance(row, LineRow):
            row.text.setFocus()
            self.scroll.ensureWidgetVisible(row)

    # What the lines mean

    def edited(self, moving=False, *_more):
        """Something was typed or moved: everything is looked at again."""
        if self.loading:
            return
        moving = moving is True
        lists, extra, lines, places = {}, [], [], []
        for row in self.rows:
            if isinstance(row, TableRow):
                lists |= row.lists()
        for row in self.rows:
            if isinstance(row, LineRow):
                places.append((row, len(lines)))
                lines.append(graph.Line(row.text.text(), row.ends))
        for row in self.rows:
            if isinstance(row, TableRow):
                names = row.formulas()
                extra.append((row, len(lines), len(lines) + len(names)))
                lines += names
        graph.clock.give(1.5)
        try:
            self.sheet = graph.Sheet(lines, self.style, self.angle_box.currentData(), self.space, lists)
        except graph.Slow:
            return
        finally:
            graph.clock.end = math.inf
        for row, at in places:
            row.late = False
            row.refresh(self.sheet.entries[at])
        for row, start, end in extra:
            row.refresh(self.sheet.entries[start:end])
        for row in self.rows:
            if row.marks and moving:
                row.marks = []
        self.shown_ = None
        self.plot.changed(moving)
        self.changed_later()

    def too_slow(self, items):
        late = {item.row for item in items}
        for row in self.rows:
            if isinstance(row, LineRow) and row.late != (row in late):
                row.late = row in late
                QTimer.singleShot(0, lambda row=row: row in self.rows and row.say())

    def items(self):
        """What's to be drawn. The same list until something changes."""
        if self.shown_ is None:
            self.shown_ = [item for at, row in enumerate(self.rows) if row.dot.isChecked() for item in row.items(at) if item.parts]
        return self.shown_

    def read_number(self, text):
        """2π or 1/3 in a small field, or None."""
        if not text.strip():
            return None
        entry = graph.Sheet([text], self.style, self.angle_box.currentData()).entries[0]
        return entry.value if entry.kind == "value" and isinstance(entry.value, float) and math.isfinite(entry.value) else None

    # Moving by itself

    def playing(self, row, on):
        if on and row not in self.moving:
            still = setting("kdeglobals", "KDE", "AnimationDurationFactor", "1") in ("0", "0.0")           # then one step after the other
            self.beat.setInterval(600 if still else 33)
            self.still, self.last = still, time.monotonic()
            self.moving.append(row)
            self.beat.start()
        elif not on:
            self.stop(row)

    def stop(self, row):
        if row in self.moving:
            self.moving.remove(row)
        if not self.moving:
            self.beat.stop()

    def next_moment(self):
        if self.plot.tracer.busy:                       # the last step isn't drawn yet
            return
        now = time.monotonic()
        passed, self.last = min(.2, now - self.last), now
        for row in list(self.moving):
            row.go_on(passed, self.still)

    def hideEvent(self, event):
        for row in list(self.moving):
            row.play.setChecked(False)
        super().hideEvent(event)

    # Back and forth

    def state(self):
        return {"what": "graph", "space": self.space, "angle": self.angle_box.currentData(), "rows": [row.state() for row in self.rows], "view": self.view_state()}

    def take(self, state):
        """Shows a graph that was kept, whatever is in it."""
        self.loading = True
        for row in list(self.moving):
            self.stop(row)
        for row in self.rows:
            row.hide()
            row.deleteLater()
        self.rows, self.current, self.field = [], None, None
        rows = state.get("rows")
        for given in (rows if isinstance(rows, list) else [])[:MOST]:
            if isinstance(given, dict):
                self.add(str(given.get("kind")), state=given)
        if not self.rows:
            self.add()
        angle = self.angle_box.findData(str(state.get("angle")))
        self.angle_box.setCurrentIndex(max(0, angle))
        self.take_view(state.get("view") if isinstance(state.get("view"), dict) else {})
        self.loading = False
        self.edited()

    def take_lines(self, *texts):
        """From another page: each goes into an empty line, or into a new one."""
        self.angle_box.setCurrentIndex(self.angle_box.findData("radians"))
        for text in texts:
            free = next((row for row in self.rows if isinstance(row, LineRow) and not row.text.text().strip()), None)
            if free:
                free.text.setText(text)
            elif len(self.rows) < MOST:
                self.add("line", text)
            else:
                return False
        return True

    def changed_later(self):
        if not self.loading:
            self.later.start()

    def remember(self):
        self.later.stop()
        now = json.dumps(self.state())
        if self.past and self.without_view(self.past[-1]) == self.without_view(now):
            self.past[-1] = now                 # moving the graph isn't something to undo
            return
        self.past.append(now)
        del self.past[:-100]
        self.future.clear()

    @staticmethod
    def without_view(text):
        state = json.loads(text)
        state.pop("view", None)
        return state

    def undo(self):
        self.remember()
        if len(self.past) > 1:
            self.future.append(self.past.pop())
            self.back_to(self.past[-1])

    def redo(self):
        self.remember()
        if self.future:
            self.past.append(self.future.pop())
            self.back_to(self.past[-1])

    def back_to(self, text):
        at = self.rows.index(self.current) if self.current in self.rows else 0
        state = json.loads(text)
        state["view"] = self.view_state()
        self.take(state)
        self.rows[min(at, len(self.rows) - 1)].first().setFocus()
        self.later.stop()

    # Files and pictures

    def file_menu(self):
        menu = QMenu(self)
        menu.addAction(_("New graph"), self.start_again)
        for text, keys, work in ((_("Open…"), "Ctrl+O", self.open_file), (_("Save…"), "Ctrl+S", self.save_file)):
            menu.addAction(text, work).setShortcut(QKeySequence(keys))
        menu.addSeparator()
        menu.addAction(_("Save as a picture…"), self.save_picture)
        menu.addAction(_("Copy as a picture"), self.copy_picture).setShortcut(QKeySequence("Ctrl+Shift+C"))
        button = self.buttons["file"]
        menu.exec(button.mapToGlobal(QPoint(0, -menu.sizeHint().height())))
        menu.deleteLater()

    def start_again(self):
        self.remember()                         # Undo brings the old one back
        self.take({})
        self.setFocus()

    @staticmethod
    def folder():
        return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation) or str(Path.home())

    def ask_place(self, name, kind):
        file, _kind = QFileDialog.getSaveFileName(self, _("Save"), str(Path(self.folder()) / name), kind)
        return Path(file) if file else None

    def save_file(self):
        if file := self.ask_place(_("Graph") + ".graph", _("Graphs") + " (*.graph)"):
            self.write(file if file.suffix else file.with_suffix(".graph"), json.dumps(self.state(), ensure_ascii=False, indent=1).encode())

    def save_picture(self):
        if file := self.ask_place(_("Graph") + ".png", _("Pictures") + " (*.png)"):
            file = file if file.suffix.lower() == ".png" else file.with_name(file.name + ".png")
            if not self.plot.picture().save(str(file), "PNG"):
                self.warn(_("This couldn't be saved there. Choose another folder."))

    def copy_picture(self):
        QApplication.clipboard().setImage(self.plot.picture())

    def write(self, file, data):
        try:
            file.write_bytes(data)
        except OSError:
            self.warn(_("This couldn't be saved there. Choose another folder."))

    def warn(self, text):
        QMessageBox.warning(self, _("Graph"), text)

    def open_file(self):
        file, _kind = QFileDialog.getOpenFileName(self, _("Open"), self.folder(), _("Graphs") + " (*.graph)")
        if file:
            self.load(Path(file))

    def load(self, file):
        try:
            if file.stat().st_size > BIGGEST:
                raise ValueError
            state = json.loads(file.read_bytes())
            if not isinstance(state, dict) or state.get("what") != "graph":
                raise ValueError
        except (OSError, ValueError, RecursionError):
            self.warn(_("This file isn't a graph from the calculator."))
            return
        page = self
        if bool(state.get("space")) != self.space:
            self.main.go("graphing" if self.space else "space")
            page = self.main.page
        page.remember()
        page.take(state)
        page.remember()

    def leave(self):
        self.later.stop()
        settings().setValue(self.KEPT, json.dumps(self.state()))


class ViewBox(QDialog):
    """From where to where the graph goes, and how its axes look."""

    def __init__(self, page):
        super().__init__(page)
        self.page, self.plot, self.busy = page, page.plot, True
        self.setWindowTitle(_("View"))
        lines = QGridLayout(self)
        lines.setVerticalSpacing(8)
        for column, text in enumerate((_("From"), _("Up to"), _("Name"), _("Numbers"), _("Steps ×10")), 1):
            lines.addWidget(quiet(QLabel(text)), 0, column)
        self.fields, self.names, self.steps, self.logs = [], [], [], []
        for way, axis in enumerate("xy"):
            lines.addWidget(QLabel(axis), way + 1, 0)
            for at, title in enumerate((_("From"), _("Up to"))):
                field = Small(f"{axis}: {title}", 90)
                field.editingFinished.connect(self.use)
                self.fields.append(field)
                lines.addWidget(field, way + 1, at + 1)
            name = Small(f"{axis}: {_('Name')}", 110)
            name.setText(self.plot.options["names"][way])
            name.textChanged.connect(self.use_look)
            step = QComboBox()
            step.setAccessibleName(f"{axis}: {_('Numbers')}")
            for key, text in (("auto", _("Ordinary")), ("pi", _("With π")), ("degrees", _("Degrees"))):
                step.addItem(text, key)
            step.setCurrentIndex(max(0, step.findData(self.plot.options["step"][way])))
            step.currentIndexChanged.connect(self.use_look)
            log = QCheckBox()
            log.setAccessibleName(f"{axis}: {_('Steps ×10')}")
            log.setToolTip(_("1, 10, 100, 1000 are the same distance apart"))
            log.setChecked(self.plot.options["log"][way])
            log.toggled.connect(lambda on, way=way: self.use_log(way, on))
            self.names.append(name)
            self.steps.append(step)
            self.logs.append(log)
            for column, part in ((3, name), (4, step), (5, log)):
                lines.addWidget(part, way + 1, column)
        self.grid = QComboBox()
        self.grid.setAccessibleName(_("Lines behind the graph"))
        for key, text in (("lines", _("Squares")), ("circles", _("Circles")), ("none", _("None"))):
            self.grid.addItem(text, key)
        self.grid.setCurrentIndex(max(0, self.grid.findData(self.plot.options["grid"])))
        self.grid.currentIndexChanged.connect(self.use_look)
        self.numbers = QCheckBox(_("Numbers on the axes"))
        self.numbers.setChecked(self.plot.options["numbers"])
        self.numbers.toggled.connect(self.use_look)
        equal = QPushButton(_("Same scale for both"))
        equal.setAutoDefault(False)
        equal.clicked.connect(self.plot.equal)
        lines.addWidget(QLabel(_("Lines behind the graph")), 3, 0, 1, 3)
        lines.addWidget(self.grid, 3, 3, 1, 3)
        lines.addWidget(self.numbers, 4, 0, 1, 3)
        lines.addWidget(equal, 4, 3, 1, 3)
        self.plot.changed_view.connect(self.show_now)
        self.busy = False
        self.show_now()

    def show_now(self):
        for field, value in zip(self.fields, self.plot.real_bounds()):
            if not field.hasFocus():
                field.setText(number_text(value, self.page.style, 6))

    def use(self):
        values = [self.page.read_number(field.text()) for field in self.fields]
        if None not in values:
            old = [float(f"{v:.6g}") for v in self.plot.real_bounds()]
            if any(abs(a - b) > 1e-9 * max(1, abs(b)) for a, b in zip(values, old)):
                self.plot.show_bounds(*values)

    def use_look(self):
        if not self.busy:
            self.plot.options.update(names=[field.text() for field in self.names], step=[box.currentData() for box in self.steps], grid=self.grid.currentData(), numbers=self.numbers.isChecked())
            self.plot.changed()
            self.page.changed_later()

    def use_log(self, way, on):
        self.plot.use_log(way, on)
        self.page.changed_later()


class Graphing(Graphs):
    ABOUT = "A line can be a curve, an equation, an inequality, a point or a value: y = x², x² + y² = 25, y > x, r = θ, (cos t, sin t), a = 2. Drag the graph to move it, and turn the mouse wheel to zoom."
    TOOLS = [("+", "Zoom in", "in"), ("−", "Zoom out", "out"), ("↕", "Fit the height to the curves", "fit"), ("⬚", "Zoom to a box that you draw", "box"), ("⌂", "Back to the start", "home"), (None, None, None),
             ("↶", "Undo", "undo"), ("↷", "Redo", "redo"), ("View", "Axes and grid", "view"), ("File", "Open, save, pictures", "file")]

    def make_plot(self):
        plot = Plot(self)
        plot.moved.connect(lambda row, _i, x, y: row.move(x, y))
        plot.dropped.connect(self.remember)
        self.box = None
        return plot

    def boxing_changed(self, on):
        self.buttons["box"].setCheckable(True)
        self.buttons["box"].setChecked(on)

    def show_view(self):
        if self.box is None:
            self.box = ViewBox(self)
        self.box.show()
        self.box.raise_()

    def view_state(self):
        plot = self.plot
        return {"x": plot.x, "y": plot.y, "across": plot.across if plot.x or plot.y or plot.across != plot.up else 0, "up": plot.up if plot.x or plot.y or plot.across != plot.up else 0, **plot.options}

    def take_view(self, view):
        plot, options = self.plot, self.plot.usual()

        def good(name, among=None):
            pair = view.get(name)
            return isinstance(pair, list) and len(pair) == 2 and all(isinstance(v, str) and (among is None or v in among) for v in pair)
        if good("names"):
            options["names"] = [name[:60] for name in view["names"]]
        if good("step", ("auto", "pi", "degrees")):
            options["step"] = view["step"]
        if isinstance(view.get("log"), list) and len(view["log"]) == 2:
            options["log"] = [v is True for v in view["log"]]
        if view.get("grid") in ["lines", "circles", "none"]:
            options["grid"] = view["grid"]
        options["numbers"] = view.get("numbers") is not False
        plot.options = options
        numbers = [view.get(name) for name in ("x", "y", "across", "up")]
        if all(isinstance(v, (int, float)) and abs(v) < 1e12 for v in numbers) and numbers[2] > 0 and numbers[3] > 0:
            plot.x, plot.y, plot.across, plot.up = map(float, numbers)
            plot.keep_near()
        else:
            plot.x = plot.y = plot.across = plot.up = 0.0
            plot.changed()
        if self.box is not None:
            self.box.hide()
            self.box.deleteLater()
            self.box = None
