"""Backup's page "Get files back": look through the copies day by day, find a file by its name, see its older versions, and
bring one back. libexec/vatayana/look-in-backup reads the drive in a program of its own, so the window never waits for it."""
import json
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

from PyQt6.QtCore import QAbstractTableModel, QDateTime, QFile, QLocale, QMimeDatabase, QModelIndex, QProcess, QSize, Qt, QTimer
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QListWidget, QListWidgetItem, QMessageBox, QScrollArea, QSizePolicy, QTreeView, QVBoxLayout

from vatayana_ui import _, Arrow, Bar, Box, Button, Choice, Entry, Line, Slider, heading, listed, much, page, quiet, row, start, words
from vatayana_world import clear

LOOK = "/usr/libexec/vatayana/look-in-backup"
OLD = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "vatayana-old-versions"


def day(seconds):
    return QLocale().toString(QDateTime.fromSecsSinceEpoch(int(seconds)), QLocale.FormatType.ShortFormat)


def when(save):
    """bup calls a copy after its time: 2026-12-25-183000."""
    return time.mktime(time.strptime(save[:17], "%Y-%m-%d-%H%M%S"))


def belongs(path):
    """Where a file from the copies belongs on this computer. The person may have had another name on an older one."""
    return Path(re.sub(r"^/home/[^/]+(?=/)", lambda _found: str(Path.home()), path))


def free_name(place, more):
    """The name with `more` before its ending, and a number if that's taken too."""
    stem, ending = (place.name, "") if place.is_dir() else os.path.splitext(place.name)
    if len(os.fsencode(ending)) > 40:
        stem, ending = place.name, ""
    for number in range(1, 1000):
        extra = f" ({more})" if number == 1 else f" ({more}, {number})"
        short = stem
        while len(os.fsencode(short + extra + ending)) > 255:
            short = short[:-1]
        if not os.path.lexists(place.with_name(short + extra + ending)):
            return place.with_name(short + extra + ending)
    raise FileExistsError(place)


