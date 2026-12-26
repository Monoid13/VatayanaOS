#!/usr/bin/python3
"""Run with python3 tools/test-subjects.py. Units, constants and the other subjects of the calculator's Algebra, each compared with a second way."""
import math
import random
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
SHARE = Path(__file__).resolve().parent.parent / "overlay/usr/share/vatayana"
sys.path.insert(0, str(SHARE))
import sympy as s  # noqa: E402

import vatayana_algebra as a  # noqa: E402
import vatayana_change as change  # noqa: E402
import vatayana_matter as matter  # noqa: E402
import vatayana_units as units  # noqa: E402

ENGLISH, GERMAN = a.sums.Style(".", ","), a.sums.Style(",", ".")


def cards(text, title=None, style=ENGLISH, kept=None):
    return [card["text"] for card in a.answers(text, style, kept) if "title" in card and title in (None, card["title"])]


class Table(unittest.TestCase):
    def check(self, table):
        """A question, the title of a card, and what's on it. Several cards with the same title are separated by |"""
        for line in table.strip().split("\n"):
            *text, title, right = line.rsplit("; ", 2)
            with self.subTest(text[0]):
                try:
                    said = " | ".join(cards(text[0], title))
                except a.Problem as problem:
                    said = problem.what
                self.assertEqual(said, right, text[0])

    def refused(self, *texts, why=None):
        for text in texts:
            with self.subTest(text), self.assertRaises(a.Problem) as caught:
                self.fail(f"{text}: {cards(text)}")
            if why:
                self.assertEqual(caught.exception.what, why, text)


UNITS = """
5 km + 300 m; Result; 5.3 km
60 mph in km/h; Result; 96.56064 km/h
√(2 × 9.81 m/s² × 10 m); Result; 14.00714104 m/s
h c / 500 nm in eV; Result; 2.479683969 eV
speed of light in km/h; Speed of light; 1.079252849·10⁹ km/h
5 ft 3 in in cm; Result; 160.02 cm
how many feet are in a mile; Result; 5280 ft
convert 5 miles to km; Result; 8.04672 km
20 °C in °F; Result; 68 °F
98.6 °F in °C; Result; 37 °C
-40 °C in °F; Result; −40 °F
20 °C + 5 °C; Result; 25 °C
30 °C − 20 °C; Result; 10 °C
70 kg × 9.81 m/s²; Result; 686.7 N
10 m / 2 s; Result; 5 m/s
10 N = m × 2 m/s²; Solution; m = 5 kg
E = m c² with m = 2 kg; Solution; E = 1.797510357·10¹⁷ J
1/2 m v² when m = 2 kg and v = 3 m/s; Result; 9 J
F = G × mass of the earth × 70 kg / (radius of the earth)^2; Solution; F = 687.4211605 N
5 GB / 100 Mbit/s; Result; 400 s
1000 kg/m³ × 9.81 m/s² × 5 m in kPa; Result; 49.05 kPa
100 J / (4.18 J/(g °C) × 50 g); Result; 0.4784688995 K
12 V / 4 Ω; Result; 3 A
230 V × 5 A; Result; 1.15 kW
mean of 5 cm, 7 cm and 9 cm; Average; 7 cm
5 km > 3 mi; Is it true?; Yes
F = m a with m = 5 kg, a = 3 m/s²; Solution; F = 15 N
P = 100 W, t = 1 h; Solution; P = 100 W | t = 1 h
P V = n R T with P = 101325 Pa, V = 22.4 L, T = 273.15 K; Solution; n = 0.9993767483 mol
solve P V = n R T for P with n = 1 mol, T = 300 K, V = 2 L; Solution; P = 1.247169393 MPa
v = √(2 g h) with h = 20 m; Solution; v = 19.80570625 m/s
λ = h/(m_e × 10^6 m/s); Solution; λ = 7.273895093·10⁻¹⁰ m
s = 1/2 × 9.81 m/s² × t², s = 20 m; Solution; s = 20 m | t = −2.019275109 s | t = 2.019275109 s
v² = 2 × 9.81 m/s² × 20 m; Solution; v = −19.80908882 m/s | v = 19.80908882 m/s
σ × (5778 K)^4; Result; 63200699.74 W/m²
3 h 20 min; In other units; 3 h 20 min | 12000 s
100 km/h in m/s; Result; 27.77777778 m/s
sin(30°) × 5 N; Result; 2.5 N
Lichtgeschwindigkeit in km/h; Speed of light; 1.079252849·10⁹ km/h
2 weeks in hours; Result; 336 h
5 km + 3 s; Result; These units don't fit together
5 kg in m; Result; These units don't fit together
sin(5 km); Result; These units don't fit together
-300 °C in K; Result; Nothing can be colder than −273.15 °C
5 km / 0 s; Result; You can't divide by zero
"""


