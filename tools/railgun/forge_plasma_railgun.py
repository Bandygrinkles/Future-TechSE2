# Forges the L.A.S.E.R Plasma Railgun: a rail cannon turret,
# about 2.4 m tall on a 2.5 m turret's footprint (sdkmod/LASER/Assets/PlasmaRailgun), with plasma in it: its glow the
# plasma's green, always (no light menu: make_plasma_railgun.py gives the glow slot one colour), each barrel ring ahead of
# the mount an accelerator coil (a glowing band between two dark rings). Its barrel (the user: "a smaller
# version of the plasma gun coil with the glass housing for a barrel, keeping the outside mounting brackets around the barrel
# from the rail cannon; blend them together neatly, give it some decals ... add the plasma gun oculus inside the muzzle break
# at the front and lets make the muzzle look more open so the sides of the oculus are visible through the slits"): the
# Plasma Cannon's glass barrel and coil at 0.6 its size between chrome flanges, the Rail Cannon's brackets, cables and recoil
# mount round it; the game's decals on its jacket, muzzle and mount; the Plasma Cannon's oculus (ftlitflower, half its size)
# spinning in a chamber in the muzzle, seen through three tall slits each side and its wide mouth.
#
#   blender --background --factory-startup --python tools/railgun/forge_plasma_railgun.py -- <out folder> [--sdk <Mod SDK folder>]
#
# Built like the game's own turrets (the 2.5 m Rocket Turret's layout: a fixed base, a part that turns about the
# vertical (S1: a turntable and its yoke) and a part that tips up and down (S2: the cannon)), the mod's other small
# turrets' way (the Plasma Cannon's forge, tools/plasma, whose base, port, terminal, detail levels, collision and icon code
# this shares), every mesh on the game's own block materials (the slot names are the game's; make_plasma_railgun.py
# assigns them). Its glow (EmissiveWhite) is the plasma's green; the cannon's is a model of its own (PlasmaRailgun_S2Glow:
# its heat bands, coils and bore), a still child of the cannon:
#   - the base: an octagonal plinth 1.5 m across with the game's small conveyor port (the 2.5 m Rocket Turret's, from
#     the Mod SDK's copy of the game's content) sunk into the middle of its underside; an octagonal pedestal with the
#     game's small access terminal on its front and an armoured hatch on each of its other sides (chrome bolts at its
#     corners, a glowing indicator over it); on it the autoloader ring: a dark core ringed with bolted ammunition cells
#     between chrome collars, a band glowing between the cells; a bearing ring on top;
#   - S1: a turntable on the bearing; the yoke on it: a dark base plate flush on the turntable, two arms rising from it
#     with round tops and chrome hubs, a hydraulic ram up the front of each (a dark cylinder, its chrome rod);
#   - S2: the cannon between the arms: a faceted breech housing (an octagonal prism) on chrome trunnions, armour plates
#     on its sides, the game's decals on it, the turrets' riveted chrome plate on a dark cap at its back (ftrear, since
#; a breech block with a handwheel before), a small camera on its top (the Gatling Turret's, ftcamera); the
#     barrel: a thick jacket out of the housing with two glowing heat bands, then a chrome barrel through three dark rings;
#     under it two recoil cylinders, their chrome rods into a mount (the first ring its collar, a lug under it); along it
#     three CHROME CABLES (the user's wish), out of the housing's front, down onto the barrel, through chrome clamps on the
# rings and into the muzzle (swept along eased bends, as flexible cables lie; the 5 m fixed one's
#     mounts, ftmount: a riveted chrome plate on the housing's front they leave through glands, the recoil cylinders bolted
# to it, clips on the rings, ending at the last one; a chrome feed plate behind the muzzle they ended in
# before; the cables gone); the muzzle: one piece of dark gun metal
# (since; a baffled brake before), its bore open at its front where the slug leaves and three gas vents
# across it through the bore (cut into it). Here the two rings ahead of the mount are accelerator coils
# (a glowing band between two dark rings); the barrel is glass with a glowing coil in it, and the
# muzzle holds the Plasma Cannon's oculus; four capacitor claws hold it instead of the brake (ftclaws),
#     on the glass's front flange.
# Each model in as many detail levels as the Mod SDK asks for (ModelLimitsChecker: by its first level's triangles and its
# size), each the most detailed of the forge's own levels under that level's triangle limit; the last a plain outline in
# one material (the broken and damaged models' bare, in no piece).
#
# Writes:
#   PlasmaRailgun_Base*.fbx      the base, the block's own model -> PlasmaRailgun_Base_collision.gltf: the plinth, the
#                                pedestal with the ring, the turret as a round shape about its turning axis (a block's
#                                collision doesn't turn with it, and its turning parts have none of their own; the muzzle
#                                stays outside it at every angle: the game's turrets hold fire when their barrel's line
#                                starts inside their own grid), the underside a mount face
#   PlasmaRailgun_S1*.fbx        turntable and yoke, about the turret's vertical axis
#   PlasmaRailgun_S2*.fbx        the cannon, about its elevation axis (its own origin)
#   PlasmaRailgun_S2Glow*.fbx    its glow alone (heat bands, coils, bore), in the cannon's space (at every detail level, plainer)
#   PlasmaRailgun_Fractured*.fbx the whole turret in 4 pieces (Fracture_01 the plinth with the port, 02 the pedestal with
#                                the control panel and the ring, 03 the turntable and yoke, 04 the cannon) ->
#                                PlasmaRailgun_Fractured_collision.gltf (one box per piece). The game breaks the block
#                                along these pieces and builds it up through them
#   PlasmaRailgun_Deformed*.fbx  the same pieces, dented: the block damaged -> PlasmaRailgun_Deformed_collision.gltf
#   PlasmaRailgun_200.png        the build menu icon
#   tools/railgun/layout.json    what make_plasma_railgun.py needs (pivots, muzzle, the view, where the light
#                                goes, how far the cannon tips, cells, part and material names; not among the assets:
#                                the builder would read it)
# Coordinates: Blender Z up, +Y the block's front, metres; FBX written with the axes the game reads (block space is
# (x, z, -y)). The block origin is the middle of the base's underside, as the game's 2.5 m turret's.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ftforge  # noqa: E402  (the game's small access terminal, shared by the turrets' forges)
import ftcamera  # noqa: E402  (the small camera the game's Gatling Turret wears, as detailed as its: the turrets' forges)
import ftdecal  # noqa: E402  (the game's own decals: its turrets' labels, embossed parts, grilles, latches)
import ftturret  # noqa: E402  (the turrets' shared stand, rotating plate and yoke: the Ion Cannon's)
import ftrear  # noqa: E402  (the turrets' shared housing back: the Ion Cannon's riveted chrome plate on a dark cap)
import ftmount # noqa: E402 (the railguns' barrel mounts: plates, glands, clips, the cables' path)
import ftlitflower # noqa: E402 (the Plasma Cannon's oculus: in its muzzle)
import ftoculus  # noqa: E402  (the Plasma Cannon's chrome bell: the --bell muzzle)
import ftglobeflower # noqa: E402 (its Flower of Life all round the orb, as the grinder's:, the user: "the back of
#                                     it is visible in the muzzle break")
import ftclaws # noqa: E402 (the muzzle: capacitor claws round the oculus)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
# --bell: its lightless copy's shape (the user: "for the lightless version of the plasma railguns, lets remove the
# prongs and put the oculus inside of the barrel and give it the same chrome metal muzzle the plasma cannons use"): no claws,
# the Plasma Cannon's chrome bell on the barrel's front flange (ftoculus.tip_parts) and its oculus in it at its own size; its
# files under BellPlasmaRailgun (make_plasma_railgun.py makes the lightless copy from them, tools/lightless.py)
BELL = "--bell" in argv
if BELL:
    argv.remove("--bell")
