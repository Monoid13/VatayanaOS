#!/usr/bin/env python3
"""Draws the start-up menu of an installed system, where people choose between Vatayana and Windows.

Run from the top folder:  python3 tools/make-start-menu.py

Needs Pillow, numpy, rsvg-convert, grub-mkfont and the font Inter. The menu's layout is in theme.txt beside the pictures.
"""
import io
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path("overlay/usr/share/grub/themes/vatayana-start")
SEA = "overlay/usr/share/wallpapers/Vatayana/contents/images_dark/3840x2160.jpg"
ICONS = Path("overlay/usr/share/icons")
FONTS = Path("/usr/share/fonts/opentype/inter")
HEIGHT, CORNER = 76, 18                     # of a card. theme.txt has the same height


def drawn(svg, width, height):
    png = subprocess.run(["rsvg-convert", "-w", str(width), "-h", str(height)], input=svg.encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")


def background():
    """The night sea, darker at the top and bottom, where the words are."""
    sea = Image.open(SEA).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    y, x = np.mgrid[0:1, 0:1:1080j][1].reshape(-1, 1), np.linspace(-1, 1, 1920).reshape(1, -1)
    light = 1.02 - 0.42 * np.abs(y * 2 - 1) ** 1.6 - 0.22 * x ** 2
    picture = np.asarray(sea, float) * light[..., None]
    Image.fromarray(picture.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.2)).save(
        HERE / "background.jpg", quality=88, progressive=False, optimize=True)


def card(name, fill, edge, width):
    """GRUB draws a card from a left end, a middle that it stretches, and a right end."""
    whole = drawn(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 {HEIGHT}"><linearGradient id="f" x2="0" y2="1">'
                  f'<stop offset="0" stop-color="{fill[0]}" stop-opacity="{fill[2]}"/><stop offset="1" stop-color="{fill[1]}" stop-opacity="{fill[2]}"/></linearGradient>'
                  f'<rect x="{width / 2}" y="{width / 2}" width="{200 - width}" height="{HEIGHT - width}" rx="{CORNER - width / 2}" fill="url(#f)" '
                  f'stroke="{edge[0]}" stroke-opacity="{edge[1]}" stroke-width="{width}"/></svg>', 200, HEIGHT)
    for part, box in (("w", (0, CORNER)), ("c", (CORNER, 200 - CORNER)), ("e", (200 - CORNER, 200))):
        whole.crop((box[0], 0, box[1], HEIGHT)).save(HERE / f"{name}_{part}.png", optimize=True)


def icons():
    """GRUB looks for a picture with the name of an entry's class."""
    folder = HERE / "icons"
    folder.mkdir(parents=True, exist_ok=True)
    apps = ICONS / "Vatayana/scalable/apps"
    for name, source in (("vatayana", ICONS / "hicolor/scalable/apps/vatayana-start.svg"), ("windows", apps / "vatayana-windows.svg"),
                         ("more", apps / "vatayana-options.svg"), ("os", apps / "vatayana-disk.svg")):
        png = subprocess.run(["rsvg-convert", "-w", "56", "-h", "56", source], capture_output=True, check=True).stdout
        Image.open(io.BytesIO(png)).convert("RGBA").save(folder / f"{name}.png", optimize=True)
    logo = subprocess.run(["rsvg-convert", "-w", "112", "-h", "112", ICONS / "hicolor/scalable/apps/vatayana-start.svg"], capture_output=True, check=True).stdout
    Image.open(io.BytesIO(logo)).convert("RGBA").save(HERE / "logo.png", optimize=True)


def fonts():
    for size, kind, file in ((28, "SemiBold", "title"), (18, "Regular", "small")):
        subprocess.run(["grub-mkfont", "-s", str(size), "-n", f"Vatayana {file}", "-r", "0x20-0x17f,0x2013-0x2026", "-o", HERE / f"{file}.pf2",
                        FONTS / f"Inter-{kind}.otf"], check=True)


background()
card("card", ("#12304f", "#0a1e36", .78), ("#8fb4d8", .35), 1.5)
card("chosen", ("#ffd777", "#f2b233", 1), ("#fff1c4", .95), 2.5)
icons()
fonts()
