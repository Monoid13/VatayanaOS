"""Chemistry in the calculator's Algebra: molar masses, balanced equations, grams and moles, pH."""
import re

import sympy as s

import vatayana_algebra as algebra
from vatayana_calculator import Problem, no_answer

# Standard atomic weights of the IUPAC. A whole number is the weight of the longest-lived kind of an element that has no ordinary one.
WEIGHTS = """H 1.008 He 4.002602 Li 6.94 Be 9.0121831 B 10.81 C 12.011 N 14.007 O 15.999 F 18.998403162 Ne 20.1797 Na 22.98976928 Mg 24.305 Al 26.9815384 Si 28.085 P 30.973761998 S 32.06 Cl 35.45 Ar 39.95 K 39.0983 Ca 40.078
Sc 44.955907 Ti 47.867 V 50.9415 Cr 51.9961 Mn 54.938043 Fe 55.845 Co 58.933194 Ni 58.6934 Cu 63.546 Zn 65.38 Ga 69.723 Ge 72.630 As 74.921595 Se 78.971 Br 79.904 Kr 83.798 Rb 85.4678 Sr 87.62 Y 88.905838 Zr 91.224 Nb 92.90637 Mo 95.95
Tc 97 Ru 101.07 Rh 102.90549 Pd 106.42 Ag 107.8682 Cd 112.414 In 114.818 Sn 118.710 Sb 121.760 Te 127.60 I 126.90447 Xe 131.293 Cs 132.90545196 Ba 137.327 La 138.90547 Ce 140.116 Pr 140.90766 Nd 144.242 Pm 145 Sm 150.36 Eu 151.964 Gd 157.25
Tb 158.925354 Dy 162.500 Ho 164.930329 Er 167.259 Tm 168.934219 Yb 173.045 Lu 174.9668 Hf 178.486 Ta 180.94788 W 183.84 Re 186.207 Os 190.23 Ir 192.217 Pt 195.084 Au 196.966570 Hg 200.592 Tl 204.38 Pb 207.2 Bi 208.98040 Po 209 At 210 Rn 222
Fr 223 Ra 226 Ac 227 Th 232.0377 Pa 231.03588 U 238.02891 Np 237 Pu 244 Am 243 Cm 247 Bk 247 Cf 251 Es 252 Fm 257 Md 258 No 259 Lr 262 Rf 267 Db 268 Sg 269 Bh 270 Hs 269 Mt 278 Ds 281 Rg 282 Cn 285 Nh 286 Fl 289 Mc 290 Lv 293 Ts 294 Og 294""".split()
ELEMENTS = {name: (at, s.Rational(weight)) for at, (name, weight) in enumerate(zip(WEIGHTS[::2], WEIGHTS[1::2]), 1)}
NAMES = dict(zip("""hydrogen helium lithium beryllium boron carbon nitrogen oxygen fluorine neon sodium magnesium aluminium silicon phosphorus sulfur chlorine argon potassium calcium scandium titanium vanadium chromium manganese iron cobalt nickel copper zinc
gallium germanium arsenic selenium bromine krypton rubidium strontium yttrium zirconium niobium molybdenum technetium ruthenium rhodium palladium silver cadmium indium tin antimony tellurium iodine xenon caesium barium""".split(), ELEMENTS)) | {
    "aluminum": "Al", "sulphur": "S", "cesium": "Cs", "tungsten": "W", "platinum": "Pt", "gold": "Au", "mercury": "Hg", "lead": "Pb", "bismuth": "Bi", "radon": "Rn", "radium": "Ra", "uranium": "U", "plutonium": "Pu", "water": "H2O", "wasser": "H2O", "agua": "H2O", "eau": "H2O", "水": "H2O", "table salt": "NaCl", "salt": "NaCl", "carbon dioxide": "CO2",
    "ammonia": "NH3", "methane": "CH4", "glucose": "C6H12O6", "ethanol": "C2H5OH", "sulfuric acid": "H2SO4", "hydrochloric acid": "HCl", "caffeine": "C8H10N4O2"}
