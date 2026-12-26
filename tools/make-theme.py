#!/usr/bin/env python3
"""Draws Vatayana's window frames, taskbar and pop-ups, and mixes its light and dark colours.

Run from the top folder:  tools/make-theme.py <BreezeLight.colors> <BreezeDark.colors>

Everything is cut into nine tiles (corners, edges, middle), so it stretches to any size and stays sharp.
"""
import base64, json, math, os, re, sys

SHARE = "overlay/usr/share"
LOOKS = {
    "Light": dict(bar="#f3f3f3", text="#1b1b1b", faded="#8b8b8b", edge="#000000", edge_alpha=.16, hover="#000000", gold="#b07818", gold_alpha=.75, shine=.9),
    "Dark": dict(bar="#202020", text="#ffffff", faded="#8f8f8f", edge="#000000", edge_alpha=.55, hover="#ffffff", gold="#d9a441", gold_alpha=.62, shine=.10),
}
STYLE = """<style type="text/css" id="current-color-scheme">
.ColorScheme-Text{color:#1b1b1b;} .ColorScheme-Background{color:#f3f3f3;} .ColorScheme-Highlight{color:#a66a00;}
.ColorScheme-NeutralText{color:#c65c00;}</style>"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def svg(body, w, h):
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{STYLE}{body}</svg>\n'


class Sheet:
    """Puts tiles on a page, with space between them."""
    def __init__(self):
        self.body, self.y, self.w = [], 4, 500

    def tile(self, name, x, w, h, inner):
        """`inner` is drawn from 0,0. A clear box fixes the tile's exact size."""
        self.w = max(self.w, x + w)
        self.body.append(f'<g id="{name}" transform="translate({x} {self.y})">'
                         f'<rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>{inner}</g>')

    def down(self, by):
        self.y += by + 6

    def save(self, path):
        write(path, svg("\n".join(self.body), self.w, self.y))


def paint(colour, alpha):
    """A fixed colour, or one that follows the colour scheme ("Text", "Background"...)."""
    if colour.startswith("#"):
        return f'fill="{colour}" fill-opacity="{alpha}"'
    return f'class="ColorScheme-{colour}" fill="currentColor" fill-opacity="{alpha}"'


def corner(which, r, size=None):
    """A quarter disc of radius r in a tile, with its round side facing out."""
    s = size or r
    if r == 0:
        return f"M0 0H{s}V{s}H0Z"
    return {"topleft": f"M0 {s}V{r}A{r} {r} 0 0 1 {r} 0H{s}V{s}Z",
            "topright": f"M0 0H{s - r}A{r} {r} 0 0 1 {s} {r}V{s}H0Z",
            "bottomleft": f"M0 0H{s}V{s}H{r}A{r} {r} 0 0 1 0 {s - r}Z",
            "bottomright": f"M0 0H{s}V{s - r}A{r} {r} 0 0 1 {s - r} {s}H0Z"}[which]


def ring(which, r):
    """The thin line round a corner."""
    i = r - 1
    return {"topleft": f"M0 {r}A{r} {r} 0 0 1 {r} 0V1A{i} {i} 0 0 0 1 {r}Z",
            "topright": f"M0 0A{r} {r} 0 0 1 {r} {r}H{i}A{i} {i} 0 0 0 0 1Z",
            "bottomleft": f"M0 0A{r} {r} 0 0 0 {r} {r}V{i}A{i} {i} 0 0 1 1 0Z",
            "bottomright": f"M{r} 0A{r} {r} 0 0 1 0 {r}V{i}A{i} {i} 0 0 0 {i} 0Z"}[which]


