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


if __name__ == "__main__":
    unittest.main()
