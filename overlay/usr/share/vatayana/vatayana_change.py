"""How things change, for the calculator's Algebra: differential equations, recurrences and sequences.

Every solution is put back into its equation before it's shown. Where there's no formula, but it's known where it starts,
the curve is followed in small steps.
"""
import math
import random
import re

import sympy as s

import vatayana_algebra as algebra
from vatayana_calculator import Problem, no_answer

LETTER = "a-zα-ω"
MOST = 4                        # derivatives, and equations at a time
SHORT = str.maketrans("²³⁴", "234")
MANY = 10                       # terms that are shown
n = algebra.n


def primes(text):
    """dy/dx, d²y/dt² and ẋ as y', y'' and x', and the letter they're about, if it was said."""
    about = set()

    def swap(found):
        count = found[1].translate(SHORT) if found[1] else "1"
        again = (found[4] or "").strip("^").translate(SHORT) or "1"
        if count.strip("^") != again:
            return found[0]
        about.add(found[3])
        return found[2] + "'" * int(again) + " "
    text = re.sub(r"\bd(\^?[2-4]|[²³⁴])?\s*([a-z])\s*/\s*d([a-z])(\^[2-4]|[²³⁴])?(?![a-z])", swap, text)
    return text.replace("ẋ", "x'").replace("ẏ", "y'").replace("ẍ", "x''").replace("ÿ", "y''"), about


def is_differential(text):
    """Is a derivative in an equation? d/dx (x²) = 2x isn't one, and f'(2) with a kept f isn't either."""
    text, _about = primes(text)
    return "=" in text and bool(re.search(r"(?<![a-zA-Zα-ω])[a-z]\s*'", text))


def follow(slopes, start, values, end, steps=400):
    """The values from start to end, in small steps (Runge and Kutta's way): [(x, [y, …]), …]. It stops where they run away."""
    out, x, y = [(start, list(values))], start, list(values)
    step = (end - start) / steps

    def once(x, y, h):
        a = slopes(x, y)
        b = slopes(x + h / 2, [v + h / 2 * k for v, k in zip(y, a)])
        c = slopes(x + h / 2, [v + h / 2 * k for v, k in zip(y, b)])
        d = slopes(x + h, [v + h * k for v, k in zip(y, c)])
        return [v + h / 6 * (p + 2 * q + 2 * r + t) for v, p, q, r, t in zip(y, a, b, c, d)]

    def careful(x, y, h, deep=0):
        """In two halves, and in more if that makes a difference."""
        whole, half = once(x, y, h), once(x, y, h / 2)
        two = once(x + h / 2, half, h / 2)
        if all(abs(a - b) <= 1e-11 * max(1, abs(b)) for a, b in zip(whole, two)) or deep > 12:
            if deep > 12:
                raise OverflowError
            return [b + (b - a) / 15 for a, b in zip(whole, two)]
        return careful(x + h / 2, careful(x, y, h / 2, deep + 1), h / 2, deep + 1)
    for at in range(1, steps + 1):
        try:
            y = careful(x, y, step)
            if any(abs(v) > 1e7 or v != v for v in y):
                raise OverflowError
        except (ArithmeticError, ValueError, TypeError):
            x, y = out[-1]
            while abs(step) > 1e-7:                         # where exactly does it run away?
                step /= 2
                try:
                    further = careful(x, y, step)
                    if all(abs(v) < 1e7 for v in further):
                        x, y = x + step, further
                        out.append((x, y))
                except (ArithmeticError, ValueError, TypeError):
                    continue
            break
        x = start + step * at
        out.append((x, y))
    return out


