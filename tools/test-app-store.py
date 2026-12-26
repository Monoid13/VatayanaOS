"""Run with python3 tools/test-app-store.py. The App Store's first page: two stores, searching, no internet, and no recommendations."""
import importlib.machinery
import importlib.util
import json
import os
import re
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["LANGUAGE"] = "en"
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "overlay/usr/share/vatayana"))
from PyQt6.QtWidgets import QApplication, QPushButton  # noqa: E402

loader = importlib.machinery.SourceFileLoader("app_store", str(HERE / "overlay/usr/bin/vatayana-app-store"))
it = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(it)
app = QApplication.instance() or QApplication([])


class NoRecommendations(unittest.TestCase):
    def test_discover(self):
        """Without a list here, it would fetch KDE's."""
        about = (HERE / "overlay/usr/share/discover/featuredurlrc").read_text()
        file = re.search(r"^\[Software\]\nFeaturedListingURL=file://(/\S+)$", about, re.M)[1]
        self.assertEqual(json.loads((HERE / f"overlay{file}").read_text()), [])

    def test_the_start_menu(self):
        self.assertIn("[Plugins]\nkrunner_appstreamEnabled=false\n", (HERE / "overlay/etc/xdg/krunnerrc").read_text())


class Page(unittest.TestCase):
    def setUp(self):
        self.started, self.connected, self.chosen = [], True, None
        for name, stand_in in (("start", lambda *command: self.started.append(command)), ("online", lambda: self.connected),
                               ("setting", lambda _file, _group, _key, otherwise="": self.chosen or otherwise)):
            one = patch.object(it, name, stand_in)
            one.start()
            self.addCleanup(one.stop)

    def window(self, chosen=None):
        self.chosen = chosen
        window = it.Store()
        self.addCleanup(window.close)
        window.show()
        self.rest(window)
        return window

    def rest(self, window):
        end = time.monotonic() + 10
        while window.looking and time.monotonic() < end:
            app.processEvents()
            time.sleep(.01)
        self.assertFalse(window.looking)

    @staticmethod
    def buttons(window):
        return {x.accessibleName(): x for x in window.findChildren(QPushButton) if x.isVisible()}

    def test_choosing_a_store(self):
        window = self.window()
        self.assertEqual(list(self.buttons(window)), ["Open: Flatpak store", "Search: Snap store", "Open: Installed apps", "Open: Remove a built-in app"])
        for button in self.buttons(window).values():
            button.click()
        self.assertEqual(self.started, [(it.APP_STORE, "flathub"), (it.APP_STORE, "installed"), (it.APP_STORE, "built-in")])

    def test_searching(self):
        window = self.window()
        window.search.setText("  photo editor ")
        self.assertEqual(list(self.buttons(window)), ["Search: Flatpak store", "Search: Snap store", "Open: Installed apps", "Open: Remove a built-in app"])
        self.buttons(window)["Search: Snap store"].click()
        window.search.returnPressed.emit()
        self.assertEqual(self.started, [(it.APP_STORE, "snap", "photo editor"), (it.APP_STORE, "flathub", "photo editor")])
        window.search.setText(" ")
        self.assertIn("Open: Flatpak store", self.buttons(window))

    def test_snap_can_only_be_searched(self):
        window = self.window()
        self.assertFalse(window.how.isVisible())
        self.buttons(window)["Search: Snap store"].click()
        self.assertTrue(window.how.isVisible())
        window.search.returnPressed.emit()              # still nothing typed
        self.assertEqual(self.started, [])
        window.search.setText("x")
        self.assertFalse(window.how.isVisible())
        window.search.returnPressed.emit()
        self.assertEqual(self.started, [(it.APP_STORE, "snap", "x")])
        window = it.Store("snap")                       # from the right-click menu
        self.addCleanup(window.close)
        window.show()
        self.assertTrue(window.how.isVisible())

    def test_what_enter_opens(self):
        for chosen, opens, first in ((None, "flathub", "Open: Flatpak store"), ("flathub", "flathub", "Open: Flatpak store"), ("snap", "snap", "Open: Flatpak store"),
                                     ("both", "both", "Open: Both stores together"), ("something else", "flathub", "Open: Flatpak store")):
            window = self.window(chosen)
            window.search.setText("x")
            window.search.returnPressed.emit()
            self.assertEqual(self.started.pop(), (it.APP_STORE, opens, "x"), chosen)
            window.search.clear()
            self.assertEqual(list(self.buttons(window))[0], first)
            self.assertEqual(len(window.buttons), 3 if chosen == "both" else 2)

    def test_it_doesnt_wait(self):
        with patch.object(it, "online", lambda: time.sleep(.5)):
            before = time.monotonic()
            window = it.Store()
            self.addCleanup(window.close)
            window.look()               # still looking: not a second time
            self.assertTrue(window.looking)
            took = time.monotonic() - before
            self.rest(window)
            self.assertLess(took, time.monotonic() - before)

    def test_no_internet(self):
        self.connected = False
        window = self.window()
        self.assertTrue(window.offline.isVisible() and window.watch.isActive())
        self.connected = True
        window.look()
        self.rest(window)
        self.assertFalse(window.offline.isVisible() or window.watch.isActive())


if __name__ == "__main__":
    unittest.main()
