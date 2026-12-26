"""Run with python3 tools/test-algebra.py. Are the answers of the calculator's Algebra right, and does it stand up to anything typed?

Answers are checked by another way than the one they came by: solutions are put back into the equation, and integrals are differentiated again.
"""
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True              # everything in overlay/ ends up in the ISO
OVERLAY = Path(__file__).resolve().parents[1] / "overlay"
SHARE = OVERLAY / "usr/share/vatayana"
sys.path.insert(0, str(SHARE))
import sympy as s  # noqa: E402

import vatayana_algebra as a  # noqa: E402

ENGLISH, GERMAN = a.sums.Style(".", ","), a.sums.Style(",", ".")
x = s.Symbol("x")


def ask(text, style=ENGLISH):
    return list(a.answers(text, style))


def texts(text, title=None, style=ENGLISH):
    return [card["text"] for card in ask(text, style) if "text" in card and (title is None or card["title"] == title)]


def random_formula(deep):
    """A formula in x that has a value for every positive x."""
    if not deep:
        return random.choice([x, s.Rational(random.randint(1, 30), random.randint(1, 9)), s.sqrt(random.randint(2, 9)), s.pi, s.log(3)])
    one, two = random_formula(deep - 1), random_formula(random.randrange(deep))
    return random.choice([one + two, one * two, one / (two + 1), s.sqrt(one + 1), s.exp(-one), s.log(one + 2), s.sin(one), one ** 2 / 3])


def value(text):
    """Reads an answer back."""
    return a.Question("0", ENGLISH).read(text)


