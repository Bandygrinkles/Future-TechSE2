"""Blender-side: the grinder's oculus (the user, with screenshots of it held: "can we redo it a bit so the pattern
can flow across the entire orb for the grinder"). The Plasma Cannon's lit oculus (ftlitflower: its pupil, collar, grooved
petals and glow) with the Flower of Life all round the orb, not only over its front: the grinder holds it in the open.

The lattice: an icosahedron's faces cut into a triangular grid (FREQUENCY steps an edge), pushed out onto the orb and evened
out by springs, one of its corners under the pupil and the opposite one at the axle. Each point has six petals round it but
the icosahedron's twelve corners, which have five. A petal is the overlap of the two circles round the points either side of
an edge, laid out flat about the edge's middle (so it meets its neighbours at the lattice's points): a groove with bright
metal walls down to a glowing floor, as ftlitflower's. The pupil's five come out from under its collar; the axle's five are
left out (the axle stands there). The dark orb between them is cut per triangle of the lattice.

meshes(level, offset, glow slot) gives its parts at one of LEVELS detail levels: 0 all of it, 1 and 2 the petals flat on a
plain ball, 3 and 4 a ball in an even glow, as bright as the petals are on the whole. Its own space: the orb's middle at the
origin, its axle along +Y (the pupil's end).
"""
import math

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import ftlitflower
from ftflower import AXLE, CHROME, COLLAR_IN, COLLAR_OUT, DARK, HALF_CIRCLE, PETAL, PUPIL_LINE, PUPIL_R, PUPIL_TIP, R, Part, ball, lathe, theta_of
from ftglow import glow_u
from ftlitflower import DEPTH, FLAT, INSET, LIT_SHARE, TIPS, WALL, Glow

LEVELS = 5
FREQUENCY = 4                       # the lattice's steps along an icosahedron's edge (a petal about 16 degrees long)
SPRINGS = (600, 0.15)               # evening it out: steps, how far a step goes
ARC = 6                             # a petal's side in this many pieces (the nearest level)
CUT = COLLAR_OUT - 0.3              # the pupil's five petals: cut here (degrees from the pupil), under its collar's rim
HOLE = (COLLAR_IN + COLLAR_OUT) / 2   # the dark orb's edge under the collar (degrees from the pupil)
AXLE_HOLE = theta_of(AXLE[0]) - 0.4   # and inside the axle (degrees from the orb's far end)
AXLE_CLEAR = theta_of(AXLE[0]) + 1.0  # petals nearer the axle than this are left out
CLEAR = COLLAR_OUT + 0.3            # every other petal stays this far from the pupil (degrees)
BRIGHT = 1.0                        # the petals' floors: this much of the glow's full strength (their tips TIPS of it)
UP, DOWN = Vector((0, 1, 0)), Vector((0, -1, 0))
RIM = math.sqrt(R * R - PUPIL_R * PUPIL_R) - 0.0012   # (the pupil's dome's rim: ftlitflower.pupil's)


# ------------------------------------------------------------------------------------------------------------- lattice
def icosahedron():
    """Its corners (one on +Y, two rings of five, one on -Y) and faces."""
    lat = math.atan(0.5)

    def ring(y, turn):
        return [Vector((math.cos(lat) * math.cos(a), y * math.sin(lat), math.cos(lat) * math.sin(a)))
                for a in (math.tau * (i + turn) / 5 for i in range(5))]
    corners = [UP.copy()] + ring(1, 0.0) + ring(-1, 0.5) + [DOWN.copy()]
    faces = []
    for i in range(5):
        j = (i + 1) % 5
        faces += [(0, 1 + i, 1 + j), (1 + i, 6 + i, 1 + j), (1 + j, 6 + i, 6 + j), (11, 6 + j, 6 + i)]
    return corners, faces


