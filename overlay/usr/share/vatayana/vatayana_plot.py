"""Draws the calculator's graphs: axes, curves, areas and points. What's to be drawn comes from vatayana_graph.py."""
import math
import threading
import time
from decimal import Decimal

from PyQt6.QtCore import QEvent, QObject, QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPalette, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import QRubberBand, QSizePolicy, QWidget

import vatayana_calculator as sums
import vatayana_graph as graph
from vatayana_keys import blend
from vatayana_ui import _

# Easy to tell apart, also for the colour-blind: by day and by night
CURVES = {False: ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#7a4fd0", "#cf2f3c", "#8c6239", "#4a4a4a"),
          True: ("#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9d7cf0", "#f0616b", "#b98a5c", "#c4c4c4")}
FAR = 1e5                       # farther away than that, drawing gets slow
QUICK = .05                     # seconds that a picture may spend on following curves. What takes longer is done beside the window
PATIENCE = 4                    # seconds for one curve, beside the window. Then it says that this one takes too long
SLOW = .045                     # seconds: a picture that takes longer isn't made again for each step of the mouse
PI_STEPS = [(1, 12), (1, 6), (1, 4), (1, 2), (1, 1), (2, 1), (5, 1), (10, 1), (20, 1), (50, 1), (100, 1), (1000, 1)]
DEGREES = (1, 5, 10, 15, 30, 45, 90, 180, 360, 720, 1800, 3600)


def night(widget):
    return widget.palette().color(QPalette.ColorRole.Base).lightness() < 128


def tint(colour, dark):
    """Its colour: one of ours by number, or one that someone chose."""
    return QColor(CURVES[dark][colour % len(CURVES[dark])] if isinstance(colour, int) else colour)


class Item:
    """One line of the list, as it's drawn."""

    def __init__(self, parts=(), colour=0, name="", style="line", wide=2.0, chosen=False, values=False, marks=None, row=None, joined=False):
        self.parts, self.colour, self.name, self.style, self.wide, self.chosen, self.values, self.marks, self.row, self.joined = parts, colour, name, style, wide, chosen, values, marks if marks is not None else [], row, joined


class Through:
    """A formula seen through an axis whose steps are ×10, ×100, ×1000."""

    def __init__(self, work, turn_in=None, turn_out=None):
        self.work, self.turn_in, self.turn_out = work, turn_in, turn_out

    def __call__(self, at):
        value = self.work(self.turn_in(at) if self.turn_in else at)
        return self.turn_out(value) if self.turn_out else value

    def row(self, places):
        values = self.work.row([self.turn_in(at) for at in places] if self.turn_in else places)
        return [self.turn_out(v) for v in values] if self.turn_out else values


class Held:
    """x² + y² with y held at one value."""

    def __init__(self, work, value, first=True):
        self.work, self.value, self.first = work, value, first

    def __call__(self, at):
        return self.work(at, self.value) if self.first else self.work(self.value, at)

    def row(self, places):
        return self.work.row(places, self.value) if self.first else [self.work(self.value, at) for at in places]


def up(value):
    """An axis with ×10 steps, and back."""
    return 10.0 ** value if value < 300 else math.inf


def down(value):
    return math.log10(value) if value > 0 else math.nan


def derived(work):
    """The slope of a curve, ready to use."""
    return graph.Quick(graph.slope(work.tree, work.letters[0]), work.letters, work.tools)


class Tracer(QObject):
    """Follows the curves that take longer, beside the window. The newest wish comes next."""
    done = pyqtSignal(object, object, object, float, int)

    def __init__(self):
        super().__init__()
        self.wish, self.count, self.came, self.ended, self.bell, self.thread = None, 0, 0, False, threading.Event(), None

    @property
    def busy(self):
        """Is the newest wish still open?"""
        return self.came != self.count

    def ask(self, *wish):
        self.count += 1
        self.wish = *wish, self.count
        self.bell.set()
        if not self.thread:
            self.thread = threading.Thread(target=self.work, daemon=True)
            self.thread.start()

    def end(self, *_what):
        self.ended = True
        self.bell.set()

    def work(self):
        while True:
            self.bell.wait()
            self.bell.clear()
            if self.ended:
                return
            wish, self.wish = self.wish, None
            if wish is None:
                continue
            jobs, items, view, number = wish
            start, found = time.monotonic(), {}
            graph.clock.asked = lambda start=start: self.ended or self.wish is not None and time.monotonic() > start + .5
            for key, do in jobs.items():
                graph.clock.give(PATIENCE)
                try:
                    found[key] = do()
                except graph.Slow:
                    if self.wish is None:
                        found[key] = None                   # too slow, whoever draws it
                except (ArithmeticError, ValueError, TypeError, MemoryError, RecursionError):
                    found[key] = None
            try:
                self.done.emit(found, items, view, time.monotonic() - start, number)
            except RuntimeError:                            # the window is gone
                return


class Later(Exception):
    """This curve is still being followed."""