class Change:
    """Part of vatayana_algebra's Work."""

    def differential(self):
        """y″ + y = 0, y(0) = 1, or several: x′ = y, y′ = −x"""
        q = self.q
        text, about = primes(re.sub(r"\band\b", ",", q.text, flags=re.I))
        names = sorted(set(re.findall(rf"(?<![{LETTER}])([a-z])\s*'", text)))
        others = set(re.findall(rf"(?<![{LETTER}])([a-z])(?![{LETTER}])", text)) - set(names)
        if len(about) > 1 or not 1 <= len(names) <= 3:
            raise no_answer()
        t = s.Symbol(about.pop() if about else "x" if "x" not in names and ("x" in others or "t" not in others) else "t", real=True)
        if t.name in names:
            raise no_answer()
        functions = {name: s.Function(name, real=True) for name in names}
        marks = {}
        for name, function in functions.items():
            for count in range(MOST + 1):
                marks[name, count] = q.stand_in(function(t).diff(t, count) if count else function(t))
        q.known[t.name] = t
        for letter in others - {t.name, "e", "i"}:                  # k and m are usually positive, and it's said so
            q.known[letter] = s.Symbol(letter, positive=True)
            self.positive = [*getattr(self, "positive", []), letter]
        starts, rules = {}, []
        for part in filter(None, q.cut(text)):
            if found := re.fullmatch(rf"([a-z])\s*('*)\s*\(([^()]*(?:\([^()]*\))?[^()]*)\)\s*=(.+)", part):
                name, count, at = found[1], len(found[2]), found[3].strip()
                if name in functions and at != t.name and t not in (place := q.read(at)).free_symbols:
                    starts[name, count, place] = q.read(found[4])
                    continue
            swapped = re.sub(rf"(?<![{LETTER}])([{''.join(names)}])\s*('*)(?:\s*\(\s*{t.name}\s*\))?(?![{LETTER}])", lambda m: marks[m[1], self.often(m[2])], part)
            rule = q.statement(swapped)
            if not isinstance(rule, s.Eq):
                raise Problem("Write one equation at a time, with a comma between them") if "=" not in part else no_answer()
            rules.append(rule)
        if len(rules) != len(names):
            raise Problem("Write one equation for each letter with a ′")
        yield self.card("You typed", s.Tuple(*rules) if len(rules) > 1 else rules[0])
        funcs = [function(t) for function in functions.values()]
        found = self.general(rules, funcs, t)
        found = [one for one in (self.fitted(one, starts, functions, t) for one in found) if one and self.fulfils(one, rules, t)]
        for one in found[:4]:
            free = sorted({symbol.name for value in one.values() for symbol in value.free_symbols if re.fullmatch(r"C\d", symbol.name)})
            note = None if not free else "C₁ can be any number" if len(free) == 1 else "C₁ and C₂ can be any number" if len(free) == 2 else "C₁, C₂ and so on can be any number"
            for function, value in one.items():
                yield self.card("Solution", s.Eq(function, value, evaluate=False), note=note)
            if len(one) == 1 and not (value.free_symbols - {t}):
                self.graph = value.subs(t, s.Symbol(t.name))
                self.view = self.view_from(starts)
        if found and getattr(self, "positive", None):
            yield self.card("Note", ["word", "Letters without a value stand for positive numbers"])
        if not found:
            yield from self.stepwise(rules, starts, functions, t)

    @staticmethod
    def often(marks):
        if len(marks) > MOST:
            raise Problem("Up to the fourth derivative")
        return len(marks)

    @staticmethod
    def view_from(starts):
        places = [float(place) for _name, _count, place in starts if place.is_real]
        return [min(places) - 1, max(places) + 6] if places else None

    @staticmethod
    def general(rules, funcs, t):
        if len(rules) == 1:
            parts = rules[0].atoms(s.Pow, s.Function)               # y'' = −sin y has no plain formula: don't look for long
            hard = any(part.has(funcs[0]) and part != funcs[0] for part in parts) and any(d.derivative_count > 1 for d in rules[0].atoms(s.Derivative))
            found = algebra.limited(lambda: s.dsolve(rules[0], funcs[0]), 2 if hard else 9)
        else:
            found = algebra.limited(lambda: s.dsolve(rules, funcs), 9)
            if found is not None and found and isinstance(found[0], s.Eq):
                return [{one.lhs: one.rhs for one in found}]
            return [{one.lhs: one.rhs for one in some} for some in found or []]
        out = []
        for one in found if isinstance(found, list) else [found] if found is not None else []:
            if isinstance(one, s.Eq) and one.lhs == funcs[0] and not one.rhs.has(funcs[0], s.Integral):
                out.append({one.lhs: one.rhs})
            elif isinstance(one, s.Eq) and not one.has(s.Integral):               # not solved for y yet
                out += [{funcs[0]: value} for value in algebra.limited(lambda: s.solve(one, funcs[0]), 4) or []]          # noqa: B023
        return out

    @staticmethod
    def fitted(one, starts, functions, t):
        """The same with values for C₁ and C₂, so that it starts where it should."""
        free = sorted({symbol for value in one.values() for symbol in value.free_symbols if re.fullmatch(r"C\d", symbol.name)}, key=lambda symbol: symbol.name)
        if starts:
            rules = [one[functions[name](t)].diff(t, count).subs(t, place) - value for (name, count, place), value in starts.items()]
            found = algebra.limited(lambda: s.solve(rules, free, dict=True), 5) if free else [{}] if all(algebra.simple(rule) == 0 for rule in rules) else None
            if not found:
                return None
            one = {function: value.subs(found[0]) for function, value in one.items()}
            if any(value.has(s.zoo, s.nan, s.oo) for value in one.values()):
                return None
        tidy = {function: algebra.simple(value) for function, value in one.items()}
        return {function: s.expand(value) if value.is_Mul and value.has(s.exp) and s.count_ops(s.expand(value)) <= s.count_ops(value) + 1 else value for function, value in tidy.items()}

    @staticmethod
    def fulfils(one, rules, t):
        """Put back into the equation, it must be right in some places, with any constants."""
        chance = random.Random(4)
        sides = [side.subs(one).doit() for rule in rules for side in (rule.lhs, rule.rhs)]
        letters, seen = sorted(set().union(*(side.free_symbols for side in sides)), key=lambda symbol: symbol.name), 0
        for _ in range(12):
            values = {symbol: s.Rational(chance.randint(3, 40), 13) for symbol in letters}
            near = [algebra.limited(lambda: complex(side.subs(values).evalf(20)), 2) for side in sides]           # noqa: B023
            if None in near or any(v != v for v in near):
                continue
            if any(abs(a - b) > 1e-9 * max(1, abs(a)) for a, b in zip(near[::2], near[1::2])):
                return False
            seen += 1
            if seen > 3:
                return True
        return False

    def stepwise(self, rules, starts, functions, t):
        """No formula: from its starting point, step by step."""
        orders = {name: max((sum(count for _x, count in d.variable_count) for rule in rules for d in rule.atoms(s.Derivative) if d.expr == function(t)), default=0) for name, function in functions.items()}
        places = {place for _name, _count, place in starts}
        state = [(name, count) for name in functions for count in range(orders[name])]
        if len(places) != 1 or any((name, count, next(iter(places))) not in starts for name, count in state):
            raise Problem("No formula was found. Say where it starts, for example: y(0) = 1")
        place = places.pop()
        letters = s.symbols(f"u:{len(state)}")
        plain = {functions[name](t).diff(t, count) if count else functions[name](t): letter for (name, count), letter in zip(state, letters)}
        highest = {functions[name](t).diff(t, orders[name]): s.Symbol(f"h{at}") for at, name in enumerate(functions)}
        swap = lambda e: e.subs(highest).subs(sorted(plain.items(), key=lambda pair: -s.count_ops(pair[0])))              # noqa: E731
        found = algebra.limited(lambda: s.solve([swap(rule.lhs) - swap(rule.rhs) for rule in rules], list(highest.values()), dict=True), 5)
        values = [starts[name, count, place] for name, count in state]
        if not found or len(found) != 1 or any(e.free_symbols - {t, *letters} for e in found[0].values()) or any(v.free_symbols for v in (*values, place)):
            raise Problem("No answer was found for this")
        top = {name: s.lambdify([t, *letters], found[0][letter], "math") for name, letter in zip(functions, highest.values())}
        at = {one: i for i, one in enumerate(state)}

        def slopes(x, y):
            return [y[at[name, count + 1]] if count + 1 < orders[name] else float(top[name](x, *y)) for name, count in state]
        start = float(place)
        line = algebra.limited(lambda: follow(slopes, start, [float(v) for v in values], start + 10), 9)
        if not line or len(line) < 3:
            raise Problem("No answer was found for this")
        near = lambda v: self.exact(s.Float(v, 8) if abs(v) > 1e-9 else s.Integer(0))                 # noqa: E731
        rows = [[["letter", t.name], *(["letter", name] for name in functions)]]
        shown = [one for one in line if abs((one[0] - start) * 2 - round((one[0] - start) * 2)) < 1e-9][:11] if line[-1][0] > start + 4 else line[::max(1, len(line) // 8)]
        for x, y in shown:
            rows.append([near(round(x, 9)), *(near(y[at[name, 0]]) for name in functions)])
        yield self.card("Followed step by step", ["table", rows], note="There's no formula for it, or none was found")
        if line[-1][0] < start + 9.9:
            yield self.card("Note", ["row", ["word", "It grows without end near" if max(map(abs, line[-1][1])) > 1e4 else "It can't be followed further than"], " ", ["letter", t.name], " ≈ ", self.exact(s.Float(line[-1][0], 5))])
        style = self.q.style
        some = line[::max(1, len(line) // 80)]
        dot = lambda v: f"{v:.6g}".replace("e", "E").replace("-", "−").replace(".", style.point)             # noqa: E731
        self.drawn = [f"{style.apart if hasattr(style, 'apart') else ','} ".join(f"({dot(x)}; {dot(y[at[name, 0]])})" for x, y in some if abs(y[at[name, 0]]) < 1e4) for name in functions]
        self.joined, self.view = True, [start - .3, line[-1][0] + .3]

    # Recurrences: a(n) = 2a(n − 1) + 1, a(0) = 1

    def recurrence(self):
        q = self.q
        text = recurrent(q.text)
        name = re.search(rf"([{LETTER}])\(n", text)[1]
        t = s.Function(name)
        starts, rule, marks = {}, None, {}
        for part in filter(None, q.cut(re.sub(r"\band\b", ",", text))):
            if found := re.fullmatch(rf"{name}\(\s*(\d+)\s*\)\s*=\s*(.+)", part):
                starts[int(found[1])] = q.read(found[2])
                continue
            if rule is not None:
                raise Problem("Write one equation at a time, with a comma between them")

            def swap(found):
                step = int(re.sub(r"\s", "", found[1] or "0").replace("−", "-"))
                if step not in marks:
                    marks[step] = q.stand_in(s.Symbol(f"term{step}"))
                return marks[step]
            q.known["n"] = n
            rule = q.statement(re.sub(rf"{name}\(\s*n\s*([+\-−]\s*\d+)?\s*\)", swap, part))
        if not isinstance(rule, s.Eq) or not marks or len(marks) > 6:
            raise no_answer()
        high, low = max(marks), min(marks)
        last = s.Symbol(f"term{high}")
        found = algebra.limited(lambda: s.solve(rule.lhs - rule.rhs, last), 4)
        if not found or len(found) != 1 or found[0].free_symbols - {n, *(s.Symbol(f"term{step}") for step in marks)}:
            raise no_answer()
        following = found[0].subs(n, n - high)                          # the newest term from the ones before
        back = high - low
        self.card_name = lambda at: ["row", ["sub", ["letter", name], str(at)]]
        yield self.card("You typed", ["row", self.term(name, "n"), " = ", self.rule_box(following, name, high)])
        if not back or not starts or any(first not in starts for first in range(min(starts), min(starts) + back)):
            raise Problem("Say where it starts, for example: a(0) = 1")
        first = min(starts)
        values = {at: starts[at] for at in sorted(starts)}
        for at in range(first + back, first + MANY + 6):
            value = following.subs({n: at} | {s.Symbol(f"term{step}"): values[at - high + step] for step in marks if step != high})
            value = algebra.simple(value) if not value.is_Rational else value
            if value.is_Rational and max(abs(value.p), value.q) > 10 ** 14:
                value = s.Float(value, 12)
            if not value.is_finite:
                break
            if at in starts and starts[at] != value:
                raise no_answer()
            values[at] = value
        yield from self.terms(name, values)
        yield from self.closed(rule, marks, high, name, values, first)

    def rule_box(self, e, name, high):
        """The rule with a₍ₙ₋₁₎ in the place of its letters."""
        box = self.exact(e)

        def go(part):
            if isinstance(part, list) and part[0] == "letter" and (found := re.fullmatch(r"term(-?\d+)", str(part[1]))):
                step = int(found[1]) - high
                return self.term(name, f"n{'−' if step < 0 else '+'}{abs(step)}")
            return [go(one) for one in part] if isinstance(part, list) else part
        return go(box)

    @staticmethod
    def term(name, at):
        return ["sub", ["letter", name], at]

    def terms(self, name, values):
        out = []
        for value in list(values.values())[:MANY]:
            short = value.is_Integer or not value.is_Rational or value.q < 1000 and not re.search(r"\d[.,]\d", self.q.text)
            out += [",  "] * bool(out) + [self.shape(value if short else s.N(value, 9))]
        yield self.card("First terms", ["row", *out, ", …"])
        spots = [(at, float(value)) for at, value in values.items() if value.is_real and abs(value) < 1e5]
        dot = lambda v: f"{v:.8g}".replace("e", "E").replace("-", "−").replace(".", self.q.style.point)              # noqa: E731
        self.drawn = [", ".join(f"({at}; {dot(v)})" for at, v in spots)] if len(spots) > 2 else []

    def closed(self, rule, marks, high, name, values, first):
        y = s.Function(name)
        gap = (rule.lhs - rule.rhs).subs({s.Symbol(f"term{step}"): y(n + step) for step in marks})
        found = algebra.limited(lambda: s.rsolve(gap, y(n), {y(at): value for at, value in list(values.items())[:high - min(marks)]}), 6)
        if found is None or found.free_symbols - {n}:
            return
        if not all(algebra.limited(lambda: abs(s.N(found.subs(n, at) - value, 20)) < 1e-9 * max(1, abs(value)), 3) for at, value in values.items()):           # noqa: B023
            return
        yield self.card("Without the ones before", ["row", self.term(name, "n"), " = ", self.exact(algebra.simple(found))])
        far = algebra.limited(lambda: s.limit(found, n, s.oo), 3)
        if far is not None and not far.has(s.Limit, s.AccumBounds, s.zoo, s.nan):
            yield self.card("Far away", ["row", ["under", "lim", "n→∞"], " ", self.term(name, "n"), " = ", self.shape(far)])

    # Sequences: 3, 7, 11, 15, …

    def do_sequence(self):
        q = self.q
        found = re.fullmatch(r"(?:(\d+|n)\s*[;:]\s*)?(.+?)[,;\s]*(?:…|\.\.\.?|and so on)?\s*", q.text)
        values = [algebra.simple(q.read(part)) for part in q.cut(found[2]) if part]
        if len(values) < 3 or any(not v.is_real for v in values):
            raise Problem("Write three or more numbers with commas between them")
        kind, rule = self.pattern(values)
        if rule is None:
            raise Problem("No rule was found that fits all of them")
        if callable(rule):
            more = [rule(at) for at in range(len(values) + 1, len(values) + 6)]
        else:
            more = [algebra.simple(rule.subs(n, at)) for at in range(len(values) + 1, len(values) + 6)]
        yield self.card("Next ones", self.shape(more), note="The simplest rule that fits. Others are possible.")
        yield self.card("Kind", ["word", kind])
        if not callable(rule):
            yield self.card("Rule", ["row", self.term("a", "n"), " = ", self.exact(rule)], note="The first one is n = 1")
            if kind in ("Always the same added", "Always multiplied by the same"):
                step = values[1] - values[0] if kind.endswith("added") else algebra.simple(values[1] / values[0])
                yield self.card("Step", step)
                k = s.Symbol("k", integer=True, positive=True)
                total = values[0] * n + step * n * (n - 1) / 2 if kind.endswith("added") else values[0] * (1 - step ** n) / (1 - step) if step != 1 else values[0] * n
                if algebra.simple(total.subs(n, 5) - sum(rule.subs(n, k) for k in range(1, 6))) == 0:
                    yield self.card("Sum of the first n", algebra.simple(s.factor(total) if kind.endswith("added") else total))
                if not kind.endswith("added") and abs(step) < 1:
                    yield self.card("Sum of all of them", algebra.simple(values[0] / (1 - step)))
        if found[1] and found[1] != "n":
            at = int(found[1])
            if at > 100000:
                raise algebra.sums.too_big()
            yield self.card("The one you asked for", ["row", self.term("a", str(at)), " = ", self.shape(algebra.simple(rule(at) if callable(rule) else rule.subs(n, at)))])

    @staticmethod
    def pattern(values):
        """What kind of sequence it is, and its rule. One value more than the rule needs must fit as well."""
        count = len(values)
        same = lambda parts: all(algebra.simple(part - parts[0]) == 0 for part in parts)              # noqa: E731
        if same([b - a for a, b in zip(values, values[1:])]):
            return "Always the same added", s.expand(values[0] + (values[1] - values[0]) * (n - 1))
        if all(v != 0 for v in values) and same([algebra.simple(b / a) for a, b in zip(values, values[1:])]):
            step = algebra.simple(values[1] / values[0])
            return "Always multiplied by the same", step ** n if step == values[0] else values[0] * s.Pow(step, n - 1, evaluate=False)
        if values == [s.Integer(s.prime(at)) for at in range(int(s.primepi(values[0])) or 1, (int(s.primepi(values[0])) or 1) + count)] and count > 3 and values[0].is_Integer:
            start = int(s.primepi(values[0]))
            return "Prime numbers", lambda at: s.Integer(s.prime(start + at - 1))
        if count > 3 and values == [s.factorial(at) for at in range(1, count + 1)]:
            return "Factorials", s.factorial(n)
        for degree in range(2, min(6, count - 1)):              # n², n³ and so on: it needs one value more
            line = s.interpolate([(at + 1, value) for at, value in enumerate(values[:degree + 1])], n)
            if all(algebra.simple(line.subs(n, at + 1) - value) == 0 for at, value in enumerate(values)):
                return "Powers of n", s.factor(line) if s.count_ops(s.factor(line)) < s.count_ops(line) else line
        for back in (1, 2, 3):                                  # each from the ones before it
            for extra in (1, 0) if back < 3 else (0,):
                need = back + extra
                if count < 2 * back + extra + 1:
                    continue
                rows = [[*values[at:at + back], *([s.Integer(1)] * extra)] for at in range(count - back)]
                rules = [sum(value * letter for value, letter in zip(row, s.symbols(f"w:{need}"))) - values[at + back] for at, row in enumerate(rows)]
                found = algebra.limited(lambda: s.solve(rules, s.symbols(f"w:{need}"), dict=True), 3)           # noqa: B023
                if found and len(found) == 1 and len(found[0]) == need and not any(v.free_symbols for v in found[0].values()):
                    factors = [found[0][letter] for letter in s.symbols(f"w:{need}")]

                    def rule(at, factors=factors, back=back, extra=extra):
                        line = list(values)
                        while len(line) < at:
                            line.append(sum(f * v for f, v in zip(factors, line[-back:])) + (factors[-1] if extra else 0))
                        return line[at - 1]
                    return "Each from the ones before it", rule
        return None, None

    def do_terms(self):
        """first 10 terms of n² + 1"""
        count, _colon, text = self.q.text.partition(";")
        if not count.strip().isdigit() or not 0 < int(count) <= 200:
            raise no_answer()
        self.q.known["n"] = n
        e = self.q.read(text)
        letter = n if n in e.free_symbols else self.q.main(e)
        if e.free_symbols != {letter}:
            raise no_answer()
        values = [algebra.simple(e.subs(letter, at)) for at in range(1, int(count) + 1)]
        yield self.card("First terms", self.shape(values))
        yield from self.result("Sum", algebra.simple(sum(values)))

    def do_converges(self):
        """Does ∑ 1/n² converge?"""
        q = self.q
        text = re.sub(r"[,;]?\s*(?:for\s+)?n\s*(?:=|from)\s*(\d+)\s*(?:…|\.\.\.?|to)\s*(?:infinity)\s*$", "", re.sub(r"^\s*(?:∑|sum(?:\s+of)?)", "", q.text))
        q.known["n"] = n
        e = q.read(text)
        x = next(iter(e.free_symbols - {n}), None)
        if n not in e.free_symbols or len(e.free_symbols) > 2:
            raise Problem("Write it with n, for example: 1/n²")
        if x is not None:
            part = algebra.simple(s.Abs((e.subs(n, n + 1) / e)))
            pull = algebra.limited(lambda: s.limit(s.simplify(s.powsimp(s.combsimp(e.subs(n, n + 1) / e))) / x, n, s.oo), 5)
            if pull is None or pull.has(s.Limit, s.AccumBounds) or x in pull.free_symbols or part is None:
                raise Problem("No answer was found for this")
            size = s.oo if pull == 0 else s.Integer(0) if pull.is_infinite else algebra.simple(1 / abs(pull))
            yield self.card("Radius of convergence", size)
            return
        start = next(at for at in range(1, 9) if (v := e.subs(n, at)).is_finite and not v.has(s.zoo, s.nan))
        small = algebra.limited(lambda: s.limit(e, n, s.oo), 4)
        total = s.Sum(e, (n, start, s.oo))
        found = False if small is not None and small.is_number and small != 0 else algebra.limited(lambda: bool(total.is_convergent()), 8)
        if found is None:
            raise Problem("No answer was found for this")
        yield self.card("Does it have a sum?", ["word", "Yes" if found else "No"], note=None if found or not small else "Its terms don't come closer and closer to zero")
        if found:
            value = algebra.limited(total.doit, 6)
            if value is not None and not value.has(s.Sum):
                yield from self.result("Sum", algebra.simple(value))
            elif (near := algebra.limited(lambda: total.evalf(12), 4)) is not None and near.is_Float:
                yield self.card("Sum", ["row", "≈ ", self.shape(near)])


def recurrent(text):
    """a_n, a_{n−1} and aₙ₋₁ as a(n) and a(n−1), a₀ and a_0 as a(0)."""
    small = str.maketrans("ₙ₊₋₀₁₂₃₄₅₆₇₈₉", "n+-0123456789")
    text = re.sub(r"(?<![a-zα-ω])([a-zα-ω])([ₙ₊₋₀-₉]+)", lambda m: f"{m[1]}({m[2].translate(small)})", text)
    text = re.sub(r"(?<![a-zα-ω])([a-zα-ω])_(?:[{(]\s*(n\s*[+\-−]\s*\d+|n|\d+)\s*[)}]|(n|\d+))", lambda m: f"{m[1]}({m[2] or m[3]})", text)
    return re.sub(r"(?<![a-zα-ω])([a-zα-ω])\[\s*(n\s*[+\-−]\s*\d+|n|\d+)\s*\]", r"\1(\2)", text)


def is_recurrence(text):
    text = recurrent(text)
    names = re.findall(rf"(?<![{LETTER}])([a-zα-ω])\(\s*n\s*[+\-−]\s*\d+\s*\)", text)
    return "=" in text and len(set(names)) == 1 and bool(re.search(rf"{names[0]}\(\s*n\s*(?:[+\-−]\s*\d+\s*)?\)\s*=", text)) and (len(names) > 1 or f"{names[0]}(n)" in re.sub(r"\s", "", text))
