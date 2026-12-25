"""Run with python3 tools/test-calculator.py. Does the calculator work things out right, and does it stand up to anything typed or downloaded?"""
import datetime
import http.server
import os
import sys
import tempfile
import threading
import time
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True              # everything in overlay/ ends up in the ISO
OVERLAY = Path(__file__).resolve().parents[1] / "overlay"
sys.path.insert(0, str(OVERLAY / "usr/share/vatayana"))
import vatayana_calculator as c  # noqa: E402

ENGLISH, GERMAN, FRENCH, SPANISH = c.Style(".", ","), c.Style(",", "."), c.Style(",", "\u202f"), c.Style(",", ".", 5)
day = datetime.date


class Sums(unittest.TestCase):
    def gives(self, cases, **how):
        for text, answer in cases.items():
            with self.subTest(text):
                self.assertEqual(c.show(c.evaluate(text, **how)), answer)

    def fails(self, cases, **how):
        for text, what in cases.items():
            with self.subTest(text[:40]), self.assertRaises(c.Problem) as found:
                c.evaluate(text, **how)
            self.assertIn(what, found.exception.what)

    def test_arithmetic(self):
        self.gives({"0.1+0.2": "0.3", "1.1*3": "3.3", "1/3*3": "1", "1/3*3-1": "0", "2/3+1/3": "1", "7-10": "−3", "1-0.9": "0.1", "0.1*3-0.3": "0",
                    "1/7": "0.14285714285714285714285714285714", "1e50+1-1e50": "1", "1e40": "1E+40", "12345678*1000": "12,345,678,000",
                    "0.00000000001": "0.00000000001", "1/3e10": "3.3333333333333333333333333333333E−11", "-0": "0", "1.5E+3": "1,500", "2e−3": "0.002",
                    "99999999999999999999999999999999": "99,999,999,999,999,999,999,999,999,999,999", "1e9999": "1E+9999"})

    def test_what_goes_first(self):
        self.gives({"2+3*4": "14", "(2+3)*4": "20", "2^3^2": "512", "-2^2": "−4", "(-2)^2": "4", "2^-1": "0.5", "8/4/2": "1", "2*-3": "−6", "10-4-3": "3",
                    "2+3×4−6÷2": "11", "2(3+4)": "14", "(1+1)(2+2)": "8", "2π": "6.283185307179586476925286766559", "3!^2": "36", "-3!": "−6", "2^3!": "64",
                    "5²": "25", "2⁻¹": "0.5", "√9²": "9", "√9+7": "10", "2√9": "6", "6/2(1+2)": "9", "10 mod 4+1": "3", "((((3))))": "3", "2(3+4": "14"})

    def test_per_cent(self):
        self.gives({"200+10%": "220", "200-10%": "180", "200*10%": "20", "200/10%": "2,000", "50%": "0.5", "100+10%+10%": "121", "100+(10%)": "110",
                    "100+2*10%": "100.2"})

    def test_functions(self):
        self.gives({"sin(30)": "0.5", "sin 30": "0.5", "cos(60)": "0.5", "tan(45)": "1", "cos(90)": "0", "sin(180)": "0", "sin(-30)": "−0.5", "sin(750)": "0.5",
                    "asin(0.5)": "30", "sin⁻¹(1)": "90", "cos⁻¹(-1)": "180", "atan(1)": "45", "sec(60)": "2", "csc(30)": "2", "cot(45)": "1",
                    "√2^2": "2", "√2^2-2": "0", "27^(1/3)": "3", "(-8)^(1/3)": "−2", "∛-27": "−3", "4^0.5": "2", "0^0": "1", "5!": "120", "0!": "1",
                    "ln(e)": "1", "ln(e^5)": "5", "log(1000)": "3", "log2(8)": "3", "log₂(1024)": "10", "exp(0)": "1", "e": "2.7182818284590452353602874713527",
                    "sinh(1)": "1.1752011936438014568823818505956", "tanh(9999)": "1", "atanh(0.5)": "0.54930614433405484569762261846126",
                    "asinh(sinh(2))": "2", "acosh(cosh(2))": "2", "floor(-1.5)": "−2", "ceil(1.2)": "2", "round(2.5)": "3", "floor(1/3*3)": "1",
                    "abs(-3)": "3", "|−5|+1": "6", "10 mod 3": "1", "-7 mod 3": "2", "7 mod -3": "−2", "1 mod (1/3)": "0", "5.5 mod 2": "1.5"})
        self.gives({"sin(π)": "0", "sin(π/6)": "0.5", "cos(2π)": "1", "tan(π/4)": "1", "atan(1)*4-π": "0", "sin(1)": "0.8414709848078965066525023216303"}, angle="radians")
        self.gives({"sin(100)": "1", "asin(1)": "100"}, angle="gradians")

    def test_errors(self):
        self.fails({"1/0": "divide by zero", "5 mod 0": "divide by zero", "0^-1": "divide by zero", "√-1": "no answer", "ln(0)": "no answer",
                    "tan(90)": "no answer", "asin(2)": "no answer", "(-8)^0.5": "no answer", "0.5!": "whole number", "(-1)!": "whole number",
                    "1+": "finished", "": "finished", "sin": "finished", "()": "finished", "2E": "finished", "*3": "finished", "1)": "too many", "(1]+2)": "too many",
                    "1.2.3": "isn't a number", "2 3": "between two", "hello": "doesn't know", "2$": "doesn't know", "1e9999*10": "too big"})

    def test_nothing_freezes_it(self):
        cases = {"9^9^9^9": "too big", "10^10^10": "too big", "3249!": "whole number", "3248!!": "whole number", "1e99999999999": "too big", "9" * 600: "too long",
                 "(" * 300: "too long", "-" * 300 + "1": "too long", "√" * 300 + "4": "too long", "sin " * 120 + "4": "too long", "exp(exp(exp(99)))": "too big",
                 "sin(1e300)": "too big", "2^" * 200 + "2": "too long", "π" * 501: "too long"}
        start = time.monotonic()
        self.fails(cases)
        for text in ("3248!+" * 60 + "1", "1+" * 249 + "1", "1.000001^1e9", "5" + "%" * 400, "sin(1)^cos(1)+" * 30 + "1", "1/3^9999"):
            try:
                c.evaluate(text)
            except c.Problem:
                pass
        self.assertLess(time.monotonic() - start, 8)

    def test_programs_are_only_text(self):
        for text in ("__import__('os').system('touch /tmp/x')", "exec('1')", "open('/etc/passwd')", "().__class__", "lambda: 1", "1;2", "a=1", "$(ls)", "`ls`",
                     "{0}", "1 if 1 else 2", "\0", "\n", "🙂", "x", "0x10", "1_000", "nan", "inf", "Infinity", "-∞"):
            with self.subTest(text), self.assertRaises(c.Problem):
                c.evaluate(text)
        source = (OVERLAY / "usr/share/vatayana/vatayana_calculator.py").read_text() + (OVERLAY / "usr/bin/vatayana-calculator").read_text()
        self.assertNotRegex(source, r"(?<![.\w])(eval|exec|compile|__import__)\(")

    def test_numbers_of_every_language(self):
        for text, style, value in (("1,234.5", ENGLISH, "1234.5"), ("1.234,5", GERMAN, "1234.5"), ("1.234,5", ENGLISH, "1234.5"), ("1,234", ENGLISH, "1234"),
                                   ("1,234", GERMAN, "1.234"), ("1.234", GERMAN, "1234"), ("1.234", ENGLISH, "1.234"), ("1.5", GERMAN, "1.5"), ("0.125", GERMAN, "0.125"),
                                   ("1 234,5", FRENCH, "1234.5"), ("1\u202f234", FRENCH, "1234"), ("1.234.567", SPANISH, "1234567"), ("1'234.5", ENGLISH, "1234.5"),
                                   ("１２３", ENGLISH, "123"), ("٣٫٥", ENGLISH, "3.5"), (".5", ENGLISH, "0.5"), ("5.", ENGLISH, "5"), ("1,5E+3", GERMAN, "1500")):
            with self.subTest(text, style=style):
                self.assertEqual(c.evaluate(text, style), Decimal(value))
        for text in ("1,23,4", "1.234,5.6", "12.34.56", "1,,2"):
            with self.subTest(text), self.assertRaises(c.Problem):
                c.evaluate(text)
        self.assertEqual(c.show(Decimal("-1234567.25"), GERMAN), "−1.234.567,25")
        self.assertEqual(c.show(Decimal("1234.5"), SPANISH), "1234,5")
        self.assertEqual(c.show(Decimal("12345"), SPANISH), "12.345")
        self.assertEqual(c.show(Decimal("1234.5"), powers=True), "1.2345E+3")
        self.assertEqual(c.evaluate("９＋１＊２"), 11)

    def test_a_shown_result_stays_exact(self):
        third = c.evaluate("1/3")
        self.assertEqual(c.show(c.evaluate(c.show(third) + "*3", known={c.read_number(c.show(third)): third})), "1")