def box(sheet, prefix, r, fill, alpha, edge=None, edge_alpha=0, pill=None):
    """A rounded box in nine tiles. `pill` is (colour, alpha, share of the width) for the mark under an app."""
    p = prefix + "-" if prefix else ""
    m, f = 16, paint(fill, alpha)
    e = paint(edge, edge_alpha) if edge else None
    for name, x in (("topleft", 0), ("topright", r + m + 12)):
        sheet.tile(p + name, x, r, r, f'<path d="{corner(name, r)}" {f}/>' + (f'<path d="{ring(name, r)}" {e}/>' if e else ""))
    sheet.tile(p + "top", r + 6, m, r, f'<rect width="{m}" height="{r}" {f}/>' + (f'<rect width="{m}" height="1" {e}/>' if e else ""))
    sheet.down(r)
    sheet.tile(p + "left", 0, r, m, f'<rect width="{r}" height="{m}" {f}/>' + (f'<rect width="1" height="{m}" {e}/>' if e else ""))
    sheet.tile(p + "center", r + 6, m, m, f'<rect width="{m}" height="{m}" {f}/>')
    sheet.tile(p + "right", r + m + 12, r, m,
               f'<rect width="{r}" height="{m}" {f}/>' + (f'<rect x="{r - 1}" width="1" height="{m}" {e}/>' if e else ""))
    sheet.down(m)
    for name, x in (("bottomleft", 0), ("bottomright", r + m + 12)):
        sheet.tile(p + name, x, r, r, f'<path d="{corner(name, r)}" {f}/>' + (f'<path d="{ring(name, r)}" {e}/>' if e else ""))
    mark = ""
    if pill:
        w = m * pill[2]
        mark = f'<rect x="{(m - w) / 2}" y="{r - 3}" width="{w}" height="3" rx="{min(1, w / 2)}" ry="1.5" {paint(pill[0], pill[1])}/>'
    sheet.tile(p + "bottom", r + 6, m, r,
               f'<rect width="{m}" height="{r}" {f}/>' + (f'<rect y="{r - 1}" width="{m}" height="1" {e}/>' if e else "") + mark)
    sheet.down(r)


def hints(sheet, prefix, **sizes):
    for i, (side, size) in enumerate(sizes.items()):
        sheet.tile(f"{prefix}hint-{side}-margin", i * 40, size, size, "")
    sheet.down(max(sizes.values()))


def soft(strength, inner, outer):
    """Colour stops for a shadow that fades like a real one, from `inner` (0-1 along the way) to the outside."""
    stops = []
    for i in range(13):
        t = i / 12
        a = strength * (math.exp(-(t * 2.1) ** 2) - math.exp(-2.1 ** 2)) / (1 - math.exp(-2.1 ** 2))
        stops.append(f'<stop offset="{inner + (outer - inner) * t:.4f}" stop-color="#000" stop-opacity="{a:.4f}"/>')
    return "".join(stops)


def corner_shadow(ident, which, size, r, strength):
    """The shadow round one corner. Nothing is drawn under the box itself, which may be see-through."""
    cx, cy = (size if "left" in which else 0), (size if "top" in which else 0)
    sx, sy = (-1 if "left" in which else 1), (-1 if "top" in which else 1)
    sweep = 1 if sx * sy > 0 else 0
    hole = f"M{cx} {cy}H{cx + sx * r}A{r} {r} 0 0 {sweep} {cx} {cy + sy * r}Z"
    return (f'<radialGradient id="{ident}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{size}">{soft(strength, r / size, 1)}'
            f'</radialGradient><path fill-rule="evenodd" d="M0 0H{size}V{size}H0Z{hole}" fill="url(#{ident})"/>')


def edge_shadow(ident, side, long, depth, strength):
    x1, y1, x2, y2 = {"top": (0, depth, 0, 0), "bottom": (0, 0, 0, depth), "left": (depth, 0, 0, 0), "right": (0, 0, depth, 0)}[side]
    w, h = (long, depth) if side in ("top", "bottom") else (depth, long)
    return w, h, (f'<linearGradient id="{ident}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
                  f'{soft(strength, 0, 1)}</linearGradient><rect width="{w}" height="{h}" fill="url(#{ident})"/>')


def popup_shadow(sheet, depth, r, strength):
    s, m = depth + r, 16
    for name, x in (("topleft", 0), ("topright", s + m + 12)):
        sheet.tile("shadow-" + name, x, s, s, corner_shadow("s" + name, name, s, r, strength))
    w, h, art = edge_shadow("stop", "top", m, depth, strength); sheet.tile("shadow-top", s + 6, w, h, art)
    sheet.down(s)
    w, h, art = edge_shadow("sleft", "left", m, depth, strength); sheet.tile("shadow-left", 0, w, h, art)
    sheet.tile("shadow-center", s + 6, m, m, "")
    w, h, art = edge_shadow("sright", "right", m, depth, strength); sheet.tile("shadow-right", s + m + 12, w, h, art)
    sheet.down(m)
    for name, x in (("bottomleft", 0), ("bottomright", s + m + 12)):
        sheet.tile("shadow-" + name, x, s, s, corner_shadow("s" + name, name, s, r, strength))
    w, h, art = edge_shadow("sbottom", "bottom", m, depth, strength); sheet.tile("shadow-bottom", s + 6, w, h, art)
    sheet.down(s)
    hints(sheet, "shadow-", top=depth, bottom=depth, left=depth, right=depth)


