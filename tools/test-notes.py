"""Run with python3 tools/test-notes.py. Notes: its sums, its formulas and how they're written, its files, and what it exports."""
import json
import math
import os
import random
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True              # everything in overlay/ ends up in the ISO
os.environ["QT_QPA_PLATFORM"] = "offscreen"
OVERLAY = Path(__file__).resolve().parents[1] / "overlay/usr"
sys.path.insert(0, str(OVERLAY / "share/vatayana"))
from PyQt6.QtCore import QEvent, QItemSelection, QItemSelectionModel, QMimeData, QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QColor, QFont, QGuiApplication, QImage, QInputMethodEvent, QKeyEvent, QRawFont  # noqa: E402
from PyQt6.QtTest import QSignalSpy, QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

import vatayana_notes as n  # noqa: E402
import vatayana_notes_out as out  # noqa: E402
import vatayana_ribbon as ribbon  # noqa: E402
import vatayana_sheet as s  # noqa: E402
from vatayana_written import Written, letters  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)
KEY, MOD = Qt.Key, Qt.KeyboardModifier


def cell(text, **more):
    return n.Cell(list(text), **more)


def note(point=".", **cells):
    made = n.Note(point)
    made.put({n.place(spot): cell(text) for spot, text in cells.items()})
    return made


class Sums(unittest.TestCase):
    def result(self, text, point=".", **cells):
        return note(point, Z9=text, **cells).results.get((8, 25))

    def test_right(self):
        there = {"A1": "1", "A2": "2.5", "A3": "words", "A4": "40%", "B1": "−3"}
        for text, answer in (("=1+2*3", 7), ("=-2^2", 4), ("=2^3^2", 64), ("=(1+2)*3", 9), ("=50%*4", 2), ("=A1+A2", 3.5), ("=a1+$A$2", 3.5), ("=SUM(A1:A4)", 3.9), ("=sum(A1;A2;5)", 8.5),
                             ("=SUM(A1,A2)", 3.5), ("=AVERAGE(A1:A2)", 1.75), ("=MIN(A1:B4)", -3), ("=MAX(A1:B4)", 2.5), ("=COUNT(A1:B9)", 4), ("=ROUND(2.345,2)", 2.35), ("=ROUND(-2.5)", -3), ("=PI()", math.pi),
                             ("=SQRT(16)/2", 2), ("=2×3÷4−1", .5), ("=MOD(-3,2)", 1), ("=STDEV(1,2,3)", 1), ("=C7+1", 1), ("=LOG(8,2)", 3), ("=1E3", 1000)):
            with self.subTest(text):
                self.assertAlmostEqual(self.result(text, **there), answer)
        self.assertAlmostEqual(self.result("=1,5+SUM(A1;A2)", ",", A1="2,5", A2="1"), 5)

    def test_decimal_commas_in_exports(self):
        for text, point, formula in (("=max(A1,2)", ".", "MAX(A1,2)"), ("=max(A1;2,5)", ",", "MAX(A1,2.5)"),
                                     ("=sum(1,; ,5; −2,5)", ",", "SUM(1.,.5,-2.5)"), ("=1,5×2,5", ",", "1.5*2.5")):
            self.assertIsNotNone(self.result(text, point, A1="1"))
            self.assertEqual(out.for_excel(text, point), formula)
        self.assertIsNone(self.result("=max(A1,2)", ",", A1="1"))   # use a semicolon here

    def test_thousands_and_money(self):
        for text, point, value in (("1,234.50", ".", 1234.5), ("1.234,50 €", ",", 1234.5), ("-$1,234,567", ".", -1234567), ("1 234,5", ",", 1234.5), ("1’234.5", ".", 1234.5), ("€ 5", ".", 5), ("£.50", ".", .5),
                                   ("1,23", ".", None), ("1,2345", ".", None), ("1234,567", ".", None), ("1,234 567", ".", None), ("1,234.50", ",", None), ("$", ".", None), ("$5€", ".", None), ("$5%", ".", None),
                                   ("5 $ each", ".", None), ("192.168.1.1", ",", None), ("1,234,56", ".", None), ("$x", ".", None)):
            self.assertEqual(n.number(text, point), value, text)
        self.assertEqual(note(A1="$1,234.50", A2="3.20 €", B1="=SUM(A1:A2)", B2="=A1*2").results, {(0, 1): 1237.7, (1, 1): 2469})

    def test_order_of_a_derivative(self):
        for powers, much in ((("3", "7"), "10"), (("", ""), "2"), (("n", ""), "n+1"), (("n", "n+1"), "2n+1"), (("n-1", ""), "n"), (("n−1", "m"), "n+m−1"), (("k", "n-k"), "n"), (("2n", "3"), "2n+3"),
                             (("1", "-1"), "0"), (("x!", "2"), "x!+2"), (("",), "1"), (("α", "β", "α"), "2α+β"), (("a b", ""), "a b+1")):
            self.assertEqual(n.plain(n.order([list(x) for x in powers])), much, powers)
        self.assertEqual(n.order([[n.box("frac", "a", "b")], list("2")]), [n.box("frac", "a", "b"), "+", "2"])
        for places in (1, 4, 0, 43):
            self.assertEqual(n.checked([{"k": "partial", "s": [[]] * places}]), [])

    def test_nothing_left_over(self):
        """What fractions leave behind is 0, but a small number, or 1 beside a large one, stays."""
        for made, answer in ((note(A1="0.1", A2="0.2", A3="-0.3", B1="=A1+A2+A3"), 0), (note(A1="0.1", A2="0.2", A3="-0.3", B1="=SUM(A1:A3)"), 0),
                             (note(B1="=1.1-1"), 1.1 - 1), (note(B1="=1E-20+2E-20"), 1e-20 + 2e-20), (note(B1="=9007199254740991-9007199254740990"), 1),
                             (note(A1="1e16", A2="1", A3="-1e16", B1="=SUM(A1:A3)"), 1)):
            self.assertEqual(made.results[0, 1], answer)
        self.assertRaises(OverflowError, n.added, [1e308, 1e308])

    def test_wrong(self):
        for text, answer in (("=1/0", "#DIV/0!"), ("=A1+1", "#VALUE!"), ("=SQRT(-1)", "#NUM!"), ("=10^400", "#NUM!"), ("=(-8)^0.5", "#NUM!"), ("=Z9", "#REF!"), ("=AVERAGE(B1:B2)", "#DIV/0!"), ("=9^9^9^9", "#NUM!")):
            with self.subTest(text):
                self.assertEqual(self.result(text, A1="words"), answer)
        around = note(A1="=B1", B1="=C1+1", C1="=A1", D1="=A1")
        self.assertEqual(set(around.results.values()), {"#REF!"})

    def test_words_stay_words(self):
        for text in ("= 5", "=", "==", "=x+1", "=SUM(", "=A1:B2", "=import os", "=__import__(1)", "=SUM()", "=1+", "=" + "(" * 900, "= A1", "=A99999", "=ROUND(1,2,3)"):
            with self.subTest(text[:20]):
                self.assertIsNone(self.result(text))

    def test_long_balance(self):
        made = n.Note()
        made.put({(row, 0): cell(f"=A{row}+1" if row else "1") for row in reversed(range(4999))})
        self.assertEqual(made.results[4998, 0], 4999)

    def test_copied_and_shifted(self):
        self.assertEqual(n.moved("=A1+$B$2*C$3", 2, 1), "=B3+$B$2*D$3")
        self.assertEqual(n.moved("=A1", -1, 0), "=#REF!")
        self.assertEqual(n.moved("see A1", 1, 1), "see A1")
        made = note(A1="1", A2="2", A3="3", B1="=SUM(A1:A3)", B2="=A3", C1="=A2")
        made.shift(1, 1)
        self.assertEqual((made.results[0, 1], made.results[2, 1], made.cells[0, 1].text), (6, 3, "=SUM(A1:A4)"))
        made.shift(2, -1)                   # the row with the 2
        self.assertEqual((made.results[0, 1], made.cells[0, 2].text), (4, "=#REF!"))
        self.assertTrue(made.go_back() and made.go_back())
        self.assertEqual(made.cells[0, 1].text, "=SUM(A1:A3)")
        made.shift(0, 2, rows=False)
        self.assertEqual(made.cells[0, 3].text, "=SUM(C1:C3)")

    def test_numbers(self):
        for text, point, value in (("12", ".", 12), ("-3.5", ".", -3.5), ("3,5", ",", 3.5), ("3,5", ".", None), ("1.2.3", ".", None), ("40 %", ".", .4), ("x", ".", None), ("1e999", ".", None), ("9" * 400, ".", None), ("", ".", None)):
            self.assertEqual(n.number(text, point), value, text[:9])
        self.assertEqual(n.shown(.1 + .2), "0.3")
        self.assertEqual(n.shown(-1.5, ","), "−1,5")
        self.assertEqual(n.shown(1e30), "1E30")


