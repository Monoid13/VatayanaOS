"""The calculator's Algebra page: one question, and everything there is to say about it. The mathematics is in vatayana_algebra.py."""
import json
import re

from PyQt6.QtCore import QDate, QLocale, QPoint, QProcess, QRect, QSize, Qt, QTimer
from PyQt6.QtGui import QAction, QIcon, QPainter
from PyQt6.QtWidgets import QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout, QLineEdit, QMenu, QPushButton, QScrollArea, QSizePolicy, QStackedWidget, QToolButton, QVBoxLayout, QWidget

import vatayana_calculator as sums
from vatayana_controls import Button
from vatayana_formula import Formula
from vatayana_keys import Key, Typed, chosen, quiet, see_through, settings
from vatayana_plot import Drawn, Plot
from vatayana_ui import _, words
from vatayana_world import clear, glass

ALGEBRA = "/usr/libexec/vatayana/algebra"
ACROSS = 13                     # keys in a row


class Asked(Typed):
    """Here = is part of an equation. Only Enter works it out. The Up key brings earlier questions back."""
    KEPT = 100

    def __init__(self, name, size):
        super().__init__(name, size, frame=True)
        try:
            kept = json.loads(settings().value("questions") or "[]")
        except (TypeError, ValueError):
            kept = []
        self.earlier = [text for text in kept if isinstance(text, str) and text.strip()][-self.KEPT:] if isinstance(kept, list) else []
        self.at, self.draft = len(self.earlier), ""
        self.look = QAction(QIcon.fromTheme("document-open-recent"), _("Earlier questions"), self)
        self.look.setToolTip(_("Earlier questions") + " (↑)")
        self.look.triggered.connect(self.list_them)
        self.addAction(self.look, QLineEdit.ActionPosition.TrailingPosition)
        self.look.setVisible(bool(self.earlier))

    def tidy(self, text):
        pass

    def remember(self, text):
        self.earlier = [*(old for old in self.earlier if old != text), text][-self.KEPT:]
        self.at = len(self.earlier)
        self.look.setVisible(True)
        settings().setValue("questions", json.dumps(self.earlier, ensure_ascii=False))

    def forget(self):
        self.earlier, self.at = [], 0
        self.look.setVisible(False)
        settings().remove("questions")

    def step(self, way):
        """Up goes to the question before, and Down back to what was being typed."""
        if self.at == len(self.earlier):
            self.draft = self.text()
        to = self.at + way
        if 0 <= to <= len(self.earlier):
            self.at = to
            self.setText(self.earlier[to] if to < len(self.earlier) else self.draft)

    def menu(self):
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        for text in self.earlier[:-16:-1]:
            menu.addAction((text if len(text) < 60 else text[:58] + "…").replace("&", "&&"), lambda text=text: (self.setText(text), self.setFocus()))
        menu.addSeparator()
        menu.addAction(_("Forget earlier questions"), self.forget)
        return menu

    def list_them(self):
        self.menu().popup(self.mapToGlobal(self.rect().bottomLeft()))

    def contextMenuEvent(self, event):
        menu = self.createStandardContextMenu()
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        if self.earlier:
            menu.addSeparator()
            menu.addAction(_("Forget earlier questions"), self.forget)
        menu.popup(event.globalPos())

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down) and event.modifiers() in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.KeypadModifier):
            self.step(-1 if event.key() == Qt.Key.Key_Up else 1)
        elif event.key() == Qt.Key.Key_D and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            event.ignore()                      # exact or decimal: the page does it
        elif event.text() == "=":
            QLineEdit.keyPressEvent(self, event)
        else:
            super().keyPressEvent(event)


class Flow(QLayout):
    """One after the other, and on in the next row where there's no room."""

    def __init__(self):
        super().__init__()
        self.items = []
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self.items.append(item)

    def count(self):
        return len(self.items)

    def itemAt(self, at):
        return self.items[at] if 0 <= at < len(self.items) else None

    def takeAt(self, at):
        return self.items.pop(at) if 0 <= at < len(self.items) else None

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, wide):
        return self.place(wide, False)

    def sizeHint(self):
        return QSize(200, self.place(self.geometry().width() or 700, False))

    def minimumSize(self):
        return QSize(60, 0)

    def setGeometry(self, box):
        super().setGeometry(box)
        self.place(box.width(), True)

    def place(self, wide, really):
        x = y = high = 0
        for item in self.items:
            size = item.sizeHint()
            if x and x + size.width() > wide:
                x, y = 0, y + high + 2
            if really:
                item.setGeometry(QRect(self.geometry().topLeft() + QPoint(x, y), QSize(min(size.width(), wide), size.height())))
            x, high = x + size.width() + 4, max(high, size.height()) if x else size.height()
        return y + high


class Kept(QWidget):
    """The values and functions that are kept, below the question. The answer before this one is kept too, as ans."""

    def __init__(self, page):
        super().__init__(page)
        self.page, self.all, self.last = page, {}, None
        try:
            kept = json.loads(settings().value("kept") or "{}")
            self.all = {name: {"of": [str(letter) for letter in one["of"]], "is": str(one["is"])} for name, one in kept.items()}
        except (TypeError, ValueError, KeyError, AttributeError):
            pass
        self.setLayout(Flow())
        self.setAccessibleName(_("Kept values"))
        self.show_them()

    def everything(self):
        return self.all | ({"ans": {"of": [], "is": self.last}} if self.last else {})

    def line(self, name):
        one = self.all[name]
        return name + (f"({', '.join(one['of'])})" if one["of"] else "") + " = " + one["is"]

    def show_them(self):
        while item := self.layout().takeAt(0):
            item.widget().hide()
            item.widget().deleteLater()
        for name in self.all:
            text = self.line(name)
            key = Key(text if len(text) < 28 else text[:26] + "…", f"{_('Kept')}: {text}", "number", 10)
            key.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            key.setToolTip(text if len(text) < 300 else text[:300] + "…")
            key.clicked.connect(lambda _on, name=name, key=key: self.menu(name).popup(key.mapToGlobal(key.rect().bottomLeft())))
            self.layout().addWidget(key)
            key.show()
        self.setVisible(bool(self.all))
        self.updateGeometry()

    def menu(self, name):
        menu, page = QMenu(self), self.page
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.addAction(_("Put it in the question"), lambda: page.put(name + ("()" if self.all[name]["of"] else ""), 1 if self.all[name]["of"] else 0))
        menu.addAction(_("Change it"), lambda: (page.text.setText(self.line(name).replace(" = ", " := ", 1)), page.text.setFocus()))
        menu.addAction(_("Forget it"), lambda: self.forget(name))
        if len(self.all) > 1:
            menu.addAction(_("Forget everything kept"), self.forget)
        return menu

    def keep(self, one):
        self.all[one["name"]] = {"of": one["of"], "is": one["is"]}
        self.save()

    def forget(self, name=None):
        self.all = {other: one for other, one in self.all.items() if name is not None and other != name}
        self.save()

    def save(self):
        settings().setValue("kept", json.dumps(self.all, ensure_ascii=False))
        self.show_them()


