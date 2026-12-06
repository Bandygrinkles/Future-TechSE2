# Forges the L.A.S.E.R Ion Cannon: a small turret block, about 1.8 m tall on a 2.5 m turret's footprint
# (sdkmod/LASER/Assets/IonCannon).
#
#   blender --background --factory-startup --python tools/ion/forge_ion_cannon.py -- <out folder> [--sdk <Mod SDK folder>]
#           [--preview <folder>]   (close-up renders of the emitter: its tip, its oculus, its back)
#
# Built like the game's own turrets (the 2.5 m Rocket Turret's layout: a fixed base, a part that turns about the
# vertical (S1: a turntable and its yoke) and a part that tips up and down (S2: the ion emitter)), every mesh on the
# game's own block materials (the slot names are the game's; make_ion_cannon.py assigns them). Its glow follows its light
# menu's colour and brightness while it works: the base's is the game's colourable glow (EmissiveColorable: the game
# lights it), the turning parts' (EmissiveWhite) its own colour:
#   - the base: an octagonal plinth 1.5 m across with the game's small conveyor port (the 2.5 m Rocket Turret's, from
#     the Mod SDK's copy of the game's content) sunk into the middle of its underside; an octagonal pedestal with the
# game's small access terminal on its front (no capacitor banks on the plinth's corners); a
#     bearing ring on top, a glowing ring round its foot; the game turrets' own decals on its faces (ftdecal);
#   - S1: a turntable on the bearing with a chrome bar round it; the yoke, built as the game's Gatling Turret's mount is
# (so the two don't look out of place side by side; v3: its arms shaped as the Gatling's in
#     game, angular, not boxy): a dark base plate on the turntable, two arms on a stepped base, each a pillar flaring
#     at 45 degrees into an upright no bigger than the hub on it, its top cut back at the front and back, its upright
#     edges chamfered; a chrome hub flush on each upright's top over the axle, a glowing strip down each front edge;
#   - S2: the ion emitter between the arms: a round, sleek housing (its cooling fins and the copper conduits along the
# barrel taken off; its sensor box with a chrome grab handle on top taken off later that day: "the
#     iron-sight") with a chrome plate riveted on its back and chrome panels round it (ftrear), a long barrel through four glowing
#     accelerator rings between chrome collars, and at its tip a chrome bell stepped inside as an ion thruster's nozzle,
#     the oculus spinning in its socket (where the beam leaves); pivot bosses out to the arms' inner faces, a chrome bar
#     round the housing where it tips, sunk into it, its sides in the bosses;
# - the oculus (a model of its own, which make_ion_cannon.py makes a spinning part of the emitter's): its own (ftflower): a dark orb with the Flower of Life carved into it in bright
#     metal, the old one's glowing rings and pupil (until then the Plasma Cannon's: the game's small gyroscope's sphere).
#     Its detail levels are over the Mod SDK's limits for its size (unlocked in its meta, as some of the game's are).
# Each model in as many detail levels as the Mod SDK asks for (ModelLimitsChecker: by its first level's triangles and its
# size), each the most detailed of the forge's own levels under that level's triangle limit; the last a plain outline in
# one material (the broken and damaged models' bare, in no piece).
#
# Writes:
#   IonCannon_Base*.fbx       the base, the block's own model -> IonCannon_Base_collision.gltf: the plinth to its
#                             trim's top, the pedestal, the turret as a drum round its turning axis (the yoke and the
#                             housing: a block's collision doesn't turn with it, and its turning parts have none of their
#                             own), the underside a mount face
#   IonCannon_S1*.fbx         turntable and yoke, about the turret's vertical axis
#   IonCannon_S2*.fbx         the emitter, about its elevation axis (its own origin)
#   IonCannon_Oculus*.fbx     the oculus, about its middle (its axle along the barrel)
#   IonCannon_Fractured*.fbx  the whole turret in 4 pieces (Fracture_01 the plinth with the port, 02
#                             the pedestal with the control panel, 03 the turntable and yoke, 04 the emitter) ->
#                             IonCannon_Fractured_collision.gltf (one box per piece). The game breaks the block along
#                             these pieces and builds it up through them
#   IonCannon_Deformed*.fbx   the same pieces, dented: the block damaged -> IonCannon_Deformed_collision.gltf
#   IonCannon_200.png         the build menu icon
#   tools/ion/layout.json     what make_ion_cannon.py needs (pivots, muzzle, dummies, how far the emitter tips, cells,
#                             part and material names; not among the assets: the builder would read it)
# Coordinates: Blender Z up, +Y the block's front, metres; FBX written with the axes the game reads (block space is
# (x, z, -y)). The block origin is the middle of the base's underside, as the game's 2.5 m turret's.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ftforge  # noqa: E402  (the game's small access terminal, shared by the turrets' forges)
import ftdecal  # noqa: E402  (the game's own decals: its turrets' labels, embossed parts, grilles, latches)
import ftturret # noqa: E402 (the turrets' shared stand, rotating plate and yoke: lifted from this forge)
import ftcamera  # noqa: E402  (the turrets' shared camera, the Gatling Turret's)
import ftoculus # noqa: E402 (the turrets' shared oculus and its bell: lifted from this forge)
import ftflower # noqa: E402 (its own oculus)
import ftrear  # noqa: E402  (the turrets' shared housing back: its riveted plate and chrome panels, lifted from this forge)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
PREVIEW = None
if "--preview" in argv:
    i = argv.index("--preview")
    PREVIEW = os.path.abspath(argv[i + 1])
    del argv[i:i + 2]