STEM = "BellPlasmaRailgun" if BELL else "PlasmaRailgun"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                    "layout_bell.json" if BELL else "layout.json")
os.makedirs(OUT, exist_ok=True)

# the stand, the rotating plate and the yoke: the turrets' shared ones (ftturret: the Ion Cannon's, the user:
# "redo the old turrets with the same yoke arms and base, turret stand and camera modules, so our turrets stands and yoke
# arms match each other properly going forward"; before, its own pedestal with armoured hatches, an autoloader ring under
# the bearing and round-topped arms with hydraulic rams, its axis 2.15 m up)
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
HOUSING_HW, HOUSING_HH, HOUSING_CH = 0.19, 0.17, 0.06   # the breech housing: half width, half height, its corners cut
HOUSING_BACK, HOUSING_FRONT = -0.34, 0.14
# its back (the user: "the same round riveted plate on the back of the barrel housing that the ion and plasma
# turrets have now"; it was a dark breech block with a chrome handwheel): the Ion Cannon's dark cap, chrome plate, boss,
# rivets and bolts (ftrear), sized for a housing REAR_R round (its cap inside the octagonal back face's 0.17 m), without
# the chrome band round a round housing's back (this housing is an octagonal prism)
REAR_R = 0.20
CAP_BACK = HOUSING_BACK - ftrear.depth()   # its back: the cap and its plate, to here (-0.389; the rivets 6 mm more)
# the small camera on its top (the user: as detailed as the
# Gatling Turret's camera; it was a plain box with a glowing disc, the
# headlamp): the game's Gatling Turret's camera, built as its own at half its size (tools/ftcamera.py, for the turrets'
# forges): a dark pod, its lens on the game's camera lens material in a bevelled bore behind glass; on a neck over the
# housing's top, its cable into it through a small chrome junction (its glowing marker beside the lens removed,
#, the user's screenshots); the point light ahead of its lens
CAMERA_SCALE, CAMERA_NECK = 0.5, 0.025
CAMERA = (-0.10, 0.115, HOUSING_HH + ftcamera.height_under(CAMERA_SCALE, CAMERA_NECK))   # (its lens's middle)
CAMERA_TOP = CAMERA[2] + ftcamera.BODY[2] * CAMERA_SCALE
JACKET_R, JACKET_END = 0.092, 0.50  # the barrel's thick jacket out of the housing, to here
# the barrel, glass (the Rail Cannon's chrome barrel, 0.068 round, before): the Plasma Cannon's glass and coil at
# 0.6 its size, between chrome flanges
GLASS_R, GLASS_T = 0.074, 0.005     # the glass: its radius and wall
GLASS_BACK, GLASS_FRONT = 0.51, 1.158   # the glass from here to here (its ends in the flanges)
FLANGES = ((0.495, 0.545, 0.099), (1.14, 1.168, 0.092))   # its chrome flanges: from, to, radius (the back one over the jacket's
#                                     end, the claws on the front one's face)
CORE_R = 0.020                      # the coil in it: its dark core,
WIND_R, WIRE, PITCH = 0.033, 0.0045, 0.0195   # its glowing windings (ring radius, wire radius, spacing),
COIL_LO, COIL_HI = 0.585, 1.105     # from here to here
RINGS = (0.66, 0.86, 1.06)          # the brackets round it (their middles): the first the recoil mount's collar
RING2_R = 0.097                     # their outer radius
GRIP = GLASS_R - 0.003              # their inner radius: on the glass
COIL_RING, COIL_BAND, COIL_SINK = 0.013, 0.012, 0.005   # the coils: each dark ring's length, the glowing band's between them,
#                                     how far its face is sunk under theirs
PLASMA_PARTS = ("CoilBand", "Winding", "Claw")   # (the glow's parts kept only to their own detail level: the SDK's limits for it)
# the barrel's mounts (ftmount, the user of the 5 m fixed one's: "do the same for the turret and small fixed
# railgun as well"): a chrome plate riveted on the housing's front, the recoil cylinders bolted to it (three chrome cables
# over the barrel's top out of glands on it before, the user: "remove the top saggy looking pipes")
MOUNT_PLATE = (0.178, 0.162, 0.055)   # on the housing's front (its 0.19 x 0.17, corners 0.06): half width, half height, corners
FRONT_COLLAR_R = JACKET_R + 0.016     # the chrome collar round the jacket at the housing (0.026 out before: the glands clear it)
# the muzzle (ftclaws' capacitor claws round the oculus; a brake with slits before): on the front flange's
# face, reaching no further than CLAW_FRONT, the oculus spinning in the claws on its axle from their spindle., the
# user: "take the front plate off that is separating the oculus from the barrel, while keeping the 4 capacitor prongs and
# oculus in the same position relative to each other, bring them back to be more flush with the barrel": all of it 1.6 cm
# further back than on the feed plate (the 5 m fixed one's can go no further: fixed/forge_fixed_gun.py)
CLAW_BASE = FLANGES[1][1]           # the barrel's front, the claws' mount on it
CLAW_FRONT = CLAW_BASE + 0.236      # (the old brake's front)
OCULUS_SCALE = 0.5                  # the Plasma Cannon's oculus at this size (its orb 5.4 cm round)
OCULUS_Y = CLAW_BASE + ftclaws.OCULUS_OUT # its middle, along the barrel (a short spindle: + 0.126 before)
if BELL:   # (the Plasma Cannon's bell on the front flange (its foot 0.093 round, the flange 0.092), its oculus at its own size)
    OCULUS_SCALE = 1.0
    OCULUS_Y = ftoculus.centre(CLAW_BASE)
    CLAW_FRONT = CLAW_BASE + (ftoculus.BELL_TOP - ftoculus.BELL_FOOT)   # (the bell's mouth: the gun's front)
