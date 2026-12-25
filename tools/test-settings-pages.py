#!/usr/bin/env python3
"""Vatayana's windows as pages inside Settings: what happens to work that isn't finished when someone leaves the page.

  python3 tools/test-settings-pages.py        needs python3-pyqt6 and the overlay's /usr/share/vatayana
"""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.dont_write_bytecode = True
sys.path.insert(0, "/usr/share/vatayana")
from PyQt6 import sip  # noqa: E402
from PyQt6.QtCore import QEventLoop, QProcess, QThread, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget  # noqa: E402

import vatayana_settings as pages  # noqa: E402

app = QApplication(["test"])


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class Slow(QThread):
    def run(self):
        self.msleep(700)


class Leaving(unittest.TestCase):
    def setUp(self):
        self.settings, self.place = QWidget(), QWidget()
        QVBoxLayout(self.settings).addWidget(self.place)
        self.page = QWidget()
        self.page.setWindowTitle("A page")
        QVBoxLayout(self.place).addWidget(self.page)
        self.address = sip.unwrapinstance(self.place)
        pages.there[self.address] = self.page, pages.Watch("test", self.address, self.place)
        self.settings.show()

    def tearDown(self):
        pages.there.clear()

    def leave(self):
        pages.leave("test", self.address)
        self.settings.deleteLater()
        wait(50)

    def test_idle(self):
        self.leave()
        self.assertTrue(sip.isdeleted(self.page))
        self.assertEqual(pages.there, {})

    def test_program_goes_on(self):
        self.page.job = QProcess(self.page)
        self.page.job.start("sleep", ["1.3"])
        self.page.job.waitForStarted()
        self.leave()
        self.assertTrue(self.page.isVisible() and self.page.isWindow())
        self.assertEqual(self.page.windowTitle(), "A page")
        self.page.close()                       # and closed as well: still finished
        self.assertEqual(self.page.job.state(), QProcess.ProcessState.Running)
        wait(2500)
        self.assertEqual((self.page.job.exitCode(), pages.there), (0, {}))

    def test_only_looking_something_up(self):
        self.page.job = Slow()
        self.page.job.start()
        self.leave()
        self.assertFalse(self.page.isVisible())         # no window jumps up for that
        wait(2200)
        self.assertTrue(self.page.job.isFinished())
        self.assertEqual(pages.there, {})

    def test_switched_off_while_working(self):
        self.page.setEnabled(False)
        self.leave()
        self.assertTrue(self.page.isVisible())
        self.page.setEnabled(True)
        wait(1500)
        self.assertEqual(len(pages.there["test"]), 1)   # the lock is gone, the window stays until it's closed

    def test_settings_closed(self):
        self.page.job = QProcess(self.page)
        self.page.job.start("sleep", ["1"])
        self.page.job.waitForStarted()
        self.settings.close()
        self.assertTrue(self.page.isWindow() and self.page.isVisible())
        self.page.job.waitForFinished()


if __name__ == "__main__":
    unittest.main()
