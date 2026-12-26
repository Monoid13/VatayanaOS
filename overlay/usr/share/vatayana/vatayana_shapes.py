"""Geometry in the calculator's Algebra: points and lines, triangles, circles and solids."""
import re

import sympy as s

import vatayana_algebra as algebra
import vatayana_units as units
from vatayana_calculator import Problem, flat, no_answer

PI = s.pi
# What a shape needs, and what comes out: (title, formula)
r, h, a, b, c, n = s.symbols("r h a b c n", positive=True)
SHAPES = {
    "circle": ("r", [("Area", PI * r ** 2), ("Way around", 2 * PI * r)]), "semicircle": ("r", [("Area", PI * r ** 2 / 2), ("Way around", PI * r + 2 * r)]),
    "sphere": ("r", [("Volume", 4 * PI * r ** 3 / 3), ("Surface", 4 * PI * r ** 2)]), "hemisphere": ("r", [("Volume", 2 * PI * r ** 3 / 3), ("Surface", 3 * PI * r ** 2)]),
    "cylinder": ("r h", [("Volume", PI * r ** 2 * h), ("Surface", 2 * PI * r * (r + h)), ("Surface without top and bottom", 2 * PI * r * h)]),
    "cone": ("r h", [("Volume", PI * r ** 2 * h / 3), ("Surface", PI * r * (r + s.sqrt(r ** 2 + h ** 2))), ("Slanted side", s.sqrt(r ** 2 + h ** 2))]),
    "cube": ("a", [("Volume", a ** 3), ("Surface", 6 * a ** 2), ("Longest line inside", s.sqrt(3) * a)]), "square": ("a", [("Area", a ** 2), ("Way around", 4 * a), ("Diagonal", s.sqrt(2) * a)]),
    "box": ("a b c", [("Volume", a * b * c), ("Surface", 2 * (a * b + a * c + b * c)), ("Longest line inside", s.sqrt(a ** 2 + b ** 2 + c ** 2))]),
    "rectangle": ("a b", [("Area", a * b), ("Way around", 2 * (a + b)), ("Diagonal", s.sqrt(a ** 2 + b ** 2))]), "ellipse": ("a b", [("Area", PI * a * b)]),
    "pyramid": ("a h", [("Volume", a ** 2 * h / 3), ("Surface", a ** 2 + 2 * a * s.sqrt(a ** 2 / 4 + h ** 2))]), "tetrahedron": ("a", [("Volume", a ** 3 / (6 * s.sqrt(2))), ("Surface", s.sqrt(3) * a ** 2)]),
    "trapezoid": ("a b h", [("Area", (a + b) * h / 2)]), "parallelogram": ("a h", [("Area", a * h)]), "rhombus": ("a b", [("Area", a * b / 2), ("Side", s.sqrt(a ** 2 + b ** 2) / 2), ("Way around", 2 * s.sqrt(a ** 2 + b ** 2))]),
    "torus": ("a b", [("Volume", 2 * PI ** 2 * a * b ** 2), ("Surface", 4 * PI ** 2 * a * b)])}
ALSO = {"ball": "sphere", "cuboid": "box", "rectangular prism": "box", "square pyramid": "pyramid", "trapezium": "trapezoid", "regular tetrahedron": "tetrahedron"}
CORNERS = {"triangle": 3, "pentagon": 5, "hexagon": 6, "heptagon": 7, "octagon": 8, "nonagon": 9, "decagon": 10, "dodecagon": 12}
SAID = {"radius": "r", "diameter": "d", "height": "h", "high": "h", "side": "a", "sides": "a", "side length": "a", "edge": "a", "length": "a", "width": "b", "wide": "b", "base": "a", "depth": "c", "leg": "a", "legs": "a", "hypotenuse": "c", "semi-axes": "a", "diagonals": "a"}
SHAPE = re.compile(rf"(?:(area|volume|surface(?:\s+area)?|perimeter|circumference|diagonal)\s+of\s+(?:an?\s+|the\s+)?)?(?:an?\s+)?(regular\s+|right(?:-angled)?\s+|equilateral\s+)?({'|'.join(sorted([*SHAPES, *ALSO, *CORNERS], key=len, reverse=True))})(?![a-z])\s*(?:with|of|,|:|where|has|that has)?\s*(.*)", re.I)
WANTED = {"area": "Area", "volume": "Volume", "surface": "Surface", "surface area": "Surface", "perimeter": "Way around", "circumference": "Way around", "diagonal": "Diagonal"}