class Units(Table):
    def test_known(self):
        self.check(UNITS)

    def test_letters_stay_letters(self):
        """Who types 5m + 3 means the letter m, and so do these."""
        for text in ("5m + 3", "3m = 12", "x = 5 m + 3 s", "2 s + 3 t", "3 a + 2 b", "h = 5 m", "2h", "g + h", "3 min(4, 5)", "5 c", "2 e", "k = 2", "n = 3 t"):
            with self.subTest(text):
                self.assertFalse({"Speed of light", "In other units"} & {card.get("title") for card in a.answers(text)})

    def test_against_the_converters(self):
        """Both parts of the calculator know the same units."""
        random.seed(3)
        for group in ("length", "weight", "volume", "energy", "area", "speed", "time", "power", "pressure", "data"):
            if group not in a.sums.CONVERTERS:
                continue
            table = a.sums.CONVERTERS[group][3]
            known = {sign: unit for sign, unit in table.items() if units.whole_unit(sign)}
            self.assertGreater(len(known), 2, group)
            for _ in range(12):
                one, two = random.sample(sorted(known), 2)
                count = random.randint(1, 999)
                right = float(count * known[one].size / known[two].size)
                here, there = (units.whole_unit(sign)[0] for sign in (one, two))
                self.assertAlmostEqual(float(count * here / there) / right, 1, 9, (one, two))
                said = cards(f"{count} {one} in {two}")[0].removesuffix(f" {two}")
                self.assertAlmostEqual(float(s.N(a.Question("0").read(said))) / right, 1, 8, (count, one, two, said))

    def test_constants_fit_together(self):
        """What physics says about them."""
        value = lambda name: float(units.constant(a.Question("0"), name).subs({base: 1 for base in units.BASES}))          # noqa: E731
        c, h, e, k, eps, mu, me, alpha = map(value, ("speed of light", "planck constant", "elementary charge", "boltzmann constant", "electric constant", "magnetic constant", "electron mass", "fine-structure constant"))
        for near, right in ((mu * eps * c ** 2, 1), (e ** 2 / (2 * eps * h * c), alpha), (alpha ** 2 * me * c / (2 * h), value("rydberg constant")), (h / (2 * math.pi * me * c * alpha), value("bohr radius")),
                            (e * h / (4 * math.pi * me), value("bohr magneton")), (1 / (4 * math.pi * eps), value("coulomb constant")), (value("stefan-boltzmann constant"), 5.670374419e-8), (value("gas constant"), 8.314462618),
                            (value("faraday constant"), 96485.33212), (value("molar volume"), 0.02241396954), (h * c / (k * value("wien constant")), 4.965114231744276), (value("atomic mass constant") * value("avogadro constant"), 1e-3),
                            (value("gravitational constant") * value("mass of the earth"), 3.986004418e14), (value("gravitational constant") * value("mass of the sun"), 1.32712440018e20), (value("gravitational constant") * value("mass of the moon"), 4.9028e12)):
            self.assertAlmostEqual(near / right, 1, 3 if right in (4.9028e12, 3.986004418e14, 1.32712440018e20) else 8, right)
        self.assertEqual(set(units.CONSTANTS), set(units.NAMED))
        self.assertLessEqual(set(units.ALSO.values()), set(units.CONSTANTS))
        for name in (*units.CONSTANTS, *units.ALSO):
            self.assertTrue(cards(name), name)

    def test_kept(self):
        kept = {"m": {"of": [], "is": "5 kg"}, "v": {"of": [], "is": "2 m/s"}}
        self.assertEqual(cards("m v²/2", "Result", kept=kept), ["10 J"])
        said = [card["answer"] for card in a.answers("10 m / 2 s") if "answer" in card]
        self.assertEqual(cards("ans × 3 s", "Result", kept={"ans": {"of": [], "is": said[0]}}), ["15 m"])
        self.assertEqual(cards("5,5 km + 300 m", "Result", GERMAN), ["5,8 km"])
        self.assertEqual(cards("1.500 kg × 9,81 m/s²", "Result", GERMAN), ["14,715 kN"])

    def test_random_sums(self):
        """Sums of lengths, times and masses, compared with plain numbers."""
        random.seed(8)
        size = {"km": 1000, "m": 1, "cm": .01, "mi": 1609.344, "ft": .3048}
        time = {"h": 3600, "min": 60, "s": 1}
        for _ in range(60):
            one, two = random.choices(sorted(size), k=2)
            by = random.choice(sorted(time))
            p, q, t = random.randint(1, 99), random.randint(1, 99), random.randint(1, 60)
            text = f"({p} {one} + {q} {two}) / {t} {by} in m/s"
            said = cards(text)[0].removesuffix(" m/s")
            self.assertAlmostEqual(float(s.N(a.Question("0").read(said))) / ((p * size[one] + q * size[two]) / (t * time[by])), 1, 8, text)


