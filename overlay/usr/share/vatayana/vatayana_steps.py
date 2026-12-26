"""How the calculator's Algebra gets to an answer, step by step, as one would write it on paper.

Each way of solving is written out here by itself. In the end its answer is compared with the one that vatayana_algebra.py
found another way: if they aren't the same, no steps are shown. tools/test-steps.py checks it all.
"""
import dataclasses
import math

import sympy as s
from sympy.integrals import manualintegrate as by_hand

from vatayana_calculator import flat

MOST = 60                       # steps: nobody reads more
n = s.Symbol("n", integer=True)
X, Y = s.symbols("a b")


class Stuck(Exception):
    """There's no way to show it that a person would use."""


def same(a, b, letters=()):
    """Are two formulas equal? Tried with numbers, so that it doesn't matter how they're written."""
    gap = a - b
    if gap == 0:
        return True
    letters = list(gap.free_symbols | set(letters))
    tried = 0
    for k in range(12):
        there = {v: s.Rational(37 * k + 13 * i + 7, 29) * (-1 if k % 3 == 2 else 1) for i, v in enumerate(letters)}
        try:
            one, two = complex(s.N(a.subs(there), 20)), complex(s.N(b.subs(there), 20))
        except (TypeError, ValueError, ArithmeticError):
            continue
        if not (math.isfinite(abs(one)) and math.isfinite(abs(two))):
            continue
        if abs(one - two) > 1e-9 * max(1, abs(one), abs(two)):
            return False
        tried += 1
        if not letters or tried > 4:
            return True
    return tried > 2


def equals(*parts):
    """a = b = c, without saying the same twice."""
    out = []
    for part in parts:
        if not out or flat(part) != flat(out[-1]):
            out += [" = ", part] if out else [part]
    return ["row", *out]


def number(v):
    try:
        return complex(s.N(v, 20))
    except (TypeError, ValueError):
        raise Stuck from None


def whole_powers(e, x):
    return e.is_polynomial(x)


class Steps:
    def __init__(self, shape):
        self.shape, self.list = shape, []

    def box(self, value):
        return value if isinstance(value, (list, str)) else self.shape(s.sympify(value))

    def say(self, text, shown_=None, **facts):
        """One plain sentence, and what's there then."""
        if len(self.list) >= MOST:
            raise Stuck
        step = {"say": text, "facts": {key: v if isinstance(v, str) else flat(self.box(v)) for key, v in facts.items()}}
        if shown_ is not None:
            step["box"] = self.box(shown_)
        if not self.list or step != self.list[-1]:
            self.list.append(step)

    def both(self, a, b):
        return ["row", *(part for part in (self.shape(a), " = ", self.shape(b)))]

    def side_by_side(self, x, values):
        """x = 1  or  x = 2"""
        out = ["row"]
        for value in values:
            out += ([",   "] if len(out) > 1 else []) + [self.shape(x), " = ", self.shape(value)]
        return out


# Equations

