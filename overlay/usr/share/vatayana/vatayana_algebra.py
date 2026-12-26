"""What the calculator's Algebra works out: equations, derivatives, integrals, limits, sums, matrices, statistics and more.

SymPy does the mathematics, on this computer. Nothing typed is ever run as a program: vatayana_calculator reads it letter
by letter. /usr/libexec/vatayana/algebra runs this beside the window, so a sum that takes too long can simply be stopped.
Answers come as cards: a title, and a formula as a tree of boxes that the window draws. tools/test-algebra.py checks it all.
"""
import re
import signal
import sys
from decimal import Decimal
from fractions import Fraction

import sympy as s

import vatayana_calculator as sums
import vatayana_graph as graph
import vatayana_kept as keeping
import vatayana_sentences as sentences
import vatayana_steps as steps
import vatayana_symbols as more
import vatayana_units as units
from vatayana_calculator import Problem, flat

LONGEST = 4000                  # letters in a question: lists can be long
SECONDS = 6                     # for one card
LONG = 14                       # steps in an exact answer that people still like to read
BIGGEST = 20000                 # digits, about, of a whole number
LETTERS = [c for c in "abcdfghjklmnopqrstuvwxyz"]       # e and i are numbers
GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "eta": "η", "theta": "θ", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ",
         "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω"}
SPECIAL = {"π": s.pi, "e": s.E, "i": s.I, "infinity": s.oo}
STANDINS = "אבגדהוזחטיכלמנסעפצקרשת" + "".join(map(chr, [*range(0x3041, 0x3091), *range(0x30a1, 0x30f1), *range(0x3105, 0x3125)]))      # one letter each for a matrix, y′ and so on, while the rest is read
n = s.Symbol("n", integer=True)
sys.set_int_max_str_digits(100000)
LOGIC = re.compile(r"(?=.*(?:⊕|\b(?:not|and|or|xor)\b))(?:\s|[()¬∧∨⊕⇒⇔]|\b(?:not|and|or|xor|[a-z])\b)+", re.I)       # p and not q

# What people may write first. The longest that fits counts.
WORDS = {
    "solve": "solve, solutions of, roots of, zeros of, find x", "factor": "factorise, factorize, factor, prime factors of, factors of",
    "expand": "expand, multiply out", "simplify": "simplify", "parts": "partial fractions of, partial fractions, apart",
    "derivative": "derivative of, derivative, differentiate, diff", "second": "second derivative of",
    "integral": "integral of, integral, integrate, antiderivative of, int, ∫", "limit": "limit of, limit, lim", "series": "taylor series of, series of, taylor, series",
    "sum": "sum of, sum, ∑", "product": "product of, product, ∏", "det": "determinant of, determinant, det", "inverse": "inverse of, inverse, inv",
    "eigen": "eigenvalues of, eigenvectors of, eigenvalues, eigenvectors", "rank": "rank of, rank", "transpose": "transpose of, transpose",
    "reduce": "row reduce, rref", "characteristic": "characteristic polynomial of, charpoly", "diagonal": "diagonalise, diagonalize", "lu": "lu", "qr": "qr", "svd": "svd, singular values of",
    "gradient": "gradient of, gradient, grad, ∇", "divergence": "divergence of, divergence, div, ∇·, ∇ ·", "curl": "curl of, curl, ∇×, ∇ ×", "laplacian": "laplacian of, laplacian, ∇²",
    "hessian": "hessian of, hessian", "jacobian": "jacobian of, jacobian", "tangent": "tangent line to, tangent line of, tangent of, tangent to, tangent", "laplace": "laplace transform of, laplace of, laplace, ℒ",
    "unlaplace": "inverse laplace transform of, inverse laplace of, inverse laplace, ℒ⁻¹", "manyfold": "double integral of, triple integral of, ∬, ∭",
    "fit": "linear regression, line of best fit, linreg, fit", "confidence": "confidence interval, confidence", "ttest": "t-test, ttest, t test", "paired": "paired t-test, paired ttest, paired t test", "ztest": "z-test, ztest, z test", "anova": "one-way anova, anova", "corrtest": "correlation test", "proptest": "proportion test",
    "chitest": "chi-square test, chi-squared test, chi square test, chi squared test, chi2 test, χ²-test, χ² test", "polar": "polar form of, polar", "data": "statistics of, statistics, stats, mean of, mean, average of, average, median of, median, standard deviation of, variance of",
    "square": "complete the square of, complete the square, completing the square", "division": "long division of, long division, polynomial division of, polynomial division, divide",
    "area": "area between, area under, area enclosed by, area bounded by, area below, area of the region between, area", "length": "arc length of, length of the curve, arc length", "turnedbody": "volume of revolution of, volume of revolution, volume of the solid of revolution of",
    "middlevalue": "average value of, mean value of", "cross": "intersection points of, intersections of, intersection of, intersect", "peaks": "critical points of, stationary points of, turning points of, local extrema of, extrema of, extreme values of, optimise, optimize",
    "highest": "maximum value of, maximum of, highest point of, max of, maximise, maximize", "lowest": "minimum value of, minimum of, lowest point of, min of, minimise, minimize", "bends": "inflection points of, inflection point of, points of inflection of, point of inflection of",
    "asymptotes": "asymptotes of, asymptote of, asymptotes", "domain": "domain of, domain", "range": "range of", "backfunction": "inverse function of", "period": "period of", "slope": "slope of, slope", "normal": "normal line to, normal line of, normal to, normal line",
    "implicit": "implicit derivative of, implicit differentiation of, implicitly differentiate, dy/dx of, dy/dx", "share": "share", "plot": "plot of, plot, graph of, graph, draw, sketch",
    "distance": "distance between, distance from", "midpoint": "midpoint between, midpoint of, midpoint", "lineof": "slope of the line through, slope of line through, slope of the line between, slope between, equation of the line through, equation of line through, line through, line between", "plane": "plane through",
    "circlethrough": "circle through", "polygon": "area of the triangle, area of triangle, area of the polygon, area of polygon, area of quadrilateral, polygon, triangle, quadrilateral",
    "sequence": "sequence", "terms": "terms", "converges": "converges",
    "gcd": "gcd of, gcd, greatest common divisor of", "lcm": "lcm of, lcm, least common multiple of", "prime": "is prime, prime",
}
FIRST = sorted(((word.strip(), kind) for kind, words in WORDS.items() for word in words.split(",")), key=lambda pair: -len(pair[0]))


class Late(BaseException):
    """This card takes too long. SymPy must not catch it by mistake, so it's no Exception."""


# Reading

class Reader(sums.Reader):
    """The calculator's reader, which knows more letters than x."""

    def __init__(self, text, style, extra=()):
        self.mine = {*LETTERS, *GREEK, *GREEK.values(), *SPECIAL, *extra}
        names = {*sums.FUNCTIONS, *sums.SAME, *sums.CONSTANTS, "mod", "ᵀ", "ᐧ", *self.mine}
        self.parts = sums.split(text, style, sorted(names, key=len, reverse=True))
        self.known, self.at, self.deep, self.bars = {}, 0, 0, 0
        for word in re.findall(r"[a-z]{4,}", text.lower()):         # "xsin" is fine, "hello" isn't h×e×l×l×o
            left = re.sub("|".join(sorted((name for name in names if len(name) > 1), key=len, reverse=True)), " ", word)
            if any(len(part) > 3 for part in left.split()):
                raise Problem("The calculator doesn't know “{text}”", text=word)
        if found := re.search(r"(?<![^\W\d_])(?:of|if|to|for|in|von|und|ist|der|die|das|les|des|est|una|con|por|para|the|are|and)(?![^\W\d_])", text, re.I):          # it isn't o·f
            raise Problem("The calculator doesn't know “{text}”", text=found[0])

    def is_letter(self, what):
        return what in self.mine

    def single(self):
        kind, what = self.next()
        if kind == "name" and what in self.mine:
            self.at += 1
            return "letter", GREEK.get(what, what)
        return super().single()

    def after(self):
        node = super().after()
        while self.next() == ("name", "ᵀ"):
            self.at += 1
            node = ("ᵀ", node)
            if self.next()[0] == "small":
                node = ("^", node, ("number", self.next()[1]))
                self.at += 1
        return node

    def starts(self):
        return super().starts() and self.next()[1] not in ("ᵀ", "ᐧ")

    def product(self):
        """Like the calculator's, but · and × between two vectors aren't the same."""
        left = self.signed()
        while True:
            sign = self.take("×", "÷", "mod", "ᐧ")
            if not sign and not self.starts():
                return left
            left = ("⋅" if sign == "ᐧ" else sign or "×", left, self.signed())


def cut(text, style, signs=",;"):
    """The parts between commas that aren't inside brackets. Where 1,5 is a number, a comma needs a space after it, or use ;"""
    parts, deep, start = [], 0, 0
    for at, c in enumerate(text):
        deep += (c in "([{") - (c in ")]}")
        if c in signs and not deep and not (c == "," and style.point == "," and re.match(r"\d,\d", text[max(at - 1, 0):at + 2])):
            parts.append(text[start:at])
            start = at + 1
    return [part.strip() for part in [*parts, text[start:]]]


def small(number):
    if number.is_zero():
        return s.Integer(0)
    if abs(number.adjusted()) > 1000:
        raise sums.too_big()
    return s.Rational(Fraction(number))


def raised(a, b):
    if getattr(a, "is_Rational", False) and getattr(b, "is_Integer", False) and abs(int(b)) * max(abs(a.p).bit_length(), a.q.bit_length()) > BIGGEST * 3.3 and abs(a) != 1:
        raise sums.too_big()
    if getattr(a, "is_zero", False) and getattr(b, "is_negative", False):
        raise sums.by_zero()
    return real_roots(a ** b)


# ∛−8 is −2, here as on the other pages. For SymPy it's a number with i in it, so whatever has roots like that needs these.

def odd_root(power):
    return power.is_Pow and power.exp.is_Rational and power.exp.q % 2 == 1 and power.exp.q > 1


def real_roots(e):
    """2·(−1)^(1/3) is −2."""
    return e.replace(lambda part: odd_root(part) and part.base.is_negative, lambda part: (-1) ** (part.exp.p % 2) * (-part.base) ** part.exp) if isinstance(e, s.Basic) else e


def odd_bases(e):
    """What stands under cube roots and the like, if it has a letter."""
    return sorted({part.base for part in e.atoms(s.Pow) if odd_root(part) and part.base.free_symbols and not part.base.is_nonnegative}, key=str)


def on_side(e, base):
    """The same formula where the base is below zero: ∛x is −∛(−x) there."""
    return e.replace(lambda part: odd_root(part) and part.base == base, lambda part: (-1) ** (part.exp.p % 2) * (-base) ** part.exp)


def odd_sides(e):
    """The formula for each side of its cube roots."""
    out = [e]
    for base in odd_bases(e)[:3]:
        out += [on_side(one, base) for one in out]
    return out


def beside(e, x, at):
    """The formula as it is on that side."""
    for base in odd_bases(e):
        if (value := about(base.subs(x, at))) is not None and value.is_negative:
            e = on_side(e, base)
    return e


def solve(e, x):
    """All solutions. With cube roots some may be wrong: they must be put back."""
    found = [a for side in odd_sides(e) for a in s.solve(side, x, check=False)] if odd_bases(e) and e.free_symbols == {x} else s.solve(e, x)
    return list(dict.fromkeys(better for a in found if (better := real_roots(a)) == a or fits(e, x, better)))


def fits(e, x, value):
    """Is it zero there? None if nobody can say."""
    gap = limited(lambda: abs(complex(real_roots(e.subs(x, value)).evalf(20))), 3)
    return None if gap is None else gap < 1e-9 * max(1, abs(complex(about(value) or 1)))


def integral(e, x, low, high):
    """The exact area between two places, on each side of a cube root's zero by itself."""
    if not odd_bases(e):
        return s.integrate(e, (x, low, high))
    cuts = sorted({at for base in odd_bases(e) for at in s.solveset(base, x, s.Interval.open(*sorted((low, high), key=about)))}, key=about, reverse=bool(low > high))
    return s.Add(*(s.integrate(beside(e, x, (a + b) / 2 if (a + b).is_finite else b - 1 if b.is_finite else a + 1), (x, a, b)) for a, b in zip([low, *cuts], [*cuts, high])))


def limit(e, x, to, side="+"):
    if odd_bases(e):
        step = s.Rational(1, 10 ** 7) * (-1 if side == "-" else 1)
        if side == "+-":
            left, right = limit(e, x, to, "-"), limit(e, x, to, "+")
            return left if left == right else s.zoo
        e = beside(e, x, to + step if to.is_finite else 10 ** 9 * s.sign(to))
    return real_roots(s.limit(e, x, to, side))


def for_numbers(e, x):
    """The formula as a function for plain numbers."""
    def root(base, above, below):
        return abs(base) ** (above / below) * (-1 if base < 0 and above % 2 else 1)
    if odd_bases(e):
        e = e.replace(odd_root, lambda part: s.Function("odd_root")(part.base, part.exp.p, part.exp.q))
    return s.lambdify(x, e, [{"odd_root": root}, "math"])


def cube_root(a):
    return real_roots(s.cbrt(a))


def factorial(a):
    if a.is_Rational and (not a.is_Integer or a < 0):
        raise sums.no_answer()
    if a.is_Integer and a > 5000:
        raise sums.too_big()
    return s.factorial(a)


FUNCTIONS = {name: getattr(s, name) for name in ("sin", "cos", "tan", "sec", "csc", "cot", "asin", "acos", "atan", "sinh", "cosh", "tanh", "asinh", "acosh", "atanh", "exp", "floor")}
FUNCTIONS |= {"ln": s.log, "log": lambda a: s.log(a, 10), "log₂": lambda a: s.log(a, 2), "√": s.sqrt, "∛": cube_root, "ceil": s.ceiling, "!": factorial,
              "abs": lambda a: a.det() if a.is_Matrix else s.Abs(a), "ᵀ": lambda a: more.matrix(a).T, "round": lambda a: s.floor(a + s.Rational(1, 2)), "neg": lambda a: -a, "%": lambda a: a / 100}


