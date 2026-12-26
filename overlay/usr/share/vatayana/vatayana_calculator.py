"""What the calculator works out, without any window: sums, whole numbers in other bases, dates, units and exchange rates.

Nothing typed or downloaded is ever run as a program: it's read letter by letter here. Everything has a limit, so no sum
can freeze the computer. tools/test-calculator.py checks it all.
"""
import calendar
import datetime
import decimal
import json
import math
import os
import re
import tempfile
import time
import unicodedata
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

LONGEST = 500                   # letters in one sum
DEEPEST = 50                    # brackets inside brackets
TRAPS = [decimal.DivisionByZero, decimal.Overflow, decimal.InvalidOperation]


def digits(count, biggest=9999):
    return decimal.Context(prec=count, Emax=biggest, Emin=-biggest, rounding=decimal.ROUND_HALF_EVEN, traps=TRAPS)


# Results are shown with up to 32 digits. Working with twice as many keeps mistakes out of sight.
WORK, FINE, WHOLE = digits(64), digits(150, 99999), digits(20100, 99999)
ZERO, ONE = Decimal(0), Decimal(1)


class Problem(Exception):
    """Something to tell the person. The window translates the text and fills in the facts."""

    def __init__(self, what, unfinished=False, **facts):
        super().__init__(what)
        self.what, self.unfinished, self.facts = what, unfinished, facts


def unfinished():
    return Problem("This isn't finished yet", unfinished=True)


def no_answer():
    return Problem("This has no answer")


def too_big():
    return Problem("The result is too big")


def by_zero():
    return Problem("You can't divide by zero")


# Numbers as people write them

class Style(NamedTuple):
    """How a language writes numbers: 1,234.5 or 1.234,5. Some only start grouping at 10.000."""
    point: str = "."
    group: str = ","
    least: int = 4


SPACES = " \u00a0\u202f\u2009'’"


def plain(text):
    """Wide letters, as Chinese keyboards type them, and other digits become ordinary ones."""
    out = []
    for c in text:
        if "\uff01" <= c <= "\uff5e":
            c = chr(ord(c) - 0xfee0)
        elif not c.isascii():
            c = str(unicodedata.decimal(c, c))
        out.append({"٫": ".", "٬": "'"}.get(c, c))
    return "".join(out)


def read_number(text, style=Style()):
    """1,234.5 and 1.234,5 are both understood. If it can be read in two ways, the language decides."""
    found = re.fullmatch(rf"([\d.,{SPACES}]*)(?:[eE]([+\-−]?\d+))?", text)
    if not found or not re.search(r"\d", found[1]):
        raise Problem("“{text}” isn't a number", text=text)
    body, power = found[1], (found[2] or "0").replace("−", "-")
    marks = [c for c in body if c in ".,"]
    if len(set(marks)) == 2:
        point = marks[-1]
    elif len(marks) == 1 and (marks[0] == style.point or marks[0] != style.group or not re.search(rf"^[1-9]\d{{0,2}}[{marks[0]}]\d{{3}}$", body)):
        point = marks[0]
    else:
        point = None
    whole, _, part = body.partition(point) if point else (body, "", "")
    groups = re.split(rf"[.,{SPACES}]", whole)
    if not part.isdigit() and part or len(groups) > 1 and (not 1 <= len(groups[0]) <= 3 or any(len(g) != 3 for g in groups[1:])):
        raise Problem("“{text}” isn't a number", text=text)
    if len(power) > 6:
        raise too_big()
    try:
        return WORK.create_decimal(f"{''.join(groups) or 0}.{part or 0}E{power}")
    except decimal.Overflow:
        raise too_big() from None


def grouped(whole, style):
    if len(whole) < style.least:
        return whole
    return re.sub(r"(?<=\d)(?=(\d{3})+$)", lambda _: style.group, whole)


def show(value, style=Style(), count=32, powers=False, groups=True):
    """A number for people. Very big and very small ones are written like 1.5E+40."""
    value = digits(count).plus(value)
    if not value:
        return "0"
    sign, figures, _ = value.as_tuple()
    figures = "".join(map(str, figures)).rstrip("0")
    size = value.adjusted()
    if powers or size >= count or size < -7 and len(figures) - 1 - size > count:
        text = figures[0] + (style.point + figures[1:] if figures[1:] else "") + f"E{'+' if size >= 0 else '−'}{abs(size)}"
    else:
        whole = figures[:size + 1].ljust(size + 1, "0") if size >= 0 else "0"
        part = figures[size + 1:] if size >= 0 else "0" * (-size - 1) + figures
        text = (grouped(whole, style) if groups else whole) + (style.point + part if part else "")
    return ("−" if sign else "") + text


# Functions, with 64 correct digits

def make_pi(count=140):
    one = 10 ** (count + 10)

    def arc(n):                 # the angle whose tangent is 1/n
        total = term = one // n
        k = 1
        while term:
            term //= -n * n
            k += 2
            total += term // k
        return total
    return Decimal(4 * (4 * arc(5) - arc(239))).scaleb(-(count + 10), WHOLE)


PI = FINE.plus(make_pi())
E = FINE.exp(ONE)
TURNS = {"degrees": Decimal(360), "gradians": Decimal(400)}


def series(x, first, start):
    """x, or 1, and then the well-known sum for sine and cosine."""
    total, term, k = first, first, start
    square = FINE.multiply(x, x)
    while term and term.adjusted() > total.adjusted() - 100:
        term = FINE.divide(FINE.multiply(term, -square), Decimal(k * (k + 1)))
        total = FINE.add(total, term)
        k += 2
    return total


def quarter(x, angle):
    """Which quarter of the circle, and how far into it."""
    if abs(x) >= Decimal("1e40"):
        raise Problem("This number is too big for an angle")
    if angle in TURNS:
        turn = TURNS[angle]
        x = WHOLE.remainder(x, turn)
        n, rest = divmod(x + turn if x < 0 else x, turn / 4)
        return int(n) % 4, FINE.divide(FINE.multiply(rest, 2 * PI), turn)
    with decimal.localcontext(FINE):
        half = PI / 2
        n = int((x / half).to_integral_value(decimal.ROUND_FLOOR))
        rest, near = x - n * half, Decimal("1e-55") * max(ONE, abs(x))
        if half - rest < near:
            n, rest = n + 1, ZERO
        elif n and rest < near:
            rest = ZERO
    return n % 4, rest


def sin(x, angle):
    n, a = quarter(x, angle)
    value = series(a, ONE, 1) if n % 2 else series(a, a, 2)
    return -value if n > 1 else value


def cos(x, angle):
    n, a = quarter(x, angle)
    value = series(a, a, 2) if n % 2 else series(a, ONE, 1)
    return -value if n in (1, 2) else value


def over(a, b):
    if not b:
        raise no_answer()
    return FINE.divide(a, b)


