"""Units and constants in the calculator's Algebra: 5 km + 300 m, 60 mph in km/h, √(2 × 9.81 m/s² × 10 m), h c / 500 nm.

A unit is read as a number times metres, kilograms, seconds and so on, each a letter that's never negative. So everything the
Algebra can do with letters works with units as well, and whatever doesn't fit together, such as 5 m + 3 s, is seen at the end.
"""
import re

import sympy as s

import vatayana_algebra as algebra
from vatayana_calculator import Problem, flat, show
from vatayana_kept import LETTER

BASES = METRE, KILOGRAM, SECOND, AMPERE, KELVIN, MOLE, CANDELA, BIT = s.symbols("m_ kg_ s_ A_ K_ mol_ cd_ bit_", positive=True)
SIGNS = dict(zip(BASES, ("m", "kg", "s", "A", "K", "mol", "cd", "bit")))
ORDER = (KILOGRAM, METRE, SECOND, AMPERE, KELVIN, MOLE, CANDELA, BIT)
r = s.Rational
NEWTON = KILOGRAM * METRE / SECOND ** 2
JOULE, PASCAL = NEWTON * METRE, NEWTON / METRE ** 2
WATT = JOULE / SECOND
COULOMB = AMPERE * SECOND
VOLT = WATT / AMPERE
OHM = VOLT / AMPERE
CELSIUS, FAHRENHEIT = s.symbols("celsius fahrenheit", positive=True)            # only while a temperature is read

PREFIXES = {"Q": 30, "R": 27, "Y": 24, "Z": 21, "E": 18, "P": 15, "T": 12, "G": 9, "M": 6, "k": 3, "h": 2, "da": 1, "d": -1, "c": -2, "m": -3, "µ": -6, "μ": -6, "u": -6, "n": -9, "p": -12, "f": -15, "a": -18}
LONG_PREFIXES = {"giga": 9, "mega": 6, "kilo": 3, "hecto": 2, "deci": -1, "centi": -2, "milli": -3, "micro": -6, "nano": -9, "pico": -12}
INCH = r("0.0254") * METRE
FOOT, YARD, MILE = 12 * INCH, 36 * INCH, 63360 * INCH
POUND = r("0.45359237") * KILOGRAM
G0 = r("9.80665") * METRE / SECOND ** 2
LITRE, GALLON = METRE ** 3 / 1000, 231 * INCH ** 3
MINUTE, HOUR, DAY = 60 * SECOND, 3600 * SECOND, 86400 * SECOND
# With a prefix, such as km or mA
METRIC = {"m": METRE, "g": KILOGRAM / 1000, "s": SECOND, "A": AMPERE, "K": KELVIN, "mol": MOLE, "cd": CANDELA, "N": NEWTON, "J": JOULE, "W": WATT, "Pa": PASCAL, "C": COULOMB, "V": VOLT, "Ω": OHM, "Ohm": OHM,
          "F": COULOMB / VOLT, "H": VOLT * SECOND / AMPERE, "Wb": VOLT * SECOND, "T": VOLT * SECOND / METRE ** 2, "S": 1 / OHM, "Hz": 1 / SECOND, "Bq": 1 / SECOND, "Gy": JOULE / KILOGRAM, "Sv": JOULE / KILOGRAM,
          "lm": CANDELA, "lx": CANDELA / METRE ** 2, "L": LITRE, "l": LITRE, "eV": r("1.602176634e-19") * JOULE, "bar": 10 ** 5 * PASCAL, "cal": r("4.184") * JOULE, "Wh": 3600 * JOULE,
          "bit": BIT, "B": 8 * BIT, "bps": BIT / SECOND, "pc": r("30856775814913673") * METRE, "M": MOLE / LITRE}
PLAIN = {"min": MINUTE, "h": HOUR, "hr": HOUR, "hrs": HOUR, "d": DAY, "wk": 7 * DAY, "yr": r("365.25") * DAY, "t": 1000 * KILOGRAM, "ha": 10 ** 4 * METRE ** 2, "Å": METRE / 10 ** 10, "u": r("1.66053906892e-27") * KILOGRAM, "Da": r("1.66053906892e-27") * KILOGRAM,
         "in": INCH, "ft": FOOT, "yd": YARD, "mi": MILE, "nmi": 1852 * METRE, "mph": MILE / HOUR, "mpg": MILE / GALLON, "kph": 1000 * METRE / HOUR, "kmh": 1000 * METRE / HOUR, "kn": 1852 * METRE / HOUR, "kt": 1852 * METRE / HOUR, "oz": POUND / 16, "lb": POUND, "lbs": POUND,
         "st": 14 * POUND, "lbf": POUND * G0, "kgf": KILOGRAM * G0, "psi": POUND * G0 / INCH ** 2, "hp": 550 * FOOT * POUND * G0 / SECOND, "PS": 75 * KILOGRAM * G0 * METRE / SECOND, "BTU": r("1055.05585262") * JOULE,
         "atm": 101325 * PASCAL, "mmHg": r("133.322387415") * PASCAL, "Torr": r(101325, 760) * PASCAL, "torr": r(101325, 760) * PASCAL, "gal": GALLON, "qt": GALLON / 4, "pt": GALLON / 8, "cup": GALLON / 16, "tbsp": GALLON / 256, "tsp": GALLON / 768,
         "ac": MILE ** 2 / 640, "ly": 9460730472580800 * METRE, "AU": 149597870700 * METRE, "au": 149597870700 * METRE, "rad": s.Integer(1), "sr": s.Integer(1), "deg": s.pi / 180, "rev": 2 * s.pi, "rpm": 2 * s.pi / MINUTE, "°C": KELVIN, "°F": r(5, 9) * KELVIN,
         "KiB": 8 * 2 ** 10 * BIT, "MiB": 8 * 2 ** 20 * BIT, "GiB": 8 * 2 ** 30 * BIT, "TiB": 8 * 2 ** 40 * BIT, "dyn": NEWTON / 10 ** 5, "erg": JOULE / 10 ** 7, "G": VOLT * SECOND / METRE ** 2 / 10 ** 4, "Ci": 37 * 10 ** 9 / SECOND, "Ah": 3600 * COULOMB, "mAh": r("3.6") * COULOMB}