def build(node, known):
    kind = node[0]
    if kind == "number":
        return small(node[1])
    if kind == "letter":
        return known[node[1]] if node[1] in known else SPECIAL.get(node[1]) or s.Symbol(node[1], real=known.get("real"))
    a = build(node[1], known)
    if len(node) == 2:
        return FUNCTIONS[kind](a)
    b = build(node[2], known)
    if kind == "÷":
        if getattr(b, "is_zero", False):
            raise sums.by_zero()
        return a / b
    if kind == "^":
        return raised(a, b)
    if kind in "×⋅" and all(getattr(v, "is_Matrix", False) and min(v.shape) == 1 < max(v.shape) for v in (a, b)) and a.shape == b.shape:
        return more.dot(a, b) if kind == "⋅" else more.cross(a, b)
    return {"+": lambda: a + b, "−": lambda: a - b, "×": lambda: a * b, "⋅": lambda: a * b, "mod": lambda: s.Mod(a, b), "+%": lambda: a * (1 + b / 100), "−%": lambda: a * (1 - b / 100)}[kind]()


def tidy(text):
    text = sums.plain(text).strip().rstrip("?").strip()
    while found := re.search(r"\blog(?:_\(?(\w+)\)?|([₀-₉]+))\s*\(", text):                   # log₃(81), log_3(81)
        inside, end = sentences.bracket(text, found.end() - 1)
        text = f"{text[:found.start()]}log({inside}; {found[1] or found[2].translate(sums.LOWER)}){text[end:]}"
    text = re.sub(r"[·⋅∙•]", "ᐧ", text.replace("Σ", "∑").replace("Γ", " gamma").replace("ϕ", "φ").replace("ϵ", "ε").replace("µ", "μ"))        # a letter, so it isn't read as ×
    text = re.sub(r"‖([^‖]*)‖", r" norm(\1) ", text)
    text = re.sub(r"⌊([^⌊⌋]*)⌋", r" floor(\1) ", re.sub(r"⌈([^⌈⌉]*)⌉", r" ceil(\1) ", text))
    text = re.sub(r"\](\s*)[x.](\s*)\[", r"]\1×\2[", text) if re.search(r"\]\s*x\s*\[", text) else re.sub(r"\]\s*\.\s*\[", "] ᐧ [", text)        # [1, 2] x [3, 4]
    text = re.sub(r"(?<![\d.,/^)\w])(\d+)\s+(\d+)\s*/\s*(\d+)(?![\d./])", lambda m: f"({m[1]}+{m[2]}/{m[3]})" if int(m[2]) < int(m[3]) else m[0], text)          # 3 1/2
    text = re.sub(r"(?:\bphi|φ)\s*\(\s*(\d+)\s*\)", r"totient(\1)", text)
    text = text.replace("∞", " infinity ").replace("−", "-").replace("–", "-").replace("′", "'").replace("″", "''").replace("’", "'").replace("’", "'")
    text = re.sub(r"\b(?:inf|oo)\b", "infinity", text, flags=re.I)
    return re.sub(r"(\d+(?:[.,]\d+)?)\s*°(?!\s?[CF](?![a-zA-Z]))", r"(\1×π÷180)", text)


class Question:
    def __init__(self, text, style=sums.Style(), kept=None):
        self.style, self.known, self.real = style, {}, False
        self.kept = keeping.Kept(self, kept or {}, {*sums.FUNCTIONS, *sums.SAME, *sums.CONSTANTS, *more.CALLS, "mod", "infinity", *LETTERS, *GREEK, *GREEK.values(), *SPECIAL})
        if len(text) > LONGEST:
            raise Problem("This is too long")
        self.wish = self.wish_name = None          # for units: the one that's asked for, those that were typed, and the constants in it
        self.typed, self.named, self.rounded, self.constants, self.asked = [], [], False, True, set()
        self.strong = units.fits(text, self.names())
        self.units = self.strong or any(units.alone(self.kept.all[name]["is"]) for name in self.names() if re.search(rf"(?<![{keeping.LETTER}]){re.escape(name)}(?![{keeping.LETTER}])", text))
        if self.units:
            text, self.wish, self.wish_name = units.turned(text)
        text = tidy(text)
        if style.group == "," and "[" not in text and re.search(r"(?<![\d,])\d{1,3}(?:,\d{3})+(?:\.\d|\s*[+\-*/×÷^%])|[+\-*/×÷]\s*\d{1,3}(?:,\d{3})+(?![\d,])", text):             # 1,234.5 + 1 is no list
            text = re.sub(r"(?<![\d,.])\d{1,3}(?:,\d{3})+(?![\d,])", lambda m: m[0].replace(",", ""), text)
        if not text:
            raise sums.unfinished()
        self.kind, self.by = "all", None
        if change.is_differential(text) and not self.kept.all.keys() & set(re.findall(r"([a-z])\s*'", text)):       # dy/dx = −k y
            self.text = re.sub(r"^solve\s+", "", text, flags=re.I)
            return
        # d²/dx², ∂/∂y, ∂²/∂x∂y: which letters, and how often
        if found := re.match(r"[d∂](?:\^?[2-9]|[²³])?\s*/\s*((?:[d∂][a-zα-ω](?:\^[2-9]|[²³])?\s*)+)(?![a-z])", text):
            self.kind, text = "derivative", text[found.end():].strip()
            self.by = [(letter, int({"²": 2, "³": 3}.get(count, count.strip("^") or 1))) for letter, count in re.findall(r"[d∂]([a-zα-ω])(\^[2-9]|[²³])?", found[1])]
        low = text.lower() if self.kind == "all" else ""
        low = low.replace("∇ᐧ", "∇·").replace("∇ ᐧ", "∇ ·")
        for word, kind in FIRST:
            if low.startswith(word) and not (word[-1].isalpha() and (low[len(word):len(word) + 1].isalpha() or self.goes_on(word, text[len(word):].strip()))) and not (kind == "distance" and "(" not in text):
                self.kind, text = kind, text[len(word):].strip()
                break
        if found := re.fullmatch(r"is\s+(.+?)\s+(?:a\s+)?prime(?:\s+number)?", text, re.I):
            self.kind, text = "prime", found[1]
        if self.kind not in ("all", "plot") and self.wrapped(text):           # solve(…, x), as programs write it
            text = text[1:-1].strip()
        if not text:
            raise sums.unfinished()
        self.text = text = self.capitals(text)

        # A letter that something is worked out for isn't its kept value there: x in ∫ … dx, or in “for x from 1 to 5”.
        self.kept.free |= {letter for letter, _count in self.by or ()} | {found[1] for found in re.finditer(
            r"(?:\bd|\bfor\s+|\bto\s+(?=[a-z]\s*$)|respect to\s+|\bwrt\s+)([a-zα-ω])(?![a-zα-ω(])", text)} | {found[1] for found in re.finditer(
            r"(?<![a-zα-ω])([a-zα-ω])\s*(?:->|→|(?:=|from\s)[^=,;]*(?:…|\.\.|\bto\b))|\bat\s+([a-zα-ω])\s*=", text) if found[1]} | {
            found[1] for found in re.finditer(r"\bat\s+([a-zα-ω])\s*=", text)}
        if self.kept.all:
            self.leave_one(text)

    def capitals(self, text):
        """M and m are the same letter here, but not in F = G M m / r², where both are there: M is m₉₉ then, and is still shown as M."""
        if self.kind not in ("all", "solve", "sum", "product", "derivative", "integral", "limit") or units.fits(text) or re.search(r"[~{\[∪∩]|\bP\s*\(", text):
            return text
        runs = [run for run in re.finditer(r"(?<![a-zA-Zα-ω])[a-zA-Z]{1,4}(?![a-zA-Zα-ω(])", text) if len(run[0]) == 1 or re.search("[A-Z]", run[0]) and run[0].lower() not in FUNCTIONS]
        there = {letter for run in runs for letter in run[0]}
        both = {letter for letter in there if letter.isupper() and letter.lower() in there - {"e", "i"} and letter not in self.kept.all}
        for run in reversed(runs):
            text = text[:run.start()] + "".join(letter.lower() + "₉₉" if letter in both else letter for letter in run[0]) + text[run.end():]
        return text

    def names(self):
        return {name for name in self.kept.all if name not in self.kept.free}

    def leave_one(self, text):
        """x² = 4 is about x, also when x was kept as 5, if there's no other letter it could be about."""
        if self.kind in ("all", "prime", "gcd", "lcm", "data", "det", "inverse", "rank", "transpose", "reduce", "eigen", "lu", "qr", "svd", "fit", "confidence", "ttest", "polar") and not re.search("[=<>≤≥≠]", text):
            return
        there = []
        if any(name not in self.kept.all for name in re.findall(rf"(?<![{keeping.LETTER}])[A-Z](?![{keeping.LETTER}(])", text)):          # F = m a is about F
            return
        for run in re.findall(rf"[{keeping.LETTER}]+(?:_?[0-9]+|[₀-₉]+)?", text):
            if run in self.kept.all:
                there += [run] if not self.kept.all[run]["of"] else self.kept.all[run]["of"]
            elif run.lower() not in self.kept.known or len(run) == 1:
                there += list(run)
        single = {name for name in there if len(name) == 1 and name.islower() and name not in "ei"}
        if single and all(name in self.kept.all and name not in self.kept.free for name in single):
            self.kept.free.add(min(single, key=lambda name: ("xyztnuvw".find(name) % 99, name)))

    def neat(self, text):
        return tidy(text)

    def cut(self, text):
        return cut(text, self.style)

    @staticmethod
    def bracket(text, at):
        """What's in the bracket there, and where it ends. None if there's none."""
        start = re.compile(r"\s*\(").match(text, at)
        if not start:
            return None
        deep = 0
        for end in range(start.end() - 1, len(text)):
            deep += (text[end] in "([{") - (text[end] in ")]}")
            if not deep:
                return text[start.end():end], end + 1
        return text[start.end():], len(text)

    def goes_on(self, word, rest):
        """det(…) + 1 is a sum with det in it. Only det(…) alone asks for everything about it. And lu = 2 is about l and u."""
        return rest.startswith("(") and word in more.CALLS and not self.wrapped(rest) or len(word) < 4 and rest[:1] in tuple("=<>≤≥+-*/^")

    @staticmethod
    def wrapped(text):
        if not text.startswith("(") or not text.endswith(")"):
            return False
        deep = 0
        for at, c in enumerate(text):
            deep += (c == "(") - (c == ")")
            if not deep:
                return at == len(text) - 1
        return False

    def matrices(self, text):
        """[[1, 2], [3, 4]] or [1, 2; 3, 4]: a letter stands for it while the rest is read."""
        while (start := text.find("[")) >= 0:
            deep, end = 0, None
            for at in range(start, len(text)):
                deep += (text[at] == "[") - (text[at] == "]")
                if not deep:
                    end = at
                    break
            if end is None:
                raise Problem("A bracket is missing", unfinished=True)
            inside = text[start + 1:end].strip()
            rows = [part[1:-1] for part in cut(inside, self.style)] if inside.startswith("[") else cut(inside, self.style, ";")
            if len(rows) == 1 and "," not in inside and ";" not in inside:         # only another kind of bracket
                text = f"{text[:start]}({inside}){text[end + 1:]}"
                continue
            made = [[self.read(cell) for cell in cut(row, self.style)] for row in rows]
            if len({len(row) for row in made}) != 1 or min(len(made), len(made[0])) > 1 and max(len(made), len(made[0])) > 12 or max(len(made), len(made[0])) > more.MOST:
                raise Problem("Every row of a matrix needs the same number of values, 12 at most")
            text = text[:start] + self.stand_in(s.Matrix(made)) + text[end + 1:]
        return text

    def calls(self, text):
        """gcd(12, 18) and the like: worked out first, the innermost before the others."""
        end_of = len(text)
        while found := next((m for m in reversed(list(more.CALL.finditer(text))) if m.start() < end_of), None):
            deep, end = 0, None
            for at in range(found.end() - 1, len(text)):
                deep += (text[at] == "(") - (text[at] == ")")
                if not deep:
                    end = at
                    break
            inside = text[found.end():end if end is not None else len(text)]
            least, most, work = more.CALLS[found[1].lower()]
            parts = [part for part in cut(inside, self.style)] if inside.strip() else []
            if found[1].lower() in ("c", "p") and len(parts) != 2:          # C(5, 2), but c(x + 1) is c times something
                end_of = found.start()
                continue
            if len(parts) < least or len(parts) > most:
                if found[1].lower() in sums.FUNCTIONS and len(parts) == 1:          # log(100) has only one
                    end_of = found.start()
                    continue
                raise sums.unfinished() if len(parts) < least else Problem("There are too many values in {name}", name=found[1])
            value = work(*[self.read(part) for part in parts])
            text = text[:found.start()] + self.stand_in(value) + (text[end + 1:] if end is not None else "")
        return text

    def stand_in(self, value):
        used = sum(1 for key in self.known if key in STANDINS)
        if used >= len(STANDINS):
            raise Problem("This is too long")
        self.known[STANDINS[used]] = value
        return f" {STANDINS[used]} "

    def read_plain(self, text):
        return build(Reader(text, self.style).tree(), {})

    def read(self, text):
        try:
            if self.units:
                text = units.swap(self, text, {letter for here in self.kept.here for letter in here} | (self.names() if not self.kept.deep else set()))
            numbered = [letter for letter in "abcdfghjklmnopqrstuvwxyz" if len({*re.findall(rf"(?<![a-zA-Z]){letter}([0-9]+)", self.text)} - {""}) > 1]       # x1 + x2
            text = self.calls(self.matrices(self.kept.swap(text, numbered)))
            tree = Reader(text, self.style, [key for key in self.known if key in STANDINS]).tree()
            return build(tree, self.known | {"real": self.real or None})
        except (TypeError, ValueError, AttributeError, NotImplementedError, s.ShapeError, s.matrices.exceptions.MatrixError):
            raise sums.no_answer() from None

    def statement(self, text):
        """An equation, an inequality, or something that should be zero."""
        text = text.replace("<=", "≤").replace(">=", "≥").replace("==", "=").replace("!=", "≠")
        parts = re.split(r"([=<>≤≥≠])", text)
        if len(parts) == 1:
            return s.Eq(self.read(text), 0, evaluate=False)
        if len(parts) != 3:
            raise Problem("Write one equation at a time, with a comma between them")
        a, b = self.read(parts[0]), self.read(parts[2])
        if a.is_Matrix or b.is_Matrix:
            raise sums.no_answer()
        return {"=": s.Eq, "<": s.Lt, ">": s.Gt, "≤": s.Le, "≥": s.Ge, "≠": s.Ne}[parts[1]](a, b, evaluate=False)

    def symbol(self, text):
        text = text.strip().lower()
        text = GREEK.get(text, text)
        if found := re.fullmatch(r"([a-zα-ω])_?([0-9]+|[₀-₉]+)", text):
            text = found[1] + found[2].translate(keeping.BELOW)
        elif text not in LETTERS and text not in GREEK.values():
            raise Problem("The calculator doesn't know “{text}”", text=text or " ")
        return s.Symbol(text, real=self.real or None)

    def main(self, expr):
        """The letter it's about: x if it's there, else the nearest to it."""
        there = sorted(expr.free_symbols, key=lambda symbol: ("xyztnuvw".find(symbol.name) % 99, symbol.name))
        return there[0] if there else s.Symbol("x", real=self.real or None)


