"""What the calculator's graphs work out, without any window: reads the lines of a graph, and finds where to draw.

A line is read letter by letter into a tree, and only pieces from the tables here are put together from that tree. So
nothing typed is ever run as a program, and yet a curve is quick enough to follow the mouse.
tools/test-graph.py checks it all.
"""
import functools
import math
import re
import threading
import time
from typing import NamedTuple

import vatayana_calculator as sums
from vatayana_calculator import Problem, Style

LONGEST = 1000                  # letters in one line
DEEPEST = 40                    # brackets inside brackets
MOST = 500                      # values in a list
STEPS = 5000                    # terms in a sum
TOUGHEST = 20000                # about so many steps for one value of a formula
NAN, INF = math.nan, math.inf


class Slow(BaseException):
    """It takes too long. No Exception, so that nothing takes it for a gap in the curve."""


class Clock(threading.local):
    """When to give up. The window sets it before each piece of work. What works beside the window has a clock of its own."""
    end, asked = INF, staticmethod(lambda: False)               # asked: has something newer come?

    def give(self, seconds):
        self.end = time.monotonic() + seconds

    def look(self):
        if time.monotonic() > self.end or self.asked():
            raise Slow


clock = Clock()

# Reading

FUNCTIONS = {"sin", "cos", "tan", "sec", "csc", "cot", "asin", "acos", "atan", "sinh", "cosh", "tanh", "asinh", "acosh", "atanh", "exp", "ln", "log", "log₂",
             "√", "∛", "abs", "floor", "ceil", "round", "sign", "gamma", "erf"}
SAME = {**sums.SAME, "sgn": "sign", "theta": "θ", "phi": "φ", "alpha": "α", "beta": "β", "lambda": "λ", "omega": "ω", "sigma": "σ", "delta": "δ", "tau": "τ", "integral": "∫", "int": "∫",
        "sum": "∑", "prod": "∏", "product": "∏", "average": "mean", "avg": "mean", "std": "stdev", "infinity": "∞"}
# How many values each of these takes
SEVERAL = {"max": (1, 99), "min": (1, 99), "mod": (2, 2), "root": (2, 2), "ncr": (2, 2), "npr": (2, 2), "atan2": (2, 2), "normal": (1, 3), "total": (1, 99), "mean": (1, 99), "median": (1, 99),
           "stdev": (1, 99), "pstdev": (1, 99), "length": (1, 1), "distance": (2, 2), "middle": (2, 2), "gcd": (2, 99), "lcm": (2, 99)}
SHAPES = {"segment": (2, 2), "vector": (1, 2), "polygon": (3, 99), "circle": (2, 2), "line": (2, 2), "sphere": (2, 2), "plane": (3, 3), "histogram": (1, 2), "boxplot": (1, 1)}
WORDS = sorted({*FUNCTIONS, *SAME, *SEVERAL, *SHAPES, "area", "pi", "mod"} - set("√∛"), key=len, reverse=True)
LETTER = r"[^\W\d_⁰¹²³⁴-⁹₀-₉ᵃ-ᶿ]"
LOW = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
SMALL = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻"
SIGNS = {**sums.SIGNS, "[": "[", "]": "]", "<=": "≤", ">=": "≥", "=<": "≤", "!=": "≠", "==": "=", "...": "…", "..": "…", "″": "''", "′": "'", "’": "'", "\"": "''", "‴": "'''", "∼": "~", "∖": "\\"}
SIGNS.pop(":")
TOKEN = re.compile(rf"""\s*(?:
    (?P<number>(?:\d+(?:\.(?!\.)\d*)?|\.\d+)(?:[eE][+\-−]?\d+)?)
    |(?P<slope>d\s*/\s*d\s*(?P<by>[a-zθφ])(?![a-z]))
    |(?P<small>[{SMALL}]+)
    |(?P<name>{LETTER}+)
    |(?P<low>[₀-₉]+|_\{{?\w+\}}?)
    |(?P<sign>\*\*|<=|>=|=<|!=|==|\.\.\.|\.\.|\.(?=[xyzXYZ])|[-+−–*×·∙/÷∕^()\[\]{{}}|!%,;:=<>≤≥≠…'′″‴’"~∼√∛∫∑∏∞])
    )""", re.X)
RELATIONS = "=<>≤≥≠~"


class Token(NamedTuple):
    kind: str
    what: object
    apart: bool = False                 # a space came before it


def tokens(text, style):
    """The line in pieces."""
    text = sums.plain(text).rstrip()
    if len(text) > LONGEST:
        raise Problem("This is too long")
    if style.point == ",":              # 1,5 is a number, and 1, 5 or 1; 5 are two
        text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    found, at = [], 0
    while at < len(text):
        part = TOKEN.match(text, at)
        if not part:
            raise Problem("The calculator doesn't know “{text}”", text=text[at:].strip()[:1])
        kind, what, apart = part.lastgroup if part.lastgroup != "by" else "slope", part[0].strip(), part[0][:1].isspace()
        at = part.end()
        if kind == "number":
            value = float(what.replace("−", "-"))
            if not math.isfinite(value):
                raise sums.too_big()
            found.append(Token(kind, value, apart))
        elif kind == "slope":
            found.append(Token(kind, part["by"], apart))
        elif kind == "small":
            found.append(Token(kind, what, apart))
        elif kind == "low":
            low = what.strip("_{}").translate(LOW)
            if found and found[-1].kind == "name" and (len(found[-1].what) == 1 or found[-1].what == "log"):
                found[-1] = found[-1]._replace(what=found[-1].what + low)
            else:
                raise Problem("The calculator doesn't know “{text}”", text=what)
        elif kind == "sign":
            what = SIGNS.get(what, what)
            found += [Token("sign", "'", apart)] * len(what) if set(what) == {"'"} else [Token("name" if what in "√∛∫∑∏∞" else "sign", what, apart)]
        else:
            found += split(what, apart)
    return found


def split(word, apart):
    """"xsin" and "2πx" are several names together."""
    out, rest, low, alone = [], word, word.lower(), 0
    while rest:
        name = next((n for n in WORDS if low.startswith(n) and (n != "tg" or low == "tg")), None)
        if name and not (name == "e" or len(name) == 1):
            out.append(Token("name", SAME.get(name, name), apart))
            alone = 0
        else:
            name = rest[0]
            alone += 1
            if alone > 3:                                           # "hello" isn't h×e×l×l×o
                raise Problem("The calculator doesn't know “{text}”", text=word)
            out.append(Token("name", {"ϑ": "θ", "ϕ": "φ", "µ": "μ"}.get(name, name), apart))
        rest, low, apart = rest[len(name):], low[len(name):], False
    return out


class Reader:
    """Turns a line into a tree: 2+3×x becomes ("+", 2, ("×", 3, x)). × goes before +, and ^ before both."""

    def __init__(self, text, style=Style(), functions=frozenset()):
        self.parts, self.functions = tokens(text, style), functions
        self.at, self.deep, self.bars = 0, 0, 0

    def next(self, ahead=0):
        at = self.at + ahead
        return self.parts[at] if at < len(self.parts) else Token(None, None)

    def take(self, *signs, kind="sign"):
        if self.next().kind == kind and self.next().what in signs:
            self.at += 1
            return self.parts[self.at - 1].what
        return None

    def need(self, sign):
        if not self.take(sign):
            raise Problem("A bracket is missing", unfinished=True)

    def whole(self):
        """The line, and what's written after it behind commas."""
        if not self.parts:
            raise sums.unfinished()
        try:
            parts = [self.statement()]
            while self.take(",", ";"):
                if self.at < len(self.parts):
                    parts.append(self.statement())
        except RecursionError:
            raise Problem("This is too long") from None
        if self.at < len(self.parts):
            raise Problem("There's a bracket too many") if self.next().what in (")", "]", "}") else sums.unfinished()
        return parts

    def statement(self):
        """x² + y² < 9, or 0 < x < 3, or t = 0…2π, or only a formula."""
        first = self.sum()
        ops, parts = [], [first]
        while sign := self.take(*RELATIONS):
            ops.append(sign)
            parts.append(self.sum())
            if sign == "=" and self.take("…"):
                return "range", first, parts[-1], self.sum()
        return ("rel", tuple(ops), tuple(parts)) if ops else first

    def sum(self):
        self.deep += 1
        if self.deep > DEEPEST:
            raise Problem("This is too long")
        left = self.product()
        while sign := self.take("+", "−"):
            right = self.product()
            left = (sign + "%", left, right[1]) if right[0] == "%" else (sign, left, right)
        self.deep -= 1
        return left

    def product(self):
        left = self.signed()
        while True:
            sign = self.take("×", "÷") or self.take("mod", kind="name")
            if not sign and not self.starts():
                return left
            left = (sign or "×", left, self.signed())

    def starts(self):
        """Something to multiply with, without a sign: 2π, 3(4+5), x²{x>0}."""
        part = self.next()
        return part.kind in ("number", "slope") or part.kind == "name" and part.what != "mod" or part.kind == "sign" and (part.what in "({" or part.what == "[" or part.what == "|" and not self.bars)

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

    @staticmethod
    def raised(part):
        if not re.fullmatch(r"⁻?[^⁻]{1,6}", part.what):
            raise Problem("The calculator doesn't know “{text}”", text=part.what)
        return float(part.what.translate(sums.SMALL))

    def after(self):
        node = self.single()
        while True:
            if sign := self.take("!", "%"):
                node = (sign, node)
            elif self.next().kind == "small":
                node = ("^", node, ("num", self.raised(self.next())))
                self.at += 1
            elif self.next() == Token("sign", ".", self.next().apart) and self.next(1).kind == "name" and self.next(1).what in "xyzXYZ":
                self.at += 2
                node = ("part", node, "xyz".index(self.parts[self.at - 1].what.lower()))
            elif self.next().what == "[" and not self.next().apart and node[0] in ("name", "list", "span"):
                self.at += 1
                node = ("item", node, self.sum())
                self.need("]")
            else:
                return node

    def values(self, end):
        """What stands between brackets, with commas between."""
        bars, self.bars = self.bars, 0
        out = []
        while not self.take(end):
            if self.next().kind is None:
                if out and end == ")":              # at the very end, a bracket may be left out
                    break
                raise Problem("A bracket is missing", unfinished=True)
            if out:
                if not self.take(",", ";"):
                    raise Problem("A bracket is missing", unfinished=True)
            out.append(self.statement())
        self.bars = bars
        return out

    def single(self):
        part = self.next()
        kind, what = part.kind, part.what
        self.at += 1
        if kind == "number":
            return "num", what
        if kind == "slope":
            inside = self.power() if self.next().what == "(" else self.product()
            return "slope", inside, what
        if kind == "sign":
            if what == "(":
                inside = self.values(")")
                if not inside:
                    raise sums.unfinished()
                if any(a[0] in ("rel", "range") for a in inside):
                    raise Problem("This isn't finished yet", unfinished=True)
                if len(inside) > 3:
                    raise Problem("A point has two or three values")
                return inside[0] if len(inside) == 1 else ("point", *inside)
            if what == "[":
                return self.list()
            if what == "{":
                return self.cases()
            if what == "|":
                self.bars += 1
                inside = self.sum()
                self.bars -= 1
                if not self.take("|"):
                    raise Problem("A bracket is missing", unfinished=True)
                return "abs", inside
            raise sums.unfinished()
        if kind == "name":
            return self.named(what)
        raise sums.unfinished()

    def list(self):
        """[1, 2, 3], [1…10] or [0, 0.5…10]"""
        bars, self.bars = self.bars, 0
        out = []
        while not self.take("]"):
            if out and not self.take(",", ";"):
                raise Problem("A bracket is missing", unfinished=True)
            out.append(self.sum())
            if self.take("…"):
                if len(out) > 2:
                    raise sums.unfinished()
                last = self.sum()
                self.need("]")
                self.bars = bars
                return "span", out[0], out[1] if len(out) > 1 else None, last
        self.bars = bars
        if not out:
            raise sums.unfinished()
        return out[0] if len(out) == 1 else ("list", *out)

    def cases(self):
        """{x > 0} is 1 there and nothing elsewhere. {x < 0: −x; x} has a value for each case."""
        found, other = [], None
        for _ in range(50):
            part = self.statement()
            if part[0] == "rel":
                conditions = [part]
                while self.next().what in (",", ";") and self.next().kind == "sign":
                    at = self.at
                    self.at += 1
                    more = self.statement()
                    if more[0] != "rel" or self.next().what == ":" and ":" not in [p.what for p in self.parts[at:self.at - 1]] and found:
                        self.at = at
                        break
                    if self.next().what == ":":
                        self.at = at
                        break
                    conditions.append(more)
                value = None
                if self.take(":"):
                    value = self.sum()
                found.append((conditions[0] if len(conditions) == 1 else ("and", *conditions), value))
            else:
                other = part
            if self.take("}"):
                break
            if other is not None or not self.take(",", ";"):
                raise Problem("A bracket is missing", unfinished=True)
        if not found:
            raise Problem("Write a condition in {{ }}, such as {{x > 0}}")
        return "cases", tuple(found), other

    def named(self, what):
        if what in ("∫", "∑", "∏"):
            return self.many(what)
        if what == "area" and self.next().what == "(":
            return self.many(what)
        if what.startswith("log") and what not in ("log", "log₂"):              # log₃(x)
            base = what[3:].translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
            if base != "10":
                inside = self.argument("log")
                return "÷", ("ln", inside), ("ln", ("num", float(base)) if base.isdigit() else ("name", base))
            what = "log"
        if what in FUNCTIONS:
            power = None
            if self.next().kind == "small":                     # sin²(x), sin⁻¹(x)
                power = self.raised(self.next())
                self.at += 1
            elif self.next().what == "^" and what not in "√∛":
                self.at += 1
                power = self.signed()
                if power[0] == "neg" and power[1] == ("num", 1.0) or power == ("num", -1.0):
                    power = -1.0
            if power == -1.0 and "a" + what in FUNCTIONS:
                return "a" + what, self.argument(what)
            node = self.call(what)
            return node if power is None else ("^", node, ("num", power) if isinstance(power, float) else power)
        if what in SEVERAL or what in SHAPES:
            if self.next().what != "(":
                raise sums.unfinished()
            self.at += 1
            inside, (least, most) = self.values(")"), (SEVERAL.get(what) or SHAPES[what])
            if len(inside) < least:
                raise sums.unfinished()
            if len(inside) > most:
                raise Problem("There are too many values in {name}", name=what)
            return ("shape" if what in SHAPES else "several", what, *inside)
        if what == "π":
            return "num", math.pi
        if what == "e":
            return "num", math.e
        if what == "∞":
            return "num", INF
        dashes = 0
        while self.next().what == "'" and what in self.functions:
            self.at += 1
            dashes += 1
        if what in self.functions and self.next().what == "(":
            self.at += 1
            return "apply", what, dashes, *self.values(")")
        if dashes:                                              # f' alone is f'(x)
            return "apply", what, dashes
        return "name", what

    def call(self, function):
        if self.next().what == "(" and function == "log":
            self.at += 1
            inside = self.values(")")
            if len(inside) == 2:                                # log(8; 2)
                return "÷", ("ln", inside[0]), ("ln", inside[1])
            if len(inside) != 1:
                raise sums.unfinished()
            return "log", inside[0]
        return function, self.argument(function)

    def argument(self, function):
        """Without brackets: sin 2x is sin(2x), but √9x is √(9)x."""
        if self.next().what == "(":
            self.at += 1
            inside = self.values(")")
            if len(inside) != 1 or inside[0][0] in ("rel", "range"):
                raise sums.unfinished()
            return inside[0]
        self.deep += 1
        if self.deep > DEEPEST:
            raise Problem("This is too long")
        if self.take("−"):
            node = ("neg", self.argument(function))
        elif function in "√∛":
            node = self.after()
        else:
            node = self.power()
            while self.next().kind == "name" and (self.next().what in ("π", "e") or len(self.next().what.rstrip("₀₁₂₃₄₅₆₇₈₉")) == 1 and self.next().what not in "√∛∫∑∏∞"):
                node = ("×", node, self.power())
        self.deep -= 1
        return node

    def many(self, sign):
        """∑(n²; n=1…5), ∫(x²; x=0…2), or without brackets: ∫ x² dx; 0…2"""
        if self.next().what == "(":
            before = self.at
            self.at += 1
            inside = self.values(")")
            ranges = [a for a in inside if a[0] == "range"]
            rest = [a for a in inside if a[0] != "range"]
            if len(ranges) == 1 and ranges[0][1][0] == "name" and 1 <= len(rest) <= (2 if sign == "area" else 1):
                return (sign, ranges[0][1][1], ranges[0][2], ranges[0][3], *rest)
            if sign == "∑" and not ranges and rest:
                return ("several", "total", *rest)
            if sign == "area":
                raise Problem("Say from where to where, for example: {example}", unfinished=True, example="area(x²; x=0…2)")
            self.at = before
        bars = self.bars
        body = self.product()
        self.bars = bars
        letter = None
        if sign == "∫" and body[0] == "×" and body[2][0] == "name":             # … · d · x
            if body[1] == ("name", "d"):
                letter, body = body[2][1], ("num", 1.0)
            elif body[1][0] == "×" and body[1][2] == ("name", "d"):
                letter, body = body[2][1], body[1][1]
        if self.take(",", ";"):
            part = self.statement()
            if part[0] == "range" and part[1][0] == "name":
                return sign, part[1][1], part[2], part[3], body
            if letter and self.take("…"):
                return sign, letter, part, self.sum(), body
        raise Problem("Say from where to where, for example: {example}", unfinished=True, example={"∫": "∫(x²; x=0…2)", "∑": "∑(n²; n=1…5)", "∏": "∏(n; n=1…5)", "area": "area(x²; x=0…2)"}[sign])