def atan(x):
    if abs(x) > 1:
        return FINE.subtract(FINE.divide(PI, Decimal(2)).copy_sign(x), atan(FINE.divide(ONE, x)))
    with decimal.localcontext(FINE):
        for _ in range(4):
            x = x / (1 + (1 + x * x).sqrt())
        total, term, k = x, x, 1
        while term and term.adjusted() > total.adjusted() - 100:
            term, k = -term * x * x, k + 2
            total += term / k
        return 16 * total


def asin(x):
    if abs(x) > 1:
        raise no_answer()
    if abs(x) == 1:
        return FINE.divide(PI, Decimal(2)).copy_sign(x)
    return atan(FINE.divide(x, FINE.sqrt(FINE.subtract(ONE, FINE.multiply(x, x)))))


def turned(work):
    """The answer is an angle, in what the person uses."""
    def run(x, angle):
        value = work(x)
        return FINE.divide(FINE.multiply(value, TURNS[angle]), 2 * PI) if angle in TURNS else value
    return run


def ln(x):
    if x <= 0:
        raise no_answer()
    return FINE.ln(x)


def root(x):
    if x < 0:
        raise no_answer()
    return FINE.sqrt(x)


def sinh(x, _angle=None):
    if abs(x) < Decimal("1e-30"):
        return x
    return FINE.divide(FINE.subtract(FINE.exp(x), FINE.exp(-x)), Decimal(2))


def cosh(x, _angle=None):
    return FINE.divide(FINE.add(FINE.exp(x), FINE.exp(-x)), Decimal(2))


def asinh(x):
    if abs(x) < Decimal("1e-30"):
        return x
    size = abs(x)
    return ln(FINE.add(size, FINE.sqrt(FINE.add(FINE.multiply(size, size), ONE)))).copy_sign(x)


def acosh(x):
    if x < 1:
        raise no_answer()
    return ln(FINE.add(x, FINE.sqrt(FINE.subtract(FINE.multiply(x, x), ONE))))


def atanh(x):
    if abs(x) >= 1:
        raise no_answer()
    if abs(x) < Decimal("1e-30"):
        return x
    return FINE.divide(ln(FINE.divide(FINE.add(ONE, x), FINE.subtract(ONE, x))), Decimal(2))


def power(a, b, odd_root=False):
    if not a:
        if b < 0:
            raise by_zero()
        return ZERO if b else ONE
    if b == b.to_integral_value():
        return WORK.power(a, b)
    if a < 0 and not odd_root:
        raise no_answer()
    value = digits(58).plus(FINE.power(abs(a), b))      # so that 27^(1/3) is 3, and not a hair less
    return value.copy_sign(a) if odd_root else value


def rounded(way):
    # 1/3×3 is a hair less than 1, but its whole part is 1.
    return lambda x, _angle: digits(50).plus(x).to_integral_value(way, WHOLE)


def factorial(x):
    if x != x.to_integral_value() or not 0 <= x <= 3248:
        raise Problem("! needs a whole number from 0 to 3248")
    return Decimal(math.factorial(int(x)))


def modulo(a, b):
    """What's left after dividing. It has the sign of the second number, as in Windows' Scientific."""
    if not b:
        raise by_zero()
    left = WHOLE.remainder(a, b)
    if abs(left) < abs(b) * Decimal("1e-55") or abs(b) - abs(left) < abs(b) * Decimal("1e-55"):
        return ZERO
    return left + b if (left < 0) != (b < 0) else left


def add(a, b):
    total = WORK.add(a, b)
    # What's left of 1/3×3 − 1 is only rounding.
    return ZERO if total and abs(total) < max(abs(a), abs(b)).scaleb(-58, FINE) else total


FUNCTIONS = {
    "sin": sin, "cos": cos, "tan": lambda x, a: over(sin(x, a), cos(x, a)),
    "sec": lambda x, a: over(ONE, cos(x, a)), "csc": lambda x, a: over(ONE, sin(x, a)), "cot": lambda x, a: over(cos(x, a), sin(x, a)),
    "asin": turned(asin), "acos": turned(lambda x: FINE.subtract(FINE.divide(PI, Decimal(2)), asin(x))), "atan": turned(atan),
    "sinh": sinh, "cosh": cosh, "tanh": lambda x, _: ONE.copy_sign(x) if abs(x) > 400 else over(sinh(x), cosh(x)),
    "asinh": lambda x, _: asinh(x), "acosh": lambda x, _: acosh(x), "atanh": lambda x, _: atanh(x),
    "ln": lambda x, _: ln(x), "log": lambda x, _: FINE.divide(ln(x), FINE.ln(Decimal(10))),
    "log₂": lambda x, _: FINE.divide(ln(x), FINE.ln(Decimal(2))), "exp": lambda x, _: FINE.exp(x),
    "√": lambda x, _: root(x), "∛": lambda x, _: power(x, FINE.divide(ONE, Decimal(3)), True), "abs": lambda x, _: abs(x),
    "floor": rounded(decimal.ROUND_FLOOR), "ceil": rounded(decimal.ROUND_CEILING), "round": rounded(decimal.ROUND_HALF_UP),
}
SAME = {"sqrt": "√", "cbrt": "∛", "arcsin": "asin", "arccos": "acos", "arctan": "atan", "pi": "π", "tg": "tan", "ctg": "cot", "cosec": "csc",
        "arsinh": "asinh", "arcosh": "acosh", "artanh": "atanh", "log2": "log₂", "log10": "log", "lg": "log"}
CONSTANTS = {"π": PI, "e": E}
SMALL = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
TOKEN = re.compile(rf"""\s*(?:
    (?P<number>(?:\d+(?:(?:[{SPACES}](?=\d{{3}}(?!\d))|[.,](?=\d))\d+)*[.,]?|[.,]\d+)(?:[eE][+\-−]?\d+)?)
    |(?P<inverse>(?:sin|cos|tan)h?⁻¹) |(?P<log>log(?:2|10)(?=\s*\()) |(?P<small>[⁰¹²³⁴-⁹⁻]+)
    |(?P<name>[^\W\d_⁰¹²³⁴-⁹]+₂?|[√∛]) |(?P<sign>\*\*|[+\-−–*×·∙/÷:∕^()\[\]|!%])
    )""", re.X | re.I)
SIGNS = {"-": "−", "–": "−", "*": "×", "·": "×", "∙": "×", "/": "÷", ":": "÷", "∕": "÷", "**": "^", "[": "(", "]": ")"}