# Showing: boxes inside boxes. A text, or [kind, …].

def row(*parts):
    out = []
    for part in parts:
        out.extend(part[1:] if isinstance(part, list) and part[0] == "row" else [part])
    return out[0] if len(out) == 1 else ["row", *out]


NAMES = {"log": "ln", "Abs": "abs", "ceiling": "ceil", "re": "Re", "im": "Im", "arg": "arg", "gamma": "Γ", "zeta": "ζ", "LambertW": "W", "binomial": "C", "conjugate": "conj", "sign": "sign", "Max": "max", "Min": "min", "Heaviside": "θ", "DiracDelta": "δ"}


def nearly(e, count=10):
    """The same with decimal numbers in place of roots and fractions: x²/3 + √2 is 0.3333333333x² + 1.414213562."""
    if e.is_Matrix:
        return e.applyfunc(lambda part: nearly(part, 6))
    if is_plain(e) or e.is_Symbol or isinstance(e, (s.Integral, s.Derivative, s.Limit, s.Sum, s.Product, s.core.function.AppliedUndef)):
        return e
    if not e.free_symbols and isinstance(e, s.Expr):
        found = e.evalf(count + 5, chop=True).evalf(count) if e.is_number and not e.has(s.Integral, s.Sum, s.oo, s.zoo, s.nan) else e
        return found if all(part.is_Float or part.is_Integer or part in (s.I,) for part in s.preorder_traversal(found) if part.is_Atom) else e
    if e.is_Mul or e.is_Add:                    # what has no letter in it becomes one number
        alone, rest = e.as_independent(*e.free_symbols, as_Add=e.is_Add)
        parts, alone = [nearly(part, count) for part in type(e).make_args(rest)], nearly(alone, count)
        return e.func(*([alone] if alone != e.identity else []), *parts)
    if e.is_Pow:
        return s.Pow(nearly(e.base, count), e.exp if e.exp.is_Rational else nearly(e.exp, count))
    return e.func(*(nearly(part, count) for part in e.args)) if e.args and isinstance(e, (s.Expr, s.logic.boolalg.Boolean, s.Tuple)) else e


class Shape:
    """Makes the boxes. With both, whatever isn't a plain number comes as ["either", exact, decimal], and the window shows one of them."""

    def __init__(self, style, both=False):
        self.style, self.both, self.typed = style, both, []

    def number(self, value, count=None):
        if value.is_Integer:
            text = str(abs(int(value)))
            if len(text) > 1000:                # nobody reads that many
                text = f"{sums.show(Decimal(text[:14]).scaleb(-13), self.style, 12)}E+{len(text) - 1}"
        else:
            text = sums.show(Decimal(str(abs(value))), self.style, count or 15, groups=False)
        return ("−" if value < 0 else "") + text

    def __call__(self, e):
        if not self.both or isinstance(e, str):
            return self.make(e)
        self.both = False                       # only the whole of it comes twice
        try:
            exact = self.make(e)
            try:
                near = self.make(self.whole(nearly(e))) if isinstance(e, (s.Basic, s.MatrixBase)) and len(flat(exact)) < 3000 else exact
            except (ArithmeticError, TypeError, ValueError, AttributeError, NotImplementedError):
                near = exact
        finally:
            self.both = True
        return exact if near == exact else ["either", exact, near]

    @staticmethod
    def whole(e):
        """1·x is x, also when the 1 came out of decimals."""
        return e.xreplace({part: s.Integer(int(part)) for part in e.atoms(s.Float) if part.is_finite and abs(part) < 1e9 and part == int(part)})

    def make(self, e):
        if isinstance(e, str):
            return e
        if units.has(e) and isinstance(e, s.Expr):
            return units.box(self, e)
        if isinstance(e, (list, tuple, s.Tuple)):
            out = []
            for item in e:
                out += [", "] * bool(out) + [self(item)]
            return row(*out)
        if e.is_Matrix:
            return ["matrix", [[self(e[r, c]) for c in range(e.cols)] for r in range(e.rows)]]
        for kind in type(e).__mro__:
            if made := getattr(self, "do_" + kind.__name__, None):
                return made(e)
        return str(e)

    def held(self, e, tight=False):
        """In brackets, if it would be misread without: (x + 1)·2."""
        loose = e.is_Add or isinstance(e, (s.Mod, s.Integral, s.Sum, s.Piecewise)) or isinstance(e, s.Derivative) and not isinstance(e.expr, s.core.function.AppliedUndef) or tight and (e.is_Mul or e.is_Pow or e.is_Rational and not e.is_Integer) or (
            e.is_number and e.could_extract_minus_sign())
        if tight and isinstance(e, s.exp):
            loose = True
        return ["paren", self(e)] if loose else self(e)

    def do_Integer(self, e):
        return self.number(e)

    do_Float = do_Integer

    def do_Rational(self, e):
        made = ["frac", str(abs(e.p)), str(e.q)]
        return row("−", made) if e < 0 else made

    def do_Symbol(self, e):
        if e.name.endswith("₉₉"):
            return ["letter", e.name[0].upper()]
        if re.fullmatch(r"[a-zα-ωA-ZΑ-Ω][₀-₉]+", e.name):
            return row(["letter", e.name[0]], e.name[1:])
        if re.fullmatch(r"C\d", e.name):          # any number, in the answer to a differential equation
            return row(["letter", "C"], "₀₁₂₃₄₅₆₇₈₉"[int(e.name[1])])
        return ["letter", e.name]

    def do_Pi(self, _e):
        return "π"

    def do_Exp1(self, _e):
        return "e"

    def do_ImaginaryUnit(self, _e):
        return "i"

    def do_Infinity(self, _e):
        return "∞"

    def do_NegativeInfinity(self, _e):
        return "−∞"

    def do_ComplexInfinity(self, _e):
        return "∞"

    def do_NaN(self, _e):
        return ["word", "undefined"]

    def do_BooleanTrue(self, _e):
        return ["word", "always"]

    def do_BooleanFalse(self, _e):
        return ["word", "never"]

    def do_Add(self, e):
        out = []
        steps = lambda term: -max((sum(count for _x, count in d.variable_count) for d in term.atoms(s.Derivative)), default=0)      # noqa: E731
        terms = sorted(e.as_ordered_terms(), key=steps)         # y″ comes before y
        if len(e.free_symbols) > 1 and terms[0].could_extract_minus_sign() and not e.has(s.Derivative) and not any(part.is_Pow and part.exp == s.S.Half for term in terms for part in s.Mul.make_args(term)):         # b² − 4ac
            terms.sort(key=lambda term: term.could_extract_minus_sign())
        for term in terms:
            minus = term.could_extract_minus_sign()
            if minus:
                term = -term
            out += ([" − " if minus else " + "] if out else ["−"] * minus) + [self.held(term) if minus and term.is_Add else self(term)]
        return row(*out)

    def do_Mul(self, e):
        logs = [part for part in e.args if part.is_Pow and part.exp == -1 and isinstance(part.base, s.log) and part.base.args[0].is_Integer]
        own = [part for part in e.args if isinstance(part, s.log)]
        if len(logs) == 1 and own:              # ln x / ln 10 is log x
            base = str(logs[0].base.args[0])
            made = row(["name", "log" + (base.translate(graph.LOW) if base != "10" else "")], ["paren", self(own[0].args[0])])
            rest = e / logs[0] / own[0]
            above, below = s.fraction(rest)
            if below != 1:
                return ["frac", made if above == 1 else row(self.held(above), "·", made), self(below)] if above != -1 else row("−", ["frac", made, self(below)])
            return made if rest == 1 else row("−", made) if rest == -1 else row(self.held(rest), "·", made)
        if not e.free_symbols:                  # −ln 2/(ln 20 − ln 21) is ln 2/(ln 21 − ln 20)
            above, below = s.fraction(e)
            if below.is_Add and any(part.could_extract_minus_sign() for part in below.args) and not all(part.could_extract_minus_sign() for part in below.args):
                above, below = (-above, -below) if above.could_extract_minus_sign() else (above, below)
                turned = sorted(below.args, key=lambda part: part.could_extract_minus_sign())
                return ["frac", self(above), row(*[piece for at, part in enumerate(turned) for piece in ([" − " if part.could_extract_minus_sign() else " + "] * bool(at) + [self(-part) if at and part.could_extract_minus_sign() else self(part)])])]
        if e.could_extract_minus_sign() and not (-e).could_extract_minus_sign():
            return row("−", self.held(-e))
        above, below = s.fraction(e, exact=True)
        if below != 1:
            return ["frac", self(above), self(below)]
        out = []
        for factor in e.as_ordered_factors():
            made = self.held(factor)
            if out:
                start = made
                while isinstance(start, list) and start[0] in ("row", "sup", "sub"):
                    start = start[1]
                close = out[-1][-1:].isdigit() if isinstance(out[-1], str) else False
                out.append("" if close and not (isinstance(start, str) and start[:1].isdigit()) and not (isinstance(start, list) and start[0] == "frac") else "·")
            out.append(made)
        return row(*[part for part in out if part != ""])

    def do_Pow(self, e):
        base, high = e.as_base_exp()
        if e.exp.is_Rational and e.exp < 0:
            return ["frac", "1", self(e.base ** -e.exp)]
        base, high = e.base, e.exp
        if high.is_Rational and high.p == 1 and high.q > 1:
            return ["root", self(base), None if high.q == 2 else str(high.q)]
        return ["sup", self.held(base, tight=True), self(high)]

    def do_exp(self, e):
        if e.exp.is_Integer and e.exp < 0:
            return ["frac", "1", self(s.exp(-e.exp))]
        return ["sup", "e", self(e.exp)]

    def do_factorial(self, e):
        return row(self.held(e.args[0], tight=True), "!")

    def do_Abs(self, e):
        return ["bars", self(e.args[0])]

    def do_Function(self, e):
        name = type(e).__name__
        return row(["name", NAMES.get(name, name)], ["paren", self(list(e.args))])

    def do_AppliedUndef(self, e):
        return ["letter", type(e).__name__]

    def do_Mod(self, e):
        return row(self.held(e.args[0]), " mod ", self.held(e.args[1]))

    def do_Relational(self, e):
        if e.lhs.is_number and e.rhs.is_Symbol and not isinstance(e, s.Eq):        # x ≥ 2, not 2 ≤ x
            e = e.reversed
        sign = {s.Eq: "=", s.Ne: "≠", s.StrictLessThan: "<", s.LessThan: "≤", s.StrictGreaterThan: ">", s.GreaterThan: "≥"}[type(e)]
        return row(self(e.lhs), f" {sign} ", self(e.rhs))

    def joined(self, e, word):
        out = []
        def place(arg):
            numbers = [float(v) for v in arg.atoms(s.Number) if v.is_finite]
            return min(numbers, default=0), s.default_sort_key(arg)
        for arg in sorted(e.args, key=place):
            out += [" ", ["word", word], " "] * bool(out) + [["paren", self(arg)] if isinstance(arg, (s.And, s.Or)) and word == "and" else self(arg)]
        return row(*out)

    def do_And(self, e):
        # 1 < x and x < 3 is written 1 < x < 3.
        if len(e.args) == 2 and all(isinstance(a, (s.Lt, s.Le, s.Gt, s.Ge)) for a in e.args):
            ways = [a if isinstance(a, (s.Lt, s.Le)) else a.reversed for a in e.args]
            for one, two in (ways, ways[::-1]):
                if one.rhs == two.lhs and one.rhs.is_Symbol:
                    sign = {s.StrictLessThan: " < ", s.LessThan: " ≤ "}
                    return row(self(one.lhs), sign[type(one)], self(one.rhs), sign[type(two)], self(two.rhs))
        return self.joined(e, "and")

    def do_Or(self, e):
        return self.joined(e, "or")

    def do_Piecewise(self, e):
        return ["cases", [[self(value), ["word", "otherwise"] if when == True else self(when)] for value, when in e.args]]        # noqa: E712

    def do_Integral(self, e):
        out = []
        for limits in reversed(e.limits):
            out.append(["big", "∫", *([self(limits[2]), self(limits[1])] if len(limits) == 3 else [None, None])])
        return row(*out, self.held(e.function) if e.function.is_Add else self(e.function), *[part for limits in e.limits for part in (" d", self(limits[0]))])

    def do_Derivative(self, e):
        letter, count = e.variable_count[0]
        d = "d" if count == 1 else ["sup", "d", str(count)]
        below = row("d", self(letter)) if count == 1 else row("d", ["sup", self(letter), str(count)])
        if isinstance(e.expr, s.core.function.AppliedUndef):
            return row(["letter", type(e.expr).__name__], "′" * int(count))
        return row(["frac", d, below], ["paren", self(e.expr)])

    def ranged(self, sign, e):
        letter, low, high = e.limits[0]
        return row(["big", sign, self(high), row(self(letter), "=", self(low))], self.held(e.function))

    def do_Sum(self, e):
        return self.ranged("∑", e)

    def do_Product(self, e):
        return self.ranged("∏", e)

    def do_Limit(self, e):
        body, letter, to, way = e.args
        side = {"+": "⁺", "-": "⁻"}.get(str(way), "") if to.is_finite else ""
        return row(["under", "lim", row(self(letter), "→", self(to), side)], " ", self.held(body))

    def do_Order(self, e):
        return row("O", ["paren", self(e.expr)])


# Working out

def limited(work, seconds=SECONDS):
    """The answer, or None if it takes too long or SymPy can't do it."""
    def late(*_):
        raise Late
    before = signal.signal(signal.SIGALRM, late)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return work()
    except Late:
        return None
    except Problem:
        raise
    except Exception:           # SymPy has dozens of its own kinds
        return None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


