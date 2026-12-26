"""Turns a question in words, or in LaTeX, into the short form that vatayana_algebra.py reads.

“What is the derivative of x cubed at x = 2?” becomes “slope x³ at x = 2”. Nothing is worked out here.
"""
import difflib
import re

NUMBERS = {word: str(at) for at, word in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {
    "twenty": "20", "thirty": "30", "fifty": "50", "hundred": "100", "thousand": "1000", "million": "1000000"}
TIMES = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "2nd": 2, "3rd": 3, "4th": 4, "5th": 5, "6th": 6, "once": 1, "twice": 2, "three times": 3}
FIXED = r"[−-]?\s*(?:[\d.,π√()+*/·^²³\s−-]|\be\b|\bpi\b|\binfinity\b|∞)+"            # a value without a letter in it
RELATION = "=<>≤≥≠"

# The first words of a question in German, Spanish, French and Chinese, and what stands between its parts.
LANGUAGES = [
    ({r"l[öo]e?se|gleichung": "solve", r"(?:die\s+)?(?:erste\s+)?ableitung\s+(?:von|der\s+funktion)": "derivative of", r"(?:die\s+)?zweite\s+ableitung\s+von": "second derivative of", r"leite(?=.*\sab$)": "derivative of",
      r"(?:das\s+)?integral\s+(?:von|über)|integriere|(?:die\s+)?stammfunktion\s+(?:von|zu)": "integral of", r"(?:der\s+)?grenzwert\s+von|limes\s+von": "limit of", r"faktorisiere": "factor", r"multipliziere(?=.*\saus$)|ausmultiplizieren": "expand",
      r"vereinfache": "simplify", r"(?:die\s+)?nullstellen\s+von": "roots of", r"(?:die\s+)?tangente\s+an": "tangent to", r"(?:die\s+)?fläche\s+zwischen": "area between", r"(?:die\s+)?fläche\s+unter": "area under", r"(?:die\s+)?wendepunkte?\s+von": "inflection points of",
      r"(?:die\s+)?(?:extrempunkte|extremwerte|extremstellen)\s+von": "critical points of", r"(?:der\s+|das\s+)?(?:die\s+)?(?:hochpunkte?|höchster\s+punkt|maximum)\s+von": "maximum of", r"(?:der\s+|das\s+)?(?:die\s+)?(?:tiefpunkte?|tiefster\s+punkt|minimum)\s+von": "minimum of",
      r"(?:der\s+)?definitionsbereich\s+von": "domain of", r"(?:der\s+)?wertebereich\s+von": "range of", r"(?:die\s+)?umkehrfunktion\s+von": "inverse function of", r"(?:die\s+)?asymptoten\s+von": "asymptotes of", r"zeichne": "plot", r"(?:die\s+|der\s+)?schnittpunkte?\s+von": "intersection of", r"(?:die\s+)?normale\s+an": "normal to", r"(?:die\s+)?periode\s+von": "period of",
      r"(?:die\s+)?bogenlänge\s+von": "arc length of", r"(?:das\s+)?rotationsvolumen\s+von": "volume of revolution of", r"(?:die\s+)?steigung\s+von": "slope of", r"(?:die\s+)?determinante\s+von": "determinant of",
      r"(?:die\s+)?inverse\s+von": "inverse of", r"(?:die\s+)?eigenwerte\s+von": "eigenvalues of", r"(?:der\s+)?mittelwert\s+von": "mean of", r"(?:die\s+)?wurzel\s+(?:aus|von)": "square root of", r"(?:die\s+)?primfaktoren\s+von": "prime factors of", r"(?:der\s+)?ggt\s+von": "gcd of",
      r"(?:das\s+)?kgv\s+von": "lcm of", r"(?:der\s+)?abstand\s+(?:zwischen|von)": "distance between", r"(?:der\s+)?mittelpunkt\s+(?:zwischen|von)": "midpoint of", r"(?:die\s+)?gerade\s+durch": "line through", r"was\s+ist|berechne|wie\s+viel\s+ist": ""},
     {r"\s+(?:ab|aus)$": "", r"\s+von\s+(\S+)\s+bis\s+": r" from \1 to ", r"\s+nach\s+([a-z])$": r" for \1", r"\s+für\s+([a-z])\s*(?:→|->|gegen)\s*": r" as \1 approaches ", r"\s+für\s+([a-z])$": r" for \1", r"\s+(?:bei|an\s+der\s+stelle)\s+([a-z])\s*=": r" at \1 =",
      r"\s+und\s+": " and ", r"\bunendlich\b": "∞", r"\s+prozent\b": "%", r"%\s+von\s+": "% of "}),
    ({r"resuelve|resolver": "solve", r"(?:la\s+)?derivada\s+de|deriva|derivar": "derivative of", r"(?:la\s+)?segunda\s+derivada\s+de": "second derivative of", r"(?:la\s+)?integral\s+de|integra|integrar": "integral of", r"(?:el\s+)?l[íi]mite\s+de": "limit of", r"factoriza|factorizar": "factor",
      r"desarrolla|expande|expandir": "expand", r"simplifica|simplificar": "simplify", r"(?:las\s+)?ra[íi]ces\s+de|(?:los\s+)?ceros\s+de": "roots of", r"(?:la\s+)?(?:recta\s+)?tangente\s+(?:a|de)": "tangent to", r"(?:el\s+)?[áa]rea\s+entre": "area between", r"(?:el\s+)?[áa]rea\s+bajo": "area under",
      r"(?:los\s+)?puntos?\s+de\s+inflexi[óo]n\s+de": "inflection points of", r"(?:los\s+)?puntos\s+cr[íi]ticos\s+de|(?:los\s+)?extremos\s+de": "critical points of", r"(?:el\s+)?m[áa]ximo\s+de": "maximum of", r"(?:el\s+)?m[íi]nimo\s+de": "minimum of", r"(?:el\s+)?dominio\s+de": "domain of",
      r"(?:el\s+)?(?:rango|recorrido)\s+de": "range of", r"(?:la\s+)?funci[óo]n\s+inversa\s+de": "inverse function of", r"(?:las\s+)?as[íi]ntotas\s+de": "asymptotes of", r"dibuja|grafica|representa": "plot", r"(?:la\s+|los\s+)?(?:intersecci[óo]n|puntos?\s+de\s+corte)\s+(?:de|entre)": "intersection of", r"(?:la\s+)?(?:recta\s+)?normal\s+a": "normal to", r"(?:el\s+)?per[íi]odo\s+de": "period of",
      r"(?:la\s+)?longitud\s+de\s+arco\s+de": "arc length of", r"(?:el\s+)?volumen\s+de\s+revoluci[óo]n\s+de": "volume of revolution of", r"(?:la\s+)?pendiente\s+de": "slope of", r"(?:el\s+)?determinante\s+de": "determinant of", r"(?:la\s+)?inversa\s+de": "inverse of",
      r"(?:los\s+)?valores\s+propios\s+de|(?:los\s+)?autovalores\s+de": "eigenvalues of", r"(?:la\s+)?media\s+de": "mean of", r"(?:la\s+)?ra[íi]z\s+cuadrada\s+de": "square root of", r"(?:la\s+)?distancia\s+entre": "distance between", r"(?:el\s+)?punto\s+medio\s+(?:entre|de)": "midpoint of", r"(?:la\s+)?recta\s+(?:que\s+pasa\s+)?por": "line through", r"¿?cu[áa]nto\s+es|calcula": ""},
     {r"\s+(?:de|desde)\s+(\S+)\s+(?:a|hasta)\s+(?=\S+$)": r" from \1 to ", r"\s+(?:cuando|si|quand|lorsque)\s+([a-z])\s*(?:→|->|tiende\s+a|tend\s+vers)\s*": r" as \1 approaches ", r"\s+para\s+([a-z])$": r" for \1", r"\s+respecto\s+(?:a|de)\s+([a-z])$": r" with respect to \1", r"\s+en\s+([a-z])\s*=": r" at \1 =",
      r"\s+y\s+": " and ", r"\binfinito\b": "∞", r"%\s+de\s+": "% of "}),
    ({r"r[ée]sous|r[ée]soudre|r[ée]solvez": "solve", r"(?:la\s+)?d[ée]riv[ée]e\s+(?:de|du)|d[ée]rive[rz]?": "derivative of", r"(?:la\s+)?d[ée]riv[ée]e\s+seconde\s+de": "second derivative of", r"(?:l['’])?int[ée]grale\s+de|(?:une\s+)?primitive\s+de|int[èe]gre[rz]?|int[ée]grer": "integral of",
      r"(?:la\s+)?limite\s+de": "limit of", r"factorise[rz]?": "factor", r"d[ée]veloppe[rz]?": "expand", r"simplifie[rz]?": "simplify", r"(?:les\s+)?(?:racines|z[ée]ros)\s+de": "roots of", r"(?:la\s+)?tangente\s+(?:à|de)": "tangent to", r"(?:l['’])?aire\s+entre": "area between", r"(?:l['’])?aire\s+sous": "area under",
      r"(?:les\s+)?points?\s+d['’]inflexion\s+de": "inflection points of", r"(?:les\s+)?points\s+critiques\s+de|(?:les\s+)?extrem(?:a|ums)\s+de": "critical points of", r"(?:le\s+)?maximum\s+de": "maximum of", r"(?:le\s+)?minimum\s+de": "minimum of", r"(?:le\s+|l['’])?(?:domaine|ensemble)(?:\s+de\s+d[ée]finition)?\s+de": "domain of",
      r"(?:l['’])?ensemble\s+image\s+de": "range of", r"(?:la\s+)?(?:fonction\s+)?r[ée]ciproque\s+de": "inverse function of", r"(?:les\s+)?asymptotes\s+de": "asymptotes of", r"trace[rz]|dessine[rz]?": "plot", r"(?:l['’]|les\s+)?(?:intersections?|points?\s+d['’]intersection)\s+(?:de|entre)": "intersection of", r"(?:la\s+)?normale\s+à": "normal to", r"(?:la\s+)?p[ée]riode\s+de": "period of",
      r"(?:la\s+)?longueur\s+d['’]arc\s+de": "arc length of", r"(?:le\s+)?volume\s+de\s+r[ée]volution\s+de": "volume of revolution of", r"(?:la\s+)?pente\s+de": "slope of", r"(?:le\s+)?d[ée]terminant\s+de": "determinant of", r"(?:l['’])?inverse\s+de": "inverse of",
      r"(?:les\s+)?valeurs\s+propres\s+de": "eigenvalues of", r"(?:la\s+)?moyenne\s+de": "mean of", r"(?:la\s+)?racine\s+carr[ée]e\s+de": "square root of", r"(?:la\s+)?distance\s+entre": "distance between", r"(?:le\s+)?milieu\s+(?:entre|de)": "midpoint of", r"(?:la\s+)?droite\s+(?:passant\s+)?par": "line through", r"combien\s+font|calcule[rz]?": ""},
     {r"\s+(?:de|entre)\s+(\S+)\s+(?:à|et)\s+(?=\S+$)": r" from \1 to ", r"\s+quand\s+([a-z])\s*(?:→|->|tend\s+vers)\s*": r" as \1 approaches ", r"\s+pour\s+([a-z])$": r" for \1", r"\s+par\s+rapport\s+à\s+([a-z])$": r" with respect to \1", r"\s+en\s+([a-z])\s*=": r" at \1 =",
      r"\s+et\s+": " and ", r"\bl['’]infini\b|\binfini\b": "∞", r"%\s+de\s+": "% of "}),
]
CHINESE = {"二阶导数": "second derivative of", "导数": "derivative of", "求导": "derivative of", "不定积分": "integral of", "定积分": "integral of", "积分": "integral of", "极限": "limit of", "因式分解": "factor", "展开": "expand", "化简": "simplify", "零点": "roots of", "切线": "tangent to",
           "拐点": "inflection points of", "极值": "critical points of", "最大值": "maximum of", "最小值": "minimum of", "定义域": "domain of", "值域": "range of", "反函数": "inverse function of", "渐近线": "asymptotes of", "画图": "plot", "交点": "intersection of", "周期": "period of", "弧长": "arc length of", "法线": "normal to", "斜率": "slope of", "画出": "plot", "行列式": "determinant of", "逆矩阵": "inverse of",
           "特征值": "eigenvalues of", "平均值": "mean of", "平均数": "mean of", "平方根": "square root of", "距离": "distance between", "中点": "midpoint of", "质因数": "prime factors of", "最大公约数": "gcd of", "最小公倍数": "lcm of", "解方程": "solve", "求解": "solve", "解": "solve"}

