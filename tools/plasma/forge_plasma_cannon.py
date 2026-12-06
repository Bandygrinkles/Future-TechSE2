# Forges the L.A.S.E.R Plasma Cannon: a small turret block, about 2.4 m tall on a 2.5 m turret's footprint
# (sdkmod/LASER/Assets/PlasmaCannon).
#
#   blender --background --factory-startup --python tools/plasma/forge_plasma_cannon.py -- <out folder> [--sdk <Mod SDK folder>]
#
# Built like the game's own turrets (the 2.5 m Rocket Turret's layout: a fixed base, a part that turns about the
# vertical (S1: a turntable and its yoke) and a part that tips up and down (S2: the cannon)), the mod's other small
# turrets' way (the Ion Cannon's), every mesh on the game's own block materials (the slot names
# are the game's; make_plasma_cannon.py assigns them) but the turning parts' green glow, the Plasma Cannon's own
# (PlasmaGlow). Its glow follows its light menu's colour and brightness while it works: the base's is the game's
# colourable glow (EmissiveColorable: the game lights it), the turning parts' its own colour;
# - the base and S1: the turrets' shared stand, rotating plate and yoke (ftturret, the Ion Cannon's;
#     before, its own pedestal with glowing vents, a finned plasma drum and round-topped arms with feed lines);
#   - S2: the cannon between the arms: a breech housing on chrome trunnions, the turrets' shared camera on its crown
# (ftcamera), its back the Ion Cannon's (ftrear; before, cooling fins round it and a tapered dark
#     cap): indented chrome panels round it, a dark rear cap with a riveted chrome plate on it; the GLASS barrel (the
#     game's window glass) from its front to the tip, held by chrome flanges at its ends, four chrome rails along it and a
#     dark clamp at its middle; inside the glass, as its coil, the Tesla Coil's secondary (tools/tesla/forge_tesla_coil.py),
#     smaller and lying along the barrel: a dark core wound with glowing rings (closed loops, green), chrome collars at
#     its ends; at its tip the Ion Cannon's chrome bell (ftoculus) with the oculus spinning in it, where the shots leave:
# its own (ftlitflower: the Flower of Life carved into it and lit; the shared gyroscope's sphere before).
#     Its detail levels are over the Mod SDK's limits for its size (unlocked in its meta, as the Ion Cannon's).
# Each model in as many detail levels as the Mod SDK asks for (ModelLimitsChecker: by its first level's triangles and its
# size), each the most detailed of the forge's own levels under that level's triangle limit; the coil's rings only up
# close (further off one glowing drum, as the Tesla Coil's), the last level a plain outline in one material (the broken
# and damaged models' bare, in no piece).
#
# Writes:
#   PlasmaCannon_Base*.fbx       the base, the block's own model -> PlasmaCannon_Base_collision.gltf: the plinth, the
#                                pedestal with the drum, the turret as a round shape about its turning axis (a block's
#                                collision doesn't turn with it, and its turning parts have none of their own; the muzzle
#                                stays outside it at every angle: the game's turrets hold fire when their barrel's line
#                                starts inside their own grid), the underside a mount face
#   PlasmaCannon_S1*.fbx         turntable and yoke, about the turret's vertical axis
#   PlasmaCannon_S2*.fbx         the cannon, about its elevation axis (its own origin)
#   PlasmaCannon_Fractured*.fbx  the whole turret in 4 pieces (Fracture_01 the plinth with the port, 02 the pedestal with
#                                the control panel and the drum, 03 the turntable and yoke, 04 the cannon) ->
#                                PlasmaCannon_Fractured_collision.gltf (one box per piece). The game breaks the block
#                                along these pieces and builds it up through them
#   PlasmaCannon_Deformed*.fbx   the same pieces, dented: the block damaged -> PlasmaCannon_Deformed_collision.gltf
#   PlasmaCannon_200.png         the build menu icon
#   tools/plasma/layout.json     what make_plasma_cannon.py needs (pivots, muzzle, the view, where the light
#                                goes, how far the cannon tips, cells, part and material names; not among the assets:
#                                the builder would read it)
# Coordinates: Blender Z up, +Y the block's front, metres; FBX written with the axes the game reads (block space is
# (x, z, -y)). The block origin is the middle of the base's underside, as the game's 2.5 m turret's.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ftforge  # noqa: E402  (the game's small access terminal, shared by the turrets' forges)
import ftdecal  # noqa: E402  (the game's own decals: its turrets' labels, embossed parts, grilles, latches)
import ftturret  # noqa: E402  (the turrets' shared stand, rotating plate and yoke: the Ion Cannon's)
import ftcamera  # noqa: E402  (the turrets' shared camera, the Gatling Turret's)
import ftoculus  # noqa: E402  (the turrets' shared oculus's bell, the Ion Cannon's)
import ftlitflower # noqa: E402 (its own oculus)
import ftbowl # noqa: E402 (its oculus: the Cruiser Turret's terraced Mandelbrot bowl)
import ftrear  # noqa: E402  (the turrets' shared housing back: the Ion Cannon's riveted plate and chrome panels)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
STEM = "PlasmaCannon"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)