def simple(e):
    if e is None or not isinstance(e, s.Basic) or e.is_Matrix:
        return e

    e = real_roots(e)

    def shortest():
        better = s.simplify(e)
        if any(part.base.is_negative for part in better.atoms(s.Pow) if odd_root(part)):               # that's another way to write a number with i
            return e
        if e.free_symbols and e.is_rational_function() and not e.is_polynomial():
            above, below = s.fraction(s.cancel(s.together(e)))
            return min((better, e, s.factor(e), s.expand(above) / s.factor(below)), key=s.count_ops)
        if e.free_symbols and any(part not in e.atoms(s.Pow, type(s.pi)) for part in better.atoms(s.Pow, type(s.pi)) if not part.free_symbols):         # sin x + cos x, not √2·sin(x + π/4)
            return min((s.factor_terms(e), e), key=s.count_ops)
        return min((better, e), key=s.count_ops)
    better = limited(shortest, 3) or e
    return better.replace(lambda part: isinstance(part, s.log) and part.args[0].is_Integer and 1000 < part.args[0] < 10 ** 30 and bool(s.perfect_power(part.args[0])),          # ln 1048576 is 20·ln 2
                          lambda part: s.Mul(*(count * s.log(base) for base, count in [s.perfect_power(part.args[0])])))


def about(e, count=15):
    """As a decimal number, or None if it has letters."""
    if e is None or getattr(e, "free_symbols", True) or not e.is_number or e.has(s.oo, s.zoo, s.nan):
        return None
    found = limited(lambda: real_roots(e).evalf(count + 5, chop=True).evalf(count), 4)
    if found is None or found.has(s.Integral, s.Sum) or not (found.is_Float or found.is_Integer or found.is_Add or found.is_Mul):
        return None
    return found


def is_plain(e):
    """A number with nothing left to work out."""
    return e.is_Integer or e.is_Float or e in (s.oo, -s.oo, s.zoo) or e.has(s.I) and e.count_ops() < 6 and all(part.is_Integer for part in e.as_real_imag())


def ends(e):
    """A fraction such as 3/8, which is a decimal number with an end."""
    return bool(e.is_Rational) and e.q < 10 ** 9 and set(s.factorint(e.q)) <= {2, 5}


def with_bars(area, e, x):
    """∫ 1/x is ln|x|, so that it's also right left of zero."""
    if not e.has(s.log, s.I):
        area = area.replace(s.log, lambda inside: s.log(inside if inside.is_positive or not inside.has(x) else s.Abs(inside)))
    return area


import vatayana_change as change                # noqa: E402  These use what's above
import vatayana_everyday as everyday            # noqa: E402
import vatayana_functions as functions          # noqa: E402
import vatayana_matter as matter                # noqa: E402
import vatayana_shapes as shapes                # noqa: E402
import vatayana_tests as tests                  # noqa: E402


