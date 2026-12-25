#!/usr/bin/env python3
"""Draws the Terminal's background: a night sky with fine golden stars, a moon and a lotus on the water. Needs rsvg-convert.

  python3 tools/make-terminal.py        from the top folder

It's faint on purpose: the text on top must stay easy to read, so nothing is much lighter than the sky itself.
"""
import math
import random
import subprocess

OUT = "overlay/usr/share/konsole/vatayana-night.png"
WIDTH, HEIGHT = 1920, 1200
GOLD = "#e9b84e"
draw = random.Random(7)


def petal(x, y, length, width, angle, strength):
    """One petal that grows from x, y. The angle is from straight up."""
    w = width / 2
    return (f'<path transform="translate({x} {y}) rotate({angle})" d="M0 0C{-w} {-length * .28} {-w} {-length * .66} 0 {-length}C{w} {-length * .66} {w} {-length * .28} 0 0z" '
            f'fill="url(#petal)" fill-opacity="{strength}" stroke="{GOLD}" stroke-opacity="{strength}" stroke-width="2"/>'
            f'<path transform="translate({x} {y}) rotate({angle})" d="M0 {-length * .12}V{-length * .74}" stroke="{GOLD}" stroke-opacity="{strength * .5}" stroke-width="1.2"/>')


def lotus(x, y, size, strength):
    outer = [(-78, .74), (78, .74), (-58, .88), (58, .88), (-36, .97), (36, .97), (-17, 1.03), (17, 1.03), (0, 1.08)]
    return "".join(petal(x, y, size * long, size * .42, angle, strength) for angle, long in outer)


stars = ""
for _ in range(190):
    x, y = draw.uniform(0, WIDTH), HEIGHT * .74 * draw.random() ** 1.3
    stars += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{draw.uniform(.7, 1.7):.1f}" fill="{draw.choice(("#ffffff", "#bcd8ff", "#ffe3a0"))}" fill-opacity="{draw.uniform(.12, .42):.2f}"/>'
for _ in range(9):                                      # a few that sparkle
    x, y, r = draw.uniform(WIDTH * .3, WIDTH), HEIGHT * .55 * draw.random(), draw.uniform(6, 12)
    k = r * .13
    stars += (f'<path transform="translate({x:.0f} {y:.0f})" d="M0 {-r}Q{k} {-k} {r} 0Q{k} {k} 0 {r}Q{-k} {k} {-r} 0Q{-k} {-k} 0 {-r}z" '
              f'fill="#ffe3a0" fill-opacity="{draw.uniform(.3, .5):.2f}"/>')

mx, my, level = WIDTH - 330, 300, HEIGHT - 250
moon = (f'<circle cx="{mx}" cy="{my}" r="420" fill="url(#halo)"/>'
        + "".join(f'<circle cx="{mx}" cy="{my}" r="{r}" fill="none" stroke="{GOLD}" stroke-opacity="{a}" stroke-width="{w}"/>' for r, a, w in ((150, .34, 2), (164, .18, 1.2), (196, .10, 1)))
        + "".join(f'<circle cx="{mx + 180 * math.cos(t):.1f}" cy="{my + 180 * math.sin(t):.1f}" r="2.600" fill="{GOLD}" fill-opacity=".26"/>' for t in (math.tau * n / 36 for n in range(36)))
        + f'<circle cx="{mx}" cy="{my}" r="150" fill="{GOLD}" fill-opacity=".045"/>')

water = f'<rect y="{level}" width="{WIDTH}" height="{HEIGHT - level}" fill="url(#water)"/>'
for n in range(46):                                     # light on the ripples, below the moon
    depth = (n / 46) ** 1.5
    y = level + 6 + depth * (HEIGHT - level - 10)
    long = draw.uniform(18, 70) * (1 + 2.4 * depth)
    x = mx + draw.gauss(0, 60 + 240 * depth)
    water += (f'<path d="M{x - long:.0f} {y:.0f}q{long / 2:.0f} {-3 - 4 * depth:.0f} {long:.0f} 0t{long:.0f} 0" fill="none" stroke="{GOLD}" '
              f'stroke-opacity="{draw.uniform(.10, .26):.2f}" stroke-width="{1 + 1.6 * depth:.1f}" stroke-linecap="round"/>')

flowers = ""
for x, y, size, strength in ((WIDTH - 330, HEIGHT - 120, 190, .36), (WIDTH - 610, HEIGHT - 92, 104, .26), (WIDTH - 108, HEIGHT - 70, 120, .26)):
    flowers += (f'<ellipse cx="{x}" cy="{y + 4}" rx="{size * 1.15}" ry="{size * .13}" fill="none" stroke="{GOLD}" stroke-opacity="{strength * .55}" stroke-width="1.500"/>'
                f'<g transform="translate(0 {2 * y + 8}) scale(1 -1)" opacity=".22">{lotus(x, y, size * .6, strength)}</g>' + lotus(x, y, size, strength))

picture = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1130"/><stop offset=".8" stop-color="#0f1c49"/><stop offset="1" stop-color="#0c1539"/></linearGradient>
<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#142a63"/><stop offset="1" stop-color="#091030"/></linearGradient>
<linearGradient id="petal" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GOLD}" stop-opacity=".55"/><stop offset="1" stop-color="#3c62b8" stop-opacity=".25"/></linearGradient>
<radialGradient id="halo"><stop offset="0" stop-color="#6e9cff" stop-opacity=".20"/><stop offset="1" stop-color="#6e9cff" stop-opacity="0"/></radialGradient>
</defs>
<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#sky)"/>{stars}{moon}{water}{flowers}</svg>'''
subprocess.run(["rsvg-convert", "-o", OUT], input=picture.encode(), check=True)
