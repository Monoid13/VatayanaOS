"""Run with python3 tools/test-graph.py. Does the calculator's graph draw the right things, and does it stand up to anything typed?"""
import json
import math
import os
import random
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True              # everything in overlay/ ends up in the ISO
OVERLAY = Path(__file__).resolve().parents[1] / "overlay"
sys.path.insert(0, str(OVERLAY / "usr/share/vatayana"))
import vatayana_graph as g  # noqa: E402

GERMAN = g.Style(",", ".")


def sheet(*lines, **more):
    return g.Sheet(lines, **more).entries


def entry(*lines, **more):
    """What the last line means."""
    return sheet(*lines, **more)[-1]


class Reading(unittest.TestCase):
    def test_curves(self):
        for text, x, y in (("x^2-2", 3, 7), ("y = 2x+1", 2, 5), ("f(x)=x²", -3, 9), ("sin(x)", 0, 0), ("3 sin 2x", 0, 0), ("x^(1/3)", -8, -2), ("|x|", -4, 4), ("√x", 9, 3), ("2^x", 3, 8), ("x!", 4, 24),
                           ("x!", .5, math.gamma(1.5)), ("x mod 3", 7, 1), ("ln(e^x)", 2, 2), ("5", 1, 5), ("xsin(x)", 0, 0), ("-x^2", 2, -4), ("√9x", 2, 6), ("||x|-1|", -3, 2), ("sin²(x)+cos²x", 1, 1), ("sin⁻¹(x)", 1, math.pi / 2),
                           ("log_2(x)", 8, 3), ("log₃(x)", 9, 2), ("log(x; 5)", 25, 2), ("x^x", 2, 4), ("max(x, 3)", 1, 3), ("{x<0: -x, 2x}", -3, 3), ("{x<0: -x, 2x}", 3, 6), ("{x<0: 1, 0≤x<2: 2, 3}", 1, 2), ("{x<0: 1, 0≤x<2: 2, 3}", 5, 3),
                           ("x² {0<x<3}", 2, 4), ("y = x², 0<x<3", 2, 4), ("∑(n x; n=1…4)", 2, 20), ("∏(n; n=1…4) x", 1, 24), ("∫(t²; t=0…x)", 3, 9), ("∫(e^(-t²); t=-∞…∞) x", 1, math.sqrt(math.pi)), ("root(x; 3)", 27, 3), ("d/dx x³", 2, 12),
                           ("d/dx (x³) + 1", 2, 13), ("d/dx (d/dx x³)", 2, 12), ("∑(1/n²; n=1…∞) x", 1, math.pi ** 2 / 6), ("∑((−1)^n/n; n=1…∞) x", 1, -math.log(2)), ("∑(1/n!; n=0…∞) x", 1, math.e), ("200 + 10% x", 1, 200.1), ("nCr(5; 2)x", 1, 10), ("erf(x)", 0, 0), ("mod(x; 3)", 7, 1)):
            with self.subTest(text):
                self.assertAlmostEqual(g.curve(text)(x), y, 6)
        self.assertAlmostEqual(g.curve("sin(x)", angle="degrees")(30), .5)
        self.assertAlmostEqual(g.curve("asin(x)", angle="degrees")(.5), 30)
        self.assertAlmostEqual(g.curve("d/dx sin(x)", angle="degrees")(0), math.pi / 180)
        self.assertAlmostEqual(g.curve("1,5x", GERMAN)(2), 3)

    def test_no_value_there(self):
        for text, x in (("1/x", 0), ("√x", -1), ("ln(x)", 0), ("x^x", 1000), ("x^0.5", -1), ("exp(exp(x))", 99), ("x!", -2), ("1/(x-x)", 1), ("asin(x)", 2), ("0^x", -1), ("x² {0<x<3}", 4), ("∑(1; n=1…x)", 1e9), ("∫(1/t; t=0…x)", 1), ("log(x; 1)", 3), ("∑(1/n; n=1…∞) x", 1), ("∑(n; n=1…∞) x", 1), ("∑(1/(n ln(n)); n=2…∞) x", 1)):
            with self.subTest(text):
                self.assertTrue(math.isnan(g.curve(text)(x)))
        for text in ("", "x+", "x=2", "x^2+y^2=1", "foobar(x)", "import os", "a x"):
            with self.subTest(text), self.assertRaises(g.Problem):
                g.curve(text)

    def test_every_kind(self):
        for text, kind in (("y = x²", "curve"), ("x = y²", "across"), ("x = 2", "across"), ("y = 2", "curve"), ("x²+y²=25", "implicit"), ("x² = y", "curve"), ("y > x²", "region"), ("1 < x²+y² ≤ 4", "region"), ("r = 2 sin(3θ)", "polar"), ("2 sin(3θ)", "polar"),
                           ("r = 3", "polar"), ("r² = 4cos(2θ)", "implicit"), ("(cos t, sin t)", "path"), ("(1, 2)", "points"), ("(1, 2), (3, 4)", "points"), ("[(1, 2), (3, 4)]", "points"), ("a = 2", "value"), ("[1…5]", "value"), ("3 + 4", "value"),
                           ("s = 5t²", "curve"), ("∫(x²; x=0…2)", "shade"), ("∫ x² dx; 0…2", "shade"), ("area(x²; x; x=0…1)", "shade"), ("segment((0, 0), (1, 1))", "shape"), ("circle((0, 0), 2)", "shape"), ("histogram([1, 2, 2])", "shape"),
                           ("1 = 2", "truth"), ("3 < 4", "truth"), ("", "empty"), ("k x", "problem"), ("x y", "problem"), ("vector((1, 2))", "shape"), ("P(t) = (t, t²)", "path")):
            with self.subTest(text):
                self.assertEqual(entry(text).kind, kind)

    def test_lines_use_each_other(self):
        found = sheet("g(x) = f(x − 2) + a", "f(x) = x²", "a = b + 1", "b = 2", "f'(x)", "f''(5)", "g'(3)", "h(x, y) = x y + a", "h(2, 5)", "f(g(1))", "d/dx f(3x)")
        self.assertEqual([e.problem for e in found], [None] * len(found))
        self.assertEqual(found[0].parts[0].work[0](5), 12)
        self.assertEqual(found[4].parts[0].work[0](5), 10)
        self.assertEqual([found[i].value for i in (5, 6, 8, 9)], [2, 2, 13, 16])
        self.assertEqual(found[10].parts[0].work[0](2), 36)
        self.assertEqual((found[3].slider, found[2].slider), ("b", None))
        self.assertEqual(entry("y = m x + n").missing, ("m", "n"))
        for lines in (("a = b", "b = a"), ("f(x) = g(x)", "g(x) = f(x)"), ("f(x) = f(x − 1)",), ("a = 2", "a = 3"), ("f(x) = x", "f(x) = x²"), ("f(x) = x", "f(1, 2)"), ("f(x, x) = x",)):
            with self.subTest(lines):
                self.assertTrue(entry(*lines).problem)

    def test_what_students_type(self):
        """Curves from school and university, each with its value at x = 2."""
        for text, y in (("y = 2x - 3", 1), ("y=x^2-4x+3", -1), ("y = (x-1)(x+2)", 4), ("y = |x-2|", 0), ("y = √(4 - x²)", 0), ("y = 1/(x-3) + 1", 0), ("y = (x²-1)/(x-1)", 3), ("y = e^(-x²)", math.exp(-4)), ("y = log_2 x", 1), ("y = sin²x", math.sin(2) ** 2), ("y = sin^2(x)", math.sin(2) ** 2),
                        ("y = 3sin(2x - π/4) + 1", 3 * math.sin(4 - math.pi / 4) + 1), ("y = arctan x", math.atan(2)), ("y = x sin(1/x)", 2 * math.sin(.5)), ("y = x^(2/3)", 2 ** (2 / 3)), ("y = {x < 0: x², x ≥ 0: x}", 2), ("y = -(x-2)²+3", 3), ("y = 1/√(2π) e^(-x²/2)", math.exp(-2) / math.sqrt(2 * math.pi)),
                        ("y = x² for 0 < x < 3", 4), ("y = x² if x > 0", 4), ("y = sin(x°)", math.sin(math.pi / 90)), ("y = ∫(sin(t), t=0…x)", 1 - math.cos(2)), ("y = sum(x^n/n!, n=0…5)", 1 + 2 + 2 + 8 / 6 + 16 / 24 + 32 / 120)):
            with self.subTest(text):
                self.assertAlmostEqual(entry(text).parts[0].work[0](2), y, 9)
        for text, kind in (("(x-1)² + (y+2)² = 4", "implicit"), ("x²/9 + y²/4 = 1", "implicit"), ("x³ + y³ = 6xy", "implicit"), ("y² = x³ - x", "implicit"), ("|x| + |y| = 3", "implicit"), ("y > 2x + 1", "region"), ("y ≤ x and y ≥ 0", "region"), ("r = 1 + cos θ", "polar"), ("r = θ", "polar"),
                           ("x = cos t, y = sin t", "path"), ("x = t², y = t³, 0 ≤ t ≤ 2", "path"), ("2x + 3y = 6", "implicit"), ("x = 3", "across"), ("sin(30°)", "value"), ("y = x² and y = x + 2", "problem")):
            with self.subTest(text):
                self.assertEqual(entry(text).kind, kind)
        self.assertEqual(entry("y1 = x²", "y2 = y1 + 1").parts[0].work[0](2), 5)
        self.assertEqual(entry("v0 = 5", "y = v0 x").parts[0].work[0](2), 10)
        self.assertAlmostEqual(entry("sin(x°)", angle="degrees").parts[0].work[0](30), .5)

    def test_lists_and_points(self):
        self.assertEqual(len(entry("L = [1, 2, 3]", "y = L x").parts), 3)
        self.assertEqual(entry("L = [1…4]", "(L, L²)").value, [(1, 1), (2, 4), (3, 9), (4, 16)])
        self.assertEqual(entry("[0, 0.5…2]").value, [0, .5, 1, 1.5, 2])
        self.assertEqual(entry("[3…1]").value, [3, 2, 1])
        self.assertEqual(entry("L = [4, 8, 9]", "mean(L) + max(L) + length(L) + L[2]").value, 7 + 9 + 3 + 8)
        self.assertEqual(entry("A = (1, 2)", "B = (5, 4)", "(A + B)/2").value, [(3, 3)])
        self.assertEqual(entry("A = (1, 2)", "B = (4, 6)", "distance(A, B) + A.x").value, 6)
        self.assertEqual(entry("A = (1, 2)", "f(x) = (x, 2x)", "f(3) + A").value, [(4, 8)])
        self.assertEqual(entry("(1,5; 2)", style=GERMAN).value, [(1.5, 2)])
        self.assertEqual(entry("(1, 2)", style=GERMAN).value, [(1, 2)])
        self.assertTrue(entry("[1…100000]").problem)
        self.assertTrue(entry("(1, 2) < 3").problem)

    def test_where_t_goes(self):
        for text, ends in (("(cos t, sin t)", (0, 2 * math.pi)), ("(cos t, sin t) {0<t<1}", (0, 1)), ("(cos t, sin t), 0 ≤ t ≤ π", (0, math.pi)), ("(cos t, sin t), t = 1…2", (1, 2)), ("(t, t²)", (-10, 10)), ("r = 2 sin(3θ)", (0, math.pi)),
                           ("r = 1 + cos(θ)", (0, 2 * math.pi)), ("r = cos(θ/2)", (0, 4 * math.pi)), ("r = θ", (0, 12 * math.pi))):
            with self.subTest(text):
                for a, b in zip(entry(text).ends, ends):
                    self.assertAlmostEqual(a, b)
        self.assertEqual(entry(g.Line("(cos t, sin t)", (0, 3))).ends, (0, 3))

    def test_slopes_are_right(self):
        """Against measuring how steep the curve is."""
        for text in ("x³ − 2x", "sin(x²)", "e^(−x²)", "x ln(x)", "√(x² + 1)", "1/(1 + x²)", "tan(x)", "x^x", "asin(x/9)", "atan(x)", "sinh(x) cosh(x)", "tanh(x)", "|x − 5|", "log(x)", "log₂(x)", "∛x", "x^(1/3)", "sec(x)", "csc(x)", "cot(x)", "2^x",
                     "acosh(x + 1)", "asinh(x)", "atanh(x/9)", "erf(x)", "gamma(x)", "∑(x^n; n=1…4)", "∫(sin(t) x; t=1…x²)", "{x>2: x², x>0: x}", "x mod 7", "acos(x/9)", "max(x, x²)", "x^2.5", "3x%"):
            f, slope = g.curve(text), g.curve(f"d/dx ({text})")
            for x in (.7, 1.3, 2.6):
                with self.subTest(text, x=x):
                    self.assertAlmostEqual(slope(x), (f(x + 1e-5) - f(x - 1e-5)) / 2e-5, 3)

    def test_odd_input(self):
        """Only a problem to show may come out, never anything else, and never late."""
        random.seed(5)
        pieces = list("0123456789xyztabrθe+-*/^()[]{},;:=<>≤π√!%|·×²⁻¹'∫∑~. …") + ["sin(", "f(x)=", "f(", "a=", "d/dx ", "{x>0:", "∫(x;x=0…", "mod", "[1…5]", "(1,2)", "area(", "histogram(", "log_"]
        texts = ["=", "==", "()", "[]", "{}", "{", "}", "(((", ")))", "|", "||", "|||", "f()", "f(x)=", "f(x", "x'", "'", "∫", "∑", "∑()", "d/dx", "[,]", "(,)", "(1,2,3,4)", "[1…]", "{x}", "{:}", "a_", "_", "a.x", ".x", "~", "x~y", "1…2", "\0", "é", "٣x", "x" * 999,
                 "(" * 500, "x+" * 499 + "x", "∑(" * 30, "-" * 999 + "x", "f'" * 50, "9" * 400, "1e999", "2e", "__import__('os')", "x.__class__", "().x", "lambda", "vx", "F", "nan", "inf", "None", "x if x else x", "sin", "sin cos x", "√√√x", "x^^2", "∞", "∞-∞", "[∞…1]"]
        texts += ["".join(random.choice(pieces) for _ in range(random.randint(1, 14))) for _ in range(4000)]
        start = time.monotonic()
        for text in texts:
            g.clock.give(2)
            for one in sheet("f(x) = x² + a", "a = 2", text, "y > " + text, space=len(text) % 5 == 0):
                if one.problem:
                    one.problem.what.format(**one.problem.facts)
                for part in one.parts[:3]:
                    for work in part.work[:2] if part.kind in ("curve", "path", "implicit", "region") else ():
                        work(*[.5] * len(work.letters))
        g.clock.end = math.inf
        self.assertLess(time.monotonic() - start, 60)

    def test_nothing_freezes_it(self):
        double = ["f0(x) = x"] + [f"{chr(97 + i)}₁(x) = {chr(96 + i) + '₁' if i else 'x'}{'(x)' if i else ''} + {chr(96 + i) + '₁(x)' if i else 'x'}" for i in range(24)]
        for lines in (double, ["y = ∑(∑(∑(sin(a b c x); a=1…999); b=1…999); c=1…999)"], ["a = ∑(∑(∑(a b c; a=1…999); b=1…999); c=1…999)"], ["∫(∫(∫(sin(a b c x); a=0…x); b=0…x); c=0…x)"], ["x! ! ! !"], ["9^9^9^9"], ["y = " + "sin(" * 35 + "x" + ")" * 35]):
            with self.subTest(lines[-1]):
                start = time.monotonic()
                g.clock.give(1)
                try:
                    for part in entry(*lines).parts:
                        g.lines(part.work[0], -10, 10, 600, 12)
                except g.Slow:
                    pass
                finally:
                    g.clock.end = math.inf
                self.assertLess(time.monotonic() - start, 3)