STEM = "IonCannon"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)

# the stand, the rotating plate and the yoke: the turrets' shared ones (ftturret: lifted from this forge so
# every turret of the mod stands on the same; their numbers named here as this forge always named them)
HALF, CHAMFER = ftturret.HALF, ftturret.CHAMFER
PLINTH_TOP, TRIM_TOP = ftturret.PLINTH_TOP, ftturret.TRIM_TOP
PED_HALF, PED_CHAMFER = ftturret.PED_HALF, ftturret.PED_CHAMFER
PED_TOP = ftturret.PED_TOP
H = ftturret.heights(PED_TOP)        # (the rotating plate on the pedestal)
BEARING_TOP, BEARING_R = H["bearing_top"], ftturret.BEARING_R
TURNTABLE_TOP, TURNTABLE_R = H["table_top"], ftturret.TURNTABLE_R
PIVOT = H["pivot"]                   # the emitter's elevation axis above the origin (1.62: its back clears the turntable
#                                      pointing straight up)
DECK, DECK_TOP = ftturret.DECK, H["deck_top"]
ARM_X, ARM_T = ftturret.ARM_X, ftturret.ARM_T
ARM_TOP, ARM_D = H["arm_top"], ftturret.ARM_D
BOSS = (0.19, 0.289, 0.085)          # the emitter's pivot bosses: from, to (|x|: to the arms' inner faces), radius
# the camera on the emitter's crown (the user: the turrets "should all be able to use the exact same... camera
# module"; ftcamera, the Gatling Turret's), behind where its sensor box was
CAMERA_SCALE, CAMERA_NECK = 0.5, 0.025
HOUSING_R, HOUSING_BACK, HOUSING_FRONT = 0.22, -0.40, 0.18   # the emitter's housing (ahead +Y of its axis)
CAMERA = (0.0, -0.06, HOUSING_R - 0.003 + ftcamera.height_under(CAMERA_SCALE, CAMERA_NECK))   # (its lens's middle, in the
#                                     emitter's own space: its foot 3 mm into the housing's crown)
NOSE = 0.26                         # its tapered front, to the barrel
BARREL_R, BARREL_END = 0.095, 1.028  # the barrel (its end under the oculus's socket's floor)
RINGS = (0.36, 0.53, 0.70, 0.87)    # the accelerator rings along it (y)
RING_R, RING_W = 0.165, 0.045
# the barrel's tip (the user: "cut the tip out of the inside of the front of the barrel; add a rotating
# oculus barrel tip ...; you can take from the design
# of the small ion thruster beam ejector to create something that looks like a rotating
# cyborg eye"): its solid chrome muzzle and its glowing lens gone; in their place a chrome bell flaring from the barrel to
# a lipped mouth, stepped down inside as the game's small ion thruster's nozzle is (Blocks/Thrusters/Ion/100), a dark
# socket under the steps; in the socket the oculus: the game's small gyroscope's sphere
# (smaller), its axle along the barrel, its trims glowing, its front window the iris; on that window a little chrome nozzle,
# as the thruster's, stepped down round a glowing pupil over the axle's end, a glowing ring on its steps, dark blades over
# the pupil's edge that show it turning. It spins while the cannon works, fast while it fires (make_ion_cannon.py,
# Game/IonCannon.cs).
# The bell, the socket and the oculus are the turrets' shared ones (ftoculus: lifted from here, so the
# Plasma Cannon's barrel can have the same), its bell's foot at TIP_FOOT along the barrel
TIP_FOOT = ftoculus.BELL_FOOT       # (0.990: the barrel's end under the socket's floor)
OCULUS_Y = ftoculus.centre(TIP_FOOT)   # its middle, along the barrel
# The Ion Cannon's own oculus (ftflower; the Plasma Cannon keeps the shared one): the orb's size, place and
# rings as they were, the Flower of Life carved into it
MUZZLE = round(OCULUS_Y + ftflower.PUPIL_TIP + 0.003, 4)   # where the beam leaves: just ahead of the pupil
OCULUS_KINDS = ("oculus", "oculusglow")
# its back (the rear cap, the riveted chrome plate on it, the chrome panels round the housing): the turrets' shared one
# (ftrear: lifted from here, so the Plasma Cannon's housing can have the same)
HEAD_BAR = (0.236, 0.022)           # the chrome bar round the housing where it tips: its radius, its bar's (v3: thicker
#                                     and sunk 6 mm into the housing, its ends in the pivot bosses: it read as see-through
#                                     standing 2 cm off it)
CORE_R = 0.56                       # the turret's collision: a drum about its axis round the yoke and the housing (the
#                                     muzzle stays outside it at every angle: the game's turrets hold fire when their
#                                     barrel's line starts inside their own grid)
TERMINAL = ftturret.TERMINAL       # the game's small access terminal on the pedestal's front (the stand's)
VIEW = (0.36, 0.20)                 # the turret view: over the emitter, this high over its axis and this far ahead
INTACT = "Fracture_05"              # the group of the whole (unbroken) models
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]
HEAD = ["Fracture_03", "Fracture_04"]
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]   # lost, the block is wrecked: its plinth, its turret
LEVELS = [48, 16, 10, 6]            # the forge's own detail levels: round things' segments (a part is in levels <= its keep)

