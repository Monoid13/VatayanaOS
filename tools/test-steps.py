"""Run with python3 tools/test-steps.py. Do the steps in the calculator's Algebra lead to the right answer, and is there nothing wrong on the way?"""
import random
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True              # everything in overlay/ ends up in the ISO
OVERLAY = Path(__file__).resolve().parents[1] / "overlay"
sys.path.insert(0, str(OVERLAY / "usr/share/vatayana"))
import sympy as s  # noqa: E402
import vatayana_algebra as algebra  # noqa: E402
import vatayana_steps as steps  # noqa: E402
from vatayana_calculator import flat  # noqa: E402

EQUATIONS = """2x + 3 = 11 | 4
3(x − 2) = 5x + 4 | −5
x² − 5x + 6 = 0 | 2 3
x² = 9 | −3 3
2x² − 3x − 7 = 0 | 3/4−√65/4 3/4+√65/4
x² + 2x + 5 = 0 | −1+2i −1−2i
(x−1)(x+2) = 0 | −2 1
(x − 3)² = 16 | −1 7
x³ − 6x² + 11x − 6 = 0 | 1 2 3
x³ = 4x | −2 0 2
x⁴ − 5x² + 4 = 0 | −2 −1 1 2
x⁴ − 6x² + 7 = 0 | √(3−√2) −√(3−√2) √(3+√2) −√(3+√2)
x/2 + x/3 = 5 | 6
1/x + 1/(x−1) = 3/2 | 1/3 2
(x²−1)/(x−1) = 3 | 2
(x²−1)/(x−1) = 2 |
2^x = 8 | 3
3·2^(x+1) = 24 | 2
e^(2x) − 3e^x + 2 = 0 | 0 ln(2)
5^(2x) = 5^x + 20 | 1
2^x = 3^(x−1) | ln(3)/(ln(3)−ln(2))
ln(x) + ln(x−1) = ln(2) | 2
2ln(x) = ln(9) | 3
log(x) = 2 | 100
log₂(x+1) = 3 | 7
ln(x)² = 4 | e^2 e^(−2)
√(x+3) = x − 3 | 6
√x + x = 6 | 4
√(2x+1) = 3 | 4
√x = −2 |
|2x−1| = 5 | −2 3
|x − 1| = 2x | 1/3
|x| = −1 |
x³ = 8 | 2 −1+√3i −1−√3i
x² = 0 | 0
1/x = 0 |
0.5x + 1.2 = 3 | 3.6
2/(x+1) = 4 | −1/2
x + 1 = x |
asin(x) = π/6 | 1/2
(x+2)² = 7 | √7−2 −√7−2""".splitlines()
# Several ways to have the same answer again after a turn: what counts is that all of them fit
TURNING = ("sin(x) = 1/2", "sin(x) = −1/2", "2cos(2x) = 1", "tan(x) = 1", "2sin(x)² + sin(x) = 1", "cos(x) = 0", "cos(x)² = 1", "tan(3x) = √3", "sin(x + π/3) = 1")
OTHERS = {
    "Derivative": ("x³ − 4x + 1", "x² sin(x)", "sin(3x²)", "(x²+1)/(x−1)", "e^(2x) cos(x)", "ln(x² + 1)", "x^x", "√(1−x²)", "1/x", "tan(x)", "x e^x ln(x)", "2^x", "sin(x)³", "1/(x²+1)", "atan(2x)", "5", "cosh(x)/x", "(3x+1)⁵", "|x|"),
    "Integral": ("x²", "3x² − 2x + 5", "x e^x", "x cos(x²)", "e^x sin(x)", "ln(x)", "1/(x²−1)", "sin(x)²", "tan(x)", "1/(x²+4)", "x³ e^(x²)", "1/√(9−x²)", "x² e^x", "(2x+1)⁵", "1/x", "cos(3x)", "x/(x²+1)", "atan(x)"),
}


def ask(question):
    """(the cards, {title: its steps})"""
    cards = list(algebra.answers(question))
    return [card for card in cards if "title" in card], {card["to"]: card["steps"] for card in cards if "steps" in card}


def say(step):
    return step["say"].format(**step["facts"])