# the stand, the rotating plate and the yoke: the turrets' shared ones (ftturret: the Ion Cannon's, the user:
# "redo the old turrets with the same yoke arms and base, turret stand and camera modules, so our turrets stands and yoke
# arms match each other properly going forward"; before, its own pedestal with glowing vents, a finned plasma drum under
# the bearing and round-topped arms with glowing feed lines, its axis 2.15 m up)
HALF, CHAMFER = ftturret.HALF, ftturret.CHAMFER
PLINTH_TOP, TRIM_TOP = ftturret.PLINTH_TOP, ftturret.TRIM_TOP
PED_HALF, PED_CHAMFER = ftturret.PED_HALF, ftturret.PED_CHAMFER
PED_TOP = ftturret.PED_TOP
H = ftturret.heights(PED_TOP)        # (the rotating plate on the pedestal)
BEARING_TOP, BEARING_R = H["bearing_top"], ftturret.BEARING_R
TURNTABLE_TOP, TURNTABLE_R = H["table_top"], ftturret.TURNTABLE_R
PIVOT = H["pivot"]                   # the cannon's elevation axis above the origin (1.62)
ARM_X, ARM_T = ftturret.ARM_X, ftturret.ARM_T
# the cannon, in its own space (its elevation axis at the origin, ahead +Y)
HOUSING_R, HOUSING_BACK, HOUSING_FRONT = 0.20, -0.34, 0.12   # the breech housing
# the camera on the housing's crown (ftcamera, the Gatling Turret's:, in place
# of its targeting sensor box), between the chrome panels and the front collar, its foot 3 mm into the curve
CAMERA_SCALE, CAMERA_NECK = 0.5, 0.025
CAMERA = (0.0, 0.06, HOUSING_R - 0.003 + ftcamera.height_under(CAMERA_SCALE, CAMERA_NECK))   # (its lens's middle)
CAMERA_TOP = CAMERA[2] + ftcamera.BODY[2] * CAMERA_SCALE
CAP_BACK = HOUSING_BACK - ftrear.depth()   # its back: the rear cap and its plate, to here (-0.389; the rivets 6 mm more)
GLASS_R, GLASS_T = 0.12, 0.006      # the glass barrel: its radius and wall
GLASS_FRONT = 0.685 # the glass from the housing's front to here (1.02 before: see TIP_FOOT)
RAIL_R, RAIL_AT = 0.011, 0.142      # the four chrome rails along the glass: their radius, how far out (on the flanges' rims)
CORE_R = 0.034                      # the coil in the glass (the Tesla Coil's secondary, smaller): its dark core
COIL_R, WIRE, PITCH = 0.052, 0.0075, 0.030   # its glowing windings: ring radius, wire radius, spacing
COIL_LO, COIL_HI = 0.22, 0.58       # the windings from here to here along the barrel (the light at their middle)
# its barrel's tip (the user: "lets separate the oculus into a module and put it into the barrel of the
# plasma cannon too"): the Ion Cannon's chrome bell and the oculus spinning in it (ftoculus), its bell's foot 5 mm into the
# glass's front flange; its shots leave just ahead of the oculus's pupil, 1.24 m from its axis (inside the block's 2.5 m
# cube: the barrel has no collision, as the game's turrets', and the player walked into a front that stuck out). Before:
# a dark muzzle brake round a glowing emitter, its shots leaving at 1.18 m.
#, the user, with a screenshot of side-by-side cannons' barrels through each other: "shortening the barrel
# might help", then chose "Shorter, ~0.85 m": the bell's mouth 0.85 m from the axis (was 1.19; the plinths are 1.5 m
# across, so neighbours still cross when turned straight at each other, less deeply), the coil 13 rings (was 24)
TIP_FOOT = 0.68
OCULUS_Y = ftoculus.centre(TIP_FOOT)   # the oculus's middle, along the barrel
MUZZLE = round(OCULUS_Y + ftlitflower.PUPIL_TIP + 0.003, 4)   # where the shots leave: just ahead of its pupil
OCULUS_KINDS = ("oculus", "oculusglow")
TERMINAL = ftturret.TERMINAL       # the game's small access terminal on the pedestal's front (the stand's)
VIEW = (0.32, 0.20)                 # the turret view: over the cannon, this high over its axis and this far ahead
INTACT = "Fracture_05"              # the group of the whole (unbroken) models
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]
HEAD = ["Fracture_03", "Fracture_04"]
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]   # lost, the block is wrecked: its plinth, its turret
LEVELS = [48, 16, 10, 6]            # the forge's own detail levels: round things' segments (a part is in levels <= its keep)

