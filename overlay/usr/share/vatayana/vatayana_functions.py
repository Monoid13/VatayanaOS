"""What the calculator's Algebra says about a function: areas, lengths, highest and lowest places, where it has a value, and more.

vatayana_algebra.py reads the question, and gives these to its Work. Whatever comes out exactly is compared with a plain
count of many places on the curve. If they don't agree, there's no answer, or only the number.
"""
import math
import re

import mpmath
import sympy as s

import vatayana_algebra as algebra
import vatayana_graph as graph
import vatayana_symbols as more
from vatayana_calculator import Problem, flat, no_answer

n = s.Symbol("n", integer=True)
ENDS = re.compile(r"(?:\s+from\s+|(?!.*\sfrom\s)[,;]\s*(?:[a-z]\s*=\s*)?)([^,;]+?)\s*(?:\s+to\s+|\.\.\.?|…)\s*([^,;]+)$", re.I)
PLACE = re.compile(r"\s+(?:at|in|through)\s+(?:the\s+point\s+)?\(([^()]*(?:\([^()]*\)[^()]*)*)\)$", re.I)
MANY = 700                      # places that are looked at


def quick(e, x):
    """The function for plain numbers. None where it has no value."""
    made = algebra.limited(lambda: algebra.for_numbers(e, x), 3) if not e.has(s.Integral, s.Si, s.Ci, s.erf, s.gamma, s.zeta) else None

    def work(at):
        try:
            value = made(at) if made else complex(algebra.real_roots(e.subs(x, at)).evalf(15))
            if isinstance(value, complex):
                value = value.real if abs(value.imag) < 1e-12 * max(1, abs(value)) else math.nan
            value = float(value)
            return value if value - value == 0 else None
        except (ArithmeticError, ValueError, TypeError, OverflowError):
            return None
    return work


def places(low, high, count=MANY):
    """Many numbers between two others, not evenly, so that nothing is missed by chance."""
    low, high = max(float(low), -40.0), min(float(high), 40.0)
    return [low + (high - low) * (i + .5 + .31 * math.sin(i * 7.3)) / count for i in range(count)]


def number(e):
    """As an ordinary number, or None."""
    found = algebra.about(e)
    return float(found) if found is not None and found.is_real else None


def zeros(e, x, low=-s.oo, high=s.oo):
    """All places between low and high where it's zero, in order, or None if nobody can say."""
    if not e.has(x):
        return [] if e != 0 else None
    where = s.Interval(low, high)
    found = algebra.limited(lambda: s.solveset(e, x, where), 5)
    exact, work = None, quick(e, x)
    if odd := algebra.odd_bases(e):
        exact = [at for at in algebra.limited(lambda: algebra.solve(e, x), 5) or [] if (near := number(at)) is not None and low <= near <= high and abs(work(near) or 0) < 1e-9 * max(1, abs(near)) and work(near) is not None]
    elif isinstance(found, s.FiniteSet):
        exact = list(found)
    elif found == s.S.EmptySet:
        exact = []
    elif low.is_finite and high.is_finite:
        families = algebra.Work.turning(algebra.limited(lambda: s.solveset(e, x, s.S.Reals), 5))
        if families and all(value.has(n) or value.is_number for value in families):          # sin x = 0: which of the nπ are between?
            exact = []
            for value in families:
                turn, start = number(value.coeff(n)), number(value.subs(n, 0))
                if turn is None or start is None:
                    return None
                for k in range(math.floor((float(low) - start) / turn) - 1, math.ceil((float(high) - start) / turn) + 2) if turn else [0]:
                    if len(exact) > 200:
                        return None
                    if low <= (at := value.subs(n, k)) <= high:
                        exact.append(at)
    crossed = []
    if low.is_finite and high.is_finite or exact is None or odd:
        before = None
        for at in sorted(places(low, high, 3 * MANY)):
            now = work(at)
            if now is not None and before is not None and (now < 0) != (before[1] < 0):
                crossed.append((before[0], at))
            before = (at, now) if now is not None else None
    if exact is not None:
        exact = [algebra.simple(value) for value in exact]
        near = [number(value) for value in exact]
        if None in near or any(abs(mpmath.mpf(work(at) or 0)) > 1e-7 * max(1, abs(at)) for at in near):
            return None
        out = [value for _at, value in sorted(zip(near, exact), key=lambda pair: pair[0])]
        near.sort()
        if all(any(a - 1e-9 <= at <= b + 1e-9 for at in near) or jumps(work, a, b) for a, b in crossed):
            return [value for at, value in enumerate(out) if not at or near[at] - near[at - 1] > 1e-12 * max(1, abs(near[at]))]
    if not low.is_finite or not high.is_finite:
        return None
    out = []
    for a, b in crossed:
        if (at := between(work, a, b)) is not None:
            out.append(s.Float(at, 12))
    return out


def breaks(e, x, low=-s.oo, high=s.oo):
    """Places where the curve may be torn: at most a few of an endless row. None if nobody can say."""
    if e.is_polynomial(x):
        return []
    found = algebra.limited(lambda: s.singularities(e, x, s.Interval(low, high)), 4)
    if found == s.S.EmptySet:
        return []
    if isinstance(found, s.FiniteSet):
        return [at for at in found if number(at) is not None]
    values = algebra.Work.turning(found) if found is not None else []
    return [at for value in values for k in range(-1, 3) if low <= (at := value.subs(n, k)) <= high] or None


def between(work, a, b):
    """Where it crosses zero there, or None if it jumps."""
    side = work(a) < 0
    for _ in range(90):
        middle = (a + b) / 2
        value = work(middle)
        if value is None:
            return None
        a, b = (middle, b) if (value < 0) == side else (a, middle)
    value = work(a)
    if work(round(a, 10)) == 0:
        a = round(a, 10)
    return a if value is not None and abs(value) < 1e-6 * max(1, abs(a)) else None


def jumps(work, a, b):
    return between(work, a, b) is None


def counted(work, low, high, cuts=()):
    """The integral as a plain number, or None."""
    ends = [float(v) if abs(v) != s.oo else (mpmath.inf if v > 0 else -mpmath.inf) for v in (low, *cuts, high)]

    def value(at):
        found = work(float(at))
        if found is None:
            found = work(float(at) + 1e-9)
        if found is None and abs(at) > 1e6:
            found = 0                           # too large to count with. If it isn't nearly nothing there, the exact answer won't fit
        if found is None:
            raise ValueError
        return mpmath.mpf(found)
    try:
        found, miss = algebra.limited(lambda: mpmath.quad(value, ends, error=True), 6) or (None, 1)
        return float(found) if found is not None and miss < 1e-6 * max(1, abs(found)) else None
    except (ValueError, TypeError, ArithmeticError):
        return None


def alike(exact, near, miss=1e-6):
    return exact is not None and near is not None and abs(exact - near) <= miss * max(1, abs(near))


