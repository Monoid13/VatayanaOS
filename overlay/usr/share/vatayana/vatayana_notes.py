"""What a note of the Notes app is, without a window: a sheet of cells with text, formulas and pictures, its sums, and its file.

What's written in a cell is a list of characters and boxes. A box is a formula's part with places to write in: {"k": "frac", "s": [above, below]}.
Those places are such lists again. A picture is {"k": "image", "f": its name, "w": how wide, "h": how high}. The file is a zip with note.json and
the pictures. It can come from anyone, so everything in it is checked.
"""
import hashlib
import json
import math
import os
import re
import statistics
import tempfile
import zipfile
from pathlib import Path

ENDING = ".vnote"
ROWS, COLUMNS = 5000, 200           # the largest sheet
DEEPEST, LONGEST = 12, 20000        # boxes inside boxes, and characters in a cell
BIGGEST, MOST = 400 << 20, 40 << 20     # bytes of a note, and of one picture or its text
WIDE, HIGH, LETTERS = 140, 28, 12   # a new column, a new row, and points
WIDEST = 1600

# Each box: how many places it has, and which one takes what was selected. Tables have as many as they like, and "c" columns.
BOXES = {"frac": (2, 0), "pow": (2, 0), "low": (2, 0), "both": (3, 0), "stagger": (3, 0), "sup": (1, 0), "sub": (1, 0), "pre": (3, 2), "root": (1, 0), "nroot": (2, 1),
         "big": (3, 2), "bigon": (2, 1), "plainbig": (1, 0), "int": (4, 2), "inton": (3, 1), "plainint": (2, 0), "under": (2, 1),
         "diff": (2, 1), "ndiff": (3, 2), "partial": (5, 4), "ints": (7, 4), "at": (3, 0), "fence": (1, 0), "two": (2, 0), "three": (3, 0), "over": (1, 0), "braced": (2, 0),
         "above": (2, 1), "below": (2, 1), "arrow": (1, 0), "arrows": (2, 0), "table": (0, 0), "cases": (0, 0)}
# These have as many variables as someone likes: how many places each one takes. "partial" has x and its power for each, and then what's differentiated.
# "ints" has the ends of each integral, then what's integrated, and then what by.
MORE, MOST_VARIABLES = {"partial": 2, "ints": 3}, 20
FENCES = {"round": "()", "square": "[]", "curly": "{}", "line": "||", "double": "‖‖", "floor": "⌊⌋", "ceil": "⌈⌉", "angle": "⟨⟩", "half": "[)", "other": "(]", "open": "][", "white": "⟦⟧", "near": "⌊⌉", "bra": "⟨|", "ket": "|⟩", "none": ("", "")}
OVERS = {"hat": "\u0302", "bar": "\u0305", "vec": "\u20d7", "dot": "\u0307", "ddot": "\u0308", "dddot": "\u20db", "tilde": "\u0303", "check": "\u030c", "breve": "\u0306", "ring": "\u030a",
         "line": "\u0332", "cancel": "\u0338", "box": "", "bold": "", "bars": "\u033f", "left": "\u20d6", "both": "\u20e1", "arc": "\u0311", "wave": "\u0330", "angle": ""}
SIGNS = {"big": "∑∏∐⋃⋂⋁⋀⨁⨂⨀⨄", "int": "∫∬∭∮∯∰⋯", "arrow": "→←↔⇒⇐⇔↦↪⇌=", "change": "d∂Dδ", "between": "|,:"}
SIGNS |= {"bigon": SIGNS["big"], "plainbig": SIGNS["big"], "inton": SIGNS["int"], "plainint": SIGNS["int"], "arrows": SIGNS["arrow"], "diff": SIGNS["change"], "ndiff": SIGNS["change"],
          "two": SIGNS["between"], "three": SIGNS["between"]}
WORDS = ("lim", "lim sup", "lim inf", "max", "min", "sup", "inf", "arg max", "arg min", "ess sup", "colim")       # with something below them


# What's written in a cell

def box(kind, *places, **more):
    count = BOXES[kind][0]
    return {"k": kind, **more, "s": [list(place) for place in places] or [[] for _place in range(count)]}