GREEK = {name: name for name in "alpha beta gamma delta epsilon eta theta kappa lambda mu nu xi rho sigma tau phi chi psi omega".split()} | {"varepsilon": "ε", "varphi": "φ", "vartheta": "θ"}
TEX = {"cdot": "·", "times": "×", "div": "÷", "pm": "±", "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ne": "≠", "neq": "≠", "infty": "∞", "to": "→", "rightarrow": "→", "pi": "π", "partial": "∂", "nabla": "∇", "cup": "∪", "cap": "∩", "setminus": "∖", "in": "∈", "notin": "∉", "subseteq": "⊆",
       "subset": "⊂", "emptyset": "∅", "land": "∧", "wedge": "∧", "lor": "∨", "vee": "∨", "lnot": "¬", "neg": "¬", "Rightarrow": "⇒", "Leftrightarrow": "⇔", "oplus": "⊕", "circ": "°", "ldots": "…", "dots": "…", "cdots": "…", "lbrace": "{", "rbrace": "}", "mid": "|", "vert": "|", "lvert": "|", "rvert": "|",
       "prime": "'", "arcsin": "asin", "arccos": "acos", "arctan": "atan", "left": "", "right": "", "big": "", "Big": "", "displaystyle": "", "limits": "", "quad": " ", "qquad": " ", "top": "ᵀ"} | GREEK