OCULUS_R = ftlitflower.R * OCULUS_SCALE
MUZZLE = round(OCULUS_Y + ftlitflower.PUPIL_TIP * OCULUS_SCALE + 0.003, 4)   # where the shots leave: just ahead of its pupil
FIELD = {}                          # (the shots' magnetic field between the claws and the oculus: ftclaws.field, for the layout)
OCULUS_KINDS = ("oculus", "oculusglow")
CLAMP_R, CLAMP_L = 0.11, 0.045      # the recoil rods' mount: a collar round the glass in the first bracket's place (radius, length)
LUG_HW, LUG_TOP, LUG_BOTTOM = 0.075, -0.076, -0.150   # the lug under it the rods run into (half width; top, under the glass; bottom)
# the recoil cylinders (the user: the barrel's mounting bracket "is clipping into the mount for the piston under
# the barrel": their flanges (6 cm, at x 0.058, z -0.118) reached 1.6 cm into the chrome collar round the jacket): lower and
# further apart, their flanges 5.2 cm, all of it at least 4 mm clear of the collar and inside the mount plate
RECOIL_X, RECOIL_Z, RECOIL_FLANGE = 0.062, -0.132, 0.026   # each cylinder's middle (x either side, z), its flange's half side
TERMINAL = ftturret.TERMINAL       # the game's small access terminal on the pedestal's front (the stand's)
VIEW = (0.32, 0.20)                 # the turret view: over the cannon, this high over its axis and this far ahead
INTACT = "Fracture_05"              # the group of the whole (unbroken) models
GLOW_SLOT = "EmissiveWhite"         # the cannon's glow (its heat bands: a model of their own, in every palette shade)
HEAD_PARTS = ("s2", "s2glow")       # (the cannon's parts: in its own space, S2_AT up in the broken models)
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]
HEAD = ["Fracture_03", "Fracture_04"]
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]   # lost, the block is wrecked: its plinth, its turret
LEVELS = [48, 16, 10, 6]            # the forge's own detail levels: round things' segments (a part is in levels <= its keep)