# the game's materials (slot names), with a colour for the icon render
COLOURS = {
    "PaintedMetalColorable": (0.46, 0.48, 0.50, 1), "PaintedMetalDarker": (0.13, 0.135, 0.14, 1),
    "Chrome": (0.78, 0.79, 0.80, 1), "Terminal": (0.05, 0.25, 0.32, 1), "WindowGlass": (0.70, 0.80, 0.90, 1),
    "EmissiveColorable": (0.70, 0.92, 1.0, 1), "EmissiveWhite": (0.70, 0.92, 1.0, 1), "Copper": (0.72, 0.42, 0.22, 1),
    "ConveyorsAtlas": (0.32, 0.33, 0.34, 1), "BrushedMetal": (0.86, 0.86, 0.87, 1),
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


def disc(center, radius, axis="Y", segs_scale=1.0, min_segs=8):
    """A flat round face, facing +axis."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        vs = [bm.verts.new((radius * math.cos(2 * math.pi * k / n), radius * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
        bm.faces.new(vs)
        place(bm, vs, center, axis)
        return []
    return b


def annulus(center, r_out, r_in, segs_scale=1.0, min_segs=8):
    """A flat ring facing up (a glowing strip on a cap's rim)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        cx, cy, cz = center
        o = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / n), cy + r_out * math.sin(2 * math.pi * k / n), cz)) for k in range(n)]
        i = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / n), cy + r_in * math.sin(2 * math.pi * k / n), cz)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new([i[k], o[k], o[j], i[j]])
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


