#!/usr/bin/env python3
"""Draws Vatayana's icon theme into overlay/usr/share/icons.

Usage: python3 tools/make-icons.py

One rule keeps the set together: apps are plain tiles, dark blue with a golden symbol in
light mode, golden with a white symbol in dark mode. Office's papers have letters. The signs beside the clock are solid and have one colour; places (files, computer, bin) are objects; LibreOffice's
programs are sheets of paper. Any icon not drawn here comes from Papirus.
The drawings are original and free to use (CC0). They avoid clipping, masks and
filters, because some of the desktop's software ignores those.
"""
import colorsys
import re
import shutil
from pathlib import Path

ICONS = Path(__file__).resolve().parent.parent / "overlay/usr/share/icons"
W = "#ffffff"


def svg(defs, body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            f"<defs>{defs}</defs>{body}</svg>\n")


def fade(name, top, bottom):
    return (f'<linearGradient id="{name}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>')


def blue(colour, light):
    """The blue that stands for a colour: the same family for every app, a little nearer to the lagoon or to the night sky."""
    red, green, b = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hue = colorsys.rgb_to_hls(red, green, b)[0]
    shade = 203 + 22 * ((hue * 360 + 150) % 360) / 360
    return "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hls_to_rgb(shade / 360, light, .82))


# One small touch in each app: gold on the blue tiles, deep blue on the golden ones. In capitals, so `golden` can find them.
TOUCH, GLOW = "#C98200", "#FFC83D"          # on white, on the tile itself
GOLD = "#ffc445"                            # the symbols of light mode


def tile(top, bottom, symbol, extra=""):
    """An app: a plain blue tile with a white symbol. The white edge and the shadow set it off from any picture behind it."""
    top, bottom = blue(bottom, .47), blue(bottom, .30)
    symbol = f'<g transform="translate(32 31.500) scale(1.14) translate(-32 -32)">{symbol.replace("CUT", bottom).replace("TOUCH", TOUCH).replace("GLOW", GLOW)}</g>'
    return svg(fade("t", top, bottom),
               '<rect x="2" y="4" width="60" height="59" rx="16" fill="#00102e" fill-opacity=".20"/>'
               '<rect x="2.500" y="3" width="59" height="58.500" rx="15.500" fill="#00102e" fill-opacity=".28"/>'
               f'<rect x="3" y="2.500" width="58" height="58" rx="15" fill="{W}"/>'
               f'<rect x="5" y="4.500" width="54" height="54" rx="13" fill="url(#t)"/>{symbol}{extra}')


def paper(top, bottom, symbol):
    """An office program: a sheet of blue paper. Its turned corner is the touch of gold."""
    top, bottom = blue(bottom, .47), blue(bottom, .30)
    sheet = "M16 4h23l13 13v37a5 5 0 0 1-5 5H16a5 5 0 0 1-5-5V9a5 5 0 0 1 5-5z"
    return svg(fade("t", top, bottom),
               f'<path d="{sheet}" transform="translate(0 1)" fill="none" stroke="#00102e" stroke-opacity=".28" stroke-width="5" stroke-linejoin="round"/>'
               f'<path d="{sheet}" fill="{W}" stroke="{W}" stroke-width="3.600" stroke-linejoin="round"/><path d="{sheet}" fill="url(#t)"/>'
               f'<path d="M39 4l13 13H43a4 4 0 0 1-4-4z" fill="{GLOW}"/>{symbol}')