# LaTeX

def group(text, at):
    """What's in the { } there, or the one sign, and where it ends."""
    while at < len(text) and text[at] == " ":
        at += 1
    if at >= len(text):
        return "", at
    if text[at] == "\\":
        end = re.compile(r"\\[a-zA-Z]+|\\.").match(text, at)
        return (end[0], end.end()) if end else ("", at + 1)
    if text[at] != "{":
        return text[at], at + 1
    deep = 0
    for end in range(at, len(text)):
        deep += (text[end] == "{") - (text[end] == "}")
        if not deep:
            return text[at + 1:end], end + 1
    return text[at + 1:], len(text)


def ends_of(text, at):
    """The _{…} and ^{…} after ∫, ∑ or lim, in either order."""
    low = high = None
    while found := re.compile(r"\s*([_^])").match(text, at):
        what, at = group(text, found.end())
        if found[1] == "_":
            low = what
        else:
            high = what
    return low, high, at


def bracket(text, at):
    deep = 0
    for end in range(at, len(text)):
        deep += (text[end] == "(") - (text[end] == ")")
        if not deep:
            return text[at + 1:end], end + 1
    return text[at + 1:], len(text)


def from_latex(text, deep=0):
    if deep > 40:
        return text
    go = lambda part: from_latex(part, deep + 1)        # noqa: E731
    text = re.sub(r"\\begin\{([pbvBV]?matrix|array|cases)\}(?:\{[^}]*\})?(.*?)\\end\{\1\}", lambda m: table(m[1], m[2], go), text.strip().strip("$"), flags=re.S)
    text = re.sub(r"\\(?:[,;:! ]|left\.|right\.)", " ", text).replace("\\%", "%").replace("\\\\", ";")
    out, at = "", 0
    while at < len(text):
        c = text[at]
        if c in "^_":
            what, at = group(text, at + 1)
            what = go(what)
            out += what if what in ("°", "'", "ᵀ") else f"_({what})" if c == "_" and re.search("[+−-]", what) else c + what if c == "_" or re.fullmatch(r"\d|\w", what) else f"^({what})"
            continue
        if c != "\\":
            out, at = out + c, at + 1
            continue
        found = re.compile(r"\\([a-zA-Z]+)\s*").match(text, at)
        if not found:                           # \{ and the like
            out, at = out + text[at + 1:at + 2].strip("|"), at + 2
            continue
        name, at = found[1], found.end()
        if name in ("frac", "dfrac", "tfrac", "cfrac"):
            above, at = group(text, at)
            below, at = group(text, at)
            if re.fullmatch(r"\s*(?:d|\\partial)\s*(?:\^\{?\d\}?)?\s*", above) and re.match(r"\s*(?:d|\\partial)\s*[a-z]", below):
                out += f"{go(above)}/{go(below)} ".replace("∂ ", "∂")
            else:
                out += f"(({go(above)})/({go(below)}))"
        elif name == "sqrt":
            count = None
            if text[at:at + 1] == "[" and "]" in text[at:]:
                end = text.index("]", at)
                count, at = text[at + 1:end], end + 1
            inside, at = group(text, at)
            out += f"root({go(inside)}; {go(count)})" if count else f"√({go(inside)})"
        elif name in ("int", "iint", "iiint", "sum", "prod"):
            low, high, at = ends_of(text, at)
            sign, rest = {"int": "∫", "iint": "∬", "iiint": "∭", "sum": "∑", "prod": "∏"}[name], go(text[at:])
            return f"{out}{sign} {rest}" + (f"; {go(low)}…{go(high or 'infinity')}" if low is not None else "")
        elif name == "lim":
            low, _high, at = ends_of(text, at)
            return f"{out}lim {go(low or '')} {go(text[at:])}"
        elif name in ("text", "mathrm", "operatorname", "mathbf", "mathit", "vec", "hat", "overline", "bar"):
            inside, at = group(text, at)
            out += f" {go(inside)} " if name == "text" else go(inside)
        elif name == "log" and (small := re.compile(r"_\{?(\d+|[a-z])\}?\s*").match(text, at)):
            at = small.end()
            inside, at = bracket(text, at) if text[at:at + 1] == "(" else group(text, at)
            out += f"log({go(inside)}; {small[1]})"
        elif name in TEX:
            out += TEX[name] + " " * TEX[name][-1:].isalpha()
        else:
            out += name + " "
    return out


