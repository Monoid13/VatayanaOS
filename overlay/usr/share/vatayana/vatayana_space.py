"""What the calculator's 3D graph works out, without any window: nets of small pieces for surfaces, curves in space, and what's worth knowing about them.

Everything ends up in a cube from −1 to 1. vatayana_spaceview.py turns the cube and draws it. tools/test-space.py checks it all.
"""
import math

import vatayana_graph as graph

NAN = math.nan
LIGHT = (-.42, -.54, .73)               # where the light comes from: from the front, the left and above


class Box:
    """The part of space that's shown: from where to where on each axis."""

    def __init__(self, ends=((-5.0, 5.0), (-5.0, 5.0), (-5.0, 5.0))):
        self.ends = tuple((float(a), float(b)) for a, b in ends)
        self.middle = tuple((a + b) / 2 for a, b in self.ends)
        self.half = tuple((b - a) / 2 for a, b in self.ends)

    def inside(self, point):
        """In the cube from −1 to 1."""
        return tuple((v - m) / h for v, m, h in zip(point, self.middle, self.half))

    def outside(self, point):
        """Back to the real numbers."""
        return tuple(m + v * h for v, m, h in zip(point, self.middle, self.half))


class Scene:
    """Corners, and what's between them: small faces, pieces of lines, and points."""

    def __init__(self, box):
        self.box, self.corners, self.faces, self.lines, self.dots, self.edges = box, [], [], [], [], {}
        self.outward = {}               # for closed shapes: which way round a face goes, seen from outside

    def corner(self, point):
        self.corners.append(point)
        return len(self.corners) - 1

    def face(self, places, item, rims=()):
        """A flat piece: its corners, its light and which lines of the net run along it (as pairs of corners)."""
        a, b, c = self.corners[places[0]], self.corners[places[1]], self.corners[places[2]]
        d = self.corners[places[3]] if len(places) > 3 else a
        ux, uy, uz, vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2], d[0] - b[0], d[1] - b[1], d[2] - b[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        size = math.sqrt(nx * nx + ny * ny + nz * nz)
        light = abs(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / size if size > 1e-15 else .5
        high = sum(self.corners[i][2] for i in places) / len(places)
        self.faces.append((places, item, min(1.0, light), min(1.0, max(0.0, (high + 1) / 2))))
        if rims:
            self.edges[len(self.faces) - 1] = rims

    def close(self):
        """A ball or a ring has no rim: its far side is never seen, and needn't be drawn. Finds these shapes, and which way out is."""
        same, corners, pieces = {}, self.corners, {}
        one = [same.setdefault((round(x, 5), round(y, 5), round(z, 5)), i) for i, (x, y, z) in enumerate(corners)]
        for at, (places, item, _light, _high) in enumerate(self.faces):
            pieces.setdefault(item, []).append((at, [one[i] for i in places]))
        for faces in pieces.values():
            rims = {}
            for at, places in faces:
                for a, b in zip(places, places[1:] + places[:1]):
                    if a != b:
                        rims.setdefault((min(a, b), max(a, b)), []).append((at, a < b))
            if any(len(two) != 2 or two[0][0] == two[1][0] for two in rims.values()):
                continue                                    # it has a rim somewhere, so one can look inside
            beside, way = {}, {}
            for (one_, ahead), (other, ahead_) in rims.values():
                beside.setdefault(one_, []).append((other, ahead != ahead_))
                beside.setdefault(other, []).append((one_, ahead != ahead_))
            rings = dict(faces)
            for first, _places in faces:
                if first in way or first not in beside:
                    continue
                way[first], found, size = 1, [first], 0.0
                for at in found:
                    a, *others = rings[at]
                    for b, c in zip(others, others[1:]):
                        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners[a], corners[b], corners[c]
                        size += way[at] * (ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx))
                    for other, alike in beside[at]:
                        if other not in way:
                            way[other] = way[at] if alike else -way[at]
                            found.append(other)
                        elif way[other] != (way[at] if alike else -way[at]):
                            size = math.nan                 # inside and outside are the same, as in a Klein bottle
                self.outward |= {at: way[at] if size > 0 else -way[at] for at in found if size - size == 0 and size}

    def soften(self):
        """Light that goes smoothly from one face to the next, instead of one light for each."""
        sums, corners, same = {}, self.corners, {}
        one = [same.setdefault((round(x, 6), round(y, 6), round(z, 6)), i) for i, (x, y, z) in enumerate(corners)]             # pieces side by side don't always share their corners
        for places, item, _light, _high in self.faces:
            a, b, c = corners[places[0]], corners[places[1]], corners[places[2]]
            d = corners[places[3]] if len(places) > 3 else a
            ux, uy, uz, vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2], d[0] - b[0], d[1] - b[1], d[2] - b[2]
            n = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            for i in [one[i] for i in places]:
                if i in sums:
                    m = sums[i]
                    side = -1 if m[0] * n[0] + m[1] * n[1] + m[2] * n[2] < 0 else 1
                    m[0] += side * n[0]
                    m[1] += side * n[1]
                    m[2] += side * n[2]
                else:
                    sums[i] = list(n)
        lights = {}
        for i, (x, y, z) in sums.items():
            size = math.sqrt(x * x + y * y + z * z)
            lights[i] = abs(x * LIGHT[0] + y * LIGHT[1] + z * LIGHT[2]) / size if size > 1e-15 else .5
        self.faces = [(places, item, sum([lights[one[i]] for i in places]) / len(places), high) for places, item, _light, high in self.faces]

    def split(self, item, other):
        """Cuts the faces of one line where another surface goes through them, so that each piece is wholly before or behind it."""
        corners, values, out, edges = self.corners, {}, [], {}
        outside = self.box.outside
        for at, (places, owner, light, high) in enumerate(self.faces):
            rims = self.edges.get(at)
            if owner != item:
                pieces = [places]
            else:
                for i in places:
                    if i not in values:
                        values[i] = other(*outside(corners[i]))
                here = [values[i] for i in places]
                if min(here) < 0 < max(here):               # never true with a nan
                    one, two = [], []
                    for k, i in enumerate(places):
                        j = places[k - 1]
                        v, w = values[j], values[i]
                        if v < 0 < w or w < 0 < v:
                            share = v / (v - w)
                            new = self.corner(tuple(p + share * (q - p) for p, q in zip(corners[j], corners[i])))
                            values[new] = 0.0
                            one.append(new)
                            two.append(new)
                        if w >= 0:
                            one.append(i)
                        if w <= 0:
                            two.append(i)
                    pieces = [tuple(piece) for piece in (one, two) if len(piece) > 2]
                else:
                    pieces = [places]
            for piece in pieces:
                if rims:
                    kept = rims if len(pieces) == 1 else [rim for rim in rims if rim[0] in piece and rim[1] in piece]
                    if kept:
                        edges[len(out)] = kept
                out.append((piece, item if owner == item else owner, light, high))
        self.faces, self.edges = out, edges

    def polygon(self, points, item, rims=()):
        """A piece that may stick out of the cube: only what's inside is kept."""
        if any(not -1.0000001 <= v <= 1.0000001 for point in points for v in point):
            rims = [piece for a, b in rims if (piece := shortened(points[a], points[b]))]
            points = clipped(points)
            if len(points) > 2:
                self.face(tuple(self.corner(point) for point in points), item, tuple((self.corner(a), self.corner(b)) for a, b in rims))
        elif len(points) > 2:
            places = tuple(self.corner(point) for point in points)
            self.face(places, item, tuple((places[a], places[b]) for a, b in rims))

    def curve(self, points, item, wide=1.0, shadow=False):
        """A line in space. What's outside the cube is left out."""
        before = None
        for point in points:
            good = point is not None and all(v == v for v in point)
            if before is not None and good:
                piece = shortened(before, point)
                if piece:
                    self.lines.append((self.corner(piece[0]), self.corner(piece[1]), item, wide, shadow))
            before = point if good else None

    def dot(self, point, item, text="", big=False):
        if all(-1.0001 <= v <= 1.0001 for v in point):
            self.dots.append((self.corner(point), item, text, big))