class StandardTests(unittest.TestCase):
    def test_as_in_windows(self):
        for keys, line, text in (("5 + 3 =", "5 + 3 =", "8"), ("5 + 3 = = =", "11 + 3 =", "14"), ("2 + 3 × 4 =", "5 × 4 =", "20"), ("1 0 0 + 1 0 % =", "100 + 10 =", "110"),
                                 ("1 0 0 − 1 0 % =", "100 − 10 =", "90"), ("2 0 0 × 1 0 % =", "200 × 0.1 =", "20"), ("5 0 %", "0.5", "0.5"), ("5 + =", "5 + 5 =", "10"),
                                 ("5 + × 3 =", "5 × 3 =", "15"), ("9 √ + 9 √ =", "3 + √(9) =", "6"), ("5 ² ²", "((5)²)²", "625"), ("4 1/x", "1/(4)", "0.25"),
                                 ("1 . 5 ± ⌫ 2", "", "−1.2"), (". 5", "", "0.5"), ("1 . . 0 0", "", "1.00"), ("0 0 7", "", "7"), ("5 + 3 CE 4 =", "5 + 4 =", "9"),
                                 ("1 2 3 C", "", "0"), ("5 + 3 = ±", "−(8)", "−8"), ("5 + 3 = 2", "", "2"), ("5 + 3 = × 2 =", "8 × 2 =", "16"), ("5 + 3 = 2 =", "2 + 3 =", "5"),
                                 ("5 + 3 = CE 2 =", "2 + 3 =", "5"), ("5 + 3 = C 2 =", "2 =", "2"), ("0 . ± 0 5", "", "−0.05"), ("0 . ± ⌫", "", "0"), ("1 ÷ 3 × 3 =", "0.3333333333333333 × 3 =", "1"),
                                 ("1 2 3 4 5 6 7", "", "1,234,567"), ("5 =", "5 =", "5"), ("0 . 1 + 0 . 2 =", "0.1 + 0.2 =", "0.3"), ("5 ⌫ ⌫ ⌫", "", "0"), ("0 ±", "", "0")):
            with self.subTest(keys):
                it = c.Standard()
                for key in keys.split():
                    it.press(key)
                self.assertEqual((it.line.strip(), it.text), (line, text))

    def test_errors_and_after(self):
        it = c.Standard()
        for key in "1÷0=":
            it.press(key)
        self.assertIn("divide by zero", it.problem.what)
        it.press("+")
        self.assertTrue(it.problem)
        it.press("7")
        self.assertEqual((it.problem, it.text), (None, "7"))
        for key in ("±", "√"):
            it.press(key)
        self.assertIn("no answer", it.problem.what)

    def test_long_numbers_and_the_list(self):
        it = c.Standard(GERMAN)
        for key in "1" * 30:
            it.press(key)
        self.assertEqual(it.text, "1.111.111.111.111.111")
        small = c.Standard()
        for key in "0." + "3" * 30:
            small.press(key)
        self.assertEqual(small.text, "0.3333333333333333")
        for _ in range(30):
            it.press("×")
            it.press("9")
            it.press("=")
        self.assertIn("E+", it.text)
        self.assertEqual(len(it.history), 30)
        for _ in range(20):
            it.press("²")
        self.assertIn("too big", it.problem.what)