@functools.lru_cache(2000)
def read(text, style, functions):
    try:
        return Reader(text, style, functions).whole()
    except Problem as problem:
        return problem


# Trees: putting them together, without what changes nothing

ZERO, ONE = ("num", 0.0), ("num", 1.0)


def number(value):
    return "num", float(value)


def add(a, b):
    if a == ZERO:
        return b
    if b == ZERO:
        return a
    return "+", a, b


def less(a, b):
    if b == ZERO:
        return a
    return ("neg", b) if a == ZERO else ("−", a, b)


def times(a, b):
    if ZERO in (a, b):
        return ZERO
    if a == ONE:
        return b
    if b == ONE:
        return a
    return "×", a, b


def over(a, b):
    return a if b == ONE else ZERO if a == ZERO else ("÷", a, b)


def raised(a, b):
    return ONE if b == ZERO else a if b == ONE else ("^", a, b)


def names(node):
    """The letters that are free in a tree."""
    if not isinstance(node, tuple) or not node:
        return frozenset()
    if node[0] == "var":
        return frozenset((node[1],))
    if node[0] in ("∑", "∏", "∫"):
        return names(node[2]) | names(node[3]) | names(node[4]) - {node[1]}
    out = frozenset()
    for part in node:
        if isinstance(part, tuple):
            out |= names(part)
    return out


def swapped(node, letter, value):
    """The same with something else in a letter's place."""
    if not isinstance(node, tuple) or not node:
        return node
    if node == ("var", letter):
        return value
    if node[0] in ("∑", "∏", "∫") and node[1] == letter:
        return node[0], letter, swapped(node[2], letter, value), swapped(node[3], letter, value), node[4]
    return tuple(swapped(part, letter, value) for part in node)


def is_odd_root(node):
    """The 1/3 in x^(1/3): then x may be negative."""
    return node[0] == "÷" and node[1][0] == node[2][0] == "num" and node[1][1] % 2 == 1 and node[2][1] % 2 == 1


def slope(node, x):
    """The derivative, by the rules one learns at school."""
    if x not in names(node):
        return ZERO
    kind = node[0]
    if kind == "var":
        return ONE
    a = node[1]
    if kind == "neg":
        return times(number(-1), slope(a, x))
    if kind in ("+", "−"):
        return (add if kind == "+" else less)(slope(a, x), slope(node[2], x))
    if kind == "×":
        return add(times(slope(a, x), node[2]), times(a, slope(node[2], x)))
    if kind == "÷":
        b = node[2]
        if x not in names(b):
            return over(slope(a, x), b)
        return over(less(times(slope(a, x), b), times(a, slope(b, x))), raised(b, number(2)))
    if kind == "^":
        b = node[2]
        if x not in names(b):
            if b[0] == "num":
                return times(times(b, raised(a, number(b[1] - 1))), slope(a, x))
            if is_odd_root(b):
                return times(times(b, ("÷", node, a)), slope(a, x))
            return times(times(b, ("^", a, less(b, ONE))), slope(a, x))
        if x not in names(a):
            return times(times(node, ("ln", a)), slope(b, x))
        return times(node, add(times(slope(b, x), ("ln", a)), over(times(b, slope(a, x)), a)))
    square = number(2)
    outer = {"sin": lambda: ("cos", a), "cos": lambda: ("neg", ("sin", a)), "tan": lambda: over(ONE, raised(("cos", a), square)), "sec": lambda: times(("sec", a), ("tan", a)),
             "csc": lambda: ("neg", times(("csc", a), ("cot", a))), "cot": lambda: ("neg", raised(("csc", a), square)), "asin": lambda: over(ONE, ("√", less(ONE, raised(a, square)))),
             "acos": lambda: ("neg", over(ONE, ("√", less(ONE, raised(a, square))))), "atan": lambda: over(ONE, add(ONE, raised(a, square))), "sinh": lambda: ("cosh", a), "cosh": lambda: ("sinh", a),
             "tanh": lambda: over(ONE, raised(("cosh", a), square)), "asinh": lambda: over(ONE, ("√", add(raised(a, square), ONE))), "acosh": lambda: over(ONE, ("√", less(raised(a, square), ONE))),
             "atanh": lambda: over(ONE, less(ONE, raised(a, square))), "exp": lambda: ("exp", a), "ln": lambda: over(ONE, a), "log": lambda: over(ONE, times(a, number(math.log(10)))),
             "log₂": lambda: over(ONE, times(a, number(math.log(2)))), "√": lambda: over(number(.5), ("√", a)), "∛": lambda: over(ONE, times(number(3), raised(("∛", a), square))),
             "abs": lambda: over(a, ("abs", a)), "erf": lambda: times(number(2 / math.sqrt(math.pi)), ("exp", ("neg", raised(a, square)))),
             "%": lambda: number(.01), "floor": lambda: ZERO, "ceil": lambda: ZERO, "round": lambda: ZERO, "sign": lambda: ZERO}.get(kind)
    if outer:
        return times(outer(), slope(a, x))
    if kind == "cases":
        return "cases", tuple((when, slope(value, x)) for when, value in a), slope(node[2], x) if node[2] is not None else None
    if kind == "call":
        out = ZERO
        for at, part in enumerate(node[2:]):
            if (inner := slope(part, x)) != ZERO:
                out = add(out, times(("call", f"{a}'{at}", *node[2:]), inner))
        return out
    if kind == "∑":
        if x not in names(node[2]) | names(node[3]):
            return "∑", a, node[2], node[3], slope(node[4], x)
    if kind == "∫":
        ends = less(times(swapped(node[4], a, node[3]), slope(node[3], x)), times(swapped(node[4], a, node[2]), slope(node[2], x)))
        return add(ends, ("∫", a, node[2], node[3], slope(node[4], x))) if x in names(node[4]) and x != a else ends
    if kind == "mod" and x not in names(node[2]):
        return slope(a, x)
    return "steep", node, x                 # no rule for it: measured instead


# From a tree to something quick

def power(a, b):
    if a < 0 and b != int(b):
        return NAN
    return a ** b


def odd_power(a, b):
    return -((-a) ** b) if a < 0 else a ** b


def factorial(v):
    return float(math.factorial(int(v))) if v == int(v) and 0 <= v <= 170 else math.gamma(v + 1)


def added(work, low, high):
    if not (math.isfinite(low) and math.isfinite(high)):
        return NAN if low == -INF else endless(work, low)
    low, high = math.ceil(low - 1e-9), math.floor(high + 1e-9)
    if high - low > STEPS:
        return NAN
    clock.look()
    return math.fsum(work(float(k)) for k in range(low, high + 1))


def endless(work, low):
    """A sum without an end, if it settles down."""
    clock.look()
    total, low, before, terms, totals = 0.0, math.ceil(low - 1e-9), INF, [], []
    for k in range(STEPS):
        term = work(float(low + k))
        total += term
        if abs(term) <= 1e-16 * abs(total) and abs(before) <= 1e-15 * abs(total):
            return total
        if k < 40:
            terms.append(term)
            totals.append(total)
        before = term
    # 1/n² gets small too slowly for that. Levin's way sees where such sums go, but only if they do go somewhere.
    one, two = abs(work(float(low + 1000))), abs(work(float(low + 4000)))
    turns = all(a * b < 0 for a, b in zip(terms[5:], terms[6:]))
    if not (0 < two < one and (turns or two < one * .19)) or any(v == 0 for v in terms):
        return NAN
    found = []
    for count in range(8, 17):
        above = below = 0.0
        for j in range(count + 1):
            share = (-1) ** j * math.comb(count, j) * ((j + 1) / (count + 1)) ** (count - 2) / terms[j]
            above += share * totals[j]
            below += share
        found.append(above / below)
    a, b = min(zip(found, found[1:]), key=lambda pair: abs(pair[0] - pair[1]))
    return b if abs(a - b) < 1e-8 * max(1, abs(b)) and abs(b - total) < 1e4 * two * STEPS else NAN


