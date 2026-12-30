"""The bar above the sheet of the Notes app: every sign and every part of a formula, one click away, without a menu.

The groups stand side by side. The names above them lead there, and the wheel or the arrows at the ends move along.
"""
import unicodedata

from PyQt6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPainter, QPen
from PyQt6.QtWidgets import QAbstractButton, QFrame, QHBoxLayout, QScrollArea, QStyle, QVBoxLayout, QWidget

from vatayana_controls import chevron, ring
from vatayana_notes import box, checked, table
from vatayana_ui import _
from vatayana_world import by_keys, clear, colours, glass, mix
from vatayana_written import FAMILIES, Written

HIGH, NAME = 126, 20                # what a group's keys take, and its name below them
SIGN, PART = (27, 25), (50, 42)     # a key with a sign, and one with a part of a formula


def b(kind, *places, **more):
    made = box(kind, **more)
    for i, place in enumerate(places):
        made["s"][i] = checked([place]) if isinstance(place, str) else [place] if isinstance(place, dict) else place
    return made


def grid(columns, fence, *places, **more):
    return {"k": "table", "c": columns, "e": fence, **more, "s": [checked([x]) if isinstance(x, str) else [x] if isinstance(x, dict) else x for x in places]}


def cases(rows, columns):
    return {"k": "cases", "c": columns, "s": [[] for _place in range(rows * columns)]}


def plain(text):
    """For comparing: small letters, without accents or hyphens."""
    text = "".join(x for x in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(x))
    return " ".join(text.replace("-", " ").split())


def low(letter, index):
    return [letter, b("sub", index)]


# What people call the commonest signs, for finding them. A comma goes between two names.
SPOKEN = {
    "+": "plus",
    "−": "minus",
    "×": "times, cross product",
    "÷": "divided by",
    "·": "dot product",
    "±": "plus or minus, plus minus",
    "∓": "minus or plus",
    "≠": "not equal, unequal",
    "≈": "approximately equal, about",
    "≡": "identical, congruent, equivalent",
    "≤": "less than or equal, at most",
    "≥": "greater than or equal, at least",
    "≪": "much less than",
    "≫": "much greater than",
    "∝": "proportional",
    "∞": "infinity",
    "√": "square root sign",
    "°": "degree",
    "!": "factorial",
    "∂": "partial derivative sign, curly d",
    "∇": "gradient, nabla, del",
    "∇·": "divergence",
    "∇×": "curl",
    "∇²": "Laplacian, Laplace operator",
    "∫": "integral sign",
    "∮": "closed line integral",
    "∑": "sum sign, sigma",
    "∏": "product sign",
    "′": "prime, derivative",
    "⊗": "tensor product",
    "⊕": "direct sum, exclusive or",
    "†": "adjoint, dagger",
    "∈": "element of, belongs to, in",
    "∉": "not an element of, does not belong to",
    "⊂": "subset, contained in",
    "⊆": "subset or equal",
    "⊃": "superset, contains",
    "∪": "union",
    "∩": "intersection",
    "∅": "empty set",
    "ℵ": "aleph, cardinality",
    "∀": "for all",
    "∃": "there exists",
    "∄": "there does not exist",
    "¬": "not",
    "∧": "and, wedge product",
    "∨": "or",
    "⇒": "implies, therefore follows",
    "⇔": "if and only if, iff",
    "∴": "therefore",
    "∵": "because",
    "→": "arrow to the right, tends to",
    "←": "left arrow",
    "↑": "up arrow",
    "↓": "down arrow",
    "↦": "maps to",
    "ℝ": "real numbers",
    "ℂ": "complex numbers",
    "ℕ": "natural numbers",
    "ℤ": "integers, whole numbers",
    "ℚ": "rational numbers",
    "ℏ": "h-bar, hbar, reduced Planck constant",
    "∠": "angle",
    "⊥": "perpendicular, orthogonal",
    "∥": "parallel",
    "≅": "isomorphic, congruent shapes",
    "∼": "similar, distributed as",
    "⇌": "equilibrium",
    "Å": "angstrom",
    "€": "euro",
}