# Written out. What's behind the names in other languages is the same.
NAMES = {"metre meter mètre metro metros mètres": "m", "gram gramme gramm gramo gramos": "g", "second sec sekunde sekunden seconde segundo segundos": "s", "minute minuten minuto minutos": "min", "hour stunde stunden heure heures hora horas": "h",
         "day tag tage tagen jour jours día días": "d", "week woche wochen semaine semaines semana semanas": 7 * DAY, "year jahr jahre jahren année années año años": r("365.25") * DAY, "litre liter litro litros": "L", "newton": "N", "joule": "J", "watt": "W", "pascal": "Pa",
         "volt": "V", "ampere amp ampère": "A", "ohm": "Ω", "coulomb": "C", "farad": "F", "henry": "H", "tesla": "T", "weber": "Wb", "hertz": "Hz", "kelvin": "K", "mole": "mol", "candela": "cd", "tonne ton": "t", "electronvolt": "eV", "byte": "B", "bit": "bit", "calorie": "cal", "bar": "bar",
         "inch inches zoll": "in", "foot feet": "ft", "yard": "yd", "mile meile meilen milla millas": "mi", "ounce": "oz", "pound": "lb", "stone": "st", "gallon": "gal", "acre": "ac", "hectare": "ha", "knot": "kn", "horsepower": "hp", "atmosphere": "atm", "parsec": "pc", "light-year lightyear": "ly",
         "degree celsius": "°C", "celsius": "°C", "fahrenheit": "°F", "radian": "rad", "degree": "deg", "revolution": "rev", "pint": "pt", "quart": "qt", "teaspoon": "tsp", "tablespoon": "tbsp"}
WORDS = {}
for names, what in NAMES.items():
    for name in names.split() if "degree celsius" != names else ["degree celsius", "degrees celsius"]:
        WORDS[name] = WORDS[name + "s"] = what

# From CODATA 2022 and the International Astronomical Union: the sign, the value, its unit, and whether it's exact
CONSTANTS = {
    "speed of light": ("c", 299792458, "m/s", True), "planck constant": ("h", "6.62607015e-34", "J·s", True), "reduced planck constant": ("ħ", r("6.62607015e-34") / (2 * s.pi), "J·s", True), "gravitational constant": ("G", "6.67430e-11", "N·m²/kg²", False),
    "standard gravity": ("g", "9.80665", "m/s²", True), "elementary charge": ("qₑ", "1.602176634e-19", "C", True), "boltzmann constant": ("k", "1.380649e-23", "J/K", True), "avogadro constant": ("Nₐ", "6.02214076e23", "1/mol", True),
    "gas constant": ("R", r("1.380649e-23") * r("6.02214076e23"), "J/(mol·K)", True), "faraday constant": ("F", r("1.602176634e-19") * r("6.02214076e23"), "C/mol", True), "electric constant": ("ε₀", "8.8541878188e-12", "F/m", False),
    "magnetic constant": ("μ₀", "1.25663706127e-6", "N/A²", False), "coulomb constant": ("kₑ", "8.9875517862e9", "N·m²/C²", False),
    "stefan-boltzmann constant": ("σ", 2 * s.pi ** 5 * r("1.380649e-23") ** 4 / (15 * r("6.62607015e-34") ** 3 * 299792458 ** 2), "W/(m²·K⁴)", True), "wien constant": ("b", "2.897771955e-3", "m·K", False),
    "rydberg constant": ("R∞", "10973731.568157", "1/m", False), "fine-structure constant": ("α", "7.2973525643e-3", "", False), "bohr radius": ("a₀", "5.29177210544e-11", "m", False), "bohr magneton": ("μB", "9.2740100657e-24", "J/T", False),
    "electron mass": ("mₑ", "9.1093837139e-31", "kg", False), "proton mass": ("mₚ", "1.67262192595e-27", "kg", False), "neutron mass": ("mₙ", "1.67492750056e-27", "kg", False), "atomic mass constant": ("u", "1.66053906892e-27", "kg", False),
    "standard atmosphere": ("atm", 101325, "Pa", True), "molar volume": ("Vm", r("1.380649e-23") * r("6.02214076e23") * r("273.15") / 101325 * 1000, "L/mol", True),
    "mass of the earth": ("", "5.9722e24", "kg", False), "radius of the earth": ("", 6371, "km", False), "mass of the sun": ("", "1.98841e30", "kg", False), "radius of the sun": ("", 695700, "km", False), "mass of the moon": ("", "7.346e22", "kg", False),
    "radius of the moon": ("", "1737.4", "km", False), "distance to the sun": ("", "149597870.7", "km", False), "distance to the moon": ("", 384400, "km", False), "luminosity of the sun": ("", "3.828e26", "W", False)}