def multiplied(work, low, high):
    low, high = math.ceil(low - 1e-9), math.floor(high + 1e-9)
    if high - low > STEPS:
        return NAN
    return math.prod(work(float(k)) for k in range(low, high + 1))


NODES = ((0.9914553711208126, 0.022935322010529225, 0), (0.9491079123427585, 0.06309209262997855, 0.1294849661688697), (0.8648644233597691, 0.10479001032225018, 0),
         (0.7415311855993944, 0.14065325971552592, 0.27970539148927667), (0.5860872354676911, 0.1690047266392679, 0), (0.4058451513773972, 0.1903505780647854, 0.38183005050511894),
         (0.20778495500789847, 0.2044329400752989, 0), (0, 0.20948214108472783, 0.4179591836734694))


def piece(work, low, high):
    """Gauss and Kronrod's way to measure an area: the value, and how far it may be off."""
    half, middle = (high - low) / 2, (low + high) / 2
    fine = rough = 0.0
    for at, one, two in NODES:
        value = work(middle + half * at) + work(middle - half * at) if at else work(middle)
        fine += one * value
        rough += two * value
    return fine * half, abs(fine - rough) * abs(half)


def area(work, low, high, budget=60):
    """The integral of something from here to there, or nan if it can't be measured well."""
    if low == high:
        return 0.0
    if not (math.isfinite(low) and math.isfinite(high)):                # squeezed between −1 and 1
        if low > high:
            return -area(work, high, low, budget)
        old = work

        def squeezed(t):
            share = 1 - t * t
            value = old(t / share) * (1 + t * t) / (share * share)
            return value if math.isfinite(value) else 0.0
        turn = lambda v: math.copysign(1, v) if math.isinf(v) else (math.sqrt(1 + 4 * v * v) - 1) / (2 * v) if v else 0.0       # noqa: E731
        work, low, high, budget = squeezed, turn(low), turn(high), budget * 3
    try:
        value, off = piece(work, low, high)
        parts = [(off, low, high, value)]
        while off > 1e-10 * max(1e-3, abs(value)) and len(parts) < budget:
            clock.look()
            _off, a, b, _value = parts.pop(max(range(len(parts)), key=lambda i: parts[i][0]))
            middle = (a + b) / 2
            for x, y in ((a, middle), (middle, b)):
                found, wrong = piece(work, x, y)
                parts.append((wrong, x, y, found))
            value, off = math.fsum(p[3] for p in parts), math.fsum(p[0] for p in parts)
    except (ArithmeticError, ValueError, TypeError):
        return NAN
    return value if off < 1e-4 * max(1e-2, abs(value)) else NAN


def measured(work, at):
    """How steep it is there, by trying two places nearby."""
    step = 1e-5 * max(1, abs(at))
    return (8 * (work(at + step) - work(at - step)) - (work(at + 2 * step) - work(at - 2 * step))) / (12 * step)


def good(work):
    """For lists: empty places in a table don't count."""
    return lambda *values: work([v for v in values if v == v])


def spread(values, sample):
    centre = math.fsum(values) / len(values)
    return math.sqrt(math.fsum((v - centre) ** 2 for v in values) / (len(values) - sample))


def middle(values):
    values, half = sorted(values), len(values) // 2
    return values[half] if len(values) % 2 else (values[half - 1] + values[half]) / 2


def together(work):
    """gcd and lcm, for whole numbers."""
    return lambda *values: float(work(*map(int, values))) if all(v == int(v) for v in values) else NAN


def chosen(a, b, ordered=False):
    if not (a == int(a) and b == int(b)) or not 0 <= b <= a <= 1000:
        return 0.0 if a == int(a) and b == int(b) and a >= 0 else NAN
    return float((math.perm if ordered else math.comb)(int(a), int(b)))


# Everything that a line can use. Nothing else can be reached from what's typed.
TOOLS = {"__builtins__": {}, "nan": NAN, "inf": INF, "power": power, "odd_power": odd_power, "added": added, "multiplied": multiplied, "area": area, "measured": measured, "float": float,
         "f_sin": math.sin, "f_cos": math.cos, "f_tan": math.tan, "f_sec": lambda v: 1 / math.cos(v), "f_csc": lambda v: 1 / math.sin(v), "f_cot": lambda v: math.cos(v) / math.sin(v),
         "f_asin": math.asin, "f_acos": math.acos, "f_atan": math.atan, "f_sinh": math.sinh, "f_cosh": math.cosh, "f_tanh": math.tanh, "f_asinh": math.asinh, "f_acosh": math.acosh,
         "f_atanh": math.atanh, "f_exp": math.exp, "f_ln": math.log, "f_log": math.log10, "f_log2": math.log2, "f_root": math.sqrt, "f_cube": math.cbrt, "f_abs": abs, "f_floor": math.floor,
         "f_ceil": math.ceil, "f_round": lambda v: math.floor(v + .5), "f_sign": lambda v: float((v > 0) - (v < 0)), "f_gamma": math.gamma, "f_erf": math.erf, "f_factorial": factorial,
         "s_max": good(max), "s_min": good(min), "s_mod": lambda a, b: a % b, "s_root": lambda a, n: -((-a) ** (1 / n)) if a < 0 and n % 2 == 1 else power(a, 1 / n), "s_ncr": chosen,
         "s_npr": lambda a, b: chosen(a, b, True), "s_atan2": math.atan2, "s_normal": lambda x, m=0.0, d=1.0: math.exp(-((x - m) / d) ** 2 / 2) / (d * math.sqrt(2 * math.pi)) if d > 0 else NAN,
         "s_total": good(math.fsum), "s_mean": good(lambda v: math.fsum(v) / len(v)), "s_median": good(middle), "s_stdev": good(lambda v: spread(v, 1)), "s_pstdev": good(lambda v: spread(v, 0)),
         "s_gcd": together(math.gcd), "s_lcm": together(math.lcm), "F": {}}
QUICK = {"√": "root", "∛": "cube", "log₂": "log2", "!": "factorial"}


def safe(name):
    """A letter as a name that programs may use."""
    return "v" + "_".join(str(ord(c)) for c in name)


def written(node, level=0):
    """The tree as one short program. Only names from TOOLS, and those that safe() makes, can be in it."""
    kind = node[0]

    def held(text, own):
        return f"({text})" if own < level else text
    if kind == "num":
        value = node[1]
        return held(repr(value), 1 if value < 0 else 9) if math.isfinite(value) else "inf" if value > 0 else "nan" if value != value else "(-inf)"
    if kind in ("var", "val"):
        return safe(node[1]) if kind == "var" else "k" + safe(node[1])
    if kind == "neg":
        return held("-" + written(node[1], 4), 3)
    if kind in ("+", "−"):
        return held(f"{written(node[1], 1)} {'+' if kind == '+' else '-'} {written(node[2], 2)}", 1)
    if kind in ("×", "÷", "mod"):
        return held(f"{written(node[1], 2)} {dict([('×', '*'), ('÷', '/'), ('mod', '%')])[kind]} {written(node[2], 3)}", 2)
    if kind in ("+%", "−%"):
        return held(f"{written(node[1], 2)} * (1 {'+' if kind == '+%' else '-'} {written(node[2], 2)} / 100)", 2)
    if kind == "^":
        high = node[2]
        if high[0] == "num" and high[1] == int(high[1] if math.isfinite(high[1]) else 0):
            return held(f"{written(node[1], 5)} ** {written(high, 5)}", 4)
        return f"{'odd_power' if is_odd_root(high) else 'power'}({written(node[1])}, {written(high)})"
    if kind == "%":
        return held(f"{written(node[1], 2)} / 100", 2)
    if kind == "cases":
        out = written(node[2]) if node[2] is not None else "nan"
        for when, value in reversed(node[1]):
            out = f"({written(value)} if {condition(when)} else {out})"
        return out
    if kind in ("∑", "∏", "∫"):
        letter, low, high, body = node[1:]
        return f"{dict([('∑', 'added'), ('∏', 'multiplied'), ('∫', 'area')])[kind]}(lambda {safe(letter)}: {written(body)}, {written(low)}, {written(high)})"
    if kind == "steep":
        return f"measured(lambda {safe(node[2])}: {written(node[1])}, {safe(node[2])})"
    if kind == "call":
        return f"F[{node[1]!r}]({', '.join(written(part) for part in node[2:])})"
    if kind == "several":
        return f"s_{node[1]}({', '.join(written(part) for part in node[2:])})"
    return f"f_{QUICK.get(kind, kind)}({written(node[1])})"


def condition(node):
    if node[0] in ("and", "or"):
        return "(" + f" {node[0]} ".join(condition(part) for part in node[1:]) + ")"
    signs = {"=": "==", "≤": "<=", "≥": ">=", "≠": "!="}
    return "(" + "".join(written(part, 1) + (f" {signs.get(op, op)} " if op else "") for part, op in zip(node[2], (*node[1], ""))) + ")"


@functools.lru_cache(4000)
def prepared(source):
    try:
        return compile(source, "graph", "eval")
    except (SyntaxError, RecursionError, MemoryError, OverflowError):
        raise Problem("This is too long") from None


WRONG = (ArithmeticError, ValueError, TypeError, RecursionError)


def toughness(node, functions):
    """About how many steps one value takes."""
    if not isinstance(node, tuple) or not node:
        return 0
    own = sum(toughness(part, functions) for part in node if isinstance(part, tuple)) + 1
    if node[0] == "call":
        return own + functions.toughness(node[1])
    return own * 60 if node[0] in ("∑", "∏", "∫") else own * 4 if node[0] == "steep" else own


class Quick:
    """A formula with some letters, ready to use: quick(3) is its value, or nan, and row() gives many at once."""

    def __init__(self, tree, letters, tools):
        self.tree, self.letters, self.tools, self.list = tree, letters, tools, None
        self.tough = toughness(tree, tools["F"])
        if self.tough > TOUGHEST:
            raise Problem("This is too much to draw")
        self.source = written(tree)
        self.one = eval(prepared(f"lambda {', '.join(map(safe, letters))}: {self.source}"), tools)

    def __call__(self, *at):
        try:
            value = float(self.one(*at))
            return value if value - value == 0 else NAN
        except WRONG:
            return NAN

    def row(self, places, *rest):
        """The values for many places of the first letter. The others stay the same."""
        if self.list is None:
            first, *others = map(safe, self.letters)
            self.list = eval(prepared(f"lambda {', '.join(['places', *others])}: [{self.source} for {first} in places]"), self.tools)
        clock.look()
        try:
            if self.tough > 400:
                raise ValueError            # in small portions, so that it can be stopped
            return self.list(places, *rest)
        except WRONG:
            out = []
            for at in range(0, len(places), 24):            # only the part with the gap has to go step by step
                some = places[at:at + 24]
                clock.look()
                try:
                    out += self.list(some, *rest)
                except WRONG:
                    out += [self(place, *rest) for place in some]
            return out


# The lines of a graph

class Part(NamedTuple):
    """One thing to draw. What's in work depends on its kind."""
    kind: str                   # curve, across, path, points, implicit, region, shade, segment, polygon, vector, line, circle … and for 3D: space, surface, sheet, level
    work: tuple = ()
    ends: tuple = None          # from where to where its letter goes
    facts: dict = {}


class Entry:
    """What one line means."""

    def __init__(self, kind="empty"):
        self.kind, self.parts, self.value, self.name, self.problem, self.missing = kind, [], None, "", None, ()
        self.slider = self.letter = self.fit = self.ends = None
        self.limited = False            # its ends are in the line itself


class Line(NamedTuple):
    text: str
    ends: tuple = None          # for curves with a letter of their own, if they aren't in the text


DEFINES = re.compile(rf"\s*({LETTER}(?:[₀-₉]+|_\{{?\w+\}}?)?)\s*\(\s*({LETTER}(?:[₀-₉]+)?(?:\s*[,;]\s*{LETTER}(?:[₀-₉]+)?)*)\s*\)\s*=")
TRIG, ARC = ("sin", "cos", "tan", "sec", "csc", "cot"), ("asin", "acos", "atan")


def tidy_name(name):
    return re.sub(r"_\{?(\w+)\}?", lambda m: m[1].translate(LOW), name)