class Change(Table):
    """Differential equations, recurrences and sequences."""

    def test_known(self):
        self.check("""
y'' + 2y' + y = 0, y(0) = 1, y'(0) = 0; Solution; y = (x + 1)·e^(−x)
dy/dt = 0.5 y, y(0) = 100; Solution; y = 100e^(t/2)
y' = y(1 − y), y(0) = 1/2; Solution; y = (e^x)/(e^x + 1)
d²y/dx² + 4y = 0, y(0) = 0, y'(0) = 2; Solution; y = sin(2x)
y' + y/x = x²; Solution; y = (C₁ + x⁴/4)/x
x' = y, y' = −x, x(0) = 1, y(0) = 0; Solution; x = cos(t) | y = −sin(t)
y' = x² + y², y(0) = 1; Note; It grows without end near x ≈ 0.96981
a(n) = 2a(n−1) + 1, a(0) = 1; First terms; 1,  3,  7,  15,  31,  63,  127,  255,  511,  1023, …
a(n) = 2a(n−1) + 1, a(0) = 1; Without the ones before; a(n) = 2^(n + 1) − 1
a_n = a_{n-1} + a_{n-2}, a_0 = 0, a_1 = 1; First terms; 0,  1,  1,  2,  3,  5,  8,  13,  21,  34, …
a(n+1) = a(n)/2 + 3, a(1) = 10; Far away; lim n→∞ a(n) = 6
3, 7, 11, 15, …; Rule; a(n) = 4n − 1
next term of 2, 6, 18; Next ones; 54, 162, 486, 1458, 4374
next term of 2, 6, 18; Rule; a(n) = 2·3^(n − 1)
20th term of 3, 7, 11; The one you asked for; a₂₀ = 79
1, 4, 9, 16, …; Rule; a(n) = n²
1, 1, 2, 3, 5, 8, 13, …; Next ones; 21, 34, 55, 89, 144
2, 3, 5, 7, 11, …; Next ones; 13, 17, 19, 23, 29
8, 4, 2, 1, …; Sum of all of them; 16
first 5 terms of n² + 1; First terms; 2, 5, 10, 17, 26
does ∑ 1/n converge; Does it have a sum?; No
does ∑ 1/n² converge; Sum; π²/6
radius of convergence of n x^n / 3^n; Radius of convergence; 3
radius of convergence of x^n/n!; Radius of convergence; ∞""")
        self.refused("1, 5, 2, 9, …", why="No rule was found that fits all of them")
        self.refused("a(n) = 2a(n−1)", why="Say where it starts, for example: a(0) = 1")

    def test_followed(self):
        """Step by step gives what the formula gives, and stops where the curve does."""
        for slope, right, end in ((lambda x, y: [y[0]], math.exp, 5), (lambda x, y: [y[1], -y[0]], math.cos, 10), (lambda x, y: [-2 * x * y[0]], lambda x: math.exp(-x * x), 4)):
            for x, y in change.follow(slope, 0.0, [1.0, 0.0][:len(slope(0, [1, 1]))], end)[::40]:
                self.assertAlmostEqual(y[0], right(x), 8)
        for slope, end in ((lambda x, y: [y[0] ** 2], 1), (lambda x, y: [1 + y[0] ** 2], math.pi / 4), (lambda x, y: [x * x + y[0] ** 2], .9698106539)):
            self.assertAlmostEqual(change.follow(slope, 0.0, [1.0], 10)[-1][0], end, 3)

    def test_recurrences(self):
        """The formula, compared with going on one by one."""
        random.seed(3)
        for _ in range(12):
            p, q, r, start = random.randint(1, 4), random.randint(-3, 3), random.randint(-4, 4), random.randint(-3, 5)
            values = [start, start + 1]
            while len(values) < 12:
                values.append(p * values[-1] + q * values[-2] + r)
            text = f"a(n) = {p}a(n−1) + ({q})a(n−2) + ({r}), a(0) = {start}, a(1) = {start + 1}"
            self.assertEqual(cards(text, "First terms")[0].replace("−", "-"), ",  ".join(map(str, values[:10])) + ", …", text)
            for rule in cards(text, "Without the ones before"):
                n = s.Symbol("n", integer=True, nonnegative=True)
                question = a.Question("0")
                question.known["n"] = n
                e = question.read(rule.partition("=")[2])
                for at in range(2, 12):
                    self.assertAlmostEqual(complex(s.N(e.subs(n, at), 30)), values[at], 5, (text, rule))