ALSO = {"planck's constant": "planck constant", "h bar": "reduced planck constant", "h-bar": "reduced planck constant", "hbar": "reduced planck constant", "newton's gravitational constant": "gravitational constant", "acceleration due to gravity": "standard gravity", "gravity of earth": "standard gravity",
        "charge of an electron": "elementary charge", "electron charge": "elementary charge", "boltzmann's constant": "boltzmann constant", "avogadro's number": "avogadro constant", "avogadro's constant": "avogadro constant", "avogadro number": "avogadro constant", "ideal gas constant": "gas constant",
        "universal gas constant": "gas constant", "faraday's constant": "faraday constant", "vacuum permittivity": "electric constant", "permittivity of free space": "electric constant", "vacuum permeability": "magnetic constant", "permeability of free space": "magnetic constant", "coulomb's constant": "coulomb constant",
        "fine structure constant": "fine-structure constant", "stefan boltzmann constant": "stefan-boltzmann constant", "mass of an electron": "electron mass", "mass of the electron": "electron mass", "mass of a proton": "proton mass", "mass of the proton": "proton mass", "mass of a neutron": "neutron mass", "mass of the neutron": "neutron mass",
        "earth mass": "mass of the earth", "mass of earth": "mass of the earth", "earth's mass": "mass of the earth", "earth radius": "radius of the earth", "radius of earth": "radius of the earth", "earth's radius": "radius of the earth", "solar mass": "mass of the sun", "solar radius": "radius of the sun", "lunar mass": "mass of the moon",
        "distance from the earth to the sun": "distance to the sun", "distance from the earth to the moon": "distance to the moon", "solar luminosity": "luminosity of the sun",
        "lichtgeschwindigkeit": "speed of light", "velocidad de la luz": "speed of light", "vitesse de la lumière": "speed of light", "光速": "speed of light", "plancksches wirkungsquantum": "planck constant", "constante de planck": "planck constant", "普朗克常数": "planck constant", "gravitationskonstante": "gravitational constant",
        "constante de gravitación": "gravitational constant", "constante gravitationnelle": "gravitational constant", "引力常数": "gravitational constant", "avogadro-konstante": "avogadro constant", "número de avogadro": "avogadro constant", "nombre d'avogadro": "avogadro constant", "阿伏伽德罗常数": "avogadro constant",
        "gaskonstante": "gas constant", "constante de los gases": "gas constant", "constante des gaz": "gas constant", "气体常数": "gas constant", "elementarladung": "elementary charge", "carga elemental": "elementary charge", "charge élémentaire": "elementary charge", "元电荷": "elementary charge",
        "boltzmann-konstante": "boltzmann constant", "constante de boltzmann": "boltzmann constant", "玻尔兹曼常数": "boltzmann constant", "masse der erde": "mass of the earth", "masa de la tierra": "mass of the earth", "masse de la terre": "mass of the earth", "地球质量": "mass of the earth",
        "erdradius": "radius of the earth", "radio de la tierra": "radius of the earth", "rayon de la terre": "radius of the earth", "地球半径": "radius of the earth"}
PHRASE = re.compile("(?:the\\s+|die\\s+|la\\s+)?(" + "|".join(re.escape(name) for name in sorted({*CONSTANTS, *ALSO}, key=len, reverse=True)) + r")(?![a-zà-ü])", re.I)
LETTERS = {sign: name for name, (sign, *_rest) in CONSTANTS.items() if sign and len(sign) < 3 and sign not in ("u", "b", "atm")} | {"N_A": "avogadro constant", "NA": "avogadro constant", "k_B": "boltzmann constant", "kB": "boltzmann constant", "m_e": "electron mass", "m_p": "proton mass", "m_n": "neutron mass", "k_e": "coulomb constant",
           "ε_0": "electric constant", "μ_0": "magnetic constant", "µ₀": "magnetic constant", "a_0": "bohr radius", "g₀": "standard gravity", "g_0": "standard gravity", "h₀": "planck constant", "ℏ": "reduced planck constant", "q_e": "elementary charge"}

NUMBER = r"(?:10\s*(?:\^\s*[(]?[+\-−]?\d+[)]?|[⁻⁰¹²³⁴-⁹]+)(?![\d.,])|\d[\d.,']*(?:[eE][+\-−]?\d+|\s*[×·*]\s*10\s*(?:\^\s*[(]?[+\-−]?\d+[)]?|[⁻⁰¹²³⁴-⁹]+))?)"
POWER = r"(?:\s*\^\s*[({]?[-−]?\d+[)}]?|[⁻]?[¹²³⁴-⁹⁰]+)?"
NAME = r"(?:°\s?[CF]|[A-Za-zµμΩåÅäöüéèíñ]+(?:-year)?)"
SMALL = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻−", "0123456789--")


def lookup(name):
    """What a unit is worth, or None."""
    name = re.sub(r"°\s", "°", name)
    if name in PLAIN:
        return PLAIN[name]
    if name in METRIC:
        return METRIC[name]
    for size in (2, 1):
        if name[:size] in PREFIXES and name[size:] in METRIC and len(name) > size and name not in ("ml_",):
            if name[size:] in ("M", "bps", "B", "bit") and name[:size] in "dcmµμunpfah" and name[size:] != "M":
                return None                     # there's no small part of a bit
            return s.Integer(10) ** PREFIXES[name[:size]] * METRIC[name[size:]]
    low = name.lower()
    for long, power in ({"": 0} | LONG_PREFIXES).items():
        if low.startswith(long) and low[len(long):] in WORDS:
            what = WORDS[low[len(long):]]
            return s.Integer(10) ** power * (lookup(what) if isinstance(what, str) else what)
    return None


FOOT_POUND = re.compile(r"(?:ft\s?[·⋅ᐧ -]\s?lbf?|lbf?\s?[·⋅ᐧ -]\s?ft)(?![A-Za-z²³^])")
ONE = re.compile(rf"({NAME})({POWER})")
BETWEEN = re.compile(r"\s*(/|÷|\bper\b|pro\b|por\b|par\b|[·⋅ᐧ]|\*(?!\s)|(?=\s))\s*(\()?\s*", re.I)


