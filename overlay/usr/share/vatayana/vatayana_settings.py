"""Vatayana's own windows as pages inside KDE's Settings. tools/settings-pages/page.cpp calls enter and leave."""
import importlib.machinery
import importlib.util
import sys
import traceback

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QEventLoopLocker, QObject, QProcess, QThread, QTimer
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

WINDOWS = {"graphics": "Graphics", "languages": "Languages", "teach-key": "TeachKey", "encryption": "Encryption",
           "updates": "Updates", "sign-in": "SignIn", "backup": "Backup", "network": "Network"}
there = {}                                          # the windows inside Settings, and those that had to leave it
sys.path.insert(0, "/usr/share/vatayana")
from vatayana_ui import _  # noqa: E402

sys.excepthook = traceback.print_exception          # PyQt would otherwise end Settings after a mistake in a page


class Watch(QObject):
    """Notices when Settings itself is closed: a page that's still busy leaves it first."""

    def __init__(self, app, address, place):
        super().__init__(place)
        self.app, self.address, self.top = app, address, None
        place.installEventFilter(self)

    def eventFilter(self, seen, event):
        if event.type() == QEvent.Type.Show and self.top is None:
            self.top = seen.window()
            self.top.installEventFilter(self)
        elif event.type() == QEvent.Type.Close and seen is self.top:
            leave(self.app, self.address)
        return False


def enter(app, address):
    place = sip.wrapinstance(address, QWidget)
    column = QVBoxLayout(place)
    column.setContentsMargins(0, 0, 0, 0)
    try:
        loader = importlib.machinery.SourceFileLoader("vatayana_" + app.replace("-", "_"), "/usr/bin/vatayana-" + app)
        module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
        loader.exec_module(module)
        window = getattr(module, WINDOWS[app])()
    except Exception:
        traceback.print_exc()
        window = QLabel(_("Couldn't show this page. Open {app} from the Start menu instead.").format(app="vatayana-" + app))
        window.setWordWrap(True)
    column.addWidget(window)
    there[address] = window, Watch(app, address, place)


def leave(app, address):
    window = there.pop(address, (None,))[0]
    if window is None or sip.isdeleted(window):
        return
    if hasattr(window, "heard"):                    # Teach a key only listens: nothing would be lost
        window.stop()
    if not busy(window):
        window.close()
        return
    # It goes on outside, also if Settings is closed: in a window of its own, unless it was only looking something up.
    title = window.windowTitle()
    window.setParent(None)
    window.setWindowTitle(title)
    if not isinstance(getattr(window, "job", None), QThread):
        window.show()
    stay, clock = QEventLoopLocker(), QTimer()
    there[app] = window, stay, clock
    clock.timeout.connect(lambda: done(app))
    clock.start(1000)


def busy(window):
    job = getattr(window, "job", None)
    if isinstance(job, QThread):
        return job.isRunning()
    if isinstance(job, QProcess):
        return job.state() != QProcess.ProcessState.NotRunning
    return job is not None or not window.isEnabled()


def done(app):
    window, *_rest = there[app]
    if not busy(window):
        there.pop(app)[2].stop()
        if window.isVisible():
            there[app] = window,                    # without the lock, Settings may end again
