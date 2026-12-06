"""Blender-side: the Ion Cannon's own oculus (the user: "lets make a new oculus for just the ion cannon which has
the flower of life design engraved into it, keeping the orb shape and the glowing lights, but adding a much higher level of
detail to just the rotating sub part"). The Plasma Cannon keeps the turrets' shared one (ftoculus), whose size, place, rings
and spin this one takes.

A dark orb with the Flower of Life carved into it: a lattice of equal circles, each through its neighbours' middles, whose
overlaps (the petals) are cut as V grooves in bright metal, two facets each, so they show in any light and glint as the orb
turns. Mapped onto the orb by stereographic projection, so every circle of the pattern is a true circle on it:
- in each of its windows (the five that can be seen: ahead and at its four sides) a whole flower, its glowing ring the
  circle round it, between two chrome bezels, the outer one notched;
- in the front one its pupil the flower's middle circle, in a notched chrome collar with steps and fins down to it, and the
  inner glowing ring where the iris's was;
- between the windows the lattice going on round each corner, reaching along the necks to a chrome stud.

meshes(level) gives its parts at one of LEVELS detail levels, each a mesh in one material, with its own normals: 0 all of it
(shown within 2.8 m: the game goes by the part's size), 1 and 2 the petals as flat facets on a plain ball (to 11 m), 3 and 4
plain. Its own space: the orb's middle at the origin, its axle along +Y (ahead).
"""
import math

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

LEVELS = 5
R = 0.1088                          # the orb's radius (ftoculus.RADIUS)
GLOW, DARK, PETAL, CHROME = "EmissiveWhite", "PaintedMetalDarker", "BrushedMetal", "Chrome"

# the windows: their rings' edges (degrees from the window's middle): inner bezel, glowing ring (the shared oculus's: 33 to
# 36), outer bezel
BEZEL_IN, RING_IN, RING_OUT, BEZEL_OUT = 31.0, 33.0, 36.0, 38.0
PROUD = 0.0010                      # how far the bezels stand out of the orb
# the flower in a window: lattice points up to this far (squared, in steps): 55 of them, a round patch, its tips inside the bezel
PATCH, TIPS = 13, 30.5
INSET = 0.030                       # the petals' edges in from their circles, a share of a step
SLOPE = 40.0                        # their facets' slope, degrees
# the front window's middle: the pupil's radius and tip (over the orb), its collar's edges (degrees)
PUPIL_R, PUPIL_OUT = 0.0132, 0.0050
COLLAR_IN, COLLAR_OUT = 8.45, 9.95
PUPIL_TIP = R + PUPIL_OUT           # (along the axle: where shots leave is just ahead of it)
PUPIL_LINE = 0.0065                 # the flower's lines' width over the pupil (of the orb's radius)
IRIS_HALF = 0.85                    # the inner glowing ring's half width (degrees), at two steps from the middle
IRIS_LIP = 0.75                     # its chrome lips'
STUD = 3.1                          # the studs' radius (degrees), at the middles of the necks between two windows
AXLE = (0.0152, 0.129)              # the axle's stub behind it: radius, how far back
HALF_CIRCLE = math.sqrt(3) / 2

# per level: petals' arc segments, rings' segments
ARC = (5, 1, 1)
RINGS = (48, 36, 24, 16, 0)


