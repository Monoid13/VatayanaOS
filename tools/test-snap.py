"""Run with python3 tools/test-snap.py. The other windows shown after snapping one: when, which, where, and when they go again.
A small pretend KWin stands in for the real one. Needs PyQt6."""
import json
import os
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
sys.dont_write_bytecode = True
try:
    from PyQt6.QtCore import QEvent, QPointF, Qt, QUrl
    from PyQt6.QtGui import QGuiApplication, QMouseEvent
    from PyQt6.QtQml import QQmlComponent, QQmlEngine
    from PyQt6.QtQuick import QQuickWindow
except ImportError:
    QGuiApplication = None

OVERLAY = Path(__file__).resolve().parents[1] / "overlay"
SCRIPT = OVERLAY / "usr/share/kwin/scripts/vatayana-snap"
UI = SCRIPT / "contents/ui"

PRETEND = {
    "org/kde/kwin/qmldir": "module org.kde.kwin\nsingleton Workspace 3.0 Workspace.qml\nWindowThumbnail 3.0 WindowThumbnail.qml\nW 3.0 W.qml\nT 3.0 T.qml\n",
    "org/kde/kwin/WindowThumbnail.qml": "import QtQuick\nRectangle { property var client; color: 'steelblue' }",
    "org/kde/kwin/T.qml": """import QtQuick
QtObject { property var parent: null; property var tiles: []; property rect relativeGeometry; property rect absoluteGeometry
    function manage(w) { Workspace.put(w, this); return true; } }""",
    "org/kde/kwin/W.qml": """import QtQuick
QtObject {
    property string caption: "A window"; property string icon; property var tile: null; property var desktops: []; property var activities: []
    property bool onAllDesktops; property bool deleted; property bool minimized; property bool fullScreen; property bool maximized
    property bool normalWindow: true; property bool wantsInput: true; property bool skipTaskbar; property bool skipSwitcher
    property bool moveable: true; property bool resizeable: true; property bool move; property bool resize; property bool hidden
    property bool notification; property bool criticalNotification; property bool inputMethod; property bool dock; property rect frameGeometry
    signal requestedTileChanged(); signal interactiveMoveResizeStarted(); signal interactiveMoveResizeFinished(); signal closed()
}""",
    "org/kde/kwin/Workspace.qml": """pragma Singleton
import QtQuick
QtObject {
    id: workspace
    enum Area { PlacementArea, MovementArea, MaximizeArea }
    property var activeWindow: null; property var stackingOrder: []; property var currentDesktop: "one"; property string currentActivity
    property point cursorPos: Qt.point(700, 400); property bool overview; property var screens: []
    signal windowActivated(var w); signal virtualScreenGeometryChanged()
    signal windowAdded(var w); signal windowRemoved(var w)
    property var made: []           // so that nothing is thrown away while it's in use
    property Component window: Component { W {} }
    property Component tile: Component { T {} }
    function part(root, x, y, w, h) {
        const g = root.absoluteGeometry;
        const t = tile.createObject(null, { parent: root, relativeGeometry: Qt.rect(x, y, w, h),
            absoluteGeometry: Qt.rect(g.x + x * g.width, g.y + y * g.height, w * g.width, h * g.height) });
        root.tiles = root.tiles.concat([t]);
        made.push(t);
        return t;
    }
    function screen(x, y, w, h) {       // with a taskbar of 48
        const quick = tile.createObject(null, { absoluteGeometry: Qt.rect(x, y, w, h) });
        const own = tile.createObject(null, { absoluteGeometry: Qt.rect(x, y, w, h) });
        const s = { rect: Qt.rect(x, y, w, h), quick: quick, own: own };
        made.push(quick, own, s);
        s.left = part(quick, 0, 0, .5, 1); s.right = part(quick, .5, 0, .5, 1); s.top = part(quick, 0, 0, 1, .5); s.bottom = part(quick, 0, .5, 1, .5);
        s.tl = part(quick, 0, 0, .5, .5); s.tr = part(quick, .5, 0, .5, .5); s.bl = part(quick, 0, .5, .5, .5); s.br = part(quick, .5, .5, .5, .5);
        s.mine = part(own, 0, 0, .5, 1);
        screens = screens.concat([s]);
        return s;
    }
    function screenAt(p) { return screens.find(s => p.x >= s.rect.x && p.x < s.rect.x + s.rect.width && p.y >= s.rect.y && p.y < s.rect.y + s.rect.height) || null; }
    function rootTile(s, desktop) { return s.own; }
    function clientArea(which, s, desktop) { return Qt.rect(s.rect.x, s.rect.y, s.rect.width, s.rect.height - 48); }
    function isEffectActive(name) { return overview; }
    function open(more) {
        const w = window.createObject(null, Object.assign({ desktops: ["one"] }, more || {}));
        made.push(w);
        stackingOrder = stackingOrder.concat([w]);
        windowAdded(w);
        return w;
    }
    function shut(w) { w.deleted = true; w.closed(); stackingOrder = stackingOrder.filter(x => x !== w); windowRemoved(w); }
    function put(w, t) { if (w.tile === t) return; w.tile = t; w.requestedTileChanged(); }
    onActiveWindowChanged: windowActivated(activeWindow)
}""",
    "org/kde/kirigami/qmldir": "module org.kde.kirigami\nsingleton Units 1.0 Units.qml\nsingleton Theme 1.0 Theme.qml\nIcon 1.0 Icon.qml\n",
    "org/kde/kirigami/Units.qml": "pragma Singleton\nimport QtQuick\nQtObject { property int gridUnit: 18; property int largeSpacing: 8; property var iconSizes: ({ small: 16 }) }",
    "org/kde/kirigami/Theme.qml": "pragma Singleton\nimport QtQuick\nQtObject { property color backgroundColor: '#f3f3f3'; property color textColor: '#1b1b1b'; property color highlightColor: '#0067c0' }",
    "org/kde/kirigami/Icon.qml": "import QtQuick\nRectangle { property var source; color: 'grey' }",
}


