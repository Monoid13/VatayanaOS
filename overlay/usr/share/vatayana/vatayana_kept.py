"""Values and functions that someone keeps in the calculator's Algebra: a := 5, f(x) := x² + 1, A := [[1, 2], [3, 4]].

The window keeps them as they were typed, and sends them along with each question. Here, they're found in it by their names.
Letters with a small number, such as x₁, are read here too.
"""
import re

import sympy as s

import vatayana_symbols as more
from vatayana_calculator import FUNCTIONS, SAME, Problem, unfinished

LETTER = "A-Za-zα-ωΑ-Ω"
NAME = rf"[{LETTER}](?:[{LETTER}0-9₀-₉]|_(?=[0-9A-Za-z])){{0,15}}"
SETS = re.compile(rf"(?:let\s+)?({NAME})\s*(?:\(\s*([a-zα-ω](?:\s*[,;]\s*[a-zα-ω])*)\s*\))?\s*(?::=|≔)\s*(.*)", re.S)
LETS = re.compile(rf"let\s+({NAME})\s*(?:\(\s*([a-zα-ω](?:\s*[,;]\s*[a-zα-ω])*)\s*\))?\s*=\s*(.+)", re.S | re.I)
PLAIN = re.compile(r"([fghFGH])\s*\(\s*([a-zα-ω](?:\s*[,;]\s*[a-zα-ω])*)\s*\)\s*=(?!=)\s*([^=<>≤≥≠]+)", re.S)        # f(x) = x² can't mean anything else
RUN = re.compile(rf"\d[eE][+\-−]?\d+|[{LETTER}][{LETTER}0-9₀-₉_]*")
BELOW = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
MOST = 60                       # that can be kept
DEEPEST = 12                    # f uses g, which uses h, and so on


def neat(name):
    """v_0 and v0 are v₀."""
    found = re.fullmatch(rf"([{LETTER}])_?([0-9]+|[₀-₉]+)", name)
    return found[1] + found[2].translate(BELOW) if found else name


def taken(name):
    """What it already means, if anything."""
    return name in ("e", "i", "π", "d") or len(name) > 1 and name.lower() in {*FUNCTIONS, *SAME, *more.CALLS, "mod", "ans", "and", "or", "not", "xor", "for", "from", "to", "at", "pi", "inf", "infinity", "let"}


def read(text, kept):
    """(name, letters, what it is) if the text keeps something, else None."""
    found = SETS.fullmatch(text) or LETS.fullmatch(text)
    if not found and (found := PLAIN.fullmatch(text)):
        letters = re.findall(r"[a-zα-ω]", found[2])
        inside = {part for run in re.findall(rf"[{LETTER}]+", found[3]) if run.lower() not in FUNCTIONS for part in run}
        if found[1] in kept and (not inside & set(letters) or any(re.search(rf"(?<![{LETTER}]){name}'*\s*\(", found[3]) for name, one in kept.items() if one["of"])):
            return None                         # f(x) = 3, when f is known: that's an equation
        if re.search(rf"(?<![{LETTER}]){found[1]}'*\s*\(", found[3]):
            return None
    if not found:
        return None
    name, letters, what = neat(found[1]), re.findall(r"[a-zα-ω]", found[2] or ""), found[3].strip()
    if taken(name):
        raise Problem("“{name}” already means something else. Choose another name.", name=name)
    if len(set(letters)) != len(letters):
        raise unfinished()
    return name, letters, what


def good(kept):
    """What the window sent, without anything odd."""
    out = {}
    for name, one in list(kept.items())[:MOST] if isinstance(kept, dict) else []:
        if re.fullmatch(NAME, name) and (name == "ans" or not taken(name)) and isinstance(one, dict) and isinstance(one.get("is"), str) and isinstance(one.get("of", []), list) and all(
                isinstance(letter, str) and re.fullmatch("[a-zα-ω]", letter) for letter in one.get("of", [])):
            out[name] = {"of": one.get("of", []), "is": one["is"][:4000]}
    return out


