#!/usr/bin/env python3
"""Renders Vatayana's wallpaper: a blue sea under a golden sky, or the same sea by moonlight.

Usage: python3 tools/make-wallpaper.py <output.jpg> [width height [supersampling [night]]]
Needs Pillow and NumPy (python3-pil, python3-numpy).

It's a small ray tracer. The sea is a simulated one: thousands of waves whose
sizes follow the pattern wind makes on real water (Tessendorf's method, used in
films). For each dot in the picture we follow the line of sight to the water,
then work out what light that bit of water sends back: reflected sky, glints of
the sun, and a glow through the wave tops. The sky is golden near the horizon and blue high up,
out of the picture. That's where the water gets its blue from, as at a real sunset.
The picture is original and free to use (CC0).
"""
import sys

import numpy as np
from PIL import Image

out = sys.argv[1]
width = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
height = int(sys.argv[3]) if len(sys.argv) > 3 else 1080
quality = float(sys.argv[4]) if len(sys.argv) > 4 else 1.5

night = "night" in sys.argv[5:]

EYE = 2.6                        # camera height above the water, in metres
HORIZON = 0.40                   # how far down the picture the horizon is
FIELD = 1.15                     # width of view (at a distance of 1)
SUN = np.array([0.155, 0.098, 1.0])   # direction of the sun: right, up, ahead
SUN = (SUN / np.linalg.norm(SUN)).astype(np.float32)
rng = np.random.default_rng(21)


# --- The sea -----------------------------------------------------------------

class Waves:
    """One tile of sea, `size` metres across, holding waves from `longest` to `shortest` metres."""

    def __init__(self, size, longest, shortest, wind, steepness, n=1024):
        self.size, self.n = size, n
        k = 2 * np.pi * np.fft.fftfreq(n, size / n)
        kx, kz = np.meshgrid(k, k)
        length = np.hypot(kx, kz)
        length[0, 0] = 1
        big = wind ** 2 / 9.81
        spectrum = np.exp(-1 / (length * big) ** 2) / length ** 4
        towards = (kx * 0.38 + kz * -0.925) / length          # the wind blows towards us, a little across
        spectrum *= 0.12 + 0.88 * towards ** 2
        spectrum *= (length > 2 * np.pi / longest) & (length <= 2 * np.pi / shortest)
        noise = rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))
        h = np.sqrt(spectrum) * noise
        h[0, 0] = 0
        slope_x, slope_z = np.fft.ifft2(1j * kx * h).real, np.fft.ifft2(1j * kz * h).real
        scale = steepness / np.sqrt((slope_x ** 2 + slope_z ** 2).mean())
        height_map = np.fft.ifft2(h).real * scale
        slope_x, slope_z = slope_x * scale, slope_z * scale
        # Smaller and smaller copies, for water further away. The last layer remembers
        # how rough the detail was, so distant water still glitters as it should.
        level = np.stack([height_map, slope_x, slope_z, slope_x ** 2 + slope_z ** 2], -1).astype(np.float32)
        self.levels = [level]
        while level.shape[0] > 4:
            level = (level[::2, ::2] + level[1::2, ::2] + level[::2, 1::2] + level[1::2, 1::2]) / 4
            self.levels.append(level)

    def look_up(self, x, z, footprint, only_height=False):
        wanted = np.clip(np.log2(np.maximum(footprint * self.n / self.size, 1)), 0, len(self.levels) - 1.001)
        low = wanted.astype(np.int8)
        part = (wanted - low).astype(np.float32)
        result = np.zeros(x.shape + (1 if only_height else 4,), np.float32)
        for i in range(int(low.min()), int(low.max()) + 2):
            for chosen, weight in ((low == i, 1 - part), (low == i - 1, part)):
                if chosen.any():
                    result[chosen] += self.sample(i, x[chosen], z[chosen], only_height) * weight[chosen][:, None]
        return result

    def sample(self, i, x, z, only_height):
        level = self.levels[i][..., :1] if only_height else self.levels[i]
        n = level.shape[0]
        u, v = x / self.size * n - 0.5, z / self.size * n - 0.5
        u0, v0 = np.floor(u), np.floor(v)
        fu, fv = (u - u0).astype(np.float32)[:, None], (v - v0).astype(np.float32)[:, None]
        # Smooth between samples, so no square edges show.
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        u0, v0 = u0.astype(np.int64) % n, v0.astype(np.int64) % n
        u1, v1 = (u0 + 1) % n, (v0 + 1) % n
        return ((level[v0, u0] * (1 - fu) + level[v0, u1] * fu) * (1 - fv)
                + (level[v1, u0] * (1 - fu) + level[v1, u1] * fu) * fv)


# Swell, waves, and ripples. The tile sizes don't divide evenly, so nothing visibly repeats.
sea = [Waves(173.0, 60, 7, 8.5, 0.085), Waves(37.7, 7, 0.9, 7, 0.125), Waves(6.13, 0.9, 0.035, 6, 0.135)]