class Drawing(unittest.TestCase):
    def test_gaps(self):
        def pieces(text, left=-10, right=10):
            return g.lines(g.curve(text), left, right, 801, 20)
        for text, count in (("x^2", 1), ("1/x", 2), ("floor(x)", 20), ("√x", 1), ("sin(20x)", 1), ("50 sin(20x)", 1), ("x^3", 1), ("tan(x)", 7), ("ln(x)", 1), ("|x|/x", 2), ("√(x²−4)", 2), ("√(-1-x²)", 0), ("x² {1<x<2}", 1), ("1/(x²−4)", 3)):
            with self.subTest(text):
                self.assertEqual(len([line for line in pieces(text) if len(line) > 2]), count)
        self.assertAlmostEqual(pieces("√x")[0][0][0], 0, 4)     # it begins where the curve begins, not at the next pixel
        self.assertAlmostEqual(pieces("x² {1<x<2}")[0][-1][0], 2, 5)
        start = time.monotonic()
        pieces("tan(1000x)*floor(99x)")
        self.assertLess(time.monotonic() - start, 3)

    def test_wild_curves_become_a_band(self):
        self.assertGreater(len(g.wild(g.curve("sin(200x)"), -10, 10, 600, 12)), 500)
        for text in ("sin(3x)", "x²", "1/x", "tan(x)", "floor(x)"):
            self.assertEqual(g.wild(g.curve(text), -10, 10, 600, 12), [])

    def test_where_it_is_zero(self):
        for text, value, count in (("x² + y² = 25", lambda x, y: x * x + y * y - 25, 1), ("y² = x³ − x", lambda x, y: y * y - x ** 3 + x, 2), ("x y = 1", lambda x, y: x * y - 1, 2), ("(x² + y²)² = 8(x² − y²)", lambda x, y: (x * x + y * y) ** 2 - 8 * (x * x - y * y), None)):
            found = g.level(entry(text).parts[0].work[0], -10, 10, -8, 8, 60, 50)
            if count:
                self.assertEqual(len(found), count, text)
            for line in found:
                for x, y in line:
                    self.assertLess(abs(value(x, y)), .5, text)
        for x, y in g.level(entry("y = 1/x + 0 y²").parts[0].work[0], -10, 10, -8, 8, 60, 50)[0]:         # no line where it jumps from one end to the other
            self.assertAlmostEqual(y, 1 / x, 1)

    def test_areas(self):
        def size(text):
            strips = g.region(entry(text).parts[0].work, -10, 10, -10, 10, 100, 400)
            return sum(((b - a) + (d - c)) / 2 * (z - y) for a, b, y, c, d, z in strips)
        self.assertAlmostEqual(size("x² + y² < 9"), 9 * math.pi, 1)
        self.assertAlmostEqual(size("1 < x² + y² < 4"), 3 * math.pi, 1)
        self.assertAlmostEqual(size("y > x²"), 2 * 10 ** 1.5 * 2 / 3, 1)
        self.assertAlmostEqual(entry("∫(x²; x=0…3)").value, 9)
        self.assertAlmostEqual(entry("area(x²; x; x=0…2)").value, 1)
        self.assertAlmostEqual(entry("∫(1/x²; x=1…∞)").value, 1)
        self.assertTrue(entry("∫(1/x; x=0…1)").problem)

    def test_a_moving_point(self):
        for line in g.path(entry("(3cos t, 3sin t)").parts[0].work, 0, 2 * math.pi, lambda x, y: (40 * x, 40 * y)):
            for x, y, _t in line:
                self.assertAlmostEqual(math.hypot(x, y), 3)
        self.assertEqual(len(g.path(entry("(t, 1/t)").parts[0].work, -5, 5, lambda x, y: (40 * x, max(-1e5, min(1e5, 40 * y))))), 2)

    def test_special_points(self):
        f, s = g.curve("x³ − 3x"), g.curve("d/dx (x³ − 3x)")
        for found, right in zip(g.zeros(f, -10, 10), (-math.sqrt(3), 0, math.sqrt(3))):
            self.assertAlmostEqual(found, right)
        self.assertEqual([(g.neat(x), what) for x, what in g.extremes(f, s, -10, 10)], [(-1, "high"), (1, "low")])
        self.assertEqual([g.neat(x) for x in g.zeros(g.curve("(x−1)²"), -10, 10, steep=g.curve("d/dx (x−1)²"))], [1])
        self.assertEqual(g.zeros(g.curve("1/x"), -10, 10), [])
        self.assertEqual(g.zeros(g.curve("x² + 0.0001"), -10, 10), [])
        self.assertEqual(g.zeros(g.curve("floor(x) + 0.5"), -10, 10), [])
        x, y = g.crossing(entry("x²+y²=25").parts[0].work[0], entry("y − x = 1 + 0y²").parts[0].work[0], (2.8, 4.1))
        self.assertAlmostEqual(x, 3)
        self.assertAlmostEqual(y, 4)

    def test_axis(self):
        self.assertEqual(g.ticks(-10, 10, 8), (5.0, [-10.0, -5.0, 0.0, 5.0, 10.0]))
        self.assertEqual(g.ticks(0, 1, 5)[0], .2)
        self.assertLess(len(g.ticks(-1e-9, 1e-9, 9)[1]), 20)