class Right(unittest.TestCase):
    def test_solutions_fit(self):
        for text in ("x² − 5x + 6 = 0", "2x³ − 3x² − 11x + 6 = 0", "x^5 − x − 1 = 0", "x^4 = 16", "1/x + 1/(x+1) = 1", "√(x+3) = x − 3", "e^x = 5", "ln(x) = 2", "|x − 3| = 5", "x³ + 2x = 7", "2^x = 10"):
            left, right = (value(part) for part in text.split("="))
            found = texts(text, "Solution")
            self.assertTrue(found, text)
            for answer in found:
                number = value(re.split("[=≈]", answer)[1])
                self.assertLess(abs(s.N((left - right).subs(x, number))), 1e-6, f"{text}: {answer}")

    def test_endless_solutions_fit(self):
        for text in ("sin(x) = 1/2", "tan(x) = 1", "cos(2x) = 0", "sin(x)² = 1/4"):
            left, right = (value(part) for part in text.split("="))
            for answer in texts(text, "Solution"):
                self.assertIn("n", answer)
                for n in range(-3, 4):
                    self.assertLess(abs(s.N((left - right).subs(x, value(answer.split("=")[1]).subs(s.Symbol("n"), n)))), 1e-9, answer)
        self.assertEqual([card["note"] for card in ask("sin(x)/x") if card.get("title") == "Zero when"], ["n is any whole number except 0"])

    def test_integrals_and_derivatives(self):
        random.seed(4)
        for text in ("x² sin(x)", "1/(1+x²)", "x e^x", "ln(x)", "1/(x²−1)", "tan(x)", "√x", "x³ − 6x + 2", "cos(x)²", "e^(2x) cos(x)", "x/(x²+4)"):
            formula, area = value(text), texts(f"∫ {text} dx", "Integral")[0].split(" = ")[1].removesuffix(" + C")
            slope = texts(f"d/dx ({text})", "Derivative")[0].split(" = ")[1]
            for _ in range(3):
                at, step = s.Rational(random.randint(11, 29), 10), s.Rational(1, 10 ** 8)
                rise = lambda e: s.N((e.subs(x, at + step) - e.subs(x, at - step)) / (2 * step), 25)      # noqa: B023,E731
                self.assertLess(abs(rise(value(area)) - s.N(formula.subs(x, at))), 1e-5, f"∫ {text}: {area}")
                self.assertLess(abs(rise(formula) - s.N(value(slope).subs(x, at))), 1e-5, f"d/dx {text}: {slope}")

    def test_known_answers(self):
        for text, title, right in (
                ("∫ x² dx, 0…3", "Integral", "∫[0…3] x² dx = 9"), ("integrate 1/x", "Integral", "∫ 1/x dx = ln(|x|) + C"), ("integrate e^(-x²) from -∞ to ∞", "Integral", "∫[−∞…∞] e^(−x²) dx = √(π)"),
                ("limit (1+1/n)^n, n→∞", "Limit", "lim n→∞ (1 + 1/n)^n = e"), ("lim x→0 sin(x)/x", "Limit", "lim x→0 sin(x)/x = 1"), ("∑ 1/n², n=1…∞", "Sum", "∑[n=1…∞] 1/n² = π²/6"),
                ("∑ k from k=1 to n", "Sum", "∑[k=1…n] k = (n·(n + 1))/2"), ("∏ k, k=1…5", "Product", "∏[k=1…5] k = 120"), ("factor x³ − x", "Factorised", "x·(x − 1)·(x + 1)"),
                ("expand (x+1)³", "Multiplied out", "x³ + 3x² + 3x + 1"), ("simplify sin(x)²+cos(x)²", "Simplified", "1"), ("x² − 4 ≥ 0", "Solution", "x ≤ −2 or x ≥ 2"), ("x² < 4", "Solution", "−2 < x < 2"),
                ("x² ≠ 4", "Solution", "x ≠ −2 and x ≠ 2"), ("x + y = 5, x − y = 1", "Solution", "x = 3,   y = 2"), ("x+y=1, x+y=2", "Solution", "There's no solution"), ("y' = 2y, y(0) = 3", "Solution", "y = 3e^(2x)"),
                ("y'' + y = 0", "Solution", "y = C₁·sin(x) + C₂·cos(x)"), ("tangent x² at x = 3", "Tangent line", "y = 6x − 9"), ("∂/∂y (x² y³)", "Derivative", "d/dy(x²·y³) = 3x²·y²"), ("∂²/∂x∂y (x² y³)", "Derivative", "6x·y²"),
                ("ℒ sin(2t)", "Laplace transform", "2/(s² + 4)"), ("ℒ⁻¹ 1/(s²+4)", "Inverse Laplace transform", "sin(2t)/2"), ("∇× [y, −x, 0]", "Curl", "[[0], [0], [−2]]"), ("∇² (x² y)", "Laplacian", "2y"),
                ("∬ x y dx dy, x=0…1, y=0…2", "Integral", "∫[0…2] ∫[0…1] x·y dx dy = 1"), ("360", "Prime factors", "2³·3²·5"), ("(1+2i)/(3−i)", "Result", "1/10 + 7i/10"), ("sin(30°)", "Result", "1/2"),
                ("nCr(n, 2)", "You typed", "(n·(n − 1))/2"), ("root(−8, 3)", "Result", "−2"), ("modinv(3, 11)", "Result", "4"), ("2 ± √9", "Result", "5"), ("totient(36)", "Result", "12"), ("polar 1+i", "Polar form", "√(2)·e^(i·π/4)")):
            with self.subTest(text):
                self.assertEqual(texts(text, title)[0], right)

    def test_kept_values(self):
        kept = {}

        def say(text, title="Result"):
            out = []
            for card in a.answers(text, ENGLISH, kept):
                if "keep" in card:
                    kept[card["keep"]["name"]] = {"of": card["keep"]["of"], "is": card["keep"]["is"]}
                if "answer" in card:
                    kept["ans"] = {"of": [], "is": card["answer"]}
                if card.get("title") == title:
                    out.append(card["text"])
            return out
        for text in ("a := 5", "let b = a + 1", "f(x) := x² + a", "g(x) = f(x + 1)", "A := [[1, 2], [3, 4]]", "u := [1; 1]", "v0 := 12", "mass := 2.5", "E := 200", "h(x, y) := x y + f(x)"):
            self.assertEqual(len(say(text, "Kept")), 1, text)
        for text, right in (("a b", "30"), ("ans + 1", "31"), ("f(3)", "14"), ("f'(3)", "6"), ("f''(3)", "2"), ("f(f(1))", "41"), ("g(2)", "14"), ("g'(2)", "6"), ("det(A)·a", "−10"), ("A u", "[[3], [7]]"), ("v_0 + v0 + v₀", "36"), ("mass·E", "500"),
                            ("E + e", "e + 200"), ("h(2, 3)", "15"), ("xsin(a)", None), ("sin(a)", "sin(5)"), ("2a²", "50"), ("a + 1", "6")):
            self.assertEqual(say(text), [right] if right else [], text)
        for text, title, right in (("f(x) = 9", "Solution", ["x = −2", "x = 2"]), ("derivative of f", "Derivative", ["d/dx(x² + 5) = 2x"]), ("∫ f(x) dx, 0…3", "Integral", ["∫[0…3] (x² + 5) dx = 24"]), ("a x = 10", "Solution", ["x = 2"]),
                                   ("x₁ + x₂ = 5, x₁ − x₂ = 1", "Solution", ["x₁ = 3,   x₂ = 2"]), ("x1 + x2 = 5, x1 − x2 = 1", "Solution", ["x₁ = 3,   x₂ = 2"])):
            self.assertEqual(say(text, title), right, text)
        say("a := a + 1")
        self.assertEqual(say("f(0)"), ["6"])                    # f follows a
        say("x := 3")
        self.assertEqual(say("x² = 4", "Solution"), ["x = −2", "x = 2"])
        self.assertEqual(say("x² + 1"), ["10"])
        self.assertEqual(say("∫ x² dx", "Integral"), ["∫ x² dx = x³/3 + C"])
        self.assertEqual(say("f(2)"), ["10"])
        for text in ("e := 3", "sin := 2", "k(x) := k(x) + 1", "a := b", "f(x, x) := 2", "a :=", "f(1, 2)", "h(1)"):
            with self.assertRaises(a.Problem, msg=text):
                say(text, "Kept")
        self.assertEqual(kept["a"]["is"], "6")
        for wrong in ({"a": 5}, {"a": {"is": 5}}, {"a b": {"is": "1"}}, {"f": {"of": ["xx"], "is": "1"}}, {"f": {"of": "x", "is": "1"}}, [], "a", {"a": {"of": [], "is": "("}}):
            self.assertEqual([card["text"] for card in a.answers("1 + 1", ENGLISH, wrong)if "text" in card], ["2"])

    def test_exact_or_decimal(self):
        """Every answer comes with both, and they mean the same."""
        def both(text, title):
            box = next(card["box"] for card in ask(text) if card.get("title") == title)
            return [a.flat(a.sums.pick(box, near)) for near in (False, True)]
        for text, title, exact, near in (("1/3 + √2", "Result", "1/3 + √(2)", "1.747546896"), ("2x² − 3x − 7 = 0", "Solution", "x = 3/4 − √(65)/4  ≈ −1.26556443707464", "x ≈ −1.265564437"), ("8x = 3", "Solution", "x = 3/8 = 0.375", "x = 0.375"),
                                         ("inverse [[2, 1], [1, 2]]", "Inverse", "[[2/3, −1/3], [−1/3, 2/3]]", "[[0.666667, −0.333333], [−0.333333, 0.666667]]"), ("∫ x²/3 dx", "Integral", "∫ x²/3 dx = x³/9 + C", "∫ x²/3 dx ≈ 0.1111111111x³ + C"),
                                         ("∫ x/2 dx", "Integral", "∫ x/2 dx = x²/4 + C", "∫ x/2 dx = 0.25x² + C"), ("x² < 2", "Solution", "−√(2) < x < √(2)", "−1.414213562 < x < 1.414213562"), ("x² = 4", "Solution", "x = −2", "x = −2")):
            self.assertEqual(both(text, title), [exact, near], text)
        random.seed(8)
        for _ in range(40):
            e = random_formula(3)
            worth = a.nearly(e)
            for at in (.7, 1.9):
                exact, near = (complex(v.subs(x, at).evalf(20)) for v in (e, worth))
                self.assertLessEqual(abs(exact - near), 1e-6 * max(1, abs(exact)), str(e))
        long = next(card["long"] for card in ask("√2") if card.get("long"))
        self.assertEqual(long, "1.41421356237309504880168872420969807856967187537694807317668")

    def test_latex(self):
        for text, title, right in (("x²/3 + √x", "You typed", r"\sqrt{x} + \frac{x^{2}}{3}"), ("[[1, 2], [3, 4]]", "Result", r"\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}"), ("∫ x dx, 0…1", "Integral", r"\int_{0}^{1} x dx = \frac{1}{2}"),
                                   ("lim x→∞ 1/x", "Limit", r"\lim_{x\to \infty } \frac{1}{x} = 0"), ("∑ 1/n², n=1…∞", "Sum", r"\sum_{n=1}^{\infty } \frac{1}{n^{2}} = \frac{\pi ^{2}}{6}"), ("sin(θ)^2", "You typed", r"{\sin\left(\theta \right)}^{2}"),
                                   ("x² ≥ 9", "Solution", r"x \le -3 \text{or} x \ge 3")):
            box = next(card["box"] for card in ask(text) if card.get("title") == title)
            self.assertEqual(re.sub(" +", " ", a.sums.latex(box)).strip(), right, text)
        self.assertEqual(a.sums.latex("0,5E+20"), r"0{,}5\times 10^{20}")

    def test_matrices(self):
        one, two = "[[1, 2, 0], [3, 4, 1], [2, 0, 5]]", "[[2, 1, 0], [0, 1, 7], [1, 1, 1]]"
        given = value(one)
        self.assertEqual(value(texts(f"inverse {one}", "Inverse")[0]) * given, s.eye(3))
        self.assertEqual(texts(f"det({one})·det({two})")[0], texts(f"det({one}·{two})")[0])
        self.assertEqual(texts("[1,2,3] · [4,5,6]")[0], "32")
        self.assertEqual(texts("[1,2,3] × [4,5,6]")[0], "[[−3, 6, −3]]")
        self.assertEqual(texts("[1,2;3,4]ᵀ")[0], "[[1, 3], [2, 4]]")
        self.assertEqual(texts("‖[3,4]‖ + 1")[0], "6")
        for how, order in (("LU", "PLU"), ("QR", "QR"), ("diagonalise", None)):
            text = "[[2, 1], [1, 2]]" if how == "diagonalise" else "[[0, 2, 1], [3, 4, 1], [1, 1, 1]]"
            part = {card["title"]: value(card["text"]) for card in ask(f"{how} {text}")[1:]}
            whole = part["P"] * part["D"] * part["P"].inv() if order is None else s.prod([part[c] for c in order if c in part], start=s.eye(3))
            self.assertEqual(whole.applyfunc(s.simplify), value(text), how)
        for answer in texts("eigenvalues [[2, 1], [1, 2]]"):
            number, vector = re.fullmatch(r"λ = (\S+),  vector (.+)", answer.strip()).groups()
            self.assertEqual(value("[[2, 1], [1, 2]]") * value(vector), value(number) * value(vector))

    def test_statistics(self):
        """Against Python's own statistics, and against tables in books."""
        import statistics as known
        data = [3, 5, 5, 8, 12, 4.5]
        said = ", ".join(map(str, data))
        for name, right in (("mean", known.mean), ("median", known.median), ("mode", known.mode), ("stdev", known.stdev), ("pstdev", known.pstdev), ("var", known.variance), ("pvar", known.pvariance)):
            self.assertAlmostEqual(float(value(f"{name}({said})")), float(right(data)), 9, name)
        first, second = [1, 2, 3, 5], [2, 4, 7, 8]
        slope, start = known.linear_regression(first, second)
        self.assertAlmostEqual(float(value(f"corr({first}, {second})")), known.correlation(first, second), 9)
        line = value(texts(f"linreg {first}, {second}", "Line of best fit")[0].split("=")[1])
        self.assertAlmostEqual(float(line.subs(x, 0)), start, 9)
        self.assertAlmostEqual(float(line.coeff(x)), slope, 9)
        for text, right in (("P(X ≤ 1.96), X ~ N(0, 1)", .9750021), ("P(50 < X < 70), X ~ N(60, 10)", .6826895), ("P(70 > X), X ~ N(60, 10)", .8413447), ("P(X = 3), X ~ B(10, 1/2)", .1171875),
                            ("P(X < 3), X ~ B(10, 1/2)", 56 / 1024), ("P(X ≥ 3), X ~ B(10, 1/2)", 1 - 56 / 1024), ("P(2 ≤ X < 5), X ~ Po(3)", .6161150), ("P(X ≥ 3.841459), X ~ χ²(1)", .05), ("P(X ≤ 1.812461), X ~ t(10)", .95),
                            ("P(X ≤ -1.812461), X ~ t(10)", .05), ("P(X ≥ 3.708265), X ~ F(3, 10)", .05), ("P(X ≤ 2), X ~ Exp(1)", .8646647), ("P(X ≤ 3), X ~ Geo(1/2)", .875), ("P(X ≤ 3), X ~ U(1, 5)", .5)):
            self.assertAlmostEqual(float(value(re.split("[=≈]", texts(text, "Probability")[0])[-1])), right, 6, text)
        for text, right in (("P(X < a) = 0.975, X ~ N(0, 1)", 1.959964), ("P(X > a) = 5%, X ~ t(10)", 1.812461), ("P(X ≤ a) = 95%, X ~ χ²(2)", 5.991465), ("P(X ≤ a) = 0.5, X ~ B(10, 1/2)", 5)):
            self.assertAlmostEqual(float(value(texts(text, "Solution")[0].split("≈")[1])), right, 5, text)
        self.assertEqual(texts("ttest [5, 6, 7, 8], 5", "t value"), ["2.32379"])
        self.assertAlmostEqual(float(texts("ttest [5, 6, 7, 8], 5", "p value")[0]), .102728, 5)

    def test_sets_and_logic(self):
        for text, right in (("{1,2,3} ∪ {3,4}", "{1, 2, 3, 4}"), ("({1,2,3} ∩ {2,3,4}) ∖ {3}", "{2}"), ("{1,2} △ {2,3}", "{1, 3}"), ("2 ∈ {1,2}", "Yes"), ("2 ∉ {1,2}", "No"), ("{1,2} ⊂ {1,2}", "No"), ("{1,2} ⊆ {2,1}", "Yes"), ("{1} ∩ ∅", "∅")):
            self.assertEqual(texts(text)[0], right, text)
        self.assertEqual(texts("(p ∧ q) ⇒ p", "Result"), ["Always true"])
        self.assertEqual(texts("p ∧ ¬p", "Result"), ["Never true"])
        self.assertEqual(texts("¬(p ∨ q)", "Simplified"), ["¬p ∧ ¬q"])
        self.assertEqual(texts("p ⇒ q ⇒ r", "Truth table")[0].split("\n")[-2:], ["0\t0\t1\t1", "0\t0\t0\t1"])

    def test_what_was_wrong_once(self):
        numbers = ", ".join(map(str, range(1, 41)))
        self.assertAlmostEqual(float(value(f"percentile([{numbers}], 50)")), 20.5)
        self.assertAlmostEqual(float(texts("P(X > 10), X ~ N(0, 1)", "Probability")[0].split("E")[0]), 7.61985302416, 6)
        self.assertEqual(texts("p ⊕ q", "You typed"), ["p ⊕ q"])
        self.assertEqual(texts("p and not q", "You typed"), ["p ∧ ¬q"])
        self.assertEqual(texts("sum 1, 2, 3, 4", "Sum"), ["10"])
        self.assertEqual(texts("C(5, 2)")[0], "10")
        self.assertEqual(texts("P(5, 2)")[0], "20")
        self.assertEqual(texts("c(x + 1)")[0], "c·(x + 1)")
        self.assertEqual(texts("(1+2) ∈ {3}")[0], "Yes")
        self.assertEqual(texts("1, 2, 3, 4", "Quartiles"), ["7/4, 5/2, 13/4"])
        self.assertEqual(texts("percentile([1, 2, 3, 4], 25)")[-2:], ["1 3/4", "1.75"])
        self.assertEqual(ask("x^30 = 1")[12]["note"], "There are more.")
        self.assertEqual(texts("sin(30)", "If you meant degrees"), ["1/2 = 0.5"])
        self.assertEqual(texts("sin(30°)", "If you meant degrees"), [])
        self.assertEqual(texts("0.1 + 0.2")[0], "0.3")
        self.assertEqual(texts("confidence [5, 6, 7], 95"), texts("confidence [5, 6, 7], 95%"))
        self.assertEqual(texts("sinh(x)", "Zero when"), ["x = 0"])

    def test_numbers_of_other_languages(self):
        self.assertEqual(texts("2,5·2", style=GERMAN)[0], "5")
        self.assertEqual(texts("mean(2,5; 3,5) + 1", style=GERMAN)[0], "4")
        self.assertIn("As a decimal number", [card.get("title") for card in ask("1/4", GERMAN)])
        self.assertEqual(texts("1/4", "As a decimal number", GERMAN), ["0,25"])
        self.assertEqual(texts("x + y = 5; x − y = 1", "Solution", GERMAN), ["x = 3,   y = 2"])