def power(text):
    text = re.sub(r"[\s^(){}]", "", text).translate(SMALL)
    return int(text) if text else 1


def unit_at(text, at, skip=()):
    """The unit there, such as km/h or kg·m²/s²: (what it's worth, where it ends, its names), or None."""
    turning = FOOT_POUND.match(text, at)                # a foot times the weight of a pound
    found = turning or ONE.match(text, at)
    if not found or not turning and ( found[1] in skip or (value := lookup(found[1])) is None or text[found.end():found.end() + 1] == "(" and found[1] in ("min", "h", "g")):
        return None
    if abs(size := 1 if turning else power(found[2])) > 12 or size == 0:
        return None
    value, end, names = FOOT * POUND * G0 if turning else value ** size, found.end(), ["ft·lb" if turning else found[1]]
    while more := BETWEEN.match(text, end):
        sign, start = more[1], more.end()
        if not sign and more.end() == end:
            break
        deep = bool(more[2])
        if deep and sign not in ("/", "÷", "per"):
            break
        part = ONE.match(text, start)
        if not part or part[1] in skip or (one := lookup(part[1])) is None or not sign and part[1] in ("in", "a", "at", "pro", "par") or text[part.end():part.end() + 1] == "(" or abs(size := power(part[2])) > 12:
            break
        if deep:
            inside = unit_at(text, start, skip)
            if not inside or text[inside[1]:].lstrip()[:1] != ")":
                break
            one, stop, there = inside
            stop = text.index(")", stop) + 1
            value, end, names = value / one, stop, names + there
            continue
        below = -1 if sign in ("/", "÷") or sign.lower() in ("per", "pro", "por", "par") else 1
        value, end, names = value * one ** (below * size), part.end(), names + [part[1]]
    return value, end, names


def quantities(text, skip=()):
    """Every number with a unit behind it: (start, end of the number, end, value, names)."""
    out = []
    for found in re.finditer(rf"(?<![\w.^]){NUMBER}", text):
        at = found.end()
        gap = re.match(r"[\s ]*-?", text[at:]).end() if re.match(r"[\s ]*-?[A-Za-zµμΩÅ°]", text[at:]) else 0
        if re.match(r"\s*-\s", text[at:]) or text[at:at + 1] == "-":
            gap = 0
        if made := unit_at(text, at + gap, skip):
            value, end, names = made
            if not re.match(rf"[{LETTER}\d_]", text[end:]):
                out.append((found.start(), at, end, value, names, gap > 0))
    return out


def whole_unit(text):
    """The unit, if there's nothing else in the text."""
    if text.startswith("1/") and (made := whole_unit(text[2:])):
        return 1 / made[0], made[1] + 2, made[2]
    made = unit_at(text.strip(), 0)
    return made if made and made[1] == len(text.strip()) else None


def turned(text):
    """(what to work out, the unit it should have, its name) for “5 ft in cm”. Without a wish: (text, None, None)"""
    if found := re.fullmatch(r"(?:convert|change|turn|umrechnen|convierte|convertir|convertis)\s+(.+)", text, re.I):
        text = found[1]
    if found := re.fullmatch(r"how many\s+(.+?)\s+(?:are there\s+)?(?:are|is|in|equal|make up|fit in(?:to)?)\s+(?:there\s+)?(?:in\s+)?(?:(an?|one|1)\s+)?(.+)", text, re.I):
        if made := whole_unit(found[1]):
            rest = found[3] if re.match(r"\d|\(", found[3]) else "1 " + found[3]
            return rest, made[0], found[1].strip()
    last = None
    for at in [m.start() for m in re.finditer(r"\s(?=(?:in|to|into|as|en|auf|à)\s)|→|->", text, re.I)]:
        found = re.compile(r"\s*(?:in|to|into|as|en|auf|à|→|->)\s+", re.I).match(text, at) or re.compile(r"\s*(?:→|->)\s*").match(text, at)
        if found and text[:at].strip() and (made := whole_unit(text[found.end():])):
            last = text[:at].strip(), made[0], text[found.end():].strip()
    return last or (text, None, None)


def fits(text, skip=()):
    """Is it about units? 5 km is (2), and so is 5 m / 2 s, most likely (1), but 5m + 3 is about the letter m (0)."""
    if PHRASE.search(text):
        return 2
    rest, wish, _name = turned(text)
    there = quantities(rest, skip)
    if not there:
        return 0
    if any(len(names) > 1 or len(names[0]) > 1 for *_rest, names, _gap in there) or wish is not None:
        return 2
    if re.search("[,;]", rest) and all(re.fullmatch(rf"\s*[{LETTER}][{LETTER}\d_₀-₉]*\s*=\s*{NUMBER}\s+{NAME}\s*", part) for part in re.split("[,;]", rest)):         # P = 100 W, t = 1 h
        return 2
    # Only single letters: 5 N × 2 m, W = 5 N × 2 m, σ × (300 K)^4
    left, equals = rest, re.match(r"\s*[A-Zλ]\s*=(?=[^=]+$)", rest)
    for start, _middle, end, *_rest in reversed(there):
        left = left[:start] + left[end:]
    left = left[equals.end():] if equals else left
    if re.search("[=<>≤≥]", left) or re.search(r"[A-Za-z]", re.sub(r"sqrt|sin|cos|tan|(?<![A-Za-z])[GRFk](?![A-Za-z])" if equals else "sqrt|sin|cos|tan", "", left)) or not any(gap for *_rest, gap in there):
        return 0
    return int(len(there) > 1 or bool(re.search(r"[+\-−×·*/÷√]", rest)) and there[0][4][0] in set("NJWVAKCFHTL"))