class Tests(Table):
    def test_known(self):
        self.check("""
t-test mean = 52, μ = 50, s = 5, n = 30; t value; 2.1908902
z-test mean = 52, μ = 50, σ = 5, n = 30; p value; 0.0284597
z-test mean = 52, μ = 50, σ = 5, n = 30; Significant at 5%?; Yes
t-test mean = 51, μ = 50, s = 5, n = 30; Significant at 5%?; No
chi-square test [[10, 20], [30, 40]]; χ² value; 50/63  ≈ 0.793650793650794
χ² test [18, 22, 30, 30]; χ² value; 108/25 = 4.32
χ² test [30, 70], [1/4, 3/4]; χ² value; 4/3  ≈ 1.33333333333333
proportion test 55 of 100, 50%; z value; 1
proportion test 55 of 100 and 45 of 120; p value; 0.00944068
confidence 55 of 100, 95%; The true share is between; 45.2446% and 64.3855%
confidence [5, 6, 7], 95%; The true average is between; 3.5158623 and 8.4841377
paired t-test [5, 6, 7, 9], [6, 7, 9, 9]; Average difference; −1
correlation test [1, 2, 3], [2, 4, 6]; p value; 0""")
        self.refused("t-test mean = 52, n = 30", "chi-square test [[0, 0], [1, 2]]", "proportion test 5 of 3", "z-test mean = 1, μ = 0, σ = 0, n = 3", "anova [1, 1], [1, 1]")

    def test_against_curves(self):
        """The p values, compared with the area below the curve, added up in small pieces."""
        random.seed(2)

        def area(f, start, end, steps=4000):
            h = (end - start) / steps
            return h / 3 * sum((1 if at in (0, steps) else 4 if at % 2 else 2) * f(start + at * h) for at in range(steps + 1))

        def t_tail(t, free):
            size = math.exp(math.lgamma((free + 1) / 2) - math.lgamma(free / 2)) / math.sqrt(free * math.pi)
            return 1 - 2 * area(lambda x: size * (1 + x * x / free) ** (-(free + 1) / 2), 0, abs(t))

        def f_tail(f, one, two):                                # with x² in the place of x, so that it's smooth at 0
            size = math.exp(math.lgamma((one + two) / 2) - math.lgamma(one / 2) - math.lgamma(two / 2)) * (one / two) ** (one / 2)
            return 1 - area(lambda x: 2 * size * x ** (one - 1) * (1 + one * x * x / two) ** (-(one + two) / 2), 0, math.sqrt(f))
        for _ in range(6):
            groups = [[random.randint(1, 30) for _ in range(random.randint(4, 8))] for _ in range(3)]
            one, two, three = groups
            mean = lambda row: sum(row) / len(row)                  # noqa: E731
            spread = lambda row: sum((v - mean(row)) ** 2 for v in row) / (len(row) - 1)                    # noqa: E731
            t = (mean(one) - 12) / math.sqrt(spread(one) / len(one))
            self.assertAlmostEqual(float(cards(f"ttest {one}, 12", "p value")[0].replace("E−", "e-")), t_tail(t, len(one) - 1), 5)
            p, q = spread(one) / len(one), spread(two) / len(two)
            free = (p + q) ** 2 / (p * p / (len(one) - 1) + q * q / (len(two) - 1))
            self.assertAlmostEqual(float(cards(f"ttest {one}, {two}", "p value")[0].replace("E−", "e-")), t_tail((mean(one) - mean(two)) / math.sqrt(p + q), free), 5)
            everyone = one + two + three
            among = sum(len(row) * (mean(row) - mean(everyone)) ** 2 for row in groups) / 2
            inside = sum(spread(row) * (len(row) - 1) for row in groups) / (len(everyone) - 3)
            self.assertAlmostEqual(float(cards(f"anova {one}, {two}, {three}", "p value")[0].replace("E−", "e-")), f_tail(among / inside, 2, len(everyone) - 3), 5)