def split(text, style, names):
    """The sum in pieces: (kind, what)."""
    text, found, at = plain(text).rstrip(), [], 0
    if len(text) > LONGEST:
        raise Problem("This is too long")
    while at < len(text):
        part = TOKEN.match(text, at)
        if not part:
            raise Problem("The calculator doesn't know “{text}”", text=text[at:].strip()[:1])
        kind, what, at = part.lastgroup, part[part.lastgroup], part.end()
        if kind == "number":
            if found and found[-1][0] == "number":
                raise Problem("Something is missing between two numbers")
            found.append((kind, read_number(what, style)))
        elif kind == "inverse":
            found.append(("name", "a" + what[:-2].lower()))
        elif kind == "log":
            found.append(("name", SAME[what.lower()]))
        elif kind == "small":
            if not re.fullmatch(r"⁻?[^⁻]{1,6}", what):
                raise Problem("The calculator doesn't know “{text}”", text=what)
            found.append((kind, Decimal(what.translate(SMALL))))
        elif kind == "sign":
            found.append((kind, SIGNS.get(what, what)))
        elif what == "E":
            raise unfinished()              # the power of ten is still to come
        else:
            rest = what.lower()             # "xsin" and "2πx" are several names together
            while rest:
                name = next((n for n in names if rest.startswith(n)), None)
                if not name:
                    raise Problem("The calculator doesn't know “{text}”", text=what)
                found.append(("name", SAME.get(name, name)))
                rest = rest[len(name):]
    return found


class Reader:
    """Turns a sum into a tree: 2+3×x becomes ("+", 2, ("×", 3, "x")). × goes before +, and ^ before both."""

    def __init__(self, text, style=Style(), known=None, letter=False):
        names = [*FUNCTIONS, *SAME, *CONSTANTS, "mod", *(["x"] if letter else [])]
        self.parts = split(text, style, sorted(names, key=len, reverse=True))
        self.known, self.at, self.deep, self.bars = known or {}, 0, 0, 0

    def is_letter(self, what):
        return what == "x"

    def tree(self):
        if not self.parts:
            raise unfinished()
        try:
            whole = self.sum()
        except RecursionError:
            raise Problem("This is too long") from None
        if self.at < len(self.parts):
            raise Problem("There's a bracket too many") if self.next() == ("sign", ")") else unfinished()
        return whole

    def next(self):
        return self.parts[self.at] if self.at < len(self.parts) else (None, None)

    def take(self, *signs):
        if self.next()[0] in ("sign", "name") and self.next()[1] in signs:
            self.at += 1
            return self.parts[self.at - 1][1]
        return None

    def sum(self):
        left = self.product()
        while sign := self.take("+", "−"):
            right = self.product()
            # 200 + 10% is 220: the per cent are of what's before it.
            left = (sign + "%", left, right[1]) if right[0] == "%" else (sign, left, right)
        return left

    def product(self):
        left = self.signed()
        while True:
            sign = self.take("×", "÷", "mod")
            if not sign and not self.starts():
                return left
            left = (sign or "×", left, self.signed())

    def starts(self):
        """Something to multiply with, without a sign: 2π, 3(4+5)."""
        kind, what = self.next()
        return kind == "number" or kind == "name" and what != "mod" or (kind, what) == ("sign", "(")

    def signed(self):
        self.deep += 1
        if self.deep > DEEPEST:
            raise Problem("This is too long")
        try:
            if self.take("−"):
                return "neg", self.signed()
            if self.take("+"):
                return self.signed()
            return self.power()
        finally:
            self.deep -= 1

    def power(self):
        base = self.after()
        return ("^", base, self.signed()) if self.take("^") else base

    def after(self):
        node = self.single()
        while True:
            if sign := self.take("!", "%"):
                node = (sign, node)
            elif self.next()[0] == "small":
                node = ("^", node, ("number", self.next()[1]))
                self.at += 1
            else:
                return node

    def inside(self, end):
        node = self.sum()
        if not self.take(end) and self.next()[0]:           # at the very end, a bracket may be left out
            raise Problem("A bracket is missing")
        return node

    def single(self):
        kind, what = self.next()
        self.at += 1
        if kind == "number":
            return kind, self.known.get(what, what)
        if (kind, what) == ("sign", "("):
            return self.inside(")")
        if (kind, what) == ("sign", "|") and not self.bars:
            self.bars = 1
            node = ("abs", self.inside("|"))
            self.bars = 0
            return node
        if kind == "name" and what in CONSTANTS:
            return "number", CONSTANTS[what]
        if (kind, what) == ("name", "x"):
            return ("x",)
        if kind == "name" and what in FUNCTIONS:
            high = self.high() if what not in "√∛" else None
            if high == -1 and "a" + what in FUNCTIONS:
                what, high = "a" + what, None                   # sin^−1
            if self.take("("):
                node = what, self.inside(")")
            elif self.take("−"):
                node = what, ("neg", self.argument(what))
            else:
                node = what, self.argument(what)
            return ("^", node, ("number", high)) if high is not None else node
        raise unfinished()

    def high(self):
        """The 2 in sin²x and sin^2 x."""
        if self.next()[0] == "small":
            self.at += 1
            return self.parts[self.at - 1][1]
        minus = self.parts[self.at + 1:self.at + 2] == [("sign", "−")]
        if self.next() == ("sign", "^") and self.parts[self.at + 1 + minus:self.at + 2 + minus] and self.parts[self.at + 1 + minus][0] == "number":
            self.at += 2 + minus
            return self.parts[self.at - 1][1] * (-1 if minus else 1)
        return None

    def argument(self, function):
        """Without brackets: sin 2x is sin(2x), but √9x is √(9)x."""
        self.deep += 1
        if self.deep > DEEPEST:
            raise Problem("This is too long")
        node = self.after() if function in "√∛" else self.power()
        while function not in "√∛" and self.next()[0] == "name" and (self.next()[1] in CONSTANTS or self.is_letter(self.next()[1])):
            node = ("×", node, self.power())
        self.deep -= 1
        return node


def is_odd_root(node):
    """The 1/3 in x^(1/3): then x may be negative."""
    return (node[0] == "÷" and node[1][0] == node[2][0] == "number" and node[1][1] % 2 == 1 and node[2][1] % 2 == 1)


def work_out(node, angle):
    kind = node[0]
    if kind == "number":
        return node[1]
    a = work_out(node[1], angle)
    if len(node) == 2:
        if kind == "neg":
            return -a
        if kind == "%":
            return WORK.divide(a, Decimal(100))
        if kind == "!":
            return WORK.plus(factorial(a))
        return WORK.plus(FUNCTIONS[kind](a, angle))
    b = work_out(node[2], angle)
    if kind in ("+%", "−%"):
        return add(a, WORK.divide(WORK.multiply(a, b if kind == "+%" else -b), Decimal(100)))
    if kind == "^":
        return power(a, b, is_odd_root(node[2]))
    return calculate(a, kind, b)


def calculate(a, sign, b):
    if sign == "+":
        return add(a, b)
    if sign == "−":
        return add(a, -b)
    if sign == "×":
        return WORK.multiply(a, b)
    if sign == "mod":
        return WORK.plus(modulo(a, b))
    if not b:
        raise by_zero()
    return WORK.divide(a, b)


def safely(work):
    try:
        with decimal.localcontext(FINE):        # or a minus sign alone would round to 28 digits
            return work()
    except decimal.DivisionByZero:
        raise by_zero() from None
    except decimal.Overflow:
        raise too_big() from None
    except RecursionError:
        raise Problem("This is too long") from None
    except decimal.InvalidOperation:
        raise no_answer() from None


