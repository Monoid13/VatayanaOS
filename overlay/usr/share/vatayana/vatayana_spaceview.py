"""The calculator's 3D graphing page: a cube to turn, with surfaces and curves in it. vatayana_space.py works out what's in it, beside the window."""
import math
import threading
import time

from PyQt6.QtCore import QEvent, QObject, QPoint, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPalette, QPen, QPolygonF
from PyQt6.QtWidgets import QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QPushButton, QSizePolicy, QSlider, QVBoxLayout, QWidget

import vatayana_graph as graph
import vatayana_space as space
from vatayana_graphing import Graphs, LineRow, Small, number_text
from vatayana_keys import blend, quiet
from vatayana_plot import Plot, arrow, night, tint
from vatayana_ui import _, setting

SHARE = .2                      # of one processor core, at most, for turning by itself
QUICK = .035                    # seconds: a finer picture that takes longer isn't used while it's being turned
HEIGHTS = {False: ("#23408f", "#1f7fb0", "#27a58c", "#8fbf4d", "#f0c23c"), True: ("#3b5fc4", "#2b93c4", "#2fb89c", "#9fcf5b", "#ffd45a")}          # from low to high
VIEWS = {"above": (-90.0, 90.0), "front": (-90.0, 0.0), "side": (0.0, 0.0), "corner": (-60.0, 24.0)}
WHOLE = {"↗": "vector((0, 0, 0), (1, 2, 3))", "╱": "segment((0, 0, 0), (1, 2, 3))", "▱": "plane((0, 0, 0), (1, 0, 0), (0, 1, 1))", "◯": "sphere((0, 0, 0), 2)", "t": "(cos(t), sin(t), t÷5)"}            # what these keys type
KEYS_SPACE = [("x²", "²", 0, "Square"), ("xⁿ", "^", 0, "To the power of"), ("√", "√()", 1, "Square root"), ("π", "π", 0, "Pi"), ("θ", "θ", 0, "theta"), ("|x|", "||", 1, "Absolute value"), ("≤", " ≤ ", 0, "At most"), ("≥", " ≥ ", 0, "At least"),
              ("{ }", " {}", 1, "Only where this is true"), ("( , , )", "(, , )", 5, "Point"), ("↗", "", 0, "Arrow between two points"), ("╱", "", 0, "Line between two points"),
              ("▱", "", 0, "Plane through three points"), ("◯", "", 0, "Ball: its middle and its radius"), ("z =", "z = ", 0, "Height above each place"), ("t", "", 0, "Curve in space")]


class Maker(QObject):
    """Works out what's in the cube, beside the window. Only the newest wish counts."""
    done, knew = pyqtSignal(object, bool, int), pyqtSignal(object, int)

    def __init__(self):
        super().__init__()
        self.wish, self.count, self.few, self.bell, self.ended = None, 0, 1.0, threading.Event(), False
        self.only_rough, self.lighter = False, 1.0          # while it turns by itself
        self.thread = threading.Thread(target=self.work, daemon=True)
        self.thread.start()

    def ask(self, *wish):
        self.count += 1
        self.wish = (self.count, *wish)
        self.bell.set()

    def end(self):
        self.ended = True
        self.ask()

    def work(self):
        while True:
            self.bell.wait()
            self.bell.clear()
            if self.ended:
                return
            number, items, box, options, moving, more = self.wish
            graph.clock.asked = lambda number=number: self.count != number
            only_rough = self.only_rough
            for fine in (False,) if only_rough else (False, True):
                if fine and moving:                         # wait a bit: most likely there's more to come
                    if self.bell.wait(.12):
                        break
                graph.clock.give(20 if fine else 6)
                try:
                    made = space.scene(items, box, fine, self.few * (self.lighter if only_rough else 1))
                    levels = [z for z in options["levels"] if abs(z) < 1]
                    made.cuts = space.heights_of(made, levels) if levels else {}
                    made.cut = space.heights_of(made, [options["cut"]]) if options["cut"] is not None and abs(options["cut"]) < 1 else {}
                    made.items = items
                except graph.Slow:
                    if self.count != number:
                        break
                    self.say(None, fine, number)
                    continue
                except (ArithmeticError, ValueError, MemoryError, RecursionError):
                    self.say(None, fine, number)
                    continue
                self.say(made, fine, number)
            else:
                if more:                                    # what's worth knowing comes last
                    graph.clock.give(8)
                    try:
                        self.knew.emit(more(), number)
                    except (graph.Slow, ArithmeticError, ValueError, RuntimeError, RecursionError):
                        pass

    def say(self, *what):
        try:
            self.done.emit(*what)
        except RuntimeError:
            self.ended = True                               # the window is gone