class Ends(unittest.TestCase):
    """Where the steps end is known from elsewhere."""

    def test_equations(self):
        for line in EQUATIONS:
            question, right = line.split("|") if line.count("|") == 1 else line.rsplit("|", 1)
            with self.subTest(question):
                cards, ways = ask(question)
                self.assertIn("Solution", ways, cards)
                way = ways["Solution"]
                reader = algebra.Question("1")
                right = [complex(s.N(reader.read(value))) for value in right.split()]
                if not right:
                    self.assertEqual(way[-1]["say"], "So there's no solution.")
                    self.assertEqual([card["text"] for card in cards if card["title"] == "Solution"], ["There's no solution"])
                    continue
                self.assertEqual(way[-1]["say"], "That's the answer.")
                found = [complex(s.N(reader.read(value.replace("x = ", "")))) for value in re.split(r",\s+", flat(way[-1]["box"]))]
                self.assertEqual(len(found), len(right), way[-1])
                for value in right:
                    self.assertLess(min(abs(value - other) for other in found), 1e-9)

    def test_nothing_wrong_on_the_way(self):
        """Every equation in between, that says what x is, holds for one of the solutions or is taken back later."""
        for line in EQUATIONS[:20]:
            question = line.rsplit("|", 1)[0]
            way = ask(question)[1]["Solution"]
            if any("doesn't fit" in step["say"] or "always more" in step["say"] for step in way):
                continue
            final = re.split(r",\s+", flat(way[-1]["box"])) if "box" in way[-1] else []
            for step in way[1:-1]:
                text = flat(step["box"]) if "box" in step else ""
                if re.fullmatch(r"x = −?[\d/]+", text):
                    self.assertIn(text, final, question)

    def test_turning(self):
        x, n = s.Symbol("x"), steps.n
        for question in TURNING:
            with self.subTest(question):
                way = ask(question)[1]["Solution"]
                reader, (left, right) = algebra.Question("1"), question.split("=")
                gap = reader.read(left) - reader.read(right)
                for value in re.split(r",\s+", flat(way[-1]["box"])):
                    value = reader.read(value.replace("x = ", "")).subs(s.Symbol("n"), n)
                    for k in (-1, 0, 3):
                        self.assertLess(abs(complex(s.N(gap.subs(x, value.subs(n, k))))), 1e-9)

    def test_systems(self):
        for question, right in (("x + y = 5, x − y = 1", ["x = 3,   y = 2"]), ("x + y + z = 6, 2x − y + z = 3, x + 2y − z = 2", ["x = 1", "y = 2", "z = 3"]), ("y = x², y = x + 2", ["x = −1,   y = 1", "x = 2,   y = 4"]), ("x² + y² = 25, x + y = 7", ["x = 3,   y = 4"]),
                                ("2y + x = 4, 3x = 6", ["x = 2", "y = 1"]), ("x + y = 1, x + y = 3", ["The last line can never be true. So there's no solution."])):
            with self.subTest(question):
                way = ask(question)[1]["Solution"]
                text = "\n".join(say(step) + " " + flat(step.get("box", "")) for step in way)
                for part in right:
                    self.assertTrue(part in text or all(piece in text for piece in re.split(r",\s+", part)), text)

    def test_formulas(self):
        for title, formulas in OTHERS.items():
            for formula in formulas:
                question = f"{'d/dx' if title == 'Derivative' else '∫'} {formula}"
                with self.subTest(question):
                    cards, ways = ask(question)
                    if formula == "5":
                        continue
                    self.assertIn(title, ways)
                    answer = next(card["text"] for card in cards if card["title"] == title)
                    if title == "Derivative":           # the last line is the answer
                        self.assertEqual(flat(ways[title][-1]["box"]), answer)
                    else:
                        self.assertEqual(flat(ways[title][-1]["box"]), answer)

    def test_the_rest(self):
        for question, title, last in (
                ("∫ x² dx; 0…3", "Integral", "= 9"), ("∫ e^(−x) dx; 0…∞", "Integral", "= 1"), ("∫ 1/x dx; 1…e", "Integral", "= 1"), ("lim x→0 sin(x)/x", "Limit", "= 1"), ("lim x→2 (x²−4)/(x−2)", "Limit", "= 4"),
                ("lim x→∞ (3x²+1)/(2x²−x)", "Limit", "= 3/2"), ("lim x→0 (1−cos(x))/x²", "Limit", "= 1/2"), ("lim x→∞ ln(x)/x", "Limit", "= 0"), ("det [[1,2],[3,4]]", "Determinant", "= −2"), ("det [[2,0,1],[1,3,2],[1,1,4]]", "Determinant", "= 18"),
                ("inverse [[1,2],[3,4]]", "Inverse", "[[−2, 1], [3/2, −1/2]]"), ("rref [[1,2,3],[4,5,6]]", "Row-reduced", "[[1, 0, −1], [0, 1, 2]]"), ("3, 5, 8, 12", "Average", "= 7"), ("3, 5, 8, 12", "Median", "= 13/2"), ("2, 4, 6", "Standard deviation of a sample", "= 2"),
                ("linreg [1,2,3],[2,4,7]", "Line of best fit", "y = 5x/2 − 2/3"), ("2 + 3 × (4 − 1)²", "Result", "29"), ("1/2 + 3/4 × 2/3", "Result", "1"), ("(1/2 − 1/3) ÷ 5", "Result", "1/30"), ("−2² + √9", "Result", "−1"), ("10 − 4 − 3", "Result", "3"),
                ("24 ÷ 4 ÷ 2", "Result", "3"), ("2^3^2 − 500", "Result", "12"), ("factor x² + 5x + 6", "Factorised", "(x + 2)·(x + 3)"), ("factor 4x² − 9", "Factorised", "(2x − 3)·(2x + 3)"), ("factor 6x³y − 9x²y²", "Factorised", "3x²·y·(2x − 3y)"),
                ("complete the square x² + 6x + 2", "Completed square", "(x + 3)² − 7"), ("complete the square 2x² − 8x + 3", "Completed square", "2(x − 2)² − 5"), ("divide x³ − 1 by x − 1", "Result", "= 0")):
            with self.subTest(question, title=title):
                self.assertTrue(flat(ask(question)[1][title][-1]["box"]).endswith(last), ask(question)[1][title][-1])
        self.assertEqual(ask("gcd 48, 18")[1]["Greatest common divisor"][-1]["facts"], {"a": "6"})

    def test_never_to_another_answer(self):
        """If the other way gives something else, there are no steps."""
        x = s.Symbol("x")
        shape = algebra.Shape(algebra.sums.Style())
        for work in (lambda: steps.equation(shape, s.Eq(x ** 2, 9), x, [s.Integer(3)]), lambda: steps.derivative(shape, x ** 2, x, 1, 3 * x), lambda: steps.integral(shape, x ** 2, x, None, x ** 3), lambda: steps.limit(shape, s.sin(x) / x, x, s.Integer(0), "+-", s.Integer(2)),
                     lambda: steps.determinant(shape, s.Matrix([[1, 2], [3, 4]]), s.Integer(5)), lambda: steps.factor(shape, x ** 2 - 1, x ** 2 - 2)):
            self.assertRaises(steps.Stuck, work)

    def test_places_where_it_divides_by_zero(self):
        texts = [card["text"] for card in ask("(x² − 4)/(x − 2) = 4")[0]]
        self.assertIn("There's no solution", texts)
        self.assertFalse([text for text in texts if "≈" in text])


class Robust(unittest.TestCase):
    def test_random_pieces(self):
        """Whatever has steps can be shown, and nothing else goes wrong."""
        rnd = random.Random(11)
        pieces = ["x", "x²", "2x", "3", "−", "+", "sin(x)", "e^x", "√x", "|x−1|", "ln(x)", "/(x+1)", "(x−2)", "1/x", "=", " = 0", "2^x"]
        shown = 0
        for _ in range(120):
            question = rnd.choice(("", "", "d/dx ", "∫ ", "lim x→0 ")) + " ".join(rnd.choice(pieces) for _ in range(rnd.randint(1, 5)))
            with self.subTest(question):
                try:
                    _cards, ways = ask(question)
                except algebra.Problem:
                    continue
                for way in ways.values():
                    shown += 1
                    for step in way:
                        self.assertNotIn("{", say(step))
                        self.assertNotIn("None", flat(step.get("box", "")))
        self.assertGreater(shown, 20)


if __name__ == "__main__":
    unittest.main()