# the game's materials (slot names) and the cannon's glow, with a colour for the icon render (the glass see-through)
COLOURS = {
    "PaintedMetalColorable": (0.46, 0.48, 0.50, 1), "PaintedMetalDarker": (0.13, 0.135, 0.14, 1),
    "Chrome": (0.78, 0.79, 0.80, 1), "Terminal": (0.05, 0.25, 0.32, 1), "WindowGlass": (0.70, 0.85, 0.90, 0.22),
    "ConveyorsAtlas": (0.32, 0.33, 0.34, 1), "PlasmaGlow": (0.15, 1.0, 0.25, 1), "EmissiveColorable": (0.15, 1.0, 0.25, 1),
    "BrushedMetal": (0.5, 0.5, 0.52, 1),
}

def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name.replace("_Subpart", ""), (0.5, 0.5, 0.5, 1))
    return m


# ------------------------------------------------------------------------------------------- the game's conveyor port
def find_sdk_folder():
    if SDK_ARG:
        return SDK_ARG
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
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


def box(center, size):
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def obox(center, size, angle):
    """A box turned about the vertical by angle."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(angle, 3, "Z"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def place(bm, vs, center, axis):
    """Turns geometry made along Z to lie along the axis (+Z to +axis), and moves it to center."""
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=vs)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, "X"), verts=vs)
    bmesh.ops.translate(bm, vec=Vector(center), verts=vs)


def cyl(center, radius, depth, axis="Z", radius2=None, segs_scale=1.0, min_segs=6):
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        geom = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=radius,
                                     radius2=radius if radius2 is None else radius2, depth=depth)
        place(bm, geom["verts"], center, axis)
        return [f for f in bm.faces if len(f.verts) == 4]
    return b


def tube(center, r_out, r_in, depth, axis="Z", segs_scale=1.0, min_segs=8, ends=(True, True), inner=True):
    """A hollow cylinder along an axis: outer wall, inner wall (facing in; left out where it would never be seen), the
    rings at its ends (-axis, +axis)."""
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


def disc(center, radius, axis="Y", segs_scale=1.0, min_segs=8):
    """A flat round face, facing +axis."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        vs = [bm.verts.new((radius * math.cos(2 * math.pi * k / n), radius * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
        bm.faces.new(vs)
        place(bm, vs, center, axis)
        return []
    return b


def screen(center, size, region=(0.0, 0.0, 1.0, 1.0)):
    """A screen: a thin box whose front (+Y) shows region (u0, v0, u1, v1) of its picture the right way round, as the
    game's own screens; its edges take the region's corner."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        bm.normal_update()
        uv = bm.loops.layers.uv.verify()
        u0, v0, u1, v1 = region
        x0, x1 = center[0] - size[0] / 2, center[0] + size[0] / 2
        z0, z1 = center[2] - size[2] / 2, center[2] + size[2] / 2
        for f in bm.faces:
            front = f.normal.y > 0.9
            for l in f.loops:
                if front:   # (facing +Y, the viewer's right is -X)
                    l[uv].uv = (u0 + (x1 - l.vert.co.x) / (x1 - x0) * (u1 - u0), v0 + (l.vert.co.z - z0) / (z1 - z0) * (v1 - v0))
                else:
                    l[uv].uv = (u0 + 0.002, v0 + 0.002)
        return []
    b.own_uv = True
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


def prism(poly, z0, z1, bottom=True):
    """A prism over a convex polygon (counter-clockwise); bottom: with its underside."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x, y, z0)) for x, y in poly]
        hi = [bm.verts.new((x, y, z1)) for x, y in poly]
        if bottom:
            bm.faces.new(list(reversed(lo)))
        bm.faces.new(hi)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        return []
    return b