def table(kind, inside, go):
    rows = [[go(cell).strip() for cell in line.split("&")] for line in re.split(r"\\\\(?:\[[^\]]*\])?", inside.replace("\\hline", "")) if line.strip()]
    if kind == "cases":
        return "; ".join(" ".join(line) for line in rows)
    made = "[" + "; ".join("[" + "; ".join(line) + "]" for line in rows) + "]"
    return f"det({made})" if kind == "vmatrix" else made


# Words

def other_language(text):
    for starts, between in LANGUAGES:
        for first, meant in starts.items():
            if found := re.match(rf"(?:{first})(?![a-zäöüßáéíóúñàèùâêîôûç])\s*:?\s*", text, re.I):
                if not meant:                   # “was ist die Ableitung …”: what matters comes next
                    return other_language(text[found.end():])
                rest = " " + text[found.end():]
                for pattern, to in between.items():
                    rest = re.sub(pattern, to, rest, flags=re.I)
                return f"{meant} {rest.strip()}".strip()
    text = re.sub(r"%\s+(?:von|de|du)\s+(?=[\d(])", "% of ", text)
    if re.search("[\u4e00-\u9fff]", text):
        text = re.sub("^(?:请|计算|求(?!导|解)|什么是)+", "", text.replace("，", ", ").replace("。", "").replace("；", "; ").replace("？", ""))
        text = re.sub("趋(?:近)?于", " → ", re.sub("从(.+?)到(.+?)(?=的|$)", r" from \1 to \2 ", text).replace("无穷大", "∞").replace("无穷", "∞"))
        for word, meant in CHINESE.items():
            if word in text:
                rest = re.sub("^的|的$|^[:：]", "", text.replace(word, "", 1).strip()).strip().replace("的", " ")
                if ends := re.match(r"(from .+? to \S+)\s+(.+)", rest):              # 从0到1的 x²
                    rest = f"{ends[2]} {ends[1]}"
                return re.sub(r"\s+", " ", f"{meant} {re.sub('和|与', ' and ', rest)}").strip()
    return text


