#!/usr/bin/env python3
"""Makes the tile of water that the moving sea is built from (sea.frag lays it down in two sizes).
Red and green: how much the water slopes to the right and ahead. Blue: its height. It repeats without a seam.

  python3 tools/make-waves.py        needs numpy and Pillow
"""
from pathlib import Path

import numpy as np
from PIL import Image

N = 512
rng = np.random.default_rng(8)
f = np.fft.fftfreq(N, 1 / N)                    # waves per tile
fx, fz = np.meshgrid(f, f)
many = np.hypot(fx, fz)
many[0, 0] = 1
towards = (fz * 0.93 + fx * 0.37) / many        # the wind blows towards us, a little across
strength = (0.10 + 0.90 * towards ** 2) / many ** 4 * (many > 4.5) * np.exp(-(many / 120) ** 4)
h = np.sqrt(strength) * (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N)))
height, right, ahead = (np.fft.ifft2(a).real for a in (h, 2j * np.pi * fx * h, 2j * np.pi * fz * h))
size = np.sqrt((right ** 2 + ahead ** 2).mean())
print("height for a tile 1 metre wide, compared with the slope: %.5f" % (height.std() / size))
layers = [right / size / 6, ahead / size / 6, height / height.std() / 8]
level = np.stack(layers[:2], -1)
left = []
while len(level) > 1:                           # how much of the slope smaller copies still show: "kept" in sea.frag
    left.append((level ** 2).sum(-1).mean() * 36)
    level = (level[::2, ::2] + level[1::2, ::2] + level[::2, 1::2] + level[1::2, 1::2]) / 4
print("kept:", ", ".join("%.3f" % x for x in left))
picture = np.clip(np.stack(layers, -1) + 0.5, 0, 1) * 255 + 0.5
Image.fromarray(picture.astype(np.uint8)).save(
    Path(__file__).parent.parent / "overlay/usr/share/plasma/wallpapers/org.vatayana.sea/contents/ui/waves.png", optimize=True)