def helix(radius, z0, z1, turns, wire, per_turn=24):
    """The copper coil: a round wire wound round the vertical from z0 to z1 (its ends sunk in the caps)."""
    def b(bm, segs):
        k = max(8, round(per_turn * segs / LEVELS[0]))
        steps = max(2, round(turns * k))
        sides = 8 if segs >= LEVELS[0] else 5
        pts = [Vector((radius * math.cos(2 * math.pi * turns * i / steps), radius * math.sin(2 * math.pi * turns * i / steps),
                       z0 + (z1 - z0) * i / steps)) for i in range(steps + 1)]
        rings = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, steps)] - pts[max(i - 1, 0)]).normalized()
            out = Vector((p.x, p.y, 0)).normalized()
            side = t.cross(out).normalized()
            rings.append([bm.verts.new(p + (out * math.cos(2 * math.pi * j / sides) + side * math.sin(2 * math.pi * j / sides)) * wire)
                          for j in range(sides)])
        smooth = []
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(sides):
                jj = (j + 1) % sides
                smooth.append(bm.faces.new([r0[j], r0[jj], r1[jj], r1[j]]))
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


def decal_mesh(faces):
    """One of the game's decal pieces laid on a face (ftdecal.lay: its corners and their atlas UVs), with its own UVs."""
    def b(bm, segs):
        uv = bm.loops.layers.uv.verify()
        for poly in faces:
            f = bm.faces.new([bm.verts.new(p) for p, _ in poly])
            for l, (_, t) in zip(f.loops, poly):
                l[uv].uv = t
        return []
    b.own_uv = True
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


def torus(center, R, r, axis="Z", sides=8, segs_scale=1.0, min_segs=8):
    """A ring of round bar about an axis through center (R its radius, r its bar's), its faces smooth."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        k = sides if segs >= LEVELS[0] else min(sides, 4)
        rings = []
        for i in range(n):
            a = 2 * math.pi * i / n
            rings.append([bm.verts.new(((R + r * math.cos(2 * math.pi * j / k)) * math.cos(a), (R + r * math.cos(2 * math.pi * j / k)) * math.sin(a),
                                        r * math.sin(2 * math.pi * j / k))) for j in range(k)])
        smooth = []
        for i in range(n):
            ra, rb = rings[i], rings[(i + 1) % n]
            for j in range(k):
                # (wound to face out: round the ring, then round its bar; the other way faced in, so the game culled the
                # bar's outside and showed its inside, the chrome rings looking see-through: the user)
                smooth.append(bm.faces.new((ra[j], rb[j], rb[(j + 1) % k], ra[(j + 1) % k])))
        place(bm, [v for ring in rings for v in ring], center, axis)
        return smooth
    return b


def loft(poly0, z0, poly1, z1):
    """A solid from one convex polygon at z0 to another (as many corners, in step) at z1: a bevel, a taper."""
    def b(bm, segs):
        n = len(poly0)
        lo = [bm.verts.new((x, y, z0)) for x, y in poly0]
        hi = [bm.verts.new((x, y, z1)) for x, y in poly1]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def prism_x(poly, x0, x1):
    """A prism along X over a convex polygon in the side plane ((y, z) points), from x0 to x1."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x0, y, z)) for y, z in poly]
        hi = [bm.verts.new((x1, y, z)) for y, z in poly]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def level_of(segs):
    """Which of the game's terminal's levels a forge level shows (by its round things' segments)."""
    return LEVELS.index(segs) if segs in LEVELS else len(LEVELS)