POLITE = re.compile(r"(?:please|can you|could you|how (?:do|can|would) (?:i|you)|what(?:'s| is| are| does)|calculate|compute|evaluate|work out|find(?!\s+[a-z]\b)|determine|give me|show me|tell me|how much is|i (?:want|need)(?: to know)?|value of|the|an?(?=\s+[a-z]{3,}))[\s:,]+", re.I)
ROOTS = {"square": "√({})", "cube": "∛({})"}


def token(text):
    """The first thing in the text, for “square root of 2 + 1”: 2. A bracket counts as one thing."""
    text = text.lstrip()
    if text.startswith("("):
        inside, end = bracket(text, 0)
        return inside, text[end:]
    found = re.match(r"[−-]?(?:\d+(?:[.,]\d+)?)?(?:[a-zA-Zα-ωπ](?![a-zA-Z]))?[²³°]?", text)
    return (found[0], text[found.end():]) if found and found[0] else (text, "")


SIGNS = [(re.compile(pattern, re.I), to) for pattern, to in (
    (r"\s+squared\b", "²"), (r"\s+cubed\b", "³"), (r"\s+(?:raised\s+)?to\s+the\s+power\s+(?:of\s+)?", "^"), (r"\s+to\s+the\s+(\d+)(?:st|nd|rd|th)(?:\s+power)?", r"^\1"), (r"\s+(?:per\s*cent|percent)\b", "%"),
    (r"\b(?:an?\s+|one\s+)half\b", "1/2"), (r"\b(one|two|three|a)\s+(third|quarter|fourth|fifth)s?\b", lambda m: f"{NUMBERS.get(m[1].lower(), '1')}/{ {'third': 3, 'quarter': 4, 'fourth': 4, 'fifth': 5}[m[2].lower()]}"),
    (r"\b(?:" + "|".join(NUMBERS) + r")\b", lambda m: NUMBERS[m[0].lower()]), (r"\b(\d+)\s+choose\s+(\d+)\b", r"nCr(\1; \2)"), (r"\b(\d+)\s+factorial\b", r"\1!"),
    (r"\s+plus\s+", " + "), (r"\s+minus\s+(?!infinity)", " − "), (r"\s+(?:times|multiplied\s+by)\s+", " × "), (r"\s+(?:divided\s+by|over(?!\s*(?:\[|the)))\s+", " ÷ "), (r"\s+(?:equals|is\s+equal\s+to|equal\s+to)\s+", " = "),
    (r"\s+is\s+(?:greater|more|bigger)\s+than\s+", " > "), (r"\s+is\s+(?:less|smaller)\s+than\s+", " < "), (r"\s+is\s+at\s+least\s+", " ≥ "), (r"\s+is\s+at\s+most\s+", " ≤ "), (r"\bhalf\s+of\s+", "1/2·"),
    (r"\b(?:negative|minus)\s+infinity\b", "−∞"), (r"(\d)\s+degrees\b", r"\1°"), (r"\blog(?:arithm)?\s+(?:to\s+)?(?:the\s+)?base\s+(\w+)\s+of\s+(\w+|\([^()]*\))", r"log(\2; \1)"), (r"\bnatural\s+log(?:arithm)?\s+of\s+", "ln of "))]
FIRSTS = (("sine", "sin"), ("cosine", "cos"), ("sin", "sin"), ("cos", "cos"), ("tan", "tan"), ("log", "log"), ("ln", "ln"), ("absolute value", "abs"), ("logarithm", "log"))
THINGS = re.compile(r"\b(?:the\s+)?(?:function|curves?|equation|expression|polynomial|parabola|formula|graph\s+of|line|matrix)\s+(?=(?:y|f\(x\)|z)\s*=|[\d(\[√∛−-]|[a-z]\b|(?:sin|cos|tan|ln|log|exp)\b)", re.I)