def mesh_data(levels):
    """A mesh given as data (the game's conveyor port): the first level up close, the second below that."""
    def b(bm, segs):
        d = levels[0] if segs >= LEVELS[0] else levels[1]
        vs = [bm.verts.new(co) for co in d["verts"]]
        uv = bm.loops.layers.uv.verify()
        smooth = []
        for idx, t, sm in zip(d["faces"], d["uvs"], d["smooth"]):
            try:
                f = bm.faces.new([vs[i] for i in idx])
            except ValueError:   # (a face twice over)
                continue
            for l, c in zip(f.loops, t):
                l[uv].uv = c
            if sm:
                smooth.append(f)
        return smooth
    b.own_uv = True
    return b


def torus_y(center, R, r, min_segs=8, sides=8, segs_scale=1.0):
    """A ring of round wire round the forward axis (+Y), in the plane across it, about center: a closed loop (sides: its
    wire's, up close; fewer further off)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        k = sides if segs >= LEVELS[0] else min(sides, 4)
        rings = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring = []
            for j in range(k):
                c = 2 * math.pi * j / k
                rad = R + r * math.cos(c)
                ring.append(bm.verts.new((center[0] + rad * math.cos(a), center[1] + r * math.sin(c), center[2] + rad * math.sin(a))))
            rings.append(ring)
        smooth = []
        for i in range(n):
            a, b_ = rings[i], rings[(i + 1) % n]
            for j in range(k):
                jj = (j + 1) % k
                smooth.append(bm.faces.new((a[j], a[jj], b_[jj], b_[j])))
        return smooth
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


def windings():
    """The coil's windings: where each ring is along the barrel, PITCH apart from COIL_LO to COIL_HI."""
    n = int(round((COIL_HI - COIL_LO) / PITCH)) + 1
    return [COIL_LO + k * PITCH for k in range(n)]



def level_of(segs):
    """Which of the game's terminal's levels a forge level shows (by its round things' segments)."""
    return LEVELS.index(segs) if segs in LEVELS else len(LEVELS)