class View(QWidget):
    """The cube. Drag to turn it, turn the wheel to zoom, and point at something to read it."""
    chose, changed_view, picked = pyqtSignal(object), pyqtSignal(), pyqtSignal(object)
    number, exact = Plot.number, Plot.exact

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(_("Graph"))
        self.setMinimumSize(240, 220)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents)
        self.grabGesture(Qt.GestureType.PinchGesture)
        self.maker = Maker()
        self.maker.done.connect(self.made)
        self.options, self.camera, self.box, self.own_box = self.usual(), space.Camera(), space.Box(), False
        self.rough_scene = self.fine_scene = self.layer = self.held = self.spot = self.read = self.last = None
        self.went, self.quick, self.cost, self.fine_cost, self.extra, self.brushes = False, False, 0.0, 0.0, None, {}
        self.rest = QTimer(self, singleShot=True, interval=140)
        self.rest.timeout.connect(self.finer)
        self.turning = QTimer(self)
        self.turning.timeout.connect(self.turn_on)
        self.spins, self.unseen, self.costs = False, 0, []
        self.look = QTimer(self, singleShot=True, interval=25)
        self.look.timeout.connect(self.point_at)

    @staticmethod
    def usual():
        return {"mesh": True, "through": False, "heights": False, "contours": False, "numbers": True, "names": ["x", "y", "z"], "cut": None}

    # What's seen

    def home(self):
        self.camera, self.box, self.own_box = space.Camera(deep=self.camera.deep), space.Box(), False
        self.changed()

    def changed(self, moving=False):
        """What's in the cube is worked out again."""
        items = self.page.items()
        if not self.own_box:
            self.box = self.good_box(items)
        low, high = self.box.ends[2]
        levels = graph.ticks(low, high, 9)[1] if self.options["contours"] else []
        cut = self.options["cut"]
        self.maker.ask(items, self.box, {"levels": [self.box.inside((0, 0, z))[2] for z in levels], "cut": None if cut is None else self.box.inside((0, 0, cut))[2]}, moving, self.page.to_learn(self.box))
        self.changed_view.emit()

    @staticmethod
    def reach(items, all_paths=False):
        """The points that bounded things reach, or None if something goes on for ever."""
        spots = []
        for item in items:
            for part in item.parts:
                if part.kind == "points" or part.kind in ("segment", "vector", "polygon"):
                    spots += part.work
                elif part.kind in ("path", "surface") and not part.facts.get("tall"):
                    pairs = part.ends if part.kind == "surface" else (part.ends, (0.0, 0.0))
                    us, v = [pairs[0][0] + (pairs[0][1] - pairs[0][0]) * i / 60 for i in range(61)], pairs[1]
                    for k in range(17 if part.kind == "surface" else 1):
                        more = () if part.kind == "path" else (v[0] + (v[1] - v[0]) * k / 16,)
                        spots += zip(*(work.row(us, *more) for work in part.work))
                elif not all_paths:
                    return None
        return [spot for spot in spots if all(v - v == 0 for v in spot)]

    def good_box(self, items):
        """At first: a small curve is shown large, and a point far away is in it too."""
        spots = self.reach(items)
        if not spots:
            return space.Box()
        most = max(abs(v) for spot in spots for v in spot)
        far = max((abs(v) for item in items for part in item.parts if part.kind != "path" and part.kind != "surface" for spot in part.work for v in spot), default=0)
        size = next((k for k in (1, 1.5, 2, 3, 4, 5, 6) if k >= most * 1.02), 5)
        if far > 5:
            size = graph.ticks(0, far * 1.05, 1)[0]
            size = size if size >= far * 1.05 else size * 2
        return space.Box(((-size, size),) * 3)

    def fit(self):
        """All of it, or for surfaces that go on for ever: the height in which most of it lies."""
        items = self.page.items()
        spots = self.reach(items, True) or []
        ends = [list(pair) for pair in self.box.ends]
        for axis in range(3):
            values = [spot[axis] for spot in spots]
            for item in items:
                for part in item.parts:
                    if part.kind == "sheet" and part.facts["axis"] == axis:
                        (a, b), (c, d) = [self.box.ends[k] for k in range(3) if k != axis]
                        found = sorted(v for i in range(41) for v in part.work[0].row([a + (b - a) * k / 40 for k in range(41)], c + (d - c) * i / 40) if v - v == 0)
                        values += found[len(found) // 50:len(found) - len(found) // 50]
            if values and max(values) - min(values) < 1e8:
                low, high = min(values), max(values)
                room = (high - low) * .06 or max(1.0, abs(high) * .1)
                ends[axis] = [low - room, high + room]
        self.show_box(ends)

    def show_box(self, ends):
        if all(abs(a) < 1e9 and abs(b) < 1e9 and b - a > max(1e-9, 1e-9 * max(abs(a), abs(b))) for a, b in ends):
            self.box, self.own_box = space.Box(ends), True
            self.changed()
            return True
        return False

    def equal(self):
        """The same scale in all three directions."""
        size = math.prod(self.box.half) ** (1 / 3)
        self.show_box([(m - size, m + size) for m in self.box.middle])

    def zoom(self, times, moving=False):
        size = [h * times for h in self.box.half]
        if min(size) > 1e-6 and max(size) < 1e7:
            self.box, self.own_box = space.Box([(m - h, m + h) for m, h in zip(self.box.middle, size)]), True
            self.changed(moving)

    def shift(self, right, up, moving=True):
        """Moves the box: right and up as one looks at it, in shares of the cube."""
        (a, b, _zero), (c, d, e), _near = self.camera.rows()
        way = a * right + c * up, b * right + d * up, e * up
        self.box, self.own_box = space.Box([(p + w * h, q + w * h) for (p, q), w, h in zip(self.box.ends, way, self.box.half)]), True
        self.changed(moving)

    def turn(self, right, up):
        self.camera.turn = (self.camera.turn - right + 180) % 360 - 180
        self.camera.tilt = max(-90.0, min(90.0, self.camera.tilt + up))
        self.turned()

    def turned(self):
        self.quick, self.layer = True, None
        if not self.turning.isActive() or self.turning.interval() > 600:
            self.rest.start()
        self.changed_view.emit()
        self.update()

    def from_there(self, name):
        self.camera.turn, self.camera.tilt = VIEWS[name]
        self.turned()

    def finer(self):
        self.quick, self.layer = False, None
        self.update()

    def turn_slowly(self, on):
        """Turns by itself, with a net of few pieces and never more pictures than the processor makes easily."""
        self.spins, self.costs = on, []
        self.steps = on and setting("kdeglobals", "KDE", "AnimationDurationFactor", "1") in ("0", "0.0")           # then one step after the other
        self.maker.only_rough = on and not self.steps
        if on:
            self.rest.stop()
            self.go_on()
        else:
            self.turning.stop()
            self.rest.start()
        if self.maker.lighter < 1:
            self.changed()

    def go_on(self):
        """Starts turning, or goes on when the window can be seen again."""
        if self.spins and not self.turning.isActive() and self.isVisible() and not self.window().isMinimized():
            self.turned_at, self.unseen = time.monotonic(), 0
            self.turning.start(700 if self.steps else 66)
            self.update()

    def turn_on(self):
        self.unseen += 1
        if self.unseen > 3 or self.window().isMinimized():          # nobody has seen the last pictures. The next one that's asked for goes on
            self.turning.stop()
            return
        now = time.monotonic()
        self.turn((-18 if self.steps else -12) * min(1.0, now - self.turned_at), 0)
        self.turned_at = now

    def took(self, seconds):
        """How long a picture of the turning took. The next one comes so much later that most of the time is free."""
        self.unseen = 0
        if not self.spins or self.steps:
            return
        if not self.turning.isActive():
            self.go_on()
        self.costs = [*self.costs[-6:], seconds]
        usual = sorted(self.costs)[len(self.costs) // 2]
        self.turning.setInterval(round(1000 * min(.25, max(.06, usual * (1 / SHARE - 1)))))
        if len(self.costs) == 7 and usual > .066 * SHARE * 1.2 and self.maker.lighter > .5:
            self.maker.lighter, self.costs = self.maker.lighter * .8, []
            self.changed()

    def hideEvent(self, event):
        self.turning.stop()
        self.rest.stop()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if self.spins:
            self.go_on()
        elif self.quick:
            self.rest.start()

    def made(self, scene, fine, number):
        """Something is ready."""
        if hasattr(self.page, "too_slow"):
            self.page.too_slow([] if scene else self.page.items() if number == self.maker.count else [])
        if number != self.maker.count and fine:
            return
        if fine:
            self.fine_scene = scene
        else:
            self.rough_scene = scene
            if number == self.maker.count or self.fine_scene is None or self.rest.isActive():
                self.fine_scene = None
        self.scene_box = scene.box if scene else self.box
        self.layer = None
        self.update()

    # The picture

    colours = Plot.colours
    small = Plot.small

    def now(self):
        """The scene to draw at this moment."""
        if self.maker.only_rough and self.rough_scene:
            return self.rough_scene
        if self.quick and self.fine_scene and self.fine_cost > QUICK and self.rough_scene:
            return self.rough_scene
        return self.fine_scene or self.rough_scene

    def brush(self, colour, light, dark, through, heights=None):
        """How a face looks in this light. The same few are used again and again."""
        key = colour if heights is None else heights, light, dark, through
        if key not in self.brushes:
            if len(self.brushes) > 5000:
                self.brushes.clear()
            if heights is not None:
                stops = HEIGHTS[dark]
                at = heights / 60 * (len(stops) - 1)
                first = min(int(at), len(stops) - 2)
                base = blend(QColor(stops[first]), QColor(stops[first + 1]), at - first)
            else:
                base = tint(colour, dark)
            share = light / 48                              # 0 is dark, 1 is bright
            shown = blend(blend(base, QColor("black"), .46), base, share / .75) if share < .75 else blend(base, QColor("white"), (share - .75) * 1.1)
            if through:
                shown.setAlpha(105)
            self.brushes[key] = QBrush(shown)
        return self.brushes[key]

    def render(self, p, scene, times=1.0):
        """Everything in the cube. times: how many dots of the picture there are for one on the screen."""
        ink, ground, soft = self.colours()
        dark, wide, high, options = night(self), self.width(), self.height(), self.options
        xs, ys, near = self.camera.seen(scene.corners, wide, high)
        spots = [QPointF(x, y) for x, y in zip(xs, ys)]
        order = []
        outward = scene.outward if not options["through"] else {}
        for at, (places, item, light, tall) in enumerate(scene.faces):
            if at in outward:
                a, b, c, d = places if len(places) == 4 else (*places, places[0])
                if ((xs[c] - xs[a]) * (ys[d] - ys[b]) - (ys[c] - ys[a]) * (xs[d] - xs[b])) * outward[at] > 0:
                    continue                                # the far side of a ball
            if len(places) == 4:
                a, b, c, d = places
                order.append(((near[a] + near[b] + near[c] + near[d]) / 4, 0, at))
            else:
                order.append((sum([near[i] for i in places]) / len(places), 0, at))
        for at, (a, b, *_rest) in enumerate(scene.lines):
            order.append(((near[a] + near[b]) / 2 + .02, 1, at))
        for at, (a, *_rest) in enumerate(scene.dots):
            order.append((near[a] + .03, 2, at))
        # The axes through nothing, in small pieces, so that they're hidden like everything else
        zero = [min(1.0, max(-1.0, v)) for v in scene.box.inside((0, 0, 0))]
        real = [abs(v) < 1 for v in scene.box.inside((0, 0, 0))]
        axes, count = [], 30
        for axis in range(3):
            if all(real[k] for k in range(3) if k != axis):
                axes += [tuple(-1 + 2 * n / count if k == axis else zero[k] for k in range(3)) for n in range(count + 1)]
        ax, ay, near_ = self.camera.seen(axes, wide, high)
        for at in range(len(axes)):
            if (at + 1) % (count + 1):
                order.append(((near_[at] + near_[at + 1]) / 2 + .008, 3, at))
        order.sort()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.draw_frame(p, scene.box, ink, ground, self.camera.tilt < -.01)
        through, by_height, items, edges, faces, brush = options["through"], options["heights"], scene.items, scene.edges if options["mesh"] else {}, scene.faces, self.brush
        cuts, cut = scene.cuts, scene.cut
        mesh_pens = [QPen(QColor(0, 0, 0, 80) if not dark else QColor(0, 0, 0, 105), .8) for _item in items]
        contour, cut_pen = QPen(QColor(0, 0, 0, 170) if not dark or not through else QColor(255, 255, 255, 170), 1.1), QPen(QColor("#d9a441") if dark else QColor("#a66a00"), 3, cap=Qt.PenCapStyle.RoundCap)
        axis_pen = QPen(blend(ground, ink, .75), 1.4)
        smooth = times <= 1 and not self.quick
        no_pen, polygon, line = Qt.PenStyle.NoPen, p.drawConvexPolygon, p.drawLine
        flat = None
        for _near, kind, at in order:
            if kind == 0:
                if flat is not True:
                    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
                    p.setPen(no_pen)
                    flat = True
                places, item, light, tall = faces[at]
                p.setBrush(brush(items[item].colour, int(light * 48 + .5), dark, through, int(tall * 60) if by_height else None))
                polygon(QPolygonF([spots[i] for i in places]))
                more = at in edges, at in cuts, at in cut
                if any(more):
                    if smooth or times > 1:
                        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                    if more[0]:
                        p.setPen(mesh_pens[item])
                        for a, b in edges[at]:
                            line(spots[a], spots[b])
                    if more[1]:
                        p.setPen(contour)
                        for a, b in cuts[at]:
                            line(spots[a], spots[b])
                    if more[2]:
                        p.setPen(cut_pen)
                        for a, b in cut[at]:
                            line(spots[a], spots[b])
                    flat = None
                continue
            if flat is not False:
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                flat = False
            if kind == 1:
                a, b, item, _wide, _shadow = scene.lines[at][:5]
                item = items[item]
                near_by = .82 + .18 * (near[a] + 1)
                pen = QPen(blend(ground, tint(item.colour, dark), min(1, max(.55, near_by))), item.wide * (1.5 if item.chosen else 1.15), {"dashes": Qt.PenStyle.DashLine, "dots": Qt.PenStyle.DotLine}.get(item.style, Qt.PenStyle.SolidLine), Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                line(spots[a], spots[b])
            elif kind == 2:
                a, item, text, _big = scene.dots[at]
                colour = tint(items[item].colour, dark)
                if isinstance(text, tuple):
                    from_ = spots[text[1]]
                    far = math.dist((from_.x(), from_.y()), (xs[a], ys[a])) or 1
                    if far > .3:
                        arrow(p, from_, spots[a], colour, 7 + 2 * items[item].wide)
                else:
                    p.setPen(QPen(ground, 1.5))
                    p.setBrush(colour)
                    p.drawEllipse(spots[a], 4.5 + items[item].wide / 2, 4.5 + items[item].wide / 2)
            else:
                p.setPen(axis_pen)
                line(QPointF(ax[at], ay[at]), QPointF(ax[at + 1], ay[at + 1]))
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self.camera.tilt < -.01:
            self.draw_frame(p, scene.box, ink, ground, False, True)
        self.draw_words(p, scene, spots, ink, ground, soft)
        if not p.device() is self:
            self.last = scene, xs, ys, near, order

    def marks(self, box, axis):
        low, high = box.ends[axis]
        step, marks = graph.ticks(low, high, 5)
        return [(box.inside([v] * 3)[axis], self.number(v, step) if abs(v) > step / 2 else "0") for v in marks]

    def draw_frame(self, p, box, ink, ground, below, front=False):
        """The floor with its grid, and the edges of the cube that are behind everything. From below, the floor comes last."""
        wide, high = self.width(), self.height()
        _right, _up, eye = self.camera.rows()
        lines, edges = [], []
        if not below:
            for axis in (0, 1):
                for v, _text in self.marks(box, axis):
                    a, b = [0.0, 0.0, -1.0], [0.0, 0.0, -1.0]
                    a[axis] = b[axis] = v
                    a[1 - axis], b[1 - axis] = -1.0, 1.0
                    lines += [a, b]
        if not front:
            for axis in range(3):
                one, two = [k for k in range(3) if k != axis]
                for s in (-1, 1):
                    for t in (-1, 1):
                        behind = s * eye[one] <= 1e-9 or t * eye[two] <= 1e-9
                        if behind:
                            a, b = [0.0] * 3, [0.0] * 3
                            a[axis], b[axis] = -1.0, 1.0
                            a[one] = b[one] = float(s)
                            a[two] = b[two] = float(t)
                            edges += [a, b]
        if not below:
            xs, ys, _near = self.camera.seen([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)], wide, high)
            veil = QColor(ink)
            veil.setAlpha(9 if not front else 5)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(veil)
            p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in zip(xs, ys)]))
        for points, share, thick in ((lines, .16, 1.0), (edges, .3, 1.0)):
            if points:
                colour = QColor(ink)
                colour.setAlphaF(share * (.8 if front else 1))
                p.setPen(QPen(colour, thick))
                xs, ys, _near = self.camera.seen(points, wide, high)
                for i in range(0, len(points), 2):
                    p.drawLine(QPointF(xs[i], ys[i]), QPointF(xs[i + 1], ys[i + 1]))

    def draw_words(self, p, scene, spots, ink, ground, soft):
        """Numbers and names along the edges in front, and the names of points."""
        box, wide, high = scene.box, self.width(), self.height()
        _right, _up, eye = self.camera.rows()
        p.setFont(self.small())
        measure = QFontMetricsF(p.font())
        big = QFont(p.font())
        big.setPointSizeF(big.pointSizeF() + 2)
        big.setBold(True)
        (cx,), (cy,), _near = self.camera.seen([(0, 0, 0)], wide, high)
        near_x, near_y = 1.0 if eye[0] > 0 else -1.0, 1.0 if eye[1] >= 0 else -1.0
        uprights = [(s, t) for s in (-1.0, 1.0) for t in (-1.0, 1.0)]
        xs, _ys, _near = self.camera.seen([(s, t, 0) for s, t in uprights], wide, high)
        left = uprights[min(range(4), key=lambda i: (round(xs[i], 3), -uprights[i][1] * eye[1]))]
        for axis in range(3):
            def at(v):
                return (v, near_y, -1.0) if axis == 0 else (near_x, v, -1.0) if axis == 1 else (*left, v)
            exes, whys, _near = self.camera.seen([at(-1), at(1), at(0), at(1.17 if axis < 2 else 1.12)], wide, high)
            long = math.hypot(exes[1] - exes[0], whys[1] - whys[0])
            if long < 40:
                continue
            # Numbers stand beside the edge, away from the middle
            dx, dy = -(whys[1] - whys[0]) / long, (exes[1] - exes[0]) / long
            if dx * (exes[2] - cx) + dy * (whys[2] - cy) < 0:
                dx, dy = -dx, -dy
            p.setPen(soft)
            marks = self.marks(box, axis)
            if self.options["numbers"]:
                xs, ys, _near = self.camera.seen([at(v) for v, _text in marks], wide, high)
                room, before = measure.height() * .9, None
                for x, y, (v, text) in zip(xs, ys, marks):
                    size = measure.horizontalAdvance(text)
                    x, y = x + dx * (8 + size / 2 * abs(dx)) + (0 if abs(dx) > .3 else 0), y + dy * (6 + measure.height() / 2)
                    spot = QRectF(x - size / 2, y - measure.height() / 2, size, measure.height())
                    if before is None or not before.adjusted(-3, -(room - measure.height()), 3, 0).intersects(spot):
                        p.drawText(spot, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextDontClip, text)
                        before = spot
            name = self.options["names"][axis]
            if name:
                p.setFont(big)
                p.setPen(blend(ground, ink, .85))
                size = QFontMetricsF(big).horizontalAdvance(name)
                x, y = exes[3], whys[3]
                if len(name) > 2:                           # long names stand in the middle of the edge
                    x, y = exes[2] + dx * (34 + size / 2 * abs(dx)), whys[2] + dy * 34
                x = min(max(x, size / 2 + 4), wide - size / 2 - 4)
                p.drawText(QRectF(x - size / 2, y - 11, size, 22), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextDontClip, name)
                p.setFont(self.small())
        for a, item, text, _big in scene.dots:
            if text and isinstance(text, str):
                self.word(p, spots[a] + QPointF(9, -9), text, tint(scene.items[item].colour, night(self)), ground)

    def word(self, p, at, text, colour, ground):
        measure = QFontMetricsF(p.font())
        box = QRectF(at.x(), at.y() - measure.height(), measure.horizontalAdvance(text) + 8, measure.height() + 2)
        box.moveLeft(max(3.0, min(self.width() - box.width() - 3, box.left())))
        box.moveTop(max(3.0, box.top()))
        veil = QColor(ground)
        veil.setAlpha(215)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(veil)
        p.drawRoundedRect(box, 4, 4)
        p.setPen(blend(colour, self.colours()[0], .25))
        p.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

    def paintEvent(self, _event):
        begun = time.perf_counter()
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
        scene = self.now()
        if scene and self.layer is None:
            times = ratio if self.quick else ratio * 2          # twice as many dots make the edges smooth
            start = time.perf_counter()
            self.layer = self.image(scene, times, ground, times / ratio)
            self.cost = time.perf_counter() - start
            if self.quick:
                if scene is self.fine_scene:
                    self.fine_cost = self.cost
                elif self.cost > .06 and self.maker.few > .4 and not self.spins:       # a slow computer: fewer pieces next time
                    self.maker.few *= .8
                    self.changed()
            elif scene is self.fine_scene:
                self.fine_cost = self.cost * .7
        if self.layer is not None:
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.drawImage(QRectF(self.rect()), self.layer)
        p.setFont(self.small())
        if scene:
            self.overlay(p, scene, colours)
        p.setClipping(False)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(colour(QPalette.ColorRole.Highlight), 2) if self.hasFocus() else QPen(blend(ground, ink, .2), 1))
        p.drawRoundedRect(whole, 8, 8)
        p.end()
        self.took(time.perf_counter() - begun)

    def image(self, scene, times, ground, more=1.0):
        image = QImage(max(1, round(self.width() * times)), max(1, round(self.height() * times)), QImage.Format.Format_RGB32)
        image.fill(ground)
        p = QPainter(image)
        p.scale(times, times)
        self.render(p, scene, more)
        p.end()
        return image

    def picture(self, times=2):
        """The graph as a picture, to save or to copy."""
        big = self.image(self.now() or self.nothing(), times * 2, self.colours()[1], 2)
        p = QPainter(big)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(times * 2, times * 2)
        p.setFont(self.small())
        spot, self.spot, self.read = self.spot, None, None
        self.overlay(p, self.now() or self.nothing(), self.colours())
        self.spot = spot
        p.end()
        return big.scaled(self.width() * times, self.height() * times, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)

    def nothing(self):
        made = space.Scene(self.box)
        made.items, made.cuts, made.cut = [], {}, {}
        return made

    # Over the picture: what the mouse points at, and what one wants to know more about

    def overlay(self, p, scene, colours):
        ink, ground, soft = colours
        dark = night(self)
        if self.extra:
            for what, *more in self.extra:
                if what == "plane":
                    points, colour = more
                    corners = space.clipped([scene.box.inside(point) for point in points])
                    if len(corners) > 2:
                        xs, ys, _near = self.camera.seen(corners, self.width(), self.height())
                        shown = QColor(tint(colour, dark))
                        p.setPen(QPen(shown, 1.2))
                        shown.setAlpha(70)
                        p.setBrush(shown)
                        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in zip(xs, ys)]))
                elif what == "arrow":
                    a, b, colour, text = more
                    xs, ys, _near = self.camera.seen([scene.box.inside(a), scene.box.inside(b)], self.width(), self.height())
                    one, two = QPointF(xs[0], ys[0]), QPointF(xs[1], ys[1])
                    shown = tint(colour, dark)
                    p.setPen(QPen(shown, 2.6))
                    p.drawLine(one, one + (two - one) * .93)
                    if math.dist((xs[0], ys[0]), (xs[1], ys[1])) > 6:
                        arrow(p, one, two, shown, 11)
                    self.word(p, two + QPointF(5, -3), text, shown, ground)
                else:
                    point, colour, text = more
                    inside = scene.box.inside(point)
                    if all(abs(v) <= 1.0001 for v in inside):
                        (x,), (y,), _near = self.camera.seen([inside], self.width(), self.height())
                        p.setPen(QPen(ground, 1.5))
                        p.setBrush(blend(tint(colour, dark), ink, .35))
                        p.drawEllipse(QPointF(x, y), 5, 5)
                        if text:
                            self.word(p, QPointF(x + 8, y - 6), text, tint(colour, dark), ground)
        if self.read:
            item, point, (x, y) = self.read
            p.setPen(QPen(ground, 1.5))
            p.setBrush(tint(item.colour, dark))
            p.drawEllipse(QPointF(x, y), 5, 5)
            self.word(p, QPointF(x + 10, y - 8), self.triple(point), tint(item.colour, dark), ground)

    def triple(self, point):
        between = "; " if self.page.style.point == "," else ", "
        return "(" + between.join(self.short(v, h) for v, h in zip(point, self.box.half)) + ")"

    def short(self, value, half):
        """As exact as one can see it."""
        step = 10 ** math.floor(math.log10(half) - 2)
        value = round(value / step) * step
        return number_text(value, self.page.style, 6)

    def find(self, spot):
        """What's under the mouse, nearest to the eye: (its item, the point, where it is on the screen, what else is known)."""
        if not self.last or self.last[0] is not self.now():
            return None
        scene, xs, ys, near, order = self.last
        x, y = spot.x(), spot.y()
        best = None
        for depth, kind, at in reversed(order):
            if kind == 3:
                continue
            if kind == 2:
                a = scene.dots[at][0]
                if abs(xs[a] - x) < 9 and abs(ys[a] - y) < 9 and not isinstance(scene.dots[at][2], tuple):
                    return scene.items[scene.dots[at][1]], scene.box.outside(scene.corners[a]), (xs[a], ys[a]), None
            elif kind == 1:
                a, b, item, *_rest = scene.lines[at]
                if min(xs[a], xs[b]) - 7 < x < max(xs[a], xs[b]) + 7 and min(ys[a], ys[b]) - 7 < y < max(ys[a], ys[b]) + 7:
                    dx, dy = xs[b] - xs[a], ys[b] - ys[a]
                    long = dx * dx + dy * dy
                    share = max(0, min(1, ((x - xs[a]) * dx + (y - ys[a]) * dy) / long)) if long else 0
                    px, py = xs[a] + share * dx, ys[a] + share * dy
                    off = math.dist((px, py), (x, y))
                    if off < 7 and (best is None or off < best[0]):
                        best = off, scene.items[item], scene.box.outside(tuple(v + share * (w - v) for v, w in zip(scene.corners[a], scene.corners[b]))), (px, py)
            else:
                if best:
                    break
                places, item, *_rest = scene.faces[at]
                ex, wy = [xs[i] for i in places], [ys[i] for i in places]
                if not (min(ex) <= x <= max(ex) and min(wy) <= y <= max(wy)):
                    continue
                for k in range(1, len(places) - 1):
                    det = (ex[k] - ex[0]) * (wy[k + 1] - wy[0]) - (ex[k + 1] - ex[0]) * (wy[k] - wy[0])
                    if not det:
                        continue
                    u = ((x - ex[0]) * (wy[k + 1] - wy[0]) - (ex[k + 1] - ex[0]) * (y - wy[0])) / det
                    v = ((ex[k] - ex[0]) * (y - wy[0]) - (x - ex[0]) * (wy[k] - wy[0])) / det
                    if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9:
                        weights = [1 - u - v, u, v]
                        three = [places[0], places[k], places[k + 1]]
                        if self.camera.deep:
                            weights = [w / (self.camera.FAR - near[i]) for w, i in zip(weights, three)]
                            weights = [w / sum(weights) for w in weights]
                        point = scene.box.outside(tuple(sum(w * scene.corners[i][n] for w, i in zip(weights, three)) for n in range(3)))
                        item = scene.items[item]
                        part = next((part for part in item.parts if part.kind == "sheet"), None)
                        if part and len(item.parts) == 1:           # exactly on the surface
                            axis = part.facts["axis"]
                            exact = part.work[0](*(v for n, v in enumerate(point) if n != axis))
                            if exact == exact and abs(exact - point[axis]) < scene.box.half[axis] * .1:
                                point = tuple(exact if n == axis else v for n, v in enumerate(point))
                        return item, point, (x, y), part
        return (*best[1:], None) if best else None

    # The mouse, the touchpad and the keys

    def point_at(self):
        found = self.find(self.spot) if self.spot is not None and self.held is None else None
        read = found and found[:3]
        if read != self.read:
            self.read = read
            self.setAccessibleDescription(self.triple(read[1]) if read else "")
            self.update()

    def mousePressEvent(self, event):
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton):
            self.held, self.went, self.first = event.position(), False, event.position()
            self.moving_box = event.button() != Qt.MouseButton.LeftButton or bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            self.read = None
            self.setCursor(Qt.CursorShape.SizeAllCursor if self.moving_box else Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        now = event.position()
        if self.held is not None:
            if (now - self.first).manhattanLength() > 3:
                self.went = True
            if self.went:
                step = now - self.held
                self.held = now
                if self.moving_box:
                    size = min(self.width(), self.height() * 1.1) / 4.15
                    self.shift(-step.x() / size, step.y() / size)
                else:
                    self.turn(step.x() * .45, step.y() * .45)
        else:
            self.spot = now
            self.look.start()

    def mouseReleaseEvent(self, event):
        if self.held is not None and not self.went:
            found = self.find(event.position())
            self.chose.emit(found[0].row if found else None)
            if found:
                self.picked.emit(found)
        self.held = None
        self.unsetCursor()

    def leaveEvent(self, _event):
        self.spot = self.read = None
        self.look.stop()
        self.update()

    def wheelEvent(self, event):
        turn = event.angleDelta().y() or event.pixelDelta().y()
        self.zoom(.999 ** max(-600, min(600, turn)), True)
        event.accept()

    def event(self, event):
        if event.type() == QEvent.Type.NativeGesture and event.gestureType() == Qt.NativeGestureType.ZoomNativeGesture:
            self.zoom(1 / max(.2, 1 + event.value()), True)
            return True
        if event.type() == QEvent.Type.Gesture and (pinch := event.gesture(Qt.GestureType.PinchGesture)):
            self.zoom(1 / max(.2, min(5, pinch.scaleFactor())), True)
            return True
        return super().event(event)

    def resizeEvent(self, _event):
        self.layer = None

    def changeEvent(self, event):
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.FontChange):
            self.layer = None
            self.update()
        super().changeEvent(event)

    def keyPressEvent(self, event):
        key, shift = event.key(), event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        way = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, 1), Qt.Key.Key_Down: (0, -1)}.get(key)
        if way and shift:
            self.shift(way[0] * .15, way[1] * .15)
        elif way:
            self.turn(way[0] * 6, -way[1] * 6)
        elif event.text() in ("+", "="):
            self.zoom(.8)
        elif event.text() in ("-", "−"):
            self.zoom(1.25)
        elif key == Qt.Key.Key_Home:
            self.home()
        else:
            super().keyPressEvent(event)