class Shapes(Table):
    def test_known(self):
        self.check("""
distance between (1, 2) and (4, 6); Distance; 5
distance between (1, 2) and (4, 6); Middle; (5/2, 4)
distance between (1, 2, 3) and (4, 6, 3); Distance; 5
distance from (1, 2) to line y = 2x + 1; Distance; √(5)/5  ≈ 0.447213595499958
distance from (1, 2, 3) to the plane x + 2y + 2z = 5; Distance; 2
line through (1, 2) and (3, 8); Line; y = 3x − 1
slope of the line through (1, 2) and (3, 8); Slope; 3
line through (2, 1) and (2, 5); Line; x = 2
plane through (1, 0, 0), (0, 1, 0) and (0, 0, 1); Plane; x + y + z = 1
circle through (0, 0), (4, 0) and (0, 3); Circle; (x − 2)² + (y − 3/2)² = 25/4
area of triangle with vertices (0, 0), (4, 0), (0, 3); Area; 6
polygon (0, 0), (4, 0), (4, 3), (0, 3); Area; 12
triangle 3, 4, 5; Angle; A ≈ 36.86989765° | B ≈ 53.13010235° | C = 90°
triangle a = 6, A = 30°, B = 45°; Side; b = 6√(2)  ≈ 8.48528137423857 | c = 3√(2) + 3√(6)  ≈ 11.5911099154688
triangle a = 6, b = 8, A = 30°; Triangle; 1 | 2
right triangle with hypotenuse 13 and leg 5; Side; b = 12
area of a triangle with base 5 and height 3; Area; 15/2 = 7.5
area of a circle with radius 5; Area; 25π  ≈ 78.5398163397448
circle r = 5 cm; Area; 25π cm²  ≈ 78.53981634 cm²
circumference of a circle with diameter 10; Way around; 10π  ≈ 31.4159265358979
volume of a cone; Volume; π·h·r²/3
box 2 by 3 by 4 cm; Volume; 24 cm³
rectangle 3 m by 40 cm; Area; 1.2 m²
regular hexagon with side 2; Angle at each corner; 120°
square root of 16; Result; 4
Kreis mit Radius 5; Area; 25π  ≈ 78.5398163397448
Fläche eines Dreiecks mit Seiten 3, 4 und 5; Area; 6
triángulo rectángulo con catetos 3 y 4; Side; c = 5
cercle de rayon 5; Way around; 10π  ≈ 31.4159265358979
半径为5的圆的面积; Area; 25π  ≈ 78.5398163397448
distancia entre (1, 2) y (4, 6); Distance; 5""")
        self.refused("triangle a = 1, b = 2, c = 4", "triangle a = 3, b = 8, A = 40°", "triangle A = 100°, B = 90°, c = 2", "triangle a = −3, b = 4, c = 5", why="There's no such triangle")
        self.refused("circle radius 0", "circle radius −2", "circle with radius 5 and 7", "box 2 cm by 3 by 4 m", "plane through (0, 0, 0), (1, 1, 1), (2, 2, 2)", "circle through (0, 0), (1, 1), (2, 2)", "line through (1, 1) and (1, 1)", "distance between (1, 2) and (1, 2, 3)")
        self.assertEqual(cards("Abstand zwischen (1,5; 2) und (4; 6)", "Middle", GERMAN), ["(11/4; 4)"])

    def test_triangles(self):
        """Random triangles, given in four ways, compared with plain numbers."""
        random.seed(5)
        for _ in range(12):
            a_, b_, c_ = (random.randint(5, 20) for _ in range(3))
            if a_ + b_ <= c_ or a_ + c_ <= b_ or b_ + c_ <= a_:
                continue
            turns = [math.degrees(math.acos((p * p + q * q - w * w) / (2 * p * q))) for p, q, w in ((b_, c_, a_), (a_, c_, b_), (a_, b_, c_))]
            area = a_ * b_ * math.sin(math.radians(turns[2])) / 2
            for text in (f"a = {a_}, b = {b_}, c = {c_}", f"a = {a_}, b = {b_}, C = {turns[2]}°", f"a = {a_}, B = {turns[1]}°, C = {turns[2]}°", f"a = {a_}, b = {b_}, A = {turns[0]}°"):
                near = [float(s.N(a.Question("0").read(text_.rpartition("≈")[2]))) for text_ in cards("triangle " + text, "Area")]
                self.assertTrue(any(abs(one / area - 1) < 1e-6 for one in near), (text, near, area))


