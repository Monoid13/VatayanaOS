"""Draws what's in a cell of the Notes app: text in Calibri, and formulas as in a schoolbook. It also knows where each place to write in is.

vatayana_formula.py draws the fractions, roots and tables. Here they get places to write in, lines that go on below, and pictures.
"""
import re
from functools import lru_cache

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPen

from vatayana_formula import Piece, Setter
from vatayana_notes import lines, order, variables

# Carlito is what Calibri looks like here: the same widths, free to pass on. If someone has installed Calibri itself, it's used.
# Signs that Calibri doesn't have, such as ∈, come from the last ones.
FAMILIES = ["Calibri", "Carlito", "Noto Sans Math", "DejaVu Sans"]
UPRIGHT = {"sin", "cos", "tan", "cot", "sec", "csc", "sinh", "cosh", "tanh", "coth", "arcsin", "arccos", "arctan", "asin", "acos", "atan", "ln", "log", "lg", "exp", "lim", "max", "min",
           "sup", "inf", "det", "dim", "ker", "tr", "rank", "gcd", "lcm", "mod", "arg", "grad", "div", "curl", "sgn", "erf", "var", "cov", "span", "deg", "Re", "Im", "Pr",
           "if", "for", "and", "or", "otherwise", "else", "when", "where", "is", "not", "with", "all"}
BETWEEN = set("+-−±∓×÷·⋅∗*=≠≈≡≢≅∼≃≤≥≪≫<>∝∈∉∋⊂⊃⊆⊇⊄⊊∪∩∖∧∨⊻⊕⊗⊖⊙∘⋆→←↔⇒⇐⇔↦⟶⟹⟺↪⇌⊢⊨∣∤∥⊥")
OPENS = set("([{⟨⌊⌈|‖,;")
GAP = 3                             # between lines


@lru_cache(512)
def letters(size, bold=False, slanted=False):
    font = QFont()
    font.setFamilies(FAMILIES)
    font.setPointSizeF(size)
    font.setBold(bold)
    font.setItalic(slanted)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)      # the same widths on the screen and in a picture
    return font


@lru_cache(512)
def measured(size, bold=False, slanted=False):
    return QFontMetricsF(letters(size, bold, slanted))


@lru_cache(20000)
def places(text, size, bold, slanted):
    """How far each character of a word is from its start."""
    measure = measured(size, bold, slanted)
    return tuple(measure.horizontalAdvance(text[:i]) for i in range(len(text) + 1))


def east(letter):
    """Chinese, Japanese and Korean can go on in the next line after any character."""
    return "\u2e80" <= letter <= "\u9fff" or "\uac00" <= letter <= "\ud7af" or "\uf900" <= letter <= "\ufaff" or "\uff00" <= letter <= "\uff60"


def is_letter(item):
    """One that stands for something in a formula."""
    return isinstance(item, str) and ("a" <= item <= "z" or "A" <= item <= "Z" or "α" <= item <= "ω" or item in "ϵϑφϕϱℓ")


class Line:
    """A line to write in: which place it belongs to, its first character, and where the cursor can stand."""
    __slots__ = ("path", "start", "x", "y", "up", "down", "stops")

    def __init__(self, path, start, x, y, up, down, stops):
        self.path, self.start, self.x, self.y, self.up, self.down, self.stops = path, start, x, y, up, down, stops

    def nearest(self, x):
        return self.start + min(range(len(self.stops)), key=lambda i: abs(self.x + self.stops[i] - x))

    def spot(self, index):
        return self.x + self.stops[index - self.start]


class Unit:
    """Something that isn't broken: a word, a sign or a box."""
    __slots__ = ("piece", "stops", "kind", "text", "slanted")

    def __init__(self, piece, stops, kind="", text="", slanted=False):
        self.piece, self.stops, self.kind, self.text, self.slanted = piece, stops, kind, text, slanted


