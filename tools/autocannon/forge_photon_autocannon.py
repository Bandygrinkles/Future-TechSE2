# Forges the L.A.S.E.R Photon Autocannon: a small turret block, about 2.4 m tall on a 2.5 m turret's footprint
# (sdkmod/LASER/Assets/PhotonAutocannon).
#
#   blender --background --factory-startup --python tools/autocannon/forge_photon_autocannon.py -- <out folder> [--sdk <Mod SDK folder>]
#
# The mod's 2.5 m turrets' way (the Plasma Cannon's forge): a fixed base, S1 (turntable and yoke) turning about the vertical,
# S2 (the cannon) tipping about its axis; the shared stand, rotating plate, yoke and camera (ftturret, ftcamera); the game's
# block materials on our slots (make_photon_autocannon.py assigns them), its glow EmissiveWhite (drawn in the paint).
#   - S2: the Plasma Cannon's breech housing on chrome trunnions (ftrear's riveted back, the camera on its crown, decals);
#     ahead of it a dark receiver with two glowing rings between chrome lips, a dark clamp plate with a chrome face, and,
#     round a chrome-capped hub, the Laser Cannon's four short chrome barrels (smaller: the user
#     chose "Lorentz quad"): each on a dark foot, a glowing band near its mouth, its bore lined dark with copper rails, a
#     chrome socket and a dark floor; an X brace and collars halfway out;
#   - in each bore the Plasma Cannon's lit Flower of Life oculus (ftlitflower), its own small model (_Eye, all its levels,
#     unlocked), four parts of the cannon's own spinning only while it fires (make_photon_autocannon.py);
#   - the shots leave just ahead of each oculus's pupil (BARRELS, in the order the game fires them).
# Each model in as many detail levels as the Mod SDK asks for (sdk_plan), each the most detailed of the forge's own levels
# under that level's triangle limit; the last a plain outline.
#
# Writes PhotonAutocannon_Base/_S1/_S2/_S2Glow/_Eye/_Fractured/_Deformed*.fbx, _Base/_Fractured/_Deformed_collision.gltf,
# PhotonAutocannon_200.png (the icon), tools/autocannon/layout.json (for make_photon_autocannon.py).
# Coordinates: Blender Z up, +Y the block's front, metres; block space is (x, z, -y). The block origin is the middle of the
# base's underside, as the game's 2.5 m turret's.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ftforge  # noqa: E402  (the game's small access terminal)
import ftdecal  # noqa: E402  (the game's own decals)
import ftturret  # noqa: E402  (the turrets' shared stand, rotating plate and yoke)
import ftcamera  # noqa: E402  (the turrets' shared camera)
import ftflower  # noqa: E402  (the oculus's size and pupil)
import ftlitflower  # noqa: E402  (the Plasma Cannon's lit Flower of Life oculus: each barrel's)
import ftrear  # noqa: E402  (the turrets' shared housing back)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
STEM = "PhotonAutocannon"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)

HALF, CHAMFER = ftturret.HALF, ftturret.CHAMFER
PLINTH_TOP, TRIM_TOP = ftturret.PLINTH_TOP, ftturret.TRIM_TOP
PED_HALF, PED_CHAMFER = ftturret.PED_HALF, ftturret.PED_CHAMFER
PED_TOP = ftturret.PED_TOP
H = ftturret.heights(PED_TOP)
BEARING_TOP = H["bearing_top"]
TURNTABLE_R = ftturret.TURNTABLE_R
PIVOT = H["pivot"]                  # the cannon's elevation axis above the origin (1.62)
ARM_X, ARM_T = ftturret.ARM_X, ftturret.ARM_T
# the cannon, in its own space (its elevation axis at the origin, ahead +Y): the Plasma Cannon's housing
HOUSING_R, HOUSING_BACK, HOUSING_FRONT = 0.20, -0.34, 0.12
CAMERA_SCALE, CAMERA_NECK = 0.5, 0.025
CAMERA = (0.0, 0.06, HOUSING_R - 0.003 + ftcamera.height_under(CAMERA_SCALE, CAMERA_NECK))   # (its lens's middle)
CAMERA_TOP = CAMERA[2] + ftcamera.BODY[2] * CAMERA_SCALE
CAP_BACK = HOUSING_BACK - ftrear.depth()
# the receiver ahead of it: a dark drum, its glowing rings (y) between chrome lips, chrome collars at its ends
RECEIVER_R, RECEIVER_FRONT = 0.165, 0.50
COLLAR_R = RECEIVER_R + 0.009       # (the chrome collars at its ends)
RINGS = (0.255, 0.38)
RING_R, RING_W = 0.171, 0.018
# the clamp plate the barrels stand in: a dark disc, its chrome face, both as round as the receiver's collars (the
# user: "make that flush with the barrel housing behind it"; an octagon reaching 4 cm past it until then): from, to along y
CLAMP = (RECEIVER_FRONT, 0.555)
FACE = (0.555, 0.567)
# the four barrels (the Lorentz Cannon's, smaller): their axes SPACING off the middle each way; outside, bore; their mouths
SPACING = 0.088
BARREL_R, BORE_R = 0.042, 0.033
FOOT_R = COLLAR_R - SPACING * math.sqrt(2) - 0.0005   # (each barrel's dark foot: out to the plate's rim, not past it)
TIP = 0.93
BRACE = 0.75                        # the X brace round them (y)
EYE_R = 0.025                       # each bore's oculus: its radius, its middle (y): its pupil 2.4 cm inside the mouth
EYE_Y = TIP - 0.05
EYE_SCALE = EYE_R / ftflower.R
PUPIL = EYE_Y + EYE_SCALE * ftflower.PUPIL_TIP
MUZZLE = round(PUPIL + 0.003, 4)    # where the shots leave: just ahead of the pupil
SOCKET = (EYE_Y - 0.0024, 0.0064)   # the chrome socket round the oculus's middle: its middle (y), its length
RAILS = 6                           # copper rails down each bore
# the shots' origins in the order the game fires them (its barrels in turn, as the block lists them): crosswise, top right,
# bottom left, top left, bottom right (seen from behind)
BARRELS = [(SPACING, SPACING), (-SPACING, -SPACING), (-SPACING, SPACING), (SPACING, -SPACING)]
EYE_STILL = (2, 3, 4)               # the broken models' still oculi: the oculus's own level at each of the forge's levels
GLOW = "EmissiveWhite"              # the glow's slot (make_photon_autocannon.py: the turret's glow, drawn in the paint)
TERMINAL = ftturret.TERMINAL
VIEW = (0.32, 0.20)                 # the turret view: over the cannon, this high over its axis and this far ahead
INTACT = "Fracture_05"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]   # lost, the block is wrecked: its plinth, its turret
LEVELS = [48, 16, 10, 6]            # the forge's own detail levels: round things' segments (a part is in levels <= its keep)
P, D, CH, CU = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "Copper"