class Functions:
    """These become part of Work."""

    def formula_of(self, text):
        """x² + 1, also when it was typed as y = x² + 1."""
        text = re.sub(r"^\s*(?:y|f\s*\(\s*x\s*\))\s*=\s*", "", text.strip())
        if re.search("[=<>≤≥≠]", text):
            raise Problem("This needs one formula, such as x² + y²")
        self.q.real = True
        e = self.q.read(text)
        if getattr(e, "is_Matrix", False):
            raise Problem("This needs one formula, such as x² + y²")
        return e

    def curve_of(self, text):
        """The formula, and its letter."""
        e = self.formula_of(text)
        if len(e.free_symbols) > 1:
            raise Problem("This only works with one letter")
        return e, self.q.main(e)

    def ends(self, text):
        """… from 0 to 2"""
        found = ENDS.search(text)
        if not found:
            return text, None
        self.q.real = True
        low, high = self.q.read(found[1]), self.q.read(found[2])
        if low.free_symbols or high.free_symbols or low.is_extended_real is False or high.is_extended_real is False:
            raise no_answer()
        return text[:found.start()], (low, high)

    def two(self, text):
        """The parts of “x² and x + 2”."""
        return [part for piece in algebra.cut(text, self.q.style) for part in re.split(r"\s+and\s+", piece, flags=re.I) if part]

    def spot(self, a, b):
        """(3, 9), and what that is about, if there are roots in it."""
        return ["paren", row(self.shape(a), "; " if self.q.style.point == "," else ", ", self.shape(b))]

    def lines(self, *lines, view=None):
        """What's drawn: curves, points, areas."""
        lines = [line if isinstance(line, str) else flat(self.exact(line.subs({v: s.Symbol("x") for v in line.free_symbols}))) for line in lines]
        try:
            entries = graph.Sheet(lines, self.q.style).entries
        except Problem:
            return
        self.drawn = [line for line, entry in zip(lines, entries) if not entry.problem]
        self.view = view or self.view

    # Areas and lengths

    def do_area(self):
        """area between x² and x + 2, area under x² from 0 to 3"""
        text = re.sub(r"\s*,?\s*(?:and\s+)?(?:the\s+)?x\s*-?\s*axis\b", "", re.sub(r"^(?:is\s+)?(?:under(?:\s+the)?|between|enclosed\s+by|bounded\s+by|of|below)\s+", "", self.q.text, flags=re.I), flags=re.I)
        text, ends = self.ends(text)
        parts = self.two(text)
        if not 1 <= len(parts) <= 2:
            raise Problem("Write it like this: area between x² and x + 2", unfinished=True)
        made = [self.formula_of(part) for part in parts]
        letters = set().union(*(e.free_symbols for e in made))
        if len(letters) > 1:
            raise Problem("This only works with one letter")
        x = letters.pop() if letters else s.Symbol("x", real=True)
        gap = made[0] - (made[1] if len(made) > 1 else 0)
        low, high = sorted(ends, key=float) if ends else (None, None)
        meet = zeros(gap, x, *((low, high) if ends else ()))
        if not ends:
            if not meet or len(meet) < 2:
                raise Problem("They don't enclose an area. Say from where to where, for example: from 0 to 2")
            low, high = meet[0], meet[-1]
        if meet is None:
            raise no_answer()
        cuts = [at for at in meet if low < at < high]
        near = counted(quick(s.Abs(gap), x), low, high, sorted({*cuts, *self.torn(gap, x, low, high)}, key=float))
        exact, sure = 0, breaks(gap, x, low, high) == [] and low.is_finite and high.is_finite
        for a, b in zip([low, *cuts], [*cuts, high]):
            part = algebra.limited(lambda: algebra.integral(gap, x, a, b), 8)                       # noqa: B023
            if part is not None and part.has(s.oo, s.zoo):
                raise Problem("This is endless")
            exact = None if part is None or exact is None or part.has(s.Integral, s.nan) else exact + part * (1 if (number(part) or 0) >= 0 else -1)
        if exact is not None and not alike(number(exact), near):
            exact = None
        if exact is None and (near is None or not sure):
            raise no_answer()
        self.last = exact = algebra.simple(exact) if exact is not None else s.Float(near, 9)
        yield self.card("Area", exact if not exact.is_Float else row("≈ ", self.shape(exact)))
        yield from self.decimal(exact)
        if len(made) > 1 and meet:
            for at in meet[:8]:
                yield self.card("They meet at", self.spot(at, algebra.simple(made[0].subs(x, at))))
        elif cuts:
            yield self.card("Note", ["word", "Parts below the axis count as area too"])
        first, second = [flat(self.exact(e.subs(x, s.Symbol("x")))) for e in (made if len(made) > 1 else [*made, s.Integer(0)])]
        start, end = (float(v) if v.is_finite else None for v in (low, high))
        start = min((end or 0) - 10, -10) if start is None else start
        end = max(start + 10, 10) if end is None else end
        a, b = (flat(self.exact.number(s.Float(v, 12))) for v in (start, end))
        far = (end - start) * .35 or 1
        area = f"min({first}; {second}) < y < max({first}; {second}) {{{a} < x < {b}}}"
        self.lines(first, *([second] if len(made) > 1 else []), area if self.q.style.point == "," else area.replace(";", ","), view=[start - far, end + far])

    @staticmethod
    def seen(ends):
        """What the graph shows of it."""
        low, high = (float(v) if v.is_finite else None for v in ends)
        return [low - 1 if low is not None else -10, high + 1 if high is not None else (low or 0) + 10]

    @staticmethod
    def torn(e, x, low, high):
        """Places between low and high where it may go up without end: what's left and right of them mustn't cancel out."""
        return sorted((at for at in breaks(e, x, low, high) or [] if low < at < high), key=number)

    def measured(self, title, inside, x, low, high, times=1):
        """An integral, exact if it can be, with its decimal number."""
        near = counted(quick(inside, x), low, high, self.torn(inside, x, low, high))
        exact = algebra.limited(lambda: algebra.integral(algebra.simple(inside), x, low, high), 8)
        if exact is not None and exact.has(s.oo, s.zoo):
            raise Problem("This is endless")
        if breaks(inside, x, low, high) != [] or not (low.is_finite and high.is_finite):            # plain counting could miss that it's endless
            near = near if exact is not None and alike(number(exact), near) else None
        exact = None if exact is None or exact.has(s.Integral, s.nan, s.oo, s.zoo) or not alike(number(exact), near) else algebra.simple(times * exact)
        if exact is None and near is None:
            raise no_answer()
        self.last = exact = exact if exact is not None else s.Float(near * float(times), 10)
        yield self.card(title, exact if not exact.is_Float else row("≈ ", self.shape(exact)))
        yield from self.decimal(exact)

    def do_length(self):
        """arc length of x² from 0 to 1, also of (cos t, sin t)"""
        text, ends = self.ends(self.q.text)
        if not ends:
            raise Problem("Say from where to where, for example: from 0 to 2", unfinished=True)
        self.q.real = True
        pair = re.fullmatch(r"\s*[\[(](.+)[\])]\s*", text)
        if pair and len(parts := algebra.cut(pair[1], self.q.style)) in (2, 3):
            made = [self.q.read(part) for part in parts]
            letters = set().union(*(e.free_symbols for e in made))
            if len(letters) != 1:
                raise Problem("This only works with one letter")
            t = letters.pop()
            inside = s.sqrt(algebra.simple(sum(s.diff(e, t) ** 2 for e in made)))
        else:
            e, t = self.curve_of(text)
            inside = s.sqrt(1 + algebra.simple(s.diff(e, t)) ** 2)
            self.lines(e, view=self.seen(ends))
        yield from self.measured("Length", inside, t, *ends)
        yield self.card("Worked out as", s.Integral(inside, (t, *ends)))

    def do_turnedbody(self):
        """volume of revolution of √x from 0 to 4 [about the y-axis]"""
        text, upright = self.q.text, False
        if found := re.search(r"\s+(?:about|around)\s+(?:the\s+)?([xy])\s*-?\s*axis", text, re.I):
            text, upright = text[:found.start()] + text[found.end():], found[1].lower() == "y"
        text, ends = self.ends(text)
        if not ends:
            raise Problem("Say from where to where, for example: from 0 to 2", unfinished=True)
        parts = [self.curve_of(part) for part in self.two(text)]
        if not 1 <= len(parts) <= 2:
            raise no_answer()
        x = next((x for e, x in parts if e.free_symbols), parts[0][1])
        made = [e.subs(own, x) for e, own in parts] + [s.Integer(0)] * (len(parts) == 1)
        low, high = ends
        if upright and (low < 0 or high < 0):
            raise no_answer()
        inside, times = (x * s.Abs(made[0] - made[1]), 2 * s.pi) if upright else (s.Abs(made[0] ** 2 - made[1] ** 2), s.pi)
        sample = [quick(inside.args[0] if isinstance(inside, s.Abs) else x * (made[0] - made[1]), x)(at) for at in places(low, high, 60)]
        if None in sample:
            raise no_answer()
        if all(v >= 0 for v in sample) or all(v <= 0 for v in sample):              # then nothing needs its sign taken away
            inside = inside.replace(s.Abs, lambda inner: inner if sum(sample) >= 0 else -inner)
        yield from self.measured("Volume", inside, x, low, high, times)
        yield self.card("Worked out as", row(self.exact(times), "·", self.exact(s.Integral(inside, (x, low, high)))))
        self.lines(*made[:len(parts)], view=self.seen(ends))

    def do_middlevalue(self):
        """average value of x² from 0 to 3"""
        text, ends = self.ends(self.q.text)
        if not ends or ends[0] == ends[1]:
            raise Problem("Say from where to where, for example: from 0 to 2", unfinished=True)
        e, x = self.curve_of(text)
        yield from self.measured("Average value", e, x, *ends, 1 / (ends[1] - ends[0]))
        self.lines(e, view=self.seen(ends))

    # Where curves meet

    def do_cross(self):
        """intersection of x² and x + 2"""
        parts = self.two(self.q.text)
        if len(parts) != 2:
            raise Problem("Write it like this: intersection of x² and x + 2", unfinished=True)
        self.q.real = True
        if any("=" in part and not re.match(r"\s*y\s*=[^y]*$", part) for part in parts):
            rules = [self.q.statement(part if "=" in part else "y = " + part) for part in parts]
            there = sorted(set().union(*(rule.free_symbols for rule in rules)), key=lambda v: v.name)
            if len(there) != 2:
                raise no_answer()
            found = [(a[there[0]], a[there[1]]) for a in algebra.limited(lambda: s.solve(rules, there, dict=True), 10) or [] if len(a) == 2]
            found = [spot for spot in found if all(number(v) is not None for v in spot)]
            self.lines(*[f"{flat(self.exact(rule.lhs))} = {flat(self.exact(rule.rhs))}" for rule in rules])
        else:
            made = [self.formula_of(part) for part in parts]
            letters = set().union(*(e.free_symbols for e in made))
            if len(letters) != 1:
                raise Problem("This only works with one letter")
            x = letters.pop()
            meet = zeros(made[0] - made[1], x)
            note = None
            if meet is None:
                meet, note = zeros(made[0] - made[1], x, s.Integer(-20), s.Integer(20)), "Between −20 and 20. There may be more."
            if meet is None:
                raise no_answer()
            found = [(at, algebra.simple(made[0].subs(x, at))) for at in meet]
            self.look_at([at for at, _y in found])
            self.lines(*made)
            if note and found:
                yield self.card("Note", ["word", note])
        for at, high in found[:12]:
            yield self.card("They meet at", row(self.spot(at, high), *self.near_spot(at, high)))
        if not found:
            yield self.card("They meet at", ["word", "They never meet"])

    def near_spot(self, a, b):
        """(√2, 2) ≈ (1.414, 2)"""
        near = [algebra.about(v, 8) for v in (a, b)]
        if None in near or all(algebra.is_plain(v) for v in (a, b)):
            return []
        return [["either", row("  ≈ ", self.spot(*near)), ""]]

    # Highest, lowest, turning

    def do_peaks(self):
        yield from self.peaks("both")

    def do_highest(self):
        yield from self.peaks("highest")

    def do_lowest(self):
        yield from self.peaks("lowest")

    def peaks(self, wanted):
        """critical points of x³ − 3x, maximum of x·y subject to x + y = 10"""
        text = self.q.text
        if found := re.search(r"\s+(?:subject\s+to|given(?:\s+that)?|under\s+the\s+condition|when|if|where)\s+(.+=.+)$", text, re.I):
            yield from self.bound(text[:found.start()], found[1], wanted)
            return
        if not re.search("[a-zα-ω]", text) or ("," in text or ";" in text) and not ENDS.search(text):           # max of 3, 7, 5
            values = self.numbers()
            yield self.card("Largest" if wanted == "highest" else "Smallest", (s.Max if wanted == "highest" else s.Min)(*values))
            return
        text, ends = self.ends(text)
        e = self.formula_of(text)
        if len(e.free_symbols) > 1:
            yield from self.level(e)
            return
        x = self.q.main(e)
        low, high = sorted(ends, key=float) if ends else (-s.oo, s.oo)
        slope, work = algebra.simple(s.diff(e, x)), quick(e, x)
        turning = zeros(slope, x, low, high)
        if turning is None and not ends:
            families = algebra.Work.turning(algebra.limited(lambda: s.solveset(slope, x, s.S.Reals), 5))
            if not families:
                raise no_answer()
            for split in (2, 3, 4):                         # π/2 + nπ are the tops and the bottoms of sin x in turn
                if any(algebra.limited(lambda: s.simplify(e.subs(x, value.subs(n, 1)) - e.subs(x, value.subs(n, 0)))) != 0 for value in families if value.has(n)):         # noqa: B023
                    families = [s.expand(value.subs(n, split * n + k)) for value in families for k in range(split if value.has(n) else 1)] if split == 2 else families
            for value in families:
                at, up = value.subs(n, 0), algebra.simple(e.subs(x, value.subs(n, 0)))
                if algebra.limited(lambda: s.simplify(e.subs(x, value.subs(n, 3)) - up)) != 0:          # noqa: B023
                    raise no_answer()
                kind = self.kind_of(work, number(at))
                if kind and kind != "Level, but neither highest nor lowest" and (wanted == "both" or kind.lower().startswith(wanted)):
                    yield self.card(kind, row(self.exact(x), " = ", self.shape(value), ",  ", ["word", "height"], " ", self.shape(up), *self.near(up)), note="n is any whole number" if value.has(n) else None)
            self.lines(e)
            return
        if turning is None:
            raise no_answer()
        corners = [at for at in breaks(slope, x, low, high) or [] if (up := e.subs(x, at)).is_finite and number(up) is not None] if e.has(s.Abs, s.sign) or not e.is_polynomial(x) else []
        for inner in e.atoms(s.Abs):                                        # a corner, such as |x| at 0
            corners += zeros(inner.args[0], x, low, high) or []
        found = {}
        for at in [*turning, *corners]:
            found.setdefault(round(number(at), 10), at)
        some = False
        for near, at in sorted(found.items()):
            if ends and near in (float(low), float(high)):
                continue
            kind, up = self.kind_of(work, near), algebra.simple(e.subs(x, at))
            if kind and (wanted == "both" or kind.lower().startswith(wanted)):
                some = True
                yield self.card(kind, self.place(x, at, up))
        yield from self.of_all(e, x, work, [*found.values()], low, high, wanted, some)
        self.last = None
        if found or ends:
            self.look_at([*found.values(), *(ends or [])])
        self.lines(e)

    @staticmethod
    def kind_of(work, at):
        """Higher than what's beside it, lower, or neither."""
        step = 1e-3 * max(1, abs(at))
        here, left, right = work(at), work(at - step), work(at + step)
        if None in (here, left, right):
            return None
        return "Highest point nearby" if here > left and here > right else "Lowest point nearby" if here < left and here < right else "Level, but neither highest nor lowest"

    def place(self, x, at, up):
        return row(self.line(x, at), ",  ", ["word", "height"], " ", self.shape(up), *self.near(up))

    def of_all(self, e, x, work, found, low, high, wanted, some):
        """The highest and lowest of everything, or that there's none."""
        seen = [value for at in places(low, high) if (value := work(at)) is not None]
        spots = [(number(e.subs(x, at)), at) for at in [*found, *(v for v in (low, high) if v.is_finite)]]
        spots = [(up, at) for up, at in spots if up is not None]
        torn = breaks(e, x, low, high)
        if torn is None:
            return
        torn = [value for at in torn for side in "+-" if (value := algebra.limited(lambda: algebra.limit(e, x, at, side), 3)) is not None and not value.has(s.AccumBounds, s.I)]          # noqa: B023
        for way, title, none in ((1, "Highest of all", "It has no highest point"), (-1, "Lowest of all", "It has no lowest point")):
            if wanted not in ("both", "highest" if way == 1 else "lowest"):
                continue
            best = max((way * up for up, _at in spots), default=None)
            far = [algebra.limited(lambda end=end: algebra.limit(e, x, end), 3) for end in (s.oo, -s.oo) if not (high if end > 0 else low).is_finite]
            if math.inf not in [way * float(value) for value in torn if value.is_infinite] and any(value is None or value.has(s.AccumBounds) for value in far):
                continue
            far = [value for value in far if value is not None and not value.has(s.AccumBounds)]
            beyond = max((way * float(value) if value.is_finite else math.inf if value == way * s.oo else -math.inf for value in [*far, *torn] if value.is_real or value.is_infinite), default=-math.inf)
            top = max((way * value for value in seen), default=None)
            if top is None:
                continue
            if best is not None and best >= beyond and best >= top - 1e-9 * max(1, abs(top)):
                at = next(at for up, at in spots if way * up == best)
                yield self.card(title, self.place(x, at, algebra.simple(e.subs(x, at))))
            elif beyond == math.inf or best is None and not some and beyond > top:
                yield self.card(title, ["word", none])

    def level(self, e):
        """Where a formula with several letters is level: a top, a bottom or a saddle."""
        letters = sorted(e.free_symbols, key=lambda v: ("xyztuvw".find(v.name) % 99, v.name))
        found = algebra.limited(lambda: s.solve([s.diff(e, v) for v in letters], letters, dict=True), 8)
        if not found:
            yield self.card("Level at", ["word", "Nowhere"])
            return
        bend = s.hessian(e, letters)
        for answer in found[:9]:
            if len(answer) < len(letters) or any(number(v) is None for v in answer.values()):
                continue
            values = [number(v) for v in algebra.limited(lambda: list(bend.subs(answer).evalf().eigenvals(multiple=True)), 4) or []]          # noqa: B023
            kind = None if not values or None in values or any(abs(v) < 1e-9 for v in values) else "Lowest point nearby" if min(values) > 0 else "Highest point nearby" if max(values) < 0 else "Saddle"
            up = algebra.simple(e.subs(answer))
            where = [part for at, v in enumerate(letters) for part in ([",   "] * bool(at) + [self.line(v, algebra.simple(answer[v]))])]
            yield self.card(kind or "Level at", row(*where, ",   ", ["word", "height"], " ", self.shape(up), *self.near(up)))
        self.graph = e

    def bound(self, text, condition, wanted):
        """Highest and lowest where something else must be true, with Lagrange's multipliers."""
        self.q.real = True
        e, rules = self.q.read(text), [self.q.statement(part) for part in re.split(r"\s+and\s+|[,;]\s*", condition) if part]
        if any(not isinstance(rule, s.Eq) for rule in rules):
            raise no_answer()
        letters = sorted(e.free_symbols | set().union(*(rule.free_symbols for rule in rules)), key=lambda v: v.name)
        extra = [s.Symbol(f"λ{at}", real=True) for at in range(len(rules))]
        whole = e - sum(v * (rule.lhs - rule.rhs) for v, rule in zip(extra, rules))
        found = algebra.limited(lambda: s.solve([s.diff(whole, v) for v in [*letters, *extra]], [*letters, *extra], dict=True), 12)
        spots = []
        for answer in found or []:
            if all(v in answer and number(answer[v]) is not None for v in letters):
                spot = tuple(algebra.simple(answer[v]) for v in letters)
                if spot not in [old for _up, old in spots]:
                    spots.append((algebra.simple(e.subs(answer)), spot))
        if not spots:
            raise no_answer()
        # Is it really a top? Look at other places nearby that fit the conditions too.
        for up, spot in sorted(spots, key=lambda pair: -number(pair[0]))[:8]:
            kind = self.beside(e, rules, letters, spot)
            if wanted != "both" and kind and not kind.lower().startswith(wanted):
                continue
            where = [part for at, v in enumerate(letters) for part in ([",   "] * bool(at) + [self.line(v, spot[at])])]
            yield self.card(kind or "Level at", row(*where, ",   ", ["word", "value"], " ", self.shape(up), *self.near(up)))

    @staticmethod
    def beside(e, rules, letters, spot):
        """Is it higher or lower than its neighbours that fit the conditions?"""
        here, sides = number(e.subs(dict(zip(letters, spot)))), set()
        free = len(letters) - len(rules)
        if free < 1:
            return None
        for turn in range(6 if free > 1 else 2):
            step = {v: number(p) + .01 * math.cos(turn * (math.pi if free == 1 else 1.05) + 1.7 * at) for at, (v, p) in enumerate(zip(letters[:free], spot))}
            try:
                rest = s.nsolve([(rule.lhs - rule.rhs).subs(step) for rule in rules], letters[free:], [number(p) + 1e-4 for p in spot[free:]])
                value = number(e.subs(step | dict(zip(letters[free:], list(rest)))))
            except (ValueError, TypeError, ZeroDivisionError, ArithmeticError):
                return None
            if value is None or abs(value - here) < 1e-9:
                return None
            sides.add(value > here)
        return "Level at" if len(sides) > 1 else "Lowest point nearby" if True in sides else "Highest point nearby"

    def do_bends(self):
        """inflection points of x³ − 3x²"""
        text, ends = self.ends(self.q.text)
        e, x = self.curve_of(text)
        bend = algebra.simple(s.diff(e, x, 2))
        found = zeros(bend, x, *(ends or ()))
        if found is None:
            raise no_answer()
        work, some = quick(bend, x), False
        for at in sorted([*found, *(breaks(bend, x, *(ends or ())) or [])] if algebra.odd_bases(e) else found, key=number):           # ∛x bends at 0, where it goes straight up
            near = number(at)
            step = 1e-3 * max(1, abs(near))
            left, right = work(near - step), work(near + step)
            if left is not None and right is not None and (left < 0) != (right < 0) and quick(e, x)(near) is not None:
                some = True
                yield self.card("Bends the other way at", self.place(x, at, algebra.simple(e.subs(x, at))))
        if not some:
            yield self.card("Bends the other way at", ["word", "Nowhere"])
        if found:
            self.look_at(found)
        self.lines(e)

    # Where it has a value, and which

    def do_asymptotes(self):
        e, x = self.curve_of(self.q.text)
        drawn, some, work = [], False, quick(e, x)
        below = s.fraction(s.together(e))[1]
        inside = [part.args[0] for part in e.atoms(s.log)] + [below] * below.has(x) + [s.cos(part.args[0]) for part in e.atoms(s.tan, s.sec)] + [s.sin(part.args[0]) for part in e.atoms(s.cot, s.csc)]
        candidates, families = [], []
        for part in inside:
            found = zeros(part, x)
            if found is None:
                families += [value for value in algebra.Work.turning(algebra.limited(lambda: s.solveset(part, x, s.S.Reals), 5)) if value.has(n)]           # noqa: B023
                if not families:
                    raise no_answer()
            else:
                candidates += found

        def endless(at):
            sides = [algebra.limited(lambda: algebra.limit(e, x, at, side), 4) for side in "+-" if work(number(at) + (1e-6 if side == "+" else -1e-6)) is not None]       # noqa: B023
            return any(side in (s.oo, -s.oo) for side in sides if side is not None)
        for at in sorted({algebra.simple(v) for v in candidates}, key=number):
            if endless(at):
                some = True
                drawn.append(f"x = {flat(self.exact.number(s.Float(number(at), 12)))}")
                yield self.card("Upright line", self.line(x, at), note="Close to it, the curve goes up or down without end")
        for value in families:
            if all(endless(value.subs(n, k)) for k in (0, 1, 2)):
                some = True
                yield self.card("Upright line", row(self.exact(x), " = ", self.shape(value)), note="n is any whole number")
        lines = []
        for end in (s.oo, -s.oo):
            if all(work(float(end / abs(end) if False else (1 if end > 0 else -1)) * far) is None for far in (1e3, 1e4)):
                continue
            slope = algebra.limited(lambda: algebra.limit(e / x, x, end), 5)          # noqa: B023
            if slope is None or slope.has(s.AccumBounds) or not slope.is_finite:
                continue
            start = algebra.limited(lambda: algebra.limit(e - slope * x, x, end), 5)          # noqa: B023
            if start is None or start.has(s.AccumBounds) or not start.is_finite:
                continue
            line = algebra.simple(slope * x + start)
            far = number(e.subs(x, 10 ** 7 * (1 if end > 0 else -1)) - line.subs(x, 10 ** 7 * (1 if end > 0 else -1)))
            if line not in lines and line != algebra.simple(e) and (far is None or abs(far) < .2):
                lines.append(line)
        for line in lines:
            some = True
            drawn.append(line)
            yield self.card("Level line" if not line.has(x) else "Slanted line", row(["letter", "y"], self.sign(line), self.shape(line)), note="Far away, the curve comes ever closer to it")
        if not some:
            yield self.card("Asymptotes", ["word", "There are none"])
        self.lines(e, *drawn)

    def do_domain(self):
        e, x = self.curve_of(self.q.text)
        found = self.domain(e, x)
        gone = self.gaps(e, x) if found is None else None
        if found is None and gone is None:
            again = self.in_turns(e, x)
            if again is None:
                raise Problem("No answer was found for this")
            parts, turn = again
            made = []
            for part in parts:
                low, high = (algebra.simple(v) + turn * n for v in (part.start, part.end))
                made += [" ", ["word", "or"], " "] * bool(made) + [self.shape(low), " < " if part.left_open else " ≤ ", self.exact(x), " < " if part.right_open else " ≤ ", self.shape(high)]
            yield self.card("Has a value for", row(*made), note="n is any whole number")
            self.lines(e, view=[-1.6 * number(turn), 1.6 * number(turn)])
            return
        yield self.card("Has a value for", self.those(x, found) if found is not None else self.but(x, gone), note="n is any whole number" if gone and any(value.has(n) for value in gone) else None)
        self.lines(e)

    @staticmethod
    def gaps(e, x):
        """For tan x and the like: the endless row of places where it has no value, if that's all that's missing."""
        if e.atoms(s.log, s.asin, s.acos) or any(not power.exp.is_Integer and power.base.has(x) for power in e.atoms(s.Pow)):
            return None
        parts = [s.cos(part.args[0]) for part in e.atoms(s.tan, s.sec)] + [s.sin(part.args[0]) for part in e.atoms(s.cot, s.csc)] + [part.base for part in e.atoms(s.Pow) if part.exp.is_negative and part.base.has(x)]
        gone, work = [], quick(e, x)
        for part in parts:
            found = algebra.Work.turning(algebra.limited(lambda: s.solveset(part, x, s.S.Reals), 5))          # noqa: B023
            if not found:
                return None
            gone += [value for value in found if value not in gone]
        return gone if gone and all(work(at) is not None for at in places(-20, 20, 300)) else None

    @staticmethod
    def in_turns(e, x):
        """√(sin x) has a value between 0 and π, and so on every 2π: (the intervals, 2π), or None."""
        turn = algebra.limited(lambda: s.periodicity(e, x), 5)
        inside = [part.args[0] for part in e.atoms(s.log)] + [power.base for power in e.atoms(s.Pow) if not power.exp.is_Integer and power.base.has(x) or power.exp.is_negative and power.base.has(x)]
        inside += [s.cos(part.args[0]) for part in e.atoms(s.tan, s.sec)] + [s.sin(part.args[0]) for part in e.atoms(s.cot, s.csc)]
        if not turn or not number(turn) or not inside or e.atoms(s.asin, s.acos):
            return None
        ends = set()
        for part in inside:
            found = zeros(part, x, s.Integer(0), turn) if part.has(x) else []
            if found is None:
                return None
            ends |= {algebra.simple(value) for value in found}
        ends = sorted((value for value in ends if number(value) < number(turn) - 1e-9), key=number)
        if not ends:
            return None
        work, parts = quick(e, x), []

        def there(at):
            value = algebra.limited(lambda: algebra.simple(e.subs(x, at)), 2)
            return value is not None and bool(value.is_real) and bool(value.is_finite)
        for low, high in zip(ends, [*ends[1:], ends[0] + turn]):
            if work((number(low) + number(high)) / 2) is not None:
                if number(low) >= number(turn) / 2 + 1e-9:                      # from −π/2 to π/2 rather than from 3π/2 to 5π/2
                    low, high = low - turn, high - turn
                parts.append(s.Interval(low, high, not there(low), not there(high)))
        size = number(turn)
        for at in places(-3 * size, 3 * size, 600):
            hit = any(number(part.start) < at - size * k < number(part.end) for part in parts for k in range(-5, 6))
            if hit != (work(at) is not None):
                return None
        return (sorted(parts, key=lambda part: number(part.start)), turn) if parts else None

    def but(self, x, gone):
        """x ≠ −2 and x ≠ 2"""
        out = []
        for value in gone:
            out += [" ", ["word", "and"], " "] * bool(out) + [self.exact(x), " ≠ ", self.shape(value)]
        return row(*out)

    @staticmethod
    def domain(e, x):
        """Where it has a value, or None. Compared with many places on the curve."""
        found = algebra.limited(lambda: s.calculus.util.continuous_domain(e, x, s.S.Reals), 8)
        if found is None:
            return None
        work = quick(e, x)
        for at in places(-30, 30, 400):
            inside = algebra.limited(lambda: found.contains(s.Float(at, 15)), 2)          # noqa: B023
            if inside not in (s.true, s.false) or bool(inside) != (work(at) is not None):
                return None
        return found

    def those(self, x, found, letter=None):
        """x ≥ 2, x ≠ 3, or every number."""
        x = letter or x
        if found == s.S.Reals:
            return ["word", "every number"]
        if found == s.S.EmptySet:
            return ["word", "no number"]
        gone = algebra.limited(lambda: s.Complement(s.S.Reals, found), 3) if not isinstance(found, s.Complement) else found.args[1]
        if isinstance(gone, s.ImageSet) or isinstance(gone, s.Union) and any(isinstance(part, s.ImageSet) for part in gone.args):
            if values := algebra.Work.turning(gone):
                return self.but(x, values)
            raise no_answer()
        if isinstance(gone, s.FiniteSet):
            return self.but(x, [algebra.simple(value) for value in sorted(gone, key=number)])
        parts, out = found.args if isinstance(found, s.Union) else [found], []
        for part in sorted(parts, key=lambda part: number(part.inf) if part.inf.is_finite else -math.inf):
            if isinstance(part, s.FiniteSet):
                made = row(*[piece for at, value in enumerate(sorted(part, key=number)) for piece in [" ", ["word", "or"], " "] * bool(at) + [self.exact(x), " = ", self.shape(value)]])
            elif isinstance(part, s.Interval):
                low, high = (algebra.simple(v) for v in (part.start, part.end))
                if not low.is_finite:
                    made = row(self.exact(x), " < " if part.right_open else " ≤ ", self.shape(high))
                elif not high.is_finite:
                    made = row(self.exact(x), " > " if part.left_open else " ≥ ", self.shape(low))
                else:
                    made = row(self.shape(low), " < " if part.left_open else " ≤ ", self.exact(x), " < " if part.right_open else " ≤ ", self.shape(high))
            else:
                raise no_answer()
            out += [" ", ["word", "or"], " "] * bool(out) + [made]
        return row(*out)

    def do_range(self):
        if not re.search("[a-zα-ω]", self.q.text):                  # of numbers: from the lowest to the highest
            values = self.numbers()
            yield self.card("Range", algebra.simple(s.Max(*values) - s.Min(*values)))
            yield self.card("Lowest and highest", self.shape([s.Min(*values), s.Max(*values)]))
            return
        text, ends = self.ends(self.q.text)
        e, x = self.curve_of(text)
        where = s.Interval(*sorted(ends, key=float)) if ends else self.domain(e, x)
        if where is None and (again := self.in_turns(e, x)) and len(again[0]) == 1:
            where = again[0][0]                                 # one turn is enough
        if where is None:
            raise Problem("No answer was found for this")
        work = quick(e, x)
        found = self.reached(e, x, where, work)
        if found is None:
            raise Problem("No answer was found for this")
        yield self.card("Takes the values", self.those(x, found, s.Symbol("y", real=True)))
        self.lines(e)

    @staticmethod
    def reached(e, x, where, work):
        """The values it takes, or None. Every place on the curve must fit, and the ends must really be neared."""
        cuts = [at for base in algebra.odd_bases(e) for at in zeros(base, x) or []]
        if cuts:                                                            # SymPy sees only one side of a cube root's zero
            pieces = [part for low, high in zip([-s.oo, *sorted(cuts, key=number)], [*sorted(cuts, key=number), s.oo]) if (part := where & s.Interval(low, high)).measure]
            found = algebra.limited(lambda: s.Union(*(s.calculus.util.function_range(algebra.beside(e, x, part.inf + 1 if not part.sup.is_finite else part.sup - 1 if not part.inf.is_finite else (part.inf + part.sup) / 2), x, part) for part in pieces)), 10)
        else:
            found = algebra.limited(lambda: s.calculus.util.function_range(e, x, where), 10)
        if not isinstance(found, (s.Interval, s.Union, s.FiniteSet)) or isinstance(found, s.Union) and not all(isinstance(part, (s.Interval, s.FiniteSet)) for part in found.args):
            return None
        low, high = (float(v) if v.is_finite else v for v in (where.inf, where.sup))
        spots = places(low, high) + [sign * 10 ** (k / 4) for k in range(-32, 33) for sign in (1, -1) if low <= sign * 10 ** (k / 4) <= high]
        spots += [at for k in range(-12, 0) for end, way in ((where.inf, 1), (where.sup, -1)) if end.is_finite and low <= (at := float(end) + way * 10 ** k) <= high]
        seen = [value for at in spots if (value := work(at)) is not None]
        parts = [(number(part.inf) if part.inf.is_finite else -math.inf, number(part.sup) if part.sup.is_finite else math.inf) for part in (found.args if isinstance(found, s.Union) else [found])]
        if not seen or any(None in part for part in parts):
            return None
        room = 1e-7 * max(1, max(abs(v) for v in seen if abs(v) < 1e6) if any(abs(v) < 1e6 for v in seen) else 1)
        if any(not any(a - room <= value <= b + room for a, b in parts) for value in seen):
            return None
        for a, b in parts:
            inside = [value for value in seen if a - room <= value <= b + room]
            size = b - a if math.isfinite(b - a) else 1
            if not inside or math.isfinite(a) and min(inside) - a > .05 * max(size, .02) + room or math.isfinite(b) and b - max(inside) > .05 * max(size, .02) + room or a == -math.inf and min(inside) > -8 or b == math.inf and max(inside) < 8:
                return None
        return found

    def do_backfunction(self):
        """inverse function of 2x + 3"""
        e, x = self.curve_of(self.q.text)
        if not e.has(x):
            raise no_answer()
        yield from self.backwards_of(e, x)

    def backwards_of(self, e, x):
        y = s.Symbol("y", real=True)
        found = self.of_cubic(e, x, y) or algebra.limited(lambda: s.solve(s.Eq(e, y), x), 8)
        work, good, only = quick(e, x), [], None
        for answer in found or []:
            if answer.has(s.I, s.LambertW):
                continue
            back = algebra.simple(answer.subs(y, x))
            again = quick(back, x)
            tries = [(at, value) for at in places(-6, 6, 60) if (value := again(at)) is not None]
            right = [at for at, value in tries if (up := work(value)) is not None and abs(up - at) < 1e-6 * max(1, abs(at))]
            if right and len(right) < len(tries) and (where := self.domain(e, x)) is not None:          # x² for √x, but only right of zero
                values = self.reached(e, x, where, work)
                only = values if values is not None and right == [at for at, _value in tries if values.contains(s.Float(at, 15)) == s.true] else None
            if right and (len(right) == len(tries) or only is not None) and back not in good:
                good.append(back)
        values = [value for at in sorted(places(-8, 8, 400)) if (value := work(at)) is not None]
        one_way = all(a < b for a, b in zip(values, values[1:])) or all(a > b for a, b in zip(values, values[1:]))
        if not good:
            if len(values) < 300 or not one_way:
                raise Problem("No inverse function was found")
            yield self.card("Inverse function", ["word", "There is one, but no simple formula for it"])
            letter = s.Symbol("y")
            self.lines(e, f"x = {flat(self.exact(e.subs(x, letter)))}", "y = x")
            return
        good.sort(key=s.count_ops)

        def turns(back):
            """Does it bring back every x?"""
            again = quick(back, x)
            return all((down := again(up)) is not None and abs(down - at) < 1e-6 * max(1, abs(at)) for at in places(-6, 6, 60) if (up := work(at)) is not None)
        for back in good[:4]:
            yield self.card("Inverse function", row(["sup", ["letter", "f"], "−1"], ["paren", self.exact(x)], self.sign(back), self.shape(back)), note="It turns back only a part of the curve" if not turns(back) else None)
        if only is not None and len(good) == 1:
            yield self.card("Has a value for", self.those(x, only))
        self.last = good[0] if len(good) == 1 else None
        self.lines(e, *good[:3], "y = x")

    @staticmethod
    def of_cubic(e, x, y):
        """x³ + x and the like, which always climb: with sinh it's much shorter than with roots."""
        if not e.is_polynomial(x) or s.degree(e, x) != 3 or e.free_symbols != {x}:
            return None
        a, b, c, d = s.Poly(e, x).all_coeffs()
        p, q = (3 * a * c - b ** 2) / (3 * a ** 2), (2 * b ** 3 - 9 * a * b * c + 27 * a ** 2 * (d - y)) / (27 * a ** 3)
        return [-2 * s.sqrt(p / 3) * s.sinh(s.asinh(3 * q / (2 * p) * s.sqrt(3 / p)) / 3) - b / (3 * a)] if p.is_positive else None

    def do_period(self):
        e, x = self.curve_of(self.q.text)
        found = algebra.limited(lambda: s.periodicity(e, x), 6)
        work = quick(e, x)
        if found is None or not found or not found.is_number:
            if e.is_polynomial(x) or e.is_rational_function(x):
                yield self.card("Repeats after", ["word", "It never repeats"])
                return
            raise no_answer()
        far = number(found)
        if any((a := work(at)) is not None and ((b := work(at + far)) is None or abs(a - b) > 1e-7 * max(1, abs(a))) for at in places(-5, 5, 200)):
            raise no_answer()
        yield from self.result("Repeats after", algebra.simple(found))
        self.lines(e, view=[-far * 1.6, far * 1.6])

    # Lines that touch, slopes at a place

    def do_slope(self):
        """slope x³ at x = 2; slope x³; 2 at x = 1 is the second derivative there"""
        found = re.fullmatch(r"(.+?)(?:\s*;\s*([1-9]))?\s+at\s+([a-zα-ω])\s*=\s*(.+)", self.q.text, re.I)
        if not found:
            if place := PLACE.search(self.q.text):                       # of a curve such as x² + y² = 25
                yield from self.implicit(self.q.text[:place.start()], place[1])
                return
            raise Problem("Say where, for example: tangent x² at x = 3", unfinished=True)
        self.q.real = True
        e, x, count = self.formula_of(found[1]), self.q.symbol(found[3]), int(found[2] or 1)
        at = self.q.read(found[4])
        slope = algebra.limited(lambda: s.diff(e, x, count))
        if slope is None:
            raise no_answer()
        better = algebra.simple(slope)
        yield self.card("Derivative", self.equal(s.Derivative(e, (x, count)), better))
        self.way("Derivative", algebra.steps.derivative, e, x, count, better)
        value = algebra.limited(lambda: slope.subs(x, at))
        if value is None or not value.is_finite and value.is_number or value.has(s.nan):
            raise no_answer()
        yield from self.result("Slope there" if count == 1 else "Value there", algebra.simple(value))
        if e.free_symbols == {x} and count == 1 and number(at) is not None:
            up = e.subs(x, at)
            self.look_at([at])
            self.lines(e, s.expand(value * (x - at) + up))

    def do_normal(self):
        """normal to x² at x = 1"""
        yield from self.touching(True)

    def do_tangent(self):
        """tangent x² at x = 3, or to x² + y² = 25 at (3, 4)"""
        yield from self.touching(False)

    def touching(self, upright):
        q = self.q
        text = re.sub(r"^(?:line\s+)?(?:to|of)\s+", "", q.text, flags=re.I)
        q.real = True
        x, y = s.Symbol("x", real=True), s.Symbol("y", real=True)
        if place := PLACE.search(text):
            parts = algebra.cut(place[1], q.style)
            if len(parts) != 2:
                raise Problem("Say where, for example: tangent x² at x = 3", unfinished=True)
            at, up = map(q.read, parts)
            whole = text[:place.start()]
            if "=" in whole and not re.match(r"\s*y\s*=[^y]*$", whole):
                rule = q.statement(whole)
                e = rule.lhs - rule.rhs
            else:
                e = y - self.formula_of(whole)
            if e.free_symbols - {x, y}:
                raise Problem("This only works with the letters x and y")
            if algebra.limited(lambda: s.simplify(e.subs({x: at, y: up}))) != 0:
                raise Problem("The curve doesn't go through this point")
            across, down = (algebra.simple(s.diff(e, v).subs({x: at, y: up})) for v in (x, y))
            slope = s.oo if down == 0 and across != 0 else algebra.simple(-across / down) if down != 0 else None
            drawn = f"{flat(self.exact(e))} = 0"
        else:
            found = re.fullmatch(r"(.+?)(?:\s+at\s+|\s*[,;]\s*)([a-zα-ω])\s*=\s*(.+)", text, re.I)
            if not found:
                raise Problem("Say where, for example: tangent x² at x = 3", unfinished=True)
            e, x, at = self.formula_of(found[1]), q.symbol(found[2]), q.read(found[3])
            slope, up = algebra.limited(lambda: algebra.simple(s.diff(e, x).subs(x, at))), algebra.simple(e.subs(x, at))
            drawn = e
            if slope is not None and slope.has(s.zoo) and up.is_finite:                 # straight up, as √x at 0
                steep = algebra.limited(lambda: algebra.limit(s.Abs(s.diff(e, x)), x, at, "+"), 3)
                slope = s.oo if steep == s.oo else None
        if slope is None or slope.has(s.nan, s.zoo) or not up.is_finite:
            raise no_answer()
        title = "Tangent line"
        if upright:
            title, slope = "Upright to the curve", s.oo if slope == 0 else s.Integer(0) if slope.is_infinite else algebra.simple(-1 / slope)
        if slope.is_infinite:
            line = f"x = {flat(self.exact(at))}"
            yield self.card(title, row(["letter", "x"], self.sign(at), self.shape(at)))
        else:
            line = s.expand(slope * (x - at) + up)
            yield self.card(title, row(["letter", "y"], self.sign(line), self.shape(line)))
            yield from self.result("Slope", slope)
        yield self.card("Point", row(self.line(x, at), ",   ", self.line(s.Symbol("y"), up)))
        self.last = None
        if number(at) is not None:
            self.look_at([at])
        self.lines(drawn, line, *([f"({flat(self.exact(at))}{'; ' if q.style.point == ',' else ', '}{flat(self.exact(up))})"] if number(at) is not None and number(up) is not None else []))

    def do_implicit(self):
        """implicit derivative of x² + y² = 25"""
        place = PLACE.search(self.q.text)
        yield from self.implicit(self.q.text[:place.start()] if place else self.q.text, place and place[1])

    def implicit(self, text, place):
        self.q.real = True
        rule = self.q.statement(text)
        x, y = s.Symbol("x", real=True), s.Symbol("y", real=True)
        if not isinstance(rule, s.Eq) or not {x, y} <= rule.free_symbols:
            raise Problem("This needs an equation with x and y, such as x² + y² = 25")
        e = rule.lhs - rule.rhs
        down = s.diff(e, y)
        if algebra.simple(down) == 0:
            raise no_answer()
        slope = algebra.simple(-s.diff(e, x) / down)
        yield self.card("Slope of the curve", row(["frac", row("d", ["letter", "y"]), row("d", ["letter", "x"])], " = ", self.shape(slope)))
        self.last = slope
        if place:
            parts = [self.q.read(part) for part in algebra.cut(place, self.q.style)]
            if len(parts) != 2:
                raise no_answer()
            if algebra.limited(lambda: s.simplify(e.subs(dict(zip((x, y), parts))))) != 0:
                raise Problem("The curve doesn't go through this point")
            value = algebra.simple(slope.subs(dict(zip((x, y), parts))))
            if value.has(s.zoo, s.nan, s.oo):
                raise no_answer()
            yield from self.result("Slope there", value)
            self.last = value
        if e.free_symbols == {x, y}:
            self.lines(f"{flat(self.exact(rule.lhs))} = {flat(self.exact(rule.rhs))}")

    def do_share(self):
        """share 20; 80: how much of 80 is 20?"""
        parts = [self.q.read(part) for part in self.q.text.split(";")]
        if len(parts) != 2 or parts[1] == 0:
            raise no_answer()
        found = algebra.simple(100 * parts[0] / parts[1])
        yield self.card("In per cent", row(self.shape(found), "%", *([["either", row("  ≈ ", self.shape(algebra.about(found)), "%"), ""]] if self.near(found) else [])))

    def do_plot(self):
        """plot x² and sin(x) from −2 to 2: whatever the graph page can draw"""
        text, view = self.q.text.replace("-", "−"), None
        if (found := ENDS.search(text)) and re.match(r"\s+from\s", found[0], re.I) or found and re.fullmatch(r"[−\-\d.,\sπ]+", found[1]):
            text, ends = self.ends(text)
            view = sorted(number(v) or 0 for v in ends)
        lines = [part for piece in algebra.cut(text, self.q.style) for part in re.split(r"\s+and\s+", piece, flags=re.I) if part]
        kept = {name: one for name, one in self.q.kept.all.items() if name != "ans"}
        for name, one in kept.items():                              # f, when f(x) is kept
            lines = [f"{name}({', '.join(one['of'])})" if line.strip() == name and one["of"] else line for line in lines]
        help_ = [name + (f"({', '.join(one['of'])})" if one["of"] else "") + " = " + one["is"] for name, one in kept.items() if any(re.search(rf"(?<![A-Za-z]){re.escape(name)}(?![A-Za-z])", line) for line in lines)]
        for space in (False, True):
            try:
                entries = graph.Sheet([*lines, *help_], self.q.style, space=space).entries[:len(lines)]
            except Problem:
                continue
            if all(not entry.problem and entry.parts for entry in entries):
                yield self.card("You typed", ",   ".join(lines))
                if space:
                    self.spaces = [*lines, *help_]
                else:
                    self.drawn, self.view = [*lines, *help_], view
                return
        raise Problem("This can't be drawn")


row = algebra.row
