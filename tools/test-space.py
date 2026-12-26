"""Run with python3 tools/test-space.py. Is the calculator's 3D graph right about surfaces, curves and what hides what, and does it stand up to anything typed?"""
import json
import math
import os
import random
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True              # everything in overlay/ ends up in the ISO
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
OVERLAY = Path(__file__).resolve().parents[1] / "overlay"
sys.path.insert(0, str(OVERLAY / "usr/share/vatayana"))
import vatayana_graph as g  # noqa: E402
import vatayana_space as sp  # noqa: E402
from PyQt6.QtCore import QLocale, QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QColor  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402


class Line:
    wide = 2.0

    def __init__(self, text, *before):
        self.entry = g.Sheet([*before, text], space=True).entries[-1]
        self.parts = self.entry.parts


def made(*lines, box=None, fine=False):
    items = [Line(text) for text in lines]
    for text, item in zip(lines, items):
        assert not item.entry.problem, (text, item.entry.problem.what)
    return sp.scene(items, box or sp.Box(), fine)


def corners(scene):
    """Of all faces, in real numbers."""
    return [scene.box.outside(scene.corners[i]) for face in scene.faces for i in face[0]]


class Reading(unittest.TestCase):
    def test_kinds(self):
        for text, kind in (("z = x²−y²", "sheet"), ("x² + y²", "sheet"), ("y = x²", "sheet"), ("x = 2", "sheet"), ("f(x, y) = x y", "function"), ("z = r²", "sheet"), ("(cos t, sin t, t÷5)", "path"), ("(u, v, u v)", "surface"), ("x²+y²+z²=9", "implicit"),
                           ("x+y+z=1", "implicit"), ("x²+y²+z²<9", "region"), ("(1, 2, 3)", "points"), ("ρ = 2", "surface"), ("ρ = 1+sin φ", "surface"), ("r = 2", "surface"), ("θ = 1", "implicit"), ("φ = π÷4", "implicit"), ("r = x + 1", "implicit"), ("vector((1, 2, 3))", "shape"), ("segment((0,0,0), (1,2,3))", "shape"),
                           ("plane((0,0,0), (1,0,0), (0,1,1))", "shape"), ("sphere((0,0,0), 2)", "shape"), ("a = 3", "value")):
            with self.subTest(text):
                entry = g.Sheet([text], space=True).entries[0]
                self.assertIsNone(entry.problem, entry.problem and entry.problem.what)
                self.assertEqual(entry.kind, kind)

    def test_what_cannot_be(self):
        for text in ("(1, 2)", "z = q w", "plane((0,0,0), (1,1,1), (2,2,2))", "(t, u, v)", "z = ", "sphere((0,0), 2)", "histogram([1,2,3])", "t = 2"):
            with self.subTest(text):
                entry = g.Sheet([text], space=True).entries[0]
                self.assertTrue(entry.problem or entry.missing, entry.kind)

    def test_odd_input(self):
        """Nothing typed gives anything but an answer or a problem in words."""
        rnd = random.Random(5)
        pieces = ["x", "y", "z", "t", "u", "v", "r", "θ", "ρ", "φ", "(", ")", ",", "=", "+", "−", "×", "÷", "²", "^", "{", "}", "<", "≤", "sin", "√", "|", "1", "2.5", "∑", "∫", "[", "]", "…", "vector", "plane", "sphere", "ln", "a", " "]
        for _ in range(1500):
            text = "".join(rnd.choice(pieces) for _ in range(rnd.randint(1, 14)))
            with self.subTest(text):
                g.clock.give(1)
                try:
                    entry = g.Sheet([text], space=True).entries[0]
                    if not entry.problem:
                        sp.scene([Line(text)], sp.Box(), False, .3)
                except g.Slow:
                    pass
                finally:
                    g.clock.end = math.inf