COLOURS = {
    P: (0.46, 0.48, 0.50, 1), D: (0.13, 0.135, 0.14, 1), CH: (0.78, 0.79, 0.80, 1), CU: (0.72, 0.42, 0.22, 1),
    "Terminal": (0.05, 0.25, 0.32, 1), "ConveyorsAtlas": (0.32, 0.33, 0.34, 1), GLOW: (0.30, 0.55, 1.0, 1),
    "EmissiveColorable": (0.30, 0.55, 1.0, 1), "BrushedMetal": (0.5, 0.5, 0.52, 1), "CameraLens": (0.1, 0.1, 0.12, 1),
    "CameraGlass": (0.7, 0.85, 0.9, 0.3),
}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name.replace("_Subpart", ""), (0.5, 0.5, 0.5, 1))
    return m


def find_sdk_folder():
    if SDK_ARG:
        return SDK_ARG
    try:
        from fttools import find_sdk
        p = find_sdk(None)
        return str(p) if p else None
    except Exception as e:
        print("forge: can't look for the Mod SDK:", e)
        return None


class C:
    def __init__(self, name, build, material, part, piece, keep, props=None, first=0):
        self.name, self.build, self.material, self.part, self.piece, self.keep = name, build, material, part, piece, keep
        self.props = props or {}
        self.first = first   # (the first of the forge's levels it is in: a plainer stand-in for finer parts)


# ------------------------------------------------------------------------------------------------------------- shapes
def place(bm, vs, center, axis):
    """Turns geometry made along Z to lie along the axis (+Z to +axis), and moves it to center."""
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=vs)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, "X"), verts=vs)
    bmesh.ops.translate(bm, vec=Vector(center), verts=vs)


def box(center, size):
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def cyl(center, radius, depth, axis="Z", radius2=None, segs_scale=1.0, min_segs=6):
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        geom = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=radius,
                                     radius2=radius if radius2 is None else radius2, depth=depth)
        place(bm, geom["verts"], center, axis)
        return [f for f in bm.faces if len(f.verts) == 4]
    return b