# the game's materials (slot names), with a colour for the icon render (the glows: the plasma's green)
COLOURS = {
    "PaintedMetalColorable": (0.46, 0.48, 0.50, 1), "PaintedMetalDarker": (0.13, 0.135, 0.14, 1),
    "Chrome": (0.78, 0.79, 0.80, 1), "Terminal": (0.05, 0.25, 0.32, 1), "ConveyorsAtlas": (0.32, 0.33, 0.34, 1),
    "EmissiveColorable": (0.03, 1.0, 0.08, 1), "EmissiveWhite": (0.03, 1.0, 0.08, 1),
    "CameraLens": (0.12, 0.25, 0.55, 1), "CameraGlass": (0.6, 0.78, 0.9, 1),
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


# ---------------------------------------------------------------------------------------------------------------- shapes
# A component: geometry (a bmesh builder), its material, the turret part it belongs to (base, s1, s2), its fracture
# piece, the last of the forge's detail levels it is in (keep), its UVs (box-mapped, or its own).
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


def level_of(segs):
    """Which of the game's terminal's levels a forge level shows (by its round things' segments)."""
    return LEVELS.index(segs) if segs in LEVELS else len(LEVELS)

# ------------------------------------------------------------------------------------------------------------- the design
def octagon_xz(hw, hh, ch):
    """An octagon across the barrel ((x, z) points: half width, half height, its corners cut), counter-clockwise."""
    return [(-hw + ch, -hh), (hw - ch, -hh), (hw, -hh + ch), (hw, hh - ch), (hw - ch, hh), (-hw + ch, hh), (-hw, hh - ch), (-hw, -hh + ch)]


def prism_y(poly, y0, y1):
    """A prism along the barrel over a convex polygon across it ((x, z) points), from y0 to y1."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x, y0, z)) for x, z in poly]
        hi = [bm.verts.new((x, y1, z)) for x, z in poly]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def carve(bm, cutters):
    """bm with cutters (closed bmeshes) cut out of it (both used up): real holes and recesses (Blender's exact boolean,
    each cutter an operand of its own), one closed surface with no faces lying on others'."""
    scene = bpy.context.scene
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("carve")
    bm.to_mesh(me)
    bm.free()
    before = len(me.polygons)
    target = bpy.data.objects.new("carve", me)
    scene.collection.objects.link(target)
    coll = bpy.data.collections.new("carvers")
    scene.collection.children.link(coll)
    tools = []
    for i, c in enumerate(cutters):
        bmesh.ops.recalc_face_normals(c, faces=c.faces[:])
        cm = bpy.data.meshes.new(f"carver{i}")
        c.to_mesh(cm)
        c.free()
        t = bpy.data.objects.new(f"carver{i}", cm)
        coll.objects.link(t)
        tools.append(t)
    mod = target.modifiers.new("carve", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.operand_type = "COLLECTION"
    mod.collection = coll
    mod.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(dg)
    em = ev.to_mesh()
    out = bmesh.new()
    out.from_mesh(em)
    ev.to_mesh_clear()
    for t in tools:
        m = t.data
        bpy.data.objects.remove(t)
        bpy.data.meshes.remove(m)
    bpy.data.collections.remove(coll)
    bpy.data.objects.remove(target)
    bpy.data.meshes.remove(me)
    if len(out.faces) <= before:
        raise SystemExit(f"forge: a cut didn't take (Blender's boolean: {before} faces before, {len(out.faces)} after)")
    return out


def carved(base, cutters, smooth_within=None):
    """A builder: base's shape (a builder) with the cutters' shapes (builders of closed shapes) cut out of it; the faces
    along the barrel within smooth_within of its axis (a bore's wall) shaded smooth."""
    def b(bm, segs):
        whole = bmesh.new()
        base(whole, segs)
        tools = []
        for cut in cutters:
            t = bmesh.new()
            cut(t, segs)
            tools.append(t)
        out = carve(whole, tools)
        me = bpy.data.meshes.new("carved")
        out.to_mesh(me)
        out.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        if smooth_within is None:
            return []
        bm.normal_update()
        return [f for f in bm.faces if abs(f.normal.y) < 0.3
                and math.hypot(f.calc_center_median().x, f.calc_center_median().z) < smooth_within]
    return b


def pipe(path, r, angle):
    """A cable swept along path (points in the cannon's space, all in the plane at angle round the barrel): a ring of
    sides round each point, its ends capped; its sides smooth."""
    def b(bm, segs):
        sides = 8 if segs >= LEVELS[0] else 5
        pts = path if segs >= LEVELS[0] else path[::2] + ([path[-1]] if (len(path) - 1) % 2 else [])   # (further off: half its points)
        side = Vector((-math.sin(angle), 0, math.cos(angle)))   # (across that plane: round the barrel)
        rings = []
        for i, p in enumerate(pts):
            t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            n = t.cross(side).normalized()
            rings.append([bm.verts.new(Vector(p) + (side * math.cos(2 * math.pi * k / sides) + n * math.sin(2 * math.pi * k / sides)) * r)
                          for k in range(sides)])
        smooth = []
        for ra, rb in zip(rings, rings[1:]):
            for k in range(sides):
                smooth.append(bm.faces.new((ra[k], ra[(k + 1) % sides], rb[(k + 1) % sides], rb[k])))
        caps = [bm.faces.new(rings[0]), bm.faces.new(rings[-1])]
        bmesh.ops.recalc_face_normals(bm, faces=smooth + caps)
        return smooth
    return b


def windings():
    """The coil's windings: where each ring is along the barrel, PITCH apart from COIL_LO to COIL_HI."""
    n = int(round((COIL_HI - COIL_LO) / PITCH)) + 1
    return [COIL_LO + k * (COIL_HI - COIL_LO) / (n - 1) for k in range(n)]


def torus_y(center, R, r, min_segs=8, sides=8, segs_scale=1.0):
    """A closed ring (a torus) round the Y axis: R its radius, r its wire's (the Plasma Cannon's coil's windings)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s_ = math.cos(a), math.sin(a)
            ring.append([bm.verts.new(Vector(center) + Vector(((R + r * math.cos(2 * math.pi * j / sides)) * c,
                                                                 r * math.sin(2 * math.pi * j / sides),
                                                                 (R + r * math.cos(2 * math.pi * j / sides)) * s_)))
                         for j in range(sides)])
        faces = []
        for i in range(n):
            ra, rb = ring[i], ring[(i + 1) % n]
            for j in range(sides):
                faces.append(bm.faces.new((ra[j], ra[(j + 1) % sides], rb[(j + 1) % sides], rb[j])))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return faces
    return b


def components(port, terminal, decals):
    cs = []
    P, D, CH = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome"
    GLOW = GLOW_SLOT              # the cannon's glow
    LIT = "EmissiveColorable"     # the base's glow (the game lights it in the light menu's colour)

    def add(name, build, material, part, piece, keep, props=None, first=0):
        cs.append(C(name, build, material, part, piece, keep, props, first))

    # the stand (the plinth with the game's conveyor port flush in its underside, the pedestal with the game's access
    # terminal and decals), the rotating plate on it and the yoke: the turrets' shared ones (ftturret), its glow strips
    # the cannon's glow
    for part in (ftturret.stand(port, terminal, decals, ("Fracture_01", "Fracture_02"))
                 + ftturret.rotator(PED_TOP, ("Fracture_02", "Fracture_03"), glow_foot=False)   # (no glowing ring on
                 # the pedestal's top, the user: round on the octagon, it "doesn't line up with the rest")
                 + ftturret.yoke(decals, GLOW, PED_TOP, "Fracture_03")):
        add(*part)

    # S2: the cannon (in its own space: its elevation axis at the origin, ahead +Y): a faceted breech housing (an
    # octagonal prism) on chrome trunnions into the arms, armour plates on its sides, the game's decals on it, the
    # turrets' riveted chrome plate on a dark cap at its back (ftrear), a chrome collar at its front, a camera on its top
    inner = ARM_X - ARM_T / 2
    for side in (-1, 1):
        h0, h1 = HOUSING_HW - 0.01, inner + 0.005
        add(f"Trunnion{side}", cyl((side * (h0 + h1) / 2, 0, 0), 0.04, h1 - h0, axis="X", segs_scale=0.5), CH, "s2", "Fracture_04", 2)
        add(f"TrunnionCollar{side}", cyl((side * (HOUSING_HW + 0.024), 0, 0), 0.075, 0.024, axis="X", segs_scale=0.5), D, "s2", "Fracture_04", 1)
    add("Housing", prism_y(octagon_xz(HOUSING_HW, HOUSING_HH, HOUSING_CH), HOUSING_BACK, HOUSING_FRONT), P, "s2", "Fracture_04", 3)
    for name, build, material, keep in ftrear.parts(REAR_R, HOUSING_BACK, P, D, CH, band=False):   # (its riveted back)
        add(name, build, material, "s2", "Fracture_04", keep)
    y0, y1 = HOUSING_BACK + 0.05, HOUSING_FRONT - 0.04
    for side in (-1, 1):
        add(f"SidePlate{side}", box((side * (HOUSING_HW + 0.006), (y0 + y1) / 2, 0), (0.012, y1 - y0, 2 * HOUSING_HH - 0.12)), D, "s2", "Fracture_04", 1)
        for j, (y, z) in enumerate(((y0 + 0.03, 0.08), (y0 + 0.03, -0.08), (y1 - 0.03, 0.08), (y1 - 0.03, -0.08))):
            add(f"SideBolt{side}{j}", cyl((side * (HOUSING_HW + 0.014), y, z), 0.011, 0.008, axis="X", segs_scale=0.0, min_segs=6), CH, "s2", "Fracture_04", 0)
    # the game's decals on its housing (the user: "remove the 5 rectangles on top of the housing" (its vent
    # grille's bars) ... "lets map some decals onto the housing of the rail cannon"): on its painted top a grid of vent
    # holes, the high-voltage warning, a barcode and chevrons pointing along the barrel; on its upper corners hazard
    # stripes and "MAINFRAME"; an info plate on each dark side plate behind the trunnion (ftturret._decal: the game's own
    # pieces, the nearest level only)
    top = HOUSING_HH
    decals_here = []
    for name, key, at, normal, right in (
            ("DecalVents", "vent_dots", (0.07, -0.25, top), (0, 0, 1), (1, 0, 0)),
            ("DecalHazard", "label_hv_hazard", (0.0, -0.12, top), (0, 0, 1), (1, 0, 0)),
            ("DecalBarcode", "label_barcode", (-0.07, -0.27, top), (0, 0, 1), (1, 0, 0)),
            ("DecalChevrons", "chevrons", (0.08, 0.04, top), (0, 0, 1), (0, 1, 0))):
        ftturret._decal(decals, decals_here, name, key, at, normal, right, "s2", "Fracture_04")
    for side in (-1, 1):
        cx, cz = side * (HOUSING_HW - HOUSING_CH / 2), HOUSING_HH - HOUSING_CH / 2   # (the upper corner's middle)
        n = (side * 0.70710678, 0, 0.70710678)
        ftturret._decal(decals, decals_here, f"DecalStripes{side}", "hazard_stripes", (cx, -0.10, cz), n, None, "s2", "Fracture_04")
        ftturret._decal(decals, decals_here, f"DecalMainframe{side}", "label_mainframe", (cx, 0.07, cz), n, None, "s2", "Fracture_04")
        ftturret._decal(decals, decals_here, f"DecalPlate{side}", "label_plate", (side * (HOUSING_HW + 0.012), -0.20, 0.0), (side, 0, 0), None,
                        "s2", "Fracture_04")
    for part in decals_here:
        add(*part)
    add("FrontCollar", tube((0, HOUSING_FRONT + 0.012, 0), FRONT_COLLAR_R, JACKET_R - 0.01, 0.03, axis="Y", inner=False), CH, "s2", "Fracture_04", 2)
    # the camera (ftcamera: the Gatling Turret's, half its size), on a neck over the housing's top
    for name, build, material, keep, first in ftcamera.parts(CAMERA, CAMERA_SCALE, neck=CAMERA_NECK):
        add(name, build, material, "s2", "Fracture_04", keep, first=first)

    # the barrel: a thick jacket out of the housing (two glowing heat bands at its front), tapering to the barrel, chrome
    # (the user: "swap the current barrel out for a chrome metal barrel"; it was dark), three dark rings
    # round it (chrome till then: on a chrome barrel they'd vanish); under it two recoil cylinders, their chrome rods into
    # a mount on the barrel: the first ring is its collar, a lug under it holding the rods' ends (the user:
    # "the mount and the barrel structs don't line up with each other": the clamp was a box 2 cm behind that ring, wider
    # than the barrel, the rods stopping a centimetre short of it)
    add("Jacket", cyl((0, (HOUSING_FRONT + JACKET_END) / 2, 0), JACKET_R, JACKET_END - HOUSING_FRONT, axis="Y"), P, "s2", "Fracture_04", 3)
    # the barrel, glass: the Plasma Cannon's at 0.6 its size, between chrome flanges (the back one over the
    # jacket's end, the front one against the muzzle brake); in it the coil: a dark core wound with glowing rings (further off
    # one glowing drum), chrome collars at its ends
    gm, gl = (GLASS_BACK + GLASS_FRONT) / 2, GLASS_FRONT - GLASS_BACK
    add("Glass", tube((0, gm, 0), GLASS_R, GLASS_R - GLASS_T, gl, axis="Y", ends=(False, False), inner=False), "WindowGlass", "s2", "Fracture_04", 3)
    for k, (y0, y1, r) in enumerate(FLANGES):
        add(f"GlassFlange{k}", tube((0, (y0 + y1) / 2, 0), r, GRIP, y1 - y0, axis="Y", inner=False, segs_scale=1.0 if k == 0 else 0.5), CH, "s2",
            "Fracture_04", 2)
    add("Core", cyl((0, (COIL_LO + COIL_HI) / 2, 0), CORE_R, COIL_HI - COIL_LO + 0.06, axis="Y", segs_scale=0.25), D, "s2", "Fracture_04", 0)
    for k, y in enumerate(windings()):
        add(f"Winding{k:02d}", torus_y((0, y, 0), WIND_R, WIRE, sides=5, segs_scale=0.32), GLOW, "s2glow", "Fracture_04", 0)
    lo, hi = windings()[0] - WIRE, windings()[-1] + WIRE
    add("CoilGlow", cyl((0, (lo + hi) / 2, 0), WIND_R + WIRE * 0.6, hi - lo, axis="Y", segs_scale=0.5), GLOW, "s2glow", "Fracture_04", 3, first=1)
    for k, y in enumerate((COIL_LO - 0.022, COIL_HI + 0.022)):
        add(f"CoilCollar{k}", tube((0, y, 0), WIND_R + 0.012, CORE_R - 0.003, 0.018, axis="Y", inner=False), CH, "s2", "Fracture_04", 0)
    # (the core and collars up close only: further off the coil's glowing drum hides them, and the cannon's next level must
    # stay under the SDK's limit)
    # (no glowing heat bands at the jacket's front, the user: "remove the two rings of light at the lowest point on the illuminated plasma [railgun] barrels")
    for k, y in enumerate(RINGS[1:], start=1):   # (the first: the mount's collar, below)
        # (accelerator coils: two dark rings round a glowing band; the Rail Cannon's one dark ring 0.035 long)
        for j, dy in enumerate((-(COIL_RING + COIL_BAND) / 2, (COIL_RING + COIL_BAND) / 2)):
            add(f"BarrelRing{k}{j}", tube((0, y + dy, 0), RING2_R, GRIP, COIL_RING, axis="Y", inner=False), D, "s2", "Fracture_04", 2)
        add(f"CoilBand{k}", tube((0, y, 0), RING2_R - COIL_SINK, GRIP, COIL_BAND + 0.002, axis="Y", inner=False), GLOW, "s2glow",
            "Fracture_04", 1)
    rz = RECOIL_Z
    lug = (RINGS[0] - (CLAMP_L - 0.006) / 2, RINGS[0] + (CLAMP_L - 0.006) / 2)   # (the lug's back and front faces)
    rod0, rod1 = HOUSING_FRONT + 0.29, lug[1] + 0.008   # (the rods: out of the cylinders' fronts, through the lug, a nut each side)
    for side in (-1, 1):
        rx = side * RECOIL_X
        add(f"RecoilCylinder{side}", cyl((rx, HOUSING_FRONT + 0.15, rz), ftmount.CYLINDER_R, 0.28, axis="Y", segs_scale=0.5), D, "s2", "Fracture_04", 2)
        add(f"RecoilRod{side}", cyl((rx, (rod0 + rod1) / 2, rz), 0.011, rod1 - rod0, axis="Y", segs_scale=0.25), CH, "s2", "Fracture_04", 0)   # (up
        # close only since the glass barrel: the cannon's next level under the SDK's limit)
    if LUG_HW < RECOIL_X + 0.011 + 0.002 or LUG_BOTTOM > rz - 0.011 - 0.006:
        raise SystemExit("forge: the recoil mount's lug doesn't hold the rods' ends")
    if math.hypot(LUG_HW, LUG_TOP) > CLAMP_R * math.cos(math.pi / LEVELS[1]) or -LUG_TOP < GLASS_R + 0.0015:
        raise SystemExit("forge: the recoil mount's lug pokes out of its collar or into the glass")
    if math.hypot(RECOIL_X - RECOIL_FLANGE, rz + RECOIL_FLANGE) < FRONT_COLLAR_R + 0.003 or \
            math.hypot(RECOIL_X, rz) - ftmount.CYLINDER_R < FRONT_COLLAR_R + 0.003 or rz - RECOIL_FLANGE < -(MOUNT_PLATE[1] - 0.003):
        raise SystemExit("forge: the recoil cylinders' flanges reach into the collar round the jacket or off the mount plate")
    add("MountCollar", tube((0, RINGS[0], 0), CLAMP_R, GRIP, CLAMP_L, axis="Y", inner=False), D, "s2", "Fracture_04", 2)
    add("MountLug", ftmount.bevelled_box((-LUG_HW, lug[0], LUG_BOTTOM), (LUG_HW, lug[1], LUG_TOP), 0.003), D, "s2", "Fracture_04", 0)
    add("MountLugPlain", box((0, RINGS[0], (LUG_TOP + LUG_BOTTOM) / 2), (2 * LUG_HW, CLAMP_L - 0.006, LUG_TOP - LUG_BOTTOM)), D, "s2", "Fracture_04", 1,
        first=1)   # (further off the plain box: the cannon's next level is at the SDK's limit)

    # the barrel's mounts (ftmount): the chrome plate riveted on the housing's front (its rivets round its edge, clear of the
    # recoil cylinders' flanges and the collar), the recoil cylinders bolted to it, their rods' seals and nuts
    def mounted(parts):
        for name, build, material, y, keep in parts:
            add(name, build, material, "s2", "Fracture_04", keep)
    reach = ftmount.RIVET[2] + 0.005   # (a rivet's washer and a gap)
    avoid = [(side * RECOIL_X - RECOIL_FLANGE, rz - RECOIL_FLANGE, side * RECOIL_X + RECOIL_FLANGE, rz + RECOIL_FLANGE, reach) for side in (-1, 1)]
    avoid.append((0.0, 0.0, FRONT_COLLAR_R + reach))
    mounted(ftmount.mount(HOUSING_FRONT, MOUNT_PLATE, ftmount.outline_spots(MOUNT_PLATE, 0.016, 20, avoid), 0.0, (), False))
    mounted(ftmount.recoil(HOUSING_FRONT, (-RECOIL_X, RECOIL_X), rz, rod0, lug, False, half=RECOIL_FLANGE))

    # the muzzle: one piece of dark gun metal (the user: "fix the muzzle of the rail cannon where it flashes
    # between grey and black, lets make the muzzle of the rail cannon one solid gun metal black texture"; it was a brake
    # of three baffles, painted straps whose faces lay on theirs (the flicker), a chrome ring and a bore), its bore and
    # gas vents cut into it, so it is still one closed surface (the user: "the rail cannon muzzle could get
    # the gas vents on the side added back, and lets hollow out the tip of the barrel so it doesn't look like 1 solid piece
    # with no exit for projectiles"): the bore open at its front (a chamfered mouth) back to the barrel's end, three vents
    # across it from side to side through the bore, inside its flat sides; further off a plain block
    # (the user: "add the plasma gun oculus inside the muzzle break at the front and lets make the muzzle look
    # more open so the sides of the oculus are visible through the slits"): a chamber in it round the Plasma Cannon's oculus
    # (oculus_objects, spinning: a model of its own), open its whole width at the front (a chamfered mouth), three tall slits
    # each side into it (the vents were 2.2 x 9 cm, into a 3.4 cm bore)
    # (the user: "redo the muzzle break so it looks like 4 angled glowing claws that look like capacitors and
    # have some space between them and the oculus; so it looks like the capacitor claws are holding the oculus in place with
    # magnetic waves while the railgun fires"): ftclaws' mount disc, the oculus's spindle and four capacitor claws round it,
    # on the glass's front flange (a feed plate between before); their glowing cores, bands and beads in the glow's
    # own model
    if BELL:   # (its lightless copy's: the Plasma Cannon's chrome bell instead, the oculus spinning in its socket)
        for name, build, material, keep, first in ftoculus.tip_parts(CLAW_BASE):
            add(name, build, material, "s2", "Fracture_04", keep, first=first)
    else:
        claws, CLAW_AT = ftclaws.parts(CLAW_BASE, OCULUS_Y, OCULUS_R, OCULUS_Y - ftlitflower.AXLE[1] * OCULUS_SCALE, CLAW_FRONT,
                                       dark=D, chrome=CH, glow=GLOW, fine=False)
        for name, build, material, keep, first in claws:
            add(name, build, material, "s2glow" if material == GLOW else "s2", "Fracture_04", keep, first=first)
        FIELD.update(ftclaws.field(CLAW_AT, OCULUS_Y, OCULUS_R, MUZZLE))

    # the game's decals (the user: "give it some decals to make it look more finely detailed"): round the jacket
    # (narrow pieces only, laid along it, clear of the cables: a serial, a high-voltage warning, a barcode, chevrons, two
    # rows of slots); on the muzzle brake (a grid of holes and chevrons on its top, hazard stripes on its upper chamfers, a
    # metal plate on each side behind the slits, four screw heads round its mouth); screw heads on the mount's collar
    for part in ftturret.housing_decals(decals, JACKET_R, [
            ("DecalJacketSerial", "label_serial", 0, 0.30), ("DecalJacketHazard", "label_hv_hazard", 180, 0.29),
            ("DecalJacketBarcode", "label_barcode", 120, 0.24), ("DecalJacketChevrons", "chevrons", 60, 0.385, (0.0, 1.0, 0.0)),
            *((f"DecalJacketSlot{side}{i}", "slot_dark", ang, y) for side, ang in (("R", -30), ("L", -150)) for i, y in enumerate((0.235, 0.33)))]):
        add(*part)
    decals_here = []
    # (no screw heads round its mouth, as the 5 m fixed one's: the user; no brake for its decals)
    for i, deg in enumerate((0, 180, 225, 315)):
        a = math.radians(deg)
        r = (GRIP + CLAMP_R) / 2
        ftturret._decal(decals, decals_here, f"DecalMountScrew{i}", "screw", (r * math.cos(a), RINGS[0] + CLAMP_L / 2, r * math.sin(a)), (0, 1, 0),
                        (1, 0, 0), "s2", "Fracture_04", 0.25)
    for part in decals_here:
        add(*part)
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
    if kind == "s2glow":   # (the bands far off: a glowing box inside the cannon's outline, unseen)
        y0, y1 = JACKET_END - 0.085, JACKET_END - 0.02
        out.append(C("OutlineBands", box((0, (y0 + y1) / 2, 0), (JACKET_R, y1 - y0, JACKET_R)), GLOW_SLOT, "s2glow", None, 9))
    if kind in ("s2", "pieces"):
        out.append(C("OutlineCannon", box((0, (CAP_BACK + CLAW_FRONT) / 2, 0), (2 * HOUSING_HW, CLAW_FRONT - CAP_BACK, 2 * HOUSING_HH)), P, "s2", None, 9))
    return out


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


S2_AT = Vector((0, 0, PIVOT))
FAR = len(LEVELS)   # (the outline: after the forge's own levels)


def oculus_objects(level, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, bare=False, glow=None):
    """The oculus (the Plasma Cannon's, its Flower of Life all round the orb: ftglobeflower, at OCULUS_SCALE)
    at one of its levels, its middle at offset: its objects, a material each (with suffix); glow: only its glowing parts
    (True) or only the others (False); bare: without a part's custom properties."""
    objs = []
    for name, material, me in ftglobeflower.meshes(level, (0.0, 0.0, 0.0), GLOW_SLOT, core=True):
        if glow is not None and (material == GLOW_SLOT) != glow:
            bpy.data.meshes.remove(me)
            continue
        me.transform(Matrix.Translation(Vector(offset)) @ Matrix.Scale(OCULUS_SCALE, 4))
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


def build_level(kind, level, cs):
    """kind: base, s1, s2, oculus (whole parts, each in its own space), fractured, deformed (the whole turret in its
    pieces); level: one of LEVELS, or FAR (the outline; the broken and damaged models' bare, in no piece; the oculus's levels
    its own, ftlitflower's)."""
    clear()
    if kind in OCULUS_KINDS:   # (its glow a model of its own)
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
        if (c.keep < level and (kind != "s2glow" or c.name.startswith(PLASMA_PARTS))) or c.first > level:   # (the heat bands'
            continue   # own model: they're at every level, plainer; the coils' and the bore's glow to their keep, as their parts)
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
    if pieces:   # (the oculus in the cannon's piece, a level plainer)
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
# (make_plasma_railgun.py). (The yoke turns with it, so the plate stays under it.)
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
        "asset": {"generator": "L.A.S.E.R forge_plasma_railgun.py", "version": "2.0"},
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
names = {"base": f"{STEM}_Base", "s1": f"{STEM}_S1", "s2": f"{STEM}_S2", "s2glow": f"{STEM}_S2Glow",
         "oculus": f"{STEM}_Oculus", "oculusglow": f"{STEM}_OculusGlow",
         "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed"}
parts_by_kind, materials, triangles, plans = {}, {}, {}, {}
top = 0.0
piece_boxes = {}
OVER = []   # (kinds over the SDK's first-level limit, unlocked: the coil's glow only)
min_elevation = max_elevation = 0
for kind, base_name in names.items():
    # every level first (its triangles), then the SDK's plan from the first: which level each LOD is
    counts = []
    for level in range(FAR + 1):
        objs = build_level(kind, level, cs)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    print(f"forge: {kind} levels' triangles {counts}")
    if counts[0] > limits[0] and kind not in OCULUS_KINDS:
        if kind != "s2glow":
            raise SystemExit(f"forge: the {kind} model has {counts[0]} triangles, over the SDK's {limits[0]}")
        OVER.append(kind) # (the coil's glow alone, its limit by its size: since the heat bands went, the bell copy's
        #                     narrower box gave it 4581 for its 4776; unlocked in its meta, as the oculus's)
    chosen = list(range(FAR + 1)) if kind in OCULUS_KINDS else [0]   # (the oculus: all its own levels, unlocked)
    for limit in limits[1:] if kind not in OCULUS_KINDS else ():
        level = chosen[-1] + 1
        while level <= FAR and counts[level] > limit:
            level += 1
        if level > FAR:
            raise SystemExit(f"forge: the {kind} model has no level under {limit} triangles for its LOD{len(chosen)} (levels: {counts}; "
                             f"the SDK's {limits})")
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
            if kind == "s2":
                pts = points_of(objs)
                min_elevation, max_elevation = reach(pts, -1, 45), reach(pts, 1, 90)
            if kind == "fractured":
                top = bounds_box(objs)[1].z
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p and o.name != "Port"]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))