def evaluate(text, style=Style(), angle="degrees", known=None):
    """The answer to a sum. "known" has the exact value of results that were shown shortened, such as 0.333…"""
    return safely(lambda: work_out(Reader(text, style, known).tree(), angle))


# Standard: one step after the other, as in Windows. 2 + 3 × 4 is 20 there, and the line above shows why.

class Standard:
    LONGEST, DIGITS = 16, tuple("0123456789.")
    FUNCTIONS = {"√": ("√({})", root), "²": ("({})²", lambda x: WORK.multiply(x, x)), "1/x": ("1/({})", lambda x: calculate(ONE, "÷", x))}

    def __init__(self, style=Style()):
        self.style, self.history = style, []
        self.clear()

    def clear(self):
        self.entry, self.value, self.left, self.sign, self.again = "0", ZERO, None, None, None
        self.waiting, self.line, self.part, self.problem = False, "", "", None

    def show(self, value):
        return show(value, self.style, self.LONGEST)

    @property
    def text(self):
        if self.problem:
            return ""
        if self.entry is None:
            return self.show(self.value)
        whole, point, part = self.entry.lstrip("-").partition(".")
        return ("−" if self.entry[0] == "-" else "") + grouped(whole, self.style) + (self.style.point if point else "") + part

    def set(self, value, part=""):
        """A number that comes from somewhere else: the memory, the history, the clipboard."""
        if self.problem or self.sign is None:
            self.clear()
        self.entry, self.value, self.part, self.waiting = None, value, part, False
        self.write()

    def write(self):
        start = f"{self.show(self.left)} {self.sign} " if self.sign else ""
        self.line = start + self.part

    def press(self, key):
        if self.problem:
            if key in ("C", "CE", "⌫", "="):
                return self.clear()
            if key not in self.DIGITS:
                return None
            self.clear()
        try:
            return safely(lambda: self.step(key))
        except Problem as problem:
            self.problem = problem

    def step(self, key):
        if key == "C":
            self.clear()
        elif key == "CE":
            self.type("0", new=True)
        elif key in self.DIGITS:
            self.type(key, new=self.entry is None or self.waiting)
        elif key == "⌫":
            if self.entry is not None and not self.waiting:
                entry = self.entry[:-1]
                self.entry = entry if entry.strip("-") and entry != "-0" else "0"
                self.value = Decimal(self.entry)
        elif key == "±" and self.entry is not None and not self.waiting:
            if self.entry != "0":                           # "0." can already be the start of −0.5
                self.entry = self.entry[1:] if self.entry.startswith("-") else "-" + self.entry
                self.value = Decimal(self.entry)
        elif key == "±":
            self.apply("−({})", lambda x: -x)
        elif key in self.FUNCTIONS:
            self.apply(*self.FUNCTIONS[key])
        elif key == "%":
            share = WORK.divide(self.value, Decimal(100))
            value = WORK.multiply(self.left, share) if self.sign in ("+", "−") else share
            self.entry, self.value, self.part, self.waiting = None, value, self.show(value), False
            self.write()
        elif key in ("+", "−", "×", "÷"):
            if self.sign and not self.waiting:
                left = calculate(self.left, self.sign, self.value)
                self.remember(f"{self.show(self.left)} {self.sign} {self.part or self.show(self.value)}", left)
                self.value = left
            self.left, self.sign, self.entry, self.part, self.waiting = self.value, key, None, "", True
            self.write()
        elif key == "=":
            self.equals()

    def type(self, key, new):
        if new:
            if self.sign is None:
                again = self.again
                self.clear()
                self.again = again                          # 5 + 3 = and then 2 = is 2 + 3, as in Windows
            self.entry, self.part, self.waiting = "0", "", False
            self.write()
        if key == ".":
            self.entry += "" if "." in self.entry else "."
        elif sum(c.isdigit() for c in self.entry.lstrip("-").removeprefix("0.")) < self.LONGEST:
            self.entry = key if self.entry == "0" else "-" + key if self.entry == "-0" else self.entry + key
        self.value = Decimal(self.entry)

    def apply(self, text, work):
        value = WORK.plus(work(self.value))
        self.part = text.format(self.part or self.show(self.value))
        self.entry, self.value, self.waiting = None, value, False
        self.write()

    def equals(self):
        if self.sign:
            left, sign, right = self.left, self.sign, self.value
            text = self.part or self.show(right)
            self.again = sign, right
        elif self.again:                                    # = once more does the same once more
            left, (sign, right) = self.value, self.again
            text = self.show(right)
        else:
            self.line = f"{self.part or self.show(self.value)} ="
            self.entry = None
            return
        value = calculate(left, sign, right)
        self.remember(f"{self.show(left)} {sign} {text}", value)
        self.value, self.line = value, f"{self.show(left)} {sign} {text} ="
        self.entry, self.sign, self.left, self.part, self.waiting = None, None, None, "", False

    def remember(self, text, value):
        self.history.append((f"{text} =", value))


# Programmer: whole numbers of a fixed size

BASES = {"HEX": 16, "DEC": 10, "OCT": 8, "BIN": 2}
WORDS = {"&": "AND", "|": "OR", "~": "NOT", "<<": "LSH", ">>": "RSH", "«": "LSH", "»": "RSH", "*": "×", "/": "÷", "-": "−", "–": "−", "%": "MOD"}
# What comes first, as in most programming languages.
ORDER = [{"OR", "NOR"}, {"XOR"}, {"AND", "NAND"}, {"LSH", "RSH", "URSH", "ROL", "ROR"}, {"+", "−"}, {"×", "÷", "MOD"}]


def fit(value, bits):
    """What's left of a number in so many bits. The first bit is the sign."""
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >> (bits - 1) else value