class Matter(Table):
    def test_known(self):
        self.check("""
molar mass of H2O; Molar mass; 18.015 g/mol
molar mass of Ca(OH)2; Molar mass; 74.092 g/mol
molar mass of glucose; Molar mass; 180.156 g/mol
molar mass of CuSO4·5H2O; Molar mass; 249.677 g/mol
element Fe; Atomic number; 26
H2 + O2 -> H2O; Balanced; 2 H₂ + O₂ → 2 H₂O
balance C3H8 + O2 -> CO2 + H2O; Balanced; C₃H₈ + 5 O₂ → 3 CO₂ + 4 H₂O
KMnO4 + HCl = KCl + MnCl2 + H2O + Cl2; Balanced; 2 KMnO₄ + 16 HCl → 2 KCl + 2 MnCl₂ + 8 H₂O + 5 Cl₂
Fe2O3 + CO -> Fe + CO2; Balanced; Fe₂O₃ + 3 CO → 2 Fe + 3 CO₂
18.015 g of H2O in mol; Amount; 1 mol
2 mol NaCl in g; Mass; 116.87954 g
pH of 0.01 mol/L; pH; 2
pH of 0.1 M, Ka = 1.8E-5; pH; 2.8753
pH of 0.01 M NaOH; pH; 12
pH of 1E-9 mol/L; pH; 6.9978
pH 3; Acid (H⁺); 0.001 mol/L""")
        self.refused("Na + Cl2 -> KCl", "H2O -> H2", why="This can't be balanced")
        self.assertEqual(cards("I1 + I2 = I3", "Balanced") + cards("V = 5 × 3", "Balanced"), [])

    def test_elements(self):
        """All 118, one after the other, and only a few are lighter than the one before."""
        self.assertEqual([at for at, _weight in matter.ELEMENTS.values()], list(range(1, 119)))
        self.assertLessEqual(set(matter.NAMES.values()) - set(matter.ELEMENTS), {"H2O", "NaCl", "CO2", "NH3", "CH4", "C6H12O6", "C2H5OH", "H2SO4", "HCl", "C8H10N4O2"})
        weights = [float(weight) for _at, weight in matter.ELEMENTS.values()]
        self.assertTrue(all(two / one > .97 for one, two in zip(weights, weights[1:])))
        self.assertEqual([name for name, one, two in zip(matter.ELEMENTS, weights, weights[1:]) if two < one and one < 210], ["Ar", "Co", "Te"])


