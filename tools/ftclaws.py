"""Blender-side: the Plasma Railgun's muzzle claws (the user: "redo the muzzle break so it looks like 4 angled
glowing claws that look like capacitors and have some space between them and the oculus; so it looks like the capacitor
claws are holding the oculus in place with magnetic waves while the railgun fires").

On the barrel's front (its glass's front flange, the user: "take the front plate off that is separating the
oculus from the barrel ... bring them back to be more flush with the barrel"; a feed plate's front before, the old muzzle
brake's place): a dark mount disc (a chrome lip, bolts), the oculus's dark spindle
in its middle (the oculus spins on its axle, its stub in the spindle's chrome-capped face), and four claws round the oculus,
crossed (45 degrees off the upright): each a capacitor cell angled out and forward from the disc (a glowing core under dark
ribs, chrome caps) to a chrome collar, then a dark bend curving round (since: a ball over a sharp joint) into a
prong tapering back in toward the oculus's middle, ending in a chrome emitter and a glowing bead GAP short of the orb. The shots' magnetic field plays there
(laserfx.rail_effects(claws=field(...)), from the forges' layouts).

Shared by the turret's forge (tools/railgun) and the fixed railguns' (tools/fixed), in the barrel's own units (+Y ahead, Z
up; the turret's size: the 5 m one's barrel is scaled after). Parts come back as (name, build, material, keep, first).
"""
import math

import bmesh
from mathutils import Vector

import ftmount
import ftturret

ANGLES = (45, 135, 225, 315)       # the claws round the barrel (degrees from +x toward +z)
MOUNT_R, MOUNT_T = 0.084, 0.022    # the mount disc: radius, thickness (its back 2 mm into the barrel's front)
ROOT_R = 0.052                     # the cells' feet, this far out on the disc
CELL_R = 0.0145                    # a cell's radius (its glowing core 2.5 mm under its ribs)
RIB_W, RIB_PITCH = 0.0045, 0.0115  # its dark ribs: how wide, how far apart
KNUCKLE_R = 0.016                  # (the chrome collar where a cell turns into its bend: its radius, a little over the cell's)
PRONG = (0.060, 0.0115, 0.0075)    # a prong: from the corner its cell and it would meet in to its emitter's foot; its radius
                                   # where it leaves the bend and there
BEND_R = 0.020 # the bend's radius (to its axis): round from the cell into the prong (the user:
                                   # the prongs "bent into each other on the inside part of the corner": they met at 47 degrees,
                                   # their walls crossing 2.3 cm outside the chrome ball over the joint)
EMITTER = (0.012, 0.0082, 0.0025)  # its chrome emitter: length, radius at its foot and its tip
BEAD_R = 0.0045                    # the glowing bead at its tip
GAP = 0.018                        # the tips this far off the orb
TIP_AT = 20.0                      # degrees ahead of the orb's middle the tips point in from
SPINDLE_R = 0.016
OCULUS_OUT = 0.092 # the oculus's middle this far ahead of the barrel's front: a short spindle (the user:
                                   # "push it back closer to the barrel while still keeping the capacitors relative to the orb";
                                   # 0.126 before, the 5 m one's 0.146)
CLEAR = 0.01                       # the cells at least this far off the orb


def geometry(base, oculus_y, orb_r, axle_end):
    """Where it all goes, in (r, y) (r out from the barrel's axis; base: the barrel's front, where the mount stands): the mount
    disc (from, to), the spindle (from, to), and each claw's root, knuckle, emitter's foot and tip; reach: the tips' distance
    from the orb's middle."""
    disc = (base - 0.002, base - 0.002 + MOUNT_T)
    a = math.radians(TIP_AT)
    d = (math.cos(a), math.sin(a))   # (out from the orb's middle)

    def out(dist):
        return (dist * d[0], oculus_y + dist * d[1])
    reach = orb_r + GAP
    return dict(disc=disc, spindle=(disc[1] - 0.002, axle_end + 0.004), root=(ROOT_R, disc[1] - 0.004), knuckle=out(reach + EMITTER[0] + PRONG[0]),
                foot=out(reach + EMITTER[0]), tip=out(reach), reach=reach)


def check(g, oculus_y, orb_r, front):
    """Stops the forge if a claw comes within CLEAR of the orb, the knuckles reach past front, or the spindle meets the orb."""
    (r0, y0), (r1, y1) = g["root"], g["knuckle"]
    t = max(0.0, min(1.0, -((r0 * (r1 - r0)) + (y0 - oculus_y) * (y1 - y0)) / ((r1 - r0) ** 2 + (y1 - y0) ** 2)))
    near = math.hypot(r0 + t * (r1 - r0), y0 + t * (y1 - y0) - oculus_y) - CELL_R - orb_r
    if near < CLEAR:
        raise SystemExit(f"forge: the muzzle claws' cells come within {near:.4f} of the oculus")
    if y1 + KNUCKLE_R > front:
        raise SystemExit("forge: the muzzle claws reach past the muzzle's front")
    if g["spindle"][1] > oculus_y - orb_r - 0.002:
        raise SystemExit("forge: the oculus's spindle reaches into the orb")