class Part:
    """A mesh in one material: triangles with their corners' own normals."""

    def __init__(self, name, material, uv=1.0):
        self.name, self.material, self.uv_scale = name, material, uv
        self.index, self.co, self.faces, self.normals, self.uvs = {}, [], [], [], []

    def vert(self, p):
        k = (round(p[0] * 1e7), round(p[1] * 1e7), round(p[2] * 1e7))
        if k not in self.index:
            self.index[k] = len(self.co)
            self.co.append(tuple(p))
        return self.index[k]

    def tri(self, pts, normals, uvs=None):
        a, b, c = (Vector(p) for p in pts)
        n = (b - a).cross(c - a)
        if n.length < 1e-11:
            return
        ids = [self.vert(p) for p in pts]
        if len(set(ids)) < 3:
            return
        order = (0, 1, 2)
        if n.dot(sum((Vector(x) for x in normals), Vector())) < 0:
            order = (0, 2, 1)
        self.faces.append([ids[i] for i in order])
        self.normals += [Vector(normals[i]).normalized() for i in order]
        ax = max(range(3), key=lambda i: abs(n[i]))
        s = self.uv_scale
        for i in order:
            p = pts[i]
            if self.material == GLOW:   # (on the light-bulb glow's bright middle: ftturret.glow_uv)
                u, v = [(p[1], p[2]), (p[0], p[2]), (p[0], p[1])][ax]
                self.uvs.append((0.5 + u * 0.02, 0.5 + v * 0.02))
            elif uvs:
                self.uvs.append(uvs[i])
            else:
                u, v = [(p[1], p[2]), (p[0], p[2]), (p[0], p[1])][ax]
                self.uvs.append((u * s, v * s))

    def quad(self, pts, normals, uvs=None):
        for i, j, k in ((0, 1, 2), (0, 2, 3)):
            self.tri([pts[i], pts[j], pts[k]], [normals[i], normals[j], normals[k]], [uvs[i], uvs[j], uvs[k]] if uvs else None)

    def mesh(self, offset):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([(x + offset[0], y + offset[1], z + offset[2]) for x, y, z in self.co], [], self.faces)
        uv = me.uv_layers.new(name="UVMap")
        for i, w in enumerate(self.uvs):
            uv.data[i].uv = w
        for p in me.polygons:
            p.use_smooth = True
        me.normals_split_custom_set(self.normals)
        me.update()
        return me


class Frame:
    """A direction from the orb's middle (c) with the plane touching the orb there (e1, e2) to project from."""

    def __init__(self, c, towards):
        self.c = Vector(c).normalized()
        t = Vector(towards)
        self.e1 = (t - self.c * t.dot(self.c)).normalized()
        self.e2 = self.c.cross(self.e1)

    def dir(self, u, v):
        """The direction at (u, v) of the projection (stereographic: its scale 1 at the middle)."""
        rho = math.hypot(u, v)
        if rho < 1e-12:
            return self.c.copy()
        th = 2 * math.atan(rho / 2)
        return self.c * math.cos(th) + (self.e1 * u + self.e2 * v) * (math.sin(th) / rho)

    def uv(self, d):
        x, y, z = d.dot(self.e1), d.dot(self.e2), d.dot(self.c)
        k = 2 / (1 + z)
        return x * k, y * k


def rho(theta):
    """A window's angle (degrees) in the projection."""
    return 2 * math.tan(math.radians(theta) / 2)


def theta(r):
    return math.degrees(2 * math.atan(r / 2))


FRONT = Frame((0, 1, 0), (1, 0, 0))
SIDES = [Frame(c, (0, 1, 0)) for c in ((1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1))]
BACK = Frame((0, -1, 0), (1, 0, 0))
STEP = rho(TIPS) / (math.sqrt(PATCH) - 0.5 * (1 - 2 * math.sqrt((1 - INSET) ** 2 - 0.75)))   # (the flower's step: its
#                                   outermost petals' tips at TIPS)
IRIS = theta(2 * STEP)              # the inner glowing ring's middle
CORNER_STEP = rho(35.2644 - STUD - 0.25) / (4 - 0.5 + math.sqrt((1 - INSET) ** 2 - 0.75))   # (between the windows: four
#                                   steps from a corner to the studs round it)


def corners():
    """The corners' frames: (the direction, towards the front or back window)."""
    return [Frame((x, y, z), (0, y, 0)) for y in (1, -1) for x in (1, -1) for z in (1, -1)]