def table(rows, columns, fence="square"):
    return {"k": "table", "c": columns, "e": fence, "s": [[] for _place in range(rows * columns)]}


def variables(item):
    """How many a box has that can have any number of them, or 0."""
    each, places = MORE.get(item["k"]), len(item["s"]) - 1
    return places // each if each and places % each == 0 and places // each <= MOST_VARIABLES else 0


def order(powers):
    """What the order of a derivative comes to: 3 and 7 make 10, n and n+1 make 2n+1, and nothing counts as 1. Anything else is written with + between."""
    letters, number, texts = {}, 0, []
    for power in powers:
        text = "".join(power).replace(" ", "").replace("−", "-") if all(isinstance(x, str) for x in power) else "?"
        texts.append(text)
        if not text:
            number += 1
        elif re.fullmatch(r"[-+]?(?:\d{1,9}[^\W\d_]?|[^\W\d_])(?:[-+](?:\d{1,9}[^\W\d_]?|[^\W\d_]))*", text):
            for sign, many, letter in re.findall(r"([-+]?)(\d*)([^\W\d_]?)", text)[:-1]:
                much = int(many or 1) * (-1 if sign == "-" else 1)
                if letter:
                    letters[letter] = letters.get(letter, 0) + much
                else:
                    number += much
        else:
            letters = None
            break
    if letters is None:
        out = []
        for power in powers:
            out += ["+"] * bool(out) + (list(power) or ["1"])
        return out
    out = "".join(("+" if much > 0 else "−") + (str(abs(much)) if abs(much) != 1 else "") + letter for letter, much in letters.items() if much)
    if number or not out:
        out += ("+" if number >= 0 else "−") + str(abs(number))
    return list(out.removeprefix("+"))


def is_picture(item):
    return isinstance(item, dict) and item["k"] == "image"


def checked(row, pictures=(), deep=0):
    """What a file or the clipboard says is in a cell, with only what makes sense. Texts become single characters."""
    out = []
    if not isinstance(row, list) or deep > DEEPEST:
        return out
    for item in row:
        if isinstance(item, str):
            out += [" " if x.isspace() and (x != "\n" or deep) else x for x in item if x.isprintable() or x.isspace() or x in "\u200c\u200d"]
        elif isinstance(item, dict):
            kind, places = item.get("k"), item.get("s")
            if kind == "image" and not deep:
                size = [item.get("w"), item.get("h")]
                if item.get("f") in pictures and all(type(x) in (int, float) and 1 <= x <= 20000 for x in size):
                    out.append({"k": "image", "f": item["f"], "w": size[0], "h": size[1]})
            elif isinstance(kind, str) and kind in BOXES and isinstance(places, list):
                made, count = {"k": kind}, BOXES[kind][0]
                if kind in ("table", "cases"):
                    columns = item.get("c")
                    if type(columns) is not int or not 1 <= columns <= 30 or not 0 < len(places) <= 900 or len(places) % columns:
                        continue
                    made["c"] = columns
                    if type(item.get("v")) is int and 0 < item["v"] < columns:
                        made["v"] = item["v"]       # a line before this column
                elif kind in MORE:
                    if not variables({"k": kind, "s": places}):
                        continue
                elif len(places) != count:
                    continue
                for key, among in (("e", tuple(FENCES) if kind in ("table", "fence", "two", "three") else tuple(OVERS) if kind == "over" else ("over", "under") if kind == "braced" else ()),
                                   ("g", WORDS if kind == "under" else tuple(SIGNS.get(kind, "")))):
                    if among:
                        made[key] = item[key] if isinstance(item.get(key), str) and item[key] in among else among[0]
                out.append({**made, "s": [checked(place, pictures, deep + 1) for place in places]})
        if len(out) >= LONGEST:
            break
    return out[:LONGEST]


def packed(row):
    """The same, with characters beside each other as one text: shorter in the file."""
    out = []
    for item in row:
        if isinstance(item, dict):
            out.append({**item, "s": [packed(place) for place in item["s"]]} if "s" in item else item)
        elif out and isinstance(out[-1], str):
            out[-1] += item
        else:
            out.append(item)
    return out


def pictures_in(row):
    return {item["f"] for item in row if is_picture(item)}


