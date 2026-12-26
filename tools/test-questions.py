#!/usr/bin/python3
"""Asks the calculator's Algebra many questions the way people write them, and compares the answers. Needs python3-sympy."""
import random
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
SHARE = Path(__file__).resolve().parent.parent / "overlay/usr/share/vatayana"
sys.path.insert(0, str(SHARE))
import sympy as s  # noqa: E402

import vatayana_algebra as a  # noqa: E402
import vatayana_sentences as sentences  # noqa: E402

ENGLISH, GERMAN = a.sums.Style(".", ","), a.sums.Style(",", ".")

# A question, the title of a card, and what's on it. Several cards with the same title are separated by |
WORDS = """
what is 20% of 50; Result; 10
what percent of 80 is 20; In per cent; 25%
30 is what percent of 40; In per cent; 75%
increase 50 by 20%; Result; 60
decrease 80 by 25 percent; Result; 60
square root of 2; Result; √(2)
cube root of 27 + 1; Result; 4
x squared + 3x = 10; Solution; x = −5 | x = 2
solve for x: 2x + 3 = 11; Solution; x = 4
solve for x in 2x + 3 = 11; Solution; x = 4
2x + 3 = 11, solve for x; Solution; x = 4
find x if 2x + 3 = 11; Solution; x = 4
What is x when 3x = 12?; Solution; x = 4
solve v = u + a t for t; Solution; t = (v − u)/a
solve ax² + bx + c = 0 for x; Solution; x = (−b − √(b² − 4a·c))/(2a) | x = (−b + √(b² − 4a·c))/(2a)
sin²x + cos²x; Simplified; 1
2cos²x + cos x − 1 = 0; Solution; x = 2π·n + π/3 | x = 2π·n + π | x = 2π·n + 5π/3
sin²(30°); Result; 1/4
log_2(32); Result; 5
log₃(81); Result; 4
F = m a with m = 5, a = 3; Solution; f = 15
[1, 2, 3] x [4, 5, 6]; Result; [[−3, 6, −3]]
[1, 2, 3] . [4, 5, 6]; Result; 32
length of [3, 4]; Result; 5
phi(36); Result; 12
1,234.5 + 1; As a decimal number; 1235.5
3 1/2 + 2 1/4; Mixed number; 5 3/4
0.75 as a fraction; As a fraction; 3/4
e^x = x + 2; Solution; x ≈ −1.8414056604 | x ≈ 1.1461932206
x² = 2^x; Solution; x ≈ −0.766664696 | x = 2 | x = 4
V = 4/3 π r³ for r; Solution; r = (∛(6)·∛(v))/(2∛(π))
cos(2x) = 1/2 for 0 ≤ x ≤ 2π; Solution; x = π/6  ≈ 0.523598775598299 | x = 5π/6  ≈ 2.61799387799149 | x = 7π/6  ≈ 3.66519142918809 | x = 11π/6  ≈ 5.75958653158129
sin x = 1/2, 0 <= x < 360°; Solution; x = 30° | x = 150°
sin x = 0 on [0, 2π); Solution; x = 0 | x = π  ≈ 3.14159265358979
−3 < 2x + 1 ≤ 7; Solution; −2 < x ≤ 3
x² = 4, x > 0; Solution; x = 2
4th root of 81; Result; 3
one half plus one third; Result; 5/6
100 e^(−0.05 t) = 50; Solution; t = 20ln(2)  ≈ 13.8629436111989
1000 × 1.05^n = 2000; Solution; n = ln(2)/(ln(21) − ln(20))  ≈ 14.2066990828905
inverse laplace of 1/(s² + 1); Inverse Laplace transform; sin(t)
limit of x ln x as x → 0+; Limit; lim x→0⁺ x·ln(x) = 0
lim x→0- 1/x; Limit; lim x→0⁻ 1/x = −∞
20% of 50; Result; 10
solve x + y = 5 and x − y = 1; Solution; x = 3,   y = 2
2x plus 3 equals 11; Solution; x = 4
roots of x² − 5x + 6; Solution; x = 2 | x = 3
x^5 = 0; Solution; x = 0
x⁴ (x − 1)³ (x + 2)² = 0; Solution; x = −2 | x = 0 | x = 1
what is the derivative of sin(x)?; Derivative; d/dx(sin(x)) = cos(x)
derivative of x^3 with respect to x; Derivative; d/dx(x³) = 3x²
derivative of x³ at x = 2; Slope there; 12
second derivative of sin(x) at x = π/4; Value there; −√(2)/2
slope of x² at x = 3; Slope there; 6
slope of x² + y² = 25 at (3, 4); Slope there; −3/4
third derivative of x^5; Derivative; d³/dx³(x⁵) = 60x²
differentiate x³ twice; Derivative; d²/dx²(x³) = 6x
integrate x² from 0 to 3; Integral; ∫[0…3] x² dx = 9
integral from 0 to 1 of x²; Integral; ∫[0…1] x² dx = 1/3
integral of x² between 0 and 3; Integral; ∫[0…3] x² dx = 9
integrate x^2 dx from x=0 to x=3; Integral; ∫[0…3] x² dx = 9
integrate 1/(1+x²) from 0 to infinity; Integral; ∫[0…∞] 1/(x² + 1) dx = π/2
limit of sin(x)/x as x approaches 0; Limit; lim x→0 sin(x)/x = 1
limit of (1 + 1/n)^n as n goes to infinity; Limit; lim n→∞ (1 + 1/n)^n = e
limit of |x|/x as x approaches 0 from the left; Limit; lim x→0⁻ (|x|)/x = −1
evaluate x² + 1 at x = 3; Result; 10
x² + y when x = 2 and y = 3; Result; 7
gcd of 12 and 18; Greatest common divisor; 6
lcm of 4, 6 and 10; Least common multiple; 60
divisors of 12; Divisors; 1, 2, 3, 4, 6, 12
prime factors of 360; Prime factors; 2³·3²·5
is 97 a prime number?; Prime number?; Yes
sum of 1 to 100; Sum; ∑[k=1…100] k = 5050
sum of the first 100 integers; Sum; ∑[k=1…100] k = 5050
1 + 2 + 3 + ... + n; Sum; ∑[k=1…n] k = (n·(n + 1))/2
sum of 1/n² from n=1 to infinity; Sum; ∑[n=1…∞] 1/n² = π²/6
sum from n=1 to 10 of n²; Sum; ∑[n=1…10] n² = 385
mean of 3, 5 and 7; Average; 5
range of 3, 8, 4; Range; 5
maximum of 3, 8 and 4; Largest; 8
sum of 3 and 4; Result; 7
product of 3 and 4; Result; 12
difference between 10 and 4; Result; 6
half of 7; Result; 7/2
two plus three; Result; 5
5 divided by 2; Result; 5/2
what is the sine of 30 degrees; Result; 1/2
log base 2 of 8; Result; 3
natural log of e³; Result; 3
how many ways to choose 3 from 10; Result; 120
how many ways to arrange 5 books; Result; 120
5 factorial; Result; 120
expand (x+1)³ please; Multiplied out; x³ + 3x² + 3x + 1
how do I factor x² − 1; Factorised; (x − 1)·(x + 1)
"""
FUNCTIONS = """
area between x² and x + 2; Area; 9/2
area between x² and x + 2; They meet at; (−1, 1) | (2, 4)
area between y = x² and y = x from 0 to 2; Area; 1
area between x³ and x; Area; 1/2
area between sin(x) and cos(x) from 0 to 2π; Area; 4√(2)
area under x² from 0 to 3; Area; 9
area under x³ from −1 to 1; Area; 1/2
area under e^(−x²) from −1 to 1; Area; √(π)·erf(1)
area enclosed by x² and 4; Area; 32/3
area under 1/x² from 1 to infinity; Area; 1
area under e^(−x²) from −infinity to infinity; Area; √(π)
average value of 1/√(x) from 0 to 1; Average value; 2
volume of revolution of 1/x from 1 to infinity; Volume; π
area between x² − 4 and the x-axis; Area; 32/3
arc length of x² from 0 to 1; Length; asinh(2)/4 + √(5)/2
arc length of (cos t, sin t) from 0 to 2π; Length; 2π
arc length of (cos t, sin t, t) from 0 to 2π; Length; 2√(2)·π
arc length of sin(x) from 0 to π; Length; ≈ 3.820197789
volume of revolution of √x from 0 to 4; Volume; 8π
volume of revolution of x² from 0 to 1 about the y-axis; Volume; π/2
volume of revolution of x and x² from 0 to 1; Volume; 2π/15
average value of x² from 0 to 3; Average value; 3
average value of sin(x) from 0 to π; Average value; 2/π
where do x² and 2x + 3 meet?; They meet at; (−1, 1) | (3, 9)
intersection of x² + y² = 25 and y = x + 1; They meet at; (−4, −3) | (3, 4)
intersection of e^x and x; They meet at; They never meet
maximum of −x² + 4x; Highest of all; x = 2,  height 4
minimum of x² − 4x + 1; Lowest of all; x = 2,  height −3
minimum of |x − 2| + 1; Lowest of all; x = 2,  height 1
maximum of x³ − 3x; Highest of all; It has no highest point
maximum of 1/x; Highest of all; It has no highest point
maximum of tan(x); Highest of all; It has no highest point
minimum of ln(x)/x; Lowest of all; It has no lowest point
maximum of sin(x); Highest point nearby; x = 2π·n + π/2,  height 1
extrema of x³ − 3x from 0 to 3; Highest of all; x = 3,  height 18
extrema of x³ − 3x from 0 to 3; Lowest of all; x = 1,  height −2
critical points of x³; Level, but neither highest nor lowest; x = 0,  height 0
critical points of x² + y² − 2x; Lowest point nearby; x = 1,   y = 0,   height −1
critical points of x³ + y³ − 3x y; Saddle; x = 0,   y = 0,   height 0
maximum of x y subject to x + y = 10; Highest point nearby; x = 5,   y = 5,   value 25
minimum of x² + y² subject to x y = 4; Lowest point nearby; x = −2,   y = −2,   value 8 | x = 2,   y = 2,   value 8
inflection points of x³ − 3x²; Bends the other way at; x = 1,  height −2
inflection points of x⁴; Bends the other way at; Nowhere
asymptotes of (x² + 1)/(x − 1); Upright line; x = 1
asymptotes of (x² + 1)/(x − 1); Slanted line; y = x + 1
asymptotes of 1/(x² − 4); Upright line; x = −2 | x = 2
asymptotes of tan(x); Upright line; x = π·n + π/2
asymptotes of atan(x); Level line; y = π/2 | y = −π/2
asymptotes of (x² − 1)/(x − 1); Asymptotes; There are none
domain of √(x − 2); Has a value for; x ≥ 2
domain of ln(x)/(x − 3); Has a value for; 0 < x < 3 or x > 3
domain of 1/(x² − 4); Has a value for; x ≠ −2 and x ≠ 2
domain of tan(x); Has a value for; x ≠ π·n + π/2
domain of x²; Has a value for; every number
range of x² + 1; Takes the values; y ≥ 1
range of sin(x); Takes the values; −1 ≤ y ≤ 1
range of 1/x; Takes the values; y ≠ 0
range of (x² − 1)/(x² + 1); Takes the values; −1 ≤ y < 1
range of x³ from 0 to 2; Takes the values; 0 ≤ y ≤ 8
inverse of 2x + 3; Inverse function; f⁻¹(x) = x/2 − 3/2
inverse of (2x + 1)/(x − 3); Inverse function; f⁻¹(x) = (3x + 1)/(x − 2)
inverse function of e^x; Inverse function; f⁻¹(x) = ln(x)
inverse function of x³ + x; Inverse function; f⁻¹(x) = (2√(3)·sinh((asinh((3√(3)·x)/2))/3))/3
inverse function of √(x − 2) + 1; Has a value for; x ≥ 1
inverse function of x^5 + x; Inverse function; There is one, but no simple formula for it
domain of √(sin x); Has a value for; 2π·n ≤ x ≤ 2π·n + π
domain of ln(cos x); Has a value for; 2π·n − π/2 < x < 2π·n + π/2
range of √(sin x); Takes the values; 0 ≤ y ≤ 1
inverse of x²; Inverse function; f⁻¹(x) = √(x) | f⁻¹(x) = −√(x)
period of tan(3x); Repeats after; π/3
period of sin(x) + cos(2x); Repeats after; 2π
period of x²; Repeats after; It never repeats
tangent to x² at x = 3; Tangent line; y = 6x − 9
tangent line to x² + y² = 25 at (3, 4); Tangent line; y = 25/4 − 3x/4
tangent to √x at x = 0; Tangent line; x = 0
normal to x² at x = 1; Upright to the curve; y = 3/2 − x/2
normal to x² at x = 0; Upright to the curve; x = 0
implicit derivative of x³ + y³ = 6x y; Slope of the curve; dy/dx = (x² − 2y)/(2x − y²)
"""
OTHERS = """
Ableitung von x³; Derivative; d/dx(x³) = 3x²
Was ist die Ableitung von sin(x) bei x = 0?; Slope there; 1
Löse x² = 4 nach x; Solution; x = −2 | x = 2
Integral von x² von 0 bis 1; Integral; ∫[0…1] x² dx = 1/3
Fläche zwischen x² und x + 2; Area; 9/2
Schnittpunkte von x² und x + 2; They meet at; (−1, 1) | (2, 4)
Hochpunkte von 4x − x²; Highest of all; x = 2,  height 4
Definitionsbereich von ln(x); Has a value for; x > 0
Normale an x² bei x = 0; Upright to the curve; x = 0
Bogenlänge von x² von 0 bis 1; Length; asinh(2)/4 + √(5)/2
intersección de x² y x + 2; They meet at; (−1, 1) | (2, 4)
área entre x² y x de 0 a 2; Area; 1
dominio de ln(x); Has a value for; x > 0
período de tan(3x); Repeats after; π/3
intersection de x² et x + 2; They meet at; (−1, 1) | (2, 4)
aire entre x² et x de 0 à 2; Area; 1
domaine de ln(x); Has a value for; x > 0
pente de x² en x = 3; Slope there; 6
x² 和 x + 2 的交点; They meet at; (−1, 1) | (2, 4)
tan(3x) 的周期; Repeats after; π/3
derivada de x³; Derivative; d/dx(x³) = 3x²
resuelve x² = 4 para x; Solution; x = −2 | x = 2
integral de x² de 0 a 1; Integral; ∫[0…1] x² dx = 1/3
dérivée de x³; Derivative; d/dx(x³) = 3x²
résous x² = 4; Solution; x = −2 | x = 2
intégrale de x² de 0 à 1; Integral; ∫[0…1] x² dx = 1/3
x³ 的导数; Derivative; d/dx(x³) = 3x²
解 x² = 4; Solution; x = −2 | x = 2
求 sin(x)/x 的极限，x → 0; Limit; lim x→0 sin(x)/x = 1
"""
LATEX = r"""
\frac{1}{2} + \sqrt{2}; Result; 1/2 + √(2)
$\int_0^1 x^2 \, dx$; Integral; ∫[0…1] x² dx = 1/3
\int \frac{1}{1+x^2} dx; Integral; ∫ 1/(x² + 1) dx = atan(x) + C
\lim_{x \to 0} \frac{\sin x}{x}; Limit; lim x→0 sin(x)/x = 1
\sum_{n=1}^{\infty} \frac{1}{n^2}; Sum; ∑[n=1…∞] 1/n² = π²/6
\frac{d}{dx} \sin(x^2); Derivative; d/dx(sin(x²)) = 2x·cos(x²)
\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}^{-1}; Result; [[−2, 1], [3/2, −1/2]]
\begin{vmatrix} 1 & 2 \\ 3 & 4 \end{vmatrix}; Determinant; −2
\begin{cases} x + y = 3 \\ x - y = 1 \end{cases}; Solution; x = 2,   y = 1
\sqrt[3]{27} + \log_{2} 8; Result; 6
x^{2} \leq 4; Solution; −2 ≤ x ≤ 2
"""