def clipped(points):
    """The part of a flat piece that's inside the cube."""
    for axis in range(3):
        for side in (1, -1):
            if not points:
                return []
            out = []
            for i, now in enumerate(points):
                before = points[i - 1]
                a, b = 1 - side * before[axis], 1 - side * now[axis]
                if (a >= 0) != (b >= 0):
                    share = a / (a - b)
                    out.append(tuple(side if k == axis else v + share * (w - v) for k, (v, w) in enumerate(zip(before, now))))
                if b >= 0:
                    out.append(now)
            points = out
    return points


def shortened(a, b):
    """The part of a line that's inside the cube, or None."""
    start, end = 0.0, 1.0
    for v, w in zip(a, b):
        if v == w:
            if not -1 <= v <= 1:
                return None
            continue
        one, two = sorted(((-1 - v) / (w - v), (1 - v) / (w - v)))
        start, end = max(start, one), min(end, two)
    if start >= end:
        return None
    if start == 0 and end == 1:
        return a, b
    return tuple(tuple(v + share * (w - v) for v, w in zip(a, b)) for share in (start, end))


# Surfaces

def sheet(scene, work, axis, item, size, every=4):
    """z = f(x, y), or the same with x or y on its own side: a net over the floor."""
    box = scene.box
    one, two = [k for k in range(3) if k != axis]
    us, vs = ([box.ends[k][0] + 2 * box.half[k] * i / size for i in range(size + 1)] for k in (one, two))
    middle, half = box.middle[axis], box.half[axis]

    def point(u, v, w):
        out = [0.0] * 3
        out[one], out[two], out[axis] = (u - box.middle[one]) / box.half[one], (v - box.middle[two]) / box.half[two], (w - middle) / half
        return tuple(out)
    rows, places = [], {}
    for v in vs:
        rows.append([w if w - w == 0 else NAN for w in work.row(us, v)])

    def place(i, j):
        if (i, j) not in places:
            places[i, j] = scene.corner(point(us[i], vs[j], rows[j][i]))
        return places[i, j]

    def border(good, bad):
        """Where the surface ends, between two corners."""
        (u0, v0), (u1, v1) = good, bad
        w = NAN
        for _ in range(14):
            u, v = (u0 + u1) / 2, (v0 + v1) / 2
            value = work(u, v)
            if value == value:
                u0, v0, w = u, v, value
            else:
                u1, v1 = u, v
        return point(u0, v0, w if w == w else work(u0, v0))

    def broken(ring):
        """Does it jump inside this square? Coming closer, a steep surface gets flat, and a jump stays a jump."""
        a, b = max(((ring[k], ring[k - 1]) for k in range(4)), key=lambda pair: abs(pair[0][2] - pair[1][2]))
        first = abs(a[2] - b[2])
        for _ in range(16):
            u, v = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            w = work(u, v)
            if w != w:
                return True
            a, b = (a, (u, v, w)) if abs(w - a[2]) > abs(b[2] - w) else ((u, v, w), b)
            if abs(a[2] - b[2]) < first / 8:
                return False
        return True
    low, high = middle - half, middle + half
    for j in range(size):
        below, above = rows[j], rows[j + 1]
        for i in range(size):
            values = below[i], below[i + 1], above[i + 1], above[i]
            spots = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
            good = [w == w for w in values]
            if not any(good):
                continue
            rims = [(k, (k + 1) % 4) for k, on in enumerate((j % every == 0, (i + 1) % every == 0, (j + 1) % every == 0, i % every == 0)) if on]
            if all(good):
                least, most = min(values), max(values)
                if most < low or least > high:
                    continue
                if most - least > half * .1 and broken([(us[a], vs[b], w) for (a, b), w in zip(spots, values)]):
                    continue
                if least >= low and most <= high:
                    four = tuple(place(a, b) for a, b in spots)
                    scene.face(four, item, tuple((four[a], four[b]) for a, b in rims))
                else:
                    scene.polygon([point(us[a], vs[b], w) for (a, b), w in zip(spots, values)], item, rims)
                continue
            ring = []
            for k in range(4):
                (a, b), (c, d) = spots[k], spots[(k + 1) % 4]
                if good[k]:
                    ring.append(point(us[a], vs[b], values[k]))
                if good[k] != good[(k + 1) % 4]:
                    here, there = (us[a], vs[b]), (us[c], vs[d])
                    ring.append(border(here, there) if good[k] else border(there, here))
            if len(ring) > 2 and all(v == v for spot in ring for v in spot):
                scene.polygon(ring, item)