# ------------------------------------------------------------------------------------------------------------- the design
def components(port, terminal, decals):
    cs = []
    P, D, CH = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome"
    GLOW = "PlasmaGlow"           # the turning parts' glow
    LIT = "EmissiveColorable"     # the base's glow (the game lights it in the light menu's colour)

    def add(name, build, material, part, piece, keep, props=None, first=0):
        cs.append(C(name, build, material, part, piece, keep, props, first))

    # the stand (the plinth with the game's conveyor port flush in its underside, the pedestal with the game's access
    # terminal and decals), the rotating plate on it and the yoke: the turrets' shared ones (ftturret), its glow strips
    # the cannon's plasma glow
    for part in (ftturret.stand(port, terminal, decals, ("Fracture_01", "Fracture_02"))
                 + ftturret.rotator(PED_TOP, ("Fracture_02", "Fracture_03"), glow_foot=False)   # (no glowing ring on
                 # the pedestal's top, the user: round on the octagon, it "doesn't line up with the rest")
                 + ftturret.yoke(decals, GLOW, PED_TOP, "Fracture_03")):
        add(*part)

    # S2: the cannon (in its own space: its elevation axis at the origin, ahead +Y): the breech housing on chrome
    # trunnions into the arms, its back the Ion Cannon's (ftrear), a chrome collar at its front
    inner = ARM_X - ARM_T / 2
    for side in (-1, 1):
        h0, h1 = HOUSING_R - 0.01, inner + 0.005
        add(f"Trunnion{side}", cyl((side * (h0 + h1) / 2, 0, 0), 0.04, h1 - h0, axis="X", segs_scale=0.5), CH, "s2", "Fracture_04", 2)
        add(f"TrunnionCollar{side}", cyl((side * (HOUSING_R + 0.012), 0, 0), 0.075, 0.024, axis="X", segs_scale=0.5), D, "s2", "Fracture_04", 1)
    add("Housing", cyl((0, (HOUSING_BACK + HOUSING_FRONT) / 2, 0), HOUSING_R, HOUSING_FRONT - HOUSING_BACK, axis="Y"), P, "s2", "Fracture_04", 3)
    # its back, the Ion Cannon's (ftrear; before, four dark cooling fins round it and a tapered dark cap): the
    # dark rear cap with bolts round its face, a chrome plate on it with a boss in its middle and domed rivets round its
    # rim; indented chrome panels round the housing's back, a painted lip at each end, a dark seam ahead of them
    for name, build, material, keep in ftrear.parts(HOUSING_R, HOUSING_BACK, P, D, CH):
        add(name, build, material, "s2", "Fracture_04", keep)
    add("FrontCollar", tube((0, HOUSING_FRONT - 0.012, 0), HOUSING_R + 0.006, GLASS_R - 0.004, 0.03, axis="Y", inner=False), CH, "s2", "Fracture_04", 2)
    # the game's decals round its housing (the user: "add some decals to... the plasma cannon barrel
    # housing"): between its chrome band's seam and its front collar, at 45 degrees off its crown and its sides (clear of
    # the camera and the trunnion collars), labels along it, chevrons pointing along the barrel
    for part in ftturret.housing_decals(decals, HOUSING_R, [
            ("DecalHazard", "label_hv_hazard", 45, -0.01), ("DecalSerial", "label_serial", 135, -0.02),
            ("DecalCaution", "label_caution", -45, -0.02), ("DecalBarcode", "label_barcode", -135, -0.04),
            ("DecalChevrons", "chevrons", -135, 0.05, (0.0, 1.0, 0.0))]):
        add(*part)
    # the camera (ftcamera: the Gatling Turret's, half its size) on a neck on the housing's crown, where its targeting
    # sensor box was (under and behind the turret view)
    for name, build, material, keep, first in ftcamera.parts(CAMERA, CAMERA_SCALE, neck=CAMERA_NECK):
        add(name, build, material, "s2", "Fracture_04", keep, first=first)

    # the glass barrel: chrome flanges at its ends, four chrome rails along it on the flanges' rims, a dark clamp round
    # its middle
    gm, gl = (HOUSING_FRONT + GLASS_FRONT) / 2, GLASS_FRONT - HOUSING_FRONT
    add("Glass", tube((0, gm, 0), GLASS_R, GLASS_R - GLASS_T, gl, axis="Y", ends=(False, False), inner=False), "WindowGlass", "s2", "Fracture_04", 3)
    for k, y in enumerate((HOUSING_FRONT + 0.025, GLASS_FRONT - 0.025)):
        add(f"Flange{k}", tube((0, y, 0), RAIL_AT, GLASS_R - 0.004, 0.05, axis="Y", inner=False), CH, "s2", "Fracture_04", 2)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        add(f"Rail{k}", cyl((RAIL_AT * math.cos(a), gm, RAIL_AT * math.sin(a)), RAIL_R, gl - 0.02, axis="Y", segs_scale=0.0, min_segs=6),
            CH, "s2", "Fracture_04", 1)
    add("Clamp", tube((0, (COIL_LO + COIL_HI) / 2, 0), RAIL_AT + RAIL_R + 0.006, GLASS_R - 0.002, 0.03, axis="Y", inner=False), D, "s2", "Fracture_04", 1)

    # inside the glass, its coil: the Tesla Coil's secondary lying along the barrel, smaller: a dark core wound with
    # glowing rings (closed loops; further off one glowing drum, as the Tesla Coil's), chrome collars at its ends
    cm = (COIL_LO + COIL_HI) / 2
    add("Core", cyl((0, cm, 0), CORE_R, COIL_HI - COIL_LO + 0.12, axis="Y", segs_scale=0.25), D, "s2", "Fracture_04", 2)
    for k, y in enumerate(windings()):
        add(f"Winding{k:02d}", torus_y((0, y, 0), COIL_R, WIRE, sides=5, segs_scale=0.32), GLOW, "s2glow", "Fracture_04", 0)
    lo, hi = windings()[0] - WIRE, windings()[-1] + WIRE
    add("CoilGlow", cyl((0, (lo + hi) / 2, 0), COIL_R + WIRE * 0.6, hi - lo, axis="Y", segs_scale=0.5), GLOW, "s2glow", "Fracture_04", 3, first=1)   # (the coil's glow: a model of its own, in each light colour)
    for k, y in enumerate((COIL_LO - 0.04, COIL_HI + 0.04)):
        add(f"CoilCollar{k}", tube((0, y, 0), COIL_R + 0.026, CORE_R - 0.004, 0.03, axis="Y", inner=False), CH, "s2", "Fracture_04", 2)

    # the barrel's tip: the chrome bell, the dark socket in it, its floor over the glass's end (ftoculus; the oculus spins
    # in it: oculus_objects)
    for name, build, material, keep, first in ftoculus.tip_parts(TIP_FOOT):
        if name != "SocketFloor":   # (it cut through the bowl's deep middle: the bowl's dark back closes the socket)
            add(name, build, material, "s2", "Fracture_04", keep, first=first)
    return cs