class Written(Setter):
    """A cell's contents, set in lines of a given width. Its places are in `lines` once they were asked for."""

    def __init__(self, row, size=12, bold=False, side="", wide=0, picture=None, boxes=True, writing=True):
        super().__init__(letters(size, bold))
        self.writing = writing
        self.row, self.points, self.bold, self.where, self.picture, self.boxes = row, size, bold, side, picture, boxes
        self.noted, self.again = None, 0
        measure = measured(size, bold)
        self.dense = measure.ascent() / size            # how many pixels a point has here
        self.set_, y = [], 0
        for start, end in self.paragraphs():
            for line in self.broken(self.units(row[start:end], (), start, any(isinstance(x, dict) and x["k"] != "image" for x in row[start:end])), size, wide):
                piece, stops = self.together(line, size)
                up, down = max(piece.up, measure.ascent() * .92), max(piece.down, measure.descent())
                self.set_.append((piece, stops, start, y + up, up, down))
                start += len(stops) - 1
                y += up + down + GAP
        self.high = y - GAP
        self.wide = max(piece.wide for piece, *_rest in self.set_)
        self.room = wide

    def least(self):
        """How wide it has to be so that no formula or picture is broken."""
        most = 0
        for start, end in self.paragraphs():
            row = self.row[start:end]
            if any(isinstance(x, dict) for x in row):
                whole, group = 0, 0
                for unit in self.units(row, (), start, any(isinstance(x, dict) and x["k"] != "image" for x in row)):
                    whole += unit.piece.wide
                    group = 0 if unit.kind == "space" else group + unit.piece.wide
                    most = max(most, group)
                if whole <= 480:            # a short one stays in one line
                    most = max(most, whole)
        return most

    def paragraphs(self):
        start = 0
        for i, item in enumerate(self.row):
            if item == "\n":
                yield start, i
                start = i + 1
        yield start, len(self.row)

    # Setter's own way in, with places to write in as well

    def sized(self, size, slanted=False):
        return letters(max(self.smallest, round(size, 2)), self.bold, slanted)

    def text(self, text, size, slanted=False):
        size = max(self.smallest, round(size, 2))
        font, measure = letters(size, self.bold, slanted), measured(size, self.bold, slanted)

        def draw(p, x, y):
            p.setFont(font)
            p.drawText(QPointF(x, y), text)
        return Piece(places(text, size, self.bold, slanted)[-1] + (size * .08 if slanted else 0), measure.capHeight() * 1.15, measure.descent() * .75, draw)

    def line(self, size):
        size = max(self.smallest, round(size, 2))
        return max(1.0, size * self.dense / 17), measured(size, self.bold).xHeight() * .62

    def __call__(self, box, size):
        return box if isinstance(box, Piece) else super().__call__(box, size)

    def do_place(self, size, row, path):
        """A place inside a box. Empty, it's a small frame that asks to be filled in."""
        size = max(self.smallest, size)
        if row:
            piece, stops = self.together(self.units(row, path, 0, True, size), size)
        else:
            measure = measured(max(self.smallest, round(size, 2)), self.bold)
            wide, high = measure.capHeight() * .85, measure.capHeight()
            piece, stops = Piece(wide + 4, high * 1.15, high * .1, lambda p, x, y: self.frame(p, QRectF(x + 2, y - high, wide, high))), [wide / 2 + 2]

        def draw(p, x, y):
            if self.noted is not None and not self.again:
                self.noted.append(Line(path, 0, x, y, piece.up, piece.down, stops))
            piece.draw(p, x, y)
        return Piece(piece.wide, piece.up, piece.down, draw)

    def frame(self, p, box):
        if not self.boxes:
            return
        pen, brush = QPen(p.pen()), p.brush()
        colour = pen.color()
        colour.setAlphaF(.55)
        p.setPen(QPen(colour, 1, Qt.PenStyle.SolidLine))
        colour.setAlphaF(.10)
        p.setBrush(colour)
        p.drawRoundedRect(box, 1.5, 1.5)
        p.setPen(pen)
        p.setBrush(brush)

    # Rows

    def units(self, row, path, start, formula, size=None):
        """The words, signs and boxes of a row. In a formula, letters are slanted and signs keep a distance."""
        size, out, i = size or self.points, [], 0
        while i < len(row):
            item = row[i]
            if isinstance(item, dict):
                piece = self.do_image(item, size) if item["k"] == "image" else getattr(self, "box_" + item["k"])(size, item, (*path, start + i))
                out.append(Unit(piece, [0, piece.wide], item["k"]))
                i += 1
                continue
            slanted, end = False, i + 1
            if item == " " or east(item):
                pass
            elif formula and is_letter(item):
                while end < len(row) and is_letter(row[end]):
                    end += 1
                word = "".join(row[i:end])
                if path and word not in UPRIGHT and (known := re.match("(?:sin|cos|tan|log|exp|ln)h?(?=.{1,2}$)", word)):       # sin x, without a space
                    word, end = known[0], i + len(known[0])
                slanted = word not in UPRIGHT and (bool(path) and len(word) < 4 or self.stands_for(row, i, end, word))
            elif formula and item in BETWEEN:
                pass
            else:
                while end < len(row) and isinstance(row[end], str) and row[end] != " " and not east(row[end]) and not (formula and (is_letter(row[end]) or row[end] in BETWEEN)):
                    end += 1
            word = "".join(row[i:end])
            sign, hyphen, shown = formula and word in BETWEEN, False, word
            if sign:
                both = i > 0 and end < len(row)
                hyphen = not path and both and isinstance(row[i - 1], str) and isinstance(row[end], str) and "".join(x for x in row[i - 1:end + 1] if x.isalpha())[1:] and (
                    i > 1 and is_letter(row[i - 2]) or end + 1 < len(row) and is_letter(row[end + 1]))         # as in "well-known"
                shown = {"-": "-" if hyphen else "−", "*": "×" if both else "∗"}.get(word, word) if path or word == "-" else word
            real = max(self.smallest, round(size, 2))
            piece, stops = self.text(shown, size, slanted), list(places(shown, real, self.bold, slanted))
            if sign and not hyphen and i > 0 and not (isinstance(row[i - 1], str) and (row[i - 1] in BETWEEN or row[i - 1] in OPENS)):
                piece, stops = self.apart(piece, stops, 0 if row[i - 1] == " " else size * .28, 0 if end >= len(row) or row[end] == " " else size * .28)
            elif formula and word in UPRIGHT:
                piece, stops = self.apart(piece, stops, size * .2 if i > 0 and (isinstance(row[i - 1], dict) or path and row[i - 1] not in OPENS and row[i - 1] != " ") else 0, size * .2 if end < len(row) and isinstance(row[end], str) and row[end] not in "( )" else 0)
            out.append(Unit(piece, stops, "space" if word == " " else "east" if east(word[0]) else "", word, slanted))
            i = end
        return out

    @staticmethod
    def stands_for(row, i, end, word):
        """In a line with a formula in it, a single letter is one of its letters. "a" and "I" can be words too."""
        if len(word) > 2 or len(word) == 2 and (word[0] != "d" or word[1] not in "xyztrsuvθφ"):
            return False
        if word not in ("a", "A", "I"):
            return True
        beside = [next((x for x in part if x != " "), None) for part in (reversed(row[:i]), row[end:])]
        return any(isinstance(x, dict) and x["k"] != "image" or isinstance(x, str) and (x in BETWEEN or x in "()[]") for x in beside)

    @staticmethod
    def apart(piece, stops, before, after):
        wide = piece.wide
        return Piece(before + wide + after, piece.up, piece.down, lambda p, x, y: piece.draw(p, x + before, y)), [0, *(x + before for x in stops[1:-1]), before + wide + after]

    def together(self, units, size):
        """Beside each other. Something raised or lowered stands at what's before it, and both together below each other."""
        drawn, stops, x, up, down = [], [0.0], 0.0, 0.0, 0.0
        base = pair = None                      # what the raised part belongs to, and the start and end of a part at the same letter
        middle = measured(max(self.smallest, round(size, 2)), self.bold)
        for unit in units:
            piece, dy, at = unit.piece, 0, x
            if unit.kind in ("sup", "sub"):
                over, under = (base.up, base.down) if base else (middle.capHeight() * 1.15, 0)
                if pair and pair[0] != unit.kind:
                    at = pair[1]
                if unit.kind == "sup":
                    dy = -(max(over - piece.up * .52, size * self.dense * .34) + piece.down * .3)
                else:
                    dy = max(size * self.dense * .18, under - piece.up * .25)
                pair = None if pair and pair[0] != unit.kind else (unit.kind, x)
            else:
                base, pair = None if unit.kind == "space" else piece, None
            drawn.append((piece, at, dy))
            end = max(x, at + piece.wide)
            stops += [at + stop for stop in unit.stops[1:-1]] + [end]
            up, down, x = max(up, piece.up - dy), max(down, piece.down + dy), end

        def draw(p, x, y):
            for piece, at, dy in drawn:
                piece.draw(p, x + at, y + dy)
        return Piece(x, up, down, draw), stops

    def broken(self, units, size, wide):
        """The units of each line. Words go on below, and one that's too long is cut."""
        if not wide:
            return [units]
        out, line, long = [], [], 0.0
        i = 0
        while i < len(units):
            end = i + 1                     # up to where a line can end
            while end < len(units) and units[end - 1].kind != "space" and (units[end].kind == "space" or not (units[end - 1].kind == "east" or units[end].kind == "east")
                                                                         or units[end].kind in ("sup", "sub") or units[end].text[:1] in "，。、；：？！）》”’"):
                end += 1
            group = units[i:end]
            much = sum(unit.piece.wide for unit in group if unit.kind != "space")
            if line and long + much > wide:
                out.append(line)
                line, long = [], 0.0
            if much > wide:
                group = [part for unit in group for part in self.cut(unit, size, wide)]
                for unit in group:
                    if line and long + unit.piece.wide > wide and unit.kind not in ("sup", "sub", "space"):
                        out.append(line)
                        line, long = [], 0.0
                    line.append(unit)
                    long += unit.piece.wide
            else:
                line += group
                long += sum(unit.piece.wide for unit in group)
            i = end
        return [*out, line]

    def cut(self, unit, size, wide):
        out, text = [], unit.text
        if unit.piece.wide <= wide or len(text) < 2:
            return [unit]
        while text:
            stops = places(text, size, self.bold, unit.slanted)
            count = max(1, next((i - 1 for i, stop in enumerate(stops) if stop > wide), len(text)))
            out.append(Unit(self.text(text[:count], size, unit.slanted), list(stops[:count + 1]), "", text[:count], unit.slanted))
            text = text[count:]
        return out

    # Boxes. Each of their places is called by the way to it: (which item, which place), and so on.

    def part(self, item, path, number):
        return ["place", item["s"][number], (*path, number)]

    def box_frac(self, size, item, path):
        return self.do_frac(size, self.part(item, path, 0), self.part(item, path, 1))

    def raised(self, size, base, other, sign):
        piece, _stops = self.together([Unit(self(base, size), [0, 0]), Unit(self(other, size * .72), [0, 0], sign)], size)
        return piece

    def box_pow(self, size, item, path):
        return self.raised(size, self.part(item, path, 0), self.part(item, path, 1), "sup")

    def box_low(self, size, item, path):
        return self.raised(size, self.part(item, path, 0), self.part(item, path, 1), "sub")

    def box_both(self, size, item, path):
        """Raised and lowered at the same letter."""
        base, low, high = self.within(size, item, path, 0)[0], *self.within(size * .72, item, path, 1, 2)
        return self.together([Unit(base, [0, 0]), Unit(low, [0, 0], "sub"), Unit(high, [0, 0], "sup")], size)[0]

    def box_stagger(self, size, item, path):
        """An index above and then one below, not under each other: which comes first matters for a tensor."""
        base, high, low = self.within(size, item, path, 0)[0], *self.within(size * .72, item, path, 1, 2)
        nothing = Piece(0, base.up, base.down, lambda p, x, y: None)
        return self.together([Unit(base, [0, 0]), Unit(high, [0, 0], "sup"), Unit(nothing, [0, 0]), Unit(low, [0, 0], "sub")], size)[0]

    def box_pre(self, size, item, path):
        """Raised and lowered in front of it, as in ¹⁴₆C."""
        high, low, base = *self.within(size * .72, item, path, 0, 1), self.within(size, item, path, 2)[0]
        px, wide = size * self.dense, max(high.wide, low.wide)
        lift, drop = max(base.up - high.up * .52, px * .34) + high.down * .3, max(px * .18, base.down - low.up * .25)

        def draw(p, x, y):
            high.draw(p, x + wide - high.wide, y - lift)
            low.draw(p, x + wide - low.wide, y + drop)
            base.draw(p, x + wide + px * .04, y)
        return Piece(wide + base.wide + px * .04, max(base.up, lift + high.up), max(base.down, drop + low.down), draw)

    def box_sup(self, size, item, path):
        return self(self.part(item, path, 0), size * .72)

    box_sub = box_sup

    def box_root(self, size, item, path):
        return self.do_root(size * self.dense, *self.within(size, item, path, 0), None)

    def within(self, size, item, path, *numbers):
        """Places already set. What's around them is measured in pixels then, not in points."""
        return [self(self.part(item, path, number), size) for number in numbers]

    def box_nroot(self, size, item, path):
        count = self(self.part(item, path, 0), size * .62)
        return self.do_root(size * self.dense, self(self.part(item, path, 1), size), count)

    def grown(self, size, sign, above, below, beside):
        """∑ and ∫, with where they start and end: above and below, or at the side."""
        count = {"∬": 2, "∭": 3, "∯": 2, "∰": 3, "⋯": 2}.get(sign, 1)
        real, glyph = size * (1.95 if beside else 1.6), "∫" if beside else sign
        font, measure, px = letters(round(real, 2)), measured(round(real, 2)), size * self.dense
        shape = measure.tightBoundingRect(glyph)
        shift = -self.line(size)[1] - shape.center().y()
        above, below = (self(part, size * .7) if part else None for part in (above, below))
        up, down, step = -(shape.top() + shift), shape.bottom() + shift, shape.width() * .62
        dots = self.text("⋯", size) if sign == "⋯" else None        # ∫⋯∫
        if dots:
            step = shape.width() + dots.wide
        wide = shape.width() + step * (count - 1)
        limits = max((part.wide for part in (above, below) if part), default=0)
        whole = wide + limits + px * .12 if beside else max(wide, limits)

        def draw(p, x, y):
            p.setFont(font)
            at = x if beside else x + (whole - wide) / 2
            for i in range(count):
                p.drawText(QPointF(at + i * step - shape.left(), y + shift), glyph)
            if dots:
                dots.draw(p, at + shape.width(), y)
            if sign in "∮∯∰":
                pen, brush = QPen(p.pen()), p.brush()
                p.setPen(QPen(pen.color(), self.line(size)[0]))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(at + wide / 2, y + shift + shape.center().y()), px * (.3 if count == 1 else .25) + step * (count - 1) / 2, px * .3)
                p.setPen(pen)
                p.setBrush(brush)
            if beside:
                if above:
                    above.draw(p, x + wide + px * .05, y - up + above.up * .6)
                if below:
                    below.draw(p, x + wide - shape.width() * .34 + px * .05, y + down + below.down * .3)
            else:
                if above:
                    above.draw(p, x + (whole - above.wide) / 2, y - up - above.down - px * .16)
                if below:
                    below.draw(p, x + (whole - below.wide) / 2, y + down + below.up + px * .16)
        if beside:
            return Piece(whole + px * .16, up + (above.up * .4 if above else 0), down + (below.down * 1.3 if below else 0), draw)
        return Piece(whole + px * .22, up + (above.up + above.down + px * .16 if above else 0), down + (below.up + below.down + px * .16 if below else 0), draw)

    def box_big(self, size, item, path):
        big = self.grown(size, item["g"], self.part(item, path, 1), self.part(item, path, 0), False)
        return self.side([big, *self.within(size, item, path, 2)])

    def box_bigon(self, size, item, path):
        return self.side([self.grown(size, item["g"], None, self.part(item, path, 0), False), *self.within(size, item, path, 1)])

    def box_inton(self, size, item, path):
        return self.side([self.grown(size, item["g"], None, self.part(item, path, 0), True), *self.of(size, item, path, self.part(item, path, 1), self.part(item, path, 2))])

    def box_plainbig(self, size, item, path):
        return self.side([self.grown(size, item["g"], None, None, False), *self.within(size, item, path, 0)])

    def of(self, size, item, path, inside, by):
        """What's added up, and dx."""
        return [self(inside, size), self.text("", size), self.space(size * .28), self.text("d", size, True), self(by, size)]

    def space(self, points):
        return Piece(points * self.dense, 0, 0, lambda p, x, y: None)

    def box_int(self, size, item, path):
        big = self.grown(size, item["g"], self.part(item, path, 1), self.part(item, path, 0), True)
        return self.side([big, *self.of(size, item, path, self.part(item, path, 2), self.part(item, path, 3))])

    def box_plainint(self, size, item, path):
        return self.side([self.grown(size, item["g"], None, None, True), *self.of(size, item, path, self.part(item, path, 0), self.part(item, path, 1))])

    def box_under(self, size, item, path):
        word, below, px = self.text(item["g"], size), self(self.part(item, path, 0), size * .72), size * self.dense
        wide = max(word.wide, below.wide)

        def draw(p, x, y):
            word.draw(p, x + (wide - word.wide) / 2, y)
            below.draw(p, x + (wide - below.wide) / 2, y + px * .16 + below.up)
        return self.side([Piece(wide, word.up, px * .16 + below.up + below.down, draw), self.space(size * .25), *self.within(size, item, path, 1)])

    def box_diff(self, size, item, path):
        """d/dx and ∂²/∂x²"""
        sign, small = item["g"], size * .9
        order = self(self.part(item, path, 0), small * .72) if item["k"] == "ndiff" else None
        by = self(self.part(item, path, 1 if order else 0), small)

        def again(p, x, y):                 # shown twice, but written in only once
            self.again += 1
            order.draw(p, x, y)
            self.again -= 1

        def d(*parts):
            return self.together([Unit(part, [0, 0], kind) for part, kind in parts], small)[0]
        letter = self.text(sign, small, sign == "d"), ""
        above = d(letter, *([(order, "sup")] if order else []))
        below = self.side([letter[0], d((by, ""), *([(Piece(order.wide, order.up, order.down, again), "sup")] if order else []))])
        return self.side([self.do_frac(size, above, below), self.space(size * .15), *self.within(size, item, path, 2 if order else 1)])

    box_ndiff = box_diff

    def unseen(self, row, size):
        """A row that's worked out, and not written in anywhere."""
        piece = self.together(self.units(row, (0, 0), 0, True, size), size)[0]

        def draw(p, x, y):
            self.again += 1
            piece.draw(p, x, y)
            self.again -= 1
        return Piece(piece.wide, piece.up, piece.down, draw)

    def box_partial(self, size, item, path):
        """∂¹⁰/∂x³∂y⁷. The order at the top is worked out."""
        small, places = size * .9, item["s"]
        sign, much = self.text("∂", small), order(places[1:-1:2])
        above = sign if much == ["1"] else self.together([Unit(sign, [0, 0]), Unit(self.unseen(much, small * .72), [0, 0], "sup")], small)[0]
        below = []
        for i in range(0, len(places) - 1, 2):
            by = self(self.part(item, path, i), small)
            if places[i + 1] or self.writing:       # an empty power is only shown to someone who could fill it in
                by = self.together([Unit(by, [0, 0]), Unit(self(self.part(item, path, i + 1), small * .72), [0, 0], "sup")], small)[0]
            below += [self.space(size * .08)] * bool(below) + [sign, by]
        return self.side([self.do_frac(size, above, self.side(below)), self.space(size * .15), *self.within(size, item, path, len(places) - 1)])

    def box_ints(self, size, item, path):
        """Integrals inside each other. The first dx belongs to the last one."""
        many = variables(item)
        parts = [self.grown(size, "∫", self.part(item, path, 2 * i + 1), self.part(item, path, 2 * i), True) for i in range(many)]
        parts += self.within(size, item, path, 2 * many)
        for i in range(many):
            parts += [self.space(size * .28), self.text("d", size, True), *self.within(size, item, path, 2 * many + 1 + i)]
        return self.side(parts)

    def do_frac(self, size, above, below):
        above, below = self(above, size * .9), self(below, size * .9)
        thick, middle = self.line(size)
        px = size * self.dense
        gap, edge = px * .2, px * .16
        wide = max(above.wide, below.wide) + 2 * edge

        def draw(p, x, y):
            above.draw(p, x + (wide - above.wide) / 2, y - middle - gap - above.down)
            below.draw(p, x + (wide - below.wide) / 2, y - middle + gap + below.up)
            p.fillRect(QRectF(x + edge * .4, y - middle - thick / 2, wide - edge * .8, thick), p.pen().color())
        return Piece(wide, middle + gap + above.up + above.down, max(0, gap + below.up + below.down - middle), draw)

    def box_fence(self, size, item, path):
        return self.fenced(size, self(self.part(item, path, 0), size), item["e"])

    def box_two(self, size, item, path):
        """⟨a|b⟩, {x | x > 0} and the like: a sign between its places, as high as they are."""
        px, thick = size * self.dense, self.line(size)[0]
        made, parts = self.within(size, item, path, *range(len(item["s"]))), []
        up, down = max(x.up for x in made) + px * .12, max(x.down for x in made) + px * .1

        def bar(p, x, y):
            p.fillRect(QRectF(x + px * .2, y - up, thick, up + down), p.pen().color())
        for i, piece in enumerate(made):
            if i:
                parts += [Piece(px * .4 + thick, 0, 0, bar)] if item["g"] == "|" else [self.text(item["g"], size), self.space(size * .15)]
            parts.append(piece)
        return self.fenced(size, self.side(parts), item["e"])

    box_three = box_two

    def fenced(self, size, inside, shape):
        """Brackets as high as what's in them."""
        if shape == "none":
            return inside
        thick, px = self.line(size)[0], size * self.dense
        up, down, edge = inside.up + px * .12, inside.down + px * .1, px * (.42 if shape in ("double", "white") else .34)

        shapes = {"half": ("square", "round"), "other": ("round", "square"), "open": ("other side", "other side"), "near": ("floor", "ceil"), "bra": ("angle", "line"), "ket": ("line", "angle")}.get(shape, (shape, shape))

        def half(shape, near, far, top, bottom):
            high, middle, turn = bottom - top, (top + bottom) / 2, (near + far) / 2
            path = QPainterPath(QPointF(far, top))
            if shape == "round":
                path.cubicTo(near, top + high * .22, near, top + high * .78, far, bottom)
            elif shape in ("square", "floor", "ceil"):
                path = QPainterPath(QPointF(near if shape == "floor" else far, top))
                path.lineTo(near, top)
                path.lineTo(near, bottom)
                path.lineTo(near if shape == "ceil" else far, bottom)
            elif shape == "other side":
                path = QPainterPath(QPointF(near, top))
                path.lineTo(far, top)
                path.lineTo(far, bottom)
                path.lineTo(near, bottom)
            elif shape == "white":
                path.lineTo(near, top)
                path.lineTo(near, bottom)
                path.lineTo(far, bottom)
                path.moveTo(near * .35 + far * .65, top)
                path.lineTo(near * .35 + far * .65, bottom)
            elif shape == "angle":
                path.lineTo(near, middle)
                path.lineTo(far, bottom)
            elif shape == "curly":
                bend = min(high * .2, px * .4)
                path.quadTo(turn, top, turn, top + bend)
                path.lineTo(turn, middle - bend)
                path.quadTo(turn, middle, near, middle)
                path.quadTo(turn, middle, turn, middle + bend)
                path.lineTo(turn, bottom - bend)
                path.quadTo(turn, bottom, far, bottom)
            else:
                for x in (turn,) if shape == "line" else (near, far):
                    path.moveTo(x, top)
                    path.lineTo(x, bottom)
            return path

        def draw(p, x, y):
            inside.draw(p, x + edge, y)
            pen, brush = QPen(p.pen()), p.brush()
            p.setPen(QPen(pen.color(), thick * 1.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            end = x + inside.wide + 2 * edge
            for which, near, far in ((shapes[0], x + edge * .22, x + edge * .72), (shapes[1], end - edge * .22, end - edge * .72)):
                p.drawPath(half(which, near, far, y - up, y + down))
            p.setPen(pen)
            p.setBrush(brush)
        return Piece(inside.wide + 2 * edge, up + thick, down + thick, draw)

    def box_table(self, size, item, path):
        """A matrix. Its columns keep a distance that grows with the letters."""
        inside = self.grid(size, item, path, size * self.dense * .7, False)
        return self.fenced(size, inside, item["e"])

    def grid(self, size, item, path, space, left):
        rows = lines([self(self.part(item, path, i), size) for i in range(len(item["s"]))], item["c"])
        px = size * self.dense
        wides = [max(line[c].wide for line in rows) for c in range(item["c"])]
        least = measured(max(self.smallest, round(size, 2)), self.bold)
        ups, downs = [max(least.capHeight() * 1.15, *(cell.up for cell in line)) for line in rows], [max(least.descent() * .6, *(cell.down for cell in line)) for line in rows]
        gap = px * .22
        high = sum(ups) + sum(downs) + gap * (len(rows) - 1)
        up = high / 2 + self.line(size)[1]

        def draw(p, x, y):
            top = y - up
            for line, above, below in zip(rows, ups, downs):
                at = x
                for cell, wide in zip(line, wides):
                    cell.draw(p, at if left else at + (wide - cell.wide) / 2, top + above)
                    at += wide + space
                top += above + below + gap
            if item.get("v"):               # as in [A | b]
                p.fillRect(QRectF(x + sum(wides[:item["v"]]) + space * (item["v"] - .5), y - up, self.line(size)[0], high), p.pen().color())
        return Piece(sum(wides) + space * (len(wides) - 1), up, max(0, high - up), draw)

    def box_cases(self, size, item, path):
        inside, px, thick = self.grid(size, item, path, size * self.dense * .9, True), size * self.dense, self.line(size)[0]
        edge = px * .6

        def draw(p, x, y):
            inside.draw(p, x + edge, y)
            top, bottom, near, far = y - inside.up, y + inside.down, x + edge * .15, x + edge * .75
            half, turn, bend = (top + bottom) / 2, (near + far) / 2, px * .35
            path = QPainterPath(QPointF(far, top))
            path.quadTo(turn, top, turn, top + bend)
            path.lineTo(turn, half - bend)
            path.quadTo(turn, half, near, half)
            path.quadTo(turn, half, turn, half + bend)
            path.lineTo(turn, bottom - bend)
            path.quadTo(turn, bottom, far, bottom)
            pen, brush = QPen(p.pen()), p.brush()
            p.setPen(QPen(pen.color(), thick * 1.1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
            p.setPen(pen)
            p.setBrush(brush)
        return Piece(inside.wide + edge, inside.up, inside.down, draw)

    def box_at(self, size, item, path):
        """What stands between two ends: a line at the right with both beside it."""
        inside, low, high = self(self.part(item, path, 0), size), self(self.part(item, path, 1), size * .7), self(self.part(item, path, 2), size * .7)
        px, thick = size * self.dense, self.line(size)[0]
        up, down = max(inside.up + px * .15, high.up + px * .3), max(inside.down + px * .3, px * .35)

        def draw(p, x, y):
            inside.draw(p, x, y)
            line = x + inside.wide + px * .12
            p.fillRect(QRectF(line, y - up, thick, up + down), p.pen().color())
            high.draw(p, line + px * .12, y - up + high.up * .7)
            low.draw(p, line + px * .12, y + down)
        return Piece(inside.wide + px * .3 + max(low.wide, high.wide), up + high.up * .3, down + low.down, draw)

    def stroke(self, p, path, thick):
        pen, brush = QPen(p.pen()), p.brush()
        p.setPen(QPen(pen.color(), thick, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.setPen(pen)
        p.setBrush(brush)

    def box_over(self, size, item, path):
        """A hat, a bar, an arrow or dots over something. Also a line under it, one through it, and a frame."""
        px, thick, sign, before = size * self.dense, self.line(size)[0], item["e"], self.bold
        self.bold = before or sign == "bold"
        try:
            inside = self(self.part(item, path, 0), size)
        finally:
            self.bold = before
        if sign == "bold":                  # vectors and matrices
            return inside
        high, edge = px * .2, px * (.25 if sign == "box" else .07)
        over = sign not in ("line", "cancel", "box", "wave")

        def draw(p, x, y):
            x += edge
            inside.draw(p, x, y)
            low, middle, left, right = y - inside.up - px * .04, x + inside.wide / 2, x, x + inside.wide
            line, path = low - high * .4, QPainterPath()
            half = min(inside.wide / 2, px * .7)
            if sign in ("bar", "vec", "bars", "left", "both", "angle"):
                path.moveTo(left, line)
                path.lineTo(right, line)
                if sign == "bars":
                    path.moveTo(left, line - px * .13)
                    path.lineTo(right, line - px * .13)
                elif sign == "angle":       # as in the present value of an annuity
                    path.lineTo(right, y + inside.down)
                if sign in ("left", "both"):
                    path.moveTo(left + high * .6, low - high * .9)
                    path.lineTo(left, line)
                    path.lineTo(left + high * .6, low + high * .1)
                if sign in ("vec", "both"):
                    path.moveTo(right - high * .6, low - high * .9)
                    path.lineTo(right, line)
                    path.lineTo(right - high * .6, low + high * .1)
            elif sign in ("hat", "check"):
                ends, tip = (low, low - high) if sign == "hat" else (low - high, low)
                path.moveTo(middle - half, ends)
                path.lineTo(middle, tip)
                path.lineTo(middle + half, ends)
            elif sign == "breve":
                path.moveTo(middle - half, low - high)
                path.quadTo(middle, low + high * .6, middle + half, low - high)
            elif sign == "arc":
                path.moveTo(left, low)
                path.quadTo(middle, low - high * 1.9, right, low)
            elif sign == "wave":
                under = y + inside.down + px * .1
                path.moveTo(left, under)
                path.cubicTo(left + inside.wide * .3, under - high * .8, left + inside.wide * .6, under + high * .8, right, under)
            elif sign == "tilde":
                path.moveTo(left, line)
                path.cubicTo(left + inside.wide * .3, low - high * 1.5, left + inside.wide * .6, low + high * .5, right, low - high * .6)
            elif sign == "ring":
                path.addEllipse(QPointF(middle, line), high * .5, high * .5)
            elif sign == "line":
                path.moveTo(left, y + inside.down + px * .06)
                path.lineTo(right, y + inside.down + px * .06)
            elif sign == "cancel":
                path.moveTo(left - edge * .5, y + inside.down)
                path.lineTo(right + edge * .5, y - inside.up)
            elif sign == "box":
                path.addRect(QRectF(left - edge * .7, y - inside.up - px * .2, inside.wide + edge * 1.4, inside.up + inside.down + px * .35))
            else:
                p.save()
                p.setBrush(p.pen().color())
                p.setPen(Qt.PenStyle.NoPen)
                for dx in {"dot": (0,), "ddot": (-.14, .14), "dddot": (-.24, 0, .24)}[sign]:
                    p.drawEllipse(QPointF(middle + dx * px, line), thick * .9, thick * .9)
                p.restore()
            self.stroke(p, path, thick)
        return Piece(inside.wide + 2 * edge, inside.up + (px * .08 + high if over else px * .3 if sign == "box" else 0), inside.down + {"line": px * .12, "wave": px * .22, "box": px * .25}.get(sign, 0), draw)

    def box_braced(self, size, item, path):
        """A brace over or under something, and what it stands for."""
        inside, word = self(self.part(item, path, 0), size), self(self.part(item, path, 1), size * .72)
        px, thick, over = size * self.dense, self.line(size)[0], item["e"] == "over"
        wide, high = max(inside.wide, word.wide), px * .34

        def draw(p, x, y):
            left = x + (wide - inside.wide) / 2
            inside.draw(p, left, y)
            right, middle, way = left + inside.wide, x + wide / 2, -1 if over else 1
            near = y - inside.up - px * .08 if over else y + inside.down + px * .08
            turn, tip, bend = near + way * high / 2, near + way * high, min(px * .3, inside.wide / 4)
            path = QPainterPath(QPointF(left, near))
            path.quadTo(left, turn, left + bend, turn)
            path.lineTo(middle - bend, turn)
            path.quadTo(middle, turn, middle, tip)
            path.quadTo(middle, turn, middle + bend, turn)
            path.lineTo(right - bend, turn)
            path.quadTo(right, turn, right, near)
            self.stroke(p, path, thick)
            word.draw(p, x + (wide - word.wide) / 2, tip - px * .1 - word.down if over else tip + px * .1 + word.up)
        more = px * .18 + high + word.up + word.down
        return Piece(wide, inside.up + (more if over else 0), inside.down + (0 if over else more), draw)

    def box_above(self, size, item, path):
        """Something small right above something else, or below it."""
        small, base = self(self.part(item, path, 0), size * .68), self(self.part(item, path, 1), size)
        px, wide, over = size * self.dense, max(small.wide, base.wide), item["k"] == "above"

        def draw(p, x, y):
            base.draw(p, x + (wide - base.wide) / 2, y)
            small.draw(p, x + (wide - small.wide) / 2, y - base.up - px * .08 - small.down if over else y + base.down + px * .1 + small.up)
        more = small.up + small.down + px * .1
        return Piece(wide, base.up + (more if over else 0), base.down + (0 if over else more), draw)

    box_below = box_above

    def box_arrow(self, size, item, path):
        """An arrow as long as the words on it."""
        above, below = (*self.within(size * .68, item, path, *range(len(item["s"]))), None)[:2]
        px, thick, sign = size * self.dense, self.line(size)[0], item["g"]
        middle, long = self.line(size)[1], max(px * 1.7, above.wide + px * .8, below.wide + px * .8 if below else 0)
        double, tip = sign in "⇒⇐⇔=", px * .2

        def draw(p, x, y):
            line, left, right = y - middle, x + px * .15, x + px * .15 + long
            path = QPainterPath()

            def shaft(at, start, end, *heads):
                path.moveTo(start, at)
                path.lineTo(end, at)
                for where, way, sides in heads:
                    for side in sides:
                        path.moveTo(where, line if double else at)
                        path.lineTo(where - way * tip, (line if double else at) + side * tip * .8)
            both = (-1, 1)
            if sign == "⇌":
                shaft(line - px * .07, left, right, (right, 1, (-1,)))
                shaft(line + px * .07, left, right, (left, -1, (1,)))
            else:
                heads = [(right, 1, both)] * (sign in "→↔⇒⇔↦↪") + [(left, -1, both)] * (sign in "←↔⇐⇔")
                if double:
                    shaft(line - px * .07, left + px * .08 * (sign not in "⇒="), right - px * .08 * (sign not in "⇐="))
                    shaft(line + px * .07, left + px * .08 * (sign != "⇒"), right - px * .08 * (sign != "⇐"), *heads)
                else:
                    shaft(line, left, right, *heads)
                if sign == "↦":
                    path.moveTo(left, line - tip * .7)
                    path.lineTo(left, line + tip * .7)
                elif sign == "↪":
                    path.moveTo(left, line)
                    path.cubicTo(left - tip, line, left - tip, line - tip * 1.4, left + tip * .3, line - tip * 1.4)
            self.stroke(p, path, thick)
            above.draw(p, left + (long - above.wide) / 2, line - tip - above.down)
            if below:
                below.draw(p, left + (long - below.wide) / 2, line + tip + below.up)
        return Piece(long + px * .3, middle + tip + above.up + above.down, max(0, (tip + below.up + below.down if below else tip) - middle), draw)

    box_arrows = box_arrow

    def do_image(self, item, _size):
        def draw(p, x, y):
            photo = self.picture(item["f"]) if self.picture else None
            if photo is not None and not photo.isNull() and self.noted is None:
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                p.drawImage(QRectF(x, y - item["h"], item["w"], item["h"]), photo)
        return Piece(item["w"], item["h"], 0, draw)

    # The whole

    def draw(self, p, x, y, room=0):
        """With its upper left corner at x, y. With more room than it needs, it stands on its side of that."""
        room = room or self.room
        for piece, stops, start, at, up, down in self.set_:
            left = x + max(0, room - piece.wide) * {"right": 1, "centre": .5}.get(self.where, 0)
            if self.noted is not None:
                self.noted.append(Line((), start, left, y + at, up, down, stops))
            piece.draw(p, left, y + at)

    def places(self, x=0, y=0, room=0):
        """Every line to write in, from the outermost to the ones deep inside."""
        nowhere = QImage(1, 1, QImage.Format.Format_ARGB32)
        p = QPainter(nowhere)
        self.noted = []
        try:
            self.draw(p, x, y, room)
            return self.noted
        finally:
            self.noted = None
            p.end()