class ProgrammerTests(unittest.TestCase):
    def test_sums(self):
        for text, base, bits, value in (("FF AND 0F", 16, 64, 15), ("F0 OR 0F", 16, 64, 255), ("FF XOR 0F", 16, 64, 240), ("NOT 0", 10, 64, -1), ("1 NAND 1", 10, 8, -2), ("0 NOR 0", 10, 8, -1),
                                        ("127+1", 10, 8, -128), ("-128", 10, 8, -128), ("-128-1", 10, 8, 127), ("32767+1", 10, 16, -32768), ("2147483647+1", 10, 32, -2147483648),
                                        ("9223372036854775807+1", 10, 64, -2**63), ("80", 16, 8, -128), ("FFFFFFFFFFFFFFFF", 16, 64, -1), ("1 LSH 63", 10, 64, -2**63), ("1<<64", 10, 64, 0),
                                        ("1<<99999999999", 10, 64, 0), ("-8 RSH 1", 10, 64, -4), ("-8>>999", 10, 64, -1), ("-1 URSH 1", 10, 8, 127), ("80 ROL 1", 16, 8, 1), ("1 ROR 1", 16, 8, -128),
                                        ("1 ROL 9", 10, 8, 2), ("7/-2", 10, 64, -3), ("-7 mod 3", 10, 64, -1), ("7%3", 10, 64, 1), ("-128/-1", 10, 8, -128), ("2+3*4", 10, 64, 14), ("(2+3)*4", 10, 64, 20),
                                        ("1 OR 2 AND 2", 10, 64, 3), ("1+1 LSH 2", 10, 64, 8), ("1111 0000", 2, 64, 240), ("0x1F + 1", 10, 64, 32), ("add", 16, 64, 0xadd), ("777", 8, 64, 511), ("1.234", 10, 64, 1234)):
            with self.subTest(text, bits=bits):
                self.assertEqual(c.Programmer(text, base, bits, GERMAN).value(), value)

    def test_bad_input(self):
        start = time.monotonic()
        for text, base, bits in (("9", 8, 64), ("2", 2, 64), ("G", 16, 64), ("128", 10, 8), ("256", 16, 8), ("1/0", 10, 64), ("1 mod 0", 10, 64), ("1 LSH -1", 10, 64), ("1.5", 10, 64),
                                 ("9" * 400, 10, 64), ("(" * 400, 10, 64), ("~" * 400, 10, 64), ("1+", 10, 64), ("", 10, 64), ("import os", 10, 64), ("²", 10, 64), ("1)", 10, 64)):
            with self.subTest(text[:20]), self.assertRaises(c.Problem):
                c.Programmer(text, base, bits).value()
        self.assertLess(time.monotonic() - start, 2)

    def test_bases(self):
        self.assertEqual([c.in_base(-1, base, 8) for base in (16, 10, 8, 2)], ["FF", "−1", "377", "1111 1111"])
        self.assertEqual([c.in_base(65523, base, 64) for base in (16, 10, 8, 2)], ["FFF3", "65,523", "177 763", "1111 1111 1111 0011"])
        for bits in (8, 16, 32, 64):
            for value in (0, 1, -1, 5, -(1 << bits - 1), (1 << bits - 1) - 1):
                for old in (2, 8, 10, 16):
                    text = c.in_base(value, old, bits)
                    self.assertEqual(c.Programmer(text, old, bits).value(), value)
                    for new in (2, 8, 10, 16):
                        self.assertEqual(c.Programmer(c.rebase(text, old, new, bits), new, bits).value(), value, (text, old, new, bits))
        self.assertEqual(c.rebase("(255 + 1) AND NOT 3", 10, 16, 64), "(FF + 1) AND NOT 3")