def in_base(value, base, bits, style=Style(), groups=True):
    if base == 10:
        return ("−" if value < 0 else "") + (grouped(str(abs(value)), style) if groups else str(abs(value)))
    text = format(value & (1 << bits) - 1, {16: "X", 8: "o", 2: "b"}[base])
    size = 3 if base == 8 else 4
    if groups and base == 2:
        text = text.zfill(-(-len(text) // 4) * 4)
    return re.sub(rf"(?<=\w)(?=(\w{{{size}}})+$)", " ", text) if groups else text


def programmer_parts(text, base, style=Style()):
    """[("number", 255) or ("sign", "AND")]"""
    text = plain(text).upper()
    if len(text) > LONGEST:
        raise Problem("This is too long")
    if base == 10:
        text = re.sub(rf"(?<=\d)[.,{SPACES}](?=\d{{3}}(?!\d))", "", text)
    found, joined = [], False
    for part in re.finditer(r"(\s+)|(0X[0-9A-F]+)|(\w+)|(<<|>>|.)", text):
        space, sixteen, word, sign = part.groups()
        if space:
            continue
        what = WORDS.get(sign, sign) or word
        if sixteen:
            found.append(("number", int(sixteen, 16)))
        elif word and word not in {*WORDS.values(), "XOR", "NAND", "NOR", "URSH", "ROL", "ROR"}:
            if len(word) > 64 or not all(c in "0123456789ABCDEF"[:base] for c in word):
                raise Problem("“{text}” isn't a number here", text=word[:40])
            if joined:                      # 1111 0000 is one number
                word = joined + word
                found.pop()
            found.append(("number", int(word, base)))
            joined = word
            continue
        elif what in "()+" or what in WORDS.values() or word:
            found.append(("sign", what))
        else:
            raise Problem("The calculator doesn't know “{text}”", text=what)
        joined = False
    return found


class Programmer:
    def __init__(self, text, base=10, bits=64, style=Style()):
        self.parts, self.base, self.bits, self.at, self.deep = programmer_parts(text, base, style), base, bits, 0, 0

    def value(self):
        if not self.parts:
            raise unfinished()
        value = self.level(0)
        if self.at < len(self.parts):
            raise Problem("There's a bracket too many") if self.parts[self.at][1] == ")" else unfinished()
        return value

    def next(self):
        return self.parts[self.at] if self.at < len(self.parts) else (None, None)

    def level(self, n):
        if n == len(ORDER):
            return self.single()
        left = self.level(n + 1)
        while self.next()[0] == "sign" and self.next()[1] in ORDER[n]:
            sign = self.next()[1]
            self.at += 1
            left = fit(self.join(left, sign, self.level(n + 1)), self.bits)
        return left

    def single(self, negative=False):
        kind, what = self.next()
        self.at += 1
        self.deep += 1
        if self.deep > DEEPEST:
            raise Problem("This is too long")
        try:
            if kind == "number":
                most = (1 << self.bits - 1) - (not negative) if self.base == 10 else (1 << self.bits) - 1
                if what > most:
                    raise Problem("This number doesn't fit into {bits} bits", bits=self.bits)
                return fit(what, self.bits)
            if what in ("−", "NOT", "+"):
                value = self.single(negative=what == "−")
                return fit({"−": -value, "NOT": ~value, "+": value}[what], self.bits)
            if what == "(":
                value = self.level(0)
                if self.next()[1] == ")":
                    self.at += 1
                elif self.next()[0]:
                    raise Problem("A bracket is missing")
                return value
        finally:
            self.deep -= 1
        raise unfinished()

    def join(self, a, sign, b):
        whole = (1 << self.bits) - 1
        if sign in ("÷", "MOD"):
            if not b:
                raise by_zero()
            times = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)        # towards zero, as processors do
            return times if sign == "÷" else a - times * b
        if sign in ("LSH", "RSH", "URSH", "ROL", "ROR"):
            if b < 0:
                raise Problem("Bits can't be moved by a negative number")
            far, turn, bare = min(b, self.bits), b % self.bits, a & whole
            return {"LSH": a << far, "RSH": a >> far, "URSH": bare >> far, "ROL": bare << turn | bare >> self.bits - turn,
                    "ROR": bare >> turn | bare << self.bits - turn}[sign]
        return {"+": a + b, "−": a - b, "×": a * b, "AND": a & b, "OR": a | b, "XOR": a ^ b, "NAND": ~(a & b), "NOR": ~(a | b)}[sign]


def rebase(text, old, new, bits, style=Style()):
    """The same sum with its numbers in another base."""
    out = ""
    for kind, what in programmer_parts(text, old, style):
        word = in_base(fit(what, bits) if old != 10 and new == 10 else what, new, bits, groups=False) if kind == "number" else what
        out += word if word == ")" or not out or out[-1] == "(" else f" {word}"
    return out


# Dates

def months_later(day, count):
    """The same day some months later, or the last one if that month is shorter."""
    year, month = divmod(day.year * 12 + day.month - 1 + count, 12)
    if not 1 <= year <= 9999:
        raise Problem("That date is too far away")
    return datetime.date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def moved(day, years, months, days):
    try:
        return months_later(day, years * 12 + months) + datetime.timedelta(days=days)
    except OverflowError:
        raise Problem("That date is too far away") from None


def between(a, b):
    """(years, months, weeks, days, all the days)"""
    a, b = sorted((a, b))
    months = (b.year - a.year) * 12 + b.month - a.month
    if months_later(a, months) > b:
        months -= 1
    rest = (b - months_later(a, months)).days
    return (*divmod(months, 12), *divmod(rest, 7), (b - a).days)


# Units

class Unit(NamedTuple):
    name: str
    symbol: str
    size: Fraction
    start: Fraction = Fraction(0)


def unit(name, symbol, size, start=0):
    return Unit(name, symbol, Fraction(size), Fraction(start))


def kind(title, *units, start):
    """A converter, and the two units it starts with."""
    return title, *start, {u.symbol: u for u in units}


INCH, POUND, US, UK = Fraction("0.0254"), Fraction("0.45359237"), Fraction("3.785411784"), Fraction("4.54609")      # US and UK are their gallons
MILE, G, HP = INCH * 63360, Fraction("9.80665"), 550
CONVERTERS = {
    "volume": kind("Volume",
                   unit("Millilitres", symbol="ml", size=".001"), unit("Cubic centimetres", symbol="cm³", size=".001"),
                   unit("Litres", symbol="L", size=1), unit("Cubic metres", symbol="m³", size=1000),
                   unit("Teaspoons (US)", symbol="tsp (US)", size=US / 768), unit("Tablespoons (US)", symbol="tbsp (US)", size=US / 256),
                   unit("Fluid ounces (US)", symbol="fl oz (US)", size=US / 128), unit("Cups (US)", symbol="cup (US)", size=US / 16),
                   unit("Pints (US)", symbol="pt (US)", size=US / 8), unit("Quarts (US)", symbol="qt (US)", size=US / 4),
                   unit("Gallons (US)", symbol="gal (US)", size=US),
                   unit("Teaspoons (UK)", symbol="tsp (UK)", size=UK / 768), unit("Tablespoons (UK)", symbol="tbsp (UK)", size=UK / 256),
                   unit("Fluid ounces (UK)", symbol="fl oz (UK)", size=UK / 160), unit("Pints (UK)", symbol="pt (UK)", size=UK / 8),
                   unit("Quarts (UK)", symbol="qt (UK)", size=UK / 4), unit("Gallons (UK)", symbol="gal (UK)", size=UK),
                   unit("Cubic inches", symbol="in³", size=INCH ** 3 * 1000), unit("Cubic feet", symbol="ft³", size=(INCH * 12) ** 3 * 1000),
                   unit("Cubic yards", symbol="yd³", size=(INCH * 36) ** 3 * 1000),
                   start=("L", "gal (US)")),
    "length": kind("Length",
                   unit("Nanometres", symbol="nm", size="1e-9"), unit("Micrometres", symbol="µm", size="1e-6"),
                   unit("Millimetres", symbol="mm", size=".001"), unit("Centimetres", symbol="cm", size=".01"),
                   unit("Metres", symbol="m", size=1), unit("Kilometres", symbol="km", size=1000),
                   unit("Inches", symbol="in", size=INCH), unit("Feet", symbol="ft", size=INCH * 12), unit("Yards", symbol="yd", size=INCH * 36),
                   unit("Miles", symbol="mi", size=MILE), unit("Nautical miles", symbol="nmi", size=1852),
                   start=("cm", "in")),
    "weight": kind("Weight",
                   unit("Milligrams", symbol="mg", size="1e-6"), unit("Carats", symbol="ct", size=".0002"), unit("Grams", symbol="g", size=".001"),
                   unit("Kilograms", symbol="kg", size=1), unit("Tonnes", symbol="t", size=1000),
                   unit("Ounces", symbol="oz", size=POUND / 16), unit("Pounds", symbol="lb", size=POUND), unit("Stone", symbol="st", size=POUND * 14),
                   unit("Short tons (US)", symbol="ton (US)", size=POUND * 2000), unit("Long tons (UK)", symbol="ton (UK)", size=POUND * 2240),
                   start=("kg", "lb")),
    "temperature": kind("Temperature",
                        unit("Celsius", symbol="°C", size=1, start="273.15"), unit("Fahrenheit", symbol="°F", size="5/9", start=Fraction(45967, 180)),
                        unit("Kelvin", symbol="K", size=1),
                        start=("°C", "°F")),
    "energy": kind("Energy",
                   unit("Electronvolts", symbol="eV", size="1.602176634e-19"), unit("Joules", symbol="J", size=1), unit("Kilojoules", symbol="kJ", size=1000),
                   unit("Calories", symbol="cal", size="4.184"), unit("Kilocalories (food)", symbol="kcal", size=4184),
                   unit("Watt-hours", symbol="Wh", size=3600), unit("Kilowatt-hours", symbol="kWh", size=3600000),
                   unit("Foot-pounds", symbol="ft·lb", size=INCH * 12 * POUND * G),
                   unit("British thermal units", symbol="BTU", size="1055.05585262"),
                   start=("kcal", "kJ")),
    "area": kind("Area",
                 unit("Square millimetres", symbol="mm²", size="1e-6"), unit("Square centimetres", symbol="cm²", size="1e-4"),
                 unit("Square metres", symbol="m²", size=1), unit("Hectares", symbol="ha", size=10000), unit("Square kilometres", symbol="km²", size=1000000),
                 unit("Square inches", symbol="in²", size=INCH ** 2), unit("Square feet", symbol="ft²", size=(INCH * 12) ** 2),
                 unit("Square yards", symbol="yd²", size=(INCH * 36) ** 2), unit("Acres", symbol="ac", size=MILE ** 2 / 640),
                 unit("Square miles", symbol="mi²", size=MILE ** 2),
                 start=("m²", "ft²")),
    "speed": kind("Speed",
                  unit("Centimetres per second", symbol="cm/s", size=".01"), unit("Metres per second", symbol="m/s", size=1),
                  unit("Kilometres per hour", symbol="km/h", size="5/18"), unit("Feet per second", symbol="ft/s", size=INCH * 12),
                  unit("Miles per hour", symbol="mph", size=MILE / 3600), unit("Knots", symbol="kn", size=Fraction(1852, 3600)),
                  unit("Mach (speed of sound)", symbol="Ma", size="340.3"),
                  start=("km/h", "mph")),
    "time": kind("Time",
                 unit("Microseconds", symbol="µs", size="1e-6"), unit("Milliseconds", symbol="ms", size=".001"), unit("Seconds", symbol="s", size=1),
                 unit("Minutes", symbol="min", size=60), unit("Hours", symbol="h", size=3600), unit("Days", symbol="d", size=86400),
                 unit("Weeks", symbol="wk", size=604800), unit("Years", symbol="yr", size=31557600),
                 start=("h", "min")),
    "power": kind("Engine power",
                  unit("Watts", symbol="W", size=1), unit("Kilowatts", symbol="kW", size=1000), unit("Megawatts", symbol="MW", size=1000000),
                  unit("Horsepower (metric)", symbol="PS", size=75 * G), unit("Horsepower (US)", symbol="hp", size=HP * INCH * 12 * POUND * G),
                  unit("Foot-pounds per minute", symbol="ft·lb/min", size=INCH * 12 * POUND * G / 60),
                  unit("BTUs per minute", symbol="BTU/min", size=Fraction("1055.05585262") / 60),
                  start=("kW", "hp")),
    "data": kind("Data",
                 unit("Bits", symbol="bit", size="1/8"), unit("Bytes", symbol="B", size=1),
                 unit("Kilobits", symbol="kbit", size=Fraction(1000 ** 1, 8)), unit("Kilobytes", symbol="kB", size=1000 ** 1),
                 unit("Kibibytes", symbol="KiB", size=1024 ** 1),
                 unit("Megabits", symbol="Mbit", size=Fraction(1000 ** 2, 8)), unit("Megabytes", symbol="MB", size=1000 ** 2),
                 unit("Mebibytes", symbol="MiB", size=1024 ** 2),
                 unit("Gigabits", symbol="Gbit", size=Fraction(1000 ** 3, 8)), unit("Gigabytes", symbol="GB", size=1000 ** 3),
                 unit("Gibibytes", symbol="GiB", size=1024 ** 3),
                 unit("Terabits", symbol="Tbit", size=Fraction(1000 ** 4, 8)), unit("Terabytes", symbol="TB", size=1000 ** 4),
                 unit("Tebibytes", symbol="TiB", size=1024 ** 4),
                 unit("Petabits", symbol="Pbit", size=Fraction(1000 ** 5, 8)), unit("Petabytes", symbol="PB", size=1000 ** 5),
                 unit("Pebibytes", symbol="PiB", size=1024 ** 5),
                 start=("GB", "MB")),
    "pressure": kind("Pressure",
                     unit("Pascals", symbol="Pa", size=1), unit("Hectopascals", symbol="hPa", size=100), unit("Kilopascals", symbol="kPa", size=1000),
                     unit("Bars", symbol="bar", size=100000), unit("Atmospheres", symbol="atm", size=101325),
                     unit("Millimetres of mercury", symbol="mmHg", size="133.322387415"),
                     unit("Pounds per square inch", symbol="psi", size=POUND * G / INCH ** 2),
                     start=("bar", "psi")),
    "angle": kind("Angle",
                  unit("Degrees", symbol="°", size=1), unit("Radians", symbol="rad", size=Fraction(180) / Fraction(WORK.plus(PI))),
                  unit("Gradians", symbol="gon", size="9/10"),
                  start=("°", "rad")),
}


def convert(group, value, old, new):
    units = CONVERTERS[group][3]
    a, b = units[old], units[new]
    value = (Fraction(value) * a.size + a.start - b.start) / b.size
    if a.start or b.start or group == "temperature":
        if Fraction(0) > value * b.size + b.start:
            raise Problem("Nothing can be colder than −273.15 °C")
    return safely(lambda: WORK.divide(Decimal(value.numerator), Decimal(value.denominator)))


# Exchange rates: what one euro costs, from the European Central Bank

BANK = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
BIGGEST = 64 * 1024
SAVED = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "vatayana/exchange-rates.json"
CURRENCIES = {
    "EUR": "Euro", "USD": "US Dollar", "GBP": "Pound Sterling", "CHF": "Swiss Franc", "JPY": "Yen", "CNY": "Yuan Renminbi",
    "AUD": "Australian Dollar", "BGN": "Bulgarian Lev", "BRL": "Brazilian Real", "CAD": "Canadian Dollar", "CZK": "Czech Koruna",
    "DKK": "Danish Krone", "HKD": "Hong Kong Dollar", "HUF": "Forint", "IDR": "Rupiah", "ILS": "New Israeli Sheqel", "INR": "Indian Rupee",
    "ISK": "Iceland Krona", "KRW": "Won", "MXN": "Mexican Peso", "MYR": "Malaysian Ringgit", "NOK": "Norwegian Krone", "NZD": "New Zealand Dollar",
    "PHP": "Philippine Peso", "PLN": "Zloty", "RON": "Romanian Leu", "SEK": "Swedish Krona", "SGD": "Singapore Dollar", "THB": "Baht",
    "TRY": "Turkish Lira", "ZAR": "Rand"}


class Rates(NamedTuple):
    day: datetime.date
    rates: dict                 # code: how much of it one euro buys
    fetched: float = 0


def good_rates(day, pairs, fetched=0.0):
    """Both what's downloaded and what was kept is checked, down to every number."""
    try:
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
            raise ValueError
        day, rates = datetime.date.fromisoformat(day), {"EUR": ONE}
        for code, rate in pairs:
            if not re.fullmatch(r"[A-Z]{3}", code) or not re.fullmatch(r"\d{1,9}(\.\d{1,9})?", rate, re.A) or not Decimal(rate) or code in rates:
                raise ValueError
            rates[code] = Decimal(rate)
        if not 5 <= len(rates) <= 200 or "USD" not in rates or not 1999 <= day.year or day > datetime.date.today() + datetime.timedelta(days=2):
            raise ValueError
        return Rates(day, rates, float(fetched))
    except (TypeError, ValueError, OverflowError):
        raise Problem("The exchange rates couldn't be read") from None


def read_rates(data):
    """The bank's file is small and simple. Anything that isn't is refused: XML can hold traps, and they all start with <!"""
    import xml.etree.ElementTree as xml
    try:
        text = data.decode("utf-8")
        if len(data) > BIGGEST or "<!" in text or "\0" in text:
            raise ValueError
        tag = "{http://www.ecb.int/vocabulary/2002-08-01/eurofxref}Cube"
        days = [c for c in xml.fromstring(text).iter(tag) if "time" in c.attrib]
        if len(days) != 1:
            raise ValueError
        pairs = [(c.get("currency"), c.get("rate")) for c in days[0].iter(tag) if c is not days[0]]
        return good_rates(days[0].get("time"), pairs, time.time())
    except (ValueError, xml.ParseError, RecursionError):
        raise Problem("The exchange rates couldn't be read") from None


def fetch_rates(address=BANK, wait=20):
    """Only this one file, only from the bank itself."""
    import http.client                      # here, because it's slow and most people only want a sum
    import urllib.request

    class NoDetours(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *_):
            return None                     # so being sent elsewhere is an error
    try:
        until, data = time.monotonic() + wait, b""
        request = urllib.request.Request(address, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.build_opener(NoDetours).open(request, timeout=8) as answer:
            while part := answer.read1(8192):
                data += part
                if len(data) > BIGGEST or time.monotonic() > until:
                    raise ValueError
    except (OSError, ValueError, http.client.HTTPException):
        raise Problem("The exchange rates couldn't be fetched") from None
    return read_rates(data)


def keep_rates(rates, file=None):
    """All or nothing, so there's never half a file."""
    file = file or SAVED
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=file.parent, prefix=".rates-", delete=False) as new:
            json.dump({"day": rates.day.isoformat(), "fetched": rates.fetched, "rates": {k: str(v) for k, v in rates.rates.items() if k != "EUR"}}, new)
        os.replace(new.name, file)
    except OSError:
        pass                                # a full disk: they still work until the window is closed


def kept_rates(file=None):
    try:
        with open(file or SAVED, "rb") as saved:
            found = json.loads(saved.read(BIGGEST))
        return good_rates(found["day"], [(str(k), str(v)) for k, v in found["rates"].items()], found["fetched"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, Problem):
        return None


def exchange(rates, value, old, new):
    return safely(lambda: WORK.multiply(WORK.divide(value, rates.rates[old]), rates.rates[new]))


# Formulas as text. vatayana_algebra.py makes them, as boxes inside boxes.

HIGH = str.maketrans("0123456789−", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
LOW = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def flat(box, say=lambda word: word):
    """The same as a line of text, for copying and for screen readers. The calculator can read most of it back."""
    if box is None:
        return ""
    if isinstance(box, str):
        return box
    kind, rest = box[0], box[1:]
    go = lambda part: flat(part, say)       # noqa: E731
    if kind == "either":
        return go(rest[0])

    def one(part):
        """In brackets, unless it's a single thing already."""
        text = go(part)
        return text if re.fullmatch(r"[\d.,]+|d?\w[⁰¹²³⁴-⁹]*|√\([^()]*\)|\([^()]*\)[⁰¹²³⁴-⁹]*|[a-z]+\([^()]*\)", text) else f"({text})"
    if kind == "row":
        return "".join(map(go, rest))
    if kind == "word":
        return say(rest[0])
    if kind in ("letter", "name"):
        return rest[0]
    if kind == "frac":
        above = go(rest[0])
        return f"{above if re.fullmatch(r'[\w·⁰¹²³⁴-⁹]+', above) else one(rest[0])}/{one(rest[1])}"
    if kind == "day":
        return rest[0]
    if kind == "sub":
        low = go(rest[1])
        return go(rest[0]) + (low.translate(LOW) if low.isdigit() else f"({low})")
    if kind == "sup":
        high = go(rest[1])
        return go(rest[0]) + (high.translate(HIGH) if re.fullmatch(r"−?\d+", high) else f"^{one(rest[1])}")
    if kind == "root":
        return f"√({go(rest[0])})" if not rest[1] else f"∛({go(rest[0])})" if rest[1] == "3" else f"({go(rest[0])})^(1/{rest[1]})"
    if kind == "paren":
        return f"({go(rest[0])})"
    if kind == "bars":
        return f"|{go(rest[0])}|"
    if kind == "matrix":
        return "[" + ", ".join("[" + ", ".join(map(go, line)) + "]" for line in rest[0]) + "]"
    if kind == "table":
        return "\n".join("\t".join(map(go, line)) for line in rest[0])
    if kind == "cases":
        return "; ".join(f"{go(value)} ({go(when)})" for value, when in rest[0])
    if kind == "lines":
        return "; ".join(" ".join(filter(None, map(go, line))) for line in rest[0])
    if kind == "big":
        return rest[0] + (f"[{go(rest[2])}…{go(rest[1])}] " if rest[1] else " ")
    if kind == "under":
        return f"{rest[0]} {go(rest[1])}"
    return ""


def pick(box, near):
    """The boxes with either exact values or decimal ones."""
    if not isinstance(box, list):
        return box
    if box and box[0] == "either":
        return pick(box[2 if near else 1], near)
    return [pick(part, near) for part in box]


# Formulas as LaTeX, for people who write with it

TEX = {"·": r"\cdot ", "×": r"\times ", "÷": r"\div ", "−": "-", "±": r"\pm ", "≈": r"\approx ", "≤": r"\le ", "≥": r"\ge ", "≠": r"\ne ", "→": r"\to ", "∞": r"\infty ", "π": r"\pi ", "°": r"^{\circ}", "′": "'",
       "%": r"\%", "{": r"\{", "}": r"\}", "∅": r"\emptyset ", "¬": r"\lnot ", "∧": r"\land ", "∨": r"\lor ", "⊕": r"\oplus ", "⇒": r"\Rightarrow ", "⇔": r"\Leftrightarrow ", "∈": r"\in ", "…": r"\dots ",
       "α": r"\alpha ", "β": r"\beta ", "γ": r"\gamma ", "δ": r"\delta ", "ε": r"\varepsilon ", "η": r"\eta ", "θ": r"\theta ", "κ": r"\kappa ", "λ": r"\lambda ", "μ": r"\mu ", "ν": r"\nu ", "ξ": r"\xi ", "ρ": r"\rho ",
       "σ": r"\sigma ", "τ": r"\tau ", "φ": r"\varphi ", "χ": r"\chi ", "ψ": r"\psi ", "ω": r"\omega ", "ζ": r"\zeta ", "Γ": r"\Gamma ", "Δ": r"\Delta ", "Ω": r"\Omega ", "∫": r"\int", "∑": r"\sum", "∏": r"\prod",
       "\\": r"\backslash ", "#": r"\#", "&": r"\&", "_": r"\_", "$": r"\$", "~": r"\sim ", "^": r"\hat{}"}
TEX_NAMES = {"asin": r"\arcsin", "acos": r"\arccos", "atan": r"\arctan", "Re": r"\operatorname{Re}", "Im": r"\operatorname{Im}", "Γ": r"\Gamma", "ζ": r"\zeta", "θ": r"\theta", "δ": r"\delta",
             **{name: "\\" + name for name in ("sin", "cos", "tan", "sec", "csc", "cot", "sinh", "cosh", "tanh", "coth", "ln", "log", "max", "min", "arg", "det", "exp")}}
LOWER, HIGHER = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"), str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


def latex(box, say=lambda word: word):
    if box is None:
        return ""
    if isinstance(box, str):
        text = re.sub(r"(\d(?:[\d.,]*\d)?)E([+−]?)(\d+)", lambda m: f"{m[1]}×10⁅{m[2].replace('+', '')}{m[3]}⁆", box)
        text = re.sub(r"[A-Za-z]{2,}", lambda m: f"⟦{m[0]}⟧", text)                       # words among the signs
        text = "".join(TEX.get(c, c) for c in re.sub("  +", "⁑", text))
        text = re.sub("[₀-₉]+", lambda m: f"_{{{m[0].translate(LOWER)}}}", re.sub("[⁰¹²³⁴-⁹⁻]+", lambda m: f"^{{{m[0].translate(HIGHER)}}}", text))
        text = re.sub(r"(?<=\d),(?=\d)", "{,}", text)                                    # a decimal comma
        return re.sub(" +", " ", text).replace("⁑", r"\quad ").replace("⁅", "^{").replace("⁆", "}").replace("⟦", r"\text{").replace("⟧", "}")
    kind, rest = box[0], box[1:]
    go = lambda part: latex(part, say)       # noqa: E731
    if kind == "either":
        return go(rest[0])
    if kind == "row":
        return "".join(map(go, rest))
    if kind == "word":
        return rf"\text{{{say(rest[0])}}}"
    if kind == "letter":
        return go(rest[0]) if len(rest[0]) == 1 or not rest[0].isalpha() else rf"\mathrm{{{rest[0]}}}"
    if kind == "name":
        name, small = re.fullmatch("(.*?)([₀-₉]*)", rest[0]).groups()
        return TEX_NAMES.get(name, rf"\operatorname{{{name}}}") + (f"_{{{small.translate(LOWER)}}}" if small else "")
    if kind == "frac":
        return rf"\frac{{{go(rest[0])}}}{{{go(rest[1])}}}"
    if kind == "sub":
        return f"{go(rest[0])}_{{{go(rest[1])}}}"
    if kind == "sup":
        base = go(rest[0])
        return (base if re.fullmatch(r"\w|\\[a-z]+ ?|\\left\(.*\\right\)", base) else f"{{{base}}}") + f"^{{{go(rest[1])}}}"
    if kind == "root":
        return r"\sqrt" + (f"[{rest[1]}]" if rest[1] else "") + f"{{{go(rest[0])}}}"
    if kind == "paren":
        return rf"\left({go(rest[0])}\right)"
    if kind == "bars":
        inside = rest[0]
        return rf"\begin{{vmatrix}}{tex_rows(inside[1], go)}\end{{vmatrix}}" if inside[0] == "matrix" else rf"\left|{go(inside)}\right|"
    if kind == "matrix":
        return rf"\begin{{bmatrix}}{tex_rows(rest[0], go)}\end{{bmatrix}}"
    if kind == "table":
        first, *others = rest[0]
        return rf"\begin{{array}}{{{'c' * (len(first) - 1)}|c}}{tex_rows([first], go)} \\ \hline {tex_rows(others, go)}\end{{array}}"
    if kind == "cases":
        return rf"\begin{{cases}}{tex_rows([[value, when] for value, when in rest[0]], go)}\end{{cases}}"
    if kind == "lines":
        return rf"\begin{{cases}}{tex_rows(rest[0], go)}\end{{cases}}"
    if kind == "big":
        return go(rest[0]) + (f"_{{{go(rest[2])}}}" if rest[2] else "") + (f"^{{{go(rest[1])}}}" if rest[1] else "") + " "
    if kind == "under":
        return rf"\{rest[0]}_{{{go(rest[1])}}}" if rest[0] == "lim" else rf"\underset{{{go(rest[1])}}}{{\text{{{rest[0]}}}}}"
    return ""


def tex_rows(rows, go):
    return r" \\ ".join(" & ".join(go(cell) for cell in line) for line in rows)