def outline(kind):
    """The last detail level: plain shapes in one material (the plinth and pedestal, the turntable and yoke, the
    cannon), at most 32 triangles a model."""
    P = "PaintedMetalColorable"
    out = []
    ys = ftturret.outline_yoke(PED_TOP)
    if kind in ("base", "pieces"):   # (the plinth, the pedestal to the bearing's top)
        out.append(C("OutlinePlinth", box(*ftturret.outline_stand()[0][1:]), P, "base", None, 9))
        out.append(C("OutlinePedestal", box((0, 0, (TRIM_TOP + BEARING_TOP) / 2), (0.9, 0.9, BEARING_TOP - TRIM_TOP)), P, "base", None, 9))
    if kind == "s1":   # (the broken models' outline: the yoke alone, to stay under their limit)
        out.append(C(ys["turntable"][0], box(*ys["turntable"][1:]), P, "s1", None, 9))
    if kind in ("s1", "pieces"):
        out.append(C(ys["yoke"][0], box(*ys["yoke"][1:]), P, "s1", None, 9))   # (the arms)
    if kind == "s2glow":   # (the coil's glow, plainest: one glowing drum)
        out.append(C("OutlineCoil", box((0, (COIL_LO + COIL_HI) / 2, 0), (2 * COIL_R, COIL_HI - COIL_LO, 2 * COIL_R)), "PlasmaGlow", "s2glow", None, 9))
    if kind in ("s2", "pieces"):
        out.append(C("OutlineCannon", box((0, (CAP_BACK + MUZZLE) / 2, 0), (2 * HOUSING_R, MUZZLE - CAP_BACK, 2 * HOUSING_R)), P, "s2", None, 9))
    return out