# ------------------------------------------------------------------------------------------------------------- the design
def components(port, terminal, decals):
    cs = []
    P, D, CH, CU = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "Copper"
    GLOW = "EmissiveWhite"        # the turning parts' glow
    LIT = "EmissiveColorable"     # the base's glow (the game lights it in the light menu's colour)

    def add(name, build, material, part, piece, keep, props=None, first=0):
        cs.append(C(name, build, material, part, piece, keep, props, first))

    # the stand (the plinth with the game's conveyor port flush in its underside, the pedestal with the game's access
    # terminal and decals), the rotating plate on it and the yoke: the turrets' shared ones (ftturret: this forge's own
    # before, lifted out so every turret of the mod stands on the same)
    for part in (ftturret.stand(port, terminal, decals, ("Fracture_01", "Fracture_02"))
                 + ftturret.rotator(PED_TOP, ("Fracture_02", "Fracture_03"), glow_foot=False)   # (no glowing ring on
                 # the pedestal's top, the user: round on the octagon, it "doesn't line up with the rest")
                 + ftturret.yoke(decals, GLOW, PED_TOP, "Fracture_03")):
        add(*part)

    # S2: the emitter (in its own space: its elevation axis at the origin, ahead +Y): an axle through the arms; its
    # housing with a tapered nose and a dark back (sleek: no cooling fins round it); the barrel through
    # its accelerator rings (a glowing ring between two chrome collars each) (no copper conduits along it since then)
    # collar; the chrome muzzle round a white glowing lens, where the beam leaves
    add("Axle", cyl((0, 0, 0), 0.05, 2 * ARM_X, axis="X", segs_scale=0.25), CH, "s2", "Fracture_04", 2)
    # a chrome bar round the housing where it tips, sunk into it (v3: thicker, no gap under it to see through), its
    # sides in the pivot bosses
    add("HeadBar", torus((0, 0, 0), HEAD_BAR[0], HEAD_BAR[1], axis="Y", segs_scale=1.0), CH, "s2", "Fracture_04", 1)
    # the pivot bosses: out from the housing's sides to the arms' inner faces (v3: the arms sit flush on them, as the
    # Gatling's on its gun's; no gap with only the axle across it)
    for side in (-1, 1):
        add(f"Boss{side}", cyl((side * (BOSS[0] + BOSS[1]) / 2, 0, 0), BOSS[2], BOSS[1] - BOSS[0], axis="X", segs_scale=0.5), P, "s2", "Fracture_04", 1)
    add("Housing", cyl((0, (HOUSING_BACK + HOUSING_FRONT) / 2, 0), HOUSING_R, HOUSING_FRONT - HOUSING_BACK, axis="Y"), P, "s2", "Fracture_04", 3)
    add("Nose", cyl((0, (HOUSING_FRONT + NOSE) / 2, 0), HOUSING_R, NOSE - HOUSING_FRONT, axis="Y", radius2=BARREL_R + 0.04), D, "s2", "Fracture_04", 3)
    # its back (ftrear): the dark rear cap with bolts round its face, a chrome plate on it where its glow was
    # with a boss in its middle and domed rivets round its rim; indented chrome panels round the housing's back, a
    # painted lip at each end, a dark seam ahead of them
    for name, build, material, keep in ftrear.parts(HOUSING_R, HOUSING_BACK, P, D, CH):
        add(name, build, material, "s2", "Fracture_04", keep)
    add("HousingBand", tube((0, HOUSING_FRONT - 0.04, 0), HOUSING_R + 0.01, HOUSING_R - 0.005, 0.03, axis="Y", inner=False), CH, "s2", "Fracture_04", 1)
    # finer, cut away, as the Gatling Turret's gun mount (the nearest level only): an angular dark collar where each
    # pivot boss leaves the housing, bolts round its face, a chrome bearing race round the boss by the arm; a dark seam
    # round the housing's front (the sensor box with a chrome grab handle on its top taken off: the user's
    # "iron-sight")
    for side in (-1, 1):
        add(f"TrunnionRing{side}", tube((side * 0.208, 0, 0), 0.10, 0.084, 0.024, axis="X", inner=False, segs_scale=8 / 48), D, "s2", "Fracture_04", 0)
        for j in range(6):
            a = j * math.pi / 3
            add(f"TrunnionBolt{side}{j}", cyl((side * 0.222, 0.093 * math.cos(a), 0.093 * math.sin(a)), 0.006, 0.004, axis="X", segs_scale=0.0, min_segs=6),
                CH, "s2", "Fracture_04", 0)
        add(f"BossRace{side}", tube((side * 0.272, 0, 0), BOSS[2] + 0.007, BOSS[2] - 0.004, 0.010, axis="X", inner=False, segs_scale=0.5),
            CH, "s2", "Fracture_04", 0)
    add("Keel", box((0, 0.075, -(HOUSING_R + 0.008)), (0.06, 0.08, 0.02)), D, "s2", "Fracture_04", 0)   # (under its front)
    # the game's decals round its housing (the user: "add some decals to the ion cannon barrel housing"):
    # between its chrome band's seam and the bar where it tips, at 45 degrees off its crown and its sides (clear of the
    # camera and the pivot bosses), labels along it; ahead of the bar, chevrons pointing along the barrel
    ahead = (0.0, 1.0, 0.0)
    for part in ftturret.housing_decals(decals, HOUSING_R, [
            ("DecalSerial", "label_serial", 45, -0.096), ("DecalMainframe", "label_mainframe", 135, -0.096),
            ("DecalCaution", "label_caution", -45, -0.096), ("DecalBarcode", "label_barcode", -135, -0.096),
            ("DecalChevronsR", "chevrons", 45, 0.051, ahead), ("DecalChevronsL", "chevrons", 135, 0.051, ahead)]):
        add(*part)
    add("HousingSeam1", tube((0, 0.08, 0), HOUSING_R + 0.003, HOUSING_R - 0.004, 0.008, axis="Y", inner=False, segs_scale=0.5), D, "s2", "Fracture_04", 0)
    # the camera (ftcamera: the Gatling Turret's, half its size), on a neck on the housing's crown
    for name, build, material, keep, first in ftcamera.parts(CAMERA, CAMERA_SCALE, neck=CAMERA_NECK, far=2):   # (its stand-in from the
        # third level: the emitter's is at its limit)
        add(name, build, material, "s2", "Fracture_04", keep, first=first)
    add("Barrel", cyl((0, (NOSE + BARREL_END) / 2, 0), BARREL_R, BARREL_END - NOSE, axis="Y"), D, "s2", "Fracture_04", 3)
    for k, y in enumerate(RINGS):
        add(f"Ring{k}", tube((0, y, 0), RING_R, BARREL_R, RING_W, axis="Y", inner=False), GLOW, "s2glow", "Fracture_04", 2)   # (a model of
        # its own)
        for j, dy in enumerate((-1, 1)):
            add(f"Collar{k}{j}", tube((0, y + dy * (RING_W / 2 + 0.007), 0), RING_R + 0.012, BARREL_R, 0.014, axis="Y", inner=False),
                CH, "s2", "Fracture_04", 1)
    # the game's decals round the barrel between its rings (the user: "make the Ion cannons barrels look a bit more
    # nicely detailed with some decals"; ftturret.barrel_decals, as the fixed ones')
    edge = RING_W / 2 + 0.014   # (a ring's collars' outer faces from its middle)
    stretches = [(NOSE, RINGS[0] - edge)] + [(a + edge, b - edge) for a, b in zip(RINGS, RINGS[1:])] + [(RINGS[-1] + edge, TIP_FOOT)]
    for part in ftturret.barrel_decals(decals, BARREL_R, stretches):
        add(*part)
    # the barrel's tip: the chrome bell, the dark socket in it, its floor over the barrel's end (ftoculus; the oculus
    # spins in it: oculus_objects)
    for name, build, material, keep, first in ftoculus.tip_parts(TIP_FOOT):
        add(name, build, material, "s2", "Fracture_04", keep, first=first)
    return cs