NUMBERED = re.compile(r"\s*([A-Za-z]\d+)\s*(?:=(?!=)|\([a-z]\)\s*=)")
WHERE = re.compile(r"\s+(?:for|where|when|if|with|and)\s+(?=.*[<>≤≥=])", re.I)
BOTH = re.compile(r"\s*x\s*=\s*([^=,;<>≤≥]*(?<![a-z])t(?![a-z])[^=,;<>≤≥]*)[,;]\s*y\s*=\s*([^=,;<>≤≥]+)(?:[,;]\s*z\s*=\s*([^=,;<>≤≥]+))?((?:[,;].*)?)")


def plainer(texts, unit):
    """What people write in other ways: y1 and y₁, x² for x > 0, x = cos t, y = sin t, and sin(30°)."""
    numbered = {found[1] for text in texts if (found := NUMBERED.match(text))}
    out = []
    for text in texts:
        for name in numbered:
            text = re.sub(rf"(?<![A-Za-z]){name}(?![\d.A-Za-z])", name[0] + name[1:].translate(LOW), text)
        text = WHERE.sub(", ", text)
        text = re.sub(r"\s*(?:y\s*=\s*)?normal\s*\(([^()x]+[,;][^()x]+)\)\s*", r"y = normal(x; \1)", text) if re.fullmatch(r"[^x]*", text) else text              # the curve, not one of its heights
        if found := BOTH.fullmatch(text):
            text = f"({'; '.join(part.strip() for part in found.groups()[:3] if part)}){found[4]}"
        if "°" in text:
            text = re.sub(r"(\d[\d.,]*|(?<![a-zα-ω])[a-zα-ω])\s*°", lambda m: f"({m[1]}×π/{180 * unit:.15g})", text)
        out.append(text)
    return out