def plasma_theme(ident, shown, time):
    base = f"{SHARE}/plasma/desktoptheme/{ident}"
    write(base + "/metadata.json", json.dumps({"KPlugin": {
        "Authors": [{"Name": "Vatayana"}], "Category": "", "Description": "A painted world on the taskbar, and rounded pop-ups with a golden edge",
        "EnabledByDefault": True, "Id": ident, "License": "LGPL", "Name": shown, "Version": "1.1"},
        "X-Plasma-API": "5.0"}, indent=4) + "\n")
    write(base + "/plasmarc", "[Wallpaper]\ndefaultWallpaperTheme=Vatayana\ndefaultFileSuffix=.jpg\ndefaultWidth=1920\ndefaultHeight=1080\n\n"
          "[ContrastEffect]\nenabled=true\ncontrast=0.9\nintensity=1.05\nsaturation=1.7\n\n[AdaptiveTransparency]\nenabled=false\n")

    # The see-through versions are for when the desktop can blur what's behind, the "opaque" ones for when it can't.
    picture = base64.b64encode(open(f"tools/taskbar-{time}.jpg", "rb").read()).decode()
    for folder, bar, popup in (("", .96, .975), ("opaque/", 1, 1)):
        # The taskbar is a picture (tools/make-taskbar.cpp). It's repeated, not stretched, and its two ends fit together.
        # A thin veil, pale by day and dark by night, calms it, so that the apps and the clock stand out. By day the bar also has
        # a white edge and a shadow, to keep it apart from the sea.
        s = Sheet()
        s.tile("center", 0, 2560, 120, f'<image width="2560" height="120" preserveAspectRatio="none" opacity="{bar}" xlink:href="data:image/jpeg;base64,{picture}"/>'
               f'<rect y="1.500" width="2560" height="118.500" {paint("#fffdf8", .10) if time == "day" else paint("#0c1024", .16)}/>'
               + (f'<rect width="2560" height="1.500" {paint("#ffffff", .9)}/>' if time == "day" else ""))
        s.down(120)
        s.tile("hint-tile-center", 0, 4, 4, "")
        s.down(4)
        hints(s, "", top=4, bottom=4, left=4, right=4)
        hints(s, "thick-", top=4, bottom=4, left=4, right=4)
        if time == "day":
            popup_shadow(s, 14, 0, .34)
        s.save(f"{base}/{folder}widgets/panel-background.svg")

        for name, depth, strength, inner in (("dialogs/background", 22, .26, 8), ("widgets/tooltip", 10, .2, 6)):
            s = Sheet()
            box(s, "", 8, "Background", popup, "#cf9226", .8)
            box(s, "mask", 8, "#000000", 1)
            s.tile("hint-stretch-borders", 0, 4, 4, "")
            s.down(4)
            hints(s, "", top=inner, bottom=inner, left=inner, right=inner)
            popup_shadow(s, depth, 8, strength)
            s.save(f"{base}/{folder}{name}.svg")

    # Apps on the taskbar: a soft plate for the one in front, and a small mark under each one that's open.
    s = Sheet()
    box(s, "normal", 5, "Text", 0, pill=("Text", .6, .2))
    box(s, "minimized", 5, "Text", 0, pill=("Text", .6, .2))
    box(s, "focus", 5, *(("#1f5bd0", .17) if time == "day" else ("#ffffff", .46)), pill=("#1f5bd0" if time == "day" else "#ffc94f", 1, .45))
    box(s, "hover", 5, *(("#1f5bd0", .09) if time == "day" else ("#ffffff", .24)), pill=None)
    box(s, "attention", 5, "NeutralText", .28, pill=("NeutralText", 1, .45))
    box(s, "progress", 5, "Highlight", .35)
    s.tile("hint-stretch-borders", 0, 4, 4, "")
    s.down(4)
    for state in ("normal", "minimized", "focus", "hover", "attention"):
        hints(s, state + "-", top=4, bottom=4, left=4, right=4)
    for side in ("bottom", "top", "left", "right"):
        s.tile(f"group-expander-{side}", 0, 6, 6, f'<rect x="1.5" y="1.5" width="3" height="3" rx="1.5" {paint("Text", .55)}/>')
        s.down(6)
    s.save(base + "/widgets/tasks.svg")