def inside(text):
    """In brackets, unless it's one number or letter."""
    return text if re.fullmatch(r"\w*|\(.*\)", text) and text.count("(") < 2 else f"({text})"


def plain(row):
    """What's in a cell as one line of text, for other programs and for screen readers."""
    out = ""
    for item in row:
        if isinstance(item, str):
            out += item
            continue
        kind = item["k"]
        if kind == "image":
            continue
        s, sign, ends = [plain(place) for place in item["s"]], item.get("g", ""), FENCES.get(item.get("e"), ("", ""))
        if kind == "table":
            out += "[" + ", ".join("[" + ", ".join(line) + "]" for line in lines(s, item["c"])) + "]"
        elif kind == "cases":
            out += "{" + "; ".join(": ".join(reversed(line)) for line in lines(s, item["c"])) + "}"
        elif kind == "partial":
            much = "".join(plain(order(item["s"][1:-1:2])))
            out += f"∂{'' if much == '1' else '^' + inside(much)}/(" + " ".join("∂" + s[i] + ("^" + inside(s[i + 1]) if s[i + 1] else "") for i in range(0, len(s) - 1, 2)) + f") {inside(s[-1])}"
        elif kind == "ints":
            many = variables(item)
            out += "".join(f"∫({s[2 * i]}…{s[2 * i + 1]}) " for i in range(many)) + s[2 * many] + "".join(" d" + x for x in s[2 * many + 1:])
        else:
            sign = "∫⋯∫" if sign == "⋯" and "int" in kind else sign
            b = [inside(x) for x in s] + [""] * 3
            s += [""] * 3
            out += {"frac": f"{b[0]}/{b[1]}", "pow": f"{b[0]}^{b[1]}", "low": f"{s[0]}_{b[1]}", "both": f"{s[0]}_{b[1]}^{b[2]}", "stagger": f"{s[0]}^{b[1]}_{b[2]}", "sup": "^" + b[0], "sub": "_" + b[0],
                    "pre": f"^{b[0]}_{b[1]} {s[2]}", "root": f"√({s[0]})", "nroot": f"root({s[1]}; {s[0]})", "big": f"{sign}({s[2]}; {s[0]}…{s[1]})", "bigon": f"{sign}({s[1]}; {s[0]})",
                    "plainbig": f"{sign}({s[0]})", "int": f"{sign} {s[2]} d{s[3]}; {s[0]}…{s[1]}", "inton": f"{sign} {s[1]} d{s[2]}; {s[0]}", "plainint": f"{sign} {s[0]} d{s[1]}",
                    "under": f"{sign}({s[1]}; {s[0]})", "diff": f"{sign}/{sign}{s[0]} {b[1]}", "ndiff": f"{sign}^{b[0]}/{sign}{s[1]}^{b[0]} {b[2]}",
                    "at": f"[{s[0]}]({s[1]}…{s[2]})", "fence": f"{ends[0]}{s[0]}{ends[1]}", "two": f"{ends[0]}{s[0]}{sign}{s[1]}{ends[1]}", "three": f"{ends[0]}{s[0]}{sign}{s[1]}{sign}{s[2]}{ends[1]}",
                    "over": s[0] + OVERS.get(item.get("e"), ""), "braced": f"{s[0]} ({s[1]})", "above": f"{s[1]} ({s[0]})", "below": f"{s[1]} ({s[0]})", "arrow": f" {sign}({s[0]}) ",
                    "arrows": f" {sign}({s[0]}; {s[1]}) "}[kind]
    return out


def lines(places, columns):
    return [places[i:i + columns] for i in range(0, len(places), columns)]


# Names of cells

def letters(column):
    out = ""
    while column >= 0:
        out, column = chr(65 + column % 26) + out, column // 26 - 1
    return out


def name(row, column):
    return letters(column) + str(row + 1)


def place(text):
    """B3 is (2, 1)."""
    found = re.fullmatch(r"\$?([A-Za-z]{1,3})\$?([1-9]\d{0,4})", text)
    if not found:
        return None
    column = 0
    for letter in found[1].upper():
        column = column * 26 + ord(letter) - 64
    row = int(found[2]) - 1
    return (row, column - 1) if row < ROWS and column <= COLUMNS else None


