#!/usr/bin/env python3
"""Makes Vatayana's own mark: a palace window of carved gold, dark lacquer and jewels, looking out over a blue sea,
with lotus flowers under it.

Run from the top folder:  python3 tools/make-mark.py [folder for a try-out]

Each part is a shape with a height. The light is worked out from the slopes, as on real metal, and the view through the
window is Vatayana's own wallpaper, with clearer blue water. Needs numpy, scipy, Pillow, rsvg-convert, and the fonts Inter and Noto Sans Devanagari.
"""
import base64, io, math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

ICONS = Path("overlay/usr/share/icons/hicolor")
SEA = "overlay/usr/share/wallpapers/Vatayana/contents/images/3840x2160.jpg"
N = 1024                    # dots along each side while working
U = N / 64                  # dots in one of the drawing's units


def curve(w, spring, tip):
    """The left side of a pointed arch that swings out, then in and up: the four points of its curve."""
    h = spring - tip
    return (32 - w, spring), (32 - w, spring - .66 * h), (32 - .16 * w, spring - .58 * h), (32, tip)


def at(points, t):
    k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
    return tuple(sum(a * p[i] for a, p in zip(k, points)) for i in (0, 1))


def arch(w, spring, tip, base):
    (x, y), a, b, top = curve(w, spring, tip)
    return (f"M{x:.2f} {base}V{y}C{a[0]:.2f} {a[1]:.2f} {b[0]:.2f} {b[1]:.2f} {top[0]} {top[1]}"
            f"C{64 - b[0]:.2f} {b[1]:.2f} {64 - a[0]:.2f} {a[1]:.2f} {64 - x:.2f} {y}V{base}z")


def scalloped(w, spring, tip, base, foils):
    """The same arch, made of small bows."""
    points = [at(curve(w, spring, tip), i / foils) for i in range(foils + 1)]
    d = f"M{points[0][0]:.2f} {base}V{points[0][1]}"
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        r = math.hypot(x2 - x1, y2 - y1) * .56
        d += f"A{r:.2f} {r:.2f} 0 0 1 {x2:.2f} {y2:.2f}"
    back = [(64 - x, y) for x, y in reversed(points)]
    for (x1, y1), (x2, y2) in zip(back, back[1:]):
        r = math.hypot(x2 - x1, y2 - y1) * .56
        d += f"A{r:.2f} {r:.2f} 0 0 1 {x2:.2f} {y2:.2f}"
    return d + f"V{base}z"


def mask(shapes):
    """Where a shape is, from 0 to 1."""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{shapes}</svg>'
    png = subprocess.run(["rsvg-convert", "-w", str(N), "-h", str(N)], input=svg.encode(), capture_output=True, check=True).stdout
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"))[..., 3] / 255.0


def solid(d, more=""):
    return f'<path d="{d}" fill="#000" {more}/>'


def line(d, width):
    return f'<path d="{d}" fill="none" stroke="#000" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>'


def rounded(m, r):
    """The height of something with round edges: r is how far in the curve goes, in units."""
    d = np.minimum(distance_transform_edt(m > .5) / U, r)
    return np.sqrt(np.maximum(r * r - (r - d) ** 2, 0))