# --------------------------------------------------------------------------------------------------------------- petals
def lattice(step, n2, turn=0.0):
    """The petals of a triangular lattice: (middle, along, across) of every edge between points within sqrt(n2) steps."""
    pts = [(i, j) for i in range(-5, 6) for j in range(-5, 6) if i * i + i * j + j * j <= n2]
    have = set(pts)
    c, s = math.cos(turn), math.sin(turn)

    def xy(i, j):
        x, y = step * (i + j / 2), step * j * HALF_CIRCLE
        return x * c - y * s, x * s + y * c
    out = []
    for i, j in pts:
        for di, dj in ((1, 0), (0, 1), (-1, 1)):
            if (i + di, j + dj) in have:
                (x0, y0), (x1, y1) = xy(i, j), xy(i + di, j + dj)
                al = ((x1 - x0) / step, (y1 - y0) / step)
                out.append(((x0 + x1) / 2, (y0 + y1) / 2, al[0], al[1]))
    return out


def petal_points(p, step, k):
    """A petal's points along it: (its place along, its half width), tip to tip, k segments."""
    r = step * (1 - INSET)
    b = math.acos(step * HALF_CIRCLE / r)
    return [(r * math.sin(b * (2 * i / k - 1)), max(0.0, r * math.cos(b * (2 * i / k - 1)) - step * HALF_CIRCLE)) for i in range(k + 1)]


def outline(p, step, k):
    """A petal's outline in the projection, anticlockwise."""
    mx, my, ax, ay = p
    pts = petal_points(p, step, k)
    right = [(mx + ax * x + ay * w, my + ay * x - ax * w) for x, w in pts]
    left = [(mx + ax * x - ay * w, my + ay * x + ax * w) for x, w in pts]
    return right + left[-2:0:-1]


def in_petal(u, v, p, step):
    mx, my, ax, ay = p
    x, y = (u - mx) * ax + (v - my) * ay, abs(-(u - mx) * ay + (v - my) * ax)
    r = step * (1 - INSET)
    return math.hypot(x, y + step * HALF_CIRCLE) < r


def carve(part, fr, p, step, k):
    """A petal cut as a V groove: two facets down to its middle line."""
    mx, my, ax, ay = p
    slope = math.radians(SLOPE)
    rows = []
    for x, w in petal_points(p, step, k):
        u, v = mx + ax * x, my + ay * x
        d = fr.dir(u, v)
        scale = R / (1 + (u * u + v * v) / 4)   # (metres a unit of the projection here)
        floor = d * (R - w * scale * math.tan(slope))
        side = (fr.dir(u - ay * 1e-4, v + ax * 1e-4) - d).normalized()   # (across it, to its left)
        edges = [fr.dir(u - s * ay * w, v + s * ax * w) * R for s in (1, -1)]
        rows.append((x * R * part.uv_scale, w * R * part.uv_scale, floor, edges, d, side))
    for (x0, w0, f0, e0, d0, s0), (x1, w1, f1, e1, d1, s1) in zip(rows, rows[1:]):
        for i, s in ((0, 1), (1, -1)):
            n0 = d0 * math.cos(slope) - s0 * (s * math.sin(slope))
            n1 = d1 * math.cos(slope) - s1 * (s * math.sin(slope))
            part.quad([f0, f1, e1[i], e0[i]], [n0, n1, n1, n0], [(x0, 0), (x1, 0), (x1, s * w1), (x0, s * w0)])


def facet(part, fr, p, step):
    """A petal far off: two flat facets just over the orb, shaded as the groove's."""
    mx, my, ax, ay = p
    slope = math.radians(SLOPE)
    (x0, _), (xm, w), (x1, _) = petal_points(p, step, 2)
    w *= 0.82   # (a diamond's sides: about the petal's own area)
    d = fr.dir(mx, my)
    side = (fr.dir(mx - ay * 1e-4, my + ax * 1e-4) - d).normalized()
    tips = [fr.dir(mx + ax * x, my + ay * x) * (R + 0.0002) for x in (x0, x1)]
    for s in (1, -1):
        n = d * math.cos(slope) - side * (s * math.sin(slope))
        mid = fr.dir(mx - s * ay * w, my + s * ax * w) * (R + 0.0002)
        part.tri([tips[0], tips[1], mid], [n, n, n], [(0, 0), (0.05, 0), (0.025, s * 0.01)])