def everything():
    """What each key of the bar writes."""
    for _name, parts, signs in ribbon.KEYS_NOTES:
        for title, what in parts:
            if not isinstance(what, str):
                yield title, what if isinstance(what, list) else [what]
        for sign in signs.split():
            yield sign, list(sign)


class Bar(unittest.TestCase):
    def test_every_key(self):
        seen = 0
        for title, what in everything():
            with self.subTest(title):
                self.assertEqual(n.checked(json.loads(json.dumps(n.packed(what)))), what)        # it survives being saved
                drawn = Written(what, 12, wide=400)
                self.assertGreater(drawn.wide, 0)
                self.assertTrue(n.plain([x if isinstance(x, str) or any(x["s"]) else {**x, "s": [["x"]] * len(x["s"])} for x in what]).strip())
                paths = {line.path for line in drawn.places()}
                writer = s.Writer.__new__(s.Writer)
                writer.row = what
                self.assertEqual(paths, {path for path, _at in writer.every()})     # every place can be reached
                seen += 1
        self.assertGreater(seen, 900)

    def test_every_sign_can_be_drawn(self):
        fonts = [QRawFont.fromFont(QFont(name)) for name in ("Carlito", "Noto Sans Math", "DejaVu Sans")]
        if [font.familyName() for font in fonts] != ["Carlito", "Noto Sans Math", "DejaVu Sans"]:
            self.skipTest("the fonts aren't here")
        text = {letter for _title, what in everything() for letter in n.plain(what)}
        self.assertEqual([x for x in sorted(text) if not x.isspace() and not any(font.supportsCharacter(ord(x)) for font in fonts)], [])
        for name, _parts, signs in ribbon.KEYS_NOTES:
            self.assertEqual(len(set(signs.split())), len(signs.split()), name)

    def test_calibri(self):
        self.assertIn(QRawFont.fromFont(letters(12)).familyName(), ("Calibri", "Carlito"))


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_there_and_back(self):
        made = note(",", A1="1,5", B2="=A1*2")
        picture = made.add_picture(b"data", "png")
        made.put({(4, 4): n.Cell([*"x = ", n.box("frac", list("1"), list("2")), {"k": "image", "f": picture, "w": 10, "h": 20}], True, 18, "centre")})
        made.wide[1], made.high[2] = 300, 60
        file = self.folder / "deep/a.vnote"
        made.write(file)
        again = n.opened(file)
        self.assertEqual((again.point, again.wide, again.high, again.pictures, again.results), (",", {1: 300}, {2: 60}, {picture: b"data"}, {(1, 1): 3}))
        for spot, one in made.cells.items():
            self.assertEqual((one.row, one.bold, one.size, one.side), tuple(getattr(again.cells[spot], x) for x in ("row", "bold", "size", "side")))
        self.assertEqual([x.name for x in file.parent.iterdir()], ["a.vnote"])
        made.put({(4, 4): None})
        made.write(file)
        self.assertEqual(zipfile.ZipFile(file).namelist(), ["note.json"])       # a picture that's gone leaves the file too

    def test_a_full_disk_keeps_the_old_one(self):
        file = self.folder / "a.vnote"
        note(A1="old").write(file)
        with patch("os.replace", side_effect=OSError(28, "No space left")), self.assertRaises(OSError):
            note(A1="new").write(file)
        self.assertEqual(n.opened(file).cells[0, 0].text, "old")
        self.assertEqual(len(list(self.folder.iterdir())), 1)

    def test_strange_files(self):
        file = self.folder / "b.vnote"
        for data in (b"", b"PK", b"words", bytes(1000)):
            file.write_bytes(data)
            with self.assertRaises(ValueError):
                n.opened(file)
        deep = []
        for _step in range(60):
            deep = [n.box("ndiff", deep, deep, deep)] if _step < 3 else [{"k": "root", "s": [deep]}]
        wrong = [None, 5, "x", [], {}, {"what": "note", "cells": 5}, {"what": "note", "cells": {"A1": 5, "?": {}, "A0": {}, "ZZZ1": {"c": ["x"]}}}]
        cells = [5, ["\ud800\u2028x\0y"], [{"k": "frac"}], [{"k": "frac", "s": [[]]}], [{"k": "table", "c": 0, "s": []}], [{"k": "table", "c": 2, "s": [[]] * 3}], [{"k": "table", "c": True, "s": [[]]}],
                 [{"k": ["frac"], "s": []}], [{"k": "image", "f": "../../etc/passwd", "w": 1, "h": 1}], [{"k": "image", "f": "x", "w": float("inf"), "h": 1}], deep, [{"k": "fence", "e": {}, "s": [[]]}],
                 [{"k": "over", "e": "?", "s": [["x"]]}], [{"k": "big", "g": 7, "s": [[], [], []]}], [{"k": "under", "g": "evil", "s": [[], []]}]]
        for whole in wrong + [{"what": "note", "cells": {"A1": {"c": one, "z": one, "a": one, "b": one}}, "wide": {"A": one, "é": 1}, "high": {"1": one}} for one in cells]:
            with zipfile.ZipFile(file, "w") as pack:
                pack.writestr("note.json", json.dumps(whole))
            try:
                made = n.opened(file)
            except ValueError:
                self.assertFalse(isinstance(whole, dict) and whole.get("what") == "note")
                continue
            for spot, one in made.cells.items():
                Written(one.row, one.size, wide=100).places()
                self.assertNotIn("\ud800", n.plain(one.row))
            made.write(self.folder / "c.vnote")