BELOW = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
ABOVE = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻", "0123456789+-")
FORMULA = r"(?:[A-Z(\[][A-Za-z0-9()\[\]·.*₀-₉ᐧ⋅]*(?:\^\(?\d*[+\-−]\)?|\^\(?[+\-−]\d*\)?|[⁰¹²³⁴-⁹]*[⁺⁻])?|e(?:\^-|\^−|⁻))"
MASS = re.compile(rf"(?:(?:molar|molecular|formula|atomic)\s+(?:mass|weight)\s+(?:of\s+)?|(?:molmasse|molare\s+masse)\s+(?:von\s+)?|(?:masa|peso)\s+molar\s+(?:de\s+(?:l[ao]?\s+)?)?|masse\s+molaire\s+(?:de\s+(?:l['’]|la\s+)?)?|molmass\s+|element\s+)(?P<one>{FORMULA}|[a-zA-Z ]+)|(?P<two>{FORMULA}|水)\s*的摩尔质量", re.I)
AMOUNT = re.compile(rf"(?:(?:how\s+many\s+)?(?P<first>moles|molecules|atoms|grams|mass|mol|g)\s+(?:are\s+)?(?:in|of)\s+)?(?P<count>\d[\d.,]*(?:[eE][+\-−]?\d+)?)\s*(?P<unit>kg|g|mg|grams?|mol|moles?|mmol|molecules)\s+(?:of\s+)?(?P<what>{FORMULA})(?:\s+(?:in|to|into)\s+(?P<wish>kg|g|mg|grams?|mol|moles?|mmol|molecules))?")
PH = re.compile(r"[pP][hH]\s*(?:of|=|von|de|du)?\s*(?P<count>\d[\d.,]*(?:\s*[×·*]\s*10\^?[−\-⁻\d⁰-⁹¹²³]+|[eE][−\-+]?\d+)?)(?:\s*(?P<unit>mol/[Ll]|M|mM|mmol/[Ll]))?(?:\s*(?:HCl|HNO3|(?P<base>NaOH|KOH)))?(?:\s*[,;]?\s*(?:with\s+)?(?:(?P<strong>p?K_?[ab])\s*=\s*(?P<value>.+)))?")
SIDES = re.compile(r"\s*(?:->|→|⟶|⇌|=|>)\s*")


def parsed(text):
    """Ca(OH)2 as ({Ca: 1, O: 2, H: 2}, its charge). None if it isn't a formula."""
    text = text.strip().translate(BELOW)
    charge = 0
    if found := re.search(r"(?:\^\(?(\d*)([+\-−])\)?|\^\(?([+\-−])(\d*)\)?|([⁰¹²³⁴-⁹]*)([⁺⁻]))$", text):
        size, sign = (found[1], found[2]) if found[2] else (found[4], found[3]) if found[3] else (found[5].translate(ABOVE), found[6].translate(ABOVE))
        charge, text = int(size or 1) * (1 if sign == "+" else -1), text[:found.start()]
    if text == "e":
        return ({}, charge) if charge == -1 else None
    whole = {}
    for part in re.split(r"[·.*ᐧ⋅]", text):                     # CuSO4·5H2O
        lead = re.match(r"\d*", part)[0]
        stack, at, part = [{}], 0, part[len(lead):]
        if not part:
            return None
        while at < len(part):
            found = re.compile(r"([A-Z][a-z]?)(\d*)|([(\[])|([)\]])(\d*)").match(part, at)
            if not found:
                return None
            at = found.end()
            if found[1]:
                if found[1] not in ELEMENTS:                    # HCl is right, and so is CO, but Hx isn't one
                    return None
                stack[-1][found[1]] = stack[-1].get(found[1], 0) + int(found[2] or 1)
            elif found[3]:
                stack.append({})
            else:
                if len(stack) < 2:
                    return None
                inner = stack.pop()
                for name, count in inner.items():
                    stack[-1][name] = stack[-1].get(name, 0) + count * int(found[5] or 1)
        if len(stack) != 1:
            return None
        for name, count in stack[0].items():
            whole[name] = whole.get(name, 0) + count * int(lead or 1)
    return (whole, charge) if whole and max(whole.values()) < 100000 else None


