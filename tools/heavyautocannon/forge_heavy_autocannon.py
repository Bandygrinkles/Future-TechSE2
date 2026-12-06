# Forges the L.A.S.E.R Heavy Photon Autocannon: a turret 3.5 m wide and 1.5 m tall after the LAV 6's (sdkmod/LASER/Assets/
# HeavyAutocannon)., the user: "there is a free to use 3D model of an LAV... examine the turret of the LAV model and
# do a smaller 3.5m autocannon turret using the LAV turret"; it fires the Photon Autocannon's blue orbs, bigger. Its shape is
# the Canadian Army's 1:100 print model's turret (Crown Copyright, for reference only: nothing of it is in the mod), 1.25 times
# its size: measured, then made here.
#
#   blender --background --factory-startup --python tools/heavyautocannon/forge_heavy_autocannon.py -- <out folder> [--sdk <Mod SDK>]
#
# Built as the mod's other turrets (the game's 2.5 m Rocket Turret's layout: a fixed base, a part turning about the vertical
# (S1) and one tipping up and down (S2)), every mesh on the game's own block materials but the blue glow (PlasmaGlow, the
# make script's photon blue):
#   - the base: an octagonal plinth 3.5 m across with the game's large conveyor port flush in its underside (the 5 m Rocket
#     Launcher's) and the game's access terminal sunk into its front, a dark trim with chrome bolts and a glowing line, a
#     sloped deck with recessed panels, the dark turret ring;
#   - S1, the housing: a chrome race on the ring; the LAV's low faceted turret, its sides sloping in above a glowing crease,
#     its front corners cut back into cheeks, a bustle behind; the gun's slot in its front; dark armour panels and chrome
# bolts; a raised plate on its roof; the game's decals (the LAV's stowage basket round its bustle gone, the user);
#   - S2, the gun, about its elevation axis just behind the front: chrome trunnions, a mantlet drum turning in the slot, the
#     LAV's long cradle under the barrel (glowing lines along its sides), a tapered jacket with dark panels; the barrel (since
#, the user: "a cross between the ion cannon barrel and the plasma cannon barrel, with the glass housing and
#     glowing coil inside the ion cannon barrel housing"): the Ion Cannon's dark barrel and accelerator rings opened into a
#     cage (a dark sleeve, five ring stations, four longerons with a chrome rail each) round the Plasma Cannon's glass tube,
#     a glowing coil in each bay between the stations; at its tip the Plasma Cannon's bell and oculus (ftoculus,
#     ftlitflower) K times as big, the oculus spinning (a child of S2) while it fires. The turrets' camera (ftcamera) stands
#     on the housing's roof.
# Each model in as many detail levels as the Mod SDK asks for, the last a plain outline.
#
# Writes:
#   HeavyAutocannon_Base*.fbx        the base -> HeavyAutocannon_Base_collision.gltf: the plinth, the deck and ring, the
#                                    housing as a round shape about its turning axis to 1.45 m (the block's cells: 3.5 x
#                                    1.5 x 3.5 m), the underside a mount face (the barrel stays out of it)
#   HeavyAutocannon_S1*, _S1Glow*    the housing and its glow (a still child of it, drawn in the block's paint)
#   HeavyAutocannon_S2*, _S2Glow*    the gun (its own space: its elevation axis at the origin, ahead +Y) and its glow
#   HeavyAutocannon_Oculus*, _OculusGlow* the oculus (its own levels, K times the Plasma Cannon's) and its glow
#   HeavyAutocannon_Fractured*, _Deformed*   the whole turret in 4 pieces (01 the plinth, port and terminal; 02 the trim,
#                                    deck and ring; 03 the housing; 04 the gun) -> their collisions
#   HeavyAutocannon_200.png          the build menu icon
#   tools/heavyautocannon/layout.json   what make_heavy_autocannon.py needs
# Coordinates: Blender Z up, +Y the block's front, metres; FBX written with the axes the game reads (block space is
# (x, z, -y)). The block origin is the middle of the base's underside.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import occupancy  # noqa: E402  (its guns' sweep claimed)
import ftforge  # noqa: E402  (the game's small access terminal)
import ftdecal  # noqa: E402  (the game's own decals)
import ftturret  # noqa: E402  (the turrets' shared shapes and decal placing)
import ftcamera  # noqa: E402  (the turrets' shared camera, the Gatling Turret's)
import ftoculus  # noqa: E402  (the turrets' shared oculus's bell)
import ftlitflower  # noqa: E402  (the Plasma Cannon's oculus)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
STEM = "HeavyAutocannon"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)

# ---- the base (block space)
HALF, CHAMFER = 1.75, 0.55           # the plinth: an octagon 3.5 m across, its corners cut this far
PLINTH_TOP, TRIM_TOP, DECK_TOP = 0.34, 0.38, 0.48
DECK_HALF = (1.65, 1.60) # the deck's octagon at its foot and its top (its sides sloped; its foot 1.70 before:
#                                      the trim's bolts were half under it, the user: "the rivets being partially covered")
RING = (1.46, 1.24, DECK_TOP, 0.54)  # the turret ring (the base's dark race): outer, inner radius, from, to
TERMINAL_AT = (0.80, 0.17)           # the game's access terminal in the plinth's front: x, its middle's height
# ---- the housing (S1, block space): the LAV 6's turret 1.25 times its size (1.35 across) (its body 1.9 m wide, 0.5 m tall, a bustle and
# basket behind to 1.7 m from its ring's middle; its sides sloping in 0.15-0.2 m from foot to roof)
RACE = (1.40, 1.30, 0.54, 0.58)      # its chrome race on the ring: outer, inner radius, from, to
HULL_Z = (0.58, 0.70, 1.20)          # the hull: its foot, its widest (a glowing crease), its roof
SLOT_X = 0.36                        # the gun's slot in its front (|x|): the mantlet drum turns in it
WALL_Y = 0.41                        # the slot's back wall
CHIN_TOP = 0.62                      # the slot's floor
TOP = 1.45                           # the block's top: the housing's collision reaches here (6 cells)
HEAD_R = 1.73                        # the head's collision's reach from its turning axis (the basket's, kept with it gone: the
#                                      block's cells and mass as they were)
# the hull at its widest (counter-clockwise, its right side first; the LAV's: straight sides, the front corners cut back into
# cheeks, a bustle narrowing behind; every corner within HEAD_R of the turning axis): its foot and roof are it moved in
WIDEST = [(1.28, -0.72), (1.28, -0.02), (1.18, 0.22), (0.76, 1.08), (-0.76, 1.08), (-1.18, 0.22), (-1.28, -0.02), (-1.28, -0.72),
          (-1.00, -1.22), (-0.62, -1.48), (0.62, -1.48), (1.00, -1.22)]
IN_FOOT, IN_ROOF = 0.05, 0.22        # how far its foot and its roof are moved in from it
FRONT_EDGE = 3                       # (its edge between the cheeks' fronts: the slot cut through it)
# ---- the gun (S2, its own space: its elevation axis at the origin, ahead +Y, up +Z)
PIVOT, Y_T = 0.94, 0.70              # its elevation axis in block space: height, how far ahead of the turning axis
DRUM_R, DRUM_X = 0.26, 0.32          # the mantlet drum round the axis: radius, half width
CRADLE = (0.15, 0.20, 1.30, -0.30, -0.05)   # the LAV's cradle under the barrel: half width, from, to (y), bottom, top (z)
JACKET = (0.20, 0.86, 0.138, 0.128)  # the barrel's jacket: from, to (y), its radius there and at its front (an octagon)
MOUTH = 3.05                         # the bell's mouth: the gun's tip
K = 0.80                             # the bell and the oculus: the Plasma Cannon's this many times as big
# the barrel, from the jacket to the bell: the Ion Cannon's (a dark barrel through glowing accelerator rings between chrome
# collars) opened into a cage round the Plasma Cannon's (a glass tube, chrome rails along it, a glowing coil on a dark core)
NOSE = (0.885, 1.00)                 # the Ion Cannon's dark nose: from the jacket's chrome band, tapering to the sleeve
SLEEVE = (0.118, 1.235)              # the dark sleeve the glass stands in (over the cradle's nose): its radius, its front
GLASS_R, GLASS_T = 0.092, 0.005      # the glass tube: its radius, its wall
STATIONS = tuple(round(1.30 + k * 0.3875, 4) for k in range(5))   # the accelerator rings' stations along it (y)
HUB = (0.118, 0.090)                 # a station's dark hub round the glass: radius, length
ACCEL = (0.138, 0.034)               # its glowing ring: radius, length
ACOLLAR = (0.146, 0.012)             # the chrome collars either side of the ring
LUG = (0.132, 0.160, 0.030)          # the dark clamp lugs over a station's ring, on the longerons: from, to (radius), width
SPARS = (45, 135, 225, 315)          # the longerons' places round the barrel (degrees; 0: +x, 90: the crown)
LONGERON = (0.094, 0.108, 8)         # a longeron: from, to (radius), half its arc (degrees)
RAIL = (0.110, 0.0065)               # the chrome rail on it (the Plasma Cannon's): how far out, its radius
CORE_R = 0.026                       # the dark core in the glass
COIL_R, COIL_SWELL, WIRE, PITCH = 0.037, 0.013, 0.0065, 0.0245   # a bay's glowing coil: its rings' radius at its ends, how much
#                                      wider at its middle, the wire's radius, the rings' spacing
COIL_COLLAR = (0.064, 0.024)         # the chrome collars round the core at a coil's ends: radius, length
BARREL_R = SLEEVE[0]                 # (the outline's)
BELL_FOOT_Y = MOUTH - K * (ftoculus.BELL_TOP - ftoculus.BELL_FOOT)
OCULUS_Y = BELL_FOOT_Y + K * (ftoculus.CENTRE - ftoculus.BELL_FOOT)
MUZZLE = round(OCULUS_Y + K * ftlitflower.PUPIL_TIP + 0.003 * K, 4)   # where the orbs leave
BORE = round(K * 0.164, 4)           # the bell's mouth round (laserfx.ION_BORE times K: the muzzle effect's size)
CAMERA_SCALE, CAMERA_NECK = 0.75, 0.03
CAMERA_X, CAMERA_Y = -0.25, WALL_Y - 0.05   # its lens's middle (block space, on the housing's roof): across, ahead. Since
# (the user: "move the camera model up on top of the turret head keeping the
#                                      position it has, just move it backwards and up"): on the roof behind the gun's slot, where
#                                      it had stood beside the jacket on a bracket off the cradle (it floated there)
CAMERA_FOOT, CAMERA_JUNCTION = ftcamera.footprint(CAMERA_SCALE)
CAMERA_BASE = HULL_Z[2] + 0.012      # its dark pad's top, on the roof
CAMERA = (CAMERA_X, CAMERA_Y, CAMERA_BASE + ftcamera.height_under(CAMERA_SCALE, CAMERA_NECK))
if Y_T - (DRUM_R + 0.012) < WALL_Y + 0.01:
    raise SystemExit("forge: the mantlet drum's rims would sink into the slot's back wall")
