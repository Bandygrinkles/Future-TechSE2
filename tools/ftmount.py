"""Blender-side parts shared by the railgun forges (tools/railgun/forge_plasma_railgun.py, the turret's;
tools/fixed/forge_fixed_gun.py, the fixed railguns'): the barrel's mounts (the user of the 5 m one: "some of
the pipe is clipping into the mounting bracket ... so the bars have proper mounting points on the base of the stand and
the muzzle; so they don't look like pipes clipping through things"; then "do the same for the turret and small fixed
railgun as well"):
  - a chrome mount plate on the housing's front, riveted (ftrear's domed rivets on dark washers: chrome on chrome alone
    vanishes), the three cables leaving it through glands (a dark boss, a chrome hex nut, a dark boot), the two recoil
    cylinders bolted to it on dark flanges;
  - the cables' path: out of their glands, eased down onto their run over the mount collar, lower over the brackets,
    sagging a little between their clips but never onto what's under them (checked: the forge stops), ending at the last
    ring (before in glands on a chrome feed plate behind the muzzle; the user: "take the front plate off... take
    the chrome metal pipes off from the front plate and bring them back to the top ring");
  - on each ring a dark bracket up to each cable, a chrome clip round it (on the last ring a chrome end fitting over its end);
  - a chrome seal where each recoil rod leaves its cylinder, a chrome nut each side of the lug the rods run through.
In the barrel's own space (+Y along it, ahead; Z up), metres. Parts come back as (name, build, material, y, keep): y where
it is along the barrel (for a forge's broken pieces), keep the last of the forge's detail levels it is in. fine: the 5 m
one's detail (rounder rivets, washers, bosses and clips; parts kept further off); otherwise lighter (the turret's size,
under the SDK's limits).
"""
import math

import bmesh
from mathutils import Matrix, Vector

import ftturret   # (its builders: the forges' own cyl and tube)

CH, D = "Chrome", "PaintedMetalDarker"
RIVET = (0.0075, 0.004, 0.0105, 0.0012)   # a rivet's dome (radius, height), the dark washer under it (radius, thickness)
PLATE_T, PLATE_SINK, CHAMFER = 0.010, 0.002, 0.003   # the mount plate: proud of the housing, into it; its edges' chamfer
BOSS = (-0.002, 0.012, 0.021)             # a gland's dark boss: from, to (out of its face), radius
NUT = (0.012, 0.022, 0.0185)              # its chrome hex nut: from, to, radius (to its corners)
BOOT = (0.022, 0.040, 0.015, 0.0125)      # its dark boot: from, to, radius at the nut, at its end
CABLE_IN, CABLE_FREE, EASE = 0.004, 0.052, 0.16   # a cable's end in its gland; where it's out of its boot; its bend's length
CLEAR = 0.003                             # how far a cable keeps off what's under it (the check wants 2 mm)
END_FIT = (-0.006, 0.010, 0.017, 0.004)   # a cable's end fitting on the last ring: from, to its nose, to its tip (along the
#                                           barrel from the ring's middle); the cable's end in it
CYLINDER_R = 0.022 # the recoil cylinders' radius (0.024 before: their flanges' bolts half
#                                           under them, the user: "rivets which are partially hidden by the black metal bar")
FLANGE_BOLT = 0.0045                      # those bolts' heads (to their corners), at the flanges' corners clear of the cylinders


def joined(builds):
    """Several shapes as one part."""
    def b(bm, segs):
        out = []
        for f in builds:
            out += f(bm, segs) or []
        return out
    return b


def rbox(center, size, angle, axis="Y"):
    """A box turned about an axis through its middle by angle, then placed at center."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(angle, 3, axis), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def bevelled_box(lo, hi, bevel):
    """A box from lo to hi, its edges chamfered by bevel."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(hi) - Vector(lo), verts=vs)
        bmesh.ops.translate(bm, vec=(Vector(hi) + Vector(lo)) / 2, verts=vs)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in vs], offset=bevel, segments=1, affect="EDGES",
                        profile=0.5, clamp_overlap=True)
        return []
    return b


def octagon_xz(hw, hh, ch):
    """An octagon across the barrel ((x, z) points: half width, half height, its corners cut), counter-clockwise."""
    return [(-hw + ch, -hh), (hw - ch, -hh), (hw, -hh + ch), (hw, hh - ch), (hw - ch, hh), (-hw + ch, hh), (-hw, hh - ch), (-hw, -hh + ch)]


def inset_oct(hw, hh, ch, d):
    """octagon_xz(hw, hh, ch) with its edges d in all round (its cut corners kept at 45 degrees)."""
    return octagon_xz(hw - d, hh - d, max(ch - (2 - math.sqrt(2)) * d, 0.0))