# Each group: its name, the parts of formulas in it (what each is called, and what it writes), and its signs. A space goes between two signs.
KEYS_NOTES = (
    ("Basics", (
        ("Fraction", b("frac")), ("Power", b("sup")), ("Index", b("sub")), ("Index and power", b("both")), ("Square root", b("root")), ("Root of any degree", b("nroot")),
        ("Brackets", b("fence", e="round")), ("Absolute value", b("fence", e="line")), ("e to the power of", ["e", b("sup")]), ("Logarithm to a base", ["l", "o", "g", b("sub")]),
        ("Raised and lowered before a letter", b("pre")), ("Crossed out", b("over", e="cancel")),
        ("Times a power of ten", ["×", "1", "0", b("sup")]), ("Continued fraction", b("frac", "1", ["a", "+", b("frac", "1", ["b", "+", b("frac", "1", "c")])])), ("Remainder after dividing", ["≡", " ", b("fence", "mod n", e="round")]),
        ("List up to the nth", [*low("x", "1"), ",", *low("x", "2"), ",", "…", ",", *low("x", "n")]), ("Sum up to the nth", [*low("a", "1"), "+", *low("a", "2"), "+", "⋯", "+", *low("a", "n")]),
        ("Polynomial of any degree", [*low("a", "n"), "x", b("sup", "n"), "+", "⋯", "+", *low("a", "1"), "x", "+", *low("a", "0")])),
     "+ − × ÷ · ± ∓ = ≠ ≈ ≡ < > ≤ ≥ ∝ ∞ √ ∛ ∜ % ‰ ° ! …"),
    ("Calculus", (
        ("Derivative", b("diff", g="d")), ("Higher derivative", b("ndiff", g="d")), ("Integral", b("plainint", g="∫")), ("Integral from … to …", b("int", g="∫")), ("Limit", b("under", g="lim")),
        ("Value between two ends", b("at")), ("Partial derivative", b("diff", g="∂")), ("Higher partial derivative", b("ndiff", g="∂")), ("Mixed partial derivative", b("partial")),
        ("Double integral", b("inton", g="∬")), ("Triple integral", b("inton", g="∭")), ("Integral around a curve", b("inton", g="∮")), ("Integral over a region", b("inton", g="∫")),
        ("Double integral with ends", b("int", g="∬")), ("Integral over a closed surface", b("inton", g="∯")), ("Integral over a closed volume", b("inton", g="∰")),
        ("Material derivative", b("diff", g="D")), ("Functional derivative", b("diff", g="δ")), ("Triple integral with ends", b("int", g="∭")),
        ("Jacobian determinant", b("frac", ["∂", b("fence", "x,y", e="round")], ["∂", b("fence", "u,v", e="round")])), ("Laplace transform", ["ℒ", b("fence", e="curly")]),
        ("Integrals inside each other", b("ints")), ("Integral over any number of variables", b("inton", g="⋯")), ("Derivative of any order, in brackets", ["f", b("sup", b("fence", "n", e="round"))]),
        ("Taylor series", [b("big", ["n", "=", "0"], "∞", [b("frac", ["f", b("sup", b("fence", "n", e="round")), b("fence", "a", e="round")], "n!"), b("fence", "x−a", e="round"), b("sup", "n")], g="∑")]),
        ("One more variable", "variable+"), ("One variable less", "variable-")),
     "∂ ∇ ∇· ∇× ∇² ∇⁴ ∆ ∫ ∬ ∭ ∮ ∯ ∰ ∱ ∲ ∳ ⨌ ′ ″ ‴ ⨍ ε δ ∘ ∗ → 0⁺ 0⁻ ∞ dx dy dz dt dr dθ dφ dA dS dV"),
    ("Sums", (
        ("Sum from … to …", b("big", g="∑")), ("Sum over a set", b("bigon", g="∑")), ("Sum", b("plainbig", g="∑")), ("Product from … to …", b("big", g="∏")), ("Product over a set", b("bigon", g="∏")),
        ("Union from … to …", b("big", g="⋃")), ("Union over a set", b("bigon", g="⋃")), ("Intersection from … to …", b("big", g="⋂")), ("Intersection over a set", b("bigon", g="⋂")),
        ("Coproduct", b("bigon", g="∐")), ("Direct sum", b("bigon", g="⨁")), ("Tensor product", b("bigon", g="⨂")), ("Any of them is true", b("bigon", g="⋁")), ("All of them are true", b("bigon", g="⋀")),
        ("Maximum", b("under", g="max")), ("Minimum", b("under", g="min")), ("Supremum", b("under", g="sup")), ("Infimum", b("under", g="inf")), ("Where it's largest", b("under", g="arg max")),
        ("Where it's smallest", b("under", g="arg min")), ("Upper limit", b("under", g="lim sup")), ("Lower limit", b("under", g="lim inf")), ("Essential supremum", b("under", g="ess sup")), ("Disjoint union", b("bigon", g="⨄")),
        ("Projective limit", b("below", "←", "lim")), ("Inductive limit", b("below", "→", "lim")), ("Colimit", b("under", g="colim"))), "∑ ∏ ∐ ⋃ ⋂ ⨄ ⨆ ⨅ ⋁ ⋀ ⨁ ⨂ ⨀ ⨉"),
    ("Matrices", (
        ("Matrix with 2 rows and 2 columns", table(2, 2)), ("Matrix with 3 rows and 3 columns", table(3, 3)), ("Matrix in round brackets", table(2, 2, "round")), ("Determinant", table(2, 2, "line")),
        ("Column vector", table(3, 1, "round")), ("Row vector", table(1, 3)), ("Matrix with a line before the last column", {**table(2, 3), "v": 2}), ("Block matrix", grid(2, "square", "A", "B", "C", "D")),
        ("Binomial coefficient", table(2, 1, "round")), ("Cases", cases(2, 2)), ("System of equations", cases(3, 1)), ("Table without brackets", table(2, 2, "none")),
        ("Matrix of any size", grid(4, "square", low("a", "11"), low("a", "12"), "⋯", low("a", "1n"), low("a", "21"), low("a", "22"), "⋯", low("a", "2n"), "⋮", "⋮", "⋱", "⋮", low("a", "m1"), low("a", "m2"), "⋯", low("a", "mn"))),
        ("Identity matrix", grid(3, "square", *"100010001")), ("Diagonal matrix", grid(3, "square", low("λ", "1"), "", "", "", "⋱", "", "", "", low("λ", "n"))),
        ("Permutation", table(2, 3, "round")), ("Matrix norm", table(2, 2, "double")), ("Stirling number", table(2, 1, "curly")), ("Transposed", b("sup", "⊤")), ("Inverse", b("sup", "−1")), ("Adjoint", b("sup", "†")),
        ("Add a row", "row+"), ("Add a column", "column+"), ("Norm", b("fence", e="double")), ("Remove this row", "row-"), ("Remove this column", "column-"), ("Inner product", b("two", e="angle", g=","))),
     "⋯ ⋮ ⋱ ⋰ ⊗ ⊕ ⊙ ⊛ ∘ † ⊤ × · ⋅ ⊥ ∼ det tr rank dim span ker im diag"),
    ("Brackets", (
        ("Round brackets", b("fence", e="round")), ("Square brackets", b("fence", e="square")), ("Curly brackets", b("fence", e="curly")), ("Angle brackets", b("fence", e="angle")),
        ("Rounded down", b("fence", e="floor")), ("Rounded up", b("fence", e="ceil")), ("Norm", b("fence", e="double")), ("Interval without its right end", b("fence", e="half")),
        ("Interval without its left end", b("fence", e="other")), ("Set with a condition", b("two", e="curly", g="|")), ("Given that", b("two", e="round", g="|")), ("Bra", b("fence", e="bra")),
        ("Ket", b("fence", e="ket")), ("Bra and ket", b("two", e="angle", g="|")), ("Expectation of an operator", b("three", e="angle", g="|")),
        ("Interval without its ends", b("fence", e="open")), ("Double square brackets", b("fence", e="white")), ("Rounded to the nearest", b("fence", e="near")), ("Poisson bracket", b("two", e="curly", g=",")),
        ("Norm with an index", [b("fence", e="double"), b("sub")]), ("Legendre symbol", b("fence", [b("frac")], e="round"))),
     "( ) [ ] { } ⟨ ⟩ ⌊ ⌋ ⌈ ⌉ | ‖ ⟦ ⟧ ⟪ ⟫ ⦃ ⦄ ⦅ ⦆ ⌜ ⌝ ⌞ ⌟"),
    ("Above and below", (
        ("Bold, as for a vector", b("over", e="bold")), ("Hat", b("over", e="hat")), ("Bar", b("over", e="bar")), ("Vector", b("over", e="vec")), ("Tilde", b("over", e="tilde")), ("Dot", b("over", e="dot")), ("Two dots", b("over", e="ddot")),
        ("Three dots", b("over", e="dddot")), ("Check", b("over", e="check")), ("Breve", b("over", e="breve")), ("Ring", b("over", e="ring")), ("Line below", b("over", e="line")), ("Frame", b("over", e="box")),
        ("Brace above", b("braced", e="over")), ("Brace below", b("braced", e="under")), ("Something above it", b("above")), ("Something below it", b("below")), ("Equal by definition", b("above", "def", "=")),
        ("Has to be equal", b("above", "!", "=")),
        ("Two bars", b("over", e="bars")), ("Arrow to the left", b("over", e="left")), ("Arrow both ways", b("over", e="both")), ("Arc", b("over", e="arc")), ("Wave below", b("over", e="wave")),
        ("Annuity", b("over", e="angle")), ("Asked whether it's equal", b("above", "?", "="))), ""),
    ("Relations", (), "≠ ≈ ≡ ≢ ≅ ≇ ∼ ≁ ≃ ≄ ≉ ≐ ≔ ≕ ≜ ≝ ≟ ≍ ∝ ≤ ≥ ≦ ≧ ≨ ≩ ≪ ≫ ≮ ≯ ≰ ≱ ≲ ≳ ≶ ≷ ≺ ≻ ≼ ≽ ≾ ≿ ⊀ ⊁ ⋘ ⋙ ∣ ∤ ≬ ∷ ∶ ∻ ∽ ≊ ≋ ≎ ≏ ≑ ≒ ≓ ≖ ≗ ≙ ≚ ≛ ≞ ≣ ≭ ≴ ≵ ≸ ≹ ⩽ ⩾ ⪅ ⪆ ⪇ ⪈ ⪕ ⪖ ⪯ ⪰ ⪵ ⪶ ⪷ ⪸ ⋚ ⋛ ⋞ ⋟ ⋠ ⋡ ⋦ ⋧ ⋨ ⋩ ⋔ ⁀ ‿"),
    ("Sets", (("Set with a condition", b("two", e="curly", g="|")), ("Complement", b("sup", "c")), ("Number of elements", b("fence", e="line"))),
     "∈ ∉ ∋ ∌ ⊂ ⊃ ⊄ ⊅ ⊆ ⊇ ⊈ ⊉ ⊊ ⊋ ∪ ∩ ∖ ∅ ⊎ ⊔ ⊓ ⊏ ⊐ ⊑ ⊒ △ × ∁ ∆ ℘ ℵ ℵ₀ ℶ ω ⋓ ⋒ ⋐ ⋑ ⫋ ⫌ ⊍ ⋢ ⋣ ∐ ⨯ ⨝ ⋈ ⟕ ⟖ ⟗ ⋉ ⋊ ▷ ∣"),
    ("Logic", (), "∀ ∃ ∄ ∃! ¬ ∧ ∨ ⊻ ⊼ ⊽ ⇒ ⇐ ⇔ ⟹ ⟸ ⟺ → ↔ ⊢ ⊣ ⊨ ⊬ ⊭ ⊩ ⊤ ⊥ ∴ ∵ ∎ □ ◇ ≡ ⊕ ⌐ : ⊃ ⊦ ⊧ ⊪ ⊫ ⊮ ⊯ ↯ ⇏ ⇍ ⇎ ↑ ↓ ⊸ ⅋ ⟜ ⊚ ⋎ ⋏ λ ⟦ ⟧"),
    ("Arrows", (
        ("Arrow with words on it", b("arrow", g="→")), ("Arrow to the left with words", b("arrow", g="←")), ("Arrow with words above and below", b("arrows", g="→")), ("Is mapped to, with words", b("arrow", g="↦")),
        ("Embedding, with words", b("arrow", g="↪")), ("Implies, with words", b("arrow", g="⇒")), ("Equivalent, with words", b("arrow", g="⇔")), ("Both ways, with words", b("arrow", g="↔")), ("Reaction in both directions", b("arrows", g="⇌")),
        ("Equal, with words", b("arrow", g="=")), ("Commutative square", grid(3, "none", "A", b("arrow", "f", g="→"), "B", "↓", "", "↓", "C", b("arrow", "g", g="→"), "D")),
        ("Commutative triangle", grid(3, "none", "A", b("arrow", "f", g="→"), "B", "", "↘", "↓", "", "", "C"))),
     "→ ← ↑ ↓ ↔ ↕ ⟶ ⟵ ⟷ ⇒ ⇐ ⇑ ⇓ ⇔ ⇕ ⟹ ⟸ ⟺ ↦ ⟼ ↪ ↩ ↠ ↣ ↗ ↘ ↙ ↖ ⇀ ⇁ ↼ ↽ ⇌ ⇋ ⇄ ⇆ ⇉ ⇏ ⇎ ⇝ ⟳ ⟲ ↺ ↻ ↯ ↛ ↚ ↮ ⇍ ⇖ ⇗ ⇘ ⇙ ⇚ ⇛ ⇜ ⟿ ⤳ ↜ ↝ ↞ ↢ ↫ ↬ ↰ ↱ ↶ ↷ ⇠ ⇢ ⇡ ⇣ ⇅ ⇵ ⇈ ⇊ ⇇ ↾ ↿ ⇂ ⇃ ⟻ ⟽ ⟾ ⤖ ⤇ ⇥ ⊸ ⊶ ⊷"),
    ("Greek", (), "α β γ δ ε ϵ ζ η θ ϑ ι κ ϰ λ μ ν ξ ο π ϖ ρ ϱ σ ς τ υ φ ϕ χ ψ ω Γ Δ Θ Λ Ξ Π Σ Υ Φ Ψ Ω ϝ ∂ ∇ ℧"),
    ("Letters", (), "ℕ ℤ ℚ ℝ ℂ ℙ ℍ 𝔸 𝔹 𝔻 𝔼 𝔽 𝔾 𝕀 𝕁 𝕂 𝕃 𝕄 𝕆 𝕊 𝕋 𝕌 𝕍 𝕎 𝕏 𝕐 𝕜 𝟙 𝒜 ℬ 𝒞 𝒟 ℰ ℱ 𝒢 ℋ ℐ 𝒥 𝒦 ℒ ℳ 𝒩 𝒪 𝒫 𝒬 ℛ 𝒮 𝒯 𝒰 𝒱 𝒲 𝒳 𝒴 𝒵 𝔄 𝔅 ℭ 𝔇 𝔈 𝔉 𝔊 ℌ ℑ 𝔍 𝔎 𝔏 𝔐 𝔑 𝔒 𝔓 𝔔 ℜ 𝔖 𝔗 𝔘 𝔙 𝔚 𝔛 𝔜 ℨ "
     "𝔞 𝔟 𝔠 𝔡 𝔢 𝔣 𝔤 𝔥 𝔦 𝔧 𝔨 𝔩 𝔪 𝔫 𝔬 𝔭 𝔮 𝔯 𝔰 𝔱 𝔲 𝔳 𝔴 𝔵 𝔶 𝔷 ℯ ℊ ℴ ℓ ℏ ℵ ℶ ℷ ℸ ℘ ı ȷ"),
    ("Algebra", (("Commutator", b("two", e="square", g=",")), ("Presentation of a group", b("two", e="angle", g="|")), ("Index of a subgroup", b("two", e="square", g=":"))), "⊕ ⊖ ⊗ ⊘ ⊙ ⊞ ⊟ ⊠ ⊡ ∗ ⋆ ∘ ∙ ⋄ ≀ ⋉ ⋊ ⋋ ⋌ ⊲ ⊳ ⊴ ⊵ ⋪ ⋫ ≅ ≃ ⊎ ∔ ∸ ker im dim deg gcd lcm mod ord char Hom Aut End Gal Tr sgn GL SL SU SO Sp ⋕ ⧸ ⊼ ⊛"),
    ("Geometry", (), "∠ ∡ ∢ ∟ ⊾ ⊥ ∥ ∦ △ ▲ ▽ □ ■ ▱ ▭ ◯ ⊙ ◊ ⬡ ⁀ ⌀ ⋕ ⊿ ∺ ° ′ ″ ≅ ∼ ≡ ⟂ ↔ ∷ ★"),
    ("Statistics", (
        ("Average", b("over", "x", e="bar")), ("Estimate", b("over", "p", e="hat")), ("Probability", ["P", b("fence", e="round")]), ("Probability given that", ["P", b("two", e="round", g="|")]),
        ("Expected value", ["𝔼", b("fence", e="square")]), ("Variance", ["V", "a", "r", b("fence", e="round")]), ("Covariance", ["C", "o", "v", b("two", e="round", g=",")]),
        ("Normal distribution", ["𝒩", b("two", ["μ"], ["σ", b("sup", "2")], e="round", g=",")]), ("Binomial coefficient", table(2, 1, "round")),
        ("Independent, with the same distribution", b("above", "iid", "∼")), ("Converges in distribution", b("arrow", "d", g="→")), ("Converges in probability", b("arrow", "p", g="→"))),
     "μ σ σ² s² χ² ρ α β λ ν ∼ ≈ ⫫ ⊥ ∣ ∝ H₀ H₁ Φ Γ Β"),
    ("Physics and chemistry", (
        ("Bra and ket", b("two", e="angle", g="|")), ("Expectation of an operator", b("three", e="angle", g="|")), ("Ket", b("fence", e="ket")), ("Reaction in both directions", b("arrows", g="⇌")),
        ("Arrow with words on it", b("arrow", g="→")), ("Isotope", b("pre")), ("Operator", b("over", "H", e="hat")), ("Tensor with indices", b("both", "T")), ("Tensor with indices in order", b("stagger", "T")), ("Christoffel symbol", b("both", "Γ")),
        ("Average of a quantity", b("fence", e="angle")), ("Commutator", b("two", e="square", g=","))),
     "ħ ℏ Å °C °F Ω ℧ µ λ ν ε₀ μ₀ ⊙ ⊗ ⇌ → ↑ ↓ ∆ ⁺ ⁻ ² ³ e⁻ γ □ ƛ đ ☉ ⊕ ‡ ⦵ ²⁺ ²⁻ ≡ ⟂ ∥ ℰ ℒ ℋ ☿ ♀ ♂"),
    ("Small numbers", (), "⁰ ¹ ² ³ ⁴ ⁵ ⁶ ⁷ ⁸ ⁹ ⁺ ⁻ ⁼ ⁽ ⁾ ⁿ ⁱ ₀ ₁ ₂ ₃ ₄ ₅ ₆ ₇ ₈ ₉ ₊ ₋ ₌ ₍ ₎ ₐ ₑ ₕ ᵢ ⱼ ₖ ₗ ₘ ₙ ₒ ₚ ₛ ₜ ₓ ½ ⅓ ⅔ ¼ ¾ ⅕ ⅖ ⅗ ⅘ ⅙ ⅚ ⅐ ⅑ ⅒ ⅛ ⅜ ⅝ ⅞ Ⅰ Ⅱ Ⅲ Ⅳ Ⅴ"),
    ("Other signs", (), "€ £ $ ¥ © ® ™ § ¶ • ◦ ▪ – — « » “ ” ‘ ’ „ ¿ ¡ ✓ ✗ ☐ ☑ № & @ # ~ \\ ♠ ♣ ♥ ♦"),
)


