# Forges the Lorentz Cannon, a fixed 5 m autocannon block (sdkmod/LASER/Assets/LorentzCannon).
#
#   blender --background --factory-startup --python tools/tesla/lorentz/forge_lorentz_cannon.py -- <out folder> [--sdk <Mod SDK folder>]
#
# The game's 5 m Rocket Launcher's footprint (2.5 x 2.5 x 5 m, firing along +Y here: the block's front), the conveyor port
# in its back (the game's own large port mesh, read from the Mod SDK's copy of its model; v4, the user: "only 1
# port on the very back face": none underneath) and its dummies (make_lorentz_cannon.py). A railgun: a Lorentz force drives
# each bolt between two rails.
# - the housing (the back 2.5 m; the game's small ship welder's body, as the other 5 m fixed guns', no
#     lights on it): the game's large conveyor port in its back, its inventory opened round it, its front painted;
#   - the breech: a dark collar out of the housing's front, glowing rings round it;
# - the gun: from the collar to the muzzle four dark heat sinks (bolts, a glowing ring each) and between
#     them three coils (dark formers wound with glowing rings), chrome tie rods through them; inside, copper-faced chrome
#     rails over and under the bore, dark insulators either side of it;
#   - the muzzle: a dark block and a chrome face, whole, a hub in the middle, and four barrels round it that fire in turn
# (v2), braced together halfway out (v4: the muzzle and clamps 0.34 m further back, the user: "push the
#     barrel housing back a little, so the barrels don't look so short"; the insulators' glowing slits and the hub's
#     glowing eye gone);
# - in each barrel (v5, the user: "hollow them out a bit; add more fine details to the inside so they don't
#     look flat, like an oculus that spins with an array of electrodes on it, in the flower of life pattern that lights up,
#     similarly to the plasma cannon"): a wider bore, lined dark, copper rails down it, a chrome socket, and in the socket
#     the Plasma Cannon's lit Flower of Life oculus (tools/tesla/ftlitflower.py): its own model (_Eye), a part of the block's own
#     that spins while it works (make_lorentz_cannon.py); the broken models hold a still copy, dark.
# Each model in as many detail levels as the Mod SDK asks for (sdk_plan), each the most detailed of the forge's own levels
# under its limit; the last a plain outline.
#
# Writes LorentzCannon_Base*.fbx (+ _collision.gltf with mount faces), _Fractured*.fbx and _Deformed*.fbx (5 pieces, one
# collision box each), _Eye*.fbx (the oculus, its middle at its origin, its axle +Y), LorentzCannon_200.png (the icon),
# tools/tesla/lorentz/layout.json (for make_lorentz_cannon.py).
# Coordinates: Blender Z up, +Y the block's front, metres, the block's middle at the origin (block space (x, z, -y)).
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))   # (tools: ftwelder; the Tesla copies first)
import ftdecal  # noqa: E402  (the game's own decals)
import ftturret  # noqa: E402  (shared shape builders, glow UVs)
import ftflower  # noqa: E402  (the oculus's pupil and carving)
import ftlitflower  # noqa: E402  (the Plasma Cannon's lit Flower of Life oculus: each barrel's)
import ftwelder # noqa: E402 (its housing: the game's welder's body)
from ftturret import around, clip, area, octagon, cyl, tube, torus  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
STEM = "LorentzCannon"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)

