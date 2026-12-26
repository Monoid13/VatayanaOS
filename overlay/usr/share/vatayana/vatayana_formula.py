"""Shows a formula as in a schoolbook: fractions, powers, roots, matrices. vatayana_algebra.py makes them, as boxes inside boxes."""
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPalette, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from vatayana_ui import _


class Piece:
    """A part with its place: how wide it is, how far it goes above and below the line, and how to draw it."""

    def __init__(self, wide, up, down, draw):
        self.wide, self.up, self.down, self.draw = wide, up, down, draw


class Setter:
    def __init__(self, font, smallest=8.0):
        self.font, self.smallest = font, smallest

    def sized(self, size, slanted=False):
        font = QFont(self.font)
        font.setPointSizeF(max(self.smallest, size))
        font.setItalic(slanted)
        return font

    def text(self, text, size, slanted=False):
        font = self.sized(size, slanted)
        measure = QFontMetricsF(font)

        def draw(p, x, y):
            p.setFont(font)
            p.drawText(QPointF(x, y), text)
        return Piece(measure.horizontalAdvance(text) + (size * .08 if slanted else 0), measure.capHeight() * 1.15, measure.descent() * .75, draw)

    def line(self, size):
        """How thick lines are, and how high above the line of text the middle of a + is."""
        return max(1.0, size / 13), QFontMetricsF(self.sized(size)).xHeight() * .62

    def side(self, pieces):
        def draw(p, x, y):
            for piece in pieces:
                piece.draw(p, x, y)
                x += piece.wide
        return Piece(sum(piece.wide for piece in pieces), max((piece.up for piece in pieces), default=0), max((piece.down for piece in pieces), default=0), draw)

    def __call__(self, box, size):
        if isinstance(box, str):
            return self.text(box, size)
        kind, rest = box[0], box[1:]
        return getattr(self, "do_" + kind)(size, *rest)

    def do_row(self, size, *parts):
        return self.side([self(part, size) for part in parts])

    def do_letter(self, size, name):
        return self.text(name, size, slanted=True)

    def do_name(self, size, name):
        return self.text(name, size)

    def do_word(self, size, word):
        return self.text(_(word), size)

    def do_frac(self, size, above, below):
        above, below = self(above, size * .88), self(below, size * .88)
        thick, middle = self.line(size)
        gap, edge = size * .24, size * .22
        wide = max(above.wide, below.wide) + 2 * edge

        def draw(p, x, y):
            above.draw(p, x + (wide - above.wide) / 2, y - middle - gap - above.down)
            below.draw(p, x + (wide - below.wide) / 2, y - middle + gap + below.up)
            p.fillRect(QRectF(x + edge * .4, y - middle - thick / 2, wide - edge * .8, thick), p.pen().color())
        return Piece(wide, middle + gap + above.up + above.down, max(0, gap + below.up + below.down - middle), draw)

    def do_sup(self, size, base, high):
        base, high = self(base, size), self(high, size * .7)
        lift = max(base.up - high.up * .45, size * .42) + high.down * .3

        def draw(p, x, y):
            base.draw(p, x, y)
            high.draw(p, x + base.wide + size * .05, y - lift)
        return Piece(base.wide + high.wide + size * .1, max(base.up, lift + high.up), base.down, draw)

    def do_sub(self, size, base, low):
        base, low = self(base, size), self(low, size * .7)
        drop = size * .22

        def draw(p, x, y):
            base.draw(p, x, y)
            low.draw(p, x + base.wide + size * .03, y + drop)
        return Piece(base.wide + low.wide + size * .08, base.up, max(base.down, drop + low.down), draw)

    def do_root(self, size, inside, count):
        inside = self(inside, size)
        thick, _middle = self.line(size)
        count = self(count, size * .6) if count else None
        up, hook = inside.up + size * .28, size * .62
        first = max(0, count.wide - hook * .45) if count else 0

        def draw(p, x, y):
            x += first
            path = QPainterPath(QPointF(x, y - up * .38))
            path.lineTo(x + hook * .28, y - up * .46)
            path.lineTo(x + hook * .58, y + inside.down)
            path.lineTo(x + hook, y - up)
            path.lineTo(x + hook + inside.wide + size * .18, y - up)
            pen = QPen(p.pen())
            p.setPen(QPen(pen.color(), thick, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPath(path)
            p.setPen(pen)
            if count:
                count.draw(p, x + hook * .45 - count.wide, y - up * .62)
            inside.draw(p, x + hook + size * .08, y)
        return Piece(first + hook + inside.wide + size * .3, up + size * .12 + (count.up * .4 if count else 0), inside.down + size * .05, draw)

    def around(self, size, inside, shape):
        """Brackets as high as what's in them."""
        thick, _middle = self.line(size)
        up, down, edge = inside.up + size * .12, inside.down + size * .08, size * .36

        def draw(p, x, y):
            inside.draw(p, x + edge, y)
            pen = QPen(p.pen())
            p.setPen(QPen(pen.color(), thick * 1.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            top, bottom = y - up, y + down
            for near, far in ((x + edge * .3, x + edge * .82), (x + inside.wide + edge * 1.7, x + inside.wide + edge * 1.18)):
                path = QPainterPath(QPointF(far, top))
                if shape == "round":
                    path.cubicTo(near, top + (bottom - top) * .22, near, top + (bottom - top) * .78, far, bottom)
                elif shape == "square":
                    path.lineTo(near, top)
                    path.lineTo(near, bottom)
                    path.lineTo(far, bottom)
                else:
                    path = QPainterPath(QPointF((near + far) / 2, top))
                    path.lineTo((near + far) / 2, bottom)
                p.drawPath(path)
            p.setPen(pen)
        return Piece(inside.wide + 2 * edge, up + thick, down + thick, draw)

    def do_paren(self, size, inside):
        return self.around(size, self(inside, size), "round")

    def do_bars(self, size, inside):
        """|x|, or a determinant: then the lines stand in place of the matrix's own brackets."""
        return self.around(size, self.table(size, inside[1], size * .9) if inside[0] == "matrix" else self(inside, size), "line")

    def table(self, size, rows, space, left=False):
        made = [[self(cell, size) for cell in line] for line in rows]
        wides = [max(line[c].wide for line in made) for c in range(len(made[0]))]
        ups, downs = [max(cell.up for cell in line) for line in made], [max(cell.down for cell in line) for line in made]
        gap, middle = size * .38, self.line(size)[1]
        high = sum(ups) + sum(downs) + gap * (len(made) - 1)
        up = high / 2 + middle

        def draw(p, x, y):
            top = y - up
            for line, above, below in zip(made, ups, downs):
                at = x
                for cell, wide in zip(line, wides):
                    cell.draw(p, at if left else at + (wide - cell.wide) / 2, top + above)
                    at += wide + space
                top += above + below + gap
        return Piece(sum(wides) + space * (len(wides) - 1), up, max(0, high - up), draw)

    def do_matrix(self, size, rows):
        return self.around(size, self.table(size, rows, size * .9), "square")

    def do_table(self, size, rows):
        """A truth table: a line under the names, and one before the result."""
        inside, thick = self.table(size, rows, size * 1.1), self.line(size)[0]
        first = max(self(cell, size).up + self(cell, size).down for cell in rows[0]) + size * .19
        last = max(self(line[-1], size).wide for line in rows)

        def draw(p, x, y):
            inside.draw(p, x, y)
            p.fillRect(QRectF(x, y - inside.up + first, inside.wide, thick), p.pen().color())
            p.fillRect(QRectF(x + inside.wide - last - size * .55, y - inside.up, thick, inside.up + inside.down), p.pen().color())
        return Piece(inside.wide, inside.up, inside.down, draw)

    def do_cases(self, size, rows):
        return self.do_lines(size, [[value, ["row", ["word", "if"], " ", when] if when != ["word", "otherwise"] else when] for value, when in rows])

    def do_lines(self, size, rows):
        """Equations below each other, with one large bracket."""
        inside = self.table(size * .92, rows, size, left=True)
        edge = size * .7

        def draw(p, x, y):
            inside.draw(p, x + edge, y)
            top, bottom, near, far = y - inside.up, y + inside.down, x + edge * .2, x + edge * .75
            half, turn = (top + bottom) / 2, (near + far) / 2
            path = QPainterPath(QPointF(far, top))
            path.cubicTo(turn, top, turn, top, turn, top + size * .4)
            path.lineTo(turn, half - size * .3)
            path.quadTo(turn, half, near, half)
            path.quadTo(turn, half, turn, half + size * .3)
            path.lineTo(turn, bottom - size * .4)
            path.cubicTo(turn, bottom, turn, bottom, far, bottom)
            pen = QPen(p.pen())
            p.setPen(QPen(pen.color(), self.line(size)[0] * 1.1))
            p.drawPath(path)
            p.setPen(pen)
        return Piece(inside.wide + edge, inside.up, inside.down, draw)

    def do_big(self, size, sign, above, below):
        """∫ and ∑, with where they start and end."""
        font = self.sized(size * 1.55)
        measure = QFontMetricsF(font)
        shape = measure.tightBoundingRect(sign)
        middle = self.line(size)[1]
        shift = -middle - shape.center().y()
        above, below = (self(part, size * .66) if part else None for part in (above, below))
        up, down = -(shape.top() + shift), shape.bottom() + shift
        beside = sign == "∫"
        wide = measure.horizontalAdvance(sign)
        limits = max(above.wide if above else 0, below.wide if below else 0)
        whole = wide + (limits if beside else max(0, limits - wide)) + size * .25

        def draw(p, x, y):
            at = x if beside else x + (whole - size * .25 - wide) / 2
            p.setFont(font)
            p.drawText(QPointF(at, y + shift), sign)
            if above:
                p_x = (x + wide * .95, x + wide * .8) if beside else (x + (whole - size * .25 - above.wide) / 2, x + (whole - size * .25 - below.wide) / 2)
                above.draw(p, p_x[0], y - up + above.up * .55 if beside else y - up - above.down - size * .12)
                below.draw(p, p_x[1], y + down + below.down * .2 if beside else y + down + below.up + size * .12)
        extra = size * .15 if beside else 0
        return Piece(whole, up + (extra if beside or not above else above.up + above.down + size * .12) + (above.up * .3 if beside and above else 0),
                     down + (extra + (below.down if below else 0) if beside or not below else below.up + below.down + size * .12), draw)

    def do_under(self, size, word, below):
        word, below = self.text(word, size), self(below, size * .66)
        wide = max(word.wide, below.wide)

        def draw(p, x, y):
            word.draw(p, x + (wide - word.wide) / 2, y)
            below.draw(p, x + (wide - below.wide) / 2, y + size * .3 + below.up)
        return Piece(wide, word.up, size * .3 + below.up + below.down, draw)


class Formula(QWidget):
    """One formula. It gets a bit smaller to fit, and scrolls inside its card if that isn't enough."""

    def __init__(self, box, text, size=15):
        super().__init__()
        self.box, self.size_ = box, size
        self.setAccessibleName(text)
        self.setToolTip("")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.fit(10 ** 6)

    def show_box(self, box, text):
        self.box = box
        self.setAccessibleName(text)
        self.fit(10 ** 6)

    def picture(self, size=36):
        """Black on white, and large enough to print, for a document."""
        piece = Setter(self.font())(self.box, size)
        edge = size * .5
        made = QImage(min(16000, round(piece.wide + 2 * edge)), min(16000, round(piece.up + piece.down + 2 * edge)), QImage.Format.Format_RGB32)
        made.fill(Qt.GlobalColor.white)
        p = QPainter(made)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        p.setPen(Qt.GlobalColor.black)
        piece.draw(p, edge, edge + piece.up)
        p.end()
        return made

    def fit(self, room):
        for size in (self.size_, self.size_ * .87, self.size_ * .75):
            self.piece = Setter(self.font())(self.box, size)
            if self.piece.wide + 6 <= room:
                break
        self.setFixedSize(QSize(round(self.piece.wide) + 7, round(self.piece.up + self.piece.down) + 9))
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(self.palette().color(QPalette.ColorRole.Text))
        self.piece.draw(p, 3, 4 + self.piece.up)
