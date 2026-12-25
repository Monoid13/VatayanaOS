"""What the symbols of the calculator's Algebra mean beyond letters and numbers: things for matrices and vectors, statistics,
whole and complex numbers, chances, sets and logic. vatayana_algebra.py reads the question and shows the answer.
"""
import re

import mpmath
import sympy as s

from vatayana_calculator import Problem, no_answer, too_big

mpmath.mp.dps = 20
MOST = 2000                     # values in a list, or steps in a sum


# Helpers

def matrix(a):
    if not getattr(a, "is_Matrix", False):
        raise Problem("Write a matrix like this: [[1, 2], [3, 4]]")
    return a


def square(a):
    if matrix(a).rows != a.cols:
        raise Problem("This needs as many rows as columns")
    return a


def vector(a):
    if min(matrix(a).shape) != 1:
        raise Problem("Write a vector like this: [1, 2, 3]")
    return a


def alike(a, b):
    if len(vector(a)) != len(vector(b)):
        raise Problem("Both vectors need the same length")
    return a, b


def whole(a, least=None):
    if not a.is_Integer or least is not None and a < least:
        raise Problem("This only works with whole numbers")
    if abs(a) > 10 ** 60:
        raise too_big()
    return a


def values(parts):
    """1, 2, 3 or [1, 2, 3]"""
    out = [v for part in parts for v in (list(part) if getattr(part, "is_Matrix", False) else [part])]
    if any(v.has(s.oo, s.nan) or v.is_real is False for v in out) or len(out) < 1:
        raise Problem("Write numbers with commas between them")
    return out


def ordered(parts):
    out = values(parts)
    if any(not v.is_real for v in out):
        raise Problem("Write numbers with commas between them")
    return sorted(out)


# Linear algebra

def dot(a, b):
    alike(a, b)
    return sum((x * y for x, y in zip(a, b)), s.Integer(0))


def cross(a, b):
    alike(a, b)
    if len(a) != 3:
        raise Problem("This needs vectors with three values")
    return a.cross(b)


def angle(a, b):
    lengths = a.norm() * b.norm()
    if lengths == 0:
        raise no_answer()
    return s.acos(s.simplify(dot(a, b) / lengths))


def project(a, b):
    if (size := dot(b, b)) == 0:
        raise no_answer()
    return b * dot(a, b) / size


def unit(a):
    if (size := vector(a).norm()) == 0:
        raise no_answer()
    return a / size


def null(a):
    found = matrix(a).nullspace()
    return s.Matrix.hstack(*found) if found else s.zeros(a.cols, 1)


def upright(a):
    """The columns made upright to each other, each one unit long."""
    return s.Matrix.hstack(*[v.applyfunc(s.simplify) for v in s.GramSchmidt(matrix(a).columnspace(), True)])


def eye(size):
    if not 1 <= whole(size) <= 12:
        raise Problem("Every row of a matrix needs the same number of values, 12 at most")
    return s.eye(int(size))


# Statistics

def mean(*parts):
    v = values(parts)
    return sum(v) / len(v)


def middle(v):
    return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2


def mode(*parts):
    v = ordered(parts)
    often = max(v.count(a) for a in set(v))
    found = sorted({a for a in v if v.count(a) == often})
    return found[0] if len(found) == 1 else s.Matrix([found])


def variance(*parts, sample=True):
    v = values(parts)
    if len(v) <= sample:
        raise Problem("Write numbers with commas between them")
    centre = sum(v) / len(v)
    return sum((a - centre) ** 2 for a in v) / (len(v) - sample)


def covariance(a, b):
    alike(a, b)
    if len(a) < 2:
        raise Problem("Write numbers with commas between them")
    return sum((x - mean(a)) * (y - mean(b)) for x, y in zip(a, b)) / (len(a) - 1)


def correlation(a, b):
    spread = variance(a) * variance(b)
    if spread == 0:
        raise no_answer()
    return covariance(a, b) / s.sqrt(spread)