class Sheet:
    """All lines together: f(x) = … and a = 2 can be used in the others, in any order."""

    def __init__(self, lines, style=Style(), angle="radians", space=False, lists=None):
        self.style, self.space, self.lists = style, space, lists or {}
        self.unit = {"degrees": math.pi / 180, "gradians": math.pi / 200}.get(angle, 1)
        self.axes = ("x", "y", "z") if space else ("x", "y")
        self.tools = dict(TOOLS)
        self.tools["F"] = self.functions = Functions(self)
        lines = [line if isinstance(line, Line) else Line(line) for line in lines]
        own, texts = {}, plainer([line.text for line in lines], self.unit)
        for at, text in enumerate(texts):
            if (found := DEFINES.match(text)) and tidy_name(found[1]) not in ("x", "y", "z", "e", "r"):
                own.setdefault(tidy_name(found[1]), at)
        self.known = frozenset(own)
        self.trees = [read(text, style, self.known) if text.strip() else None for text in texts]
        self.where, self.done, self.busy, self.bodies = {}, {}, set(), {}
        for at, tree in enumerate(self.trees):
            if tree and not isinstance(tree, Problem) and tree[0][0] == "rel" and tree[0][1] == ("=",):
                left = tree[0][2][0]
                if left[0] == "name" and not self.reserved(left[1]):
                    self.where.setdefault(left[1], at)
                elif left[0] == "apply" and not left[2]:
                    self.where.setdefault(left[1], at)
        self.entries = []
        for at, line in enumerate(lines):
            self.entries.append(self.entry(at, line))

    def reserved(self, name):
        return name in self.axes or name in ("θ", "r") or self.space and name in ("t", "u", "v", "ρ", "φ")

    # What a name stands for

    def meaning(self, name):
        """("value" or "list" …, tree). Works in any order, but not in circles."""
        if name in self.done:
            found = self.done[name]
            if isinstance(found, Problem):
                raise found
            return found
        if name in self.lists:
            values = self.lists[name]
            self.done[name] = found = [number(v) for v in values]
            return found
        if name not in self.where:
            return None
        if name in self.busy:
            raise Problem("{name} would need itself to be worked out", name=name)
        self.busy.add(name)
        try:
            tree = self.trees[self.where[name]][0][2]
            found = self.spread(tree[1], {})
            free = self.free(found)
            if not free:
                found = self.settled(name, found)
            self.done[name] = found
        except Problem as problem:
            self.done[name] = problem
            raise
        finally:
            self.busy.discard(name)
        return found

    def settled(self, name, found):
        """Its value is worked out once, and then it's only looked up."""
        if isinstance(found, list):
            return [self.settled(f"{name}.{at}", part) for at, part in enumerate(found)]
        if found[0] == "point":
            return ("point", *(self.settled(f"{name}.{'xyz'[at]}", part) for at, part in enumerate(found[1:])))
        if found[0] == "shape":
            return found
        self.tools["k" + safe(name)] = self.value(found)
        return "val", name

    def value(self, tree):
        return Quick(tree, (), self.tools)()

    @staticmethod
    def free(found):
        return names(tuple(found)) if isinstance(found, list) else names(found)

    # Lists and points: [1, 2]·x is two curves

    def spread(self, node, own):
        """The tree with every name looked up. A list of trees, if there's a list in it."""
        kind = node[0]
        if kind == "num":
            return node
        if kind == "name":
            name = node[1]
            if name in own:
                return own[name]
            if name in self.known:                              # f alone means f(x)
                return self.spread(("apply", name, 0), own)
            found = self.meaning(name)
            if found is not None:
                return found
            return "var", name
        if kind == "apply":
            return self.applied(node, own)
        if kind == "list":
            out = []
            for part in node[1:]:
                part = self.spread(part, own)
                out += part if isinstance(part, list) else [part]
            return self.short(out)
        if kind == "span":
            first, second, last = (self.fixed(part, own) if part else None for part in node[1:])
            step = second - first if second is not None else 1 if last >= first else -1
            if not step or not all(map(math.isfinite, (first, step, last))) or (last - first) / step > MOST:
                raise Problem("This list is too long")
            return [number(first + step * i) for i in range(max(0, int(math.floor((last - first) / step + 1e-9)) + 1))]
        if kind == "item":
            found, at = self.spread(node[1], own), self.fixed(node[2], own)
            if not isinstance(found, list) or at != int(at) or not 1 <= at <= len(found):
                raise Problem("There's nothing at that place in the list")
            return found[int(at) - 1]
        if kind == "slope":
            inside = self.spread(node[1], {**own, node[2]: ("var", node[2])})
            back = own.get(node[2], ("var", node[2]))
            one = lambda tree: swapped(slope(self.plain(tree), node[2]), node[2], back)         # noqa: E731
            return [one(tree) for tree in inside] if isinstance(inside, list) else one(inside)
        if kind in ("∑", "∏", "∫"):
            letter = node[1]
            inside = {**own, letter: ("var", letter)}
            return self.each(lambda low, high, body: (kind, letter, self.plain(low), self.plain(high), self.plain(body)), self.spread(node[2], own), self.spread(node[3], own), self.spread(node[4], inside))
        if kind == "area":
            letter, inside = node[1], {**own, node[1]: ("var", node[1])}
            bodies = [self.plain(self.single(self.spread(part, inside))) for part in node[4:]]
            top = bodies[0] if len(bodies) == 1 else ("−", *bodies)
            return "∫", letter, self.plain(self.single(self.spread(node[2], own))), self.plain(self.single(self.spread(node[3], own))), ("abs", top)
        if kind == "cases":
            return self.cases(node, own)
        if kind == "several":
            return self.several(node, own)
        if kind == "shape":
            return ("shape", node[1], *(tuple(["group", *part]) if isinstance(part, list) else part for part in (self.spread(part, own) for part in node[2:])))
        if kind == "part":
            return self.each(lambda point: self.axis(point, node[2]), self.spread(node[1], own))
        if kind == "point":
            return self.each(lambda *parts: ("point", *map(self.plain, parts)), *(self.spread(part, own) for part in node[1:]))
        if kind in ("rel", "range", "and"):
            raise Problem("Write one equation at a time")
        return self.each(functools.partial(self.joined, kind), *(self.spread(part, own) for part in node[1:]))

    @staticmethod
    def axis(point, at):
        if point[0] != "point" or at + 1 >= len(point):
            raise Problem("Only a point has a {letter} of its own", letter="xyz"[at])
        return point[at + 1]

    @staticmethod
    def plain(tree):
        if isinstance(tree, list) or tree[0] in ("point", "shape", "group"):
            raise Problem("This doesn't work with points or lists")
        return tree

    @staticmethod
    def single(tree):
        if isinstance(tree, list):
            raise Problem("This doesn't work with points or lists")
        return tree

    def fixed(self, node, own):
        tree = self.single(self.spread(node, own))
        if names(tree):
            raise Problem("This needs a number that doesn't change")
        if tree in (("num", INF), ("neg", ("num", INF))):
            return INF if tree[0] == "num" else -INF
        value = self.value(tree)
        if value != value:
            raise sums.no_answer()
        return value

    @staticmethod
    def short(items):
        if len(items) > MOST:
            raise Problem("This list is too long")
        return items

    @staticmethod
    def each(work, *parts):
        """Does it for each value, if there are lists. The shortest list decides."""
        lists = [part for part in parts if isinstance(part, list)]
        if not lists:
            return work(*parts)
        return [work(*(part[i] if isinstance(part, list) else part for part in parts)) for i in range(min(map(len, lists)))]

    def joined(self, kind, *parts):
        """A sum with points: (1, 2) + (3, 4), or 2·(1, 2)."""
        points = [part for part in parts if part[0] == "point"]
        if any(part[0] in ("shape", "group") for part in parts):
            raise Problem("This doesn't work with points or lists")
        if points:
            if kind == "neg":
                return "point", *(("neg", v) for v in parts[0][1:])
            a, b = parts if len(parts) == 2 else (None, None)
            if b and kind in ("+", "−") and a[0] == b[0] == "point" and len(a) == len(b):
                return "point", *((kind, v, w) for v, w in zip(a[1:], b[1:]))
            if b and kind == "×" and len(points) == 1:
                scale, point = (b, a) if a[0] == "point" else (a, b)
                return "point", *(times(scale, v) for v in point[1:])
            if b and kind == "÷" and a[0] == "point" and b[0] != "point":
                return "point", *(over(v, b) for v in a[1:])
            raise Problem("This doesn't work with points or lists")
        if self.unit != 1:
            if kind in TRIG:
                return kind, times(number(self.unit), parts[0])
            if kind in ARC:
                return "÷", (kind, *parts), number(self.unit)
        return (kind, *parts)

    def cases(self, node, own):
        lists = []

        def look(part):
            part = self.spread(part, own)
            if isinstance(part, list):
                lists.append(len(part))
            return part

        def when(part):
            return ("and", *map(when, part[1:])) if part[0] == "and" else ("rel", part[1], tuple(map(look, part[2])))
        found, other = [(when(a), look(value) if value is not None else ONE) for a, value in node[1]], look(node[2]) if node[2] is not None else None

        def pick(part, i):
            if isinstance(part, list):
                return part[i]
            if part and part[0] in ("and", "rel"):
                return ("and", *(pick(p, i) for p in part[1:])) if part[0] == "and" else ("rel", part[1], tuple(pick(p, i) for p in part[2]))
            return part
        made = [("cases", tuple((pick(a, i), self.plain(pick(b, i))) for a, b in found), self.plain(pick(other, i)) if other is not None else None) for i in range(min(lists, default=1))]
        return made if lists else made[0]

    def several(self, node, own):
        name, parts = node[1], [self.spread(part, own) for part in node[2:]]
        if name in ("total", "mean", "median", "stdev", "pstdev", "length") or name in ("max", "min", "gcd", "lcm") and any(isinstance(p, list) for p in parts):
            values = [v for part in parts for v in (part if isinstance(part, list) else [part])]
            if name == "length":
                return number(len(values))
            if name in ("total", "mean") and values and values[0][0] == "point":
                out = functools.reduce(lambda a, b: self.joined("+", a, b), values)
                return out if name == "total" else self.joined("÷", out, number(len(values)))
            if not values:
                raise sums.no_answer()
            return ("several", name, *map(self.plain, values))
        if name in ("distance", "middle"):
            def work(a, b):
                if a[0] != "point" or len(a) != len(b):
                    raise Problem("This needs two points")
                if name == "middle":
                    return self.joined("÷", self.joined("+", a, b), number(2))
                return "√", functools.reduce(add, (raised(("−", v, w), number(2)) for v, w in zip(a[1:], b[1:])))
            return self.each(work, *parts)
        if name == "mod":
            return self.each(lambda a, b: ("mod", self.plain(a), self.plain(b)), *parts)
        return self.each(lambda *values: ("several", name, *map(self.plain, values)), *parts)

    def applied(self, node, own):
        """f(x − 2), f'(x), or f alone."""
        _kind, name, dashes, *parts = node
        letters, bodies = self.body(name)
        if not parts:
            parts = [own.get(letter) or ("var", letter) for letter in letters]
        else:
            parts = [self.spread(part, own) for part in parts]
        if len(parts) == 1 and not isinstance(parts[0], list) and parts[0][0] == "point" and len(letters) == len(parts[0]) - 1:       # f((1, 2))
            parts = list(parts[0][1:])
        if len(parts) != len(letters):
            raise Problem("{name} needs {n} values", name=name, n=len(letters))
        if dashes and len(letters) != 1:
            raise Problem("′ only works with one letter")
        key = lambda at: f"{name}#{at}" + "'0" * dashes             # noqa: E731
        if isinstance(bodies, list):
            return [self.single(self.each(lambda *values, at=at: self.called(key(at), values, body), *parts)) for at, body in enumerate(bodies)]
        return self.each(lambda *values: self.called(key(0), values, bodies), *parts)

    def called(self, key, values, body):
        if body[0] == "point":                              # a point that moves: put together in place
            letters = self.body(key.split("#")[0])[0]
            if "'" in key:
                times_ = key.count("'")
                parts = list(body[1:])
                for _ in range(times_):
                    parts = [slope(part, letters[0]) for part in parts]
                body = ("point", *parts)
            for letter, value in zip(letters, values):
                body = swapped(body, letter, ("var", "\0" + letter))
            for letter, value in zip(letters, values):
                body = swapped(body, "\0" + letter, self.plain(value))
            return body
        return ("call", key, *map(self.plain, values))

    def body(self, name):
        """The letters of a function, and its formula."""
        if name in self.bodies:
            found = self.bodies[name]
            if isinstance(found, Problem):
                raise found
            return found
        if name in self.busy:
            raise Problem("{name} would need itself to be worked out", name=name)
        if name not in self.where:
            raise Problem("The calculator doesn't know “{text}”", text=name)
        self.busy.add(name)
        try:
            left, right = self.trees[self.where[name]][0][2]
            letters = [part[1] for part in left[3:]]
            if len(set(letters)) != len(letters):
                raise Problem("Every letter in the brackets can only be there once")
            tree = self.spread(right, {letter: ("var", letter) for letter in letters})
            if isinstance(tree, list):
                [self.plain(part) for part in tree]
            found = self.bodies[name] = letters, tree
            if strange := self.free(tree) - set(letters):
                raise self.unknown(strange)
        except Problem as problem:
            self.bodies[name] = problem
            raise
        finally:
            self.busy.discard(name)
        return found

    @staticmethod
    def unknown(letters):
        letters = sorted(letters)
        problem = Problem("Which number is {letters}?", letters=", ".join(letters))
        problem.missing = tuple(letters)
        return problem

    def quick(self, tree, *letters):
        if strange := names(tree) - set(letters):
            raise self.unknown(strange)
        return Quick(tree, letters, self.tools)

    # What a line is

    def entry(self, at, line):
        tree, entry = self.trees[at], Entry()
        if tree is None:
            return entry
        if isinstance(tree, Problem):
            entry.kind, entry.problem = "problem", tree
            return entry
        try:
            self.classify(entry, at, line, list(tree))
        except Problem as problem:
            entry.kind, entry.problem, entry.missing, entry.parts = "problem", problem, getattr(problem, "missing", ()), []
        except RecursionError:
            entry.kind, entry.problem, entry.parts = "problem", Problem("This is too long"), []
        except Slow:
            entry.kind, entry.problem, entry.parts = "problem", Problem("This takes too long"), []
            clock.give(.2)
        return entry

    def classify(self, entry, at, line, parts):
        first, *rest = parts
        entry.ends = line.ends
        if rest:                                    # y = x², 0 < x < 3   or   (cos t, sin t), t = 0…2π   or   (1, 2), (3, 4)
            limits = []
            for part in rest:
                if part[0] == "range" and part[1][0] == "name":
                    limits.append(("rel", ("≤", "≤"), (part[2], part[1], part[3])))
                elif part[0] == "rel" and not (first[0] == "rel" and "=" in part[1]):
                    limits.append(part)
                elif first[0] in ("point", "apply", "name", "list") and part[0] not in ("rel", "range"):
                    first = ("list", *(first[1:] if first[0] == "list" and len(first) > 2 else (first,)), part)
                else:
                    raise Problem("Write one equation at a time")
            if limits:
                only = ("cases", ((limits[0] if len(limits) == 1 else ("and", *limits), None),), None)
                first = (*first[:2], (*first[2][:-1], ("×", first[2][-1], only))) if first[0] == "rel" else ("×", first, only)
        if first[0] == "range":
            raise Problem("Write one equation at a time")
        if first[0] == "rel":
            self.related(entry, at, first)
        else:
            self.alone(entry, first)

    def related(self, entry, at, tree):
        ops, sides = tree[1], tree[2]
        if "~" in ops:
            self.fitted(entry, tree)
            return
        if ops == ("=",):
            left, right = sides
            if left[0] == "apply" and not left[2] and self.where.get(left[1]) == at and all(part[0] == "name" for part in left[3:]):
                self.function(entry, left[1])
                return
            if left[0] == "apply" and not left[2] and left[1] in self.where and self.where[left[1]] != at and all(part[0] == "name" for part in left[3:]):
                raise Problem("There's already a line for {name}", name=left[1])
            if left[0] == "name":
                self.equal(entry, at, left[1], right)
                return
            if right[0] == "name" and self.reserved(right[1]) and right[1] not in self.free(self.spread(left, {})):         # x² = y
                self.equal(entry, at, right[1], left)
                return
        if "≠" in ops:
            raise Problem("≠ can't be drawn")
        found = [self.spread(side, {}) for side in sides]
        if "=" in ops:
            if len(ops) > 1:
                raise Problem("Write one equation at a time")
            self.implicit(entry, self.each(lambda a, b: self.gap("=", a, b), *found))
            return
        # An inequality, or several in a row: 1 < x² + y² < 4
        chains = self.each(lambda *values: [(op, less(self.plain(b), self.plain(a)) if op in "<≤" else less(self.plain(a), self.plain(b))) for op, a, b in zip(ops, values, values[1:])], *found)
        chains = chains if chains and isinstance(chains[0], list) else [chains]
        entry.kind = "region"
        for chain in chains:
            trees = [self.flat(tree) for _op, tree in chain]
            free = frozenset().union(*map(names, trees))
            if not free:
                values = [self.value(tree) for tree in trees]
                entry.kind, entry.value = "truth", all(v > 0 or v == 0 and op in "≤≥" for v, (op, _tree) in zip(values, chain))
                return
            works = tuple(self.quick(tree, *self.axes) for tree in trees)
            entry.parts.append(Part("region", works, None, {"strict": tuple(op in "<>" for op, _tree in chain)}))

    def gap(self, _op, a, b):
        return less(self.plain(a), self.plain(b))

    def flat(self, tree):
        """r and θ, where they aren't on their own, in x and y. In space also ρ, from the middle, and φ, from the top."""
        x, y, z = (("var", c) for c in "xyz")
        flat = "+", ("^", x, number(2)), ("^", y, number(2))
        ways = {"r": ("√", flat), "θ": over(("several", "atan2", y, x), number(self.unit))}
        if self.space:
            ways |= {"ρ": ("√", ("+", flat, ("^", z, number(2)))), "φ": over(("several", "atan2", ("√", flat), z), number(self.unit))}
        for letter in names(tree) & set(ways):
            tree = swapped(tree, letter, ways[letter])
        return tree

    def implicit(self, entry, found):
        entry.kind = "implicit"
        for tree in found if isinstance(found, list) else [found]:
            tree = self.flat(tree)
            free = names(tree)
            if not free:
                entry.kind, entry.value = "truth", abs(self.value(tree)) < 1e-9
                return
            entry.parts.append(Part("implicit", (self.quick(tree, *self.axes),)))

    def equal(self, entry, at, name, right):
        """Something = a formula."""
        found = self.spread(right, {})
        free = self.free(found)
        trees = found if isinstance(found, list) else [found]
        if name in self.axes or name == "r" and not self.space:
            if any(tree[0] in ("point", "shape") for tree in trees):
                raise Problem("This doesn't work with points or lists")
            if name in free:
                self.implicit(entry, self.each(lambda tree: less(("var", name), tree), found))
                return
            entry.name = name
            if self.space:
                self.sheets(entry, name, [self.flat(tree) for tree in trees], self.free([self.flat(tree) for tree in trees]))
            elif name == "y":
                if free - {"x"}:                    # y = a letter without a number
                    raise self.unknown(free - {"x"})
                entry.kind, entry.letter = "curve", "x"
                entry.parts = [Part("curve", (self.quick(tree, "x"),)) for tree in trees]
            elif name == "x":
                if free - {"y"}:
                    raise self.unknown(free - {"y"})
                entry.kind, entry.letter = "across", "y"
                entry.parts = [Part("across", (self.quick(tree, "y"),)) for tree in trees]
            else:
                self.polar(entry, trees, free)
            return
        if self.space and name in ("r", "ρ") and not any(tree[0] in ("point", "shape") for tree in trees):
            if free <= ({"θ", "z"} if name == "r" else {"θ", "φ"}):
                self.round_about(entry, name, trees)
            else:
                self.implicit(entry, self.each(lambda tree: less(("var", name), tree), found))
            return
        if (name == "θ" or name == "φ" and self.space) and not free:            # straight through the middle, or a cone
            angles = [self.value(tree) * self.unit for tree in trees]
            self.implicit(entry, [less(times(number(math.cos(v)), ("var", "y")), times(number(math.sin(v)), ("var", "x"))) if name == "θ" else less(("var", "φ"), number(v / self.unit)) for v in angles])
            return
        if self.reserved(name):
            raise Problem("{name} can't have a value of its own here", name=name)
        if self.where.get(name) != at:
            raise Problem("There's already a line for {name}", name=name)
        found = self.meaning(name)
        entry.name = name
        if not free:
            self.known_value(entry, found, name)
            literal = right[1] if right[0] == "neg" else right
            if literal[0] == "num" and entry.kind == "value":
                entry.slider = name
            return
        self.free_formula(entry, trees, free)

    def known_value(self, entry, found, name=""):
        trees = found if isinstance(found, list) else [found]
        if trees and all(tree[0] == "point" for tree in trees):
            self.points(entry, trees, name)
        elif trees and trees[0][0] == "shape":
            self.shape(entry, trees)
        else:
            entry.kind = "value"
            values = [self.value(self.plain(tree)) for tree in trees]
            entry.value = values if isinstance(found, list) else values[0]
            if not isinstance(found, list) and values[0] != values[0]:
                raise sums.no_answer()

    def function(self, entry, name):
        letters, found = self.body(name)
        trees = found if isinstance(found, list) else [found]
        entry.name, entry.kind = name, "function"
        if trees[0][0] == "point":
            if len(letters) == 1:
                self.moving(entry, trees, letters[0])
            elif self.space and len(letters) == 2:
                self.moving(entry, trees, *letters)
        elif len(letters) == 1:
            entry.letter = letters[0]
            entry.parts = [Part("curve", (self.quick(tree, letters[0]),)) for tree in trees] if not self.space else []
        elif self.space and len(letters) == 2:
            entry.letter = letters
            entry.parts = [Part("sheet", (self.quick(tree, *letters),), None, {"axis": 2}) for tree in trees]

    def alone(self, entry, tree):
        """A formula without =."""
        found = self.spread(tree, {})
        free, trees = self.free(found), found if isinstance(found, list) else [found]
        if not trees:
            raise sums.no_answer()
        if not free:
            if tree[0] in ("∫", "area") and not self.space:
                self.shaded(entry, tree)
                return
            self.known_value(entry, found)
            return
        self.free_formula(entry, trees, free)

    def free_formula(self, entry, trees, free):
        """It has letters without a number: x for a curve, t for a path …"""
        if trees[0][0] == "point":
            letters = [c for c in ("t", "θ", "u", "v", "s") if c in free] or sorted(free)
            if self.space and len(free) == 2:
                self.moving(entry, trees, *sorted(free, key=lambda c: (c not in "uvst", c)))
            elif len(free) == 1:
                self.moving(entry, trees, letters[0])
            else:
                raise self.unknown(free - {letters[0]})
            return
        if trees[0][0] == "shape":
            raise self.unknown(free)
        if self.space:
            self.sheets(entry, "z", trees, free)
        elif free == {"θ"}:
            self.polar(entry, trees, free)
        elif len(free) == 1 and not free & {"y", "r"}:
            entry.kind, entry.letter = "curve", next(iter(free))
            entry.parts = [Part("curve", (self.quick(tree, entry.letter),)) for tree in trees]
        elif free <= {"x", "y"}:
            raise Problem("Write it as an equation, such as x² + y² = 25")
        else:
            raise self.unknown(free - {"x"} if free - {"x"} else free)

    def round_about(self, entry, name, trees):
        """r = f(θ, z) stands round the z axis, and ρ = f(θ, φ) lies round the middle."""
        turn = times(number(self.unit), ("var", "θ"))
        other, ends = ("z", (-1e6, 1e6)) if name == "r" else ("φ", (0.0, math.pi / self.unit))
        entry.kind, entry.letter, entry.limited = "surface", ("θ", other), True
        for tree in trees:
            if name == "r":
                points = times(tree, ("cos", turn)), times(tree, ("sin", turn)), ("var", "z")
            else:
                tilt = times(number(self.unit), ("var", "φ"))
                points = times(tree, times(("sin", tilt), ("cos", turn))), times(tree, times(("sin", tilt), ("sin", turn))), times(tree, ("cos", tilt))
            entry.parts.append(Part("surface", tuple(self.quick(part, "θ", other) for part in points), ((0.0, 2 * math.pi / self.unit), ends), {"tall": name == "r"}))

    def polar(self, entry, trees, free):
        if free - {"θ"}:
            raise self.unknown(free - {"θ"})
        entry.kind, entry.letter, turn = "polar", "θ", ("var", "θ")
        size = times(number(self.unit), turn)
        for tree in trees:
            r = self.quick(tree, "θ")
            ends = self.limits(entry, tree, "θ", entry.ends) or (0.0, self.round_trip(r) / self.unit)
            works = tuple(self.quick(times(tree, (way, size)), "θ") for way in ("cos", "sin"))
            entry.parts.append(Part("path", works, ends, {"r": r}))
        entry.ends = entry.parts[0].ends

    @staticmethod
    def round_trip(r):
        """After how many turns the curve comes back to where it began."""
        turn = 2 * math.pi
        for half in range(1, 25):
            far, good = half * math.pi, 0
            for i in range(24):
                at = .1234 + i * turn / 24.7
                a, b = r(at), r(at + far)
                if a != a and b != b or abs(b - (a if half % 2 == 0 else -a)) < 1e-9 * max(1, abs(a)):
                    good += 1
            if good == 24:
                return far
        return 12 * math.pi

    def limits(self, entry, tree, letter, given=None):
        """0 ≤ t ≤ 2π, if it's in the line."""
        found = []

        def look(node):
            if isinstance(node, tuple):
                if node and node[0] == "rel" and len(node[2]) == 3 and node[2][1] == ("var", letter) and not names((node[2][0], node[2][2])) and set(node[1]) <= set("<≤"):
                    found.append((self.value(node[2][0]), self.value(node[2][2])))
                for part in node:
                    look(part)
        look(tree)
        if found and found[0][1] > found[0][0]:
            entry.limited = True
            return found[0]
        return given

    def moving(self, entry, trees, *letters):
        """(cos t, sin t), and in space (u, v, u·v)."""
        entry.kind, entry.letter = "path" if len(letters) == 1 else "surface", letters[0] if len(letters) == 1 else letters
        size = 3 if self.space else 2
        for tree in trees:
            if tree[0] != "point" or len(tree) != size + 1:
                raise Problem("A point needs three values here") if self.space else Problem("A point needs two values here")
            works = tuple(self.quick(part, *letters) for part in tree[1:])
            if len(letters) == 1:
                ends = self.limits(entry, tree, letters[0], entry.ends) or self.usual(works)
                entry.parts.append(Part("path", works, ends))
                entry.ends = ends
            else:
                given = entry.ends or (None, None)
                ends = tuple(self.limits(entry, tree, letter, own) or (0.0, 2 * math.pi / self.unit) for letter, own in zip(letters, given))
                entry.parts.append(Part("surface", works, ends))
        if len(letters) == 2:
            entry.ends = entry.parts[0].ends

    def usual(self, works):
        """Once round, if it comes back to where it began. Else from −10 to 10."""
        turn = 2 * math.pi / self.unit
        for work in works:
            for i in range(6):
                a, b = work(.37 + i), work(.37 + i + turn)
                if a == a and b == b and abs(a - b) > 1e-9 * max(1, abs(a)):
                    return (0.0, 4 * turn) if self.space and len(works) == 3 and any(turns(w.tree) for w in works) else (-10.0, 10.0)
        return 0.0, turn

    def points(self, entry, trees, name=""):
        size = 3 if self.space else 2
        if any(len(tree) != size + 1 for tree in trees):
            raise Problem("A point needs three values here") if self.space else Problem("A point needs two values here")
        entry.kind, entry.value = "points", [tuple(self.value(part) for part in tree[1:]) for tree in trees]
        entry.parts = [Part("points", tuple(entry.value), None, {"name": name})]

    def shape(self, entry, trees):
        entry.kind = "shape"
        for tree in trees:
            name, given = tree[1], tree[2:]
            size = 3 if self.space else 2
            groups = [list(part[1:]) if part[0] == "group" else [part] for part in given]
            if name in ("histogram", "boxplot"):
                if self.space:
                    raise Problem("This only works in the flat graph")
                values = sorted(v for v in (self.value(self.plain(part)) for part in groups[0]) if v == v)
                if not values:
                    raise sums.no_answer()
                entry.parts.append(Part(name, tuple(values), None, {"wide": self.value(self.plain(given[1])) if len(given) > 1 else None}))
                continue
            flat = [part for group in groups for part in group]
            points = [tuple(self.value(v) for v in part[1:]) for part in flat if part[0] == "point"]
            others = [self.value(part) for part in flat if part[0] != "point"]
            if any(len(point) != size for point in points):
                raise Problem("A point needs three values here") if self.space else Problem("A point needs two values here")
            wanted = {"segment": (2, 0), "line": (2, 0), "circle": (1, 1), "sphere": (1, 1), "plane": (3, 0)}.get(name)
            if wanted and (len(points), len(others)) != wanted or name in ("sphere", "plane") and not self.space or name == "circle" and self.space or name in ("polygon", "vector") and others:
                raise Problem("Write points like this: {example}", example="(1; 2)" if self.style.point == "," else "(1, 2)")
            if name == "vector" and len(points) == 1:
                points.insert(0, (0.0,) * size)
            if name in ("sphere", "plane"):                     # as an equation with x, y and z
                p = points[0]
                gone = [less(("var", c), number(v)) for c, v in zip("xyz", p)]
                if name == "sphere":
                    tree = less(functools.reduce(add, (raised(v, number(2)) for v in gone)), number(others[0] ** 2))
                else:
                    (a, b, c), (d, e, f) = ([w - v for v, w in zip(p, q)] for q in points[1:])
                    tree = functools.reduce(add, (times(number(k), v) for k, v in zip((b * f - c * e, c * d - a * f, a * e - b * d), gone)))
                    if tree == ZERO:
                        raise Problem("These three points are in one line")
                entry.parts.append(Part("implicit", (Quick(tree, self.axes, self.tools),)))
                continue
            entry.parts.append(Part(name, tuple(points), None, {"size": others[0] if others else None}))

    def shaded(self, entry, tree):
        """∫(x²; x=0…2) on its own also shows the area."""
        letter, inside = tree[1], {tree[1]: ("var", tree[1])}
        low, high = self.fixed(tree[2], {}), self.fixed(tree[3], {})
        bodies = [self.quick(self.plain(self.single(self.spread(part, inside))), letter) for part in tree[4:]]
        entry.kind, entry.value, entry.ends = "shade", self.value(self.single(self.spread(tree, {}))), None
        entry.parts = [Part("shade", tuple(bodies), (low, high))]
        if entry.value != entry.value:
            raise Problem("This area can't be measured")

    def fitted(self, entry, tree):
        """y₁ ~ a·x₁ + b: the numbers that fit best."""
        if tree[1] != ("~",):
            raise Problem("Write one equation at a time")
        left, right = (self.spread(side, {}) for side in tree[2])
        if not isinstance(left, list) or not isinstance(right, list):
            raise Problem("Write it like this: {example}", example="y₁ ~ a·x₁ + b")
        letters = sorted(self.free(right) | self.free(left))
        ys = [self.value(self.plain(v)) for v in left]
        if not 1 <= len(letters) <= 8 or self.free(left):
            raise Problem("Write it like this: {example}", example="y₁ ~ a·x₁ + b")
        works = [self.quick(self.plain(v), *letters) for v in right]
        pairs = [(work, y) for work, y in zip(works, ys) if y == y and any(work(*[start] * len(letters)) - 1 < INF for start in (.7, 1.3, -.7))]
        entry.kind, entry.fit = "fit", best(lambda given: [work(*given) for work, _y in pairs], [y for _work, y in pairs], len(letters))
        if entry.fit is None:
            raise Problem("No good fit was found")
        entry.fit = dict(zip(letters, entry.fit[0])), entry.fit[1]
        # The curve itself: the list of x values becomes x again.
        own = {letter: number(value) for letter, value in entry.fit[0].items()}
        lists = [name for name in self.letters_of(tree[2][1]) if isinstance(self.done.get(name), list)]
        if len(lists) == 1 and not self.space:
            entry.parts = [Part("curve", (self.quick(self.plain(self.single(self.spread(tree[2][1], own | {lists[0]: ("var", "x")}))), "x"),))]
            entry.letter = "x"

    def letters_of(self, node):
        """The names in a line, before they're looked up."""
        if not isinstance(node, tuple):
            return set()
        return {node[1]} if node and node[0] == "name" else set().union(*(self.letters_of(part) for part in node if isinstance(part, tuple)), set())

    def sheets(self, entry, name, trees, free):
        """Surfaces in space: z = f(x, y), or x or y on its own side."""
        others = [axis for axis in "xyz" if axis != name]
        if free - set(others):
            raise self.unknown(free - set(others))
        entry.kind, entry.letter = "sheet", tuple(others)
        entry.parts = [Part("sheet", (self.quick(tree, *others),), None, {"axis": "xyz".index(name)}) for tree in trees]