class Everyday(Table):
    def test_known(self):
        self.check("""
loan 200000 at 5% for 30 years; Monthly payment; 1073.64
loan 1200 at 0% for 12 months; Monthly payment; 100
invest 1000 at 5% for 10 years; Afterwards; 1628.89
invest 1000 at 5% for 10 years monthly; Afterwards; 1647.01
present value of 1000 in 10 years at 5%; Worth today; 613.91
npv 10%, −1000, 300, 400, 500; Worth today; −21.04
irr −1000, 300, 400, 500; Interest in one year; 8.896339%
days between 1 March 2024 and 5 May 2025; Days; 430
days between 2024-01-01 and 2025-01-01; Days; 366
90 days after 1 January 2025; Date; 2025-04-01
1 month after 31 January 2024; Date; 2024-02-29
is 2100 a leap year; Is it a leap year?; No
255 in binary; Binary number; 11111111
0xff; Decimal number; 255
1010 binary to decimal; Decimal number; 10
is 2000 a leap year; Is it a leap year?; Yes
week number of 5 May 2025; Calendar week; 19
Tage zwischen 1. März 2024 und 5. Mai 2025; Days; 430
días entre 1 de marzo de 2024 y 5 de mayo de 2025; Days; 430
jours entre le 1 mars 2024 et le 5 mai 2025; Days; 430
2024年3月1日和2025年5月5日之间有多少天; Days; 430""")
        self.refused("31 February 2024 + 3 days", "days between 29 February 2023 and 1 March 2023", why="There's no such date")
        self.refused("days between 3/4/2025 and 5/6/2025", "npv 10%")
        self.assertEqual(cards("Kredit über 200.000 bei 4,5% für 30 Jahre", "Monthly payment", GERMAN), ["1013,37"])

    def test_loans(self):
        """Paid back month by month, nothing is left at the end."""
        random.seed(6)
        for _ in range(20):
            much, rate, years = random.randint(1000, 500000), random.randint(1, 120) / 10, random.randint(1, 40)
            each = float(cards(f"loan {much} at {rate}% for {years} years", "Monthly payment")[0])
            left = much
            for _month in range(12 * years):
                left = left * (1 + rate / 1200) - each
            self.assertLess(abs(left), .0051 * ((1 + rate / 1200) ** (12 * years) - 1) / (rate / 1200))
            extra = random.randint(1, 900)
            left = much
            for _month in range(12 * years):
                left = left * (1 + rate / 1200) + extra
            self.assertAlmostEqual(float(cards(f"invest {much} at {rate}% for {years} years monthly plus {extra} per month", "Afterwards")[0]) / left, 1, 7)


class Whole(unittest.TestCase):
    def test_nothing_twice(self):
        """Work is put together from several parts. None of them may hide a method of another."""
        seen = {}
        for part in a.Work.__mro__[:-1]:
            for name in vars(part):
                if not name.startswith("__"):
                    self.assertNotIn(name, seen, (part, seen.get(name)))
                    seen[name] = part


if __name__ == "__main__":
    unittest.main()