def percentile(*parts):
    """The share comes last: percentile([1, 2, 3], 25)."""
    share, v = parts[-1], ordered(parts[:-1])
    if not share.is_real or not 0 <= share <= 100:
        raise no_answer()
    at = (len(v) - 1) * s.nsimplify(share) / 100
    low = int(s.floor(at))
    return v[low] + (v[min(low + 1, len(v) - 1)] - v[low]) * (at - low)


def score(value, centre, spread):
    if spread == 0:
        raise no_answer()
    return (value - centre) / spread


# Numbers

def choose(a, b):
    if a.is_Integer and b.is_Integer and max(abs(a), abs(b)) > 5000:
        raise too_big()
    return s.expand_func(s.binomial(a, b)) if b.is_Integer else s.binomial(a, b)


def arrange(a, b):
    if a.is_Integer and b.is_Integer:
        if not 0 <= b <= a:
            return s.Integer(0)
        if a > 5000:
            raise too_big()
        return s.factorial(a) / s.factorial(a - b)
    return s.factorial(a) / s.factorial(a - b)


def fibonacci(a):
    if whole(a, 0) > 20000:
        raise too_big()
    return s.fibonacci(a)


def turned_back(a, b):
    """The number that gives 1 when multiplied by a, counting round and round to b."""
    try:
        return s.Integer(pow(int(whole(a)), -1, int(whole(b, 2))))
    except ValueError:
        raise no_answer() from None


def root(a, b):
    if b == 0:
        raise no_answer()
    return -s.root(-a, b) if a.is_negative and b.is_Integer and b % 2 else s.root(a, b)


def large(function):
    def work(a):
        if a.is_number and abs(a) > 3000:
            raise too_big()
        return function(a)
    return work


# What can be called: its name, how many values it takes, and what it does.
CALLS = {
    "det": (1, 1, lambda a: square(a).det()), "tr": (1, 1, lambda a: square(a).trace()), "trace": (1, 1, lambda a: square(a).trace()),
    "rank": (1, 1, lambda a: s.Integer(matrix(a).rank())), "transpose": (1, 1, lambda a: matrix(a).T), "inv": (1, 1, lambda a: square(a).inv()),
    "adj": (1, 1, lambda a: square(a).adjugate()), "rref": (1, 1, lambda a: matrix(a).rref()[0]), "null": (1, 1, null), "ortho": (1, 1, upright),
    "norm": (1, 1, lambda a: matrix(a).norm() if a.is_Matrix else s.Abs(a)), "unit": (1, 1, unit), "dot": (2, 2, dot), "cross": (2, 2, cross), "angle": (2, 2, angle),
    "proj": (2, 2, project), "identity": (1, 1, eye), "diag": (1, 12, lambda *a: s.diag(*values(a))),
    "mean": (1, MOST, mean), "median": (1, MOST, lambda *a: middle(ordered(a))), "mode": (1, MOST, mode), "var": (1, MOST, variance),
    "pvar": (1, MOST, lambda *a: variance(*a, sample=False)), "stdev": (1, MOST, lambda *a: s.sqrt(variance(*a))),
    "pstdev": (1, MOST, lambda *a: s.sqrt(variance(*a, sample=False))), "cov": (2, 2, covariance), "corr": (2, 2, correlation), "percentile": (2, MOST, percentile),
    "zscore": (3, 3, score), "max": (1, MOST, lambda *a: s.Max(*values(a))), "min": (1, MOST, lambda *a: s.Min(*values(a))), "total": (1, MOST, lambda *a: sum(values(a))),
    "ncr": (2, 2, choose), "npr": (2, 2, arrange), "c": (2, 2, choose), "p": (2, 2, arrange), "gcd": (2, MOST, lambda *a: s.gcd_list([whole(v) for v in values(a)])),
    "lcm": (2, MOST, lambda *a: s.lcm_list([whole(v) for v in values(a)])), "mod": (2, 2, lambda a, b: s.Mod(a, b)), "modinv": (2, 2, turned_back),
    "totient": (1, 1, lambda a: s.totient(whole(a, 1))), "divisors": (1, 1, lambda a: s.divisor_count(whole(a, 1))), "fib": (1, 1, fibonacci),
    "nextprime": (1, 1, lambda a: s.Integer(s.nextprime(int(whole(a))))), "sign": (1, 1, s.sign), "root": (2, 2, root), "log": (2, 2, lambda a, b: s.log(a, b)),
    "re": (1, 1, s.re), "im": (1, 1, s.im), "arg": (1, 1, s.arg), "conj": (1, 1, s.conjugate), "gamma": (1, 1, large(s.gamma)), "zeta": (1, 1, large(s.zeta)),
    "erf": (1, 1, s.erf), "beta": (2, 2, lambda a, b: large(s.gamma)(a) * large(s.gamma)(b) / large(s.gamma)(a + b)),
}
CALL = re.compile(rf"(?<![a-zα-ω])({'|'.join(sorted(CALLS, key=len, reverse=True))})\s*\(", re.I)