def skin(part, fr, loops, extra, keep, h=0.0):
    """The orb's surface between loops of points in the projection: the triangles whose middles keep() keeps."""
    verts, edges = [], []
    for loop in loops:
        a = len(verts)
        verts += [Vector(p) for p in loop]
        edges += [(a + i, a + (i + 1) % len(loop)) for i in range(len(loop))]
    verts += [Vector(p) for p in extra]
    out, _, faces, *_ = delaunay_2d_cdt(verts, edges, [], 0, 1e-7)
    dirs = [fr.dir(p.x, p.y) for p in out]
    for f in faces:
        u = sum(out[i].x for i in f) / 3
        v = sum(out[i].y for i in f) / 3
        if keep(u, v):
            part.tri([dirs[i] * (R + h) for i in f], [dirs[i] for i in f])


def circle(r, n, phase=0.0):
    return [(r * math.cos(math.tau * (i + phase) / n), r * math.sin(math.tau * (i + phase) / n)) for i in range(n)]


# ---------------------------------------------------------------------------------------------------------------- rings
def band(part, fr, profile, segs, notches=None):
    """A ring round a window's middle: its profile (degrees from the middle, metres over the orb), from the inside out over
    its top, each strip flat across; notches (how many, how deep, the profile's points they lower)."""
    pts = [((R + h) * math.sin(math.radians(t)), (R + h) * math.cos(math.radians(t))) for t, h in profile]
    low = [((R + h - notches[1]) * math.sin(math.radians(t)), (R + h - notches[1]) * math.cos(math.radians(t))) for t, h in profile] if notches else pts
    every = segs // notches[0] if notches else 0

    def row(i):
        """The profile's points at a segment's edge (a notch: lowered)."""
        cut = notches and i % every == every - 1
        return [low[k] if cut and k in notches[2] else pts[k] for k in range(len(pts))]

    def put(rz, phi):
        r, y = rz
        return fr.c * y + (fr.e1 * math.cos(phi) + fr.e2 * math.sin(phi)) * r
    for i in range(segs):
        p0, p1 = math.tau * i / segs, math.tau * (i + 1) / segs
        a, b = row(i), row((i + 1) % segs)
        for k in range(len(pts) - 1):
            q = [put(a[k], p0), put(b[k], p1), put(b[k + 1], p1), put(a[k + 1], p0)]
            if notches and (a[k] != b[k] or a[k + 1] != b[k + 1]):   # (a notch's side: as it lies)
                n = (q[1] - q[0]).cross(q[3] - q[0])
                if n.length < 1e-12:
                    n = (q[2] - q[1]).cross(q[3] - q[1])
                if n.dot(q[0]) < 0:
                    n = -n
                part.quad(q, [n] * 4)
                continue
            (r0, y0), (r1, y1) = a[k], a[k + 1]
            nr, ny = -(y1 - y0), r1 - r0   # (the strip's outside: left of the way along the profile)
            m0, m1 = (fr.c * ny + (fr.e1 * math.cos(p) + fr.e2 * math.sin(p)) * nr for p in (p0, p1))
            part.quad(q, [m0, m1, m1, m0])


def lathe(part, profile, segs, smooth=False):
    """A profile (r, y) turned about the axle, from its inside out over its top; smooth: its strips' normals blended."""
    ns = []
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        l = math.hypot(r1 - r0, y1 - y0)
        ns.append((-(y1 - y0) / l, (r1 - r0) / l))
    at = [((ns[max(k - 1, 0)][0] + ns[min(k, len(ns) - 1)][0]), (ns[max(k - 1, 0)][1] + ns[min(k, len(ns) - 1)][1])) for k in range(len(profile))]
    for i in range(segs):
        p0, p1 = math.tau * i / segs, math.tau * (i + 1) / segs
        for k in range(len(profile) - 1):
            q = [Vector((r * math.cos(p), y, r * math.sin(p))) for (r, y), p in ((profile[k], p0), (profile[k], p1), (profile[k + 1], p1), (profile[k + 1], p0))]
            na, nb = (at[k], at[k + 1]) if smooth else (ns[k], ns[k])
            nn = [Vector((n[0] * math.cos(p), n[1], n[0] * math.sin(p))) for n, p in ((na, p0), (na, p1), (nb, p1), (nb, p0))]
            part.quad(q, nn)


