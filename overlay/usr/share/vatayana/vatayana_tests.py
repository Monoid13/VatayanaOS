"""Statistical tests in the calculator's Algebra: t, z, χ² and F, from lists of numbers or from their averages."""
import re

import mpmath
import sympy as s

import vatayana_algebra as algebra
import vatayana_symbols as more
from vatayana_calculator import Problem, no_answer

# How the values of a summary may be written, such as mean = 52, μ = 50, s = 5, n = 30
NAMES = {"mean": "x̄ x̅ mean average xbar m", "wanted": "μ μ₀ μ0 mu mu0", "spread": "s sd stdev", "true": "σ sigma", "count": "n", "share": "p̂ phat", "other": "p p0 p₀"}
MEANING = {word: name for name, words in NAMES.items() for word in words.split()}


class Tests:
    """Part of vatayana_algebra's Work."""

    def verdict(self, p, title="p value"):
        """How likely such a difference is by chance alone, and what people usually make of it."""
        yield self.card(title, s.Float(str(p), 6) if p > 1e-300 else "0", note="How likely a difference this big would be by chance alone")
        yield self.card("Significant at 5%?", ["word", "Yes" if p < .05 else "No"], note=None if p < .05 else "This doesn't prove that there's no difference")

    def summary(self):
        """mean = 52, μ = 50, s = 5, n = 30"""
        found = {}
        for part in self.q.cut(self.q.text):
            name, equals, value = part.partition("=")
            name = re.sub(r"\s", "", name.lower())
            if not equals or name not in MEANING:
                raise Problem("Write it like this: mean = 52, μ = 50, σ = 5, n = 30", unfinished=True)
            found[MEANING[name]] = self.q.read(value)
        return found

    def do_ztest(self):
        facts = self.summary()
        if not {"mean", "wanted", "true", "count"} <= facts.keys():
            raise Problem("Write it like this: mean = 52, μ = 50, σ = 5, n = 30", unfinished=True)
        if not facts["true"] > 0 or not facts["count"] > 0:
            raise no_answer()
        z = algebra.simple((facts["mean"] - facts["wanted"]) * s.sqrt(facts["count"]) / facts["true"])
        yield self.card("z value", ["row", self.shape(z), *self.near(z)])
        yield from self.verdict(2 * more.Chance("n", [s.Integer(0), s.Integer(1)]).above(abs(s.N(z, 20))))
        far = more.Chance("n", [s.Integer(0), s.Integer(1)]).border(mpmath.mpf("0.975")) * facts["true"] / s.sqrt(facts["count"])
        yield self.around_average(facts["mean"], far)

    def around_average(self, centre, far):
        return self.card("The true average is between", ["row", self.shape(s.N(centre - far, 8)), " ", ["word", "and"], " ", self.shape(s.N(centre + far, 8))], note="With 95% certainty")

    def t_summary(self):
        facts = self.summary()
        if not {"mean", "wanted", "spread", "count"} <= facts.keys():
            raise Problem("Write it like this: mean = 52, μ = 50, s = 5, n = 30", unfinished=True)
        if not facts["spread"] > 0 or not facts["count"] > 1:
            raise no_answer()
        yield from self.t_from((facts["mean"] - facts["wanted"]), facts["spread"] ** 2 / facts["count"], facts["count"] - 1)
        far = more.Chance("t", [facts["count"] - 1]).border(mpmath.mpf("0.975")) * facts["spread"] / s.sqrt(facts["count"])
        yield self.around_average(facts["mean"], far)

    def t_from(self, gap, part, free):
        if not part:
            raise no_answer()
        t = s.N(gap / s.sqrt(part), 15)
        yield self.card("t value", s.Float(t, 8))
        yield self.card("Degrees of freedom", free if free.is_Integer else s.Float(free, 6))
        yield from self.verdict(2 * more.t_below(-abs(mpmath.mpf(str(t))), mpmath.mpf(str(free))))

    def do_ttest(self):
        """ttest [5, 6, 7], 5 compares with a number; ttest [5, 6, 7], [6, 7, 9] compares two samples."""
        if "=" in self.q.text:
            yield from self.t_summary()
            return
        (a, *others), rest = self.lists(1)
        part = more.variance(a) / len(a)
        if others:
            other = more.variance(others[0]) / len(others[0])
            both, gap = part + other, more.mean(a) - more.mean(others[0])
            free = s.N(both ** 2 / (part ** 2 / (len(a) - 1) + other ** 2 / (len(others[0]) - 1)), 15) if both else s.Integer(1)
        elif rest:
            both, gap, free = part, more.mean(a) - rest[0], s.Integer(len(a) - 1)
        else:
            raise Problem("Write two lists like this: [1, 2, 3], [2, 4, 7]", unfinished=True)
        yield from self.t_from(gap, both, free)

    def do_paired(self):
        """The same people twice: only the differences count."""
        (a, b, *_), _rest = self.lists(2)
        if len(a) != len(b):
            raise Problem("Both lists need the same number of values")
        gaps = s.Matrix([[x - y for x, y in zip(a, b)]])
        yield self.card("Average difference", ["row", self.shape(more.mean(gaps)), *self.near(more.mean(gaps))])
        yield from self.t_from(more.mean(gaps), more.variance(gaps) / len(gaps), s.Integer(len(gaps) - 1))

    def do_anova(self):
        """Are the averages of several groups the same?"""
        groups, _rest = self.lists(2)
        everyone = [v for group in groups for v in group]
        count, kinds = len(everyone), len(groups)
        centre = sum(everyone) / count
        among = sum(len(group) * (more.mean(group) - centre) ** 2 for group in groups)
        inside = sum((v - more.mean(group)) ** 2 for group in groups for v in group)
        if count <= kinds or not inside:
            raise no_answer()
        f = algebra.simple((among / (kinds - 1)) / (inside / (count - kinds)))
        yield self.card("F value", ["row", self.shape(f), *self.near(f)])
        yield self.card("Degrees of freedom", self.shape([s.Integer(kinds - 1), s.Integer(count - kinds)]))
        yield from self.verdict(more.Chance("f", [s.Integer(kinds - 1), s.Integer(count - kinds)]).above(f))
        part = algebra.simple(among / (among + inside))
        yield self.card("How much the groups explain", ["row", ["sup", ["letter", "η"], "2"], " = ", self.shape(part), *self.near(part)])

    def do_chitest(self):
        """[[10, 20], [30, 40]]: do rows and columns depend on each other? Or [seen], [expected]"""
        text = self.q.text.strip()
        if text.startswith("[["):
            table = self.q.read(text)
            if min(table.shape) < 2 or any(not v.is_real or v < 0 for v in table):
                raise no_answer()
            total = sum(table)
            rows, columns = [sum(table[i, :]) for i in range(table.rows)], [sum(table[:, j]) for j in range(table.cols)]
            if 0 in rows or 0 in columns:
                raise no_answer()
            seen = list(table)
            hoped = [rows[i] * columns[j] / total for i in range(table.rows) for j in range(table.cols)]
            free = (table.rows - 1) * (table.cols - 1)
        else:
            (a, *others), _rest = self.lists(1)
            seen, hoped = list(a), list(others[0]) if others else [sum(a) / len(a)] * len(a)
            if len(seen) != len(hoped):
                raise Problem("Both lists need the same number of values")
            if any(v <= 0 for v in hoped):
                raise no_answer()
            if sum(hoped) != sum(seen):                         # shares, such as 1/4, 1/2, 1/4
                hoped = [v * sum(seen) / sum(hoped) for v in hoped]
            free = len(seen) - 1
        value = algebra.simple(sum((o - e) ** 2 / e for o, e in zip(seen, hoped)))
        yield self.card("χ² value", ["row", self.shape(value), *self.near(value)])
        yield self.card("Degrees of freedom", str(free))
        yield from self.verdict(more.Chance("chi2", [s.Integer(free)]).above(value))
        yield self.card("Expected", s.Matrix(table.rows, table.cols, hoped) if text.startswith("[[") else self.shape(hoped))
        if any(v < 5 for v in hoped):
            yield self.card("Note", ["word", "Some expected numbers are below 5, so this is only a rough answer"])

    def shares(self, text):
        """55 of 100 and 45 of 100"""
        return [(self.q.read(part[1]), self.q.read(part[2])) for part in re.finditer(r"(\d+)\s*(?:of|out of|von|de|sur|/)\s*(\d+)", text)]

    def do_proptest(self):
        """55 of 100, 50% or 55 of 100 and 45 of 100"""
        there = self.shares(self.q.text)
        if not 1 <= len(there) <= 2 or any(not 0 <= k <= size or size == 0 for k, size in there):
            raise Problem("Write it like this: 55 of 100, 50%", unfinished=True)
        if len(there) == 2:
            (a, m), (b, k) = there
            both = (a + b) / (m + k)
            gap, part = a / m - b / k, both * (1 - both) * (1 / m + 1 / k)
        else:
            rest = [part for part in self.q.cut(re.sub(r"\d+\s*(?:of|out of|von|de|sur|/)\s*\d+|p\s*=", "", self.q.text).strip(" ,;")) if part]
            wanted = self.q.read(rest[0]) if rest else s.Rational(1, 2)
            if not 0 < wanted < 1:
                raise no_answer()
            ((a, m),) = there
            gap, part = a / m - wanted, wanted * (1 - wanted) / m
        if not part:
            raise no_answer()
        z = algebra.simple(gap / s.sqrt(part))
        for k, size in there:
            yield self.card("Share", ["row", self.shape(k / size), *self.near(k / size)])
        yield self.card("z value", ["row", self.shape(z), *self.near(z)])
        yield from self.verdict(2 * more.Chance("n", [s.Integer(0), s.Integer(1)]).above(abs(s.N(z, 20))))

    def do_corrtest(self):
        """Is the correlation more than chance?"""
        (a, b, *_), _rest = self.lists(2)
        if len(a) != len(b):
            raise Problem("Both lists need the same number of values")
        if len(a) < 3 or not more.variance(a) or not more.variance(b):
            raise no_answer()
        r = algebra.simple(more.correlation(a, b))
        yield self.card("Correlation", ["row", ["letter", "r"], " = ", self.shape(r), *self.near(r)])
        if abs(r) == 1:
            yield from self.verdict(mpmath.mpf(0))
            return
        yield from self.t_from(r, (1 - r ** 2) / (len(a) - 2), s.Integer(len(a) - 2))

    def do_confidence(self):
        """confidence [5, 6, 7], 95% or confidence 55 of 100, 95%"""
        there = self.shares(self.q.text) if "[" not in self.q.text else []
        if there:
            rest = re.sub(r"\d+\s*(?:of|out of|von|de|sur|/)\s*\d+", "", self.q.text, count=1).strip(" ,;")
            a, rest = None, [self.q.read(rest)] if rest else []
        else:
            (a, *_), rest = self.lists(1)
        share = rest[0] if rest else s.Rational(95, 100)
        share = share / 100 if 1 < share < 100 else share           # 95 means 95%
        if not 0 < share < 1:
            raise no_answer()
        half = (1 + mpmath.mpf(str(s.N(share, 18)))) / 2
        if there:                                                   # Wilson's way, which is also right for few and for rare
            k, size = there[0]
            if not 0 <= k <= size or not size:
                raise no_answer()
            z = more.Chance("n", [s.Integer(0), s.Integer(1)]).border(half)
            part = k / size
            centre = (part + z ** 2 / (2 * size)) / (1 + z ** 2 / size)
            far = z * s.sqrt(part * (1 - part) / size + z ** 2 / (4 * size ** 2)) / (1 + z ** 2 / size)
            yield self.card("The true share is between", ["row", self.shape(s.N((centre - far) * 100, 6)), "% ", ["word", "and"], " ", self.shape(s.N((centre + far) * 100, 6)), "%"])
        else:
            size, centre = len(a), more.mean(a)
            far = more.Chance("t", [s.Integer(size - 1)]).border(half) * s.sqrt(more.variance(a) / size)
            yield self.card("The true average is between", ["row", self.shape(s.N(centre - far, 8)), " ", ["word", "and"], " ", self.shape(s.N(centre + far, 8))])
        yield self.card("How sure", ["row", self.shape(share * 100), "%"])
        yield self.card("Average" if a is not None else "Share", ["row", self.shape(centre if a is not None else part), *self.near(centre if a is not None else part)])