def outline(kind):
    """The last detail level: plain shapes in one material (the plinth and pedestal, the turntable and yoke, the
    emitter), at most 32 triangles a model."""
    P = "PaintedMetalColorable"
    out = []
    ys = ftturret.outline_yoke(PED_TOP)
    if kind in ("base", "pieces"):   # (the plinth, the pedestal to the bearing's top: one box, as before)
        out.append(C("OutlinePlinth", box(*ftturret.outline_stand()[0][1:]), P, "base", None, 9))
        out.append(C("OutlinePedestal", box((0, 0, (TRIM_TOP + BEARING_TOP) / 2), (0.9, 0.9, BEARING_TOP - TRIM_TOP)), P, "base", None, 9))
    if kind == "s1":   # (the broken models' outline: the yoke alone, to stay under their limit)
        out.append(C(ys["turntable"][0], box(*ys["turntable"][1:]), P, "s1", None, 9))
    if kind in ("s1", "pieces"):
        out.append(C(ys["yoke"][0], box(*ys["yoke"][1:]), P, "s1", None, 9))   # (the arms)
    if kind == "s2glow":   # (far off the rings as before: inside the emitter's outline, unseen)
        out.append(C("OutlineRings", box((0, (RINGS[0] + RINGS[-1]) / 2, 0), (2 * RING_R - 0.02, RINGS[-1] - RINGS[0], 2 * RING_R - 0.02)),
                     GLOW_SLOT, "s2glow", None, 9))
    if kind in ("s2", "pieces"):
        out.append(C("OutlineEmitter", box((0, (HOUSING_BACK + MUZZLE) / 2, 0), (0.40, MUZZLE - HOUSING_BACK, 0.40)), P, "s2", None, 9))
    return out


