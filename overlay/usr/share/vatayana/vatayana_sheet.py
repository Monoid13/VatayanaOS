"""The sheet of the Notes app: a table whose cells hold text, sums, pictures and formulas, and the place where one is written.

The table always keeps the keyboard and hands it to Writer while a cell is being written. So a click on a sign above never ends that.
"""
import json
import re
import unicodedata

from PyQt6.QtCore import QAbstractTableModel, QBuffer, QByteArray, QIODevice, QMimeData, QItemSelection, QItemSelectionModel, QModelIndex, QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QKeySequence, QPainter, QPalette, QPen
from PyQt6.QtWidgets import QAbstractButton, QAbstractItemView, QHeaderView, QMenu, QStyledItemDelegate, QTableView, QWidget

from vatayana_controls import Slider
from vatayana_notes import (BOXES, COLUMNS, DEEPEST, HIGH, LETTERS, LONGEST, MORE, MOST_VARIABLES, ROWS, WIDE, WIDEST, Cell, Note, box, checked, is_picture, letters, lines, moved, variables, packed, pictures_in,
                            plain, read)
from vatayana_ui import _
from vatayana_world import colours, mix
from vatayana_written import Written

CELLS = "application/x-vatayana-cells"
ACROSS, UPON = 6, 4                 # between a cell's edge and what's in it
ROOMY = 700                         # a column gets this wide by itself, for a formula or a picture
BACK, SHIFT, CONTROL, ALT = 100, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.AltModifier
TOP_LEFT = Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
HINTS = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing | QPainter.RenderHint.SmoothPixmapTransform


def copied(row):
    return [x if isinstance(x, str) else {**x, "s": [copied(place) for place in x["s"]]} if "s" in x else dict(x) for x in row]


def written(note, spot, wide, picture, boxes=True):
    """How a cell is drawn. Kept until something about it changes."""
    cell = note.cells[spot]
    result = note.results.get(spot)
    side = cell.side or ("right" if note.value(spot) is not None else "centre" if isinstance(result, str) else "")
    key = (wide, side, result, boxes)
    if cell.kept.get("key") != key:
        cell.kept.update(key=key, as_drawn=Written(note.seen(spot), cell.size, cell.bold, side, max(8, wide - 2 * ACROSS), picture, boxes, False))
    return cell.kept["as_drawn"]