P, D, CH, CU = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "Copper"
GLOW = "EmissiveColorable"          # the Tesla Gun's glow (make_lorentz_cannon.py puts it on this slot)
PORT = "ConveyorsAtlas"
HALF = 1.25                         # the block's half width (x, z); it runs y -2.5 .. 2.5
# the capacitor housing
# its housing as wide and high as the game's large straight conveyor tube (its cells 1.5 m) and 2.5 m long, flush with a 2.5 m
# armor block (the user: "the laser cannon base should get the same width reduction... and height increase",
# as the other 5 m fixed guns'): mounted by its back only
TUBE = 0.75                         # the tube's half width
RIM = TUBE                          # its rims
SHELL = TUBE - 0.01 # its painted shell (square: the other 5 m fixed guns' housing)
PANEL = (-2.05, -0.75, 0.30)        # the recess down each side: from, to (y), half height (z)
STRIP_Z = 0.21                      # its outer glowing lines' middles (z), the third along its middle
CORE, CORE_CH = 0.60, 0.12          # the dark core inside it (seen in its windows and channel)
BACK_RIM = (-2.50, -2.40)
FRONT_RIM = (-0.12, 0.0) # (its front at y 0: 2.5 m from its back; -0.30 before)
SPLIT = -1.29                       # its two pieces meet here
CHANNEL = 0.26                      # the channel down its top: half width
# the breech, coil, rails, muzzle
FACE = FRONT_RIM[1]                 # the housing's front face (y)
COLLAR = (0.64, 0.20, 0.10)         # the breech collar: half width, chamfer, its front (y); within the tube-wide stand with its
# glowing foot (the user, screenshot 11: "just shrink the plate"; 0.95 before)
COIL = (0.10, 1.64, 0.60) # the gun: its heat sinks and coils from, to (y); the coils' formers' radius (0.66 before)
WIND_R, WIRE, PITCH = 0.616, 0.024, 0.068
SINK_GLOW = ((0.625, 0.195), (0.595, 0.185))   # a heat sink's glowing band: its outer and inner octagons (half width, chamfer)
HEATSINKS, COIL_LEN = 4, 0.30 # heat sinks (CLAMP_T thick) along it, a coil this long between each two
TIE_RODS = ((0.53, 0.43), (-0.53, 0.43), (0.53, -0.43), (-0.53, -0.43))   # (clear of the coils' windings)
RAIL = (0.38, 0.22, 0.46)           # a rail's casing: half width, its face's and its back's distance from the bore's middle
BORE = 0.20                         # the bore's half width (the copper faces 0.195 off the middle)
INSULATOR = (BORE, 0.32)            # the insulators either side of the bore (x)
CLAMP, CLAMP_CH, CLAMP_T = 0.64, 0.20, 0.16 # the heat sinks (the clamps before): half width, chamfer, thickness
# (later, the user's screenshots 888/999/99: "the overhang still": the collar, heat sinks and muzzle 0.64 m out, in from the welder stand's rim; 0.70/0.80 before)
MUZZLE = (1.70, 1.79, 1.83)         # the muzzle block from, to; its chrome face to (v2: 2.04, 2.13, 2.17)
TIP = 2.48                          # the barrels' mouths (y)
BRACE = 2.16                        # the brace round the barrels (y)
FIN_GAP, FIN_T = 0.035, 0.022       # the insulators' ribs: apart, thick (y)
SPACING = 0.22                      # the barrels' axes this far off the middle, each way (the electrodes before them: 0.42)
# where the shots leave, in the order the game fires them (it takes its barrels in turn, as the model lists them):
# crosswise, just ahead of the block (outside its collision)
BARRELS = [(SPACING, 2.515, SPACING), (-SPACING, 2.515, -SPACING), (-SPACING, 2.515, SPACING), (SPACING, 2.515, -SPACING)]
# in each barrel (v5): its bore, lined; the oculus in its socket
BARREL_R = 0.092                    # a barrel's outside
BORE_R = 0.074                      # its bore (0.058 till v5, its floor glowing 9 cm in)
EYE_R = 0.056                       # the oculus's radius
EYE_SCALE = EYE_R / ftflower.R      # (ftlitflower's own size to ours)
EYE_Y = TIP - 0.115                 # its middle (y): its pupil about 6 cm in
PUPIL = EYE_Y + EYE_SCALE * ftflower.PUPIL_TIP   # (y: where its pupil's tip is; the bolts start there: lorentzfx.BACK)
EYE_GLOW = "LorentzEyeGlow"         # its glow's slot: the block's paint colour, as bright as its place says (make_lorentz_cannon.py)
SOCKET = (EYE_Y - 0.006, 0.016)     # the chrome socket round its middle: its middle (y), its length
RAILS = 6                           # copper rails down each bore
EYE_STILL = (2, 3, 4)               # the broken models' still copies: the oculus's own level at each of the forge's levels
INTACT = "Fracture_06"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04", "Fracture_05"]
CRITICAL = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]   # the housing, the coil, the rails
LEVELS = ftturret.LEVELS            # [48, 16, 10, 6]: round things' segments at each of the forge's levels
FAR = len(LEVELS)                   # (the outline: after them)
INVENTORY = "InventoryAccess"       # the highlight section of what opens its inventory (the housing)

COLOURS = {P: (0.46, 0.48, 0.50, 1), D: (0.13, 0.135, 0.14, 1), CH: (0.78, 0.79, 0.80, 1), CU: (0.72, 0.42, 0.22, 1),
           GLOW: (0.55, 0.8, 1.0, 1), PORT: (0.32, 0.33, 0.34, 1), EYE_GLOW: (0.55, 0.8, 1.0, 1), "BrushedMetal": (0.6, 0.6, 0.62, 1)}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name, (0.5, 0.5, 0.5, 1))
    return m


def find_sdk_folder():
    if SDK_ARG:
        return SDK_ARG
    try:
        from modtools import find_sdk
        p = find_sdk(None)
        return str(p) if p else None
    except Exception as e:
        print("forge: can't look for the Mod SDK:", e)
        return None