def fin(part, phi, r0, r1, y0, y1, half):
    """A little upright bar out from the axle at phi."""
    er, et = Vector((math.cos(phi), 0, math.sin(phi))), Vector((-math.sin(phi), 0, math.cos(phi)))
    up = Vector((0, 1, 0))

    def p(r, y, s):
        return er * r + up * y + et * (s * half)
    for s in (1, -1):
        part.quad([p(r0, y0, s), p(r1, y0, s), p(r1, y1, s), p(r0, y1, s)], [et * s] * 4)
    part.quad([p(r0, y1, 1), p(r1, y1, 1), p(r1, y1, -1), p(r0, y1, -1)], [up] * 4)
    part.quad([p(r0, y0, 1), p(r0, y1, 1), p(r0, y1, -1), p(r0, y0, -1)], [-er] * 4)


# --------------------------------------------------------------------------------------------------------------- the orb
def seen(fr, p, step, least=-0.10):
    """Whether a petal can be seen past the socket: ahead of the orb's middle, or nearly."""
    return all(fr.dir(u, v).y > least for u, v in outline(p, step, 2))


def front_petals():
    inner = rho(COLLAR_IN)
    return [p for p in lattice(STEP, PATCH) if min(math.hypot(u, v) for u, v in outline(p, STEP, 4)) > inner]


def side_petals(fr):
    return [p for p in lattice(STEP, PATCH) if seen(fr, p, STEP)]


def corner_petals(fr):
    """The lattice round a corner: the petals clear of the windows' bezels, of the studs and of the next corner's."""
    edge = math.cos(math.radians(BEZEL_OUT + 0.4))
    sign = [1 if x > 0 else -1 for x in fr.c]
    studs = [Vector([0.0 if k == i else fr.c[k] for k in range(3)]).normalized() for i in range(3)]
    out = []
    for p in lattice(CORNER_STEP, 16, math.pi / 3):
        ds = [fr.dir(u, v) for u, v in outline(p, CORNER_STEP, 4)]
        if all(max(abs(c) for c in d) < edge and all(d[k] * sign[k] > 0.004 for k in range(3))
               and all(d.dot(s) < math.cos(math.radians(STUD + 0.15)) for s in studs) for d in ds):
            out.append(p)
    return out


def corner_loop(fr, n, neck=6):
    """The edge of a corner's surface in its projection: round each of its three windows, across the necks between (its
    points on the great circle there, the same as the next corner's)."""
    w = [Vector([fr.c[k] / abs(fr.c[k]) if k == i else 0.0 for k in range(3)]) for i in range(3)]
    t = math.radians((RING_OUT + BEZEL_OUT) / 2)
    pts = []
    for a, b, c in ((w[0], w[1], w[2]), (w[2], w[0], w[1]), (w[1], w[2], w[0])):
        for k in range(n + 1):   # (round a, from b's side to c's)
            f = math.pi / 2 * k / n
            pts.append(a * math.cos(t) + (b * math.cos(f) + c * math.sin(f)) * math.sin(t))
        for k in range(1, neck):   # (the neck from a to c)
            f = t + (math.pi / 2 - 2 * t) * k / neck
            pts.append(a * math.cos(f) + c * math.sin(f))
    return [fr.uv(d) for d in pts]


def stud_frames():
    """The necks' middles that can be seen: between the front window and the sides, and between the sides."""
    out = []
    for a in (Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)), Vector((0, 0, -1))):
        out.append(Frame(a + Vector((0, 1, 0)), (0, 1, 0)))
    for x in (1, -1):
        for z in (1, -1):
            out.append(Frame((x, 0, z), (0, 1, 0)))
    return out