class Work(functions.Functions, units.Units, change.Change, shapes.Shapes, matter.Matter, tests.Tests, everyday.Everyday):
    def __init__(self, text, style=sums.Style(), kept=None):
        self.q, self.shape, self.graph, self.view, self.rules, self.ways, self.values_ = Question(text, style, kept), Shape(style, both=True), None, None, [], [], []

        self.exact, self.last, self.last_text, self.drawn, self.spaces = Shape(style), None, None, [], []
        self.joined = False
        self.shape.typed = self.exact.typed = self.q.typed

    def typed(self, e):
        return self.shape(e) if self.has_decimals() else self.exact(e)

    def has_decimals(self):
        """Whoever types 2.5 wants to read 0.4, not 2/5."""
        typed = [self.q.text, *(self.q.kept.all[name]["is"] for name in self.q.kept.used if name != "ans")]
        return any(re.search(rf"\d{re.escape(self.q.style.point)}\d", text) for text in typed)

    def answer(self):
        """The answer as it can be typed again, for “ans” in the next question."""
        if self.last_text or self.last is None:
            return self.last_text
        for form in (self.last, nearly(self.last, 15)):
            text = flat(self.exact(form))
            try:
                again = limited(lambda: Question("0", self.q.style).read(tidy(text)), 2)              # noqa: B023
            except Problem:                         # x³ (x ≠ 0), or 1000!
                continue
            if again is not None and limited(lambda: again == form or (again - form).is_zero_matrix if getattr(form, "is_Matrix", False) else abs(s.N((again - form).subs({v: s.Rational(7, 5) for v in form.free_symbols | again.free_symbols}))) < 1e-9, 2):     # noqa: B023
                return text
        return None

    def way(self, title, work, *facts):
        """How to get to the card with this title, for whoever wants to know."""
        def shown():
            try:
                return work(self.exact, *facts)
            except Problem:                         # then there are only no steps
                return None
        self.ways.append((title, shown))

    def card(self, title, value, note=None, copy=None):
        box = value if isinstance(value, list) or isinstance(value, str) else self.shape(value)
        return {"title": title, "box": box, "text": copy or flat(box)} | ({"note": note} if note else {})

    def decimal(self, e, only="exact"):
        """The value as a decimal number, and with many more digits for whoever wants them."""
        if e is not None and not is_plain(e) and (found := about(e)) is not None and self.shape(found) != self.shape(e):
            long = about(e, 60) if found.is_Float else None
            yield self.card("As a decimal number", found) | ({"only": only} if only else {}) | (
                {"long": text} if long is not None and long.is_Float and len(text := self.exact.number(long, 60)) > 25 else {})

    def near(self, e):
        """“ = 2.5” or “ ≈ 0.333”, behind the exact value."""
        found = None if is_plain(e) else about(e)
        if found is None or self.shape(found) == self.shape(e):
            return []
        return [["either", row(" = " if ends(e) else "  ≈ ", self.shape(found)), ""]]

    def sign(self, e):
        """= before the exact value, ≈ before a rounded one."""
        return " = " if not e.is_Matrix and is_plain(e) or self.exact(nearly(e)) == self.exact(nearly(e, 25)) else ["either", " = ", " ≈ "]

    def result(self, title, e, **more):
        yield self.card(title, e, **more)
        if isinstance(e, s.Basic):
            self.last = e if self.last is None else self.last
            yield from self.decimal(e)

    def drawings(self):
        if self.spaces:
            yield {"space": self.spaces}
        if self.drawn:
            yield {"graph": self.drawn, "letter": "x"} | ({"joined": True} if self.joined else {}) | ({"view": self.view} if self.view else {})

    def cards(self):
        """All the answers, one after the other."""
        q = self.q
        work = getattr(self, "do_" + q.kind)
        if q.kind in ("derivative", "second", "gradient", "divergence", "curl", "laplacian", "hessian", "jacobian", "integral", "limit", "series", "sum", "product"):
            q.real = True
        some = False
        for card in work():
            some = True
            yield card
        if not some:
            raise Problem("No answer was found for this")

    # Anything at all

    def do_all(self):
        q = self.q
        if found := more.CHANCE.fullmatch(q.text):
            yield from self.chance(found)
            return
        if LOGIC.fullmatch(q.text) or re.search(r"[¬∧∨⇒⇔↔≡]|(?<!-)->|=>.*[a-z]", q.text) and "{" not in q.text:
            yield from self.logic()
            return
        if re.search(r"[{∅]", q.text):
            yield from self.sets()
            return
        if change.is_recurrence(q.text):
            yield from self.recurrence()
            return
        if change.is_differential(q.text):
            yield from self.differential()
            return
        parts = cut(q.text, q.style)
        if re.search(r"[,;\s](?:…|\.\.\.)$", q.text) and len(parts) > 2:
            yield from self.do_sequence()
            return
        if any(re.search(r"[=<>≤≥≠]", part) for part in parts):
            yield from self.do_solve()
            return
        if q.units:
            try:
                yield from list(self.with_units(parts))
                return
            except Problem:
                if q.strong != 1:
                    raise
                q.units = False                 # 2 s + 3 t: letters after all
        if len(parts) > 1 and "[" not in q.text:
            yield from self.do_data()
            return
        if "±" in q.text:
            for sign in "+-":
                yield from self.result("Result", simple(q.read(q.text.replace("±", sign))))
            return
        e = q.read(q.text)
        if e.is_Matrix:
            yield from self.matrix(e)
        elif not e.free_symbols:
            yield from self.value(e)
        else:
            yield from self.formula(e)

    def value(self, e):
        better = simple(e)
        if better.has(s.I) and (parts := limited(lambda: better.as_real_imag(), 3)):
            parts = [simple(part) for part in parts]
            if not any(part.has(s.re, s.im, s.arg) for part in parts):
                better = parts[0] + s.I * parts[1]
        if better.has(s.zoo, s.nan):                                # ln 0, tan 90°
            raise sums.no_answer()
        first = self.has_decimals() and better.is_Rational          # who types 0.1 wants to read 0.3, not 3/10
        if first:
            yield from self.decimal(better, only=None)
        title = "As a fraction" if first and not better.is_Integer else "Result"
        yield self.card(title, self.exact(better) if first else better)
        self.last = better
        if better.is_Rational and "[" not in self.q.text:
            self.way(title, lambda shape: steps.counting(shape, Reader(self.q.text, self.q.style).tree(), better))
        if better.is_Rational and not better.is_Integer:
            whole, rest = divmod(abs(better.p), better.q)
            if whole and better.q < 1000:
                yield self.card("Mixed number", row("−" if better < 0 else "", str(whole), " ", ["frac", str(rest), str(better.q)]))
        if not first:
            yield from self.decimal(better)
        if re.search(r"(?:sin|cos|tan)\s*\(?\s*\d{2,3}(?![\d.,]|\s*[×π÷°*/])", self.q.text, re.I):
            turned = Question(re.sub(r"((?:sin|cos|tan)\s*\(?\s*\d{2,3})(?![\d.,])", r"\1°", self.q.text, flags=re.I), self.q.style)
            yield from self.degrees(simple(turned.read(turned.text)))
        if better.is_Integer:
            yield from self.whole(better)
        elif better.has(s.I):
            size, turn = simple(s.Abs(better)), simple(s.arg(better))
            yield from self.result("Distance from zero", size)
            if not turn.has(s.arg, s.Heaviside):
                yield from self.result("Angle", turn)

    def degrees(self, e):
        yield self.card("If you meant degrees", row(self.shape(e), *self.near(e)), note="Without the sign °, angles are in radians.")

    def whole(self, e, asked=False):
        number = abs(int(e))
        if number < (2 if asked else 10):
            return
        found = limited(lambda: s.factorint(number, limit=10 ** 6), 5) if number < 10 ** 60 else None
        if found is None:
            return
        if any(not s.isprime(p) for p in found):
            found = limited(lambda: s.factorint(number), 5)
        if found is None:
            return
        if found == {number: 1}:
            yield self.card("Prime factors", ["word", "It's a prime number"])
        else:
            yield self.card("Prime factors", self.powers(found))
            count = int(s.divisor_count(number))
            if count <= 40:
                yield self.card("Divisors", ", ".join(map(str, s.divisors(number))))
            else:
                yield self.card("Number of divisors", str(count))

    @staticmethod
    def powers(found):
        out = []
        for p, k in sorted(found.items()):
            out += ["·"] * bool(out) + [str(p) if k == 1 else ["sup", str(p), str(k)]]
        return row(*out)

    def formula(self, e):
        x = self.q.main(e)
        seen = {flat(self.shape(e))}

        def new(title, value):
            if value is not None and not value.has(s.Limit, s.polygamma, s.Subs) and (text := flat(self.shape(value))) not in seen and len(text) < 600:
                seen.add(text)
                yield self.card(title, value)
        yield self.card("You typed", self.typed(e))
        yield from new("Simplified", simple(e))
        parts = limited(lambda: s.factor(e), 3)
        for card in new("Factorised", parts):
            yield card
            if e.is_polynomial():
                self.way("Factorised", steps.factor, e, parts)
        yield from new("Multiplied out", limited(lambda: s.expand(e), 3))
        if e.is_rational_function(x) and not e.is_polynomial(x):
            yield from new("Partial fractions", limited(lambda: s.apart(e, x) if len(e.free_symbols) == 1 else None, 3))
        alone = len(e.free_symbols) == 1
        if len(e.free_symbols) < 3:
            self.graph = e
        if alone:
            yield from self.solved(s.Eq(e, 0, evaluate=False), x, "Zero when")
        real = e.subs({v: s.Symbol(v.name, real=True) for v in e.free_symbols})
        at = s.Symbol(x.name, real=True)
        slope = limited(lambda: s.diff(real, at))
        slope = None if slope is None or slope.has(s.polygamma, s.Subs) else slope
        if slope is not None:
            slope = simple(slope)
            yield self.card("Derivative", self.equal(s.Derivative(real, at), slope))
            self.way("Derivative", steps.derivative, real, at, 1, slope)
            if alone and e.is_polynomial(x) and s.degree(e, x) in range(2, 5):
                yield from self.turns(real, slope, at)
        area = limited(lambda: s.integrate(real, at), 5)
        if area is not None and not area.has(s.Integral):
            yield self.card("Integral", self.equal(s.Integral(real, at), with_bars(area, real, at), constant=True))
            self.way("Integral", steps.integral, real, at, None, with_bars(area, real, at))
        plainer = simple(real)
        if alone and not plainer.is_polynomial(at):
            for end in (s.oo, -s.oo):
                near = about(plainer.subs(at, 1000 if end == s.oo else -1000))
                if near is None or not near.is_real:          # ln x has no value there
                    continue
                found = limited(lambda: limit(real, at, end), 3)
                if found is not None and not found.has(s.Limit, s.AccumBounds):
                    yield self.card("Far away", self.equal(s.Limit(real, at, end), found))
            line = limited(lambda: s.series(plainer, at, 0, 6), 3)
            if line is not None and line.has(s.Order):
                yield self.card("Near zero", line)

    def turns(self, real, slope, at):
        """Highest and lowest points of a curve."""
        places = limited(lambda: s.solve(slope, at), 3) or []
        bend = s.diff(slope, at)
        for title, sign in (("Highest point nearby", -1), ("Lowest point nearby", 1)):
            found = [(p, simple(real.subs(at, p))) for p in places if p.is_real and s.sign(bend.subs(at, p)) == sign]
            for p, height in found[:3]:
                yield self.card(title, row(self.shape(at), " = ", self.shape(p), ",  ", ["word", "height"], " ", self.shape(height)))

    def equal(self, a, b, constant=False):
        return row(self.shape(a), self.sign(b), self.shape(b), *([" + C"] if constant else []))

    # Equations

    def do_solve(self):
        q = self.q
        text = re.sub(r"\band\b", ",", q.text, flags=re.I)
        letters = []
        if found := re.search(r"\bfor\s+([a-z](?:\s*,\s*[a-z])*)\s*$", text, re.I):
            letters, text = cut(found[1], q.style), text[:found.start()]
        parts = [piece for part in cut(self.between(text), q.style) if part for piece in self.chain(part)]
        while len(parts) > 1 and re.fullmatch(r"[a-z]", parts[-1], re.I):
            letters.insert(0, parts.pop())
        if change.is_differential(text):
            yield from self.differential()
            return
        if q.units:
            yield from self.units_solved(parts, letters)
            return
        rules = [q.statement(part) for part in parts]
        there = set().union(*(rule.free_symbols for rule in rules))
        if not there:
            for rule in rules:
                found = limited(lambda: s.simplify(rule))
                if found not in (True, False):
                    raise Problem("No answer was found for this")
                yield self.card("Is it true?", ["word", "Yes" if found else "No"])
            return
        wanted = [q.symbol(letter) for letter in letters]
        if unknown := [letter for letter in wanted if letter not in there]:
            raise Problem("There's no {letter} in it", letter=unknown[0].name)
        yield self.card("You typed", row(*[part for at, rule in enumerate(rules) for part in ([",  "] if at else []) + [self.typed(rule)]]))
        if len(there) == 1 and len(rules) > 1 and sum(isinstance(rule, s.Eq) for rule in rules) == 1:
            yield from self.inside(rules, next(iter(there)))
        elif any(not isinstance(rule, s.Eq) for rule in rules):
            yield from self.unequal(rules, there)
        elif len(rules) == 1:
            order = sorted(there, key=lambda v: ("xyztnuvw".find(v.name) % 99, v.name))
            for letter in wanted or order[:3]:
                if len(wanted or order) == 1:
                    yield from self.solved(rules[0], letter, "Solution")
                else:
                    yield from self.roots(rules[0], [letter], "Solution")
            if len(there) == 1:
                self.graph = rules[0].lhs - rules[0].rhs
            self.rules = rules
        else:
            self.rules = rules
            yield from self.system(rules, wanted or sorted(there, key=lambda v: v.name))

    @staticmethod
    def between(text):
        """sin x = 1/2 for 0 ≤ x ≤ 2π, on [0, 2π] or from 0 to 2π: the bounds after a comma."""
        if not re.search("[=<>≤≥]", text):
            return text
        letter = next(iter(re.findall(r"(?<![a-zA-Zα-ω])[a-zα-ω](?![a-zA-Zα-ω])|(?<=[\d)])[a-zα-ω](?![a-zA-Zα-ω])|(?<=sin|cos|tan)[a-zα-ω](?![a-zα-ω])", re.sub(r"[πe](?![a-z])", " ", text))), "x")
        text = re.sub(r"\s+(?:for|where|with|when|if|on|in)\s+(?=[^=]*(?:[<≤>≥][^=]*[<≤>≥]|∈|\bin\b)[^=]*$)", ", ", text.replace("<=", "≤").replace(">=", "≥"))
        if found := re.search(r"[,;]?\s*(?:\bfor\s+)?(?:([a-zα-ω])\s*(?:∈|in|(?=from))\s*)?(?:\bfrom\s+(\S.*?)\s+to\s+(\S.*)|(?:\b(?:on|over|in)\s+(?:the\s+interval\s+)?)?([\[(])\s*([^\[\](),;]+)[,;]\s*([^\[\](),;]+)([\])]))$", text):
            if found[2] or found[1] or re.search(r"\b(?:on|over|in)\b", found[0]):
                low, high = (found[2], found[3]) if found[2] else (found[5], found[6])
                signs = ("≤", "≤") if found[2] else ("≤" if found[4] == "[" else "<", "≤" if found[7] == "]" else "<")
                return f"{text[:found.start()]}; {low} {signs[0]} {found[1] or letter} {signs[1]} {high}"
        return text

    @staticmethod
    def chain(part):
        """0 ≤ x < 5 is two of them."""
        signs = re.findall("[<>≤≥]", part)
        if len(signs) != 2 or "=" in part.replace("<=", "").replace(">=", "") or (signs[0] in "<≤") != (signs[1] in "<≤"):
            return [part]
        low, _one, middle, _two, high = re.split("([<>≤≥]=?)", part)
        return [f"{low} {signs[0]} {middle}", f"{middle} {signs[1]} {high}"] if low.strip() and middle.strip() and high.strip() else [part]

    def inside(self, rules, x):
        """The solutions between two bounds."""
        real = s.Symbol(x.name, real=True)
        (rule,), others = [one for one in rules if isinstance(one, s.Eq)], [one for one in rules if not isinstance(one, s.Eq)]
        where = limited(lambda: s.reduce_inequalities([one.subs(x, real) for one in others], [real]).as_set(), 6)
        self.values_ = []
        said = list(self.roots(rule, [x], "Solution"))
        if where is None or self.values_ is None or any(value is s.nan for value in self.values_):
            raise Problem("No answer was found for this")
        e, found = rule.lhs - rule.rhs, []
        for value in self.values_:
            if value.has(n):
                if not (where.inf.is_finite and where.sup.is_finite):
                    raise Problem("Write both ends, for example: 0 ≤ x ≤ 2π")
                turn = float(about(value.coeff(n)) or 0)
                start = float(about(value.subs(n, 0)) or 0)
                if not turn:
                    raise Problem("No answer was found for this")
                ends = sorted(((float(end) - start) / turn for end in (where.inf, where.sup)))
                if ends[1] - ends[0] > 200:
                    raise Problem("There are too many")
                found += [simple(value.subs(n, count)) for count in range(int(ends[0]) - 2, int(ends[1]) + 3)]
            else:
                found.append(value)
        good = [value for value in found if value.is_real and where.contains(value) == s.true and limited(lambda: e.subs(x, value).is_finite is not False)]            # noqa: B023
        degrees = "π÷180" in self.q.text
        for value in sorted(set(good), key=lambda v: float(about(v)))[:24]:
            turned = simple(value * 180 / s.pi)
            yield self.card("Solution", (row(self.shape(x), " ≈ ", self.shape(value)) if value.is_Float else self.line(x, value)) if not degrees else row(self.shape(x), " = " if turned.is_Rational else " ≈ ", self.shape(turned if turned.is_Rational else about(turned, 10)), "°"))
        if not good:
            yield self.card("Solution", ["word", "There's no solution"])
        elif any("trying" in card.get("note", "") for card in said):
            yield self.card("Note", ["word", "Found by trying numbers. There may be more."])
        self.graph = e
        self.view = [float(where.inf), float(where.sup)] if where.inf.is_finite and where.sup.is_finite else None

    def solved(self, rule, x, title):
        """The solutions, and the way to them."""
        self.values_, some = [], False
        for card in self.roots(rule, [x], title):
            some = True
            yield card
        if not some and not self.values_ and len(rule.free_symbols) == 1 and limited(lambda: steps.equation(self.exact, rule, x, []), 4):
            yield self.card(title, ["word", "There's no solution"])
        if (values := self.values_) is not None:
            if len(values) == 1 and values[0] is not s.nan and title == "Solution":
                self.last = values[0]
            self.way(title, steps.equation, rule, x, values)
            self.look_at(values)

    def look_at(self, values):
        """The graph shows the places where it's zero, and not much more."""
        places = [float(near) for value in values if (near := about(value)) is not None and near.is_real and abs(near) < 1e6]
        if not places or len(values) > 12:
            return
        low, high = min(places), max(places)
        if max(high, 0) - min(low, 0) <= max(8, 2 * (high - low)):          # with the middle of the axes, if that's near
            low, high = min(low, 0), max(high, 0)
        room = max(1.0, .3 * (high - low))
        self.view = self.view or [low - room, high + room]

    def line(self, letter, value):
        """x = 1/3, and the same as a decimal number."""
        if s.count_ops(value) > LONG and (near := about(value)) is not None:            # nobody can read these
            return row(self.shape(letter), " ≈ ", self.shape(near))
        return row(self.shape(letter), self.sign(value), self.shape(value), *self.near(value))

    def roots(self, rule, letters, title):
        x = letters[0]
        e = rule.lhs - rule.rhs
        expanded = limited(lambda: s.expand(e), 3)
        if expanded == 0:
            self.values_ = None
            yield self.card(title, ["word", "True for every value"])
            return
        note, wait = None, 2 if title == "Zero when" else 6                         # nobody asked for the zeros of a slope
        if e.has(s.sin, s.cos, s.tan, s.sec, s.csc, s.cot) and e.free_symbols == {x}:
            real = s.Symbol(x.name, real=True)
            above, below = s.fraction(s.together(e.subs(x, real)))
            some = False
            for value in self.turning(limited(lambda: s.solveset(above, real, s.S.Reals), wait)):
                if any(fits(e, x, value.subs(n, i)) is False for i in (0, 1, -2)) and below.is_number:              # arcsin(sin x) is never 2
                    continue
                gone = [i for i in range(-3, 4) if below.is_number is False and limited(lambda: s.simplify(below.subs(real, value.subs(n, i)))) == 0]
                if len(gone) < 7:               # otherwise it would always divide by zero there
                    some = True
                    self.values_.append(value)
                    if gone:
                        self.values_ = [s.nan]                  # one of them is missing: that isn't shown step by step
                    yield self.card(title, row(self.shape(x), " = ", self.shape(value)), note=None if not value.has(n) else "n is any whole number" if not gone else
                                    "n is any whole number except 0" if gone == [0] else "n is any whole number, unless something is divided by zero")
            if some:
                return
            note = "There may be more."
        top = s.fraction(s.together(e))[0]
        poly = limited(lambda: s.Poly(top, x), 2) if top.is_polynomial(x) else None
        real = s.Symbol(x.name, real=True)
        mixed = e.free_symbols == {x} and e.has(s.Function) and e.subs({part: 1 for part in e.atoms(s.Function)}).has(x)            # x = cos x hardly ever has a formula
        answers = limited(lambda: [a for a in s.solve(e.subs(x, real), real)] if e.has(s.Abs) and e.free_symbols == {x} else solve(e, x), 1.5 if mixed else wait)
        if answers and any(a.has(s.RootOf) for a in answers if isinstance(a, s.Basic)):
            answers = None
        below = s.fraction(s.together(e))[1]
        if below.has(x):                        # there, it would divide by zero
            def gone(a):
                there = below.subs(x, a.subs(real, x))
                near = about(there)
                return abs(near) < 1e-12 if near is not None else limited(lambda: s.simplify(there), 2) == 0
            answers = [a for a in answers if not gone(a)] if answers else answers
            for value in list(s.roots(poly)) if poly is not None and e.free_symbols == {x} else []:
                if gone(value):
                    poly = s.Poly(s.quo(poly, s.Poly((x - value) ** s.roots(poly)[value], x)), x)
        if poly is not None and poly.degree() > 0 and e.free_symbols == {x} and (not answers or len(answers) > 8 or any(s.count_ops(a) > LONG for a in answers) or poly.degree() > 4):
            if poly.degree() > 40:
                return
            near = limited(lambda: poly.sqf_part().nroots(n=15, maxsteps=200))             # each one only once
            if near and title == "Zero when" and any(value.is_real for value in near):
                near = [value for value in near if value.is_real]
            if near:
                exact = {about(a): a for a in answers or [] if s.count_ops(a) <= LONG}
                for at, value in enumerate(near[:12]):
                    self.values_.append(value)
                    match = next((a for k, a in exact.items() if k is not None and abs(k - value) < 1e-10), None)
                    yield self.card(title, self.line(x, match) if match is not None else row(self.shape(x), " ≈ ", self.shape(value.evalf(12))), note="There are more." if at == 11 < len(near) - 1 else None)
                return
        if answers and (poly is None or len(e.free_symbols) > 1) and any(not a.has(s.I) for a in answers):          # sinh x is also zero at iπ, but nobody asked
            answers = [a for a in answers if not a.has(s.I)]
        if answers and poly is None and e.free_symbols == {x}:
            answers = self.all_of(e, x, answers)
        if title == "Zero when" and answers and any(not a.has(s.I) for a in answers):          # on the curve that's drawn
            answers = [a for a in answers if not a.has(s.I)]
        if answers and poly is None and len(answers) > 2 and all(a.has(s.I) for a in answers) and None not in [about(a) for a in answers]:              # e^x = −2: endlessly many, and none on the number line
            answers, note = sorted(answers, key=lambda a: abs(s.im(about(a))))[:2], "There are more."
        if answers:
            for at, value in enumerate(answers[:12]):
                value = simple(value)
                self.values_.append(value)
                yield self.card(title, row(self.shape(x), " ≈ ", self.shape(value)) if value.is_Float else self.line(x, value),
                                note="Found by trying numbers. There may be more." if value.is_Float and poly is None and not self.has_decimals() else "There are more." if at == 11 < len(answers) - 1 else note)
            return
        if e.free_symbols == {x} and not (poly is not None and below.has(x)):
            near = self.search(e, x)
            self.values_ += near
            for value in near:
                yield self.card(title, row(self.shape(x), " ≈ ", self.shape(value)), note="Found by trying numbers. There may be more.")
            if near:
                return
        if answers is not None and (poly is not None or not e.has(s.Function)):
            yield self.card(title, ["word", "There's no solution"])

    def all_of(self, e, x, answers):
        """The exact answers that are right, and those that were only found by trying numbers."""
        good = [answer for answer in answers if fits(e, x, answer) is not False]
        found = self.search(e, x)
        same = lambda a, b: (near := about(a)) is not None and near.is_real and abs(near - b) < 1e-6 * max(1, abs(b))           # noqa: E731
        exact = [a for a in good if not a.has(s.LambertW)]                          # nobody knows W
        out = exact + [b for b in found if not any(same(a, b) for a in exact)] + [about(a, 11) for a in good if a not in exact and not any(same(a, b) for b in found) and about(a) is not None]
        return sorted(out, key=lambda a: float(about(a))) if all(about(a) is not None and about(a).is_real for a in out) else out

    @staticmethod
    def turning(found):
        """sin x = 1/2 has endlessly many answers: π/6 + 2πn, for every whole number n."""
        if found is None:
            return []
        out = []
        for part in found.args if isinstance(found, s.Union) else [found]:
            if isinstance(part, s.FiniteSet):
                out += list(part)
            elif isinstance(part, s.ImageSet) and len(part.lamda.variables) == 1 and part.base_sets == (s.S.Integers,):
                out.append(s.expand(part.lamda.expr.subs(part.lamda.variables[0], n)))
            else:
                return []
        for a in list(out):                     # 2πn and 2πn + π are the same as πn
            for b in list(out):
                turn = a.coeff(n)
                if a in out and b in out and turn and turn == b.coeff(n) and s.simplify(b - a - turn / 2) == 0:
                    out.remove(a)
                    out.remove(b)
                    out.append(a - turn * n / 2)
        return sorted(out, key=lambda v: float(v.subs(n, 0)))[:8]

    @staticmethod
    def search(e, x):
        """Where the curve crosses zero, between −100 and 100."""
        quick = limited(lambda: for_numbers(e, x), 2)
        if not quick:
            return []

        def y(at):
            try:
                return float(quick(at))
            except (ArithmeticError, ValueError, TypeError):
                return None
        found, before = [], (None, None)
        for step in range(-2000, 2001):
            at = step / 20 + .00137
            now = y(at)
            if now is not None and before[1] is not None and (now < 0) != (before[1] < 0):
                low, high = before[0], at
                for _ in range(80):
                    middle = (low + high) / 2
                    value = y(middle)
                    if value is None:
                        break
                    if (value < 0) == (before[1] < 0):
                        low = middle
                    else:
                        high = middle
                if (value := y(low)) is not None and abs(value) < 1e-6 * max(1, abs(low)):          # not where it jumps
                    found.append(s.Float(round(low, 10), 11))
            before = (at, now)
        return sorted(sorted(found, key=abs)[:8])

    @staticmethod
    def where(rule, x):
        """Where a rule with cube roots is true: looked at between the places where both sides are the same."""
        gap = rule.lhs - rule.rhs
        torn = [at for part in gap.atoms(s.Pow) if part.exp.is_negative for at in functions.zeros(part.base, x) or []]
        same = functions.zeros(gap, x)
        if same is None or functions.Functions.domain(gap, x) not in (s.S.Reals, s.S.Reals - s.FiniteSet(*torn)):
            raise Problem("No answer was found for this")
        ends, out = sorted({*same, *torn}, key=about), s.S.EmptySet
        for low, high in zip([-s.oo, *ends], [*ends, s.oo]):
            at = (low + high) / 2 if (low + high).is_finite else high - 1 if high.is_finite else low + 1 if low.is_finite else s.Integer(0)
            value = about(gap.subs(x, at))
            if value is not None and (value > 0) == isinstance(rule, (s.Gt, s.Ge)):
                out |= s.Interval.open(low, high)
        return out | s.FiniteSet(*(at for at in same if at not in torn)) if isinstance(rule, (s.Le, s.Ge)) else out

    def unequal(self, rules, there):
        if len(there) != 1:
            raise Problem("This only works with one letter")
        real = s.Symbol(next(iter(there)).name, real=True)
        if len(rules) == 1 and isinstance(rules[0], s.Ne):
            places = limited(lambda: s.solve(rules[0].lhs.subs(next(iter(there)), real) - rules[0].rhs.subs(next(iter(there)), real), real), 8)
            if places is not None:
                yield self.card("Solution", row(*[part for at, value in enumerate(places) for part in [" ", ["word", "and"], " "] * bool(at) + [self.shape(real), " ≠ ", self.shape(value)]])
                                if places else ["word", "True for every value"])
            return
        rules = [rule.subs(next(iter(there)), real) for rule in rules]
        if any(odd_bases(rule) for rule in rules):
            found = s.And(*(self.where(rule, real).as_relational(real) for rule in rules))
        else:
            found = limited(lambda: s.reduce_inequalities(rules, [real]), 8)
        if found is None:
            return
        # Everything is less than ∞: nobody needs to hear that.
        found = found.replace(lambda a: isinstance(a, s.core.relational.Relational) and a.has(s.oo, -s.oo), lambda _a: s.true)
        yield self.card("Solution", ["word", "True for every value"] if found == True else ["word", "There's no solution"] if found == False else found)         # noqa: E712

    def system(self, rules, letters):
        found = limited(lambda: s.solve(rules, letters, dict=True), 10)
        if found is None:
            return
        if not found:
            yield self.card("Solution", ["word", "There's no solution"])
            self.way("Solution", steps.system, rules, letters, found)
            return
        for answer in found[:8]:
            out = []
            for letter in letters:
                if letter in answer:
                    out += [",   "] * bool(out) + [self.line(letter, simple(answer[letter]))]
            yield self.card("Solution", row(*out), note="The other letters can be anything." if len(answer) < len(letters) else None)
        if len(found) < 9 and all(isinstance(rule, s.Eq) for rule in rules):
            self.way("Solution", steps.system, rules, letters, found)

    # What was asked for by name

    def one(self):
        """The formula, and what follows it after commas."""
        first, *rest = cut(self.q.text, self.q.style)
        return first, rest

    def about_letter(self, text):
        """… with respect to y"""
        if found := re.search(r"\s+(?:with respect to|wrt)\s+([a-z])\s*$", text, re.I):
            return text[:found.start()], self.q.symbol(found[1])
        return text, None

    def do_simplify(self):
        yield from self.result("Simplified", simple(self.q.read(self.q.text)))

    def do_expand(self):
        yield self.card("Multiplied out", limited(lambda: s.expand(self.q.read(self.q.text), trig=False)))

    def do_parts(self):
        e = self.q.read(self.q.text)
        if (found := limited(lambda: s.apart(e, self.q.main(e)))) is not None:
            yield self.card("Partial fractions", found)

    def do_factor(self):
        e = self.q.read(self.q.text)
        if e.is_Integer:
            yield from self.whole(e, asked=True)
        elif (found := limited(lambda: s.factor(e))) is not None:
            yield self.card("Factorised", found)
            if e.is_polynomial():
                self.way("Factorised", steps.factor, e, found)

    def do_square(self):
        """complete the square x² + 6x + 2"""
        e = self.q.read(self.q.text)
        found = limited(lambda: steps.square(self.exact, e, self.q.main(e)))
        if found:
            yield self.card("Completed square", found[1])
            self.way("Completed square", lambda _shape: found[0])
            self.graph = e

    def do_division(self):
        """divide x³ − 1 by x − 1"""
        text = self.q.text
        found = re.fullmatch(r"(.+?)\s+(?:by|into)\s+(.+)", text, re.I) or re.fullmatch(r"\((.+)\)\s*[÷/]\s*\((.+)\)", text)
        parts = found.groups() if found else cut(text, self.q.style)
        if len(parts) != 2:
            raise Problem("Write it like this: divide x³ − 1 by x − 1", unfinished=True)
        above, below = map(self.q.read, parts)
        if below == 0:
            raise sums.by_zero()
        if not (above.free_symbols | below.free_symbols):
            yield from self.result("Result", simple(above / below))
            if above.is_Integer and below.is_Integer:
                yield self.card("What's left", str(above - below * s.floor(above / below)))
            return
        x = self.q.main(above + below)
        if not (above.is_polynomial(x) and below.is_polynomial(x)):
            raise sums.no_answer()
        whole, rest = s.div(above, below, x)
        yield self.card("Result", whole)
        yield self.card("What's left", rest)
        self.way("Result", lambda shape: steps.division(shape, above, below, x)[0])

    def do_prime(self):
        e = self.q.read(self.q.text)
        if not e.is_Integer:
            raise Problem("This only works with whole numbers")
        found = limited(lambda: s.isprime(int(e)))
        if found is not None:
            yield self.card("Prime number?", ["word", "Yes" if found else "No"])
        if not found:
            yield from self.whole(e, asked=True)

    def do_second(self):
        yield from self.do_derivative(2)

    def do_derivative(self, count=1):
        if self.q.by:
            e = self.q.read(self.q.text)
            by = [(self.q.symbol(letter), times) for letter, times in self.q.by]
            if len(by) > 1:
                if (found := limited(lambda: s.diff(e, *by))) is not None:
                    yield self.card("Derivative", simple(found))
                return
            self.q.text = f"({self.q.text}), {by[0][0].name}, {by[0][1]}"
        text, letter = self.about_letter(self.q.text)
        self.q.text = text
        first, rest = self.one()
        e = self.q.read(first)
        if rest and rest[0].isdigit():
            rest.insert(0, self.q.main(e).name)
        x = letter or (self.q.symbol(rest[0]) if rest else self.q.main(e))
        if len(rest) > 1:
            if not re.fullmatch(r"\d", rest[1]) or rest[1] == "0":
                raise Problem("Up to the ninth derivative")
            count = int(rest[1])
        found = limited(lambda: s.diff(e, x, count))
        if found is not None:
            better = simple(found)
            yield self.card("Derivative", self.equal(s.Derivative(e, (x, count)), better))
            self.last = better
            self.way("Derivative", steps.derivative, e, x, count, better)
            if len(e.free_symbols) < 3:
                self.graph = better
            if e.free_symbols == {x}:
                if better.free_symbols:
                    yield from self.solved(s.Eq(better.subs(x, s.Symbol(x.name)), 0, evaluate=False), s.Symbol(x.name), "Zero when")

    def do_integral(self):
        q = self.q
        text, letter = self.about_letter(q.text)
        ends = None
        if found := re.search(r"(?:\s+from\s+|[,;]\s*)([^,;]+?)\s*(?:\s+to\s+|\.\.\.?|…)\s*([^,;]+)$", text, re.I):
            text, ends = text[:found.start()], [found[1], found[2]]
        text, other = self.about_letter(text)
        letter = letter or other
        if found := re.search(r"\s*\bd([a-z])\s*$|(?<=[\d)\s])d([a-z])\s*$", text, re.I):
            letter, text = letter or q.symbol(found[1] or found[2]), text[:found.start()]
        q.text = text or "1"
        first, rest = self.one()
        e = q.read(first)
        if len(rest) in (1, 3):
            letter = q.symbol(rest.pop(0))
        ends = ends or (rest if len(rest) == 2 else None)
        x = letter or q.main(e)
        if not ends:
            found = limited(lambda: s.integrate(e, x), 15)
            if found is None or found.has(s.Integral):
                raise Problem("This integral has no formula that could be found. Add “from 0 to 1” for a number.")
            better = with_bars(s.expand(found) if e.is_polynomial(x) else simple(found), e, x)
            yield self.card("Integral", self.equal(s.Integral(e, x), better, constant=True))
            self.last = better
            self.way("Integral", steps.integral, e, x, None, better)
            if e.free_symbols == {x}:
                self.graph = e
            return
        low, high = q.read(ends[0]), q.read(ends[1])
        whole = s.Integral(e, (x, low, high))
        found = limited(lambda: integral(e, x, low, high), 12)
        if found is not None and not found.has(s.Integral, s.nan):
            better = simple(found)
            yield self.card("Integral", self.equal(whole, better))
            self.last = better
            if better in (s.oo, -s.oo):
                return
            yield from self.decimal(better)
            self.way("Integral", steps.integral, e, x, (low, high), better)
        elif (near := limited(lambda: whole.evalf(12), 8)) is not None and near.is_Float:
            yield self.card("Integral", row(self.shape(whole), " ≈ ", self.shape(near)))
        if e.free_symbols == {x}:
            self.graph = e

    def do_limit(self):
        q, way = self.q, "+-"
        text = q.text
        if found := re.search(r"\s+from\s+(?:the\s+)?(left|right|below|above)\s*$", text, re.I):
            text, way = text[:found.start()], "-" if found[1].lower() in ("left", "below") else "+"
        if found := re.search(r"(?:->|→|goes to|approaches)\s*-?[\w.]+([+\-⁺⁻])(?=\s|,|$)", text, re.I):            # x→0+
            text, way = text[:found.end() - 1] + text[found.end():], "+" if found[1] in "+⁺" else "-"
        arrow = r"([a-z])\s*(?:->|→|goes to|approaches)\s*"
        if found := re.search(rf"[\s,;]+(?:as\s+|for\s+)?{arrow}(.+)$", text, re.I):
            text, letter, to = text[:found.start()], found[1], found[2]
        elif found := re.match(rf"(?:as\s+)?{arrow}(infinity|-\s*infinity|-?[\w.]+)(?:\s+of|,)?\s+(.+)$", text, re.I):
            letter, to, text = found.groups()
        else:
            text, *rest = cut(text, q.style)
            if len(rest) != 2:
                raise Problem("Say where it goes, for example: limit sin(x)/x, x→0", unfinished=True)
            letter, to = rest
        e, x, to = q.read(text), q.symbol(letter), q.read(to)
        found = limited(lambda: limit(e, x, to, way if to not in (s.oo, -s.oo) else "-"), 8)
        if found is not None and not found.has(s.Limit) and found is not s.zoo:
            if found.has(s.AccumBounds):
                yield self.card("Limit", ["word", "There's no limit: it keeps going up and down"])
            else:
                yield self.card("Limit", self.equal(s.Limit(e, x, to, way), found))
                self.last = found
                yield from self.decimal(found)
                self.way("Limit", steps.limit, e, x, to, way, found)
        elif way == "+-":
            for title, side in (("From the left", "-"), ("From the right", "+")):
                if (part := limited(lambda: limit(e, x, to, side), 5)) is not None and not part.has(s.Limit):
                    yield self.card(title, part)
        if e.free_symbols == {x}:
            self.graph = e

    def do_series(self):
        q = self.q
        text, at = q.text, None
        if found := re.search(r"\s+(?:at|around|near)\s+([a-z])\s*=\s*(.+)$", text, re.I):
            text, at = text[:found.start()], found
        q.text = text
        first, rest = self.one()
        e = q.read(first)
        x = q.symbol(at[1]) if at else q.symbol(rest[0]) if rest else q.main(e)
        where = q.read(at[2]) if at else q.read(rest[1]) if len(rest) > 1 else s.Integer(0)
        count = int(rest[2]) if len(rest) > 2 and re.fullmatch(r"\d\d?", rest[2]) else 6
        step = s.Symbol("h") if where != 0 else x
        e = beside(e, x, where)
        found = limited(lambda: s.series(e.subs(x, where + step) if where != 0 else e, step, 0, min(count, 20)), 10)
        if found is not None:
            box = self.shape(found)
            if where != 0:                          # in powers of x − 1

                def put(part):
                    return ["paren", self.shape(x - where)] if part == ["letter", "h"] else [put(one) for one in part] if isinstance(part, list) else part
                box = put(box)
            yield self.card("Series", box)

    def do_sum(self):
        yield from self.many(s.Sum, "Sum")

    def do_product(self):
        yield from self.many(s.Product, "Product")

    def many(self, kind, title):
        q = self.q
        text = q.text
        if found := re.search(r"[\s,;]+(?:for\s+|from\s+)?([a-z])\s*(?:=|from)\s*(.+?)\s*(?:to|\.\.\.?|…)\s*(.+)$", text, re.I):
            text, letter, low, high = text[:found.start()], *found.groups()
        else:
            text, *rest = cut(text, q.style)
            if len(rest) != 3 or not re.fullmatch(r"[a-zα-ω]", rest[0], re.I):
                if title == "Sum" and rest or title == "Sum" and " " in text.strip():
                    yield from self.do_data()
                    return
                raise Problem("Say from where to where, for example: sum 1/n² for n from 1 to ∞", unfinished=True)
            letter, low, high = rest
        letter = q.symbol(letter)
        k = s.Symbol(letter.name, integer=True)
        e, low, high = q.read(text).subs(letter, k), q.read(low), q.read(high)
        whole = kind(e, (k, low, high))
        found = limited(lambda: whole.doit(), 12)
        if found is not None and not found.has(s.Sum, s.Product):
            found = simple(found)
            yield self.card(title, self.equal(whole, found))
            self.last = found
            yield from self.decimal(found)
        elif (near := limited(lambda: whole.evalf(12), 8)) is not None and near.is_Float:
            yield self.card(title, row(self.shape(whole), " ≈ ", self.shape(near)))

    # More than one letter

    def fields(self):
        """The letters of a formula, or of a list of formulas, in their order."""
        e = self.q.read(self.q.text)
        letters = sorted(e.free_symbols, key=lambda v: ("xyztuvw".find(v.name) % 99, v.name))
        if not letters:
            raise Problem("There's no letter in it")
        return e, letters

    def field(self):
        e, letters = self.fields()
        more.vector(e)
        known = [s.Symbol(c, real=True) for c in "xyz"[:len(e)]]
        if len(e) not in (2, 3):
            raise Problem("This needs vectors with three values")
        return e, known

    def do_gradient(self):
        e, letters = self.fields()
        if e.is_Matrix:
            raise Problem("This needs one formula, such as x² + y²")
        yield self.card("Gradient", s.Matrix([simple(s.diff(e, v)) for v in letters]))
        flatly = limited(lambda: s.solve([s.diff(e, v) for v in letters], letters, dict=True), 5)
        for answer in (flatly or [])[:6]:
            if len(answer) == len(letters):
                yield self.card("Level at", row(*[part for at, v in enumerate(letters) for part in ([",   "] * bool(at) + [self.line(v, simple(answer[v]))])]))

    def do_divergence(self):
        e, letters = self.field()
        yield self.card("Divergence", simple(sum(s.diff(a, v) for a, v in zip(e, letters))))

    def do_curl(self):
        e, _letters = self.field()
        x, y, z = (s.Symbol(c, real=True) for c in "xyz")
        a, b, c = (*e, s.Integer(0))[:3]
        yield self.card("Curl", s.Matrix([s.diff(c, y) - s.diff(b, z), s.diff(a, z) - s.diff(c, x), s.diff(b, x) - s.diff(a, y)]).applyfunc(simple))

    def do_laplacian(self):
        e, letters = self.fields()
        yield self.card("Laplacian", simple(sum(s.diff(e, v, 2) for v in letters)))

    def do_hessian(self):
        e, letters = self.fields()
        found = s.hessian(e, letters).applyfunc(simple)
        yield self.card("Hessian matrix", found)
        yield from self.result("Determinant", simple(found.det()))

    def do_jacobian(self):
        e, letters = self.fields()
        found = more.vector(e).reshape(len(e), 1).jacobian(letters).applyfunc(simple)
        yield self.card("Jacobian matrix", found)
        if found.rows == found.cols:
            yield from self.result("Determinant", simple(found.det()))

    def do_manyfold(self):
        """∬ x y dx dy, x=0…1, y=0…2"""
        q = self.q
        first, *rest = cut(q.text, q.style)
        letters = []
        while found := re.search(r"\s*(?<![a-z])d([a-z])\s*$|(?<=[\d)\s])d([a-z])\s*$", first, re.I):
            letters.insert(0, found[1] or found[2])
            first = first[:found.start()]
        ends = {}
        for part in rest:
            if not (found := re.fullmatch(r"([a-z])\s*(?:=|from)\s*(.+?)\s*(?:to|\.\.\.?|…)\s*(.+)", part, re.I)):
                raise Problem("Say from where to where, for example: ∬ x y dx dy, x=0…1, y=0…2", unfinished=True)
            ends[found[1].lower()] = found[2], found[3]
        letters = letters or list(ends)
        if not letters or set(letters) != set(ends):
            raise Problem("Say from where to where, for example: ∬ x y dx dy, x=0…1, y=0…2", unfinished=True)
        q.real = True
        whole = s.Integral(q.read(first or "1"), *[(q.symbol(v), q.read(ends[v][0]), q.read(ends[v][1])) for v in letters])
        found = limited(lambda: whole.doit(), 15)
        if found is not None and not found.has(s.Integral, s.nan):
            found = simple(found)
            yield self.card("Integral", self.equal(whole, found))
            yield from self.decimal(found)
        elif not whole.free_symbols and (near := limited(lambda: whole.evalf(8), 15)) is not None and near.is_Float:
            yield self.card("Integral", row(self.shape(whole), " ≈ ", self.shape(near)))

    def do_laplace(self):
        if self.q.text.startswith("⁻¹"):
            self.q.text = self.q.text[2:].strip()
            yield from self.do_unlaplace()
            return
        self.q.real = True
        e, t, to = self.q.read(self.q.text), s.Symbol("t", positive=True), s.Symbol("s", positive=True)
        letter = s.Symbol("t", real=True) if s.Symbol("t", real=True) in e.free_symbols else self.q.main(e)
        found = limited(lambda: s.laplace_transform(e.subs(letter, t), t, to, noconds=True), 12)
        if found is not None and not found.has(s.LaplaceTransform):
            yield self.card("Laplace transform", simple(found))

    def do_unlaplace(self):
        e, t, to = self.q.read(self.q.text), s.Symbol("t", positive=True), s.Symbol("s", positive=True)
        letter = s.Symbol("s") if s.Symbol("s") in e.free_symbols else self.q.main(e)
        found = limited(lambda: s.inverse_laplace_transform(e.subs(letter, to), to, t, noconds=True), 12)
        if found is not None and not found.has(s.InverseLaplaceTransform):
            yield self.card("Inverse Laplace transform", simple(found.subs(s.Heaviside(t), 1)))

    # Chances: P(X ≤ 70), X ~ N(60, 10)

    def chance(self, found):
        q = self.q
        facts = [q.read(part) for part in cut(found["facts"], q.style)]
        x = more.Chance(found["name"].replace("^2", "²"), facts)
        what = found["what"].replace("<=", "≤").replace(">=", "≥")
        parts = [part.strip() for part in re.split(r"([=<>≤≥])", what)]
        places = [at for at, part in enumerate(parts) if part.upper() == "X"]
        if len(places) != 1 or len(parts) not in (3, 5) or len(parts) == 5 and places != [2]:
            raise Problem("Write it like this: P(X ≤ 70), X ~ N(60, 10)", unfinished=True)
        if found["share"]:                      # P(X < a) = 0.95: which a?
            share = q.read(found["share"])
            if len(parts) != 3 or places != [0] or parts[1] == "=" or not share.is_real:
                raise Problem("Write it like this: P(X ≤ 70), X ~ N(60, 10)", unfinished=True)
            share = more.mpmath.mpf(str(s.N(share, 18)))
            name = parts[2] if re.fullmatch(r"[a-z]", parts[2]) else "a"
            yield self.card("Solution", row(["letter", name], " ≈ ", self.shape(x.border(share if parts[1] in "<≤" else 1 - share))))
            return
        turn = {"<": ">", ">": "<", "≤": "≥", "≥": "≤", "=": "="}

        def side(sign, border):
            """The part of everything where X is on that side."""
            at = q.read(border)
            if not (at.is_real or at in (s.oo, -s.oo)):
                raise sums.no_answer()
            one = more.mpmath.mpf(str(s.N(x.exactly(at), 20))) if x.steps and at.is_Integer else 0
            if sign == "=":
                return one, x.exactly(at)
            below = x.below(at)
            return {"≤": below, "<": below - one, ">": x.above(at), "≥": x.above(at) + one}[sign], None
        exact = None
        if len(parts) == 3:
            sign, border = (parts[1], parts[2]) if places == [0] else (turn[parts[1]], parts[0])
            share, exact = side(sign, border)
        else:
            if parts[1] not in "<≤" or parts[3] not in "<≤":
                raise Problem("Write it like this: P(X ≤ 70), X ~ N(60, 10)", unfinished=True)
            share = max(0, side(parts[3], parts[4])[0] - side({"<": "≤", "≤": "<"}[parts[1]], parts[0])[0])
        near = s.Float(str(share), 12) if share else s.Integer(0)
        if exact is not None and exact.is_Rational and exact.q < 10 ** 12 and exact not in (0, 1):
            yield self.card("Probability", row(self.shape(exact), *self.near(exact)))
        else:
            yield self.card("Probability", near)
        yield self.card("In per cent", row(self.shape(s.Float(str(s.N(near * 100, 12)), 6)) if near else "0", "%"))
        centre, spread = x.centre()
        if centre is not None:
            yield self.card("Average", row(self.shape(simple(centre)), *self.near(simple(centre))))
        if spread is not None:
            yield self.card("Standard deviation", row(self.shape(simple(spread)), *self.near(simple(spread))))
        self.graph = x.curve(s.Symbol("x"))
        if spread is not None:
            self.view = [float(centre - 4 * spread), float(centre + 4 * spread)]

    # Sets, and true or false

    def sets(self):
        q = self.q
        found = more.Sets(q.text, q.read, lambda text: cut(text, q.style)).answer()
        if isinstance(found, bool):
            yield self.card("Is it true?", ["word", "Yes" if found else "No"])
            return
        yield self.card("Result", row("{", self.shape(found), "}") if found else "∅")
        yield self.card("How many", str(len(found)))

    def logic(self):
        found = more.Logic(self.q.text)
        rows = list(found.rows())
        yield self.card("You typed", str(found))
        if len({true for _there, true in rows}) == 1:
            yield self.card("Result", ["word", "Always true" if rows[0][1] else "Never true"])
        elif (short := limited(found.shortest, 5)) and short != str(found):
            yield self.card("Simplified", short)
        yield self.card("Truth table", ["table", [[*found.letters, str(found)], *[[str(int(v)) for v in there.values()] + [str(int(true))] for there, true in rows]]], note="1 means true, 0 means false")

    # Two lists, and guesses from samples

    def lists(self, least):
        """[1, 2, 3], [4, 5, 6]"""
        made = [self.q.read(part) for part in cut(self.q.text.strip(), self.q.style)]
        lists = [a for a in made if a.is_Matrix]
        for a in lists:
            more.values([more.vector(a)])
        if len(lists) < least:
            raise Problem("Write two lists like this: [1, 2, 3], [2, 4, 7]", unfinished=True)
        return lists, [a for a in made if not a.is_Matrix]

    def do_fit(self):
        (a, b, *_), _rest = self.lists(2)
        x = s.Symbol("x")
        if (spread := more.variance(a)) == 0:
            raise sums.no_answer()
        slope = simple(more.covariance(a, b) / spread)
        start = simple(more.mean(b) - slope * more.mean(a))
        line = slope * x + start
        yield self.card("Line of best fit", row(["letter", "y"], " = ", self.shape(line)))
        self.way("Line of best fit", steps.best_line, list(a), list(b), line)
        if any(not v.is_Integer for v in (slope, start)):
            yield self.card("As a decimal number", row(["letter", "y"], " ≈ ", self.shape(s.Float(s.N(slope, 8), 8) * x + s.Float(s.N(start, 8), 8))))
        if more.variance(b) != 0:
            r = simple(more.correlation(a, b))
            yield self.card("Correlation", row(["letter", "r"], " = ", self.shape(r), *self.near(r)))
            yield self.card("How much the line explains", row(["sup", ["letter", "r"], "2"], " = ", self.shape(simple(r ** 2)), *self.near(simple(r ** 2))))
        self.graph = line
        self.view = [float(min(a)), float(max(a))]

    def do_polar(self):
        z = self.q.read(self.q.text)
        size, turn = simple(s.Abs(z)), simple(s.arg(z))
        if z.free_symbols or turn.has(s.arg) or size == 0:
            raise sums.no_answer()
        yield self.card("Polar form", row(self.shape.held(size), "·", ["sup", "e", self.shape(turn * s.I)] if turn else "1"))
        yield from self.result("Distance from zero", size)
        yield from self.result("Angle", turn)
        yield self.card("Angle in degrees", row(self.shape(s.nsimplify(simple(turn * 180 / s.pi)) if simple(turn / s.pi).is_Rational else about(turn * 180 / s.pi, 10)), "°"))

    # Matrices

    def do_characteristic(self):
        e = self.square()
        yield self.card("Characteristic polynomial", simple(e.charpoly(s.Symbol("λ")).as_expr()))
        yield from self.values(e)

    def do_diagonal(self):
        e = self.square()
        found = limited(lambda: e.diagonalize() if e.is_diagonalizable() else False, 8)
        if found is False:
            raise Problem("This matrix can't be made diagonal")
        if found:
            yield from self.pieces("P·D·P⁻¹", P=found[0], D=found[1])

    def pieces(self, title, **parts):
        yield self.card("Taken apart", title)
        for name, part in parts.items():
            yield self.card(name, part.applyfunc(simple))

    def do_lu(self):
        lower, upper, swaps = self.given().LUdecomposition()
        yield from self.pieces("P·L·U" if swaps else "L·U", **({"P": s.eye(lower.rows).permuteBkwd(swaps)} if swaps else {}), L=lower, U=upper)

    def do_qr(self):
        found = limited(lambda: self.given().QRdecomposition(), 8)
        if found:
            yield from self.pieces("Q·R", Q=found[0], R=found[1])

    def do_svd(self):
        e = self.given()
        for value in limited(lambda: e.singular_values(), 8) or []:
            yield self.card("Singular value", row(self.shape(simple(value)), *self.near(simple(value))) if s.count_ops(value) <= LONG else about(value) or value)

    def given(self):
        e = self.q.read(self.q.text)
        if not e.is_Matrix:
            raise Problem("Write a matrix like this: [[1, 2], [3, 4]]")
        return e

    def square(self):
        e = self.given()
        if e.rows != e.cols:
            raise Problem("This needs as many rows as columns")
        return e

    def matrix(self, e):
        self.last = e
        yield self.card("Result", e)
        if e.rows == e.cols and e.rows > 1:
            found = limited(lambda: s.simplify(e.det()))
            if found is not None:
                yield from self.result("Determinant", found)
                self.way("Determinant", steps.determinant, e, found)
                if found != 0:
                    yield from self.backwards(e)
            yield from self.values(e)
        if e.rows > 1 and e.cols > 1:
            yield self.card("Rank", str(e.rank()))
            yield self.card("Row-reduced", e.rref()[0])
            self.way("Row-reduced", steps.rows, e, e.rref()[0])
            for v in (limited(lambda: e.nullspace(), 4) or [])[:4]:
                yield self.card("Becomes zero with", v)
        elif max(e.shape) > 1 and not e.free_symbols:
            yield from self.result("Length", simple(e.norm()))
        if e.rows == e.cols > 1:
            yield from self.result("Trace", simple(e.trace()))
        yield self.card("Rows and columns swapped", e.T)

    def backwards(self, e):
        if (found := limited(lambda: e.inv().applyfunc(s.simplify))) is not None:
            self.last = found if self.last is None else self.last
            yield self.card("Inverse", found)
            self.way("Inverse", steps.rows, e.row_join(s.eye(e.rows)), found, e.rows)

    def values(self, e):
        for value, times, vectors in (limited(lambda: e.eigenvects(), 5) or [])[:12]:
            if s.count_ops(value) > LONG:
                yield self.card("Eigenvalue", about(value) or value)
            else:
                yield self.card("Eigenvalue", row(["letter", "λ"], self.sign(simple(value)), self.shape(simple(value)), *([f"  (×{times})"] if times > 1 else []), ",  ", ["word", "vector"], " ",
                                                  *[part for v in vectors for part in (self.shape(v.applyfunc(s.simplify)), " ")]))

    def do_det(self):
        e = self.square()
        found = limited(lambda: s.simplify(e.det()))
        yield from self.result("Determinant", found)
        self.way("Determinant", steps.determinant, e, found)

    def do_inverse(self):
        if "[" not in self.q.text and (e := self.q.read(self.q.text)).__class__ and not e.is_Matrix and e.free_symbols:          # of a function
            yield from self.do_backfunction()
            return
        e = self.square()
        if limited(lambda: s.simplify(e.det())) == 0:
            raise Problem("This matrix has no inverse, because its determinant is 0")
        yield from self.backwards(e)

    def do_eigen(self):
        yield from self.values(self.square())

    def do_rank(self):
        yield self.card("Rank", str(self.given().rank()))

    def do_transpose(self):
        yield self.card("Rows and columns swapped", self.given().T)

    def do_reduce(self):
        e = self.given()
        yield self.card("Row-reduced", e.rref()[0])
        self.way("Row-reduced", steps.rows, e, e.rref()[0])

    # Lists of numbers

    def numbers(self):
        text = re.sub(r"\s*,?\s+and\s+", ", ", self.q.text.strip("[]{} "))
        parts = cut(text, self.q.style)
        if len(parts) == 1:
            parts = text.split()
        values = [self.q.read(part) for part in parts if part]
        if any(not v.is_real for v in values):
            raise Problem("Write numbers with commas between them")
        return values

    def do_data(self):
        values = sorted(self.numbers())
        count = len(values)
        if count < 2:
            raise Problem("Write numbers with commas between them")

        def show(title, value):
            value = simple(value)
            return self.card(title, row(self.shape(value), *self.near(value)))
        total = sum(values)
        mean = total / count
        spread = sum((v - mean) ** 2 for v in values)
        middle = lambda part: part[len(part) // 2] if len(part) % 2 else (part[len(part) // 2 - 1] + part[len(part) // 2]) / 2       # noqa: E731
        yield show("Average", mean)
        yield show("Median", middle(values))
        often = {v: values.count(v) for v in values}
        if max(often.values()) > 1:
            yield self.card("Most frequent", self.shape([v for v, k in often.items() if k == max(often.values())]))
        yield show("Sum", total)
        yield self.card("How many", str(count))
        yield self.card("Lowest and highest", self.shape([values[0], values[-1]]))
        if count > 3:
            yield self.card("Quartiles", self.shape([more.percentile(*values, s.Integer(share)) for share in (25, 50, 75)]))
        yield show("Standard deviation of a sample", s.sqrt(spread / (count - 1)))
        for title, way in zip(("Average", "Median", "Standard deviation of a sample"), limited(lambda: steps.spread(self.exact, values)) or []):
            self.way(title, lambda _shape, way=way: way)
        yield show("Standard deviation of everything", s.sqrt(spread / count))
        yield show("Variance of a sample", spread / (count - 1))

    def together(self, work, title):
        values = self.numbers()
        if len(values) < 2 or any(not v.is_Integer for v in values):
            raise Problem("Write two or more whole numbers, with commas between them")
        yield self.card(title, work(values))
        if len(values) == 2 and work(values) == s.igcd(*values):
            self.way(title, steps.divisor, *map(int, values), int(work(values)))

    def do_gcd(self):
        yield from self.together(lambda v: s.gcd_list(v), "Greatest common divisor")

    def do_lcm(self):
        yield from self.together(lambda v: s.lcm_list(v), "Least common multiple")


def surface(work, style):
    """A formula with two letters, for the 3D graph."""
    letters = sorted(work.graph.free_symbols, key=lambda letter: letter.name)
    line = flat(work.shape(work.graph.subs(list(zip(letters, s.symbols("x y"))), simultaneous=True)))
    try:
        entry = graph.Sheet(["z = " + line], style, space=True).entries[0]
        if entry.problem or entry.kind != "sheet":
            return
        for a, b in ((.7, .4), (1.3, 2.1), (-.6, 1.7)):         # does it mean the same there?
            right, there = complex(work.graph.subs(dict(zip(letters, (a, b)))).evalf()), entry.parts[0].work[0](a, b)
            if abs(right.imag) < 1e-12 and not abs(right.real - there) <= 1e-8 * max(1, abs(there)):
                return
    except (Problem, TypeError, ValueError, ArithmeticError):
        return
    yield {"space": ["z = " + line]}


def equations(work, style):
    """Equations with x and y as curves, and with x, y and z as surfaces."""
    letters = {letter.name for rule in work.rules for letter in rule.free_symbols}
    if not all(isinstance(rule, s.Eq) and len(rule.free_symbols) > 1 for rule in work.rules) or not 1 <= len(work.rules) < 4 or letters not in ({"x", "y"}, {"x", "y", "z"}):
        return
    lines = [f"{flat(work.shape(rule.lhs))} = {flat(work.shape(rule.rhs))}" for rule in work.rules]
    try:
        entries = graph.Sheet(lines, style, space=len(letters) == 3).entries
    except Problem:
        return
    if not any(entry.problem or entry.kind not in ("curve", "across", "implicit", "sheet") for entry in entries):
        yield {"space": lines} if len(letters) == 3 else {"graph": lines, "letter": "x"} | ({"view": work.view} if work.view else {})


KNOWN_WORDS = {word for phrase, _kind in FIRST for word in re.findall("[a-z]{4,}", phrase)} | {name for name in (*sums.FUNCTIONS, *sums.SAME, *more.CALLS) if len(name) > 3} | set(
    "with respect from between where when approaches infinity squared cubed plus minus times divided square root cube percent increase decrease subject first second third numbers integers distance points matrix equation function curve given derivative theta alpha beta gamma lambda omega sigma".split())


def meant(text, problem, style=sums.Style(), kept=None):
    """What was probably meant, if a small change is enough to understand it."""
    better = text
    if "doesn't know" in problem.what and "\\" not in text:
        for word in re.findall("[A-Za-z]{4,}", text):
            if word.lower() not in KNOWN_WORDS and (near := sentences.nearest(word, KNOWN_WORDS)):
                better = re.sub(rf"\b{word}\b", near, better)
    elif text.count("(") > text.count(")"):
        better = text + ")" * (text.count("(") - text.count(")"))
    elif text.count(")") > text.count("("):
        better = "(" * (text.count(")") - text.count("(")) + text
    if better == text:
        return None

    def works():
        for card in answers(better, style, kept):
            return "title" in card or "decimals" in card
    try:
        return better if limited(works, 3) else None
    except Problem:
        return None


def keep(text, style, kept):
    """a := 5 or f(x) := x²: a card with it, for the window to keep. None if the text says nothing like that."""
    found = keeping.read(sums.plain(text).strip(), kept)
    if not found:
        return None
    name, letters, what = found
    if not what:
        raise sums.unfinished()
    if len(kept) >= keeping.MOST and name not in kept:
        raise Problem("There's no room for more. Forget one first.")
    work = Work("0", style, kept)
    work.q.text = what
    if letters and re.search(rf"(?<![{keeping.LETTER}]){name}'*\s*\(", what):
        raise Problem("These use each other in a circle: {names}", names=name)
    if name in kept and re.search(rf"(?<![{keeping.LETTER}]){re.escape(name)}(?![{keeping.LETTER}0-9₀-₉_])", what):          # a := a + 1 counts on from the old value
        if letters or kept[name]["of"]:
            raise Problem("These use each other in a circle: {names}", names=name)
        what = flat(work.exact(simple(work.q.kept.body(what, {}))))
    value = work.q.kept.body(what, {}, letters)
    one = {"of": letters, "is": what}
    Question("0", style, {**kept, name: one}).read(name)                # says so if they'd go round in a circle
    number = re.fullmatch(r"[−-]?[\d.,]+", what)
    here = row(work.exact(s.Symbol(name)) if len(neat := keeping.neat(name)) == 1 or neat[-1] in "₀₁₂₃₄₅₆₇₈₉" and len(re.sub("[₀-₉]", "", neat)) == 1 else ["name", name], ["paren", work.exact([s.Symbol(letter) for letter in letters])] if letters else "")
    card = work.card("Kept", row(here, " = ", what.replace("-", "−") if number or work.q.units or units.alone(what) else work.exact(value) if letters else work.shape(simple(value))))
    return card | {"keep": {"name": name} | one}, number or work.q.units or units.alone(what) or getattr(value, "is_Matrix", False)


WHERE = re.compile(rf"(.+?)[,;]?\s+(?:at|when|where|for|with|if|given)\s+({keeping.NAME}\s*=\s*[^=<>≤≥≠]+?(?:\s*(?:,|;|\band\b)\s*{keeping.NAME}\s*=\s*[^=<>≤≥≠]+?)*)", re.I)


def subject(text):
    """Chemistry, money, dates and shapes are read as they were typed: (the method, what was found), or None."""
    text = sentences.polite(sums.plain(text))
    if found := matter.topic(text) or everyday.topic(text):
        return found
    if found := shapes.is_shape(shapes.english(text)):
        return "shape_of", found
    return None


def answers(text, style=sums.Style(), kept=None):
    """Cards for the window, then what can be drawn, if anything: a formula with x in it."""
    kept, typed = keeping.good(kept or {}), text
    if found := re.fullmatch(r"(.+?)[,;]?\s+(?:when|where|if|for|with|given)\s+([a-z])\s*\(\s*([a-z])\s*\)\s*=\s*([^=]+)", text, re.I) or re.fullmatch(
            r"(?:if|given|let)\s+(?P<f>[a-z])\s*\(\s*(?P<x>[a-z])\s*\)\s*=\s*(?P<is>[^=]+?)[,;]\s*(?:then\s+)?(?:find\s+|what\s+is\s+|what's\s+|calculate\s+)?(?P<what>[^,;=]+?)\s*\??", text, re.I):       # f(2) when f(x) = x² + 1
        what, name, letter, value = found.group("what", "f", "x", "is") if "what" in found.re.groupindex else found.groups()
        kept[name], text = {"of": [letter], "is": value.strip()}, what
    if found := subject(text):
        work = Work("0", style, kept)
        work.q.text = found[1][0] if isinstance(found[1], re.Match) else text
        work.q.units = isinstance(found[1], re.Match) and found[0] == "shape_of" and bool(units.quantities(found[1][4]))
        yield from getattr(work, found[0])(found[1])
        if said := work.answer():
            yield {"answer": said}
        yield from work.drawings()
        return
    text = sentences.plainer(sums.plain(text))
    for word in [] if units.fits(text) else re.findall("[A-Za-z]{5,}", text):               # a slip of the keyboard isn't i·n·t·g·r·a·l
        if word.lower() not in KNOWN_WORDS and word not in kept and not any(name in word.lower() for name in sums.FUNCTIONS if len(name) > 2) and sentences.nearest(word, KNOWN_WORDS):
            raise Problem("The calculator doesn't know “{text}”", text=word)
    if (found := WHERE.fullmatch(text)) and (re.match(r"solve\s.*=.*\sfor\s+[a-z][,;]?\s+(?:with|when|where|if|given)\s", text, re.I) or not any(text.lower().startswith(word) for word, _kind in FIRST if len(word) > 2)):        # x² + y at x = 2, y = 3
        for name, value in re.findall(rf"({keeping.NAME})\s*=\s*((?:(?!\s*(?:[,;]|\band\b)\s*{keeping.NAME}\s*=).)+)", found[2], re.I | re.S):
            if not keeping.taken(name):
                kept[keeping.neat(name)] = {"of": [], "is": value.strip()}
        text = found[1]
    if made := keep(text, style, kept):
        card, enough = made
        yield card
        if enough:
            return
        kept[card["keep"]["name"]] = {"of": card["keep"]["of"], "is": card["keep"]["is"]}
        text = card["keep"]["is"]
        kept = {name: one for name, one in kept.items() if name not in card["keep"]["of"]}
    work = Work(text, style, kept)
    said = False
    for card in work.cards():
        if not said and (said := work.has_decimals()):
            yield {"decimals": True}
        if not (made and card["title"] == "You typed"):
            yield card
    if work.q.kept.used:
        yield {"used": work.q.kept.said()}
    if said := work.answer():
        yield {"answer": said}
    done = set()
    for title, way in work.ways:
        if title not in done and (found := limited(way, 5)):
            done.add(title)
            yield {"steps": found, "to": title}
    mixed = re.findall(r"(?<![a-zA-Z0-9])([a-z])([0-9]+)", typed)
    if any("2" <= count <= "9" and len({other for name, other in mixed if name == letter}) == 1 for letter, count in mixed):          # x2, but not x1 + x2
        yield {"meant": re.sub(r"(?<![a-zA-Z0-9])([a-z])([2-9])(?![0-9])", lambda m: m[1] + m[2].translate(sums.HIGH) if not m[1] in kept else m[0], typed)}
    yield from work.drawings()
    if work.drawn:
        return
    if work.graph is not None and len(work.graph.free_symbols) == 2 and not work.graph.has(s.I):
        yield from surface(work, style)
    if work.rules:
        yield from equations(work, style)
    if work.graph is not None and len(work.graph.free_symbols) == 1 and not work.graph.has(s.I):
        letter = next(iter(work.graph.free_symbols))
        line = flat(work.shape(work.graph.subs(letter, s.Symbol("x"))))
        try:
            graph.curve(line, style)
        except Problem:
            return
        yield {"graph": line, "letter": letter.name} | ({"view": work.view} if work.view else {})
