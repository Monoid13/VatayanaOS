"""Run with python3 tools/test-colours.py. Whether everything in Vatayana's own apps can be read, by day and at night: words need a contrast
of 4.5, large words, signs and the edges of buttons need 3. Also where a page's name stands on the picture."""
import os
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["QT_QPA_PLATFORM"] = "offscreen"
OVERLAY = Path(__file__).resolve().parents[1] / "overlay/usr"
sys.path.insert(0, str(OVERLAY / "share/vatayana"))
from PyQt6.QtGui import QColor, QFont, QFontInfo, QPalette  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

import vatayana_world as world  # noqa: E402
from vatayana_colours import ACCENT, DAY, MIXED, NIGHT, SCHEMES, contrast  # noqa: E402

app = QApplication(sys.argv)
world.WORLD = OVERLAY / "share/vatayana/world"
WINDOWS = {("day", "night")[colours is NIGHT]: QColor(*window) for window, colours in SCHEMES.items()}
ROLE = QPalette.ColorRole
WORDS, SIGNS = 4.5, 3


def rgb(colour):
    return QColor(colour).getRgb()[:3]


def wear(window, accent=ACCENT):
    """The desktop's colours change."""
    theirs = QPalette(QColor(window))
    theirs.setColor(ROLE.Window, QColor(window))
    theirs.setColor(ROLE.Highlight, QColor(*accent) if isinstance(accent, tuple) else QColor(accent))
    app.setPalette(theirs)


class Unwritten(QLabel):
    """Words that take their room but aren't drawn, so that what's behind them can be measured."""
    def __init__(self, text, size):
        super().__init__(text)
        font = QFont(self.font())
        font.setPointSize(size)
        self.setFont(font)

    def paintEvent(self, _event):
        pass


class Colours(unittest.TestCase):
    def reads(self, one, other, least, what):
        much = contrast(rgb(one), rgb(other))
        self.assertGreaterEqual(much, least, f"{what}: only {much:.2f}")

    def test_words_on_everything_they_stand_on(self):
        for time, c in (("day", DAY), ("night", NIGHT)):
            for word in ("ink", "quiet"):
                for behind in ("ground", "card", "face", "pale"):
                    self.reads(c[word], c[behind], WORDS, f"{word} on {behind} by {time}")
            for word in ("good", "bad", "warn", "teal", "blue"):
                for behind in ("ground", "card"):
                    self.reads(c[word], c[behind], WORDS, f"{word} on {behind} by {time}")
            for button in ("main", "over"):
                self.reads(c["on"], c[button], WORDS, f"words on a {button} button by {time}")

    def test_signs_and_edges(self):
        for time, c in (("day", DAY), ("night", NIGHT)):
            for state in ("good", "bad", "warn", "teal"):
                self.reads(c["sign"], c[state], WORDS, f"the sign on {state} by {time}")
            for part in ("edge", "main", "gold"):
                for behind in ("ground", "card"):
                    self.reads(c[part], c[behind], SIGNS, f"{part} on {behind} by {time}")
            self.reads(c["main"], c["pale"], SIGNS, f"the mark of what's chosen by {time}")

    def test_the_colours_someone_may_choose(self):
        """Each accent colour on the Welcome app's Look page, and colour schemes from elsewhere."""
        text = (OVERLAY / "bin/vatayana-welcome").read_text()
        accents = re.findall(r'"(#[0-9a-f]{6})"', re.search(r"^ACCENTS = \[(.*?)\]", text, re.M | re.S)[1])
        self.assertEqual(len(accents), 8)
        for window in ("#f3f3f3", "#202020", "#eff0f1", "#202326", "#ffffff", "#000000", "#fdf6e3", "#002b36"):
            for accent in (*accents, "#ffff00", "#000080", "#ffffff", "#101010"):
                wear(window, accent)
                c = world.colours()
                what = f"accent {accent} in windows of {window}"
                self.reads(c.on, c.main, WORDS, what + ", words on the main button")
                self.reads(c.main, c.card, SIGNS, what + ", the main button")
                self.reads(c.ink, c.pale, WORDS, what + ", what's chosen")
                for behind in (c.ground, c.card):
                    self.reads(c.quiet, behind, WORDS, what + ", less important words")
                    self.reads(c.edge, behind, SIGNS, what + ", edges")

    def test_ours_are_used_with_our_schemes_only(self):
        for name, colours in (("Light", DAY), ("Dark", NIGHT)):
            for twin in ("", "2"):
                text = (OVERLAY / f"share/color-schemes/Vatayana{name}{twin}.colors").read_text()
                window = re.search(r"^\[Colors:Window\]\n(?:.+\n)*?BackgroundNormal=(\d+),(\d+),(\d+)", text, re.M)
                accent = re.search(r"^\[Colors:Selection\]\n(?:.+\n)*?BackgroundNormal=(\d+),(\d+),(\d+)", text, re.M)
                self.assertIs(SCHEMES[tuple(map(int, window.groups()))], colours)
                self.assertEqual(tuple(map(int, accent.groups())), ACCENT)
        wear("#f3f3f3")
        self.assertEqual(world.colours().main.name(), DAY["main"])
        for window, colours in (("#f3f3f3", DAY), ("#202020", NIGHT)):          # someone has switched between light and dark
            for gold in MIXED:
                wear(window, gold)
                self.assertEqual(world.colours().main.name(), colours["main"])
        wear("#eff0f1")
        self.assertEqual(world.colours().ground.name(), "#eff0f1")

    def test_a_scheme_that_changes_under_an_open_window(self):
        wear("#f3f3f3")
        page = world.Scene()
        page.resize(600, 400)
        page.grab()
        self.assertEqual(page.palette().color(ROLE.Window).name(), DAY["ground"])
        wear("#202020")
        page.grab()
        self.assertEqual(page.palette().color(ROLE.Window).name(), NIGHT["ground"])