def oculus_objects(level, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, bare=False, glow=None):
    """The oculus (ftflower) at one of its levels, its middle at offset: its objects, a material each (with suffix); glow:
    only its glowing parts (True) or only the others (False); bare: without a part's custom properties."""
    objs = []
    for name, material, me in ftflower.meshes(level, offset):
        if glow is not None and (material == GLOW_SLOT) != glow:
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


GLOW_SLOT = "EmissiveWhite"         # the turning parts' glow (each part in it: a model of its own, in every palette shade)
S2_AT = Vector((0, 0, PIVOT))
HEAD_PARTS = ("s2", "s2glow")   # (the emitter's parts: in its own space, S2_AT up in the broken models)
FAR = len(LEVELS)   # (the outline: after the forge's own levels)


def build_level(kind, level, cs):
    """kind: base, s1, s2, oculus (whole parts, each in its own space), fractured, deformed (the whole turret in its
    pieces); level: one of LEVELS, or FAR (the outline; the broken and damaged models' bare, in no piece; the oculus's
    levels its own, ftflower's)."""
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
        if (c.keep < level and kind != "s2glow") or c.first > level:   # (the rings' own model: at every level, plainer)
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
    if pieces:   # (the oculus in the emitter's piece, at its level)
        objs += oculus_objects(min(level + 1, FAR), offset=S2_AT + Vector((0, OCULUS_Y, 0)), suffix="_Subpart", group="Fracture_04",
                               props={"Type": "Subpart"})   # (a level plainer: its first is as much as the rest together)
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


# --------------------------------------------------------------------------------------------- how far the emitter tips
# It tips about its axis over the turntable and the yoke's feet: how far down (to 45 degrees at most) and up (to 90) it
# goes before any of it would come within 3 cm of them: the turret's limits (make_ion_cannon.py). (The yoke turns
# with it, so the feet stay at its sides.)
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
        "asset": {"generator": "Future Tech forge_ion_cannon.py", "version": "2.0"},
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
            if kind == "s2":   # (how far the emitter tips: its points and the oculus's)
                head_pts = points_of(objs)
            if kind == "oculus":
                pts = head_pts + [(v.co.x, v.co.y + OCULUS_Y, v.co.z) for o in objs for v in o.data.vertices]
                min_elevation, max_elevation = reach(pts, -1, 45), reach(pts, 1, 90)
            if kind == "fractured":
                top = bounds_box(objs)[1].z
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p and o.name != "Port"]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))

# collision of the whole block: the plinth (to its trim's top), the pedestal (to the bearing's top), the
# turret over it as a drum about its turning axis round the yoke and the housing (not the barrel: the game's turret
# targeting holds fire when its barrel's line starts inside its own grid; turning parts have no collision of their
# own), the underside as a mount face. Three shapes, 48 points: the Mod SDK's limit for a base model of this size
# (1.5 m: the turret's parts aren't in it)
TURRET_TOP = PIVOT + HOUSING_R + 0.06
shapes = []
for name, pts in (("Plinth", prism_points(octagon(HALF, CHAMFER), 0.0, TRIM_TOP)),
                  ("Pedestal", prism_points(octagon(PED_HALF, PED_CHAMFER), TRIM_TOP, BEARING_TOP)),
                  ("Turret", prism_points(ring_poly(CORE_R), BEARING_TOP, TURRET_TOP))):
    p, t = hull(pts)
    shapes.append((name, p, t))
quad = [(-HALF + 0.05, -HALF + 0.05, 0.0), (HALF - 0.05, -HALF + 0.05, 0.0), (HALF - 0.05, HALF - 0.05, 0.0), (-HALF + 0.05, HALF - 0.05, 0.0)]
shapes.append(("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2]))
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
collider_points = sum(len(p) for n, p, t in shapes if n != "Mountpoints_Collider")
if collider_points > 48:
    raise SystemExit(f"forge: {collider_points} collider points, over the SDK's 48 for a base model of this size")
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
EXTENT = HALF   # (the grid looked at: the plinth's square; the turret's drum is inside it)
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
        polys.append(ring_poly(CORE_R))
    n = int(round(2 * EXTENT / GRID))
    for ix in range(n):
        for iy in range(n):
            x0, y0 = -EXTENT + ix * GRID, -EXTENT + iy * GRID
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
    cam_data.ortho_scale = 2.9
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 0.22, 0.86))
    cam.location = target + Vector((6.4, 5.6, 3.6))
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


