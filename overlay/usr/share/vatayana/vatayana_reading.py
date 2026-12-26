"""What Copy Text knows about a page: columns, tables, codes and links, and the window to change what was read."""
import ctypes
import html
import re
import statistics

CHINESE = "\u3000-\u303f\u3400-\u9fff\uf900-\ufaff\uff00-\uffef"

THING, NUMBER = ctypes.c_void_p, ctypes.c_int
ZXING = {"ImageView_new": (THING, [THING] + [NUMBER] * 5), "ReadBarcodes": (THING, [THING] * 2), "Barcodes_size": (NUMBER, [THING]),
         "Barcodes_at": (THING, [THING, NUMBER]), "Barcode_text": (THING, [THING]), "Barcodes_delete": (None, [THING]),
         "ImageView_delete": (None, [THING]), "free": (None, [THING])}


def tidy(text):
    """The reader puts a space between Chinese signs, where nobody writes one."""
    return re.sub(rf"(?<=[{CHINESE}]) (?=[{CHINESE}])", "", text)


def words_of(told):
    """The lines of words in what the reader told: [[(left, right, top, bottom, word), …], …]."""
    lines = {}
    for line in told.splitlines():
        part = line.split("\t")
        if len(part) == 12 and part[0] == "5" and part[11].strip() and not re.fullmatch(r"[|│¦\[\]_—–=-]+", part[11].strip()):       # not the lines of a table
            left, top, width, height = map(int, part[6:10])
            lines.setdefault(tuple(map(int, part[1:5])), []).append((left, left + width, top, top + height, part[11].strip()))
    return [sorted(line) for line in sorted(lines.values(), key=lambda x: min(word[2] for word in x))]


def pieces(line, letter, cuts=()):
    """The words of a line that belong together: between them is no more than a space, and no drawn line."""
    found = [[line[0]]]
    for before, word in zip(line, line[1:]):
        if word[0] - before[1] < letter * .9 and not any(before[1] <= cut <= word[0] for cut in cuts):
            found[-1].append(word)
        else:
            found.append([word])
    return found


def height(lines):
    return statistics.median(word[3] - word[2] for line in lines for word in line)


def gaps(lines):
    """Where nothing stands from top to bottom, wide enough to be more than a space: the places between columns.
    A heading or two may go across them at the top, and a line at the bottom."""
    for top, bottom in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (2, 1)):
        some = lines[top:len(lines) - bottom]
        if len(some) >= (2 if not top + bottom else 3) and (found := free(some, height(lines))):
            return found
    return []