def reaction(text):
    """(left, right) as lists of formulas, or None: H2 + O2 -> H2O"""
    text = re.sub(r"^\s*(?:balance|ausgleichen|ajusta|équilibrer?|配平)\s+(?:the\s+equation\s+)?", "", text, flags=re.I)
    sides = SIDES.split(text)
    if len(sides) != 2:
        return None
    out = []
    for side in sides:
        parts = [re.sub(r"^\d+\s*(?=[A-Z(\[e])", "", part.strip()) for part in re.split(r"(?<!\^)(?<!\^\()(?<!\^\d)(?<!\^\(\d)\+(?!\))", side)]
        if any(re.sub(r"\((?:s|l|g|aq)\)$", "", part) and parsed(re.sub(r"\((?:s|l|g|aq)\)$", "", part)) is None for part in parts) or not all(parts):
            return None
        out.append([re.sub(r"\((?:s|l|g|aq)\)$", "", part) for part in parts])
    names = " ".join(out[0] + out[1])
    if re.search("->|→|⟶|⇌", text):
        return out
    return out if re.search(r"[A-Z]", names) and re.search(r"\d", names) and re.search(r"[A-Z][a-z]?\d*\(?[A-Z]", names) and not re.search(r"[A-Za-z]1(?!\d)", names) else None         # I1 + I2 = I3 is about currents


def molar(atoms):
    return sum(ELEMENTS[name][1] * count for name, count in atoms.items())


def written(text):
    """H2O as it's written: H₂O"""
    parts, out = re.split(r"(\^\(?[\d+\-−]+\)?|[⁰¹²³⁴-⁹]*[⁺⁻]$|\d+)", text.translate(BELOW)), []
    for at, part in enumerate(parts):
        if not part:
            continue
        if part[0] == "^" or part[-1] in "⁺⁻":
            sign = part.strip("^()").translate(ABOVE).replace("-", "−")
            out.append(["sup", "", sign if sign[-1] in "+−" else sign[1:] + sign[0]])
        elif part.isdigit() and at and out and not re.search(r"[·.*ᐧ⋅]$", str(parts[at - 1])):
            out.append(["sub", "", part])
        else:
            out.append(re.sub("[.*ᐧ⋅]", "·", part))
    return ["row", *out]


def topic(text):
    """Which of these the question is about: (the method, what was found), or None."""
    if found := reaction(text):
        return "balanced", found
    if (found := MASS.fullmatch(text)) and parsed(named(found["one"] or found["two"])):
        return "mass_of", found
    if (found := AMOUNT.fullmatch(text)) and (parsed(found["what"]) or ({}, 0))[0]:
        return "amount_of", found
    if found := PH.fullmatch(text):
        return "acid", found
    return None


def named(text):
    return NAMES.get(text.strip().lower(), text.strip())