def swap(question, text, skip=()):
    """Puts a letter in the place of each number with its unit, of each constant and each capital letter."""
    text = re.sub(r"(\d+)\s*'\s*(\d+(?:\.\d+)?)\s*(?:\"|'')", r"(\1 ft + \2 in)", text)
    text = PHRASE.sub(lambda m: question.stand_in(constant(question, m[1])), text)
    there = quantities(text, skip)
    if not question.kept.deep and not question.strong:                      # √(2 g h) with h = 20 m: there, g and h are letters
        there = [one for one in there if one[4][0] not in LETTERS]
    warm = [one for one in there if one[4] in (["°C"], ["°F"], ["celsius"], ["fahrenheit"], ["degrees celsius"], ["degree celsius"])]
    apart = any("°C" in names and len(names) > 1 for *_rest, names, _gap in there)        # J/(kg °C): only the difference counts
    out, at, before = [], 0, None
    for one in there:
        start, middle, end, value, names, _gap = one
        number = question.read_plain(text[start:middle])
        if one in warm and not apart:
            if minus := re.search(r"(?:^|[(=,])\s*([-−])\s*$", text[:start]):               # −40 °C
                start, number = minus.start(1), -number
            if number < (r("-273.15") if "C" in names[0].upper()[:2] else r("-459.67")):
                raise Problem("Nothing can be colder than −273.15 °C")
            value = (number + r("273.15")) * KELVIN if "C" in names[0].upper()[:2] else (number + r("459.67")) * r(5, 9) * KELVIN
        else:
            value = number * value
        mark = question.stand_in(value).strip()
        gap = text[at:start]
        if before is not None and not gap.strip() and same(before[0], value) and s.Abs(value / before[0]).subs({b: 1 for b in BASES}) < 1:            # 5 ft 3 in
            out[-1] = f"({out[-1]}+{mark})"
        else:
            out += [gap, mark]
        before, at = (value,), end
        question.typed.append((names, one[3], text[middle:end].strip()))
    text = "".join(out) + text[at:]
    for found in reversed(list(re.finditer(rf"(?<=[)/÷]) *({NAME}{POWER})", text))):       # (3 + 4) m, 60 / min
        if (made := unit_at(text, found.start(1), skip)) and (len(made[2][0]) > 1 or text[found.start() - 1] == ")") and not re.match(r"\s*\(", text[made[1]:]) and made[2][0] not in LETTERS and not re.match(rf"[{LETTER}\d_]", text[made[1]:]):
            text = f"{text[:found.start()]} {question.stand_in(made[0])} {text[made[1]:]}"
            question.typed.append((made[2], made[0], found[1]))
    return letters(question, text, skip)


SIGN = re.compile(rf"(?<![{LETTER}A-Z_])(R∞|[A-ZΑ-Ωħℏ](?:_?[A-Za-z0-9₀-₉]|[ₐₑₚₙ])?|[a-zµμεσα](?:_[A-Za-z0-9]|[₀ₐₑₚₙB]))(?![{LETTER}A-Z_])")


def letters(question, text, skip=()):
    """Capital letters, and signs such as ε₀, which the reader doesn't know. Then the constants among the small ones."""
    def capital(found):
        name = found[1]
        if name in skip:
            return name
        if name in LETTERS and question.constants and name not in question.asked:
            return question.stand_in(constant(question, LETTERS[name]))
        if name in LETTERS or name[0].isupper() and len(name) < 3:
            return question.stand_in(s.Symbol(name.replace("_", "").translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))))
        return name
    text = SIGN.sub(capital, text)
    if question.constants:
        for name in ("c", "h", "g", "k", "σ", "α"):
            if name not in skip and name not in question.asked:
                text = re.sub(rf"(?<![{LETTER}A-Z\d_]){name}(?![{LETTER}A-Z\d_₀-₉]|\s*\()|(?<=[\d)]){name}(?![{LETTER}A-Z\d_₀-₉]|\s*\()", lambda m, name=name: question.stand_in(constant(question, LETTERS[name])), text)
    return text


def constant(question, name):
    name = re.sub(r"\s+", " ", name.lower().replace("’", "'"))
    name = ALSO.get(name, name)
    _sign, value, unit, exact = CONSTANTS[name]
    if name not in question.named:
        question.named.append(name)
    question.rounded = question.rounded or not exact
    return r(value) * whole_unit(unit)[0] if unit and not isinstance(value, s.Expr) else value * whole_unit(unit)[0] if unit else r(value)


# What comes out

def has(e):
    return bool(getattr(e, "free_symbols", set()) & set(BASES))


def sizes(e):
    """How often each of the basic units is in it: {METRE: 1, SECOND: -1}. Sums must have the same in every part."""
    if not has(e):
        return {}
    if e in BASES:
        return {e: s.Integer(1)}
    if e.is_Mul:
        out = {}
        for part in e.args:
            for base, count in sizes(part).items():
                out[base] = out.get(base, 0) + count
        return {base: count for base, count in out.items() if count}
    if e.is_Pow and not has(e.exp):
        return {base: count * e.exp for base, count in sizes(e.base).items()}
    if e.is_Add or isinstance(e, (s.Max, s.Min)):
        parts = [sizes(part) for part in e.args if part != 0]
        if all(part == parts[0] for part in parts):
            return parts[0]
        raise Problem("These units don't fit together")
    if isinstance(e, s.Abs):
        return sizes(e.args[0])
    raise Problem("These units don't fit together")