# The same words in German, Spanish, French and Chinese
SPOKEN = {"circle": "kreis kreises círculo cercle 圆", "sphere": "kugel esfera sphère 球", "cylinder": "zylinder cilindro cylindre 圆柱", "cone": "kegel cono cône 圆锥", "cube": "würfel cubo 立方体", "square": "quadrat cuadrado carré 正方形", "rectangle": "rechteck rectángulo 长方形 矩形",
          "box": "quader pavé 长方体", "triangle": "dreieck triángulo 三角形", "ellipse": "elipse 椭圆", "radius": "radio rayon 半径", "diameter": "durchmesser diámetro diamètre 直径", "height": "höhe altura hauteur 高", "side": "seite kante lado arista côté 边长", "sides": "seiten lados côtés", "legs": "katheten catetos cathètes", "hypotenuse": "hipotenusa hypoténuse", "base": "grundseite", "length": "länge largo longueur 长", "width": "breite ancho largeur 宽", "with": "mit con avec de of", "and": "und y et",
          "area of": "fläche área aire 面积", "volume of": "volumen volume 体积", "perimeter of": "umfang perímetro périmètre circunferencia circonférence 周长"}
SPOKEN = {word: meant for meant, words in SPOKEN.items() for word in words.split()}


def english(text):
    """Kreis mit Radius 5 is circle with radius 5"""
    if text.isascii() and not re.search("[a-z]{4}", text, re.I) or not any(word in text.lower() for word, meant in SPOKEN.items() if meant in ("circle", "sphere", "cylinder", "cone", "cube", "square", "rectangle", "box", "triangle", "ellipse")):
        return text
    kinds = "圆柱|圆锥|圆|球|立方体|正方形|长方形|长方体|三角形"
    if found := re.fullmatch(rf"(.+?)的({kinds})(?:的(面积|体积|周长))?", text) or re.fullmatch(rf"({kinds})的(面积|体积|周长)[，,\s]*(.*)", text):
        parts = found.groups() if not re.fullmatch(kinds, found[1]) else (found[3], found[1], found[2])
        text = f"{parts[2] or ''} {parts[1]} {parts[0].replace('为', ' ')}"          # 半径为5的圆的面积
    text = re.sub("([\u4e00-\u9fff]+)", r" \1 ", text).replace("的", " ")
    text = re.sub(r"\b[dl]['’]", "de ", text)
    text = re.sub(r"tri[aá]ngulo\s+rect[aá]ngulo|triangle\s+rectangle|rechtwinklig\w*\s+dreiecke?s?", "right triangle", text, flags=re.I)

    def meant(word):                                        # Dreiecks, Kreises
        low = word.lower().rstrip(",;")
        return next((SPOKEN[one] + word[len(low):] for one in (low, low[:-1] if low[-1:] == "s" else "", low[:-2] if low[-2:] == "es" else "") if one in SPOKEN), word)
    out = " ".join(meant(word) for word in text.split()).strip()
    out = re.sub(r"\b(area|volume|perimeter) of (?:with|des|der|del|du|un|una|une|eines|einer)\s+", r"\1 of ", out)
    return re.sub(r"\b(?:un|una|une|ein|eine|einen|einem|la|le|el)\s+", "", out)


def is_shape(text):
    """Not points, such as circle through (1, 2) and so on, and not an equation with x."""
    found = SHAPE.fullmatch(text)
    if found and found[1] and not found[4]:                 # volume of a cone: only the rule
        return found
    if not found or not re.search(r"\d|\b[a-z]\b", found[4]) or re.search(r"(?:square|cube)s?\s+(?:of|roots?)\b", text, re.I) and not found[1] or found[4].lstrip().startswith("(") or re.match("through|vert|corner|point", found[4], re.I) or re.search(r"(?<![a-z\d])(?<!\d )[xyz](?![a-z])", found[4]):
        return None
    return found


