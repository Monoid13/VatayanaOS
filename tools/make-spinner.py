#!/usr/bin/env python3
"""Draws the turning ring that shows while the computer starts."""
import math
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "overlay/usr/share/plymouth/themes/vatayana"
SIZE, FRAMES, BIG = 56, 60, 6

for frame in range(FRAMES):
    picture = Image.new("RGBA", (SIZE * BIG, SIZE * BIG), (255, 210, 122, 0))
    pen = ImageDraw.Draw(picture)
    middle, far, thick = SIZE * BIG / 2, SIZE * BIG / 2 - 5 * BIG, 2 * BIG
    start = 360 * frame / FRAMES
    # A tail that fades out over three quarters of the way round.
    for step in range(270):
        angle = math.radians(start - 270 + step)
        x, y = middle + far * math.cos(angle), middle + far * math.sin(angle)
        pen.ellipse((x - thick, y - thick, x + thick, y + thick), fill=(255, 210, 122, int(255 * (step / 269) ** 1.6)))
    picture.resize((SIZE, SIZE), Image.LANCZOS).save(OUT / f"throbber-{frame + 1:04}.png", optimize=True)