# Sums

class Wrong(Exception):
    """Something a sum can't do. What it says is what other spreadsheets say too."""


class Unread(Exception):
    """This isn't a sum, but words that start with =."""


def spread(values):
    if len(values) < 2:
        raise Wrong("#DIV/0!")
    return statistics.stdev(values)


def needs(least, work):
    def run(values):
        if len(values) < least:
            raise Wrong("#DIV/0!")
        return work(values)
    return run


def rounded(x, digits=0):
    """5 goes up, as at school, and not to the next even number."""
    digits = int(digits)
    if abs(digits) > 15:
        return x
    much = 10.0 ** digits
    return math.copysign(math.floor(abs(x) * much * (1 + 1e-15) + .5) / much, x) if x else 0.0


def settled(total, parts):
    """0.1 + 0.2 − 0.3 is 0, as in Excel: what's left then only comes from how a computer keeps fractions. Whole numbers are exact."""
    return 0.0 if abs(total) < 1e-15 * max(map(abs, parts), default=0) and any(x % 1 for x in parts) else total


def added(values):
    return settled(math.fsum(values), values)


MANY = {"SUM": added, "AVERAGE": needs(1, lambda v: added(v) / len(v)), "MIN": lambda v: min(v, default=0), "MAX": lambda v: max(v, default=0), "COUNT": len,
        "PRODUCT": lambda v: math.prod(v) if v else 0, "MEDIAN": needs(1, statistics.median), "STDEV": spread}
SOME = {"ROUND": (rounded, 1, 2), "ABS": (abs, 1, 1), "SQRT": (math.sqrt, 1, 1), "SIN": (math.sin, 1, 1), "COS": (math.cos, 1, 1), "TAN": (math.tan, 1, 1),
        "LN": (math.log, 1, 1), "LOG10": (math.log10, 1, 1), "LOG": (lambda x, base=10: math.log(x, base), 1, 2), "EXP": (math.exp, 1, 1), "PI": (lambda: math.pi, 0, 0),
        "MOD": (lambda a, b: a - b * math.floor(a / b), 2, 2), "INT": (math.floor, 1, 1), "RADIANS": (math.radians, 1, 1), "DEGREES": (math.degrees, 1, 1),
        "POWER": (math.pow, 2, 2)}
CELL = r"\$?[A-Za-z]{1,3}\$?[1-9]\d{0,4}(?![\w(])"
TOKEN = {point: re.compile(rf"\s*(?:({CELL})(?:\s*:\s*({CELL}))?|(\d+(?:{re.escape(point)}\d*)?(?:[eE][+-]?\d+)?|{re.escape(point)}\d+)|([A-Za-z][A-Za-z0-9]*)(?=\s*\()|([-+*/^%(),;×÷−]))")
         for point in ".,"}


MONEY = "$€£¥"


def bare(text, point="."):
    """$1,234.50 is 1234.50: without the money's sign, and without what stands between thousands. Also what was there: "$" or "€" at the end, and "," between thousands."""
    text = text.strip().replace("−", "-")
    before = after = between = ""
    if found := re.fullmatch(rf"([-+]?)([{MONEY}] ?)([\d.,][^%]*)", text):
        text, before = found[1] + found[3], found[2]
    elif found := re.fullmatch(rf"([^{MONEY}%]*\d[.,]?)( ?[{MONEY}])", text):
        text, after = found[1], found[2]
    other = "," if point == "." else "."
    if found := re.fullmatch(rf"([-+]?\d{{1,3}})(?:([{other} '’])\d{{3}})(?:\2\d{{3}})*(?:{re.escape(point)}\d*)?", text):
        between = found[2]
        text = text.replace(between, "")
    return text, before, after, between


def number(text, point="."):
    """12, -3.5, 1,234.50, $5 or 40 % as a number, or nothing."""
    text = bare(text, point)[0]
    found = re.fullmatch(rf"([-+]?(?:\d{{1,300}}(?:{re.escape(point)}\d*)?|{re.escape(point)}\d+)(?:[eE][-+]?\d{{1,3}})?)\s?(%?)", text)
    if not found:
        return None
    value = float(found[1].replace(",", ".")) / (100 if found[2] else 1)
    return value if math.isfinite(value) else None