def tube(center, r_out, r_in, depth, axis="Z", segs_scale=1.0, min_segs=8, ends=(True, True), inner=True):
    """A hollow cylinder along an axis: outer wall, inner wall (facing in), the rings at its ends (-axis, +axis)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        h = depth / 2

        def loop(r, z):
            return [bm.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
        ob, ot, ib, it = loop(r_out, -h), loop(r_out, h), loop(r_in, -h), loop(r_in, h)
        smooth = []
        for k in range(n):
            j = (k + 1) % n
            smooth.append(bm.faces.new([ob[k], ob[j], ot[j], ot[k]]))
            if inner:
                smooth.append(bm.faces.new([ib[j], ib[k], it[k], it[j]]))
            if ends[1]:
                bm.faces.new([ot[k], ot[j], it[j], it[k]])
            if ends[0]:
                bm.faces.new([ob[j], ob[k], ib[k], ib[j]])
        place(bm, ob + ot + ib + it, center, axis)
        return smooth
    return b


def octagon(half, chamfer):
    h, c = half, chamfer
    return [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]


def clip(poly, keep):
    """A convex polygon cut by a half plane keep(x, y) -> signed distance (>= 0 kept)."""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        da, db = keep(*a), keep(*b)
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def area(poly):
    n = len(poly)
    return abs(sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))) / 2 if n > 2 else 0.0


def beam(p0, p1, width, height, up=(0, 0, 1)):
    """A box from p0 to p1, width wide and height high (its height along up, square to its length)."""
    def b(bm, segs):
        a, c = Vector(p0), Vector(p1)
        ax = (c - a).normalized()
        u = Vector(up)
        u = (u - ax * u.dot(ax)).normalized()
        s = ax.cross(u).normalized()
        vs = []
        for t in (a, c):
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vs.append(bm.verts.new(t + s * (i * width / 2) + u * (j * height / 2)))
        faces = [bm.faces.new(vs[:4]), bm.faces.new(vs[4:])]
        for k in range(4):
            m = (k + 1) % 4
            faces.append(bm.faces.new([vs[k], vs[m], vs[4 + m], vs[4 + k]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


# ------------------------------------------------------------------------------------------------------------- the design
def components(port, terminal, decals):
    cs = []

    def add(name, build, material, part, piece, keep, props=None, first=0):
        cs.append(C(name, build, material, part, piece, keep, props, first))

    # the stand, the rotating plate and the yoke: the turrets' shared ones (ftturret), its glow strips the turret's glow
    for part in (ftturret.stand(port, terminal, decals, ("Fracture_01", "Fracture_02"))
                 + ftturret.rotator(PED_TOP, ("Fracture_02", "Fracture_03"), glow_foot=False)
                 + ftturret.yoke(decals, GLOW, PED_TOP, "Fracture_03")):
        add(*part)

    F = "Fracture_04"
    # S2: the breech housing on chrome trunnions into the arms (the Plasma Cannon's), its back ftrear's, a chrome collar
    # at its front, the game's decals round it, the camera on its crown
    inner = ARM_X - ARM_T / 2
    for side in (-1, 1):
        h0, h1 = HOUSING_R - 0.01, inner + 0.005
        add(f"Trunnion{side}", cyl((side * (h0 + h1) / 2, 0, 0), 0.04, h1 - h0, axis="X", segs_scale=0.5), CH, "s2", F, 2)
        add(f"TrunnionCollar{side}", cyl((side * (HOUSING_R + 0.012), 0, 0), 0.075, 0.024, axis="X", segs_scale=0.5), D, "s2", F, 1)
    add("Housing", cyl((0, (HOUSING_BACK + HOUSING_FRONT) / 2, 0), HOUSING_R, HOUSING_FRONT - HOUSING_BACK, axis="Y"), P, "s2", F, 3)
    for name, build, material, keep in ftrear.parts(HOUSING_R, HOUSING_BACK, P, D, CH):
        add(name, build, material, "s2", F, keep)
    add("FrontCollar", tube((0, HOUSING_FRONT - 0.012, 0), HOUSING_R + 0.006, RECEIVER_R - 0.004, 0.03, axis="Y", inner=False), CH, "s2", F, 2)
    for part in ftturret.housing_decals(decals, HOUSING_R, [
            ("DecalHazard", "label_hv_hazard", 45, -0.01), ("DecalSerial", "label_serial", 135, -0.02),
            ("DecalCaution", "label_caution", -45, -0.02), ("DecalBarcode", "label_barcode", -135, -0.04),
            ("DecalChevrons", "chevrons", -135, 0.05, (0.0, 1.0, 0.0))]):
        add(*part)
    for name, build, material, keep, first in ftcamera.parts(CAMERA, CAMERA_SCALE, neck=CAMERA_NECK):
        add(name, build, material, "s2", F, keep, first=first)

    # the receiver: a dark drum, chrome collars at its ends, two glowing rings round it between chrome lips, the game's
    # decals between them
    r0, r1 = HOUSING_FRONT, RECEIVER_FRONT
    add("Receiver", cyl((0, (r0 + r1) / 2, 0), RECEIVER_R, r1 - r0, axis="Y"), D, "s2", F, 3)
    for k, y in enumerate((r0 + 0.012, r1 - 0.012)):
        add(f"ReceiverCollar{k}", tube((0, y, 0), COLLAR_R, RECEIVER_R - 0.004, 0.016, axis="Y", inner=False), CH, "s2", F, 2)
    # (further off plainer stand-ins: the SDK's second levels have room for 2292 triangles (the cannon), 279 (its glow))
    for k, y in enumerate(RINGS):
        add(f"RingGlow{k}", tube((0, y, 0), RING_R, RECEIVER_R - 0.003, RING_W, axis="Y", inner=False), GLOW, "s2glow", F, 0)
        add(f"RingGlowLow{k}", tube((0, y, 0), RING_R, RECEIVER_R - 0.003, RING_W, axis="Y", segs_scale=0.5, inner=False, ends=(False, False)),
            GLOW, "s2glow", F, 3, first=1)
        for s in (-1, 1):
            for name, keep, first, scale in (("RingLip", 0, 0, 1.0), ("RingLipLow", 1, 1, 0.5)):
                add(f"{name}{k}{'AB'[s > 0]}", tube((0, y + s * (RING_W / 2 + 0.003), 0), RING_R + 0.005, RECEIVER_R - 0.003, 0.006, axis="Y",
                                                    segs_scale=scale, inner=False), CH, "s2", F, keep, first=first)
    lips = [(r0 + 0.020, RINGS[0] - RING_W / 2 - 0.006), (RINGS[0] + RING_W / 2 + 0.006, RINGS[1] - RING_W / 2 - 0.006),
            (RINGS[1] + RING_W / 2 + 0.006, r1 - 0.020)]
    for part in ftturret.barrel_decals(decals, RECEIVER_R, lips, prefix="DecalReceiver"):
        add(*part)

    # the clamp plate: a dark disc, its chrome face, flush with the receiver's collars; hex bolts on its face (between the
    # barrels)
    c0, c1 = CLAMP
    f0, f1 = FACE
    add("Clamp", cyl((0, (c0 + c1) / 2, 0), COLLAR_R, c1 - c0, axis="Y"), D, "s2", F, 3)
    add("ClampFace", cyl((0, (f0 + f1) / 2, 0), COLLAR_R, f1 - f0, axis="Y"), CH, "s2", F, 2)
    for k in range(4):
        a = math.radians(90 * k)
        add(f"ClampBolt{k}", cyl((0.128 * math.cos(a), f1 + 0.003, 0.128 * math.sin(a)), 0.010, 0.006, axis="Y", segs_scale=0.0, min_segs=6), CH, "s2", F, 0)
    # the hub in the middle: dark, a chrome rim and cap
    add("Hub", cyl((0, f1 + 0.015, 0), 0.040, 0.03, axis="Y", segs_scale=0.5), D, "s2", F, 2)
    add("HubRim", tube((0, f1 + 0.027, 0), 0.043, 0.031, 0.006, axis="Y", segs_scale=0.5, inner=False), CH, "s2", F, 1)
    add("HubCap", cyl((0, f1 + 0.033, 0), 0.022, 0.008, axis="Y", segs_scale=0.5), CH, "s2", F, 1)

    # the X brace halfway out: two dark bars crossing between opposite barrels (from collar to collar, not into their bores),
    # a chrome boss where they cross, a dark collar round each barrel
    reach = SPACING - (BARREL_R + 0.004) / math.sqrt(2)
    for j, (sx_, sz_) in enumerate(((1, 1), (1, -1))):
        add(f"BraceBar{j}", beam((sx_ * reach, BRACE, sz_ * reach), (-sx_ * reach, BRACE, -sz_ * reach), 0.024, 0.018, up=(0, 1, 0)), D, "s2", F, 2)
    add("BraceBoss", cyl((0, BRACE, 0), 0.022, 0.03, axis="Y", segs_scale=0.5), CH, "s2", F, 1)
    for j, (bx, bz) in enumerate(BARRELS):
        add(f"BraceCollar{j}", tube((bx, BRACE, bz), BARREL_R + 0.007, BARREL_R - 0.001, 0.025, axis="Y", segs_scale=0.5, inner=False), D, "s2", F, 1)

    # the barrels: each on a dark foot, chrome outside, its bore lined dark from its socket to its mouth, a chrome mouth ring, a
    # glowing band near it; in its bore the socket the oculus spins in (a chrome ring round its middle, a dark floor behind
    # it) and copper rails from there to the mouth
    for j, (bx, bz) in enumerate(BARRELS):
        add(f"BarrelFoot{j}", cyl((bx, f1 + 0.0115, bz), FOOT_R, 0.025, axis="Y", segs_scale=0.5), D, "s2", F, 2)
        # (its tube's front end inside the mouth ring, not in its face's plane)
        add(f"Barrel{j}", tube((bx, (f1 + TIP - 0.004) / 2, bz), BARREL_R, BORE_R + 0.001, TIP - 0.004 - f1, axis="Y", segs_scale=0.5, inner=False),
            CH, "s2", F, 2)
        add(f"BarrelMouth{j}", tube((bx, TIP - 0.007, bz), BARREL_R + 0.005, BORE_R, 0.014, axis="Y", segs_scale=0.5, inner=False), CH, "s2", F, 1)
        add(f"BarrelBand{j}", tube((bx, TIP - 0.034, bz), BARREL_R + 0.0025, BARREL_R - 0.0015, 0.012, axis="Y", segs_scale=0.5, inner=False),
            GLOW, "s2glow", F, 0)
        add(f"BarrelBandLow{j}", tube((bx, TIP - 0.034, bz), BARREL_R + 0.0025, BARREL_R - 0.0015, 0.012, axis="Y", segs_scale=0.0, min_segs=6,
                                      inner=False, ends=(False, False)), GLOW, "s2glow", F, 2, first=1)
        lining = (SOCKET[0] - SOCKET[1] / 2, TIP - 0.0005)
        add(f"BoreLining{j}", tube((bx, sum(lining) / 2, bz), BORE_R + 0.001, BORE_R, lining[1] - lining[0], axis="Y", segs_scale=0.5,
                                   ends=(False, False)), D, "s2", F, 0)
        add(f"Socket{j}", tube((bx, SOCKET[0], bz), BORE_R, EYE_R + 0.0012, SOCKET[1], axis="Y", segs_scale=0.5), CH, "s2", F, 0)
        add(f"SocketFloor{j}", cyl((bx, SOCKET[0] - SOCKET[1] / 2 - 0.001, bz), BORE_R, 0.002, axis="Y", segs_scale=0.5), D, "s2", F, 2)
        y0, y1 = SOCKET[0] + SOCKET[1] / 2, TIP - 0.003
        for k in range(RAILS):
            a = 2 * math.pi * (k + 0.5) / RAILS
            ca, sa = math.cos(a), math.sin(a)
            r = BORE_R - 0.0012
            add(f"BoreRail{j}_{k}", beam((bx + r * ca, y0, bz + r * sa), (bx + r * ca, y1, bz + r * sa), 0.0042, 0.0024, up=(ca, 0, sa)), CU, "s2", F, 0)
        add(f"BarrelLow{j}", cyl((bx, (f1 + TIP) / 2, bz), BARREL_R + 0.001, TIP - f1, axis="Y", segs_scale=0.25, min_segs=5), CH, "s2", F, 3, first=3)
    return cs


def outline(kind):
    """The last detail level: plain shapes in one material, at most 32 triangles a model."""
    out = []
    ys = ftturret.outline_yoke(PED_TOP)
    if kind in ("base", "pieces"):
        out.append(C("OutlinePlinth", box(*ftturret.outline_stand()[0][1:]), P, "base", None, 9))
        out.append(C("OutlinePedestal", box((0, 0, (TRIM_TOP + BEARING_TOP) / 2), (0.9, 0.9, BEARING_TOP - TRIM_TOP)), P, "base", None, 9))
    if kind == "s1":
        out.append(C(ys["turntable"][0], box(*ys["turntable"][1:]), P, "s1", None, 9))
    if kind in ("s1", "pieces"):
        out.append(C(ys["yoke"][0], box(*ys["yoke"][1:]), P, "s1", None, 9))
    if kind == "s2glow":   # (inside the receiver's outline: the glow gone this far off)
        out.append(C("OutlineGlow", box((0, sum(RINGS) / 2, 0), (2 * RING_R - 0.02, RINGS[1] - RINGS[0], 2 * RING_R - 0.02)), GLOW, "s2glow", None, 9))
    if kind == "s2":
        out.append(C("OutlineCannon", box((0, (CAP_BACK + FACE[1]) / 2, 0), (2 * HOUSING_R, FACE[1] - CAP_BACK, 2 * HOUSING_R)), P, "s2", None, 9))
        w = 2 * (SPACING + BARREL_R)
        out.append(C("OutlineBarrels", box((0, (FACE[1] + TIP) / 2, 0), (w, TIP - FACE[1], w)), P, "s2", None, 9))
    if kind == "pieces":   # (one box: the broken models' last level has room for 58 triangles)
        out.append(C("OutlineCannon", box((0, (CAP_BACK + TIP) / 2, 0), (2 * HOUSING_R, TIP - CAP_BACK, 2 * HOUSING_R)), P, "s2", None, 9))
    return out


def tag(o, group, props=None):
    o["Group"] = group
    o["ColliderMeshGroups"] = group
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


def eye_objects(level, matrix, suffix="", group=None, props=None):
    """The oculus (ftlitflower, its glow GLOW) at one of its own levels, placed by matrix: its objects, a material each."""
    objs = []
    for name, material, me in ftlitflower.meshes(level, (0.0, 0.0, 0.0), GLOW):
        me.transform(matrix)
        me.materials.append(mat(material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
        if group:
            tag(o, group, props)
    return objs


def box_uv(bm, scale=0.5):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (u * scale, v * scale)


def realise(c, segs, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, dent=0.0, bare=False):
    me = bpy.data.meshes.new(c.name)
    bm = bmesh.new()
    smooth = c.build(bm, segs) or []
    for f in smooth:
        if f.is_valid:
            f.smooth = True
    bmesh.ops.translate(bm, vec=offset, verts=bm.verts)
    if dent > 0:
        bm.normal_update()
        for v in bm.verts:
            d = noise.noise(v.co * 2.2 + Vector((3.1, 7.7, 1.3)))
            if d > 0.15:
                v.co -= v.normal * dent * (d - 0.15)
    bm.normal_update()
    if not getattr(c.build, "own_uv", False):
        box_uv(bm)
        if c.material in ftturret.GLOW_MATERIALS:   # (its lights: on the glow picture's bright middle)
            ftturret.glow_uv(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(c.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(c.material + suffix))
    if bare:
        return o
    tag(o, group or c.piece, {**c.props, **(props or {})})
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


S2_AT = Vector((0, 0, PIVOT))
HEAD_PARTS = ("s2", "s2glow")
FAR = len(LEVELS)


def build_level(kind, level, cs):
    """kind: base, s1, s2, s2glow (whole parts, each in its own space), eye (the oculus alone, at one of its own levels),
    fractured, deformed (the whole turret in its pieces, the oculi still copies); level: one of LEVELS' indices, or FAR."""
    clear()
    if kind == "eye":
        return eye_objects(level, Matrix.Scale(EYE_SCALE, 4), group=INTACT, props={"Type": "Subpart"})
    objs = []
    pieces = kind in ("fractured", "deformed")
    if level == FAR:
        for c in outline("pieces" if pieces else kind):
            objs.append(realise(c, 8, offset=S2_AT if (pieces and c.part in HEAD_PARTS) else Vector((0, 0, 0)), bare=pieces,
                                group=INTACT, props={"Type": "Subpart"} if (not pieces and kind != "base") else None))
        return objs
    segs = LEVELS[level]
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        if pieces and c.part == "s2glow" and level >= 3:   # (the broken models' third level has room for 355 triangles)
            continue
        if kind in ("base", "s1", "s2", "s2glow"):
            if c.part != kind:
                continue
            objs.append(realise(c, segs, group=INTACT, props={"Type": "Subpart"} if kind != "base" else {}))
        else:
            head = c.part != "base"
            objs.append(realise(c, segs, offset=S2_AT if c.part in HEAD_PARTS else Vector((0, 0, 0)),
                                suffix="_Subpart" if head else "", props={"Type": "Subpart"} if head else {},
                                dent=0.025 if kind == "deformed" else 0.0))
    if pieces and level < len(EYE_STILL):   # (the oculi in the cannon's piece, plainer)
        for bx, bz in BARRELS:
            objs += eye_objects(EYE_STILL[level], Matrix.Translation(S2_AT + Vector((bx, EYE_Y, bz))) @ Matrix.Scale(EYE_SCALE, 4),
                                suffix="_Subpart", group="Fracture_04", props={"Type": "Subpart"})
    return objs