def oculus_objects(level, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, bare=False, glow=None):
    """The oculus (ftlitflower) at one of its levels, its middle at offset: its objects, a material each (with suffix); glow:
    only its glowing parts (True) or only the others (False); bare: without a part's custom properties."""
    objs = []
    # (since, the user: "give the plasma cannon turret... the same new oculus that we did for the 10m cruiser turret":
    # the Cruiser's bowl (ftbowl), its terraces glowing with the picture (ftbowl.MANDEL) in the glow's model)
    for name, material, me in ftbowl.meshes(level, offset, GLOW_SLOT):
        if glow is not None and (material in (GLOW_SLOT, ftbowl.MANDEL)) != glow:
            bpy.data.meshes.remove(me)
            continue
        me.materials.append(mat(material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
        if bare:
            continue
        g = group or INTACT
        o["Group"] = g
        o["ColliderMeshGroups"] = g
        o["ConstructionMeshPreset"] = "Default"
        o["ConstructionMeshType"] = "Default"
        o["ConstructionMeshVisibility"] = "AlwaysVisible"
        for key, v in (props or {}).items():
            o[key] = v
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
    """The component as a mesh object; bare: without the custom properties (group, construction) of a part."""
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
    if not getattr(c.build, "own_uv", False):   # (the screen and the game's port bring their own)
        box_uv(bm)
        if c.material in ftturret.GLOW_MATERIALS:   # (its lights: on the light-bulb glow's bright middle, ftturret)
            ftturret.glow_uv(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(c.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(c.material + suffix))
    if bare:
        return o
    g = group or c.piece
    o["Group"] = g
    o["ColliderMeshGroups"] = g
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in {**c.props, **(props or {})}.items():
        o[k] = v
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


GLOW_SLOT = "PlasmaGlow"            # the turning parts' glow (each part in it: a model of its own, in every palette shade)
S2_AT = Vector((0, 0, PIVOT))
HEAD_PARTS = ("s2", "s2glow")   # (the cannon's parts: in its own space, S2_AT up in the broken models)
FAR = len(LEVELS)   # (the outline: after the forge's own levels)


def build_level(kind, level, cs):
    """kind: base, s1, s2, oculus (whole parts, each in its own space), fractured, deformed (the whole turret in its
    pieces); level: one of LEVELS, or FAR (the outline; the broken and damaged models' bare, in no piece; the oculus's
    levels its own, ftlitflower's)."""
    clear()
    if kind in OCULUS_KINDS: # (its glow a model of its own)
        return oculus_objects(level, props={"Type": "Subpart"}, glow=kind == "oculusglow")
    objs = []
    pieces = kind in ("fractured", "deformed")
    if level == FAR:
        for c in outline("pieces" if pieces else kind):
            o = realise(c, 8, offset=S2_AT if (pieces and c.part in HEAD_PARTS) else Vector((0, 0, 0)), bare=pieces,
                        group=INTACT, props={"Type": "Subpart"} if (not pieces and kind != "base") else None)
            objs.append(o)
        return objs
    segs = LEVELS[level]
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        if kind in ("base", "s1", "s2", "s2glow"):
            if c.part != kind:
                continue
            props = {"Type": "Subpart"} if kind != "base" else {}
            objs.append(realise(c, segs, group=INTACT, props=props))
        else:
            head = c.part != "base"
            objs.append(realise(c, segs, offset=S2_AT if c.part in HEAD_PARTS else Vector((0, 0, 0)),
                                suffix="_Subpart" if head else "", props={"Type": "Subpart"} if head else {},
                                dent=0.025 if kind == "deformed" else 0.0))
    if pieces:   # (the oculus in the cannon's piece, at its level)
        objs += oculus_objects(min(level + 1, FAR), offset=S2_AT + Vector((0, OCULUS_Y, 0)), suffix="_Subpart", group="Fracture_04",
                               props={"Type": "Subpart"})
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
# ModelLimitsChecker (decompiled): per size (the surface of a cube that size, 6 s^2) a row of triangle limits; a model's
# row is interpolated between the rows round its LOD0's surface (2(xy+yz+zx) of its bounding box); it wants as many
# LODs as the row has from the last limit its LOD0 is under; each LOD under its limit (x1.83425 for broken models).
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
# It tips about its axis over the turntable and the yoke's plate: how far down (to 45 degrees at most) and up (to 90) it
# goes before any of it (its housing, its barrel, its muzzle) would come within 3 cm of them: the turret's limits
# (make_plasma_cannon.py). (The yoke turns with it, so the plate stays under it.)
BELOW_DISC, BELOW_BOXES = ftturret.below(PED_TOP)   # (the turntable, and the yoke's deck, shoulders, rear blocks and hips)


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
    """shapes: (name, points (Blender space), triangles). Convex colliders (MSFT_collision_primitives) with the buffers
    inline, Y up."""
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
        "asset": {"generator": "L.A.S.E.R forge_plasma_cannon.py", "version": "2.0"},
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
cs = components(ftturret.load_port(find_sdk_folder()), ftforge.load_terminal(find_sdk_folder()), ftdecal.load(find_sdk_folder()))
names = {"base": f"{STEM}_Base", "s1": f"{STEM}_S1", "s2": f"{STEM}_S2", "s2glow": f"{STEM}_S2Glow", "oculus": f"{STEM}_Oculus", "oculusglow": f"{STEM}_OculusGlow",
         "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed"}
parts_by_kind, materials, triangles, plans = {}, {}, {}, {}
top = 0.0
piece_boxes = {}
min_elevation = max_elevation = 0
head_pts = []
for kind, base_name in names.items():
    # every level first (its triangles), then the SDK's plan from the first: which level each LOD is
    counts = []
    for level in range(FAR + 1):
        objs = build_level(kind, level, cs)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    if counts[0] > limits[0] and kind not in OCULUS_KINDS:
        raise SystemExit(f"forge: the {kind} model has {counts[0]} triangles, over the SDK's {limits[0]}")
    chosen = list(range(FAR + 1)) if kind in OCULUS_KINDS else [0]   # (the oculus: all its own levels, unlocked)
    for limit in limits[1:] if kind not in OCULUS_KINDS else ():
        level = chosen[-1] + 1
        while level <= FAR and counts[level] > limit:
            level += 1
        if level > FAR:
            raise SystemExit(f"forge: the {kind} model has no level under {limit} triangles for its LOD{len(chosen)} (levels: {counts})")
        chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "size": [round(v, 4) for v in (hi - lo)]}   # (size: the SDK's material limits go by its longest edge)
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
            if kind == "s2":   # (how far the cannon tips: its points and its oculus's)
                head_pts = points_of(objs)
            if kind == "oculus":
                pts = head_pts + [(x, y + OCULUS_Y, z) for x, y, z in points_of(objs)]
                min_elevation, max_elevation = reach(pts, -1, 45), reach(pts, 1, 90)
            if kind == "fractured":
                top = bounds_box(objs)[1].z
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p and o.name != "Port"]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))