# Chances

def lower(a, x):
    return mpmath.gammainc(a, 0, x, regularized=True)


def t_below(x, free):
    part = mpmath.betainc(free / 2, .5, 0, free / (free + x * x), regularized=True) / 2
    return 1 - part if x > 0 else part


class Chance:
    """One kind of random number, such as N(60, 10)."""
    KINDS = {"n": ("normal", 2), "b": ("binomial", 2), "po": ("poisson", 1), "poisson": ("poisson", 1), "t": ("t", 1), "χ²": ("chi", 1), "chi2": ("chi", 1), "exp": ("exponential", 1),
             "u": ("even", 2), "geo": ("geometric", 1), "f": ("f", 2)}

    def __init__(self, name, facts):
        self.kind, count = self.KINDS[name.lower()]
        if len(facts) != count or any(not v.is_real for v in facts):
            raise no_answer()
        a, b = self.facts = (*facts, None)[:2]
        share = lambda p: 0 <= p <= 1       # noqa: E731
        good = {"normal": lambda: b > 0, "binomial": lambda: a.is_Integer and 0 <= a <= 5000 and share(b), "poisson": lambda: 0 < a <= 5000, "t": lambda: a > 0, "chi": lambda: a > 0,
                "exponential": lambda: a > 0, "even": lambda: b > a, "geometric": lambda: 0 < a <= 1, "f": lambda: a > 0 and b > 0}[self.kind]()
        if not good:
            raise no_answer()
        self.steps = self.kind in ("binomial", "poisson", "geometric")          # only whole numbers can come out

    def centre(self):
        """The average and the standard deviation, if there are any."""
        a, b = self.facts
        return {"normal": lambda: (a, b), "binomial": lambda: (a * b, s.sqrt(a * b * (1 - b))), "poisson": lambda: (a, s.sqrt(a)),
                "t": lambda: (s.Integer(0) if a > 1 else None, s.sqrt(a / (a - 2)) if a > 2 else None), "chi": lambda: (a, s.sqrt(2 * a)), "exponential": lambda: (1 / a, 1 / a),
                "even": lambda: ((a + b) / 2, (b - a) / s.sqrt(12)), "geometric": lambda: (1 / a, s.sqrt(1 - a) / a),
                "f": lambda: (b / (b - 2) if b > 2 else None, None)}[self.kind]()

    def exactly(self, k):
        """How likely one whole number is."""
        a, b = self.facts
        if not self.steps or not k.is_Integer or k < 0 or self.kind == "geometric" and k < 1:
            return s.Integer(0)
        if k > 20000:
            raise too_big()
        if self.kind == "binomial":
            return s.binomial(a, k) * b ** k * (1 - b) ** (a - k) if k <= a else s.Integer(0)
        if self.kind == "poisson":
            return s.exp(-a) * a ** k / s.factorial(k)
        return a * (1 - a) ** (k - 1)

    def below(self, x):
        """How likely it is that at most x comes out, as an mpmath number."""
        if x in (s.oo, -s.oo):
            return mpmath.mpf(x == s.oo)
        a, b = (mpmath.mpf(str(s.N(v, 20))) if v is not None else None for v in self.facts)
        x = mpmath.mpf(str(s.N(x, 20)))
        if self.steps:
            k = mpmath.floor(x)
            if k < (1 if self.kind == "geometric" else 0):
                return mpmath.mpf(0)
            if self.kind == "binomial":
                return mpmath.mpf(1) if k >= a or b == 0 else mpmath.betainc(a - k, k + 1, 0, 1 - b, regularized=True)
            return 1 - lower(k + 1, a) if self.kind == "poisson" else 1 - (1 - a) ** k
        if self.kind in ("chi", "exponential", "f") and x <= 0:
            return mpmath.mpf(0)
        return {"normal": lambda: mpmath.ncdf(x, a, b), "t": lambda: t_below(x, a), "chi": lambda: lower(a / 2, x / 2), "exponential": lambda: 1 - mpmath.exp(-a * x),
                "even": lambda: min(max((x - a) / (b - a), mpmath.mpf(0)), mpmath.mpf(1)),
                "f": lambda: mpmath.betainc(a / 2, b / 2, 0, a * x / (a * x + b), regularized=True)}[self.kind]()

    def above(self, x):
        """How likely more than x is. Not 1 − below: that would lose the very small chances."""
        if x in (s.oo, -s.oo):
            return mpmath.mpf(x == -s.oo)
        a, b = (mpmath.mpf(str(s.N(v, 20))) if v is not None else None for v in self.facts)
        at = mpmath.mpf(str(s.N(x, 20)))
        k = mpmath.floor(at)
        if self.kind == "normal":
            return mpmath.ncdf(2 * a - at, a, b)
        if self.kind == "t":
            return t_below(-at, a)
        if self.kind == "binomial" and 0 <= k < a:
            return mpmath.betainc(k + 1, a - k, 0, b, regularized=True)
        if self.kind == "poisson" and k >= 0:
            return lower(k + 1, a)
        if self.kind == "geometric" and k >= 1:
            return (1 - a) ** k
        if at > 0 and self.kind in ("chi", "exponential", "f"):
            return {"chi": lambda: mpmath.gammainc(a / 2, at / 2, mpmath.inf, regularized=True), "exponential": lambda: mpmath.exp(-a * at),
                    "f": lambda: mpmath.betainc(b / 2, a / 2, 0, b / (a * at + b), regularized=True)}[self.kind]()
        return 1 - self.below(x)

    def border(self, share):
        """Below which number that share of everything lies."""
        if not 0 < share < 1:
            raise no_answer()
        low, high = mpmath.mpf(-1), mpmath.mpf(1)
        while self.below(low) > share and low > -1e30:
            low *= 2
        while self.below(high) < share and high < 1e30:
            high *= 2
        for _ in range(110):
            half = (low + high) / 2
            if self.below(half) < share:
                low = half
            else:
                high = half
        return s.Integer(int(mpmath.ceil(high - mpmath.mpf(10) ** -12))) if self.steps else s.Float(str(high), 12)

    def curve(self, x):
        a, b = self.facts
        return {"normal": lambda: s.exp(-(x - a) ** 2 / (2 * b ** 2)) / (b * s.sqrt(2 * s.pi)),
                "t": lambda: s.N(s.gamma((a + 1) / 2) / (s.sqrt(a * s.pi) * s.gamma(a / 2)), 12) * (1 + x ** 2 / a) ** (-(a + 1) / 2)}.get(self.kind, lambda: None)()