def line(d, width=4, colour=W):
    return (f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def shape(d, colour=W, more=""):
    return f'<path d="{d}" fill="{colour}" {more}/>'


def box(x, y, w, h, r=2, colour=W, more=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{colour}" {more}/>'


def dot(x, y, r, colour=W, more=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{colour}" {more}/>'


GEAR = "".join(f'<rect x="28.500" y="13" width="7" height="38" rx="2.500" fill="{W}" transform="rotate({a} 32 32)"/>' for a in (0, 45, 90, 135))

APPS = {
    # Microsoft 365, as web apps: the same sheets as LibreOffice, with a letter
    "vatayana-word": paper("#1d57b8", "#1d57b8", line("M18.500 29l5 21 8-16 8 16 5-21", 5.2)),
    "vatayana-excel": paper("#157243", "#157243", line("M20.500 29l22 21M42.500 29l-22 21", 5.6)),
    "vatayana-powerpoint": paper("#c9431c", "#c9431c", line("M23.500 51V29h9.500a7 7 0 0 1 0 14h-9.500", 5.6)),
    "vatayana-outlook": tile("#5cc3f7", "#1472c4", box(13, 19, 38, 27, 4) + line("M15 23l17 12 17-12", 3.2, "TOUCH")),
    "vatayana-onedrive": tile("#8fd0ff", "#2f86d8", shape("M21 45a9 9 0 0 1-1.500-17.900A13 13 0 0 1 44 27.500 9 9 0 0 1 43.500 45z")),
    "vatayana-teams": tile("#9a92f0", "#5148b8", shape("M17 15h21a5 5 0 0 1 5 5v11a5 5 0 0 1-5 5H26l-7 6.500V36h-2a5 5 0 0 1-5-5V20a5 5 0 0 1 5-5z")
                           + shape("M47 26a5 5 0 0 1 5 5v9a5 5 0 0 1-5 5v5.500L41 45h-8.500a5 5 0 0 1-4-2h.500L31.500 40H39a8 8 0 0 0 8-8z", W, 'fill-opacity=".72"')),
    # Everyday apps
    "plasmadiscover": tile("#ffc45a", "#d07d08", shape("M17 24h30l2.500 22a4 4 0 0 1-4 4.500h-27a4 4 0 0 1-4-4.500z") + line("M25 28v-7a7 7 0 0 1 14 0v7", 3.4)
                           + line("M25 38l5 5 9-9", 4, "TOUCH")),
    "preferences-system": tile("#9aa7b5", "#4c5866", GEAR + dot(32, 32, 14) + dot(32, 32, 6.5, "TOUCH")),
    "accessories-calculator": tile("#7ed0c4", "#177f74", box(17, 12, 30, 40, 5) + box(22, 17, 20, 9, 2, "TOUCH")
                                   + "".join(dot(x, y, 2.6, "CUT") for x in (24.5, 32, 39.5) for y in (33, 39.5, 46))),
    "utilities-terminal": tile("#5a5047", "#241c15", line("M18 22l10 10-10 10", 5) + line("M33 43h13", 5, "GLOW")),
    "kate": tile("#ffd76a", "#dd9a12", shape("M20 44l2.500-9.500L41 16a4 4 0 0 1 5.700 0l1.300 1.300a4 4 0 0 1 0 5.700L29.500 41.500z") + line("M18 50h28", 3.6, "GLOW")
                 + line("M37.500 20.500l6 6", 2.6, "CUT")),
    "utilities-system-monitor": tile("#7fd672", "#2c8a3b", box(12, 15, 40, 34, 5) + line("M17 33h6l4-10 7 19 5-13 2 4h6", 3.8, "TOUCH")),
    "gwenview": tile("#7cc7f2", "#2a7cc0", box(13, 16, 38, 32, 5) + shape("M16 43l10-13 7.500 9 5-6L48 43a2 2 0 0 1-1.500 2.500h-29A2 2 0 0 1 16 43z", "CUT")
                     + dot(41, 25, 4, "TOUCH")),
    "okular": tile("#f28a86", "#b8302f", shape("M31 19c-5-3.500-11-4-17-3v28c6-1 12-.500 17 3zM33 19c5-3.500 11-4 17-3v28c-6-1-12-.500-17 3z")),
    "spectacle": tile("#c99af0", "#7540b0", line("M15 24v-5a4 4 0 0 1 4-4h5M40 15h5a4 4 0 0 1 4 4v5M49 40v5a4 4 0 0 1-4 4h-5M24 49h-5a4 4 0 0 1-4-4v-5", 4)
                      + dot(32, 32, 9) + dot(32, 32, 4.6, "TOUCH")),
    "elisa": tile("#ff9fbe", "#c93468", dot(32, 32, 20) + line("M28 39V24l11.500-2.500V36", 3.4, "CUT") + dot(24.8, 39.3, 4.4, "TOUCH") + dot(36.3, 36.3, 4.4, "TOUCH")),
    "haruna": tile("#ff9a7a", "#cc3f2a", box(11, 15, 42, 34, 7) + shape("M26.500 24.500a1.800 1.800 0 0 1 2.700-1.500l12 7.500a1.800 1.800 0 0 1 0 3l-12 7.500a1.800 1.800 0 0 1-2.700-1.500z", "TOUCH")),
    "ark": tile("#c9a47c", "#80552c", box(13, 16, 38, 11, 3) + shape("M16 30h32v15a4 4 0 0 1-4 4H20a4 4 0 0 1-4-4z") + box(27, 34, 10, 5, 2.5, "CUT")),
    "kdeconnect": tile("#6fd0c0", "#1d7f8c", box(21, 11, 22, 42, 5) + box(24.5, 17, 15, 25, 1.5, "CUT") + dot(32, 47.5, 2.2, "CUT")),
    "partitionmanager": tile("#a9b4c0", "#58646f", dot(32, 32, 18) + shape("M32 32V14a18 18 0 0 1 15.600 27z", "CUT") + dot(32, 32, 4)),
    "system-software-install": tile("#f3b24a", "#a65f06", line("M32 14v20M23 26l9 9 9-9", 5) + line("M16 39v5a5 5 0 0 0 5 5h22a5 5 0 0 0 5-5v-5", 4.6)),
    "preferences-desktop-theme": tile("#f6a3c8", "#8f4bb8", shape("M32 13c-11 0-19 8-19 18.500S21 50 31 50c3 0 4-2 3-4.500-1.200-3 .800-5.500 4-5.500h5c5 0 8-3.500 8-9C51 20 43 13 32 13z")
                                      + dot(23, 30, 3.2, "CUT") + dot(28.5, 21.5, 3.2, "CUT") + dot(38, 21.5, 3.2, "CUT") + dot(44, 29, 3.2, "CUT")),
    "vatayana-welcome": tile("#ffcf70", "#b8690c", shape("M29 13q2.500 15.500 18 18-15.500 2.500-18 18-2.500-15.500-18-18 15.500-2.500 18-18z")
                             + shape("M46 38q1.200 6.800 8 8-6.800 1.200-8 8-1.200-6.800-8-8 6.800-1.200 8-8z", "GLOW")),
    "vatayana-onlyoffice": tile("#ffb27a", "#c4502a", shape("M32 13l19 9-19 9-19-9z") + line("M14 32l18 8.500 18-8.500", 4) + line("M14 41l18 8.500 18-8.500", 4)),
    "vatayana-restore": tile("#7fc6e8", "#24688f", line("M20 24a15.500 15.500 0 1 1-3 12M20 14v11h11", 4.6) + line("M33 24v10l7 4", 4)),
    "vatayana-backup": tile("#8fd3a0", "#27744a", box(15, 34, 34, 14, 4) + dot(42, 41, 2.6, "CUT") + line("M22 41h10", 3, "CUT")
                            + line("M32 28V14M25 20l7-7 7 7", 4.4)),
    "vatayana-updates": tile("#8fd3a0", "#27744a", line("M17 30a15.500 15.500 0 0 1 28-7M47 34a15.500 15.500 0 0 1-28 7", 4.6) + line("M46 13v11H35M18 51V40h11", 4.6)),
    "vatayana-sign-in": tile("#b7a3f2", "#5f45b0", box(17, 29, 30, 21, 4) + line("M23.500 29v-6a8.500 8.500 0 0 1 17 0v6", 4.4) + dot(32, 38, 3, "CUT") + line("M32 39v5", 3, "CUT")),
    "vatayana-manual": tile("#ffb27a", "#b8541c", shape("M12 17q11-3 18.500 2v30Q23 44 12 47zM52 17q-11-3-18.500 2v30Q41 44 52 47z")
                            + line("M17 25q5-.8 9 .8M17 32q5-.8 9 .8M47 25q-5-.8-9 .8M47 32q-5-.8-9 .8", 2.6, "CUT")),
    "vatayana-notes": tile("#8ab8ff", "#2b55b0", box(14, 12, 36, 40, 5) + line("M14.500 22.500h35M27 22.500V51", 2.4, "CUT") + line("M43.500 28.500H33.500l5 6-5 6h10", 3.4, "TOUCH") + line("M18.500 30h4M18.500 38h4", 3, "TOUCH")),
    # Tools
    "vatayana-copy-text": tile("#a6b4ff", "#4450c0", line("M15 24v-5a4 4 0 0 1 4-4h5M40 15h5a4 4 0 0 1 4 4v5M49 40v5a4 4 0 0 1-4 4h-5M24 49h-5a4 4 0 0 1-4-4v-5", 4) + line("M24 25h16M32 25v15", 4.6)),
    "vatayana-windows": tile("#7fb6e8", "#2a5f9c", box(12, 15, 40, 27, 4) + box(17, 20, 30, 17, 1.5, "CUT") + line("M32 43v6M23 50h18", 4)),
    "vatayana-network": tile("#7cc4ff", "#2468c0", line("M14 28a26 26 0 0 1 36 0M20.500 35a17 17 0 0 1 23 0M27 41.500a8 8 0 0 1 10 0", 4.4) + dot(32, 48, 3.8, "GLOW")),
    "vatayana-keyboard": tile("#b4bfcc", "#55616f", box(11, 19, 42, 27, 5) + "".join(box(x, y, 5, 5, 1, "CUT") for x in (16, 24.3, 32.6, 41) for y in (24, 31)) + box(22, 38, 20, 4, 1, "CUT")),
    "org.kde.kclock": tile("#f6d58a", "#b57a14", dot(32, 32, 19) + line("M32 32l8 5", 4, "TOUCH") + line("M32 20v12", 4, "CUT")),
    "vatayana-recorder": tile("#ff9c94", "#bf3030", box(12, 15, 40, 29, 4) + dot(32, 29.5, 7, "CUT") + line("M24 50h16", 4)),
    "kamoso": tile("#9fb0c4", "#465a72", shape("M24 19l3-4h10l3 4h7a4 4 0 0 1 4 4v20a4 4 0 0 1-4 4H17a4 4 0 0 1-4-4V23a4 4 0 0 1 4-4z") + dot(32, 32.5, 9, "CUT") + dot(32, 32.5, 4.5)),
    "filelight": tile("#b7a3f2", "#5f45b0", dot(32, 32, 18) + dot(32, 32, 6.5, "CUT") + line("M32 32V13M32 32l16 9M32 32L15 40", 3, "CUT")),
    "kcolorchooser": tile("#8ad6e6", "#23809a", shape("M41 14a6 6 0 0 1 8.500 8.500L43 29l2 2-4 4-12-12 4-4 2 2z") + shape("M28 26l10 10-14 13-8 2 2-8z")),
    "kolourpaint": tile("#5b9df5", "#c98a10", shape("M46 13a4.500 4.500 0 0 1 5.500 6.500L36.500 38 28 30z") + shape("M25 33l8.500 8.500c1 8-6 9.500-19.500 8.500 5-3 1.500-15 11-17z")),
    "internet-mail": tile("#5b9df5", "#1d57b8", line("M39.500 32a7.500 7.500 0 1 1-15 0 7.500 7.500 0 0 1 15 0v3a5 5 0 0 0 10 0v-3a17.500 17.500 0 1 0-7 14", 4)),
    "security-high": tile("#5b9df5", "#157243", shape("M32 12l17 6v12c0 11-7 18-17 22-10-4-17-11-17-22V18z") + line("M24 32l6 6 11-12", 4.4, "CUT")),
    "preferences-desktop-effects": tile("#5b9df5", "#b57a14", line("M15 49l19-19", 5.4) + shape("M42 11q1.600 9.400 11 11-9.400 1.600-11 11-1.600-9.400-11-11 9.400-1.600 11-11z")
                                        + shape("M22 14q.9 5.100 6 6-5.100.9-6 6-.9-5.100-6-6 5.100-.9 6-6z") + shape("M46 38q.9 5.100 6 6-5.100.9-6 6-.9-5.100-6-6 5.100-.9 6-6z")),
    "preferences-desktop-locale": tile("#5b9df5", "#2468c0", line("M13 45l9.500-26h1L33 45M16.500 36.500h13", 4.4) + line("M37 27h16M45 21.500V27M49.500 27C48 36 43 42 37 45M41 31c2 6 6 11 11.500 14", 3.4)),
    "preferences-desktop-keyboard-shortcut": tile("#5b9df5", "#55616f", box(14, 14, 36, 36, 7) + line("M32 24v16M24 32h16", 4.4, "CUT")),
    "skanpage": tile("#5b9df5", "#24688f", box(17, 12, 30, 17, 3) + box(11, 32, 42, 5, 2.5) + box(17, 40, 30, 11, 3, W, 'fill-opacity=".72"')),
    "kwalletmanager": tile("#5b9df5", "#80552c", box(12, 18, 38, 29, 5) + box(36, 27.5, 18, 11, 4, "CUT") + box(38, 29.5, 16, 7, 3) + dot(43, 33, 1.8, "CUT")),
    "help-browser": tile("#5b9df5", "#2468c0", line("M23.500 24.500a8.500 8.500 0 1 1 12.500 8c-3 1.600-4 3-4 6.500", 5) + dot(32, 47.5, 3.2)),
    "hwinfo": tile("#5b9df5", "#24688f", dot(32, 18.5, 3.6) + line("M27 29h5.500v17M25.500 46.500h13", 5)),
    "accessories-character-map": tile("#5b9df5", "#5148b8", line("M16 47h10v-4.500A15 15 0 1 1 38 42.500V47h10", 4.8)),
    "usb-creator-kde": tile("#5b9df5", "#1472c4", box(20, 26, 24, 26, 5) + box(24, 12, 16, 12, 2) + box(27.5, 16, 3, 4, .5, "CUT") + box(33.5, 16, 3, 4, .5, "CUT")),
    "org.remmina.Remmina": tile("#5b9df5", "#23809a", box(12, 15, 40, 27, 4) + line("M23 28.500h17M34 22.500l6 6-6 6", 3.6, "CUT") + line("M32 43v6M23 50h18", 4)),
    "org.kde.qrca": tile("#5b9df5", "#4c5866", "".join(box(x, y, 14, 14, 3) + box(x + 4.5, y + 4.5, 5, 5, 1, "CUT") for x, y in ((15, 15), (35, 15), (15, 35)))
                         + "".join(box(x, y, 5, 5, 1) for x, y in ((35, 35), (44, 35), (39.5, 39.5), (35, 44), (44, 44)))),
    "preferences-desktop-emoticons": tile("#5b9df5", "#d07d08", dot(32, 32, 19) + dot(25, 27.5, 2.7, "CUT") + dot(39, 27.5, 2.7, "CUT") + line("M23 36.500a10.500 10.500 0 0 0 18 0", 3.4, "CUT")),
    "utilities-log-viewer": tile("#5b9df5", "#465a72", line("M15 20h.1M15 32h.1M15 44h.1", 5) + line("M24 20h25M24 32h25M24 44h16", 4.4)),
    "synaptic": tile("#5b9df5", "#80552c", shape("M32 11l18 9-18 9-18-9z") + shape("M13 24l17 8.500V53L13 44.500zM51 24l-17 8.500V53l17-8.500z", W, 'fill-opacity=".8"')),
    # LibreOffice: sheets of paper
    "libreoffice-writer": paper("#7db7ee", "#2a6fb5", line("M19 27h26M19 35h26M19 43h26M19 51h16", 3)),
    "libreoffice-calc": paper("#84cf8f", "#2f8a43", line("M19 27h26v24H19zM19 35h26M19 43h26M30 27v24", 2.8)),
    "libreoffice-impress": paper("#f6b27c", "#c2601c", line("M19 27h26v17H19zM32 44v7M26 51h12", 3)),
    "libreoffice-draw": paper("#f4d469", "#c08d10", dot(26.5, 34, 7) + box(30, 37, 15, 14, 2, W, 'fill-opacity=".8"')),
    "libreoffice-math": paper("#a7b0ba", "#1d57b8", line("M18 39h4l4 10 6-22h13", 3.2)),
    "libreoffice-startcenter": paper("#a7b0ba", "#525d68", line("M20 30h24M20 40h24M20 50h14", 3)),
}
# The mail program: an open letter. Drivers: a chip.
APPS["thunderbird"] = tile("#5b9df5", "#1d57b8", shape("M32 11l19 13.500v22a4 4 0 0 1-4 4H17a4 4 0 0 1-4-4v-22z") + box(20, 20, 24, 18, 2, "CUT") + line("M25 26h14M25 31.500h9", 2.8)
                           + line("M15 27l17 13 17-13", 3.2, "TOUCH"))
APPS["vatayana-drivers"] = tile("#5b9df5", "#24688f", line("M25 12v40M32 12v40M39 12v40M12 25h40M12 32h40M12 39h40", 3.2) + box(17.5, 17.5, 29, 29, 5) + box(25, 25, 14, 14, 3, "TOUCH"))
# The button beside Start: two windows behind each other
APPS["vatayana-all-windows"] = tile("#5b9df5", "#1d57b8", box(26, 27, 25, 20, 3.5, W, 'fill-opacity=".6"') + box(11.5, 14.5, 31, 24, 5, "#0f3f94") + box(13.5, 16.5, 27, 20, 3.5))
# What Vatayana's own apps show beside their lines, so nothing grey stands among the others there
APPS |= {
    "vatayana-options": tile("#5b9df5", "#465a72", "".join(f'<rect x="28" y="11.500" width="8" height="41" rx="2.500" fill="{W}" transform="rotate({turn} 32 32)"/>' for turn in (0, 45, 90, 135))
                             + dot(32, 32, 14.5) + dot(32, 32, 6, "CUT")),
    "vatayana-programs": tile("#5b9df5", "#1d57b8", box(11, 14, 42, 35, 5) + box(15, 23, 34, 22, 2, "CUT") + dot(17, 18.5, 1.7, "CUT") + dot(22.500, 18.5, 1.7, "CUT")
                              + shape("M27.500 27.500a1.500 1.500 0 0 1 2.300-1.300l9.500 6.300a1.500 1.500 0 0 1 0 2.600l-9.500 6.300a1.500 1.500 0 0 1-2.300-1.300z", "GLOW")),
    "vatayana-wallpaper": tile("#5b9df5", "#2468c0", box(11, 14, 42, 36, 5) + box(15, 18, 34, 28, 2, "CUT") + dot(39.5, 26, 3.8, "GLOW")
                               + line("M18 35c3.500-3.500 7-3.500 10.500 0s7 3.500 10.500 0 5-3.300 7-2.500M18 41.500c3.500-3.500 7-3.500 10.500 0s7 3.500 10.500 0 5-3.300 7-2.500", 2.8)),
    "vatayana-animations": tile("#5b9df5", "#5f45b0", box(27, 19, 25, 26, 4.5) + line("M21 21h-7M21 28h-10M21 35h-10M21 42h-7", 3.6, "GLOW")),
    "vatayana-home": tile("#5b9df5", "#27744a", line("M12.500 31.500 32 14l19.500 17.500", 5) + shape("M18 33.500 32 21l14 12.500V48a3 3 0 0 1-3 3H21a3 3 0 0 1-3-3z") + box(28, 38, 8, 13, 1, "CUT")),
    "vatayana-person": tile("#5b9df5", "#2468c0", dot(32, 23.5, 9) + shape("M14.500 50a17.500 15 0 0 1 35 0 2 2 0 0 1-2 2h-31a2 2 0 0 1-2-2z")),
    "vatayana-fingerprint": tile("#5b9df5", "#5f45b0", line("M17 38v-6a15 15 0 0 1 30 0v7M22.500 45V32a9.500 9.500 0 0 1 19 0v11M28 49.500V32a4 4 0 0 1 8 0v18", 3.4)),
    "vatayana-password": tile("#5b9df5", "#b57a14", dot(23.5, 32, 9.5) + line("M32 32h16M41.500 33v6.500M48 33v4.500", 4.8) + dot(23.5, 32, 3.6, "CUT")),
    "vatayana-calendar": tile("#5b9df5", "#24688f", box(13, 15, 38, 36, 5) + box(17, 25, 30, 22, 2, "CUT") + line("M23 12v6M41 12v6", 4.4)
                              + "".join(box(x, y, 5, 5, 1, W if x + y > 50 else "GLOW") for x in (21, 29.5, 38) for y in (28.5, 37.5))),
    "vatayana-remove": tile("#5b9df5", "#b0413a", line("M15 20h34M26.500 19v-5h11v5", 4) + shape("M18 25h28l-2 24.500a4 4 0 0 1-4 3.500H24a4 4 0 0 1-4-3.500z")
                            + line("M27 31l.8 15M37 31l-.8 15", 3, "CUT")),
    "vatayana-power": tile("#5b9df5", "#b0413a", line("M22.500 20a16 16 0 1 0 19 0M32 12v18", 5)),
    "vatayana-more-apps": tile("#5b9df5", "#1d57b8", "".join(box(x, y, 15, 15, 3.5) for x, y in ((14, 14), (35, 14), (14, 35))) + line("M42.500 35.500v14M35.500 42.500h14", 4.4, "GLOW")),
    "vatayana-ease": tile("#5b9df5", "#1d7f8c", dot(32, 15.5, 4.8) + line("M16 25l11 2.500v10l-4.500 13.500M48 25l-11 2.500v10l4.500 13.500", 4.4) + box(26, 25.5, 12, 14, 2)),
    "vatayana-locked-folder": tile("#5b9df5", "#1d57b8", shape("M12 19a4 4 0 0 1 4-4h10l5 5h17a4 4 0 0 1 4 4v22a4 4 0 0 1-4 4H16a4 4 0 0 1-4-4z") + box(24.5, 33, 15, 11, 2, "CUT")
                                   + line("M27.500 33v-3a4.500 4.500 0 0 1 9 0v3", 3, "CUT")),
    "vatayana-download": tile("#5b9df5", "#27744a", line("M32 13v23M22 27l10 10 10-10", 5) + line("M15 41v5a5 5 0 0 0 5 5h24a5 5 0 0 0 5-5v-5", 4.6)),
    "vatayana-search": tile("#5b9df5", "#2468c0", line("M40 40l11 11", 6) + '<circle cx="28.500" cy="28.500" r="13" fill="none" stroke="#ffffff" stroke-width="4.800"/>'),
    "vatayana-disk": tile("#5b9df5", "#465a72", box(16, 11, 32, 42, 5) + dot(32, 27, 11, "CUT") + dot(32, 27, 3.4) + line("M22 45h8", 3, "CUT") + dot(41, 45, 2, "CUT")),
}
# The browser: a globe
APPS["firefox"] = tile("#5b9df5", "#c9531c", dot(32, 32, 20) + '<g fill="none" stroke="CUT" stroke-width="3.200"><circle cx="32" cy="32" r="15"/>'
                       '<ellipse cx="32" cy="32" rx="6.500" ry="15"/></g>' + line("M17.500 32h29", 3.2, "TOUCH"))
for same, as_ in (("kwrite", "kate"), ("timeshift", "vatayana-restore"), ("calamares", "system-software-install"), ("org.kde.haruna", "haruna"),
                  ("org.kde.elisa", "elisa"), ("kmenuedit", "utilities-log-viewer"), ("internet-web-browser", "firefox")):
    APPS[same] = APPS[as_]
FOLDER = (fade("b", "#f2a92b", "#c67d0c") + fade("f", "#ffd873", "#f3ab2c"))
PLACES = {
    # The file manager: a golden folder with a wave from Vatayana's mark.
    "system-file-manager": svg(FOLDER, '<path d="M4 18a6 6 0 0 1 6-6h13a6 6 0 0 1 4.500 2l3 3.500H54a6 6 0 0 1 6 6V50a6 6 0 0 1-6 6H10a6 6 0 0 1-6-6z" fill="url(#b)"/>'
                               + box(10, 20.5, 44, 14, 3, W, 'fill-opacity=".9"')
                               + '<path d="M4 31a5 5 0 0 1 5-5h46a5 5 0 0 1 5 5v19a6 6 0 0 1-6 6H10a6 6 0 0 1-6-6z" fill="url(#f)"/>'
                               + line("M18 43q3.500-3.500 7 0t7 0 7 0 7 0", 3.4, "#a8640a")),
    "computer": svg(fade("s", "#f0ad3f", "#8a4a0a") + fade("m", "#5d6670", "#333a42"), box(24, 46, 16, 9, 1, "#9aa3ad") + box(17, 53, 30, 5, 2.5, "#c3cad1")
                    + '<rect x="4" y="7" width="56" height="40" rx="5" fill="url(#m)"/><rect x="8" y="11" width="48" height="32" rx="2" fill="url(#s)"/>'
                    + dot(42, 22, 4.5, "#fff2cc") + shape("M8 30q6-3.500 12 0t12 0 12 0 12 0v11a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2z", "#6b3a08")),
}


def bin_icon(full):
    waste = shape("M18 17l7-9 9 5 8-6 6 10z", "#f7ecd2") + shape("M25 8l9 5-4 4H18z", "#e2cf9f") if full else ""
    ribs = line("M24.500 27l1.500 23M32 27v23M39.500 27L38 50", 3, "#7d8893")
    return svg(fade("g", "#dfe5ea", "#a4aeb8"), waste + '<path d="M13 19h38l-3.500 36a5 5 0 0 1-5 4.500h-21a5 5 0 0 1-5-4.500z" fill="url(#g)"/>'
               + ribs + box(9, 15, 46, 6.5, 3.2, "#c3ccd4"))


# The Files app: an open blue folder, so it isn't mistaken for a folder on the desktop.
WHOLE = "M11 11h12.500a5 5 0 0 1 3.600 1.500L31 16.500h22a5 5 0 0 1 5 5v5.700a4 4 0 0 1 2 4.400l-2.600 18.200a5 5 0 0 1-5 4.200H11.600a5 5 0 0 1-5-4.200L4 31.600a4 4 0 0 1 2-4.400V16a5 5 0 0 1 5-5z"
APPS["org.kde.dolphin"] = APPS["system-file-manager"] = svg(
    fade("b", "#1a56b8", "#0f3f94") + fade("f", "#2f86ee", "#0f4fb5"),
    f'<path d="{WHOLE}" transform="translate(0 1)" fill="none" stroke="#00102e" stroke-opacity=".28" stroke-width="5" stroke-linejoin="round"/>'
    f'<path d="{WHOLE}" fill="{W}" stroke="{W}" stroke-width="3.600" stroke-linejoin="round"/>'
    '<path d="M6 16a5 5 0 0 1 5-5h12.500a5 5 0 0 1 3.600 1.500L31 16.500h22a5 5 0 0 1 5 5V49a5 5 0 0 1-5 5H11a5 5 0 0 1-5-5z" fill="url(#b)"/>'
    + box(11, 20, 42, 20, 2.5)
    + '<path d="M8 27h48a4 4 0 0 1 4 4.600l-2.600 18.200a5 5 0 0 1-5 4.200H11.600a5 5 0 0 1-5-4.200L4 31.600A4 4 0 0 1 8 27z" fill="url(#f)"/>'
    + box(23, 42, 18, 5, 2.5, GLOW))

PLACES["user-trash"], PLACES["user-trash-full"] = bin_icon(False), bin_icon(True)

# The Shift key of the on-screen keyboard (off, on, locked). They take the colour of the text around them.
ARROW, KEYS = '<path d="M12 4 4.5 12H8.5V17H15.5V12H19.5Z" fill="%s" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>', {}
for state, drawing in (("disabled", ARROW % "none"), ("enabled", ARROW % "currentColor"), ("locked", ARROW % "currentColor"
                       + '<path d="M8.5 20.5H15.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>')):
    KEYS[f"keyboard-caps-{state}"] = KEYS[f"keyboard-caps-{state}-symbolic"] = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24"><style type="text/css" id="current-color-scheme">'
        '.ColorScheme-Text { color: #232629; }</style><g class="ColorScheme-Text">' + drawing + "</g></svg>\n")

def sign(body):
    """A sign for the taskbar's right side: solid, and as dark (or light) as the text around it."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 22 22" width="22" height="22"><style type="text/css" id="current-color-scheme">'
            '.ColorScheme-Text { color: #0b2350; } .ColorScheme-NegativeText { color: #c4161c; }</style>'
            f'<g class="ColorScheme-Text" color="#0b2350">{body}</g></svg>\n')


def solid(d, more=""):
    return f'<path d="{d}" class="ColorScheme-Text" fill="currentColor" {more}/>'


def stroke(d, width=2.4, more=""):
    return (f'<path d="{d}" class="ColorScheme-Text" fill="none" stroke="currentColor" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" {more}/>')


FAINT = 'opacity=".38"'
CROSS = stroke("M15.200 15.200l5 5M20.200 15.200l-5 5", 2.3)
LOCK = solid("M14.500 16h6.500v5h-6.500z") + stroke("M16 16v-1.200a1.750 1.750 0 0 1 3.500 0V16", 1.4)
STATUS = {}


def also(drawing, *names, plain=False):
    for name in names:
        STATUS[name + "-symbolic"] = sign(drawing)
        if plain:
            STATUS[name] = sign(drawing)


SPEAKER = solid("M11 3.300v15.400a.8.8 0 0 1-1.300.6L5.300 15H2.500A1.500 1.500 0 0 1 1 13.500v-5A1.500 1.500 0 0 1 2.500 7h2.800l4.400-4.300a.8.8 0 0 1 1.300.6z")
NEAR, FAR = "M14 8a4.300 4.300 0 0 1 0 6", "M17 4.800a8.800 8.800 0 0 1 0 12.400"
also(SPEAKER + stroke("M14.500 8.200l5.600 5.600M20.100 8.200l-5.600 5.600"), "audio-volume-muted", "audio-volume-muted-blocking", plain=True)
also(SPEAKER + stroke(NEAR) + stroke(FAR, more=FAINT), "audio-volume-low", plain=True)
also(SPEAKER + stroke(NEAR) + stroke(FAR, more=FAINT), "audio-volume-medium", plain=True)
also(SPEAKER + stroke(NEAR) + stroke(FAR), "audio-volume-high", "audio-volume-high-warning", "audio-volume-high-danger", "audio-volume-overamplified", plain=True)

MICROPHONE = solid("M11 1.500a3.500 3.500 0 0 1 3.500 3.500v5.500a3.500 3.500 0 0 1-7 0V5A3.500 3.500 0 0 1 11 1.500z") + stroke("M4.500 10.500a6.500 6.500 0 0 0 13 0M11 17v3.200", 2.2)
for state in ("low", "medium", "high"):
    also(MICROPHONE, f"microphone-sensitivity-{state}", f"audio-input-microphone-{state}")
also(solid("M9 1.500a3.500 3.500 0 0 1 3.500 3.500v5.500a3.500 3.500 0 0 1-7 0V5A3.500 3.500 0 0 1 9 1.500z") + stroke("M2.500 10.500A6.500 6.500 0 0 0 11 16.700M9 17v3.200", 2.2) + CROSS,
     "microphone-sensitivity-muted", "audio-input-microphone-muted", "microphone-disabled", "microphone-hardware-disabled")

ARCS = ("M7.700 14a4.800 4.800 0 0 1 6.600 0", "M4.700 10.600a9.300 9.300 0 0 1 12.600 0", "M1.700 7.200a13.700 13.700 0 0 1 18.600 0")


def wifi(arcs, extra=""):
    return "".join(stroke(d, 2.5, "" if i < arcs else FAINT) for i, d in enumerate(ARCS)) + '<circle cx="11" cy="17.600" r="2" class="ColorScheme-Text" fill="currentColor"/>' + extra


for strength, arcs in ((0, 0), (20, 1), (25, 1), (40, 1), (50, 2), (60, 2), (75, 2), (80, 3), (100, 3)):
    also(wifi(arcs), f"network-wireless-connected-{strength:02}", f"network-wireless-connected-{strength}", f"network-wireless-{strength}")
    also(wifi(arcs, LOCK), f"network-wireless-{strength}-locked")
    also(wifi(arcs, stroke("M18.200 13.500v3.200", 2.4) + stroke("M18.200 20.200h.01", 2.6)), f"network-wireless-{strength}-limited", f"network-wireless-connected-{strength:02}-limited")
for strength, arcs in (("none", 0), ("weak", 1), ("ok", 2), ("good", 2), ("excellent", 3)):
    also(wifi(arcs), f"network-wireless-signal-{strength}")
    also(wifi(arcs, LOCK), f"network-wireless-signal-{strength}-secure")
also(wifi(3), "network-wireless", "network-wireless-connected", "network-wireless-hotspot", "network-wireless-on")
also(wifi(0, CROSS), "network-wireless-disconnected", "network-wireless-offline", "network-wireless-disabled", "network-wireless-hardware-disabled", "network-wireless-error")

SCREEN = "M3 3h16a1.500 1.500 0 0 1 1.500 1.500v9A1.500 1.500 0 0 1 19 15H3a1.500 1.500 0 0 1-1.500-1.500v-9A1.500 1.500 0 0 1 3 3z"
STAND = stroke("M11 15.500v3.500M6.500 19.500h9", 2.4)
NONE = stroke("M12.500 14H3.500a1.500 1.500 0 0 1-1.500-1.500v-8A1.500 1.500 0 0 1 3.500 3h15A1.500 1.500 0 0 1 20 4.500V12M5 19h7M8.500 14.500V19", 2.2) + CROSS
also(solid(SCREEN) + STAND, "network-wired", "network-wired-activated", "network-idle")
also(stroke("M12.500 14H3.500a1.500 1.500 0 0 1-1.500-1.500v-8A1.500 1.500 0 0 1 3.500 3h15A1.500 1.500 0 0 1 20 4.500V11M5 19h6M8.500 14.500V19", 2.2) + LOCK, "network-wired-activated-locked", "network-wired-secure", "network-vpn")
also(NONE, "network-wired-disconnected", "network-wired-unavailable", "network-wired-offline", "network-wired-error", "network-disconnected", "network-unavailable", "network-offline", "network-error")
also(solid("M11 1c1 0 1.700 1.200 1.700 2.700v4.200l7.800 5v2.300l-7.800-2.300v4.300l2.500 1.900V21L11 19.900 6.800 21v-1.900l2.500-1.900v-4.300l-7.800 2.300v-2.300l7.800-5V3.700C9.300 2.200 10 1 11 1z"),
     "network-flightmode-on", "airplane-mode")

RUNE = "M5.500 6.500l10 9L11 19.500v-17l4.500 4-10 9"
also(stroke(RUNE, 2.2), "network-bluetooth", "network-bluetooth-activated", "bluetooth-active", "bluetooth-paired", "network-wireless-bluetooth")
also(stroke("M3 6.500l9 8.500-4.200 4v-17l4.200 4-9 8.500", 2.2) + CROSS, "network-bluetooth-inactive", "bluetooth-disabled", "bluetooth-disconnected", "bluetooth-hardware-disabled")


def battery(percent, charging):
    """How full it is shows from afar. The flash stands beside the battery, not on it, so both stay clear."""
    long = 12 if charging else 17
    colour = "NegativeText" if percent <= 10 and not charging else "Text"
    level = max((long - 3.9) * percent / 100, 1.6 if percent else 0)
    return (stroke(f"M3.200 6h{long - 2.2}a1.800 1.800 0 0 1 1.800 1.800v6.400a1.800 1.800 0 0 1-1.800 1.800H3.200a1.800 1.800 0 0 1-1.800-1.800V7.800A1.800 1.800 0 0 1 3.200 6z", 1.9)
            + (f'<path d="M3.500 8.100h{level:.2f}v5.800H3.500z" class="ColorScheme-{colour}" fill="currentColor"/>' if level else "")
            + (solid("M19 4.500l-4.300 7.300h2.900l-1 5.700 4.700-7.800h-3z") if charging else stroke("M20.600 9.500v3", 1.8)))


for percent in range(0, 101, 10):
    for mode in ("", "-profile-balanced", "-profile-performance", "-profile-powersave"):
        also(battery(percent, False), f"battery-{percent:03}{mode}")
        also(battery(percent, True), f"battery-{percent:03}-charging{mode}")
    also(battery(percent, False), f"battery-level-{percent}")
    also(battery(percent, True), f"battery-level-{percent}-charging")
for name, percent in (("empty", 0), ("caution", 10), ("low", 20), ("medium", 50), ("good", 80), ("full", 100)):
    also(battery(percent, False), f"battery-{name}")
    also(battery(percent, True), f"battery-{name}-charging")
also(battery(100, True), "battery-full-charged", "battery-level-100-charged")

RAYS = "".join(stroke("M11 1.700v1.800", 2.3, f'transform="rotate({turn} 11 11)"') for turn in range(0, 360, 45))
also('<circle cx="11" cy="11" r="4.400" class="ColorScheme-Text" fill="currentColor"/>' + RAYS, "brightness-high", "brightness", "redshift-status-off", "redshift-status-day")
also(solid("M9 2.500a8.800 8.800 0 1 0 10.700 11.300A7.800 7.800 0 0 1 9 2.500z"), "redshift-status-on")
KEYBOARD = stroke("M3 5h16a1.500 1.500 0 0 1 1.500 1.500v9A1.500 1.500 0 0 1 19 17H3a1.500 1.500 0 0 1-1.500-1.500v-9A1.500 1.500 0 0 1 3 5z", 2) + stroke("M5.500 9h.01M9.200 9h.01M12.800 9h.01M16.500 9h.01M7.500 13h7", 2.2)
also(KEYBOARD, "input-keyboard", "input-keyboard-virtual", "input-keyboard-virtual-on")
also(solid("M8 1h6a1 1 0 0 1 1 1v.5h2A2 2 0 0 1 19 4.500V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V4.500a2 2 0 0 1 2-2h2V2a1 1 0 0 1 1-1zM6 7.500v1.800h10V7.500zM6 11.500v1.800h10v-1.800zM6 15.500v1.800h6v-1.800z", 'fill-rule="evenodd"'), "klipper")

BELL = "M11 2a6 6 0 0 1 6 6v4.200l1.700 2.700a1 1 0 0 1-.8 1.600H4.100a1 1 0 0 1-.8-1.600L5 12.200V8a6 6 0 0 1 6-6zM8.500 18h5a2.500 2.500 0 0 1-5 0z"
also(solid(BELL), "notification", "notifications", "notification-active", "notification-inactive", "notification-new")
also(stroke("M12.500 15.500H3.700L6 12V8a5 5 0 0 1 10 0v3.500", 2.2) + CROSS, "notification-disabled", "notifications-disabled", "notification-disabled-new")
for way, d in (("up", "M4.500 14.200l6.500-6.500 6.500 6.500"), ("down", "M4.500 7.800l6.500 6.500 6.500-6.500"), ("left", "M14.200 4.500L7.700 11l6.500 6.500"), ("right", "M7.800 4.500l6.500 6.500-6.500 6.500")):
    also(stroke(d, 2.6), f"arrow-{way}", plain=True)


def deep(drawing):
    """The same icon for light mode: dark blue with a golden symbol, which stands out on the pale taskbar."""
    def navy(found):
        red, green, b = (int(found[1][i:i + 2], 16) / 255 for i in (0, 2, 4))
        hue, light, strength = colorsys.rgb_to_hls(red, green, b)
        if light > .9 or light < .15 or strength < .5:              # white, shadows and grey stay
            return found[0]
        return "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hls_to_rgb((hue * 360 + 219) / 720, light * .56, .78))
    drawing = re.sub("#([0-9a-f]{6})", navy, drawing)
    dark = "#" + re.search('stop-color="#([0-9a-f]{6})"/></linearGradient>', drawing)[1]
    edges = f'rx="15" fill="{W}"/>', f'fill="{W}" stroke="{W}" stroke-width="3.600"'        # the edge round it stays white
    for edge in edges:
        drawing = drawing.replace(edge, edge.replace(W, "EDGE"))
    return drawing.replace(TOUCH, dark).replace(W, GOLD).replace(GLOW, GOLD).replace("EDGE", W)


def golden(drawing):
    """The same icon for dark mode: gold in place of blue. Whatever was lighter blue becomes lighter gold."""
    def gold(found):
        red, green, b = (int(found[1][i:i + 2], 16) / 255 for i in (0, 2, 4))
        hue, light, strength = colorsys.rgb_to_hls(red, green, b)
        if light > .9 or light < .15 or strength < .5:              # white, shadows and grey stay
            return found[0]
        return "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hls_to_rgb((48 - (1 - light) * 12) / 360, min(light * 1.06, 1), .84))
    # The white edge would glare on a dark desktop: a dark one does the same there
    drawing = drawing.replace(f'rx="15" fill="{W}"/>', 'rx="15" fill="#1a1206"/>').replace(f'fill="{W}" stroke="{W}" stroke-width="3.600"', 'fill="#1a1206" stroke="#1a1206" stroke-width="3.600"')
    drawing = re.sub("#([0-9a-f]{6})", gold, drawing)
    return drawing.replace(TOUCH, "#1746A8").replace(GLOW, "#12357F")


for name, base, shown in (("Vatayana", "Papirus", "Vatayana"), ("Vatayana-Dark", "Papirus-Dark", "Vatayana Dark")):
    theme = ICONS / name
    shutil.rmtree(theme, ignore_errors=True)
    for kind, icons in (("apps", APPS), ("places", PLACES), ("devices", KEYS), ("status", STATUS)):
        (theme / "scalable" / kind).mkdir(parents=True)
        for icon, drawing in icons.items():
            (theme / "scalable" / kind / f"{icon}.svg").write_text((golden if "Dark" in name else deep)(drawing) if kind == "apps" else drawing)
    (theme / "index.theme").write_text(f"""[Icon Theme]
Name={shown}
Comment=Vatayana's own app icons, with Papirus for everything else
Inherits={base},breeze,hicolor
Example=system-file-manager
FollowsColorScheme=true
DesktopDefault=48
ToolbarDefault=22
Directories=scalable/apps,scalable/places,scalable/devices,scalable/status,scalable/links

[scalable/apps]
Context=Applications
Size=64
MinSize=16
MaxSize=512
Type=Scalable

[scalable/places]
Context=Places
Size=64
MinSize=16
MaxSize=512
Type=Scalable

[scalable/devices]
Context=Devices
Size=24
MinSize=8
MaxSize=512
Type=Scalable

[scalable/status]
Context=Status
Size=22
MinSize=8
MaxSize=512
Type=Scalable

[scalable/links]
Context=Applications
Size=48
MinSize=8
MaxSize=512
Type=Scalable
""")
print(f"Drew {len(APPS) + len(PLACES) + len(STATUS)} icons for the light and dark themes.")