class Fitting(unittest.TestCase):
    def test_known_curves(self):
        """The numbers that the points were made with come back."""
        for kind, work, right in (("line", lambda x: 2 * x - 1, [-1, 2]), ("parabola", lambda x: x * x - 3 * x + 2, [2, -3, 1]), ("cubic", lambda x: x ** 3 - x, [0, -1, 0, 1]), ("fourth", lambda x: x ** 4 / 9 + 1, [1, 0, 0, 0, 1 / 9]),
                                  ("exponential", lambda x: 3 * math.exp(-.4 * x), [3, -.4]), ("power", lambda x: 2 * x ** 1.5, [2, 1.5]), ("logarithm", lambda x: 1 + 2 * math.log(x), [1, 2]), ("sine", lambda x: 2 * math.sin(1.7 * x + 1) + 5, [2, 1.7, 1, 5]),
                                  ("logistic", lambda x: 10 / (1 + 20 * math.exp(-1.1 * x)), [20, 1.1, 10])):
            with self.subTest(kind):
                tree, given, share = g.fit(kind, [(x / 2, work(x / 2)) for x in range(1, 17)])
                self.assertAlmostEqual(share, 1)
                for a, b in zip(given, right):
                    self.assertAlmostEqual(a, b, 4)
                self.assertAlmostEqual(g.Quick(tree, ("x",), g.TOOLS)(2.2), work(2.2), 4)

    def test_against_a_book(self):
        """A line through measured points, as Python's own statistics finds it."""
        import statistics
        xs, ys = [1, 2, 3, 4, 5, 6], [2.1, 3.9, 6.2, 7.8, 9.7, 12.4]
        slope, start = statistics.linear_regression(xs, ys)
        _tree, given, share = g.fit("line", list(zip(xs, ys)))
        self.assertAlmostEqual(given[1], slope)
        self.assertAlmostEqual(given[0], start)
        self.assertAlmostEqual(share, statistics.correlation(xs, ys) ** 2)
        own = entry("y₁ ~ m x₁ + b", lists={"x₁": xs, "y₁": ys})
        self.assertAlmostEqual(own.fit[0]["m"], slope, 6)
        self.assertAlmostEqual(own.fit[1], share, 6)

    def test_what_cannot_be(self):
        for kind, points in (("line", [(1, 2)]), ("line", [(1, 2), (1, 3)]), ("power", [(-1, 2), (2, 3), (3, 4)]), ("logarithm", [(0, 1), (1, 2)]), ("exponential", [(1, 0), (2, 0)]), ("sine", [(1, 1), (2, 2)]), ("parabola", [])):
            with self.subTest(kind), self.assertRaises(g.Problem):
                g.fit(kind, points)


try:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtCore import QLocale, QPoint, Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
except ImportError:
    QApplication = None


@unittest.skipUnless(QApplication, "needs PyQt6")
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
        import vatayana_graphing
        cls.page = vatayana_graphing

    def open(self, *lines, where="en_GB", keep=False):
        QLocale.setDefault(QLocale(where))
        if not keep:
            self.it["settings"]().clear()
        window = self.it["Calculator"]("graphing")
        window.show()
        window.activateWindow()
        self.app.processEvents()
        self.addCleanup(window.close)
        if lines:
            window.page.take({"rows": [line if isinstance(line, dict) else {"kind": "line", "text": line} for line in lines]})
            window.page.past = [json.dumps(window.page.state())]
            self.app.processEvents()
            window.page.plot.grab()
        return window.page

    def whole(self, plot):
        """The finished picture, also of what's worked out beside the window."""
        plot.grab()
        end = time.monotonic() + 60
        while plot.tracer.busy and time.monotonic() < end:
            QTest.qWait(10)
        QTest.qWait(1)
        picture = plot.grab().toImage()
        self.assertFalse(plot.tracer.busy or plot.stale)
        return picture

    def press(self, plot, *spots, keys=Qt.KeyboardModifier.NoModifier):
        """Press at the first place, go to the others, and let go."""
        spots = [plot.place(*spot).toPoint() if isinstance(spot, tuple) else spot for spot in spots]
        QTest.mousePress(plot, Qt.MouseButton.LeftButton, keys, spots[0])
        for spot in spots[1:]:
            QTest.mouseMove(plot, spot)
        QTest.mouseRelease(plot, Qt.MouseButton.LeftButton, keys, spots[-1])
        self.app.processEvents()

    def test_typing(self):
        page = self.open()
        QTest.keyClicks(QApplication.focusWidget(), "y=x^2-pi")
        self.assertEqual(page.rows[0].text.text(), "y=x^2−π")
        QTest.keyClick(QApplication.focusWidget(), Qt.Key.Key_Return)
        QTest.keyClicks(QApplication.focusWidget(), "x_1<=sqrt")
        self.assertEqual(page.rows[1].text.text(), "x₁≤√")
        self.assertEqual(len(page.rows), 2)
        QTest.keyClick(QApplication.focusWidget(), Qt.Key.Key_Up)
        self.assertIs(QApplication.focusWidget(), page.rows[0].text)

    def test_every_kind_is_drawn(self):
        page = self.open("f(x) = x³/5 − 2x", "x² + y² = 9", "y > x + 4", "1 < x² + y² ≤ 4", "r = 2 sin(3θ)", "(cos t, 2 sin t)", "(1, 2), (3, 4)", "x = y²", "sin(100x)", "tan(x)", "∫(f(x); x=0…2)", "area(x; x²; x=0…1)", "polygon((0, 0), (1, 1), (2, 0))",
                         "circle((1, 1), 2)", "line((0, 0), (1, 3))", "segment((0, 0), (1, 3))", "vector((1, 1), (2, 3))", "histogram([1, 2, 2, 3, 9])", "boxplot([1, 2, 2, 3, 9])", "y = [1, 2, 3]x")
        self.assertEqual([(row.text.text(), row.problem.text()) for row in page.rows if row.entry.problem or row.late], [])
        for options in ({}, {"grid": "circles"}, {"grid": "none", "names": ["time", "height"]}, {"step": ["pi", "degrees"]}, {"log": [True, True]}):
            page.plot.options = page.plot.usual() | options
            for row in page.rows:
                page.choose(row)
                self.assertFalse(page.plot.grab().isNull())
        page.plot.options = page.plot.usual()
        for zoom in (.01, 1e-30, 1e30):
            page.plot.zoom(zoom)
            self.assertFalse(page.plot.grab().isNull())
        page.plot.home()
        page.plot.fit()
        self.assertFalse(page.plot.picture().isNull())

    def test_what_is_seen(self):
        """The colour of a curve is where the curve is."""
        page = self.open("x² + y² = 9")
        picture = self.whole(page.plot)
        colour = self.page.tint(0, False)

        def near(x, y):
            at = page.plot.place(x, y).toPoint()
            return any(abs(picture.pixelColor(at + QPoint(i, j)).red() - colour.red()) < 40 and picture.pixelColor(at + QPoint(i, j)).blue() > 180 for i in range(-2, 3) for j in range(-2, 3))
        for turn in range(5, 360, 40):
            self.assertTrue(near(3 * math.cos(math.radians(turn)), 3 * math.sin(math.radians(turn))))
        self.assertFalse(near(1.3, 1.7))

    def test_sliders(self):
        page = self.open("y = a x + b")
        self.assertTrue(page.rows[0].missing.isVisible())
        page.rows[0].missing.click()
        self.assertEqual(sorted(row.text.text() for row in page.rows[1:]), ["a = 1", "b = 1"])
        self.assertFalse(page.rows[0].entry.problem)
        row = page.rows[1]
        name = row.entry.slider
        row.slider.setValue(row.slider.maximum())
        self.assertEqual(row.text.text(), f"{name} = 10")
        row.step_field.setText("0.5")
        row.low_field.setText("−1")
        row.high_field.setText("π")
        row.bounded()
        row.slider.setValue(1)
        self.assertEqual(row.text.text(), f"{name} = −0.5")
        with patch.object(self.page, "setting", return_value="1"):
            row.play.click()
        before = row.text.text()
        QTest.qWait(400)
        self.assertNotEqual(row.text.text(), before)
        row.play.click()
        self.assertFalse(page.beat.isActive())
        with patch.object(self.page, "setting", return_value="0"):              # animations are off: one step at a time
            row.play.click()
        self.assertEqual(page.beat.interval(), 600)
        page.remove(row)
        self.assertFalse(page.beat.isActive())

    def test_sliders_in_german(self):
        page = self.open("a = 1,5", "(a; 2)", where="de_DE")
        self.assertEqual(page.rows[0].entry.value, 1.5)
        page.rows[0].slider.setValue(page.rows[0].slider.value() + 1)
        self.assertEqual(page.rows[0].text.text(), "a = 1,6")
        self.assertEqual(page.rows[1].entry.value, [(1.6, 2)])

    def test_dragging_points(self):
        page = self.open("(1, 2)", "a = 3", "(a, −1)", "(a + 1, 2a)", "P = (−2, −3)")
        plot = page.plot
        self.press(plot, (1, 2), (2, 3), (2, 4))
        self.assertEqual(page.rows[0].text.text(), "(2, 4)")
        self.press(plot, (3, -1), (4, -1), (5, 2))
        self.assertEqual(page.rows[1].text.text(), "a = 5")
        self.assertEqual(page.rows[2].text.text(), "(a, 2)")
        self.press(plot, (-2, -3), (-1, -3))
        self.assertEqual(page.rows[4].text.text(), "P = (−1, −3)")
        self.press(plot, (6, 10), (7, 9))                          # not a point that can be moved: the graph moves
        self.assertEqual(page.rows[3].text.text(), "(a + 1, 2a)")
        self.assertNotEqual(plot.x, 0)

    def test_choosing_and_labels(self):
        page = self.open("x³ − 3x", "x² + y² = 4", "y = 5 − x")
        plot = page.plot
        self.press(plot, (-1, 2))
        self.assertIs(page.current, page.rows[0])
        self.assertEqual([[round(v, 6) for v in mark[:2]] for mark in page.rows[0].marks], [[-1, 2]])
        self.press(plot, (-1, 2))                                 # once more takes it away
        self.assertEqual(page.rows[0].marks, [])
        what = {name for _x, _y, name in plot.special(page.items()[0])}
        self.assertEqual(what, {"zero", "high", "low", "axis", "crossing"} - ({"axis"} if "axis" not in what else set()))
        for x, y, _what in plot.special(page.items()[1]):
            self.assertAlmostEqual(x * x + y * y, 4, 6)
        plot.at, plot.spot = plot.place(1, -2).x(), plot.place(1, -2)
        plot.grab()
        self.assertIn("(1, −2)", plot.accessibleDescription())
        plot.at, plot.spot = 100.0, None
        plot.grab()
        self.assertIn("y₁ =", plot.accessibleDescription())

    def test_box_and_view(self):
        page = self.open("x²")
        plot = page.plot
        page.press("box")
        self.press(plot, (-1, 3), (1, 2), (2, 0))
        for found, right in zip(plot.real_bounds(), (-1, 2, 0, 3)):
            self.assertAlmostEqual(found, right, 1)
        self.assertFalse(plot.boxing)
        page.show_view()
        box = page.box
        for field, text in zip(box.fields, ("−π", "π", "−2", "2")):
            field.setText(text)
        box.use()
        self.assertAlmostEqual(plot.real_bounds()[1], math.pi)
        box.logs[0].setChecked(True)
        self.assertGreater(plot.real_bounds()[0], 0)
        box.names[0].setText("time")
        self.assertEqual(plot.options["names"][0], "time")
        plot.wheel = None
        plot.setFocus()
        for key in (Qt.Key.Key_Left, Qt.Key.Key_Up, Qt.Key.Key_Plus, Qt.Key.Key_Minus, Qt.Key.Key_Home):
            QTest.keyClick(plot, key)
        QTest.keyClick(plot, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
        self.assertIsNotNone(plot.at)

    def test_tables(self):
        page = self.open({"kind": "table", "cells": [["x₁", "y₁"], ["1", "2"], ["2", "4.1"], ["3", "5.9"], ["", ""], ["x", "7"]], "fit": "line"}, "y₁ ~ a x₁ + b", "mean(y₁ {y₁ > 0})", "(x₁, 2x₁)")
        table = page.rows[0]
        self.assertIn("R² = 0.99", table.said.text())
        self.assertEqual(page.rows[1].entry.kind, "fit")
        table.use.click()
        self.assertEqual(page.rows[1].text.text(), "y = " + table.results[0])
        self.assertAlmostEqual(page.rows[1].entry.parts[0].work[0](2), 4, 1)
        for i in range(table.fits.count()):
            table.fits.setCurrentIndex(i)
            page.plot.grab()
            for text in table.results:                               # each can be read back
                self.assertFalse(entry("y = " + text).problem, text)
        QApplication.clipboard().setText("a\tb\n1\t10\n2\t20\n3\t30")
        table.grid.setCurrentCell(0, 0)
        table.paste()
        self.assertEqual(table.lists()["b"][:3], [10, 20, 30])
        table.columns(1)
        table.grid.item(0, 2).setText("a²")
        self.assertEqual([table.cell(r, 2) for r in range(1, 4)], ["1", "4", "9"])
        page.table_of(page.add("line", "x²"))
        self.assertIn("36", [page.rows[-1].cell(r, 1) for r in range(1, 12)])

    def test_undo(self):
        page = self.open("x²")
        page.rows[0].text.setText("x³")
        page.remember()
        page.add("line", "a = 2")
        page.remember()
        page.rows[0].set_colour(4)
        page.undo()
        self.assertEqual(page.rows[0].colour, 0)
        page.undo()
        self.assertEqual([row.text.text() for row in page.rows], ["x³"])
        page.undo()
        self.assertEqual([row.text.text() for row in page.rows], ["x²"])
        page.undo()
        page.redo()
        page.redo()
        self.assertEqual([row.text.text() for row in page.rows], ["x³", "a = 2"])
        page.start_again()
        page.undo()
        self.assertEqual(len(page.rows), 2)

    def test_order_and_copies(self):
        page = self.open("x", "x²", "x³")
        page.shift(page.rows[2], -1)
        page.double(page.rows[0])
        page.remove(page.rows[-1])
        self.assertEqual([row.text.text() for row in page.rows], ["x", "x", "x³"])
        self.assertNotEqual(page.rows[0].colour, page.rows[1].colour)
        page.put("√()", 1)
        self.assertIn("√()", "".join(row.text.text() for row in page.rows))
        for _ in range(100):
            page.add("line", "x")
        self.assertEqual(len(page.rows), self.page.MOST)
        self.assertFalse(page.more.isEnabled())

    def test_files(self):
        page = self.open("a = 2", {"kind": "note", "text": "hello"}, {"kind": "table", "cells": [["x₁", "y₁"], ["1", "2"]], "fit": "", "joined": True}, "(cos t, a sin t)")
        page.rows[3].set_colour("#123456")
        page.plot.options["names"] = ["time", ""]
        page.plot.zoom(.5)
        state = page.state()
        file = self.folder / "one.graph"
        page.write(file, json.dumps(state).encode())
        page.take({})
        page.load(file)
        self.assertEqual(page.state(), json.loads(json.dumps(state)))
        image = self.folder / "one.png"
        self.assertTrue(page.plot.picture().save(str(image)))
        page.copy_picture()
        self.assertFalse(QApplication.clipboard().image().isNull())
        with patch.object(self.page.QMessageBox, "warning") as warned:
            for data in (b"", b"{}", b"[1]", b"\xff\xfe", b'{"what": "graph"' * 9):
                file.write_bytes(data)
                page.load(file)
            page.load(self.folder / "missing")
            page.write(self.folder / "no/such/folder", b"")
        self.assertEqual(warned.call_count, 7)
        for rows in (5, [5], [{}], [{"kind": 5, "text": 7, "colour": -1, "low": "x", "ends": 3, "marks": 4, "wide": []}], [{"kind": "table", "cells": 3}], [{"kind": "table", "cells": [[], [1]]}], [{"kind": "table", "cells": [[None] * 50] * 3}], [{"text": "a=1", "low": 1e999, "ends": [[1, 2], [3]]}]):
            page.take({"rows": rows, "view": {"x": "a", "across": -1, "names": 3, "log": 5, "grid": {}, "step": [1, 2]}, "angle": []})
            page.plot.grab()

    def test_a_file_from_a_stranger(self):
        """Python ends an app for any mistake while it draws. A file could close the calculator that way, with an unsaved graph in it."""
        page, file, wrong = self.open("x²"), self.folder / "theirs.graph", []
        big, table = "1" + "0" * 400, '{"kind": "table", "cells": [["x₁", "y₁"], ["1", "1e308"], ["2", "-1e308"], ["3", "1e308"], ["5", "4"]]'
        with patch.object(sys, "excepthook", lambda kind, what, _where: wrong.append(f"{kind.__name__}: {what}")):
            for rows in (f'{{"kind": "line", "text": "x²", "marks": [[1, {big}], [NaN, 1], [Infinity, 2]]}}', *(f'{table}, "fit": "{kind}"}}' for kind in g.FITS),
                         f'{table}}}, {{"kind": "line", "text": "y₁ ~ a x₁ + b"}}', '{"kind": "line", "text": "(cos t, sin t)", "ends": [-Infinity, Infinity]}',
                         '{"kind": "line", "text": "a = 2", "step": 1e-320}'):
                file.write_text(f'{{"what": "graph", "rows": [{rows}]}}')
                page.load(file)
                self.app.processEvents()
                page.plot.grab()
                if isinstance(page.rows[0], self.page.LineRow) and page.rows[0].entry.slider:
                    page.rows[0].slider.setValue(3)
                with self.subTest(rows[:120]):
                    self.assertEqual(wrong, [])
                wrong.clear()

    def test_kept_until_next_time(self):
        page = self.open("x²", "a = 3")
        page.main.close()
        self.assertEqual([row.text.text() for row in self.open(keep=True).rows], ["x²", "a = 3"])
        self.it["settings"]().clear()
        self.it["settings"]().setValue("curves", json.dumps(["x² − 2", "sin(x)"]))        # from an older version
        self.assertEqual([row.text.text() for row in self.open(keep=True).rows], ["x² − 2", "sin(x)"])
        self.it["settings"]().setValue("graph", "{broken")
        self.assertTrue(self.open(keep=True).rows)

    def test_slow_curves_are_given_up(self):
        page = self.open()
        start = time.monotonic()
        page.rows[0].text.setText("∑(∑(∑(sin(a b c x); a=1…999); b=1…999); c=1…999)")
        page.plot.grab()
        QTest.qWait(50)
        self.assertLess(time.monotonic() - start, 5)
        page.rows[0].explain()
        self.assertTrue(page.rows[0].problem.text())

    def test_quick_enough(self):
        """While it's dragged, each picture has to be ready in time."""
        page = self.open("f(x) = x³/5 − 2x", "f'(x)", "x² + y² = 9", "a = 2", "y > a x + 4", "r = 2 sin(3θ)", "(cos t, 2 sin t)")
        page.main.resize(940, 620)
        page.plot.grab()
        start = time.monotonic()
        for i in range(10):
            page.plot.x += .1
            page.plot.keep_near(True)
            page.plot.grab()
        self.assertLess((time.monotonic() - start) / 10, .15)

    def test_a_heavy_curve_never_blocks_the_window(self):
        """It's followed beside the window. What's drawn in the end is the same as in one go."""
        page = self.open("x² + y² = 4")
        plot, longest = page.plot, []
        page.window().resize(1100, 760)
        self.whole(plot)
        draw = plot.renew

        def timed(*what):
            start = time.thread_time()
            draw(*what)
            longest.append(time.thread_time() - start)
        plot.renew = timed
        page.take({"rows": [{"text": "sin(x² + y²) = cos(x y)"}, {"text": "a = 1"}, {"text": "sin(a x²) > cos(y³)"}]})
        plot.home()
        plot.grab()
        self.assertTrue(plot.tracer.busy)
        self.assertTrue(plot.stale)                                 # the picture before is still there
        picture = self.whole(plot)
        self.assertLess(max(longest), .4)                           # about 0.09 on an ordinary computer; all in one go it would be 1.5
        self.assertFalse(any(row.late for row in page.rows if hasattr(row, "late")))
        plot.jobs = None                                            # now everything in one go
        plot.traces.clear()
        again = plot.picture(1)
        same = sum(picture.pixel(x, y) == again.pixel(x, y) for x in range(12, plot.width() - 12, 3) for y in range(12, plot.height() - 12, 3))
        self.assertGreater(same / len(range(12, plot.width() - 12, 3)) / len(range(12, plot.height() - 12, 3)), .97)

    def test_moving_a_slider_with_a_heavy_curve(self):
        page = self.open("a = 1", "sin(x² + a y²) = cos(x y)")
        plot, seen = page.plot, []
        page.window().resize(1100, 760)
        self.whole(plot)
        draw = plot.renew
        plot.renew = lambda *what: (draw(*what), seen.append(bool(what)))
        for at in range(12):
            page.rows[0].text.setText(f"a = {1 + at / 10}")
            QTest.qWait(120)
        self.assertIn(True, seen)                                   # steps on the way are seen as well
        self.whole(plot)
        self.assertEqual(page.rows[0].entry.value, 2.1)
        self.assertLess(len(plot.traces), 4)                        # nothing piles up
        page.plot.x += 3
        page.plot.changed()
        plot.grab()
        page.window().close()                                       # in the middle of it
        QTest.qWait(200)

    def test_names_for_screen_readers(self):
        page = self.open("a = 2", "(cos t, sin t)", {"kind": "table", "cells": [["x₁", "y₁"]]}, {"kind": "note", "text": ""}, "k x")
        from PyQt6.QtWidgets import QAbstractButton, QComboBox, QLineEdit, QSlider
        for kind in (QAbstractButton, QComboBox, QLineEdit, QSlider):
            for part in page.findChildren(kind):
                if part.isVisible() and not re.match("qt_|QTableCorner", part.objectName() + type(part).__name__):
                    self.assertTrue(part.accessibleName() or part.text() or part.parent().accessibleName(), part)

    def test_menus(self):
        page = self.open("x²", {"kind": "table", "cells": [["x₁", "y₁"], ["1", "2"]]}, {"kind": "note", "text": ""})
        chosen = []
        with patch.object(self.page.QMenu, "exec", lambda menu, *_at: chosen.append([action.text() for action in menu.actions()])):
            for row in list(page.rows):
                row.show_menu()
            page.file_menu()
        self.assertIn("Show its slope", chosen[0])
        self.assertNotIn("Colour", chosen[2])
        self.assertIn("Save as a picture…", chosen[3])


if __name__ == "__main__":
    unittest.main()