PADDING, BAR, ROUND = 28, 32, 8


def window_frame(look, c):
    base = f"{SHARE}/aurorae/themes/Vatayana{look}"
    s, m = Sheet(), 16
    for prefix, strength in (("decoration", .34), ("decoration-inactive", .19)):
        # The window in use has a fine golden outline, with a touch of light under its top edge.
        used = prefix == "decoration"
        fill, line = paint(c["bar"], 1), paint(c["gold"], c["gold_alpha"]) if used else paint(c["edge"], c["edge_alpha"])
        shine = f'<rect y="{PADDING + 1}" width="{m}" height="1" {paint("#ffffff", c["shine"])}/>' if used else ""
        side, top = PADDING + ROUND, PADDING + BAR
        tag = prefix.replace("-", "")
        # Top corners: shadow, then the round shoulder of the title bar.
        for name, x in (("topleft", 0), ("topright", side + m + 12)):
            left = name == "topleft"
            bar_x, shadow_x = (PADDING if left else 0), (0 if left else ROUND)
            w, h, art = edge_shadow(f"{tag}{name}e", "left" if left else "right", BAR - ROUND, PADDING, strength)
            s.tile(f"{prefix}-{name}", x, side, top,
                   corner_shadow(f"{tag}{name}", name, side, ROUND, strength)
                   + f'<g transform="translate({shadow_x} {side})">{art}</g>'
                   + f'<g transform="translate({bar_x} {PADDING})"><path d="{corner(name, ROUND)}" {fill}/><path d="{ring(name, ROUND)}" {line}/>'
                     f'<rect y="{ROUND}" width="{ROUND}" height="{BAR - ROUND}" {fill}/>'
                     f'<rect x="{0 if left else ROUND - 1}" y="{ROUND}" width="1" height="{BAR - ROUND}" {line}/></g>')
        _, _, art = edge_shadow(f"{tag}t", "top", m, PADDING, strength)
        s.tile(f"{prefix}-top", side + 6, m, top, art + f'<rect y="{PADDING}" width="{m}" height="{BAR}" {fill}/>'
                                                       f'<rect y="{PADDING}" width="{m}" height="1" {line}/>' + shine)
        s.down(top)
        for name, x in (("left", 0), ("right", side + m + 12)):
            left = name == "left"
            _, _, art = edge_shadow(f"{tag}{name}", name, m, PADDING, strength)
            s.tile(f"{prefix}-{name}", x, side, m, f'<g transform="translate({0 if left else ROUND} 0)">{art}</g>'
                   f'<rect x="{PADDING if left else 0}" width="{ROUND}" height="{m}" {fill}/>'
                   f'<rect x="{PADDING if left else ROUND - 1}" width="1" height="{m}" {line}/>')
        s.tile(f"{prefix}-center", side + 6, m, m, f'<rect width="{m}" height="{m}" {fill}/>')
        s.down(m)
        # The app fills the window right into its bottom corners, so those stay square.
        for name, x in (("bottomleft", 0), ("bottomright", side + m + 12)):
            left = name == "bottomleft"
            a = 0 if left else ROUND
            _, _, e1 = edge_shadow(f"{tag}{name}1", "left" if left else "right", ROUND, PADDING, strength)
            _, _, e2 = edge_shadow(f"{tag}{name}2", "bottom", ROUND, PADDING, strength)
            s.tile(f"{prefix}-{name}", x, side, side,
                   f'<g transform="translate({a} 0)">{e1}</g><g transform="translate({PADDING if left else 0} {ROUND})">{e2}</g>'
                   f'<g transform="translate({a} {ROUND})">{corner_shadow(f"{tag}{name}", name, PADDING, 0, strength)}</g>'
                   f'<rect x="{PADDING if left else 0}" width="{ROUND}" height="{ROUND}" {fill}/>'
                   f'<rect x="{PADDING if left else ROUND - 1}" width="1" height="{ROUND}" {line}/>'
                   f'<rect x="{PADDING if left else 0}" y="{ROUND - 1}" width="{ROUND}" height="1" {line}/>')
        _, _, art = edge_shadow(f"{tag}b", "bottom", m, PADDING, strength)
        s.tile(f"{prefix}-bottom", side + 6, m, side, f'<g transform="translate(0 {ROUND})">{art}</g>'
               f'<rect width="{m}" height="{ROUND}" {fill}/><rect y="{ROUND - 1}" width="{m}" height="1" {line}/>')
        s.down(side)
    for prefix in ("decoration-maximized", "decoration-maximized-inactive"):
        s.tile(f"{prefix}-center", 0, m, m, f'<rect width="{m}" height="{m}" {paint(c["bar"], 1)}/>')
        s.down(m)
    s.tile("hint-stretch-borders", 0, 4, 4, "")
    s.down(4)
    s.save(base + "/decoration.svg")

    # Thin signs in wide buttons, red behind the cross.
    w, h = 46, BAR
    cx, cy = w / 2, h / 2
    signs = {"minimize": f"M{cx - 5} {cy}H{cx + 5}", "close": f"M{cx - 5} {cy - 5}L{cx + 5} {cy + 5}M{cx + 5} {cy - 5}L{cx - 5} {cy + 5}",
             "maximize": f"M{cx - 3.5} {cy - 5}H{cx + 3.5}Q{cx + 5} {cy - 5} {cx + 5} {cy - 3.5}V{cy + 3.5}Q{cx + 5} {cy + 5} {cx + 3.5} {cy + 5}"
                         f"H{cx - 3.5}Q{cx - 5} {cy + 5} {cx - 5} {cy + 3.5}V{cy - 3.5}Q{cx - 5} {cy - 5} {cx - 3.5} {cy - 5}Z",
             "restore": f"M{cx - 3.5} {cy - 3}H{cx + 1.5}Q{cx + 3} {cy - 3} {cx + 3} {cy - 1.5}V{cy + 3.5}Q{cx + 3} {cy + 5} {cx + 1.5} {cy + 5}"
                        f"H{cx - 3.5}Q{cx - 5} {cy + 5} {cx - 5} {cy + 3.5}V{cy - 1.5}Q{cx - 5} {cy - 3} {cx - 3.5} {cy - 3}Z"
                        f"M{cx - 2.5} {cy - 5}H{cx + 2}Q{cx + 5} {cy - 5} {cx + 5} {cy - 2}V{cy + 2.5}"}
    for name, d in signs.items():
        s = Sheet()
        for state, ink, back in (("active", c["text"], None), ("inactive", c["faded"], None),
                                 ("hover", c["text"], (c["hover"], .09)), ("pressed", c["text"], (c["hover"], .05)),
                                 ("hover-inactive", c["text"], (c["hover"], .09)), ("deactivated", c["faded"], None)):
            plate = f'<rect width="{w}" height="{h}" {paint(*back)}/>' if back else ""
            if name == "close" and back:
                ink = "#ffffff"
                plate = f'<path d="M0 1H{w - ROUND}A{ROUND - 1} {ROUND - 1} 0 0 1 {w - 1} {ROUND}V{h}H0Z" fill="{"#c42b1c" if "hover" in state else "#b3271a"}"/>'
            s.tile(f"{state}-center", 0, w, h, plate + f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="1.1" stroke-linecap="round"/>')
            s.down(h)
        s.save(f"{base}/{name}.svg")

    rgb = lambda x: ",".join(str(int(x[i:i + 2], 16)) for i in (1, 3, 5)) + ",255"
    write(f"{base}/Vatayana{look}rc", f"""[General]
ActiveTextColor={rgb(c["text"])}
InactiveTextColor={rgb(c["faded"])}
UseTextShadow=false
TitleAlignment=Left
TitleVerticalAlignment=Center
Animation=120
DefaultButtonsLeft=
DefaultButtonsRight=IAX
Shadow=true

[Layout]
BorderLeft=1
BorderRight=1
BorderBottom=1
TitleEdgeTop=0
TitleEdgeBottom=0
TitleEdgeLeft=12
TitleEdgeRight=0
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=0
TitleEdgeLeftMaximized=12
TitleEdgeRightMaximized=0
TitleBorderLeft=8
TitleBorderRight=8
TitleHeight={BAR}
ButtonWidth={w}
ButtonHeight={h}
ButtonSpacing=0
ButtonMarginTop=0
ExplicitButtonSpacer=8
PaddingTop={PADDING}
PaddingBottom={PADDING}
PaddingLeft={PADDING}
PaddingRight={PADDING}
""")
    write(f"{base}/metadata.desktop", f"""[Desktop Entry]
Name=Vatayana {look}
Comment=Thin title bars with rounded corners
X-KDE-PluginInfo-Author=Vatayana
X-KDE-PluginInfo-Name=Vatayana{look}
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-License=LGPL
X-KDE-PluginInfo-EnabledByDefault=true
""")


SHADES = {   # section: background, the other background, text
    "Light": {"Button": ("253,253,253", "243,243,243"), "Header": ("243,243,243", "249,249,249"), "Header][Inactive": ("243,243,243", "249,249,249"),
              "Tooltip": ("249,249,249", "243,243,243"), "View": ("255,255,255", "249,249,249"), "Window": ("243,243,243", "235,235,235"),
              "text": "27,27,27", "faded": "96,96,96"},
    "Dark": {"Button": ("50,50,50", "43,43,43"), "Header": ("32,32,32", "39,39,39"), "Header][Inactive": ("32,32,32", "39,39,39"),
             "Tooltip": ("44,44,44", "39,39,39"), "View": ("39,39,39", "44,44,44"), "Window": ("32,32,32", "45,45,45"),
             "text": "255,255,255", "faded": "165,165,165"},
}


NAVY = "11,35,80"
GOLD = {"61,174,233": "166,106,0", "163,212,250": "250,226,176", "30,87,116": "92,62,14"}


def colours(look, breeze):
    """Vatayana's colours, starting from KDE's own so that nothing is missing. Made as twins: see vatayana-welcome."""
    shades, section, out = SHADES[look], "", []
    for line in open(breeze):
        line = line.rstrip("\n")
        if line.startswith("["):
            section = line[1:-1].removeprefix("Colors:")
        key = line.split("=")[0]
        if section in shades:
            line = {"BackgroundNormal": f"BackgroundNormal={shades[section][0]}", "BackgroundAlternate": f"BackgroundAlternate={shades[section][1]}",
                    "ForegroundNormal": f"ForegroundNormal={shades['text']}", "ForegroundInactive": f"ForegroundInactive={shades['faded']}"}.get(key, line)
        elif section == "WM":
            bar = shades["Window"][0]
            line = f"{key}={bar}" if re.match(r"(in)?active(Background|Blend)", key) else line
            line = {"activeForeground": f"activeForeground={shades['text']}", "inactiveForeground": f"inactiveForeground={shades['faded']}"}.get(key, line)
        elif section == "General":
            if key.startswith("Name["):
                continue
            line = {"Name": f"Name=Vatayana {look}", "ColorScheme": f"ColorScheme=Vatayana{look}"}.get(key, line)
        # Gold where KDE has blue: the highlight, its paler version, and links' neighbours.
        for blue, gold in GOLD.items():
            line = line.replace("=" + blue, "=" + gold)
        out.append(line)
    text = "\n".join(out) + "\n"
    write(f"{SHARE}/color-schemes/Vatayana{look}.colors", text)
    if look == "Light":         # dark blue text on the golden taskbar and its pop-ups, which shows up better than black
        write(f"{SHARE}/plasma/desktoptheme/vatayana/colors", text.replace(f"ForegroundNormal={shades['text']}", f"ForegroundNormal={NAVY}"))
    write(f"{SHARE}/color-schemes/Vatayana{look}2.colors", text.replace(f"ColorScheme=Vatayana{look}", f"ColorScheme=Vatayana{look}2")
          .replace(f"Name=Vatayana {look}", f"Name=Vatayana {look} (twin)"))


if len(sys.argv) != 3:
    sys.exit(__doc__)
plasma_theme("vatayana", "Vatayana", "day")                 # with light mode
plasma_theme("vatayana-dark", "Vatayana Dark", "night")     # with dark mode
for look, source in zip(("Light", "Dark"), sys.argv[1:]):
    window_frame(look, LOOKS[look])
    colours(look, source)