class Reader:
    """Reads a sum into small steps: ("+", one, other), ("cell", (row, column)), ("range", …), ("call", name, parts)."""

    def __init__(self, text, point):
        self.parts, self.at, self.deep = [], 0, 0
        here = 0
        while text[here:].strip():
            found = TOKEN[point].match(text, here)
            if not found:
                raise Unread
            here = found.end()
            if found[1]:
                ends = place(found[1]), place(found[2]) if found[2] else None
                if ends[0] is None or found[2] and ends[1] is None:
                    raise Unread
                self.parts.append(("range", *ends) if found[2] else ("cell", ends[0]))
            elif found[3]:
                self.parts.append(("number", float(found[3].replace(",", "."))))
            elif found[4]:
                self.parts.append(("name", found[4].upper()))
            else:
                self.parts.append(({"×": "*", "÷": "/", "−": "-"}.get(found[5], found[5]),))
        self.between = ";," if point == "." else ";"

    def see(self):
        return self.parts[self.at][0] if self.at < len(self.parts) else None

    def take(self):
        self.at += 1
        if self.at > len(self.parts):
            raise Unread
        return self.parts[self.at - 1]

    def whole(self):
        out = self.sum()
        if self.at < len(self.parts):
            raise Unread
        return out

    def sum(self):
        self.deep += 1
        if self.deep > 40:
            raise Unread
        out = self.product()
        while self.see() in ("+", "-"):
            out = (self.take()[0], out, self.product())
        self.deep -= 1
        return out

    def product(self):
        out = self.power()
        while self.see() in ("*", "/"):
            out = (self.take()[0], out, self.power())
        return out

    def power(self):
        out = self.signed()                 # as in Excel, −2^2 is 4 and 2^3^2 is 64
        while self.see() == "^":
            out = (self.take()[0], out, self.signed())
        return out

    def signed(self):
        turns = 0
        while self.see() in ("+", "-"):
            turns += self.take()[0] == "-"
        out = self.one()
        while self.see() == "%":
            self.take()
            out = ("/", out, ("number", 100.0))
        return ("-", ("number", 0.0), out) if turns % 2 else out

    def one(self):
        kind, *rest = self.take()
        if kind in ("number", "cell"):
            return kind, rest[0]
        if kind == "(":
            out = self.sum()
            if self.take()[0] != ")":
                raise Unread
            return out
        if kind != "name" or rest[0] not in MANY and rest[0] not in SOME or self.take()[0] != "(":
            raise Unread
        parts = []
        while self.see() != ")":
            if parts and self.take()[0] not in self.between:
                raise Unread
            if self.see() == "range" and rest[0] in MANY:
                parts.append(self.take())
            else:
                parts.append(self.sum())
        self.take()
        if rest[0] in SOME and not SOME[rest[0]][1] <= len(parts) <= SOME[rest[0]][2] or rest[0] in MANY and not parts:
            raise Unread
        return "call", rest[0], parts


READ = {}


def read(text, point="."):
    """The steps of a sum such as =A1+B2. Nothing for anything else: "= 5" with a space is a line of a calculation, and stays."""
    if len(text) < 2 or text[0] != "=" or text[1].isspace() or len(text) > 2000:
        return None
    if (text, point) not in READ:
        if len(READ) > 5000:
            READ.clear()
        try:
            READ[text, point] = Reader(text[1:], point).whole()
        except (Unread, RecursionError):
            READ[text, point] = None
    return READ[text, point]


def asks(steps):
    """The cells and ranges that a sum needs."""
    if steps[0] in ("cell", "range"):
        yield steps
    elif steps[0] == "call":
        for part in steps[2]:
            yield from asks(part)
    elif steps[0] != "number":
        yield from asks(steps[1])
        yield from asks(steps[2])