def same(a, b):
    try:
        return sizes(a) == sizes(b)
    except Problem:
        return False


def of(dims):
    return s.Mul(*[base ** count for base, count in dims.items()])


def amount(e, unit=None):
    """How many of that unit it is."""
    dims = sizes(e)
    return s.simplify(s.powsimp(e.subs({base: 1 for base in dims}, simultaneous=True) / (unit.subs({base: 1 for base in BASES}) if unit is not None else 1)))


DERIVED = [("N", NEWTON), ("J", JOULE), ("W", WATT), ("Pa", PASCAL), ("C", COULOMB), ("V", VOLT), ("Ω", OHM), ("F", COULOMB / VOLT), ("H", VOLT * SECOND / AMPERE), ("Wb", VOLT * SECOND), ("T", VOLT * SECOND / METRE ** 2)]
JOINED = {whole_unit(text)[0]: text for text in ("W/m²", "J/K", "J·s", "N/m", "V/m", "J/mol", "J/(mol·K)", "J/(kg·K)", "W/(m·K)", "W/(m²·K)", "Pa·s", "Ω·m", "A/m", "J/kg", "V/A", "N/C", "C/mol")}
OTHER = {        # what people know better, for each kind: the unit, and between which sizes it's worth showing
    METRE: ("km", "cm", "mm", "µm", "nm", "mi", "ft", "in", "ly", "AU"), KILOGRAM: ("kg", "g", "mg", "t", "lb", "oz"), SECOND: ("ms", "µs", "ns"), METRE / SECOND: ("km/h", "mph"), METRE ** 2: ("cm²", "ha", "km²", "ft²"), METRE ** 3: ("L", "mL", "cm³", "gal"),
    JOULE: ("kWh", "kcal", "eV"), WATT: ("hp",), PASCAL: ("bar", "atm", "psi"), KELVIN: (), BIT: ("MB", "GB", "MiB", "GiB"), BIT / SECOND: ("Mbit/s", "MB/s"), 1 / SECOND: ("Hz", "MHz", "GHz", "THz", "rpm"), KILOGRAM / METRE ** 3: ("g/cm³", "g/L"), MOLE / METRE ** 3: ("mol/L",)}


def base_name(dims):
    """kg·m²/s²"""
    above = [(base, dims[base]) for base in ORDER if dims.get(base, 0) > 0]
    below = [(base, -dims[base]) for base in ORDER if dims.get(base, 0) < 0]
    one = lambda base, count: SIGNS[base] if count == 1 else ["sup", SIGNS[base], str(count)]                  # noqa: E731
    def line(parts):
        out = []
        for part in parts:
            out += ["·"] * bool(out) + [one(*part)]
        return out
    out = line(above) or ["1"]
    if below:
        out += ["/"] + (line(below) if len(below) == 1 else ["("] + line(below) + [")"])
    return ["row", *out]