def patch(scene, works, ends, item, size, every=4):
    """(…u, v…): a net over the two letters."""
    (u0, u1), (v0, v1) = ends
    us, vs = [u0 + (u1 - u0) * i / size for i in range(size + 1)], [v0 + (v1 - v0) * i / size for i in range(size + 1)]
    box, rows, places = scene.box, [], {}
    for v in vs:
        rows.append([box.inside(p) if all(c - c == 0 for c in p) else None for p in zip(*(work.row(us, v) for work in works))])

    def place(i, j):
        if (i, j) not in places:
            places[i, j] = scene.corner(rows[j][i])
        return places[i, j]
    for j in range(size):
        for i in range(size):
            spots = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
            points = [rows[b][a] for a, b in spots]
            if None in points:
                continue
            rims = [(k, (k + 1) % 4) for k, on in enumerate((j % every == 0, (i + 1) % every == 0, (j + 1) % every == 0, i % every == 0)) if on]
            if all(-1 <= v <= 1 for p in points for v in p):
                four = tuple(place(a, b) for a, b in spots)
                scene.face(four, item, tuple((four[a], four[b]) for a, b in rims))
            elif max(max(map(abs, p)) for p in points) < 50:
                scene.polygon(points, item, rims)


def net(scene, work, item, size, others=(), step=8):
    """Where a formula with x, y and z is zero. One corner in each small cube that it goes through, and a face across each edge that it cuts."""
    box = scene.box
    xs, ys, zs = ([a + (b - a) * (i - 1) / size for i in range(size + 3)] for a, b in box.ends)            # one more cube on each side
    count = size + 3
    values = [[work.row(xs, y, z) for y in ys] for z in zs]
    corners, places = {}, {}

    def place(point):
        """Faces side by side share their corners."""
        if point not in places:
            places[point] = scene.corner(point)
        return places[point]

    def corner(i, j, k):
        """The middle of where the edges of this small cube are cut, moved onto the surface."""
        key = i, j, k
        if key in corners:
            return corners[key]
        cuts = []
        for (a, b, c), (d, e, f) in EDGES:
            v, w = values[k + c][j + b][i + a], values[k + f][j + e][i + d]
            if v == v and w == w and (v > 0) != (w > 0):
                share = v / (v - w)
                cuts.append((xs[i + a] + share * (xs[i + d] - xs[i + a]), ys[j + b] + share * (ys[j + e] - ys[j + b]), zs[k + c] + share * (zs[k + f] - zs[k + c])))
        out = None
        if cuts:
            x, y, z = (sum(c[n] for c in cuts) / len(cuts) for n in range(3))
            sizes = [abs(values[k + c][j + b][i + a]) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
            usual = max((v for v in sizes if v == v), default=0)
            hx, hy, hz = (h * 1e-4 for h in box.half)
            far = [2 * h / size for h in box.half]
            start, value = (x, y, z), work(x, y, z)
            for _ in range(3):
                gx, gy, gz = (work(x + hx, y, z) - work(x - hx, y, z)) / (2 * hx), (work(x, y + hy, z) - work(x, y - hy, z)) / (2 * hy), (work(x, y, z + hz) - work(x, y, z - hz)) / (2 * hz)
                steep = gx * gx + gy * gy + gz * gz
                if not steep > 0 or value != value:
                    break
                x, y, z = x - value * gx / steep, y - value * gy / steep, z - value * gz / steep
                value = work(x, y, z)
                if abs(value) < 1e-9 * usual:
                    break
            if value == value and abs(value) <= .3 * usual and all(abs(p - q) <= 1.2 * f for p, q, f in zip((x, y, z), start, far)):
                out = box.inside((x, y, z))
            elif start and (first := work(*start)) == first and abs(first) <= .5 * usual:
                out = box.inside(start)                             # near a corner of the surface, the middle is good enough
        corners[key] = out
        return out
    heights = [(axis, -1 + 2 * n / step) for axis in range(3) for n in range(1, step)]
    for k in range(1, count - 1):
        graph.clock.look()
        for j in range(1, count - 1):
            row, up, back = values[k][j], values[k + 1][j], values[k][j + 1]
            for i in range(1, count - 1):
                v = row[i]
                if v != v:
                    continue
                on = v > 0
                for w, ring in ((row[i + 1], ((i, j - 1, k - 1), (i, j, k - 1), (i, j, k), (i, j - 1, k))), (back[i], ((i - 1, j, k - 1), (i, j, k - 1), (i, j, k), (i - 1, j, k))),
                                (up[i], ((i - 1, j - 1, k), (i, j - 1, k), (i, j, k), (i - 1, j, k)))):
                    if w == w and (w > 0) != on:
                        points = [corner(*spot) for spot in ring]
                        if None in points:
                            points = [p for p in points if p]
                            if len(points) < 3:
                                continue
                        if others and any(not other(*box.outside(points[0])) > -1e-9 for other in others):
                            continue
                        bent(scene, points, item, heights, place)


EDGES = [((a, b, c), (d, e, f)) for a in (0, 1) for b in (0, 1) for c in (0, 1) for d, e, f in ((a + 1, b, c), (a, b + 1, c), (a, b, c + 1)) if max(d, e, f) < 2]


def bent(scene, points, item, heights, place):
    """A piece of a net, with the lines where it meets x, y or z = a round number."""
    if any(not -1 <= v <= 1 for point in points for v in point):
        points = clipped(points)
        if len(points) < 3:
            return
    places = tuple(place(point) for point in points)
    rims = []
    for axis, at in heights:
        if min(p[axis] for p in points) <= at < max(p[axis] for p in points) and (cut := across(points, axis, at)):
            rims.append((scene.corner(cut[0]), scene.corner(cut[1])))
    scene.face(places, item, tuple(rims))


def across(points, axis, at):
    """Where a flat piece meets one height: the two ends of that line, or None."""
    ends = []
    for i, now in enumerate(points):
        before = points[i - 1]
        a, b = before[axis] - at, now[axis] - at
        if (a > 0) != (b > 0):
            share = a / (a - b)
            ends.append(tuple(v + share * (w - v) for v, w in zip(before, now)))
    return ends[:2] if len(ends) > 1 else None


def heights_of(scene, levels):
    """The contour lines of all faces: {the face: pairs of corners}, for each height in the cube."""
    out, corners = {}, scene.corners
    levels = sorted(levels)
    for at, (places, *_rest) in enumerate(scene.faces):
        zs = [corners[i][2] for i in places]
        low, high = min(zs), max(zs)
        for level in levels:
            if low <= level < high and (cut := across([corners[i] for i in places], 2, level)):
                out.setdefault(at, []).append((scene.corner(cut[0]), scene.corner(cut[1])))
    return out


# Curves in space

def path(scene, works, ends, item, wide=1.0, count=240):
    """A moving point, finer where it bends."""
    box = scene.box

    def place(*point):
        return tuple(200 * v for v in box.inside(point))
    lines = graph.path(works, *ends, place, count * 6, count)
    for line in lines:
        scene.curve([box.inside(point[:3]) for point in line], item, wide, True)
    return lines


def split_polygon(points, longest=.16):
    """A big flat piece as small ones, so that what's behind and in front can be told apart."""
    waiting, out = [tuple(points[:1]) + pair for pair in zip(points[1:], points[2:])], []
    while waiting and len(out) < 4000:
        a, b, c = waiting.pop()
        (far, p, q, r) = max((math.dist(a, b), a, b, c), (math.dist(b, c), b, c, a), (math.dist(c, a), c, a, b))
        if far <= longest:
            out.append((a, b, c))
        else:
            half = tuple((v + w) / 2 for v, w in zip(p, q))
            waiting += [(p, half, r), (half, q, r)]
    return out


# Putting it together

def scene(items, box, fine=False, few=1.0):
    """Everything that's to be seen. fine is for when nothing moves; few makes the nets coarser for a slow computer."""
    made = Scene(box)
    heavy = sum(1 for item in items for part in item.parts if part.kind in ("sheet", "surface", "implicit", "region")) or 1
    share = few / math.sqrt(min(heavy, 9))
    for at, item in enumerate(items):
        for part in item.parts:
            graph.clock.look()
            if part.kind == "sheet":
                size = max(3, round(9 * share)) * 4 if not fine else max(4, round(10 * share)) * 8
                sheet(made, part.work[0], part.facts["axis"], at, size, 4 if not fine else 8)
            elif part.kind == "surface":
                size = max(3, round(9 * share)) * 4 if not fine else max(4, round(10 * share)) * 8
                patch(made, part.work, (part.ends[0], box.ends[2]) if part.facts.get("tall") else part.ends, at, size, 4 if not fine else 8)
            elif part.kind == "implicit":
                net(made, part.work[0], at, max(10, round((34 if fine else 17) * math.sqrt(share))))
            elif part.kind == "region":
                for k, work in enumerate(part.work):
                    net(made, work, at, max(10, round((34 if fine else 17) * math.sqrt(share))), [other for i, other in enumerate(part.work) if i != k])
            elif part.kind == "path":
                path(made, part.work, part.ends, at, item.wide, 360 if fine else 120)
            elif part.kind == "points":
                for point in part.work:
                    made.dot(box.inside(point), at, part.facts.get("name", ""))
            elif part.kind in ("segment", "vector", "line"):
                points = [box.inside(point) for point in part.work]
                for a, b in zip(points[::2], points[1::2]):
                    if part.kind == "line":
                        a, b = tuple(v - 1000 * (w - v) for v, w in zip(a, b)), tuple(w + 1000 * (w - v) for v, w in zip(a, b))
                        if not (piece := shortened(a, b)):
                            continue
                        a, b = piece
                    made.curve([tuple(v + (w - v) * i / 16 for v, w in zip(a, b)) for i in range(17)], at, item.wide, True)
                    if part.kind == "vector" and all(-1 <= v <= 1 for v in b):
                        made.dots.append((made.corner(b), at, ("arrow", made.corner(tuple(w - (w - v) * .02 for v, w in zip(a, b)))), False))
            elif part.kind == "polygon":
                points = [box.inside(point) for point in part.work]
                for three in split_polygon(points):
                    made.polygon(three, at)
                made.curve([*points, points[0]], at, item.wide)
    if not fine:
        made.close()
    if fine:
        made.soften()
        walls = [(at, wall) for at, item in enumerate(items) for part in item.parts if (wall := wall_of(part))]
        if len(walls) < 7:
            for at, wall in walls:
                for other in {face[1] for face in made.faces} - {at}:
                    graph.clock.look()
                    made.split(other, wall)
    return made


def wall_of(part):
    """A formula that's zero on this surface, or None."""
    if part.kind == "implicit":
        return part.work[0]
    if part.kind == "sheet":
        work, axis = part.work[0], part.facts["axis"]
        return lambda x, y, z: (z - work(x, y)) if axis == 2 else (y - work(x, z)) if axis == 1 else (x - work(y, z))
    return None


# What's worth knowing

def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return math.fsum(v * w for v, w in zip(a, b))


def size_of(a):
    return math.sqrt(dot(a, a))


def scaled(a, share):
    return tuple(v * share for v in a)


def slopes(work, letter):
    return graph.Quick(graph.slope(work.tree, letter), work.letters, work.tools)


class Curve:
    """A curve in space at one place: how it goes on, how much it bends, and how far it is from one end to the other."""

    def __init__(self, part):
        self.works, self.ends = part.work, part.ends
        letter = self.works[0].letters[0]
        self.first = [slopes(work, letter) for work in self.works]
        self.second = [slopes(work, letter) for work in self.first]
        self.third = [slopes(work, letter) for work in self.second]

    def at(self, t):
        """{"point", "tangent", "normal", "binormal", "bend", "twist", "speed"}, or fewer where they don't exist."""
        point, one, two, three = (tuple(work(t) for work in works) for works in (self.works, self.first, self.second, self.third))
        out = {"point": point}
        speed = size_of(one)
        if any(v != v for v in point) or not speed > 1e-12:
            return out if all(v == v for v in point) else {}
        out |= {"speed": speed, "tangent": scaled(one, 1 / speed)}
        side = cross(one, two)
        wide = size_of(side)
        if wide != wide:
            return out
        out["bend"] = wide / speed ** 3
        if wide > 1e-10 * max(1, speed ** 2):
            out["binormal"] = scaled(side, 1 / wide)
            out["normal"] = cross(out["binormal"], out["tangent"])
            twist = dot(side, three) / wide ** 2
            if twist == twist:
                out["twist"] = twist
        else:
            out["bend"] = 0.0
        return out

    def length(self):
        def speed(t):
            return math.sqrt(math.fsum(work.one(t) ** 2 for work in self.first))
        low, high = self.ends
        pieces = 8
        return math.fsum(graph.area(speed, low + (high - low) * i / pieces, low + (high - low) * (i + 1) / pieces, 40) for i in range(pieces))


class Surface:
    """z = f(x, y) at one place."""

    def __init__(self, part):
        self.work, self.axis = part.work[0], part.facts["axis"]
        self.letters = self.work.letters
        self.names = [c for k, c in enumerate("xyz") if k != self.axis]
        one, two = (slopes(self.work, letter) for letter in self.letters)
        self.first = one, two
        self.second = slopes(one, self.letters[0]), slopes(one, self.letters[1]), slopes(two, self.letters[1])

    def point(self, u, v, w=None):
        w = self.work(u, v) if w is None else w
        out = [u, v]
        out.insert(self.axis, w)
        return tuple(out)

    def plane(self, u, v):
        """The flat piece that touches it there: w = a + b·u + c·v"""
        w, b, c = self.work(u, v), self.first[0](u, v), self.first[1](u, v)
        return (w - b * u - c * v, b, c) if all(k == k for k in (w, b, c)) else None

    def special(self, box):
        """[(u, v, "high" or "low" or "saddle")]: where it's level, found by steps from many places and then checked."""
        one, two = [k for k in range(3) if k != self.axis]
        (u0, u1), (v0, v1) = box.ends[one], box.ends[two]
        found = []
        f, (fu, fv), (fuu, fuv, fvv) = self.work, self.first, self.second
        count = 14
        for i in range(count):
            for j in range(count):
                u, v = u0 + (u1 - u0) * (i + .47) / count, v0 + (v1 - v0) * (j + .53) / count
                graph.clock.look()
                for _ in range(40):
                    a, b = fu(u, v), fv(u, v)
                    p, q, r = fuu(u, v), fuv(u, v), fvv(u, v)
                    det = p * r - q * q
                    if det != det or abs(det) < 1e-14:
                        break
                    du, dv = (a * r - b * q) / det, (b * p - a * q) / det
                    if abs(du) > (u1 - u0) or abs(dv) > (v1 - v0):
                        break
                    u, v = u - du, v - dv
                    if abs(du) < 1e-13 * max(1, abs(u)) and abs(dv) < 1e-13 * max(1, abs(v)):
                        break
                else:
                    continue
                if not (u0 <= u <= u1 and v0 <= v <= v1) or a != a or b != b or any(abs(u - p[0]) < 1e-5 * (u1 - u0) and abs(v - p[1]) < 1e-5 * (v1 - v0) for p in found):
                    continue
                size = max(1e-9, abs(p) + abs(q) + abs(r))
                det = p * r - q * q
                if abs(fu(u, v)) + abs(fv(u, v)) > 1e-8 * size or abs(det) < 1e-9 * size ** 2:
                    continue
                what = "saddle" if det < 0 else "high" if p < 0 else "low"
                h, w = 1e-3 * min(u1 - u0, v1 - v0), f(u, v)
                ring = [f(u + h * math.cos(k * math.pi / 8), v + h * math.sin(k * math.pi / 8)) - w for k in range(16)]                  # look around, to be sure
                if what == "high" and all(k < 0 for k in ring) or what == "low" and all(k > 0 for k in ring) or what == "saddle" and min(ring) < 0 < max(ring):
                    found.append((u, v, what))
                    if len(found) > 40:
                        return []
        return sorted(found)


# Turning

class Camera:
    """From where one looks at the cube."""

    def __init__(self, turn=-60.0, tilt=24.0, deep=True):
        self.turn, self.tilt, self.deep = turn, tilt, deep          # degrees; deep: what's far away is smaller

    def rows(self):
        """right, up and towards the eye, as directions in the cube."""
        a, b = math.radians(self.turn), math.radians(self.tilt)
        return (-math.sin(a), math.cos(a), 0.0), (-math.cos(a) * math.sin(b), -math.sin(a) * math.sin(b), math.cos(b)), (math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))

    FAR = 5.2                   # how far away the eye is

    def seen(self, points, wide, high, size=None):
        """Where the corners are on the screen: a list of x, one of y, and how near each is."""
        (a, b, _zero), (c, d, e), (f, g, h) = self.rows()
        size = size or min(wide, high * 1.1) / 4.15
        x0, y0 = wide / 2, high / 2 - size * .02
        if not self.deep:
            return [x0 + size * (a * x + b * y) for x, y, _z in points], [y0 - size * (c * x + d * y + e * z) for x, y, z in points], [f * x + g * y + h * z for x, y, z in points]
        near, far = [f * x + g * y + h * z for x, y, z in points], self.FAR
        size *= far
        return ([x0 + size * (a * x + b * y) / (far - n) for (x, y, _z), n in zip(points, near)], [y0 - size * (c * x + d * y + e * z) / (far - n) for (x, y, z), n in zip(points, near)], near)