def work_out(steps, value, values):
    """value(cell) is what stands in it, and values(from, to) all numbers in a range."""
    kind = steps[0]
    if kind == "number":
        return steps[1]
    if kind == "cell":
        return value(steps[1])
    if kind == "call":
        if steps[1] in MANY:
            found = []
            for part in steps[2]:
                if part[0] == "range":
                    found += values(part[1], part[2])
                elif part[0] == "cell":
                    found += values(part[1], part[1])
                else:
                    found.append(work_out(part, value, values))
            return float(MANY[steps[1]](found))
        return float(SOME[steps[1]][0](*(work_out(part, value, values) for part in steps[2])))
    a, b = work_out(steps[1], value, values), work_out(steps[2], value, values)
    out = a + b if kind == "+" else a - b if kind == "-" else a * b if kind == "*" else a / b if kind == "/" else a ** b
    if isinstance(out, complex) or not math.isfinite(out):
        raise Wrong("#NUM!")
    return settled(out, (a, b)) if kind in ("+", "-") else out


def shown(value, point="."):
    """A result, without the last digits that a computer gets wrong."""
    if isinstance(value, str):
        return value
    text = f"{value:.10g}" if value else "0"
    if "e" in text:
        digits, power = text.split("e")
        text = f"{digits}E{int(power)}"
    return text.replace(".", point).replace("-", "−", 1) if text[0] == "-" else text.replace(".", point)


def moved(text, down, across, point="."):
    """A sum that was copied to another cell looks at other cells there, except where it says $."""
    if read(text, point) is None:
        return text

    def one(found):
        parts = re.fullmatch(r"(\$?)([A-Za-z]+)(\$?)(\d+)", found[0])
        row, column = place(found[0])
        row, column = row if parts[3] else row + down, column if parts[1] else column + across
        return f"{parts[1]}{letters(column)}{parts[3]}{row + 1}" if 0 <= row < ROWS and 0 <= column < COLUMNS else "#REF!"
    return re.sub(rf"(?<![\w$]){CELL}", one, text)


def adjusted(text, at, count, rows, point="."):
    """A sum after rows or columns came in (count above 0) or were taken out at a place. What was taken out is #REF!, a range gets smaller."""
    if read(text, point) is None:
        return text

    def new(found, end=0):
        """Where a cell is now. An end of a range that's gone moves to what's left of it."""
        spot = place(found)[0 if rows else 1]
        if count > 0:
            return spot + count if spot >= at else spot
        if spot < at:
            return spot
        return spot + count if spot >= at - count else at if end == 1 else at - 1 if end == 2 else None

    def written(found, spot):
        parts = re.fullmatch(r"(\$?)([A-Za-z]+)(\$?)(\d+)", found)
        return f"{parts[1]}{parts[2].upper()}{parts[3]}{spot + 1}" if rows else f"{parts[1]}{letters(spot)}{parts[3]}{parts[4]}"

    def one(found):
        ends = re.split(r"\s*:\s*", found[0])
        if len(ends) == 1:
            spot = new(ends[0])
            return "#REF!" if spot is None else written(ends[0], spot)
        ends.sort(key=lambda x: place(x)[0 if rows else 1])
        first, last = new(ends[0], 1), new(ends[1], 2)
        return "#REF!" if first > last else f"{written(ends[0], first)}:{written(ends[1], last)}"
    return re.sub(rf"(?<![\w$]){CELL}(?:\s*:\s*{CELL})?", one, text)


# A note

class Cell:
    """What's in one cell, and how. Never changed: a changed cell is a new one, so earlier ones can be brought back."""
    __slots__ = ("row", "bold", "size", "side", "text", "kept")

    def __init__(self, row, bold=False, size=LETTERS, side=""):
        self.row, self.bold, self.size, self.side = row, bold, size, side
        self.text = "".join(row) if all(isinstance(x, str) for x in row) else None      # None if there's more than text
        self.kept = {}                      # how it's drawn

    def but(self, **more):
        return Cell(**{**{x: getattr(self, x) for x in ("row", "bold", "size", "side")}, **more})

    def empty(self):
        return not self.row and not self.bold and self.size == LETTERS and not self.side