def normals(height, soft=1.6):
    dy, dx = np.gradient(gaussian_filter(height, soft) * U)
    n = np.dstack([-dx, -dy, np.ones_like(dx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def room(n):
    """What a shiny surface mirrors: a dark room with a big window at the top left, a smaller lamp and a warm floor."""
    r = 2 * n[..., 2:] * n - np.array([0, 0, 1.0])
    x, y, z = r[..., 0], -r[..., 1], r[..., 2]
    light = .16 + .34 * smooth(-.6, .9, y) + .20 * smooth(.2, 1, z)
    big = smooth(.28, .62, -x * .62 + y * .74 + .12 * z) * (1 - .55 * smooth(.86, .99, y))
    lamp = smooth(.90, .985, x * .78 + y * .30 + z * .55)
    floor = smooth(.25, .95, -y) * .34
    return light + 1.55 * big + 1.1 * lamp, floor


def gold(n, rough):
    light, floor = room(n)
    face = np.clip(n[..., 2], 0, 1)[..., None]
    tint = np.array([1.0, .60, .13]) * face ** .6 + np.array([1.0, .78, .38]) * (1 - face ** .6)
    return (light[..., None] * tint + floor[..., None] * np.array([1.0, .34, .05])) * (.93 + .14 * rough[..., None])


def lacquer(n, deep):
    light, _floor = room(n)
    mirror = .045 + .55 * (1 - np.clip(n[..., 2], 0, 1)) ** 3
    return np.array(deep) * (.35 + .5 * light)[..., None] + (light * mirror)[..., None] * np.array([1.0, .93, .86])


def paste(picture, colour, m):
    return picture * (1 - m[..., None]) + colour * m[..., None]


def moved(m, down, right):
    """The same shape a bit lower and further right. (np.roll alone brings what leaves at one side back in at the other.)"""
    out = np.roll(m, (int(down * U), int(right * U)), (0, 1))
    out[:int(down * U)] = 0
    out[:, :int(right * U)] = 0
    return out


def shade(picture, m, down, blur, strength, only=None):
    """The shadow a part throws on what's behind it. The light comes from the top left."""
    shadow = gaussian_filter(moved(m, down, down * .6), blur * U) * strength
    if only is not None:
        shadow = shadow * only
    return picture * (1 - shadow[..., None])


def ornament():
    """Fine scrolls, laid into the lacquer in gold: a vine that climbs both sides."""
    d = ""
    for side in (1, -1):
        def p(x, y):
            return f"{32 + side * (x - 32):.2f} {y:.2f}"
        for y in (53.0, 46.6, 40.2):
            d += (f"M{p(12.6, y)}C{p(10.6, y - 1.6)} {p(10.6, y - 3.6)} {p(12.6, y - 4.4)}S{p(15.2, y - 3.0)} {p(14.0, y - 2.2)}"
                  f"M{p(12.6, y - 4.4)}q{side * -.3} -1.200 {side * .1} -2")
    return d


def render(detail=True):
    rng = np.random.default_rng(4)
    rough = gaussian_filter(rng.standard_normal((N, N)), 2.2)
    rough /= np.abs(rough).max()
    outer, opening = arch(23.5, 28.5, 7.2, 57), scalloped(13.6, 31, 15.5, 53.5, 4)
    if not detail:          # a bigger view, and one strong frame
        outer, opening = arch(23.5, 28.5, 7.2, 57), arch(17.6, 30.5, 13.4, 53.5)

    # The view: the real sea, brighter round the sun
    sea = Image.open(SEA).convert("RGB")
    k = sea.width / 3840
    wide, high = 38 * U, 43 * U
    crop = sea.crop(tuple(int(v * k) for v in (2495 - 633, 107, 2495 + 633, 107 + 1433))).resize((int(wide), int(high)), Image.LANCZOS)
    view = np.zeros((N, N, 3))
    top, left = int(12.5 * U), int(13 * U)
    photo = (np.asarray(crop) / 255.0) ** 2.0
    bright = photo @ np.array([.35, .5, .15])
    down = (np.arange(int(high)) / U + 12.5)[:, None]                     # the horizon is at 38.4
    across = (np.arange(int(wide)) / U + 13)[None, :]
    # Water: deep blue in the hollows, clear blue on the slopes, and the sun's own gold where it glints
    level = np.clip(bright / .34, 0, 1)[..., None]
    water = np.array([.004, .035, .11]) * (1 - level) + np.array([.05, .36, .72]) * level
    glint = smooth(.30, .72, bright)[..., None]
    water = water * (1 - glint) + np.array([1.5, 1.08, .60]) * glint
    # Sky: blue above, warm round the sun and along the horizon
    warm = np.exp(-((across - 32) ** 2 + (down - 27.2) ** 2) / 60) + .75 * np.exp(-((down - 38.4) / 4.6) ** 2)
    warm = np.clip(warm, 0, 1)[..., None]
    sky = np.array([.11, .34, .74]) * (1 - warm) + np.array([1.0, .66, .32]) * warm
    sky = sky * (.72 + .55 * bright / max(bright[:int(20 * U)].mean(), .01) * .5)[..., None]
    sea_starts = smooth(38.3, 38.5, down)[..., None]
    view[top:top + int(high), left:left + int(wide)] = sky * (1 - sea_starts) + water * sea_starts
    yy, xx = np.mgrid[0:N, 0:N] / U
    sun = np.exp(-(((xx - 32) ** 2 + (yy - 27.2) ** 2) / 17))
    view += sun[..., None] * np.array([1.3, 1.05, .62])

    hole = mask(solid(opening))
    whole = np.maximum(mask(solid(outer)), mask(line(outer, 3.0)))
    picture = np.zeros((N, N, 3))
    picture = paste(picture, view, hole)
    body = mask(solid(outer + opening, 'fill-rule="evenodd"'))

    # The wall round the view has depth: dark at the top left, lit by the sun at the bottom right.
    inside = np.maximum(hole - moved(hole, 1.0, .7), 0)
    picture = shade(picture, 1 - hole, .8, .9, .75, hole)
    picture = paste(picture, np.ones((N, N, 1)) * np.array([.10, .035, .015]), gaussian_filter(inside, 2) * .8)

    # Dark lacquer, a little hollow like a polished tray
    height = rounded(body, 3.2) * .22
    picture = paste(picture, lacquer(normals(height, 6), [.115, .012, .020]), body)
    if detail:
        vine = mask(line(ornament(), .62))
        picture = shade(picture, vine, .12, .12, .5, body)
        picture = paste(picture, gold(normals(rounded(vine, .3) * .8), rough), vine)

    # Everything in gold
    def moulding(picture, m, r, high=1.0, carve=None, throw=.7):
        h = rounded(m, r) * high
        if carve is not None:
            h = h * (1 + carve * smooth(.1, .8, h / (r * high)))
        picture = shade(picture, m, throw, throw * .9, .72, whole)
        return paste(picture, gold(normals(h + rough * .012), rough), m)

    rope = .20 * np.cos((xx * np.where(xx < 32, 1, -1) + yy) * 5.2) if detail else None        # twisted, like a rope
    if detail:
        bead = mask(line(arch(18.9, 29.4, 11.9, 57), 1.0))
        picture = moulding(picture, bead * whole, .5, .9, None, .35)
    picture = moulding(picture, mask(line(outer, 3.0)), 1.5, 1.0, None, .9)
    picture = moulding(picture, mask(line(arch(23.5, 28.5, 7.2, 57), 1.15)), .6, 1.0, rope, .25)
    picture = moulding(picture, mask(line(opening, 3.0 if detail else 1.6)), 1.5 if detail else .8, 1.0, None, .8)
    if detail:
        picture = moulding(picture, mask(line(opening, .9)), .45, 1.0, None, .2)

    # The sill
    for x, y, w, h, r in ((7.2, 53.6, 49.6, 3.4, .9), (4.4, 56.6, 55.2, 3.0, 1.2), (2.2, 59.2, 59.6, 4.0, 1.5)):
        m = mask(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{min(r, 1.1)}"/>')
        whole = np.maximum(whole, m)
        picture = moulding(picture, m, r, .95, None, .7)

    # The crown: a lotus, petal by petal, the middle one in front
    petals = ["M32 12.500C26 13 21.500 10.500 19.600 6.600 23.500 6.200 28 7.600 32 12.500z", "M32 12.500C38 13 42.500 10.500 44.400 6.600 40.500 6.200 36 7.600 32 12.500z",
              "M32 12.800C27.600 11.500 25 7.800 25.400 3.200 29 4.600 31.500 8 32 12.800z", "M32 12.800C36.400 11.500 39 7.800 38.600 3.200 35 4.600 32.500 8 32 12.800z",
              "M32 13C28.600 10.400 28.200 5.400 32 .8 35.800 5.400 35.400 10.400 32 13z"]
    for petal in petals:
        m = mask(solid(petal))
        whole = np.maximum(whole, m)
        picture = moulding(picture, m, 1.7, .9, None, .45)

    # Jewels: light goes in at the top left and comes out glowing at the bottom right
    stones = [(32, 8.3, 1.35, "ruby")]
    if detail:
        for t, kind in ((.30, "ruby"), (.63, "jade")):
            x, y = at(curve(18.9, 29.4, 11.9), t)
            stones += [(x, y, 1.25, kind), (64 - x, y, 1.25, kind)]
        stones += [(x, 32.6, 1.25, "jade") for x in (13.1, 50.9)]
    colours = {"ruby": ([.42, .004, .02], [1.0, .16, .14]), "jade": ([.0, .15, .12], [.18, .95, .72])}
    for x, y, r, kind in stones:
        ring = mask(f'<circle cx="{x}" cy="{y}" r="{r + .85}"/>')
        picture = moulding(picture, ring, .8, 1.0, None, .4)
        m = mask(f'<circle cx="{x}" cy="{y}" r="{r}"/>')
        dx, dy = (xx - x) / r, (yy - y) / r
        n = np.dstack([dx, dy, np.sqrt(np.clip(1 - dx * dx - dy * dy, .02, 1))])
        deep, glow = (np.array(c) for c in colours[kind])
        out = smooth(-.2, 1.1, dx * .6 + dy * .8)
        stone = deep * .8 + glow * (out ** 2)[..., None] * .85
        shine = np.exp(-((dx + .36) ** 2 + (dy + .42) ** 2) / .035)
        picture = paste(picture, stone + (shine * 1.5 + room(n)[0] * .05)[..., None], m)

    # Lotus flowers along the sill, with their leaves. The ones at the sides first, the big one in the middle last.
    def flower(picture, whole, x, y, size, simple):
        turned = lambda d, angle, wide=1.0: mask(f'<g transform="translate({x} {y}) scale({size}) rotate({angle}) scale({wide} 1)">{solid(d)}</g>')
        petal = "M0 0C-3.400 -2.600 -3.600 -7.400 0 -11.500C3.600 -7.400 3.400 -2.600 0 0z"
        rows = [(-84, .80), (84, .80), (-60, .95), (60, .95), (-34, 1), (34, 1), (0, 1.02), (-48, .74), (48, .74), (-18, .80), (18, .80)]
        for i, (angle, wide) in enumerate(rows[:7] if simple else rows):
            near = .74 if i > 6 else 1          # the inner petals are shorter, and stand in front
            m = turned(petal.replace("-11.500", f"{-11.5 * near:.2f}").replace("-7.400", f"{-7.4 * near:.2f}"), angle, wide)
            whole = np.maximum(whole, m)
            a = math.radians(angle)
            along = np.clip(((xx - x) * math.sin(a) - (yy - y) * math.cos(a)) / (11.5 * near * size), 0, 1)
            aside = ((xx - x) * math.cos(a) + (yy - y) * math.sin(a)) / (3 * size)
            n = normals(rounded(m, 1.9 * size) * .75, 3)
            lit = .50 + .62 * np.clip(-n[..., 0] * .45 - n[..., 1] * .62 + n[..., 2] * .62, 0, 1)
            tone = np.array([1.0, .80, .62]) * (1 - along)[..., None] + np.array([.94, .17, .40]) * along[..., None]
            tone = tone * (1 - .10 * np.cos(aside * 17)[..., None] * along[..., None])          # fine veins
            tone = tone * (.55 + .45 * smooth(0, .45, along))[..., None]                       # dark down where the petals meet
            picture = shade(picture, m, .28 * size, .5 * size, .55, whole)
            picture = paste(picture, tone * lit[..., None], m)
        return picture, whole

    def leaf(picture, whole, x, y, w, h, angle):
        m = mask(f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="{h}" transform="rotate({angle} {x} {y})"/>')
        whole = np.maximum(whole, m)
        n = normals(rounded(m, h * .8) * .5, 4)
        lit = .45 + .75 * np.clip(-n[..., 0] * .5 - n[..., 1] * .6 + n[..., 2] * .5, 0, 1)
        veins = 1 + .16 * np.cos(np.arctan2(yy - y, (xx - x) * h / w) * 16)
        picture = shade(picture, m, .4, .5, .6, whole)
        return paste(picture, np.array([.03, .23, .12]) * (lit * veins)[..., None] + (.10 * room(n)[0])[..., None] * np.array([.7, 1, .8]), m), whole

    for x, y, w, h, angle in ((9.5, 60.2, 6.5, 2.5, -8), (54.5, 60.2, 6.5, 2.5, 8), (22.5, 60.8, 6.2, 2.3, 6), (41.5, 60.8, 6.2, 2.3, -6)):
        picture, whole = leaf(picture, whole, x, y, w, h, angle)
    for x, y, size in ((9.2, 60.6, .62), (54.8, 60.6, .62), (20.2, 61.2, .78), (43.8, 61.2, .78), (32, 62, 1.02)):
        picture, whole = flower(picture, whole, x, y, size, not detail)

    # The sun lights the inner edge of the frame, and the air glows a little.
    glow = gaussian_filter(sun * hole, 2.2 * U)[..., None] * np.array([1.0, .62, .22])
    picture = picture + glow * .55 * whole[..., None]
    picture = picture * 1.12
    picture = np.clip((picture * (2.51 * picture + .03)) / (picture * (2.43 * picture + .59) + .14), 0, 1) ** (1 / 1.9)      # as film shows it
    alpha = np.clip(np.maximum(whole, hole), 0, 1)
    # A soft shadow on whatever it stands on
    under = gaussian_filter(moved(alpha, .5, 0), .6 * U) * .38 * (1 - alpha)
    full = alpha + under
    picture = picture * (alpha / np.maximum(full, 1e-6))[..., None]
    return Image.fromarray((np.dstack([picture, np.clip(full, 0, 1)]) * 255 + .5).astype(np.uint8), "RGBA")


def smaller(picture, size):
    return picture.resize((size, size), Image.LANCZOS)


big, plain = render(), render(detail=False)          # small sizes leave the finest work out
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ICONS
sizes = {}
for size in (16, 22, 24, 32, 48, 64, 128, 256):
    place = folder / f"{size}x{size}/apps"
    place.mkdir(parents=True, exist_ok=True)
    smaller(big if size > 40 else plain, size).save(place / "vatayana-start.png", optimize=True)
data = io.BytesIO()
smaller(big, 512).save(data, "PNG", optimize=True)
place = folder / "scalable/apps"
place.mkdir(parents=True, exist_ok=True)
(place / "vatayana-start.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 512 512"><!-- Made by tools/make-mark.py -->\n'
    f'<image width="512" height="512" xlink:href="data:image/png;base64,{base64.b64encode(data.getvalue()).decode()}"/></svg>\n')

if len(sys.argv) == 1:          # the installer, and the start-up screen
    branding = Path("overlay/etc/calamares/branding/vatayana")
    smaller(big, 512).save(branding / "icon.png", optimize=True)
    smaller(big, 160).save(branding / "logo.png", optimize=True)
    smaller(big, 180).save("overlay/usr/share/plymouth/themes/vatayana/watermark.png", optimize=True)
    sea = Image.open(SEA).convert("RGB").resize((1000, 562), Image.LANCZOS).crop((40, 100, 840, 400)).convert("RGBA")
    words = subprocess.run(["rsvg-convert"], capture_output=True, check=True, input="""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="300">
        <linearGradient id="blue" x2="0" y2="1"><stop offset="0" stop-color="#071a30" stop-opacity="0"/><stop offset=".3" stop-color="#071a30" stop-opacity=".5"/>
        <stop offset="1" stop-color="#071a30" stop-opacity=".72"/></linearGradient><rect y="125" width="800" height="175" fill="url(#blue)"/>
        <filter id="soft" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="7"/></filter>
        <text text-anchor="middle" x="400" y="199" font-family="Inter" font-size="62" font-weight="600" fill="#020b18" fill-opacity=".75" filter="url(#soft)">VatayanaOS</text>
        <g fill="#fff" font-family="Inter"><text text-anchor="middle" x="400" y="197" font-size="62" font-weight="600">Vatayana<tspan fill="#6db8ff">OS</tspan></text>
        <text text-anchor="middle" x="400" y="235" font-size="22">A familiar desktop, with a new view</text></g>
        <text text-anchor="middle" x="400" y="277" font-family="Inter, Noto Sans Devanagari" font-size="15.500" fill="#ffe9b8">Vatayana (वातायन): Sanskrit for “window” (vāta: wind, ayana: path)</text></svg>""".encode()).stdout
    sea.alpha_composite(Image.open(io.BytesIO(words)).convert("RGBA"))
    sea.alpha_composite(smaller(big, 164), (24, 74))
    sea.convert("RGB").save(branding / "welcome.png", optimize=True)