# --- The sky ------------------------------------------------------------------

# Every light in the scene, by day and by night: (day, night).
def pick(day, dark):
    return np.array(dark if night else day)


LOW, HIGH = pick([1.25, 0.76, 0.32], [0.150, 0.185, 0.270]), pick([0.30, 0.21, 0.17], [0.010, 0.017, 0.042])
GLOW, CLOUD = pick([1.5, 0.90, 0.36], [0.52, 0.43, 0.27]), pick([1.65, 0.98, 0.50], [0.34, 0.31, 0.27])
DISC, GLINT = pick([26, 19, 9.5], [5.2, 4.5, 3.1]), pick([3.1, 2.1, 1.0], [1.45, 1.20, 0.76])
DEEP, THROUGH = pick([0.012, 0.075, 0.135], [0.0030, 0.0060, 0.0130]), pick([0.10, 0.30, 0.36], [0.030, 0.042, 0.060])
OVERHEAD = np.array([0.22, 0.50, 0.90])                             # high up, by day
BALANCE = pick([0.60, 0.55, 0.50], [0.80, 0.755, 0.74])         # exposure and colour balance


def smooth_noise(x, y, table=rng.random((256, 256)).astype(np.float32)):
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    x0, y0 = x0.astype(np.int64) % 256, y0.astype(np.int64) % 256
    x1, y1 = (x0 + 1) % 256, (y0 + 1) % 256
    return ((table[y0, x0] * (1 - fx) + table[y0, x1] * fx) * (1 - fy)
            + (table[y1, x0] * (1 - fx) + table[y1, x1] * fx) * fy)


def sky(d, clouds=True):
    """The colour of the sky in direction d (light amounts, not screen colours)."""
    up = np.clip(d[..., 1], 0, 1)
    toward = np.clip((d * SUN).sum(-1), 0, 1)
    t = np.sqrt(up)[..., None]
    colour = LOW * np.exp(-3.1 * t) + HIGH * (1 - np.exp(-3.1 * t))
    colour = colour * (0.55 + 0.75 * toward ** 6)[..., None]
    if not night:
        high = np.clip((up - 0.08) / 0.42, 0, 1)
        high = (high * high * (3 - 2 * high))[..., None]
        colour = colour * (1 - high) + OVERHEAD * high
    colour += GLOW * (toward ** 90 * 0.55 + toward ** 900 * 1.6)[..., None]
    if clouds:
        # Thin, high streaks of cloud, lit from below by the sun.
        distance = 1 / (up + 0.10)
        x, y = d[..., 0] * distance * 1.5, distance * 2.6
        n = sum(smooth_noise(x * 2 ** i + 17 * i, y * 2 ** i * 1.9 + 9 * i) / 2 ** (i + 1) for i in range(6))
        cover = np.clip((n - 0.50) * 3.6, 0, 1) ** 1.3 * np.clip(up * 11, 0, 1)
        lit = CLOUD * (0.30 + 0.95 * toward ** 14)[..., None]
        colour = colour * (1 - 0.62 * cover[..., None]) + lit * 0.62 * cover[..., None]
    return colour


# --- Following the light, one band of the picture at a time -----------------------

W, H = int(width * quality), int(height * quality)
dot = FIELD / W


