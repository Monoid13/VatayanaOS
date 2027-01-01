"""Turns a note into a picture, or into an Excel file (.xls)."""
import re

from PyQt6.QtCore import QBuffer, QIODevice, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen

from vatayana_notes import HIGH, LETTERS, MANY, SOME, WIDE, bare
from vatayana_sheet import ACROSS, HINTS, UPON
from vatayana_written import Written

MOST_PIXELS, LONGEST_SIDE = 160_000_000, 30000
DIGIT = 8                           # how wide a 0 is in Calibri 12, in pixels: Excel measures columns with it
HIGHEST = 540                       # Excel's rows get no higher: 409 points


def sizes(note, picture):
    """Every cell as it's drawn on paper, and how wide and high the columns and rows are."""
    rows, columns = note.used()
    wide = [note.wide.get(column, WIDE) for column in range(columns)]
    high = [note.high.get(row, HIGH) for row in range(rows)]
    drawn = {}
    for spot, cell in note.cells.items():
        if cell.row:
            result = note.results.get(spot)
            side = cell.side or ("right" if note.value(spot) is not None else "centre" if isinstance(result, str) else "")
            drawn[spot] = Written(note.seen(spot), cell.size, cell.bold, side, max(8, wide[spot[1]] - 2 * ACROSS), picture, boxes=False, writing=False)
            high[spot[0]] = max(high[spot[0]], round(drawn[spot].high) + 2 * UPON + 1)
    return drawn, wide, high


def as_picture(note, picture, sharp=2.0):
    """Black on white, with fine lines between the cells. Nothing if the note is empty."""
    drawn, wide, high = sizes(note, picture)
    if not drawn:
        return None
    across, down, edge = sum(wide) + 1, sum(high) + 1, 12
    whole = across + 2 * edge, down + 2 * edge
    sharp = min(sharp, LONGEST_SIDE / max(whole), (MOST_PIXELS / (whole[0] * whole[1])) ** .5)
    out = QImage(max(1, round(whole[0] * sharp)), max(1, round(whole[1] * sharp)), QImage.Format.Format_RGB32)
    if out.isNull():
        return None
    out.fill(Qt.GlobalColor.white)
    p = QPainter(out)
    p.setRenderHints(HINTS)
    p.scale(sharp, sharp)
    p.translate(edge, edge)
    lefts, tops = [sum(wide[:i]) for i in range(len(wide) + 1)], [0]
    for one in high:
        tops.append(tops[-1] + one)
    p.setPen(QPen(QColor("#d3dae6"), 1))
    for x in lefts:
        p.drawLine(x, 0, x, down - 1)
    for y in tops:
        p.drawLine(0, y, across - 1, y)
    for (row, column), cell in drawn.items():
        p.save()
        p.setClipRect(lefts[column], tops[row], wide[column] + 1, high[row] + 1)
        p.setPen(QColor("black"))
        cell.draw(p, lefts[column] + ACROSS, tops[row] + UPON)
        p.restore()
    p.end()
    return out


def bitmap(cell, sharp=2.0):
    """A cell with a formula or a picture in it, as a picture for Excel."""
    wide, high = max(1, round(cell.wide) + 2), max(1, round(cell.high) + 2)
    sharp = min(sharp, HIGHEST / high * sharp, 4000 / max(wide, high))
    out = QImage(max(1, round(wide * sharp)), max(1, round(high * sharp)), QImage.Format.Format_RGB888)
    out.fill(Qt.GlobalColor.white)
    p = QPainter(out)
    p.setRenderHints(HINTS)
    p.scale(sharp, sharp)
    p.setPen(QColor("black"))
    cell.room = wide - 2
    cell.draw(p, 1, 1)
    p.end()
    room = QBuffer()
    room.open(QIODevice.OpenModeFlag.WriteOnly)
    out.save(room, "BMP")
    return bytes(room.data()), out.width(), out.height(), wide * min(1, HIGHEST / high), high * min(1, HIGHEST / high)


def for_excel(text, point):
    """A sum as xlwt wants it: English names, a point in numbers and commas between parts."""
    text = text[1:].translate(str.maketrans("×÷−", "*/-"))
    text = re.sub(r"\s+", "", text)
    if point == ",":
        # A number begins the sum or follows an operator, a bracket or a semicolon.
        text = re.sub(r"(^|[(;+*/^-])(\d*),", r"\1\2.", text)
    text = text.replace(";", ",")
    return re.sub(rf"\b({'|'.join(sorted({*MANY, *SOME}, key=len, reverse=True))})\(", lambda found: found[0].upper(), text, flags=re.I)