class Key(QAbstractButton):
    """A flat key. What it writes is drawn on it."""

    def __init__(self, what, name, holder, face=None):
        super().__init__(holder)
        self.what, self.face, self.drawn, self.found = what, face, None, False
        self.names = [plain(name)]
        self.setAccessibleName(name)
        self.setToolTip(name)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)         # a click leaves the cursor in its cell. The arrow keys do come here

    def draw(self, p, c):
        """In the middle, and smaller if it doesn't fit."""
        if self.face:
            self.face(p, c, QRectF(self.rect()))
            return
        if isinstance(self.what, str):
            font = QFont()
            font.setFamilies(FAMILIES)
            font.setPointSizeF(12.5 if len(self.what) == 1 else 10.5)
            p.setFont(font)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.what)
            return
        if self.drawn is None:
            what = self.what if isinstance(self.what, list) else [self.what]
            if what[0].__class__ is dict and what[0]["k"] in ("sup", "sub"):
                what = [{"k": "pow" if what[0]["k"] == "sup" else "low", "s": [["A"] if any(what[0]["s"]) else [], *what[0]["s"]]}]
            self.drawn = Written(what, 12)
            self.drawn.smallest = 5
        share = min(1.0, (self.width() - 8) / self.drawn.wide, (self.height() - 7) / self.drawn.high)
        p.translate(QPointF((self.width() - self.drawn.wide * share) / 2, (self.height() - self.drawn.high * share) / 2))
        p.scale(share, share)
        self.drawn.draw(p, 0, 0)

    def paintEvent(self, _event):
        p, c = QPainter(self), colours()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        box = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        if self.isEnabled() and (self.underMouse() or self.isChecked()):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(mix(c.pale, c.ink, .12) if self.isDown() else c.pale)
            p.drawRoundedRect(box, 4, 4)
        if self.isChecked():
            p.setPen(QPen(c.main, 1.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(box, 4, 4)
        if self.found:
            p.setPen(QPen(c.gold, 2))
            p.setBrush(c.pale)
            p.drawRoundedRect(box, 4, 4)
        if by_keys(self):
            ring(p, box, 4, c.main)
        p.setPen(c.ink if self.isEnabled() else mix(c.card, c.ink, .4))
        self.draw(p, c)

    def keyPressEvent(self, event):
        ways = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1)}
        if event.key() in ways and (near := self.beside(*ways[event.key()])):
            near.setFocus(Qt.FocusReason.TabFocusReason)
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
        elif event.key() not in ways:
            super().keyPressEvent(event)

    def beside(self, across, down):
        here, found = self.geometry().center(), []
        for other in self.parentWidget().findChildren(Key, options=Qt.FindChildOption.FindDirectChildrenOnly):
            way = other.geometry().center() - here
            ahead, aside = (way.x() * across, abs(way.y())) if across else (way.y() * down, abs(way.x()))
            if ahead > 4 and other.isEnabled():
                found.append((ahead + 3 * aside, id(other), other))
        return min(found)[2] if found else None