class Shapes(unittest.TestCase):
    def test_surfaces_lie_where_they_should(self):
        for text, rule in (("z = x²÷4 − y²÷4", lambda x, y, z: x * x / 4 - y * y / 4 - z), ("√(9−x²−y²)", lambda x, y, z: x * x + y * y + z * z - 9), ("x² + y² + z² = 9", lambda x, y, z: (x * x + y * y + z * z - 9) / 6),
                           ("x + 2y + 3z = 4", lambda x, y, z: x + 2 * y + 3 * z - 4), ("sphere((1, 1, 0), 2)", lambda x, y, z: math.dist((x, y, z), (1, 1, 0)) - 2), ("ρ = 3", lambda x, y, z: math.dist((x, y, z), (0, 0, 0)) - 3),
                           ("r = 2", lambda x, y, z: math.hypot(x, y) - 2), ("θ = π÷4", lambda x, y, z: x - y), ("φ = π÷4", lambda x, y, z: math.hypot(x, y) - z), ("z = r²÷5", lambda x, y, z: (x * x + y * y) / 5 - z), ("y = x²", lambda x, y, z: x * x - y), ("plane((0,0,1), (1,0,1), (0,1,2))", lambda x, y, z: 1 + y - z),
                           ("(cos(u) (3+cos(v)), sin(u) (3+cos(v)), sin(v))", lambda x, y, z: math.hypot(math.hypot(x, y) - 3, z) - 1)):
            for fine in (False, True):
                with self.subTest(text, fine=fine):
                    found = corners(made(text, fine=fine))
                    self.assertGreater(len(found), 300)
                    off = sorted(abs(rule(*point)) for point in found)
                    self.assertLess(off[len(off) * 9 // 10], .02)
                    self.assertLess(off[-1], .35 if not fine else .12)           # where it leaves the cube, a piece is cut straight
                    self.assertTrue(all(abs(v) < 5.0001 for point in found for v in point))

    def test_ball_is_whole(self):
        """No holes and nothing twice: every edge of the net belongs to two faces."""
        scene, edges = made("x² + y² + z² = 9"), {}
        for places, *_rest in scene.faces:
            for a, b in zip(places, places[1:] + places[:1]):
                edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
        self.assertEqual(set(edges.values()), {2})
        area = 0
        for places, *_rest in scene.faces:
            p = [scene.box.outside(scene.corners[i]) for i in places]
            area += sum(sp.size_of(sp.cross([v - w for v, w in zip(p[k], p[0])], [v - w for v, w in zip(p[k + 1], p[0])])) / 2 for k in range(1, len(p) - 1))
        self.assertAlmostEqual(area, 36 * math.pi, delta=2.5)

    def test_jumps_and_gaps(self):
        points = corners(made("1÷x", fine=True))
        self.assertTrue(all(x * z > 0 for x, _y, z in points if abs(z) > .3), "there's a wall where it jumps")
        scene = made("floor(x)")
        self.assertTrue(all(max(z) - min(z) < .01 for z in ([scene.corners[i][2] for i in face[0]] for face in scene.faces)))
        half = corners(made("z = x {x > 1}", fine=True))
        self.assertAlmostEqual(min(x for x, _y, _z in half), 1, 2)
        ring = corners(made("√(9−x²−y²)", fine=True))
        self.assertGreater(max(math.hypot(x, y) for x, y, _z in ring), 2.999)
        self.assertEqual(corners(made("√(−1−x²)")), [])

    def test_limits(self):
        within = corners(made("x² + y² + z² = 9 {z > 1}", fine=True))
        self.assertGreater(len(within), 100)
        self.assertGreater(min(z for _x, _y, z in within), .7)

    def test_curves(self):
        scene = made("(3cos t, 3sin t, t÷5)")
        for a, b, *_rest in scene.lines:
            for i in (a, b):
                x, y, z = scene.box.outside(scene.corners[i])
                self.assertAlmostEqual(math.hypot(x, y), 3, 1)
        vector = made("vector((1, 1, 1), (2, 3, 4))")
        ends = [vector.box.outside(vector.corners[i]) for i in (vector.lines[0][0], vector.lines[-1][1])]
        self.assertTrue(all(abs(v - w) < 1e-9 for end, right in zip(ends, ((1, 1, 1), (2, 3, 4))) for v, w in zip(end, right)))

    def test_contours(self):
        scene = made("z = x²÷4 + y²÷4", fine=True)
        cut = sp.heights_of(scene, [.2])                    # z = 1: a ring with the radius 2
        self.assertGreater(len(cut), 50)
        for pairs in cut.values():
            for pair in pairs:
                for i in pair:
                    x, y, z = scene.box.outside(scene.corners[i])
                    self.assertAlmostEqual(z, 1, 6)
                    self.assertAlmostEqual(math.hypot(x, y), 2, 1)

    def test_crossing_faces_are_cut(self):
        """After that, no face of the plane lies on both sides of the ball."""
        scene = made("z = x÷2", "x² + y² + z² = 9", fine=True)
        for places, item, *_rest in scene.faces:
            if item == 0:
                sides = [sum(v * v for v in scene.box.outside(scene.corners[i])) - 9 for i in places]
                self.assertFalse(min(sides) < -.2 and max(sides) > .2)


class Knowing(unittest.TestCase):
    def curve(self, text):
        return sp.Curve(Line(text).parts[0])

    def test_helix(self):
        """Everything about a helix is known: curvature r/(r²+c²), torsion c/(r²+c²)."""
        about = self.curve("(3cos t, 3sin t, 4t)")
        for t in (-2, 0, .7, 5):
            found = about.at(t)
            self.assertAlmostEqual(found["bend"], 3 / 25)
            self.assertAlmostEqual(found["twist"], 4 / 25)
            for v, w in zip(found["tangent"], (-.6 * math.sin(t), .6 * math.cos(t), .8)):
                self.assertAlmostEqual(v, w)
            for v, w in zip(found["normal"], (-math.cos(t), -math.sin(t), 0)):
                self.assertAlmostEqual(v, w)
            for v, w in zip(found["binormal"], (.8 * math.sin(t), -.8 * math.cos(t), .6)):
                self.assertAlmostEqual(v, w)
        self.assertAlmostEqual(about.length(), 5 * (about.ends[1] - about.ends[0]), 6)

    def test_twisted_cubic_and_straight_line(self):
        found = self.curve("(t, t², t³)").at(0)
        self.assertEqual(found["tangent"], (1, 0, 0))
        self.assertAlmostEqual(found["bend"], 2)
        self.assertAlmostEqual(found["twist"], 3)
        straight = self.curve("(t, 2t, 2t) {0<t<2}")
        self.assertEqual(straight.at(1)["bend"], 0)
        self.assertNotIn("normal", straight.at(1))
        self.assertAlmostEqual(straight.length(), 6)

    def test_planes_and_slopes(self):
        about = sp.Surface(Line("z = x² + 3x y").parts[0])
        a, b, c = about.plane(1, 2)
        self.assertAlmostEqual(b, 8)
        self.assertAlmostEqual(c, 3)
        self.assertAlmostEqual(a + b + 2 * c, 7)
        self.assertIsNone(sp.Surface(Line("z = √(x² + y²)").parts[0]).plane(0, 0))

    def test_highest_lowest_and_saddle(self):
        for text, right in (("x³ − 3x + y²", [(-1, 0, "saddle"), (1, 0, "low")]), ("x² − y²", [(0, 0, "saddle")]), ("e^(−(x−1)² − (y+2)²)", [(1, -2, "high")]), ("x + y", []), ("x² + y² + 1", [(0, 0, "low")]), ("x³ + y³ − 3x y", [(0, 0, "saddle"), (1, 1, "low")]),
                            ("x⁴ + y⁴ − 4x y", [(-1, -1, "low"), (0, 0, "saddle"), (1, 1, "low")]), ("x³", [])):
            with self.subTest(text):
                found = sp.Surface(Line(text).parts[0]).special(sp.Box())
                self.assertEqual([(round(u, 6), round(v, 6), what) for u, v, what in found], right)


class Turning(unittest.TestCase):
    def test_places(self):
        for deep in (False, True):
            above = sp.Camera(-90, 90, deep)
            xs, ys, near = above.seen([(0, 0, 0), (.5, 0, 0), (0, .5, 0), (0, 0, .5)], 400, 400)
            self.assertGreater(xs[1], xs[0])                # x goes to the right, y goes up, and z comes nearer
            self.assertAlmostEqual(ys[1], ys[0])
            self.assertLess(ys[2], ys[0])
            self.assertAlmostEqual(xs[2], xs[0])
            self.assertGreater(near[3], near[0])
            front = sp.Camera(-90, 0, deep)
            xs, ys, near = front.seen([(0, 0, 0), (.5, 0, 0), (0, .5, 0), (0, 0, .5)], 400, 400)
            self.assertGreater(xs[1], xs[0])
            self.assertLess(near[2], near[0])
            self.assertLess(ys[3], ys[0])
        near, far = (abs(b - a) for a, b in (sp.Camera(-90, 0).seen([(-.5, y, 0), (.5, y, 0)], 400, 400)[0] for y in (-1, 1)))
        self.assertGreater(near, far)                       # what's far away is smaller

    def test_all_of_the_cube_is_seen(self):
        cube = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        for wide, high in ((300, 240), (760, 560), (400, 900)):
            for turn in range(-180, 180, 15):
                for tilt in (-90, -40, 0, 24, 60, 90):
                    xs, ys, _near = sp.Camera(turn, tilt).seen(cube, wide, high)
                    self.assertTrue(0 < min(xs) and max(xs) < wide and 0 < min(ys) and max(ys) < high, (wide, high, turn, tilt))


class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        home = patch.dict(os.environ, {"HOME": folder.name, "XDG_CONFIG_HOME": folder.name + "/config", "LANGUAGE": "en"})
        home.start()
        cls.addClassCleanup(home.stop)
        cls.app = QApplication.instance() or QApplication([])
        cls.it = {"__name__": "calculator"}
        source = (OVERLAY / "usr/bin/vatayana-calculator").read_text().replace('"/usr/share/vatayana"', repr(str(OVERLAY / "usr/share/vatayana")))
        exec(compile(source, "vatayana-calculator", "exec"), cls.it)
        import vatayana_spaceview
        moves = patch.object(vatayana_spaceview, "setting", lambda *_what: "1")
        moves.start()
        cls.addClassCleanup(moves.stop)

    def open(self, *lines, where="en_GB", keep=False):
        QLocale.setDefault(QLocale(where))
        if not keep:
            self.it["settings"]().clear()
        window = self.it["Calculator"]("space")
        window.resize(1000, 700)
        window.show()
        self.addCleanup(window.close)
        if lines:
            window.page.take({"rows": [{"kind": "line", "text": line} for line in lines]})
            window.page.past = [json.dumps(window.page.state())]
        self.wait(window.page)
        return window.page

    def wait(self, page):
        """Until the finer picture is there."""
        page.plot.fine_scene, until = None, time.monotonic() + 20
        page.plot.changed()
        while page.plot.fine_scene is None and time.monotonic() < until:
            QTest.qWait(10)
        self.assertIsNotNone(page.plot.fine_scene)
        page.plot.finer()
        page.plot.grab()

    def colour(self, page, *point):
        """What one sees at a place in space."""
        plot = page.plot
        (x,), (y,), _near = plot.camera.seen([plot.box.inside(point)], plot.width(), plot.height())
        return QColor(plot.grab().toImage().pixel(round(x), round(y))), QPointF(x, y)

    def test_what_is_in_front_hides_the_rest(self):
        page = self.open("x² + y² + z² = 4", "z = −3", "(0, 4, 0)", "(0, −4, 0)")
        page.plot.options["mesh"] = False
        page.plot.camera = sp.Camera(-90, 0, False)         # from the front: y = −4 is in front of the ball, and y = 4 behind it
        page.plot.changed_view.emit()
        page.plot.finer()
        seen, spot = self.colour(page, 0, 4, 0)
        self.assertLess(seen.hue(), 200)                    # the green or red-brown of a point, not the blue of the ball
        page.rows[3].dot.setChecked(False)
        page.edited()
        self.wait(page)
        seen, spot = self.colour(page, 0, 4, 0)
        self.assertTrue(195 < seen.hue() < 230, seen.getHsv())
        found = page.plot.find(spot)
        self.assertEqual(found[0].row, page.rows[0])
        self.assertAlmostEqual(found[1][1], -2, 1)          # the front of the ball
        page.plot.camera = sp.Camera(-90, 90, False)
        page.plot.finer()
        self.colour(page, 3, 3, -3)
        found = page.plot.find(self.colour(page, 3, 3, -3)[1])
        self.assertEqual(found[0].row, page.rows[1])

    def test_pointing_reads_the_surface(self):
        page = self.open("z = x²÷5 + y÷3")
        for x, y in ((1, 1), (-2, -3), (3, -1)):
            z = x * x / 5 + y / 3
            _colour, spot = self.colour(page, x, y, z)
            _item, point, _where, _part = page.plot.find(spot)
            self.assertAlmostEqual(point[2], point[0] ** 2 / 5 + point[1] / 3, 9)
        page.plot.spot = spot
        page.plot.point_at()
        self.assertRegex(page.plot.accessibleDescription(), r"^\(.+, .+, .+\)$")

    def test_details(self):
        page = self.open("(3cos t, 3sin t, 4t)", "z = x³ − 3x + y²", "x² + y² + z² = 9")
        page.buttons["more"].click()
        page.choose(page.rows[0])
        self.wait(page)
        until = time.monotonic() + 10
        while page.details.known is None and time.monotonic() < until:
            QTest.qWait(10)
        self.assertIn("Curvature: 0.12", page.details.said)
        self.assertIn("Torsion: 0.16", page.details.said)
        self.assertIn("Length of the whole curve", page.details.said)
        page.details.slider.setValue(100)
        page.choose(page.rows[1])
        self.wait(page)
        while page.details.known is None and time.monotonic() < until:
            QTest.qWait(10)
        self.assertIn("Low point: (1, 0, −2)", page.details.said)
        self.assertIn("Saddle point: (−1, 0, 2)", page.details.said)
        page.details.place = (2.0, 1.0)
        page.details.show_all()
        self.assertIn("Tangent plane: z = 9x + 2y − 17", page.details.said)
        page.choose(page.rows[2])
        page.details.place = (1.0, 2.0, 2.0)
        page.details.show_all()
        self.assertIn("Tangent plane: 0.5x + y + z = 4.5", page.details.said)
        self.assertIn("Gradient: (2, 4, 4)", page.details.said)
        page.plot.grab()

    def test_mouse_and_keys(self):
        page = self.open("z = x")
        plot = page.plot
        turn, tilt, box = plot.camera.turn, plot.camera.tilt, plot.box.ends
        QTest.mousePress(plot, Qt.MouseButton.LeftButton, pos=plot.rect().center())
        QTest.mouseMove(plot, plot.rect().center() + QPointF(60, 30).toPoint())
        QTest.mouseRelease(plot, Qt.MouseButton.LeftButton, pos=plot.rect().center() + QPointF(60, 30).toPoint())
        self.assertNotEqual((turn, tilt), (plot.camera.turn, plot.camera.tilt))
        self.assertEqual(box, plot.box.ends)
        plot.setFocus()
        QTest.keyClick(plot, Qt.Key.Key_Left)
        self.assertNotEqual(turn, plot.camera.turn)
        QTest.keyClicks(plot, "+")
        self.assertAlmostEqual(plot.box.half[0], 4)
        QTest.keyClick(plot, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
        self.assertNotEqual(plot.box.middle[:2], (0, 0))
        for _ in range(200):
            QTest.keyClick(plot, Qt.Key.Key_Up)
        self.assertTrue(-90 <= plot.camera.tilt <= 90)
        for _ in range(300):
            plot.zoom(.5)
        for _ in range(300):
            plot.zoom(2)
        QTest.keyClick(plot, Qt.Key.Key_Home)
        self.assertEqual(plot.box.half, (5, 5, 5))
        page.buttons["turn"].click()
        before = plot.camera.turn
        end = time.monotonic() + 30             # a busy computer turns it late
        while plot.camera.turn == before and time.monotonic() < end:
            QTest.qWait(20)
        self.assertNotEqual(before, plot.camera.turn)
        page.buttons["turn"].click()
        self.assertFalse(plot.turning.isActive())

    def test_turning_by_itself_is_light(self):
        """Few pictures, with most of the time free between them, and none while nobody can see them."""
        page = self.open("x² + y² + z² = 9", "z = sin(x)·cos(y)", "((3+cos v) cos u, (3+cos v) sin u, sin v)")
        plot, drawn = page.plot, []
        before = plot.paintEvent

        def paint(_self, event):
            drawn.append(time.monotonic())
            before(event)
        with patch.object(type(plot), "paintEvent", paint):
            page.buttons["turn"].click()
            self.assertTrue(plot.maker.only_rough)

            def wait(until):
                end = time.monotonic() + 30
                while not until() and time.monotonic() < end:
                    QTest.qWait(20)
                self.assertTrue(until())
            wait(lambda: len(drawn) > 12)
            used, start = time.process_time(), time.monotonic()
            QTest.qWait(1500)
            self.assertLess((time.process_time() - used) / (time.monotonic() - start), .5)
            self.assertLessEqual(len([at for at in drawn if at > start]), 1.5 / .06 + 1)
            self.assertIs(plot.now(), plot.rough_scene)
            for away, back in ((page.window().hide, page.window().show), (page.window().showMinimized, page.window().showNormal), (lambda: page.window().go("standard"), lambda: page.window().go("space"))):
                away()
                QTest.qWait(150)
                self.assertFalse(plot.turning.isActive())
                now = len(drawn)
                QTest.qWait(250)
                self.assertEqual(len(drawn), now)
                back()
                wait(lambda: len(drawn) > now + 3)                                  # noqa: B023
            plot.setUpdatesEnabled(False)                       # as when another window is in front of it: no picture is asked for
            wait(lambda: not plot.turning.isActive())
            plot.setUpdatesEnabled(True)
            now = len(drawn)
            wait(lambda: len(drawn) > now + 3)
            plot.took(.2)                                       # a slow computer: fewer pictures, then fewer pieces
            for _ in range(7):
                plot.took(.2)
            self.assertEqual(plot.turning.interval(), 250)
            self.assertLess(plot.maker.lighter, 1)
            page.buttons["turn"].click()
            self.assertFalse(plot.turning.isActive())
            wait(lambda: not plot.quick and plot.now() is plot.fine_scene)

    def test_far_sides_are_left_out(self):
        """What's not drawn, because it's behind a closed shape, makes no difference."""
        for text, closed in (("x² + y² + z² = 9", True), ("((3+cos v) cos u, (3+cos v) sin u, sin v)", True), ("x² + y² + z² = 60", False), ("z = x² − y²", False), ("sphere((1, 1, 0), 2)", True), ("x² + y² = 4", False)):
            page = self.open(text)
            plot = page.plot
            scene = plot.rough_scene
            self.assertEqual(len(scene.outward), len(scene.faces) if closed else 0, text)
            plot.quick = True
            for turn, tilt in ((-60, 24), (30, -40), (100, 80)):
                plot.camera.turn, plot.camera.tilt = turn, tilt
                outward, pictures = scene.outward, []
                for scene.outward in ({}, outward):
                    pictures.append(plot.image(scene, 1, plot.colours()[1]))
                scene.outward = outward
                places = [(x, y) for x in range(0, pictures[0].width(), 3) for y in range(0, pictures[0].height(), 3)]
                other = sum(max(abs(a - b) for a, b in zip(*(QColor(picture.pixel(x, y)).getRgb() for picture in pictures))) > 60 for x, y in places)
                self.assertLess(other, len(places) * .004, (text, turn, tilt))

    def test_box(self):
        page = self.open("(cos t, sin t, t÷20)")
        self.assertEqual(page.plot.box.half, (1.5, 1.5, 1.5))         # a small curve is shown large
        page.take({"rows": [{"text": "(30, 0, 0)"}]})
        self.assertGreaterEqual(page.plot.box.half[0], 30)
        page.take({"rows": [{"text": "z = 100x"}]})
        page.press("fit")
        self.assertGreater(page.plot.box.half[2], 400)
        page.show_box()
        page.box.fields[5].setText("7")
        page.box.fields[4].setText("−2")
        page.box.use()
        self.assertEqual(page.plot.box.ends[2], (-2, 7))
        page.box.fields[5].setText("−9")                    # the wrong way round: nothing happens
        page.box.use()
        self.assertEqual(page.plot.box.ends[2], (-2, 7))

    def test_kept_and_shared(self):
        page = self.open("z = a x²", "a = 2")
        self.assertIsNotNone(page.rows[1].slider)
        page.plot.camera.turn, page.plot.options["heights"] = 33.0, True
        page.rows[1].set_value(3)
        page.remember()
        page.undo()
        self.assertEqual(page.rows[1].text.text(), "a = 2")
        page.redo()
        file = self.folder / "one.graph"
        page.write(file, json.dumps(page.state()).encode())
        page.main.close()
        again = self.open(keep=True)
        self.assertEqual([row.text.text() for row in again.rows], ["z = a x²", "a = 3"])
        self.assertEqual((again.plot.camera.turn, again.plot.options["heights"]), (33.0, True))
        again.main.go("graphing")
        flat = again.main.page
        self.assertFalse(flat.space)
        flat.load(file)                                     # a graph with space in it opens there
        self.assertIs(again.main.page, again)
        self.assertEqual(again.plot.camera.turn, 33.0)

    def test_anything_kept_loads(self):
        page = self.open()
        for view in ({"turn": "a", "tilt": 1e300, "ends": [[1, 0], [0, 1], [0, 1]]}, {"names": [1, 2, 3], "cut": "x", "ends": 5}, {"turn": None, "mesh": 7, "names": ["a", "b", "c" * 500]}, {"cut": 1e200}):
            page.take({"rows": [{"text": "z = x", "colour": {}, "wide": []}, 5, {"kind": "table"}], "view": view})
            page.plot.grab()

    def test_picture_and_modes(self):
        page = self.open("z = sin(x) cos(y)", "x² + y² + z² = 5", "polygon((0,0,0), (3,0,3), (0,3,3))", "P = (1, 2, 3)", "vector((0,0,0), (1,2,3))")
        for change in ({"through": True}, {"heights": True, "contours": True}, {"cut": .5, "mesh": False}, {"numbers": False, "names": ["", "left and right", "z"]}):
            page.plot.options |= change
            self.wait(page)
            picture = page.plot.picture()
            self.assertEqual((picture.width(), picture.height()), (page.plot.width() * 2, page.plot.height() * 2))
        for name in ("above", "front", "side", "corner"):
            page.plot.from_there(name)
            page.plot.grab()
            page.plot.finer()
            page.plot.grab()
        page.plot.camera.tilt = -50
        page.plot.finer()
        page.plot.grab()

    def test_quick_enough(self):
        """The window never waits for the work, and turning is smooth: much slower than expected fails."""
        page = self.open("x² + y² + z² = 9", "z = sin(x) cos(y)", "(3cos t, 3sin t, t÷5)")
        plot, times = page.plot, []
        for _ in range(12):
            plot.turn(5, 1)
            start = time.perf_counter()
            plot.grab()
            times.append(time.perf_counter() - start)
        self.assertLess(sorted(times)[6], .2)
        start = time.perf_counter()
        for n in range(30):                                 # a slider: the old work is dropped each time
            page.rows[1].text.setText(f"z = sin({n} x) cos(y)")
            page.edited(True)
        self.assertLess(time.perf_counter() - start, 1)
        self.wait(page)

    def test_ends_with_the_window(self):
        page = self.open("sin(x y z) = 0.5")
        thread = page.plot.maker.thread
        page.main.close()
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertLess(threading.active_count(), 30)

    def test_other_languages_point(self):
        page = self.open("(1,5; 2; 3)", where="de_DE")
        self.assertIsNone(page.rows[0].entry.problem)
        self.assertEqual(page.plot.triple((1.5, 2, 3)), "(1,5; 2; 3)")
        page.field = page.rows[0].text
        page.rows[0].text.clear()
        page.put(*next((typed, back) for shown, typed, back, _name in page.keys() if shown == "◯"))
        self.assertIsNone(page.rows[0].entry.problem)
        self.assertEqual(page.rows[0].text.text(), "sphere((0; 0; 0); 2)")


if __name__ == "__main__":
    unittest.main()