class OnThePicture(unittest.TestCase):
    def setUp(self):
        for night in (False, True):
            self.assertFalse(world.picture(night).isNull(), "the pictures behind the apps")

    def test_a_pages_name(self):
        """For every app's part of the picture, by day and at night, in narrow, usual and wide windows."""
        for time, window in WINDOWS.items():
            wear(window)
            c = world.colours()
            for name in world.PLACES:
                app.setDesktopFileName(name)
                for wide in (320, 420, 640, 760, 980, 1600):
                    page = world.Scene()
                    page.resize(wide, 600)
                    title, about = Unwritten("Some name of a page", 17), Unwritten("What it's about, in small words.", 10)
                    self.assertTrue(QFontInfo(title.font()).pointSizeF() >= 14)
                    band = world.Band(title, about)
                    band.setParent(page)
                    band.setGeometry(0, 0, wide, world.BAND)
                    page.show()
                    seen = page.grab().toImage()
                    for label, least in ((title, SIGNS), (about, WORDS)):
                        place = label.geometry()
                        right = min(place.left() + label.fontMetrics().horizontalAdvance(label.text()), place.right(), wide - 1)
                        worst = min(contrast(c.ink.getRgb()[:3], seen.pixelColor(x, y).getRgb()[:3])
                                    for y in range(place.top(), place.bottom() + 1, 2) for x in range(place.left(), right, 2))
                        with self.subTest(app=name, time=time, wide=wide):
                            self.assertGreaterEqual(worst, least, label.text())
                    page.hide()

    def test_words_below_the_picture(self):
        """The part under it isn't one colour either: the picture still shows a little."""
        for time, window in WINDOWS.items():
            wear(window)
            c = world.colours()
            for name in world.PLACES:
                app.setDesktopFileName(name)
                page = world.Scene()
                page.resize(700, 700)
                seen = page.grab().toImage()
                for word, least in ((c.ink, WORDS), (c.quiet, WORDS), (c.edge, SIGNS)):
                    worst = min(contrast(word.getRgb()[:3], seen.pixelColor(x, y).getRgb()[:3])
                                for y in range(world.BAND, 700, 7) for x in range(0, 700, 7))
                    with self.subTest(app=name, time=time):
                        self.assertGreaterEqual(worst, least, word.name())


class Desktop(unittest.TestCase):
    """The same rule for what KDE's apps get from us."""
    def test_colour_schemes(self):
        for name in ("Light", "Dark"):
            one, twin = ((OVERLAY / f"share/color-schemes/Vatayana{name}{x}.colors").read_text() for x in ("", "2"))
            self.assertEqual([x for x in one.splitlines() if not x.startswith(("Name=", "ColorScheme="))],
                             [x for x in twin.splitlines() if not x.startswith(("Name=", "ColorScheme="))])
            for part in ("View", "Window", "Button", "Header", "Tooltip"):
                lines = dict(re.findall(r"^(\w+)=([\d,]+)$", re.search(rf"^\[Colors:{part}\]\n((?:.+\n)+)", one, re.M)[1], re.M))
                behind = tuple(map(int, lines["BackgroundNormal"].split(",")))
                for role, colour in lines.items():
                    if role.startswith("Foreground"):
                        much = contrast(tuple(map(int, colour.split(","))), behind)
                        self.assertGreaterEqual(much, WORDS, f"{role} in {name}'s {part}: only {much:.2f}")

    def test_terminal(self):
        """Every colour a program can write in, apart from black."""
        text = (OVERLAY / "share/konsole/Vatayana.colorscheme").read_text()
        colours = {name: tuple(map(int, colour.split(","))) for name, colour in re.findall(r"^\[(\w+)\]\nColor=([\d,]+)", text, re.M)}
        for name, colour in colours.items():
            if not name.startswith("Background") and name not in ("Color0", "Color0Faint"):
                much = contrast(colour, colours["Background"])
                self.assertGreaterEqual(much, WORDS, f"{name}: only {much:.2f}")


if __name__ == "__main__":
    unittest.main()