# ------------------------------------------------------------------------------------------- the game's conveyor ports
def load_ports(sdk):
    """The game's 5 m Rocket Launcher's two large conveyor ports (its back's and its underside's), where they sit in its
    model (the same places on ours), at two detail levels (its LOD0's and LOD2's): their faces on the conveyor atlas, as
    the forges' mesh data, each port's outline seen face on."""
    if not sdk:
        raise SystemExit("forge: the Mod SDK wasn't found (the game's conveyor ports are read from it): pass --sdk <folder>")
    folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", "Blocks", "RocketLauncher", "500", "Models", "NonFractured")
    ports = {"back": {"levels": []}, "bottom": {"levels": []}}
    for f in ("RocketLauncher500.fbx", "RocketLauncher500_LOD2.fbx"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, f))
        bpy.context.view_layer.update()
        got = {k: {"verts": [], "faces": [], "uvs": [], "smooth": []} for k in ports}
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            slots = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name.startswith(PORT)]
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
                which = "back" if all(q.y < -2.2 for q in pts) else "bottom" if all(q.z < -1.0 for q in pts) else None
                if which is None:
                    raise SystemExit(f"forge: a conveyor face in {f} is neither the back port's nor the underside's")
                d = got[which]
                base = len(d["verts"])
                d["verts"] += [tuple(q) for q in pts]
                idx, t = list(range(base, base + len(pts))), [tuple(uv.data[li].uv) for li in p.loop_indices]
                if flip:
                    idx.reverse(); t.reverse()
                d["faces"].append(idx); d["uvs"].append(t); d["smooth"].append(p.use_smooth)
        for k, d in got.items():
            if not d["verts"]:
                raise SystemExit(f"forge: no {k} conveyor port in {f}")
            lo = [min(v[i] for v in d["verts"]) for i in range(3)]
            hi = [max(v[i] for v in d["verts"]) for i in range(3)]
            ok = (lo[1] > -2.51 and hi[1] < -2.3 and max(-lo[0], hi[0], -lo[2], hi[2]) < 0.7) if k == "back" else \
                 (lo[2] > -1.26 and hi[2] < -1.0 and max(-lo[0], hi[0]) < 0.7 and -1.95 < lo[1] and hi[1] < -0.55)
            if not ok:
                raise SystemExit(f"forge: the game's {k} conveyor port isn't where it was ({lo} .. {hi}): look at {f}")
            print(f"forge: the game's {k} conveyor port from {f}: {len(d['verts'])} points, {len(d['faces'])} faces, "
                  f"{[round(x, 3) for x in lo]} .. {[round(x, 3) for x in hi]}")
            ports[k]["levels"].append(d)
    for k, (a, b) in (("back", (0, 2)), ("bottom", (0, 1))):
        pts = [(v[a], v[b]) for lv in ports[k]["levels"] for v in lv["verts"]]
        ports[k]["outline"] = ftturret.convex_hull_2d(pts)
        ports[k]["box"] = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
    return ports


# ------------------------------------------------------------------------------------------------------------- shapes
class C:
    def __init__(self, name, build, material, piece, keep, props=None, first=0):
        self.name, self.build, self.material, self.piece, self.keep = name, build, material, piece, keep
        self.props = props or {}
        self.first = first


def solid(bm, faces):
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def prism_y(poly, y0, y1):
    """A prism along Y over a convex polygon in the (x, z) plane, from y0 to y1."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x, y0, z)) for x, z in poly]
        hi = [bm.verts.new((x, y1, z)) for x, z in poly]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        solid(bm, faces)
        return []
    return b


def prism_z(poly, z0, z1):
    """A prism along Z over a convex polygon in the (x, y) plane."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x, y, z0)) for x, y in poly]
        hi = [bm.verts.new((x, y, z1)) for x, y in poly]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        solid(bm, faces)
        return []
    return b


def joined(builds):
    """Several shapes as one part (a highlight section may have 16 parts at most)."""
    def b(bm, segs):
        out = []
        for f in builds:
            out += f(bm, segs) or []
        return out
    return b


def box(lo, hi):
    """A box from corner to corner."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(hi) - Vector(lo), verts=vs)
        bmesh.ops.translate(bm, vec=(Vector(lo) + Vector(hi)) / 2, verts=vs)
        return []
    return b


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
        solid(bm, faces)
        return []
    return b


def cone_y(center, r0, r1, length, segs_scale=0.25, min_segs=6):
    """A cone along +Y from its foot (radius r0) at center to its tip end (r1)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        geom = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r0, radius2=r1, depth=length)
        vs = geom["verts"]
        ftturret.place(bm, vs, (center[0], center[1] + length / 2, center[2]), "Y")
        return [f for f in bm.faces if len(f.verts) == 4]
    return b