class Robust(unittest.TestCase):
    def test_odd_input(self):
        """Only a Problem may come out, never anything else, and never late."""
        for text in ("", " ", "=", "==", "x=", "=x", "()", "[]", "[[]]", "[[1,2],[3]]", "{", "}", "{}", "{1,2", "‖", "‖‖", "⌊", "d/dx", "∫", "∑", "lim", "lim x→0", "det", "det()", "det(3)", "det([1,2])", "inverse [[1,2],[2,4]]", "0/0", "1/0", "0^-1",
                     "P(", "P(X)", "P(X<1)", "P(X<1), X ~ N(0, 0)", "P(X<1), X ~ B(-1, 2)", "corr([1],[2])", "corr([1,1],[2,3])", "mean()", "nCr(5)", "nCr(5,2,1)", "angle([0,0],[1,1])", "hello", "what is love", "x x x", "((((", "))))", "p ∧", "¬", "∧∨",
                     "[1,2]·[1,2,3]", "[1,2]×[3,4]", "[[1,2],[3,4]]^0.5", "[[1,2],[3,4]]^-1", "log(0)", "gamma(-1)", "zeta(1)", "root(4, 0)", "modinv(2, 4)", "fib(-1)", "y'", "y' = ", "linreg [1,1],[2,3]", "ttest [1], 2", "ttest [1,1], [1,1]",
                     "confidence [1], 95%", "confidence [1,2], 150%", "__import__('os')", "x.__class__", "\0", "ᵀ", "ᐧ", "א", "ぁ", "∇ 5", "∇· 5", "∇× [1]", "tangent x²", "polar 0", "charpoly 3", "svd 3", "identity(1000)", "identity(x)", "i = 2", "e = 3", "x" * 501, "(" * 200, "¬" * 450):
            with self.subTest(text):
                start = time.monotonic()
                try:
                    ask(text)
                except a.Problem as problem:
                    problem.what.format(**problem.facts)
                self.assertLess(time.monotonic() - start, 40)

    def test_nothing_freezes_it(self):
        for text in ("9^9^9", "5000!", "10^10000", "2^(2^20)", "nCr(5000, 2500)", "fib(20000)", "gamma(100000)", "x^1000 = 2", "det([[a,b,c,d],[b,c,d,a],[c,d,a,b],[d,a,b,c]])", "∫ e^(sin(x)) dx", "sin(x) = x/100"):
            with self.subTest(text):
                start = time.monotonic()
                try:
                    ask(text)
                except a.Problem:
                    pass
                self.assertLess(time.monotonic() - start, 60)

    def test_random_pieces(self):
        random.seed(11)
        pieces = list("0123456789xyzabi+-*/^()[]{},;=<>≤π√!%|·×ᵀ²⁻¹±°'∫∑∇ ") + ["sin(", "ln(", "det(", "d/dx ", "lim x→0 ", "corr(", "P(X<", "[1,2]", "[[1,2],[3,4]]", " mod ", "∞", "{1,2}", "∪", "∧", "¬"]
        end = time.monotonic() + 40
        for _ in range(1500):
            if time.monotonic() > end:
                break
            text = "".join(random.choice(pieces) for _ in range(random.randint(1, 12)))
            try:
                for card in ask(text):
                    self.assertTrue(card.keys() & {"graph", "space", "steps", "answer", "used", "decimals", "meant"} or card["title"] and card["text"].strip(), text)
            except a.Problem as problem:
                problem.what.format(**problem.facts)
            except Exception as problem:            # noqa: BLE001
                self.fail(f"{text!r}: {type(problem).__name__}: {problem}")