CHANCE = re.compile(r"P\s*\((?P<what>.+)\)\s*(?:=\s*(?P<share>[^,;~]+?))?\s*[,;]?\s*(?:for|where|if|with)?\s*X\s*[~∼]\s*(?P<name>poisson|po|exp|geo|chi2|χ²|χ\^2|[nbtuf])\s*\((?P<facts>.+)\)", re.I)


# Sets: {1, 2, 3} ∪ {3, 4}

class Sets:
    """Reads it, and gives a set (a list in order), or True or False."""

    def __init__(self, text, read, cut):
        self.read, self.cut = read, cut
        self.parts = []
        at = 0
        if (found := re.match(r"[^{}∅∪∩∖]*(?=[∈∉])", text)) and found[0].strip():         # (1 + 2) ∈ {3}
            self.parts.append(("value", read(found[0])))
            at = found.end()
        while at < len(text):
            c = text[at]
            if c == "{":
                end = text.find("}", at)
                if end < 0:
                    raise Problem("A bracket is missing", unfinished=True)
                inside = text[at + 1:end].strip()
                self.parts.append(("set", self.unique([read(part) for part in cut(inside)]) if inside else []))
                at = end + 1
            elif c == "∅":
                self.parts.append(("set", []))
                at += 1
            elif c in "∪∩∖\\△⊕∈∉⊆⊂=()":
                self.parts.append(("sign", {"\\": "∖", "⊕": "△"}.get(c, c)))
                at += 1
            elif c.isspace():
                at += 1
            else:
                end = at
                while end < len(text) and text[end] not in "{}∪∩∖\\△⊕∈∉⊆⊂=":
                    end += 1
                self.parts.append(("value", read(text[at:end])))
                at = end
        self.at = 0

    @staticmethod
    def unique(items):
        out = []
        for item in items:
            if item not in out:
                out.append(item)
        return sorted(out, key=lambda v: (not v.is_number, float(v) if v.is_real and v.is_number else 0, s.default_sort_key(v)))

    def next(self):
        return self.parts[self.at] if self.at < len(self.parts) else (None, None)

    def one(self):
        kind, what = self.next()
        self.at += 1
        if (kind, what) == ("sign", "("):
            found = self.joined()
            if self.next() != ("sign", ")"):
                raise Problem("A bracket is missing", unfinished=True)
            self.at += 1
            return found
        if kind != "set":
            raise Problem("This isn't finished yet", unfinished=True)
        return what

    def joined(self):
        """From left to right, ∩ first."""
        left = self.both()
        while self.next()[0] == "sign" and self.next()[1] in "∪∖△":
            sign = self.next()[1]
            self.at += 1
            right = self.both()
            only = [v for v in left if v not in right]
            left = self.unique({"∪": left + right, "∖": only, "△": only + [v for v in right if v not in left]}[sign])
        return left

    def both(self):
        left = self.one()
        while self.next() == ("sign", "∩"):
            self.at += 1
            right = self.one()
            left = [v for v in left if v in right]
        return left

    def answer(self):
        if self.next()[0] == "value":
            value = self.next()[1]
            self.at += 1
            sign = self.next()[1]
            if self.next()[0] != "sign" or sign not in "∈∉":
                raise Problem("This isn't finished yet", unfinished=True)
            self.at += 1
            found = (value in self.joined()) == (sign == "∈")
        else:
            found = self.joined()
            if self.next()[0] == "sign" and self.next()[1] in "⊆⊂=":
                sign = self.next()[1]
                self.at += 1
                other = self.joined()
                inside = all(v in other for v in found)
                found = {"⊆": inside, "⊂": inside and len(found) < len(other), "=": inside and len(found) == len(other)}[sign]
        if self.at < len(self.parts):
            raise Problem("This isn't finished yet", unfinished=True)
        return found