def table_sign(rows, more):
    """A small table with a row or a column more or less, for the keys that do that."""
    def draw(p, c, box):
        middle, ink = box.center(), p.pen().color()
        p.setPen(QPen(ink, 1.3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for x in range(2):
            for y in range(2):
                p.drawRect(QRectF(middle.x() - 14 + x * 9, middle.y() - 9 + y * 9, 9, 9))
        p.setPen(QPen(c.good if more else c.bad, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        at = QPointF(middle.x() + 14, middle.y()) if not rows else QPointF(middle.x() - 5, middle.y() + 14.5)
        p.drawLine(at + QPointF(-3.5, 0), at + QPointF(3.5, 0))
        if more:
            p.drawLine(at + QPointF(0, -3.5), at + QPointF(0, 3.5))
    return draw


def variable_sign(more):
    """x and y, with one more or one less, for the keys that do that."""
    def draw(p, c, box):
        font = QFont()
        font.setFamilies(FAMILIES)
        font.setPointSizeF(12)
        font.setItalic(True)
        p.setFont(font)
        p.drawText(box.adjusted(0, 0, -12, 0), Qt.AlignmentFlag.AlignCenter, "x, y")
        p.setPen(QPen(c.good if more else c.bad, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        at = QPointF(box.center().x() + 13, box.center().y())
        p.drawLine(at + QPointF(-3.5, 0), at + QPointF(3.5, 0))
        if more:
            p.drawLine(at + QPointF(0, -3.5), at + QPointF(0, 3.5))
    return draw


class Strip(QWidget):
    """All groups side by side, as wide as they need."""
    chosen = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.groups, self.tables = [], []           # (name, left, right), and the keys that change a matrix
        x = 6
        for name, parts, signs in KEYS_NOTES:
            left = x
            deep = HIGH // PART[1]
            for i, (title, what) in enumerate(parts):
                face = None if not isinstance(what, str) else variable_sign(what[-1] == "+") if what[:-1] == "variable" else table_sign(what[:3] == "row", what[-1] == "+")
                key = Key(what, _(title), self, face)
                if face:
                    self.tables.append(key)
                wide = -(-len(parts) // deep)
                key.setGeometry(x + i % wide * PART[0], 2 + i // wide * PART[1], *PART)
                key.clicked.connect(lambda _on=False, what=what: self.chosen.emit(what))
            x += -(-len(parts) // deep) * PART[0]
            signs, deep = signs.split(), HIGH // SIGN[1]
            if parts and signs:
                x += 6
            # Two letters need more room than one: each column is as wide as its widest sign.
            for column in range(0, len(signs), deep):
                wide = SIGN[0] if all(len(sign) == 1 for sign in signs[column:column + deep]) else 38
                for i, sign in enumerate(signs[column:column + deep]):
                    key = Key(sign, f"{sign}  {_(name)}", self)
                    if len(sign) == 1:
                        key.setAccessibleName(unicodedata.name(sign, sign).lower())
                    key.names = []
                    if sign in SPOKEN:
                        said = _(SPOKEN[sign])
                        key.setAccessibleName(said)
                        key.setToolTip(f"{sign}  {said}")
                        key.names += said.split(",")
                    key.names += [unicodedata.name(sign, "")] if len(sign) == 1 else [sign]
                    key.names = [plain(x) for x in key.names]
                    key.setGeometry(x, 1 + i * SIGN[1], wide, SIGN[1])
                    key.clicked.connect(lambda _on=False, sign=sign: self.chosen.emit(sign))
                x += wide
            x = max(x, left + self.fontMetrics().horizontalAdvance(_(name)) + 12)
            self.groups.append((_(name), left, x))
            x += 15
        self.setFixedSize(x, HIGH + NAME)
        first = self.findChild(Key)
        first.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFont(small(self.font()))

    def paintEvent(self, event):
        p, c = QPainter(self), colours()
        for name, left, right in self.groups:
            if right + 8 < event.rect().left() or left > event.rect().right():
                continue
            p.setPen(c.quiet)
            seen = self.visibleRegion().boundingRect()      # its name stays in the middle of what can be seen of it
            start, end = max(left, seen.left()), min(right, seen.right())
            if end - start >= p.fontMetrics().horizontalAdvance(name):
                p.drawText(QRectF(start, HIGH, end - start, NAME - 2), Qt.AlignmentFlag.AlignCenter, name)
            p.fillRect(QRectF(right + 7, 6, 1, HIGH + NAME - 14), c.rim)


def small(font):
    font = QFont(font)
    font.setPointSizeF(max(8, font.pointSizeF() - 1))
    return font


class Tab(QAbstractButton):
    """The name of a group, which leads there."""

    def __init__(self, text):
        super().__init__()
        self.setText(text)
        self.setCheckable(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 16, 28)

    minimumSizeHint = sizeHint

    def paintEvent(self, _event):
        p, c = QPainter(self), colours()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(self.rect())
        if self.underMouse():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.pale)
            p.drawRoundedRect(box.adjusted(1, 2, -1, -3), 4, 4)
        if by_keys(self):
            ring(p, box.adjusted(2, 2, -2, -3), 4, c.main)
        p.setPen(c.ink if self.isChecked() or self.underMouse() else c.quiet)
        p.drawText(box, Qt.AlignmentFlag.AlignCenter, p.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width() - 6))
        if self.isChecked():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.main)
            p.drawRoundedRect(QRectF(8, self.height() - 3.5, self.width() - 16, 2.5), 1.2, 1.2)


class End(QAbstractButton):
    """The arrow at an end of the bar, while there's more in that direction."""

    def __init__(self, way):
        super().__init__()
        self.way = way
        self.setFixedWidth(18)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setAccessibleName(_("More signs"))
        self.setToolTip(_("More signs"))

    def paintEvent(self, _event):
        p, c = QPainter(self), colours()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.underMouse() and self.isEnabled():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.pale)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 4, -1, -4), 4, 4)
        p.translate(QRectF(self.rect()).center())
        p.rotate(90 if self.way < 0 else -90)
        chevron(p, QPointF(0, 0), c.ink if self.isEnabled() else mix(c.card, c.ink, .25))


class Ribbon(QWidget):
    """The names of the groups, and the groups. `home` is what always stays at the left."""
    chosen = pyqtSignal(object)

    def __init__(self, home):
        super().__init__()
        self.strip, self.tabs = Strip(), []
        self.strip.chosen.connect(self.chosen)
        self.area = QScrollArea()
        self.area.setFrameShape(QFrame.Shape.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area.setWidget(self.strip)
        self.area.setFixedHeight(HIGH + NAME)
        self.area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.area.wheelEvent = self.wheelEvent
        clear(self.area)
        self.glide = QPropertyAnimation(self.area.horizontalScrollBar(), b"value", self)
        self.glide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.names, inside = QScrollArea(widgetResizable=True), QWidget()       # in a narrow window, the names move along with the groups
        names, bar = QHBoxLayout(inside), QHBoxLayout()
        names.setContentsMargins(0, 0, 0, 0)
        names.setSpacing(0)
        for name, left, _right in self.strip.groups:
            tab = Tab(name)
            tab.setFont(small(tab.font()))
            tab.clicked.connect(lambda _on=False, left=left: self.go(left - 6))
            self.tabs.append(tab)
            names.addWidget(tab)
        names.addStretch()
        self.names.setFrameShape(QFrame.Shape.NoFrame)
        self.names.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.names.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.names.setFixedHeight(28)
        self.names.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.names.wheelEvent = self.wheelEvent
        self.names.setWidget(inside)
        clear(self.names)
        self.ends = End(-1), End(1)
        for end in self.ends:
            end.clicked.connect(lambda _on=False, way=end.way: self.go(self.target() + way * int(self.area.width() * .8)))
        bar.setSpacing(0)
        bar.addWidget(home)
        bar.addWidget(self.ends[0])
        bar.addWidget(self.area, 1)
        bar.addWidget(self.ends[1])
        whole = QVBoxLayout(self)
        whole.setContentsMargins(10, 5, 8, 7)
        whole.setSpacing(3)
        whole.addWidget(self.names)
        whole.addLayout(bar)
        scroll = self.area.horizontalScrollBar()
        scroll.valueChanged.connect(self.moved)
        scroll.rangeChanged.connect(self.moved)
        self.moved()

    def target(self):
        """Where the bar is, or where it's going."""
        return self.glide.endValue() if self.glide.state() == QPropertyAnimation.State.Running else self.area.horizontalScrollBar().value()

    def go(self, x):
        scroll = self.area.horizontalScrollBar()
        x = max(0, min(x, scroll.maximum()))
        self.glide.stop()
        self.glide.setStartValue(scroll.value())
        self.glide.setEndValue(x)
        self.glide.setDuration(220 if self.style().styleHint(QStyle.StyleHint.SH_Widget_Animate, None, self) else 0)
        self.glide.start()

    def find(self, text):
        """Marks the keys that are called so, and goes to the best one, which it gives back. "subset" finds ⊂, and "→" itself."""
        sign, text = text.strip(), plain(text)
        best = []
        for number, key in enumerate(self.strip.findChildren(Key)):
            ranks = [(0 if name == text else 1 if name.startswith(text) else 2 if " " + text in name else 3, len(name)) for name in key.names
                     if text and (" " + text in " " + name or text in name and (len(text) > 2 or not text.isascii()))]
            if sign and key.what == sign:
                ranks.append((-1, 0))
            key.found = bool(ranks)
            key.update()
            if ranks and key.isEnabled():
                best.append((*min(ranks), number, key))
        if not best:
            return None
        key = min(best, key=lambda x: x[:3])[3]
        self.go(key.geometry().center().x() - self.area.width() // 2)
        return key

    def moved(self, *_anything):
        """The names of all groups that can be seen are marked."""
        scroll = self.area.horizontalScrollBar()
        left, right = scroll.value(), scroll.value() + self.area.width()
        for tab, (_name, start, end) in zip(self.tabs, self.strip.groups):
            tab.setChecked(min(end, right) - max(start, left) > min(60, (end - start) / 2))
        shown = [tab for tab in self.tabs if tab.isChecked()]
        for tab in (shown[-1:] + shown[:1]):                # the first one last, so that it's certainly there
            self.names.ensureWidgetVisible(tab, 40, 0)
        self.strip.update(0, HIGH, self.strip.width(), NAME)
        self.ends[0].setEnabled(left > 0)
        self.ends[1].setEnabled(left < scroll.maximum())

    def wheelEvent(self, event):
        turn, fine = event.angleDelta(), event.pixelDelta()
        scroll = self.area.horizontalScrollBar()
        if fine.x() or fine.y():
            self.glide.stop()
            scroll.setValue(scroll.value() - (fine.x() or fine.y()))
        else:
            self.go(self.target() - (turn.x() or turn.y()) * 2)
        event.accept()

    def can_change(self, made, several):
        """The keys for rows and columns only work inside a matrix, and those for variables where there can be any number of them."""
        for key in self.strip.tables:
            key.setEnabled(bool(several) if key.what[:-1] == "variable" else bool(made) and not (made["k"] == "cases" and key.what.startswith("column")))

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        glass(self, p)