# collision of the whole block: the plinth, the pedestal with the ring (to the bearing's top), the turret over it (round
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
    "view": list(VIEW), "light": [CAMERA[0], round(CAMERA[2], 4), -round(CAMERA[1] + 0.06, 4)],   # (ahead of the camera's lens: the cannon's own space)
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": cells,
    "min_elevation": min_elevation, "max_elevation": max_elevation, "collider_points": collider_points,
    "terminal": list(ftturret.terminal_middle()), # (sunk into the pedestal)
    "terminal_size": list(ftforge.TERMINAL_SIZE[:2]),
    "conveyor": [0, 0, 0.015], "port_piece": "Fracture_01", "terminal_piece": "Fracture_02",
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
    "oculus": [0.0, 0.0, -round(OCULUS_Y, 4)], "oculus_axis": [0, 0, 1],   # (the cannon's space)
    "unlocked": list(OCULUS_KINDS) + OVER,   # (over the SDK's triangle, level and material limits: unlocked in their metas)
    "claws": FIELD,   # (the claws' tips and the oculus, from where the shots leave: their magnetic field, laserfx.rail_effects)
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print("forged plasma railgun: %d components, top %.2f m, %d cells, %d collider points, tips %d to %d degrees, triangles %s, plans %s -> %s"
      % (len(cs), top, cells, collider_points, min_elevation, max_elevation, triangles, plans, OUT))