class Shapes:
    """Part of vatayana_algebra's Work."""

    # Points and lines

    def points(self, text, least, most=20):
        """(1, 2) and (4, 6)"""
        found, at = [], 0
        while (start := text.find("(", at)) >= 0:
            inside, at = self.q.bracket(text, start)
            parts = [part for part in self.q.cut(inside)]
            if len(parts) > 1:
                found.append(tuple(self.q.read(part) for part in parts))
        if not least <= len(found) <= most or len({len(point) for point in found}) != 1 or len(found[0]) > 3:
            raise Problem("Write points like this: (1, 2) and (4, 6)", unfinished=True)
        return found

    def exactly(self, title, e, short=True):
        """The exact value, with its decimal number or its unit behind it."""
        e = algebra.simple(e) if short else e
        if units.has(e):
            yield from self.measured_(e, title, short=True)
            return
        yield self.card(title, ["row", *["≈ "] * e.is_Float, self.shape(e), *self.near(e)])
        self.last = e if self.last is None else self.last

    def spot_box(self, point):
        return ["paren", ["row", *[part for at, v in enumerate(point) for part in ([f"{';' if self.q.style.point == ',' else ','} "] if at else []) + [self.shape(algebra.simple(v))]]]]

    def do_distance(self):
        text = self.q.text
        if found := re.fullmatch(r"(?:from\s+)?(\(.+\))\s+(?:to|and|from)\s+(?:the\s+)?(?:line|plane)?\s*([^()]*=.+)", text, re.I):
            yield from self.to_line(self.points(found[1], 1, 1)[0], found[2])
            return
        one, two = self.points(text, 2, 2)
        yield from self.exactly("Distance", s.sqrt(sum((p - q) ** 2 for p, q in zip(one, two))))
        yield self.card("Middle", self.spot_box([(p + q) / 2 for p, q in zip(one, two)]))
        if len(one) == 2:
            yield from self.through(one, two)

    def to_line(self, point, text):
        """From a point to a x + b y = c, or to a plane."""
        rule = self.q.statement(text)
        letters = s.symbols("x y z")[:len(point)]
        e = rule.lhs - rule.rhs
        if not isinstance(rule, s.Eq) or not e.free_symbols <= set(letters) or not all(e.diff(letter).is_number for letter in letters):
            raise Problem("This only works with a straight line or a plane")
        way = [e.diff(letter) for letter in letters]
        size = sum(v ** 2 for v in way)
        if not size:
            raise no_answer()
        gap = e.subs(dict(zip(letters, point)))
        yield from self.exactly("Distance", s.Abs(gap) / s.sqrt(size))
        yield self.card("Nearest point", self.spot_box([p - gap * v / size for p, v in zip(point, way)]))

    def do_midpoint(self):
        one, two = self.points(self.q.text, 2, 2)
        yield self.card("Middle", self.spot_box([(p + q) / 2 for p, q in zip(one, two)]))

    def through(self, one, two):
        """The straight line through two points."""
        (x0, y0), (x1, y1) = one, two
        x, y = s.symbols("x y")
        if x0 == x1 and y0 == y1:
            raise Problem("These two points are the same")
        if x0 == x1:
            yield self.card("Line", s.Eq(x, x0, evaluate=False), note="It goes straight up")
            return
        slope = algebra.simple((y1 - y0) / (x1 - x0))
        line = algebra.simple(s.expand(slope * x + y0 - slope * x0))
        yield self.card("Line", s.Eq(y, line, evaluate=False))
        yield self.card("Slope", ["row", self.shape(slope), *self.near(slope)])
        if not line.free_symbols - {x} and line.has(x):
            self.drawn = [flat(self.exact(line))]
            low, high = sorted(float(v) for v in (x0, x1))
            self.view = [low - 2, high + 2]

    def do_lineof(self):
        points = self.points(self.q.text, 2, 2)
        if len(points[0]) == 2:
            yield from self.through(*points)
            return
        t = s.Symbol("t")
        yield self.card("Line", self.spot_box([p + t * (q - p) for p, q in zip(*points)]), note="t can be any number")

    def do_plane(self):
        one, two, three = self.points(self.q.text, 3, 3)
        if len(one) != 3:
            raise Problem("Write points with three numbers, such as (1, 2, 3)")
        up = s.Matrix([[q - p for p, q in zip(one, two)]]).cross(s.Matrix([[q - p for p, q in zip(one, three)]]))
        if all(algebra.simple(v) == 0 for v in up):
            raise Problem("These points are all on one line")
        if all(v.is_Rational for v in up):
            up = up / s.gcd_list(list(up))
        letters = s.symbols("x y z")
        rule = s.Eq(sum(v * letter for v, letter in zip(up, letters)), algebra.simple(sum(v * p for v, p in zip(up, one))), evaluate=False)
        yield self.card("Plane", rule)
        self.spaces = [flat(self.exact(rule))]

    def do_circlethrough(self):
        points = self.points(self.q.text, 3, 3)
        if len(points[0]) != 2:
            raise no_answer()
        x, y = s.symbols("x y")
        (x0, y0), *others = points
        found = s.solve([(x - x0) ** 2 + (y - y0) ** 2 - (x - px) ** 2 - (y - py) ** 2 for px, py in others], [x, y], dict=True)
        if len(found) != 1 or len(found[0]) != 2:
            raise Problem("These points are all on one line")
        mx, my = (algebra.simple(found[0][letter]) for letter in (x, y))
        size = algebra.simple((x0 - mx) ** 2 + (y0 - my) ** 2)
        yield self.card("Circle", s.Eq((x - mx) ** 2 + (y - my) ** 2, size, evaluate=False))
        yield self.card("Centre", self.spot_box((mx, my)))
        yield from self.exactly("Radius", s.sqrt(size))
        self.drawn = [flat(self.exact(s.Eq((x - mx) ** 2 + (y - my) ** 2, size, evaluate=False)))]

    def do_polygon(self):
        """The area between points, in the order in which they're written."""
        points = self.points(self.q.text, 3)
        ring = [*points, points[0]]
        if len(points[0]) == 3:
            if len(points) != 3:
                raise no_answer()
            one, two, three = (s.Matrix([point]) for point in points)
            yield from self.exactly("Area", (two - one).cross(three - one).norm() / 2)
        else:
            yield from self.exactly("Area", s.Abs(sum(px * qy - qx * py for (px, py), (qx, qy) in zip(ring, ring[1:]))) / 2)
            self.drawn = [f"polygon({', '.join(f'({flat(self.exact(px))}; {flat(self.exact(py))})' for px, py in points)})"]
        yield from self.exactly("Way around", sum(s.sqrt(sum((p - q) ** 2 for p, q in zip(one, two))) for one, two in zip(ring, ring[1:])))

    # Triangles

    def triangle(self, text):
        """triangle a = 3, b = 4, C = 60°"""
        sides, angles = {}, {}
        small = {"α": "A", "β": "B", "γ": "C", "alpha": "A", "beta": "B", "gamma": "C"}
        parts = [part for part in self.q.cut(re.sub(r"\band\b", ",", text)) if part]
        if parts and all("=" not in part for part in parts) and len(parts) == 3:
            parts = [f"{name} = {part}" for name, part in zip("abc", parts)]
        for part in parts:
            name, equals, value = (one.strip() for one in part.partition("="))
            name = re.sub(r"^(?:side|angle|∠)\s*", "", name)
            name = small.get(name, name)
            if not equals or name not in tuple("abcABC"):
                raise Problem("Write it like this: triangle a = 3, b = 4, C = 60°", unfinished=True)
            number = self.q.read(value.replace("°", ""))
            if name in "ABC":                           # in degrees, if it isn't written with π
                angles[name.lower()] = number if number.has(PI) else number * PI / 180
            else:
                sides[name] = number
        yield from self.corners(sides, angles)

    def corners(self, sides, angles):
        """The rest of a triangle, from three of its sides and angles."""
        if len(sides) + len(angles) != 3 or not sides:
            raise Problem("A triangle needs three values, and one of them a side")
        if any(v.is_number and not v.has(*units.BASES) and not v > 0 for v in (*sides.values(), *angles.values())) or sum(float(v) for v in angles.values()) >= 3.14159265358979:
            raise Problem("There's no such triangle")
        found = self.all_triangles(sides, angles)
        if not found:
            raise Problem("There's no such triangle")
        short = lambda e: s.N(e, 12) if e.is_number and not units.has(e) and algebra.simple(e).has(s.sin, s.cos, s.tan, s.asin, s.acos, s.atan) else e            # noqa: E731  nobody wants √(4 + 32·sin(π/9))
        for at, (three, turns) in enumerate(found):
            if len(found) > 1:
                yield self.card("Triangle", str(at + 1), note="Two triangles fit" if not at else None)
            for name in "abc":
                if name not in sides:
                    yield self.sized("Side", name, short(three[name]))
            for name in "abc":
                if name not in angles:
                    turn = turns[name] * 180 / PI
                    plain = turn.is_Rational and turn.q < 1000
                    yield self.card("Angle", ["row", ["name", name.upper()], " = " if plain else " ≈ ", self.shape(turn if plain else s.N(turn, 10)), "°"])
            half = sum(three.values()) / 2
            if angles:
                name = next(iter(angles))
                area = s.expand(three["a"] * three["b"] * three["c"] / three[name] * s.sin(angles[name]) / 2)
            else:
                area = algebra.simple(s.sqrt(s.simplify(half * (half - three["a"]) * (half - three["b"]) * (half - three["c"]))))
            yield from self.exactly("Area", short(area), not angles)
            yield from self.exactly("Way around", short(2 * half), not angles)
            if PI / 2 in turns.values():
                yield self.card("Kind", ["word", "It has a right angle"])
            if not at and not any(units.has(v) for v in three.values()) and all(v.is_number for v in three.values()):
                x, y = three["b"] * s.cos(turns["a"]), three["b"] * s.sin(turns["a"])
                spots = [(0, 0), (three["c"], 0), (x, y)]
                self.drawn = [f"polygon({', '.join(f'({self.exact.number(s.Float(s.N(px, 9), 9))}; {self.exact.number(s.Float(s.N(py, 9), 9))})' for px, py in spots)})"]

    def sized(self, title, name, e):
        """a = 5 cm"""
        if units.has(e):
            return next(self.measured_(e, title, ["letter", name], True))
        return self.card(title, ["row", ["letter", name], " ≈ " if e.is_Float else " = ", self.shape(e), *self.near(e)])

    def all_triangles(self, sides, angles):
        """Every triangle that fits: (sides, angles). With two sides and an angle that isn't between them, there may be two."""
        if len(angles) == 2:
            missing = next(name for name in "abc" if name not in angles)
            angles = {**angles, missing: PI - sum(angles.values())}
        if len(sides) == 3:
            a_, b_, c_ = (sides[name] for name in "abc")
            if not all(self.larger(p + q, w) for p, q, w in ((a_, b_, c_), (a_, c_, b_), (b_, c_, a_))):
                return []
            ways = [dict(sides)]
        elif len(angles) == 3:
            name, side = next(iter(sides.items()))
            ways = [{other: side * s.sin(angles[other]) / s.sin(angles[name]) for other in "abc"}]
            return [({k: algebra.simple(v) for k, v in ways[0].items()}, angles)]
        else:
            name, turn = next(iter(angles.items()))
            if name not in sides:                                   # the angle between the two sides
                p, q = sides.values()
                ways = [{**sides, name: algebra.simple(s.sqrt(p ** 2 + q ** 2 - 2 * p * q * s.cos(turn)))}]
            else:                                                   # x² − 2 q cos(A) x + q² − p² = 0
                other = next(key for key in sides if key != name)
                missing = next(key for key in "abc" if key not in sides)
                p, q = sides[name], sides[other]
                under = algebra.simple(p ** 2 - (q * s.sin(turn)) ** 2)
                if self.larger(0 * p, under):
                    return []
                roots = {algebra.simple(q * s.cos(turn) + way * s.sqrt(under)) for way in (1, -1)}
                ways = [{**sides, missing: one} for one in sorted(roots, key=lambda v: -float(units.amount(v))) if self.larger(one, 0 * p)]
        out = []
        for three in ways:
            turns = {}
            for name in "abc":
                p, q = (three[other] for other in "abc" if other != name)
                turns[name] = angles[name] if name in angles else s.acos(algebra.simple((p ** 2 + q ** 2 - three[name] ** 2) / (2 * p * q)))
            out.append((three, turns))
        return out

    @staticmethod
    def larger(one, two):
        gap = s.N(units.amount(one - two)) if one - two != 0 else s.Integer(0)
        if not gap.is_number:
            raise no_answer()
        return gap > 1e-12

    # Circles, boxes and so on

    def shape_of(self, found):
        wish, sort, name, text = found.groups()
        name = re.sub(r"\s+", " ", name.lower())
        name = ALSO.get(name, name)
        sort = (sort or "").strip().lower()
        if name == "triangle" and (sort.startswith("right") or re.search("legs?|hypotenuse", text, re.I)):
            values = self.sizes_of(text, ["a", "b", "c"], 2)
            yield from self.corners(values, {"c": PI / 2})
            return
        if name == "triangle" and re.search("base|height", text, re.I) or name == "triangle" and not text:
            values = self.sizes_of(text, ["a", "h"])
            yield from self.exactly("Area", values["a"] * values["h"] / 2)
            return
        if name == "triangle" and not sort and not re.match(r"(?:side|edge)(?:\s+length)?\b", text, re.I):
            yield from self.triangle(re.sub(r"^sides\s+", "", text, flags=re.I))
            return
        corners = CORNERS.get(name)
        needs = "a" if corners else SHAPES[name][0]
        values = self.sizes_of(text, needs.split())
        letters = {letter: s.Symbol(letter, positive=True) for letter in "rhabcn"}
        if corners:
            formulas = [("Area", corners * a ** 2 / (4 * s.tan(PI / corners))), ("Way around", corners * a)]
        else:
            formulas = SHAPES[name][1]
        first = WANTED.get(re.sub(r"\s+", " ", (wish or "").lower()))
        for title, formula in sorted(formulas, key=lambda pair: pair[0] != first):
            value = algebra.simple(formula.subs({letters[key]: value for key, value in values.items()}, simultaneous=True))
            yield from self.exactly(title, value)
        if corners:
            yield self.card("Angle at each corner", ["row", self.shape(s.Integer(180 * (corners - 2)) / corners), "°"])

    def sizes_of(self, text, needs, count=None):
        """radius 5 and height 3, r = 5, 3 by 4 by 5, or only 5"""
        values = {}
        if not text.strip():
            return {letter: s.Symbol(letter, positive=True) for letter in needs}
        text = re.sub(r"\b(?:is|of|equal to|a|an|the)\s+(?=[\d√(π])|\b(?:and|with|has)\b", lambda m: "," if m[0] in ("and", "with") else " ", text)
        text = re.sub(r"(?<=\d)\s*(?:×|x|by)\s*(?=\d)|(?<=[a-z])\s+by\s+(?=\d)|(?<=[a-z])\s*×\s*(?=\d)", ", ", text, flags=re.I)
        parts = [part for part in self.q.cut(text) if part]
        for part in parts:
            part = part.strip()
            number = name = None
            if found := re.fullmatch(r"([a-z][a-z \-]*?)\s*(?:=|:|\s)\s*([\d√(π.].*|[a-z])", part, re.I):
                word = re.sub(r"\s+", " ", found[1].strip().lower())
                name, number = SAID.get(word, word if len(word) == 1 else None), found[2]
                if name is None:
                    raise Problem("The calculator doesn't know “{text}”", text=found[1].strip())
            elif found := re.fullmatch(r"([\d√(π.].*?)\s+(high|wide|long|deep|tall|height|radius)", part, re.I):
                name, number = {"high": "h", "tall": "h", "height": "h", "wide": "b", "long": "a", "deep": "c", "radius": "r"}[found[2].lower()], found[1]
            else:
                number = part
            value = self.q.read(number)
            if value.is_number and not value > 0:
                raise no_answer()
            if name == "d":
                name, value = "r", value / 2
            if name == "l":
                name = "a"
            if name is None or name not in needs or name in values:
                name = next((letter for letter in needs if letter not in values), None)
            if name is None:
                raise Problem("There are too many values in {name}", name=text.strip())
            values[name] = value
        with_unit = [value for value in values.values() if units.has(value)]
        if with_unit and len(with_unit) < len(values):          # 2 by 3 by 4 cm: all of them are in cm
            if len(with_unit) > 1 or not units.has(value) or len(self.q.typed) != 1:
                raise Problem("These units don't fit together")
            values = {name: one if units.has(one) else one * self.q.typed[0][1] for name, one in values.items()}
        if len(values) < (count or len(needs)):
            missing = [letter for letter in needs if letter not in values]
            raise Problem("This shape needs one more value: {letter}", letter=missing[0], unfinished=True)
        return values