class ViewBox(QDialog):
    """From where to where the cube goes, and what its sides are called."""

    def __init__(self, page):
        super().__init__(page)
        self.page, self.plot, self.busy = page, page.plot, True
        self.setWindowTitle(_("View"))
        lines = QGridLayout(self)
        lines.setVerticalSpacing(8)
        for column, text in enumerate((_("From"), _("Up to"), _("Name")), 1):
            lines.addWidget(quiet(QLabel(text)), 0, column)
        self.fields, self.names = [], []
        for way, axis in enumerate("xyz"):
            lines.addWidget(QLabel(axis), way + 1, 0)
            for at, title in enumerate((_("From"), _("Up to"))):
                field = Small(f"{axis}: {title}", 90)
                field.editingFinished.connect(self.use)
                self.fields.append(field)
                lines.addWidget(field, way + 1, at + 1)
            name = Small(f"{axis}: {_('Name')}", 110)
            name.setText(self.plot.options["names"][way])
            name.textChanged.connect(self.use_names)
            self.names.append(name)
            lines.addWidget(name, way + 1, 3)
        lines.addWidget(QLabel(_("Cut at the height")), 4, 0, 1, 2)
        self.cut = Small(_("Cut at the height"), 90)
        self.cut.editingFinished.connect(self.use_cut)
        lines.addWidget(self.cut, 4, 2)
        equal = QPushButton(_("Same scale everywhere"))
        equal.setAutoDefault(False)
        equal.clicked.connect(self.plot.equal)
        lines.addWidget(equal, 5, 0, 1, 4)
        self.plot.changed_view.connect(self.show_now)
        self.busy = False
        self.show_now()

    def show_now(self):
        for field, value in zip(self.fields, (v for pair in self.plot.box.ends for v in pair)):
            if not field.hasFocus():
                field.setText(number_text(value, self.page.style, 6))
        if not self.cut.hasFocus():
            self.cut.setText("" if self.plot.options["cut"] is None else number_text(self.plot.options["cut"], self.page.style))

    def use(self):
        values = [self.page.read_number(field.text()) for field in self.fields]
        if None not in values:
            old = [float(f"{v:.6g}") for pair in self.plot.box.ends for v in pair]
            if any(abs(a - b) > 1e-9 * max(1, abs(b)) for a, b in zip(values, old)):
                self.plot.show_box(list(zip(values[::2], values[1::2])))

    def use_names(self):
        self.plot.options["names"] = [field.text() for field in self.names]
        self.plot.finer()
        self.page.changed_later()

    def use_cut(self):
        self.plot.options["cut"] = self.page.read_number(self.cut.text())
        self.plot.changed()