VIEW = (0.44, 0.10)                  # the turret view: this high over the elevation axis and this far ahead
OCULUS_KINDS = ("oculus", "oculusglow")
INTACT = "Fracture_05"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]
LEVELS = [48, 16, 10, 6]            # the forge's own detail levels: round things' segments (a part is in levels <= its keep)
GLOW = "PlasmaGlow"                 # (its glow's slot; the make script puts the photon blue, in the block's paint, on it)
P, D, CH = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome"
HULL = [ftturret.grown(WIDEST, -IN_FOOT), WIDEST, ftturret.grown(WIDEST, -IN_ROOF)]
if max(math.hypot(*p) for p in WIDEST) > HEAD_R:
    raise SystemExit("forge: the hull would reach out of the block")

COLOURS = {
    P: (0.46, 0.48, 0.50, 1), D: (0.13, 0.135, 0.14, 1), CH: (0.78, 0.79, 0.80, 1), "Terminal": (0.05, 0.25, 0.32, 1),
    "WindowGlass": (0.70, 0.85, 0.90, 0.22), "ConveyorsAtlas": (0.32, 0.33, 0.34, 1), GLOW: (0.25, 0.5, 1.0, 1),
    "BrushedMetal": (0.5, 0.5, 0.52, 1),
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
    def __init__(self, name, build, material, part, piece, keep, props=None, first=0, xf=None):
        self.name, self.build, self.material, self.part, self.piece, self.keep = name, build, material, part, piece, keep
        self.props = props or {}
        self.first = first   # (the first of the forge's levels it is in)
        self.xf = xf         # (a transform for it: the bell made at the turret's size, scaled up)


# --------------------------------------------------------------------------------------------------------------- shapes
def box(center, size):
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def cbox(lo, hi):
    return box(tuple((a + b) / 2 for a, b in zip(lo, hi)), tuple(b - a for a, b in zip(lo, hi)))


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
        vs = set(geom["verts"])
        return [f for f in bm.faces if len(f.verts) == 4 and all(v in vs for v in f.verts)]
    return b


def tube(center, r_out, r_in, depth, axis="Z", segs_scale=1.0, min_segs=8, ends=(True, True), inner=True):
    """A hollow cylinder along an axis: outer wall, inner wall (left out where never seen), the rings at its ends."""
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


def torus_y(center, R, r, min_segs=8, sides=8, segs_scale=1.0):
    """A ring of round wire round the barrel (+Y) about center, the Plasma Cannon's coil's (sides: its wire's up close,
    fewer further off)."""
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


def hexagon_bolt(center, r, h, normal):
    """A chrome hex bolt head: a six-sided prism r across its corners, h tall, standing on a face along normal."""
    def b(bm, segs):
        n = 6
        lo = [bm.verts.new((r * math.cos(2 * math.pi * k / n + math.pi / 6), r * math.sin(2 * math.pi * k / n + math.pi / 6), 0.0)) for k in range(n)]
        hi = [bm.verts.new((v.co.x, v.co.y, h)) for v in lo]
        bm.faces.new(list(reversed(lo)))
        bm.faces.new(hi)
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new([lo[k], lo[j], hi[j], hi[k]])
        q = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized())
        vs = lo + hi
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=q.to_matrix(), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def loft3(polys, zs):
    """A solid through convex polygons (as many corners, in step) at heights zs: a hull with a crease."""
    def b(bm, segs):
        rings = [[bm.verts.new((x, y, z)) for x, y in p] for p, z in zip(polys, zs)]
        n = len(polys[0])
        faces = [bm.faces.new(rings[0]), bm.faces.new(rings[-1])]
        for a, c in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                faces.append(bm.faces.new([a[i], a[j], c[j], c[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def octagon(half, chamfer):
    h, c = half, chamfer
    return [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]


def prism_z(poly, z0, z1):
    """A prism up the Z axis over a convex polygon ((x, y) points), from z0 to z1."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x, y, z0)) for x, y in poly]
        hi = [bm.verts.new((x, y, z1)) for x, y in poly]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def loft_y(poly0, y0, poly1, y1):
    """A solid along Y from one convex polygon across it ((x, z)) at y0 to another (in step) at y1."""
    def b(bm, segs):
        n = len(poly0)
        lo = [bm.verts.new((x, y0, z)) for x, z in poly0]
        hi = [bm.verts.new((x, y1, z)) for x, z in poly1]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def chamfered_rect(hw, hh, c):
    """A rectangle (x, z) with its corners cut c."""
    return [(hw - c, -hh), (hw, -hh + c), (hw, hh - c), (hw - c, hh), (-hw + c, hh), (-hw, hh - c), (-hw, -hh + c), (-hw + c, -hh)]


def edge_bar(a, b_, z, size, out_dir=None, lift=0.0):
    """A thin bar along the edge a-b (x, y points) at height z: size (across, tall); pushed out along out_dir."""
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    d = b_ - a
    length = d.length
    ang = math.atan2(d.y, d.x)
    mid = (a + b_) / 2
    if out_dir is not None:
        mid += Vector((out_dir[0], out_dir[1], 0)).normalized() * lift

    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector((length, size[0], size[1])), verts=vs)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(ang, 3, "Z"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector((mid.x, mid.y, z)), verts=vs)
        return []
    return b


def carve(bm, cutters):
    """bm with cutters (closed bmeshes) cut out of it (both used up): Blender's exact boolean."""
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


def carved(base, cutters):
    """A builder: base's shape with the cutters' shapes cut out of it."""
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
        return []
    return b


def joined(builds):
    def b(bm, segs):
        out = []
        for f in builds:
            out += f(bm, segs) or []
        return out
    return b


def level_of(segs):
    return LEVELS.index(segs) if segs in LEVELS else len(LEVELS)


# ------------------------------------------------------------------------------------------------- the game's large port
def load_port(sdk):
    """The game's 5 m Rocket Launcher's large underside conveyor port (the 5 m fixed guns' way), its face moved to the
    middle of our underside: {"levels": mesh data (its LOD0 nearest, its LOD2 after), "outline": seen from below, "top"}."""
    if not sdk:
        raise SystemExit("forge: the Mod SDK wasn't found (the game's conveyor port is read from it): pass --sdk <folder>")
    folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", "Blocks", "RocketLauncher", "500", "Models", "NonFractured")
    got = []
    for f in ("RocketLauncher500.fbx", "RocketLauncher500_LOD2.fbx"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, f))
        bpy.context.view_layer.update()
        d = {"verts": [], "faces": [], "uvs": [], "smooth": []}
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            slots = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name.startswith("ConveyorsAtlas")]
            if not slots:
                continue
            me, m = o.data, o.matrix_world
            uv = me.uv_layers[0]
            flip = m.to_3x3().determinant() < 0
            world = [m @ v.co for v in me.vertices]
            for p in me.polygons:
                if p.material_index not in slots:
                    continue
                pts = [world[v] for v in p.vertices]
                if not all(q.z < -1.0 for q in pts):   # (the back port's faces: not ours)
                    continue
                base = len(d["verts"])
                d["verts"] += [tuple(q) for q in pts]
                idx, t = list(range(base, base + len(pts))), [tuple(uv.data[li].uv) for li in p.loop_indices]
                if flip:
                    idx.reverse(); t.reverse()
                d["faces"].append(idx); d["uvs"].append(t); d["smooth"].append(p.use_smooth)
        if not d["verts"]:
            raise SystemExit(f"forge: no underside conveyor port in {f}")
        got.append(d)
    lo = [min(v[i] for d in got for v in d["verts"]) for i in range(3)]
    hi = [max(v[i] for d in got for v in d["verts"]) for i in range(3)]
    if not (-1.27 < lo[2] < -1.23 and hi[2] < -0.9 and hi[0] - lo[0] < 1.5 and hi[1] - lo[1] < 1.5):
        raise SystemExit(f"forge: the game's large underside port isn't as it was ({lo} .. {hi})")
    shift = Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))   # (its face on our underside, in its middle)
    for d in got:
        d["verts"] = [tuple(Vector(v) + shift) for v in d["verts"]]
    pts = [(v[0], v[1]) for d in got for v in d["verts"]]
    print(f"forge: the game's large port: {hi[0] - lo[0]:.3f} x {hi[1] - lo[1]:.3f}, {hi[2] - lo[2]:.3f} deep")
    return {"levels": got, "outline": ftturret.convex_hull_2d(pts), "top": hi[2] - lo[2]}


