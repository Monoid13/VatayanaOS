"""Offscreen checks for the disposable desktop in test-docker.sh."""
import os
import runpy
import sys
from unittest.mock import patch

from PyQt6.QtCore import QCoreApplication, QEvent, Qt
from PyQt6.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit, QListWidget, QWidget

sys.path.insert(0, "/usr/share/vatayana")
import vatayana_ui as ui

app = QApplication([])
language = os.environ["LANGUAGE"]
if language != "en":
    assert ui.translation.info()["language"] == language
print(language, ui._("Updates"))

for suffix, cls in [("welcome", "Welcome"), ("app-store", "Store"), ("manual", "Manual"), ("local-office", "Window"),
                    ("sign-in", "SignIn"), ("onedrive", "OneDrive"), ("network", "Network"), ("languages", "Languages"), ("updates", "Updates"),
                    ("encryption", "Encryption"), ("backup", "Backup"), ("from-windows", "FromWindows"), ("calculator", "Calculator"), ("notes", "Notes"), ("teach-key", "TeachKey"), ("graphics", "Graphics")]:
    module = runpy.run_path("/usr/bin/vatayana-" + suffix)
    if suffix == "network":
        # The desktop can be translated, but the states we parse must stay in English.
        with patch("subprocess.run") as command:
            module["ask"]("nmcli", "networking")
            assert command.call_args.kwargs["env"]["LC_ALL"] == "C"
        module["diagnose"].__globals__["ask"] = lambda *args: "disabled"
    window = module[cls]()
    window.show()
    app.processEvents()
    assert not window.grab().isNull()
    if suffix == "welcome":
        assert set(window.unmade) == set(range(1, 7))           # the others wait until they're looked at
        elsewhere = module[cls]("safety")                       # the first page hasn't been made here
        elsewhere.show()
        QCoreApplication.sendEvent(elsewhere, QEvent(QEvent.Type.WindowActivate))
        assert elsewhere.pages.currentIndex() == 5 and 0 in elsewhere.unmade
        elsewhere.close()
        for name in window.PAGES:
            window.go(name)()
            app.processEvents()
            assert window.pages.currentIndex() == window.PAGES.index(name)
            assert not window.grab().isNull()
        assert not window.unmade and window.pages.count() == 7
        # The first steps get their ticks, and only then.
        table = module["Welcome"].tick_steps.__globals__
        done = {"FirstSteps": set()}
        table["setting"] = lambda file, group, key, *default: "true" if key in done.get(group, ()) else ""
        for connected, steps in ((False, set()), (True, {"languages"})):
            table["online"], done["FirstSteps"] = (lambda answer=connected: answer), steps
            window.tick_steps()
            assert window.ticked == steps | ({"online"} if connected else set()) and window.steps.count() == 4 + table["can_run_windows"]()
            ticks = sum(label.text().startswith("✓") for i in range(window.steps.count()) for label in window.steps.itemAt(i).widget().findChildren(QLabel))
            assert ticks == len(window.ticked)
    if suffix == "manual":
        assert window.contents.count() > 5
        for index in range(window.contents.count()):
            window.contents.setCurrentRow(index)
        window.search.setText("Windows")
    if suffix == "updates":
        if window.waiting is None:      # reading both package lists can take a while during a build
            assert window.count.waitForFinished(120000), window.count.errorString()
        app.processEvents()
        assert window.waiting is not None and window.waiting >= 0
    if suffix == "languages":
        assert window.person.table["ja"].engine == "mozc"
        window.show_search()
        search, results = window.findChildren(QLineEdit)[-1], window.findChildren(QListWidget)[-1]
        for text, code in (("japanese", "ja"), ("日本", "ja"), ("pinyin", "zh_CN"), ("espan", "es"), ("french can", "fr_CA"),
                           ("tagalog", "fil"), ("sucheng", "zh_HK"), ("common", None)):
            search.setText(text)
            assert (results.currentItem() and results.currentItem().data(Qt.ItemDataRole.UserRole)) == code, text
        search.setText("")
        order = [results.item(i).data(Qt.ItemDataRole.UserRole) for i in range(results.count())]
        assert order[0] is None and order[1:].index(None) > 20 and {x for x in order if x} == set(window.person.table)
        window.show_choice("zh_TW")
        box = window.findChildren(QComboBox)[-1]
        assert [box.itemData(i) for i in range(box.count())] == ["chewing", "cangjie3", "pinyin"]
        box.setCurrentIndex(1)
        assert window.typing_part(window.person.table["zh_TW"]) == "typing:cangjie3"
        window.show_choice("ja")
        assert {"typing", "words"} <= set(window.boxes) and window.boxes["typing"].isChecked()
        assert not window.desktop_box.isChecked()
        assert not window.grab().isNull()
    if suffix == "calculator":
        for mode in window.titles:
            window.go(mode)
            app.processEvents()
            assert window.page is window.pages[mode] and not window.grab().isNull()
    if suffix == "teach-key":
        titles = set()
        for kind in ("none", "fn", "function", "windows", "ordinary", "power", "driver", "unknown", "special"):
            window.show_result({"kind": kind, "code": 148 * (kind == "special"), "with": [], "can": True, "keyboard": "event1-0", "scan": "d6"})
            app.processEvents()
            assert not window.grab().isNull()
            titles.add(next(label.text() for label in window.pages.currentWidget().findChildren(QLabel) if label.text()))
        assert len(titles) == 6                         # four kinds of keys simply work
        assert window.list.count() == 17                 # no aeroplane mode: there's no such keyboard here
        window.show_result({"kind": "unknown", "code": 0, "with": [], "can": False})
        assert not window.pages.currentWidget().findChildren(QListWidget)       # nothing to choose if it can't be done
        window.show_first()
    if suffix == "network":
        assert window.job.wait(5000)
        app.processEvents()
        for works in (True, "sign-in", False):          # only a sign-in page gets its button
            window.show_result(((works, "ok", ""), []))
            assert window.sign_in.isVisible() == (works == "sign-in")
    if suffix in ("onedrive", "network", "local-office"):
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)         # what's left from above doesn't count
        start = len(window.findChildren(QWidget))
        for _ in range(12):
            if suffix == "onedrive":
                window.refresh()
            elif suffix == "network":
                window.show_result(((True, "ok", ""), []))
            else:
                window.show_page(window.first_page())
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        assert len(window.findChildren(QWidget)) == start, suffix
    window.close()
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    print("Rendered", suffix)