def words_to_signs(text):
    """x squared plus three is x² + 3."""
    for pattern, to in SIGNS:
        text = pattern.sub(to, text)
    for name, short in FIRSTS:
        while found := re.search(rf"\b{name}\s+of\s+", text, re.I):
            inside, rest = token(text[found.end():])
            text = f"{text[:found.start()]}{short}({inside}){rest}"
    while found := re.search(r"\b(?:the\s+)?(square|cube)\s+root\s+of\s+", text, re.I):
        inside, rest = token(text[found.end():])
        text = text[:found.start()] + ROOTS[found[1].lower()].format(inside) + rest
    return THINGS.sub("", text)


LISTS = r"(?:maximum|minimum|largest|smallest|range|mean|average|median|mode|gcd|lcm|greatest common divisor|least common multiple|standard deviation|variance|stdev|statistics)"
BY = r"(\s+(?:with\s+respect\s+to|wrt)\s+[a-z])?"
WHOLE = [(re.compile(pattern, re.I), to) for pattern, to in (          # the whole sentence, and what it means. The first that fits counts.
    (rf"(?:solve\s+for|find|what(?:'s|\s+is))\s+([a-z])\s*(?:if|when|where|such\s+that|given\s+that|given|in\s+the\s+equation|in|:|,)\s*(.+[{RELATION}].+)", r"solve \2 for \1"),
    (rf"(.+?[{RELATION}].+?)[,;]?\s+(?:and\s+)?(?:solve|find)\s+(?:for\s+)?([a-z])", r"solve \1 for \2"),
    (rf"if\s+(.+[{RELATION}].+?)[,;]?\s+(?:then\s+)?(?:what(?:'s|\s+is)|find|solve\s+for)\s+([a-z])", r"solve \1 for \2"),
    (rf"([a-z])\s+(?:if|when|where)\s+(.*[{RELATION}].+)", r"solve \2 for \1"),
    (r"(?:length|magnitude|norm)\s+of\s+(?:the\s+)?(?:vector\s+)?(\[.+\])", r"norm(\1)"),
    (r"(?:correlation|covariance)\s+(?:between\s+|of\s+)?(\[.+\])\s*(?:,|;|and)\s*(\[.+\])", lambda m: f"{m[0][:3].lower()}{'r' if m[0][:3].lower() == 'cor' else ''}({m[1]}; {m[2]})"),
    (r"next\s+prime(?:\s+number)?\s+(?:after|above|from)\s+(\d+)", r"nextprime(\1)"),
    (r"(?:analy[sz]e|study|investigate|discuss|curve\s+sketching(?:\s+(?:of|for))?)\s+(.+)", r"\1"),
    (r"(.+?)\s+(?:and|,)\s+(.+?)\s+intersections?(?:\s+points?)?", r"intersection of \1 and \2"),
    (r"(.+?)\s+(?:as|to|into)\s+an?\s+(?:mixed\s+number|fraction|decimal|decimal\s+number)", r"\1"),
    (r"(\d+)(?:st|nd|rd|th)\s+root\s+of\s+(.+)", r"root(\2; \1)"),
    (r"what\s*(?:percent(?:age)?|%)\s+of\s+(.+?)\s+is\s+(.+)", r"share \2; \1"),
    (r"(.+?)\s+is\s+what\s*(?:percent(?:age)?|%)\s+of\s+(.+)", r"share \1; \2"),
    (r"(.+?)\s+as\s+an?\s*(?:percent(?:age)?|%)\s+of\s+(.+)", r"share \1; \2"),
    (r"(?:increase|raise)\s+(.+?)\s+by\s+(.+?)\s*%", r"\1 + \2%"),
    (r"(?:decrease|reduce|lower|discount)\s+(.+?)\s+by\s+(.+?)\s*%", r"\1 − \2%"),
    (r"([\d.,]+)\s*%\s+of\s+(.+)", r"\1%·(\2)"),
    (r"(?:sum|total)\s+of\s+(?:the\s+)?first\s+(\w+)\s+(?:integers|numbers|natural numbers|positive integers|whole numbers)", r"sum k for k from 1 to \1"),
    (r"sum\s+of\s+(?:the\s+)?first\s+(\w+)\s+even\s+(?:numbers|integers)", r"sum 2k for k from 1 to \1"),
    (r"sum\s+of\s+(?:the\s+)?first\s+(\w+)\s+odd\s+(?:numbers|integers)", r"sum 2k − 1 for k from 1 to \1"),
    (r"sum\s+of\s+(?:the\s+)?first\s+(\w+)\s+squares", r"sum k² for k from 1 to \1"),
    (r"sum\s+of\s+(?:the\s+)?first\s+(\w+)\s+cubes", r"sum k³ for k from 1 to \1"),
    (r"(?:sum\s+of\s+|add\s+)(?:all\s+|the\s+)*(?:numbers\s+|integers\s+)?(?:from\s+)?([−-]?\d+)\s+to\s+(\d+|n)", r"sum k for k from \1 to \2"),
    (r"(sum|product)\s+(?:from\s+|for\s+)?([a-z])\s*(?:=|from)\s*(\S+)\s+to\s+(\S+)\s+(?:of\s+)?(.+)", r"\1 \5 for \2 from \3 to \4"),
    (r"sum\s+of\s+([^,;=]+?)\s+and\s+([^,;=]+)", r"(\1) + (\2)"),
    (r"product\s+of\s+([^,;=]+?)\s+and\s+([^,;=]+)", r"(\1)·(\2)"),
    (r"difference\s+(?:between|of)\s+([^,;]+?)\s+and\s+([^,;]+)", r"(\1) − (\2)"),
    (r"quotient\s+of\s+([^,;]+?)\s+and\s+([^,;]+)", r"(\1) ÷ (\2)"),
    (rf"({LISTS}(?:\s+of)?)\s+((?:[^a-z]|and\b)+)", lambda m: f"{m[1]} " + re.sub(r",?\s+and\s+", ", ", m[2])),
    (r"(?:how many|number of)\s+ways\s+(?:are there\s+)?to\s+choose\s+(\d+)\s+(?:\w+\s+)?(?:from|of|out of)\s+(\d+)(?:\s+\w+)?", r"nCr(\2; \1)"),
    (r"(?:how many|number of)\s+ways\s+(?:are there\s+)?to\s+(?:arrange|order)\s+(\d+)(?:\s+\w+)?", r"\1!"),
    (r"(?:divisors|factors|all\s+divisors)\s+of\s+(\d+)", r"factor \1"),
    (r"(\w+)\s+derivative\s+of\s+(.+?)\s+at\s+(?:the\s+point\s+)?([a-z])\s*=\s*(.+)", lambda m: f"slope {m[2]}; {TIMES[m[1].lower()]} at {m[3]} = {m[4]}" if m[1].lower() in TIMES else None),
    (r"(?:derivative|slope|gradient)\s+(?:of\s+)?(.+?)\s+(?:at|when|where|for)\s+(?:the\s+point\s+)?([a-z])\s*=\s*(.+)", r"slope \1 at \2 = \3"),
    (rf"(\w+)\s+derivative\s+of\s+(.+?){BY}", lambda m: f"derivative of {m[2]}, {TIMES[m[1].lower()]}{m[3] or ''}" if m[1].lower() in TIMES else None),
    (rf"(?:differentiate|derive)\s+(.+?)\s+(once|twice|three\s+times){BY}", lambda m: f"derivative of {m[1]}, {TIMES[re.sub(' +', ' ', m[2].lower())]}{m[3] or ''}"),
    (r"(integral|integrate|area\s+under|average\s+value|arc\s+length)\s+(?:from\s+)?(?:[a-z]\s*=\s*)?(\S+)\s+to\s+(?:[a-z]\s*=\s*)?(\S+)\s+of\s+(.+)", r"\1 \4 from \2 to \3"),
    (r"where\s+do(?:es)?\s+(.+?)\s+(?:meet|intersect|cross)(?:\s+(.+))?", lambda m: f"intersection of {m[1]}" + (f" and {m[2]}" if m[2] and m[2] != "each other" else "")),
    (r"(?:where|when)\s+is\s+(.+?)\s+(?:=\s*)?(?:equal\s+to\s+)?(?:zero|0)", r"roots of \1"),
    (r"for\s+(?:what|which)\s+(?:values?\s+of\s+)?([a-z])\s+is\s+(.+)", r"solve \2 for \1"),
    (r"(?:circle|ellipse|hyperbola|parabola|sphere|ellipsoid|plane)\s+(?:with\s+(?:the\s+)?equation\s+)?(.*[xyz].*=.*)", r"\1"),
    (r"(square|cube)\s+of\s+(.+)", lambda m: f"({m[2]})" + ("²" if m[1].lower() == "square" else "³")),
    (r"is\s+(\d+)\s+(?:a\s+)?prime(?:\s+number)?", r"prime \1"),
    (r"(?:next|following)\s+(?:terms?|numbers?|ones?)\s+(?:of|in)\s+(?:the\s+)?(?:sequence\s+)?(.+)", r"sequence \1"),
    (r"(\d+|n)-?(?:st|nd|rd|th)\s+term\s+(?:of|in)\s+(?:the\s+)?(?:sequence\s+)?(.+)", r"sequence \1: \2"),
    (r"(?:sequence|rule\s+for|pattern\s+(?:of|in)|formula\s+for)\s+(?:the\s+sequence\s+)?([\d−-].*,.*,.+)", r"sequence \1"),
    (r"first\s+(\d+)\s+terms\s+of\s+(?:the\s+)?(?:sequence\s+)?(.+)", r"terms \1; \2"),
    (r"radius\s+of\s+convergence\s+of\s+(.+)", r"converges \1"),
    (r"(?:does|do|is)\s+(?:the\s+)?(?:series\s+)?(.+?)\s+(?:converge|convergent|converges|diverge|divergent)", r"converges \1"),
    (r"(?:convergence|sum\s+to\s+infinity)\s+of\s+(?:the\s+)?(?:series\s+)?(.+)", r"converges \1"),
)]