def ball(center, radius, segs_scale=0.25, min_segs=6):
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        geom = bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(3, n // 2), radius=radius)
        bmesh.ops.translate(bm, vec=Vector(center), verts=geom["verts"])
        return list(bm.faces)
    return b


def square(h):
    return [(-h, -h), (h, -h), (h, h), (-h, h)]


def less_rect(poly, x0, x1, z0, z1):
    """A convex polygon less a rectangle: convex pieces."""
    out = [clip(poly, lambda x, z: x0 - x), clip(poly, lambda x, z: x - x1)]
    mid = clip(clip(poly, lambda x, z: x - x0), lambda x, z: x1 - x)
    out += [clip(mid, lambda x, z: z0 - z), clip(mid, lambda x, z: z - z1)]
    return [q for q in out if area(q) > 1e-6]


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
def components(ports, decals):
    cs = []

    def add(name, build, material, piece, keep, props=None, first=0):
        cs.append(C(name, build, material, piece, keep, props, first))

    inv = None                                  # (what of the housing would be lit: a section may have 16 parts at most)
    hatch = {"SECTION": INVENTORY}              # (the back rim round the port is: its inventory opens there)

    # ---- the housing: the game's small ship welder's body (tools/ftwelder.py, as the other 5 m fixed guns'
    # stands; the user: "the base that has no lights on it like the games welder has; the lights can just be relegated to the
    # barrel and oculus"), in its two pieces (split at SPLIT); its back band round the port opens its inventory; the welder's own
    # small ports in its sides' pockets (night, the user: "lets give the sides of all the fixed 5m weapons, their small
    # conveyor ports here from the welder model as well"; a painted cover in each before), a painted cap closing its front (the
    # breech's piece, as the front rim before); far off a plain box. (Till then the 5 m fixed guns' own: a painted shell, glowing
    # recesses and a glowing top channel.)
    for (material, key), levels in sorted(WELDER.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        piece = "Fracture_01" if key == "Back" else key
        add(f"Stand{key[-2:] if key != 'Back' else 'Back'}{material}", ftwelder.builder(levels, LEVELS), material, piece, 2,
            hatch if key == "Back" else inv)
    for section, mats, at in WELDER_PORTS:   # (make_lorentz_cannon.py puts the welder's port dummies there: layout "side_ports")
        for material, levels in sorted(mats.items()):
            add(f"Side{section[8:]}{material}", ftwelder.builder(levels, LEVELS), material, side_port_piece(at), 2, {"SECTION": section})
    add("FrontRim", prism_y(ftwelder.front_outline(), FACE - 0.06, FACE - 0.004), P, "Fracture_03", 2, inv)
    add("HousingLow", prism_y(square(RIM - 0.005), BACK_RIM[0], FACE), P, "Fracture_02", 3, first=3)   # (far off: the housing whole)

    # the port: the game's own, in its place in the back (none underneath, v4)
    add("PortBack", mesh_data(ports["back"]["levels"]), PORT, "Fracture_01", 2, {"SECTION": "ConveyorBack01"})

    # ---- the breech: the collar out of the housing's front, glowing rings round its foot and its front; two dark ducts
    # from the bus bars down onto it; chrome bolts round the face
    hw, hc, hy = COLLAR
    add("Collar", prism_y(octagon(hw, hc), FACE, hy), D, "Fracture_03", 3)
    # (no glowing ring round the collar's foot: it lit the first heat sink's back, the user: "remove the light
    # from the back heat sink on the laser cannon closest to the base")
    # (the ring round the collar's front: gone, hidden behind the first heat sink, the user: "remove the one small
    # ring that is covered")
    for side in (() if hy - FACE < 0.3 else (-1, 1)): # (none: the collar is 10 cm on the taller housing)
        add(f"Duct{'LR'[side > 0]}", beam((side * 0.14, FACE - 0.02, CORE + 0.09), (side * 0.14, hy - 0.12, hw - 0.02), 0.11, 0.08, up=(0, 1, 1)),
            D, "Fracture_03", 2)
        add(f"DuctFoot{'LR'[side > 0]}", box((side * 0.14 - 0.08, hy - 0.20, hw - 0.01), (side * 0.14 + 0.08, hy - 0.04, hw + 0.04)), CH, "Fracture_03", 1)
    for k, (x, z) in enumerate(()): # (none: on the tube-wide stand the collar covers its face)
        add(f"FaceBolt{k}", cyl((x, FACE + 0.015, z), 0.05, 0.03, axis="Y", segs_scale=0.125), CH, "Fracture_03", 1)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        add(f"CollarBolt{k}", cyl((0.56 * math.cos(a), hy + 0.012, 0.56 * math.sin(a)), 0.035, 0.024, axis="Y", segs_scale=0.125), CH, "Fracture_03", 1)
        # (0.89 out before: half under the first heat sink, which sits on the collar's front)

    # ---- the gun (the user: "extend the thicker black heat sinks near the front, down along the gun up to where it
    # mounts onto the stand; lets also keep the glowing coils, put the coils between the heat sinks along the guns length"):
    # from the collar to the muzzle, dark heat-sink plates (chrome bolts on both faces, a glowing ring on the front), and between
    # them short coils: a dark former wound with glowing rings (far off one glowing drum each). The rails run inside it all
    c0, c1, cr = COIL
    plates, coils = [], []
    y = c0
    for k in range(HEATSINKS):
        plates.append((y, y + CLAMP_T))
        y += CLAMP_T
        if k < HEATSINKS - 1:
            coils.append((y, y + COIL_LEN))
            y += COIL_LEN

    def piece_of(y):   # (the first heat sink and coil the collar's piece, the rest the rails')
        return "Fracture_03" if y < plates[1][0] else "Fracture_04"
    w = 0
    for k, (y0, y1) in enumerate(coils):
        add(f"Former{k}", cyl((0, (y0 + y1) / 2, 0), cr, y1 - y0, axis="Y", segs_scale=0.5), D, piece_of(y0), 3)
        winds = [y0 + 0.045 + j * PITCH for j in range(int((y1 - y0 - 0.09) / PITCH) + 1)]
        for wy in winds:
            add(f"Winding{w:02d}", torus((0, wy, 0), WIND_R, WIRE, axis="Y", sides=6, segs_scale=0.75), GLOW, piece_of(y0), 1)
            w += 1
        add(f"CoilGlow{k}", cyl((0, (winds[0] + winds[-1]) / 2, 0), WIND_R + WIRE * 0.6, winds[-1] - winds[0] + 2 * WIRE, axis="Y", segs_scale=0.5),
            GLOW, piece_of(y0), 3, first=2)
    for k, (y0, y1) in enumerate(plates):
        y = (y0 + y1) / 2
        add(f"Clamp{k}", prism_y(octagon(CLAMP, CLAMP_CH), y0, y1), D, piece_of(y0), 3)
        # (its glow (the user: "more like the square one at the base of the barrel, with the rounded off corners to
        # follow along the heat sinks"): an octagonal band on its front, inset along its edge as the collar's foot, clear of its bolts)
        # (no glowing band on any heat sink's face, the user: "remove the single strips of light on the edges of
        # the face of the heat sinks on the laser cannon, leaving the rest of the lights alone"; the first was unlit)
        for j, (bx_, bz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
            for f, face in enumerate((-1, 1)):
                if k == 0 and face < 0: # (the first heat sink's back is on the collar: no bolts there)
                    continue
                add(f"ClampBolt{k}_{j}_{f}", cyl((bx_ * 0.42, y + face * (CLAMP_T / 2 + 0.012), bz * 0.59), 0.042, 0.024, axis="Y", segs_scale=0.125),
                    CH, piece_of(y0), 1)

    # ---- the rails inside: copper-faced chrome casings over and under the bore, dark spines on them, dark insulators either
    # side (seen where the last heat sink leaves off before the muzzle; their ribs and bolts gone with the coils over them)
    rw, rf, rb = RAIL
    r_end = MUZZLE[1]
    for s, sz in (("Top", 1), ("Bottom", -1)):
        z0, z1 = sorted((sz * rf, sz * rb))
        add(f"Rail{s}", box((-rw, c0, z0), (rw, r_end, z1)), CH, "Fracture_04", 3)
        f0, f1 = sorted((sz * (BORE - 0.005), sz * rf))
        add(f"Copper{s}", box((-BORE, c0, f0), (BORE, r_end, f1)), CU, "Fracture_04", 2)
        k0, k1 = sorted((sz * rb, sz * (rb + 0.07)))
        add(f"Spine{s}", box((-0.14, c0, k0), (0.14, MUZZLE[0], k1)), D, "Fracture_04", 2)
    i0, i1 = INSULATOR
    for side in (-1, 1):
        a, b = sorted((side * i0, side * i1))
        add(f"Insulator{'LR'[side > 0]}", box((a, c0, -rf), (b, r_end, rf)), D, "Fracture_04", 3)
    # the tie rods: from the collar to the muzzle, through the heat sinks, clear of the coils
    for j, (tx, tz) in enumerate(TIE_RODS):
        add(f"TieRod{j}", cyl((tx, (c0 + MUZZLE[0]) / 2, tz), 0.035, MUZZLE[0] - c0, axis="Y", segs_scale=0.25), CH, "Fracture_04", 2)
    # ---- the muzzle (v2, the user: the electrodes "into the barrels; 4 different barrels that shoot one after
    # the other ... fill in the hole in the middle, tighten up the spacing"): a dark block and its chrome face, whole; a hub
    # in the middle; four chrome barrels round it, each on a dark foot, a glowing band near its mouth, its bore glowing a
    # little way in; halfway out a brace round them, a chrome boss in its middle (v4: the hub's glowing eye gone, the user)
    m0, m1, m2 = MUZZLE
    add("Muzzle", prism_y(octagon(CLAMP, CLAMP_CH), m0, m1), D, "Fracture_05", 3)
    add("MuzzleFace", prism_y(octagon(0.58, 0.18), m1, m2), CH, "Fracture_05", 2)
    add("Hub", cyl((0, m2 + 0.035, 0), 0.11, 0.07, axis="Y", segs_scale=0.5), D, "Fracture_05", 2)
    add("HubRim", tube((0, m2 + 0.066, 0), 0.118, 0.088, 0.012, axis="Y", segs_scale=0.5, inner=False), CH, "Fracture_05", 1)
    add("HubCap", cyl((0, m2 + 0.076, 0), 0.06, 0.02, axis="Y", segs_scale=0.5), CH, "Fracture_05", 1)
    reach = (SPACING * math.sqrt(2) - 0.105) / math.sqrt(2)   # (into the collars round the barrels, not their bores)
    for j, (sx_, sz_) in enumerate(((1, 1), (1, -1))):   # (the brace: two dark bars crossing between opposite barrels)
        add(f"BraceBar{j}", beam((sx_ * reach, BRACE, sz_ * reach), (-sx_ * reach, BRACE, -sz_ * reach), 0.06, 0.045, up=(0, 1, 0)),
            D, "Fracture_05", 2)
    add("BraceBoss", cyl((0, BRACE, 0), 0.055, 0.07, axis="Y", segs_scale=0.5), CH, "Fracture_05", 1)
    for j, (bx_, _, bz) in enumerate(BARRELS):
        add(f"BraceCollar{j}", tube((bx_, BRACE, bz), 0.112, 0.090, 0.06, axis="Y", segs_scale=0.5, inner=False), D, "Fracture_05", 1)
    for j, (bx_, _, bz) in enumerate(BARRELS):
        add(f"BarrelFoot{j}", cyl((bx_, m2 + 0.03, bz), 0.12, 0.06, axis="Y", segs_scale=0.5), D, "Fracture_05", 2)
        # (v5: the barrel's chrome only outside, its bore lined dark from its socket to its mouth; the glowing band a ring)
        add(f"Barrel{j}", tube((bx_, (m2 + TIP) / 2, bz), BARREL_R, BORE_R + 0.002, TIP - m2, axis="Y", segs_scale=0.5, inner=False),
            CH, "Fracture_05", 2)
        add(f"BarrelMouth{j}", tube((bx_, TIP - 0.016, bz), 0.104, BORE_R, 0.032, axis="Y", segs_scale=0.5, inner=False), CH, "Fracture_05", 1)
        add(f"BarrelBand{j}", tube((bx_, TIP - 0.075, bz), 0.096, BARREL_R - 0.002, 0.024, axis="Y", segs_scale=0.5, inner=False),
            GLOW, "Fracture_05", 2)
        lining = (SOCKET[0] - SOCKET[1] / 2, TIP - 0.0005)
        add(f"BoreLining{j}", tube((bx_, sum(lining) / 2, bz), BORE_R + 0.002, BORE_R, lining[1] - lining[0], axis="Y", segs_scale=0.5,
                                   ends=(False, False)), D, "Fracture_05", 1)
        # (the socket the oculus spins in: a chrome ring round its middle, a dark floor behind it, closing the bore)
        add(f"Socket{j}", tube((bx_, SOCKET[0], bz), BORE_R, EYE_R + 0.003, SOCKET[1], axis="Y", segs_scale=0.5), CH, "Fracture_05", 1)
        add(f"SocketFloor{j}", cyl((bx_, SOCKET[0] - SOCKET[1] / 2 - 0.002, bz), BORE_R, 0.004, axis="Y", segs_scale=0.5), D, "Fracture_05", 2)
        # (copper rails down the bore from the socket to the mouth, the oculus's electrodes' leads)
        r0, r1 = SOCKET[0] + SOCKET[1] / 2, TIP - 0.006
        for k in range(RAILS):
            a = 2 * math.pi * (k + 0.5) / RAILS
            ca, sa = math.cos(a), math.sin(a)
            r = BORE_R - 0.003
            add(f"BoreRail{j}_{k}", beam((bx_ + r * ca, r0, bz + r * sa), (bx_ + r * ca, r1, bz + r * sa), 0.010, 0.006, up=(ca, 0, sa)),
                CU, "Fracture_05", 0)
        add(f"BarrelLow{j}", cyl((bx_, (m2 + TIP) / 2, bz), 0.095, TIP - m2, axis="Y", segs_scale=0.25), CH, "Fracture_05", 3, first=3)

    # ---- the game's decals (the nearest level only): the housing's as the other 5 m fixed guns'
    out = []
    d_ = lambda *a, **k: ftturret._decal(decals, out, *a, **k)   # noqa: E731
    wy0, wy1, wz = PANEL
    for side in (1, -1):
        sx = "R" if side > 0 else "L"
        n = (side, 0, 0)
        d_(f"HV{sx}", "label_hv_hazard", (side * SHELL, -1.40, wz + 0.21), n, piece="Fracture_01")
        d_(f"Stripes{sx}", "hazard_stripes", (side * SHELL, -1.40, -wz - 0.21), n, piece="Fracture_01")
        d_(f"Grille{sx}0", "grille", (side * SHELL, -2.24, 0.25), n, piece="Fracture_01")
        d_(f"Grille{sx}1", "grille", (side * SHELL, -2.24, -0.25), n, piece="Fracture_01")
        d_(f"Latch{sx}", "latch", (side * SHELL, -0.45, 0.0), n, piece="Fracture_02")
    top = (0, 0, 1)
    for side in (1, -1):
        sx = "R" if side > 0 else "L"
        d_(f"A2{sx}", "label_a2", (side * 0.50, -2.05, SHELL), top, right=(0, -side, 0), piece="Fracture_01")
        d_(f"Caution{sx}", "label_caution", (side * 0.50, -0.75, SHELL), top, right=(0, -side, 0), piece="Fracture_02")
        d_(f"Vents{sx}", "vent_dots", (side * 0.50, -1.40, SHELL), top, right=(1, 0, 0), piece="Fracture_01")
    sinks = [COIL[0] + CLAMP_T / 2 + k * (CLAMP_T + COIL_LEN) for k in range(HEATSINKS)]
    for k, y in enumerate(sinks[-2:]):
        for side in (1, -1):
            d_(f"Chevrons{k}{'LR'[side > 0]}", "chevrons", (side * CLAMP, y, 0), (side, 0, 0), right=(0, 1, 0), piece="Fracture_04")
    for name, build, material, part, piece, keep, props, first in out:
        add(name, build, material, piece, keep, props, first)
    return cs


def side_port_piece(at):
    """The piece a side port of the stand is on (its middle at)."""
    return "Fracture_01" if at[1] < SPLIT else "Fracture_02"


def outline():
    """The last detail level: the housing and the barrel as two boxes in one material."""
    return [C("OutlineHousing", box((-RIM, BACK_RIM[0], -RIM), (RIM, FACE, RIM)), P, None, 9),
            C("OutlineBarrel", box((-0.75, FACE, -0.75), (0.75, TIP, 0.75)), P, None, 9)]


# ------------------------------------------------------------------------------------------------------------- building
def box_uv(bm, scale=0.5):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (u * scale, v * scale)


def realise(c, segs, group=None, dent=0.0, bare=False):
    me = bpy.data.meshes.new(c.name)
    bm = bmesh.new()
    smooth = c.build(bm, segs) or []
    for f in smooth:
        if f.is_valid:
            f.smooth = True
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
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(c.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(c.material))
    if bare:
        return o
    g = group or c.piece
    o["Group"] = g
    o["ColliderMeshGroups"] = g
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in c.props.items():
        o[k] = v
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def tag(o, group, props=None):
    o["Group"] = group
    o["ColliderMeshGroups"] = group
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


def eye_objects(level, matrix, suffix="", group=None, props=None, dark=False):
    """The oculus (ftlitflower, its glow EYE_GLOW) at one of its own levels, placed by matrix: its objects, a material each
    (with suffix); dark: its glow dark too (a broken model's still copy)."""
    objs = []
    for name, material, me in ftlitflower.meshes(level, (0.0, 0.0, 0.0), EYE_GLOW):
        me.transform(matrix)
        me.materials.append(mat((D if dark and material == EYE_GLOW else material) + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
        if group:
            tag(o, group, props)
    return objs


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


def build_level(kind, level, cs):
    """kind: base (whole), fractured, deformed (in pieces, each barrel's oculus a still copy: dark, hidden while the
    spinning ones are there), eye (the oculus alone, at one of its own levels); level: one of LEVELS' indices, or FAR (the
    outline)."""
    clear()
    if kind == "eye":
        return eye_objects(level, Matrix.Scale(EYE_SCALE, 4), group=INTACT, props={"Type": "Subpart"})
    objs = []
    pieces = kind in ("fractured", "deformed")
    if level == FAR:
        for c in outline():
            objs.append(realise(c, 8, group=INTACT, bare=pieces))
        return objs
    segs = LEVELS[level]
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        if kind == "base":
            objs.append(realise(c, segs, group=INTACT))
        else:
            objs.append(realise(c, segs, dent=0.02 if kind == "deformed" else 0.0))
    if pieces and level < len(EYE_STILL):
        for bx_, _, bz in BARRELS:
            objs += eye_objects(EYE_STILL[level], Matrix.Translation((bx_, EYE_Y, bz)) @ Matrix.Scale(EYE_SCALE, 4), suffix="_Subpart",
                                group="Fracture_05", dark=True)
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


# the Mod SDK's detail levels (ModelLimitsChecker, decompiled: tools/tesla/coil/forge_tesla_coil.py)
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
        "asset": {"generator": "Tesla Gun forge_lorentz_cannon.py", "version": "2.0"},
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


def prism_y_points(poly, y0, y1):
    return [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]


def box_points(lo, hi):
    return [(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def quad(face, a0, a1, b0, b1):
    """A mount face on one of the block's faces: face (x+, x-, y-, z+, z-), the rectangle a0..a1 by b0..b1 on it (its two
    other axes in order: x faces (y, z), y faces (x, z), z faces (x, y)), facing out."""
    if face[0] == "x":
        x = HALF if face[1] == "+" else -HALF
        pts = [(x, a0, b0), (x, a1, b0), (x, a1, b1), (x, a0, b1)]
    elif face[0] == "y":
        y = -2.5 if face[1] == "-" else 2.5
        pts = [(a0, y, b0), (a1, y, b0), (a1, y, b1), (a0, y, b1)]
    else:
        z = HALF if face[1] == "+" else -HALF
        pts = [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)]
    return pts, [0, 1, 2, 0, 2, 3]


# ----------------------------------------------------------------------------------------------------------- the forge
sdk = find_sdk_folder()
WELDER = ftwelder.split(ftwelder.load(sdk, FAR + 1), lambda x, y, z: "Back" if y < -2.25 else "Fracture_01" if y < SPLIT else "Fracture_02")
WELDER_PORTS = ftwelder.side_ports()   # (its small side ports, on ours)
cs = components(load_ports(sdk), ftdecal.load(sdk))
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "eye": f"{STEM}_Eye"}
parts_by_kind, materials, triangles, plans, unlocked = {}, {}, {}, {}, []
piece_boxes = {}
for kind, base_name in names.items():
    last = ftlitflower.LEVELS - 1 if kind == "eye" else FAR
    counts = []
    for level in range(last + 1):
        objs = build_level(kind, level, cs)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    if kind == "eye":   # (all its own levels, its limits unlocked in its meta, as L.A.S.E.R's oculi: a small part's are tiny)
        chosen = list(range(last + 1))
        unlocked.append(kind)
    else:
        chosen = [0] if counts[0] <= limits[0] else list(range(FAR + 1))   # (over at its first: all its levels, unlocked)
        if len(chosen) > 1:
            unlocked.append(kind)
        for limit in (limits[1:] if len(chosen) == 1 else []):
            level = chosen[-1] + 1
            while level <= FAR and counts[level] > limit:
                level += 1
            if level > FAR: # (all its own levels, its limits unlocked in its meta, as the welder's: the
                # smaller collar left the base model's surface, and so its limits, a little under its levels)
                chosen = list(range(FAR + 1))
                unlocked.append(kind)
                break
            chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "counts": counts, "size": [round(v, 4) for v in (hi - lo)]}
    for f in os.listdir(OUT):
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
            if kind == "fractured":
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))

# collision of the whole block: the housing, the breech and coil, the barrel; mount faces under the housing (all along it: no
# port there since v4), on its back (over and under its port), its top and its sides (fore and aft of the windows)
shapes = []
for name, pts in (("Housing", prism_y_points(square(RIM), BACK_RIM[0], FACE)),
                  ("Breech", prism_y_points(octagon(COLLAR[0] + 0.05, COLLAR[1] + 0.02), FACE, COLLAR[2])),
                  ("Barrel", prism_y_points(octagon(CLAMP, CLAMP_CH), COLLAR[2], 2.50))):
    p, t = hull(pts)
    shapes.append((name, p, t))
# (the housing is tube wide: only its back reaches the block's faces, mounted over all of it)
mounts = [("y-", -(TUBE - 0.02), TUBE - 0.02, -(TUBE - 0.02), TUBE - 0.02)]
for k, (face, a0, a1, b0, b1) in enumerate(mounts):
    pts, tris = quad(face, a0, a1, b0, b1)
    shapes.append(("Mountpoints_Collider" + (f".{k:03d}" if k else ""), pts, tris))
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
collider_points = sum(len(p) for n, p, t in shapes if not n.startswith("Mountpoints"))
for kind in ("fractured", "deformed"):
    sh = []
    for p in PIECES:
        if p in piece_boxes:
            lo, hi = piece_boxes[p]
            pts, tris = hull(box_points(lo, hi))
            sh.append((p, pts, tris))
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"), sh)
if any(b[1] <= 2.50 for b in BARRELS):
    raise SystemExit("forge: the barrels' shots must leave ahead of the block's collision (the game's shots would start in it)")


# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    clear()
    for c in cs:
        if c.first == 0:
            realise(c, LEVELS[0])
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 6.2
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 0.05, -0.1))
    cam.location = target + Vector((8.5, 7.0, 5.0))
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
    "barrels": [list(b) for b in BARRELS], "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL,
    "collider_points": collider_points, "port_pieces": {"back": "Fracture_01"},
    # (the stand's small side ports, the welder's (night): each one's section (the welder's dummy's name), its face's
    # middle, its piece)
    "side_ports": {section: list(at) for section, mats, at in WELDER_PORTS},
    "side_port_pieces": {section: side_port_piece(at) for section, mats, at in WELDER_PORTS},
    # (its inventory opens at its back, round the port: the conveyor port's dummy, listed after it, wins on the port itself)
    "inventory": {"at": [0, BACK_RIM[0] + 0.05, 0], "size": [2 * RIM + 0.1, 0.2, 2 * RIM + 0.1], "piece": "Fracture_01"},
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans, "unlocked": unlocked,
    # (the oculi: where each sits from the block's middle, in the game's axes (x, z, -y); its glow's slot; where the bolts start)
    "eyes": [[round(bx_, 4), round(bz, 4), round(-EYE_Y, 4)] for bx_, _, bz in BARRELS], "eye_glow": EYE_GLOW, "pupil": round(PUPIL, 4),
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print("forged lorentz cannon: %d components, %d collider points, triangles %s, plans %s -> %s"
      % (len(cs), collider_points, triangles, {k: (v["limits"], v["levels"], v["counts"]) for k, v in plans.items()}, OUT))