class Kept:
    """The names in one question."""

    def __init__(self, question, kept, known):
        self.question, self.all, self.known = question, good(kept), known          # known: what the reader knows without them
        self.used, self.free, self.here, self.marks, self.deep = [], set(), [{}], {}, 0

    def mark(self, key, make):
        """The letter that stands for it. The same one each time, because there aren't many."""
        key = key, self.question.real
        if key not in self.marks:
            self.marks[key] = self.question.stand_in(make())
        return self.marks[key]

    def swap(self, text, numbered=()):
        """Puts a letter in the place of each name."""
        out, at = [], 0
        while found := RUN.search(text, at):
            out.append(text[at:found.start()])
            run, at = found[0], found.end()
            if run[0].isdigit():                # 2E5 is a number
                out.append(run)
                continue
            while run:
                if not re.match(rf"[{LETTER}]", run):
                    out.append(run)
                    break
                typed = self.first(run, numbered)
                name = neat(typed) if neat(typed) in self.all else typed
                if name in self.here[-1]:
                    out.append(self.question.stand_in(self.here[-1][name]))
                elif name in self.all and name not in self.free:
                    made, more_ = self.meaning(name, run[len(typed):] + text[at:])
                    out.append(made)
                    if more_:                   # it went on in brackets
                        text, at, run = run[len(typed):] + text[at:], more_, ""
                        break
                elif re.fullmatch(rf"[{LETTER}](?:_?[0-9]+|[₀-₉]+)", name):
                    letter = name[0].lower() + name[1:].lstrip("_").translate(BELOW)
                    out.append(self.mark(letter, lambda letter=letter: s.Symbol(letter, real=self.question.real or None)))
                else:
                    out.append(name)
                run = run[len(typed):]
        return "".join(out) + text[at:]

    def first(self, run, numbered):
        """The name that a run of letters starts with. The longest counts, and kept ones before others."""
        mine = [name for name in (*self.here[-1], *(name for name in self.all if name not in self.free)) if run.startswith(name)]
        if run in mine:
            return run
        if found := re.match("log(?:₂|2|10)", run, re.I):
            return found[0]
        words = re.match(rf"[{LETTER}]+", run)[0]
        if words.lower() in self.known and len(words) > 1:
            return words
        if small := re.match(rf"[{LETTER}](?:_[0-9]+|[₀-₉]+|[0-9]+)", run):
            if neat(small[0]) in self.all and neat(small[0]) not in self.free:
                return small[0]
            if small[0] not in mine and (small[0][0] in self.all or "_" in small[0] or small[0][-1] in "₀₁₂₃₄₅₆₇₈₉" or small[0][0].lower() in numbered):
                return small[0]
        theirs = max((name for name in self.known if words.lower().startswith(name)), key=len, default=words[0])
        best = max(mine, key=len, default="")
        return best if len(best) >= len(theirs) and best else run[:len(theirs)]

    def meaning(self, name, rest):
        """What stands for a kept value or function, and how far its brackets went."""
        one = self.all[name]
        if name not in self.used:
            self.used.append(name)
        if not one["of"]:
            return self.mark(name, lambda: self.body(one["is"], {})), 0
        q = self.question
        primes = re.match(r"'*", rest)[0]
        if (inside := q.bracket(rest, len(primes))) is None:
            if len(one["of"]) > 1 or not primes:          # f alone, as in “derivative of f”
                return self.mark(name, lambda: self.body(one["is"], {}, one["of"])), 0
            letter = s.Symbol(one["of"][0], real=q.real or None)
            return q.stand_in(self.body(one["is"], {}, one["of"]).diff(letter, len(primes))), len(primes)
        text, end = inside
        values = [q.read(part) for part in q.cut(text)]
        if len(values) != len(one["of"]):
            raise unfinished() if len(values) < len(one["of"]) else Problem("There are too many values in {name}", name=name)
        if primes:
            if len(values) > 1:
                raise Problem("This only works with one letter")
            letter = s.Symbol(one["of"][0], real=q.real or None)
            return q.stand_in(self.body(one["is"], {}, one["of"]).diff(letter, len(primes)).subs(letter, values[0])), end
        return q.stand_in(self.body(one["is"], dict(zip(one["of"], values)))), end

    def body(self, text, here, letters=()):
        self.deep += 1
        if self.deep > DEEPEST:
            raise Problem("These use each other in a circle: {names}", names=", ".join(self.used))
        self.here.append(here | {letter: s.Symbol(letter, real=self.question.real or None) for letter in letters})
        try:
            return self.question.read(self.question.neat(text))
        finally:
            self.here.pop()
            self.deep -= 1

    def said(self):
        """a = 5,  f(x) = x² + 1"""
        return ",   ".join(name + (f"({', '.join(self.all[name]['of'])})" if self.all[name]["of"] else "") + " = " + self.all[name]["is"] for name in self.used)