def shorter(text):
    """One whole sentence in its short form."""
    for pattern, to in WHOLE:
        if (found := pattern.fullmatch(text)) and (short := to(found) if callable(to) else found.expand(to)):
            return short
    return text


PLAIN = str.maketrans("₋₀₁₂₃₄₅₆₇₈₉⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-0123456789-0123456789")


def polite(text):
    """Without “please”, “what is the” and the like."""
    text = re.sub(r"[\s,]+(?:please|thanks|thank you)$", "", re.sub(r"[?\s]+$|(?<!\.)\.$", "", re.sub(r"\s+", " ", re.sub("[¿¡]", "", text)).strip()), flags=re.I)
    if not re.match(r"what(?:'s|\s+is)\s+[a-z]\s+(?:if|when|where|given)|what\s*(?:percent|%)", text, re.I):
        while (found := POLITE.match(text)) and found.end() < len(text):
            text = text[found.end():]
    return text


def plainer(text):
    """The question as the calculator reads it."""
    text = re.sub(r"\s+", " ", re.sub("[¿¡]", "", text)).strip()
    text = re.sub(r"∫\s*([₋₀-₉]+)\s*([⁻⁰¹²³⁴-⁹]+)\s*(.+)", lambda m: f"∫ {m[3]}; {m[1].translate(PLAIN)}…{m[2].translate(PLAIN)}", text)              # ∫₀¹ x² dx
    text = re.sub(r"([∫∑∏])\[([^\[\]…]+)…([^\[\]…]+)\]\s*(.+)", r"\1 \4; \2…\3", text)             # as an answer is copied: ∫[0…1] x² dx
    text = re.sub(r"([∫∑∏])\s*_\s*(?:[{(]([^{}()]+)[)}]|([^\s^{}()]+))\s*\^\s*(?:[{(]([^{}()]+)[)}]|([^\s{}()]+))\s*(.+)", lambda m: f"{m[1]} {m[6]}; {m[2] or m[3]}…{m[4] or m[5]}", text)
    text = re.sub(r"(?<!\\)\blim\s*_\s*[{(]\s*([a-z]\s*(?:→|->)\s*[^\s{}()]+)\s*[})]", r"lim \1", text)
    if "\\" in text or re.search(r"\^\{|_\{", text):
        text = re.sub(r"\s+", " ", from_latex(text)).strip()
    if found := re.fullmatch(r"1\s*\+\s*2\s*\+(?:\s*3\s*\+)?\s*(?:…|\.\.\.)\s*\+\s*(\w+)", text):
        return f"sum k for k from 1 to {found[1]}"
    if not re.search(r"[^\W\d_]{2}|[\u4e00-\u9fff]", text):
        return text
    if not text.endswith("!"):
        text = re.sub(r"[?.\s]+$", "", text)
    text = other_language(text)
    if not re.search(r"[a-zA-Z]{3}|\bof\b", text):
        return text
    text = polite(text)
    text = words_to_signs(text)
    text = re.sub(r"\s+(?:tends\s+to|goes\s+to|approaches|→|->)\s+", " → ", text)
    if not re.search(f"[{RELATION}]", text):
        text = re.sub(r"\s+(?:on|over|in)\s+(?:the\s+interval\s+)?[\[(]\s*([^\[\](),;]+?)\s*[,;]\s*([^\[\](),;]+?)\s*[\])]$", r" from \1 to \2", text, flags=re.I)
    text = shorter(text)
    if not re.match(r"sum\b|product\b|∑|∏", text, re.I):
        text = re.sub(rf"\s+from\s+[a-z]\s*=\s*({FIXED}?)\s+to\s+(?:[a-z]\s*=\s*)?({FIXED})$", r" from \1 to \2", text, flags=re.I)
        text = re.sub(rf"(?<!\barea)(?<!\bdistance)(?<=\S)\s+between\s+({FIXED}?)\s+and\s+({FIXED})$", r" from \1 to \2", text, flags=re.I)
    return text


# Did you mean …?

def nearest(word, among):
    """A word that's nearly the same, for a slip of the keyboard."""
    found = difflib.get_close_matches(word.lower(), sorted(among), 1, .74) if len(word) > 3 else []
    return found[0] if found and found[0] != word.lower() else None