def render(top, bottom):
    px = (np.arange(W) + 0.5) / W - 0.5
    py = (np.arange(top, bottom) + 0.5) / H
    dx, dy = np.meshgrid(px * FIELD, -(py - HORIZON) * FIELD * H / W)
    d = np.stack([dx, dy, np.ones_like(dx)], -1).astype(np.float32)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)

    picture = sky(d)
    edge = np.arccos(np.clip((d * SUN).sum(-1), -1, 1))
    disc = np.clip((0.0235 - edge) / (1.5 * dot) + 0.5, 0, 1)[..., None]
    picture = picture * (1 - disc) + DISC * disc

    hits = d[..., 1] < -0.0004
    if hits.any():
        ray = d[hits]
        # Walk along the line of sight until it dips below the waves, then home in.
        near = np.maximum((EYE - 1.1) / -ray[:, 1], 0.5)
        far = (EYE + 1.1) / -ray[:, 1]

        def above(t, detail):
            x, z = ray[:, 0] * t, ray[:, 2] * t
            foot = t * dot * 2
            return EYE + ray[:, 1] * t - sum(w.look_up(x, z, foot, True)[:, 0] for w in sea[:detail])

        a, b, found = near.copy(), far.copy(), np.zeros(len(ray), bool)
        steps = 22
        before = near
        for s in range(1, steps + 1):
            t = near + (far - near) * s / steps
            under = (above(t, 2) < 0) & ~found
            a[under], b[under] = before[under], t[under]
            found |= under
            before = t
        for _ in range(7):
            middle = (a + b) / 2
            under = above(middle, 2) < 0
            b = np.where(under, middle, b)
            a = np.where(under, a, middle)
        t = (a + b) / 2
        x, z = ray[:, 0] * t, ray[:, 2] * t

        # A dot covers a long thin strip of distant water; use a size in between.
        foot = t * dot / np.sqrt(np.clip(-ray[:, 1], 0.004, 1)) * 0.75
        info = [w.look_up(x, z, foot) for w in sea]
        h = sum(i[:, 0] for i in info)
        sx, sz = sum(i[:, 1] for i in info), sum(i[:, 2] for i in info)
        rough = sum(np.maximum(i[:, 3] - i[:, 1] ** 2 - i[:, 2] ** 2, 0) for i in info) + 0.00035

        n = np.stack([-sx, np.ones_like(sx), -sz], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        facing = -(ray * n).sum(-1)
        # Wave backs we can't really see: turn them until they just face us.
        n += ray * -np.minimum(facing - 0.03, 0)[:, None] * -1
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        facing = np.clip(-(ray * n).sum(-1), 0.02, 1)

        mirror = 0.02 + 0.98 * (1 - facing) ** 5 / (1 + 9 * rough)     # rough water mirrors less
        bounce = ray + 2 * facing[:, None] * n
        bounce[:, 1] = np.abs(bounce[:, 1]) + np.sqrt(rough) * 0.35
        bounce /= np.linalg.norm(bounce, axis=-1, keepdims=True)
        reflected = sky(bounce)

        # Glints: how many of the tiny facets in this dot point the sun at us?
        half = SUN - ray
        half /= np.linalg.norm(half, axis=-1, keepdims=True)
        c = np.clip((half * n).sum(-1), 0.01, 1)
        spread = rough + 0.0009
        facets = np.exp(-(1 / c ** 2 - 1) / spread) / (np.pi * spread * c ** 4)
        glint = facets * (0.02 + 0.98 * (1 - np.clip((half * SUN).sum(-1), 0, 1)) ** 5) / (4 * np.maximum(facing, 0.09))
        glint = np.minimum(glint * 0.16, 14)

        # Light from inside the water: blue, glowing where the sun shines through a crest.
        behind = np.clip((ray * SUN).sum(-1), 0, 1) ** 4
        through = np.clip(h * 0.9 + 0.28, 0, 1.2) * behind * np.clip(0.35 + sz * 1.6, 0, 1)
        body = DEEP + THROUGH * through[:, None]

        light = body * (1 - mirror[:, None]) + reflected * mirror[:, None] + GLINT * glint[:, None]
        haze = (1 - np.exp(-t / 900))[:, None]
        flat = ray * np.array([1, 0, 1], np.float32) + np.array([0, 0.012, 0], np.float32)
        light = light * (1 - haze) + sky(flat / np.linalg.norm(flat, axis=-1, keepdims=True), False) * 0.86 * haze
        picture[hits] = light
    return picture.astype(np.float32)


band = max(1, 2_000_000 // W)
light = np.concatenate([render(top, min(top + band, H)) for top in range(0, H, band)])


# --- Developing the photo ---------------------------------------------------------

def shrink(a, w, h):
    return np.stack([np.asarray(Image.fromarray(a[..., c]).resize((w, h), Image.BOX)) for c in range(3)], -1)


light = np.minimum(light, 30)
light = shrink(light, width, height)
if night:                        # a few faint stars, fewer near the moon and the horizon
    for _ in range(260):
        sx, sy = rng.integers(0, width), int(rng.power(0.8) * HORIZON * 0.86 * height)
        far = np.hypot((sx / width - 0.5) * FIELD - SUN[0] / SUN[2], (HORIZON - sy / height) * FIELD * height / width - SUN[1] / SUN[2])
        if far > 0.16:
            light[sy, sx] += rng.uniform(0.05, 0.42) ** 1.3 * np.array([1, 0.97, 0.9]) * min(far * 2.2, 1)
# A lens spreads very bright light a little: a soft glow round the sun and glints.
bright = np.maximum(light - 1.1, 0)
for part, strength in ((160, 0.10), (40, 0.05)):
    small = shrink(bright, max(width // (1920 // part * 4), 8), max(height // (1920 // part * 4), 8))
    light += np.stack([np.asarray(Image.fromarray(small[..., c]).resize((width, height), Image.BICUBIC))
                       for c in range(3)], -1).clip(0) * strength
light = light * BALANCE
film = (light * (2.51 * light + 0.03)) / (light * (2.43 * light + 0.59) + 0.14)      # film-like response
film = np.clip(film, 0, 1) ** (1 / 2.2)
film += rng.normal(0, 0.0045, (height, width, 1))
Image.fromarray((np.clip(film, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out, quality=91)
print(f"Saved {out} ({width}x{height})")