# Logic: (p ∧ q) ⇒ p

class Logic:
    SIGNS = {"!": "¬", "~": "¬", "&": "∧", "|": "∨", "→": "⇒", "↔": "⇔", "≡": "⇔"}
    ORDER = ["⇔", "⇒", "⊕", "∨", "∧"]          # what's held together least comes first

    def __init__(self, text):
        text = re.sub(r"<[-=]+>", "⇔", re.sub(r"(?<![<])[-=]+>", "⇒", text))
        for word, sign in (("not", "¬"), ("and", "∧"), ("xor", "⊕"), ("or", "∨")):
            text = re.sub(rf"\b{word}\b", sign, text, flags=re.I)
        self.parts = [self.SIGNS.get(c, c) for c in text if not c.isspace()]
        self.letters = sorted({c for c in self.parts if c.isalpha()})
        if strange := [c for c in self.parts if not c.isalpha() and c not in "¬()01" and c not in self.ORDER]:
            raise Problem("The calculator doesn't know “{text}”", text=strange[0])
        if not 1 <= len(self.letters) <= 6:
            raise Problem("Up to six letters, please")
        self.at, self.deep = 0, 0
        self.tree = self.level(0)
        if self.at < len(self.parts):
            raise Problem("This isn't finished yet", unfinished=True)

    def level(self, at):
        if at == len(self.ORDER):
            return self.single()
        left = self.level(at + 1)
        while self.at < len(self.parts) and self.parts[self.at] == self.ORDER[at]:
            self.at += 1
            left = (self.ORDER[at], left, self.level(at if self.ORDER[at] == "⇒" else at + 1))
        return left

    def single(self):
        self.deep += 1
        if self.at >= len(self.parts) or self.deep > 400:
            raise Problem("This isn't finished yet", unfinished=True)
        c = self.parts[self.at]
        self.at += 1
        if c == "¬":
            return "¬", self.single()
        if c == "(":
            found = self.level(0)
            if self.at >= len(self.parts) or self.parts[self.at] != ")":
                raise Problem("A bracket is missing", unfinished=True)
            self.at += 1
            return found
        if c.isalpha() or c in "01":
            return c
        raise Problem("This isn't finished yet", unfinished=True)

    def true(self, node, there):
        if isinstance(node, str):
            return there[node] if node.isalpha() else node == "1"
        a = self.true(node[1], there)
        if node[0] == "¬":
            return not a
        b = self.true(node[2], there)
        return {"∧": a and b, "∨": a or b, "⊕": a != b, "⇒": not a or b, "⇔": a == b}[node[0]]

    def rows(self):
        count = len(self.letters)
        for i in range(2 ** count):
            there = {letter: not i >> count - 1 - at & 1 for at, letter in enumerate(self.letters)}
            yield there, self.true(self.tree, there)

    def shortest(self):
        """The same, said in as few signs as possible."""
        signs = s.symbols(self.letters)
        true = [[int(v) for v in there.values()] for there, found in self.rows() if found]
        found = min((s.SOPform(signs, true), s.POSform(signs, true)), key=s.count_ops)

        def text(e, inside=False):
            if e in (s.true, s.false):
                return str(int(e == True))          # noqa: E712
            if e.is_Symbol:
                return e.name
            if isinstance(e, s.Not):
                return "¬" + text(e.args[0], True)
            out = (" ∧ " if isinstance(e, s.And) else " ∨ ").join(sorted((text(a, True) for a in e.args), key=lambda part: part.strip("¬(")))
            return f"({out})" if inside else out
        return text(found)

    def __str__(self):
        def text(node, inside=False):
            if isinstance(node, str):
                return node
            if node[0] == "¬":
                return "¬" + text(node[1], True)
            out = f" {node[0]} ".join(text(part, isinstance(part, tuple) and part[0] != "¬" and (part[0] != node[0] or node[0] == "⇒")) for part in node[1:])
            return f"({out})" if inside else out
        return text(self.tree)