class Plot(QWidget):
    """The graph. Drag to move, turn the wheel to zoom, point at a curve to read it."""
    chose, moved, dropped = pyqtSignal(object), pyqtSignal(object, int, float, float), pyqtSignal()
    changed_view = pyqtSignal()

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(_("Graph"))
        self.setMinimumSize(240, 200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents)
        self.grabGesture(Qt.GestureType.PinchGesture)
        self.options = self.usual()
        self.held = self.at = self.spot = self.grip = self.band = None
        self.boxing, self.went, self.cost, self.shapes, self.known = False, False, 0, [], {}
        self.slow, self.late_keys, self.asked = 0.0, set(), None
        self.before, self.traces, self.used, self.jobs, self.spent = None, {}, set(), None, 0.0
        self.tracer = Tracer()
        self.tracer.done.connect(self.traced)
        self.destroyed.connect(self.tracer.end)
        self.rest = QTimer(self, singleShot=True, interval=130)
        self.rest.timeout.connect(self.finer)
        self.home()

    @staticmethod
    def usual():
        return {"grid": "lines", "numbers": True, "names": ["", ""], "step": ["auto", "auto"], "log": [False, False]}

    # What's seen

    def home(self):
        self.x = self.y = 0.0
        self.across = self.up = 0.0             # units for one pixel; 0 means: fit the window
        self.changed()
        self.changed_view.emit()

    def changed(self, rough=False, moved=False):
        """The picture isn't right any more. If it only moved, a slow one can be shifted for the moment."""
        if not (rough and moved and self.cost > SLOW):
            self.layer = None
        self.rough = rough
        self.stale = self.layer is not None
        if rough:
            self.rest.start()
        self.update()

    def finer(self):
        self.layer, self.rough, self.stale = None, False, True
        self.update()

    def scale(self):
        if not self.across:
            self.across = self.up = 20 / max(1, min(self.width(), self.height() * 1.4))
        return self.across, self.up

    def bounds(self):
        """left, right, low, high, in steps of the axes"""
        a, u = self.scale()
        return self.x - a * self.width() / 2, self.x + a * self.width() / 2, self.y - u * self.height() / 2, self.y + u * self.height() / 2

    def show_bounds(self, left, right, low, high):
        """From here to there exactly, in the numbers of the axes."""
        if self.options["log"][0]:
            left, right = down(left), down(right)
        if self.options["log"][1]:
            low, high = down(low), down(high)
        if not (right > left and high > low):               # also if one isn't a number
            return False
        self.x, self.across = (left + right) / 2, (right - left) / max(1, self.width())
        self.y, self.up = (low + high) / 2, (high - low) / max(1, self.height())
        self.keep_near()
        return True

    def real_bounds(self):
        left, right, low, high = self.bounds()
        if self.options["log"][0]:
            left, right = up(left), up(right)
        if self.options["log"][1]:
            low, high = up(low), up(high)
        return left, right, low, high

    def place(self, x, y):
        a, u = self.scale()
        if self.options["log"][0]:
            x = down(x)
        if self.options["log"][1]:
            y = down(y)
        if x != x or y != y:
            return QPointF(-FAR, -FAR)
        return QPointF(max(-FAR, min(FAR, self.width() / 2 + (x - self.x) / a)), max(-FAR, min(FAR, self.height() / 2 - (y - self.y) / u)))

    def x_at(self, pixel):
        x = self.x + (pixel - self.width() / 2) * self.scale()[0]
        return up(x) if self.options["log"][0] else x

    def y_at(self, pixel):
        y = self.y - (pixel - self.height() / 2) * self.scale()[1]
        return up(y) if self.options["log"][1] else y

    def zoom(self, times, at=None, x=True, y=True, rough=False):
        a, u = self.scale()
        at = at or QPointF(self.width() / 2, self.height() / 2)
        times = max(times, 1e-8 / min(a, u)) if times < 1 else min(times, 1e8 / max(a, u))
        if x:
            self.x += (at.x() - self.width() / 2) * a * (1 - times)
        if y:
            self.y -= (at.y() - self.height() / 2) * u * (1 - times)
        self.across, self.up = a * times if x else a, u * times if y else u
        self.keep_near(rough)

    def keep_near(self, rough=False):
        self.x, self.y = max(-1e10, min(1e10, self.x)), max(-1e10, min(1e10, self.y))
        self.across = max(self.across, abs(self.x) * 1e-11)
        self.up = max(self.up, abs(self.y) * 1e-11)
        for way, value in enumerate((self.x, self.y)):
            if self.options["log"][way]:
                if way:
                    self.y, self.up = max(-250.0, min(250.0, value)), min(self.up, .8)
                else:
                    self.x, self.across = max(-250.0, min(250.0, value)), min(self.across, .8)
        self.changed(rough, True)
        self.changed_view.emit()

    def use_log(self, way, on):
        """Steps ×10 on one axis. What's seen stays about the same."""
        bounds = list(self.real_bounds())
        self.options["log"][way] = on
        low, high = bounds[2 * way:2 * way + 2]
        if on and low <= 0:
            low, high = (high / 1e4, high) if high > 0 else (.1, 1000.0)
        bounds[2 * way:2 * way + 2] = low, high
        self.show_bounds(*bounds)

    def equal(self):
        """The same scale both ways, so that a circle is round."""
        a, u = self.scale()
        self.across = self.up = math.sqrt(a * u)
        self.keep_near()

    def fit(self):
        """Change the height, so that the curves can be seen. Points and rings are shown whole."""
        left, right, low, high = self.bounds()
        ys, spots = [], []
        log_x, log_y = self.options["log"]
        for item in self.page.items():
            for part in item.parts:
                if part.kind in ("curve", "shade"):
                    ends = part.ends or (-math.inf, math.inf)
                    for work in part.work:
                        ys += [v for x, v in ((x, work(x)) for x in (self.x_at(i) for i in range(0, self.width(), 2))) if v == v and ends[0] <= x <= ends[1]]
                    if part.kind == "shade":
                        spots += [(ends[0], 0.0), (ends[1], 0.0)]
                elif part.kind == "path":
                    spots += [(x, y) for x, y in zip(*(work.row([part.ends[0] + (part.ends[1] - part.ends[0]) * i / 200 for i in range(201)]) for work in part.work))]
                elif part.kind in ("points", "polygon", "segment", "vector", "line"):
                    spots += part.work
                elif part.kind == "circle":
                    (x, y), r = part.work[0], abs(part.facts["size"])
                    spots += [(x - r, y - r), (x + r, y + r)]
                elif part.kind == "histogram":
                    spots += [(x, y) for x, y, _next in bars(part)] + [(part.work[0], 0.0), (part.work[-1], 0.0)]
                elif part.kind == "boxplot":
                    spots += [(part.work[0], 0.0), (part.work[-1], 2.0)]
        ys = sorted(down(v) for v in ys) if log_y else sorted(ys)
        ys = [v for v in ys if v == v]
        spots = [(down(x) if log_x else x, down(y) if log_y else y) for x, y in spots]
        spots = [(x, y) for x, y in spots if x - x == 0 and y - y == 0]
        if spots:
            xs = [x for x, _y in spots]
            room = (max(xs) - min(xs)) * 1.2 or self.across * self.width()
            if not ys or min(xs) < left or max(xs) > right:
                self.x, self.across = (max(xs) + min(xs)) / 2, min(1e8, max(1e-8, room / max(1, self.width())))
        most = ys[len(ys) // 50:len(ys) - len(ys) // 50] + sorted(y for _x, y in spots)
        if most:
            low, high = min(most), max(most)
            room = (high - low) * 1.2 or max(2.0, abs(high))
            self.y, self.up = (low + high) / 2, min(1e8, max(1e-8, room / max(1, self.height())))
        if most or spots:
            self.keep_near()

    # The axes

    def number(self, value, step):
        """On an axis: only as many digits as it needs."""
        size = math.floor(math.log10(abs(value)) + 1e-9)
        count = max(1, size + 1 if size < 6 else 1, min(15, 1 + size - math.floor(math.log10(step) + 1e-9)))
        return sums.show(Decimal(repr(value)), self.page.style, count) if 1e-4 <= abs(value) < 1e6 else sums.show(Decimal(repr(value)), self.page.style, count, powers=True)

    def exact(self, value):
        return sums.show(Decimal(repr(graph.neat(value))), self.page.style, 7)

    def pair(self, x, y):
        return f"({self.exact(x)}{';' if self.page.style.point == ',' else ','} {self.exact(y)})"

    def marks(self, way):
        """Where an axis has its lines: (the place, its text or None for a small step)."""
        left, right, low, high = self.bounds()
        low, high, room = (left, right, self.width() / 90) if not way else (low, high, self.height() / 60)
        if self.options["log"][way]:
            out, every = [], max(1, math.ceil((high - low) / max(1, room)))
            if high - low < 1:                              # less than from 1 to 10
                step, marks = graph.ticks(up(low), up(high), room)
                return [(down(v), self.number(v, step)) for v in marks if v > 0]
            for power in range(math.floor(low), math.ceil(high) + 1):
                if power % every == 0:
                    out.append((float(power), self.number(10.0 ** power, 10.0 ** power)))
                    if every == 1:
                        out += [(power + math.log10(k), None) for k in range(2, 10)]
            return [mark for mark in out if low <= mark[0] <= high]
        kind, raw = self.options["step"][way], (high - low) / max(1, room)
        if kind == "pi" and math.pi / 12 * .4 < raw < 1000 * math.pi:
            above, below = next((pair for pair in PI_STEPS if math.pi * pair[0] / pair[1] >= raw), PI_STEPS[-1])
            step, text = math.pi * above / below, lambda n: self.pi_text(n * above, below)
        elif kind == "degrees" and .5 < raw < 3600:
            step = next(v for v in DEGREES if v >= raw)
            text = lambda n: self.number(float(n * step), step) + "°"                     # noqa: E731
        else:
            step, marks = graph.ticks(low, high, room)
            parts = 4 if f"{step:e}"[0] == "2" else 5
            small = [(n * step / parts, None) for n in range(math.ceil(low / step * parts), math.floor(high / step * parts) + 1) if n % parts]
            return small + [(v, "" if abs(v) < step / 2 else self.number(v, step)) for v in marks]
        return [(n * step, text(n) if n else "") for n in range(math.ceil(low / step), math.floor(high / step) + 1)]

    @staticmethod
    def pi_text(above, below):
        share = math.gcd(above, below)
        above, below = above // share, below // share
        return ("−" if above < 0 else "") + ("" if abs(above) == 1 else str(abs(above))) + "π" + (f"/{below}" if below > 1 else "")

    def draw_grid(self, p, colours, texts):
        ink, ground, soft = colours
        measure = QFontMetricsF(p.font())
        wide, high = self.width(), self.height()
        a, u = self.scale()
        zero = QPointF(wide / 2 - self.x / a if not self.options["log"][0] else -9, high / 2 + self.y / u if not self.options["log"][1] else high + 9)
        grid = self.options["grid"]
        if grid == "circles" and not any(self.options["log"]):
            self.draw_circles(p, colours, zero)
        for way in (0, 1):
            main = []
            for v, text in self.marks(way):
                spot = wide / 2 + (v - self.x) / a if not way else high / 2 - (v - self.y) / u
                line = (QPointF(spot, 0), QPointF(spot, high)) if not way else (QPointF(0, spot), QPointF(wide, spot))
                if text == "":
                    main.append(line)
                    continue
                if grid == "lines":
                    p.setPen(QPen(blend(ground, ink, .055 if text is None else .15), 1))
                    p.drawLine(*line)
                elif text is not None:                      # only short marks on the axis
                    p.setPen(QPen(blend(ground, ink, .5), 1))
                    x0, y0 = min(max(zero.x(), 0), wide), min(max(zero.y(), 0), high)
                    p.drawLine(QPointF(spot, y0 - 3), QPointF(spot, y0 + 3)) if not way else p.drawLine(QPointF(x0 - 3, spot), QPointF(x0 + 3, spot))
                if text and self.options["numbers"]:
                    long = measure.horizontalAdvance(text)
                    if not way and long / 2 < spot < wide - long / 2:
                        texts.append((QRectF(spot - long / 2 - 2, min(max(zero.y() + 2, 2), high - measure.height() - 2), long + 4, measure.height()), text))
                    elif way and measure.height() / 2 < spot < high - measure.height() / 2:
                        texts.append((QRectF(min(max(zero.x() - long - 8, 3), wide - long - 6), spot - measure.height() / 2, long + 4, measure.height()), text))
            p.setPen(QPen(blend(ground, ink, .6), 1.3))
            for line in main:
                p.drawLine(*line)
        for way, name in enumerate(self.options["names"]):
            if name:
                long = min(measure.horizontalAdvance(name), wide * .6)
                x = wide - long - 10 if not way else min(max(zero.x() + 8, 6), wide - long - 10)
                y = min(max(zero.y() - measure.height() - 4, 4), high - 2 * measure.height() - 8) if not way else 5
                texts.append((QRectF(x, y, long + 4, measure.height()), name))

    def draw_circles(self, p, colours, zero):
        ink, ground, _soft = colours
        a, u = self.scale()
        corners = [math.hypot((x - zero.x()) * a, (y - zero.y()) * u) for x in (0, self.width()) for y in (0, self.height())]
        inside = 0 <= zero.x() <= self.width() and 0 <= zero.y() <= self.height()
        step, marks = graph.ticks(0 if inside else min(corners) * .5, max(corners), max(corners) / a / 75)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(blend(ground, ink, .15), 1))
        for r in marks:
            if r > 0:
                p.drawEllipse(zero, r / a, r / u)
        for turn in range(0, 360, 15):
            far = max(corners)
            p.setPen(QPen(blend(ground, ink, .14 if turn % 30 == 0 else .06), 1))
            p.drawLine(zero, QPointF(zero.x() + far * math.cos(math.radians(turn)) / a, zero.y() - far * math.sin(math.radians(turn)) / u))

    # The picture

    def colours(self):
        colour = self.palette().color
        ink, ground = colour(QPalette.ColorRole.Text), colour(QPalette.ColorRole.Base)
        return ink, ground, blend(ground, ink, .66)

    def small(self):
        font = QFont(self.font())
        font.setPointSizeF(max(7.5, font.pointSizeF() - 1.5))
        return font

    # Following the curves

    def view(self):
        return *self.bounds(), self.width(), self.height(), *self.options["log"]

    def trace(self, kind, part, rough, do):
        """What do() finds. If the picture has taken long enough already, it's worked out beside the window."""
        key = kind, tuple(part.work), tuple(part.ends or ()), rough, self.view()
        self.used.add(key)
        if key not in self.traces:
            if self.jobs is None:                           # a picture to keep: it waits for everything
                graph.clock.give(PATIENCE)
                return do()
            start, end = time.monotonic(), graph.clock.end
            try:
                if self.spent > QUICK:
                    raise graph.Slow
                graph.clock.give(QUICK)
                self.traces[key] = do()
            except graph.Slow:
                self.jobs[key] = do
                raise Later from None
            finally:
                graph.clock.end = end
                self.spent += time.monotonic() - start
        if self.traces[key] is None:
            raise graph.Slow
        return self.traces[key]

    def renew(self, items=None):
        """A new picture. While something in it takes longer, the one before stays."""
        ratio = self.devicePixelRatioF()
        layer = QPixmap(round(self.width() * ratio), round(self.height() * ratio))
        layer.setDevicePixelRatio(ratio)
        start, self.jobs, self.spent, self.used = time.monotonic(), {}, 0.0, set()
        rough, shown = self.rough and self.cost > SLOW / 3, items or self.page.items()
        self.render_to(layer, rough, shown)
        jobs, self.jobs = self.jobs, None
        if jobs and items:
            return
        self.layer, self.stale = layer, False
        if jobs:
            if not (self.tracer.busy and self.asked == jobs.keys()):
                self.asked = jobs.keys()
                self.tracer.ask(jobs, shown, (self.view(), self.rough))
            if self.before and self.before[0].size() == layer.size():
                (self.layer, self.seen), self.stale = self.before, True
                return
        else:
            self.before = layer, self.bounds()
            self.traces = {key: found for key, found in self.traces.items() if key in self.used}
            if not self.rough:
                self.cost = max(time.monotonic() - start, self.slow if self.slow and self.used & self.late_keys else 0)
        self.seen = self.bounds()

    def traced(self, found, items, view, seconds, number):
        self.tracer.came = number
        self.traces |= found
        self.slow, self.late_keys = seconds, set(found)
        if self.tracer.busy and view == (self.view(), self.rough):          # already moved on, but this is what it was a moment ago
            self.renew(items)
            self.stale = True
        elif not self.tracer.busy:
            self.layer = None
        self.update()

    def render_to(self, device, rough=False, items=None):
        """Everything except what follows the mouse."""
        p = QPainter(device)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        colours = ink, ground, soft = self.colours()
        p.fillRect(QRectF(0, 0, self.width(), self.height()), ground)
        p.setFont(self.small())
        texts = []
        self.draw_grid(p, colours, texts)
        self.shapes, self.known = [], {}
        items = self.page.items() if items is None else items
        graph.clock.give(1.2)
        late = []
        dark = night(self)
        for item in sorted(items, key=lambda item: item.chosen):
            for part in item.parts:
                try:
                    getattr(self, "draw_" + part.kind)(p, item, part, tint(item.colour, dark), rough)
                except Later:
                    pass
                except graph.Slow:
                    late.append(item)
                    graph.clock.give(.3)
        graph.clock.end = math.inf
        if hasattr(self.page, "too_slow"):
            self.page.too_slow(late)
        for box, text in texts:                 # over the curves, on a bit of the background
            veil = QColor(ground)
            veil.setAlpha(205)
            p.fillRect(box, veil)
            p.setPen(soft)
            p.drawText(box, Qt.AlignmentFlag.AlignCenter, text)
        for item in items:
            for x, y, *_what in item.marks:
                self.label(p, self.place(x, y), self.pair(x, y), tint(item.colour, dark), colours)
        p.end()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        colour = self.palette().color
        colours = ink, ground, _soft = self.colours()
        whole = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        round_ = QPainterPath()
        round_.addRoundedRect(whole, 8, 8)
        p.fillPath(round_, ground)
        p.setClipPath(round_)
        ratio = self.devicePixelRatioF()
        if self.layer is None or self.layer.size() != QSize(round(self.width() * ratio), round(self.height() * ratio)):
            self.renew()
        if self.stale:                          # the old picture, moved and stretched, until there's time for a new one
            left, right, low, high = self.seen
            a, u = self.scale()
            p.drawPixmap(QRectF(self.width() / 2 + (left - self.x) / a, self.height() / 2 - (high - self.y) / u, (right - left) / a, (high - low) / u), self.layer, QRectF(self.layer.rect()))
        else:
            p.drawPixmap(0, 0, self.layer)
        p.setFont(self.small())
        if not self.stale:
            self.overlay(p, colours)
        p.setClipping(False)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(colour(QPalette.ColorRole.Highlight), 2) if self.hasFocus() else QPen(blend(ground, ink, .2), 1))
        p.drawRoundedRect(whole, 8, 8)

    def picture(self, times=2):
        """The graph as a picture, to save or to copy."""
        self.finer()
        image = QImage(self.width() * times, self.height() * times, QImage.Format.Format_RGB32)
        image.setDevicePixelRatio(times)
        self.render_to(image)
        self.layer = None
        return image

    # Each kind of thing

    def pen(self, item, colour, part=None):
        style = {"dashes": Qt.PenStyle.DashLine, "dots": Qt.PenStyle.DotLine}.get(item.style, Qt.PenStyle.SolidLine)
        return QPen(colour, item.wide * (1.45 if item.chosen else 1), style, Qt.PenCapStyle.RoundCap if style == Qt.PenStyle.SolidLine else Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.RoundJoin)

    def where(self):
        """What turns steps of the axes into pixels. Beside the window, the values from before are used."""
        a, u = self.scale()
        return a, u, self.width() / 2 - self.x / a, self.height() / 2 + self.y / u

    @staticmethod
    def on_screen(lines, swap, where):
        """Lines in steps of the axes, as pixels."""
        a, u, left, top = where
        out = []
        for line in lines:
            if swap:
                out.append([(min(FAR, max(-FAR, left + y / a)), min(FAR, max(-FAR, top - x / u))) for x, y in line])
            else:
                out.append([(min(FAR, max(-FAR, left + x / a)), min(FAR, max(-FAR, top - y / u))) for x, y in line])
        return out

    def strokes(self, p, item, part, lines, pen, given=None, thin=None):
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for at, line in enumerate(lines):
            if len(line) == 1 or len(line) == 2 and line[0] == line[1]:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(pen.color())
                p.drawEllipse(QPointF(*line[0]), pen.widthF() * .8, pen.widthF() * .8)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
            else:
                p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in line]) if thin is None else thin[at])
        self.shapes.append((item, part, lines, given))

    @staticmethod
    def thinner(lines):
        """The same lines to draw, without points that are too close together to be seen."""
        out = []
        for line in lines:
            kept = line[:1]
            for x, y in line[1:-1]:
                if abs(x - kept[-1][0]) + abs(y - kept[-1][1]) > 1.6:
                    kept.append((x, y))
            out.append(QPolygonF([QPointF(x, y) for x, y in kept + line[1:][-1:]]))
        return out

    def draw_curve(self, p, item, part, colour, rough, swap=False):
        left, right, low, high = self.bounds()
        log_x, log_y = self.options["log"]
        size = self.width()
        if swap:
            left, right, low, high, log_x, log_y, size = low, high, left, right, log_y, log_x, self.height()
        work = part.work[0]
        if log_x or log_y:
            work = Through(work, up if log_x else None, down if log_y else None)
        count = max(60, min(size, 1600) // (3 if rough else 1))
        pen = self.pen(item, colour)

        where = self.where()

        def follow():
            strokes = graph.wild(work, left, right, min(size, 1600), high - low)
            return strokes, [] if strokes and len(strokes) > count * .6 else self.on_screen(graph.lines(work, left, right, count, high - low, 800 if rough else 4000), swap, where)
        strokes, lines = self.trace("across" if swap else "curve", part, rough, follow)
        if strokes:
            shade = QColor(colour)
            shade.setAlpha(190)
            p.setPen(QPen(shade, max(1.0, size / min(size, 1600)) + .3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            bars = self.on_screen([[(x, a), (x, b)] for x, a, b in strokes], swap, where)
            for (x0, y0), (x1, y1) in bars:
                p.drawLine(QPointF(x0, y0), QPointF(x1, y1 + .5))
            if len(strokes) > count * .6:
                self.shapes.append((item, part, bars, None))
                return
        self.strokes(p, item, part, lines, pen)

    def draw_across(self, p, item, part, colour, rough):
        self.draw_curve(p, item, part, colour, rough, True)

    def draw_path(self, p, item, part, colour, rough):
        a, u = self.scale()
        log_x, log_y = self.options["log"]
        left, top = self.width() / 2 - self.x / a, self.height() / 2 + self.y / u

        def place(x, y):
            x, y = down(x) if log_x else x, down(y) if log_y else y
            return (-FAR, -FAR) if x != x or y != y else (min(FAR, max(-FAR, left + x / a)), min(FAR, max(-FAR, top - y / u)))

        def follow():
            found = graph.path(part.work, *part.ends, place, 600 if rough else 5000, 150 if rough else 360)
            return [[place(x, y) for x, y, _t in line] for line in found], found
        lines, found = self.trace("path", part, rough, follow)
        self.strokes(p, item, part, lines, self.pen(item, colour), found)

    @staticmethod
    def level(work, rough, view):
        left, right, low, high, wide, tall, log_x, log_y = view
        size = 15 if rough else 10
        return graph.level(work, left, right, low, high, max(8, wide // size), max(8, tall // size), up if log_x else None, up if log_y else None, 3 if rough else 4)

    def draw_implicit(self, p, item, part, colour, rough):
        where, view = self.where(), self.view()

        def follow():
            lines = self.on_screen(self.level(part.work[0], rough, view), False, where)
            return lines, self.thinner(lines)
        lines, thin = self.trace("implicit", part, rough, follow)
        self.strokes(p, item, part, lines, self.pen(item, colour), None, thin)

    def draw_region(self, p, item, part, colour, rough):
        left, right, low, high = self.bounds()
        log_x, log_y = self.options["log"]
        a, u = self.scale()
        x0, y0 = self.width() / 2 - self.x / a, self.height() / 2 + self.y / u
        shade = QColor(colour)
        shade.setAlpha(62 if night(self) else 48)
        wide, tall, where, view = self.width(), self.height(), self.where(), self.view()

        def follow():
            area = QPainterPath()
            area.setFillRule(Qt.FillRule.WindingFill)
            for one, two, y, three, four, z in graph.region(part.work, left, right, low, high, max(8, wide // (14 if rough else 8)), max(8, tall // (5 if rough else 2)), up if log_x else None, up if log_y else None):
                y, z = y0 - y / u, y0 - z / u
                area.addPolygon(QPolygonF([QPointF(x0 + one / a, y), QPointF(x0 + two / a, y), QPointF(x0 + four / a, z), QPointF(x0 + three / a, z)]))
            return area, [self.edge(part, at, rough, view, where) for at in range(len(part.work))]
        area, edges = self.trace("region", part, rough, follow)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)            # or fine lines would be seen between the strips
        p.fillPath(area, shade)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for lines, strict in zip(edges, part.facts["strict"]):
            pen = self.pen(item, colour)
            if strict:
                pen.setStyle(Qt.PenStyle.DashLine)
                pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            self.strokes(p, item, part, lines, pen)

    def edge(self, part, at, rough, view, where):
        """The edge that one of the conditions makes, only where the others are true as well."""
        log_x, log_y = view[-2:]
        lines = self.level(part.work[at], rough, view)
        others = [other for i, other in enumerate(part.work) if i != at]
        if others:
            kept = []
            for line in lines:
                now = []
                for x, y in line:
                    if all(other(up(x) if log_x else x, up(y) if log_y else y) > -1e-9 for other in others):
                        now.append((x, y))
                    elif now:
                        kept.append(now)
                        now = []
                if now:
                    kept.append(now)
            lines = kept
        return self.on_screen(lines, False, where)

    def draw_points(self, p, item, part, colour, rough):
        spots = [self.place(x, y) for x, y in part.work]
        if item.joined and len(spots) > 1:
            p.setPen(self.pen(item, colour))
            p.drawPolyline(QPolygonF(spots))
        ground = self.colours()[1]
        size = max(3.2, item.wide * 2.2) * (1.2 if item.chosen else 1)
        for spot, (x, y) in zip(spots, part.work):
            p.setPen(QPen(ground, 1.5))
            p.setBrush(colour)
            p.drawEllipse(spot, size, size)
        name = part.facts.get("name")
        for spot, (x, y) in zip(spots, part.work) if name or item.values else ():
            text = " ".join(filter(None, (name if len(spots) == 1 else "", self.pair(x, y) if item.values else "")))
            if text:
                self.label(p, spot, text, colour, self.colours(), False)
        self.shapes.append((item, part, [[(s.x(), s.y())] for s in spots], None))

    def label(self, p, spot, text, colour, colours, dot=True):
        """A few words beside a place."""
        ink, ground, _soft = colours
        if not (-20 < spot.x() < self.width() + 20 and -20 < spot.y() < self.height() + 20):
            return
        measure = QFontMetricsF(p.font())
        wide, high = measure.horizontalAdvance(text) + 12, measure.height() + 4
        x = spot.x() + 9 if spot.x() + 11 + wide < self.width() else spot.x() - 9 - wide
        y = spot.y() - high - 7 if spot.y() - high - 9 > 0 else spot.y() + 8
        if dot:
            p.setPen(QPen(ground, 1.5))
            p.setBrush(colour)
            p.drawEllipse(spot, 4.6, 4.6)
        veil = QColor(ground)
        veil.setAlpha(225)
        edge = QColor(colour)
        edge.setAlpha(150)
        p.setPen(QPen(edge, 1))
        p.setBrush(veil)
        p.drawRoundedRect(QRectF(x, y, wide, high), 5, 5)
        p.setPen(ink)
        p.drawText(QRectF(x, y, wide, high), Qt.AlignmentFlag.AlignCenter, text)

    def draw_shade(self, p, item, part, colour, rough):
        """The area between a curve and the axis, or between two curves."""
        low, high = sorted(part.ends)
        left, right = self.real_bounds()[:2]
        low, high = max(low, left), min(high, right)
        if low >= high:
            return
        count = max(20, min(600, int((high - low) / (right - left) * self.width())))
        xs = [low + (high - low) * i / count for i in range(count + 1)]
        tops = [work.row(xs) for work in part.work]
        if len(tops) == 1:
            tops.append([0.0] * len(xs))
        shade = QColor(colour)
        shade.setAlpha(80 if night(self) else 66)
        now, pen = [], self.pen(item, colour)
        pen.setWidthF(1.4)
        for x, a, b in [*zip(xs, *tops), (0, math.nan, math.nan)]:
            if a - a == 0 and b - b == 0:
                now.append((x, a, b))
                continue
            if len(now) > 1:
                shape = QPolygonF([self.place(x, a) for x, a, _b in now] + [self.place(x, b) for x, _a, b in reversed(now)])
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(shade)
                p.drawPolygon(shape)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPolyline(QPolygonF([self.place(x, a) for x, a, _b in now]))
            now = []

    def draw_segment(self, p, item, part, colour, rough):
        self.strokes(p, item, part, [[(s.x(), s.y()) for s in (self.place(*point) for point in part.work)]], self.pen(item, colour))

    def draw_line(self, p, item, part, colour, rough):
        (x0, y0), (x1, y1) = ((s.x(), s.y()) for s in (self.place(*point) for point in part.work))
        size = math.hypot(x1 - x0, y1 - y0)
        if size:
            far = 4 * (self.width() + self.height()) + abs(x0) + abs(y0)
            dx, dy = (x1 - x0) / size * far, (y1 - y0) / size * far
            self.strokes(p, item, part, [[(x0 - dx, y0 - dy), (x0 + dx, y0 + dy)]], self.pen(item, colour))

    def draw_vector(self, p, item, part, colour, rough):
        for start, end in zip(part.work[::2], part.work[1::2]):
            a, b = self.place(*start), self.place(*end)
            self.strokes(p, item, part, [[(a.x(), a.y()), (b.x(), b.y())]], self.pen(item, colour))
            arrow(p, a, b, colour, item.wide * 3 + 4)

    def draw_polygon(self, p, item, part, colour, rough):
        shape = QPolygonF([self.place(*point) for point in part.work])
        shade = QColor(colour)
        shade.setAlpha(62)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(shade)
        p.drawPolygon(shape)
        ring = [(s.x(), s.y()) for s in shape]
        self.strokes(p, item, part, [[*ring, ring[0]]], self.pen(item, colour))

    def draw_circle(self, p, item, part, colour, rough):
        (x, y), r = part.work[0], abs(part.facts["size"])
        ring = [self.place(x + r * math.cos(i * math.pi / 90), y + r * math.sin(i * math.pi / 90)) for i in range(181)]
        self.strokes(p, item, part, [[(s.x(), s.y()) for s in ring]], self.pen(item, colour))

    def draw_histogram(self, p, item, part, colour, rough):
        shade = QColor(colour)
        shade.setAlpha(110)
        p.setPen(QPen(colour, 1.2))
        p.setBrush(shade)
        for x, high, end in bars(part):
            if high:
                p.drawRect(QRectF(self.place(x, high), self.place(end, 0)))

    def draw_boxplot(self, p, item, part, colour, rough):
        """The middle half as a box, and lines to the farthest that aren't unusually far."""
        values = part.work
        low, half, high = (quantile(values, share) for share in (.25, .5, .75))
        near = [v for v in values if low - 1.5 * (high - low) <= v <= high + 1.5 * (high - low)]
        shade = QColor(colour)
        shade.setAlpha(80)
        pen = self.pen(item, colour)
        p.setPen(pen)
        for a, b in ((min(near), low), (high, max(near))):
            p.drawLine(self.place(a, 1), self.place(b, 1))
        for end in (min(near), max(near)):
            p.drawLine(self.place(end, .8), self.place(end, 1.2))
        p.setBrush(shade)
        p.drawRect(QRectF(self.place(low, 1.4), self.place(high, .6)))
        p.drawLine(self.place(half, 1.4), self.place(half, .6))
        p.setBrush(colour)
        for v in values:
            if v not in near:
                p.drawEllipse(self.place(v, 1), 3, 3)

    # Points worth knowing

    def special(self, item):
        """Zeros, highest and lowest points, and where it meets the others: [(x, y, what)]."""
        if id(item) in self.known:
            return self.known[id(item)]
        found = []
        graph.clock.give(.5)
        try:
            for part in item.parts:
                found += self.own_points(part)
            for other in self.page.items():
                if other is not item:
                    found += self.crossings(item, other)
        except graph.Slow:
            pass
        graph.clock.end = math.inf
        out, places = [], set()
        for x, y, what in found:
            spot = self.place(x, y)
            key = round(spot.x() / 3), round(spot.y() / 3)
            if x - x == 0 and y - y == 0 and key not in places and 0 <= spot.x() <= self.width() and 0 <= spot.y() <= self.height():
                places.add(key)
                out.append((graph.neat(x, self.across * 100), graph.neat(y, self.up * 100), what))
        self.known[id(item)] = out[:120]
        return self.known[id(item)]

    def own_points(self, part):
        left, right, low, high = self.real_bounds()
        if part.kind in ("curve", "across"):
            work, swap = part.work[0], part.kind == "across"
            start, end = (low, high) if swap else (left, right)
            steep, count = derived(work), max(200, min(self.width(), 900))
            found = [(x, 0.0, "zero") for x in graph.zeros(work, start, end, count, steep)]
            found += [(x, work(x), what) for x, what in graph.extremes(work, steep, start, end, count)]
            if start <= 0 <= end:
                found.append((0.0, work(0.0), "axis"))
            return [(y, x, what) for x, y, what in found] if swap else found
        if part.kind == "implicit":
            work = part.work[0]
            return [(x, 0.0, "zero") for x in graph.zeros(Held(work, 0.0), left, right, 400)] + [(0.0, y, "axis") for y in graph.zeros(Held(work, 0.0, False), low, high, 400)]
        if part.kind == "path":
            one, two = part.work
            return [(one(t), 0.0, "zero") for t in graph.zeros(two, *part.ends, 400)] + [(0.0, two(t), "axis") for t in graph.zeros(one, *part.ends, 400)]
        return []

    @staticmethod
    def balance(part):
        """What's zero exactly on the curve, as a function of x and y."""
        work = part.work[0]
        return {"curve": lambda x, y: y - work(x), "across": lambda x, y: x - work(y), "implicit": work}.get(part.kind)

    def crossings(self, one, two):
        left, right, low, high = self.real_bounds()
        out = []
        for a in one.parts:
            for b in two.parts:
                if a.kind == b.kind == "curve" and a.work[0].tools is b.work[0].tools:
                    f, g = a.work[0], b.work[0]
                    gap = graph.Quick(graph.less(f.tree, graph.swapped(g.tree, g.letters[0], ("var", f.letters[0]))), f.letters, f.tools)
                    out += [(x, f(x), "crossing") for x in graph.zeros(gap, left, right, max(200, min(self.width(), 900)), derived(gap))]
                    continue
                if {a.kind, b.kind} - {"curve", "across", "implicit", "path"}:
                    continue
                lines = [next(((shape, given) for _item, part, shape, given in self.shapes if part is which), ([], None)) for which in (a, b)]
                near = graph.meetings(lines[0][0], lines[1][0], self.width(), self.height())
                f, g = self.balance(a), self.balance(b)
                for px, py, i, j in near:
                    if f and g:
                        better = graph.crossing(f, g, (self.x_at(px), self.y_at(py)))
                    else:
                        t, s = (given[1][at[0]][at[1]][2] if given[1] else 0 for given, at in zip(lines, (i, j)))
                        if not f and not g:
                            better = graph.crossing(lambda t, s: a.work[0](t) - b.work[0](s), lambda t, s: a.work[1](t) - b.work[1](s), (t, s))
                            better = better and (a.work[0](better[0]), a.work[1](better[0]))
                        else:
                            way, other, t = (a, g, t) if not f else (b, f, s)
                            step = (way.ends[1] - way.ends[0]) / 100
                            places = graph.zeros(lambda t: other(way.work[0](t), way.work[1](t)), max(t - step, way.ends[0]), min(t + step, way.ends[1]), 40)
                            t = min(places, key=lambda place: abs(place - t), default=None)
                            better = None if t is None else (way.work[0](t), way.work[1](t))
                    if better:
                        out.append((*better, "crossing"))
        return out

    # What follows the mouse

    def nearest(self, spot, reach=14):
        """The curve under the mouse: (its item, a place on it)."""
        best, found = reach * reach, None
        x, y = spot.x(), spot.y()
        for item, part, lines, _given in self.shapes:
            for line in lines:
                for (a, b), (c, d) in zip(line, line[1:] or line):
                    if (a > x + reach and c > x + reach) or (a < x - reach and c < x - reach):
                        continue
                    size = (c - a) ** 2 + (d - b) ** 2
                    share = max(0, min(1, ((x - a) * (c - a) + (y - b) * (d - b)) / size)) if size else 0
                    px, py = a + share * (c - a), b + share * (d - b)
                    far = (px - x) ** 2 + (py - y) ** 2
                    if far < best:
                        best, found = far, (item, part, QPointF(px, py))
        return found

    def overlay(self, p, colours):
        ink, ground, soft = colours
        items = self.page.items()
        dark, chosen = night(self), next((item for item in items if item.chosen), None)
        spots = self.special(chosen) if chosen else []
        for x, y, _what in spots:
            p.setPen(QPen(blend(ground, ink, .55), 1.4))
            p.setBrush(ground)
            p.drawEllipse(self.place(x, y), 3.6, 3.6)
        if self.at is None and self.spot is None or self.held is not None or self.band:
            return
        near = self.nearest(self.spot) if self.spot is not None else None
        if near and near[0] is not chosen:
            spots = spots + self.special(near[0])
        close = self.close_one(spots)
        if close:
            x, y, what = close
            item = near[0] if near else chosen
            self.label(p, self.place(x, y), self.pair(x, y), tint(item.colour, dark), colours)
            self.setAccessibleDescription(f"{_({'zero': 'Zero', 'axis': 'Where it meets the y-axis', 'high': 'Highest point nearby', 'low': 'Lowest point nearby', 'crossing': 'Where they cross'}[what])}: {self.pair(x, y)}")
            return
        if near and near[1].kind not in ("curve", "shade"):
            item, part, spot = near
            if part.kind == "points":
                k = min(range(len(part.work)), key=lambda i: math.dist((spot.x(), spot.y()), (self.place(*part.work[i]).x(), self.place(*part.work[i]).y())))
                x, y = part.work[k]
            else:
                x, y = self.x_at(spot.x()), self.y_at(spot.y())
                x, y = (float(f"{x:.4g}"), float(f"{y:.4g}"))
            self.label(p, spot, self.pair(x, y), tint(item.colour, dark), colours)
            self.setAccessibleDescription(self.pair(x, y))
            return
        curves = self.curves()
        if self.at is not None and curves:
            self.read_out(p, curves, QFontMetricsF(p.font()), ink, ground, soft)

    def close_one(self, spots, reach=11):
        if self.spot is None:
            return None
        far = lambda s: math.dist((self.spot.x(), self.spot.y()), (self.place(s[0], s[1]).x(), self.place(s[0], s[1]).y()))         # noqa: E731
        found = min(spots, key=far, default=None)
        return found if found and far(found) < reach else None

    def curves(self):
        """Those that have one y for each x."""
        dark = night(self)
        return [(tint(item.colour, dark), item.name or "y", part.work[0]) for item in self.page.items() for part in item.parts[:3] if part.kind == "curve"][:9]

    def values(self, curves):
        step = self.scale()[0]
        x = self.x_at(self.at)
        if self.options["log"][0]:
            x = float(f"{x:.4g}")
        else:
            x = round(x / step) * step
            x = float(f"{x:.{max(1, 2 + math.floor(math.log10(max(abs(x), step) / step)))}g}") if abs(x) > step / 2 else 0.0
        return x, [(colour, name, y(x)) for colour, name, y in curves]

    def read_out(self, p, curves, measure, ink, ground, soft):
        x, found = self.values(curves)
        spot = self.place(x, 1).x()
        p.setPen(QPen(soft, 1, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(spot, 0), QPointF(spot, self.height()))
        texts = [(None, f"x = {self.exact(x)}")]
        for colour, name, y in found:
            texts.append((colour, f"{name} = {_('no value') if math.isnan(y) else self.exact(y)}"))
            if not math.isnan(y):
                p.setPen(QPen(ground, 2))
                p.setBrush(colour)
                p.drawEllipse(self.place(x, y), 5, 5)
        wide, high = max(measure.horizontalAdvance(text) for _tint, text in texts) + 34, (measure.height() + 3) * len(texts) + 12
        box = QRectF(spot + 14 if spot + 14 + wide < self.width() - 4 else spot - 14 - wide, 10, wide, high)
        p.setPen(QPen(blend(ground, ink, .25), 1))
        p.setBrush(ground)
        p.drawRoundedRect(box, 6, 6)
        for i, (colour, text) in enumerate(texts):
            top = box.y() + 6 + i * (measure.height() + 3)
            if colour:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(colour)
                p.drawEllipse(QPointF(box.x() + 13, top + measure.height() / 2), 4, 4)
            p.setPen(ink)
            p.drawText(QRectF(box.x() + 24, top, wide, measure.height()), Qt.AlignmentFlag.AlignVCenter, text)
        self.setAccessibleDescription(", ".join(text for _tint, text in texts))

    # The mouse, the touchpad and the keys

    def grip_at(self, spot):
        """A point that can be dragged: (its item, which one)."""
        for item in reversed(self.page.items()):
            if item.row is not None and hasattr(item.row, "can_move"):
                for part in item.parts:
                    if part.kind == "points":
                        for i, point in enumerate(part.work):
                            at = self.place(*point)
                            if math.dist((spot.x(), spot.y()), (at.x(), at.y())) < 11 and item.row.can_move(i):
                                return item, i
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.went, self.first = False, event.position()
            if self.boxing or event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self.band = QRubberBand(QRubberBand.Shape.Rectangle, self)
                self.band.setGeometry(QRect(event.position().toPoint(), QSize()))
                self.band.show()
            elif grip := self.grip_at(event.position()):
                self.grip = grip
            else:
                self.held = event.position()
                self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        now = event.position()
        if (self.held or self.grip or self.band) is not None and (now - self.first).manhattanLength() > 3:
            self.went = True
        if self.band:
            self.band.setGeometry(QRect(self.first.toPoint(), now.toPoint()).normalized())
        elif self.grip:
            if self.went:
                step = 10 ** math.floor(math.log10(self.scale()[0] * 4))        # to round numbers
                self.moved.emit(self.grip[0].row, self.grip[1], round(self.x_at(now.x()) / step) * step, round(self.y_at(now.y()) / step) * step)
        elif self.held is not None:
            if self.went:
                a, u = self.scale()
                self.x -= (now.x() - self.held.x()) * a
                self.y += (now.y() - self.held.y()) * u
                self.held = now
                self.keep_near(True)
        else:
            self.setCursor(Qt.CursorShape.CrossCursor if self.boxing else Qt.CursorShape.PointingHandCursor if self.grip_at(now) else Qt.CursorShape.ArrowCursor)
        self.at, self.spot = now.x(), now
        self.update()

    def mouseReleaseEvent(self, event):
        if self.band:
            box = self.band.geometry()
            self.band.hide()
            self.band.deleteLater()
            self.band = None
            if box.width() > 5 and box.height() > 5:
                left, right, low, high = self.x_at(box.left()), self.x_at(box.right()), self.y_at(box.bottom()), self.y_at(box.top())
                self.show_bounds(left, right, low, high)
            self.set_boxing(False)
        elif self.grip:
            self.grip = None
            self.dropped.emit()
        elif self.held is not None and not self.went:
            self.clicked(event.position())
        self.held = None
        self.unsetCursor()
        self.update()

    def set_boxing(self, on):
        self.boxing = on
        self.setCursor(Qt.CursorShape.CrossCursor if on else Qt.CursorShape.ArrowCursor)
        if hasattr(self.page, "boxing_changed"):
            self.page.boxing_changed(on)

    def clicked(self, spot):
        """A special point keeps its label, and a curve is chosen."""
        self.spot = spot
        near = self.nearest(spot)
        chosen = next((item for item in self.page.items() if item.chosen), None)
        for item in filter(None, (near and near[0], chosen)):
            if close := self.close_one(self.special(item)):
                same = next((mark for mark in item.marks if math.dist(mark[:2], close[:2]) < self.across * 4), None)
                item.marks.remove(same) if same else item.marks.append(list(close))
                self.layer = None
                break
        self.chose.emit(near[0].row if near else None)

    def mouseDoubleClickEvent(self, event):
        if not self.nearest(event.position()):
            self.zoom(.5, event.position())

    def leaveEvent(self, _event):
        self.at = self.spot = None
        self.update()

    def wheelEvent(self, event):
        if getattr(self.page, "among_answers", False) and not self.hasFocus() and not event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            event.ignore()                      # among answers, the wheel moves the page until the graph was clicked
            return
        turn = event.angleDelta().y() or event.angleDelta().x() or event.pixelDelta().y()          # with Alt, it turns the other way
        shift, alt = event.modifiers() & Qt.KeyboardModifier.ShiftModifier, event.modifiers() & Qt.KeyboardModifier.AltModifier
        self.zoom(.999 ** max(-600, min(600, turn)), event.position(), not alt, not shift, True)
        event.accept()

    def event(self, event):
        if event.type() == QEvent.Type.NativeGesture and event.gestureType() == Qt.NativeGestureType.ZoomNativeGesture:
            self.zoom(1 / max(.2, 1 + event.value()), event.position(), rough=True)
            return True
        if event.type() == QEvent.Type.Gesture and (pinch := event.gesture(Qt.GestureType.PinchGesture)):
            self.zoom(1 / max(.2, min(5, pinch.scaleFactor())), QPointF(self.mapFromGlobal(pinch.centerPoint().toPoint())), rough=True)
            return True
        return super().event(event)

    def resizeEvent(self, event):
        if event.oldSize().width() > 0 and not (self.x or self.y) and self.across == self.up and not self.went:
            self.across = 0.0
        self.changed()

    def changeEvent(self, event):
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.FontChange):
            self.changed()
        super().changeEvent(event)

    def keyPressEvent(self, event):
        a, u = self.scale()
        key, shift = event.key(), event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        way = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, 1), Qt.Key.Key_Down: (0, -1)}.get(key)
        if way and shift and way[0]:            # read the curve without a mouse
            self.at, self.spot = min(self.width(), max(0, (self.width() / 2 if self.at is None else self.at) + way[0] * 5)), None
            self.update()
        elif way:
            self.x += way[0] * a * 40
            self.y += way[1] * u * 40
            self.keep_near(True)
        elif event.text() in ("+", "="):
            self.zoom(.8)
        elif event.text() in ("-", "−"):
            self.zoom(1.25)
        elif key == Qt.Key.Key_Home:
            self.home()
        elif key == Qt.Key.Key_Escape and self.boxing:
            self.set_boxing(False)
        else:
            super().keyPressEvent(event)


def arrow(p, a, b, colour, size):
    """The point of an arrow from a to b."""
    far = math.hypot(b.x() - a.x(), b.y() - a.y())
    if far:
        dx, dy = (b.x() - a.x()) / far * size, (b.y() - a.y()) / far * size
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(colour)
        p.drawPolygon(QPolygonF([b, QPointF(b.x() - dx - dy * .42, b.y() - dy + dx * .42), QPointF(b.x() - dx + dy * .42, b.y() - dy - dx * .42)]))


def quantile(values, share):
    """Below which so much of a sorted list lies."""
    at = (len(values) - 1) * share
    low = int(at)
    return values[low] + (values[min(low + 1, len(values) - 1)] - values[low]) * (at - low)


def bars(part):
    """How often something lies between here and there: (from, how often, to)."""
    values, wide = part.work, part.facts.get("wide")
    if not wide or wide <= 0 or wide != wide or (values[-1] - values[0]) / wide > 1000:
        wide = graph.ticks(values[0], values[-1], max(3, math.ceil(math.log2(len(values)) + 1)))[0] if values[-1] > values[0] else 1.0
    first = math.floor(values[0] / wide + 1e-9)
    counts = {}
    for v in values:
        at = math.floor(v / wide + 1e-9) - first
        counts[at] = counts.get(at, 0) + 1
    return [((first + i) * wide, float(counts.get(i, 0)), (first + i + 1) * wide) for i in range(max(counts) + 1)]


class Drawn:
    """What a graph needs from its page, for curves among the answers."""
    among_answers = True

    def __init__(self, style, texts, joined=False):
        self.style = style
        self.own = [Item(entry.parts, at, entry.name, joined=joined) for at, entry in enumerate(graph.Sheet(texts, style).entries) if not entry.problem]
        self.plot = None

    def items(self):
        return self.own

    def fit(self, view):
        """Between two places, or somewhere else if hardly anything can be seen of it at first."""
        try:
            plot = self.plot
            plot.scale()
            if view and view[1] > view[0]:
                plot.x, plot.across = sum(view[:2]) / 2, (view[1] - view[0]) * 1.1 / max(1, plot.width())
                if len(view) == 4 and view[3] > view[2]:
                    plot.y, plot.up = sum(view[2:]) / 2, (view[3] - view[2]) * 1.1 / max(1, plot.height())
                    plot.keep_near()
                else:
                    plot.fit()
                return
            curve = next((part.work[0] for item in self.own for part in item.parts if part.kind == "curve"), None)
            if not curve:
                return
            seen = [curve(plot.x_at(i)) for i in range(0, plot.width(), 4)]
            high = plot.scale()[1] * plot.height() / 2
            if sum(1 for v in seen if abs(v) < high) < len(seen) / 6:
                plot.fit()
        except RuntimeError:
            pass                        # the next question came first