def field(g, oculus_y, orb_r, muzzle, k=1.0):
    """What the shots' magnetic field needs (laserfx.rail_effects claws=), k times (the block's units): the oculus's middle
    behind where the shots leave, its radius, the tips (out from the axis, behind where the shots leave), their reach from
    the orb's middle, the claws' angles."""
    return {"center": round((muzzle - oculus_y) * k, 4), "orb": round(orb_r * k, 4), "reach": round(g["reach"] * k, 4),
            "tip": [round(g["tip"][0] * k, 4), round((muzzle - g["tip"][1]) * k, 4)], "angles": list(ANGLES)}


# ---------------------------------------------------------------------------------------------------------------- shapes
def sides(segs, most=12):
    return min(most, 12 if segs >= 48 else 6 if segs >= 10 else 4)


def frustum(p0, p1, r0, r1, side, most=12):
    """A closed frustum from p0 (radius r0) to p1 (r1), its sides' phase from side (a vector square to it), at most most
    sides; round sides smooth."""
    def b(bm, segs):
        n = sides(segs, most)
        a = (Vector(p1) - Vector(p0)).normalized()
        e1 = Vector(side) - a * a.dot(Vector(side))
        e1.normalize()
        e2 = a.cross(e1)

        def loop(p, r):
            return [bm.verts.new(Vector(p) + r * (math.cos(2 * math.pi * j / n) * e1 + math.sin(2 * math.pi * j / n) * e2)) for j in range(n)]
        l0, l1 = loop(p0, r0), loop(p1, r1)
        smooth = [bm.faces.new([l0[j], l0[(j + 1) % n], l1[(j + 1) % n], l1[j]]) for j in range(n)]
        faces = smooth + [bm.faces.new(l0[::-1]), bm.faces.new(l1)]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return smooth
    return b


def ball(c, r, most=12):
    """A ball at c, r round; smooth."""
    def b(bm, segs):
        n = sides(segs, most)
        geom = bmesh.ops.create_uvsphere(bm, u_segments=max(4, n), v_segments=max(3, n // 2), radius=r)
        bmesh.ops.translate(bm, vec=Vector(c), verts=geom["verts"])
        return list({f for v in geom["verts"] for f in v.link_faces})
    return b


def bend(start, a, b, rb, r0, r1, side, most=12):
    """A closed tube from start, heading a, bent round an arc rb from its axis until it heads b (side: square to both, the
    rings' phase), its radius r0 to r1; round sides smooth."""
    def build(bm, segs):
        n = sides(segs, most)
        k = 6 if segs >= 48 else 4 if segs >= 10 else 3   # (steps round the arc)
        u, w = Vector(a).normalized(), Vector(b).normalized()
        phi = u.angle(w)
        inward = (w - u * u.dot(w)).normalized()   # (toward the inside of the turn)
        centre = Vector(start) + inward * rb
        e1 = Vector(side).normalized()
        rings = []
        for i in range(k + 1):
            th = phi * i / k
            p = centre - inward * (rb * math.cos(th)) + u * (rb * math.sin(th))
            e2 = (u * math.cos(th) + inward * math.sin(th)).cross(e1)
            r = r0 + (r1 - r0) * i / k
            rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * j / n) * e1 + math.sin(2 * math.pi * j / n) * e2)) for j in range(n)])
        smooth = [bm.faces.new([rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j]]) for i in range(k) for j in range(n)]
        faces = smooth + [bm.faces.new(rings[0][::-1]), bm.faces.new(rings[-1])]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return smooth
    return build


def turn_of(root, corner, foot):
    """Where a claw's cell turns into its prong: (the bend's start on the cell's line, where it ends on the prong's, the
    cell's heading, the prong's), the bend BEND_R round the corner the two lines meet at."""
    u, w = (corner - root).normalized(), (foot - corner).normalized()
    t = BEND_R * math.tan(u.angle(w) / 2)   # (the corner to where the arc meets each line)
    return corner - u * t, corner + w * t, u, w


def joined(builds):
    def b(bm, segs):
        out = []
        for f in builds:
            out += f(bm, segs) or []
        return out
    return b