def render_preview():
    """Close-ups of the emitter in EEVEE (its nearest level, the oculus in it): its tip from ahead and from the side, the
    oculus alone, its back. Nothing of the mod's: to look at a change before it goes in game."""
    clear()
    for c in cs:
        if c.part in ("s2", "s2glow") and c.first == 0:
            realise(c, LEVELS[0])
    oculus_objects(0, offset=Vector((0, OCULUS_Y, 0)), bare=True)
    for m in bpy.data.materials:
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        if b is None:
            continue
        name = m.name.split(".")[0].replace("_Subpart", "")
        col = COLOURS.get(name, (0.5, 0.5, 0.52, 1))
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = {"Chrome": 1.0, "BrushedMetal": 1.0, "PaintedMetalDarker": 0.5}.get(name, 0.3)
        b.inputs["Roughness"].default_value = {"Chrome": 0.12, "BrushedMetal": 0.27, "PaintedMetalDarker": 0.4}.get(name, 0.5)
        if name.startswith("Emissive"):
            b.inputs["Emission Color"].default_value = (0.25, 0.65, 1.0, 1)
            b.inputs["Emission Strength"].default_value = 6.0
    scene = bpy.context.scene
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.clip_start = 0.01
    for name, rot, energy in (("Key", (50, 10, 140), 4.0), ("Fill", (60, -10, -40), 1.6), ("Rim", (-30, 0, 90), 2.0)):
        sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sun.data.energy = energy
        sun.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.color = (0.16, 0.17, 0.19)
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = scene.render.resolution_y = 800
    os.makedirs(PREVIEW, exist_ok=True)
    tip = Vector((0, OCULUS_Y + 0.03, 0))
    for name, frm, tgt, ortho in (("tip_front", (0.25, 1.0, 0.3), tip, 0.42), ("tip_ahead", (0.0, 1.0, 0.0), tip, 0.40),
                                  ("tip_side", (1.0, 0.15, 0.25), tip, 0.42), ("oculus", (0.35, 1.0, 0.45), tip + Vector((0, 0.06, 0)), 0.26),
                                  ("back", (0.3, -1.0, 0.35), Vector((0, HOUSING_BACK - 0.04, 0)), 0.55),
                                  ("emitter", (1.2, 0.9, 0.8), Vector((0, 0.4, 0)), 1.9)):
        cam.data.ortho_scale = ortho
        cam.location = tgt + Vector(frm).normalized() * 6
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW, f"ion_{name}.png")
        bpy.ops.render.render(write_still=True)


if PREVIEW:
    render_preview()

layout = {
    "half": HALF, "bottom": 0.0, "pivot": PIVOT, "azimuth": BEARING_TOP, "muzzle": MUZZLE, "top": round(top, 3),
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": cells, "view": list(VIEW),
    "light": [0.0, 0.0, -round((RINGS[0] + RINGS[-1]) / 2, 4)],   # (the accelerator rings' middle: the emitter's own space)
    "oculus": [0.0, 0.0, -round(OCULUS_Y, 4)], "oculus_axis": [0, 0, 1],   # (the emitter's space)
    "unlocked": list(OCULUS_KINDS),   # (over the SDK's triangle, level and material limits: unlocked in their metas)
    "min_elevation": min_elevation, "max_elevation": max_elevation, "collider_points": collider_points,
    "terminal": list(ftturret.terminal_middle()), # (sunk into the pedestal)
    "terminal_size": list(ftforge.TERMINAL_SIZE[:2]),
    "conveyor": [0, 0, 0.015], "port_piece": "Fracture_01", "terminal_piece": "Fracture_02",
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print("forged ion cannon: %d components, top %.2f m, %d cells, %d collider points, tips %d to %d degrees, triangles %s, plans %s -> %s"
      % (len(cs), top, cells, collider_points, min_elevation, max_elevation, triangles, plans, OUT))