def dated(box):
    """Days as this language writes them, such as Saturday, 4 July 2026."""
    if isinstance(box, list) and box[:1] == ["day"]:
        return QLocale().toString(QDate.fromString(box[1], Qt.DateFormat.ISODate), QLocale.FormatType.LongFormat)
    return [dated(part) for part in box] if isinstance(box, list) else box


class Card(QFrame):
    def __init__(self, page, card, before=None):
        super().__init__()
        self.page, self.name, self.card, self.box = page, card["title"], card, sums.pick(card["box"], page.near)
        self.text = sums.flat(self.box, _)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        column = QVBoxLayout(self)
        column.setContentsMargins(16, 10, 10, 11)
        column.setSpacing(2)
        self.title = quiet(QLabel(_(card["title"])))
        self.formula = Formula(self.box, f"{_(card['title'])}: {self.text}", 15)
        self.hold = QScrollArea()
        self.hold.setFrameShape(QFrame.Shape.NoFrame)
        self.hold.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.hold.setWidget(self.formula)
        see_through(self.hold)
        self.hold.viewport().setAutoFillBackground(False)
        self.formula.setAutoFillBackground(False)
        copy = self.copies = QToolButton(autoRaise=True, icon=QIcon.fromTheme("edit-copy"), popupMode=QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        copy.setAccessibleName(f"{_('Copy')}: {self.text}")
        copy.setToolTip(_("Copy"))
        copy.clicked.connect(self.copy_text)
        menu = QMenu(copy)
        menu.aboutToShow.connect(lambda: self.offer(menu))
        copy.setMenu(menu)
        line = QHBoxLayout()
        line.setSpacing(4)
        line.addWidget(self.hold, 1)
        line.addWidget(copy, 0, Qt.AlignmentFlag.AlignTop)
        if before != card["title"]:             # several solutions share one title
            column.addWidget(self.title)
        column.addLayout(line)
        if card.get("long"):                    # many more digits, for whoever wants them
            self.digits = QToolButton(autoRaise=True, checkable=True, text=_("More digits"))
            self.digits.toggled.connect(lambda _on: self.turn())
            column.addWidget(self.digits, 0, Qt.AlignmentFlag.AlignLeft)
        if card.get("note"):
            column.addWidget(quiet(words(_(card["note"]))))
        if page.near and card.get("only") == "exact":
            self.hide()                         # never show() here: without a place in the page yet, it would be a window of its own
        self.fit()

    def turn(self):
        """Shows exact values, or decimal ones."""
        more = self.card.get("long") and self.digits.isChecked()
        self.box = self.card["long"] if more else sums.pick(self.card["box"], self.page.near)
        self.text = sums.flat(self.box, _)
        self.formula.show_box(self.box, f"{_(self.name)}: {self.text}")
        self.copies.setAccessibleName(f"{_('Copy')}: {self.text}")
        self.setVisible(not (self.page.near and self.card.get("only") == "exact"))
        self.fit()

    # Copying it: as text, as LaTeX, as a picture, or with the steps

    def offer(self, menu):
        menu.clear()
        menu.addAction(_("Copy as text"), self.copy_text)
        menu.addAction(_("Copy as LaTeX"), lambda: QApplication.clipboard().setText(sums.latex(self.box, _)))
        menu.addAction(_("Copy as a picture"), lambda: QApplication.clipboard().setImage(self.formula.picture()))
        if hasattr(self, "steps"):
            menu.addAction(_("Copy with the steps"), self.copy_steps)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.offer(menu)
        menu.popup(event.globalPos())

    def copy_text(self):
        QApplication.clipboard().setText(self.text)

    def copy_steps(self):
        lines = [f"{_(self.name)}: {self.text}", ""]
        for at, step in enumerate(self.steps, 1):
            lines.append(f"{at}. {_(step['say']).format(**step['facts'])}")
            if "box" in step:
                lines.append(f"    {sums.flat(step['box'], _)}")
        QApplication.clipboard().setText("\n".join(lines))

    def add_steps(self, steps):
        """A button for whoever wants to know how one gets there."""
        self.steps, self.way = steps, None
        self.show_way = QToolButton(autoRaise=True, checkable=True, text=_("Show steps"), arrowType=Qt.ArrowType.RightArrow, toolButtonStyle=Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.show_way.setAccessibleDescription(self.title.text())
        self.show_way.toggled.connect(self.show_steps)
        self.layout().addWidget(self.show_way, 0, Qt.AlignmentFlag.AlignLeft)

    def show_steps(self, on):
        if self.way is None:
            self.way = Way(self.steps)
            self.layout().addWidget(self.way)
        self.show_way.setArrowType(Qt.ArrowType.DownArrow if on else Qt.ArrowType.RightArrow)
        self.show_way.setText(_("Hide steps") if on else _("Show steps"))
        self.way.setVisible(on)

    def fit(self):
        room = self.hold.viewport().width() if self.isVisible() else 10 ** 6
        self.formula.fit(room)
        bar = self.hold.horizontalScrollBar().sizeHint().height() if self.formula.width() > room else 0
        self.hold.setFixedHeight(self.formula.height() + bar)

    def resizeEvent(self, _event):
        self.fit()

    showEvent = resizeEvent

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        glass(self, p)


class Way(QWidget):
    """The steps to an answer: a sentence each, and what's there then."""

    def __init__(self, steps):
        super().__init__()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 2, 0, 2)
        column.setSpacing(3)
        self.holds = []
        for at, step in enumerate(steps, 1):
            said = _(step["say"]).format(**step["facts"])
            line = QHBoxLayout()
            line.setSpacing(8)
            number = quiet(QLabel(f"{at}."))
            number.setFixedWidth(26)
            number.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            line.addWidget(number)
            inside = QVBoxLayout()
            inside.setSpacing(1)
            inside.addWidget(words(said))
            if "box" in step:
                formula = Formula(step["box"], sums.flat(step["box"], _), 12.5)
                hold = QScrollArea()
                hold.setFrameShape(QFrame.Shape.NoFrame)
                hold.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                hold.setWidget(formula)
                see_through(hold)
                hold.viewport().setAutoFillBackground(False)
                formula.setAutoFillBackground(False)
                inside.addWidget(hold)
                self.holds.append((hold, formula))
            line.addLayout(inside, 1)
            column.addLayout(line)

    def resizeEvent(self, _event):
        for hold, formula in self.holds:
            room = hold.viewport().width()
            formula.fit(room)
            hold.setFixedHeight(formula.height() + (hold.horizontalScrollBar().sizeHint().height() if formula.width() > room else 0))


class Algebra(QWidget):
    can_paste = False
    # Each group's keys: what's on it, what it types, how many letters back the cursor goes then, its name, and an example.
    GROUPS = [
        ("Basics", [
            ("x²", "²", 0, "Square", "x² − 9 = 0"), ("xⁿ", "^()", 1, "To the power of", "2^(1/2)"), ("√", "√()", 1, "Square root", "√(50)"), ("ⁿ√", "root(, )", 3, "Any root", "root(16, 4)"),
            ("π", "π", 0, "Pi", "2π"), ("e", "e", 0, "Euler's number", "e^2"), ("∞", "∞", 0, "Infinity", "lim x→∞ 1/x"), ("|x|", "||", 1, "Absolute value", "|x − 3| = 5"),
            ("±", " ± ", 0, "Plus or minus", "2 ± √5"), ("%", "%", 0, "Per cent", "200 + 10%"), ("°", "°", 0, "Degrees", "sin(30°)"), ("n!", "!", 0, "Factorial", "5!"),
            ("=", " = ", 0, "Equals", "2x + 1 = 7"), ("≠", " ≠ ", 0, "Isn't", "x² ≠ 4"), ("<", " < ", 0, "Less than", "x² < 4"), (">", " > ", 0, "More than", "2x > 6"),
            ("≤", " ≤ ", 0, "At most", "x² ≤ 9"), ("≥", " ≥ ", 0, "At least", "x² ≥ 9"), (";", "; ", 0, "Between several equations", "x + y = 5; x − y = 1"),
            ("⌊x⌋", "⌊⌋", 1, "Round down", "⌊7/2⌋"), ("⌈x⌉", "⌈⌉", 1, "Round up", "⌈7/2⌉"), ("max", "max()", 1, "Largest", "max(3; 7)"), ("min", "min()", 1, "Smallest", "min(3; 7)"),
            ("sgn", "sign()", 1, "Sign of a number", "sign(−5)")]),
        ("Functions", [
            (name, f"{name}()", 1, title, example) for name, title, example in (
                ("sin", "Sine", "sin(π/6)"), ("cos", "Cosine", "cos(π/3)"), ("tan", "Tangent of an angle", "tan(x) = 1"), ("sec", "Secant", "sec(π/3)"), ("csc", "Cosecant", "csc(π/6)"),
                ("cot", "Cotangent", "cot(π/4)"))] + [
            ("sin⁻¹", "asin()", 1, "Inverse sine", "asin(1/2)"), ("cos⁻¹", "acos()", 1, "Inverse cosine", "acos(1/2)"), ("tan⁻¹", "atan()", 1, "Inverse tangent", "atan(1)"),
            ("sinh", "sinh()", 1, "Hyperbolic sine", "sinh(x)"), ("cosh", "cosh()", 1, "Hyperbolic cosine", "cosh(x)"), ("tanh", "tanh()", 1, "Hyperbolic tangent", "tanh(x)"),
            ("eˣ", "e^()", 1, "Exponential", "e^(2x)"), ("ln", "ln()", 1, "Natural logarithm", "ln(e³)"), ("log", "log()", 1, "Logarithm to base 10", "log(1000)"),
            ("log₂", "log₂()", 1, "Logarithm to base 2", "log₂(8)"), ("logₐ", "log(; )", 3, "Logarithm to any base", "log(81; 3)"), ("Γ", "gamma()", 1, "Gamma function", "gamma(1/2)"),
            ("B", "beta(; )", 3, "Beta function", "beta(2; 3)"), ("ζ", "zeta()", 1, "Zeta function", "zeta(2)"), ("erf", "erf()", 1, "Error function", "erf(1)")]),
        ("Calculus", [
            ("d/dx", "d/dx ()", 1, "Derivative", "d/dx (x² sin(x))"), ("d²/dx²", "d²/dx² ()", 1, "Second derivative", "d²/dx² (x⁴)"), ("∂/∂x", "∂/∂x ()", 1, "Partial derivative", "∂/∂y (x² y³)"),
            ("∂²/∂x∂y", "∂²/∂x∂y ()", 1, "Mixed derivative", "∂²/∂x∂y (x² y³)"), ("∫", "∫  dx", 3, "Integral", "∫ x cos(x) dx"), ("∫ₐᵇ", "∫  dx; 0…1", 8, "Integral from a to b", "∫ x² dx; 0…3"),
            ("∬", "∬  dx dy; x=0…1; y=0…1", 21, "Double integral", "∬ x y dx dy; x=0…1; y=0…2"), ("∭", "∭  dx dy dz; x=0…1; y=0…1; z=0…1", 31, "Triple integral", "∭ x y z dx dy dz; x=0…1; y=0…1; z=0…2"),
            ("lim", "lim x→0 ()", 1, "Limit", "lim x→0 sin(x)/x"), ("∑", "∑ ; n=1…∞", 7, "Sum", "∑ 1/n²; n=1…∞"), ("∏", "∏ ; n=1…5", 7, "Product", "∏ n; n=1…5"),
            ("y′", "y' ", 0, "Differential equation", "y' = 2y; y(0) = 3"), ("y″", "y'' ", 0, "Second-order differential equation", "y'' + y = 0"),
            ("O(xⁿ)", "series ", 0, "Taylor series", "series e^x"), ("⟋", "tangent  at x = 1", 9, "Tangent line", "tangent x² at x = 3"), ("∇", "∇ ()", 1, "Gradient", "∇ (x² + y² − 2x)"),
            ("∇·", "∇· [, , ]", 5, "Divergence", "∇· [x²; y z; z]"), ("∇×", "∇× [, , ]", 5, "Curl", "∇× [y; −x; 0]"), ("∇²", "∇² ()", 1, "Laplacian", "∇² (x² y)"),
            ("H", "hessian ", 0, "Hessian matrix", "hessian x³ + y³"), ("J", "jacobian [, ]", 3, "Jacobian matrix", "jacobian [x y; x + y]"), ("ℒ", "ℒ ", 0, "Laplace transform", "ℒ sin(2t)"),
            ("ℒ⁻¹", "ℒ⁻¹ ", 0, "Inverse Laplace transform", "ℒ⁻¹ 1/(s² + 4)"),
            ("aₙ", "a(n) = a(n−1) ; a(0) = 1", 10, "Each from the one before", "a(n) = 2a(n−1) + 1; a(0) = 1"), ("1, 2, …", "sequence ", 0, "How does it go on?", "sequence 2; 6; 18; 54"), ("∑ < ∞", "converges ", 0, "Does it have a sum?", "converges 1/n²")]),
        ("Curves", [
            ("↕", "critical points of ", 0, "Highest and lowest points", "critical points of x³ − 3x"), ("∿", "inflection points of ", 0, "Where it bends the other way", "inflection points of x³ − 3x²"),
            ("∩", "intersection of  and ", 5, "Where two curves meet", "intersection of x² and x + 2"), ("A", "area between  and ", 5, "Area", "area between x² and x + 2"),
            ("L", "arc length of  from 0 to 1", 12, "Length", "arc length of x² from 0 to 1"), ("V", "volume of revolution of  from 0 to 1", 12, "Volume when it turns around the axis", "volume of revolution of √(x) from 0 to 4"),
            ("f̄", "average value of  from 0 to 1", 12, "Average value", "average value of x² from 0 to 3"), ("⟋", "tangent to  at x = 1", 9, "Tangent line", "tangent to x² at x = 3"), ("⊥", "normal to  at x = 1", 9, "Upright to the curve", "normal to x² at x = 1"),
            ("dy/dx", "implicit derivative of ", 0, "Slope of the curve", "implicit derivative of x² + y² = 25"), ("⇥", "asymptotes of ", 0, "Asymptotes", "asymptotes of (x² + 1)/(x − 1)"), ("f⁻¹", "inverse function of ", 0, "Inverse function", "inverse function of 2x + 3"),
            ("x ∈", "domain of ", 0, "Has a value for", "domain of ln(x)/(x − 3)"), ("y ∈", "range of ", 0, "Takes the values", "range of x² + 1"), ("T", "period of ", 0, "Repeats after", "period of sin(2x)"),
            ("✎", "plot ", 0, "Draw it", "plot x² + y² = 9")]),
        ("Matrices", [
            ("[2×2]", "[[, ], [, ]]", 9, "Matrix with 2 rows", "[[1, 2], [3, 4]]"), ("[3×3]", "[[, , ], [, , ], [, , ]]", 21, "Matrix with 3 rows", "[[1, 2, 3], [0, 1, 4], [5, 6, 0]]"),
            ("v⃗", "[, , ]", 5, "Vector", "[1, 2, 3]"), ("·", " · ", 0, "Dot product", "[1, 2, 3] · [4, 5, 6]"), ("×", " × ", 0, "Cross product", "[1, 2, 3] × [4, 5, 6]"),
            ("‖v‖", "‖‖", 1, "Length of a vector", "‖[3, 4]‖"), ("Aᵀ", "ᵀ", 0, "Rows and columns swapped", "[[1, 2], [3, 4]]ᵀ"), ("A⁻¹", "⁻¹", 0, "Inverse", "[[1, 2], [3, 4]]⁻¹"),
            ("Aⁿ", "^", 0, "Power of a matrix", "[[1, 1], [1, 0]]^10"), ("Iₙ", "identity()", 1, "Identity matrix", "identity(3)"), ("det", "det()", 1, "Determinant", "det([[1, 2], [3, 4]])"),
            ("tr", "tr()", 1, "Trace", "tr([[1, 2], [3, 4]])"), ("rank", "rank()", 1, "Rank", "rank([[1, 2], [2, 4]])"), ("λ, v", "eigenvalues ", 0, "Eigenvalues and eigenvectors", "eigenvalues [[2, 1], [1, 2]]"),
            ("det(A−λI)", "charpoly ", 0, "Characteristic polynomial", "charpoly [[2, 1], [1, 2]]"), ("rref", "rref()", 1, "Row-reduced", "rref([[1, 2], [3, 5]])"),
            ("ker", "null()", 1, "What becomes zero (null space)", "null([[1, 2], [2, 4]])"), ("PDP⁻¹", "diagonalise ", 0, "Diagonalise", "diagonalise [[2, 1], [1, 2]]"),
            ("LU", "LU ", 0, "Taken apart into L and U", "LU [[4, 3], [6, 3]]"), ("QR", "QR ", 0, "Taken apart into Q and R", "QR [[1, 1], [0, 1]]"), ("σᵢ", "svd ", 0, "Singular values", "svd [[3, 0], [4, 5]]"),
            ("adj", "adj()", 1, "Adjugate", "adj([[1, 2], [3, 4]])"), ("∠", "angle(; )", 3, "Angle between two vectors", "angle([1, 0]; [1, 1])"),
            ("proj", "proj(; )", 3, "Projection onto a vector", "proj([1, 2]; [3, 4])"), ("v̂", "unit()", 1, "One unit long", "unit([3, 4])"),
            ("⊥", "ortho()", 1, "Upright to each other (Gram-Schmidt)", "ortho([[1, 1], [0, 1]])")]),
        ("Statistics", [
            ("x̄", "mean()", 1, "Average", "mean(3; 5; 8)"), ("x̃", "median()", 1, "Median", "median(3; 5; 8)"), ("Mo", "mode()", 1, "Most frequent", "mode(3; 5; 5; 8)"),
            ("∑x", "total()", 1, "Sum of numbers", "total(3; 5; 8)"), ("s", "stdev()", 1, "Standard deviation of a sample", "stdev(3; 5; 8)"),
            ("σ", "pstdev()", 1, "Standard deviation of everything", "pstdev(3; 5; 8)"), ("s²", "var()", 1, "Variance of a sample", "var(3; 5; 8)"), ("σ²", "pvar()", 1, "Variance of everything", "pvar(3; 5; 8)"),
            ("P₉₀", "percentile([]; 90)", 6, "Percentile", "percentile([3; 5; 8; 9]; 90)"), ("z", "zscore(; ; )", 5, "Standard score: value, average, standard deviation", "zscore(70; 60; 10)"),
            ("cov", "cov([]; [])", 5, "Covariance", "cov([1; 2; 3]; [2; 4; 7])"), ("r", "corr([]; [])", 5, "Correlation", "corr([1; 2; 3]; [2; 4; 7])"),
            ("y=ax+b", "linreg []; []", 4, "Line of best fit", "linreg [1; 2; 3]; [2; 4; 7]"), ("nCr", "nCr(; )", 3, "Choices without order", "nCr(5; 2)"), ("nPr", "nPr(; )", 3, "Choices in order", "nPr(5; 2)"),
            ("N", "P(X ≤ ); X ~ N(0; 1)", 14, "Normal distribution: average, standard deviation", "P(X ≤ 70); X ~ N(60; 10)"),
            ("B(n,p)", "P(X = ); X ~ B(10; 1/2)", 17, "Binomial distribution: tries, chance", "P(X = 3); X ~ B(10; 1/2)"), ("Po", "P(X = ); X ~ Po(3)", 12, "Poisson distribution: average", "P(X = 2); X ~ Po(3)"),
            ("t", "P(X ≤ ); X ~ t(10)", 12, "Student's t distribution: degrees of freedom", "P(X ≤ 2); X ~ t(10)"), ("χ²", "P(X ≥ ); X ~ χ²(1)", 12, "Chi-squared distribution: degrees of freedom", "P(X ≥ 3); X ~ χ²(1)"),
            ("F", "P(X ≥ ); X ~ F(3; 10)", 15, "F distribution: degrees of freedom", "P(X ≥ 3); X ~ F(3; 10)"), ("Exp", "P(X ≤ ); X ~ Exp(1)", 13, "Exponential distribution: how often", "P(X ≤ 2); X ~ Exp(1)"),
            ("P=?", "P(X ≤ a) = 95%; X ~ N(0; 1)", 0, "Which border has this chance?", "P(X ≤ a) = 95%; X ~ N(0; 1)"), ("CI", "confidence []; 95%", 6, "Confidence interval", "confidence [5; 6; 7; 8]; 95%"),
            ("t-test", "ttest []; []", 5, "Compare two samples (t-test)", "ttest [5; 6; 7; 8]; [7; 8; 9; 11]"),
            ("2×t", "paired t-test []; []", 5, "Compare the same people twice", "paired t-test [5; 6; 7; 9]; [6; 7; 9; 9]"), ("z-test", "z-test mean = ; μ = ; σ = ; n = ", 18, "Compare with a known average (z-test)", "z-test mean = 52; μ = 50; σ = 5; n = 30"),
            ("F-test", "anova []; []; []", 9, "Compare several groups (ANOVA)", "anova [5; 6; 7]; [6; 7; 9]; [8; 9; 12]"), ("χ²-test", "chi-square test [[; ]; [; ]]", 9, "Do rows and columns depend on each other?", "chi-square test [[10; 20]; [30; 40]]"),
            ("p̂", "proportion test  of 100; 50%", 12, "Compare a share", "proportion test 55 of 100; 50%")]),
        ("Numbers", [
            ("i", "i", 0, "Imaginary unit", "(1 + 2i)/(3 − i)"), ("Re", "re()", 1, "Real part", "re(3 + 4i)"), ("Im", "im()", 1, "Imaginary part", "im(3 + 4i)"), ("|z|", "||", 1, "Distance from zero", "|3 + 4i|"),
            ("arg", "arg()", 1, "Angle of a complex number", "arg(1 + i)"), ("z̄", "conj()", 1, "Complex conjugate", "conj(3 + 4i)"), ("reⁱᶿ", "polar ", 0, "Polar form", "polar 1 + i"),
            ("mod", " mod ", 0, "Remainder", "17 mod 5"), ("a⁻¹ mod n", "modinv(; )", 3, "Inverse when counting round and round", "modinv(3; 11)"), ("gcd", "gcd()", 1, "Greatest common divisor", "gcd(12; 18)"),
            ("lcm", "lcm()", 1, "Least common multiple", "lcm(4; 6)"), ("p·q", "factor ", 0, "Factorised", "factor 360"), ("prime?", "prime ", 0, "Prime number?", "prime 97"),
            ("p>n", "nextprime()", 1, "Next prime number", "nextprime(100)"), ("φ(n)", "totient()", 1, "Euler's totient", "totient(36)"), ("d(n)", "divisors()", 1, "Number of divisors", "divisors(360)"),
            ("Fₙ", "fib()", 1, "Fibonacci number", "fib(50)"), ("a/b+c/d", "partial fractions ", 0, "Partial fractions", "partial fractions 1/(x² − 1)"), ("(x+a)²+b", "complete the square ()", 1, "Complete the square", "complete the square (x² + 6x + 2)"),
            ("p(x)÷q(x)", "divide  by ", 4, "Long division", "divide x³ − 1 by x − 1"), ("(…)(…)", "factor ()", 1, "Factorise a formula", "factor (x³ − x)"),
            ("a+b+c", "expand ()", 1, "Multiply out", "expand ((x + 1)³)"), ("→ simple", "simplify ()", 1, "Simplify", "simplify (sin(x)² + cos(x)²)")]),
        ("Sets", [
            ("{ }", "{}", 1, "Set", "{1; 2; 3} ∪ {3; 4}"), ("∪", " ∪ ", 0, "In one or the other", "{1; 2} ∪ {2; 3}"), ("∩", " ∩ ", 0, "In both", "{1; 2} ∩ {2; 3}"), ("∖", " ∖ ", 0, "In the first only", "{1; 2} ∖ {2; 3}"),
            ("△", " △ ", 0, "In exactly one", "{1; 2} △ {2; 3}"), ("∈", " ∈ ", 0, "Is in", "2 ∈ {1; 2}"), ("∉", " ∉ ", 0, "Isn't in", "3 ∉ {1; 2}"), ("⊆", " ⊆ ", 0, "Is part of", "{1; 2} ⊆ {1; 2; 3}"),
            ("⊂", " ⊂ ", 0, "Is part of, but not all", "{1; 2} ⊂ {1; 2; 3}"), ("∅", "∅", 0, "Empty set", "{1; 2} ∩ ∅"), ("¬", "¬", 0, "Not", "¬(p ∨ q)"), ("∧", " ∧ ", 0, "And", "p ∧ ¬q"), ("∨", " ∨ ", 0, "Or", "p ∨ q"),
            ("⊕", " ⊕ ", 0, "Either, but not both", "(p ⊕ q) ⇔ r"), ("⇒", " ⇒ ", 0, "If … then", "(p ∧ q) ⇒ p"), ("⇔", " ⇔ ", 0, "Exactly when", "(p ⇒ q) ⇔ (¬p ∨ q)")]),
        ("Greek", [(c, c, 0, name, f"{c}² = 4") for c, name in zip("αβγδεηθκλμνξρστφχψω", "alpha beta gamma delta epsilon eta theta kappa lambda mu nu xi rho sigma tau phi chi psi omega".split())]),
        ("More", [
            ("km → mi", " in ", 0, "In another unit", "60 km/h in mph"), ("5 N = …", "10 N = m × 2 m/s²", 0, "Equation with units", "10 N = m × 2 m/s²"), ("c", "speed of light", 0, "Speed of light", "speed of light in km/h"), ("h", "planck constant", 0, "Planck constant", "planck constant"),
            ("G", "gravitational constant", 0, "Gravitational constant", "gravitational constant"), ("g", "standard gravity", 0, "Gravity on Earth", "70 kg × standard gravity"), ("k", "boltzmann constant", 0, "Boltzmann constant", "boltzmann constant × 300 K"),
            ("R", "gas constant", 0, "Gas constant", "gas constant"), ("Nₐ", "avogadro constant", 0, "Avogadro constant", "avogadro constant"), ("q", "elementary charge", 0, "Elementary charge", "elementary charge"),
            ("A—B", "distance between (; ) and (; )", 11, "Distance between two points", "distance between (1; 2) and (4; 6)"), ("╱", "line through (; ) and (; )", 11, "Line through two points", "line through (1; 2) and (3; 8)"), ("△", "triangle a = ; b = ; c = ", 12, "Triangle", "triangle a = 5; b = 7; C = 40°"),
            ("○", "circle r = ", 0, "Circle", "circle r = 5 cm"), ("⬠", "polygon (; ); (; ); (; )", 14, "Area between points", "polygon (0; 0); (4; 0); (4; 3)"), ("πr²h", "cylinder r = ; h = ", 6, "Cylinder", "cylinder r = 2; h = 5"),
            ("πr²h/3", "cone r = ; h = ", 6, "Cone", "cone r = 3; h = 4"), ("4πr³/3", "sphere r = ", 0, "Sphere", "sphere r = 3"), ("g/mol", "molar mass of ", 0, "Molar mass", "molar mass of H2SO4"), ("A + B → C", " -> ", 0, "Balance a chemical equation", "C3H8 + O2 -> CO2 + H2O"),
            ("g → mol", " g H2O in mol", 13, "From grams to moles", "18 g H2O in mol"), ("pH", "pH of  mol/L", 6, "pH", "pH of 0.01 mol/L"),
            ("Loan", "loan  at 5% for 10 years", 20, "Loan", "loan 200000 at 5% for 30 years"), ("Savings", "invest  at 5% for 10 years", 20, "Savings", "invest 1000 at 5% for 10 years"), ("Days", "days between  and today", 10, "Days", "days between 1 March 2024 and 5 May 2025"),
            ("Which day?", "what day is ", 0, "Which day?", "what day is 4 July 2026")]),
    ]
    LONGEST = 45                # seconds for one question

    def __init__(self, window):
        super().__init__()
        self.style, self.main, self.waiting, self.said = window.style_, window, None, b""
        self.text = Asked(_("Your question"), 15)
        self.text.setMaxLength(4000)
        self.text.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.text.setPlaceholderText(_("Type an equation, a formula, numbers…"))
        self.text.setMinimumHeight(38)
        self.text.equals.connect(self.ask)
        self.text.cleared.connect(self.clear)
        self.go = Button(_("Work it out"), main=True)
        self.go.setDefault(True)
        self.go.setMinimumHeight(38)
        self.go.clicked.connect(self.ask)
        top = QHBoxLayout()
        top.addWidget(self.text, 1)
        top.addWidget(self.go)
        groups = QVBoxLayout()
        groups.setSpacing(2)
        self.tabs = [QHBoxLayout() for _row in range(4)]            # only as many rows as they need
        for row in self.tabs:
            row.setSpacing(2)
            groups.addLayout(row)
        self.groups, self.pads, self.sheets = {}, QStackedWidget(), []
        for name, keys in self.GROUPS:
            tab = self.groups[name] = Key(_(name), _(name), "small", 10)
            tab.setCheckable(True)
            tab.clicked.connect(lambda _on, name=name: self.choose(name))
            pad = QWidget()
            sheet = []
            grid = QGridLayout(pad)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(2)
            for shown, typed, back, title, example in keys:
                key = Key(_(title) if shown == title else shown, _(title), "number", 11)
                key.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                key.setToolTip(f"{_(title)}\n{self.local(example)}")
                key.clicked.connect(lambda _on, typed=typed, back=back: self.put(self.local(typed), back))
                sheet.append(key)
            self.pads.addWidget(pad)
            self.sheets.append((grid, sheet))
        self.pads.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.near = settings().value("answers") == "decimal"
        self.kept = Kept(self)
        self.forms = QWidget()                  # which kind of numbers the answers have
        line = QHBoxLayout(self.forms)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(2)
        line.addStretch()
        self.exact, self.decimal = (Key(text, name, "small", 10) for text, name in ((_("Exact"), _("Answers with fractions and roots")), (_("Decimal"), _("Answers as decimal numbers"))))
        for key, near in ((self.exact, False), (self.decimal, True)):
            key.setCheckable(True)
            key.setChecked(near == self.near)
            key.setToolTip(f"{key.accessibleName()} (Ctrl+D)")
            key.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            key.clicked.connect(lambda _on, near=near: self.turn(near))
            line.addWidget(key)
        self.forms.hide()
        self.across = self.rows = 0
        self.arrange()
        self.choose(chosen("symbols", list(self.groups), "Basics"))
        self.list = QVBoxLayout()
        self.list.setSpacing(6)
        inside = QWidget()
        column = QVBoxLayout(inside)
        column.setContentsMargins(0, 0, 4, 0)
        column.addLayout(self.list)
        column.addStretch()
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(inside)
        clear(self.scroll)
        self.state = words("")
        self.state.hide()
        self.meant = Key("", _("Did you mean {text}?").format(text="…"), "number", 10)
        self.meant.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.meant.clicked.connect(self.ask_that)
        self.meant.hide()
        whole = QVBoxLayout(self)
        whole.setContentsMargins(10, 4, 10, 8)
        whole.setSpacing(6)
        whole.addLayout(top)
        whole.addWidget(self.kept)
        whole.addLayout(groups)
        whole.addWidget(self.pads)
        whole.addWidget(self.state)
        whole.addWidget(self.meant)
        whole.addWidget(self.forms)
        whole.addWidget(self.scroll, 1)
        self.clock = QTimer(self, singleShot=True, interval=self.LONGEST * 1000)
        self.clock.timeout.connect(self.too_long)
        self.worker = None
        self.start()

    def setFocus(self):
        self.text.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_D and event.modifiers() == Qt.KeyboardModifier.ControlModifier and self.forms.isVisible():
            self.turn(not self.near)
        else:
            super().keyPressEvent(event)

    def minimumSizeHint(self):
        return QSize(340, 300)          # the keys go into more rows then

    def resizeEvent(self, _event):
        self.arrange()

    def arrange(self):
        room = self.width() - 20
        tabs = list(self.groups.values())
        wides = [tab.sizeHint().width() + 2 for tab in tabs]
        rows = min(len(self.tabs), -(-sum(wides) // max(1, room)))
        if rows != self.rows:
            self.rows, at, used = rows, 0, 0
            for tab, wide in zip(tabs, wides):
                if used + wide / 2 > sum(wides) / rows and at < rows - 1:
                    at, used = at + 1, 0
                used += wide
                self.tabs[at].addWidget(tab, wide)
        across = max(5, min(ACROSS, room // 70))
        if across == self.across:
            return
        self.across = across
        for grid, sheet in self.sheets:
            for at, key in enumerate(sheet):
                grid.addWidget(key, at // across, at % across)
            for column in range(ACROSS):
                grid.setColumnStretch(column, int(column < across))

    def local(self, text):
        """Between values stands a comma, or ; where a comma is part of a number."""
        return re.sub(r", (?=\S|$)|,(?= [,\]])", lambda found: found[0].replace(",", ";"), text) if self.style.point == "," else text.replace(";", ",") if text.strip() != ";" else ", "

    def choose(self, name):
        for other, tab in self.groups.items():
            tab.setChecked(other == name)
        for at, other in enumerate(self.groups):         # only as high as the chosen group needs
            self.pads.widget(at).setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred if other == name else QSizePolicy.Policy.Ignored)
        self.pads.setCurrentIndex(list(self.groups).index(name))
        settings().setValue("symbols", name)

    def put(self, typed, back):
        picked = self.text.selectedText()               # what's selected goes into the brackets
        self.text.insert(typed[:len(typed) - back] + picked + typed[len(typed) - back:] if back else typed)
        self.text.setCursorPosition(self.text.cursorPosition() - back)
        self.text.setFocus()

    # The program beside the window that does the work

    def start(self):
        self.said, self.ready = b"", False
        self.worker = QProcess(self)
        self.worker.setProcessChannelMode(QProcess.ProcessChannelMode.ForwardedErrorChannel)
        self.worker.readyReadStandardOutput.connect(self.hear)
        self.worker.finished.connect(lambda *_, worker=self.worker: worker is self.worker and self.ended())
        self.worker.errorOccurred.connect(lambda error, worker=self.worker: worker is self.worker and error == QProcess.ProcessError.FailedToStart and self.ended())
        self.worker.start(ALGEBRA, [])

    def stop(self):
        worker, self.worker = self.worker, None
        if worker:
            worker.blockSignals(True)
            worker.kill()
            worker.waitForFinished(2000)
            worker.deleteLater()

    def ended(self):
        """It was closed, for example because the memory was full."""
        self.worker = None
        if self.waiting is not None:
            self.finish(_("This was too much for the computer. Try something smaller."))

    def ask(self):
        text = self.text.text().strip()
        if not text:
            return
        if self.waiting is not None:
            self.stop()
        if not self.worker:
            self.start()
        self.empty()
        self.text.remember(text)
        self.waiting, self.before, self.used = text, None, ""
        self.look_near(settings().value("answers") == "decimal")
        self.say(_("Working it out…"))
        self.clock.start()
        if not self.worker:                     # it couldn't even start
            self.finish(_("The part for algebra isn't installed yet. It comes with the next update."))
            return
        self.worker.write(json.dumps({"text": text, "style": list(self.style), "kept": self.kept.everything()}).encode() + b"\n")

    def hear(self):
        *lines, self.said = (self.said + self.worker.readAllStandardOutput().data()).split(b"\n")
        for line in lines:
            try:
                what = json.loads(line)
            except ValueError:
                continue
            if what.get("missing"):
                self.go.setEnabled(False)
                self.finish(_("The part for algebra isn't installed yet. It comes with the next update."))
            elif self.waiting is None:
                continue
            elif "card" in what:
                self.show_card(what["card"])
            elif "problem" in what:
                self.finish(_(what["problem"]).format(**what["facts"]))
                self.show_meant(what.get("meant"))
            elif what.get("done"):
                self.finish(self.used)

    def too_long(self):
        self.stop()
        self.finish(_("This takes too long.") if not self.before else _("The rest takes too long."))
        self.start()

    def finish(self, said=""):
        self.waiting = None
        self.clock.stop()
        self.say(said)

    def say(self, said):
        self.state.setText(said)
        self.state.setVisible(bool(said))
        self.text.setAccessibleDescription(said)

    # What's shown

    def look_near(self, near):
        self.near = near
        self.exact.setChecked(not near)
        self.decimal.setChecked(near)

    def turn(self, near):
        self.look_near(near)
        settings().setValue("answers", "decimal" if near else "exact")
        for at in range(self.list.count()):
            if isinstance(card := self.list.itemAt(at).widget(), Card):
                card.turn()

    def empty(self):
        self.forms.hide()
        self.show_meant(None)
        while self.list.count():
            widget = self.list.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()

    def clear(self):
        if self.waiting is not None:
            self.stop()
            self.finish()
            self.start()
        self.text.clear()
        self.say("")
        self.empty()

    def show_meant(self, text):
        """What was probably meant: one click asks that."""
        self.better = text or ""
        shown = _("Did you mean {text}?").format(text="“" + (text if len(text) < 60 else text[:58] + "…") + "”") if text else ""
        self.meant.setText(shown)
        self.meant.setAccessibleName(shown or self.meant.accessibleName())
        self.meant.setVisible(bool(text))
        self.meant.updateGeometry()

    def ask_that(self):
        self.text.setText(self.better)
        self.text.setFocus()
        self.ask()

    def show_card(self, card):
        if "box" in card:
            card["box"] = dated(card["box"])
        if "meant" in card:
            self.show_meant(card["meant"])
            return
        if "decimals" in card:                  # who types 2.5 wants to read 0.4
            self.look_near(True)
            return
        if "used" in card:
            self.used = _("With {values}").format(values=card["used"])
            return
        if "answer" in card:
            self.kept.last = card["answer"]
            return
        if "keep" in card:
            self.kept.keep(card["keep"])
        if "graph" in card:
            self.list.addWidget(self.drawing([card["graph"]] if isinstance(card["graph"], str) else card["graph"], card.get("view"), card.get("joined", False)))
            return
        if "steps" in card:
            for at in range(self.list.count() - 1, -1, -1):
                found = self.list.itemAt(at).widget()
                if isinstance(found, Card) and found.name == card["to"]:
                    found.add_steps(card["steps"])
                    return
            return
        if "space" in card:
            more = QPushButton(_("Open in 3D graphing"))
            more.clicked.connect(lambda: self.graph(card["space"], "space"))
            self.list.addWidget(more, alignment=Qt.AlignmentFlag.AlignLeft)
            return
        self.list.addWidget(Card(self, card, self.before))
        if self.forms.isHidden() and sums.pick(card["box"], True) != sums.pick(card["box"], False):
            self.forms.show()
        self.before = card["title"]

    def drawing(self, texts, view=None, joined=False):
        whole = QWidget()
        column = QVBoxLayout(whole)
        column.setContentsMargins(0, 0, 0, 0)
        page = Drawn(self.style, texts, joined)
        plot = page.plot = Plot(page)
        plot.setFixedHeight(260)
        more = QPushButton(_("Open in Graphing"))
        more.clicked.connect(lambda: self.graph(texts))
        line = QHBoxLayout()
        line.addWidget(quiet(QLabel(_("Graph"))))
        line.addStretch()
        line.addWidget(more)
        column.addLayout(line)
        column.addWidget(plot)
        QTimer.singleShot(0, lambda: page.fit(view))
        return whole

    def graph(self, texts, where="graphing"):
        self.main.go(where)
        if not self.main.page.take_lines(*texts):
            self.main.go("algebra")
            self.say(_("The graph is full. Remove a line there first."))

    def leave(self):
        self.stop()
