#!/usr/bin/env python3
"""Draws Vatayana's icon theme into overlay/usr/share/icons.

Usage: python3 tools/make-icons.py

One rule keeps the set together: apps are plain tiles with a white symbol, blue in
light mode and golden in dark mode (the colours below only choose how light or deep); places (files, computer, bin) are objects; LibreOffice's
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


def tile(top, bottom, symbol, extra=""):
    """An app: a plain blue tile with a white symbol. The white edge and the shadow set it off from any picture behind it."""
    top, bottom = blue(bottom, .47), blue(bottom, .30)
    return svg(fade("t", top, bottom),
               '<rect x="2" y="4" width="60" height="59" rx="16" fill="#00102e" fill-opacity=".20"/>'
               '<rect x="2.500" y="3" width="59" height="58.500" rx="15.500" fill="#00102e" fill-opacity=".28"/>'
               f'<rect x="3" y="2.500" width="58" height="58" rx="15" fill="{W}"/>'
               f'<rect x="5" y="4.500" width="54" height="54" rx="13" fill="url(#t)"/>{symbol.replace("CUT", bottom)}{extra}')


def paper(top, bottom, symbol):
    """A LibreOffice program: a sheet of blue paper with a turned corner."""
    top, bottom = blue(bottom, .47), blue(bottom, .30)
    sheet = "M16 4h23l13 13v37a5 5 0 0 1-5 5H16a5 5 0 0 1-5-5V9a5 5 0 0 1 5-5z"
    return svg(fade("t", top, bottom),
               f'<path d="{sheet}" transform="translate(0 1)" fill="none" stroke="#00102e" stroke-opacity=".28" stroke-width="5" stroke-linejoin="round"/>'
               f'<path d="{sheet}" fill="{W}" stroke="{W}" stroke-width="3.600" stroke-linejoin="round"/><path d="{sheet}" fill="url(#t)"/>'
               f'<path d="M39 4l13 13H43a4 4 0 0 1-4-4z" fill="{W}" fill-opacity=".6"/>{symbol}')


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
    # Microsoft 365, as web apps
    "vatayana-word": tile("#5b9df5", "#1d57b8", box(17, 16, 30, 32, 4) + line("M23 25h18M23 32h18M23 39h11", 3, "CUT")),
    "vatayana-excel": tile("#4fc07f", "#157243", box(15, 17, 34, 30, 4) + line("M15 27h34M15 37h34M26.500 17v30M37.500 17v30", 2.6, "CUT")),
    "vatayana-powerpoint": tile("#ff9466", "#c9431c", line("M14 17h36", 4) + box(17, 17, 30, 22, 2) + line("M32 39v5M24 49l8-6 8 6", 3.4)
                                + line("M24 33v-4M32 33v-9M40 33v-6", 3.6, "CUT")),
    "vatayana-outlook": tile("#5cc3f7", "#1472c4", box(13, 19, 38, 27, 4) + line("M15 23l17 12 17-12", 3.2, "CUT")),
    "vatayana-onedrive": tile("#8fd0ff", "#2f86d8", shape("M21 45a9 9 0 0 1-1.500-17.900A13 13 0 0 1 44 27.500 9 9 0 0 1 43.500 45z")),
    "vatayana-teams": tile("#9a92f0", "#5148b8", shape("M17 15h21a5 5 0 0 1 5 5v11a5 5 0 0 1-5 5H26l-7 6.500V36h-2a5 5 0 0 1-5-5V20a5 5 0 0 1 5-5z")
                           + shape("M47 26a5 5 0 0 1 5 5v9a5 5 0 0 1-5 5v5.500L41 45h-8.500a5 5 0 0 1-4-2h.500L31.500 40H39a8 8 0 0 0 8-8z", W, 'fill-opacity=".72"')),
    # Everyday apps
    "plasmadiscover": tile("#ffc45a", "#d07d08", shape("M17 24h30l2.500 22a4 4 0 0 1-4 4.500h-27a4 4 0 0 1-4-4.500z") + line("M25 28v-7a7 7 0 0 1 14 0v7", 3.4)
                           + line("M25 38l5 5 9-9", 3.8, "CUT")),
    "preferences-system": tile("#9aa7b5", "#4c5866", GEAR + dot(32, 32, 14) + dot(32, 32, 6.5, "CUT")),
    "accessories-calculator": tile("#7ed0c4", "#177f74", box(17, 12, 30, 40, 5) + box(22, 17, 20, 9, 2, "CUT")
                                   + "".join(dot(x, y, 2.6, "CUT") for x in (24.5, 32, 39.5) for y in (33, 39.5, 46))),
    "utilities-terminal": tile("#5a5047", "#241c15", line("M18 22l10 10-10 10", 5) + line("M33 43h13", 5)),
    "kate": tile("#ffd76a", "#dd9a12", shape("M20 44l2.500-9.500L41 16a4 4 0 0 1 5.700 0l1.300 1.300a4 4 0 0 1 0 5.700L29.500 41.500z") + line("M18 50h28", 3.6)
                 + line("M37.500 20.500l6 6", 2.6, "CUT")),
    "utilities-system-monitor": tile("#7fd672", "#2c8a3b", line("M12 33h9l5-14 9 27 6-17 3 4h8", 4.2)),
    "gwenview": tile("#7cc7f2", "#2a7cc0", box(13, 16, 38, 32, 5) + shape("M16 43l10-13 7.500 9 5-6L48 43a2 2 0 0 1-1.500 2.500h-29A2 2 0 0 1 16 43z", "CUT")
                     + dot(41, 25, 3.8, "CUT")),
    "okular": tile("#f28a86", "#b8302f", shape("M31 19c-5-3.500-11-4-17-3v28c6-1 12-.500 17 3zM33 19c5-3.500 11-4 17-3v28c-6-1-12-.500-17 3z")),
    "spectacle": tile("#c99af0", "#7540b0", line("M15 24v-5a4 4 0 0 1 4-4h5M40 15h5a4 4 0 0 1 4 4v5M49 40v5a4 4 0 0 1-4 4h-5M24 49h-5a4 4 0 0 1-4-4v-5", 4)
                      + dot(32, 32, 9) + dot(32, 32, 4.2, "CUT")),
    "elisa": tile("#ff9fbe", "#c93468", line("M26 42V20l19-4v22", 4) + dot(21.5, 42.5, 5.5) + dot(40.5, 38.5, 5.5)),
    "haruna": tile("#ff9a7a", "#cc3f2a", shape("M24 18.500a2.500 2.500 0 0 1 3.800-2.100l19 13.400a2.700 2.700 0 0 1 0 4.400l-19 13.400A2.500 2.500 0 0 1 24 45.500z")),
    "ark": tile("#c9a47c", "#80552c", box(13, 16, 38, 11, 3) + shape("M16 30h32v15a4 4 0 0 1-4 4H20a4 4 0 0 1-4-4z") + box(27, 34, 10, 5, 2.5, "CUT")),
    "kdeconnect": tile("#6fd0c0", "#1d7f8c", box(21, 11, 22, 42, 5) + box(24.5, 17, 15, 25, 1.5, "CUT") + dot(32, 47.5, 2.2, "CUT")),
    "partitionmanager": tile("#a9b4c0", "#58646f", dot(32, 32, 18) + shape("M32 32V14a18 18 0 0 1 15.600 27z", "CUT") + dot(32, 32, 4)),
    "system-software-install": tile("#f3b24a", "#a65f06", line("M32 14v20M23 26l9 9 9-9", 5) + line("M16 39v5a5 5 0 0 0 5 5h22a5 5 0 0 0 5-5v-5", 4.6)),
    "preferences-desktop-theme": tile("#f6a3c8", "#8f4bb8", shape("M32 13c-11 0-19 8-19 18.500S21 50 31 50c3 0 4-2 3-4.500-1.200-3 .800-5.500 4-5.500h5c5 0 8-3.500 8-9C51 20 43 13 32 13z")
                                      + dot(23, 30, 3.2, "CUT") + dot(28.5, 21.5, 3.2, "CUT") + dot(38, 21.5, 3.2, "CUT") + dot(44, 29, 3.2, "CUT")),
    "vatayana-welcome": tile("#ffcf70", "#b8690c", shape("M29 13q2.500 15.500 18 18-15.500 2.500-18 18-2.500-15.500-18-18 15.500-2.500 18-18z")
                             + shape("M46 38q1.200 6.800 8 8-6.800 1.200-8 8-1.200-6.800-8-8 6.800-1.200 8-8z", W, 'fill-opacity=".85"')),
    "vatayana-onlyoffice": tile("#ffb27a", "#c4502a", shape("M32 13l19 9-19 9-19-9z") + line("M14 32l18 8.500 18-8.500", 4) + line("M14 41l18 8.500 18-8.500", 4)),
    "vatayana-restore": tile("#7fc6e8", "#24688f", line("M20 24a15.500 15.500 0 1 1-3 12M20 14v11h11", 4.6) + line("M33 24v10l7 4", 4)),
    "vatayana-backup": tile("#8fd3a0", "#27744a", box(15, 34, 34, 14, 4) + dot(42, 41, 2.6, "CUT") + line("M22 41h10", 3, "CUT")
                            + line("M32 28V14M25 20l7-7 7 7", 4.4)),
    "vatayana-updates": tile("#8fd3a0", "#27744a", line("M17 30a15.500 15.500 0 0 1 28-7M47 34a15.500 15.500 0 0 1-28 7", 4.6) + line("M46 13v11H35M18 51V40h11", 4.6)),
    "vatayana-sign-in": tile("#b7a3f2", "#5f45b0", box(17, 29, 30, 21, 4) + line("M23.500 29v-6a8.500 8.500 0 0 1 17 0v6", 4.4) + dot(32, 38, 3, "CUT") + line("M32 39v5", 3, "CUT")),
    "vatayana-manual": tile("#ffb27a", "#b8541c", shape("M12 17q11-3 18.500 2v30Q23 44 12 47zM52 17q-11-3-18.500 2v30Q41 44 52 47z")
                            + line("M17 25q5-.8 9 .8M17 32q5-.8 9 .8M47 25q-5-.8-9 .8M47 32q-5-.8-9 .8", 2.6, "CUT")),
    # Tools
    "vatayana-copy-text": tile("#a6b4ff", "#4450c0", line("M15 24v-5a4 4 0 0 1 4-4h5M40 15h5a4 4 0 0 1 4 4v5M49 40v5a4 4 0 0 1-4 4h-5M24 49h-5a4 4 0 0 1-4-4v-5", 4) + line("M24 25h16M32 25v15", 4.6)),
    "vatayana-windows": tile("#7fb6e8", "#2a5f9c", box(12, 15, 40, 27, 4) + box(17, 20, 30, 17, 1.5, "CUT") + line("M32 43v6M23 50h18", 4)),
    "vatayana-network": tile("#7cc4ff", "#2468c0", line("M14 28a26 26 0 0 1 36 0M20.500 35a17 17 0 0 1 23 0M27 41.500a8 8 0 0 1 10 0", 4.4) + dot(32, 48, 3.4)),
    "vatayana-keyboard": tile("#b4bfcc", "#55616f", box(11, 19, 42, 27, 5) + "".join(box(x, y, 5, 5, 1, "CUT") for x in (16, 24.3, 32.6, 41) for y in (24, 31)) + box(22, 38, 20, 4, 1, "CUT")),
    "org.kde.kclock": tile("#f6d58a", "#b57a14", dot(32, 32, 19) + line("M32 21v11l8 5", 4, "CUT")),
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
# The two buttons at the start of the taskbar (the big logo, "vatayana-start", comes from make-mark.py): a window with a pointed arch, and two windows behind each other
APPS["vatayana-start-button"] = tile("#5b9df5", "#1d57b8", line("M17 50V31Q17 20 32 12.500 47 20 47 31V50z", 4.4) + line("M32 14V50M18 34h28", 3.6))
APPS["vatayana-all-windows"] = tile("#5b9df5", "#1d57b8", box(26, 27, 25, 20, 3.5, W, 'fill-opacity=".6"') + box(11.5, 14.5, 31, 24, 5, "CUT") + box(13.5, 16.5, 27, 20, 3.5))
# The browser: a globe
APPS["firefox"] = tile("#5b9df5", "#1d57b8", '<g fill="none" stroke="#ffffff" stroke-width="3.400"><circle cx="32" cy="32" r="18"/>'
                       '<ellipse cx="32" cy="32" rx="8" ry="18"/><path d="M14 32h36"/></g>')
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
    + box(23, 42, 18, 5, 2.5))

PLACES["user-trash"], PLACES["user-trash-full"] = bin_icon(False), bin_icon(True)

# The Shift key of the on-screen keyboard (off, on, locked). They take the colour of the text around them.
ARROW, KEYS = '<path d="M12 4 4.5 12H8.5V17H15.5V12H19.5Z" fill="%s" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>', {}
for state, drawing in (("disabled", ARROW % "none"), ("enabled", ARROW % "currentColor"), ("locked", ARROW % "currentColor"
                       + '<path d="M8.5 20.5H15.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>')):
    KEYS[f"keyboard-caps-{state}"] = KEYS[f"keyboard-caps-{state}-symbolic"] = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24"><style type="text/css" id="current-color-scheme">'
        '.ColorScheme-Text { color: #232629; }</style><g class="ColorScheme-Text">' + drawing + "</g></svg>\n")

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
    return re.sub("#([0-9a-f]{6})", gold, drawing)


for name, base, shown in (("Vatayana", "Papirus", "Vatayana"), ("Vatayana-Dark", "Papirus-Dark", "Vatayana Dark")):
    theme = ICONS / name
    shutil.rmtree(theme, ignore_errors=True)
    for kind, icons in (("apps", APPS), ("places", PLACES), ("devices", KEYS)):
        (theme / "scalable" / kind).mkdir(parents=True)
        for icon, drawing in icons.items():
            (theme / "scalable" / kind / f"{icon}.svg").write_text(golden(drawing) if kind == "apps" and "Dark" in name else drawing)
    (theme / "index.theme").write_text(f"""[Icon Theme]
Name={shown}
Comment=Vatayana's own app icons, with Papirus for everything else
Inherits={base},breeze,hicolor
Example=system-file-manager
FollowsColorScheme=true
DesktopDefault=48
ToolbarDefault=22
Directories=scalable/apps,scalable/places,scalable/devices,scalable/links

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

[scalable/links]
Context=Applications
Size=48
MinSize=8
MaxSize=512
Type=Scalable
""")
print(f"Drew {len(APPS) + len(PLACES)} icons for the light and dark themes.")