class DateTests(unittest.TestCase):
    def test_between(self):
        for a, b, found in ((day(2024, 2, 29), day(2025, 2, 28), (1, 0, 0, 0, 365)), (day(2024, 2, 28), day(2024, 3, 1), (0, 0, 0, 2, 2)), (day(2023, 2, 28), day(2023, 3, 1), (0, 0, 0, 1, 1)),
                            (day(2000, 1, 1), day(2000, 12, 31), (0, 11, 4, 2, 365)), (day(1900, 2, 28), day(1900, 3, 1), (0, 0, 0, 1, 1)), (day(2024, 1, 31), day(2024, 2, 29), (0, 1, 0, 0, 29)),
                            (day(2026, 12, 25), day(2026, 12, 25), (0, 0, 0, 0, 0)), (day(2027, 1, 1), day(2026, 12, 25), (0, 0, 1, 0, 7)), (day(1970, 1, 1), day(2038, 1, 19), (68, 0, 2, 4, 24855))):
            with self.subTest(a=a, b=b):
                self.assertEqual(c.between(a, b), found)

    def test_moved(self):
        for start, by, end in ((day(2024, 1, 31), (0, 1, 0), day(2024, 2, 29)), (day(2023, 1, 31), (0, 1, 0), day(2023, 2, 28)), (day(2024, 2, 29), (1, 0, 0), day(2025, 2, 28)),
                               (day(2024, 2, 29), (4, 0, 0), day(2028, 2, 29)), (day(2024, 3, 31), (0, -1, 0), day(2024, 2, 29)), (day(2026, 12, 25), (0, 0, 7), day(2027, 1, 1)),
                               (day(2026, 1, 15), (0, -13, -15), day(2024, 11, 30)), (day(2000, 1, 1), (0, 0, 36525), day(2100, 1, 1))):
            with self.subTest(start=start, by=by):
                self.assertEqual(c.moved(start, *by), end)
        for by in ((9999, 0, 0), (-9999, 0, 0), (0, 0, 99999999), (0, 0, 10 ** 20)):
            with self.assertRaises(c.Problem):
                c.moved(day(2026, 1, 1), *by)


class UnitTests(unittest.TestCase):
    KNOWN = {        # group: (how much, of what, is how much, of what). Every unit is in here, from published tables.
        "volume": ((1, "L", 1000, "ml"), (1, "L", 1000, "cm³"), (1, "m³", 1000, "L"), (1, "gal (US)", "3.785411784", "L"), (1, "gal (US)", 4, "qt (US)"), (1, "gal (US)", 8, "pt (US)"),
                   (1, "gal (US)", 16, "cup (US)"), (1, "cup (US)", 8, "fl oz (US)"), (1, "tbsp (US)", 3, "tsp (US)"), (1, "cup (US)", 16, "tbsp (US)"), (1, "gal (UK)", "4.54609", "L"),
                   (1, "gal (UK)", 4, "qt (UK)"), (1, "gal (UK)", 8, "pt (UK)"), (1, "pt (UK)", 20, "fl oz (UK)"), (1, "tbsp (UK)", 3, "tsp (UK)"), (1, "tbsp (UK)", "17.7581640625", "ml"),
                   (231, "in³", 1, "gal (US)"), (1, "ft³", 1728, "in³"), (1, "yd³", 27, "ft³")),
        "length": ((1, "in", "2.54", "cm"), (1, "ft", "0.3048", "m"), (1, "yd", "0.9144", "m"), (1, "mi", "1.609344", "km"), (1, "nmi", 1852, "m"), (1, "mm", 1000, "µm"), (1, "µm", 1000, "nm"), (1, "mi", 5280, "ft")),
        "weight": ((1, "lb", "0.45359237", "kg"), (1, "lb", 16, "oz"), (1, "st", 14, "lb"), (1, "ton (US)", 2000, "lb"), (1, "ton (UK)", 2240, "lb"), (1, "t", 1000, "kg"), (5, "ct", 1, "g"), (1, "g", 1000, "mg")),
        "temperature": ((100, "°C", 212, "°F"), (0, "°C", 32, "°F"), (-40, "°C", -40, "°F"), (0, "°C", "273.15", "K"), (0, "K", "-459.67", "°F"), ("98.6", "°F", 37, "°C")),
        "energy": ((1, "kcal", "4.184", "kJ"), (1, "cal", "4.184", "J"), (1, "kWh", 3600, "kJ"), (1, "kWh", 1000, "Wh"), (1, "ft·lb", "1.3558179483314004", "J"), (1, "BTU", "1055.05585262", "J"), (1, "eV", "1.602176634E-19", "J")),
        "area": ((1, "ha", 10000, "m²"), (1, "km²", 100, "ha"), (1, "m²", 10000, "cm²"), (1, "cm²", 100, "mm²"), (1, "ac", 43560, "ft²"), (1, "ft²", 144, "in²"), (1, "yd²", 9, "ft²"), (1, "mi²", 640, "ac"), (1, "ac", "4046.8564224", "m²")),
        "speed": ((36, "km/h", 10, "m/s"), (1, "m/s", 100, "cm/s"), (1, "mph", "1.609344", "km/h"), (15, "mph", 22, "ft/s"), (1, "kn", "1.852", "km/h"), (1, "Ma", "340.3", "m/s")),
        "time": ((1, "yr", "365.25", "d"), (1, "wk", 7, "d"), (1, "d", 24, "h"), (1, "h", 60, "min"), (1, "min", 60, "s"), (1, "s", 1000, "ms"), (1, "ms", 1000, "µs")),
        "power": ((1, "kW", 1000, "W"), (1, "MW", 1000, "kW"), (1, "PS", "735.49875", "W"), (1, "hp", "745.69987158227022", "W"), (1, "hp", 33000, "ft·lb/min"), (60, "BTU/min", "1055.05585262", "W")),
        "data": ((1, "B", 8, "bit"), (1, "kB", 1000, "B"), (1, "KiB", 1024, "B"), (8, "kbit", 1, "kB"), (8, "Mbit", 1, "MB"), (1, "GB", 1000, "MB"), (1, "GiB", 1024, "MiB"), (1, "TB", 1000, "GB"), (1, "TiB", 1024, "GiB"),
                 (1, "MiB", 1024, "KiB"), (1, "PB", 1000, "TB"), (1, "PiB", 1024, "TiB"), (8, "Gbit", 1, "GB"), (8, "Tbit", 1, "TB"), (8, "Pbit", 1, "PB")),
        "pressure": ((1, "atm", 101325, "Pa"), (1, "bar", 100, "kPa"), (1, "bar", 1000, "hPa"), (1, "mmHg", "133.322387415", "Pa"), (1, "psi", "6894.757293168361", "Pa")),
        "angle": ((180, "°", "3.14159265358979323846", "rad"), (90, "°", 100, "gon")),
    }

    def test_known_values_both_ways(self):
        self.assertEqual(set(self.KNOWN), set(c.CONVERTERS))
        for group, cases in self.KNOWN.items():
            for a, old, b, new in cases:
                for value, x, answer, y in ((a, old, b, new), (b, new, a, old)):
                    with self.subTest(f"{value} {x} = {answer} {y}"):
                        self.assertEqual(c.show(c.convert(group, Decimal(value), x, y), count=15), c.show(Decimal(answer), count=15))
            self.assertEqual({u for case in cases for u in (case[1], case[3])}, set(c.CONVERTERS[group][3]), group)

    def test_there_and_back(self):
        for group, (_title, first, second, units) in c.CONVERTERS.items():
            self.assertTrue({first, second} <= set(units))
            for old in units:
                for new in units:
                    there = c.convert(group, Decimal("300.7"), old, new)
                    self.assertEqual(c.show(c.convert(group, there, new, old)), "300.7", (group, old, new))

    def test_too_cold(self):
        self.assertEqual(c.convert("temperature", Decimal("-273.15"), "°C", "K"), 0)
        with self.assertRaises(c.Problem):
            c.convert("temperature", Decimal("-273.16"), "°C", "K")