# collision of the whole block: the plinth, the pedestal with the drum (to the bearing's top), the turret over it (round
# about its turning axis, as far out as the turntable and the yoke's hubs reach, as high as the housing; the barrel and
# the muzzle beyond it at every angle), the underside as a mount face
HEAD_R = TURNTABLE_R + 0.03
TURRET_TOP = PIVOT + CAMERA_TOP + 0.005   # (the camera's top)
if MUZZLE <= HEAD_R * math.sqrt(2) + 0.1 or MUZZLE <= TURRET_TOP - PIVOT:
    raise SystemExit("forge: the muzzle would be inside the turret's collision at some angle (the game's turrets hold fire so)")
shapes = []
for name, pts in (("Plinth", prism_points(octagon(HALF, CHAMFER), 0.0, TRIM_TOP)),
                  ("Column", prism_points(octagon(PED_HALF, PED_CHAMFER), TRIM_TOP, BEARING_TOP)),
                  ("Turret", prism_points(ring_poly(HEAD_R), BEARING_TOP, TURRET_TOP))):
    p, t = hull(pts)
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
            pts, tris = hull(box_points(lo, hi))
            sh.append((p, pts, tris))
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


# ------------------------------------------------------------------------------------------------------------- icons
def render_icon():
    clear()
    for c in cs:
        if c.first == 0:
            realise(c, LEVELS[0], offset=S2_AT if c.part in HEAD_PARTS else Vector((0, 0, 0)))
    oculus_objects(0, offset=S2_AT + Vector((0, OCULUS_Y, 0)), bare=True)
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
    "half": HALF, "bottom": 0.0, "pivot": PIVOT, "azimuth": BEARING_TOP, "muzzle": MUZZLE, "top": round(top, 3),
    "view": list(VIEW), "light": [0.0, 0.0, -round((COIL_LO + COIL_HI) / 2, 4)],   # (the coil's middle: the cannon's own space)
    "oculus": [0.0, 0.0, -round(OCULUS_Y, 4)], "oculus_axis": [0, 0, 1],   # (the cannon's space)
    "unlocked": list(OCULUS_KINDS),   # (over the SDK's triangle, level and material limits: unlocked in their metas)
    "windings": len(windings()),
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": cells,
    "min_elevation": min_elevation, "max_elevation": max_elevation, "collider_points": collider_points,
    "terminal": list(ftturret.terminal_middle()), # (sunk into the pedestal)
    "terminal_size": list(ftforge.TERMINAL_SIZE[:2]),
    "conveyor": [0, 0, 0.015], "port_piece": "Fracture_01", "terminal_piece": "Fracture_02",
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print("forged plasma cannon: %d components, top %.2f m, %d cells, %d collider points, %d windings, tips %d to %d degrees, triangles %s, plans %s -> %s"
      % (len(cs), top, cells, collider_points, len(windings()), min_elevation, max_elevation, triangles, plans, OUT))
