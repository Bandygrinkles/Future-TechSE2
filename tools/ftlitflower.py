"""Blender-side: the Plasma Cannon's own oculus (the user: "can we give the plasma oculus the same flower of life
engraving, but on the plasma oculus can the flower of life also light up how the gyro lines do and remove the gyro lines").
The shared oculus's (ftoculus) size, place and spin; the Ion Cannon's pupil and carving (ftflower), no glowing rings.

A dark orb with one Flower of Life carved over all of it that can be seen, out from under the pupil's notched chrome collar:
each petal a groove, its floor glowing, its walls bright metal. Mapped onto the orb by stereographic projection from the front,
so every circle of the pattern is a true circle on it and the petals shrink toward its edge. Its step is larger than the Ion's:
each petal is about as wide as the glowing rings were, and the flower can be made out from 3 m.

How bright a spot of the glow is comes from its place across the glow's own picture (tools/ftglow.py): the pupil at full
strength, the petals a share of it, less away from the pupil, so the dark between them stays dark.

meshes(level, offset, glow slot) gives its parts at one of LEVELS detail levels, each a mesh in one material, with its own
normals: 0 all of it (shown within 2.8 m: the game goes by the part's size), 1 and 2 the petals flat on a plain ball (to
11 m), 3 and 4 a plain ball in an even glow, as bright as the petals are on the whole. Its own space: the orb's middle at the
origin, its axle along +Y (ahead).
"""
import math

from mathutils import Vector

import ftflower
from ftglow import glow_u
from ftflower import (AXLE, CHROME, COLLAR_IN, COLLAR_OUT, DARK, FRONT, HALF_CIRCLE, PETAL, PUPIL_LINE, PUPIL_OUT, PUPIL_R,  # noqa: F401
                      PUPIL_TIP, R, Part, band, circle, fin, lathe, rho, theta_of)

LEVELS = 5
GLOW = "PlasmaGlow"
STEP = 0.30                         # the flower's step, in the projection
INSET = 0.026                       # the petals' edges in from their circles, a share of a step
WALL = 0.030                        # their walls' width, a share of a step
DEPTH = 0.95                        # their floor's depth, times the walls' width
EDGE = 92.0                         # the pattern's edge: degrees from the front (what can be seen past the socket)
FLAT = 0.0003                       # further off, the petals' height over the orb
# how much of the glow's full strength: at a petal's middle (by the pupil, far from it: fading over FADE degrees), and at its
# tips (a share of that)
BRIGHT, FADE, TIPS = (0.62, 0.06), 48.0, 0.72
LIT_SHARE = 0.27                    # (how much of the orb's front the petals' floors are: the plain levels' glow)


class Glow(Part):
    """The glowing parts: at full strength unless their corners' places in the picture say otherwise."""

    def tri(self, pts, normals, uvs=None):
        if uvs is None:   # (all in the picture's full part, flat on to it: no face without a place in it)
            a, b, c = (Vector(p) for p in pts)
            n = (b - a).cross(c - a)
            x, y = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[max(range(3), key=lambda i: abs(n[i]))]
            uvs = [(0.42 + p[x] * 0.3, 0.5 + p[y] * 0.3) for p in pts]
        super().tri(pts, normals, uvs)


# --------------------------------------------------------------------------------------------------------------- petals
def petal_points(p, inset, k):
    """A petal's points along it (its place along, its half width), tip to tip (a cut one: from its cut), k segments: where two
    circles overlap, each inset a share of a step."""
    r = STEP * (1 - inset)
    b = math.acos(STEP * HALF_CIRCLE / r)
    a = -b if p[4] is None else math.asin(p[4] / r)
    return [(r * math.sin(t), max(0.0, r * math.cos(t) - STEP * HALF_CIRCLE)) for t in (a + (b - a) * i / k for i in range(k + 1))]