def bank(cubes="", time_="2026-12-24", head=""):
    usual = "".join(f"<Cube currency='{k}' rate='{v}'/>" for k, v in (("USD", "1.0695"), ("JPY", "173.21"), ("GBP", "0.83718"), ("CHF", "0.9249")))
    return (f"<?xml version=\"1.0\" encoding=\"UTF-8\"?>{head}<gesmes:Envelope xmlns:gesmes=\"http://www.gesmes.org/xml/2002-08-01\" "
            f"xmlns=\"http://www.ecb.int/vocabulary/2002-08-01/eurofxref\"><Cube><Cube time='{time_}'>{cubes or usual}</Cube></Cube></gesmes:Envelope>")


class Answers(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.asked.append(self.path)
        if self.path == "/away":
            self.send_response(302)
            self.send_header("Location", "/good")
            self.end_headers()
            return
        self.send_response(200 if self.path != "/missing" else 404)
        self.end_headers()
        try:
            if self.path == "/big":
                self.wfile.write(b" " * 10 ** 6)
            elif self.path == "/slow":
                for _ in range(40):
                    self.wfile.write(b" ")
                    self.wfile.flush()
                    time.sleep(.1)
            else:
                self.wfile.write(bank().encode())
        except OSError:
            pass

    def log_message(self, *_):
        pass


class RateTests(unittest.TestCase):
    def setUp(self):
        today = patch.object(c.datetime, "date", type("Today", (day,), {"today": classmethod(lambda _cls: day(2026, 12, 25))}))
        today.start()
        self.addCleanup(today.stop)

    def test_read(self):
        rates = c.read_rates(bank().encode())
        self.assertEqual((rates.day, rates.rates["EUR"], rates.rates["USD"]), (day(2026, 12, 24), 1, Decimal("1.0695")))
        self.assertEqual(c.show(c.exchange(rates, Decimal(100), "EUR", "USD")), "106.95")
        self.assertEqual(c.show(c.exchange(rates, Decimal("106.95"), "USD", "EUR")), "100")
        self.assertEqual(c.show(c.exchange(rates, Decimal(1), "GBP", "USD"), count=6), "1.2775")

    def test_anything_odd_is_refused(self):
        row = "<Cube currency='{}' rate='{}'/>".format
        usual = "".join(row(k, 2) for k in ("USD", "JPY", "GBP", "CHF"))
        laughs = '<!DOCTYPE l [<!ENTITY a "ha"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        for name, data in {"nothing": b"", "a web page": b"<html><body>Sign in</body></html>", "half": bank().encode()[:300], "a doctype": bank(head=laughs).encode(),
                           "a file": bank(head='<!DOCTYPE x [<!ENTITY f SYSTEM "file:///etc/passwd">]>').encode(), "utf-16": bank(head=laughs).encode("utf-16"),
                           "too long": bank().encode() + b" " * c.BIGGEST, "minus": bank(usual + row("SEK", "-1")).encode(), "nought": bank(usual + row("SEK", "0.0")).encode(),
                           "not a number": bank(usual + row("SEK", "NaN")).encode(), "powers": bank(usual + row("SEK", "1e999")).encode(), "code": bank(usual + row("&lt;b&gt;", "1")).encode(),
                           "twice": bank(usual + row("USD", "3")).encode(), "no dollar": bank("".join(row(k, 2) for k in ("SEK", "JPY", "GBP", "CHF", "NOK"))).encode(),
                           "few": bank(row("USD", 1)).encode(), "future": bank(time_="2099-01-01").encode(), "no date": bank(time_="yesterday").encode(), "not text": bytes(range(256)),
                           "deep": b"<a>" * 15000, "without a rate": bank(usual + "<Cube currency='SEK'/>").encode()}.items():
            with self.subTest(name), self.assertRaises(c.Problem):
                c.read_rates(data)

    def test_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "a/rates.json"
            self.assertIsNone(c.kept_rates(file))
            rates = c.read_rates(bank().encode())
            c.keep_rates(rates, file)
            self.assertEqual(c.kept_rates(file), rates)
            self.assertEqual(os.listdir(file.parent), ["rates.json"])
            for bad in ("", "[]", "{}", "null", '{"day": "2026-12-24", "rates": {"USD": "nan"}, "fetched": 1}', '{"day": 5, "rates": 5, "fetched": 5}',
                        '{"day": "2026-12-24", "rates": {"USD": "1", "GBP": "1", "JPY": "1", "CHF": "1"}, "fetched": 1' + "0" * 400 + "}", "[" * 60000):
                file.write_text(bad)
                self.assertIsNone(c.kept_rates(file), bad[:20])
            file.unlink()
            file.mkdir()
            c.keep_rates(rates, file)       # it can't, and says nothing

    def test_fetch(self):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answers)
        server.asked = []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        here = f"http://127.0.0.1:{server.server_port}"
        with patch.dict(os.environ, {"no_proxy": "127.0.0.1"}):
            self.assertEqual(c.fetch_rates(here + "/good").rates["USD"], Decimal("1.0695"))
            for bad in ("/away", "/missing", "/big"):
                with self.subTest(bad), self.assertRaises(c.Problem):
                    c.fetch_rates(here + bad)
            start = time.monotonic()
            with self.assertRaises(c.Problem):
                c.fetch_rates(here + "/slow", wait=.5)
            self.assertLess(time.monotonic() - start, 2)
            with self.assertRaises(c.Problem):
                c.fetch_rates("http://127.0.0.1:1/")
        self.assertEqual(server.asked.count("/good"), 1)        # nobody followed the way to somewhere else
        self.assertTrue(c.BANK.startswith("https://www.ecb.europa.eu/"))