class Note:
    def __init__(self, point="."):
        self.point = point                  # the decimal point of whoever began it: 1,5 stays one and a half everywhere
        self.cells, self.wide, self.high, self.pictures = {}, {}, {}, {}
        self.results = {}
        self.past, self.future = [], []

    def cell(self, row, column):
        return self.cells.get((row, column))

    def state(self):
        return dict(self.cells), dict(self.wide), dict(self.high)

    def remember(self):
        self.past.append(self.state())
        del self.past[:-200]
        self.future.clear()

    def go_back(self, forward=False):
        start, end = (self.future, self.past) if forward else (self.past, self.future)
        if not start:
            return False
        end.append(self.state())
        self.cells, self.wide, self.high = start.pop()
        self.count()
        return True

    def put(self, changes, remember=True):
        """New cells, by their place. Nothing, or an empty one, takes a cell away."""
        if remember:
            self.remember()
        for spot, cell in changes.items():
            if cell is None or cell.empty():
                self.cells.pop(spot, None)
            else:
                self.cells[spot] = cell
        self.count()

    def used(self):
        """How many rows and columns have something in them."""
        full = [spot for spot, cell in self.cells.items() if cell.row]
        return (max(row for row, _column in full) + 1, max(column for _row, column in full) + 1) if full else (0, 0)

    def shift(self, at, count, rows=True):
        """Puts in empty rows or columns, or takes some out (count below 0)."""
        self.remember()

        def new(spot):
            return spot if spot < at else spot + count if count > 0 or spot >= at - count else None
        cells = {}
        for (row, column), cell in self.cells.items():
            row, column = (new(row), column) if rows else (row, new(column))
            if row is None or column is None or row >= ROWS or column >= COLUMNS:
                continue
            if cell.text and cell.text[0] == "=" and (text := adjusted(cell.text, at, count, rows, self.point)) != cell.text:
                cell = cell.but(row=list(text))
            cells[row, column] = cell
        self.cells = cells
        sizes = {new(spot): size for spot, size in (self.high if rows else self.wide).items() if new(spot) is not None}
        if rows:
            self.high = sizes
        else:
            self.wide = sizes
        self.count()

    def count(self):
        """Works out every sum. Each waits for those it needs, without going deeper into Python: a balance can be thousands of rows long."""
        sums = {spot: steps for spot, cell in self.cells.items() if cell.text and cell.text[0] == "=" and (steps := read(cell.text, self.point))}
        self.results, numbers, by_column, waits = {}, {}, {}, {}
        for spot, cell in self.cells.items():
            if spot in sums or cell.text and (value := number(cell.text, self.point)) is not None and numbers.setdefault(spot, value) is not None:
                by_column.setdefault(spot[1], []).append(spot)

        def among(one, other):
            (top, bottom), (left, right) = (sorted(x) for x in zip(one, other))
            return [spot for column in range(left, right + 1) for spot in by_column.get(column, ()) if top <= spot[0] <= bottom]

        def value(spot):
            if spot in self.results:
                if isinstance(self.results[spot], str):
                    raise Wrong(self.results[spot])
                return self.results[spot]
            if spot in numbers:
                return numbers[spot]
            if self.cells.get(spot) and self.cells[spot].row:
                raise Wrong("#VALUE!")
            return 0.0
        for first in sums:
            ahead = [first]
            while ahead:
                spot = ahead[-1]
                if spot in self.results:
                    ahead.pop()
                    continue
                if spot not in waits:
                    waits[spot] = [x for ask in asks(sums[spot]) for x in ([ask[1]] if ask[0] == "cell" else among(ask[1], ask[2])) if x in sums]
                    more = [x for x in waits[spot] if x not in self.results]
                    if any(x in waits for x in more):       # it needs one that waits for it
                        self.results[spot] = "#REF!"
                    elif more:
                        ahead += more
                        continue
                if spot not in self.results:
                    try:
                        self.results[spot] = work_out(sums[spot], value, lambda a, b: [value(x) for x in among(a, b)])
                    except Wrong as problem:
                        self.results[spot] = str(problem)
                    except ZeroDivisionError:
                        self.results[spot] = "#DIV/0!"
                    except (ValueError, OverflowError):
                        self.results[spot] = "#NUM!"
                ahead.pop()

    def seen(self, spot):
        """What a cell shows: its result, or what's written in it."""
        cell = self.cells.get(spot)
        if spot in self.results:
            return list(shown(self.results[spot], self.point))
        return cell.row if cell else []

    def value(self, spot):
        """Its number, if it is one."""
        if spot in self.results:
            return self.results[spot] if isinstance(self.results[spot], float) else None
        cell = self.cells.get(spot)
        return number(cell.text, self.point) if cell and cell.text else None

    def add_picture(self, data, ending):
        file = hashlib.sha256(data).hexdigest()[:24] + "." + ending
        self.pictures[file] = data
        return file

    # Its file

    def write(self, file):
        """Under another name first: if the power goes, the old one is still whole."""
        cells = {}
        needed = set()
        for (row, column), cell in sorted(self.cells.items()):
            one = {"c": packed(cell.row)}
            needed |= pictures_in(cell.row)
            for key, now, usual in (("b", cell.bold, False), ("z", cell.size, LETTERS), ("a", cell.side, "")):
                if now != usual:
                    one[key] = now
            cells[name(row, column)] = one
        whole = {"what": "note", "version": 1, "point": self.point, "wide": {letters(x): size for x, size in sorted(self.wide.items())},
                 "high": {str(x + 1): size for x, size in sorted(self.high.items())}, "cells": cells}
        file = Path(file)
        file.parent.mkdir(parents=True, exist_ok=True)
        handle, new = tempfile.mkstemp(prefix=".note-", dir=file.parent)
        try:
            with os.fdopen(handle, "wb") as out, zipfile.ZipFile(out, "w") as pack:
                pack.writestr("note.json", json.dumps(whole, ensure_ascii=False), zipfile.ZIP_DEFLATED)
                for picture in sorted(needed & set(self.pictures)):
                    pack.writestr("pictures/" + picture, self.pictures[picture])        # these are small already
            mask = os.umask(0)
            os.umask(mask)
            os.chmod(new, 0o666 & ~mask)
            os.replace(new, file)
        except BaseException:
            Path(new).unlink(missing_ok=True)
            raise