class Lattice:
    """The lattice's points (unit directions), its triangles (outward), its edges (each with the two points across it), the
    points under the pupil and at the axle."""

    def __init__(self, n=FREQUENCY):
        corners, faces = icosahedron()
        index, self.points, tris = {}, [], []

        def point(f, i, j):
            key = tuple(sorted((k, w) for k, w in zip(f, (n - i - j, i, j)) if w))
            if key not in index:
                index[key] = len(self.points)
                self.points.append(sum((corners[k] * w for k, w in key), Vector()).normalized())
            return index[key]
        for f in faces:
            for i in range(n):
                for j in range(n - i):
                    tris.append((point(f, i, j), point(f, i + 1, j), point(f, i, j + 1)))
                    if i + j < n - 1:
                        tris.append((point(f, i + 1, j), point(f, i + 1, j + 1), point(f, i, j + 1)))
        self.top, self.bottom = index[((0, n),)], index[((11, n),)]
        self.edges = {}
        for t in tris:
            for k in range(3):
                self.edges.setdefault(frozenset((t[k], t[(k + 1) % 3])), []).append(t[(k + 2) % 3])
        self.relax()
        p = self.points
        self.tris = [t if (p[t[1]] - p[t[0]]).cross(p[t[2]] - p[t[0]]).dot(p[t[0]]) > 0 else (t[0], t[2], t[1]) for t in tris]

    def relax(self):
        """Springs along the edges, all pulling toward the same length: the triangles near even (the two poles held)."""
        pairs = [tuple(e) for e in self.edges]
        steps, rate = SPRINGS
        for _ in range(steps):
            mean = sum((self.points[a] - self.points[b]).length for a, b in pairs) / len(pairs)
            push = [Vector() for _ in self.points]
            for a, b in pairs:
                d = self.points[b] - self.points[a]
                f = d * ((d.length - mean) / d.length)
                push[a] += f
                push[b] -= f
            for i, v in enumerate(self.points):
                if i not in (self.top, self.bottom):
                    self.points[i] = (v + push[i] * rate).normalized()

    def spread(self):
        """The shortest and longest edge (degrees)."""
        a = [math.degrees(self.points[x].angle(self.points[y])) for x, y in (tuple(e) for e in self.edges)]
        return min(a), max(a)


class Petal:
    """A petal along the edge from point a to b, laid out flat about the edge's middle m (gnomonic: x along it, w across),
    a at (-h, 0) and b at (h, 0); the lattice's step there 2h."""

    def __init__(self, ends, pa, pb):
        self.ends = ends
        self.m = (pa + pb).normalized()
        d = pb - pa
        self.a = (d - self.m * d.dot(self.m)).normalized()
        self.b = self.m.cross(self.a)
        self.span = pa.angle(pb)
        self.step = 2 * math.tan(self.span / 2)
        self.cut = None

    def dir(self, x, w):
        return (self.m + self.a * x + self.b * w).normalized()

    def side(self, p):
        """Which side (w's sign) a point is on."""
        return 1 if (p - self.m).dot(self.b) > 0 else -1

    def outline(self, inset, k):
        """Its edge on one side, tip to tip (a cut one: from its cut), k pieces: (along, half width)."""
        s = self.step
        r = s * (1 - inset)
        top = math.acos(s * HALF_CIRCLE / r)
        start = -top if self.cut is None else math.asin(self.cut / r)
        return [(r * math.sin(t), max(0.0, r * math.cos(t) - s * HALF_CIRCLE)) for t in (start + (top - start) * i / k for i in range(k + 1))]


def petals(lat):
    """A petal on every edge: the pupil's five laid out from it and cut under its collar, none round the axle."""
    out = {}
    for e in lat.edges:
        a, b = tuple(e)
        if lat.bottom in e:
            continue
        if b == lat.top:
            a, b = b, a
        p = Petal((a, b), lat.points[a], lat.points[b])
        if a == lat.top:
            p.cut = math.tan(math.radians(CUT) - p.span / 2)
        else:
            far = [math.degrees(p.dir(x, s * w).angle(UP)) for x, w in p.outline(INSET, 4) for s in (1, -1)]
            near = [math.degrees(p.dir(x, s * w).angle(DOWN)) for x, w in p.outline(INSET, 4) for s in (1, -1)]
            if min(near) < AXLE_CLEAR:
                continue
            if min(far) < CLEAR:
                raise SystemExit(f"ftglobeflower: a petal reaches {min(far):.2f} degrees from the pupil, under its collar")
        out[e] = p
    return out


# --------------------------------------------------------------------------------------------------------------- petals
def groove(walls, glow, p, k):
    """A petal: a groove with metal walls down to its glowing floor (ftlitflower.groove, laid out about its edge)."""
    s = p.step
    outer, inner = p.outline(INSET, k), p.outline(INSET + WALL, k)
    deep = WALL * s * R * DEPTH
    slope = math.atan(DEPTH)

    def out(x, w, sgn):
        """A wall's normal at a place along it: out of the orb, leaning in over the petal."""
        d = p.dir(x, w)
        r = s * (1 - INSET)
        cx, cy = x / r, (w * sgn + s * HALF_CIRCLE) / r   # (across its circle there)
        side = p.dir(x + cx * 1e-4, w + sgn * cy * 1e-4) - d
        return (d * math.cos(slope) - side.normalized() * math.sin(slope)).normalized()
    c = R * walls.uv_scale
    for sgn in (1, -1):
        for (x0, w0), (x1, w1), (a0, v0), (a1, v1) in zip(outer, outer[1:], inner, inner[1:]):
            q = [p.dir(x0, sgn * w0) * R, p.dir(x1, sgn * w1) * R, p.dir(a1, sgn * v1) * (R - deep), p.dir(a0, sgn * v0) * (R - deep)]
            n0, n1 = out(x0, sgn * w0, sgn), out(x1, sgn * w1, sgn)
            walls.quad(q, [n0, n1, n1, n0], [(x0 * c, sgn * w0 * c), (x1 * c, sgn * w1 * c), (a1 * c, sgn * v1 * c), (a0 * c, sgn * v0 * c)])
    longest = inner[-1][0]
    for (a0, v0), (a1, v1) in zip(inner, inner[1:]):
        q = [p.dir(a0, -v0) * (R - deep), p.dir(a1, -v1) * (R - deep), p.dir(a1, v1) * (R - deep), p.dir(a0, v0) * (R - deep)]
        u0, u1 = (glow_u(BRIGHT * (1 - (1 - TIPS) * (abs(a) / longest) ** 2)) + 0.003 * a / longest for a in (a0, a1))
        glow.quad(q, [p.m] * 4, [(u0, 0.5 - v0), (u1, 0.5 - v1), (u1, 0.5 + v1), (u0, 0.5 + v0)])