class Writer(QWidget):
    """The cell that's being written. The table sends it every key."""
    changed = pyqtSignal()

    def __init__(self, sheet):
        super().__init__(sheet.viewport())
        self.sheet, self.spot = sheet, None
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.IBeamCursor)
        self.setMouseTracking(True)
        self.blink = QTimer(self, interval=max(200, QGuiApplication.styleHints().cursorFlashTime() // 2 or 10 ** 8))
        self.blink.timeout.connect(self.wink)
        self.pull = None
        self.hide()

    # Begin and end

    def begin(self, spot, row, at_end=True):
        cell = self.sheet.note.cell(*spot) or Cell([])
        self.spot, self.cell, self.row = spot, cell, copied(row)
        self.path, self.at, self.anchor = (), len(self.row) if at_end else 0, None
        self.before, self.after, self.typing, self.coming = [], [], False, ""
        self.arrange()
        self.show()
        self.raise_()
        self.blink.start()

    def end(self):
        self.blink.stop()
        self.hide()
        self.spot = self.pull = None

    # Places

    def inside(self, path=None):
        """The list of what's in a place."""
        row = self.row
        path = self.path if path is None else path
        for i in range(0, len(path), 2):
            row = row[path[i]]["s"][path[i + 1]]
        return row

    def every(self, row=None, path=()):
        """Every spot where the cursor can stand, in reading order."""
        row = self.row if row is None else row
        for i, item in enumerate(row):
            yield path, i
            if isinstance(item, dict):
                for number, place in enumerate(item.get("s", ())):
                    yield from self.every(place, (*path, i, number))
        yield path, len(row)

    def span(self):
        """What's selected: a place, and from where to where in it. A box that's only partly selected belongs to it as a whole."""
        if self.anchor is None:
            return self.path, self.at, self.at
        (one, a), (other, b) = self.anchor, (self.path, self.at)
        same = 0
        while same + 2 <= min(len(one), len(other)) and one[same:same + 2] == other[same:same + 2]:
            same += 2
        ends = [(where[same], where[same] + 1) if len(where) > same else (at, at) for where, at in ((one, a), (other, b))]
        return one[:same], min(x for x, _y in ends), max(y for _x, y in ends)

    def selected(self):
        path, start, end = self.span()
        return self.inside(path)[start:end]

    def go(self, path, at, select=False):
        if select and self.anchor is None:
            self.anchor = self.path, self.at
        elif not select:
            self.anchor = None
        self.path, self.at, self.typing = path, at, False
        self.shown_again()

    def step(self, way, select=False, words=False):
        path, start, end = self.span()
        if start != end and not select:
            self.go(path, start if way < 0 else end)
            return
        if words:
            row, at = self.inside(), self.at
            while 0 <= (i := at if way > 0 else at - 1) < len(row) and row[i] == " ":
                at += way
            while 0 <= (i := at if way > 0 else at - 1) < len(row) and isinstance(row[i], str) and row[i] not in " \n":
                at += way
            if at != self.at:
                self.go(self.path, at, select)
                return
        spots = list(self.every())
        now = spots.index((self.path, self.at)) + way
        if 0 <= now < len(spots):
            self.go(*spots[now], select)

    def climb(self, way, select=False):
        """Up or down, to the nearest place there: also from a fraction's upper part to its lower one."""
        here = self.line()
        x = here.spot(self.at)
        middle = here.y - here.up / 2
        near = []
        for line in self.set.places(*self.corner(), self.room()):
            far = (line.y - line.up / 2 - middle) * way
            if far > 1:
                aside = max(line.x - x, x - line.x - line.stops[-1], 0)
                around = len(line.path) < len(here.path) and here.path[:len(line.path)] == line.path    # what's around this place comes last
                near.append((far + 2 * aside + 10000 * around, line))
        if near:
            line = min(near, key=lambda x: x[0])[1]
            self.go(line.path, line.nearest(x), select)

    def line(self, path=None, at=None):
        path, at = self.path if path is None else path, self.at if at is None else at
        fits = [line for line in self.lines if line.path == path and line.start <= at < line.start + len(line.stops)]
        return fits[-1]

    # Changes

    def remember(self, typing=False):
        if not (typing and self.typing):
            self.before.append((copied(self.row), self.path, self.at))
            del self.before[:-300]
        self.typing = typing
        self.after.clear()

    def undo(self, forward=False):
        start, end = (self.after, self.before) if forward else (self.before, self.after)
        if start:
            end.append((self.row, self.path, self.at))
            self.row, self.path, self.at = start.pop()
            self.anchor, self.typing = None, False
            self.arrange()
            self.changed.emit()

    def take_out(self):
        path, start, end = self.span()
        out = self.inside(path)[start:end]
        del self.inside(path)[start:end]
        self.path, self.at, self.anchor = path, start, None
        return out

    def put_in(self, items):
        """Characters and boxes at the cursor, in place of what's selected."""
        self.take_out()
        if self.path:                       # no pictures and no new lines inside a formula
            items = [" " if x == "\n" else x for x in items if not is_picture(x)]
            deep = len(self.path) // 2
            items = [x for x in items if isinstance(x, str) or deep + depth(x) < DEEPEST]
        items = items[:max(0, LONGEST - len(self.row))]
        self.inside()[self.at:self.at] = items
        self.at += len(items)
        self.done()

    def done(self):
        self.anchor = None                  # it could stand behind something that's gone now
        self.arrange()
        self.changed.emit()

    def write(self, text):
        """What someone types."""
        row = self.inside()
        kind = self.kind() if self.path else ""
        if text == " " and kind in ("sup", "sub", "pow", "low") and self.path[-1] == len(self.box()["s"]) - 1 and row and self.at == len(row):
            self.leave_box()                # x² is done
            return
        before = row[self.at - 1] if self.at else " "
        if text == "^" and kind == "partial" and self.path[-1] % 2 == 0 and self.path[-1] < len(self.box()["s"]) - 1 and row and self.at == len(row):
            self.go((*self.path[:-1], self.path[-1] + 1), len(self.box()["s"][self.path[-1] + 1]))     # the power has a place of its own, and counts
        elif text == "^" and self.span()[1] == self.span()[2] and before not in (" ", "\n") and not self.sum():
            self.add(box("sup"))
        elif text == "_" and self.path and before != " ":
            self.add(box("sub"))
        elif text == "/" and self.path:
            self.divide()
        else:
            self.remember(typing=text != " ")
            self.put_in(list(text))

    def sum(self):
        """Whether a sum such as =A1^2 is being written. Then ^ stays as it is."""
        if self.path or not self.row or self.row[0] != "=" or not all(isinstance(x, str) for x in self.row):
            return False
        text = "".join(self.row[:self.at])
        return any(read(text + end, self.sheet.note.point) for end in ("", ")", "))"))

    def kind(self):
        return self.box()["k"]

    def box(self):
        return self.inside(self.path[:-2])[self.path[-2]]

    def leave_box(self):
        self.go(self.path[:-2], self.path[-2] + 1)

    def divide(self):
        """/ in a formula: what's right before it goes above the line."""
        row, start = self.inside(), self.at
        if self.span()[1] == self.span()[2]:
            while start and (isinstance(row[start - 1], dict) or row[start - 1].isalnum() or row[start - 1] in ".,!′" or row[start - 1] == ")"):
                if row[start - 1] == ")":
                    level = 0
                    while start:
                        start -= 1
                        level += {")": 1, "(": -1}.get(row[start], 0) if isinstance(row[start], str) else 0
                        if not level:
                            break
                else:
                    start -= 1
            if start != self.at:
                self.anchor = self.path, start
        self.add(box("frac"))
        above = self.box()["s"][0] if self.path and self.kind() == "frac" else []
        if len(above) > 2 and above[0] == "(" and above[-1] == ")" and sum({"(": 1, ")": -1}.get(x, 0) if isinstance(x, str) else 0 for x in above[:-1]) == 1 and ")" not in above[:-1]:
            del above[0], above[-1]
            self.done()

    def add(self, new):
        """A box. What's selected goes into it, and the cursor to its first empty place."""
        if len(self.path) // 2 + depth(new) >= DEEPEST:
            return
        self.remember()
        chosen = [x for x in self.take_out() if not is_picture(x) and x != "\n"]
        new, row = copied([new])[0], self.inside()
        if new["k"] in ("sup", "sub") and (chosen or not self.at or row[self.at - 1] in (" ", "\n") or is_picture(row[self.at - 1])):
            new = box({"sup": "pow", "sub": "low"}[new["k"]], [], new["s"][0])      # there's nothing yet that it could stand at
        if chosen and new.get("s"):
            if len(self.path) // 2 + 1 + max(map(depth, chosen)) < DEEPEST:
                new["s"][BOXES[new["k"]][1]] = chosen
        row.insert(self.at, new)
        first = next((number for number, place in enumerate(new.get("s", ())) if not place), None)
        if first is None:
            self.at += 1
        else:
            self.path, self.at = (*self.path, self.at, first), 0
        self.done()

    def erase(self, way):
        path, start, end = self.span()
        if start != end:
            self.remember()
            self.take_out()
            self.done()
            return
        row = self.inside()
        at = self.at - 1 if way < 0 else self.at
        if 0 <= at < len(row):
            item = row[at]
            if isinstance(item, str) or not any(item.get("s", ())):         # an empty box or a picture goes as a whole
                self.remember(typing=isinstance(item, str))
                del row[at]
                self.at = at
                self.done()
            else:                                                           # one with something in it is entered
                number = len(item["s"]) - 1 if way < 0 else 0
                self.go((*self.path, at, number), len(item["s"][number]) if way < 0 else 0)
        elif self.path:
            outside, i, number = self.path[:-2], self.path[-2], self.path[-1]
            places = self.box()["s"]
            if not any(places) or not (0 <= number + way < len(places)):
                self.remember()             # the box goes, and what was in it stays
                rest = [x for place in places for x in place]
                self.inside(outside)[i:i + 1] = rest
                self.path, self.at = outside, i + (0 if way < 0 else len(rest))
                self.done()
            else:
                self.go((*outside, i, number + way), len(places[number + way]) if way < 0 else 0)

    def next_place(self, way):
        """The Tab key goes from one place of a formula to the next, and out of it after the last."""
        item, spots = self.path[0], list(self.every())
        now = spots.index((self.path, self.at if way > 0 else 0))
        rest = spots[now + 1:] if way > 0 else spots[:now][::-1]
        found = next((path for path, at in rest if at == 0 and path[:1] == (item,)), None)
        if found:
            self.go(found, len(self.inside(found)))
        else:
            self.go((), item + (way > 0))

    def table(self, kinds=("table", "cases")):
        """The innermost matrix, or other box of these kinds, around the cursor, and how long the way to it is."""
        for end in range(len(self.path), 0, -2):
            made = self.inside(self.path[:end - 2])[self.path[end - 2]]
            if made["k"] in kinds:
                return made, end
        return None, 0

    def resize_table(self, rows=0, columns=0):
        """One more row or column after the cursor's, or one less."""
        made, end = self.table()
        if not made or columns and made["k"] == "cases":
            return
        grid, wide = lines(made["s"], made["c"]), made["c"]
        row, column = divmod(self.path[end - 1], wide)
        if rows + columns < 0 and (len(grid) if rows else wide) == 1 or rows > 0 and len(grid) >= 30 or columns > 0 and wide >= 30:
            return
        self.remember()
        if rows > 0:
            grid.insert(row + 1, [[] for _place in range(wide)])
            row += 1
        elif rows < 0:
            del grid[row]
            row = min(row, len(grid) - 1)
        elif columns > 0:
            column += 1
            for line in grid:
                line.insert(column, [])
        else:
            for line in grid:
                del line[column]
            column = min(column, wide - 2)
        if "v" in made and columns and column <= made["v"] - (columns < 0):
            made["v"] += columns
            if not made["v"]:
                del made["v"]
        made["c"], made["s"] = wide + columns, [place for line in grid for place in line]
        self.path, self.at, self.anchor = (*self.path[:end - 1], row * made["c"] + column), 0, None
        self.at = len(self.inside())
        self.done()

    def more_variables(self, change):
        """One more x after the cursor's in ∂²/∂x∂y, or one more integral around the others. Or one less."""
        made, end = self.table(MORE)
        if not made or not 1 <= (many := variables(made)) + change <= MOST_VARIABLES:
            return
        self.remember()
        places, number = made["s"], 0
        if made["k"] == "ints":
            if change > 0:
                places[:0] = [[], []]
                places.append([])
            else:
                del places[-1], places[:2]
        else:
            now = min(self.path[end - 1] // 2, many - 1)
            if change > 0:
                places[2 * now + 2:2 * now + 2] = [[], []]
                number = 2 * now + 2
            else:
                del places[2 * now:2 * now + 2]
                number = 2 * min(now, many - 2)
        self.path = *self.path[:end - 1], number
        self.at = len(self.inside())
        self.done()

    # Keys

    def key(self, event):
        """False if the key wasn't for the cell. A pair of numbers: the cell is done, and the table goes on there."""
        key, mods = event.key(), event.modifiers()
        select, words = bool(mods & SHIFT), bool(mods & CONTROL)
        for wanted, run in ((QKeySequence.StandardKey.Undo, self.undo), (QKeySequence.StandardKey.Redo, lambda: self.undo(True)), (QKeySequence.StandardKey.SelectAll, self.all),
                            (QKeySequence.StandardKey.Copy, self.copy), (QKeySequence.StandardKey.Cut, self.cut), (QKeySequence.StandardKey.Paste, self.sheet.paste)):
            if event.matches(wanted):
                run()
                return True
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if not mods & (SHIFT | ALT | CONTROL):
                return 1, 0
            if self.path:
                if self.table(MORE)[1] > self.table()[1]:
                    self.more_variables(1)
                else:
                    self.resize_table(rows=1)
            else:
                self.remember()
                self.put_in(["\n"])
        elif key == Qt.Key.Key_Tab:
            if not self.path:
                return 0, 1
            self.next_place(1)
        elif key == Qt.Key.Key_Backtab:
            if not self.path:
                return 0, -1
            self.next_place(-1)
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            self.step(1 if key == Qt.Key.Key_Right else -1, select, words)
        elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self.climb(1 if key == Qt.Key.Key_Down else -1, select)
        elif key in (Qt.Key.Key_Home, Qt.Key.Key_End):
            line = self.line()
            if words:
                self.go((), 0 if key == Qt.Key.Key_Home else len(self.row), select)
            else:
                self.go(self.path, line.start if key == Qt.Key.Key_Home else line.start + len(line.stops) - 1, select)
        elif key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            if words and self.span()[1] == self.span()[2]:
                self.step(-1 if key == Qt.Key.Key_Backspace else 1, True, True)
            self.erase(-1 if key == Qt.Key.Key_Backspace else 1)
        elif types(event):
            self.write(event.text())
        else:
            return False
        return True

    def all(self):
        """First everything in this place, then the whole cell."""
        path, start, end = self.span()
        if self.path and (start, end) != (0, len(self.inside(path))):
            self.anchor, self.at = (self.path, 0), len(self.inside())
        else:
            self.path, self.anchor, self.at = (), ((), 0), len(self.row)
        self.shown_again()

    def copy(self):
        if row := self.selected():
            self.sheet.to_clipboard([[Cell(copied(row))]], (0, 0))

    def cut(self):
        self.copy()
        if self.selected():
            self.erase(-1)

    def composed(self, event):
        """Chinese and other typing with several keys for one character, and accents."""
        if event.commitString():
            self.coming = ""
            for letter in [event.commitString()] if len(event.commitString()) > 1 else event.commitString():
                self.write(letter)
        self.coming = event.preeditString()
        self.arrange()

    # Drawing

    def corner(self):
        return ACROSS, self.top

    def room(self):
        return self.width() - 2 * ACROSS

    def arrange(self):
        """Sets everything again after a change. The cell grows with what's in it."""
        self.typing = self.typing and bool(self.before)
        frame, note = self.sheet.frame_of(self.spot), self.sheet.note
        row = self.inside()
        if self.coming:
            row[self.at:self.at] = list(self.coming)
        text = "".join(self.row) if all(isinstance(x, str) for x in self.row) else None
        side = self.cell.side
        self.set = Written(self.row, self.cell.size, self.cell.bold, side, max(8, frame.width() - 2 * ACROSS), self.sheet.picture)
        if text is None and (least := min(self.set.least(), ROOMY)) > self.set.room:
            self.set = Written(self.row, self.cell.size, self.cell.bold, side, least + 1, self.sheet.picture)
        self.formula = bool(text and read(text, note.point))
        self.top = UPON
        self.setGeometry(QRect(frame.topLeft(), frame.size().expandedTo(self.size_needed())))
        self.lines = self.set.places(*self.corner(), self.room())
        if self.coming:
            del row[self.at:self.at + len(self.coming)]
        self.shown_again()

    def size_needed(self):
        return QSize(round(self.set.wide) + 2 * ACROSS + 2, round(self.set.high) + 2 * UPON + 1)

    def shown_again(self):
        self.lit = True
        self.blink.start()
        self.update()
        self.sheet.follow(self.caret())
        self.sheet.cursor_moved.emit()

    def wink(self):
        self.lit = not self.lit
        self.update()

    def caret(self):
        at = self.at + len(self.coming)
        line = self.line(at=at)
        return QRectF(line.spot(at) - .75, line.y - line.up, 1.5, line.up + line.down)

    def photo_box(self):
        """Where the chosen picture is, if exactly one is chosen."""
        path, start, end = self.span()
        if path or end - start != 1 or not is_picture(self.row[start]):
            return None
        line = next(line for line in self.lines if not line.path and line.start <= start < line.start + len(line.stops) - 1)
        item = self.row[start]
        return QRectF(line.spot(start), line.y - item["h"], item["w"], item["h"])

    def paintEvent(self, _event):
        p, c = QPainter(self), colours()
        p.setRenderHints(HINTS)
        p.fillRect(self.rect(), c.card)
        path, start, end = self.span()
        if start != end:
            for line in self.lines:
                if line.path == path and line.start <= end and line.start + len(line.stops) - 1 >= start:
                    left, right = line.spot(max(start, line.start)), line.spot(min(end, line.start + len(line.stops) - 1))
                    p.fillRect(QRectF(left, line.y - line.up, right - left, line.up + line.down), mix(c.card, c.main, .28))
        if self.path:                       # which place of the formula this is
            line = self.line()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(mix(c.card, c.main, .12))
            if start == end:
                p.drawRoundedRect(QRectF(line.x - 2, line.y - line.up - 1, max(line.stops[-1], 8) + 4, line.up + line.down + 2), 3, 3)
        p.setPen(c.blue if self.formula else c.ink)
        self.set.draw(p, *self.corner(), self.room())
        caret = self.caret()
        if self.coming:
            line = self.line()
            p.fillRect(QRectF(line.spot(self.at), line.y + 2, caret.x() - line.spot(self.at), 1), c.ink)
        if self.lit:
            p.fillRect(caret, c.ink)
        if photo := self.photo_box():
            p.setPen(QPen(c.main, 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(photo)
            p.setBrush(c.main)
            p.setPen(QPen(c.card, 1.5))
            p.drawEllipse(photo.bottomRight() - QPointF(5, 5), 6, 6)
        p.setPen(QPen(c.main, 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(self.rect()).adjusted(1, 1, -1, -1))

    # Mouse

    def under(self, point):
        """The place that's nearest to a point, and the character there."""
        def far(line):
            across = max(line.x - 2 - point.x(), point.x() - line.x - line.stops[-1] - 2, 0)
            down = max(line.y - line.up - point.y(), point.y() - line.y - line.down, 0)
            return across + 3 * down if line.path else down * 3, -len(line.path)
        line = min(self.lines, key=far)
        return line.path, line.nearest(point.x())

    def on_handle(self, point):
        photo = self.photo_box()
        return photo and (point - photo.bottomRight()).manhattanLength() < 24

    def mousePressEvent(self, event):
        point = event.position()
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.on_handle(point):
            self.remember()
            self.pull = self.span()[1]
            return
        for line in self.lines:             # a picture is chosen as a whole
            for i in range(len(line.stops) - 1):
                item = self.row[line.start + i] if not line.path and line.start + i < len(self.row) else None
                if is_picture(item) and QRectF(line.x + line.stops[i], line.y - item["h"], item["w"], item["h"]).contains(point):
                    self.go((), line.start + i)
                    self.go((), line.start + i + 1, True)
                    return
        self.go(*self.under(point), bool(event.modifiers() & SHIFT))

    def mouseMoveEvent(self, event):
        point = event.position()
        if self.pull is not None:
            item, photo = self.row[self.pull], self.photo_box()
            wide = min(max(16, point.x() - photo.x()), WIDEST)
            item["h"], item["w"] = max(1, round(item["h"] * wide / item["w"], 2)), round(wide, 2)
            self.arrange()
        elif event.buttons() & Qt.MouseButton.LeftButton:
            self.go(*self.under(point), True)
        else:
            self.setCursor(Qt.CursorShape.SizeFDiagCursor if self.on_handle(point) else Qt.CursorShape.IBeamCursor)

    def mouseReleaseEvent(self, _event):
        if self.pull is not None:
            self.pull = None
            self.changed.emit()

    def mouseDoubleClickEvent(self, event):
        path, at = self.under(event.position())
        row, start, end = self.inside(path), at, at
        while start and isinstance(row[start - 1], str) and row[start - 1].isalnum():
            start -= 1
        while end < len(row) and isinstance(row[end], str) and row[end].isalnum():
            end += 1
        self.go(path, start)
        self.go(path, end, True)


def types(event):
    """Whether a key writes something. AltGr is Ctrl and Alt on some keyboards."""
    text, mods = event.text(), event.modifiers()
    return bool(text) and text.isprintable() and (not mods & CONTROL or bool(mods & ALT))


def depth(item):
    return 1 + max((depth(x) for place in item.get("s", ()) for x in place), default=0) if isinstance(item, dict) else 0


class Model(QAbstractTableModel):
    """How large the sheet is, and what a screen reader says about its cells."""

    def __init__(self, sheet):
        super().__init__(sheet)
        self.sheet, self.rows, self.columns = sheet, BACK, 26

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else self.rows

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else self.columns

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.AccessibleTextRole):
            return plain(self.sheet.note.seen((index.row(), index.column())))
        return None

    def headerData(self, section, direction, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            return letters(section) if direction == Qt.Orientation.Horizontal else str(section + 1)
        return None

    def flags(self, _index):
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable

    def reach(self, rows, columns):
        rows, columns = min(ROWS, rows), min(COLUMNS, columns)
        if rows > self.rows:
            self.beginInsertRows(QModelIndex(), self.rows, rows - 1)
            self.rows = rows
            self.endInsertRows()
        if columns > self.columns:
            self.beginInsertColumns(QModelIndex(), self.columns, columns - 1)
            self.columns = columns
            self.endInsertColumns()


class Painter(QStyledItemDelegate):
    """Draws a cell."""

    def __init__(self, sheet):
        super().__init__(sheet)
        self.sheet = sheet

    def paint(self, p, option, index):
        c, spot, sheet = colours(), (index.row(), index.column()), self.sheet
        now = sheet.currentIndex()
        if sheet.selectionModel().isSelected(index) and index != now:
            shade = QColor(c.main)
            shade.setAlphaF(.16)
            p.fillRect(option.rect, shade)
        if (cell := sheet.note.cells.get(spot)) and cell.row and sheet.writer.spot != spot:
            made = written(sheet.note, spot, sheet.columnWidth(spot[1]), sheet.picture)
            p.save()
            p.setClipRect(option.rect)
            p.setRenderHints(HINTS)
            p.setPen(c.bad if isinstance(sheet.note.results.get(spot), str) else c.ink)
            made.draw(p, option.rect.x() + ACROSS, option.rect.y() + UPON)
            p.restore()
        if index == now:
            p.save()
            p.setPen(QPen(c.main if sheet.hasFocus() else c.edge, 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(option.rect.adjusted(1, 1, -1, -1))
            p.restore()


class Head(QHeaderView):
    """A, B, C above and 1, 2, 3 at the left. Those of the chosen cells stand out."""

    def __init__(self, direction, sheet):
        super().__init__(direction, sheet)
        self.sheet = sheet
        self.setSectionsClickable(True)
        self.setHighlightSections(True)
        self.setMinimumSectionSize(16)

    def paintSection(self, p, box, section):
        c = colours()
        top, bottom, left, right = self.sheet.area()
        chosen = left <= section <= right if self.orientation() == Qt.Orientation.Horizontal else top <= section <= bottom
        p.save()
        p.fillRect(box, c.pale if chosen else c.face)
        p.setPen(QPen(c.rim, 1))
        p.drawLine(box.bottomLeft(), box.bottomRight())
        p.drawLine(box.topRight(), box.bottomRight())
        p.setPen(c.ink if chosen else c.quiet)
        font = p.font()
        font.setBold(chosen)
        p.setFont(font)
        p.drawText(box, Qt.AlignmentFlag.AlignCenter, self.model().headerData(section, self.orientation()))
        p.restore()

    def paintEvent(self, event):
        QPainter(self.viewport()).fillRect(event.rect(), colours().face)
        super().paintEvent(event)

    def mousePressEvent(self, event):
        self.sheet.finish()
        self.sheet.pulled = None
        super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        section = self.logicalIndexAt(event.pos())
        if section >= 0:
            self.sheet.lines_menu(self.orientation() == Qt.Orientation.Vertical, section, event.globalPos())


class Sheet(QTableView):
    """The table."""
    edited, cursor_moved, chosen = pyqtSignal(), pyqtSignal(), pyqtSignal()
    dropped = pyqtSignal(list)              # files of pictures
    corner = None                           # Qt asks eventFilter before everything is there

    def __init__(self):
        super().__init__()
        self.note, self.photos, self.quietly = Note(), {}, False
        self.setHorizontalHeader(Head(Qt.Orientation.Horizontal, self))
        self.setVerticalHeader(Head(Qt.Orientation.Vertical, self))
        self.setModel(Model(self))
        self.setItemDelegate(Painter(self))
        look = QPalette()                   # Qt would fill the chosen cells before Painter draws them
        look.setColor(QPalette.ColorRole.Highlight, QColor(0, 0, 0, 0))
        self.setPalette(look)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ContiguousSelection)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setCornerButtonEnabled(False)
        self.setTabKeyNavigation(True)
        self.setAcceptDrops(True)
        self.setShowGrid(False)             # drawn below: Qt's would cover the chosen cell's edge
        self.horizontalHeader().setDefaultSectionSize(WIDE)
        self.verticalHeader().setDefaultSectionSize(HIGH)
        self.verticalHeader().setFixedWidth(44)
        self.setVerticalScrollBar(Slider())
        self.setHorizontalScrollBar(Slider(Qt.Orientation.Horizontal))
        self.setCornerWidget(QWidget())
        self.corner = self.findChild(QAbstractButton)
        self.corner.installEventFilter(self)
        self.writer = Writer(self)
        self.writer.changed.connect(self.edited)
        self.horizontalHeader().sectionResized.connect(lambda number, _old, new: self.resized(self.note.wide, number, new))
        self.verticalHeader().sectionResized.connect(lambda number, _old, new: self.resized(self.note.high, number, new))
        self.verticalScrollBar().valueChanged.connect(self.near_the_end)
        self.horizontalScrollBar().valueChanged.connect(self.near_the_end)
        self.again = QTimer(self, interval=60, singleShot=True)
        self.again.timeout.connect(self.fit_rows)
        self.pulled = None
        self.horizontalHeader().sectionHandleDoubleClicked.connect(lambda number: self.fit(False, number, number))
        self.verticalHeader().sectionHandleDoubleClicked.connect(lambda number: self.fit(True, number, number))

    def eventFilter(self, seen, event):
        if seen is self.corner and event.type() == event.Type.Paint:
            QPainter(seen).fillRect(seen.rect(), colours().face)
            return True
        return super().eventFilter(seen, event)

    # The note

    def show_note(self, note):
        self.finish(False)
        self.note, self.photos = note, {}
        self.quietly = True
        rows, columns = note.used()
        model = self.model()
        model.beginResetModel()
        model.rows, model.columns = min(ROWS, max(BACK, rows + 40)), min(COLUMNS, max(26, columns + 6))
        model.endResetModel()
        self.quietly = False
        self.sizes()
        self.setCurrentIndex(model.index(0, 0))
        self.scrollToTop()

    def sizes(self):
        """The columns' widths and the rows' heights, from the note."""
        self.quietly = True
        if self.note.wide:
            self.model().reach(0, max(self.note.wide) + 1)
        for column in range(self.model().columns):
            if self.columnWidth(column) != (wide := self.note.wide.get(column, WIDE)):
                self.setColumnWidth(column, wide)
        self.quietly = False
        self.fit_rows()

    def fit_rows(self, only=None):
        """Each row is as high as its highest cell."""
        needed = {}
        for spot, cell in self.note.cells.items():
            if cell.row and (only is None or spot[0] in only):
                needed[spot[0]] = max(needed.get(spot[0], 0), round(written(self.note, spot, self.columnWidth(spot[1]), self.picture).high) + 2 * UPON + 1)
        self.quietly = True
        for row in range(self.model().rows) if only is None else only:
            high = max(HIGH if row not in self.note.high else 0, needed.get(row, 0), self.note.high.get(row, 0))
            if self.rowHeight(row) != high:
                self.setRowHeight(row, high)
        self.quietly = False
        self.viewport().update()
        if self.writer.spot:
            self.writer.arrange()

    def resized(self, sizes, number, new):
        if self.quietly:
            return
        if (sizes is self.note.wide, number) != self.pulled:        # one step back for the whole pull
            self.pulled = sizes is self.note.wide, number
            self.note.remember()
        sizes[number] = min(max(new, 24 if sizes is self.note.wide else 16), WIDEST)
        self.again.start()
        self.edited.emit()

    def near_the_end(self):
        if not self.quietly:
            up, side = self.verticalScrollBar(), self.horizontalScrollBar()
            model = self.model()
            model.reach(model.rows + (60 if up.maximum() and up.value() >= up.maximum() - 60 else 0), model.columns + (6 if side.maximum() and side.value() >= side.maximum() - 60 else 0))
        if self.writer.spot:
            self.writer.move(self.frame_of(self.writer.spot).topLeft())

    def updateGeometries(self):
        super().updateGeometries()
        if getattr(self, "writer", None) and self.writer.spot:
            self.writer.move(self.frame_of(self.writer.spot).topLeft())

    def picture(self, file):
        """One of the note's pictures, ready to be drawn."""
        if file not in self.photos:
            self.photos[file] = QImage.fromData(self.note.pictures.get(file, b""))
        return self.photos[file]

    def area(self):
        """The chosen cells: first and last row, first and last column."""
        chosen = self.selectionModel().selection() if self.selectionModel() else []
        now = self.currentIndex()
        if not len(chosen):
            return now.row(), now.row(), now.column(), now.column()
        return min(x.top() for x in chosen), max(x.bottom() for x in chosen), min(x.left() for x in chosen), max(x.right() for x in chosen)

    def now(self):
        return max(0, self.currentIndex().row()), max(0, self.currentIndex().column())

    def frame_of(self, spot):
        return self.visualRect(self.model().index(*spot))

    # Writing

    def begin(self, afresh=False):
        """Writes in the chosen cell, at the end of what's there, or from the beginning."""
        if self.writer.spot is None:
            spot = self.now()
            self.scrollTo(self.model().index(*spot))
            cell = self.note.cell(*spot)
            self.writer.begin(spot, cell.row if cell and not afresh else [])
            self.updateMicroFocus()

    def finish(self, keep=True):
        """The cell is done."""
        writer = self.writer
        if writer.spot is None:
            return
        spot, row = writer.spot, writer.row
        old = self.note.cell(*spot)
        writer.end()
        if keep and row != (old.row if old else []):
            cell = (old or Cell([])).but(row=row)
            self.note.put({spot: cell})
            self.widen(spot)
            self.changed([spot[0]])
        self.viewport().update()
        self.cursor_moved.emit()

    def widen(self, spot):
        """A formula or a picture that doesn't fit makes its column wider. Words go on below instead."""
        cell = self.note.cell(*spot)
        if not cell or not cell.row:
            return
        wide = written(self.note, spot, self.columnWidth(spot[1]), self.picture).least() + 2 * ACROSS + 2
        if wide > self.columnWidth(spot[1]) and cell.text is None:
            self.quietly = True
            self.note.wide[spot[1]] = min(round(wide), max(ROOMY, self.columnWidth(spot[1])))
            self.setColumnWidth(spot[1], self.note.wide[spot[1]])
            self.quietly = False
            self.again.start()

    def changed(self, rows=None):
        used = self.note.used()
        self.model().reach(used[0] + 10, used[1] + 2)
        self.fit_rows(rows)
        self.viewport().update()
        self.edited.emit()

    def insert(self, what):
        """Signs, and perhaps a box after them, where the cursor is. If no cell is being written, the chosen one is."""
        self.begin()
        self.writer.coming = ""
        signs = [x for x in what if isinstance(x, str)] if isinstance(what, (str, list)) else []
        if signs:
            self.writer.remember()
            self.writer.put_in(signs)
        if isinstance(what, dict):
            self.writer.add(what)
        elif len(signs) < len(what):        # whole boxes first, and the last one takes the cursor
            for made in what[:-1]:
                if isinstance(made, dict):
                    self.writer.put_in(copied([made]))
            self.writer.add(what[-1])
        self.setFocus()

    def insert_photos(self, photos):
        """Pictures as (data, ending, width, height). They get no wider than the cells usually are for one."""
        self.begin()
        for data, ending, wide, high in photos:
            share = min(1, 360 / wide, 480 / high)
            item = {"k": "image", "f": self.note.add_picture(data, ending), "w": max(1, round(wide * share, 2)), "h": max(1, round(high * share, 2))}
            if self.writer.path:
                self.writer.go((), self.writer.path[0] + 1)
            self.writer.remember()
            self.writer.put_in([item])
        self.finish()
        self.setFocus()

    def follow(self, caret):
        """Keeps the cursor in sight."""
        box = caret.toRect().translated(self.writer.pos()).adjusted(-8, -8, 8, 8)
        room = self.viewport().rect()
        for bar, start, end, first, last in ((self.verticalScrollBar(), box.top(), box.bottom(), room.top(), room.bottom()),
                                             (self.horizontalScrollBar(), box.left(), box.right(), room.left(), room.right())):
            if end > last:
                bar.setValue(bar.value() + end - last)
            elif start < first:
                bar.setValue(bar.value() + start - first)
        self.updateMicroFocus()

    def move_to(self, down, across):
        row, column = self.now()
        row, column = min(max(0, row + down), ROWS - 1), min(max(0, column + across), COLUMNS - 1)
        self.model().reach(row + 2, column + 2)
        self.setCurrentIndex(self.model().index(row, column))

    def event(self, event):
        # The Tab key and keys such as Ctrl+C belong to the cell, before anything else in the window takes them.
        if event.type() == event.Type.ShortcutOverride and (self.writer.spot or types(event)) and event.key() != Qt.Key.Key_Escape:
            if types(event) or any(event.matches(x) for x in (QKeySequence.StandardKey.Undo, QKeySequence.StandardKey.Redo, QKeySequence.StandardKey.SelectAll, QKeySequence.StandardKey.Copy,
                                                             QKeySequence.StandardKey.Cut, QKeySequence.StandardKey.Paste)):
                event.accept()
                return True
        return super().event(event)

    def focusNextPrevChild(self, _forward):
        return False                        # Tab goes to the next cell

    def keyPressEvent(self, event):
        key, mods = event.key(), event.modifiers()
        if key == Qt.Key.Key_Y and mods == CONTROL:       # the bar promises Ctrl+Y even where Qt only knows Ctrl+Shift+Z
            self.go_back(True)
            return
        if self.writer.spot:
            if key == Qt.Key.Key_Escape:
                self.finish(False)
                self.edited.emit()
                return
            went = self.writer.key(event)
            if isinstance(went, tuple):
                self.finish()
                self.move_to(*went)
            return
        matches = event.matches
        if matches(QKeySequence.StandardKey.Copy):
            self.copy()
        elif matches(QKeySequence.StandardKey.Cut):
            self.copy()
            self.clear()
        elif matches(QKeySequence.StandardKey.Paste):
            self.paste()
        elif matches(QKeySequence.StandardKey.Undo):
            self.go_back()
        elif matches(QKeySequence.StandardKey.Redo):
            self.go_back(True)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.move_to(-1 if mods & SHIFT else 1, 0)
        elif key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            self.move_to(0, 1 if key == Qt.Key.Key_Tab else -1)
        elif key == Qt.Key.Key_F2:
            self.begin()
        elif mods == CONTROL and key in (Qt.Key.Key_D, Qt.Key.Key_R):
            self.fill(key == Qt.Key.Key_D)
        elif key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.clear()
        elif types(event):
            self.begin(True)
            self.writer.key(event)
        else:
            super().keyPressEvent(event)

    def inputMethodEvent(self, event):
        if event.commitString() or event.preeditString():
            self.begin(True)
        if self.writer.spot:
            self.writer.composed(event)
        event.accept()

    def inputMethodQuery(self, what):
        if what == Qt.InputMethodQuery.ImEnabled:
            return True
        if self.writer.spot and what == Qt.InputMethodQuery.ImCursorRectangle:
            corner = self.viewport().mapTo(self, self.writer.pos())
            return self.writer.caret().translated(QPointF(corner))
        return super().inputMethodQuery(what)

    def mousePressEvent(self, event):
        self.finish()
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.indexAt(event.position().toPoint()).isValid():
            self.begin()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.viewport().update()

    def currentChanged(self, now, before):
        super().currentChanged(now, before)
        self.viewport().update()            # the border of the one before, and the letters above
        for head in (self.horizontalHeader(), self.verticalHeader()):
            head.viewport().update()
        self.cursor_moved.emit()

    def selectionChanged(self, now, before):
        super().selectionChanged(now, before)
        self.chosen.emit()
        for head in (self.horizontalHeader(), self.verticalHeader()):
            head.viewport().update()

    def paintEvent(self, event):
        p, c, room = QPainter(self.viewport()), colours(), event.rect()
        p.setPen(QPen(mix(c.card, c.rim, .8), 1))
        columns, rows = self.horizontalHeader(), self.verticalHeader()
        for i in range(max(0, columns.visualIndexAt(room.left())), self.model().columns):
            x = columns.sectionViewportPosition(i) + columns.sectionSize(i) - 1
            if x > room.right():
                break
            p.drawLine(x, room.top(), x, room.bottom())
        for i in range(max(0, rows.visualIndexAt(room.top())), self.model().rows):
            y = rows.sectionViewportPosition(i) + rows.sectionSize(i) - 1
            if y > room.bottom():
                break
            p.drawLine(room.left(), y, room.right(), y)
        p.end()
        super().paintEvent(event)

    # Whole cells

    def go_back(self, forward=False):
        if self.writer.spot:
            self.writer.undo(forward)
        elif self.note.go_back(forward):
            self.sizes()
            self.changed()

    def clear(self):
        top, bottom, left, right = self.area()
        there = {spot: cell.but(row=[]) for spot, cell in self.note.cells.items() if top <= spot[0] <= bottom and left <= spot[1] <= right and cell.row}
        if there:
            self.note.put(there)
            self.changed()

    def fill(self, down):
        """The first chosen row goes into the ones below it, or the first column into the ones beside it. Of a single one, what's before it goes in."""
        top, bottom, left, right = self.area()
        first, last = (top, bottom) if down else (left, right)
        if first == last:
            first -= 1
        if first < 0:
            return
        rows, columns = self.note.used()    # of a whole row or column, only as far as there's something in the note
        if down:
            last, right = min(last, rows - 1) if last == self.model().rows - 1 else last, min(right, columns - 1)
        else:
            last, bottom = min(last, columns - 1) if last == self.model().columns - 1 else last, min(bottom, rows - 1)
        new = {}
        for across in range(left, right + 1) if down else range(top, bottom + 1):
            source = self.note.cell(*((first, across) if down else (across, first)))
            for to in range(first + 1, last + 1):
                cell = source
                if cell and cell.text and cell.text[0] == "=":
                    cell = cell.but(row=list(moved(cell.text, to - first if down else 0, 0 if down else to - first, self.note.point)))
                new[(to, across) if down else (across, to)] = cell
        if new:
            self.note.put(new)
            for spot in new:
                self.widen(spot)
            self.changed()

    def numbers(self):
        """The numbers in the chosen cells."""
        top, bottom, left, right = self.area()
        found = (self.note.value(spot) for spot in self.note.cells if top <= spot[0] <= bottom and left <= spot[1] <= right)
        return [x for x in found if x is not None]

    def look(self, what):
        """Changes how the chosen cells look: what(cell) is the new one."""
        writing = self.writer.spot
        self.finish()
        top, bottom, left, right = self.area()
        if (bottom - top + 1) * (right - left + 1) <= 20000:
            spots = [(row, column) for row in range(top, bottom + 1) for column in range(left, right + 1)]
        else:                               # a whole column: only what's in it
            spots = [spot for spot in self.note.cells if top <= spot[0] <= bottom and left <= spot[1] <= right]
        self.note.put({spot: what(self.note.cell(*spot) or Cell([])) for spot in spots})
        self.changed()
        if writing:
            self.begin()
        self.setFocus()

    def shift(self, rows, at, count):
        self.finish()
        self.note.shift(at, count, rows)
        self.sizes()
        self.changed()

    def lines_menu(self, rows, section, where):
        """For a row's number or a column's letter."""
        top, bottom, left, right = self.area()
        first, last = (top, bottom) if rows else (left, right)
        if not first <= section <= last:
            (self.selectRow if rows else self.selectColumn)(section)
            first = last = section
        count = last - first + 1
        menu = QMenu(self)
        menu.addAction(_("Insert above") if rows else _("Insert to the left"), lambda: self.shift(rows, first, count))
        menu.addAction(_("Insert below") if rows else _("Insert to the right"), lambda: self.shift(rows, last + 1, count))
        menu.addAction(_("Delete these rows") if rows else _("Delete these columns"), lambda: self.shift(rows, first, -count))
        menu.addSeparator()
        menu.addAction(_("Fit the size to what's inside"), lambda: self.fit(rows, first, last))
        menu.exec(where)

    def fit(self, rows, first, last):
        self.finish()
        self.note.remember()
        for number in range(first, last + 1):
            if rows:
                self.note.high.pop(number, None)
                continue
            most = [Written(self.note.seen(spot), cell.size, cell.bold, "", 0, self.picture).wide for spot, cell in self.note.cells.items() if spot[1] == number and cell.row]
            self.note.wide[number] = min(ROOMY, max(40, round(max(most)) + 2 * ACROSS + 3)) if most else WIDE
        self.sizes()
        self.edited.emit()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        if self.writer.spot:
            menu.addAction(_("Cut"), self.writer.cut)
            menu.addAction(_("Copy"), self.writer.copy)
        else:
            menu.addAction(_("Cut"), lambda: (self.copy(), self.clear()))
            menu.addAction(_("Copy"), self.copy)
        menu.addAction(_("Paste"), self.paste)
        if not self.writer.spot:
            top, bottom, left, right = self.area()
            menu.addSeparator()
            if bottom > top:
                menu.addAction(_("Fill down") + "\tCtrl+D", lambda: self.fill(True))
            if right > left:
                menu.addAction(_("Fill to the right") + "\tCtrl+R", lambda: self.fill(False))
            menu.addAction(_("Insert a row above"), lambda: self.shift(True, top, 1))
            menu.addAction(_("Insert a column to the left"), lambda: self.shift(False, left, 1))
        menu.exec(event.globalPos())

    # The clipboard

    def copy(self):
        top, bottom, left, right = self.area()
        full = [spot for spot in self.note.cells if top <= spot[0] <= bottom and left <= spot[1] <= right]
        if full:                            # of a whole column, only as far as there's something in it
            bottom = max(top, min(bottom, max(row for row, _column in full)))
            right = max(left, min(right, max(column for _row, column in full)))
            self.to_clipboard([[self.note.cell(row, column) or Cell([]) for column in range(left, right + 1)] for row in range(top, bottom + 1)], (top, left))

    def to_clipboard(self, grid, corner):
        needed = set().union(*(pictures_in(cell.row) for line in grid for cell in line))
        data, one = QMimeData(), len(grid) == len(grid[0]) == 1
        data.setData(CELLS, QByteArray(json.dumps({
            "from": corner, "point": self.note.point, "cells": [[{"c": packed(cell.row), "b": cell.bold, "z": cell.size, "a": cell.side} for cell in line] for line in grid],
            "pictures": {file: bytes(QByteArray(self.note.pictures[file]).toBase64()).decode() for file in needed if file in self.note.pictures}}).encode()))
        if one:
            data.setText(plain(self.note.seen(corner)) if corner in self.note.results and self.note.cell(*corner) is grid[0][0] else plain(grid[0][0].row))
        else:
            def said(row, column):
                text = plain(self.note.seen((corner[0] + row, corner[1] + column)))
                return '"' + text.replace('"', '""') + '"' if re.search('[\t\n"]', text) else text
            data.setText("\n".join("\t".join(said(r, c) for c in range(len(line))) for r, line in enumerate(grid)))
        if one and len(grid[0][0].row) == 1 and needed:
            data.setImageData(self.picture(next(iter(needed))))
        QGuiApplication.clipboard().setMimeData(data)

    def paste(self):
        self.take(QGuiApplication.clipboard().mimeData())

    def take(self, data):
        """Anything from elsewhere loses its fonts and colours: here, everything is in Calibri."""
        if data is None:
            return
        if data.hasFormat(CELLS) and self.take_cells(bytes(data.data(CELLS))):
            return
        files = [x.toLocalFile() for x in data.urls() if x.isLocalFile()]
        if files:
            self.dropped.emit(files)
        elif data.hasText() and data.text().strip():
            self.take_text(data.text())
        elif data.hasImage():
            photo = data.imageData()
            if isinstance(photo, QImage) and not photo.isNull():
                self.insert_photos([ready(photo)])

    def take_cells(self, text):
        try:
            whole = json.loads(text)
            pictures = {file: bytes(QByteArray.fromBase64(data.encode())) for file, data in whole["pictures"].items() if re.fullmatch(r"[0-9a-f]{24}\.(png|jpg)", file)}
            grid = [[Cell(checked(one["c"], pictures), one["b"] is True, one["z"] if type(one["z"]) is int and 6 <= one["z"] <= 72 else LETTERS,
                          one["a"] if one["a"] in ("left", "centre", "right") else "") for one in line] for line in whole["cells"]]
            corner = [int(x) for x in whole["from"]]
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            return False
        if not grid or not grid[0]:
            return False
        self.note.pictures.update(pictures)
        if self.writer.spot and len(grid) == len(grid[0]) == 1:
            self.writer.remember()
            self.writer.put_in(copied(grid[0][0].row))
            return True
        self.put_cells(grid, corner)
        return True

    def take_text(self, text):
        text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))       # a letter and its accent are one
        text = re.sub("[ﬀ-ﬆ]", lambda found: unicodedata.normalize("NFKC", found[0]), text)      # and ﬁ from a PDF is two letters
        if self.writer.spot:
            self.writer.remember()
            self.writer.put_in(checked([text.rstrip("\n") if text.count("\n") == 1 else text]))
            return
        self.put_cells([[Cell(checked([part])) for part in line] for line in split(text)], None)

    def put_cells(self, grid, corner):
        """From the chosen cell on. A single one fills everything that's chosen. Sums look at the cells beside their new place."""
        self.finish()
        top, bottom, left, right = self.area()
        deep, wide = len(grid), max(len(line) for line in grid)
        one = deep == wide == 1 and (bottom - top + 1) * (right - left + 1) <= 20000
        spots = [(row, column) for row in range(top, bottom + 1 if one else top + deep) for column in range(left, right + 1 if one else left + wide)]
        new = {}
        for row, column in spots:
            line = grid[(row - top) % deep]
            if row < ROWS and column < COLUMNS and (column - left) % wide < len(line):
                cell = line[(column - left) % wide]
                if corner is None:          # only words: how the cell looks stays
                    cell = (self.note.cell(row, column) or Cell([])).but(row=cell.row)
                elif cell.text and cell.text[0] == "=":
                    source = corner[0] + (row - top) % deep, corner[1] + (column - left) % wide
                    cell = cell.but(row=list(moved(cell.text, row - source[0], column - source[1], self.note.point)))
                new[row, column] = cell
        if not new:
            return
        self.note.put(new)
        for spot in new:
            self.widen(spot)
        self.changed()
        if not one:
            last = max(new)[0], max(column for _row, column in new)
            model = self.model()
            self.selectionModel().select(QItemSelection(model.index(top, left), model.index(*last)), QItemSelectionModel.SelectionFlag.ClearAndSelect)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText() or event.mimeData().hasImage():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        event.acceptProposedAction()

    def dropEvent(self, event):
        self.finish()
        index = self.indexAt(event.position().toPoint())
        if index.isValid():
            self.setCurrentIndex(index)
        self.take(event.mimeData())
        event.acceptProposedAction()


def split(text):
    """What was copied from another table: a line for each row, a tab between cells, and quotes around a cell with lines of its own."""
    if "\t" not in text:
        text = text.strip("\n")
        return [[line] for line in text.split("\n")]
    rows, line, cell, quoted, i = [], [], "", False, 0
    while i < len(text):
        letter = text[i]
        if quoted:
            if letter == '"' and text[i + 1:i + 2] == '"':
                cell += '"'
                i += 1
            elif letter == '"':
                quoted = False
            else:
                cell += letter
        elif letter == '"' and not cell and re.search(r'"(?=[\t\n]|$)', text[i + 1:]):
            quoted = True
        elif letter in "\t\n":
            line.append(cell)
            cell = ""
            if letter == "\n":
                rows.append(line)
                line = []
        else:
            cell += letter
        i += 1
    if cell or line:
        rows.append([*line, cell])
    return rows


def ready(photo, quality=90):
    """A picture small enough to keep: (data, ending, width, height). Photos become JPEG, drawings and anything see-through PNG."""
    if max(photo.width(), photo.height()) > 2000:
        photo = photo.scaled(2000, 2000, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

    def as_(kind, much=-1):
        room = QBuffer()
        room.open(QIODevice.OpenModeFlag.WriteOnly)
        photo.save(room, kind, much)
        return bytes(room.data())
    data, ending = as_("PNG"), "png"
    if not photo.hasAlphaChannel() and len(data) > 300000 and len(other := as_("JPG", quality)) < len(data) / 2:
        data, ending = other, "jpg"
    return data, ending, photo.width(), photo.height()