def loft_y(rings):
    """A closed solid along the barrel through polygons across it ((x, z) points, as many each), each at its y."""
    def b(bm, segs):
        loops = [[bm.verts.new((x, y, z)) for x, z in poly] for poly, y in rings]
        n = len(loops[0])
        faces = [bm.faces.new(loops[0]), bm.faces.new(loops[-1])]
        for p, q in zip(loops, loops[1:]):
            for i in range(n):
                j = (i + 1) % n
                faces.append(bm.faces.new([p[i], p[j], q[j], q[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def ring_spots(r, count, phase=0.0, degrees=None):
    """(x, z) places round the barrel's axis r out: count of them evenly (phase: in steps), or at the given angles."""
    angles = [math.radians(d) for d in degrees] if degrees else [2 * math.pi * (k + phase) / count for k in range(count)]
    return [(r * math.cos(a), r * math.sin(a)) for a in angles]


def outline_spots(outline, inset, count, avoid):
    """count places evenly round an octagon (octagon_xz's outline) inset from its edge, symmetric about its upright
    middle, without those within reach of avoid's: (x, z, reach) round a point, (x0, z0, x1, z1, reach) round a box."""
    poly = inset_oct(*outline, inset)
    edges = list(zip(poly, poly[1:] + poly[:1]))
    lengths = [math.dist(p, q) for p, q in edges]
    total = sum(lengths)
    start = lengths[0] / 2   # (the bottom edge's middle)
    spots = []
    for k in range(count):
        d = (start + total * (k + 0.5) / count) % total
        for (p, q), length in zip(edges, lengths):
            if d <= length:
                t = d / length
                spots.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
                break
            d -= length

    def clear(s):
        for a in avoid:
            if len(a) == 3:
                if math.dist(s, a[:2]) < a[2]:
                    return False
            elif math.hypot(max(a[0] - s[0], 0.0, s[0] - a[2]), max(a[1] - s[1], 0.0, s[1] - a[3])) < a[4]:
                return False
        return True
    return [s for s in spots if clear(s)]


def face_rivets(y, spots, radius=RIVET[0], height=RIVET[1], facing=1, sides=8, rings=3):
    """Round rivet heads on a face across the barrel at y looking ahead (facing 1) or back (-1), at spots ((x, z)): each a
    low dome (sides round, rings up it), its foot 0.5 mm into the face; shaded smooth."""
    def b(bm, segs):
        smooth = []
        for cx, cz in spots:
            loops = []
            for j in range(rings):
                t = j / rings * math.pi / 2
                r, h = radius * math.cos(t), y + facing * (height * math.sin(t) - 0.0005)
                loops.append([bm.verts.new((cx + r * math.cos(2 * math.pi * i / sides), h, cz + r * math.sin(2 * math.pi * i / sides)))
                              for i in range(sides)])
            top = bm.verts.new((cx, y + facing * (height - 0.0005), cz))
            faces = [bm.faces.new((p[i], q[i], q[(i + 1) % sides], p[(i + 1) % sides])) for p, q in zip(loops, loops[1:]) for i in range(sides)]
            faces += [bm.faces.new((loops[-1][(i + 1) % sides], loops[-1][i], top)) for i in range(sides)]
            foot = bm.faces.new(list(reversed(loops[0])))   # (closed: its normals face out)
            bmesh.ops.recalc_face_normals(bm, faces=faces + [foot])
            smooth += faces
        return smooth
    return b


def hexes(y0, y1, spots, r):
    """Hex heads (bolts, nuts) along the barrel from y0 to y1 at spots ((x, z)), r round their corners."""
    return joined([ftturret.cyl((x, (y0 + y1) / 2, z), r, abs(y1 - y0), axis="Y", segs_scale=0.0, min_segs=6) for x, z in spots])


def riveted(name, y, spots, keep, facing=1, fine=True):
    """Rivets on dark washers on a face at y (facing as face_rivets): the washers' and the rivets' parts."""
    wr, wt = RIVET[2], RIVET[3]
    washers = joined([ftturret.cyl((x, y + facing * (wt / 2 - 0.0003), z), wr, wt, axis="Y", segs_scale=0.25 if fine else 0.0,
                                   min_segs=8 if fine else 6) for x, z in spots])
    rivets = face_rivets(y + facing * (wt - 0.0003), spots, facing=facing, sides=8 if fine else 6, rings=3 if fine else 2)
    return [(f"{name}Washers", washers, D, y, keep), (f"{name}Rivets", rivets, CH, y, keep)]


def glands(name, y, spots, facing, fine):
    """Cable glands on a face at y (facing 1: looking ahead, -1: back): a dark boss, a chrome hex nut, a dark boot the
    cable leaves through."""
    def along(d0, d1):
        return y + facing * d0, y + facing * d1
    b0, b1 = along(*BOSS[:2])
    n0, n1 = along(*NUT[:2])
    t0, t1 = along(*BOOT[:2])
    boot0, boot1 = (BOOT[2], BOOT[3]) if facing > 0 else (BOOT[3], BOOT[2])   # (cyl: radius at its back end, radius2 ahead)
    keep = 1 if fine else 0
    bosses = joined([ftturret.cyl((x, (b0 + b1) / 2, z), BOSS[2], abs(b1 - b0), axis="Y", segs_scale=0.5 if fine else 0.25) for x, z in spots])
    boots = joined([ftturret.cyl((x, (t0 + t1) / 2, z), boot0, abs(t1 - t0), axis="Y", radius2=boot1, segs_scale=0.375 if fine else 0.0,
                                 min_segs=6 if fine else 8) for x, z in spots])
    return [(f"{name}GlandBosses", bosses, D, y, keep), (f"{name}GlandNuts", hexes(n0, n1, spots, NUT[2]), CH, y, keep),
            (f"{name}GlandBoots", boots, D, y, 0)]


def mount(face, outline, rivets, cable_out, angles, fine):
    """The mount plate on the housing's front (its face at y = face; outline: octagon_xz's), its rivets at rivets ((x, z)),
    the cables' glands cable_out from the axis at angles (degrees)."""
    mf = face + PLATE_T
    o, i = octagon_xz(*outline), inset_oct(*outline, CHAMFER)
    out = [("MountPlate", loft_y([(o, face - PLATE_SINK), (o, mf - CHAMFER), (i, mf)]), CH, face, 2 if fine else 1)]
    out += riveted("MountPlate", mf, rivets, 1 if fine else 0, 1, fine)
    if angles: # (none: the railguns' cables are gone)
        out += glands("Housing", mf, ring_spots(cable_out, 0, degrees=angles), 1, fine)
    return out


def recoil(face, xs, z, cyl_front, lug, fine, half=0.03):
    """The recoil cylinders' fittings: each (at x in xs, z; CYLINDER_R round) on a dark flange (half its side) bolted to the
    mount plate (the housing's front at y = face), a chrome seal where its rod leaves its front (y = cyl_front), a chrome nut
    each side of the lug (its back and front faces: lug) the rods run through. (The forges keep the flanges clear of the
    collar round the jacket:, the user: the mounting bracket "is clipping into the mount for the piston under the
    barrel".) The flanges' bolts in their corners, clear of the cylinders (the forge stops if they aren't)."""
    mf = face + PLATE_T
    b = half - FLANGE_BOLT - 0.0012   # (the bolts' middles from the flange's: their heads 1.2 mm in from its edges)
    if b * math.sqrt(2) - FLANGE_BOLT < CYLINDER_R + 0.0015:
        raise SystemExit("forge: the recoil flanges' bolts would sit under their cylinders (a bigger flange or a thinner cylinder)")
    out = []
    for rx in xs:
        side = 1 if rx > 0 else -1
        out.append((f"RecoilFlange{side}", bevelled_box((rx - half, mf - 0.002, z - half), (rx + half, mf + 0.010, z + half), 0.002), D, mf,
                    1 if fine else 0))
        out.append((f"RecoilFlangeBolts{side}", hexes(mf + 0.0095, mf + 0.014, [(rx + dx, z + dz) for dx in (-b, b) for dz in (-b, b)],
                                                      FLANGE_BOLT), CH, mf, 0))
        out.append((f"RecoilSeal{side}", ftturret.tube((rx, cyl_front + 0.0035, z), 0.0165, 0.0105, 0.009, axis="Y", inner=False,
                                                       segs_scale=0.25 if fine else 0.0, min_segs=8), CH, cyl_front, 0))
    rods = [(rx, z) for rx in xs]
    out.append(("RecoilNuts", joined([hexes(lug[0] - 0.007, lug[0] + 0.001, rods, 0.0135), hexes(lug[1] - 0.001, lug[1] + 0.006, rods, 0.0135)]),
                CH, lug[0], 0))
    return out


def clamps(rings, bases, runs, cable_r, angles, fine):
    """On each ring (its middle y in rings; the first the mount collar) a dark bracket from it (bases: the collar's
    radius, the brackets') up to each cable (runs: over the collar, over the brackets), a chrome clip round the cable; on the
    last ring, where the cables end, a chrome end fitting over each one's end (END_FIT), its nose tapering to its tip."""
    out = []
    seg = dict(segs_scale=0.25 if fine else 0.0, min_segs=8 if fine else 6)
    f0, f1, f2, _ = END_FIT
    for j, y in enumerate(rings):
        rc, base = (runs[0], bases[0]) if j == 0 else (runs[1], bases[1])
        lo, hi = base - 0.004, rc - cable_r + 0.002
        brackets, clips = [], []
        for deg in angles:
            a = math.radians(deg)
            x, z = rc * math.cos(a), rc * math.sin(a)
            brackets.append(rbox(((lo + hi) / 2 * math.cos(a), y, (lo + hi) / 2 * math.sin(a)), (hi - lo, 0.014, 0.016), -a))
            if j < len(rings) - 1:
                clips.append(ftturret.tube((x, y, z), cable_r + 0.0045, cable_r - 0.001, 0.012, axis="Y", inner=False, **seg))
            else:
                clips += [ftturret.cyl((x, y + (f0 + f1) / 2, z), cable_r + 0.0045, f1 - f0, axis="Y", **seg),
                          ftturret.cyl((x, y + (f1 + f2) / 2, z), cable_r + 0.0045, f2 - f1, axis="Y", radius2=cable_r - 0.002, **seg)]
        out.append((f"CableBrackets{j}", joined(brackets), D, y, 1 if fine else 0))
        out.append((f"CableClips{j}" if j < len(rings) - 1 else "CableEnds", joined(clips), CH, y, 1 if fine and j == len(rings) - 1 else 0))
    return out


def surface(jacket_r, jacket_end, heat_bands, flange, collar, brackets, glass_r):
    """The widest thing under a cable at y: the jacket (to jacket_end) and its heat bands (their middles), the glass, its
    back flange (from, to, radius), the mount collar (middle, half length, radius), the brackets (middles, half length,
    radius)."""
    def s(y):
        r = glass_r
        if y <= jacket_end + 0.004:
            r = max(r, jacket_r + (0.003 if any(abs(y - yb) <= 0.011 for yb in heat_bands) else 0.0))
        if flange[0] - 0.004 <= y <= flange[1] + 0.004:
            r = max(r, flange[2])
        if abs(y - collar[0]) <= collar[1] + 0.006:
            r = max(r, collar[2])
        if any(abs(y - yb) <= brackets[1] + 0.006 for yb in brackets[0]):
            r = max(r, brackets[2])
        return r
    return s


def cable_path(a, face, cable_out, runs, rings, under, cable_r, sag, step, front_collar):
    """A cable's path round the barrel at angle a (radians): out of its gland on the mount plate (the housing's front at y =
    face), cable_out from the axis, eased down onto its run over the mount collar (runs[0]), lower over the brackets
    (runs[1]), sagging up to sag between its supports (points every step), its end in its fitting on the last ring.
    under: surface()'s; front_collar: (to y, radius) of the collar round the barrel at the housing. Stops the forge if any
    of it comes within 2 mm of what's under it."""
    def at(r, y):
        return (r * math.cos(a), y, r * math.sin(a))

    def ease(t):
        return t * t * (3 - 2 * t)
    mf = face + PLATE_T
    start, free = mf + CABLE_IN, mf + CABLE_FREE
    y1 = free + EASE
    supports = [(y1, runs[0]), (rings[0], runs[0])] + [(y, runs[1]) for y in rings[1:]]
    pts = [at(cable_out, start), at(cable_out, free)]
    pts += [at(cable_out + (runs[0] - cable_out) * ease(i / 10), free + (y1 - free) * i / 10) for i in range(1, 11)]
    for (s0, r0), (s1, r1) in zip(supports, supports[1:]):
        m = max(2, int(round((s1 - s0) / step)))
        sg = sag * min(1.0, (s1 - s0) / 0.14)
        for i in range(1, m + 1):
            t = i / m
            y = s0 + (s1 - s0) * t
            pts.append(at(max(r0 + (r1 - r0) * ease(t) - sg * math.sin(math.pi * t), under(y) + cable_r + CLEAR), y))
    pts.append(at(runs[1], rings[-1] + END_FIT[3]))
    for x, y, z in pts[2:-1]:
        need = max(under(y), front_collar[1] if y <= front_collar[0] else 0.0) + cable_r + 0.002
        if math.hypot(x, z) < need - 1e-6:
            raise SystemExit(f"forge: a cable runs into the barrel at y {y:.3f} ({math.hypot(x, z):.4f} from its axis, {need:.4f} wanted)")
    return pts