def flat(glow, p):
    """A petal further off: a glowing diamond just over the orb, as much light as the petal's floor."""
    (x0, _), (xm, w), (x1, _) = p.outline(INSET + WALL, 2)
    w *= 4 / 3
    tip0, tip1 = (p.dir(x, 0.0) * (R + FLAT) for x in (x0, x1))
    left, right = (p.dir(xm, s * w) * (R + FLAT) for s in (1, -1))
    ut, um = glow_u(BRIGHT * TIPS), glow_u(BRIGHT)
    glow.tri([tip0, right, left], [p.m] * 3, [(ut, 0.5), (um, 0.49), (um, 0.51)])
    glow.tri([tip1, left, right], [p.m] * 3, [(ut, 0.5), (um, 0.51), (um, 0.49)])


def lines(part, ps):
    """The pupil's five petals' sides go on over its dome as thin lines, from near its middle to its rim."""
    end = theta_of(PUPIL_R * 0.972)
    for p in ps:
        s = p.step
        for sgn in (1, -1):
            def spot(t, rad):   # (along the circle bounding that side: t from its top, -30 degrees at the pupil's middle)
                return p.dir(rad * math.sin(t), sgn * (rad * math.cos(t) - s * HALF_CIRCLE))
            first = last = math.radians(-23.0)
            while math.degrees(spot(last, s).angle(UP)) < end:
                last += math.radians(0.25)
            rows = [[put(spot(first + (last - first) * j / 11, s + w)) for w in (-PUPIL_LINE / 2, PUPIL_LINE / 2)] for j in range(12)]
            for (a, b), (c, d) in zip(rows, rows[1:]):
                part.quad([a[0], b[0], d[0], c[0]], [a[1], b[1], d[1], c[1]])


def put(d):
    """A direction's place just over the pupil's dome, and the dome's normal there (ftlitflower.line's)."""
    r = min(R * math.hypot(d.x, d.z), PUPIL_R * 0.975)
    y = RIM + (PUPIL_TIP - RIM) * math.sqrt(max(0.0, 1 - (r / PUPIL_R) ** 2))
    n = Vector((d.x / PUPIL_R ** 2, (y - RIM) / (PUPIL_TIP - RIM) ** 2 if y > RIM else 1e-3, d.z / PUPIL_R ** 2)).normalized()
    k = r / max(1e-9, math.hypot(d.x, d.z))
    return Vector((d.x * k, y, d.z * k)) + n * 0.00028, n


# ----------------------------------------------------------------------------------------------------------------- orb
def ring(axis, deg, n):
    """Directions round an axis (+Y or -Y), deg from it."""
    e1 = Vector((1, 0, 0))
    e2 = axis.cross(e1)
    t = math.radians(deg)
    return [axis * math.cos(t) + (e1 * math.cos(f) + e2 * math.sin(f)) * math.sin(t) for f in (math.tau * i / n for i in range(n))]


def inside(q, poly):
    c = False
    for a, b in zip(poly, poly[-1:] + poly[:-1]):
        if (a.y > q.y) != (b.y > q.y) and q.x < (b.x - a.x) * (q.y - a.y) / (b.y - a.y) + a.x:
            c = not c
    return c