class Solving(Steps):
    """x² − 5x + 6 = 0"""

    def __init__(self, shape, x):
        super().__init__(shape)
        self.x, self.check, self.used = x, False, 0

    def run(self, left, right):
        x = self.x
        self.say("This is the equation.", self.both(left, right))
        found = self.solve(left, right)
        kept = []
        for value in found:
            if value not in kept and not any(same(value, other) for other in kept if not value.has(n) and not other.has(n)):
                kept.append(value)
        if self.check:
            good = [value for value in kept if self.fits(left - right, value)]
            for value in kept:
                if value not in good:
                    self.say("Put into the first equation, {value} doesn't fit, so it doesn't count.", value=s.Eq(x, value, evaluate=False))
            if len(good) == len(kept) and kept:
                self.say("Put into the first equation, everything fits.")
            kept = good
        if all(value.is_real and not value.has(n) for value in kept):
            kept.sort(key=lambda value: number(value).real)
        self.say("That's the answer." if kept else "So there's no solution.", self.side_by_side(x, kept) if kept else None)
        return kept

    def fits(self, e, value):
        value = value.subs(n, 0)
        try:
            found = number(e.subs(self.x, value))
        except Stuck:
            return False
        return math.isfinite(abs(found)) and abs(found) < 1e-9 * max(1, abs(number(value)))

    def tidy(self, e):
        return s.expand(e) if whole_powers(e, self.x) else e

    def solve(self, left, right, deep=0):
        x = self.x
        if deep > 8:
            raise Stuck
        if right.has(x) and not left.has(x):
            left, right = right, left
            self.say("Swap the two sides.", self.both(left, right))
        whole = s.together(left - right)
        above, below = s.fraction(whole)
        if whole_powers(above, x) and below.has(x) or whole_powers(left - right, x) and any(self.has_fraction(part) for part in (left, right)):
            return self.without_fractions(left, right, deep)
        if whole_powers(left - right, x):
            return self.polynomial(left, right)
        for try_ in (self.with_u, self.single, self.logs, self.powers, self.bars, self.root):
            found = try_(left, right, deep)
            if found is not None:
                return found
        raise Stuck

    def has_fraction(self, e):
        return any(s.fraction(part)[1] != 1 and part.has(self.x) and not part.is_Pow for part in s.Add.make_args(e))

    def without_fractions(self, left, right, deep):
        x = self.x
        below = s.Integer(1)
        for part in (*s.Add.make_args(left), *s.Add.make_args(right)):
            below = s.lcm(below, s.fraction(s.together(part))[1])
        below = s.factor(below)
        new = [s.expand(s.cancel(s.together(side * below))) for side in (left, right)]
        if not all(whole_powers(side, x) for side in new) or below == 1:
            raise Stuck
        self.say("Multiply both sides by {what}, so that no fraction is left.", self.both(*new), what=below)
        if below.has(x):
            self.check = True
        if (new[0] - new[1]).expand().is_number:
            self.there = any(side.has(x) for side in new)
            return self.nothing_left(new[0] - new[1])
        return self.solve(*new, deep + 1)

    there = True                                # is x still in the equation?

    def nothing_left(self, e):
        if s.expand(e) == 0:
            raise Stuck                         # true for every value: said in another place
        self.say("That can never be true." if not self.list or not self.there else "Both sides have the same {x}, but different numbers. That can't be.", x=self.x)
        return []

    def polynomial(self, left, right):
        x = self.x
        wide = [s.expand(left), s.expand(right)]
        if wide != [left, right]:
            if right == 0 and left.is_Mul and all(whole_powers(f, x) for f in left.args):         # it's a product already
                return self.product(left)
            if left.is_Pow and not right.has(x) and left.exp.is_Integer and left.exp > 1 and s.degree(left.base, x) == 1:
                return self.power(left.base, int(left.exp), right)
            self.say("Multiply out the brackets.", self.both(*wide))
            left, right = wide
        e = s.Poly(left - right, x)
        if e.is_ground:
            return self.nothing_left(left - right)
        if e.degree() == 1:
            return self.linear(left, right)
        a, rest = e.LC(), s.expand(left - right)
        inner = [k for (k,), _c in e.terms()]
        if len(inner) == 1:
            if right != 0 or a != 1:
                self.say("Bring everything to one side.", self.both(e.as_expr(), s.Integer(0)))
            self.say("Only zero gives zero.", self.both(x, s.Integer(0)))
            return [s.Integer(0)]
        if len(inner) == 2 and inner[1] == 0:                   # only one power of x
            return self.lonely(left, right, e)
        if right != 0:
            self.say("Bring everything to one side.", self.both(rest, s.Integer(0)))
        share = e.content() if all(c.is_Rational for c in e.all_coeffs()) else s.Integer(1)
        share = -share if a.could_extract_minus_sign() else share
        if share not in (1, 0):
            rest = s.expand(rest / share)
            self.say("Divide both sides by {what}.", self.both(rest, s.Integer(0)), what=share)
            e = s.Poly(rest, x)
        factored = s.factor(rest)
        if (factored.is_Mul or factored.is_Pow) and factored != rest:
            self.factors(rest, factored)
            return self.product(factored)
        step = math.gcd(*[k for k in inner if k])
        if e.degree() == 2:
            return self.formula(e)
        if step > 1:
            return self.with_letter(x ** step, rest)
        raise Stuck

    def factors(self, rest, factored):
        """Says how one finds the factors, where that's easy."""
        x, e = self.x, s.Poly(rest, self.x)
        if e.degree() == 2 and e.LC() == 1 and all(c.is_Integer for c in e.all_coeffs()) and e.nth(0) != 0 and e.nth(1) != 0:
            one, two = (-v for v, k in s.roots(e).items() for _ in range(k))
            self.say("Which two numbers give {product} when multiplied and {sum} when added? {one} and {two}.", self.both(factored, s.Integer(0)), product=e.nth(0), sum=e.nth(1), one=one, two=two)
        elif e.nth(0) == 0:
            self.say("Every part has {what} in it. Take it out, and factorise the rest.", self.both(factored, s.Integer(0)), what=x)
        else:
            self.say("Factorise.", self.both(factored, s.Integer(0)))

    def product(self, e):
        """A product is zero when one of its factors is zero."""
        x, out = self.x, []
        parts = [part.base if part.is_Pow and part.exp.is_Integer and part.exp > 0 else part for part in (e.as_ordered_factors() if e.is_Mul else [e]) if part.has(x)]
        self.say("A product is zero when one of its factors is zero.", ["row", *[bit for at, part in enumerate(parts) for bit in ([",   "] * bool(at) + [self.both(part, s.Integer(0))])]])
        for part in parts:
            if part == x:
                out.append(s.Integer(0))
                continue
            poly = s.Poly(part, x)
            if poly.degree() == 1:
                out.append(-poly.nth(0) / poly.nth(1))
            else:
                if len(parts) > 1:
                    self.say("Now this factor.", self.both(part, s.Integer(0)))
                out += self.polynomial(part, s.Integer(0))
        return out

    def linear(self, left, right):
        x = self.x
        if right.coeff(x) != 0 and (right.coeff(x) - left.coeff(x)).is_positive:           # so that nothing gets a minus
            left, right = right, left
            self.say("Swap the two sides.", self.both(left, right))
        move = right.coeff(x) * x
        if move != 0:
            left, right = s.expand(left - move), s.expand(right - move)
            self.move(move, left, right)
        fixed = left.subs(x, 0)
        if fixed != 0:
            left, right = s.expand(left - fixed), s.expand(right - fixed)
            self.move(fixed, left, right)
        factor = left.coeff(x)
        if factor != 1:
            value = s.simplify(right / factor)
            self.say("Divide both sides by {what}.", self.both(x, value), what=factor)
            return [value]
        return [right]

    def move(self, what, left, right):
        if what.could_extract_minus_sign():
            self.say("Add {what} to both sides.", self.both(left, right), what=-what)
        else:
            self.say("Take {what} away from both sides.", self.both(left, right), what=what)

    def lonely(self, left, right, e):
        """3x² − 12 = 0: only one power of x."""
        x, high = self.x, e.degree()
        value = -e.nth(0) / e.LC()
        fixed = left.subs(x, 0)
        if fixed != 0 or right.has(x):
            left, right = e.LC() * x ** high, -e.nth(0)
            self.say("Put {x} on one side and the numbers on the other.", self.both(left, right), x=x)
        if e.LC() != 1:
            self.say("Divide both sides by {what}.", self.both(x ** high, value), what=e.LC())
        if high > 2 and (factored := s.factor(x ** high - value)).is_Mul:
            self.say("Bring everything to one side, and factorise.", self.both(factored, s.Integer(0)))
            return self.product(factored)
        return self.power(x, high, value)

    def power(self, base, high, value):
        """(…)² = 9"""
        x = self.x
        if high > 2 and high % 2 == 0 and value.is_negative or high > 4 and not s.root(abs(value), high).is_Rational or value.has(x):
            raise Stuck
        if value == 0:
            self.say("Only zero gives zero.", self.both(base, value))
            values = [value]
        elif high == 2:
            values = [s.sqrt(value), -s.sqrt(value)]
            self.say("Take the square root on both sides. Both signs count." if not value.is_negative else "The square root of a negative number isn't real, but it exists with i, where i² = −1.", ["row", self.shape(base), " = ", "±", self.shape.held(values[0])])
        elif high % 2:                          # other roots with i are left to the short answer
            values = [-s.root(-value, high) if value.is_negative else s.root(value, high)]
            self.say("Take the {n}th root on both sides.", self.both(base, values[0]), n=str(high))
            if self.i_too:
                raise Stuck
        else:
            raise Stuck
        if base == x:
            return values
        out = []
        for value in values:
            self.say("Now this one.", self.both(base, value))
            out += self.linear(s.expand(base), value)
        return out

    i_too = True                                # does the short answer have solutions with i?

    def formula(self, e):
        """ax² + bx + c = 0"""
        x = self.x
        a, b, c = e.all_coeffs()
        inside = s.expand(b ** 2 - 4 * a * c)
        self.say("Use the formula for ax² + bx + c = 0.", ["row", self.shape(x), " = ", ["frac", ["row", "−", ["letter", "b"], " ± ", ["root", ["row", ["sup", ["letter", "b"], "2"], " − 4", ["letter", "a"], ["letter", "c"]], None]], ["row", "2", ["letter", "a"]]]])
        self.say("Here that's a = {a}, b = {b} and c = {c}.", a=a, b=b, c=c)
        self.say("First what's under the root.", ["row", ["sup", ["letter", "b"], "2"], " − 4", ["letter", "a"], ["letter", "c"], " = ", self.shape(inside)])
        if inside.is_negative:
            self.say("It's less than zero. So there's no real solution, but there are two with i, where i² = −1.")
        elif inside == 0:
            self.say("It's zero, so there's only one solution.")
        else:
            self.say("Put everything in.", ["row", self.shape(x), " = ", ["frac", ["row", self.shape(-b), " ± ", ["root", self.shape(inside), None]], self.shape(2 * a)]])
        root = s.sqrt(inside)
        return [s.expand(s.simplify((-b + sign * root) / (2 * a))) for sign in ((1, -1) if root != 0 else (1,))]

    # Everything that isn't only powers of x

    def fresh(self):
        self.used += 1
        for name in "uvwz":
            if s.Symbol(name) != self.x and self.used <= 1:
                return s.Symbol(name)
        raise Stuck

    def with_letter(self, part, e):
        """x⁴ − 5x² + 6 = 0 is easier with u = x²."""
        u = self.fresh()
        new = s.expand(e).subs(part, u) if not part.is_Pow else s.Add(*[c * u ** (k // int(part.exp)) for (k,), c in s.Poly(e, part.base).terms()])
        if new.has(self.x):
            raise Stuck
        return self.through(u, part, new)

    def through(self, u, part, new):
        self.say("Write {letter} for {what}. Then it's simpler.", self.both(new, s.Integer(0)), letter=u, what=part)
        x, self.x = self.x, u
        values = self.solve(new, s.Integer(0), 1)
        self.x = x
        out = []
        for value in dict.fromkeys(values):
            self.say("{letter} stands for {what}. So this has to be solved.", self.both(part, value), letter=u, what=part)
            out += self.solve(part, value, 1)
        return out

    def with_u(self, left, right, deep):
        """e²ˣ − 3eˣ + 2 = 0, or 2sin²x + sin x = 1: the same thing several times."""
        x = self.x
        if self.used:
            return None
        e = s.expand(left - right)
        e = s.expand(s.powsimp(s.expand_power_exp(e), force=False))
        u = s.Symbol("u") if x.name != "u" else s.Symbol("v")
        kinds = [part for part in e.atoms(s.Function, s.exp) if part.has(x)] + [part for part in e.atoms(s.Pow) if part.has(x) and (not part.base.has(x) or part.exp.is_Rational and not part.exp.is_Integer)]
        powers = [part for part in kinds if part.is_Pow or isinstance(part, s.exp)]
        tries = []
        for part in powers:                     # eˣ is the smallest of eˣ, e²ˣ
            base, high = part.as_base_exp()
            if not base.has(x) and high.is_polynomial(x) and s.degree(high, x) == 1 and high.subs(x, 0) == 0:
                new = e.replace(lambda p: (p.is_Pow or isinstance(p, s.exp)) and p.has(x) and self.times(p, base, high) is not None, lambda p: u ** self.times(p, base, high))
                tries.append((part, new))
        tries += [(part, e.subs(part, u)) for part in kinds if isinstance(part, s.Function) and not isinstance(part, s.exp)]
        for part, new in tries:
            if new.has(x) or not new.has(u):
                continue
            top = s.fraction(s.together(new))[0]
            if not top.is_polynomial(u):
                continue
            if s.degree(top, u) < 2:
                return None                     # it's there only once: other ways are shorter
            self.used += 1
            if s.fraction(s.together(new))[1] != 1:
                self.check = True
            return self.through(u, part, s.expand(top) if s.fraction(s.together(new))[1] != 1 else new)
        return None

    @staticmethod
    def times(p, base, high):
        """25ˣ is 5ˣ with the power 2."""
        other, own = p.as_base_exp()
        size = s.cancel(own / high)
        if other != base:
            if not (other.is_Integer and base.is_Integer and other > 1 < base):
                return None
            size *= s.simplify(s.log(other) / s.log(base))
        return size if size.is_Integer else None

    def single(self, left, right, deep):
        """If x is there only once: undo everything around it, from outside to inside."""
        x = self.x
        if left.count(x) != 1 or right.has(x):
            gone = s.expand(left - right)
            if gone.count(x) != 1:
                return None
            left, right = gone, s.Integer(0)
        while left != x:
            if whole_powers(left, x):
                return self.solve(left, right, deep + 1)
            if left.is_Add or left.is_Mul:
                fixed, inner = left.as_independent(x, as_Add=left.is_Add)
                base = s.exp(1 / fixed) if left.is_Mul and isinstance(inner, s.log) and isinstance(1 / fixed, s.log) else None
                if base is not None:                        # log x = 2
                    left, right, self.check = inner.args[0], s.simplify(base ** right), True
                    self.say("Undo the logarithm: raise {base} to the power of both sides.", self.both(left, right), base=base)
                elif left.is_Add:
                    right, left = s.simplify(right - fixed), inner
                    self.move(fixed, left, right)
                else:
                    if inner.is_Pow and inner.exp.is_negative and inner.exp.is_Rational:          # 6/√x = 2
                        if right == 0:
                            self.say("This is never zero.", self.both(left, right))
                            return []
                        self.check = True
                        left, right = inner.base ** -inner.exp, s.simplify(fixed / right)
                        self.say("Turn both sides upside down, and bring the number across.", self.both(left, right))
                        continue
                    right, left = s.simplify(right / fixed), inner
                    self.say("Divide both sides by {what}." if fixed.is_Integer or not fixed.is_Rational else "Multiply both sides by {what}.", self.both(left, right), what=fixed if fixed.is_Integer or not fixed.is_Rational else 1 / fixed)
                continue
            if isinstance(left, s.exp) or left.is_Pow and not left.base.has(x):
                base, high = left.as_base_exp()
                if not right.is_positive:
                    if right.is_nonpositive:
                        self.say("A power of {base} is always more than zero.", base=base)
                        return []
                    raise Stuck
                right = s.log(right) if base == s.E else s.simplify(s.log(right) / s.log(base))
                left = high
                self.say("Take the logarithm on both sides." if base == s.E else "Take the logarithm to base {base} on both sides.", self.both(left, right), base=base)
            elif left.is_Pow and left.exp.is_Rational:
                p, q = left.exp.p, left.exp.q
                if p < 0:
                    if right == 0:
                        self.say("This is never zero.", self.both(left, right))
                        return []
                    left, right = left.base ** -left.exp, s.simplify(1 / right)
                    self.say("Turn both sides upside down.", self.both(left, right))
                    self.check = True
                    continue
                if q == 1:
                    return self.solve(left, right, deep + 1)
                if q % 2 == 0 and right.is_negative:
                    self.say("A square root is never negative." if q == 2 and p == 1 else "This is never negative.")
                    return []
                self.check = True
                left, right = left.base ** p, s.simplify(right ** q)
                self.say("Square both sides." if q == 2 else "Raise both sides to the power of {n}.", self.both(left, right), n=str(q))
            elif isinstance(left, s.log):
                left, right = left.args[0], s.simplify(s.exp(right))
                self.check = True
                self.say("Undo the logarithm: raise {base} to the power of both sides.", self.both(left, right), base="e")
            elif isinstance(left, s.Abs):
                if right.is_negative:
                    self.say("An absolute value is never negative.")
                    return []
                inside = left.args[0]
                values = [right, -right] if right != 0 else [right]
                self.say("What's between the bars is one or the other.", ["row", *[bit for at, value in enumerate(values) for bit in ([",   "] * bool(at) + [self.both(inside, value)])]])
                out = []
                for value in values:
                    if inside == x:
                        out.append(value)
                    else:
                        self.say("Now this one.", self.both(inside, value))
                        out += self.solve(inside, value, deep + 1)
                return out
            elif isinstance(left, (s.sin, s.cos, s.tan)):
                return self.angles(left, right, deep)
            elif isinstance(left, (s.asin, s.acos, s.atan, s.sinh, s.tanh, s.asinh, s.atanh)):
                undone = {s.asin: s.sin, s.acos: s.cos, s.atan: s.tan, s.sinh: s.asinh, s.tanh: s.atanh, s.asinh: s.sinh, s.atanh: s.tanh}[type(left)]
                self.check = True
                name = {"asin": "sin", "acos": "cos", "atan": "tan"}.get(type(left).__name__, type(undone(X)).__name__)
                left, right = left.args[0], s.simplify(undone(right))
                self.say("Undo it with {name} on both sides.", self.both(left, right), name=name)
            else:
                return None
        return [right]

    def angles(self, left, right, deep):
        """sin(…) = 1/2"""
        inside, kind = left.args[0], type(left)
        x = self.x
        if not right.is_real or not whole_powers(inside, x) or s.degree(inside, x) != 1:
            raise Stuck
        turn = 2 * s.pi
        if kind is not s.tan and abs(right) > 1:
            self.say("A sine or cosine is never more than 1 or less than −1.")
            return []
        if kind is s.sin:
            first = s.asin(right)
            places = [first, s.pi - first]
            self.say("One angle with this sine is {one}. The other one is π − {first} = {two}.", one=first, two=s.simplify(s.pi - first), first=self.shape.held(first, tight=first.is_negative))
        elif kind is s.cos:
            first = s.acos(right)
            places = [first, -first]
            self.say("One angle with this cosine is {one}. The other one is its opposite, {two}.", one=first, two=-first)
        else:
            first, turn = s.atan(right), s.pi
            places = [first]
            self.say("One angle with this tangent is {one}.", one=first)
        places = list(dict.fromkeys(places))
        if len(places) == 2 and s.simplify((places[0] - places[1]) / turn).is_Integer:
            places.pop()
        elif len(places) == 2 and s.simplify(2 * (places[0] - places[1]) / turn).is_Integer:              # twice in each turn
            turn = turn / 2
            places.pop()
        out = [place + turn * n for place in places]
        self.say("After each {turn}, it's the same again. n is any whole number.", ["row", *[bit for at, value in enumerate(out) for bit in ([",   "] * bool(at) + [self.both(inside, value)])]], turn=turn)
        if inside == x:
            return out
        a, b = inside.coeff(x), inside.subs(x, 0)
        solved = [s.expand((value - b) / a) for value in out]
        self.say("Now solve for {x}.", self.side_by_side(x, solved), x=x)
        return solved

    def logs(self, left, right, deep):
        """ln x + ln(x − 1) = ln 2"""
        x = self.x
        e = s.expand(left - right)
        parts = [part for part in s.Add.make_args(e) if part.has(x)]
        if len(parts) < 2 or not all(part.atoms(s.log) and part.as_independent(s.log)[0].is_Rational and isinstance(part.as_independent(s.log)[1], s.log) for part in parts):
            return None
        fixed = -(e - s.Add(*parts))
        inside = s.Integer(1)
        share = parts[0].as_independent(s.log)[0]
        share = s.Abs(share)
        for part in parts:
            k, inner = part.as_independent(s.log)
            if not (k / share).is_Integer:
                return None
            inside *= inner.args[0] ** (k / share)
        self.check = True
        left, right = share * s.log(inside), s.logcombine(fixed, force=True)
        self.say("Put the logarithms together: adding them multiplies what's inside.", self.both(left, right))
        if share != 1:
            right = s.simplify(right / share)
            self.say("Divide both sides by {what}.", self.both(s.log(inside), right), what=share)
        left, right = inside, s.simplify(s.exp(right))
        self.say("Undo the logarithm: raise {base} to the power of both sides.", self.both(left, right), base="e")
        return self.solve(left, right, deep + 1)

    def powers(self, left, right, deep):
        """2ˣ = 3^(x − 1): the logarithm brings the powers down."""
        x = self.x

        def taken(e):
            e = s.powsimp(e)
            total = s.Integer(0)
            for part in s.Mul.make_args(e):
                base, high = part.as_base_exp()
                if part.has(x):
                    if base.has(x) or not whole_powers(high, x) or not base.is_positive:
                        return None
                    total += high * s.log(base)
                elif part.is_positive:
                    total += s.log(part)
                else:
                    return None
            return total
        if left.is_Add or right.is_Add or not (left.has(x) and right.has(x)):
            return None
        a, b = taken(left), taken(right)
        if a is None or b is None:
            return None
        self.say("Take the logarithm on both sides. It brings the powers down.", self.both(a, b), base="e")
        e = s.Poly(s.expand(a - b), x)
        if e.degree() != 1:
            return self.solve(s.expand(a), s.expand(b), deep + 1)
        value = s.simplify(-e.nth(0) / e.nth(1))
        self.say("Put {x} on one side, and divide by what's in front of it.", self.both(x, value), x=x)
        return [value]

    def bars(self, left, right, deep):
        """|x − 1| = 2x: once as it is, and once turned round."""
        x = self.x
        e = left - right
        bars = [part for part in e.atoms(s.Abs) if part.has(x)]
        if not bars or len(bars) > 2 or any(not whole_powers(part.args[0], x) for part in bars):
            return None
        one = bars[0]
        front = s.expand(e).coeff(one)
        other = s.expand(e - front * one)
        if not front.is_number or other.has(one):
            return None
        value = s.simplify(-other / front)
        if left != one or right != value:
            self.say("Put what's between the bars on its own.", self.both(one, value))
        self.check, out = True, []
        if len(bars) == 2 and isinstance(value, s.Abs):
            value = value.args[0]
        elif value.atoms(s.Abs):
            return None
        for way in (value, s.expand(-value)):
            self.say("What's between the bars is this, or its opposite.", self.both(one.args[0], way))
            gap = s.expand(one.args[0] - way)
            out += self.nothing_left(gap) if gap.is_number else self.solve(one.args[0], way, deep + 1)
        return out

    def root(self, left, right, deep):
        """√(x + 3) = x − 3"""
        x = self.x
        e = s.expand(left - right)
        roots = [part for part in e.atoms(s.Pow) if part.has(x) and part.exp == s.Rational(1, 2)]
        if not roots or len(roots) > 2:
            return None
        one = max(roots, key=s.count_ops)
        front = e.coeff(one)
        other = s.expand(e - front * one)
        if not front.is_number or other.has(one):
            return None
        value = s.simplify(-other / front)
        if left != one or right != value:
            self.say("Put the root on its own.", self.both(one, value))
        self.check = True
        new = one.base, s.expand(value ** 2)
        self.say("Square both sides.", self.both(*new), n="2")
        return self.solve(*new, deep + 1)


def equation(shape, rule, x, answers):
    """The steps to these answers, or None. answers may have the letter n in them, for any whole number."""
    real = s.Symbol(x.name, real=True)
    way = Solving(shape, real)
    found = way.run(rule.lhs.subs(x, real), rule.rhs.subs(x, real))

    def places(values):
        out = []
        for value in values:
            for k in range(-8, 9) if value.has(n) else (0,):
                at = number(value.subs(n, k))
                if not value.has(n) or abs(at) < 9:
                    if not any(abs(at - other) < 1e-8 * max(1, abs(at)) for other in out):
                        out.append(at)
        return sorted(out, key=lambda v: (round(v.real, 7), round(v.imag, 7)))
    one, two = places(found), places(answers)
    if len(one) != len(two) or any(abs(a - b) > 1e-6 * max(1, abs(a)) for a, b in zip(one, two)):
        raise Stuck
    return way.list


# Several equations

class Together(Steps):
    """x + y = 5, x − y = 1"""
    TEXTS_ = {"in": "Put that into the other equation."}

    def linear(self, rules, letters):
        """Take one away from the other until each has only one letter left."""
        rows = [[s.expand(rule.lhs - rule.rhs).coeff(v) for v in letters] + [-s.expand(rule.lhs - rule.rhs).subs({v: 0 for v in letters})] for rule in rules]

        def written(row):
            return s.Eq(s.Add(*[c * v for c, v in zip(row, letters)]), row[-1], evaluate=False)

        def show():
            return ["lines", [[self.shape(written(row)), f"({at + 1})"] for at, row in enumerate(rows)]]
        self.say("Write the equations below each other, with the letters on the left.", show())
        done = 0
        for column, letter in enumerate(letters):
            best = next((at for at in range(done, len(rows)) if abs(rows[at][column]) == 1), next((at for at in range(done, len(rows)) if rows[at][column] != 0), None))
            if best is None:
                raise Stuck
            if best != done:
                rows[best], rows[done] = rows[done], rows[best]
                self.say("Swap equations {one} and {two}.", show(), one=str(done + 1), two=str(best + 1))
            for at in range(done + 1, len(rows)):
                times = rows[at][column] / rows[done][column]
                if times != 0:
                    rows[at] = [s.expand(v - times * w) for v, w in zip(rows[at], rows[done])]
                    if not any(rows[at][:-1]):
                        if rows[at][-1] != 0:
                            self.say("Take {times} × equation {one} away from equation {two}." if times != 1 else "Take equation {one} away from equation {two}.", show(), times=times, one=str(done + 1), two=str(at + 1))
                            self.say("The last line can never be true. So there's no solution.")
                            return {}
                        raise Stuck
                    if times == 1:
                        self.say("Take equation {one} away from equation {two}. {letter} is gone there.", show(), one=str(done + 1), two=str(at + 1), letter=letter)
                    elif times == -1:
                        self.say("Add equation {one} to equation {two}. {letter} is gone there.", show(), one=str(done + 1), two=str(at + 1), letter=letter)
                    elif times.could_extract_minus_sign():
                        self.say("Add {times} × equation {one} to equation {two}. {letter} is gone there.", show(), times=-times, one=str(done + 1), two=str(at + 1), letter=letter)
                    else:
                        self.say("Take {times} × equation {one} away from equation {two}. {letter} is gone there.", show(), times=times, one=str(done + 1), two=str(at + 1), letter=letter)
            done += 1
        known = {}
        for at in range(len(letters) - 1, -1, -1):
            line, letter = rows[at], letters[at]
            value = s.simplify((line[-1] - s.Add(*[c * known[v] for c, v in zip(line[at + 1:-1], letters[at + 1:])])) / line[at])
            if known and any(line[at + 1:-1]):
                self.say("Put what's known into equation {one}, and solve it for {letter}.", self.side_by_side(letter, [value]), one=str(at + 1), letter=letter)
            else:
                self.say("Solve equation {one} for {letter}.", self.side_by_side(letter, [value]), one=str(at + 1), letter=letter)
            known[letter] = value
        return known

    def putting_in(self, rules, letters):
        """One equation says what a letter is. Put that into the other."""
        self.say("These are the equations.", ["lines", [[self.shape(rule)] for rule in rules]])
        for at, rule in enumerate(rules):
            e = s.expand(rule.lhs - rule.rhs)
            for letter in reversed(letters):
                front = e.coeff(letter)
                if e.is_polynomial(letter) and s.degree(e, letter) == 1 and front.is_number and front != 0:
                    other = next(v for v in letters if v != letter)
                    value = s.expand(-(e - front * letter) / front)
                    self.say("One equation says what {letter} is.", self.both(letter, value), letter=letter)
                    new = rules[1 - at]
                    left, right = new.lhs.subs(letter, value), new.rhs.subs(letter, value)
                    way = Solving(self.shape, other)
                    values = way.run(left, right)
                    way.list[0] = way.list[0] | {"say": self.TEXTS_["in"]}
                    self.list += way.list
                    out = []
                    for found in values:
                        two = s.simplify(value.subs(other, found))
                        self.say("With this, {letter} follows from the first step.", ["row", self.side_by_side(other, [found]), ",   ", self.side_by_side(letter, [two])], letter=letter)
                        out.append({other: found, letter: two})
                    return out
        raise Stuck


def system(shape, rules, letters, answers):
    way = Together(shape)
    letters = list(letters)
    try:
        linear = all(s.Poly(rule.lhs - rule.rhs, *letters).total_degree() == 1 for rule in rules)
    except s.PolynomialError:
        linear = False
    if linear and len(rules) == len(letters) <= 4:
        found = way.linear(rules, letters)
        found = [found] if found else []
    elif len(rules) == len(letters) == 2:
        found = way.putting_in(rules, letters)
    else:
        raise Stuck

    def places(all_):
        return sorted(((tuple((round(z.real, 7) + 0.0, round(z.imag, 7) + 0.0) for z in (number(one[v]) for v in letters))) for one in all_))
    if len(found) != len(answers) or any(set(one) != set(letters) for one in answers) or any(abs(a - b) > 1e-5 for one, two in zip(places(found), places(answers)) for p, q in zip(one, two) for a, b in zip(p, q)):
        raise Stuck
    return way.list


# Derivatives

class Deriving(Steps):
    """Which rule comes when."""
    KNOWN = {s.sin: "The derivative of sin is cos.", s.cos: "The derivative of cos is −sin.", s.tan: "The derivative of tan is 1 + tan².", s.exp: "eˣ is its own derivative.", s.log: "The derivative of ln x is 1/x.",
             s.asin: "The derivative of sin⁻¹ is 1/√(1 − x²).", s.acos: "The derivative of cos⁻¹ is −1/√(1 − x²).", s.atan: "The derivative of tan⁻¹ is 1/(1 + x²).", s.sinh: "The derivative of sinh is cosh.", s.cosh: "The derivative of cosh is sinh.",
             s.tanh: "The derivative of tanh is 1 − tanh².", s.Abs: "The derivative of |x| is 1 right of zero and −1 left of it."}

    def __init__(self, shape, x):
        super().__init__(shape)
        self.x, self.known = x, {}

    def shown(self, e, value):
        return ["row", self.shape(s.Derivative(e, self.x, evaluate=False)), " = ", self.shape(value) if not isinstance(value, list) else value]

    def derive(self, e):
        """The derivative, with its steps before it."""
        x = self.x
        if e in self.known:
            return self.known[e]
        self.known[e] = found = self.rule(e)
        if not same(found, s.diff(e, x)):
            raise Stuck
        return found

    def easy(self, e):
        """Nothing to explain: 5, x, 3x."""
        return not e.has(self.x) or e == self.x or e.is_Mul and e.coeff(self.x).is_number and e == e.coeff(self.x) * self.x

    def rule(self, e):
        x = self.x
        if not e.has(x):
            return s.Integer(0)
        if self.easy(e):
            return s.diff(e, x)
        if e.is_Add:
            parts = e.as_ordered_terms()
            if all(self.easy(part) or self.plain_power(part) for part in parts):
                value = s.Add(*[s.diff(part, x) for part in parts])
                self.say("Take each part on its own. In each, the power comes down in front and gets one smaller." if any(self.plain_power(part) for part in parts) else "Take each part on its own. A number on its own goes away.", self.shown(e, value))
                return value
            self.say("Take each part on its own.", self.shown(e, ["row", *[bit for at, part in enumerate(parts) for bit in ([" + "] * bool(at) + [self.shape(s.Derivative(part, x, evaluate=False))])]]))
            value = s.Add(*[self.derive(part) for part in parts])
            self.say("Add the parts.", self.shown(e, value))
            return value
        if e.is_Mul:
            fixed, rest = e.as_independent(x, as_Add=False)
            if self.plain_power(e):
                value = s.diff(e, x)
                self.say("The power comes down in front and gets one smaller.", self.shown(e, value))
                return value
            above, below = s.fraction(rest)
            if fixed != 1:
                inner = self.derive(rest)
                value = fixed * inner
                self.say("The number in front, {what}, stays.", self.shown(e, value), what=fixed)
                return value
            if below.has(x):
                if not above.has(x):
                    return self.outer(e, below ** -1 if above == 1 else None)
                self.say("It's a fraction: (u/v)′ = (u′·v − u·v′)/v², with u above and v below.", ["row", ["letter", "u"], " = ", self.shape(above), ",   ", ["letter", "v"], " = ", self.shape(below)])
                one, two = self.derive(above), self.derive(below)
                self.pair(one, two)
                value = (one * below - above * two) / below ** 2
                self.say("Put it together.", self.shown(e, ["frac", self.minus(one, below, above, two), ["sup", self.shape.held(below, tight=True), "2"]]))
                return value
            parts = rest.as_ordered_factors()
            u, v = parts[0], s.Mul(*parts[1:])
            self.say("It's a product: (u·v)′ = u′·v + u·v′.", ["row", ["letter", "u"], " = ", self.shape(u), ",   ", ["letter", "v"], " = ", self.shape(v)])
            one, two = self.derive(u), self.derive(v)
            self.pair(one, two)
            value = one * v + u * two
            self.say("Put it together.", self.shown(e, value))
            return value
        return self.outer(e)

    def pair(self, one, two):
        self.say("These are the two derivatives.", ["row", ["letter", "u"], "′ = ", self.shape(one), ",   ", ["letter", "v"], "′ = ", self.shape(two)])

    def minus(self, a, b, c, d):
        return ["row", self.shape(a * b), " − ", self.shape.held(c * d) if (c * d).is_Add or (c * d).could_extract_minus_sign() else self.shape(c * d)]

    def plain_power(self, e):
        """3x⁴ or √x"""
        fixed, rest = e.as_independent(self.x, as_Add=False)
        return fixed.is_number and rest.is_Pow and rest.base == self.x and rest.exp.is_number

    def outer(self, e, instead=None):
        """A function of something: the chain rule."""
        x = self.x
        e = instead if instead is not None else e
        if e.is_Pow or isinstance(e, s.exp):
            base, high = e.as_base_exp()
            if not high.has(x):
                if base == x:
                    value = s.diff(e, x)
                    self.say("The power comes down in front and gets one smaller.", self.shown(e, value))
                    return value
                u = s.Symbol("u", positive=True)
                return self.chain(e, base, u ** high, "The power comes down in front and gets one smaller.")
            if not base.has(x):
                if base == s.E and high == x:
                    self.say(self.KNOWN[s.exp], self.shown(e, e))
                    return e
                if high == x:
                    value = e * s.log(base)
                    self.say("The derivative of a power like {what} is itself times the logarithm of {base}.", self.shown(e, value), what=e, base=base)
                    return value
                return self.chain(e, high, base ** s.Symbol("u"), self.KNOWN[s.exp] if base == s.E else "A power of {base} gives itself times the logarithm of {base}.", base=base)
            self.say("Write it as a power of e first.", ["row", self.shape(e), " = ", ["sup", "e", self.shape(high * s.log(base))]])
            inner = self.derive(high * s.log(base))
            value = e * inner
            self.say("eˣ is its own derivative, times that of the power.", self.shown(e, value))
            return value
        if type(e) in self.KNOWN and len(e.args) == 1:
            inside = e.args[0]
            u = s.Symbol("u", real=True)
            if inside == x:
                value = s.diff(e, x).rewrite(s.Abs) if not isinstance(e, s.Abs) else s.diff(e, x)
                self.say(self.KNOWN[type(e)], self.shown(e, value))
                return value
            return self.chain(e, inside, type(e)(u), self.KNOWN[type(e)])
        raise Stuck

    def chain(self, e, inside, outer, known, **facts):
        u = next(iter(outer.free_symbols))
        slope = s.diff(outer, u)
        self.say("It's one function inside another: take the outer one first, then multiply by the derivative of the inside.", ["row", ["letter", "u"], " = ", self.shape(inside)])
        self.say(known, ["row", self.shape(s.Derivative(outer.subs(u, s.Symbol("u")), s.Symbol("u"), evaluate=False)), " = ", self.shape(slope.subs(u, s.Symbol("u")))], **facts)
        inner = self.derive(inside)
        if self.easy(inside):
            self.say("The derivative of the inside.", ["row", ["letter", "u"], "′ = ", self.shape(inner)])
        value = slope.subs(u, inside) * inner
        self.say("Multiply the two.", self.shown(e, value))
        return value


def derivative(shape, e, x, count, answer):
    way = Deriving(shape, x)
    for turn in range(count):
        if turn:
            way.say("Now the derivative of that.")
        found = way.derive(e)
        better = min((found, s.simplify(found), s.factor(found) if found.is_polynomial(x) is False else found), key=s.count_ops)
        if turn == count - 1 and same(better, answer):
            better = answer
        if better != found:
            way.say("Make it simpler.", way.shown(e, better))
        e = better
    if not same(e, answer) or not way.list:
        raise Stuck
    return way.list


# Integrals

class Integrating(Steps):
    TEXTS_ = {"SinRule": "The integral of sin is −cos.", "CosRule": "The integral of cos is sin.", "ExpRule": "A power like this stays, divided by the logarithm of its base.", "ReciprocalRule": "The integral of 1/x is ln|x|.",
             "ArctanRule": "This is known: it gives tan⁻¹.", "ArcsinRule": "This is known: it gives sin⁻¹.", "Sec2Rule": "The integral of 1/cos² is tan.", "Csc2Rule": "The integral of 1/sin² is −cot.", "SecTanRule": "The integral of sec·tan is sec.",
             "CscCotRule": "The integral of csc·cot is −csc.", "SinhRule": "The integral of sinh is cosh.", "CoshRule": "The integral of cosh is sinh."}

    def __init__(self, shape):
        super().__init__(shape)
        self.deep = 0

    def shown(self, rule, value):
        return ["row", self.shape(s.Integral(rule.integrand, rule.variable)), " = ", value if isinstance(value, list) else self.shape(value)]

    def go(self, rule):
        self.deep += 1
        if self.deep > 40:
            raise Stuck
        kind = type(rule).__name__
        work = getattr(self, "do_" + kind, None)
        value = rule.eval()
        if value.has(s.Integral) or not same(s.diff(value, rule.variable), rule.integrand):
            raise Stuck
        value = s.expand(value) if value.is_polynomial(rule.variable) else value
        if work:
            work(rule, value)
        elif kind in self.TEXTS_:
            whole = getattr(rule, "base", None) == s.E
            self.say("eˣ is its own integral." if whole else self.TEXTS_[kind], self.shown(rule, self.bars(value, rule)))
        elif isinstance(rule, by_hand.AtomicRule) and "DontKnow" not in kind:
            self.say("This one is known.", self.shown(rule, self.bars(value, rule)))
        else:
            raise Stuck
        return value

    @staticmethod
    def bars(value, rule):
        if rule.integrand.has(s.log):
            return value
        return value.replace(s.log, lambda inside: s.log(inside if inside.is_positive or not inside.free_symbols or isinstance(inside, s.Abs) else s.Abs(inside)))

    def do_ConstantRule(self, rule, value):
        self.say("The integral of a number is that number times {x}.", self.shown(rule, value), x=rule.variable)

    def do_PowerRule(self, rule, value):
        self.say("Make the power one bigger, and divide by it.", self.shown(rule, value))

    do_NestedPowRule = do_PowerRule

    def do_ConstantTimesRule(self, rule, value):
        self.go(dataclasses.replace(rule.substep, integrand=rule.other))        # SymPy sometimes writes the first formula there
        self.say("The number in front, {what}, stays.", self.shown(rule, self.bars(value, rule)), what=rule.constant)

    def do_AddRule(self, rule, value):
        easy = all(type(part).__name__ in ("PowerRule", "ConstantRule") or type(part).__name__ == "ConstantTimesRule" and type(part.substep).__name__ in ("PowerRule", "ConstantRule") for part in rule.substeps)
        if easy:
            self.say("Take each part on its own: make its power one bigger, and divide by it.", self.shown(rule, value))
            return
        self.say("Take each part on its own.", self.shown(rule, ["row", *[bit for at, part in enumerate(rule.substeps) for bit in ([" + "] * bool(at) + [self.shape(s.Integral(part.integrand, part.variable))])]]))
        for part in rule.substeps:
            self.go(part)
        self.say("Add the parts.", self.shown(rule, self.bars(value, rule)))

    def do_URule(self, rule, value):
        x, w = rule.variable, s.Symbol("w")
        inner = rule.substep
        if x == w:
            raise Stuck
        self.say("Write w for {what}. Then dw = {slope} d{x}.", ["row", self.shape(s.Integral(rule.integrand, x)), " = ", self.shape(s.Integral(inner.integrand.subs(rule.u_var, w), w))], what=rule.u_func, slope=s.diff(rule.u_func, x), x=x)
        self.go(self.renamed(inner, rule.u_var, w))
        self.say("Put {what} back in for w.", self.shown(rule, self.bars(value, rule)), what=rule.u_func)

    @staticmethod
    def renamed(rule, old, new):
        """The same rules, with the letter w instead of SymPy's own."""
        def swap(v):
            if isinstance(v, s.Basic):
                return v.subs(old, new)
            if isinstance(v, by_hand.Rule):
                return dataclasses.replace(v, **{f.name: swap(getattr(v, f.name)) for f in dataclasses.fields(v)})
            if isinstance(v, (list, tuple)):
                return type(v)(swap(w) for w in v)
            return v
        return swap(rule)

    def do_PartsRule(self, rule, value):
        x = rule.variable
        u, dv = rule.u, rule.dv
        self.say("Integrate by parts: ∫ u·v′ = u·v − ∫ u′·v.", ["row", ["letter", "u"], " = ", self.shape(u), ",   ", ["letter", "v"], "′ = ", self.shape(dv)])
        v = self.go(rule.v_step)
        self.say("These are the other two.", ["row", ["letter", "u"], "′ = ", self.shape(s.diff(u, x)), ",   ", ["letter", "v"], " = ", self.shape(v)])
        if rule.second_step is None:
            raise Stuck
        self.say("Put them in. What's left is simpler.", self.shown(rule, ["row", self.shape(u * v), " − ", self.shape(s.Integral(rule.second_step.integrand, x))]))
        self.go(rule.second_step)
        self.say("Put it together.", self.shown(rule, self.bars(value, rule)))

    def do_CyclicPartsRule(self, rule, value):
        x = rule.variable
        parts, sign, e = [], 1, rule.integrand
        for part in rule.parts_rules:
            v = part.v_step.eval()
            self.say("Integrate by parts: ∫ u·v′ = u·v − ∫ u′·v.", ["row", ["letter", "u"], " = ", self.shape(part.u), ",   ", ["letter", "v"], "′ = ", self.shape(part.dv), ",   ", ["letter", "v"], " = ", self.shape(v)])
            parts.append(sign * part.u * v)
            e = -s.diff(part.u, x) * v
            self.say("What's left to integrate.", self.shape(s.Integral(s.simplify(e), x)))
            sign *= -1
        self.say("Now the first integral is there again. Put it on one side, and divide.", self.shown(rule, value))

    def do_RewriteRule(self, rule, value):
        self.say("Write it another way first.", ["row", self.shape(rule.integrand), " = ", self.shape(rule.rewritten)])
        self.go(rule.substep)
        self.say("So this is the integral.", self.shown(rule, self.bars(value, rule)))

    do_CompleteSquareRule = do_RewriteRule

    def do_AlternativeRule(self, rule, value):
        """Several ways: the shortest that can be shown."""
        best = None
        for other in rule.alternatives[:4]:
            way = Integrating(self.shape)
            way.deep = self.deep
            try:
                way.go(other)
            except Stuck:
                continue
            if best is None or len(way.list) < len(best):
                best = way.list
        if best is None:
            raise Stuck
        self.list += best
        if len(self.list) > MOST:
            raise Stuck

    def do_TrigSubstitutionRule(self, rule, value):
        self.say("Write {x} as {what}. Then the root goes away.", ["row", self.shape(s.Integral(rule.rewritten, rule.theta))], x=rule.variable, what=rule.func)
        self.go(rule.substep)
        self.say("Go back to {x}.", self.shown(rule, self.bars(value, rule)), x=rule.variable)

    def do_PiecewiseRule(self, rule, value):
        raise Stuck


def integral(shape, e, x, ends, answer):
    way = Integrating(shape)
    start = by_hand.integral_steps(e, x)
    if start.contains_dont_know():
        raise Stuck
    found = way.go(start)
    if not ends:
        if not same(s.diff(found, x), s.diff(answer, x)):
            raise Stuck
        way.say("Every number C can be added: its derivative is 0.", ["row", shape(s.Integral(e, x)), " = ", shape(answer), " + C"])
        return way.list
    low, high = ends
    found = way.bars(found, start)
    if low.is_infinite or high.is_infinite:
        tops = [s.limit(found, x, end, "-" if end == high else "+") for end in (high, low)]
        way.say("An end is infinite: see where the value goes there.", ["row", *[bit for at, (end, value) in enumerate(zip((high, low), tops)) for bit in ([",   "] * bool(at) + [["row", ["under", "lim", ["row", shape(x), "→", shape(end)]], " ", shape.held(found), " = ", shape(value)]])]])
    else:
        tops = [s.simplify(found.subs(x, end)) for end in (high, low)]
        if any(not top.is_finite for top in tops):
            raise Stuck
        # It must not jump on the way
        for k in range(1, 40):
            at = low + (high - low) * s.Rational(k, 40)
            if not math.isfinite(abs(number(e.subs(x, at)))):
                raise Stuck
        way.say("Put in the upper end, {high}, and the lower end, {low}.", ["row", *[bit for at, (end, value) in enumerate(zip((high, low), tops)) for bit in ([",   "] * bool(at) + [["row", ["letter", "F"], ["paren", shape(end)], " = ", shape(value)]])]], high=high, low=low)
    total = s.simplify(tops[0] - tops[1])
    if not same(total, answer):
        raise Stuck
    way.say("Take the lower from the upper.", ["row", shape(s.Integral(e, (x, low, high))), " = ", shape(tops[0]), " − ", shape.held(tops[1]), " = ", shape(answer)])
    return way.list


# Limits

def limit(shape, e, x, to, side, answer):
    way = Steps(shape)
    whole = lambda f: s.Limit(f, x, to, side if side in "+-" else "+")            # noqa: E731

    def shown(f, value=None):
        return ["row", shape(whole(f)), *([" = ", shape(value)] if value is not None else [])]

    def go(f, deep=0):
        if deep > 5:
            raise Stuck
        f = s.powdenest(f)
        above, below = s.fraction(s.together(f)) if not f.has(s.exp) or not f.is_Mul else s.fraction(f)
        if not to.is_infinite:
            low, high = below.subs(x, to), above.subs(x, to)
            if low.is_finite and low != 0 and high.is_finite and f.subs(x, to).is_finite:
                value = s.simplify(f.subs(x, to))
                way.say("Put in {to} for {x}.", shown(f, value), to=to, x=x)
                return value
        if below == 1 and not to.is_infinite:
            raise Stuck
        if f.is_rational_function(x):
            if to.is_infinite:
                high = max(s.degree(above, x), s.degree(below, x)) if below.has(x) else 0
                if not high:
                    raise Stuck
                high = s.degree(below, x)
                new = [s.expand(s.expand(part) / x ** high) for part in (above, below)]
                way.say("Divide everything by {what}, the highest power below.", ["row", ["under", "lim", ["row", shape(x), "→", shape(to)]], " ", ["frac", shape(new[0]), shape(new[1])]], what=x ** high)
                value = s.limit(f, x, to)
                way.say("Everything like 1/{x} goes to 0.", shown(f, value), x=x)
                return value
            new = s.cancel(f)
            if s.count_ops(new) < s.count_ops(f) and below.subs(x, to) == 0 == above.subs(x, to):
                way.say("Above and below both become 0. So both have {what} as a factor.", ["row", shape(f), " = ", ["frac", shape(s.factor(above)), shape(s.factor(below))]], what=x - to)
                way.say("Shorten the fraction.", shown(new))
                return go(new, deep + 1)
        if below == 1:
            raise Stuck
        ends = [s.limit(part, x, to, side if side in "+-" else "+") for part in (above, below)]
        if ends[0] == 0 == ends[1] or all(end.is_infinite for end in ends):
            new = [s.diff(part, x) for part in (above, below)]
            way.say("Above and below both go to 0. Then the derivatives have the same limit (L'Hôpital)." if ends[0] == 0 else "Above and below both go to ∞. Then the derivatives have the same limit (L'Hôpital).",
                    ["row", shape(whole(f)), " = ", ["under", "lim", ["row", shape(x), "→", shape(to)]], " ", ["frac", shape(new[0]), shape(new[1])]])
            return go(min((new[0] / new[1], s.simplify(new[0] / new[1])), key=s.count_ops), deep + 1)
        if all(end.is_finite for end in ends) and ends[1] != 0:
            value = s.simplify(ends[0] / ends[1])
            way.say("Above it goes to {above}, and below to {below}.", shown(f, value), above=ends[0], below=ends[1])
            return value
        if ends[0].is_finite and ends[1].is_infinite:
            way.say("Above it goes to {above}, and below to ∞. So the fraction goes to 0.", shown(f, s.Integer(0)), above=ends[0])
            return s.Integer(0)
        raise Stuck
    way.say("This is the limit.", shown(e))
    found = go(e)
    if found != answer and not (found.is_finite and answer.is_finite and same(found, answer)):
        raise Stuck
    return way.list


# Formulas

def factor(shape, e, answer):
    way = Steps(shape)
    letters = sorted(e.free_symbols, key=lambda v: v.name)
    x = letters[0]
    e = s.expand(e)
    way.say("This is the formula.", e)
    share, rest = s.factor_terms(e).as_independent(*letters, as_Add=False)
    whole = s.gcd_terms(e)
    outside = s.Integer(1)
    if whole.is_Mul:
        outside = s.Mul(*[part for part in whole.args if not part.is_Add])
        inside = s.expand(e / outside)
        if outside != 1 and outside != -1:
            way.say("Every part has {what} in it. Take it out.", ["row", shape.held(outside), "·", ["paren", shape(inside)]], what=outside)
        else:
            outside, inside = s.Integer(1), e
    else:
        inside = e
    if len(letters) == 1:
        poly = s.Poly(inside, x)
        a = poly.LC()
        if poly.degree() == 2 and all(c.is_Integer for c in poly.all_coeffs()):
            _a, b, c = poly.all_coeffs()
            if b == 0 and c < 0 and s.sqrt(a).is_Integer and s.sqrt(-c).is_Integer:
                way.say("It's a² − b², and that's (a + b)·(a − b).", ["row", *([shape.held(outside), "·"] if outside != 1 else []), ["paren", shape(s.sqrt(a) * x + s.sqrt(-c))], "·", ["paren", shape(s.sqrt(a) * x - s.sqrt(-c))]])
            elif a == 1 and s.sqrt(b ** 2 - 4 * c).is_Integer:
                r = s.sqrt(b ** 2 - 4 * c)
                one, two = (b + r) / 2, (b - r) / 2
                way.say("Which two numbers give {product} when multiplied and {sum} when added? {one} and {two}.", None, product=c, sum=b, one=one, two=two)
            elif s.sqrt(b ** 2 - 4 * a * c).is_Integer:
                r = s.sqrt(b ** 2 - 4 * a * c)
                one, two = (b + r) / 2, (b - r) / 2
                way.say("Which two numbers give a·c = {product} when multiplied and b = {sum} when added? {one} and {two}. Split the middle with them.", ["row", shape(a * x ** 2), *[bit for v in (one, two) for bit in (" − " if v < 0 else " + ", shape(abs(v) * x))], " − " if c < 0 else " + ", str(abs(c))],
                        product=a * c, sum=b, one=one, two=two)
        elif poly.degree() > 2:
            for value, _k in sorted(s.roots(poly, filter="Q").items(), key=lambda pair: (abs(pair[0]), pair[0]))[:4]:
                poly_, rest_ = s.div(poly, s.Poly(x - value, x))
                if poly.degree() > 2 and rest_.is_zero:
                    way.say("Trying numbers: {value} makes it zero. So {what} is a factor. Divide by it.", ["row", ["paren", shape(x - value)], "·", ["paren", shape(poly_.as_expr())]], value=s.Eq(x, value, evaluate=False), what=x - value)
                    poly = poly_
    if len(way.list) < 2 or not same(answer, e):
        raise Stuck
    way.say("That's the answer.", answer)
    return way.list


def square(shape, e, x):
    """x² + 6x + 2 = (x + 3)² − 7. Gives (the steps, the answer)."""
    poly = s.Poly(e, x)
    if poly.degree() != 2:
        raise Stuck
    a, b, c = poly.all_coeffs()
    way = Steps(shape)
    way.say("This is the formula.", s.expand(e))
    half = b / (2 * a)
    if a != 1:
        way.say("Take {what} out of the parts with {x}.", ["row", shape.held(a), "·", ["paren", shape(x ** 2 + b / a * x)], *([" − ", shape(-c)] if c.could_extract_minus_sign() else [" + ", shape(c)] if c != 0 else [])], what=a, x=x)
    if b == 0:
        raise Stuck
    way.say("Half of {b} is {half}, and its square is {square}. Add that and take it away again.", ["row", *([shape.held(a), "·"] if a != 1 else []), ["paren", ["row", shape(x ** 2 + b / a * x + half ** 2), " − ", shape(half ** 2)]] if a != 1 else ["row", shape(x ** 2 + b / a * x + half ** 2), " − ", shape(half ** 2)],
            *([" − ", shape(-c)] if c.could_extract_minus_sign() else [" + ", shape(c)] if c != 0 else [])], b=b / a, half=half, square=half ** 2)
    answer = a * (x + half) ** 2 + s.simplify(c - a * half ** 2)
    way.say("The first three parts are a square.", answer)
    if not same(answer, e):
        raise Stuck
    return way.list, answer


def division(shape, above, below, x):
    """Long division of formulas. Gives (the steps, the quotient, what's left)."""
    way = Steps(shape)
    a, b = s.Poly(above, x), s.Poly(below, x)
    if b.is_zero or a.degree() < b.degree() or a.degree() > 12:
        raise Stuck
    way.say("Divide {above} by {below}.", None, above=a.as_expr(), below=b.as_expr())
    out, rest = s.Integer(0), a
    while not rest.is_zero and rest.degree() >= b.degree():
        part = s.LC(rest) / s.LC(b) * x ** (rest.degree() - b.degree())
        gone = s.Poly(part * b.as_expr(), x)
        new = rest - gone
        way.say("{first} ÷ {lead} = {part}. Take {part}·({below}) = {gone} away.", ["row", ["paren", shape(rest.as_expr())], " − ", ["paren", shape(gone.as_expr())], " = ", shape(new.as_expr())], first=s.LT(rest), lead=s.LT(b), part=part, below=b.as_expr(), gone=gone.as_expr())
        out, rest = out + part, new
    if s.expand(out * below + rest.as_expr() - above) != 0:
        raise Stuck
    return way.list, out, rest.as_expr()


# Sums with numbers

class Counting(Steps):
    """2 + 3 × (4 − 1)²: one thing after the other. It reads the tree that the calculator reads."""
    SIGNS = {"+": (1, " + "), "−": (1, " − "), "×": (2, " × "), "⋅": (2, " × "), "÷": (2, " ÷ "), "^": (4, "")}

    def show(self, node, inside=0, right=False):
        kind = node[0]
        if kind == "value":
            made = self.shape(node[1])
            return ["paren", made] if inside and (node[1] < 0 or not node[1].is_Integer and inside > 1) else made
        if kind == "neg":
            return ["paren", ["row", "−", self.show(node[1], 3)]] if inside else ["row", "−", self.show(node[1], 2)]
        if kind == "√":
            return ["root", self.show(node[1]), None]
        level, sign = self.SIGNS[kind]
        if kind == "^":
            return ["sup", self.show(node[1], 5), self.show(node[2])]
        made = ["row", self.show(node[1], level), sign, self.show(node[2], level, True)]
        return ["paren", made] if level < inside or right and level == inside else made

    def value(self, node):
        kind = node[0]
        if kind == "neg":
            return -node[1][1]
        if kind == "√":
            return s.sqrt(node[1][1])
        a, b = node[1][1], node[2][1]
        if kind == "÷" and b == 0 or kind == "^" and (not b.is_Integer or abs(b) > 12 or a == 0 and b <= 0):
            raise Stuck
        return {"+": lambda: a + b, "−": lambda: a - b, "×": lambda: a * b, "⋅": lambda: a * b, "÷": lambda: a / b, "^": lambda: a ** b}[kind]()

    def ready(self, node, deep=0, inside=0):
        """What to do first: (how urgent, where): brackets, then powers, then × and ÷, then + and −, from left to right."""
        if node[0] == "value":
            return None
        parts = [self.ready(part, deep + self.wrapped(node, at), at) for at, part in enumerate(node[1:], 1)]
        found = [(rank, (at, *place)) for at, one in enumerate(parts, 1) if one for rank, place in [one]]
        if found:
            return max(found, key=lambda pair: (pair[0], [-v for v in pair[1]]))
        return (deep, self.SIGNS.get(node[0], (3, ""))[0]), ()

    def wrapped(self, node, at):
        part, level = node[at], self.SIGNS.get(node[0], (3, ""))[0]
        own = self.SIGNS.get(part[0], (9, ""))[0]
        return int(own < level or at == 2 and own == level and node[0] != "^" or node[0] == "√" or node[0] == "^" and at == 2)

    def run(self, tree):
        self.say("This is the sum.", self.show(tree))
        while tree[0] != "value":
            (_deep, _level), place = self.ready(tree)
            node = tree
            for at in place:
                node = node[at]
            value = self.value(node)
            if not value.is_Rational or max(abs(value.p), value.q) > 10 ** 12:
                raise Stuck
            text = self.in_words(node)
            tree = self.put(tree, place, ("value", value))
            self.say(*text[:1], self.show(tree), **text[1])
        return tree[1]

    def in_words(self, node):
        if node[0] == "neg":
            return "Mind the sign.", {}
        if node[0] == "√":
            return "The square root of {a} is {result}.", {"a": node[1][1], "result": self.value(node)}
        a, b, value = node[1][1], node[2][1], self.value(node)
        if node[0] in "+−" and not (a.is_Integer and b.is_Integer):
            below = s.ilcm(a.q, b.q)
            if a.q != b.q:
                one, two = (["frac", str(v.p * (below // v.q)), str(below)] for v in (a, b))
                return "Give both fractions the same number below: {sum}.", {"sum": flat(["row", one, f" {node[0]} ", two, " = ", self.shape(value)])}
        if node[0] == "÷" and not (a.is_Integer and b.is_Integer):
            return "Dividing by a fraction is multiplying by it turned over: {sum}.", {"sum": flat(["row", self.shape(a), " × ", self.shape(1 / b), " = ", self.shape(value)])}
        made = ["sup", self.shape.held(a, tight=True), self.shape(b)] if node[0] == "^" else ["row", self.show(node[1], 1), self.SIGNS[node[0]][1], self.show(node[2], 1)]
        return "{sum}", {"sum": flat(["row", made, " = ", self.shape(value)])}

    def put(self, tree, place, new):
        if not place:
            return new
        parts = list(tree)
        parts[place[0]] = self.put(tree[place[0]], place[1:], new)
        return tuple(parts)


def counting(shape, tree, answer):
    count = 0

    def turned(node):
        nonlocal count
        kind = node[0]
        if kind == "number":
            return "value", s.Rational(str(node[1]))
        if kind == "neg" and node[1][0] == "number":
            return "value", -s.Rational(str(node[1][1]))
        if kind == "÷" and node[1][0] == "number" == node[2][0]:           # 3/4 is a fraction, not something to do
            a, b = (s.Rational(str(v[1])) for v in node[1:])
            if a.is_Integer and b.is_Integer and b != 0 and not (a / b).is_Integer:
                return "value", a / b
        if kind not in ("neg", "√", *Counting.SIGNS):
            raise Stuck
        count += 1
        return kind, *(turned(part) for part in node[1:])
    tree = turned(tree)
    if not 2 <= count <= 14 and not (count == 1 and tree[0] in "+−×÷" and any(v[0] == "value" and not v[1].is_Integer for v in tree[1:])):
        raise Stuck
    way = Counting(shape)
    if way.run(tree) != answer:
        raise Stuck
    return way.list


def divisor(shape, a, b, answer):
    """Euclid's way to the greatest common divisor."""
    way = Steps(shape)
    a, b = max(abs(a), abs(b)), min(abs(a), abs(b))
    if not b or b > 10 ** 15:
        raise Stuck
    way.say("Divide the larger number by the smaller one, and see what's left. Go on with the smaller one and what's left.")
    while b:
        way.say("{a} = {times} × {b} + {rest}", None, a=str(a), b=str(b), times=str(a // b), rest=str(a % b))
        a, b = b, a % b
    if a != answer:
        raise Stuck
    way.say("Nothing is left. So the last number that was divided by is the answer: {a}.", None, a=str(a))
    return way.list


# Matrices

def determinant(shape, m, answer):
    way = Steps(shape)
    a = [[shape.held(v) for v in m.row(k)] for k in range(m.rows)]
    if m.rows == 2:
        way.say("From top left to bottom right, minus from top right to bottom left.", ["row", a[0][0], "·", a[1][1], " − ", a[0][1], "·", a[1][0], " = ", shape(answer)])
        found = m[0, 0] * m[1, 1] - m[0, 1] * m[1, 0]
    elif m.rows == 3:
        k = max(range(3), key=lambda k: (sum(1 for v in m.row(k) if v == 0), -k))
        way.say("Go along row {n}. Each number is multiplied by the small determinant that's left without its row and column. The signs change like on a chessboard.", m, n=str(k + 1))
        found, parts = s.Integer(0), []
        for c in range(3):
            small, sign = m.minor_submatrix(k, c), (-1) ** (k + c)
            if m[k, c] == 0:
                continue
            value = small.det()
            way.say("For {what}:", ["row", "−" if sign < 0 else "", shape.held(m[k, c]), "·", ["bars", ["matrix", [[shape(small[i, j]) for j in range(2)] for i in range(2)]]], " = ", "−" if sign < 0 else "", shape.held(m[k, c]), "·", shape.held(value), " = ", shape(s.expand(sign * m[k, c] * value))], what=m[k, c])
            found += sign * m[k, c] * value
            parts.append(s.expand(sign * m[k, c] * value))
        way.say("Add them.", ["row", *[bit for at, part in enumerate(parts) for bit in ([" + "] * bool(at) + [shape.held(part)])], " = ", shape(answer)])
    else:
        raise Stuck
    if s.simplify(found - answer) != 0:
        raise Stuck
    return way.list


def rows(shape, m, answer, split=None):
    """Row by row to the reduced form. split: from which column on the inverse grows."""
    way = Steps(shape)
    if m.has(s.Symbol) and m.free_symbols:
        raise Stuck
    m = m.as_mutable()
    way.say("Write the matrix, and the one with only 1 on the diagonal beside it." if split else "This is the matrix.", m.copy())
    top = 0
    for c in range(split or m.cols):
        best = next((r for r in range(top, m.rows) if abs(m[r, c]) == 1), next((r for r in range(top, m.rows) if m[r, c] != 0), None))
        if best is None:
            continue
        if best != top:
            m.row_swap(best, top)
            way.say("Swap rows {one} and {two}.", m.copy(), one=str(top + 1), two=str(best + 1))
        if m[top, c] != 1:
            factor_ = m[top, c]
            m[top, :] = m[top, :] / factor_
            way.say("Divide row {one} by {what}.", m.copy(), one=str(top + 1), what=factor_)
        for r in range(m.rows):
            if r != top and m[r, c] != 0:
                times = m[r, c]
                m[r, :] = m[r, :] - times * m[top, :]
                if times < 0:
                    way.say("Row {two} + {times} × row {one}.", m.copy(), one=str(top + 1), two=str(r + 1), times=-times)
                else:
                    way.say("Row {two} − {times} × row {one}.", m.copy(), one=str(top + 1), two=str(r + 1), times=times)
        top += 1
        if top == m.rows:
            break
    if split:
        way.say("On the right is the inverse.", answer)
        m = m[:, split:]
    if s.simplify(m - answer) != s.zeros(*answer.shape) or len(way.list) < 2:
        raise Stuck
    return way.list


# Statistics

def spread(shape, values):
    """Average, and how far the values are from it. Gives the steps for the average, the median and the standard deviation."""
    count = len(values)
    if count > 12:
        raise Stuck
    total = sum(values)
    mean = total / count
    plus = lambda parts: ["row", *[bit for at, part in enumerate(parts) for bit in ([" + "] * bool(at) + [part if isinstance(part, list) else shape.held(part)])]]            # noqa: E731
    one = Steps(shape)
    one.say("Add all the numbers.", ["row", plus(values), " = ", shape(total)])
    one.say("Divide by how many there are: {n}.", equals(["frac", shape(total), str(count)], shape(mean)), n=str(count))
    two = Steps(shape)
    there = sorted(values)
    two.say("Put the numbers in order.", shape(there))
    if count % 2:
        two.say("The one in the middle is the median.", there[count // 2])
    else:
        a, b = there[count // 2 - 1:count // 2 + 1]
        two.say("Two are in the middle. The median is halfway between them.", ["row", ["frac", plus([a, b]), "2"], " = ", shape((a + b) / 2)])
    three = Steps(shape)
    three.say("The average is {mean}.", None, mean=mean)
    three.say("How far is each number from it? Square that.", plus([["sup", ["paren", ["row", shape(v), " − ", shape.held(mean)]], "2"] for v in values]))
    squares = sum((v - mean) ** 2 for v in values)
    three.say("Add the squares.", squares)
    three.say("Divide by one less than how many there are: {n}. That's the variance of a sample.", equals(["frac", shape(squares), str(count - 1)], shape(squares / (count - 1))), n=str(count - 1))
    three.say("Take the square root.", equals(["root", shape(squares / (count - 1)), None], shape(s.sqrt(squares / (count - 1)))))
    return one.list, two.list, three.list


def best_line(shape, xs, ys, answer):
    way, x = Steps(shape), s.Symbol("x")
    a, b = sum(xs) / len(xs), sum(ys) / len(ys)
    way.say("The averages are {x} and {y}.", None, x=a, y=b)
    up, across = sum((v - a) * (w - b) for v, w in zip(xs, ys)), sum((v - a) ** 2 for v in xs)
    way.say("For each pair, multiply how far x and y are from their averages. Added up, that's {up}.", None, up=up)
    way.say("The squares of how far x is from its average add up to {across}.", None, across=across)
    slope = up / across
    way.say("The slope is one divided by the other.", equals(["frac", shape(up), shape(across)], shape(slope)))
    way.say("The line goes through the averages.", ["row", ["letter", "b"], " = ", shape(b), " − ", shape.held(slope), "·", shape.held(a), " = ", shape(b - slope * a)])
    if s.simplify(slope * x + b - slope * a - answer) != 0:
        raise Stuck
    way.say("That's the answer.", ["row", ["letter", "y"], " = ", shape(answer)])
    return way.list
