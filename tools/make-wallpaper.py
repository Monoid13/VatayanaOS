#!/usr/bin/env python3
"""Draws Fenestra's wallpaper: soft ribbons of light on a deep blue sky.

Usage: python3 tools/make-wallpaper.py <output.jpg> [width height]
Needs Pillow (python3-pil). The picture is original and free to use (CC0).
"""
import math
import sys

from PIL import Image, ImageDraw, ImageFilter

out = sys.argv[1]
width = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
height = int(sys.argv[3]) if len(sys.argv) > 3 else 1080

# Sky: deep navy at the top, brighter blue towards the bottom.
sky = Image.new("RGB", (width, height))
top, bottom = (6, 22, 64), (24, 110, 214)
pixels = sky.load()
for y in range(height):
    t = y / (height - 1)
    colour = tuple(int(a + (b - a) * t) for a, b in zip(top, bottom))
    for x in range(width):
        pixels[x, y] = colour

# Ribbons: a few wide, gently curving bands of light, blurred so they glow.
glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
draw = ImageDraw.Draw(glow)
ribbons = [
    # (height on screen, wave size, waves across, thickness, colour)
    (0.62, 0.10, 1.1, 0.10, (120, 200, 255, 120)),
    (0.70, 0.08, 0.8, 0.07, (180, 230, 255, 110)),
    (0.55, 0.12, 1.4, 0.05, (90, 160, 255, 90)),
    (0.78, 0.06, 1.0, 0.04, (230, 245, 255, 120)),
]
for centre, wave, cycles, thickness, colour in ribbons:
    points_top, points_bottom = [], []
    for step in range(0, width + 20, 20):
        phase = step / width * cycles * 2 * math.pi
        y = (centre + wave * math.sin(phase + centre * 7)) * height
        half = thickness * height * (0.6 + 0.4 * math.sin(phase * 0.7 + 1)) / 2
        points_top.append((step, y - half))
        points_bottom.append((step, y + half))
    draw.polygon(points_top + points_bottom[::-1], fill=colour)
glow = glow.filter(ImageFilter.GaussianBlur(radius=height * 0.03))

picture = Image.alpha_composite(sky.convert("RGBA"), glow).convert("RGB")
picture.save(out, quality=90)
print(f"Saved {out} ({width}x{height})")