def mesh_data(levels):
    """A mesh given as data: the first level up close, the second below that."""
    def b(bm, segs):
        d = levels[0] if segs >= LEVELS[0] else levels[1]
        vs = [bm.verts.new(co) for co in d["verts"]]
        uv = bm.loops.layers.uv.verify()
        smooth = []
        for idx, t, sm in zip(d["faces"], d["uvs"], d["smooth"]):
            try:
                f = bm.faces.new([vs[i] for i in idx])
            except ValueError:
                continue
            for l, c in zip(f.loops, t):
                l[uv].uv = c
            if sm:
                smooth.append(f)
        return smooth
    b.own_uv = True
    return b


# ------------------------------------------------------------------------------------------------------------- the design
def base_parts(port, terminal, decals):
    """The block's own model (block space): the plinth (the port in its underside, the terminal in its front), the trim, the
    deck, the ring."""
    cs = []
    oct_ = octagon(HALF, CHAMFER)
    tw, th, td = ftforge.TERMINAL_SIZE
    tx, tz = TERMINAL_AT
    if port["top"] + 0.03 > PLINTH_TOP:
        raise SystemExit(f"forge: the game's large port ({port['top']:.3f} m deep) wouldn't fit in the plinth ({PLINTH_TOP} m)")
    if tz + th / 2 + 0.01 > PLINTH_TOP or tz - th / 2 < 0.01:
        raise SystemExit("forge: the terminal wouldn't fit in the plinth's front")
    pocket_port = prism_z(ftturret.grown(port["outline"], 0.0008), -0.05, port["top"] + 0.002)
    pocket_term = cbox((tx - tw / 2 - 0.004, HALF - td - 0.002, tz - th / 2 - 0.004), (tx + tw / 2 + 0.004, HALF + 0.05, tz + th / 2 + 0.004))
    cs.append(C("Plinth", carved(prism_z(oct_, 0.0, PLINTH_TOP), [pocket_port, pocket_term]), P, "base", "Fracture_01", 2))
    cs.append(C("PlinthPlain", prism_z(oct_, 0.001, PLINTH_TOP), P, "base", "Fracture_01", 3, first=3))
    cs.append(C("Port", mesh_data(port["levels"]), "ConveyorsAtlas", "base", "Fracture_01", 3, props={"SECTION": "ConveyorBottom01"}))
    for name, levels in sorted(terminal.items()):   # (the game's terminal, its case level with the plinth's face)
        cs.append(C(f"Terminal{name}", ftforge.mesh_levels(ftforge.placed(levels, (tx, HALF - td, tz)), level_of), name,
                    "base", "Fracture_01", 2, props={"SECTION": ftforge.TERMINAL_SECTION}))
    # the trim: dark, chrome bolts on it, an edge along each side (no glow, the user: "remove the light strips around the head and base")
    trim = octagon(HALF - 0.025, CHAMFER - 0.01)
    cs.append(C("Trim", prism_z(trim, PLINTH_TOP, TRIM_TOP), D, "base", "Fracture_02", 3))
    mid = (PLINTH_TOP + TRIM_TOP) / 2
    for k in range(8):
        a, b_ = trim[k], trim[(k + 1) % 8]
        out = Vector(((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2)).normalized()
        cs.append(C(f"TrimEdge{k}", edge_bar(a, b_, mid, (0.012, 0.014), out, 0.004), D, "base", "Fracture_02", 1))
        for t in (0.2, 0.5, 0.8):
            p = Vector(a).lerp(Vector(b_), t) - out.to_2d() * 0.04
            cs.append(C(f"TrimBolt{k}_{int(t * 100)}", hexagon_bolt((p.x, p.y, TRIM_TOP), 0.022, 0.012, (0, 0, 1)), CH, "base", "Fracture_02", 0))
    # the deck: sloped, an armour plate on each side (dark before, the user: "turn them into the regular paintable
    # armor texture like the rest of the turret has, add some extra decals if it makes sense"), one of the game's decals on it
    lo_, hi_ = octagon(DECK_HALF[0], CHAMFER - 0.02), octagon(DECK_HALF[1], CHAMFER - 0.05)
    cs.append(C("Deck", loft3([lo_, hi_], [TRIM_TOP, DECK_TOP]), P, "base", "Fracture_02", 3))
    deck_decals = []
    for k in range(8):
        a0, b0, a1, b1 = Vector(lo_[k]), Vector(lo_[(k + 1) % 8]), Vector(hi_[k]), Vector(hi_[(k + 1) % 8])
        quad = [a0.lerp(b0, 0.22), a0.lerp(b0, 0.78), a1.lerp(b1, 0.78), a1.lerp(b1, 0.22)]
        cs.append(C(f"DeckPanel{k}", slanted_panel(quad, [TRIM_TOP, TRIM_TOP, DECK_TOP, DECK_TOP], 0.25, PLATE_PROUD), P, "base", "Fracture_02", 1))
        pts = [Vector((q.x, q.y, z)) for q, z in zip(quad, (TRIM_TOP, TRIM_TOP, DECK_TOP, DECK_TOP))]
        mid = sum(pts, Vector()) / 4
        nrm = (pts[1] - pts[0]).cross(pts[3] - pts[0]).normalized()
        nrm = -nrm if nrm.dot(Vector((mid.x, mid.y, 0))) < 0 else nrm
        key = fitting(decals, DECK_DECALS[k % len(DECK_DECALS)], (0.75 * (pts[1] - pts[0]).length - 0.03, 0.75 * (pts[3] - pts[0]).length - 0.012))
        if key:
            ftturret._decal(decals, deck_decals, f"DecalDeck{k}", key, tuple(mid + nrm * (PLATE_PROUD + 0.0008)), tuple(nrm), None, "base", "Fracture_02")
    # the turret ring: dark, chrome bolts round its top outside the head's race
    cs.append(C("Ring", tube((0, 0, (RING[2] + RING[3]) / 2), RING[0], RING[1], RING[3] - RING[2], segs_scale=1.0, inner=False), D, "base", "Fracture_02", 3))
    for k in range(20):
        a = 2 * math.pi * (k + 0.5) / 20
        r = (RACE[0] + RING[0]) / 2
        cs.append(C(f"RingBolt{k}", hexagon_bolt((r * math.cos(a), r * math.sin(a), RING[3]), 0.016, 0.010, (0, 0, 1)), CH, "base", "Fracture_02", 0))
    # the game's decals on the plinth's faces (its front beside the terminal, its sides, its back)
    here = []
    here += deck_decals
    ftturret._decal(decals, here, "DecalFrontSerial", "label_serial", (tx + 0.24, HALF + 0.0005, tz), (0, 1, 0), None, "base", "Fracture_01")
    ftturret._decal(decals, here, "DecalFrontPlate", "label_plate", (tx - 0.24, HALF + 0.0005, tz), (0, 1, 0), None, "base", "Fracture_01")
    ftturret._decal(decals, here, "DecalFrontHazard", "label_hv_hazard", (-0.70, HALF + 0.0005, tz), (0, 1, 0), None, "base", "Fracture_01")
    for s in (-1, 1):
        ftturret._decal(decals, here, f"DecalSideA2{s}", "label_a2", (s * (HALF + 0.0005), 0.45, tz), (s, 0, 0), None, "base", "Fracture_01")
        ftturret._decal(decals, here, f"DecalSideBarcode{s}", "label_barcode", (s * (HALF + 0.0005), -0.45, tz), (s, 0, 0), None, "base", "Fracture_01")
    ftturret._decal(decals, here, "DecalBackMainframe", "label_mainframe", (0.0, -HALF - 0.0005, tz), (0, -1, 0), None, "base", "Fracture_01")
    for name, build, material, part, piece, keep, props, first in here:
        cs.append(C(name, build, material, part, piece, keep, props, first))
    return cs


def panel3(corners, normal, depth):
    """A thin panel on a face through four corner points (3D), standing depth proud of it along normal, its back 1 cm in."""
    n = Vector(normal).normalized()

    def b(bm, segs):
        lo = [bm.verts.new(Vector(p) - n * 0.01) for p in corners]
        hi = [bm.verts.new(Vector(p) + n * depth) for p in corners]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(4):
            j = (i + 1) % 4
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def slanted_panel(quad, zs, inset, depth):
    """A thin dark panel on a sloped face: the quad's corners (x, y) at heights zs, shrunk inset of the way to its middle
    across, standing depth proud of it."""
    pts = [Vector((q.x, q.y, z)) for q, z in zip(quad, zs)]
    centre = sum(pts, Vector()) / 4
    n = (pts[1] - pts[0]).cross(pts[3] - pts[0]).normalized()
    if n.dot(Vector((centre.x, centre.y, 0))) < 0:
        n = -n
    shrunk = [centre + (p - centre) * (1 - inset) for p in pts]

    def b(bm, segs):
        lo = [bm.verts.new(p - n * 0.01) for p in shrunk]
        hi = [bm.verts.new(p + n * depth) for p in shrunk]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(4):
            j = (i + 1) % 4
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def out_of(a, b_):
    """The outward normal (x, y) of the edge a-b of a counter-clockwise polygon."""
    d = Vector((b_[0] - a[0], b_[1] - a[1]))
    return Vector((d.y, -d.x)).normalized()


def face_at(k, t, h):
    """A point on the hull's upper face over its widest edge k (k to k+1), t along it, h of the way up to the roof, and the
    face's outward normal there."""
    n = len(WIDEST)
    a, b_ = Vector(HULL[1][k]), Vector(HULL[1][(k + 1) % n])
    ra, rb = Vector(HULL[2][k]), Vector(HULL[2][(k + 1) % n])
    lo3, hi3 = Vector((*a.lerp(b_, t), HULL_Z[1])), Vector((*ra.lerp(rb, t), HULL_Z[2]))
    p = lo3.lerp(hi3, h)
    nrm = (hi3 - lo3).cross(Vector((*(b_ - a), 0))).normalized()
    if nrm.dot(Vector((p.x, p.y, 0))) < 0:
        nrm = -nrm
    return p, nrm


def solid(points):
    """A convex solid through these corners (3D): their hull, its flat faces whole."""
    def b(bm, segs):
        vs = [bm.verts.new(p) for p in points]
        bmesh.ops.convex_hull(bm, input=vs)
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bmesh.ops.dissolve_limit(bm, angle_limit=0.001, verts=bm.verts[:], edges=bm.edges[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return []
    return b


def rod(a, b_, r, segs_scale=0.15, min_segs=5):
    """A round bar from a to b (3D points)."""
    a, b_ = Vector(a), Vector(b_)

    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        d = b_ - a
        geom = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r, radius2=r, depth=d.length)
        vs = geom["verts"]
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=d.normalized().to_track_quat("Z", "Y").to_matrix(), verts=vs)
        bmesh.ops.translate(bm, vec=(a + b_) / 2, verts=vs)
        vset = set(vs)
        return [f for f in bm.faces if len(f.verts) == 4 and all(v in vset for v in f.verts)]
    return b


def hull_inset(z):
    """How far in from the widest the hull's side is at height z (its foot and roof moved in, straight between)."""
    if z <= HULL_Z[1]:
        return IN_FOOT * (HULL_Z[1] - z) / (HULL_Z[1] - HULL_Z[0])
    return IN_ROOF * (z - HULL_Z[1]) / (HULL_Z[2] - HULL_Z[1])


# the raised plate on the roof (the LAV's): its foot the roof ROOF_PLATE[0] in from its edge, from back to front (behind the
# slot, clear of the gunner's sight as the gun tips), its top bevelled in all round, on a dark spacer
ROOF_PLATE = (0.10, (-1.16, 0.10), 0.11, 0.07)   # inset, (y from, to), bevel, height
SPACER = 0.025


def roof_region(inset, y0, y1):
    """The roof moved in by inset, cut to y0..y1."""
    poly = ftturret.grown(HULL[2], -inset)
    poly = clip(poly, lambda x, y: y - y0)
    return clip(poly, lambda x, y: y1 - y)


def plate_top():
    return HULL_Z[2] + SPACER + ROOF_PLATE[3]


def roof_plate(z):
    """The roof's raised plate: its flanks bevelled, on a dark spacer; a dark seam across its top, chrome bolts round it."""
    inset, (y0, y1), bevel, h = ROOF_PLATE
    foot = roof_region(inset, y0, y1)
    top = roof_region(inset + bevel, y0 + bevel, y1 - bevel)
    zb, zt = z + SPACER, plate_top()
    out = [C("RoofPlate", solid([(x, y, zb) for x, y in foot] + [(x, y, zt) for x, y in top]), P, "s1", "Fracture_03", 3),
           C("RoofPlateSpacer", prism_z(foot, z - 0.004, zb + 0.002), D, "s1", "Fracture_03", 2)]
    ty0, ty1 = y0 + bevel, y1 - bevel
    ym = (ty0 + ty1) / 2
    xs = [x for x, y in top]
    hw = min(max(xs), -min(xs))
    out.append(C("RoofPlateSeam", cbox((-hw + 0.03, ym - 0.01, zt - 0.003), (hw - 0.03, ym + 0.01, zt + 0.003)), D, "s1", "Fracture_03", 1))
    for k, (x, y) in enumerate((x, y) for y in (ty0 + 0.06, ty1 - 0.06) for x in (-0.5 * hw, 0.0, 0.5 * hw)):
        out.append(C(f"RoofPlateBolt{k}", hexagon_bolt((x, y, zt - 0.002), 0.02, 0.012, (0, 0, 1)), CH, "s1", "Fracture_03", 0))
    return out


PLATE_PROUD = 0.010                  # the armour plates on the hull's faces and the deck's: how far they stand out
# the game's decals on the hull's plates: for each face (WIDEST's edge) the places along it and what's tried there, first that
# fits (0, 6: the sides; 2, 4: the cheeks; 7 to 11: the bustle, 9 its back)
PLATE_DECALS = {0: [(0.3, ("label_hv_hazard",)), (0.7, ("label_serial",))], 6: [(0.7, ("label_hv_hazard",)), (0.3, ("label_serial",))],
                2: [(0.5, ("label_a2", "label_plate"))], 4: [(0.5, ("label_a2", "label_plate"))],
                7: [(0.5, ("vent_dots", "grille", "label_barcode"))], 11: [(0.5, ("vent_dots", "grille", "label_barcode"))],
                8: [(0.5, ("label_remote", "label_barcode"))], 10: [(0.5, ("label_hv_supply", "label_barcode"))],
                9: [(0.28, ("label_mainframe",)), (0.72, ("label_barcode", "label_serial"))]}
# on the deck's plates, in turn round it
DECK_DECALS = (("hazard_stripes", "strip_marked", "bar_dark"), ("strip_marked", "slot", "bar_dark"))


def fitting(decals, keys, room):
    """The first of these decals that fits in room (across, up), or None."""
    for key in keys:
        w, h = ftdecal.get(decals, key)["size"]
        if w <= room[0] and h <= room[1]:
            return key
    print(f"forge: none of {keys} fits in {room[0]:.3f} x {room[1]:.3f}")
    return None


def s1_parts(decals):
    """The housing (block space): the race, the hull and its slot, its crease, panels and bolts, the roof plate,
    its glow (s1glow)."""
    cs = []
    cs.append(C("Race", tube((0, 0, (RACE[2] + RACE[3]) / 2), RACE[0], RACE[1], RACE[3] - RACE[2], inner=False), CH, "s1", "Fracture_03", 3))
    slot = cbox((-SLOT_X, WALL_Y, CHIN_TOP), (SLOT_X, 3.0, 3.0))
    cs.append(C("Hull", carved(loft3(HULL, HULL_Z), [slot]), P, "s1", "Fracture_03", 3))
    front = WIDEST[FRONT_EDGE][1] - hull_inset(CHIN_TOP) - 0.004
    cs.append(C("SlotFloor", cbox((-SLOT_X + 0.002, WALL_Y, CHIN_TOP - 0.004), (SLOT_X - 0.002, front, CHIN_TOP + 0.004)), D, "s1", "Fracture_03", 1))
    # the glowing crease round its widest (either side of the slot in front); bolts along its upper faces over it; an
    # armour plate on each long face (its sides, its cheeks, its bustle; dark before: the deck's words), a screw decal
    # in each of its corners
    n = len(WIDEST)
    plates, plate_decals = {}, []
    for k in range(n):
        a, b_ = WIDEST[k], WIDEST[(k + 1) % n]
        if k == FRONT_EDGE:
            for s, (x0, x1) in ((1, (a[0], SLOT_X + 0.01)), (-1, (-SLOT_X - 0.01, b_[0]))):
                cs.append(C(f"CreaseFront{s}", edge_bar((x0, a[1]), (x1, a[1]), HULL_Z[1], (0.018, 0.022), out_of(a, b_), 0.005),
                            P, "s1", "Fracture_03", 2))
            continue
        cs.append(C(f"Crease{k}", edge_bar(a, b_, HULL_Z[1], (0.018, 0.022), out_of(a, b_), 0.005), P, "s1", "Fracture_03", 2)) # (no glow, the user: "remove the light strips around the head and base")
        length = (Vector(b_) - Vector(a)).length
        if length < 0.4:
            continue
        m = max(2, int(length / 0.36))
        for i in range(m):
            p, nrm = face_at(k, (i + 0.5) / m, 0.12)
            cs.append(C(f"HullBolt{k}_{i}", hexagon_bolt(tuple(p - nrm * 0.002), 0.02, 0.011, tuple(nrm)), CH, "s1", "Fracture_03", 0))
        corners = [face_at(k, t, h)[0] for t, h in ((0.10, 0.28), (0.90, 0.28), (0.90, 0.85), (0.10, 0.85))]
        cs.append(C(f"HullPanel{k}", panel3(corners, face_at(k, 0.5, 0.5)[1], PLATE_PROUD), P, "s1", "Fracture_03", 1))
        plates[k] = (min((corners[1] - corners[0]).length, (corners[2] - corners[3]).length), (corners[3] - corners[0]).length)
        dt, dh = 0.045 / length, 0.045 / (face_at(k, 0.5, 1.0)[0] - face_at(k, 0.5, 0.0)[0]).length
        for i, (t, h) in enumerate(((0.10 + dt, 0.28 + dh), (0.90 - dt, 0.28 + dh), (0.90 - dt, 0.85 - dh), (0.10 + dt, 0.85 - dh))):
            p, nrm = face_at(k, t, h)
            ftturret._decal(decals, plate_decals, f"DecalPlateScrew{k}_{i}", "screw", tuple(p + nrm * (PLATE_PROUD + 0.0008)), tuple(nrm), None, "s1", "Fracture_03")
    z = HULL_Z[2]
    cs += roof_plate(z)
    # the gunner's sight: the turrets' camera on the roof's left behind the gun's slot (the LAV's sight is on its roof), on a
    # dark pad; it turns with the housing
    fx0, fx1, fy0, fy1 = CAMERA_FOOT
    back = min(CAMERA_Y + fy0, CAMERA_Y + CAMERA_JUNCTION[1] - CAMERA_JUNCTION[2]) - 0.01
    if back < ROOF_PLATE[1][1] + 0.01 or CAMERA_Y + fy1 + 0.01 > WALL_Y or abs(CAMERA_X) + 0.09 * CAMERA_SCALE > 0.8:
        raise SystemExit("forge: the camera wouldn't stand on the roof between its plate and the gun's slot")
    for name, build, material, keep, first in ftcamera.parts(CAMERA, CAMERA_SCALE, neck=CAMERA_NECK):
        cs.append(C(name, build, material, "s1", "Fracture_03", keep, first=first))
    cs.append(C("CameraPad", cbox((CAMERA_X + fx0 - 0.012, back, z - 0.004), (CAMERA_X + fx1 + 0.012, CAMERA_Y + fy1 + 0.006, CAMERA_BASE)),
                D, "s1", "Fracture_03", 2))
    # the game's decals on its plates (PLATE_DECALS: its sides, cheeks and bustle; each where it fits), and on the roof plate
    here = plate_decals
    for k, spots in PLATE_DECALS.items():
        wide, tall = plates[k]
        for t, keys in spots:
            key = fitting(decals, keys, (wide * (0.8 if len(spots) == 1 else 0.42) - 0.02, tall - 0.11))
            if key:
                p, nrm = face_at(k, t, 0.565)
                ftturret._decal(decals, here, f"DecalPlate{k}_{int(t * 100)}", key, tuple(p + nrm * (PLATE_PROUD + 0.0008)), tuple(nrm), None, "s1", "Fracture_03")
    ftturret._decal(decals, here, "DecalRoofCaution", "label_caution", (0.0, -0.75, plate_top() + 0.0008), (0, 0, 1), (1, 0, 0), "s1",
                    "Fracture_03")
    for name, build, material, part, piece, keep, props, first in here:
        cs.append(C(name, build, material, part, piece, keep, props, first))
    return cs


def oct_xz(r, z=0.0):
    """A regular octagon across the barrel (x, z), flat on top, r to its faces."""
    k = r / math.cos(math.pi / 8)
    return [(k * math.cos(math.pi / 8 + i * math.pi / 4), z + k * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]


def spoke(angle):
    """Round the barrel at angle degrees (0: +x, 90: the crown): the way out and the way round."""
    a = math.radians(angle)
    return Vector((math.cos(a), 0.0, math.sin(a))), Vector((-math.sin(a), 0.0, math.cos(a)))


def arc_bar(y0, y1, r0, r1, angle, half, n=2):
    """A bar along the barrel from y0 to y1, its section a piece of a ring: from r0 to r1 out, half degrees either side of
    angle."""
    def b(bm, segs):
        def ring(y, r):
            return [bm.verts.new((r * math.cos(a), y, r * math.sin(a)))
                    for a in (math.radians(angle - half + 2 * half * i / n) for i in range(n + 1))]
        ia, oa, ib, ob = ring(y0, r0), ring(y0, r1), ring(y1, r0), ring(y1, r1)
        faces = [bm.faces.new([ia[0], oa[0], ob[0], ib[0]]), bm.faces.new([oa[n], ia[n], ib[n], ob[n]])]
        for i in range(n):
            faces += [bm.faces.new([oa[i], oa[i + 1], ob[i + 1], ob[i]]), bm.faces.new([ia[i + 1], ia[i], ib[i], ib[i + 1]]),
                      bm.faces.new([ia[i], ia[i + 1], oa[i + 1], oa[i]]), bm.faces.new([ib[i + 1], ib[i], ob[i], ob[i + 1]])]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def radial_block(y, length, r0, r1, width, angle, chamfer=0.0):
    """A block standing out of the barrel at angle: length along it about y, from r0 to r1 out, width across, its outer
    corners cut chamfer."""
    out, side = spoke(angle)
    c, w = chamfer, width / 2
    section = [(-w, r0), (w, r0), (w, r1 - c), (w - c, r1), (-w + c, r1), (-w, r1 - c)] if c > 0 else [(-w, r0), (w, r0), (w, r1), (-w, r1)]

    def b(bm, segs):
        lo = [bm.verts.new(side * t + out * r + Vector((0, y - length / 2, 0))) for t, r in section]
        hi = [bm.verts.new(side * t + out * r + Vector((0, y + length / 2, 0))) for t, r in section]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(len(section)):
            j = (i + 1) % len(section)
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def jacket_r(y):
    """The jacket's radius (to its faces) at y."""
    j0, j1, r0, r1 = JACKET
    return r0 + (r1 - r0) * (y - j0) / (j1 - j0)


def jacket_panel(angle, y0, y1, share, depth):
    """A thin panel on the jacket's face at angle (one of the octagon's), from y0 to y1, share of the face's width."""
    out, side = spoke(angle)
    corners = [out * jacket_r(y) + side * (t * share * jacket_r(y) * math.tan(math.pi / 8)) + Vector((0, y, 0))
               for y, t in ((y0, -1), (y1, -1), (y1, 1), (y0, 1))]
    return panel3(corners, out, depth)


def bays():
    """The barrel's bays, between each two stations' hubs: (from, to) along it."""
    h = HUB[1] / 2
    return [(a + h, b_ - h) for a, b_ in zip(STATIONS, STATIONS[1:])]


def windings(y0, y1):
    """A bay's coil: (y, radius) of each glowing ring, about PITCH apart between its collars, swelling at its middle."""
    lo, hi = y0 + COIL_COLLAR[1] + 0.022, y1 - COIL_COLLAR[1] - 0.022
    n = int(round((hi - lo) / PITCH)) + 1
    return [(lo + (hi - lo) * i / (n - 1), COIL_R + COIL_SWELL * math.sin(math.pi * i / (n - 1))) for i in range(n)]


def s2_parts(decals):
    """The gun (its own space): trunnions, the mantlet drum, the cradle under the barrel, the jacket, the barrel (its sleeve,
    its stations and cage round the glass; s2glow: its rings and coils), the bell."""
    cs = []
    cs.append(C("Trunnion", cyl((0, 0, 0), 0.055, 2 * (SLOT_X + 0.04), axis="X", segs_scale=0.5), CH, "s2", "Fracture_04", 2))
    cs.append(C("Drum", cyl((0, 0, 0), DRUM_R, 2 * DRUM_X, axis="X", segs_scale=1.0), P, "s2", "Fracture_04", 3))
    for s in (-1, 1):   # (the drum's end rims, proud of its ends, and hubs)
        cs.append(C(f"DrumRim{s}", tube((s * (DRUM_X - 0.012), 0, 0), DRUM_R + 0.01, DRUM_R - 0.045, 0.032, axis="X", segs_scale=1.0, inner=False),
                    D, "s2", "Fracture_04", 2))
        cs.append(C(f"DrumHub{s}", cyl((s * (DRUM_X + 0.008), 0, 0), 0.11, 0.03, axis="X", segs_scale=0.5), CH, "s2", "Fracture_04", 2))
    # the cradle under the barrel (the LAV's long box), its nose sloping down; a dark panel down each side with a glowing line
    hw, y0, y1, zb, zt = CRADLE
    nose = 0.24

    def section(z0, z1, c):
        return [(hw - c, z0), (hw, z0 + c), (hw, z1 - c), (hw - c, z1), (-hw + c, z1), (-hw, z1 - c), (-hw, z0 + c), (-hw + c, z0)]
    body = section(zb, zt, 0.03)
    cs.append(C("Cradle", loft_y(body, y0, body, y1 - nose), P, "s2", "Fracture_04", 3))
    cs.append(C("CradleNose", loft_y(body, y1 - nose, section(zb, zb + 0.4 * (zt - zb), 0.02), y1), P, "s2", "Fracture_04", 3))
    for s in (-1, 1):
        ya, yb = y0 + 0.16, y1 - nose - 0.06
        za, zc = zb + 0.05, zt - 0.05
        corners = [(s * hw, ya, za), (s * hw, yb, za), (s * hw, yb, zc), (s * hw, ya, zc)]
        cs.append(C(f"CradlePanel{s}", panel3(corners, (s, 0, 0), 0.005), D, "s2", "Fracture_04", 1))
        zm = (za + zc) / 2
        cs.append(C(f"CradleGlow{s}", cbox((s * hw - 0.004 if s > 0 else -hw - 0.009, ya + 0.04, zm - 0.007),
                                           (s * hw + 0.009 if s > 0 else -hw + 0.004, yb - 0.04, zm + 0.007)), GLOW, "s2glow", "Fracture_04", 2))
        for k, (y, zz) in enumerate(((ya + 0.03, za + 0.025), (yb - 0.03, za + 0.025), (ya + 0.03, zc - 0.025), (yb - 0.03, zc - 0.025))):
            cs.append(C(f"CradleBolt{s}_{k}", hexagon_bolt((s * (hw + 0.004), y, zz), 0.014, 0.008, (s, 0, 0)), CH, "s2", "Fracture_04", 0))
    # the jacket round the barrel's back (a tapered octagon): a dark panel on each face clear of the cradle, bolts at its
    # corners, a glowing line down its crown's
    j0, j1, r0, r1 = JACKET
    cs.append(C("Jacket", loft_y(oct_xz(r0), j0, oct_xz(r1), j1), P, "s2", "Fracture_04", 3))
    pa, pb = 0.42, 0.80
    for angle in (0, 45, 90, 135, 180):
        out, side = spoke(angle)
        cs.append(C(f"JacketPanel{angle}", jacket_panel(angle, pa, pb, 0.66, 0.004), D, "s2", "Fracture_04", 1))
        if angle == 90:
            cs.append(C("JacketGlow", jacket_panel(angle, pa + 0.05, pb - 0.05, 0.10, 0.008), GLOW, "s2glow", "Fracture_04", 2))
            continue
        for k, (y, t) in enumerate(((pa + 0.03, -1), (pb - 0.03, -1), (pa + 0.03, 1), (pb - 0.03, 1))):
            at = out * (jacket_r(y) + 0.003) + side * (t * 0.40 * jacket_r(y) * math.tan(math.pi / 8)) + Vector((0, y, 0))
            cs.append(C(f"JacketBolt{angle}_{k}", hexagon_bolt(at, 0.008, 0.005, out), CH, "s2", "Fracture_04", 0))
    # the Ion Cannon's front: a chrome band round the jacket's end, a dark nose tapering to the sleeve
    cs.append(C("JacketBand", tube((0, (j1 + NOSE[0]) / 2, 0), r1 / math.cos(math.pi / 8) + 0.005, 0.10, NOSE[0] - j1, axis="Y", segs_scale=0.67, inner=False),
                CH, "s2", "Fracture_04", 1))
    sr, s1 = SLEEVE
    cs.append(C("Nose", cyl((0, (NOSE[0] + NOSE[1]) / 2, 0), r1 + 0.008, NOSE[1] - NOSE[0], axis="Y", radius2=sr, segs_scale=0.67), D, "s2", "Fracture_04", 3))
    # the sleeve (the Ion Cannon's dark barrel, over the cradle's nose): a chrome band round its back, glowing slits along
    # its crown and its sides, the game's decals between them; a chrome flange at its front, where the glass leaves it
    cs.append(C("Sleeve", cyl((0, (NOSE[1] + s1) / 2, 0), sr, s1 - NOSE[1], axis="Y", segs_scale=0.67), D, "s2", "Fracture_04", 3))
    cs.append(C("SleeveBand", tube((0, NOSE[1] + 0.016, 0), sr + 0.004, sr - 0.004, 0.012, axis="Y", segs_scale=0.67, inner=False), CH, "s2", "Fracture_04", 1))
    for angle in (0, 90, 180):
        cs.append(C(f"SleeveSlitBed{angle}", radial_block((NOSE[1] + s1) / 2 + 0.012, 0.150, sr - 0.01, sr + 0.004, 0.030, angle, 0.003), CH, "s2", "Fracture_04", 1))
        cs.append(C(f"SleeveSlit{angle}", radial_block((NOSE[1] + s1) / 2 + 0.012, 0.120, sr - 0.01, sr + 0.006, 0.010, angle), GLOW, "s2glow", "Fracture_04", 2))
    kit = tuple(k for k in ftturret.BARREL_KIT if k[0] in (40, 140))
    for name, build, material, part, piece, keep, props, first in ftturret.barrel_decals(decals, sr, [(NOSE[1] + 0.03, s1 - 0.005)], kit=kit):
        cs.append(C(name, build, material, part, piece, keep, props, first))
    cs.append(C("SleeveFlange", tube((0, s1 + 0.010, 0), sr + 0.008, GLASS_R - 0.003, 0.020, axis="Y", segs_scale=0.67, inner=False), CH, "s2", "Fracture_04", 1))
    # the glass (the Plasma Cannon's), from the sleeve to the bell's foot; in it a dark core
    g0, g1 = s1 - 0.01, BELL_FOOT_Y + 0.004
    cs.append(C("Glass", tube((0, (g0 + g1) / 2, 0), GLASS_R, GLASS_R - GLASS_T, g1 - g0, axis="Y", segs_scale=0.67, ends=(False, False), inner=False),
                "WindowGlass", "s2", "Fracture_04", 3))
    cs.append(C("Core", cyl((0, (g0 + g1) / 2, 0), CORE_R, g1 - g0, axis="Y", segs_scale=0.25, min_segs=8), D, "s2", "Fracture_04", 2))
    # the stations (the Ion Cannon's accelerator rings): a dark hub round the glass, on it a glowing ring between two chrome
    # collars; over them, on each longeron, a dark clamp lug with a chrome bolt
    hr, hl = HUB
    for k, y in enumerate(STATIONS):
        cs.append(C(f"Hub{k}", tube((0, y, 0), hr, GLASS_R - 0.002, hl, axis="Y", segs_scale=0.67, inner=False), D, "s2", "Fracture_04", 2))
        cs.append(C(f"Accel{k}", tube((0, y, 0), ACCEL[0], hr - 0.004, ACCEL[1], axis="Y", segs_scale=0.67, inner=False), GLOW, "s2glow", "Fracture_04", 2))
        cs.append(C(f"AccelFar{k}", cyl((0, y, 0), ACCEL[0], ACCEL[1], axis="Y"), GLOW, "s2glow", "Fracture_04", 3, first=3))   # (furthest: a disc)
        for j, dy in enumerate((-1, 1)):
            cs.append(C(f"AccelCollar{k}{j}", tube((0, y + dy * (ACCEL[1] + ACOLLAR[1]) / 2, 0), ACOLLAR[0], hr - 0.004, ACOLLAR[1], axis="Y", segs_scale=0.67, inner=False),
                        CH, "s2", "Fracture_04", 1))
        for angle in SPARS:
            cs.append(C(f"Lug{k}_{angle}", radial_block(y, ACCEL[1] + 2 * ACOLLAR[1] + 0.006, LUG[0], LUG[1], LUG[2], angle, 0.007), D, "s2", "Fracture_04", 1))
            cs.append(C(f"LugBolt{k}_{angle}", hexagon_bolt(spoke(angle)[0] * LUG[1] + Vector((0, y, 0)), 0.008, 0.005, spoke(angle)[0]), CH, "s2", "Fracture_04", 0))
    # the cage: four dark longerons from the sleeve through the hubs to the last one (the Ion Cannon's barrel, cut open over
    # the glass), a chrome rail on each (the Plasma Cannon's)
    c0, c1 = s1 + 0.015, STATIONS[-1] + hl / 2 - 0.004
    for angle in SPARS:
        out = spoke(angle)[0]
        cs.append(C(f"Longeron{angle}", arc_bar(c0, c1, LONGERON[0], LONGERON[1], angle, LONGERON[2]), D, "s2", "Fracture_04", 2))
        cs.append(C(f"Rail{angle}", cyl(out * RAIL[0] + Vector((0, (c0 + c1) / 2, 0)), RAIL[1], c1 - c0, axis="Y", segs_scale=0.0, min_segs=6), CH, "s2", "Fracture_04", 1))
    # in each bay, round the core: chrome collars at its ends, between them a coil of glowing rings swelling at its middle
    # (closed loops; further off two glowing cones a coil, furthest one drum)
    for k, (y0, y1) in enumerate(bays()):
        for j, y in enumerate((y0 + COIL_COLLAR[1] / 2 + 0.004, y1 - COIL_COLLAR[1] / 2 - 0.004)):
            cs.append(C(f"CoilCollar{k}{j}", tube((0, y, 0), COIL_COLLAR[0], CORE_R - 0.004, COIL_COLLAR[1], axis="Y", segs_scale=0.34, min_segs=8, inner=False),
                        CH, "s2", "Fracture_04", 1))
        rings = windings(y0, y1)
        for i, (y, r) in enumerate(rings):
            cs.append(C(f"Winding{k}_{i:02d}", torus_y((0, y, 0), r, WIRE, sides=5, segs_scale=0.30), GLOW, "s2glow", "Fracture_04", 0))
        (ya, ra), (yb, rb), ym, rm = rings[0], rings[-1], (y0 + y1) / 2, COIL_R + COIL_SWELL
        cs.append(C(f"CoilGlow{k}a", cyl((0, (ya + ym) / 2, 0), ra + WIRE * 0.6, ym - ya + WIRE, axis="Y", radius2=rm + WIRE * 0.6, segs_scale=0.5), GLOW, "s2glow", "Fracture_04", 2, first=1))
        cs.append(C(f"CoilGlow{k}b", cyl((0, (ym + yb) / 2, 0), rm + WIRE * 0.6, yb - ym + WIRE, axis="Y", radius2=rb + WIRE * 0.6, segs_scale=0.5), GLOW, "s2glow", "Fracture_04", 2, first=1))
    cs.append(C("CoilFar", cyl((0, (STATIONS[0] + STATIONS[-1]) / 2, 0), COIL_R + COIL_SWELL / 2, STATIONS[-1] - STATIONS[0], axis="Y"), GLOW, "s2glow", "Fracture_04",
                3, first=3))   # (furthest: one glowing drum through the stations)
    # a chrome flange at the glass's front (the Plasma Cannon's): the bell's foot stands in it
    f0 = STATIONS[-1] + hl / 2
    cs.append(C("FrontFlange", tube((0, (f0 + BELL_FOOT_Y + 0.008) / 2, 0), K * 0.114 + 0.016, GLASS_R - 0.003, BELL_FOOT_Y + 0.008 - f0, axis="Y", segs_scale=0.67, inner=False),
                CH, "s2", "Fracture_04", 1))
    # the bell at its tip: the Plasma Cannon's, K times (the oculus spins in it)
    xf = Matrix.Translation((0, BELL_FOOT_Y, 0)) @ Matrix.Scale(K, 4) @ Matrix.Translation((0, -ftoculus.BELL_FOOT, 0))
    for name, build, material, keep, first in ftoculus.tip_parts(ftoculus.BELL_FOOT):
        cs.append(C(name, build, material, "s2", "Fracture_04", keep, first=first, xf=xf))
    return cs


def components(port, terminal, decals):
    return base_parts(port, terminal, decals) + s1_parts(decals) + s2_parts(decals)


def outline(kind):
    """The last detail level: plain shapes in one material, at most 32 triangles a model."""
    out = []
    hull_box = (0, -0.20, (HULL_Z[0] + HULL_Z[2]) / 2), (2.56, 2.56, HULL_Z[2] - HULL_Z[0])
    gun_box = (0, (CRADLE[1] + CRADLE[2]) / 2, (CRADLE[3] + JACKET[2]) / 2), (2 * DRUM_X, CRADLE[2] - CRADLE[1], JACKET[2] - CRADLE[3])
    barrel_box = (0, (JACKET[1] + MOUTH) / 2, 0), (2 * BARREL_R, MOUTH - JACKET[1], 2 * BARREL_R)
    if kind == "pieces":   # (the broken models': four boxes)
        return [C("OutlineBase", box((0, 0, RING[3] / 2), (2 * HALF, 2 * HALF, RING[3])), P, "base", None, 9),
                C("OutlineHull", box(*hull_box), P, "s1", None, 9),
                C("OutlineGun", box(*gun_box), P, "s2", None, 9),
                C("OutlineBarrel", box(*barrel_box), P, "s2", None, 9)]
    if kind == "base":
        out.append(C("OutlinePlinth", box((0, 0, PLINTH_TOP / 2), (2 * HALF, 2 * HALF, PLINTH_TOP)), P, "base", None, 9))
        out.append(C("OutlineDeck", box((0, 0, (PLINTH_TOP + RING[3]) / 2), (2 * DECK_HALF[0], 2 * DECK_HALF[0], RING[3] - PLINTH_TOP)), P, "base", None, 9))
    if kind == "s1":
        out.append(C("OutlineHull", box(*hull_box), P, "s1", None, 9))
    if kind == "s1glow":   # (the crease, plainest: a thin ring of boxes)
        out.append(C("OutlineCrease", box((0, -0.20, HULL_Z[1]), (2.60, 2.60, 0.02)), GLOW, "s1glow", None, 9))
    if kind == "s2":
        out.append(C("OutlineGun", box(*gun_box), P, "s2", None, 9))
        out.append(C("OutlineBarrel", box(*barrel_box), P, "s2", None, 9))
    if kind == "s2glow":   # (the coils, plainest: one glowing box along them)
        out.append(C("OutlineCoils", box((0, (STATIONS[0] + STATIONS[-1]) / 2, 0), (2 * COIL_R, STATIONS[-1] - STATIONS[0], 2 * COIL_R)), GLOW, "s2glow", None, 9))
    return out


# ---------------------------------------------------------------------------------------------------------- the objects
def oculus_objects(level, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, bare=False, glow=None):
    """The oculus (ftlitflower, K times) at one of its levels, its middle at offset: its objects, a material each (with
    suffix); glow: only its glowing parts (True) or only the others (False)."""
    objs = []
    m = Matrix.Translation(Vector(offset)) @ Matrix.Scale(K, 4)
    for name, material, me in ftlitflower.meshes(level, (0.0, 0.0, 0.0), GLOW):
        if glow is not None and (material == GLOW) != glow:
            bpy.data.meshes.remove(me)
            continue
        me.transform(m)
        me.materials.append(mat(material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
        if bare:
            continue
        tag(o, group or INTACT, props)
    return objs


def tag(o, g, props):
    o["Group"] = g
    o["ColliderMeshGroups"] = g
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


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
    if c.xf is not None:
        bmesh.ops.transform(bm, matrix=c.xf, verts=bm.verts)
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
        if c.material in ftturret.GLOW_MATERIALS:
            ftturret.glow_uv(bm)
    if not bm.faces:
        bm.free()
        bpy.data.meshes.remove(me)
        return None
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


T = Vector((0, Y_T, PIVOT))          # the gun's origin in block space
GUN_PARTS = ("s2", "s2glow")
FAR = len(LEVELS)
KINDS = ("base", "s1", "s2", "s2glow") # (no s1glow: its housing has no glow)


def build_level(kind, level, cs):
    """kind: one of KINDS (each in its own space), oculus/oculusglow, fractured, deformed (the whole turret in its pieces);
    level: one of LEVELS, or FAR (the outline)."""
    clear()
    if kind in OCULUS_KINDS:
        return oculus_objects(level, props={"Type": "Subpart"}, glow=kind == "oculusglow")
    objs = []
    pieces = kind in ("fractured", "deformed")
    if level == FAR:
        for c in outline("pieces" if pieces else kind):
            o = realise(c, 8, offset=T if (pieces and c.part in GUN_PARTS) else Vector((0, 0, 0)), bare=pieces,
                        group=INTACT, props={"Type": "Subpart"} if (not pieces and kind != "base") else None)
            if o:
                objs.append(o)
        return objs
    segs = LEVELS[level]
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        if kind in KINDS:
            if c.part != kind:
                continue
            o = realise(c, segs, group=INTACT, props={"Type": "Subpart"} if kind != "base" else {})
        else:
            head = c.part != "base"
            o = realise(c, segs, offset=T if c.part in GUN_PARTS else Vector((0, 0, 0)), suffix="_Subpart" if head else "",
                        props={"Type": "Subpart"} if head else {}, dent=0.03 if kind == "deformed" else 0.0)
        if o:
            objs.append(o)
    if pieces:   # (the oculus in the gun's piece, still)
        objs += oculus_objects(min(level + 1, ftlitflower.LEVELS - 1), offset=T + Vector((0, OCULUS_Y, 0)), suffix="_Subpart", group="Fracture_04",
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


# ------------------------------------------------------------------------------------------------ how far the gun tips
def points_of(objs):
    pts = []
    for o in objs:
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        pts += [tuple(v) for v in vs]
    return pts


def solids_s1():
    """The housing's solid, in convex pieces (planes each, block space): its two lofts, less the slot (a point counts as in the
    housing if it's in a loft and not in the slot: hits())."""
    out = []
    for (pa, za), (pb, zb) in zip(zip(HULL, HULL_Z), list(zip(HULL, HULL_Z))[1:]):
        out.append(planes_of([(x, y, za) for x, y in pa] + [(x, y, zb) for x, y in pb]))
    return out


def in_slot(q):
    return abs(q.x) < SLOT_X and q.y > WALL_Y and q.z > CHIN_TOP


def planes_of(pts):
    p, tris = hull(pts)
    centre = sum((Vector(q) for q in p), Vector()) / len(p)
    planes = []
    for k in range(0, len(tris), 3):
        a, b_, c = (Vector(p[i]) for i in tris[k:k + 3])
        n = (b_ - a).cross(c - a)
        if n.length < 1e-9:
            continue
        n.normalize()
        if n.dot(a - centre) < 0:
            n = -n
        planes.append((n, n.dot(a)))
    return planes


def inside(q, planes, margin):
    return all(n.dot(q) <= d + margin for n, d in planes)


def max_elevation(gun_pts, limit=60):
    """The highest it tips (whole degrees, to limit: the LAV's gun's +60) before any of its points within the slot's width
    comes within 3 cm of the housing outside the slot (the trunnions and the drum turn in place)."""
    solids = solids_s1()
    pts = [Vector(p) for p in gun_pts if abs(p[0]) < SLOT_X - 0.02 and p[1] ** 2 + p[2] ** 2 > (DRUM_R + 0.015) ** 2]
    deg = 0
    while deg < limit:
        a = math.radians(deg + 1)
        rot = Matrix.Rotation(a, 3, "X")
        hit = next((p for p in pts for s in solids if inside(rot @ p + T, s, 0.03) and not in_slot(rot @ p + T)), None)
        if hit is not None:
            print(f"forge: the gun tips to {deg} degrees: at {deg + 1} its point {tuple(round(c, 3) for c in hit)} (its own space) "
                  f"meets the housing at {tuple(round(c, 3) for c in rot @ hit + T)}")
            break
        deg += 1
    return deg


# --------------------------------------------------------------------------------------------------------- collision
def write_gltf(path, shapes):
    """shapes: (name, points (Blender space), triangles). Convex colliders (MSFT_collision_primitives), buffers inline, Y up."""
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
        "asset": {"generator": "L.A.S.E.R forge_heavy_autocannon.py", "version": "2.0"},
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
        a, b_, c = (index[v] for v in f.verts)
        n = (f.verts[1].co - f.verts[0].co).cross(f.verts[2].co - f.verts[0].co)
        if n.dot(f.verts[0].co - centre) < 0:
            b_, c = c, b_
        tris += [a, b_, c]
    bm.free()
    return out_pts, tris


def prism_points(poly, z0, z1):
    return [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]


def ring_poly(r, n=16):
    k = 1 / math.cos(math.pi / n)
    return [(r * k * math.cos(2 * math.pi * (i + 0.5) / n), r * k * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]


def box_points(lo, hi):
    return [(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def clip(poly, keep):
    out = []
    for i in range(len(poly)):
        a, b_ = poly[i], poly[(i + 1) % len(poly)]
        da, db = keep(*a), keep(*b_)
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            out.append((a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t))
    return out


def area(poly):
    n = len(poly)
    return abs(sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))) / 2 if n > 2 else 0.0


# ----------------------------------------------------------------------------------------------------------- the forge
SDK_FOLDER = find_sdk_folder()
cs = components(load_port(SDK_FOLDER), ftforge.load_terminal(SDK_FOLDER), ftdecal.load(SDK_FOLDER))
names = {k: f"{STEM}_{v}" for k, v in (("base", "Base"), ("s1", "S1"), ("s2", "S2"), ("s2glow", "S2Glow"),
                                        ("oculus", "Oculus"), ("oculusglow", "OculusGlow"), ("fractured", "Fractured"), ("deformed", "Deformed"))}
parts_by_kind, materials, triangles, plans = {}, {}, {}, {}
top, piece_boxes, gun_pts = 0.0, {}, []
for kind, base_name in names.items():
    counts = []
    for level in range(FAR + 1):
        objs = build_level(kind, level, cs)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    unlocked = counts[0] > limits[0] or kind in OCULUS_KINDS
    chosen = list(range(FAR + 1)) if kind in OCULUS_KINDS else [0]
    for limit in limits[1:] if kind not in OCULUS_KINDS else ():
        level = chosen[-1] + 1
        while level <= FAR and (counts[level] > limit or counts[level] == 0):   # (never an empty level: the game's renderer
            level += 1                                                         # asserts on a level with no triangles)
        if level > FAR:
            raise SystemExit(f"forge: the {kind} model has no level under {limit} triangles for its LOD{len(chosen)} (levels: {counts})")
        chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "size": [round(v, 4) for v in (hi - lo)], "unlocked": unlocked}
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
                gun_pts += points_of(objs)
            if kind == "fractured":
                top = bounds_box(objs)[1].z
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p and o.name != "Port"]
                    if p == "Fracture_04":   # (the gun's box round its drum only: its cradle and barrel reach out of the block)
                        po = [o for o in po if o.name.startswith(("Drum", "Trunnion"))]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))

max_elev = max_elevation(gun_pts)
if T.y + MUZZLE <= HEAD_R * 1.15 + 0.1:
    raise SystemExit("forge: the muzzle would be inside the turret's collision (the game's turrets hold fire so)")
if top > TOP:
    raise SystemExit(f"forge: the turret's top ({top:.3f} m) would pass the block's ({TOP} m)")
# collision of the whole block: the plinth, the deck and ring, the housing round about its turning axis to TOP, the
# underside a mount face
shapes = []
for name, pts in (("Plinth", prism_points(octagon(HALF, CHAMFER), 0.0, PLINTH_TOP)),
                  ("Deck", prism_points(octagon(DECK_HALF[0], CHAMFER - 0.02), PLINTH_TOP, RING[3])),
                  ("Housing", prism_points(ring_poly(HEAD_R), RING[3], TOP))):
    p, t = hull(pts)
    shapes.append((name, p, t))
# its gun's sweep claimed (the user: "fix the bounding boxes on... Heavy Photon Autocannon... so their barrels can't clip
# into neighboring blocks"): a band of occupancy boxes round its turning axis as far as its level gun reaches (tools/occupancy.py)
REACH, SWEEP_R, SWEEP_Z0, SWEEP_Z1, sweep_boxes = occupancy.sweep([tuple(Vector(p) + T) for p in gun_pts], HALF)
if SWEEP_Z1 > math.ceil(TOP / 0.25 - 1e-9) * 0.25:   # (its top cell's top: TOP reaches into it)
    raise SystemExit(f"forge: its guns' band ({SWEEP_Z1} m) would pass the block's top cells ({TOP} m)")
shapes += occupancy.sweep_shapes(sweep_boxes, SWEEP_Z0, SWEEP_Z1)
SWEEP_HALF = max(hx for hx, hy in sweep_boxes)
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
while z < TOP - 1e-9:
    z0, z1 = z, z + GRID
    polys = []
    if z0 < PLINTH_TOP - 1e-9:
        polys.append(octagon(HALF, CHAMFER))
    if min(z1, RING[3]) - max(z0, PLINTH_TOP) > 1e-9:
        polys.append(octagon(DECK_HALF[0], CHAMFER - 0.02))
    if min(z1, TOP) - max(z0, RING[3]) > 1e-9:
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

base_cells = cells
cell_set = occupancy.cells_of(shapes)   # (with its guns' sweep: the convex shapes' cells, as turretbase.collision_cells)
cells = len(cell_set)
cell_boxes = occupancy.check(cell_set, STEM)
print(f"forge: its gun's sweep claimed: {len(sweep_boxes)} boxes round a {SWEEP_R:.2f} m circle (its reach {REACH:.2f} m), "
      f"{SWEEP_HALF} m out at most, {SWEEP_Z0} to {SWEEP_Z1} m up ({cells} cells, {base_cells} without it, in {cell_boxes} boxes)")

# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    clear()
    for c in cs:
        if c.first == 0:
            realise(c, LEVELS[0], offset=T if c.part in GUN_PARTS else Vector((0, 0, 0)))
    oculus_objects(0, offset=T + Vector((0, OCULUS_Y, 0)), bare=True)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 6.4
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 1.15, 0.75))
    cam.location = target + Vector((14.0, 9.0, 8.5))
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
    "half": HALF, "bottom": 0.0, "pivot": PIVOT, "trunnion": Y_T, "azimuth": RING[3], "muzzle": MUZZLE, "bore": BORE,
    "mouth": round(MOUTH - MUZZLE, 4),   # (how far the bell's mouth is ahead of where the orbs leave: they leave past it)
    "top": round(top, 3), "view": list(VIEW),
    "oculus": [0.0, 0.0, -round(OCULUS_Y, 4)], "oculus_axis": [0, 0, 1],   # (the gun's space, game axes)
    "unlocked": [k for k, v in plans.items() if v["unlocked"]],
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": cells, "sweep": [round(SWEEP_R, 3), SWEEP_Z0, SWEEP_Z1], "sweep_half": SWEEP_HALF, "cell_groups": cell_boxes,
    "min_elevation": 0, "max_elevation": max_elev, "collider_points": collider_points,
    "terminal": [TERMINAL_AT[0], HALF - ftforge.TERMINAL_SIZE[2] / 2, TERMINAL_AT[1]],
    "terminal_size": list(ftforge.TERMINAL_SIZE[:2]),
    "conveyor": [0, 0, 0.02], "port_piece": "Fracture_01", "terminal_piece": "Fracture_01",
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print("forged heavy photon autocannon: %d components, top %.2f m, %d cells, %d collider points, tips up to %d degrees, muzzle %.3f, "
      "triangles %s -> %s" % (len(cs), top, cells, collider_points, max_elev, MUZZLE, triangles, OUT))
for k, v in plans.items():
    print("PLAN", k, v)