def plugins(file):
    return dict(line.split("=") for line in (OVERLAY / file).read_text().split("[Plugins]")[1].split("\n[")[0].splitlines()
                if "=" in line and not line.startswith("#"))


class Files(unittest.TestCase):
    def test_kwin_finds_it(self):
        about = json.loads((SCRIPT / "metadata.json").read_text())
        self.assertEqual((about["KPackageStructure"], about["X-Plasma-API"], about["KPlugin"]["Id"]), ("KWin/Script", "declarativescript", SCRIPT.name))
        for language in ("de", "es", "fr", "zh_CN"):
            self.assertTrue(about["KPlugin"][f"Name[{language}]"] and about["KPlugin"][f"Description[{language}]"])

    def test_on_but_not_on_slower_computers(self):
        self.assertEqual(plugins("etc/xdg/kwinrc")["vatayana-snapEnabled"], "true")
        for kind in ("effects", "still"):
            self.assertEqual(plugins(f"usr/share/vatayana/lighter/{kind}/kwinrc")["vatayana-snapEnabled"], "false")

    def test_it_never_asks_for_the_keyboard(self):
        """KWin gives the whole keyboard to a popup, and a shortcut would take Esc away from every app."""
        text = re.sub(r"/\*.*?\*/|//[^\n]*", "", "\n".join(f.read_text() for f in UI.iterdir()), flags=re.S)
        flags = re.search(r"flags: (.*)", text)[1]
        self.assertIn("Qt.WindowDoesNotAcceptFocus", flags)
        self.assertIn("Qt.BypassWindowManagerHint", flags)
        for word in ("Qt.Popup", "Qt.Tool", "ShortcutHandler", "Shortcut {", "SceneEffect", "requestActivate"):
            self.assertNotIn(word, text)