def mark(file):
    """Tells whether a note's file is still the same, whatever its date says. None if there's none."""
    try:
        with zipfile.ZipFile(file) as pack:
            return pack.getinfo("note.json").CRC
    except FileNotFoundError:
        return None
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, NotImplementedError):
        return -1


def opened(file):
    """A note from its file. ValueError if it isn't one."""
    note = Note()
    try:
        with zipfile.ZipFile(file) as pack:
            entries = {x.filename: x for x in pack.infolist()}
            wanted = [x for x in entries.values() if x.filename == "note.json" or re.fullmatch(r"pictures/[0-9a-f]{24}\.(png|jpg)", x.filename)]
            if "note.json" not in entries or any(x.file_size > MOST for x in wanted) or sum(x.file_size for x in wanted) > BIGGEST:
                raise ValueError("this isn't a note")
            whole = json.loads(pack.read("note.json"))
            note.pictures = {x.filename[9:]: pack.read(x) for x in wanted if x.filename != "note.json"}
    except (zipfile.BadZipFile, KeyError, RecursionError, UnicodeDecodeError, NotImplementedError, RuntimeError, EOFError, zipfile.zlib.error) as problem:
        raise ValueError("this isn't a note") from problem
    if not isinstance(whole, dict) or whole.get("what") != "note":
        raise ValueError("this isn't a note")
    note.point = "," if whole.get("point") == "," else "."

    def part(key):
        return whole[key].items() if isinstance(whole.get(key), dict) else ()
    for spot, one in part("cells"):
        where = place(spot)
        if where and isinstance(one, dict):
            size = one.get("z", LETTERS)
            note.cells[where] = Cell(checked(one.get("c"), note.pictures), one.get("b") is True, size if type(size) is int and 6 <= size <= 72 else LETTERS,
                                     one["a"] if one.get("a") in ("left", "centre", "right") else "")
    for key, sizes, least in (("wide", note.wide, 24), ("high", note.high, 16)):
        for text, size in part(key):
            spot = place(text + "1" if key == "wide" else "A" + text)
            if spot and type(size) is int and least <= size <= WIDEST:
                sizes[spot[1 if key == "wide" else 0]] = size
    note.count()
    return note