class Matter:
    """Part of vatayana_algebra's Work."""

    def number_of(self, value, count=8):
        return algebra.units.number(value, self, count)

    def mass_of(self, found):
        atoms, _charge = parsed(named(found["one"] or found["two"]))
        whole = molar(atoms)
        if len(atoms) == 1 and set(atoms.values()) == {1}:
            name = next(iter(atoms))
            yield self.card("Element", name)
            yield self.card("Atomic number", str(ELEMENTS[name][0]))
        yield self.card("Molar mass", ["row", self.number_of(whole, 9), " g/mol"])
        if len(atoms) > 1:
            for name, count in atoms.items():
                yield self.card("Share by mass", ["row", name, ":  ", self.exact(s.N(ELEMENTS[name][1] * count / whole * 100, 5)), "%"])

    def balanced(self, sides):
        left, right = sides
        everything = [parsed(part) for part in left + right]
        names = sorted({name for atoms, _charge in everything for name in atoms})
        rows = [[atoms.get(name, 0) * (1 if at < len(left) else -1) for at, (atoms, _charge) in enumerate(everything)] for name in names]
        rows.append([charge * (1 if at < len(left) else -1) for at, (_atoms, charge) in enumerate(everything)])
        ways = s.Matrix(rows).nullspace()
        if not ways:
            raise Problem("This can't be balanced")
        if len(ways) > 1:
            raise Problem("There's more than one way to balance this")
        counts = ways[0] * s.ilcm(*[v.q for v in ways[0]])
        counts = [int(v / s.igcd(*counts)) for v in counts]
        if all(v < 0 for v in counts):
            counts = [-v for v in counts]
        if any(v <= 0 for v in counts):
            raise Problem("This can't be balanced")
        for line in rows:                                           # every kind of atom, and the charge, counted again
            if sum(k * v for k, v in zip(line, counts)):
                raise no_answer()
        out = []
        for at, (text, count) in enumerate(zip(left + right, counts)):
            out += ([" → "] if at == len(left) else [" + "] if at else []) + ([f"{count} "] if count > 1 else []) + [written(text)]
        yield self.card("Balanced", ["row", *out])
        for text, count, (atoms, _charge) in zip(left + right, counts, everything):
            if atoms:
                yield self.card("Mass", ["row", f"{count} mol ", written(text), " = ", self.number_of(molar(atoms) * count, 8), " g"])

    def amount_of(self, found):
        made = parsed(found["what"])
        whole = molar(made[0])
        count = self.q.read_plain(found["count"])
        size = {"kg": 1000 / whole, "g": 1 / whole, "mg": 1 / whole / 1000, "mol": s.Integer(1), "mmol": s.Rational(1, 1000), "molecules": 1 / s.Rational("6.02214076e23")}
        plain = lambda unit: "g" if unit.startswith("gram") or unit == "mass" else "mol" if unit.startswith("mole") and unit != "molecules" else unit          # noqa: E731
        unit = plain(found["unit"])
        moles = count * size[unit]
        wish = plain(found["wish"] or found["first"] or "")
        cards = [("Amount", ["row", self.number_of(moles), " mol"], "mol"), ("Mass", ["row", self.number_of(moles * whole), " g"], "g"), ("Molecules", self.number_of(moles * s.Rational("6.02214076e23")), "molecules")]
        if wish in ("atoms",):
            cards.append(("Atoms", self.number_of(moles * s.Rational("6.02214076e23") * sum(made[0].values())), "atoms"))
        if wish in ("kg", "mg", "mmol"):
            cards.insert(0, ("Result", ["row", self.number_of(moles / size[wish]), f" {wish}"], wish))
        for title, box, kind in sorted(cards, key=lambda card: card[2] != wish):
            if kind != unit or title == "Result":
                yield self.card(title, box)
        yield self.card("Molar mass", ["row", self.number_of(whole, 9), " g/mol"])

    def acid(self, found):
        """pH of 0.01 mol/L, also of a weak acid: pH of 0.1 mol/L, Ka = 1.8E−5"""
        count = self.q.read(found["count"].strip())
        if not count.is_real or count < 0:
            raise no_answer()
        ten = lambda v: s.N(-s.log(v, 10), 6)               # noqa: E731
        if not found["unit"]:                               # pH 3: how much is in it?
            yield self.card("Acid (H⁺)", ["row", self.number_of(s.Integer(10) ** -count, 5), " mol/L"])
            yield self.card("Base (OH⁻)", ["row", self.number_of(s.Integer(10) ** (count - 14), 5), " mol/L"], note="In water at 25 °C")
            return
        much = count * (s.Rational(1, 1000) if found["unit"].startswith("m") and found["unit"][1] in "Mm" else 1)
        if not much > 0:
            raise no_answer()
        base, water = bool(found["base"]), s.Rational(1, 10 ** 14)
        if found["strong"]:
            value = self.q.read(found["value"])
            strong = s.Integer(10) ** -value if found["strong"].startswith("p") else value
            if not strong > 0:
                raise no_answer()
            base = found["strong"].endswith("b")
            # x³ + K x² − (K C + Kw) x − K Kw = 0, with the water's own part
            x = s.Symbol("x")
            roots = [v for v in s.Poly(x ** 3 + strong * x ** 2 - (strong * much + water) * x - strong * water, x).nroots(n=25, maxsteps=200) if v.is_real and v > 0]
            free = max(roots)
        else:
            free = (much + s.sqrt(much ** 2 + 4 * water)) / 2
        value = 14 - ten(free) if base else ten(free)
        yield self.card("pH", self.exact(s.N(value, 5)), note="In water at 25 °C")