def triangles_of(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def bounds_box(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


# ---------------------------------------------------------------------------------------- the Mod SDK's detail levels
# ModelLimitsChecker (decompiled): per size a row of triangle limits, interpolated by LOD0's bounding surface; as many LODs as
# the row has from the last limit its LOD0 is under; each LOD under its limit (x1.83425 for broken models)
ROWS = [(0.25, [4000, 700, 32]), (0.5, [12000, 2000, 400, 32]), (2.5, [24000, 7000, 3000, 400, 32]), (5.0, [40000, 14000, 6000, 800, 32])]
STEPS = [(6 * s * s, v) for s, v in ROWS]


def sdk_plan(lo, hi, lod0, fractured):
    x, y, z = (hi - lo)
    surface = 2 * (x * y + y * z + x * z)
    data, li, ui, ratio = None, 0, 0, 0.0
    for ui, (step, row) in enumerate(STEPS):
        if surface <= step:
            li = max(0, ui - 1)
            lstep, lrow = STEPS[li]
            ratio = (surface - lstep) / (step - lstep) if step > lstep else 0.0
            data = [lrow[min(i, len(lrow) - 1)] + (row[i] - lrow[min(i, len(lrow) - 1)]) * ratio for i in range(len(row))]
            break
    if data is None:
        li = ui = len(STEPS) - 1
        data = list(STEPS[li][1])
    bias = len(data) - 1
    while data[bias] < lod0 and bias > 0:
        bias -= 1
    num = len(STEPS[li][1]) if not ratio > 25 / 74 else len(STEPS[ui][1])
    count = 1 if num <= bias else min(num - bias, 8)
    limits = []
    for lod in range(count):
        idx = min(bias + lod, len(data) - 1)
        v = int(STEPS[li][1][-1]) if (ratio < 25 / 74 and idx == len(STEPS[li][1]) - 1) else int(data[idx])
        limits.append(int(math.floor(v * 1.83425)) if fractured else v)
    return count, limits, surface


# ------------------------------------------------------------------------------------------------ how far the cannon tips
BELOW_DISC, BELOW_BOXES = ftturret.below(PED_TOP)


def points_of(objs):
    pts = []
    for o in objs:
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        pts += [tuple(v) for v in vs]
        for e in o.data.edges:
            a, b = vs[e.vertices[0]], vs[e.vertices[1]]
            pts += [tuple(a.lerp(b, t)) for t in (0.25, 0.5, 0.75)]
    return pts


def gap(pts, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    worst = 1e9
    for x, y, z in pts:
        yy, zz = y * c - z * s, y * s + z * c + PIVOT
        if math.hypot(x, yy) <= BELOW_DISC[0]:
            worst = min(worst, zz - BELOW_DISC[1])
        for x0, x1, y0, y1, top in BELOW_BOXES:
            if x0 <= abs(x) <= x1 and y0 <= yy <= y1:
                worst = min(worst, zz - top)
    return worst


def reach(pts, step, limit):
    deg = 0
    while abs(deg + step) <= limit and gap(pts, deg + step) >= 0.03:
        deg += step
    return deg


# --------------------------------------------------------------------------------------------------------- collision
def write_gltf(path, shapes):
    """shapes: (name, points (Blender space), triangles). Convex colliders with the buffers inline, Y up."""
    blob = b""
    views, accessors, meshes, nodes, colliders = [], [], [], [], []
    for i, (name, pts, tris) in enumerate(shapes):
        verts = [(x, z, -y) for x, y, z in pts]
        pos = b"".join(struct.pack("<3f", *v) for v in verts)
        idx = b"".join(struct.pack("<H", t) for t in tris)
        for data, target in ((pos, 34962), (idx, 34963)):
            blob += bytes((4 - len(blob) % 4) % 4)
            views.append({"buffer": 0, "byteLength": len(data), "byteOffset": len(blob), "target": target})
            blob += data
        accessors.append({"bufferView": 2 * i, "componentType": 5126, "count": len(verts), "type": "VEC3",
                          "min": [min(v[j] for v in verts) for j in range(3)], "max": [max(v[j] for v in verts) for j in range(3)]})
        accessors.append({"bufferView": 2 * i + 1, "componentType": 5123, "count": len(tris), "type": "SCALAR"})
        meshes.append({"name": name, "primitives": [{"attributes": {"POSITION": 2 * i}, "indices": 2 * i + 1}]})
        colliders.append({"collisionSystems": ["System_0"], "collideWithSystems": ["System_0"], "convex": {"mesh": i}})
        nodes.append({"extensions": {"MSFT_rigid_bodies": {"rigidBody": {"inverseMass": 1}, "collider": i, "physicsMaterial": 0}},
                      "mesh": i, "name": name})
    gltf = {
        "asset": {"generator": "L.A.S.E.R forge_photon_autocannon.py", "version": "2.0"},
        "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
        "extensions": {"MSFT_collision_primitives": {"colliders": colliders},
                       "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
        "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes, "accessors": accessors, "bufferViews": views,
        "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
    }
    with open(path, "w") as f:
        json.dump(gltf, f, indent=1)


def hull(pts):
    """A convex hull: its points and triangles (outward)."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    for g in res["geom_interior"] + res["geom_unused"]:
        if isinstance(g, bmesh.types.BMVert) and g.is_valid:
            bm.verts.remove(g)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    vs = list(bm.verts)
    index = {v: i for i, v in enumerate(vs)}
    out_pts = [tuple(v.co) for v in vs]
    tris = []
    centre = sum((v.co for v in vs), Vector()) / max(1, len(vs))
    for f in bm.faces:
        a, b, c = (index[v] for v in f.verts)
        n = (f.verts[1].co - f.verts[0].co).cross(f.verts[2].co - f.verts[0].co)
        if n.dot(f.verts[0].co - centre) < 0:
            b, c = c, b
        tris += [a, b, c]
    bm.free()
    return out_pts, tris


def prism_points(poly, z0, z1):
    return [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]


def ring_poly(r, n=8):
    """A ring about the vertical axis whose flat sides touch the radius (its corners a little outside it)."""
    k = 1 / math.cos(math.pi / n)
    return [(r * k * math.cos(2 * math.pi * (i + 0.5) / n), r * k * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]


def box_points(lo, hi):
    return [(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


# ----------------------------------------------------------------------------------------------------------- the forge
sdk = find_sdk_folder()
cs = components(ftturret.load_port(sdk), ftforge.load_terminal(sdk), ftdecal.load(sdk))
names = {"base": f"{STEM}_Base", "s1": f"{STEM}_S1", "s2": f"{STEM}_S2", "s2glow": f"{STEM}_S2Glow", "eye": f"{STEM}_Eye",
         "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed"}
parts_by_kind, materials, triangles, plans = {}, {}, {}, {}
top = 0.0
piece_boxes = {}
head_pts, eye_pts = [], []
for kind, base_name in names.items():
    last = ftlitflower.LEVELS - 1 if kind == "eye" else FAR
    counts = []
    for level in range(last + 1):
        objs = build_level(kind, level, cs)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    if not counts[0]:
        raise SystemExit(f"forge: the {kind} model is empty")
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    if kind == "eye":   # (all its own levels, unlocked in its meta: a small part's limits are tiny)
        chosen = list(range(last + 1))
    else:
        if counts[0] > limits[0]:
            raise SystemExit(f"forge: the {kind} model has {counts[0]} triangles, over the SDK's {limits[0]} (levels: {counts})")
        chosen = [0]
        for limit in limits[1:]:
            level = chosen[-1] + 1
            while level <= FAR and (counts[level] > limit or not counts[level]):   # (never an empty level: the game's renderer
                level += 1                                                         # asserts on one)
            if level > FAR:
                raise SystemExit(f"forge: the {kind} model has no level under {limit} triangles for its LOD{len(chosen)} "
                                 f"(levels: {counts}, the SDK's limits {limits})")
            chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "counts": counts, "size": [round(v, 4) for v in (hi - lo)]}
    for f in os.listdir(OUT):   # (stale detail levels of an earlier forge)
        if f.startswith(base_name + "_LOD") and f.endswith(".fbx"):
            os.remove(os.path.join(OUT, f))
    for lod, level in enumerate(chosen):
        objs = build_level(kind, level, cs)
        materials.setdefault(kind, {})[str(lod)] = sorted({s.material.name for o in objs for s in o.material_slots})
        triangles.setdefault(kind, []).append(triangles_of(objs))
        if lod == 0:
            parts = set()
            for o in objs:
                g = o.get("Group")
                if g:
                    for s in o.material_slots:
                        parts.add(f"{g}-{s.material.name}")
            parts_by_kind[kind] = sorted(parts)
            if kind == "s2":
                head_pts = points_of(objs)
            if kind == "eye":
                eye_pts = points_of(objs)
            if kind == "fractured":
                top = bounds_box(objs)[1].z
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p and o.name != "Port"]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
# how far the cannon tips: its points and its oculi's
pts = head_pts + [(x + bx, y + EYE_Y, z + bz) for bx, bz in BARRELS for x, y, z in eye_pts]
min_elevation, max_elevation = reach(pts, -1, 45), reach(pts, 1, 90)

# collision of the whole block: the plinth, the pedestal, the turret over it (round about its turning axis, as far out as the
# turntable reaches, as high as the camera); the underside a mount face. Every barrel's shots must leave outside it at every
# angle (the game's turrets hold fire when their barrel's line starts inside their own grid)
HEAD_R = TURNTABLE_R + 0.03
TURRET_TOP = PIVOT + CAMERA_TOP + 0.005
drum = HEAD_R / math.cos(math.pi / 8)
for bx, bz in BARRELS:
    for deg in range(min_elevation, max_elevation + 1):   # (as far as it tips)
        a = math.radians(deg)
        yy, zz = MUZZLE * math.cos(a) - bz * math.sin(a), PIVOT + MUZZLE * math.sin(a) + bz * math.cos(a)
        if math.hypot(bx, yy) < drum + 0.05 and BEARING_TOP - 0.05 < zz < TURRET_TOP + 0.05:
            raise SystemExit(f"forge: barrel ({bx}, {bz})'s shots would leave inside the turret's collision at {deg} degrees")
shapes = []
for name, p3 in (("Plinth", prism_points(octagon(HALF, CHAMFER), 0.0, TRIM_TOP)),
                 ("Column", prism_points(octagon(PED_HALF, PED_CHAMFER), TRIM_TOP, BEARING_TOP)),
                 ("Turret", prism_points(ring_poly(HEAD_R), BEARING_TOP, TURRET_TOP))):
    p, t = hull(p3)
    shapes.append((name, p, t))
quad = [(-HALF + 0.05, -HALF + 0.05, 0.0), (HALF - 0.05, -HALF + 0.05, 0.0), (HALF - 0.05, HALF - 0.05, 0.0), (-HALF + 0.05, HALF - 0.05, 0.0)]
shapes.append(("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2]))
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
collider_points = sum(len(p) for n, p, t in shapes if n != "Mountpoints_Collider")
for kind in ("fractured", "deformed"):
    sh = []
    for p in PIECES:
        if p in piece_boxes:
            lo, hi = piece_boxes[p]
            q, t = hull(box_points(lo, hi))
            sh.append((p, q, t))
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"), sh)

# the block's cells, as the game counts them: every cell of the 0.25 m grid its collision reaches into
GRID = 0.25
cells = 0
z = 0.0
while z < TURRET_TOP - 1e-9:
    z0, z1 = z, z + GRID
    polys = []
    if z0 < TRIM_TOP - 1e-9:
        polys.append(octagon(HALF, CHAMFER))
    if min(z1, BEARING_TOP) - max(z0, TRIM_TOP) > 1e-9:
        polys.append(octagon(PED_HALF, PED_CHAMFER))
    if min(z1, TURRET_TOP) - max(z0, BEARING_TOP) > 1e-9:
        polys.append(ring_poly(HEAD_R))
    n = int(round(2 * HALF / GRID))
    for ix in range(n):
        for iy in range(n):
            x0, y0 = -HALF + ix * GRID, -HALF + iy * GRID
            for poly in polys:
                q = clip(clip(clip(clip(poly, lambda x, y: x - x0), lambda x, y: x0 + GRID - x), lambda x, y: y - y0), lambda x, y: y0 + GRID - y)
                if area(q) > 1e-6:
                    cells += 1
                    break
    z += GRID


# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    clear()
    for c in cs:
        if c.first == 0:
            realise(c, LEVELS[0], offset=S2_AT if c.part in HEAD_PARTS else Vector((0, 0, 0)))
    for bx, bz in BARRELS:
        eye_objects(0, Matrix.Translation(S2_AT + Vector((bx, EYE_Y, bz))) @ Matrix.Scale(EYE_SCALE, 4))
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 3.2
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 0.32, 0.98))
    cam.location = target + Vector((7.4, 4.2, 3.6))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_cavity = True
    sh.show_shadows = True
    sh.show_specular_highlight = True
    scene.render.resolution_x = scene.render.resolution_y = 200
    scene.render.filepath = os.path.join(OUT, f"{STEM}_200.png")
    bpy.ops.render.render(write_still=True)


render_icon()

layout = {
    "half": HALF, "bottom": 0.0, "pivot": PIVOT, "azimuth": BEARING_TOP, "muzzle": MUZZLE, "top": round(top, 3), "view": list(VIEW),
    # (where each barrel's shots leave, in the cannon's own space (Blender axes: x, along, up), in the order the game fires them;
    # its oculus's middle in the game's axes (x, z, -y); a bore's radius and how far its mouth is ahead of where its shots leave)
    "barrels": [[bx, MUZZLE, bz] for bx, bz in BARRELS],
    "eyes": [[bx, bz, -round(EYE_Y, 4)] for bx, bz in BARRELS], "eye_axis": [0, 0, 1],
    "bore": BORE_R, "mouth": round(TIP - MUZZLE, 4), "pupil_back": round(MUZZLE - PUPIL, 4),
    "unlocked": ["eye"],   # (over the SDK's triangle, level and material limits: unlocked in its meta)
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": cells,
    "min_elevation": min_elevation, "max_elevation": max_elevation, "collider_points": collider_points,
    "terminal": list(ftturret.terminal_middle()), "terminal_size": list(ftforge.TERMINAL_SIZE[:2]),
    "conveyor": [0, 0, 0.015], "port_piece": "Fracture_01", "terminal_piece": "Fracture_02",
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print("forged photon autocannon: %d components, top %.2f m, %d cells, muzzle %.4f, tips %d to %d degrees, triangles %s -> %s"
      % (len(cs), top, cells, MUZZLE, min_elevation, max_elevation, triangles, OUT))
print("plans", json.dumps(plans))