def answers(text, style=ENGLISH, kept=None):
    return list(a.answers(text, style, kept))


class Questions(unittest.TestCase):
    def check(self, table):
        for line in table.strip().split("\n"):
            *text, title, right = line.rsplit("; ", 2)
            with self.subTest(text[0]):
                said = [card["text"] for card in answers(text[0]) if card.get("title") == title]
                self.assertEqual(said, right.split(" | "), text[0])

    def test_words(self):
        self.check(WORDS)

    def test_functions(self):
        self.check(FUNCTIONS)

    def test_other_languages(self):
        self.check(OTHERS)

    def test_latex(self):
        self.check(LATEX)

    def test_what_has_no_answer(self):
        """Better nothing than something wrong."""
        for text in ("tangent to 1/x at x = 0", "tangent to x² at (1, 2)", "area between x² and x² + 1", "area between x² and 5 and 6", "domain of √(x sin(x))", "ln 0", "tan 90°", "average value of x²", "arc length of x²", "maximum of x + y subject to x² + y² < 8",
                     "intersection of x²", "inverse of |x| + sin(x)", "slope of x²", "plot hello", "domain of x + y", "average value of 1/x from −1 to 1", "average value of 1/x² from −1 to 1", "area under 1/x² from −1 to 1", "area under 1/x from 1 to infinity", "area under tan(x) from 0 to π", "arc length of 1/x from 0 to 1"):
            with self.assertRaises(a.Problem, msg=text):
                print(text, [card.get("text") for card in answers(text)])

    def test_did_you_mean(self):
        for text, better in (("derivitive of x²", "derivative of x²"), ("intgral of x", "integral of x"), ("solv 2x = 4", "solve 2x = 4"), ("factorze x² − 1", "factorize x² − 1"), ("sin(x))", "(sin(x))"), ("hello world", None), ("maximun of 4x − x²", "maximum of 4x − x²")):
            with self.assertRaises(a.Problem, msg=text) as caught:
                answers(text)
            self.assertEqual(a.meant(text, caught.exception, ENGLISH), better)
        self.assertEqual([card["meant"] for card in answers("x2 + 3x = 0") if "meant" in card], ["x² + 3x = 0"])
        for text in ("x1 + x2 = 5; x1 − x2 = 1", "x² + 3x = 0", "2x = 4"):
            self.assertFalse([card for card in answers(text) if "meant" in card])

    def test_graphs_of_words(self):
        for text, lines in (("plot x² from −2 to 2", ["x²"]), ("graph sin(x) and cos(x)", ["sin(x)", "cos(x)"]), ("plot x² + y² = 9", ["x² + y² = 9"]), ("draw y > x² and y < 4", ["y > x²", "y < 4"]), ("plot (cos t, sin 2t)", ["(cos t, sin 2t)"]), ("plot r = 2sin(3θ)", ["r = 2sin(3θ)"])):
            self.assertEqual([card["graph"] for card in answers(text) if "graph" in card], [lines])
        self.assertEqual([card["view"] for card in answers("plot x² from −2 to 2") if "graph" in card], [[-2, 2]])
        self.assertEqual([card["space"] for card in answers("plot z = x² − y²") if "space" in card], [["z = x² − y²"]])
        self.assertEqual([card["graph"] for card in answers("plot f", ENGLISH, {"f": {"of": ["x"], "is": "x³"}}) if "graph" in card], [["f(x)", "f(x) = x³"]])

    def test_cube_roots(self):
        """∛−8 is −2 here, on every page, and nothing about cube roots may forget the numbers below zero."""
        for text, title, right in (("∛x = −2", "Solution", ["x = −8"]), ("x^(2/3) = 4", "Solution", ["x = −8", "x = 8"]), ("∛x = x", "Solution", ["x = −1", "x = 0", "x = 1"]), ("∛x < −1", "Solution", ["x < −1"]), ("x^(2/3) > 4", "Solution", ["x < −8 or x > 8"]),
                                   ("∛x ≠ 2", "Solution", ["x ≠ 8"]), ("(−8)^(2/3)", "Result", ["4"]), ("(−32)^(1/5)", "Result", ["−2"]), ("domain of ∛x", "Has a value for", ["every number"]), ("range of ∛x", "Takes the values", ["every number"]),
                                   ("range of x^(2/3)", "Takes the values", ["y ≥ 0"]), ("area between ∛x and x", "Area", ["1/2"]), ("∫ ∛x dx from −8 to 0", "Integral", ["∫[−8…0] ∛(x) dx = −12"]), ("lim x→0 1/∛x", "From the left", ["−∞"]),
                                   ("inverse of x³", "Inverse function", ["f⁻¹(x) = ∛(x)"]), ("inflection points of ∛x", "Bends the other way at", ["x = 0,  height 0"]), ("intersection of ∛x and x/4", "They meet at", ["(−8, −2)", "(0, 0)", "(8, 2)"])):
            with self.subTest(text):
                self.assertEqual([card["text"] for card in a.answers(text) if card.get("title") == title], right)

    def test_no_wrong_solutions(self):
        """These were wrong once: each had solutions that don't fit, or that looked like something else."""
        for text in ("arcsin(sin(x)) = 2", "arctan(x^1.5) = −1"):
            self.assertEqual([card["text"] for card in a.answers(text) if card.get("title") == "Solution"], ["There's no solution"], text)
        with self.assertRaises(a.Problem):
            list(a.answers("lim x→∞ x/cos(x)"))

    def test_small_and_capital_letters(self):
        """In F = G M m / r², M and m are two letters."""
        found = [card["text"] for card in a.answers("F = G M m / r²") if card.get("title") == "Solution"]
        self.assertIn("m = f·r²/(g·M)", found)
        self.assertEqual([card["text"] for card in a.answers("sum of n from n=1 to N") if "text" in card][:1], ["∑[n=1…N] n = (N·(N + 1))/2"])

    def test_copied_answers_can_be_typed(self):
        for text in ("∫ x² dx from 0 to 1", "sum n² for n from 1 to 10"):
            shown = next(card["text"] for card in a.answers(text))
            self.assertEqual(next(card["text"] for card in a.answers(shown.split(" = ")[0])), shown)

    def test_against_plain_counting(self):
        """Random curves: areas, highest and lowest places, and values, compared with thousands of places on the curve."""
        random.seed(12)
        x = s.Symbol("x")
        for _ in range(25):
            one, two = (sum(random.randint(-3, 3) * x ** k for k in range(random.randint(2, 4))) for _ in range(2))
            if one == two or not one.has(x):
                continue
            text = [a.flat(a.Shape(ENGLISH)(e)) for e in (one, two)]
            gap = s.lambdify(x, one - two, "math")
            low, high = -2, random.randint(0, 3)
            near = sum(abs(gap(low + (high - low) * (i + .5) / 4000)) for i in range(4000)) * (high - low) / 4000
            said = next(card["text"] for card in answers(f"area between {text[0]} and {text[1]} from {low} to {high}") if card.get("title") == "Area")
            self.assertAlmostEqual(float(a.Question("0").read(said.strip("≈ "))), near, 2, text)
            work = s.lambdify(x, one, "math")
            values = [work(low + (high - low) * i / 4000) for i in range(4001)]
            for title, right in (("Highest of all", max(values)), ("Lowest of all", min(values))):
                said = next(card["text"] for card in answers(f"extrema of {text[0]} from {low} to {high}") if card.get("title") == title)
                self.assertAlmostEqual(float(a.Question("0").read(said.split("height ")[1].split("≈")[0].split(" = ")[0])), right, 3, (text[0], title))

    def test_sentences_are_left_alone(self):
        """What's typed as a formula stays as it is, whatever is in it."""
        for text in ("x² + 3x", "sin(x)·cos(x)", "a := 5", "[[1, 2], [3, 4]]", "∫ x² dx, 0…1", "P(X ≤ 70), X ~ N(60, 10)", "{1, 2} ∪ {3}", "p ∧ q", "mean(3, 5, 8)", "linreg [1, 2, 3], [2, 4, 7]", "exp(x)", "log₂(8)", "det([[1, 2], [3, 4]])", "5!"):
            self.assertEqual(sentences.plainer(text), text)

    def test_odd_sentences(self):
        """Nothing makes it stumble."""
        random.seed(5)
        words = "derivative of, area between, and, from 0 to 1, x², sin(x), at x = 2, maximum of, the, what is, solve, for x, =, 5, %, of, percent, \\frac{1}{2}, \\int_0^1, limit, as x → 0, domain of, y, inverse, plot, squared, (, ), subject to, |x|, ln(x), 1/x, tangent to, at (1, 2)".split(", ")
        for _ in range(250):
            text = " ".join(random.choice(words) for _ in range(random.randint(1, 7)))
            try:
                for card in answers(text):
                    self.assertTrue(card)
            except a.Problem as problem:
                problem.what.format(**problem.facts)
                a.meant(text, problem, ENGLISH)
            except Exception as problem:            # noqa: BLE001
                self.fail(f"{text!r}: {type(problem).__name__}: {problem}")


if __name__ == "__main__":
    unittest.main()