class Helper(unittest.TestCase):
    """The program beside the window."""

    def run_it(self, *lines):
        source = (OVERLAY / "usr/libexec/vatayana/algebra").read_text().replace('"/usr/share/vatayana"', repr(str(SHARE)))
        done = subprocess.run([sys.executable, "-B", "-c", source], input="".join(json.dumps({"text": line, "style": list(ENGLISH)}) + "\n" for line in lines), capture_output=True, text=True, timeout=100)
        return [json.loads(line) for line in done.stdout.splitlines()]

    def test_answers_one_after_the_other(self):
        said = self.run_it("1+1", "hello", "x² = 4")
        self.assertEqual(said[0], {"ready": True})
        self.assertEqual(said[1]["card"]["text"], "2")
        self.assertEqual(sum("problem" in one for one in said), 1)
        self.assertEqual(said[-1], {"done": True})

    def test_an_answer_that_is_too_long_to_draw(self):
        """Drawing two million letters held the window up for 24 seconds."""
        said = self.run_it("expand (x+y+z+1)^40", "expand (x+1)^300")
        self.assertEqual([one["problem"] for one in said if "problem" in one], ["The result is too big"])
        self.assertLess(max(len(json.dumps(one)) for one in said), 120000)
        self.assertEqual(said[-1], {"done": True})