class Details(QFrame):
    """What's worth knowing about the chosen line: at one place of a curve, or where a surface was clicked."""

    def __init__(self, page):
        super().__init__()
        self.page, self.part, self.known, self.place, self.share, self.said = page, None, None, None, .5, ""
        column = QVBoxLayout(self)
        column.setContentsMargins(4, 0, 4, 0)
        line = QHBoxLayout()
        self.name = QLabel()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setValue(500)
        self.slider.setAccessibleName(_("Place on the curve"))
        self.slider.valueChanged.connect(self.show_all)
        line.addWidget(self.name)
        line.addWidget(self.slider, 1)
        column.addLayout(line)
        self.text = QLabel(wordWrap=True)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard)
        self.text.setAccessibleName(_("Details"))
        column.addWidget(self.text)

    def follow(self):
        """The chosen line, or the first that has something to say."""
        rows = [row for row in self.page.rows if isinstance(row, LineRow) and row.dot.isChecked() and any(part.kind in ("path", "sheet", "implicit") for part in row.entry.parts)]
        row = self.page.current if self.page.current in rows else rows[0] if rows else None
        part = next((part for part in row.entry.parts if part.kind in ("path", "sheet", "implicit")), None) if row else None
        key = part and (part.kind, tuple(work.source for work in part.work), part.ends)
        if key != (self.part and self.key) or part is not self.part and part:
            if key != getattr(self, "key", None):
                self.known, self.place = None, None
            self.part, self.key, self.row = part, key, row
            self.about = None
        self.show_all()

    def learn(self, box):
        """What takes longer, to be done beside the window."""
        part = self.part
        if part is None or part.kind == "implicit" or not self.isVisibleTo(self.page):
            return None
        return lambda: (self.key, space.Curve(part).length() if part.kind == "path" else space.Surface(part).special(box))

    def knew(self, found):
        if self.part and found[0] == self.key:
            self.known = found[1]
            self.show_all()

    def value(self, v, count=5):
        return number_text(v, self.page.style, count)

    def triple(self, values, count=5):
        return "(" + ("; " if self.page.style.point == "," else ", ").join(self.value(v, count) for v in values) + ")"

    def show_all(self, *_more):
        if not self.isVisibleTo(self.page):
            return
        part, extra, said = self.part, [], []
        self.slider.setVisible(bool(part) and part.kind == "path")
        self.name.setVisible(self.slider.isVisibleTo(self))
        if part is None:
            said = [_("Draw a curve or a surface first.")]
        elif part.kind == "path":
            self.of_curve(part, extra, said)
        elif part.kind == "sheet":
            self.of_surface(part, extra, said)
        else:
            self.of_equation(part, extra, said)
        self.said = "   ·   ".join(said)
        self.text.setText(self.said)
        self.page.plot.extra = extra
        self.page.plot.update()

    def of_curve(self, part, extra, said):
        self.about = self.about or space.Curve(part)
        low, high = part.ends
        t = low + (high - low) * self.slider.value() / 1000
        letter = part.work[0].letters[0]
        self.name.setText(f"{letter} = {self.value(t)}")
        found, colour = self.about.at(t), self.row.colour
        if "point" in found:
            said.append(_("Point: {value}").format(value=self.triple(found["point"])))
            size = min(self.page.plot.box.half) * .42
            for name, tint_, word in (("tangent", 7, _("Tangent vector")), ("normal", 2, _("Normal vector")), ("binormal", 0, _("Binormal vector"))):
                if name in found:
                    extra.append(("arrow", found["point"], tuple(p + size * v for p, v in zip(found["point"], found[name])), tint_, word))
                    said.append(f"{word}: {self.triple(found[name], 4)}")
            extra.append(("dot", found["point"], colour, ""))
            if "bend" in found:
                said.append(_("Curvature: {value}").format(value=self.value(found["bend"])))
            if "twist" in found:
                said.append(_("Torsion: {value}").format(value=self.value(found["twist"])))
        else:
            said.append(_("There's nothing at this place."))
        if self.known is not None and self.known == self.known:
            said.append(_("Length of the whole curve: {value}").format(value=self.value(self.known, 7)))

    def of_surface(self, part, extra, said):
        self.about = about = self.about or space.Surface(part)
        names, colour, box = about.names, self.row.colour, self.page.plot.box
        flat = [k for k in range(3) if k != about.axis]
        if self.place is None:
            said.append(_("Click on the surface to see its slope there."))
        else:
            u, v = self.place
            plane = about.plane(u, v)
            if plane:
                a, b, c = plane
                point = about.point(u, v)
                h, k = box.half[flat[0]] * .32, box.half[flat[1]] * .32
                extra.append(("plane", [about.point(u + i * h, v + j * k, a + b * (u + i * h) + c * (v + j * k)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1 if colour != 1 else 0))
                extra.append(("dot", point, colour, ""))
                said.append(_("Point: {value}").format(value=self.triple(point)))
                said.append(_("Slope along {letter}: {value}").format(letter=names[0], value=self.value(b)))
                said.append(_("Slope along {letter}: {value}").format(letter=names[1], value=self.value(c)))
                said.append(_("Gradient: {value}").format(value=self.triple((b, c))))
                said.append(_("Tangent plane: {value}").format(value="xyz"[about.axis] + " = " + self.sum((b, names[0]), (c, names[1]), (a, ""))))
            else:
                said.append(_("There's no slope at this place."))
        if self.known is not None:
            words = {"high": _("High point"), "low": _("Low point"), "saddle": _("Saddle point")}
            for u, v, what in self.known[:12]:
                point = about.point(u, v)
                extra.append(("dot", point, colour, words[what] if len(self.known) < 7 else ""))
                if len(self.known) < 7:
                    said.append(f"{words[what]}: {self.triple(tuple(graph.neat(k) for k in point), 6)}")
            for u, v, what in self.known[12:]:
                extra.append(("dot", about.point(u, v), colour, ""))
            if len(self.known) >= 7:
                said.append(_("High points: {high}, low points: {low}, saddle points: {saddle}").format(**{key: sum(1 for one in self.known if one[2] == key) for key in words}))

    def of_equation(self, part, extra, said):
        if self.place is None or len(self.place) != 3:
            said.append(_("Click on the surface to see its slope there."))
            return
        work, point, box = part.work[0], self.place, self.page.plot.box
        self.about = self.about or [space.slopes(work, c) for c in work.letters]
        for _again in range(8):                                 # exactly onto the surface
            steep, value = [one(*point) for one in self.about], work(*point)
            size = space.dot(steep, steep)
            if not size > 0 or value != value:
                break
            point = tuple(p - value * g / size for p, g in zip(point, steep))
        steep = [one(*point) for one in self.about]
        size = space.size_of(steep)
        if not size > 1e-9 or not abs(work(*point)) <= 1e-7 * size * max(1, *map(abs, point)):
            said.append(_("There's no slope at this place."))
            return
        up = space.scaled(steep, 1 / size)
        one = space.cross(up, (0, 0, 1) if abs(up[2]) < .9 else (1, 0, 0))
        one = space.scaled(one, 1 / space.size_of(one))
        two, far = space.cross(up, one), min(box.half) * .32
        extra.append(("plane", [tuple(p + far * (i * v + j * w) for p, v, w in zip(point, one, two)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1 if self.row.colour != 1 else 0))
        extra.append(("arrow", point, tuple(p + far * v for p, v in zip(point, up)), 7, _("Normal vector")))
        most = max(map(abs, steep))
        parts = [v / most for v in steep]
        said += [_("Point: {value}").format(value=self.triple(point)), _("Gradient: {value}").format(value=self.triple(steep)),
                 _("Tangent plane: {value}").format(value=self.sum(*((v, c) for v, c in zip(parts, "xyz"))) + " = " + self.value(space.dot(parts, point)))]

    def sum(self, *parts):
        """2x − y + 3"""
        out = ""
        for size, letter in parts:
            text = self.value(abs(size))
            if text == "0":
                continue
            out += (" − " if size < 0 else " + ") if out else "−" if size < 0 else ""
            out += (text if text != "1" or not letter else "") + letter
        return out or "0"


class Space(Graphs):
    """The page: the same list of lines as for flat graphs, and a cube beside it."""
    space, KEPT = True, "space"
    ABOUT = "A line can be a surface, a curve in space, an equation, a point or a value: z = x² − y², (cos t, sin t, t÷5), x² + y² + z² = 9, (1, 2, 3), a = 2. Drag to turn it, hold Shift and drag to move it, and turn the mouse wheel to zoom."
    TOOLS = [("+", "Zoom in", "in"), ("−", "Zoom out", "out"), ("↕", "Fit it into the cube", "fit"), ("⌂", "Back to the start", "home"), ("⟳", "Turn slowly", "turn"), ("Details", "More about the chosen line", "more"), (None, None, None),
             ("↶", "Undo", "undo"), ("↷", "Redo", "redo"), ("View", "How it looks, and from where", "view"), ("File", "Open, save, pictures", "file")]

    def __init__(self, window):
        self.details = None
        super().__init__(window)

    @staticmethod
    def older():
        return []

    def keys(self):
        return [(shown, WHOLE.get(shown, typed), back, name) for shown, typed, back, name in KEYS_SPACE]

    def make_plot(self):
        plot = View(self)
        plot.maker.knew.connect(self.knew)
        plot.picked.connect(self.picked)
        self.box = None
        return plot

    def tools(self):
        line = super().tools()
        for what in ("turn", "more"):
            self.buttons[what].setCheckable(True)
        self.details = Details(self)
        self.details.hide()
        both = QVBoxLayout()
        both.addWidget(self.details)
        both.addLayout(line)
        return both

    def press(self, what):
        if what == "turn":
            self.plot.turn_slowly(self.buttons["turn"].isChecked())
        elif what == "more":
            self.details.setVisible(self.buttons["more"].isChecked())
            self.plot.extra = None
            self.details.follow()
            self.plot.changed()
        else:
            super().press(what)

    def to_learn(self, box):
        return self.details.learn(box) if self.details else None

    def knew(self, found, number):
        if number == self.plot.maker.count:
            self.details.knew(found)

    def picked(self, found):
        item, point, _spot, part = found
        if self.details.isVisibleTo(self):
            self.details.follow()
            if self.details.part and self.details.row is item.row:
                kind = self.details.part.kind
                if kind == "sheet":
                    axis = self.details.part.facts["axis"]
                    self.details.place = tuple(v for k, v in enumerate(point) if k != axis)
                elif kind == "implicit":
                    self.details.place = tuple(point)
                self.details.show_all()

    def edited(self, moving=False, *more):
        super().edited(moving, *more)
        if self.details and not self.loading and self.details.isVisibleTo(self):
            self.details.follow()

    def choose(self, row, focus=True):
        super().choose(row, focus)
        if self.details and not self.loading and self.details.isVisibleTo(self):
            self.details.follow()

    def show_view(self):
        """From where it's seen, and how it looks."""
        menu, plot = QMenu(self), self.plot
        for name, text in (("above", _("From above")), ("front", _("From the front")), ("side", _("From the side")), ("corner", _("From a corner"))):
            menu.addAction(text, lambda name=name: plot.from_there(name))
        menu.addSeparator()

        def switch(text, on, work):
            action = menu.addAction(text)
            action.setCheckable(True)
            action.setChecked(on)
            action.toggled.connect(work)

        def deep(on):
            plot.camera.deep = on
            plot.turned()
        switch(_("What's far away is smaller"), plot.camera.deep, deep)
        for key, text in (("mesh", _("Lines on surfaces")), ("through", _("See-through surfaces")), ("heights", _("Colour by height")), ("contours", _("Contour lines")), ("numbers", _("Numbers on the axes"))):
            switch(text, plot.options[key], lambda on, key=key: self.use(key, on))
        menu.addSeparator()
        menu.addAction(_("From where to where…"), self.show_box)
        button = self.buttons["view"]
        menu.exec(button.mapToGlobal(QPoint(0, -menu.sizeHint().height())))
        menu.deleteLater()

    def use(self, key, on):
        self.plot.options[key] = on
        if key == "contours":
            self.plot.changed()
        self.plot.finer()
        self.changed_later()

    def show_box(self):
        if self.box is None:
            self.box = ViewBox(self)
        self.box.show()
        self.box.raise_()

    def view_state(self):
        plot = self.plot
        return {"turn": plot.camera.turn, "tilt": plot.camera.tilt, "deep": plot.camera.deep, "ends": [list(pair) for pair in plot.box.ends] if plot.own_box else None, **plot.options}

    def take_view(self, view):
        plot, usual = self.plot, View.usual()
        for key in ("mesh", "through", "heights", "contours", "numbers"):
            usual[key] = view[key] if isinstance(view.get(key), bool) else usual[key]
        names, cut, ends = view.get("names"), view.get("cut"), view.get("ends")
        if isinstance(names, list) and len(names) == 3 and all(isinstance(name, str) for name in names):
            usual["names"] = [name[:60] for name in names]
        if isinstance(cut, (int, float)) and abs(cut) < 1e9:
            usual["cut"] = float(cut)
        plot.options = usual

        def number(key, otherwise, most):
            value = view.get(key)
            return float(value) if isinstance(value, (int, float)) and abs(value) <= most else otherwise
        plot.camera = space.Camera(number("turn", -60.0, 360), number("tilt", 24.0, 90), view.get("deep") is not False)
        plot.box, plot.own_box = space.Box(), False
        if isinstance(ends, list) and len(ends) == 3 and all(isinstance(pair, list) and len(pair) == 2 and all(isinstance(v, (int, float)) for v in pair) for pair in ends):
            plot.show_box(ends)
        if self.box is not None:
            self.box.hide()
            self.box.deleteLater()
            self.box = None

    def leave(self):
        super().leave()
        self.plot.maker.end()