def turns(tree):
    """Is there a sine or something like it in it?"""
    return isinstance(tree, tuple) and (tree[0] in TRIG or any(map(turns, tree[1:])))


class Functions(dict):
    """The functions of a sheet, and their derivatives. Each is only made when it's first used."""

    def __init__(self, sheet):
        super().__init__()
        self.sheet, self.trees, self.tough = sheet, {}, {}

    def tree(self, key):
        if key not in self.trees:
            name, _hash, rest = key.partition("#")
            which, *by = rest.split("'")
            letters, bodies = self.sheet.body(name)
            tree = bodies[int(which)] if isinstance(bodies, list) else bodies
            for at in by:
                tree = slope(tree, letters[int(at)])
            self.trees[key] = letters, tree
        return self.trees[key]

    def toughness(self, key):
        if key not in self.tough:
            self.tough[key] = min(toughness(self.tree(key)[1], self), 10 * TOUGHEST)
        return self.tough[key]

    def __missing__(self, key):
        letters, tree = self.tree(key)
        self[key] = made = eval(prepared(f"lambda {', '.join(map(safe, letters))}: {written(tree)}"), self.sheet.tools)
        return made


def curve(text, style=Style(), angle="radians"):
    """What gives y for an x, for a line that is such a curve."""
    entry = Sheet([text], style, angle).entries[0]
    if entry.problem:
        raise entry.problem
    if entry.kind == "value" and not isinstance(entry.value, list):
        return lambda _x, value=entry.value: value
    if entry.kind not in ("curve", "function") or len(entry.parts) != 1:
        raise Problem("Write it with y on its own, such as y = x² + 1") if entry.kind != "empty" else sums.unfinished()
    return entry.parts[0].work[0]


# Finding the numbers that fit best

def solved(rows, right):
    """A few equations with as many unknowns, or None."""
    size = len(rows)
    table = [[*row, value] for row, value in zip(rows, right)]
    for i in range(size):
        best_ = max(range(i, size), key=lambda r: abs(table[r][i]))
        if abs(table[best_][i]) < 1e-300:
            return None
        table[i], table[best_] = table[best_], table[i]
        for r in range(i + 1, size):
            share = table[r][i] / table[i][i]
            if share:
                table[r] = [a - share * b for a, b in zip(table[r], table[i])]
    out = [0.0] * size
    for i in range(size - 1, -1, -1):
        out[i] = (table[i][size] - math.fsum(table[i][k] * out[k] for k in range(i + 1, size))) / table[i][i]
    return out if all(map(math.isfinite, out)) else None