class GraphTests(unittest.TestCase):
    def test_values(self):
        for text, x, y in (("x^2-2", 3, 7), ("y = 2x+1", 2, 5), ("f(x)=x²", -3, 9), ("sin(x)", 0, 0), ("3 sin 2x", 0, 0), ("x^(1/3)", -8, -2), ("|x|", -4, 4), ("√x", 9, 3), ("2^x", 3, 8),
                           ("x!", 4, 24), ("x mod 3", 7, 1), ("ln(e^x)", 2, 2), ("5", 1, 5), ("xsin(x)", 0, 0), ("-x^2", 2, -4)):
            with self.subTest(text):
                self.assertAlmostEqual(c.curve(text)(x), y)
        self.assertAlmostEqual(c.curve("sin(x)", angle="degrees")(30), .5)
        self.assertAlmostEqual(c.curve("1,5x", GERMAN)(2), 3)
        for text, x in (("1/x", 0), ("√x", -1), ("ln(x)", 0), ("x^x", 1000), ("x^0.5", -1), ("exp(exp(x))", 99), ("x!", .5), ("1/(x-x)", 1), ("asin(x)", 2), ("0^x", -1)):
            with self.subTest(text):
                self.assertNotEqual(c.curve(text)(x), c.curve(text)(x))         # only nan isn't equal to itself
        for text in ("", "x+", "x=2", "x^2+y^2=1", "foo(x)", "import os"):
            with self.subTest(text), self.assertRaises(c.Problem):
                c.curve(text)

    def test_gaps(self):
        def pieces(text, left=-10, right=10):
            return c.lines(c.curve(text), left, right, 801, 20)
        for text, count in (("x^2", 1), ("1/x", 2), ("floor(x)", 20), ("√x", 1), ("sin(20x)", 1), ("50 sin(20x)", 1), ("x^3", 1), ("tan(x)", 7), ("ln(x)", 1), ("|x|/x", 2), ("√(x²−4)", 2), ("√(-1-x²)", 0)):
            with self.subTest(text):
                self.assertEqual(len([line for line in pieces(text) if len(line) > 2]), count)
        self.assertAlmostEqual(pieces("√x")[0][0][0], 0, 4)     # it begins where the curve begins, not at the next pixel
        start = time.monotonic()
        pieces("tan(1000x)*floor(99x)")
        self.assertLess(time.monotonic() - start, 3)

    def test_axis(self):
        self.assertEqual(c.ticks(-10, 10, 8), (5.0, [-10.0, -5.0, 0.0, 5.0, 10.0]))
        self.assertEqual(c.ticks(0, 1, 5)[0], .2)
        self.assertLess(len(c.ticks(-1e-9, 1e-9, 9)[1]), 20)


try:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtCore import QDate, QLocale, Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QLineEdit
except ImportError:
    QApplication = None


@unittest.skipUnless(QApplication, "needs PyQt6")
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        home = patch.dict(os.environ, {"HOME": folder.name, "XDG_CONFIG_HOME": folder.name + "/config", "LANGUAGE": "en"})
        home.start()
        cls.addClassCleanup(home.stop)
        cls.app = QApplication.instance() or QApplication([])
        cls.kept = Path(folder.name) / "rates.json"
        cls.it = {"__name__": "calculator"}
        source = (OVERLAY / "usr/bin/vatayana-calculator").read_text().replace('"/usr/share/vatayana"', repr(str(OVERLAY / "usr/share/vatayana")))
        exec(compile(source, "vatayana-calculator", "exec"), cls.it)

    def open(self, mode, where="en_GB"):
        QLocale.setDefault(QLocale(where))
        self.it["settings"]().clear()
        window = self.it["Calculator"](mode)
        window.show()
        window.activateWindow()
        self.app.processEvents()
        self.addCleanup(window.close)
        return window

    def type(self, window, text):
        QTest.keyClicks(QApplication.focusWidget() or window.page, text)

    def enter(self, window):
        QTest.keyClick(QApplication.focusWidget() or window.page, Qt.Key.Key_Return)

    def test_typing_in_standard(self):
        window = self.open("standard")
        self.type(window, "1200*10%")
        self.enter(window)
        self.assertEqual(window.page.result.text(), "120")
        QTest.keyClick(window.page, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(QApplication.clipboard().text(), "120")
        QTest.keyClick(window.page, Qt.Key.Key_Escape)
        self.type(window, "1234567,5")
        self.assertEqual(window.page.result.text(), "1,234,567.5")
        QTest.keyClick(window.page, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(QApplication.clipboard().text(), "1234567.5")
        for text, answer in (("2+3*4", "14"), (" 1,234.5 ", "1,234.5"), ("(1+2)*3=", "9")):
            QApplication.clipboard().setText(text)
            QTest.keyClick(window.page, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(window.page.result.text(), answer)
        QApplication.clipboard().setText("rm -rf " * 1000)
        window.page.paste()
        self.assertFalse(window.page.problem.isHidden())
        QTest.keyClick(window.page, Qt.Key.Key_5)
        self.assertTrue(window.page.problem.isHidden())

    def test_memory_and_history(self):
        window = self.open("standard")
        self.type(window, "7*6")
        self.enter(window)
        for what in ("MS", "M+", "M+"):
            window.page.memory(what)
        self.assertEqual(window.memory, [126])
        window.page.press("C")
        window.page.memory("MR")
        self.assertEqual(window.page.result.text(), "126")
        self.assertEqual(window.memories.history.item(0).text(), "7 × 6 =\n42")
        window.show_history(True)
        window.memories.take(window.memories.history.item(0))
        self.assertEqual((window.page.result.text(), window.peeking), ("42", False))
        window.memories.clear()
        self.assertEqual(window.history["standard"], [])
        self.type(window, "1+1")
        self.enter(window)
        self.assertEqual(window.memories.history.count(), 1)
        QTest.qWait(50)
        room = window.memories.history.sizeHintForRow(0) - 2 * window.memories.history.fontMetrics().height()
        self.assertGreaterEqual(room, 6)        # or the result isn't drawn when √ comes from a taller font

    def test_scientific(self):
        window = self.open("scientific")
        page = window.page
        self.type(window, "1/3")
        self.enter(window)
        self.type(window, "*3")
        self.enter(window)
        self.assertEqual(page.result.text(), "1")
        self.type(window, "5")
        self.assertEqual(page.above.text(), "5")
        for before, key, after in (("30", "sin", "sin(30)"), ("", "sin", "sin("), ("2+30", "sin", "2+sin(30)"), ("2+", "√", "2+√("), ("(1+2)", "√", "√(1+2)"), ("2×sin(30)", "ln", "2×ln(sin(30))"),
                                   ("5", "±", "(−5)"), ("(−5)", "±", "5"), ("sin⁻¹(1)", "|x|", "abs(sin⁻¹(1))"), ("3+", "×", "3×"), ("3×", "−", "3×−"), ("", "+", "0+"), ("9", "²", "9²"),
                                   ("9²", "√", "√(9²)"), ("27", "root", "27^(1÷")):
            with self.subTest(before=before, key=key):
                page.clear()
                page.above.setText(before)
                page.press(key)
                self.assertEqual(page.above.text(), after)
        page.clear()
        self.type(window, "2+3*")
        self.assertEqual((page.above.text(), page.result.text()), ("2+3×", "5"))
        page.clear()
        self.type(window, "1/0")
        self.assertTrue(page.problem.isHidden())            # not before = is pressed
        self.enter(window)
        self.assertIn("divide by zero", page.problem.text())
        page.clear()
        page.press("angle")
        self.type(window, "sin(")
        page.press("π")
        self.assertEqual(page.result.text(), "0")

    def test_programmer(self):
        window = self.open("programmer")
        page = window.page
        self.type(window, "255+1")
        self.assertEqual([page.rows[b].number for b in ("HEX", "DEC", "OCT", "BIN")], ["100", "256", "400", "0001 0000 0000"])
        page.choose_base("HEX")
        self.assertEqual(page.above.text(), "FF + 1")
        page.size_box.setCurrentIndex(3)
        self.assertEqual(page.result.text(), "0")
        page.flip(7)
        self.assertEqual(page.rows["DEC"].number, "−128")
        self.assertFalse(page.bit[8].isEnabled())
        page.choose_base("BIN")
        self.assertFalse(page.pad.keys["2"].isEnabled())

    def test_dates(self):
        window = self.open("date")
        page = window.page
        page.first.setDate(QDate(2024, 2, 29))
        page.second.setDate(QDate(2026, 3, 30))
        self.assertEqual((page.answer.text(), page.more.text()), ("2 years, 1 month, 1 day", "760 days"))
        page.add.setChecked(True)
        page.start.setDate(QDate(2024, 1, 31))
        page.months.setValue(1)
        self.assertIn("29 February 2024", page.answer.text())
        page.years.setValue(99999)
        self.assertIn("too far", page.answer.text())

    def test_units_in_german(self):
        window = self.open("length", "de_DE")
        page = window.page
        QTest.qWait(10)
        page.fields[0].clear()
        self.type(window, "2,5")
        self.assertEqual(page.fields[1].text(), "0,984251968504")
        page.fields[1].setText("1")
        page.work_out(1)
        self.assertEqual(page.fields[0].text(), "2,54")
        page.swap()
        self.assertEqual(page.boxes[0].currentData(), "in")

    def test_currencies(self):
        sums = self.it["sums"]
        rates = sums.Rates(day(2026, 12, 24), {"EUR": Decimal(1), "USD": Decimal("1.25"), "GBP": Decimal("0.8"), "JPY": Decimal(170), "CHF": Decimal("0.9")}, time.time())
        with patch.object(sums, "SAVED", self.kept), patch.object(sums, "fetch_rates", side_effect=sums.Problem("The exchange rates couldn't be fetched")) as fetch:
            window = self.open("standard")
            QTest.qWait(50)
            self.assertEqual(fetch.call_count, 0)           # nothing goes out until someone wants currencies
            window.go("currency")
            QTest.qWait(200)
            self.assertEqual(fetch.call_count, 1)
            self.assertFalse(window.page.fields[0].isEnabled())
            fetch.side_effect = lambda: rates
            window.page.fetch()
            QTest.qWait(200)
            self.assertEqual((window.page.boxes[0].currentData(), window.page.fields[1].text()), ("GBP", "1.56"))
            self.assertIn("24 December 2026", window.page.day.text())
            fetch.side_effect = sums.Problem("The exchange rates couldn't be fetched")
            again = self.open("currency")                   # the last ones are kept, and they're fresh
            QTest.qWait(50)
            self.assertEqual((fetch.call_count, again.page.fields[1].text()), (2, "1.56"))
            again.page.fetch()
            QTest.qWait(200)
            self.assertIn("older rates", again.page.day.text())
            self.assertEqual(again.page.fields[1].text(), "1.56")
            self.assertEqual(again.page.shown(Decimal("0.125")), "0.13")
            wait = threading.Event()
            fetch.side_effect = lambda: wait.wait(9) and rates          # an answer that never ends
            again.page.patience.setInterval(50)
            again.page.fetch()
            self.assertFalse(again.page.again.isEnabled())
            QTest.qWait(200)
            self.assertTrue(again.page.again.isEnabled())
            wait.set()
            QTest.qWait(50)

    def test_graph(self):
        window = self.open("graphing")
        page = window.page
        page.functions[0].text.setText("x^2")
        self.assertEqual(page.functions[0].text.text(), "x^2")
        for _ in range(9):
            page.add("1/x") if len(page.functions) < 6 else None
        self.assertFalse(page.more.isEnabled())
        for zoom in (.01, 1e-30, 1e30):
            page.plot.zoom(zoom)
            self.assertFalse(page.plot.grab().isNull())
        page.plot.home()
        page.plot.at = 100
        page.plot.fit()
        self.assertFalse(page.plot.grab().isNull())
        self.assertIn("y₁ =", page.plot.accessibleDescription())
        page.remove(page.functions[0])
        page.functions[0].text.setText("nonsense")
        page.functions[0].explain()
        self.assertIn("nonsense", page.functions[0].problem.text())

    def test_the_tab_key_reaches_everything(self):
        window = self.open("date")
        for mode, wanted in (("date", lambda p: [p.apart, p.first, p.second]), ("graphing", lambda p: [p.functions[0].dot, p.functions[0].text, p.more, p.angle_box, p.plot])):
            window.go(mode)
            self.app.processEvents()
            self.assertIs(QApplication.focusWidget(), wanted(window.page)[1])
            seen = set()
            for _ in range(30):
                seen.add(QApplication.focusWidget())
                QTest.keyClick(QApplication.focusWidget(), Qt.Key.Key_Tab)
            self.assertLessEqual(set(wanted(window.page)), seen, mode)

    def test_every_key_has_a_name(self):
        window = self.open("standard")
        for mode in window.titles:
            if mode == "currency":
                continue
            window.go(mode)
            for size in ((300, 480), (360, 600), (1200, 800)):
                window.resize(*size)
                self.app.processEvents()
                self.assertFalse(window.grab().isNull())
            for part in (*window.findChildren(self.it["Key"]), *window.page.findChildren(QLineEdit)):
                self.assertTrue(part.accessibleName() or part.parent().accessibleName() or part.objectName(), (mode, part))


if __name__ == "__main__":
    unittest.main()