# ----------------------------------------------------------------------------------------------------------------- parts
def parts(base, oculus_y, orb_r, axle_end, front, dark="PaintedMetalDarker", chrome="Chrome", glow="EmissiveWhite", fine=True):
    """The mount (on the barrel's front at y = base), the spindle and the four claws: (name, build, material, keep, first) each
    (glow: their glowing parts' slot; front: how far ahead they may reach). fine: the 5 m one's detail; otherwise lighter (the
    turret's cannon is near the SDK's limits: fewer sides, the small parts up close only, no wide ribs further off)."""
    most = 12 if fine else 8
    keep_small = 1 if fine else 0
    g = geometry(base, oculus_y, orb_r, axle_end)
    check(g, oculus_y, orb_r, front)
    d0, d1 = g["disc"]
    s0, s1 = g["spindle"]
    out = [("ClawMount", ftturret.cyl((0, (d0 + d1) / 2, 0), MOUNT_R, d1 - d0, axis="Y", segs_scale=0.5, min_segs=8), dark, 3, 0),
           ("ClawMountLip", ftturret.tube((0, d1 - 0.0015, 0), MOUNT_R + 0.003, MOUNT_R - 0.007, 0.006, axis="Y", segs_scale=0.5), chrome, keep_small, 0),
           ("ClawMountBolts", ftmount.hexes(d1 - 0.001, d1 + 0.004, ftmount.ring_spots(0.068, 0, degrees=(0, 90, 180, 270)), 0.0055), chrome, 0, 0),
           ("ClawSpindle", ftturret.cyl((0, (s0 + s1) / 2, 0), SPINDLE_R, s1 - s0, axis="Y", segs_scale=0.25, min_segs=8), dark, 2, 0),
           ("ClawSpindleCap", ftturret.tube((0, s1 - 0.0015, 0), SPINDLE_R + 0.0025, 0.0085, 0.005, axis="Y", segs_scale=0.25, min_segs=8), chrome, 0, 0)]
    caps, cores, ribs, bands, knuckles, prongs, prong_bands, emitters, beads = ([] for _ in range(9))
    for deg in ANGLES:
        a = math.radians(deg)
        side = (-math.sin(a), 0.0, math.cos(a))

        def at(rv, y):
            return Vector((rv * math.cos(a), y, rv * math.sin(a)))
        root, corner, foot, tip = at(*g["root"]), at(*g["knuckle"]), at(*g["foot"]), at(*g["tip"])
        knuckle, leaves, u, w = turn_of(root, corner, foot)   # (the cell ends where its bend starts; the prong leaves the bend)
        length = (knuckle - root).length

        def along(t0, t1, p=root, q=knuckle):
            return p + (q - p) * t0, p + (q - p) * t1
        caps += [frustum(*along(0.0, 0.12), CELL_R + 0.001, CELL_R + 0.001, side, most + 2 - 2 * fine),
                 frustum(*along(0.86, 1.0), CELL_R + 0.001, CELL_R + 0.001, side, most + 2 - 2 * fine)]
        cores.append(frustum(*along(0.10, 0.88), CELL_R - 0.0025, CELL_R - 0.0025, side, most + 2 - 2 * fine))
        n = max(3, int((0.84 - 0.14) * length / RIB_PITCH))
        for j in range(n):
            tc = 0.14 + (0.84 - 0.14) * (j + 0.5) / n
            ribs.append(frustum(*along(tc - RIB_W / 2 / length, tc + RIB_W / 2 / length), CELL_R, CELL_R, side, most))
        for tc in (0.3, 0.5, 0.7):   # (further off: three wider ribs)
            bands.append(frustum(*along(tc - 0.003 / length, tc + 0.003 / length), CELL_R, CELL_R, side, most))
        # (a chrome collar where the cell turns; the bend, round, tapering into the prong; its glowing band round the bend's middle)
        knuckles.append(frustum(knuckle - u * 0.004, knuckle + u * 0.002, KNUCKLE_R, KNUCKLE_R, side, most))
        prongs += [bend(knuckle, u, w, BEND_R, CELL_R - 0.001, PRONG[1], side, most), frustum(leaves, foot, PRONG[1], PRONG[2], side, most + 2 - 2 * fine)]
        half = u.angle(w) / 2
        inward = (w - u * u.dot(w)).normalized()
        mid = knuckle + inward * BEND_R - inward * (BEND_R * math.cos(half)) + u * (BEND_R * math.sin(half))
        heading = u * math.cos(half) + inward * math.sin(half)
        r_mid = (CELL_R - 0.001 + PRONG[1]) / 2 + 0.0008
        prong_bands.append(frustum(mid - heading * 0.004, mid + heading * 0.004, r_mid, r_mid, side, most))
        emitters.append(frustum(foot, tip, EMITTER[1], EMITTER[2], side, most))
        beads.append(ball(tip, BEAD_R, most))
    keep_glow = 3 if fine else 1   # (the turret's glow model's third level must stay under the SDK's 164: its own glow takes 140)
    out += [("ClawCaps", joined(caps), chrome, 2 if fine else 0, 0), ("ClawCores", joined(cores), glow, keep_glow, 0), ("ClawRibs", joined(ribs), dark, 0, 0),
            ("ClawKnuckles", joined(knuckles), chrome, 2, 0), ("ClawProngs", joined(prongs), dark, 3 if fine else 2, 0),
            ("ClawProngBands", joined(prong_bands), glow, keep_small, 0), ("ClawEmitters", joined(emitters), chrome, keep_small, 0),
            ("ClawBeads", joined(beads), glow, keep_glow, 0)]
    if fine:   # (the lighter one: its cells' glowing cores alone further off)
        out.append(("ClawBands", joined(bands), dark, 2, 1))
    return out, g