def skin(dark, lat, ps):
    """The dark orb between the petals: each triangle of the lattice less the halves of its three petals (and the pupil's and
    the axle's holes), triangulated flat about its middle."""
    pts = lat.points
    for t in lat.tris:
        loop = []
        for k in range(3):
            a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            loop.append(pts[a])
            p = ps.get(frozenset((a, b)))
            if p is None:
                continue
            sgn = p.side(pts[c])
            run = [(x, sgn * w) for x, w in p.outline(INSET, ARC)]
            if p.cut is not None:
                run = [(p.cut, 0.0)] + run
            if p.ends[0] != a:
                run.reverse()
            loop += [p.dir(x, w) for x, w in run]
        g = (pts[t[0]] + pts[t[1]] + pts[t[2]]).normalized()
        e1 = (pts[t[0]] - g * pts[t[0]].dot(g)).normalized()
        e2 = g.cross(e1)

        def flat2(d):
            return Vector((d.dot(e1) / d.dot(g), d.dot(e2) / d.dot(g)))
        holes = [(UP, HOLE)] if lat.top in t else [(DOWN, AXLE_HOLE)] if lat.bottom in t else []
        dirs = list(loop)
        verts = [flat2(d) for d in loop]
        edges = [(i, (i + 1) % len(loop)) for i in range(len(loop))]
        for axis, deg in holes:
            circle = ring(axis, deg, 72)
            first = len(verts)
            dirs += circle
            verts += [flat2(d) for d in circle]
            edges += [(first + i, first + (i + 1) % len(circle)) for i in range(len(circle))]
        out, _, faces, orig, *_ = delaunay_2d_cdt(verts, edges, [], 0, 1e-9)
        poly = verts[:len(loop)]
        for f in faces:
            mid = sum((out[i] for i in f), Vector((0.0, 0.0))) / 3
            if not inside(mid, poly):
                continue
            if any(math.degrees((g + e1 * mid.x + e2 * mid.y).normalized().angle(axis)) < deg for axis, deg in holes):
                continue
            ds = [dirs[orig[i][0]] if orig[i] else (g + e1 * out[i].x + e2 * out[i].y).normalized() for i in f]
            dark.tri([d * R for d in ds], ds)


def glow_ball(glow, rows, segs, first=0.0):
    """Far off: the orb in an even glow (from first degrees off the pupil), as much light as the petals on the whole."""
    u = glow_u(LIT_SHARE * BRIGHT * 0.9)
    a0 = math.radians(first)

    def p(i, j):
        a, f = a0 + (math.pi - a0) * i / rows, math.tau * j / segs
        return Vector((math.sin(a) * math.cos(f), math.cos(a), math.sin(a) * math.sin(f)))
    for i in range(rows):
        for j in range(segs):
            q = [p(i, j), p(i, j + 1), p(i + 1, j + 1), p(i + 1, j)]
            glow.quad([x * (R + 0.0012) for x in q], q, [(u, 0.49), (u, 0.51), (u, 0.51), (u, 0.49)])


def meshes(level, offset=(0.0, 0.0, 0.0), slot="EmissiveWhite", core=False):
    """The oculus at a detail level: (name, material, mesh) of each part. core: a dark ball inside the far levels' glow too
    (as ftlitflower's: for a forge that makes the glow a model of its own, so the other isn't empty there; the Plasma
    Railgun's)."""
    dark, walls, chrome = Part("OculusOrb", DARK), Part("OculusPetals", PETAL, 3.0), Part("OculusChrome", CHROME)
    glow = Glow("OculusGlow", "GlobeGlow")   # (named so: ftflower's Part puts every EmissiveWhite face on its picture's bright
    #                                           middle, whatever its own place in it; the slot's name goes on the mesh)
    lat = Lattice()
    ps = petals(lat)
    if level <= 3:
        ftlitflower.pupil(chrome, dark, glow, level, lines=False)
    if level == 0:
        lines(dark, [p for p in ps.values() if p.cut is not None])
        for p in ps.values():
            groove(walls, glow, p, ARC)
        skin(dark, lat, ps)
        lathe(chrome, [(AXLE[0], -0.10), (AXLE[0], -AXLE[1]), (1e-6, -AXLE[1])], 16)
    elif level <= 2:
        ball(dark, (18, 12)[level - 1], (32, 20)[level - 1], R - 0.0003 if level == 1 else 0.955 * R)
        for p in ps.values():
            flat(glow, p)
        if level == 1:
            lathe(chrome, [(AXLE[0], -0.10), (AXLE[0], -AXLE[1]), (1e-6, -AXLE[1])], 8)
    elif level == 3:
        glow_ball(glow, 6, 12, COLLAR_OUT)
        if core:
            ball(dark, 8, 12, 0.74 * R)
    else:
        glow_ball(glow, 3, 6)
        if core:
            ball(dark, 3, 5, 0.6 * R)
        k = (0.0, R + 0.002, 0.0)   # (its pupil a little box)
        a = 0.011
        c = [Vector((sx * a, k[1] - 0.004 + sy * 0.006, sz * a)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for ids, n in (((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))):
            glow.quad([c[i] for i in ids], [Vector(n)] * 4)
    return [(p.name, slot if p is glow else p.material, p.mesh(offset)) for p in (dark, walls, chrome, glow) if p.faces]