def named(text):
    """A unit as it was typed, tidied: m/s^2 is m/s²."""
    text = re.sub(r"\s*\^\s*[({]?([-−]?\d+)[)}]?", lambda m: m[1].replace("-", "⁻").replace("−", "⁻").translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")), text.strip())
    text = re.sub(r"\s*(?:\bper\b|/|÷)\s*", "/", text)
    if isinstance(short := WORDS.get(text.lower()), str):
        return short
    return re.sub(r"(?<=[\w²³])\s*[*×⋅ᐧ·]\s*(?=\w)|(?<=[A-Za-zΩµ²³])\s+(?=[A-Za-zΩµ])", "·", text)


def best(e, typed, dims):
    """The unit that suits it: (its name, what it's worth)."""
    for names, value, text in typed:
        if value.free_symbols and same(value, e) and value not in (KELVIN, r(5, 9) * KELVIN):
            return named(text), value
    if dims == {METRE: 1}:                                                      # 60 mph × 2 h is 120 miles
        for _names, _value, text in typed:
            text = {"mph": "mi", "kph": "km", "kmh": "km", "kn": "nmi"}.get(text) or text.split("/")[0].strip()
            if text in ("mi", "km", "nmi", "ft", "cm", "mm"):
                return text, whole_unit(text)[0]
    base = of(dims)
    lengths = {named(text): value for _names, value, text in typed if value.free_symbols and sizes(value) == {METRE: 1}}
    if len(lengths) == 1 and dims in ({METRE: 2}, {METRE: 3}):                  # 5 cm × 3 cm is 15 cm²
        ((name, value),) = lengths.items()
        return name + ("²" if dims[METRE] == 2 else "³"), value ** dims[METRE]
    for sign, value in DERIVED:
        if sizes(value) == dims:
            size = s.N(s.Abs(amount(e, value)))
            if size.is_number and size > 0:
                for prefix, count in (("G", 9), ("M", 6), ("k", 3), ("", 0), ("m", -3), ("µ", -6), ("n", -9), ("p", -12)):
                    if 10.0 ** count <= size * (1 + 1e-12) < 10.0 ** (count + 3):
                        return prefix + sign, value * s.Integer(10) ** count
            return sign, value
    return (JOINED[base] if base in JOINED else base_name(dims)), base


def clock(e, shape):
    """1 h 1 min 5 s"""
    left, out = s.nsimplify(amount(e)), []
    if not left.is_Rational or left < 60 or left > 86400 * 1000:
        return None
    for sign, size in (("d", 86400), ("h", 3600), ("min", 60)):
        if (count := s.floor(left / size)) > 0:
            out += [" "] * bool(out) + [f"{count} {sign}"]
            left -= count * size
    if left:
        out += [" ", shape(s.Float(left, 6) if not left.is_Integer else left), " s"]
    return ["row", *out] if len(out) > 1 else None


def number(value, work, count=10):
    """A number that people can read: 6.626·10⁻³⁴"""
    near = s.N(value, count)
    if not near.is_real or near == 0:
        return work.exact(near)
    size = s.floor(s.log(s.Abs(near), 10).evalf(30)) if near else 0
    if -4 <= size < 9 or value.is_Integer and size < 12:
        near = value if value.is_Integer else near
        return work.exact(near)
    front = near / s.Integer(10) ** size
    return ["row", work.exact(s.N(front, count)), "·", ["sup", "10", ("−" if size < 0 else "") + str(abs(size))]]


def alone(text):
    """5 s as the value of something is five seconds."""
    text = re.sub(r"^\((.*)\)$", r"\1", text.strip())
    there = quantities(text)
    return fits(text) or len(there) == 1 and there[0][0] == 0 and there[0][2] == len(text) and there[0][-1]


def box(shape, e):
    """Something with units, wherever it stands: 9.81 m/s²"""
    try:
        dims = sizes(e)
        if any(count.q > 1 for count in dims.values()):
            raise Problem("These units don't fit together")
        name, unit = best(e, shape.typed, dims)
    except Problem:
        back = {base: s.Symbol(sign) for base, sign in SIGNS.items()}
        return shape.make(e.xreplace(back))
    size = amount(e, unit)
    return ["row", ["paren", shape(size)] if size.is_Add else shape(size), " ", named(name) if isinstance(name, str) else name]


class Units:
    """Part of vatayana_algebra's Work: answers with units."""

    def with_units(self, parts):
        if len(parts) > 1:                              # 5 cm, 7 cm, 9 cm
            yield from self.do_data()
            return
        e = self.q.read(self.q.text)
        self.whole_one = PHRASE.fullmatch(self.q.text.strip())
        if degrees := self.degrees_only():
            yield degrees
        elif e.is_Matrix:
            yield self.card("Result", e)
        elif self.whole_one:
            if (unit := CONSTANTS[self.q.named[0]][2]) and self.q.wish is None:
                self.q.typed.append(([unit], whole_unit(unit)[0], unit))
            yield from self.measured_(e, NAMED[self.q.named[0]])
        else:
            yield from self.measured_(e)
        yield from self.constants_used()

    whole_one = None

    def degrees_only(self):
        """20 °C + 5 °C is 25 °C. Everywhere else, 20 °C is 293.15 K."""
        there = quantities(self.q.text)
        if self.q.wish is not None or len(there) < 2 or any(re.sub(r"\s", "", names[0]) != "°C" and re.sub(r"\s", "", names[0]) != "°F" or names != there[0][4] for *_rest, names, _gap in there):
            return None
        text = self.q.text
        for _start, middle, end, *_rest in reversed(there):
            text = text[:middle] + text[end:]
        if re.search(r"[^\d.,\s+\-−()]", text):
            return None
        return self.card("Result", ["row", self.shape(self.q.read_plain(text)), " ", re.sub(r"\s", "", there[0][4][0])])

    def units_solved(self, parts, letters_):
        """10 N = m × 2 m/s², or a comparison."""
        q = self.q
        known = dict(q.known)
        wanted = [s.Symbol(letter) for letter in letters_]

        def read(constants):
            q.known, q.typed[:], q.named, q.constants = dict(known), [], [], constants
            q.kept.marks.clear()
            rules = [q.statement(part) for part in parts]
            there = set().union(*(rule.free_symbols for rule in rules)) - set(BASES)
            return rules, there
        rules, there = read(False)
        q.asked = {letter.name for letter in {*wanted, *(rule.lhs for rule in rules if rule.lhs.is_Symbol)}}           # F = … asks for F
        usual = {letter for letter in there if letter.name in LETTERS and letter.name not in q.asked}
        if usual and there - usual:                     # E = m c²: c is known
            rules, there = read(True)
        if missing := [letter for letter in wanted if letter not in there]:
            raise Problem("There's no {letter} in it", letter=missing[0].name)
        if not there:
            for rule in rules:
                if isinstance(rule, (s.logic.boolalg.BooleanTrue, s.logic.boolalg.BooleanFalse)):
                    found = bool(rule)
                else:
                    if sizes(rule.lhs) != sizes(rule.rhs):
                        raise Problem("These units don't fit together")
                    found = s.simplify(rule.func(amount(rule.lhs), amount(rule.rhs)))
                    if found not in (True, False):
                        raise Problem("No answer was found for this")
                yield self.card("Is it true?", ["word", "Yes" if found else "No"])
            return
        if any(not isinstance(rule, s.Eq) for rule in rules):
            raise Problem("No answer was found for this")
        wanted = wanted or sorted(there, key=lambda letter: letter.name)
        if len(wanted) > len(rules):
            alone_ = [rule.lhs for rule in rules if rule.lhs.is_Symbol and rule.lhs not in rule.rhs.free_symbols]       # F = m × 2 m/s² gives F
            wanted = alone_ if len(alone_) == len(rules) else wanted[:1] if len(rules) == 1 else wanted
        found = algebra.limited(lambda: s.solve([rule.lhs - rule.rhs for rule in rules], wanted, dict=True), 6) or []
        found = [one for one in found if not any(value.has(s.I) for value in one.values())][:4]
        if not found or not all(found):
            raise Problem("No answer was found for this")
        for one in found:
            for rule in rules:
                a, b = (side.subs(one) for side in (rule.lhs, rule.rhs))
                if not (a.free_symbols | b.free_symbols) - set(BASES) and 0 not in (a, b) and sizes(a) != sizes(b):
                    raise Problem("These units don't fit together")
        for letter in found[0]:
            values = list(dict.fromkeys(one.get(letter, letter) for one in found))              # the same in every solution: only once
            for value in values:
                if value.free_symbols - set(BASES):
                    yield self.card("Solution", ["row", self.shape(letter), " = ", self.shape(value)])
                else:
                    yield from self.measured_(value, "Solution", self.shape(letter), len(values) > 1)
        yield from self.constants_used()

    def measured_(self, e, title="Result", letter=None, short=False):
        """The answer in the unit that suits it, and in others."""
        q = self.q
        e = s.powsimp(s.powdenest(s.simplify(e), force=True))
        dims = sizes(e)
        start = [letter, " = "] if letter is not None else []
        if q.wish is not None:
            if sizes(q.wish) != dims:
                raise Problem("These units don't fit together")
            unit, name = q.wish, q.wish_name
        elif not dims:
            yield from self.result(title, e) if letter is None else [self.card(title, ["row", *start, self.shape(e)])]
            return
        else:
            name, unit = best(e, q.typed, dims)
        if any(count.q > 1 for count in dims.values()):
            raise Problem("These units don't fit together")
        size, letters_ = amount(e, unit), None
        if dims == {KELVIN: 1} and (q.wish is not None and not re.search("K$|kelvin", name) or q.wish is None and re.fullmatch(rf"\s*[-−]?{NUMBER}\s*{NAME}", q.text)):
            yield from self.temperature(e, title, start)
            return
        plain = size.free_symbols or not (size.is_Rational or q.rounded or self.has_decimals() or q.named) and s.count_ops(size) < 9
        box = self.shape(size) if plain else number(size, self)
        said = named(name) if isinstance(name, str) else name
        more = ["  ≈ ", number(size, self), " ", said] if plain and not size.free_symbols else []
        yield self.card(title, ["row", *start, box, " ", said, *more])
        self.last_text = f"({flat(self.exact(size) if plain else number(size, self, 15))} {flat(said)})" if not size.free_symbols else None
        if size.free_symbols:
            return
        others = []
        if dims == {SECOND: 1} and (spelled := clock(e, self.exact)):
            others.append(spelled)
        for other in OTHER.get(of(dims), ()):
            worth = whole_unit(other)[0]
            if any(worth == value for _names, value, _text in q.typed):
                continue
            count = s.N(amount(e, worth), 10)
            if worth != unit and .05 <= abs(count) < 50000 and flat(said) != other:
                others.append(["row", number(count, self, 8), " ", other])
        if q.wish is None and isinstance(said, str) and (basic := flat(base_name(dims))) != flat(said):
            others.append(["row", number(amount(e), self, 8), " ", base_name(dims)])
        for other in others[:0 if short else 3]:
            yield self.card("In other units", other)

    def temperature(self, e, title, start=()):
        kelvin = amount(e)
        wish = self.q.wish_name if self.q.wish is not None else None
        order = ["K", "°C", "°F"]
        first = re.sub(r"\s", "", wish or "") if wish else "K"
        first = {"celsius": "°C", "fahrenheit": "°F", "kelvin": "K"}.get(first.lower().replace("degrees", ""), first)
        order.sort(key=lambda sign: sign != first)
        made = {"K": kelvin, "°C": kelvin - r("273.15"), "°F": kelvin * r(9, 5) - r("459.67")}
        for at, sign in enumerate(order):
            box = ["row", *start, self.exact(s.N(made[sign], 12) if not made[sign].is_Integer else made[sign]), " ", sign]
            yield self.card(title if not at else "In other units", box)
        self.last_text = f"({flat(self.exact(s.N(kelvin, 15)))} K)"

    def constants_used(self):
        """Which constants were in it, so that nobody has to guess what c was."""
        for name in self.q.named:
            if not (self.whole_one and len(self.q.named) == 1):
                yield self.card(NAMED[name], self.constant_box(name))

    def constant_box(self, name):
        sign, value, unit, _exact = CONSTANTS[name]
        return ["row", *([sign, " = "] if sign else []), number(r(value) if not isinstance(value, s.Expr) else value, self, 12), *([" ", unit] if unit else [])]


NAMED = {        # as the window shows them
    "speed of light": "Speed of light", "planck constant": "Planck constant", "reduced planck constant": "Reduced Planck constant", "gravitational constant": "Gravitational constant", "standard gravity": "Gravity on Earth", "elementary charge": "Elementary charge",
    "boltzmann constant": "Boltzmann constant", "avogadro constant": "Avogadro constant", "gas constant": "Gas constant", "faraday constant": "Faraday constant", "electric constant": "Electric constant", "magnetic constant": "Magnetic constant", "coulomb constant": "Coulomb constant",
    "stefan-boltzmann constant": "Stefan-Boltzmann constant", "wien constant": "Wien constant", "rydberg constant": "Rydberg constant", "fine-structure constant": "Fine-structure constant", "bohr radius": "Bohr radius", "bohr magneton": "Bohr magneton", "electron mass": "Mass of an electron",
    "proton mass": "Mass of a proton", "neutron mass": "Mass of a neutron", "atomic mass constant": "Atomic mass constant", "standard atmosphere": "Standard atmosphere", "molar volume": "Molar volume of a gas", "mass of the earth": "Mass of the Earth", "radius of the earth": "Radius of the Earth",
    "mass of the sun": "Mass of the Sun", "radius of the sun": "Radius of the Sun", "mass of the moon": "Mass of the Moon", "radius of the moon": "Radius of the Moon", "distance to the sun": "Distance to the Sun", "distance to the moon": "Distance to the Moon", "luminosity of the sun": "Light output of the Sun"}