class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        home = patch.dict(os.environ, {"HOME": folder.name, "XDG_CONFIG_HOME": folder.name + "/config", "LANGUAGE": "en"})
        home.start()
        cls.addClassCleanup(home.stop)
        cls.home = Path(folder.name)
        cls.it = {"__name__": "notes"}
        exec(compile((OVERLAY / "bin/vatayana-notes").read_text().replace('"/usr/share/vatayana"', repr(str(OVERLAY / "share/vatayana"))), "vatayana-notes", "exec"), cls.it)

    def setUp(self):
        self.it["settings"]().clear()
        self.window = self.it["Notes"]()
        self.window.new()
        self.window.show()
        self.sheet = self.window.sheet
        self.sheet.setFocus()
        self.addCleanup(self.window.close)

    def type(self, text):
        for letter in text:
            app.sendEvent(self.sheet, QKeyEvent(QEvent.Type.KeyPress, 0, MOD.NoModifier, letter))

    def press(self, *keys, mods=MOD.NoModifier):
        for key in keys:
            QTest.keyClick(self.sheet, key, mods)

    def bar(self, name, group=""):
        key = next(x for x in self.window.ribbon.strip.findChildren(ribbon.Key) if (x.what == name if group else x.toolTip() == name))
        self.assertTrue(key.isEnabled(), name)
        QTest.mouseClick(key, Qt.MouseButton.LeftButton)

    def go(self, spot):
        self.sheet.setCurrentIndex(self.sheet.model().index(*n.place(spot)))

    def has(self, spot):
        found = self.sheet.note.cell(*n.place(spot))
        return n.plain(found.row) if found else ""

    def test_a_page_of_mathematics(self):
        self.bar("Integral from … to …")
        self.type("0")
        self.press(KEY.Key_Tab)
        self.bar("∞", "Basics")
        self.press(KEY.Key_Tab)
        self.type("e^-x^2")
        self.press(KEY.Key_Right, KEY.Key_Right, KEY.Key_Tab)
        self.type("x")
        self.press(KEY.Key_Tab)
        self.type(" = ")
        self.bar("Fraction")
        self.bar("Square root")
        self.bar("π", "Greek")
        self.press(KEY.Key_Down)
        self.type("2")
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A1"), "∫ e^(-x^2) dx; 0…∞ = (√(π))/2")
        self.assertEqual(self.sheet.now(), (1, 0))
        self.assertGreater(self.sheet.rowHeight(0), n.HIGH)

    def test_signs_go_where_the_cursor_is(self):
        self.type("ab")
        self.press(KEY.Key_Left)
        self.bar("∈", "Sets")
        self.bar("∇·", "Calculus")
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A1"), "a∈∇·b")
        self.go("A1")
        self.bar("∀", "Logic")                      # not being written: at its end
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A1"), "a∈∇·b∀")

    def test_matrix(self):
        self.bar("Matrix with 2 rows and 2 columns")
        for text in "abcd":
            self.type(text)
            self.press(KEY.Key_Tab)
        self.assertEqual(self.sheet.writer.path, ())
        self.press(KEY.Key_Left)
        self.bar("Add a column")
        self.type("e")
        self.bar("Add a row")
        self.press(KEY.Key_Up, KEY.Key_Up)
        self.bar("Remove this row")
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A1"), "[[c, d, e], [, , ]]")

    def test_any_number_of_variables(self):
        writer = self.sheet.writer
        self.bar("Mixed partial derivative")
        self.type("x^3")                    # ^ leads to the power's own place
        self.press(KEY.Key_Tab)
        self.type("y^7")
        self.assertEqual(n.plain(n.order(writer.row[0]["s"][1:-1:2])), "10")
        self.press(KEY.Key_Return, mods=MOD.ShiftModifier)
        self.type("z")
        self.press(KEY.Key_Tab, KEY.Key_Tab)
        self.type("f")
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A1"), "∂^11/(∂x^3 ∂y^7 ∂z) f")
        self.sheet.setCurrentIndex(self.sheet.model().index(0, 0))
        self.sheet.begin()
        writer.go((0, 2), 1)
        self.bar("One variable less")
        self.assertEqual((n.plain(writer.row), writer.path), ("∂^4/(∂x^3 ∂z) f", (0, 2)))
        self.bar("One variable less")
        self.bar("One variable less")       # one always stays
        self.assertEqual(n.plain(writer.row), "∂^3/(∂x^3) f")
        writer.undo()
        self.assertEqual(n.plain(writer.row), "∂^4/(∂x^3 ∂z) f")
        self.press(KEY.Key_Return)

        self.bar("Integrals inside each other")
        for text in ("0", "1", "0", "x", "xy", "y", "x"):
            self.type(text)
            self.press(KEY.Key_Tab)
        self.assertEqual((n.plain(writer.row), writer.path), ("∫(0…1) ∫(0…x) xy dy dx", ()))
        self.press(KEY.Key_Left)
        self.bar("One more variable")
        self.assertEqual((n.plain(writer.row), writer.path), ("∫(…) ∫(0…1) ∫(0…x) xy dy dx d", (0, 0)))
        self.bar("One variable less")
        self.assertEqual(n.plain(writer.row), "∫(0…1) ∫(0…x) xy dy dx")
        for _i in range(40):
            self.bar("One more variable")
        self.assertEqual(n.variables(writer.row[0]), n.MOST_VARIABLES)
        self.assertEqual(n.checked(writer.row), writer.row)

    def test_selected_goes_into_the_box(self):
        self.type("x+1")
        self.press(KEY.Key_A, mods=MOD.ControlModifier)
        self.bar("Fraction")
        self.type("(a+b)/2")
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A1"), "(x+1)/((a+b)/2)")

    def test_taking_away(self):
        self.bar("Fraction")
        self.type("1")
        self.press(KEY.Key_Tab)
        self.type("2")
        self.press(KEY.Key_Tab, KEY.Key_Backspace, KEY.Key_Backspace, KEY.Key_Backspace, KEY.Key_Backspace, KEY.Key_Backspace)
        self.assertEqual(self.sheet.writer.row, [])
        for _step in range(3):
            self.press(KEY.Key_Z, mods=MOD.ControlModifier)
        self.assertNotEqual(self.sheet.writer.row, [])
        self.press(KEY.Key_Escape)
        self.assertEqual(self.has("A1"), "")

    def test_redo_while_typing(self):
        self.type("abc")
        self.press(KEY.Key_Z, mods=MOD.ControlModifier)
        self.assertEqual(self.sheet.writer.row, [])
        self.press(KEY.Key_Y, mods=MOD.ControlModifier)
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A1"), "abc")

    def test_sums_in_the_sheet(self):
        for text in ("2", "3", "=A1^2+A2"):
            self.type(text)
            self.press(KEY.Key_Return)
        self.assertEqual(self.sheet.note.results[2, 0], 7)
        self.press(KEY.Key_Z, mods=MOD.ControlModifier)
        self.assertEqual(self.has("A3"), "")
        self.go("A4")
        self.type("= x^2")                          # a line of a calculation, not a sum
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A4"), "= x^2")
        self.assertIsNone(self.sheet.note.cell(3, 0).text)

    def test_pasted_words_are_in_calibri(self):
        data = QMimeData()
        data.setHtml('<b style="font-family: Comic Sans MS; color: red">Hello</b>')
        data.setText("Hello\tthere\r\n\"two\nlines\"\t3")
        QGuiApplication.clipboard().setMimeData(data)
        self.press(KEY.Key_V, mods=MOD.ControlModifier)
        self.assertEqual([self.has(x) for x in ("A1", "B1", "A2", "B2")], ["Hello", "there", "two\nlines", "3"])
        self.assertEqual((self.sheet.note.cell(0, 0).row, self.sheet.note.cell(0, 0).bold), (list("Hello"), False))

    def test_copied_cells(self):
        for text in ("2", "=A1*10"):
            self.type(text)
            self.press(KEY.Key_Return)
        self.go("A2")
        self.press(KEY.Key_C, mods=MOD.ControlModifier)
        self.assertEqual(QGuiApplication.clipboard().text(), "20")
        self.go("B2")
        self.press(KEY.Key_V, mods=MOD.ControlModifier)
        self.assertEqual((self.has("B2"), self.sheet.note.results[1, 1]), ("=B1*10", 0))

    def test_pictures(self):
        photo = QImage(1000, 500, QImage.Format.Format_RGB32)
        photo.fill(QColor("teal"))
        QGuiApplication.clipboard().setImage(photo)
        self.press(KEY.Key_V, mods=MOD.ControlModifier)
        item = self.sheet.note.cell(0, 0).row[0]
        self.assertEqual((item["w"], item["h"]), (360, 180))
        self.assertGreaterEqual(self.sheet.columnWidth(0), 360)
        self.sheet.begin()
        writer = self.sheet.writer
        writer.go((), 0)
        writer.go((), 1, True)
        corner = writer.photo_box().bottomRight()
        QTest.mousePress(writer, Qt.MouseButton.LeftButton, pos=(corner - QPointF(3, 3)).toPoint())
        QTest.mouseMove(writer, (corner - QPointF(180, 90)).toPoint())
        QTest.mouseRelease(writer, Qt.MouseButton.LeftButton)
        self.sheet.finish()
        item = self.sheet.note.cell(0, 0).row[0]
        self.assertAlmostEqual(item["w"] / item["h"], 2, 1)
        self.assertLess(item["w"], 250)
        self.press(KEY.Key_Z, mods=MOD.ControlModifier)
        item = self.sheet.note.cell(0, 0).row[0]
        self.assertEqual((item["w"], item["h"]), (360, 180))
        file = self.home / "x.png"
        file.write_text("not a picture")
        with patch.object(QMessageBox, "warning") as warned:
            self.window.take_files([str(file)])
        warned.assert_called_once()

    def test_heights_and_widths(self):
        """Pulled at the edge of a letter or a number, as in Excel."""
        self.type("words that go on for a while")
        self.press(KEY.Key_Return)
        across, down, low = self.sheet.horizontalHeader(), self.sheet.verticalHeader(), self.sheet.rowHeight(0)

        def pull(head, start, end):
            start, end = (QPointF(x, 8).toPoint() if head is across else QPointF(8, x).toPoint() for x in (start, end))
            QTest.mouseMove(head.viewport(), start)
            QTest.mousePress(head.viewport(), Qt.MouseButton.LeftButton, pos=start)
            QTest.mouseMove(head.viewport(), end)
            QTest.mouseRelease(head.viewport(), Qt.MouseButton.LeftButton, pos=end)
            QTest.qWait(120)
        pull(across, self.sheet.columnWidth(0) - 1, 299)
        self.assertEqual((self.sheet.columnWidth(0), self.sheet.note.wide[0]), (300, 300))
        self.assertLess(self.sheet.rowHeight(0), low)       # in a wider column, the words need fewer lines
        pull(down, self.sheet.rowHeight(0) - 1, 89)
        self.assertEqual((self.sheet.rowHeight(0), self.sheet.note.high[0]), (90, 90))
        pull(down, 89, 19)
        self.assertGreater(self.sheet.rowHeight(0), 20)     # never lower than the words
        self.press(KEY.Key_Z, mods=MOD.ControlModifier)
        self.assertEqual(self.sheet.rowHeight(0), 90)
        self.press(KEY.Key_Y, mods=MOD.ControlModifier)
        self.assertLess(self.sheet.rowHeight(0), 90)
        self.window.save()
        self.assertEqual(n.opened(self.window.file).wide, {0: 300})
        pull(across, 299, 49)
        self.assertEqual(self.sheet.columnWidth(0), 50)
        self.assertGreater(self.sheet.rowHeight(0), 60)     # and in a narrower one, more
        self.press(KEY.Key_Z, mods=MOD.ControlModifier)
        self.assertEqual(self.sheet.columnWidth(0), 300)
        pull(across, 299, 199)
        QTest.mouseDClick(across.viewport(), Qt.MouseButton.LeftButton, pos=QPointF(199, 8).toPoint())      # exactly as wide as the words
        self.assertGreater(self.sheet.columnWidth(0), 170)
        self.assertLessEqual(self.sheet.rowHeight(0), n.HIGH)

    def test_nothing_stays_selected(self):
        self.type("ab")
        self.press(KEY.Key_Left, KEY.Key_Right, mods=MOD.ShiftModifier)     # chosen, and not any more
        self.press(KEY.Key_Backspace)
        writer = self.sheet.writer
        self.assertEqual((writer.row, writer.selected()), (["a"], []))
        QTest.mouseClick(writer, Qt.MouseButton.LeftButton)
        self.type("c")
        self.assertEqual(sorted(writer.row), ["a", "c"])

    def test_paste_from_a_pdf_and_from_excel(self):
        data = QMimeData()
        data.setText("n\u0303 \ufb01nal\t1,234.50\r\n\ta\t\r\n")
        self.sheet.take(data)
        self.assertEqual((self.has("A1"), self.sheet.note.value((0, 1))), ("\u00f1 final", 1234.5))

    def test_fill_and_add_up(self):
        sheet, note = self.sheet, self.sheet.note
        note.put({(0, 0): n.Cell(list("1")), (1, 0): n.Cell(list("2")), (2, 0): n.Cell(list("3")), (0, 1): n.Cell(list("=A1*2+$A$1"), bold=True)})
        sheet.changed()

        def choose(top, left, bottom, right):
            sheet.setCurrentIndex(sheet.model().index(top, left))
            sheet.selectionModel().select(QItemSelection(sheet.model().index(top, left), sheet.model().index(bottom, right)), QItemSelectionModel.SelectionFlag.ClearAndSelect)
        self.window.resize(560, 460)        # with little room, the sheet keeps its height, and a fault is always shown
        app.processEvents()
        choose(0, 0, 0, 0)
        app.processEvents()
        high = sheet.height()
        choose(0, 0, 2, 0)
        app.processEvents()
        self.assertEqual((sheet.height(), self.window.totals.isHidden()), (high, False))
        self.window.say("This note couldn't be saved: the disk is full", True)
        self.assertFalse(self.window.state.isHidden())
        self.window.say("")
        choose(0, 1, 2, 1)
        self.press(KEY.Key_D, mods=MOD.ControlModifier)
        self.assertEqual([self.has(x) for x in ("B2", "B3")], ["=A2*2+$A$1", "=A3*2+$A$1"])
        self.assertTrue(note.cell(2, 1).bold)
        self.assertEqual(sheet.numbers(), [3, 5, 7])
        self.assertEqual(self.window.totals.text(), "Average: 5   Numbers: 3   Sum: 15")
        self.press(KEY.Key_Z, mods=MOD.ControlModifier)     # all at once
        self.assertIsNone(note.cell(1, 1))
        self.assertEqual(self.window.totals.text(), "")
        choose(0, 2, 0, 2)                  # a single cell takes what's beside it
        self.press(KEY.Key_R, mods=MOD.ControlModifier)
        self.assertEqual(self.has("C1"), "=B1*2+$A$1")
        choose(0, 0, 0, 0)                  # there's nothing before the first
        before = note.state()
        self.press(KEY.Key_D, KEY.Key_R, mods=MOD.ControlModifier)
        self.assertEqual(note.state(), before)
        sheet.selectColumn(1)               # a whole column, only as far as the note goes
        self.press(KEY.Key_D, mods=MOD.ControlModifier)
        self.assertEqual((self.has("B3"), note.used()[0]), ("=A3*2+$A$1", 3))

    def test_find_a_sign(self):
        self.type("a")
        self.window.search.setFocus()
        for text, wanted in (("subset", "⊂"), ("∈", "⊂"), ("aleph", "ℵ"), ("alpha", "α"), ("Plus minus", "±"), ("hbar", "ℏ"), ("belongs", "∈"),
                             ("less than or equal", "≤"), ("and", "∧"), ("or", "∨"), ("Δ", "Δ")):
            found = self.window.ribbon.find(text)
            self.assertEqual(found.what, "∈" if text == "∈" else wanted)
            self.assertTrue(found.found)
        self.assertIsNone(self.window.ribbon.find("nothing like this"))
        signs = {key.what for key in self.window.ribbon.strip.findChildren(ribbon.Key) if isinstance(key.what, str)}
        self.assertEqual(set(ribbon.SPOKEN) - signs, set())
        self.window.search.setText("square ro")
        QTest.qWait(300)
        self.assertFalse(self.window.ribbon.find("square ro").visibleRegion().isEmpty())
        QTest.keyClick(self.window.search, KEY.Key_Return)
        self.type("2")
        self.press(KEY.Key_Return)
        self.assertEqual((self.has("A1"), self.window.search.text()), ("a√(2)", ""))
        self.assertFalse(any(key.found for key in self.window.ribbon.strip.findChildren(ribbon.Key)))

    def test_small_window(self):
        window, sheet = self.window, self.sheet
        window.resize(700, 500)
        app.processEvents()
        self.assertTrue(window.aside.isHidden())
        window.more.click()
        self.assertFalse(window.aside.isHidden())
        window.resize(1300, 800)
        self.assertTrue(window.more.isHidden() and not window.aside.isHidden())
        # The chosen cell has an edge, and isn't covered by anything.
        app.processEvents()
        seen, box = sheet.viewport().grab().toImage(), sheet.frame_of((0, 0))
        inside, beside = seen.pixelColor(box.center()), seen.pixelColor(sheet.frame_of((0, 1)).center())
        self.assertLess(max(abs(a - b) for a, b in zip(inside.getRgb(), beside.getRgb())), 40)

    def test_close_while_typing(self):
        self.type("Été ")
        for text, mods in (("@", MOD.ControlModifier | MOD.AltModifier), ("€", MOD.GroupSwitchModifier)):
            app.sendEvent(self.sheet, QKeyEvent(QEvent.Type.KeyPress, 0, mods, text))
        self.assertTrue(self.window.close())
        self.assertEqual(n.opened(self.window.file).cells[0, 0].text, "Été @€")

    def test_chinese(self):
        app.sendEvent(self.sheet, QInputMethodEvent("shuxue", []))
        self.assertEqual(self.sheet.writer.row, [])
        done = QInputMethodEvent()
        done.setCommitString("数学")
        app.sendEvent(self.sheet, done)
        self.press(KEY.Key_Return)
        self.assertEqual(self.has("A1"), "数学")

    def test_saved_by_itself_and_renamed(self):
        self.type("kept")
        self.window.save()                          # also while it's being written
        file = self.window.file
        self.assertEqual(n.opened(file).cells[0, 0].text, "kept")
        self.window.title.setText("Maths / week 1")
        self.window.rename()
        self.assertEqual(self.window.file.name, "Maths week 1.vnote")
        self.assertFalse(file.exists())
        self.window.new()
        self.window.title.setText("Maths week 1")
        self.window.rename()
        self.assertEqual(self.window.file.name, "Maths week 1 2.vnote")
        self.assertEqual(n.opened(file.with_name("Maths week 1.vnote")).cells[0, 0].text, "kept")

    def test_saved_while_someone_keeps_typing(self):
        window = self.window
        window.soon.setInterval(200)
        window.longest = .5
        for _i in range(20):                # never a pause as long as the timer's
            self.type("a")
            QTest.qWait(60)
            if window.file.exists():
                break
        self.assertTrue(window.file.exists())

    def test_saving_is_tried_again(self):
        window = self.window
        window.soon.setInterval(20)
        self.assertFalse(window.later.isActive())
        with patch.object(n.Note, "write", side_effect=OSError(28, "No space left on device")):
            self.type("a")
            self.assertTrue(QSignalSpy(window.soon.timeout).wait(2000))
            self.assertTrue(window.later.isActive())
        self.assertTrue(window.unsaved and window.trouble)
        window.later.start(20)
        self.assertTrue(QSignalSpy(window.later.timeout).wait(2000))     # now there's room, without another key
        self.assertFalse(window.unsaved)
        self.assertFalse(window.trouble)

    def test_recycle_bin_keeps_the_last_edit(self):
        window = self.window
        self.type("first")
        self.assertTrue(window.save())
        file = window.file
        self.type(" and last")
        with patch.object(self.it["QFile"], "moveToTrash", return_value=(True, "")) as trash:
            with patch.object(n.Note, "write", side_effect=OSError(28, "No space left on device")):
                window.throw_away(file)
            trash.assert_not_called()
            self.assertTrue(window.unsaved and window.trouble and window.later.isActive())
            self.assertEqual(self.has("A1"), "first and last")
            window.throw_away(file)
            trash.assert_called_once_with(str(file))
            self.assertEqual(n.opened(file).cells[0, 0].text, "first and last")

    def test_recycle_bin_before_the_first_save(self):
        file = self.window.file
        self.type("just written")
        with patch.object(self.it["QFile"], "moveToTrash", return_value=(True, "")) as trash:
            self.window.throw_away(file)
            trash.assert_called_once_with(str(file))
            self.assertEqual(n.opened(file).cells[0, 0].text, "just written")

    def test_recycle_bin_with_two_versions(self):
        file = self.window.file
        self.type("mine")
        note(A1="theirs").write(file)
        with patch.object(self.it["QFile"], "moveToTrash") as trash:
            self.window.throw_away(file)
            trash.assert_not_called()
        self.assertEqual(n.opened(file).cells[0, 0].text, "theirs")
        self.assertEqual(n.opened(self.window.file).cells[0, 0].text, "mine")

    def test_changed_elsewhere(self):
        """Another program or computer changed the note that's open: both are kept."""
        window = self.window
        self.type("mine")
        self.press(KEY.Key_Return)
        window.save()
        file, other = window.file, n.Note()
        other.put({(0, 0): n.Cell(list("theirs, and longer"))})
        other.write(file)
        self.type("more")
        self.press(KEY.Key_Return)
        window.save()
        self.assertNotEqual(window.file, file)
        self.assertEqual((n.opened(file).cells[0, 0].text, n.opened(window.file).cells[1, 0].text), ("theirs, and longer", "more"))
        self.assertEqual(window.title.text(), window.file.stem)
        mine = window.file
        self.type("again")                  # from then on, it's an ordinary note
        self.press(KEY.Key_Return)
        window.save()
        self.assertEqual(window.file, mine)
        window.file.unlink()                # thrown away elsewhere: what's open is still saved
        self.type("still here")
        window.save()
        self.assertTrue(mine.exists())

    def test_numbers_keep_their_digits(self):
        import xlrd
        for point in ".,":
            wanted = {"2.50": (2.5, "0.00"), "-3.140": (-3.14, "0.000"), "12": (12, "General"), "5.": (5, "General"), "1e5": (100000, "General"), "9780306406157": (9780306406157, "0"),
                      "1234567890123456789": ("1234567890123456789", "General"), "0.30000000000000004": (.30000000000000004, "General"),
                      "$3.20": (3.2, '"$"0.00'), "-5 €": (-5, '0" €"'), "1 234.50": (1234.5, "#,##0.00"), "007": ("007", "General"),
                      "25.0%": (.25, "0.0%"), "50 %": (.5, "0 %"), "-0.25%": (-.0025, "0.00%")}
            made = n.Note(point)
            made.put({(row, 0): n.Cell(list(text.replace(".", point))) for row, text in enumerate(wanted)})
            out.as_excel(made, self.sheet.picture, "Digits", self.home / "digits.xls")
            book = xlrd.open_workbook(self.home / "digits.xls", formatting_info=True)
            cells = [book.sheet_by_index(0).cell(row, 0) for row in range(len(wanted))]
            self.assertEqual([(x.value, book.format_map[book.xf_list[x.xf_index].format_key].format_str) for x in cells], list(wanted.values()))

    def test_exports(self):
        import xlrd
        self.type("Total")
        self.press(KEY.Key_Tab)
        self.type("1.5")
        self.press(KEY.Key_Tab)
        self.type("=B1*2")
        self.press(KEY.Key_Tab)
        self.bar("Square root")
        self.type("2")
        self.press(KEY.Key_Return)
        for kind in ("xls", "png", "jpg"):
            file = self.home / f"out.{kind}"
            with patch.object(self.it["QFileDialog"], "getSaveFileName", return_value=(str(file), "")):
                self.window.export(kind)
            self.assertGreater(file.stat().st_size, 1000)
        book = xlrd.open_workbook(self.home / "out.xls", formatting_info=True)
        sheet = book.sheet_by_index(0)
        self.assertEqual((sheet.cell_value(0, 0), sheet.cell_value(0, 1)), ("Total", 1.5))
        self.assertEqual({book.font_list[book.xf_list[sheet.cell(0, c).xf_index].font_index].name for c in range(3)}, {"Calibri"})
        self.assertEqual({font.name for font in book.font_list} - {"Dummy Font"}, {"Calibri"})         # also where nothing is written
        for kind in ("png", "jpg"):
            picture = QImage(str(self.home / f"out.{kind}"))
            self.assertGreater(picture.width(), 1000)
            self.assertEqual(picture.pixelColor(2, 2), QColor("white"))

    def test_anything_at_all(self):
        """A thousand keys and clicks at random: nothing may go wrong, and the note can always be saved and opened."""
        chance = random.Random(int(os.environ.get("SEED", 4)))
        ways = [KEY.Key_Left, KEY.Key_Right, KEY.Key_Up, KEY.Key_Down, KEY.Key_Tab, KEY.Key_Backtab, KEY.Key_Backspace, KEY.Key_Delete, KEY.Key_Home, KEY.Key_End, KEY.Key_Return, KEY.Key_F2]
        bar = [x for x in self.window.ribbon.strip.findChildren(ribbon.Key) if not isinstance(x.what, str) or x in self.window.ribbon.strip.tables]
        failed = []
        with patch.object(sys, "excepthook", lambda *problem: failed.append(problem)):
            for step in range(1500):
                kind = chance.random()
                if kind < .35:
                    self.type(chance.choice("ab12 ^_/+-=(),数√"))
                elif kind < .7:
                    self.press(chance.choice(ways), mods=chance.choice([MOD.NoModifier] * 3 + [MOD.ShiftModifier, MOD.ControlModifier]))
                elif kind < .9:
                    chance.choice(bar).click()
                elif kind < .95:
                    self.press(chance.choice([KEY.Key_Z, KEY.Key_Y, KEY.Key_A, KEY.Key_C, KEY.Key_X, KEY.Key_V]), mods=MOD.ControlModifier)
                elif self.sheet.writer.spot:
                    QTest.mouseClick(self.sheet.writer, Qt.MouseButton.LeftButton, pos=self.sheet.writer.rect().center() / chance.randint(1, 5))
                if step % 50 == 0:
                    self.window.grab()
                self.assertFalse(failed, failed and f"{step}: {failed[0][1]!r}")
        self.sheet.finish()
        self.assertTrue(self.window.save())
        again = n.opened(self.window.file)
        self.assertEqual({k: v.row for k, v in again.cells.items()}, {k: v.row for k, v in self.sheet.note.cells.items()})


if __name__ == "__main__":
    unittest.main()