def outline(p, k, inset=INSET):
    """A petal's outline in the projection, anticlockwise."""
    mx, my, ax, ay, cut = p
    pts = petal_points(p, inset, k)
    right = [(mx + ax * x + ay * w, my + ay * x - ax * w) for x, w in pts]
    left = [(mx + ax * x - ay * w, my + ay * x + ax * w) for x, w in pts]
    return right + (left[-2:0:-1] if cut is None else left[-2::-1])


def in_petal(u, v, p):
    mx, my, ax, ay, cut = p
    x, y = (u - mx) * ax + (v - my) * ay, abs(-(u - mx) * ay + (v - my) * ax)
    return (cut is None or x > cut) and math.hypot(x, y + STEP * HALF_CIRCLE) < STEP * (1 - INSET)


def petals(edge=EDGE):
    """The flower's petals: (middle, along, where it is cut or None) of every edge of the lattice out to the pattern's edge; the
    middle six come out from under the pupil's collar."""
    n = int(rho(edge) / STEP) + 3
    inner, outer = rho(COLLAR_OUT - 0.3), rho(edge)
    out = []
    for i in range(-2 * n, 2 * n + 1):
        for j in range(-2 * n, 2 * n + 1):
            x0, y0 = STEP * (i + j / 2), STEP * j * HALF_CIRCLE
            for di, dj in ((1, 0), (0, 1), (-1, 1)):
                x1, y1 = STEP * (i + di + (j + dj) / 2), STEP * (j + dj) * HALF_CIRCLE
                p = ((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / STEP, (y1 - y0) / STEP, None)
                far = [math.hypot(u, v) for u, v in outline(p, 4)]
                if max(far) >= outer:
                    continue
                if min(far) > inner:
                    out.append(p)
                elif min(math.hypot(x0, y0), math.hypot(x1, y1)) < 1e-9 and max(far) > inner + 0.03:   # (from the middle: cut)
                    s = 1 if math.hypot(x0, y0) < 1e-9 else -1
                    out.append((p[0], p[1], s * p[2], s * p[3], inner - STEP / 2))
    return out


def segments(p):
    """How finely a petal is drawn: the nearer the pupil, the finer."""
    d = math.hypot(p[0], p[1])
    return 8 if d < 0.6 else 6 if d < 1.0 else 5 if d < 1.5 else 4


def shine(u, v):
    """How bright the flower is at a place in the projection."""
    t = math.degrees(2 * math.atan(math.hypot(u, v) / 2))
    return BRIGHT[1] + (BRIGHT[0] - BRIGHT[1]) * math.exp(-(t / FADE) ** 1.5)


def groove(walls, glow, p, k):
    """A petal: a groove with metal walls down to its glowing floor."""
    mx, my, ax, ay, _ = p
    outer, inner = petal_points(p, INSET, k), petal_points(p, INSET + WALL, k)
    scale = R / (1 + (mx * mx + my * my) / 4)   # (metres a unit of the projection here)
    deep = WALL * STEP * scale * DEPTH
    slope = math.atan(DEPTH)

    def at(x, w, r):
        u, v = mx + ax * x - ay * w, my + ay * x + ax * w
        return FRONT.dir(u, v) * r

    def out(x, w, s):
        """A wall's normal at a place along it: out of the orb, leaning in over the petal."""
        u, v = mx + ax * x - ay * w, my + ay * x + ax * w
        d = FRONT.dir(u, v)
        r = STEP * (1 - INSET)
        cx, cy = x / r, (w * s + STEP * HALF_CIRCLE) / r   # (across its circle there)
        side = FRONT.dir(u + (ax * cx - ay * s * cy) * 1e-4, v + (ay * cx + ax * s * cy) * 1e-4) - d
        return (d * math.cos(slope) - side.normalized() * math.sin(slope)).normalized()
    for s in (1, -1):
        for (x0, w0), (x1, w1), (a0, v0), (a1, v1) in zip(outer, outer[1:], inner, inner[1:]):
            q = [at(x0, s * w0, R), at(x1, s * w1, R), at(a1, s * v1, R - deep), at(a0, s * v0, R - deep)]
            n0, n1 = out(x0, s * w0, s), out(x1, s * w1, s)
            c = R * walls.uv_scale
            walls.quad(q, [n0, n1, n1, n0], [(x0 * c, s * w0 * c), (x1 * c, s * w1 * c), (a1 * c, s * v1 * c), (a0 * c, s * v0 * c)])
    longest = inner[-1][0]
    for (a0, v0), (a1, v1) in zip(inner, inner[1:]):
        q = [at(a0, -v0, R - deep), at(a1, -v1, R - deep), at(a1, v1, R - deep), at(a0, v0, R - deep)]
        d = FRONT.dir(mx, my)
        u0, u1 = (glow_u(shine(mx + ax * a, my + ay * a) * (1 - (1 - TIPS) * (abs(a) / longest) ** 2)) + 0.003 * a / longest for a in (a0, a1))
        glow.quad(q, [d] * 4, [(u0, 0.5 - v0), (u1, 0.5 - v1), (u1, 0.5 + v1), (u0, 0.5 + v0)])


def flat(glow, p):
    """A petal further off: a glowing diamond just over the orb, as much light as the petal's floor."""
    mx, my, ax, ay, _ = p
    (x0, _), (xm, w), (x1, _) = petal_points(p, INSET + WALL, 2)
    w *= 4 / 3
    b = shine(mx, my)
    d = FRONT.dir(mx, my)
    tip0, tip1 = (FRONT.dir(mx + ax * x, my + ay * x) * (R + FLAT) for x in (x0, x1))
    left, right = (FRONT.dir(mx + ax * xm - s * ay * w, my + ay * xm + s * ax * w) * (R + FLAT) for s in (1, -1))
    ut, um = glow_u(b * TIPS), glow_u(b)
    glow.tri([tip0, right, left], [d] * 3, [(ut, 0.5), (um, 0.49), (um, 0.51)])
    glow.tri([tip1, left, right], [d] * 3, [(ut, 0.5), (um, 0.51), (um, 0.49)])


def cap(glow, rows, segs, edge=EDGE):
    """Far off: the orb's front in an even glow, as much light as the petals on the whole."""
    top = math.radians(edge)

    def p(i, j):
        a, f = top * i / rows, math.tau * j / segs
        return Vector((math.sin(a) * math.cos(f), math.cos(a), math.sin(a) * math.sin(f)))
    for i in range(rows):
        for j in range(segs):
            q = [p(i, j), p(i, j + 1), p(i + 1, j + 1), p(i + 1, j)]
            us = [glow_u(LIT_SHARE * 0.95 * shine(rho(math.degrees(top) * k / rows), 0.0)) for k in (i, i, i + 1, i + 1)]
            glow.quad([x * (R + 0.0012) for x in q], q, [(u, 0.49 + 0.02 * k) for u, k in zip(us, (0, 1, 1, 0))])


# ---------------------------------------------------------------------------------------------------------------- pupil
def pupil(chrome, dark, glow, level, lines=True):
    """The flower's middle: the pupil, its collar and steps, the fins between (the Ion's, without its inner ring); lines: the
    flower's middle petals over it (ftglobeflower draws its own)."""
    segs = (48, 24, 16, 8)[level]

    def y(r, h=0.0):
        return math.sqrt(R * R - r * r) + h
    n = (9, 4, 3, 2)[level]   # the pupil's dome: an ellipse from its rim to its tip
    rim = y(PUPIL_R, -0.0012)
    dome = [(PUPIL_R * math.sin(math.pi / 2 * i / n), rim + (PUPIL_TIP - rim) * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
    lathe(glow, [(max(r, 1e-6), q) for r, q in dome], segs, smooth=True)
    if level:
        band(chrome, FRONT, [(theta_of(PUPIL_R), -0.0012), (COLLAR_IN, 0.0009), (COLLAR_OUT, 0.0004)], segs)
        return
    base = R - 0.0075
    lathe(glow, [(PUPIL_R, rim), (PUPIL_R + 1e-5, base)], segs)
    ri, ro = R * math.sin(math.radians(COLLAR_IN)), R * math.sin(math.radians(COLLAR_OUT))
    s1, s2 = PUPIL_R + (ri - PUPIL_R) * 0.68, PUPIL_R + (ri - PUPIL_R) * 0.36
    top = y(ri)
    # (from the pupil's wall out: the floor, two steps, the collar's wall, its rounded top, its outside)
    lathe(dark, [(PUPIL_R - 0.0002, base), (s2, base)], segs)
    lip, t = theta_of(ri + 0.0005), math.radians(theta_of(ri + 0.0005))
    lathe(chrome, [(s2, base), (s2, top - 0.0046), (s1, top - 0.0046), (s1, top - 0.0024), (ri, top - 0.0024), (ri, top + 0.0007),
                   ((R + 0.0012) * math.sin(t), (R + 0.0012) * math.cos(t))], segs)
    band(chrome, FRONT, [(lip, 0.0012), (theta_of(ro - 0.0006), 0.0012), (COLLAR_OUT, 0.0005), (COLLAR_OUT, -0.0025)],
         segs, (segs // 4, 0.0007, (1, 2)))
    for i in range(12):
        fin(dark, math.tau * (i + 0.5) / 12, PUPIL_R + 0.0002, ri - 0.0001, base, top - 0.0003, 0.0004)
    for i in range(12 if lines else 0):   # (the flower's middle petals go on over the pupil, as lines)
        line(dark, i, rim)


def line(part, i, rim):
    """One of the 12 arcs of the flower's middle petals, a thin line just over the pupil's dome, from near its tip to its rim."""
    turn = math.pi / 3 * (i // 2)
    s = 1 if i % 2 else -1
    cx, cy = STEP * math.cos(turn + s * math.pi / 3), STEP * math.sin(turn + s * math.pi / 3)   # (its circle's middle)
    end = rho(theta_of(PUPIL_R * 0.972))

    def put(q):
        u, v = q
        d = FRONT.dir(u, v)
        r = min(R * math.hypot(d.x, d.z), PUPIL_R * 0.975)
        y = rim + (PUPIL_TIP - rim) * math.sqrt(max(0.0, 1 - (r / PUPIL_R) ** 2))
        n = Vector((d.x / PUPIL_R ** 2, (y - rim) / (PUPIL_TIP - rim) ** 2 if y > rim else 1e-3, d.z / PUPIL_R ** 2)).normalized()
        k = r / max(1e-9, math.hypot(d.x, d.z))
        return Vector((d.x * k, y, d.z * k)) + n * 0.00028, n

    def spot(a, w):   # (along the arc, seen from its circle's middle: 0 the pupil's middle)
        ang = turn + s * math.pi / 3 + math.pi - s * a
        return cx + (STEP + w) * math.cos(ang), cy + (STEP + w) * math.sin(ang)
    last = math.radians(7)
    while math.hypot(*spot(last, 0.0)) < end:
        last += math.radians(0.5)
    rows = [[put(spot(math.radians(7) + (last - math.radians(7)) * j / 11, w)) for w in (-PUPIL_LINE / 2, PUPIL_LINE / 2)] for j in range(12)]
    for (a, b), (c, d) in zip(rows, rows[1:]):
        part.quad([a[0], b[0], d[0], c[0]], [a[1], b[1], d[1], c[1]])


def meshes(level, offset=(0.0, 0.0, 0.0), slot=GLOW, edge=EDGE):
    """The oculus at a detail level: (name, material, mesh) of each part; edge: the pattern's edge (degrees from the front: less
    where a socket hides the rest)."""
    dark, walls, chrome, glow = (Part("OculusOrb", DARK), Part("OculusPetals", PETAL, 3.0), Part("OculusChrome", CHROME), Glow("OculusGlow", slot))
    ps = petals(edge)
    if level <= 3:
        pupil(chrome, dark, glow, level)
    if level == 0:
        for p in ps:
            groove(walls, glow, p, segments(p))
        hole, far = rho((COLLAR_IN + COLLAR_OUT) / 2), rho(edge)
        rim = circle(far, 72)
        # (points between the edge and the last petals would only make slivers: none)
        ftflower.skin(dark, FRONT, [rim, circle(hole, 48)] + [outline(p, segments(p)) for p in ps], [],
                      lambda u, v: hole * 0.999 < math.hypot(u, v) < far and not any(near(u, v, p) and in_petal(u, v, p) for p in ps))
        back(dark, 72, edge=edge)
        lathe(chrome, [(1e-6, -AXLE[1]), (AXLE[0], -AXLE[1]), (AXLE[0], -0.10)][::-1], 16)
    elif level <= 2:
        # (the glow, smaller, is at its next level a little nearer: from level 2 on the orb is in far enough for that one's flats
        # to clear it)
        ftflower.ball(dark, (18, 12)[level - 1], (32, 20)[level - 1], R - 0.0003 if level == 1 else 0.955 * R)
        for p in ps:
            if level == 1 or math.hypot(p[0], p[1]) < rho(min(76, edge)):
                flat(glow, p)
        if level == 1:
            lathe(chrome, [(AXLE[0], -0.10), (AXLE[0], -AXLE[1]), (1e-6, -AXLE[1])], 8)
    elif level == 3:
        ftflower.ball(dark, 8, 12, 0.74 * R)
        cap(glow, 4, 12, edge)
    else:
        ftflower.ball(dark, 3, 5, 0.6 * R)
        cap(glow, 2, 7, edge)
        k = (0.0, R + 0.002, 0.0)   # (its pupil a little box)
        a = 0.011
        c = [Vector((sx * a, k[1] - 0.004 + sy * 0.006, sz * a)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for ids, n in (((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))):
            glow.quad([c[i] for i in ids], [Vector(n)] * 4)
    return [(p.name, p.material, p.mesh(offset)) for p in (dark, walls, chrome, glow) if p.faces]


def near(u, v, p):
    return abs(u - p[0]) < STEP and abs(v - p[1]) < STEP


def back(part, segs, rows=7, edge=EDGE):
    """The orb behind the pattern's edge."""
    first = math.radians(edge)

    def p(i, j):
        a, f = first + (math.pi - first) * i / rows, math.tau * j / segs
        d = FRONT.c * math.cos(a) + (FRONT.e1 * math.cos(f) + FRONT.e2 * math.sin(f)) * math.sin(a)
        return d
    for i in range(rows):
        n = segs if i == 0 else 24
        if i == 0:   # (from the edge's points to a plainer ring: a fan of strips)
            m = 24
            for j in range(m):
                k = segs // m
                inner = [first_point(j * k + s, segs, edge) for s in range(k + 1)]
                lo, hi = ring_point(1, rows, j, m, edge), ring_point(1, rows, j + 1, m, edge)
                for s in range(k):
                    part.tri([inner[s] * R, inner[s + 1] * R, (lo if s < k / 2 else hi) * R], [inner[s], inner[s + 1], lo if s < k / 2 else hi])
                part.tri([inner[(k + 1) // 2] * R, hi * R, lo * R], [inner[(k + 1) // 2], hi, lo])
            continue
        for j in range(n):
            q = [ring_point(i, rows, j, n, edge), ring_point(i, rows, j + 1, n, edge), ring_point(i + 1, rows, j + 1, n, edge), ring_point(i + 1, rows, j, n, edge)]
            part.quad([x * R for x in q], q)


def first_point(j, segs, edge=EDGE):
    f = math.tau * j / segs
    u, v = rho(edge) * math.cos(f), rho(edge) * math.sin(f)
    return FRONT.dir(u, v)


def ring_point(i, rows, j, n, edge=EDGE):
    a = math.radians(edge) + (math.pi - math.radians(edge)) * i / rows
    f = math.tau * j / n
    return FRONT.c * math.cos(a) + (FRONT.e1 * math.cos(f) + FRONT.e2 * math.sin(f)) * math.sin(a)