@unittest.skipUnless(QGuiApplication, "needs PyQt6")
class Snapping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(["test"])
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        for name, text in PRETEND.items():
            file = Path(cls.folder.name, name)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text)

    def setUp(self):
        self.engine = QQmlEngine()
        self.warnings = []
        self.engine.setOutputWarningsToStandardError(False)
        self.engine.warnings.connect(lambda found: self.warnings.extend(x.toString() for x in found))
        self.engine.addImportPath(self.folder.name)
        self.engine.globalObject().setProperty("i18nd", self.engine.evaluate("(domain, text) => text"))
        way = QQmlComponent(self.engine)
        way.setData(b"import QtQml\nimport org.kde.kwin\nQtObject { property var kwin: Workspace }", QUrl())
        self.way = way.create()
        self.assertIsNotNone(self.way, way.errorString())
        self.engine.globalObject().setProperty("K", self.engine.newQObject(self.way).property("kwin"))
        self.component = QQmlComponent(self.engine, QUrl.fromLocalFile(str(UI / "main.qml")))
        self.script = self.component.create()
        self.assertIsNotNone(self.script, self.component.errorString())
        self.engine.globalObject().setProperty("S", self.engine.newQObject(self.script))
        self.js("""var s = K.screen(0, 0, 1920, 1080);
            var b = K.open({caption: "B"}), c = K.open({caption: "C"}), a = K.open({caption: "A"}); K.activeWindow = a;""")
        self.wait(0.05)

    def tearDown(self):
        self.script.deleteLater()
        self.wait(0.05)
        self.assertEqual(self.warnings, [])
        self.assertEqual(self.windows(), [])        # nothing is left that could take clicks

    def js(self, text):
        found = self.engine.evaluate(text)
        self.assertFalse(found.isError(), found.toString())
        return found.toVariant()

    def wait(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.app.processEvents()
            self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)     # Qt leaves these to its own loop
            time.sleep(0.005)

    def windows(self):
        return [w for w in self.app.allWindows() if isinstance(w, QQuickWindow) and w.isVisible()]

    def shown(self):
        """What's to choose from once it's there, or None"""
        self.wait(0.45)
        return self.now()

    def now(self):
        if not self.windows():
            return None
        return self.js("S.choice.map(w => w.caption)")

    def click(self, x, y):
        window = self.windows()[0]
        for kind, held in ((QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton), (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)):
            event = QMouseEvent(kind, QPointF(x, y), window.mapToGlobal(QPointF(x, y)), Qt.MouseButton.LeftButton, held, Qt.KeyboardModifier.NoModifier)
            self.app.sendEvent(window, event)
        self.wait(0.1)

    def test_the_free_half(self):
        self.js("K.put(a, s.left)")
        self.assertIsNone(self.now())                       # the snapped window comes first
        self.assertEqual(self.shown(), ["C", "B"])          # the last used first
        g = self.windows()[0].geometry()
        self.assertEqual((g.x(), g.y(), g.width(), g.height()), (960, 0, 960, 1032))
        self.js("K.put(a, s.right)")
        self.assertIsNone(self.now())
        self.assertEqual(self.shown(), ["C", "B"])
        self.assertEqual(self.windows()[0].x(), 0)
        self.js("K.put(a, null)")
        self.assertIsNone(self.shown())

    def test_a_click_puts_it_there(self):
        self.js("c.minimized = true; K.put(a, s.left)")
        self.shown()
        self.click(250, 500)
        self.assertTrue(self.js("c.tile === s.right && !c.minimized && K.activeWindow === c && a.tile === s.left"))
        self.assertIsNone(self.shown())                     # and doesn't ask again

    def test_a_click_beside_them_or_on_the_cross(self):
        for x, y in ((5, 1000), (940, 20)):
            self.js("K.put(a, null)")
            self.wait(0.3)
            self.js("K.put(a, s.left)")
            self.assertIsNotNone(self.shown())
            self.click(x, y)
            self.assertIsNone(self.shown())
            self.assertTrue(self.js("c.tile === null && b.tile === null && K.activeWindow === a"))

    def test_the_free_quarter(self):
        self.js("K.put(b, s.br); K.put(a, s.left)")
        self.assertEqual(self.shown(), ["C", "B"])
        g = self.windows()[0].geometry()
        self.assertEqual((g.x(), g.y(), g.width(), g.height()), (960, 0, 960, 540))
        self.js("K.put(a, s.tl)")                           # two quarters free that are no half
        self.assertIsNone(self.shown())
        self.js("K.put(a, s.top)")                          # one again, below on the left
        self.assertEqual(self.shown(), ["C", "B"])
        self.assertEqual((self.windows()[0].x(), self.windows()[0].y()), (0, 540))

    def test_the_other_half_is_taken(self):
        self.js("K.put(b, s.right); K.put(a, s.left)")
        self.assertIsNone(self.shown())
        self.js("K.put(a, null)")
        self.wait(0.3)
        self.js("b.minimized = true; K.put(a, s.left)")     # it isn't, when that window is minimised
        self.assertIsNotNone(self.shown())

    def test_which_windows(self):
        for change in ("minimized = false", "skipTaskbar = true", "wantsInput = false", "normalWindow = false", "fullScreen = true",
                       "resizeable = false", "desktops = ['two']", "activities = ['other']", "deleted = true"):
            with self.subTest(change):
                self.js(f"K.currentActivity = 'this'; var x = K.open({{caption: 'X'}}); x.{change};")
                self.wait(0.05)
                self.js("K.put(a, s.left)")
                self.assertEqual("X" in self.shown(), change == "minimized = false")
                self.js("K.shut(x); K.put(a, null)")
                self.wait(0.3)

    def test_no_dialogs(self):
        """QML can't have a pretend window with a property of this name, so this one is plain."""
        self.js((UI / "snap.js").read_text().replace(".pragma library", ""))
        window = "{normalWindow: true, wantsInput: true, moveable: true, resizeable: true, onAllDesktops: true, activities: [], transient: %s}"
        for dialog, found in (("true", 0), ("false", 1)):
            self.assertEqual(self.js(f"others([{window % dialog}], null, 'one', '').length"), found)

    def test_no_other_window(self):
        self.js("K.shut(b); c.desktops = ['two']; K.put(a, s.left)")
        self.assertIsNone(self.shown())
        self.js("K.put(a, null); c.onAllDesktops = true")
        self.wait(0.3)
        self.js("K.put(a, s.left)")
        self.assertEqual(self.shown(), ["C"])

    def test_by_itself(self):
        """Another desktop, another screen and minimising: KWin sends the same signal as for a snap, just before or after."""
        for before, after in (("K.put(a, s.left)", "K.currentDesktop = 'two'"), ("K.currentDesktop = 'one'", "K.put(a, s.right)"),
                              ("K.put(a, s.left)", "K.screens = K.screens.concat()"), ("K.virtualScreenGeometryChanged()", "K.put(a, s.right)"),
                              ("K.put(b, s.left)", "K.activeWindow = b")):
            with self.subTest(before + "; " + after):
                self.js(before + "; " + after)
                self.assertIsNone(self.shown())
        self.js("b.minimized = true; K.activeWindow = a")
        self.wait(0.3)
        self.js("b.minimized = false; K.activeWindow = b")
        self.assertIsNone(self.shown())

    def test_to_another_screen(self):
        self.js("var s2 = K.screen(1920, 0, 1280, 720); K.put(a, s.left)")
        self.wait(0.05)
        self.js("K.put(a, null)")
        self.wait(0.3)
        self.js("K.put(a, s.right)")
        self.assertIsNotNone(self.shown())
        self.js("K.put(a, s2.right)")                       # moved there as it was
        self.assertIsNone(self.shown())
        self.js("K.put(a, s2.left)")
        self.assertEqual(self.shown(), ["C", "B"])
        g = self.windows()[0].geometry()
        self.assertEqual((g.x(), g.y(), g.width(), g.height()), (2560, 0, 640, 672))

    def test_someones_own_tiles(self):
        self.js("K.put(a, s.mine)")
        self.assertIsNone(self.shown())

    def drag(self, end, cursor):
        self.js("a.move = true; a.interactiveMoveResizeStarted(); K.put(a, null)")
        self.wait(0.3)
        self.js(f"K.cursorPos = Qt.point({cursor}); a.move = false; {end}; a.interactiveMoveResizeFinished()")

    def test_dragging(self):
        self.drag("K.put(a, s.left)", "0, 500")
        self.assertIsNotNone(self.shown())
        self.drag("K.put(a, s.left)", "500, 500")           # Esc: back to where it was
        self.assertIsNone(self.shown())
        self.drag("K.put(a, s.left)", "3, 500")             # let go at the edge
        self.assertIsNotNone(self.shown())
        self.drag("0", "500, 500")
        self.assertIsNone(self.shown())

    def test_what_closes_it(self):
        for change in ("a.caption = '*A'", "K.shut(a)", "a.minimized = true", "K.activeWindow = b", "K.activeWindow = null", "K.currentDesktop = 'two'",
                       "K.virtualScreenGeometryChanged()", "K.open({notification: true})", "K.shut(b); K.shut(c)", "a.interactiveMoveResizeStarted()",
                       "a.fullScreen = true"):
            with self.subTest(change):
                self.tearDown()
                self.setUp()
                self.js("K.put(a, s.left)")
                self.assertIsNotNone(self.shown())
                self.js(change)
                self.assertIsNone(self.now())
                self.assertIsNone(self.shown())

    def test_one_of_them_is_closed(self):
        self.js("K.put(a, s.left)")
        self.shown()
        self.js("K.shut(c)")
        self.assertEqual(self.shown(), ["B"])

    def test_a_taskbar_that_hides_itself(self):
        """It would come out behind the previews."""
        self.js("var bar = K.open({dock: true, normalWindow: false}); K.put(a, s.left)")
        self.assertIsNotNone(self.shown())
        self.js("bar.hidden = true")
        self.assertIsNotNone(self.shown())
        self.js("bar.hidden = false")
        self.assertIsNone(self.shown())

    def test_nothing_piles_up(self):
        def all_windows():
            return len([w for w in self.app.allWindows() if isinstance(w, QQuickWindow)])
        before = all_windows()
        for _ in range(20):
            self.js("K.put(a, a.tile === s.left ? s.right : s.left)")
            self.wait(0.3)
        self.assertIsNotNone(self.now())
        self.js("K.put(a, null)")
        self.wait(0.3)
        self.assertEqual(all_windows(), before)

    def test_when_not(self):
        for change in ("K.overview = true", "a.fullScreen = true", "K.open({notification: true, frameGeometry: Qt.rect(1500, 800, 400, 200)})",
                       "K.open({inputMethod: true, frameGeometry: Qt.rect(0, 700, 1920, 380)})"):
            with self.subTest(change):
                self.tearDown()
                self.setUp()
                self.js(change + "; K.put(a, s.left)")
                self.assertIsNone(self.shown())
        self.tearDown()
        self.setUp()
        self.js("K.open({inputMethod: true, hidden: true, frameGeometry: Qt.rect(0, 700, 1920, 380)}); K.put(a, s.left)")
        self.assertIsNotNone(self.shown())

    def test_many_windows_on_a_small_screen(self):
        self.js("var t = K.screen(0, 2000, 960, 540); for (let i = 0; i < 30; i++) K.open({caption: 'W' + i}); K.activeWindow = a;")
        self.wait(0.05)
        self.js("K.put(b, t.br); K.put(a, t.left)")
        self.assertEqual(self.shown(), ["W%d" % i for i in range(29, 17, -1)])
        plan = self.windows()[0].property("plan").toVariant()
        self.assertGreaterEqual(plan["size"], 110)
        self.assertLessEqual(plan["columns"] * plan["width"], 480)
        self.assertLessEqual(-(-plan["count"] // plan["columns"]) * plan["height"], 270)

    def test_it_goes_by_itself(self):
        self.js("K.put(a, s.left)")
        self.assertIsNotNone(self.shown())
        self.wait(5)
        self.assertIsNotNone(self.now())
        self.wait(1.3)
        self.assertIsNone(self.now())
        self.assertFalse(self.js("S.choice.length > 0"))

    def test_a_script_switched_off_while_it_shows(self):
        self.js("K.put(a, s.left)")
        self.assertIsNotNone(self.shown())      # tearDown looks whether anything is left


if __name__ == "__main__":
    unittest.main()