def window_rings(chrome, glow, fr, segs, level):
    if level == 0:
        band(chrome, fr, [(BEZEL_IN, -0.0025), (BEZEL_IN, 0.0004), (BEZEL_IN + 0.35, PROUD), (RING_IN - 0.35, PROUD), (RING_IN, 0.0006), (RING_IN, -0.0012)], segs)
        band(chrome, fr, [(RING_OUT, -0.0012), (RING_OUT, 0.0006), (RING_OUT + 0.35, PROUD), (BEZEL_OUT - 0.4, PROUD), (BEZEL_OUT, 0.0003), (BEZEL_OUT, -0.0025)],
             segs, (segs // 4, 0.0007, (3, 4)))
        band(glow, fr, [(RING_IN, -0.0004), (RING_IN + 0.55, 0.0003), (RING_OUT - 0.55, 0.0003), (RING_OUT, -0.0004)], segs)
    elif level == 1:
        band(chrome, fr, [(BEZEL_IN, 0.0), (BEZEL_IN + 0.5, PROUD), (RING_IN, 0.0004)], segs)
        band(chrome, fr, [(RING_OUT, 0.0004), (BEZEL_OUT - 0.5, PROUD), (BEZEL_OUT, 0.0)], segs)
        band(glow, fr, [(RING_IN, 0.0003), (RING_OUT, 0.0003)], segs)
    else:
        if level == 2:
            band(chrome, fr, [(BEZEL_IN, 0.0), (RING_IN, 0.0006)], segs)
            band(chrome, fr, [(RING_OUT, 0.0006), (BEZEL_OUT, 0.0)], segs)
        band(glow, fr, [(RING_IN, 0.0008), (RING_OUT, 0.0008)], segs)


def pupil(chrome, dark, glow, level):
    """The front window's middle: the pupil, its collar and steps, the fins between; the inner glowing ring."""
    segs = (48, 24, 16, 8)[level]

    def y(r, h=0.0):
        return math.sqrt(R * R - r * r) + h
    n = (9, 4, 3, 2)[level]   # the pupil's dome: an ellipse from its rim to its tip
    rim = y(PUPIL_R, -0.0012)
    dome = [(PUPIL_R * math.sin(math.pi / 2 * i / n), rim + (PUPIL_TIP - rim) * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
    lathe(glow, [(max(r, 1e-6), q) for r, q in dome], segs, smooth=True)
    if level == 0:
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
        a, b = IRIS - IRIS_HALF, IRIS + IRIS_HALF
        band(chrome, FRONT, [(a - IRIS_LIP, -0.0022), (a - IRIS_LIP, 0.0006), (a - IRIS_LIP + 0.25, 0.0011), (a - 0.2, 0.0011), (a, 0.0008), (a, 0.0)], 56)
        band(chrome, FRONT, [(b, 0.0), (b, 0.0008), (b + 0.2, 0.0011), (b + IRIS_LIP - 0.25, 0.0011), (b + IRIS_LIP, 0.0006), (b + IRIS_LIP, -0.0022)], 56)
        band(glow, FRONT, [(a, 0.00025), (a + 0.35, 0.0006), (b - 0.35, 0.0006), (b, 0.00025)], 56)
        for i in range(12):   # (the flower's middle petals go on over the pupil, as lines)
            line(dark, i, rim)
        return
    if level <= 2:
        ro = COLLAR_OUT
        band(chrome, FRONT, [(theta_of(PUPIL_R), -0.0012), (COLLAR_IN, 0.0009), (ro, 0.0004)], segs)
        a, b = IRIS - IRIS_HALF, IRIS + IRIS_HALF
        if level == 1:
            band(chrome, FRONT, [(a - IRIS_LIP, 0.0002), (a, 0.0006)], RINGS[1])
            band(chrome, FRONT, [(b, 0.0006), (b + IRIS_LIP, 0.0002)], RINGS[1])
        band(glow, FRONT, [(a, 0.0006), (b, 0.0006)], RINGS[level])


def line(part, i, rim):
    """One of the 12 arcs of the flower's middle petals, a thin line just over the pupil's dome, from near its tip to its rim."""
    turn = math.pi / 3 * (i // 2)
    s = 1 if i % 2 else -1
    cx, cy = STEP * math.cos(turn + s * math.pi / 3), STEP * math.sin(turn + s * math.pi / 3)   # (its circle's middle)

    def put(q):
        u, v = q
        d = FRONT.dir(u, v)
        r = R * math.hypot(d.x, d.z)
        r = min(r, PUPIL_R * 0.975)
        y = rim + (PUPIL_TIP - rim) * math.sqrt(max(0.0, 1 - (r / PUPIL_R) ** 2))
        n = Vector((d.x / PUPIL_R ** 2, (y - rim) / (PUPIL_TIP - rim) ** 2 if y > rim else 1e-3, d.z / PUPIL_R ** 2)).normalized()
        k = r / max(1e-9, math.hypot(d.x, d.z))
        return Vector((d.x * k, y, d.z * k)) + n * 0.00028, n
    rows = []
    for j in range(13):
        a = math.radians(7 + (45.5 - 7) * j / 12)   # (along the petal, seen from its circle's middle: 0 the pupil's middle)
        ang = turn + s * math.pi / 3 + math.pi - s * a
        rows.append([put((cx + (STEP + w) * math.cos(ang), cy + (STEP + w) * math.sin(ang))) for w in (-PUPIL_LINE / 2, PUPIL_LINE / 2)])
    for (a, b), (c, d) in zip(rows, rows[1:]):
        part.quad([a[0], b[0], d[0], c[0]], [a[1], b[1], d[1], c[1]])


def theta_of(r):
    return math.degrees(math.asin(r / R))


def stud(chrome, fr, level):
    segs = 14 if level == 0 else 8
    if level == 0:
        prof = [(STUD, -0.0015), (STUD, 0.0003), (STUD - 0.4, 0.0007), (STUD - 0.85, 0.0007), (STUD - 1.0, 0.0001), (1.75, 0.0001), (1.5, 0.0008), (0.02, 0.0016)]
    else:
        prof = [(STUD, 0.0), (STUD - 0.5, 0.0008), (0.02, 0.0013)]
    band(chrome, fr, prof[::-1], segs)


def ball(part, rows, segs, r=R):
    """A plain ball, its rows about the axle."""
    def p(i, j):
        a, f = math.pi * i / rows, math.tau * j / segs
        return Vector((math.sin(a) * math.cos(f), math.cos(a), math.sin(a) * math.sin(f)))
    for i in range(rows):
        for j in range(segs):
            q = [p(i, j), p(i, j + 1), p(i + 1, j + 1), p(i + 1, j)]
            part.quad([x * r for x in q], q)


def meshes(level, offset=(0.0, 0.0, 0.0)):
    """The oculus at a detail level: (name, material, mesh) of each part."""
    dark, petal, chrome, glow = (Part("OculusOrb", DARK), Part("OculusPetals", PETAL, 3.0), Part("OculusChrome", CHROME), Part("OculusGlow", GLOW))
    segs = RINGS[level]
    if level <= 2:
        for fr in [FRONT] + SIDES:
            window_rings(chrome, glow, fr, 80 if fr is FRONT and level == 0 else segs, level)
        window_rings(chrome, glow, BACK, 24 if level < 2 else 12, max(level, 1) if level < 2 else 3)
        pupil(chrome, dark, glow, level)
    if level == 0:
        edge = circle(rho((BEZEL_IN + RING_IN) / 2), 64)
        far = rho((BEZEL_IN + RING_IN) / 2)
        # the windows' flowers
        for fr, ps, k in [(FRONT, front_petals(), ARC[0])] + [(fr, side_petals(fr), ARC[0] - 1) for fr in SIDES]:
            for p in ps:
                carve(petal, fr, p, STEP, k)
            loops = [edge] + [outline(p, STEP, k) for p in ps]
            hole = 0.0
            if fr is FRONT:
                hole = rho((COLLAR_IN + COLLAR_OUT) / 2)
                loops.append(circle(hole, 48))
            extra = [(x, y) for x, y in lattice_points(STEP * 1.5, 9) if math.hypot(x, y) < far * 0.95 and not any(in_petal(x, y, p, STEP * 1.08) for p in ps)
                     and math.hypot(x, y) > hole * 1.15] if fr is not FRONT else []
            skin(dark, fr, loops, extra, lambda u, v: hole * 0.999 < math.hypot(u, v) < far and not any(in_petal(u, v, p, STEP) for p in ps))
        # the back window: its surface alone
        skin(dark, BACK, [circle(far, 32)], circle(far * 0.6, 12) + [(0.0, 0.0)], lambda u, v: True)
        lathe(chrome, [(1e-6, -AXLE[1]), (AXLE[0], -AXLE[1]), (AXLE[0], -0.10)][::-1], 16)
        # between the windows
        wall = math.cos(math.radians((RING_OUT + BEZEL_OUT) / 2))
        for fr in corners():
            ahead = fr.c.y > 0
            ps = corner_petals(fr) if ahead else []
            for p in ps:
                carve(petal, fr, p, CORNER_STEP, ARC[0] - 1)
            sign = [1 if x > 0 else -1 for x in fr.c]
            loop = corner_loop(fr, 16)
            extra = [] if ahead else [(x, y) for x, y in lattice_points(CORNER_STEP * 1.5, 9)
                                      if max(abs(c) for c in fr.dir(x, y)) < wall - 0.03 and all(fr.dir(x, y)[k] * sign[k] > 0.05 for k in range(3))]

            def inside(u, v, fr=fr, sign=sign, ps=ps):
                d = fr.dir(u, v)
                return max(abs(c) for c in d) < wall + 1e-4 and all(d[k] * sign[k] > -1e-4 for k in range(3)) and not any(in_petal(u, v, p, CORNER_STEP) for p in ps)
            skin(dark, fr, [loop] + [outline(p, CORNER_STEP, ARC[0] - 1) for p in ps], extra, inside)
        for fr in stud_frames():
            stud(chrome, fr, 0)
    elif level <= 2:
        ball(dark, (18, 12)[level - 1], (32, 20)[level - 1], R - (0.0003 if level == 1 else 0.0008))   # (a little in: its flats
        #                                   under the facets lying on the round of it)
        for p in front_petals():
            facet(petal, FRONT, p, STEP)
        for fr in SIDES:
            for p in side_petals(fr):
                if level == 1 or seen(fr, p, STEP, 0.10):
                    facet(petal, fr, p, STEP)
        if level == 1:
            for fr in corners()[:4]:
                for p in corner_petals(fr):
                    facet(petal, fr, p, CORNER_STEP)
            for fr in stud_frames():
                stud(chrome, fr, 1)
            lathe(chrome, [(AXLE[0], -0.10), (AXLE[0], -AXLE[1]), (1e-6, -AXLE[1])], 8)
    elif level == 3:
        ball(dark, 8, 12)
        for fr in [FRONT] + SIDES:
            window_rings(chrome, glow, fr, segs, 3)
        pupil(chrome, dark, glow, 3)
    else:
        ball(dark, 3, 5)
        k = (0.0, R + 0.002, 0.0)   # (its glow: the pupil alone, a little box)
        a = 0.022
        c = [Vector((sx * a, k[1] - 0.02 + sy * 0.02, sz * a)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for ids, n in (((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)), ((2, 3, 7, 6), (0, 1, 0)),
                       ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))):
            glow.quad([c[i] for i in ids], [Vector(n)] * 4)
    return [(p.name, p.material, p.mesh(offset)) for p in (dark, petal, chrome, glow) if p.faces]


def lattice_points(step, n2):
    return [(step * (i + j / 2), step * j * HALF_CIRCLE) for i in range(-4, 5) for j in range(-4, 5) if i * i + i * j + j * j <= n2]