def free(lines, letter):
    those = [(piece[0][0], max(word[1] for word in piece)) for line in lines for piece in pieces(line, letter)]
    found, end = [], None
    for start, stop in sorted(those):
        if end is not None and start - end >= letter * 1.1:
            found.append((start + end) // 2)
        end = max(end or 0, stop)
    # Something has to stand on both sides, more than once.
    return [x for x in found if sum(line[0][1] <= x <= line[-1][0] for line in lines) >= max(2, len(lines) // 3)]


def rules(picture):
    """Takes the drawn lines of a table out of a grey picture, which the reader would take for letters.
    Gives back where they were: ([from left to right], [from top to bottom])."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QPainter
    found = []
    for upright in (True, False):
        long, parts = (picture.width() if upright else picture.height()), 12
        size = (long, parts) if upright else (parts, long)
        small = picture.scaled(*size, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)       # each point is what a stretch of the line looks like
        lines, started = [], None
        many = [[small.pixelColor(at, part).value() if upright else small.pixelColor(part, at).value() for part in range(parts)] for at in range(long)]
        for at in range(3, long - 3):
            # A line is as dark, or as bright, nearly all the way, and what's beside it isn't.
            alike = [abs(many[at][part] - many[at - 3][part]) > 18 and abs(many[at][part] - many[at + 3][part]) > 18 for part in range(parts)]
            middle = statistics.median(many[at])
            if sum(alike) >= parts - 2 and sum(abs(x - middle) < 25 for x in many[at]) >= parts - 3:
                started = at if started is None else started
            elif started is not None:
                if at - started <= 4:
                    lines.append((started, at - 1))
                started = None
        found.append(lines)
    for upright, lines in zip((True, False), found):
        for start, end in lines:
            ground = sorted(picture.pixelColor(x, y).value() for x, y in ((start - 3, at) if upright else (at, start - 3) for at in range(0, picture.height() if upright else picture.width(), 5)))
            paint = QPainter(picture)
            value = ground[len(ground) // 2]
            where = (start - 1, 0, end - start + 3, picture.height()) if upright else (0, start - 1, picture.width(), end - start + 3)
            paint.fillRect(*where, QColor(value, value, value))
            paint.end()
    return tuple([(start + end) / 2 for start, end in lines] for lines in found)


def boxed(lines, across, down):
    """The rows of a table with drawn lines. Several lines of text in one box belong together. One line alone can also be
    the edge of a window or of a list."""
    if len(across) < 2 and len(down) < 2:
        return []
    left, right = min(line[0][0] for line in lines), max(line[-1][1] for line in lines)
    cuts = [x for x in across if left < x < right]
    rows, boxes = [], []
    for line, row in zip(lines, cells(lines, cuts, True)):
        box = sum(line[0][2] + line[0][3] > 2 * y for y in down)
        if len(down) > 2 and boxes and boxes[-1] == box:
            rows[-1] = [" ".join(x for x in both if x) for both in zip(rows[-1], row)]
        else:
            rows.append(row)
            boxes.append(box)
    return rows if cuts and len(rows) > 1 else []


def spaced(lines):
    """Program code and other text whose letters are all equally wide keeps its spaces and empty lines. Nothing if it isn't."""
    wide = [(word[1] - word[0]) / len(word[4]) for line in lines for word in line if len(word[4]) > 2]
    if len(wide) < 4 or len(lines) < 2:
        return ""
    one = statistics.median(wide)
    if sum(abs(x - one) < .09 * one for x in wide) < .8 * len(wide):
        return ""
    left, high = min(line[0][0] for line in lines), [max(word[3] for word in line) for line in lines]
    apart = statistics.median(b - a for a, b in zip(high, high[1:]))
    said = []
    for number, line in enumerate(lines):
        if number and high[number] - high[number - 1] > 1.6 * apart:
            said.append("")
        text = ""
        for word in line:
            space = round((word[0] - left) / one) - len(text)
            text += (" " * space if not text or space > 2 else " ") + word[4]
        said.append(text)
    return "\n".join(said)


def cells(lines, cuts, drawn=False):
    rows = []
    for line in lines:
        row = [[] for _cut in range(len(cuts) + 1)]
        for piece in pieces(line, height(lines), cuts if drawn else ()):
            row[sum(piece[0][0] >= cut for cut in cuts)] += [word[4] for word in piece]
        rows.append([tidy(" ".join(cell)) for cell in row])
    return rows


def is_prose(rows):
    """Are these columns of running text, as in a newspaper, and not a table?"""
    full = [len(re.findall(rf"[{CHINESE}]|[^\s{CHINESE}]+", cell)) for row in rows for cell in row if cell]
    return len(rows) >= 4 and statistics.median(full) >= 3 and statistics.mean(full) >= 3.2 and sum(full) >= 9 * len(rows[0])


def sure(told):
    """Did the reader know nearly all the words? Columns whose lines aren't level confuse it."""
    known = [float(part[10]) for part in (line.split("\t") for line in told.splitlines()) if len(part) == 12 and part[0] == "5" and part[11].strip()]
    return bool(known) and sum(x > 60 for x in known) > .93 * len(known)


def column(lines, number, cuts):
    """The text of one column out of lines that go through all of them."""
    those = [[word for word in line if sum((word[0] + word[1]) / 2 > cut for cut in cuts) == number] for line in lines]
    those = [line for line in those if line]
    apart = statistics.median([b[0][3] - a[0][3] for a, b in zip(those, those[1:])] or [0])
    said = ""
    for before, line in zip([None, *those], those):
        said += ("" if before is None else "\n\n" if line[0][3] - before[0][3] > 1.6 * apart else "\n") + " ".join(word[4] for word in line)
    return tidy(said)


def band(lines, cuts):
    """The first and the last line that keep to the columns. What's before or after, such as a heading, goes across."""
    keep = [number for number, line in enumerate(lines) if len(line) > 1 and not any(word[0] < cut < word[1] for word in line for cut in cuts)
            and not any(a[1] <= cut <= b[0] and b[0] - a[1] < (a[3] - a[2]) for a, b in zip(line, line[1:]) for cut in cuts)]
    return (keep[0], keep[-1]) if keep else (0, len(lines) - 1)


def joined(text):
    """Without the ends of the lines, but with those of paragraphs."""
    parts = []
    for part in re.split(r"\n\s*\n", text):
        part = re.sub(r"(?<=[^\W\d_])[-‐]\n\s*(?=[a-zß-ÿ])", "", part.strip())
        parts.append(re.sub(rf"(?<=[{CHINESE}])\n\s*(?=[{CHINESE}])", "", part))
    return "\n\n".join(re.sub(r"\s*\n\s*", " ", part) for part in parts if part)


def links(text):
    return [x.rstrip(".,;:!?)]}>\"'”»") for x in re.findall(r"\bhttps?://[^\s<>\"]+", text)]


def said_first(text, link=""):
    """What fits in the message. A link that can be opened from there is shown itself: long words before it would hide where it leads."""
    for one in (text, link):
        said = (one if len(one) < 90 else one[:90] + "…").replace("\n", " ")
        if link[:60] in said:
            break
    return said


def as_table(rows):
    """The table for apps that know more than text."""
    return "<table>" + "".join("<tr>" + "".join(f"<td>{html.escape(cell)}</td>" for cell in row) + "</tr>" for row in rows) + "</table>"


def as_lines(rows):
    return "\n".join("\t".join(cell.replace("\t", " ") for cell in row) for row in rows)


def codes(picture):
    """What the QR codes and barcodes in a grey picture say."""
    try:
        tool = ctypes.CDLL("libZXing.so.3")
        for name, (answer, wants) in ZXING.items():
            use = getattr(tool, "ZXing_" + name)
            use.restype, use.argtypes = answer, wants
    except (OSError, AttributeError):
        return []
    bits = picture.constBits()
    bits.setsize(picture.sizeInBytes())
    data = bytes(bits)
    view = tool.ZXing_ImageView_new(data, picture.width(), picture.height(), 0x01000000, picture.bytesPerLine(), 1)
    if not view:
        return []
    said = []
    found = tool.ZXing_ReadBarcodes(view, None)
    if found:
        for number in range(tool.ZXing_Barcodes_size(found)):
            place = tool.ZXing_Barcode_text(tool.ZXing_Barcodes_at(found, number))
            if place:
                said.append(ctypes.string_at(place).decode(errors="replace"))
                tool.ZXing_free(place)
        tool.ZXing_Barcodes_delete(found)
    tool.ZXing_ImageView_delete(view)
    return said


def show_window(picture, text, rows):
    """The picture above and the text below, to put right what was read wrongly before it's copied."""
    from PyQt6.QtCore import QMimeData, Qt
    from PyQt6.QtGui import QIcon, QPixmap
    from PyQt6.QtWidgets import QApplication, QButtonGroup, QLabel, QPlainTextEdit, QScrollArea, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

    from vatayana_ui import _, Box, Button, Radio, heading, listed, page, row, show, start
    app = QApplication.instance() or QApplication(["vatayana-copy-text"])
    app.setApplicationName(_("Copy Text"))
    app.setDesktopFileName("vatayana-copy-text")
    app.setWindowIcon(QIcon.fromTheme("vatayana-copy-text"))
    window = QWidget()
    window.setWindowTitle(_("Copy Text"))
    window.setMinimumWidth(560)
    window.resize(720, 680)
    seen, small = QLabel(), QPixmap(picture)
    small = small.scaled(min(640, small.width()), min(190, small.height()), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    seen.setPixmap(small)
    seen.setAccessibleName(_("The picture"))
    seen.setAlignment(Qt.AlignmentFlag.AlignCenter)
    shown = Box()
    QVBoxLayout(shown).addWidget(seen)
    ways, kind = [Radio(_("As on the screen")), Radio(_("Without line breaks")), Radio(_("As a table"))], QButtonGroup(window)
    for number, way in enumerate(ways):
        kind.addButton(way, number)
    ways[2].setVisible(bool(rows))
    edit, table, stack = QPlainTextEdit(), QTableWidget(len(rows), len(rows[0]) if rows else 0), QStackedWidget()
    edit.setAccessibleName(_("Text"))
    table.setAccessibleName(_("As a table"))
    table.horizontalHeader().hide()
    table.verticalHeader().hide()
    for y, line in enumerate(rows):
        for x, cell in enumerate(line):
            table.setItem(y, x, QTableWidgetItem(cell))
    table.resizeColumnsToContents()
    stack.addWidget(listed(edit))
    stack.addWidget(listed(table))
    stack.setMinimumHeight(220)
    copy, away, link = Button(_("Copy"), main=True), Button(_("Close")), Button(_("Open link"))
    now = {"way": 2 if rows else 0, "text": text}

    def change(way):
        if now["way"] == 0:                         # what was put right stays
            now["text"] = edit.toPlainText()
        now["way"] = way
        edit.setPlainText(joined(now["text"]) if way == 1 else now["text"])
        stack.setCurrentIndex(way == 2)

    def look():
        copy.setText(_("Copy"))
        found = links(edit.toPlainText())
        link.setVisible(bool(found))
        link.setToolTip(found[0] if found else "")

    def take():
        data = QMimeData()
        if now["way"] == 2:
            those = [[table.item(y, x).text() if table.item(y, x) else "" for x in range(table.columnCount())] for y in range(table.rowCount())]
            data.setText(as_lines(those))
            data.setHtml(as_table(those))
        else:
            data.setText(edit.toPlainText())
        app.clipboard().setMimeData(data)
        copy.setText(_("Copied"))
    edit.setPlainText(text)
    edit.textChanged.connect(look)
    table.itemChanged.connect(lambda _item: copy.setText(_("Copy")))
    kind.idClicked.connect(change)
    ways[now["way"]].setChecked(True)
    stack.setCurrentIndex(bool(rows))
    copy.clicked.connect(take)
    away.clicked.connect(window.close)
    link.clicked.connect(lambda: start("xdg-open", link.toolTip()))
    look()
    whole = QVBoxLayout(window)
    whole.setContentsMargins(0, 0, 0, 0)
    whole.addWidget(page(heading("Copy Text"), shown, row(*ways), stack, row(copy, link, away)))
    whole.itemAt(0).widget().findChild(QScrollArea).widget().layout().setStretchFactor(stack, 1000)     # the words take all the room there is
    window.parts = {"copy": copy, "link": link, "edit": edit, "table": table, "ways": ways}
    show(window, "copy-text")
    return window