def digits(text, point):
    """How Excel is to show a number, so that 2.50 keeps its zero and an ISBN all its digits. None if it has to be text:
    Excel only keeps 15 digits, and a whole number that long is a number of something, not one to count with."""
    text, before, after, between = bare(text, point)
    parts = re.fullmatch(rf"[-+]?(\d*)(?:{re.escape(point)}(\d*))?(\s?%)?", text)
    if not parts:
        return "General"
    whole, rest = parts[1], parts[2] or ""
    if parts[3]:
        return "0" + ("." + "0" * len(rest) if rest else "") + (" %" if len(parts[3]) == 2 else "%")
    if len((whole + rest).lstrip("0")) > 15:
        return "General" if rest else None
    if not rest and len(whole) <= 11 and not before + after + between:
        return "General"
    how = ("#,##0" if between else "0") + ("." + "0" * len(rest) if rest else "")
    return (f'"{before}"' if before else "") + how + (f'"{after}"' if after else "")


def as_excel(note, picture, title, file):
    """Words and numbers stay words and numbers in Calibri, and sums stay sums. A formula or a picture becomes a picture in its cell."""
    import xlwt                             # only needed here
    book = xlwt.Workbook(encoding="utf-8")
    fonts = book._Workbook__styles
    for font in (*fonts._font_x2id.values(), fonts.default_style.font):     # also for empty cells. xlwt has Arial there
        font.name, font.height = "Calibri", LETTERS * 20
    sheet = book.add_sheet(re.sub(r"[\[\]:*?/\\']", " ", title).strip()[:31] or "Note")
    drawn, wide, high = sizes(note, picture)
    styles = {}

    def style(cell, side, digits="General"):
        key = cell.bold, cell.size, side, digits
        if key not in styles:
            made = xlwt.XFStyle()
            made.font.name, made.font.height, made.font.bold = "Calibri", cell.size * 20, cell.bold
            made.alignment.wrap, made.alignment.vert = xlwt.Alignment.WRAP_AT_RIGHT, xlwt.Alignment.VERT_TOP
            made.alignment.horz = {"left": xlwt.Alignment.HORZ_LEFT, "centre": xlwt.Alignment.HORZ_CENTER, "right": xlwt.Alignment.HORZ_RIGHT}.get(side, xlwt.Alignment.HORZ_GENERAL)
            made.num_format_str = digits
            styles[key] = made
        return styles[key]
    for column, size in enumerate(wide):
        sheet.col(column).width = min(65280, round(size * 256 / DIGIT))
    for row, size in enumerate(high):
        sheet.row(row).height_mismatch = True
        sheet.row(row).height = min(HIGHEST + 4, size) * 15
    # xlwt places a picture by the sizes it knows, and doesn't see the ones above.
    sheet.col_width = lambda column: wide[column] if column < len(wide) else 73
    sheet.row_height = lambda row: min(HIGHEST + 4, high[row]) if row < len(high) else 17
    for (row, column), cell in sorted(note.cells.items()):
        if (row, column) not in drawn:
            continue
        look, made = style(cell, cell.side), drawn[row, column]
        value = note.value((row, column))
        if cell.text is None:
            data, across, down, real_wide, real_high = bitmap(made)
            left = max(0, wide[column] - 2 * ACROSS - real_wide) * {"right": 1, "centre": .5}.get(cell.side, 0)
            sheet.insert_bitmap_data(data, row, column, x=ACROSS + left, y=UPON, scale_x=real_wide / across, scale_y=real_high / down)
        elif (row, column) in note.results:
            try:
                sheet.write(row, column, xlwt.Formula(for_excel(cell.text, note.point)), look)
            except Exception:               # one that xlwt can't read: at least its result
                sheet.write(row, column, note.results[row, column], look)
        elif value is not None and ("%" in cell.text or not re.match(r"[-−+]?0\d", cell.text.strip())):        # 007 isn't a number
            how = digits(cell.text, note.point)
            if how:
                sheet.write(row, column, value, style(cell, cell.side, how))
            else:
                sheet.write(row, column, cell.text, style(cell, cell.side or "right"))
        else:
            sheet.write(row, column, cell.text[:32767], look)
    book.save(str(file))