try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QEvent, QLocale, QObject, Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QAbstractButton, QApplication, QLabel, QPushButton, QWidget
except ImportError:
    QApplication = None


@unittest.skipUnless(QApplication, "needs PyQt6")
class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        home = patch.dict(os.environ, {"HOME": folder.name, "XDG_CONFIG_HOME": folder.name + "/config", "LANGUAGE": "en"})
        home.start()
        cls.addClassCleanup(home.stop)
        cls.app = QApplication.instance() or QApplication([])
        helper = Path(folder.name) / "algebra"
        helper.write_text((OVERLAY / "usr/libexec/vatayana/algebra").read_text().replace("#!/usr/bin/python3 -I", f"#!{sys.executable} -B").replace('"/usr/share/vatayana"', repr(str(SHARE))))
        helper.chmod(0o755)
        cls.it = {"__name__": "calculator"}
        source = (OVERLAY / "usr/bin/vatayana-calculator").read_text().replace('"/usr/share/vatayana"', repr(str(SHARE)))
        exec(compile(source, "vatayana-calculator", "exec"), cls.it)
        import vatayana_ask
        vatayana_ask.ALGEBRA = str(helper)
        cls.it |= {"Card": vatayana_ask.Card, "Plot": vatayana_ask.Plot}

    def open(self, where="en_GB"):
        QLocale.setDefault(QLocale(where))
        self.it["settings"]().clear()
        window = self.it["Calculator"]("algebra")
        window.show()
        window.activateWindow()
        self.app.processEvents()
        self.addCleanup(window.close)
        return window

    def answer(self, page, text):
        page.text.setText(text)
        QTest.keyClick(page.text, Qt.Key.Key_Return)
        self.wait(page)
        return [card.text for card in page.findChildren(self.it["Card"]) if card.isVisibleTo(page)]

    def wait(self, page):
        end = time.monotonic() + 60
        while page.waiting is not None and time.monotonic() < end:
            QTest.qWait(30)
        self.assertIsNone(page.waiting)
        QTest.qWait(60)                         # new cards appear a moment later

    def test_question_and_answer(self):
        page = self.open().page
        self.assertIn("x = 2", self.answer(page, "x² − 5x + 6 = 0"))
        self.assertTrue(page.findChildren(self.it["Plot"]))
        self.assertEqual(self.answer(page, "hello"), [])
        self.assertIn("hello", page.state.text())
        QTest.keyClick(page.text, Qt.Key.Key_Escape)
        self.assertEqual(page.text.text(), "")
        self.assertEqual(page.list.count(), 0)

    def test_steps_open_and_close(self):
        page = self.open().page
        self.answer(page, "x² − 5x + 6 = 0")
        card = next(card for card in page.findChildren(self.it["Card"]) if hasattr(card, "show_way"))
        self.assertEqual(card.text, "x = 3")                # below the last solution
        self.assertEqual(card.show_way.text(), "Show steps")
        card.show_way.setFocus()
        QTest.keyClick(card.show_way, Qt.Key.Key_Space)
        QTest.qWait(50)
        self.assertTrue(card.way.isVisible())
        said = [label.text() for label in card.way.findChildren(QLabel)]
        self.assertIn("A product is zero when one of its factors is zero.", said)
        self.assertEqual(card.show_way.text(), "Hide steps")
        card.show_way.click()
        self.assertFalse(card.way.isVisible())

    def test_kept_values_stay(self):
        page = self.open().page
        self.assertTrue(page.kept.isHidden())
        self.answer(page, "a := 5")
        self.answer(page, "f(x) := x²/2.5")
        self.assertEqual([key.text() for key in page.kept.findChildren(QAbstractButton) if key.isVisible()], ["a = 5", "f(x) = x²/2.5"])
        self.answer(page, "f(a) + 1/4")
        self.assertEqual(page.state.text(), "With f(x) = x²/2.5,   a = 5")
        self.assertIn("10.25", self.answer(page, "f(a) + 1/4"))             # decimals were typed, so they're shown
        self.assertIn("11.25", self.answer(page, "ans + 1"))
        self.assertTrue(page.exact.isChecked() or page.decimal.isChecked())
        self.answer(page, "1/3 + 1/4")
        self.assertTrue(page.exact.isChecked())
        page.window().close()
        again = self.it["Calculator"]("algebra")
        self.addCleanup(again.close)
        kept = again.page.kept
        self.assertEqual(kept.line("f"), "f(x) = x²/2.5")
        actions = kept.menu("f").actions()
        actions[0].trigger()
        self.assertEqual((again.page.text.text(), again.page.text.cursorPosition()), ("f()", 2))
        actions[1].trigger()
        self.assertEqual(again.page.text.text(), "f(x) := x²/2.5")
        actions[2].trigger()
        self.assertEqual(list(kept.all), ["a"])
        kept.forget()
        self.assertTrue(kept.isHidden())
        for wrong in ("[", "5", '{"a": 1}', '{"a": {"is": "1"}}'):
            self.it["settings"]().setValue("kept", wrong)
            other = self.it["Calculator"]("algebra")
            self.assertEqual(other.page.kept.all, {})
            other.close()

    def test_no_card_is_a_window_of_its_own(self):
        """A card that's shown before it has its place in the page flashes up beside the calculator."""
        page, seen = self.open().page, []

        class Watch(QObject):
            def eventFilter(self, it, event):
                if event.type() == QEvent.Type.Show and isinstance(it, QWidget) and it.isWindow():
                    seen.append(type(it).__name__)
                return False

        watch = Watch()
        QApplication.instance().installEventFilter(watch)
        self.addCleanup(QApplication.instance().removeEventFilter, watch)
        for text in ("x² − 5x + 6 = 0", "area between x² and x + 2", "2^2000", "z = x² + y²", "a := 5", "derivitive of x²", "1/3 + 1/4"):
            self.answer(page, text)
        page.turn(True)
        page.turn(False)
        self.it["settings"]().setValue("kept", '{"a": {"of": [], "is": "5"}}')          # and nothing flashes up while a page is made
        other = self.it["Calculator"]("algebra")
        self.addCleanup(other.close)
        for mode in ("standard", "scientific", "graphing", "programmer", "date", "space", "length", "algebra"):
            other.go(mode)
            QTest.qWait(50)
        self.assertEqual([name for name in seen if name != "Calculator"], [])

    def test_did_you_mean(self):
        page = self.open().page
        self.assertTrue(page.meant.isHidden())
        self.answer(page, "derivitive of x²")
        self.assertEqual(page.meant.text(), "Did you mean “derivative of x²”?")
        self.assertTrue(page.meant.isVisible())
        page.meant.setFocus()
        QTest.keyClick(page.meant, Qt.Key.Key_Space)
        self.assertEqual(page.text.text(), "derivative of x²")
        self.assertTrue(page.meant.isHidden())
        self.assertIn("d/dx(x²) = 2x", self.answer(page, "derivative of x²"))
        self.answer(page, "x2 + 3x")                        # answered as it was typed, and the other way offered
        self.assertIn("x² + 3x", page.meant.text())
        self.answer(page, "x² + 3x")
        self.assertTrue(page.meant.isHidden())

    def test_earlier_questions(self):
        page = self.open().page
        up, down = (lambda key=key: QTest.keyClick(page.text, key) or page.text.text() for key in (Qt.Key.Key_Up, Qt.Key.Key_Down))
        self.assertFalse(page.text.look.isVisible())
        up()                                                    # there are none yet
        for text in ("1 + 1", "2 + 2", "1 + 1", "3 + 3"):
            self.answer(page, text)
        page.text.setText("4 +")
        self.assertEqual([up(), up(), up(), up()], ["3 + 3", "1 + 1", "2 + 2", "2 + 2"])
        self.assertEqual([down(), down(), down(), down()], ["1 + 1", "3 + 3", "4 +", "4 +"])
        page.window().close()
        again = self.it["Calculator"]("algebra")
        self.addCleanup(again.close)
        self.assertEqual(again.page.text.earlier, ["2 + 2", "1 + 1", "3 + 3"])
        self.assertEqual([action.text() for action in again.page.text.menu().actions()][:3], ["3 + 3", "1 + 1", "2 + 2"])
        self.assertFalse(again.page.findChildren(self.it["Card"]))                  # and the page is empty
        again.page.text.forget()
        for wrong in ("[", "5", '{"a": 1}', '[1, null, "x"]'):
            self.it["settings"]().setValue("questions", wrong)
            other = self.it["Calculator"]("algebra")
            self.assertEqual(other.page.text.earlier, ["x"] if "x" in wrong else [])
            other.close()

    def test_exact_decimal_and_copying(self):
        page = self.open().page
        self.assertTrue(page.forms.isHidden())
        self.assertIn("1/3 + √(2)", self.answer(page, "1/3 + √2"))
        self.assertTrue(page.forms.isVisible())
        first, second = [card for card in page.findChildren(self.it["Card"])][-2:]
        second.digits.click()
        self.assertTrue(second.text.startswith("1.74754689570642838213"))
        QTest.keyClick(page.text, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(first.text, "1.747546896")
        self.assertFalse(second.isVisible())                    # it would only say the same again
        self.assertIn("x ≈ 1.414213562", self.answer(page, "x² = 2"))
        page.exact.click()
        self.assertIn("x = √(2)  ≈ 1.4142135623731", " ".join(card.text for card in page.findChildren(self.it["Card"])))
        card = next(card for card in page.findChildren(self.it["Card"]) if hasattr(card, "steps"))
        menu = card.copies.menu()
        menu.aboutToShow.emit()
        said = []
        for action in menu.actions():
            action.trigger()
            said.append(self.app.clipboard().text() or self.app.clipboard().image())
        self.assertEqual(said[0], card.text)
        self.assertTrue(said[1].startswith(r"x = \sqrt{2}"), said[1])
        self.assertGreater(said[2].width(), 200)
        self.assertGreater(len({said[2].pixel(x, y) for x in range(0, 200, 3) for y in range(0, said[2].height(), 3)}), 1)         # not empty
        self.assertIn("\n1. ", said[3])

    def test_the_graph_shows_where_it_is_zero(self):
        page = self.open().page
        self.answer(page, "x⁴ − 5x² + 4 = 0")
        left, right, low, high = page.findChildren(self.it["Plot"])[0].bounds()
        self.assertTrue(-6 < left < -2 and 2 < right < 6 and low < 0 and high < 400, (left, right, low, high))

    def test_a_question_that_takes_too_long(self):
        page = self.open().page
        page.clock.setInterval(1)
        page.text.setText("∫ e^(sin(x)) dx")
        page.ask()
        self.wait(page)
        self.assertIn("too long", page.state.text())
        page.clock.setInterval(45000)
        self.assertEqual(self.answer(page, "1+1"), ["2"], page.state.text())

    def test_the_helper_was_closed(self):
        page = self.open().page
        page.text.setText("∫ e^(sin(x)) dx")
        page.ask()
        page.worker.kill()
        self.wait(page)
        self.assertIn("too much", page.state.text())
        self.assertEqual(self.answer(page, "1+1"), ["2"], page.state.text())

    def test_every_symbol_works(self):
        """The example of every key gives an answer, in both ways to write numbers, and the key types a part of it."""
        for where, style in (("en_GB", ENGLISH), ("de_DE", GERMAN)):
            page = self.open(where).page
            for group, keys in page.GROUPS:
                for shown, typed, back, name, example in keys:
                    with self.subTest(key=shown, where=where):
                        self.assertTrue(ask(page.local(example), style))
                        page.text.clear()
                        page.put(page.local(typed), back)
                        self.assertEqual(page.text.cursorPosition(), len(page.local(typed)) - back)
                        self.assertNotIn(page.text.text()[page.text.cursorPosition():][:1], tuple("abcdefghijklmnopqrstuvwxyz"))

    def test_what_is_selected_goes_into_the_brackets(self):
        page = self.open().page
        page.text.setText("x + 1")
        page.text.selectAll()
        page.put("√()", 1)
        self.assertEqual(page.text.text(), "√(x + 1)")

    def test_a_narrow_window(self):
        window = self.open()
        window.resize(380, 600)
        QTest.qWait(100)
        self.assertLess(window.width(), 420)
        for key in window.page.sheets[0][1]:
            self.assertLessEqual(key.mapTo(window, key.rect().topRight()).x(), window.width())

    def test_to_the_graph(self):
        window = self.open()
        page = window.page
        self.answer(page, "x² − 4")
        page.graph(["x² − 4"])
        self.assertIn("x² − 4", [row.text.text() for row in window.page.rows])
        window.go("algebra")
        self.answer(page, "x² − y²")
        next(button for button in page.findChildren(QPushButton) if button.text() == "Open in 3D graphing").click()
        self.assertTrue(window.page.space)
        self.assertIn("z = x² − y²", [row.text.text() for row in window.page.rows])


if __name__ == "__main__":
    unittest.main()