def closer(work, ys, start, rounds=60):
    """From a first guess, step by step to the numbers with the smallest squares of what's left."""
    def far(given):
        values = work(given)
        off = math.fsum((v - y) ** 2 for v, y in zip(values, ys)) if all(v == v for v in values) else INF
        return off, values
    given, ease = list(start), 1e-3
    off, values = far(given)
    if off == INF:
        return None
    for _ in range(rounds):
        slopes = []
        for k, value in enumerate(given):
            step = 1e-6 * max(1e-3, abs(value))
            up, down = work([*given[:k], value + step, *given[k + 1:]]), work([*given[:k], value - step, *given[k + 1:]])
            slopes.append([(a - b) / (2 * step) for a, b in zip(up, down)])
        if any(v != v for line in slopes for v in line):
            return None
        square = [[math.fsum(map(float.__mul__, a, b)) for b in slopes] for a in slopes]
        right = [math.fsum(s * (y - v) for s, y, v in zip(line, ys, values)) for line in slopes]
        moved = False
        for _try in range(12):
            step = solved([[v * (1 + ease * (i == j)) + 1e-300 * (i == j) for j, v in enumerate(row)] for i, row in enumerate(square)], right)
            if step:
                there = [a + b for a, b in zip(given, step)]
                now, new = far(there)
                if now <= off:
                    moved = off - now > 1e-14 * off or max(abs(b) / max(1e-9, abs(a)) for a, b in zip(there, step)) > 1e-11
                    given, off, values, ease = there, now, new, max(ease / 10, 1e-12)
                    break
            ease *= 10
        if not moved:
            break
    return given, off


def quality(ys, off):
    """R²: 1 if everything is explained."""
    centre = math.fsum(ys) / len(ys)
    whole = math.fsum((y - centre) ** 2 for y in ys)
    return 1 - off / whole if whole > 0 else 1.0 if off < 1e-18 else 0.0


def best(work, ys, count):
    """The best of several beginnings: (numbers, R²)."""
    if len(ys) < count or not ys:
        return None
    found = []
    for start in (1.0, 0.1, -1.0, 10.0):
        try:
            one = closer(work, ys, [start * (1 + .1 * k) for k in range(count)])
            share = one and quality(ys, one[1])
        except (ArithmeticError, ValueError):   # the squares of 1e200 are too big
            continue
        if one:
            found.append(one)
            if share > .999999:
                break
    if not found:
        return None
    given, off = min(found, key=lambda pair: pair[1])
    return given, quality(ys, off)


def polynomial(xs, ys, degree):
    """The coefficients, beginning with the one without x."""
    centre, half = (max(xs) + min(xs)) / 2, (max(xs) - min(xs)) / 2 or 1
    us = [(x - centre) / half for x in xs]
    powers = [[u ** k for u in us] for k in range(degree + 1)]
    found = solved([[math.fsum(map(float.__mul__, a, b)) for b in powers] for a in powers], [math.fsum(map(float.__mul__, a, ys)) for a in powers])
    if not found:
        return None
    out = [0.0] * (degree + 1)                          # back from u to x
    for k, value in enumerate(found):
        for j in range(k + 1):
            out[j] += value / half ** k * math.comb(k, j) * (-centre) ** (k - j)
    return out


FITS = ["line", "parabola", "cubic", "fourth", "exponential", "power", "logarithm", "sine", "logistic"]


def fit(kind, points):
    """The curve of that kind that fits best: (its formula as a tree, its numbers, R²)."""
    try:
        return fitted(kind, points)
    except (ArithmeticError, ValueError):       # as in best()
        raise Problem("No good fit was found") from None


def fitted(kind, points):
    points = [(float(x), float(y)) for x, y in points if x == x and y == y]
    degree = {"line": 1, "parabola": 2, "cubic": 3, "fourth": 4}.get(kind)
    xs, ys, x = [p[0] for p in points], [p[1] for p in points], ("var", "x")
    need = degree + 1 if degree else {"sine": 4, "logistic": 4}.get(kind, 2)
    if len(set(xs)) < need:
        raise Problem("This needs at least {n} points with different x", n=need)

    def done(tree, given):
        work = Quick(tree, ("x",), TOOLS)
        off = math.fsum((work(a) - b) ** 2 for a, b in points)
        if off != off:
            raise Problem("No good fit was found")
        return tree, given, quality(ys, off)
    if degree:
        given = polynomial(xs, ys, degree)
        if not given:
            raise Problem("No good fit was found")
        return done(functools.reduce(lambda total, k: add(total, times(number(given[k]), raised(x, number(k)))), range(degree, -1, -1), ZERO), given)
    if kind in ("power", "logarithm") and min(xs) <= 0:
        raise Problem("This only works when every x is more than 0")
    if kind == "logarithm":
        given = polynomial([math.log(v) for v in xs], ys, 1)
        return done(add(number(given[0]), times(number(given[1]), ("ln", x))), given)
    if kind in ("exponential", "power"):
        sign = 1 if sum(ys) >= 0 else -1
        good = [(a, b * sign) for a, b in points if b * sign > 0]
        us = [math.log(a) if kind == "power" else a for a, _b in good]
        if len(set(us)) < 2 or not (line := polynomial(us, [math.log(b) for _a, b in good], 1)):
            raise Problem("No good fit was found")
        starts = [[sign * math.exp(line[0]), line[1]]]
        form = (lambda a, b, v: a * v ** b) if kind == "power" else (lambda a, b, v: a * math.exp(b * v))
    elif kind == "sine":
        wide = max(xs) - min(xs)
        form = lambda a, b, c, d, v: a * math.sin(b * v + c) + d                        # noqa: E731
        tried = []
        for step in range(1, 4 * min(len(xs), 60)):
            b = math.pi * step / (2 * wide)
            if b > math.pi * (len(set(xs)) - 1) / wide * 1.01:
                break
            rows = [[1.0] * len(xs), [math.sin(b * v) for v in xs], [math.cos(b * v) for v in xs]]
            found = solved([[math.fsum(map(float.__mul__, p, q)) for q in rows] for p in rows], [math.fsum(map(float.__mul__, p, ys)) for p in rows])
            if found:
                off = math.fsum((found[0] + found[1] * s + found[2] * c - y) ** 2 for s, c, y in zip(rows[1], rows[2], ys))
                tried.append((off, [math.hypot(found[1], found[2]), b, math.atan2(found[2], found[1]), found[0]]))
        starts = [start for _off, start in sorted(tried)[:4]]
    else:
        form = lambda a, b, c, v: c / (1 + a * math.exp(-b * v))                        # noqa: E731
        top, rise = max(ys, key=abs) * 1.05, 4 / (max(xs) - min(xs))
        half = min(points, key=lambda p: abs(p[1] - top / 2))[0]
        starts = [[math.exp(min(600, max(-600, way * rise * half))), way * rise, top] for way in (1, -1, 2, -2)]

    def all_of(given):
        try:
            return [form(*given, v) for v in xs]
        except (ArithmeticError, ValueError):
            return [NAN] * len(xs)
    found = [one for start in starts if (one := closer(all_of, ys, start, 200))]
    if not found:
        raise Problem("No good fit was found")
    given = min(found, key=lambda pair: pair[1])[0]
    if kind == "sine":
        given[0], given[2] = abs(given[0]), (given[2] + (math.pi if given[0] < 0 else 0)) % (2 * math.pi)
    a, b, *more = map(number, given)
    return done({"power": lambda: times(a, ("^", x, b)), "exponential": lambda: times(a, ("exp", times(b, x))), "sine": lambda: add(times(a, ("sin", add(times(b, x), more[0]))), more[1]),
                 "logistic": lambda: over(more[0], add(ONE, times(a, ("exp", ("neg", times(b, x))))))}[kind](), given)


# Where to draw

def ticks(low, high, room):
    """Round numbers for an axis, with about so many steps: 1, 2 or 5 and noughts."""
    step = (high - low) / max(room, 1)
    size = 10.0 ** math.floor(math.log10(step))
    step = next(size * n for n in (1, 2, 5, 10) if size * n >= step * .999)
    first = math.ceil(low / step)
    return step, [n * step for n in range(first, min(int(math.floor(high / step)), first + 100) + 1)]


def lines(y, left, right, count, height, budget=4000):
    """The curve as lines of (x, y). A line ends where there's no y, and where the curve jumps."""
    row = getattr(y, "row", None)
    xs = [left + (right - left) * i / count for i in range(count + 1)]
    ys = row(xs) if row else [y(x) for x in xs]
    ys = [v if v - v == 0 else NAN for v in ys]
    found, now, before, looks = [], [], None, 0
    near = height / 50

    def jumps(a, b):
        """Coming closer, a steep curve gets flat. A jump stays a jump."""
        nonlocal looks
        looks += 1
        if looks > 400:                     # too wild to see anything in it, and it has to stay quick
            return False
        first = abs(b[1] - a[1])
        for _ in range(24):
            x = (a[0] + b[0]) / 2
            middle_ = x, y(x)
            if middle_[1] != middle_[1]:
                return True
            a, b = (a, middle_) if abs(middle_[1] - a[1]) > abs(b[1] - middle_[1]) else (middle_, b)
            if abs(b[1] - a[1]) < first / 50:
                return False
        return True

    def edge(good, bad):
        """Where the curve really ends, between two points."""
        for _ in range(26):
            x = (good[0] + bad) / 2
            value = y(x)
            good, bad = ((x, value), bad) if value == value else (good, x)
        return good

    def finer(a, b, deep):
        """More points where it bends a lot between two of them."""
        nonlocal budget
        x = (a[0] + b[0]) / 2
        value = y(x)
        budget -= 1
        if value != value or abs(value - (a[1] + b[1]) / 2) < near / 12 or budget < 0:
            return [(x, value)] if value == value else []
        return [*finer(a, (x, value), deep - 1), (x, value), *finer((x, value), b, deep - 1)] if deep else [(x, value)]
    last = NAN
    for i, (x, value) in enumerate(zip(xs, ys)):
        point = x, value
        if value != value:
            if now:
                if before is not None:
                    now.append(edge(now[-1], x))
                found.append(now)
            now = []
        else:
            if not now and i:
                now = [edge(point, before)]
            elif now:
                rise = value - now[-1][1]
                if abs(rise) > near and jumps(now[-1], point):
                    found.append(now)
                    now = []
                elif last == last and abs(rise - last) > near / 3 and budget > 0:
                    now += finer(now[-1], point, 5)
            now.append(point)
        last = value - ys[i - 1] if i else NAN
        before = x
    return [*found, now] if now else found


def wild(y, left, right, count, height):
    """Where a curve goes up and down faster than the screen can show, as upright strokes of (x, low, high). [] if it doesn't."""
    row = getattr(y, "row", None)
    if not row:
        return []
    step = (right - left) / count
    ys = row([left + step * (i + (i * .618 % 1 - .5) * .7) for i in range(count + 1)])           # not evenly, or a wave could look like a slower one
    turns = [i for i in range(1, count) if (ys[i] - ys[i - 1]) * (ys[i + 1] - ys[i]) < 0 and abs(ys[i] - ys[i - 1]) + abs(ys[i + 1] - ys[i]) > height / 60]
    if len(turns) < count / 12:
        return []
    out, dense = [], set()
    for at, i in enumerate(turns):                      # five turns within twenty places
        if at + 4 < len(turns) and turns[at + 4] - i <= 20:
            dense.update(range(max(0, i - 2), min(count, turns[at + 4] + 2) + 1))
    for i in sorted(dense):
        some = [v for v in row([left + step * (i + share) for share in (-.47, -.36, -.21, -.09, .05, .13, .24, .33, .46)]) if v == v]
        if some:
            out.append((left + step * i, min(some), max(some)))
    return [(x, min(a[1] for a in out[max(0, i - 1):i + 2]), max(a[2] for a in out[max(0, i - 1):i + 2])) for i, (x, _low, _high) in enumerate(out)]