class Files(QAbstractTableModel):
    """The lines of the list: (name, is it a folder, size, changed, path, from which day). Only what's seen gets an icon."""

    def __init__(self, parent):
        super().__init__(parent)
        self.lines, self.searching, self.icons, self.kinds = [], False, {}, QMimeDatabase()

    def show(self, lines, searching=False):
        self.beginResetModel()
        self.lines, self.searching = lines, searching
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.lines)

    def columnCount(self, _parent=QModelIndex()):
        return 3

    def headerData(self, section, way, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and way == Qt.Orientation.Horizontal:
            return (_("Name"), _("Folder") if self.searching else _("Size"), "" if self.searching else _("Changed"))[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        name, folder, size, changed, path, _save = self.lines[index.row()]
        column = index.column()
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            if column == 0:
                return name
            if self.searching:
                return str(belongs(path).parent).replace(str(Path.home()), "~", 1) if column == 1 else ""
            return ("" if folder else much(size)) if column == 1 else day(changed) if changed else ""
        if role == Qt.ItemDataRole.DecorationRole and column == 0:
            ending = "/" if folder else os.path.splitext(name)[1].lower()
            if ending not in self.icons:
                kind = "folder" if folder else self.kinds.mimeTypeForFile("x" + ending, QMimeDatabase.MatchMode.MatchExtension).iconName()
                self.icons[ending] = QIcon.fromTheme(kind, QIcon.fromTheme("text-x-generic"))
            return self.icons[ending]
        if role == Qt.ItemDataRole.SizeHintRole:
            return QSize(0, 26)
        if role == Qt.ItemDataRole.TextAlignmentRole and column == 1 and not self.searching:
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        return None

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        if self.searching:                              # the best ones come first
            return
        key = (lambda x: x[0].casefold(), lambda x: x[2], lambda x: x[3])[column]
        self.show(sorted(sorted(self.lines, key=key, reverse=order == Qt.SortOrder.DescendingOrder), key=lambda x: not x[1]))


class Copies:
    """The page. `leave` is called when the person goes back."""

    def __init__(self, window, place, leave):
        self.window, self.place, self.leave = window, place, leave
        self.saves, self.path, self.home, self.waiting, self.asked, self.job, self.chosen = [], "", "", {}, 0, None, None
        self.room = None                                # where a file is put before it goes to its place
        shutil.rmtree(OLD, ignore_errors=True)          # what someone looked at the last time
        self.search, self.days = Line(placeholderText=_("Search all days for a name"), clearButtonEnabled=True), Choice()
        self.search.setAccessibleName(_("Search all days for a name"))
        self.search.setMinimumWidth(150)
        self.days.setAccessibleName(_("Day"))
        self.days.setToolTip(_("Day"))
        self.days.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.up, self.where = Arrow(True), words("")
        self.up.setAccessibleName(_("Up"))
        self.up.setToolTip(_("Up"))
        self.up.setEnabled(False)
        self.model, self.tree = Files(window), QTreeView()
        self.tree.setModel(self.model)
        self.tree.setRootIsDecorated(False)
        self.tree.setUniformRowHeights(True)
        self.tree.setAllColumnsShowFocus(True)
        self.tree.setSortingEnabled(True)
        self.tree.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.tree.setMinimumHeight(190)
        self.tree.setAccessibleName(_("Files"))
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.about, self.facts, self.versions = heading("", 11), quiet(words("")), QListWidget()
        self.versions.setFrameShape(QListWidget.Shape.NoFrame)
        self.versions.setItemDelegate(Entry(self.versions))
        self.versions.setVerticalScrollBar(Slider())
        self.versions.setMouseTracking(True)
        self.versions.setAccessibleName(_("Versions"))
        self.versions.setMinimumHeight(106)            # three of them, also in a short window
        self.versions.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)       # it takes the room that's left
        self.versions.setSpacing(1)
        clear(self.versions)
        self.see, self.back, self.elsewhere = Button(_("Look at it")), Button(_("Bring it back"), main=True), Button(_("Put it elsewhere…"))
        self.state, self.bar, self.stop = words(""), Bar(), Button(_("Stop"))
        self.bar.setRange(0, 0)
        away = Button(_("Back"))
        away.setMinimumWidth(110)

        left, right, both, top = listed(self.tree), Box(), QHBoxLayout(), QHBoxLayout()
        column = QVBoxLayout(right)
        column.setContentsMargins(14, 10, 14, 11)
        column.setSpacing(2)
        for part in (self.about, self.facts, self.versions, self.see, self.back, self.elsewhere):
            column.addWidget(part, 1 if part is self.versions else 0)
        right.setFixedWidth(230)
        both.addWidget(left, 1)
        both.addWidget(right)
        top.addWidget(self.search, 1)
        top.addWidget(self.days)
        path = QHBoxLayout()
        path.addWidget(self.up)
        path.addWidget(self.where, 1)
        self.page = page(heading("Get files back"), top, path, both, self.state, self.bar, row(away, self.stop))
        inside = self.page.findChild(QScrollArea).widget().layout()
        inside.setStretchFactor(both, 1000)
        inside.setSpacing(6)
        for line in (top, path):                        # the lists need the room more
            line.setContentsMargins(0, 0, 0, 0)
        inside.parentWidget().below = 8

        self.soon = QTimer(self.page, interval=250, singleShot=True)        # while someone types, only the last word counts
        self.soon.timeout.connect(self.look)
        self.search.textChanged.connect(lambda: self.soon.start())
        self.days.currentIndexChanged.connect(lambda: self.search.clear() if self.search.text() else self.look())
        self.up.clicked.connect(self.go_up)
        QShortcut(QKeySequence(Qt.Key.Key_Backspace), self.tree, self.go_up, context=Qt.ShortcutContext.WidgetShortcut)
        self.tree.activated.connect(self.opened)
        self.tree.selectionModel().currentRowChanged.connect(lambda now, _before: self.choose(now))
        self.versions.currentRowChanged.connect(lambda _number: self.can())
        self.versions.itemActivated.connect(lambda _line: self.look_at())
        self.see.clicked.connect(self.look_at)
        self.back.clicked.connect(lambda: self.bring(belongs(self.chosen[4])))
        self.elsewhere.clicked.connect(self.bring_elsewhere)
        self.stop.clicked.connect(self.stop_it)
        away.clicked.connect(self.end)
        self.busy(False)
        self.choose(QModelIndex())

        self.reader = QProcess(window)
        self.reader.readyReadStandardOutput.connect(self.answers)
        self.reader.finished.connect(self.broken)
        self.reader.errorOccurred.connect(lambda what: what == QProcess.ProcessError.FailedToStart and self.broken())
        self.reader.start(LOOK, [str(place)])
        self.say(_("Looking…"))
        self.ask({"do": "saves"}, self.begin)
        self.search.setFocus()

    def say(self, text):
        self.state.setText(text)
        self.state.setVisible(bool(text))

    # Asking about the copies

    def ask(self, question, then):
        self.asked += 1
        self.waiting[question["do"]] = self.asked, then         # an older answer of the same kind comes too late
        self.reader.write(json.dumps({**question, "number": self.asked}).encode() + b"\n")

    def answers(self):
        while self.reader and self.reader.canReadLine():         # none any more: the page was left while an answer came
            answer = json.loads(bytes(self.reader.readLine()))
            number, then = self.waiting.get(answer["do"], (0, None))
            if number != answer["number"]:
                continue
            if "problem" in answer and answer["do"] != "sound":
                self.say(_("This part of the copies couldn't be read. Try another day."))
            else:
                then(answer)

    def broken(self, *_how):
        if self.reader:
            self.reader = None
            QMessageBox.warning(self.window, _("Backup"), _("The drive couldn't be opened. Unplug it, plug it in again and try once more."))
            self.end()

    def begin(self, answer):
        self.saves, self.path, self.home = answer["saves"], answer["home"], answer["home"]
        self.days.blockSignals(True)
        self.days.addItems([day(when(save)) for save in self.saves])
        self.days.blockSignals(False)
        if self.saves:
            self.look()
        else:
            self.say(_("There's nothing in this backup yet."))

    # The list

    def look(self):
        text = self.search.text().strip()
        self.say(_("Looking…"))
        self.up.setVisible(not text)
        if text:
            self.where.setText(_("Found in all days"))
            self.ask({"do": "find", "text": text}, self.show_found)
        elif self.saves:
            self.where.setText(self.path.removeprefix(os.path.dirname(self.home)).strip("/").replace("/", "  ›  ") or "/")
            self.up.setEnabled(self.path != self.home)
            self.ask({"do": "list", "save": self.saves[self.days.currentIndex()], "path": self.path}, self.show_folder)

    def show_folder(self, answer):
        if self.search.text().strip():
            return
        lines, header = answer["list"], self.tree.header()
        self.model.show([(name, folder, size, changed, f"{self.path}/{name}", answer["save"]) for name, folder, size, changed in lines or []])
        self.model.sort(max(0, header.sortIndicatorSection()), header.sortIndicatorOrder())
        self.widths()
        self.say(_("This folder wasn't there on that day.") if lines is None else _("This folder was empty.") if not lines else "")
        self.choose(QModelIndex())

    def show_found(self, answer):
        self.model.show([(path.rsplit("/", 1)[1], folder, 0, 0, path, save) for path, folder, save in answer["found"]], True)
        self.widths()
        count = answer["count"]
        self.say(_("Nothing with this name was found.") if not count else "" if count <= len(answer["found"]) else
                           _("Found: {count}. Type more letters to see the right one.").format(count=f"{count:n}"))
        self.choose(QModelIndex())
        if answer["found"]:
            self.tree.setCurrentIndex(self.model.index(0, 0))

    def widths(self):
        self.tree.setColumnWidth(1, 190 if self.model.searching else 78)
        self.tree.setColumnWidth(2, 156)
        self.tree.setColumnHidden(2, self.model.searching)

    def opened(self, index):
        _name, folder, _size, _changed, path, save = self.model.lines[index.row()]
        if not folder:
            self.look_at()
            return
        self.path = path
        if self.search.text():                          # from what was found into that folder
            self.days.blockSignals(True)
            self.days.setCurrentIndex(self.saves.index(save))
            self.days.blockSignals(False)
            self.search.blockSignals(True)
            self.search.clear()
            self.search.blockSignals(False)
        self.look()

    def go_up(self):
        if self.path != self.home and not self.search.text():
            self.path = os.path.dirname(self.path)
            self.look()

    # One file

    def choose(self, index):
        self.chosen = self.model.lines[index.row()] if index.isValid() else None
        self.versions.clear()
        self.about.setText(self.chosen[0] if self.chosen else _("Older versions"))
        self.facts.setText("" if self.chosen else _("Choose a file to see how it was on other days."))
        if self.chosen and self.chosen[1]:
            self.facts.setText(_("The whole folder, as it was: {day}").format(day=day(when(self.chosen[5]))))
        elif self.chosen:
            self.ask({"do": "versions", "path": self.chosen[4]}, self.show_versions)
        self.can()

    def show_versions(self, answer):
        if not self.chosen or answer["path"] != self.chosen[4]:
            return
        try:
            here = belongs(answer["path"]).stat()
            now = here.st_size, int(here.st_mtime)
        except OSError:
            now = None
        self.facts.setText(_("It isn't on this computer any more.") if now is None else _("Versions: {count}").format(count=len(answer["versions"])))
        wanted = 0
        for number, (last, first, size, changed) in enumerate(answer["versions"]):
            line = QListWidgetItem(f"{day(changed or when(first))}\n{much(size)}" + (", " + _("as it is now") if now == (size, int(changed)) else ""))
            line.setData(Qt.ItemDataRole.UserRole, (last, changed or when(first)))
            self.versions.addItem(line)
            if first <= self.chosen[5] <= last:         # the one from the day that's shown
                wanted = number
        self.versions.setCurrentRow(wanted)
        self.can()

    def can(self):
        ready = bool(self.chosen) and not self.job and (self.chosen[1] or self.versions.currentRow() >= 0)
        for button in (self.see, self.back, self.elsewhere):
            button.setEnabled(ready)
        self.see.setText(_("Open it") if self.chosen and self.chosen[1] else _("Look at it"))

    def version(self):
        """(from which copy, when it was changed)"""
        if self.chosen[1]:
            return self.chosen[5], when(self.chosen[5])
        return self.versions.currentItem().data(Qt.ItemDataRole.UserRole)

    # Bringing it back

    def busy(self, on):
        self.bar.setVisible(on)
        self.stop.setVisible(on)

    def fetch(self, into, then):
        """Takes the chosen version off the drive, into a new folder inside `into`. then() gets where it is."""
        save, _changed = self.version()
        path, self.room, self.stopped = self.chosen[4], Path(tempfile.mkdtemp(prefix=".vatayana-back-", dir=into)), False
        self.job = QProcess(self.window)

        def finished(code=1, *_how):
            job, self.job, room, self.room = self.job, None, self.room, None
            if job is None:
                return
            said, name = bytes(job.readAllStandardError()).decode(errors="replace") if job.isOpen() else "", path.rsplit("/", 1)[1]
            self.busy(False)
            self.can()
            self.say("")
            try:
                if code == 0 and os.path.lexists(room / name):
                    then(room / name)
                elif not self.stopped:
                    QMessageBox.warning(self.window, _("Backup"), _("There isn't enough room on this computer.") if "No space left" in said or "Errno 28" in said else
                                        _("It couldn't be brought back. Check that the drive is still plugged in, or try another version."))
            except OSError:
                QMessageBox.warning(self.window, _("Backup"), _("It couldn't be put there. Choose another place."))
            finally:
                self.remove(room)

        def begin(answer):
            """Somebody else may have had the drive: only what stays inside its own folder is brought back."""
            if answer.get("sound") and not self.stopped:
                self.job.start("bup", ["-d", str(self.place), "restore", "-C", str(self.room), f"/kup/{save}{path}"])
            else:
                finished()
        self.job.finished.connect(finished)
        self.job.errorOccurred.connect(lambda what: what == QProcess.ProcessError.FailedToStart and finished())
        self.busy(True)
        self.can()
        self.say(_("Bringing back “{name}”…").format(name=self.chosen[0]))
        self.ask({"do": "sound", "save": save, "path": path}, begin)

    @staticmethod
    def remove(folder):
        """A copied folder can be one that even its owner mustn't write in."""
        for here, _inside, _names in os.walk(folder):
            os.chmod(here, 0o700)
        shutil.rmtree(folder, ignore_errors=True)

    def stop_it(self):
        self.stopped = True
        if self.job:
            self.job.terminate()

    def look_at(self):
        """Opens an older version to read. What's changed in it there wouldn't come back, so it can't be written."""
        if not self.see.isEnabled():
            return
        if self.chosen[1]:
            self.opened(self.tree.currentIndex())
            return
        more = QLocale().toString(QDateTime.fromSecsSinceEpoch(int(self.version()[1])).date(), QLocale.FormatType.ShortFormat).replace("/", "-")

        def there(file):
            place = free_name(OLD / file.name, more)
            os.rename(file, place)
            if not place.is_symlink():          # it would make the file read-only that it leads to
                place.chmod(0o400)
            start("xdg-open", str(place))
        try:
            OLD.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.fetch(OLD, there)
        except OSError:                                 # such as a full disk
            QMessageBox.warning(self.window, _("Backup"), _("There isn't enough room on this computer."))

    def bring_elsewhere(self):
        folder = QFileDialog.getExistingDirectory(self.window, _("Where to?"), str(Path.home()))
        if folder:
            self.bring(Path(folder) / self.chosen[0])

    def bring(self, place):
        more = QLocale().toString(QDateTime.fromSecsSinceEpoch(int(self.version()[1])).date(), QLocale.FormatType.ShortFormat).replace("/", "-")
        replace = False
        if os.path.lexists(place):
            box = QMessageBox(QMessageBox.Icon.Question, _("Get files back"), _("“{name}” is still there. What should happen with it?").format(name=place.name),
                              parent=self.window)
            box.setInformativeText(_("If you replace it, the one that's there now goes to the Recycle Bin."))
            both = box.addButton(_("Keep both"), QMessageBox.ButtonRole.AcceptRole)
            other = box.addButton(_("Replace"), QMessageBox.ButtonRole.DestructiveRole)
            box.addButton(QMessageBox.StandardButton.Cancel)
            box.setDefaultButton(both)
            box.exec()
            if box.clickedButton() not in (both, other):
                return
            replace = box.clickedButton() is other
        try:
            place.parent.mkdir(parents=True, exist_ok=True)

            def there(file):
                if replace:
                    QFile.moveToTrash(str(place))
                # Also if it couldn't go to the Recycle Bin: then both stay.
                target = free_name(place, more) if os.path.lexists(place) else place
                os.rename(file, target)
                self.say(_("“{name}” is back in {folder}.").format(name=target.name, folder=str(target.parent).replace(str(Path.home()), "~", 1)))
                start("dolphin", "--select", str(target))
            self.fetch(place.parent, there)
        except OSError:
            QMessageBox.warning(self.window, _("Backup"), _("It couldn't be put there. Choose another place."))

    def close(self):
        """The window closes, or another page comes."""
        reader, self.reader = self.reader, None
        self.stop_it()
        for program in (reader, self.job):
            if program:
                if program is reader:
                    program.closeWriteChannel()
                    program.kill()
                program.waitForFinished(3000)
        if self.room:                                   # it hadn't begun yet
            self.remove(self.room)

    def end(self):
        self.close()
        self.leave()