def path(works, low, high, place, budget=3000, count=240):
    """A moving point as lines of (x, y, t), finer where it bends or hurries. place() gives where a point is on the screen."""
    def at(t):
        return *(work(t) for work in works), t

    def seen(point):
        return place(*point[:-1]) if all(v == v for v in point) else None
    ts = [low + (high - low) * i / count for i in range(count + 1)]
    rows = [work.row(ts) for work in works]
    points = [(*(v if v - v == 0 else NAN for v in values), t) for *values, t in zip(*rows, ts)]
    found, now = [], []

    def between(a, b, deep):
        """The points between two, or None where it's broken off."""
        nonlocal budget
        p, q = seen(a), seen(b)
        gap = math.dist(p, q)
        if deep <= 0 or gap < 2 or budget < 0:
            return [] if gap < 60 or budget < 0 else None
        middle_ = at((a[-1] + b[-1]) / 2)
        budget -= 1
        m = seen(middle_)
        if m is None:
            return None
        off = math.dist(m, [(v + w) / 2 for v, w in zip(p, q)])
        if off < .35 and gap < 40:
            return [middle_]
        first, second = between(a, middle_, deep - 1), between(middle_, b, deep - 1)
        return None if first is None or second is None else [*first, middle_, *second]
    for point in points:
        if any(v != v for v in point):
            if now:
                good, bad = now[-1], point[-1]
                for _ in range(26):
                    half = at((good[-1] + bad) / 2)
                    good, bad = (half, bad) if all(v == v for v in half) else (good, half[-1])
                now.append(good)
                found.append(now)
            now, gone = [], point[-1]
            continue
        if not now and point[-1] != ts[0]:
            good, bad = point, gone
            for _ in range(26):
                half = at((good[-1] + bad) / 2)
                good, bad = (half, bad) if all(v == v for v in half) else (good, half[-1])
            now = [good]
        if now:
            more = between(now[-1], point, 11)
            if more is None:
                found += [now] if len(now) > 1 else []
                now = []
            else:
                now += more
        now.append(point)
    return [*found, now] if now else found


def level(work, left, right, low, high, across, up, to_x=None, to_y=None, fine=4):
    """Where a formula with x and y is zero, as lines of (x, y): a coarse net, and a fine one where something happens."""
    nx, ny = across * fine, up * fine
    xs = [left + (right - left) * i / nx for i in range(nx + 1)]
    ys = [low + (high - low) * i / ny for i in range(ny + 1)]
    real_x, real_y = [to_x(x) for x in xs] if to_x else xs, [to_y(y) for y in ys] if to_y else ys
    known = {}
    for j in range(up + 1):
        for i, value in enumerate(work.row(real_x[::fine], real_y[j * fine])):
            known[i * fine, j * fine] = value

    def value(i, j):
        found = known.get((i, j))
        if found is None:
            found = known[i, j] = work(real_x[i], real_y[j])
        return found

    waiting, seen = [], set()
    for j in range(up):
        for i in range(across):
            corners = [known[(i + a) * fine, (j + b) * fine] for a in (0, 1) for b in (0, 1)]
            good = [v for v in corners if v == v]
            if good and (len(good) < 4 or min(good) <= 0 <= max(good)):
                waiting.append((i, j))
                seen.add((i, j))
    crossings, links = {}, {}

    def crossing(i, j, way):
        """Where the edge from this corner is crossed: way 0 goes right and 1 goes up."""
        key = i, j, way
        if key in crossings:
            return crossings[key]
        a, b = value(i, j), value(i + 1, j) if not way else value(i, j + 1)
        out = None
        if a == a and b == b and (a > 0) != (b > 0):
            ends = [xs[i], xs[i + 1]] if not way else [ys[j], ys[j + 1]]
            size, turn = max(abs(a), abs(b)), to_y if way else to_x
            for _ in range(5):
                half = (ends[0] + ends[1]) / 2
                real = turn(half) if turn else half
                v = work(real_x[i], real) if way else work(real, real_y[j])
                if v != v:
                    size = -1
                    break
                if (v > 0) == (a > 0):
                    ends[0], a = half, v
                else:
                    ends[1], b = half, v
            if size >= 0 and abs(b - a) <= .5 * size:                # else it jumps there, as 1/x does
                at = ends[0] + (ends[1] - ends[0]) * (a / (a - b) if a != b else .5)
                out = (xs[i], at) if way else (at, ys[j])
        crossings[key] = out
        return out
    while waiting and len(seen) < 20000:
        clock.look()
        ci, cj = waiting.pop()
        for i in range(ci * fine, ci * fine + fine):
            for j in range(cj * fine, cj * fine + fine):
                found = [key for key in ((i, j, 0), (i + 1, j, 1), (i, j + 1, 0), (i, j, 1)) if crossing(*key)]
                if len(found) == 4:                                 # two lines cross this little square
                    pairs = [(found[0], found[1]), (found[2], found[3])] if (value(i, j) > 0) == (work((real_x[i] + real_x[i + 1]) / 2, (real_y[j] + real_y[j + 1]) / 2) > 0) else [(found[0], found[3]), (found[1], found[2])]
                elif len(found) == 2:
                    pairs = [found]
                else:
                    continue
                for a, b in pairs:
                    links.setdefault(a, []).append(b)
                    links.setdefault(b, []).append(a)
                for x, y, way in found:                             # it goes on in the next square of the coarse net
                    for near in ((x // fine, y // fine), ((x - 1) // fine if way else x // fine, y // fine if way else (y - 1) // fine)):
                        if near not in seen and 0 <= near[0] < across and 0 <= near[1] < up:
                            seen.add(near)
                            waiting.append(near)
    out, used = [], set()
    for start in sorted(links, key=lambda key: len(links[key])):        # open ends first, then closed rings
        if start in used:
            continue
        chain, at = [start], start
        used.add(start)
        while following := next((key for key in links[at] if key not in used), None):
            chain.append(following)
            used.add(following)
            at = following
        if len(chain) > 2 and start in links[at]:
            chain.append(start)
        if len(chain) > 1:
            out.append([crossings[key] for key in chain])
    return out


def region(works, left, right, low, high, across, rows, to_x=None, to_y=None):
    """Where all of them are more than zero, as strips of (x0, x1, y0, x2, x3, y1): from one row to the next."""
    xs = [left + (right - left) * i / across for i in range(across + 1)]
    real = [to_x(x) for x in xs] if to_x else xs
    turn = to_x or (lambda x: x)

    def inside(x, y):
        return all(work(turn(x), y) > 0 for work in works)
    before, out = None, []
    for j in range(rows + 1):
        y = low + (high - low) * j / rows
        deep = to_y(y) if to_y else y
        values = [work.row(real, deep) for work in works]
        good = [all(v > 0 for v in at) for at in zip(*values)] if len(values) > 1 else [v > 0 for v in values[0]]
        spans, start = [], xs[0] if good[0] else None
        for i in range(1, across + 1):
            if good[i] != good[i - 1]:
                a, b = xs[i - 1], xs[i]
                for _ in range(7):
                    half = (a + b) / 2
                    if inside(half, deep) == good[i - 1]:
                        a = half
                    else:
                        b = half
                if good[i]:
                    start = b
                else:
                    spans.append((start, a))
        if good[-1]:
            spans.append((start, xs[-1]))
        if before is not None:
            y0 = low + (high - low) * (j - 1) / rows
            if len(spans) == len(before) and all(a[0] <= b[1] and b[0] <= a[1] for a, b in zip(before, spans)):
                out += [(*a, y0, *b, y) for a, b in zip(before, spans)]
            else:
                half = (y0 + y) / 2
                out += [(*a, y0, *a, half) for a in before] + [(*b, half, *b, y) for b in spans]
        before = spans
    return out


# Points worth knowing

def neat(value, size=1.0):
    """3 instead of 2.9999999999996."""
    if value != value or math.isinf(value):
        return value
    if abs(value) < 1e-11 * max(size, 1e-3):
        return 0.0
    short = float(f"{value:.10g}")
    return short if abs(short - value) <= 1e-11 * max(abs(value), size) else value


def zeros(work, left, right, count=600, steep=None, most=60):
    """Where it's zero between two places: where it changes its sign, and where it only touches zero."""
    if left >= right:
        return []
    row = getattr(work, "row", None)
    xs = [left + (right - left) * (i + .0137) / (count + .03) for i in range(count + 1)]
    ys = row(xs) if row else [work(x) for x in xs]
    good = [abs(v) for v in ys if v - v == 0]
    if not good or max(good) == 0:
        return []
    usual, out = sorted(good)[len(good) // 2] or max(good), []
    for i in range(count):
        a, b = ys[i], ys[i + 1]
        if a == 0:
            out.append(xs[i])
        elif a == a and b == b and b and (a > 0) != (b > 0):
            low, high = xs[i], xs[i + 1]
            for _ in range(70):
                half = (low + high) / 2
                v = work(half)
                if v != v:
                    break
                if (v > 0) == (a > 0):
                    low = half
                else:
                    high = half
            v = work(low)
            if v == v and abs(v) <= 1e-6 * max(min(abs(a), abs(b)), 1e-3 * usual, 1e-300):          # not where it jumps
                out.append((low + high) / 2)
        elif a == a and b == b and 0 < i < count - 1 and abs(a) <= abs(ys[i - 1]) and abs(a) <= abs(b) and abs(a) < 1e-2 * max(good):
            low, high = xs[i - 1], xs[i + 1]
            for _ in range(100):                                                    # the lowest place nearby
                one, two = low + (high - low) * .382, low + (high - low) * .618
                if abs(work(one)) < abs(work(two)):
                    high = two
                else:
                    low = one
            at = (low + high) / 2
            if steep:                                                               # the slope finds it more exactly
                near = zeros(steep, xs[i - 1], xs[i + 1], 8, None, 1)
                at = near[0] if near else at
            if abs(work(at)) < 1e-12 * max(usual, 1e-3):
                out.append(at)
        if len(out) > 2 * most:
            return []
    near = (right - left) / count / 100
    out = [at for i, at in enumerate(out) if not i or at - out[i - 1] > near]          # one place can be found twice
    return out if len(out) <= most else []


def extremes(work, steep, left, right, count=600, most=60):
    """The highest and lowest points nearby: (x, "high" or "low")."""
    out = []
    step = (right - left) / count
    for at in zeros(steep, left, right, count, None, most):
        y, near = work(at), step * 1e-3
        a, b = work(at - near), work(at + near)
        if y == y and a == a and b == b:
            if y >= a and y >= b and (y > a or y > b):
                out.append((at, "high"))
            elif y <= a and y <= b and (y < a or y < b):
                out.append((at, "low"))
    return out


def crossing(f, g, start):
    """Where two formulas with x and y are both zero, near a first guess."""
    x, y = start
    for _ in range(30):
        a, b = f(x, y), g(x, y)
        h = 1e-6 * max(1, abs(x), abs(y))
        fx, fy = (f(x + h, y) - f(x - h, y)) / (2 * h), (f(x, y + h) - f(x, y - h)) / (2 * h)
        gx, gy = (g(x + h, y) - g(x - h, y)) / (2 * h), (g(x, y + h) - g(x, y - h)) / (2 * h)
        det = fx * gy - fy * gx
        if det != det or abs(det) < 1e-14:
            return None
        dx, dy = (a * gy - b * fy) / det, (b * fx - a * gx) / det
        x, y = x - dx, y - dy
        if abs(dx) + abs(dy) < 1e-13 * max(1, abs(x), abs(y)):
            break
    return (x, y) if abs(f(x, y)) + abs(g(x, y)) < 1e-8 * max(1, abs(x), abs(y)) else None


def meetings(one, two, wide, high):
    """About where the lines of two curves cross on the screen: (x, y, index in one, index in two)."""
    size, boxes, out = 24, {}, []
    for a, line in enumerate(one):
        for i in range(len(line) - 1):
            p, q = line[i], line[i + 1]
            for cx in range(int(min(p[0], q[0]) // size), int(max(p[0], q[0]) // size) + 1):
                for cy in range(int(min(p[1], q[1]) // size), int(max(p[1], q[1]) // size) + 1):
                    if -1 <= cx <= wide // size + 1 and -1 <= cy <= high // size + 1:
                        boxes.setdefault((cx, cy), []).append((a, i))
    for b, line in enumerate(two):
        for j in range(len(line) - 1):
            r, t = line[j], line[j + 1]
            near = set()
            for cx in range(max(-1, int(min(r[0], t[0]) // size)), min(int(wide // size) + 1, int(max(r[0], t[0]) // size)) + 1):
                for cy in range(max(-1, int(min(r[1], t[1]) // size)), min(int(high // size) + 1, int(max(r[1], t[1]) // size)) + 1):
                    near.update(boxes.get((cx, cy), ()))
            for a, i in near:
                p, q = one[a][i], one[a][i + 1]
                d = (q[0] - p[0]) * (t[1] - r[1]) - (q[1] - p[1]) * (t[0] - r[0])
                if d:
                    s = ((r[0] - p[0]) * (t[1] - r[1]) - (r[1] - p[1]) * (t[0] - r[0])) / d
                    u = ((r[0] - p[0]) * (q[1] - p[1]) - (r[1] - p[1]) * (q[0] - p[0])) / d
                    if -.001 <= s <= 1.001 and -.001 <= u <= 1.001:
                        out.append((p[0] + s * (q[0] - p[0]), p[1] + s * (q[1] - p[1]), (a, i, s), (b, j, u)))
                        if len(out) > 200:
                            return []
    return out
