# Forges the Laser Ship Welder (L.A.S.E.R): a ship welder block on the game's large welder's footprint (Blocks/
# Welder/400: 2.5 x 2.5 x 4 m, its large conveyor port in the back where the game's is). (the user: "rework
# the ship welder body housing like we just did with the grinder ... make the barrel and the housing the same ... so they
# match", keeping its oculus with the prongs and its turning dish) the Laser Grinder's housing (tube wide, without its rail)
# and its coil barrel (tools/shipgrinder/forge_laser_ship_grinder.py, run here for its parts), the barrel turning with a
# projector head on its front (a dish lined in its paint, the Plasma Railgun's capacitor claws round its oculus) round a
# Flower of Life oculus (tools/ftglobeflower.py) looking ahead and turning the other way. (A square back, a round ribbed drum
# and side ports before.)
# The user: "a laser area welder based on the large welder tool block for ships"; chose its own body and a 12 m reach.
#
#   blender --background --factory-startup --python tools/shipwelder/forge_laser_ship_welder.py -- <out folder> [--sdk <Mod SDK>] [--preview <folder>]
#
# Writes (<out>: sdkmod/LASER/Assets/LaserShipWelder):
#   LaserShipWelder_Base*.fbx       the block without its turning parts -> _Base_collision.gltf (housing, barrel, head, the
#                                   front's cells as occupancy, a mount face over the housing's back)
#   LaserShipWelder_Fractured*.fbx  in 3 pieces (Fracture_01 the housing's back with the port, 02 its front, 03 still copies of
#                                   the head and oculus) -> _Fractured_collision.gltf
#   LaserShipWelder_Deformed*.fbx   the same, dented -> _Deformed_collision.gltf
#   LaserShipWelder_Head*.fbx       the head with the barrel (turning about the beam's line), its origin on the line at the
#                                   head's back
#   LaserShipWelder_Oculus*.fbx     the oculus alone (turning about the same line), its middle at its origin, its pupil ahead
#   LaserShipWelder_200.png         the build menu icon
#   tools/shipwelder/layout.json    what make_laser_ship_welder.py needs
# Coordinates: Blender, metres, Z up, +Y ahead (the welding end); the block's middle at the origin; the game's model space is
# (x, z, -y), block space that + 0.125.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ftturret  # noqa: E402  (shapes)
import ftdecal  # noqa: E402  (the game's own decals)
import ftglobeflower  # noqa: E402  (its oculus: the hand grinder's, its Flower of Life all round)
import ftclaws # noqa: E402 (its claws: the Plasma Railgun's)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def option(name):
    if name in argv:
        i = argv.index(name)
        value = argv[i + 1]
        del argv[i:i + 2]
        return value
    return None


SDK = option("--sdk")
PREVIEW = option("--preview")
# the Laser Grinder's forge's parts (its housing, its barrel: this one's too), its definitions run in their own
# namespace (it reads the same arguments; nothing of it is forged here but what this asks for)
GR_PATH = os.path.join(os.path.dirname(HERE), "shipgrinder", "forge_laser_ship_grinder.py")
GR = {"__file__": GR_PATH, "__name__": "laser_ship_grinder_parts"}
_src = open(GR_PATH, encoding="utf-8").read()
_cut = _src.index("# ----------------------------------------------------------------------------------------------------------- the forge")
exec(compile(_src[:_cut], GR_PATH, "exec"), GR)
BARREL_R = GR["BREECH"][2] * GR["KR"]   # the barrel's breech (its widest but the cup): its collider's radius
if not argv:
    raise SystemExit("usage: forge_laser_ship_welder.py -- <out folder> [--sdk <Mod SDK folder>] [--preview <folder>]")
OUT = os.path.abspath(argv[0])
os.makedirs(OUT, exist_ok=True)
LAYOUT = os.path.join(HERE, "layout.json")
STEM = "LaserShipWelder"
P, D, CH, METAL = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "BrushedMetal"
GLOW = "EmissiveWhite"            # its glow's slot (the make script: its own glow, in the block's paint)
YELLOW, PORT = "PaintedMetalYellow", "ConveyorsAtlas"
GLOW_UV = (0.42, 0.5)             # a glowing part's place in the glow's picture (tools/ftglow.py): full strength

# ---- the block
HALF, BACK, FRONT = 1.25, -2.0, 2.0
REACH = 12.0                      # m: it welds from its front face out this far (the user: "12 m"): a ball REACH round,
ZONE = (FRONT + REACH / 2, REACH / 2)   # its middle (y) and radius (the game's block welders weld one ball's blocks)
LEVELS = [48, 16, 10, 6]          # the forge's levels: round things' segments
FAR = len(LEVELS)                 # (the outline: after them)
INTACT = "Fracture_04"            # the whole model's group
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03"]
CRITICAL = ["Fracture_01", "Fracture_03"]   # lost, it's wrecked: the back (its ports) or the head and oculus
# the back: square, its corners cut a little, the game's ports in its back and sides
RIM, RIM_CH = 1.25, 0.14          # its dark rims
SHELL, SHELL_CH = 1.24, 0.13      # its painted shell
CORE, CORE_CH = 1.02, 0.10        # the dark core inside it
BASE_END = -0.80                  # y: its front face (the drum from here)
BACK_RIM = (BACK, BACK + 0.12)
BASE_RIM = (BASE_END - 0.12, BASE_END)
GROOVES = (-1.74, -0.98)          # dark grooves round its shell (y), each 0.05 wide
# the drum
DRUM_R = 1.06
RIBS = ((-0.62, -0.54), (-0.18, -0.10), (0.24, 0.32))   # dark cooling ribs: from, to
RIB_R = 1.13
BANDS = ((-0.40, -0.32), (0.04, 0.12))   # glowing bands between them
FLANGE = (0.36, 0.50, 1.17)       # its front flange: from, to, radius
FACE = 0.95 # the head's back (on the barrel's front; on the old drum's face, 0.50, before)
CONDUITS = (1.20, 0.055)          # chrome conduits down its four corners: at (from its axis), radius
FACE_GLOW = (0.62, 0.012) # (the glowing ring that was on the face round the hub: removed)
# the head (turning about the beam's line while it works)
HUB = (FACE, FACE + 0.26, 0.41, 0.11)   # chrome: from, to, radius, bore (round the barrel's cup: it ends at 1.208, r 0.40;
#                                   its length the claws' roots' place: they keep clear of the orb)
DISH = ((FACE + 0.10, 0.40), (FACE + 0.58, 1.04), 0.05)   # the dish's back: (y, r) at its middle and its lip; its thickness
LINING = 0.004                    # its painted lining's thickness (inside its front)
LIP = (FACE + 0.63, 1.055, 0.03)  # a glowing ring on its lip: y, radius, tube
CLAW_SCALE = 6.0 # its claws: the Plasma Railgun's (ftclaws) this many times its size (since; three emitter
#                                   prongs with glowing crystals before)
SPIN = (240, 480, 240)            # the head's turn while it works: degrees a second, speeding up, slowing
OCULUS_SPIN = (540, 1080, 540)    # the oculus's, the other way
# the oculus (the hand grinder's, looking ahead: its pupil ahead, its axle in the hub's bore)
OCULUS_R = 0.36
OCULUS_SCALE = OCULUS_R / ftglobeflower.R
Y_OC = FACE + 0.68                # its middle (on the beam's line): its front 1 cm inside the block's
AXLE_END = ftglobeflower.AXLE[1] * OCULUS_SCALE   # its axle stub, this far behind its middle (in the hub's bore)
BEAM_BACK = 0.02                  # the beam starts this far inside the orb's front
TIP = Y_OC + OCULUS_R - BEAM_BACK # y: where the beam starts (along +y)
HEAD_OWN = Matrix.Translation((0, -FACE, 0))   # (-> the head's own space: its origin on the line at the face)
OCULUS_OWN = Matrix.Scale(OCULUS_SCALE, 4)     # (its own space: middle at the origin, pupil along +y)
OCULUS_LEVELS = (0, 1, 2, 4)      # ftglobeflower's levels it shows (the hand grinder's)
HEAD_LEVELS = 4                   # the head's own: fine, 16 and 10 round, an outline
SPLIT = BASE_END                  # (decals behind this are the back's)

COLOURS = {P: (0.46, 0.48, 0.50, 1), D: (0.12, 0.125, 0.13, 1), CH: (0.80, 0.81, 0.82, 1), METAL: (0.58, 0.58, 0.60, 1),
           GLOW: (0.35, 1.0, 0.42, 1), YELLOW: (0.85, 0.66, 0.10, 1), PORT: (0.30, 0.31, 0.32, 1)}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        base = name.replace("_Subpart", "")
        m.diffuse_color = COLOURS.get(base, (0.9, 0.6, 0.1, 1) if base.startswith("AtlasDecal") else (0.5, 0.5, 0.5, 1))
    return m


def find_sdk_folder():
    if SDK:
        return SDK
    from fttools import find_sdk
    p = find_sdk(None)
    if not p:
        raise SystemExit("forge: the Mod SDK wasn't found: pass --sdk <folder>")
    return str(p)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ------------------------------------------------------------------------------------------------- making objects
def box_uv(bm, scale=0.5):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            co = lp.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            lp[uv].uv = (u * scale, v * scale)


def make(name, bm, material, smooth=False, xf=None, own_uv=False):
    """An object from a bmesh: in material (a glowing one on the glow picture's full middle), xf applied, faces smooth or not
    (smooth: True, False or a list of faces)."""
    if xf is not None:
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts[:])
    if bm.edges and all(e.is_manifold for e in bm.edges):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    if not own_uv:
        if material.replace("_Subpart", "") == GLOW:
            uv = bm.loops.layers.uv.verify()
            for f in bm.faces:
                for lp in f.loops:
                    lp[uv].uv = GLOW_UV
        else:
            box_uv(bm)
    faces = set(smooth) if isinstance(smooth, list) else None
    for f in bm.faces:
        f.smooth = (f in faces) if faces is not None else bool(smooth)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if not me.polygons:
        bpy.data.meshes.remove(me)
        return None
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(material))
    return o


def built(builder, segs):
    """A bmesh from an ftturret-style builder (bm, segs) -> smooth faces; and those faces."""
    bm = bmesh.new()
    smooth = builder(bm, segs) or []
    return bm, smooth


def loft(stations, caps=True, closed=False):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in st] for st in stations]
    n = len(stations[0])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if caps and not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return bm


def at(x, r, ang, centre=(0.0, 0.0)):
    a = math.radians(ang)
    return (x, centre[0] + r * math.sin(a), centre[1] + r * math.cos(a))


def ring_x(x, r, n, ang0=0.0, centre=(0.0, 0.0)):
    return [at(x, r, ang0 + 360 * i / n, centre) for i in range(n)]


def cylinder(x0, x1, r, n, centre=(0.0, 0.0), caps=True, ang0=0.0):
    return loft([ring_x(x, r, n, ang0, centre) for x in (x0, x1)], caps)


def lathe_x(profile, n, closed=False, caps=False, centre=(0.0, 0.0)):
    return loft([ring_x(x, r, n, 0.0, centre) for x, r in profile], caps=caps, closed=closed)


def annulus_x(x0, x1, outer, inner, n, centre=(0.0, 0.0)):
    return lathe_x([(x0, inner), (x0, outer), (x1, outer), (x1, inner)], n, closed=True, centre=centre)


def torus_x(x, big, small, n, sides, centre=(0.0, 0.0)):
    stations = []
    for i in range(n):
        a = math.radians(360 * i / n)
        out = Vector((0, math.sin(a), math.cos(a)))
        c = Vector((x, centre[0], centre[1])) + big * out
        stations.append([tuple(c + small * (math.cos(math.tau * k / sides) * out + math.sin(math.tau * k / sides) * Vector((1, 0, 0))))
                         for k in range(sides)])
    return loft(stations, caps=False, closed=True)


def decal(name, piece, centre, normal, right, scale, suffix="", lift=0.0006):
    """One of the game's decal pieces laid on a face (ftdecal.lay), its own atlas UVs."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    for poly in ftdecal.lay(piece, centre, normal, right, scale, lift=lift):
        f = bm.faces.new([bm.verts.new(p) for p, _ in poly])
        for lp, (_, tex) in zip(f.loops, poly):
            lp[uv].uv = tex
    return make(name, bm, piece["mat"] + suffix, own_uv=True)



# ---------------------------------------------------------------------------------------------------------- the head
def torus_y(y, big, small, n, sides):
    stations = []
    for i in range(n):
        a = math.tau * i / n
        out = Vector((math.cos(a), 0, math.sin(a)))
        c = Vector((0, y, 0)) + big * out
        stations.append([tuple(c + small * (math.cos(math.tau * k / sides) * out + math.sin(math.tau * k / sides) * Vector((0, 1, 0))))
                         for k in range(sides)])
    return loft(stations, caps=False, closed=True)


def band_y(y0, y1, r_in, r_out, n):
    """A ring round the beam's line from y0 to y1, r_in to r_out."""
    return lathe_y([(y0, r_in), (y0, r_out), (y1, r_out), (y1, r_in), (y0, r_in)], n)


def radial(ang):
    """Out from the beam's line at ang degrees round it (0 up, 90 toward +x)."""
    a = math.radians(ang)
    return Vector((math.sin(a), 0, math.cos(a)))


def tapered(p0, p1, w0, w1, t0, t1, side):
    """A box from p0 to p1, tapering: w0 to w1 wide along side, t0 to t1 thick across it."""
    a, b = Vector(p0), Vector(p1)
    ax = (b - a).normalized()
    s = Vector(side)
    s = (s - ax * s.dot(ax)).normalized()
    u = ax.cross(s).normalized()

    def ring(c, w, t):
        return [tuple(c + s * (i * w / 2) + u * (j * t / 2)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return loft([ring(a, w0, t0), ring(b, w1, t1)])


def crystal(c, axis, size):
    """A glowing crystal: an eight-faced point along axis."""
    bm = bmesh.new()
    ax = Vector(axis).normalized()
    s = ax.cross(Vector((0, 1, 0)) if abs(ax.y) < 0.9 else Vector((1, 0, 0))).normalized()
    u = ax.cross(s)
    c = Vector(c)
    tip, back = bm.verts.new(c + ax * size * 1.6), bm.verts.new(c - ax * size * 0.6)
    ring = [bm.verts.new(c + size * 0.55 * (math.cos(math.tau * k / 4) * s + math.sin(math.tau * k / 4) * u)) for k in range(4)]
    for k in range(4):
        bm.faces.new((ring[k], ring[(k + 1) % 4], tip))
        bm.faces.new((ring[(k + 1) % 4], ring[k], back))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def head_objects(level, xf, suffix=""):
    """The head at one of its own levels (HEAD_LEVELS: 0 fine, 1 and 2 plainer, the last an eight-sided cone), placed by xf
    (here -> its own space; None: left here); materials with suffix (the broken models' still copy). Its hub on the face, a
    dark dish lined in the block's paint (a glowing ring on its lip), and round the oculus the Plasma
    Railgun's four capacitor claws (ftclaws)."""
    def mk(name, bm, material, smooth=False):
        return make(name, bm, material + suffix, smooth, xf)
    (y0, r0), (y1, r1), t = DISH
    if level >= HEAD_LEVELS - 1:   # (its outline with the barrel's: one material, 32 triangles at most)
        rear = GR["Y0"] + GR["KL"] * GR["REAR"][0]
        rings = [[(r * math.sin(math.tau * k / 8), y, r * math.cos(math.tau * k / 8)) for k in range(8)] for y, r in ((rear, BARREL_R), (y1 + t, r1 + 0.02))]
        return [o for o in [mk("HeadOutline", loft(rings), P)] if o]
    fine = level == 0
    n = LEVELS[level]
    out = list(GR["barrel_objects"](level, (xf if xf is not None else Matrix.Identity(4)) @ GR["BARREL_XF"], suffix))   # (the grinder's barrel)
    hy0, hy1, hr, bore = HUB
    out.append(mk("Hub", lathe_y([(hy0, bore), (hy0, hr), (hy1 - 0.02, hr), (hy1, hr - 0.02), (hy1, bore), (hy0, bore)], n), CH, True))
    out.append(mk("Dish", lathe_y([(y0, r0), (y1, r1), (y1 + t, r1), (y0 + t, r0), (y0, r0)], n), D, fine))
    li = LINING
    out.append(mk("Lining", lathe_y([(y0 + t, r0 + 0.01), (y1 + t, r1 - 0.01), (y1 + t + li, r1 - 0.01), (y0 + t + li, r0 + 0.01), (y0 + t, r0 + 0.01)], n),
                  D, True)) # (dark as the dish's back, the user: "make the inside face of the dish stay black
    #   like the outside of it when painted"; the lip ring, claws and oculus keep the paint and glow)
    ly, lr, lt = LIP
    out.append(mk("Lip", torus_y(ly, lr, lt, n, 8) if fine else band_y(ly - lt, ly + lt, lr - lt, lr + lt, n), GLOW, fine))
    # (no glowing strips across the lining: the user, "remove the small rectangular lights around the inside
    # of the dish")
    # the claws round the oculus (the user: "the same prongs the plasma railgun uses... since those are nicer looking
    # prongs"; three emitter prongs from the lip before): the railgun's capacitor claws (tools/ftclaws.py) CLAW_SCALE times its
    # size, their roots on the hub's face, their tips GAP off the orb; without the railgun's mount disc and spindle (the hub
    # holds the oculus here)
    claws, _ = ftclaws.parts(*claw_frame(), dark=D, chrome=CH, glow=GLOW, fine=fine)
    place = Matrix.Translation((0, Y_OC, 0)) @ Matrix.Scale(CLAW_SCALE, 4)
    for name, build, material, keep, first in claws:
        if name.startswith(("ClawMount", "ClawSpindle")) or not first <= level <= keep:
            continue
        bm = bmesh.new()
        build(bm, n)
        bmesh.ops.transform(bm, matrix=place, verts=bm.verts[:])
        out.append(mk(name, bm, material, True))
    return [o for o in out if o]


def claw_frame():
    """ftclaws.parts' first arguments, in its own units (CLAW_SCALE times smaller, the oculus's middle at 0): the mount's
    place (the hub's face: the claws' roots), the oculus's middle, its radius, its axle's end, how far ahead they may reach."""
    k = CLAW_SCALE
    hub_face = (HUB[1] - Y_OC) / k
    return hub_face - (ftclaws.MOUNT_T - 0.002), 0.0, OCULUS_R / k, -OCULUS_R / k - 0.01, 10.0


def oculus_objects(level, xf, suffix=""):
    """The oculus at one of ftglobeflower's levels, placed by xf (its own space: middle at the origin, pupil +y)."""
    out = []
    for name, material, me in ftglobeflower.meshes(level, (0.0, 0.0, 0.0), GLOW):
        me.transform(xf)
        me.materials.append(mat(material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    return out


# ---------------------------------------------------------------------------------------- the game's conveyor ports
def load_ports(sdk):
    """The game's large welder's three conveyor ports (its back's large one, its sides' small ones: their yellow frames,
    handles and faces), where they sit in its model (the same places on ours), from its levels 0, 1 and 2: {(section,
    material): [mesh data at our levels 0..3, None far off]}, and each port's box ((lo, hi) corners)."""
    folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", "Blocks", "Welder", "400", "Models", "NonFractured")
    found, boxes = {}, {}
    for lod, f in enumerate(("Welder400.fbx", "Welder400_LOD1.fbx", "Welder400_LOD2.fbx")):
        clear()
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, f))
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            section = o.get("SECTION") if o.type == "MESH" else None
            if section not in ("ConveyorBack", "ConveyorLeft", "ConveyorRight"):
                continue
            me, m = o.data, o.matrix_world
            names = [s.material.name.split(".")[0] if s.material else "" for s in o.material_slots]
            uv = me.uv_layers[0]
            flip = m.to_3x3().determinant() < 0
            pts = [m @ v.co for v in me.vertices]
            for slot, name in enumerate(names):
                if name not in (YELLOW, PORT):
                    continue
                polys = [p for p in me.polygons if p.material_index == slot]
                if not polys:
                    continue
                levels = found.setdefault((section, name), [None] * (FAR + 1))
                d = levels[lod] or {"verts": [], "faces": [], "uvs": [], "smooth": []}
                used = sorted({v for p in polys for v in p.vertices})
                base = len(d["verts"])
                remap = {v: base + i for i, v in enumerate(used)}
                d["verts"] += [tuple(pts[v]) for v in used]
                for p in polys:
                    idx, t = [remap[v] for v in p.vertices], [tuple(uv.data[li].uv) for li in p.loop_indices]
                    if flip:
                        idx.reverse(); t.reverse()
                    d["faces"].append(idx); d["uvs"].append(t); d["smooth"].append(p.use_smooth)
                levels[lod] = d
                if lod == 0:
                    lo, hi = boxes.get(section, ([9.0] * 3, [-9.0] * 3))
                    boxes[section] = ([min(lo[i], min(pts[v][i] for v in used)) for i in range(3)],
                                      [max(hi[i], max(pts[v][i] for v in used)) for i in range(3)])
    for key, levels in found.items():
        if not all(levels[:3]):
            raise SystemExit(f"forge: the game's large welder's {key[0]} port has no {key[1]} at a level")
        levels[3] = levels[2]
    want = {"ConveyorBack": ((-0.66, -2.01, -0.66), (0.66, -1.87, 0.66)), "ConveyorLeft": ((-1.26, -1.46, -0.21), (-1.18, -1.04, 0.21)),
            "ConveyorRight": ((1.18, -1.46, -0.21), (1.26, -1.04, 0.21))}
    for section, (lo, hi) in want.items():
        got = boxes.get(section)
        if not got or any(got[0][i] < lo[i] or got[1][i] > hi[i] for i in range(3)):
            raise SystemExit(f"forge: the game's large welder's {section} port isn't where it was ({got})")
    print(f"forge: the game's ports: {sorted((k, [len(l['faces']) if l else 0 for l in v]) for k, v in found.items())}")
    return found, boxes


def port_mesh(name, d, material, section, suffix=""):
    bm = bmesh.new()
    vs = [bm.verts.new(co) for co in d["verts"]]
    uv = bm.loops.layers.uv.verify()
    smooth = []
    for idx, t, sm in zip(d["faces"], d["uvs"], d["smooth"]):
        try:
            f = bm.faces.new([vs[i] for i in idx])
        except ValueError:   # (a face twice over)
            continue
        for lp, c in zip(f.loops, t):
            lp[uv].uv = c
        if sm:
            smooth.append(f)
    o = make(name, bm, material + suffix, smooth, own_uv=True)
    if o:
        o["SECTION"] = section
    return o


# ------------------------------------------------------------------------------------------------------- the housing
def prism_y(poly, y0, y1):
    """A prism along y over a convex polygon across it ((x, z) points), from y0 to y1."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y0, z)) for x, z in poly]
    hi = [bm.verts.new((x, y1, z)) for x, z in poly]
    bm.faces.new(lo)
    bm.faces.new(hi)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def joined(bms):
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("j")
        b.to_mesh(me)
        b.free()
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
    return out


def cbox(lo, hi):
    bm = bmesh.new()
    geom = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(hi) - Vector(lo), verts=geom["verts"])
    bmesh.ops.translate(bm, vec=(Vector(hi) + Vector(lo)) / 2, verts=geom["verts"])
    return bm


def bar(p0, p1, width, height, up=(0, 0, 1)):
    """A box from p0 to p1, width wide and height high (its height along up)."""
    bm = bmesh.new()
    a, c = Vector(p0), Vector(p1)
    ax = (c - a).normalized()
    u = Vector(up)
    u = (u - ax * u.dot(ax)).normalized()
    s = ax.cross(u).normalized()
    vs = [bm.verts.new(t + s * (i * width / 2) + u * (j * height / 2)) for t in (a, c) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(vs[:4])
    bm.faces.new(vs[4:])
    for k in range(4):
        m = (k + 1) % 4
        bm.faces.new([vs[k], vs[m], vs[4 + m], vs[4 + k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def cyl_y(x, z, y0, y1, r, n):
    """A cylinder along y."""
    return lathe_y([(y0, 0.0), (y0, r), (y1, r), (y1, 0.0)], n, x, z)


def lathe_y(profile, n, x=0.0, z=0.0):
    """A profile [(y, r), ...] turned round the line along y through (x, z)."""
    bm = bmesh.new()
    rings = [[bm.verts.new((x + r * math.cos(math.tau * k / n), y, z + r * math.sin(math.tau * k / n))) for k in range(n)] for y, r in profile]
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            try:
                bm.faces.new((a[k], b[k], b[j], a[j]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def less_rect(poly, x0, x1, z0, z1):
    """A convex polygon less a rectangle: convex pieces."""
    clip, area = ftturret.clip, ftturret.area
    out = [clip(poly, lambda x, z: x0 - x), clip(poly, lambda x, z: x - x1)]
    mid = clip(clip(poly, lambda x, z: x - x0), lambda x, z: x1 - x)
    out += [clip(mid, lambda x, z: z0 - z), clip(mid, lambda x, z: z - z1)]
    return [q for q in out if ftturret.area(q) > 1e-6]



def housing_objects(level, suffix=""):
    """The Laser Grinder's housing without its rail (since: tube wide, its port in its back, the mount ring and
    collar round the barrel on its face), each part with its fracture piece (o["Piece"])."""
    return GR["housing_objects"](level, suffix, rail=False)


def old_housing_objects(level, suffix=""): # (the square back and ribbed drum before; unused)
    """The block's own parts at a forge level (FAR: the outline), each with its fracture piece (o["Piece"]): the back (a
    square painted shell between dark rims round a dark core, two dark grooves round it, the game's ports in its back and
    sides, chrome bolts), the drum (painted, dark cooling ribs, glowing bands between them,
    chrome conduits down its corners clamped to the ribs, a dark flange on its face with chrome bolts and a glowing ring round
    the head's hub); the game's decals."""
    out = []

    def add(o, piece):
        if o:
            o["Piece"] = piece
            out.append(o)
        return o
    if level == FAR:   # (two boxes, one material: the SDK's last level, 32 triangles at most)
        add(make("OutlineBack", cbox((-RIM, BACK, -RIM), (RIM, BASE_END, RIM)), P + suffix), "Fracture_01")
        add(make("OutlineDrum", cbox((-DRUM_R, BASE_END, -DRUM_R), (DRUM_R, FACE, DRUM_R)), P + suffix), "Fracture_02")
        return out
    n = LEVELS[level]
    octagon, around = ftturret.octagon, ftturret.around
    # ---- the back
    back_lo, back_hi = PORT_BOXES["ConveyorBack"]
    back_hole = ftturret.grown([(back_lo[0], back_lo[2]), (back_hi[0], back_lo[2]), (back_hi[0], back_hi[2]), (back_lo[0], back_hi[2])], 0.012)
    side_lo, side_hi = PORT_BOXES["ConveyorRight"]
    py0, py1, pz = side_lo[1] - 0.012, side_hi[1] + 0.012, max(abs(side_lo[2]), abs(side_hi[2])) + 0.012
    gw = 0.025   # (a groove's half width)
    if level <= 2:
        add(make("BackRim", joined([prism_y(q, *BACK_RIM) for q in around(octagon(RIM, RIM_CH), back_hole)]), D + suffix), "Fracture_01")
        add(make("BaseRim", prism_y(octagon(RIM, RIM_CH), *BASE_RIM), D + suffix), "Fracture_01")
        ring = around(octagon(SHELL, SHELL_CH), octagon(CORE, CORE_CH))
        edges = sorted({BACK_RIM[1], py0, py1, BASE_RIM[0]} | {g + s * gw for g in GROOVES for s in (-1, 1)})
        for s, (y0, y1) in enumerate(zip(edges, edges[1:])):
            mid = (y0 + y1) / 2
            if any(abs(mid - g) < gw for g in GROOVES):
                continue
            pieces = ring
            if py0 < mid < py1:   # (the side ports' pockets)
                for r in ((CORE - 0.01, 9, -pz, pz), (-9, -CORE + 0.01, -pz, pz)):
                    pieces = [p for q in pieces for p in less_rect(q, *r)]
            add(make(f"Shell{s}", joined([prism_y(q, y0, y1) for q in pieces]), P + suffix), "Fracture_01")
        add(make("Grooves", joined([prism_y(octagon(SHELL - 0.03, SHELL_CH - 0.012), g - gw, g + gw) for g in GROOVES]), D + suffix), "Fracture_01")
        add(make("Core", prism_y(octagon(CORE, CORE_CH), BACK_RIM[1] + 0.10, BASE_RIM[0]), D + suffix), "Fracture_01")
        for sx in (1, -1):   # (each side port's pocket: dark, from the core out to its frame's back)
            x0, x1 = sorted((sx * CORE, sx * side_lo[0]))
            add(make(f"PortPocket{'R' if sx > 0 else 'L'}", cbox((x0, py0, -pz), (x1, py1, pz)), D + suffix), "Fracture_01")
        for (section, material), levels in sorted(PORTS.items()):
            add(port_mesh(f"{section}{'Frame' if material == YELLOW else 'Face'}", levels[level], material, section, suffix), "Fracture_01")
    else:   # (far off: the back whole)
        add(make("BackLow", prism_y(octagon(RIM - 0.005, RIM_CH), BACK, BASE_END), P + suffix), "Fracture_01")
    if level <= 1:
        # (no glowing strips down the back's corners: the user wanted the stand's sides unlit)
        bolts =[cyl_y(x, z, BACK - 0.0015, BACK + 0.02, 0.035, 8 if level else 12) for x, z in ((0.95, 0.0), (-0.95, 0.0), (0.0, -0.95), (0.0, 0.95))]
        bolts += [cyl_y(x, z, BASE_END - 0.005, BASE_END + 0.025, 0.04, 8 if level else 12) for x, z in ((1.15, 0.0), (-1.15, 0.0), (0.0, 1.15), (0.0, -1.15))]
        add(make("BackBolts", joined(bolts), CH + suffix, True), "Fracture_01")
    # ---- the drum
    f0, f1, fr = FLANGE
    add(make("Drum", lathe_y([(BASE_END - 0.01, DRUM_R), (f0 + 0.01, DRUM_R)], n), P + suffix, level <= 1), "Fracture_02")
    add(make("Flange", lathe_y([(f0, DRUM_R - 0.02), (f0, fr), (f1 - 0.02, fr), (f1, fr - 0.02), (f1, 0.0)], max(12, n)), D + suffix, level == 0),
        "Fracture_02")
    cr, cw = CONDUITS
    if level <= 2:
        b = 0.015 if level == 0 else 0.0
        ribs = [lathe_y([(a, DRUM_R - 0.01), (a, RIB_R - b), (a + b, RIB_R), (c - b, RIB_R), (c, RIB_R - b), (c, DRUM_R - 0.01)], n) if b else
                band_y(a, c, DRUM_R - 0.01, RIB_R, n) for a, c in RIBS]
        add(make("Ribs", joined(ribs), D + suffix, level == 0), "Fracture_02")
        pipes = []
        for k in range(4):   # chrome conduits down its corners, from the back's face into the flange
            o_ = radial(45 + 90 * k)
            pipes.append(cyl_y(o_.x * cr, o_.z * cr, BASE_END - 0.01, f0 + 0.04, cw, (12, 8, 6)[level]))
            if level == 0:
                pipes.append(cyl_y(o_.x * cr, o_.z * cr, BASE_END, BASE_END + 0.06, cw + 0.02, 12))
        add(make("Conduits", joined(pipes), CH + suffix, True), "Fracture_02")
    if level <= 1:
        add(make("Bands", joined([band_y(a, c, DRUM_R - 0.01, DRUM_R + 0.008, n) for a, c in BANDS]), GLOW + suffix), "Fracture_02")
        clamps = []
        for k in range(4):   # the conduits' clamps on the ribs
            o_ = radial(45 + 90 * k)
            for a, c in RIBS:
                clamps.append(bar(o_ * (RIB_R - 0.03) + Vector((0, (a + c) / 2, 0)), o_ * (cr + cw + 0.02) + Vector((0, (a + c) / 2, 0)), c - a, 0.14,
                                  up=Vector((0, 1, 0)).cross(o_)))
        add(make("Clamps", joined(clamps), D + suffix), "Fracture_02")
        # (no glowing ring round the hub on the face: the user, "remove the light ring that is outlined in red")
        bolts = [cyl_y(1.08 * radial(22.5 + 45 * k).x, 1.08 * radial(22.5 + 45 * k).z, f1 - 0.005, f1 + 0.025, 0.035, 8 if level else 12) for k in range(8)]
        add(make("FaceBolts", joined(bolts), CH + suffix, True), "Fracture_02")
    if level == 0:   # the game's decals on the back
        specs = []
        for side in (1, -1):
            sx = "R" if side > 0 else "L"
            n_ = (side, 0, 0)
            specs += [(f"DecalHV{sx}", "label_hv_hazard", (side * SHELL, -1.25, 0.62), n_, None, 2.0),
                      (f"DecalStripes{sx}", "hazard_stripes", (side * SHELL, -1.25, -0.62), n_, None, 2.0),
                      (f"DecalGrille{sx}", "grille", (side * SHELL, -1.62, 0.0), n_, None, 0.8)]
        top = (0, 0, 1)
        for side in (1, -1):
            sx = "R" if side > 0 else "L"
            specs += [(f"DecalA2{sx}", "label_a2", (side * 0.62, -1.20, SHELL), top, (0, -side, 0), 1.6),
                      (f"DecalVents{sx}", "vent_dots", (side * 0.62, -1.55, SHELL), top, (1, 0, 0), 1.2)]
        bottom_ = (0, 0, -1)
        specs += [("DecalUnderPlate", "label_plate", (0.55, -1.36, -SHELL), bottom_, (1, 0, 0), 2.0),
                  ("DecalUnderCode", "label_barcode", (-0.55, -1.36, -SHELL), bottom_, (-1, 0, 0), 2.0)]
        back = (0, -1, 0)
        specs += [("DecalBackHV", "label_hv_supply", (0, BACK, 0.86), back, None, 2.0),
                  ("DecalBackPlate", "label_plate", (0.86, BACK, -0.80), back, None, 1.6)]
        for name, key, p, nrm, right, scale in specs:
            nn_ = Vector(nrm)
            r = Vector(right) if right is not None else Vector((0, 0, 1)).cross(nn_)
            add(decal(name, ftdecal.get(DECAL_LIB, key), p, nn_, r, scale, suffix=suffix), "Fracture_01")
    return out


# ------------------------------------------------------------------------------------------------------ the models
def tag(o, group, props=None):
    o["Group"] = group
    o["ColliderMeshGroups"] = group
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


def dent(o, depth):
    me = o.data
    for v in me.vertices:
        d = noise.noise(v.co * 2.2 + Vector((3.1, 7.7, 1.3)))
        if d > 0.15:
            v.co -= v.normal * depth * (d - 0.15)
    me.update()



def build_level(kind, level):
    """kind: base (the block whole without its turning parts), fractured / deformed (in its pieces, still copies of the
    head and oculus in the last), head, oculus (their own spaces, at their own levels)."""
    clear()
    if kind == "head":
        return head_objects(level, HEAD_OWN)
    if kind == "oculus":
        return oculus_objects(OCULUS_LEVELS[level], OCULUS_OWN)
    pieces = kind != "base"
    objs = housing_objects(level)
    for o in objs:
        piece = o.pop("Piece")
        section = o.get("SECTION")
        tag(o, piece if pieces else INTACT, {"SECTION": section} if section else None)
        if kind == "deformed":
            dent(o, 0.02)
    if pieces and level < FAR:   # (the turning parts still, in the last piece: hidden while the turning ones are there)
        still = head_objects(min(level + 1, HEAD_LEVELS - 1), None, "_Subpart") + \
                oculus_objects(OCULUS_LEVELS[min(level + 1, len(OCULUS_LEVELS) - 1)], Matrix.Translation((0, Y_OC, 0)) @ OCULUS_OWN, "_Subpart")
        for o in still:
            tag(o, "Fracture_03")
        objs += still
    return objs


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


def triangles_of(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def bounds_box(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


# the Mod SDK's triangle limits by model size (ModelLimitsChecker, decompiled: tools/fixed/forge_fixed_gun.py's)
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
        "asset": {"generator": "L.A.S.E.R forge_laser_ship_welder.py", "version": "2.0"},
        "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
        "extensions": {"MSFT_collision_primitives": {"colliders": colliders},
                       "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
        "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes, "accessors": accessors, "bufferViews": views,
        "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
    }
    with open(path, "w") as f:
        json.dump(gltf, f, indent=1)


BOX_TRIS = [0, 1, 2, 1, 3, 2, 4, 6, 5, 5, 6, 7, 0, 4, 1, 1, 4, 5, 2, 3, 6, 3, 7, 6, 0, 2, 4, 2, 6, 4, 1, 5, 3, 3, 5, 7]


def box_shape(name, lo, hi):
    return name, [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], BOX_TRIS


def hull(pts):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    for g in res["geom_interior"] + res["geom_unused"]:
        if isinstance(g, bmesh.types.BMVert) and g.is_valid:
            bm.verts.remove(g)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    vs = list(bm.verts)
    index = {v: i for i, v in enumerate(vs)}
    centre = sum((v.co for v in vs), Vector()) / max(1, len(vs))
    tris = []
    for f in bm.faces:
        a, b, c = (index[v] for v in f.verts)
        if (f.verts[1].co - f.verts[0].co).cross(f.verts[2].co - f.verts[0].co).dot(f.verts[0].co - centre) < 0:
            b, c = c, b
        tris += [a, b, c]
    out = [tuple(v.co) for v in vs]
    bm.free()
    return out, tris


def quad(face, a0, a1, b0, b1):
    """A mount face on one of the block's faces (x faces (y, z), y faces (x, z), z faces (x, y)), facing out."""
    axis, sign = "xyz".index(face[0]), 1 if face[1] == "+" else -1
    where = sign * ((FRONT if sign > 0 else -BACK) if axis == 1 else HALF)
    others = [i for i in range(3) if i != axis]
    pts = []
    for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
        p = [0.0, 0.0, 0.0]
        p[axis], p[others[0]], p[others[1]] = where, a, b
        pts.append(tuple(p))
    tris = [0, 1, 2, 0, 2, 3]
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
    if n[axis] * sign < 0:
        tris = [0, 2, 1, 0, 3, 2]
    return pts, tris


# ----------------------------------------------------------------------------------------------------------- the forge
SDK = find_sdk_folder()
PORTS, PORT_BOXES = load_ports(SDK)   # (the game's welder's: checked where they are; its back's is where the grinder's is)
DECAL_LIB = ftdecal.load(SDK)   # (each source in a fresh scene: before anything is built)
GR["PORTS"], GR["PORT_BOXES"] = GR["load_ports"](SDK)
GR["DECAL_LIB"] = DECAL_LIB
if [round(v, 2) for v in PORT_BOXES["ConveyorBack"][0] + PORT_BOXES["ConveyorBack"][1]] != \
        [round(v, 2) for v in GR["PORT_BOXES"]["ConveyorBack"][0] + GR["PORT_BOXES"]["ConveyorBack"][1]]:
    raise SystemExit("forge: the game's welder's back port isn't where the grinder's is (the housing's)")
BASE_END = GR["FACE"]   # (the housing's front face)
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "head": f"{STEM}_Head",
         "oculus": f"{STEM}_Oculus"}
own_levels = {"base": FAR + 1, "fractured": FAR + 1, "deformed": FAR + 1, "head": HEAD_LEVELS, "oculus": len(OCULUS_LEVELS)}
parts_by_kind, materials, triangles, plans, unlocked, piece_boxes = {}, {}, {}, {}, [], {}
for kind, base_name in names.items():
    last = own_levels[kind] - 1
    counts = []
    for level in range(last + 1):
        objs = build_level(kind, level)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    chosen = [0]
    if kind == "oculus" or counts[0] > limits[0]:
        chosen = list(range(last + 1))   # (its own levels, its limits unlocked in its meta: the hand grinder's oculus's way)
        unlocked.append(kind)
    else:
        for limit in limits[1:]:
            level = chosen[-1] + 1
            while level <= last and counts[level] > limit:
                level += 1
            if level > last:
                chosen = list(range(last + 1))
                unlocked.append(kind)
                break
            chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "counts": counts, "size": [round(v, 4) for v in (hi - lo)]}
    for f in os.listdir(OUT):   # (stale detail levels of an earlier forge)
        if f.startswith(base_name + "_LOD") and f.endswith((".fbx", ".fbx.meta")):
            os.remove(os.path.join(OUT, f))
    for lod, level in enumerate(chosen):
        objs = build_level(kind, level)
        used = sorted({s.material.name for o in objs for s in o.material_slots})
        if not used:
            raise SystemExit(f"forge: {kind}'s level {lod} is empty (the game's renderer asserts on an empty level)")
        materials.setdefault(kind, {})[str(lod)] = used
        triangles.setdefault(kind, []).append(triangles_of(objs))
        if lod == 0 and kind in ("fractured", "deformed"):
            parts_by_kind[kind] = sorted({f"{o['Group']}-{s.material.name}" for o in objs for s in o.material_slots if o.get("Group")})
            if kind == "fractured":
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p]
                    if not po:
                        raise SystemExit(f"forge: piece {p} has nothing in it")
                    piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
    print(f"forge: {kind}: levels {counts} -> LODs {triangles[kind]} (the SDK's {limits}{', unlocked' if kind in unlocked else ''})")

# collision: the housing (the grinder's), the barrel, the head round the oculus (one hull), the front's cells as occupancy
# (the game's welder's whole 2.5 x 2.5 x 4 m), a mount face over the housing's back (nothing else reaches the block's faces)
shapes = [("Housing", *hull([(x, y, z) for x, z in ftturret.octagon(GR["RIM"], GR["RIM_CH"]) for y in (BACK, BASE_END)]))]
# (eight-sided: the SDK allows a 2.5 m block's colliders 80 points in all)
# (the barrel and the head one six-sided hull: a block this size's colliders may have 48 points in all, the housing's 16
# and the occupancy box's 8 among them)
(dy0, dr0), (dy1, dr1), dt = DISH
head = [(r * radial(30 + 60 * k).x, y, r * radial(30 + 60 * k).z) for k in range(6)
        for y, r in ((BASE_END, BARREL_R), (FACE, BARREL_R), (dy1 + dt, dr1 + LIP[2]), (min(FRONT - 0.02, Y_OC + OCULUS_R), 0.66))]
shapes.append(("Head", *hull(head)))
shapes.append(box_shape("occupancy_Front", (-HALF, BASE_END, -HALF), (HALF, FRONT, HALF)))   # (the drum's corners too)
MOUNTS = [("y-", -(GR["TUBE"] - 0.02), GR["TUBE"] - 0.02, -(GR["TUBE"] - 0.02), GR["TUBE"] - 0.02)]   # (the housing's whole back, as the grinder's)
for k, mount in enumerate(MOUNTS):
    q, t = quad(*mount)
    shapes.append(("Mountpoints_Collider" + (f".{k:03d}" if k else ""), q, t))
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
for kind in ("fractured", "deformed"):
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
               [box_shape(p, tuple(piece_boxes[p][0]), tuple(piece_boxes[p][1])) for p in PIECES])

# the block's cells, as the game counts them: every cell of the 0.25 m grid its collision reaches into
GRID = 0.25
cells = set()
for name, pts, tris in shapes:
    if name.startswith("Mountpoints"):
        continue
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    for ix in range(int(math.floor(lo[0] / GRID + 1e-6)), int(math.ceil(hi[0] / GRID - 1e-6))):
        for iy in range(int(math.floor(lo[1] / GRID + 1e-6)), int(math.ceil(hi[1] / GRID - 1e-6))):
            for iz in range(int(math.floor(lo[2] / GRID + 1e-6)), int(math.ceil(hi[2] / GRID - 1e-6))):
                cells.add((ix, iy, iz))
spans = [(min(c[i] for c in cells) * GRID, (max(c[i] for c in cells) + 1) * GRID) for i in range(3)]
if spans != [(-HALF, HALF), (BACK, FRONT), (-HALF, HALF)]:
    raise SystemExit(f"forge: the block's cells span {spans}, not the game's large welder's")


# ------------------------------------------------------------------------------------------------- icon and preview
def whole(level=0):
    """The block whole: its parts, the head and the oculus in their places (no fracture tags)."""
    clear()
    objs = housing_objects(level)
    for o in objs:
        o.pop("Piece", None)
    objs += head_objects(min(level, HEAD_LEVELS - 1), None)
    objs += oculus_objects(OCULUS_LEVELS[min(level, len(OCULUS_LEVELS) - 1)], Matrix.Translation((0, Y_OC, 0)) @ OCULUS_OWN)
    return objs


def camera(scene, ortho, frm, target):
    cam = scene.camera
    if cam is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.location = Vector(target) + Vector(frm)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def render_icon():
    objs = whole(0)
    scene = bpy.context.scene
    camera(scene, 6.4, (8.5, 7.0, 5.0), (0, 0.0, 0.0))
    cam = scene.camera   # (framed to the block's outline as the camera sees it, a margin round it)
    bpy.context.view_layer.update()
    to_cam = cam.matrix_world.inverted()
    pts = [to_cam @ (o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    x0, x1, y0, y1 = min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)
    cam.data.ortho_scale = s = 1.06 * max(x1 - x0, y1 - y0)
    cam.data.shift_x, cam.data.shift_y = (x0 + x1) / 2 / s, (y0 + y1) / 2 / s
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


def render_previews(folder):
    os.makedirs(folder, exist_ok=True)
    whole(0)
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(b.outputs["BSDF"], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        base = m.name.replace("_Subpart", "")
        col = COLOURS.get(base, (0.85, 0.65, 0.15, 1) if base.startswith("AtlasDecal") else (0.5, 0.5, 0.5, 1))
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = {CH: 1.0, D: 0.3, METAL: 0.9}.get(base, 0.5)
        b.inputs["Roughness"].default_value = {CH: 0.12, D: 0.5, METAL: 0.3}.get(base, 0.45)
        if base in (GLOW, "GlobeGlow"):
            b.inputs["Emission Color"].default_value = COLOURS[GLOW]
            b.inputs["Emission Strength"].default_value = 6.0
    scene = bpy.context.scene
    for name, rot, energy in (("Key", (50, 10, 140), 4.5), ("Fill", (60, -10, -40), 2.0), ("Rim", (-30, 0, 90), 2.5)):
        sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sun.data.energy = energy
        sun.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.color = (0.18, 0.19, 0.21)
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = False
    scene.render.resolution_x = scene.render.resolution_y = 900
    for name, frm, tgt, ortho in (("persp", (7.0, 6.5, 4.5), (0, 0.0, 0), 6.6), ("side", (9, 0, 0), (0, 0, 0), 5.0),
                                  ("top", (0, 0.001, 9), (0, 0, 0), 5.0), ("front", (0.0001, 9, 0.0), (0, 0, 0), 3.2),
                                  ("back", (2.5, -6, 2.5), (0, -1.2, 0), 4.0), ("tip", (1.5, 2.6, 1.0), (0, 1.3, -0.1), 1.9),
                                  ("under", (3.5, 3.5, -3.0), (0, 0.5, -0.3), 4.5)):
        camera(scene, ortho, frm, tgt)
        scene.render.filepath = os.path.join(folder, f"shipwelder_{name}.png")
        bpy.ops.render.render(write_still=True)


render_icon()
if PREVIEW:
    render_previews(PREVIEW)


def game(p):
    """Blender -> the game's model space."""
    return [round(p[0], 5), round(p[2], 5), round(-p[1], 5)]


layout = {
    "stem": STEM, "half": HALF, "back": BACK, "front": FRONT, "face": round(FACE, 4), "oculus_scale": OCULUS_SCALE,
    # (Blender (x, y, z); block space is game() + 0.125)
    "head": [0.0, round(FACE, 5), 0.0], "oculus": [0.0, round(Y_OC, 5), 0.0], "tip": [0.0, round(TIP, 5), 0.0],
    "zone": [0.0, ZONE[0], 0.0], "zone_radius": ZONE[1], "reach": REACH,
    "particles": [0.0, round((BACK + FACE) / 2, 4), 0.0], 
    "spin": list(SPIN), "oculus_spin": list(OCULUS_SPIN),
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": len(cells),
    "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cells)} cells, face {FACE:.3f}, oculus {Y_OC:.3f} (r {OCULUS_R:.3f}), beam from {TIP:.3f}, "
      f"welds a {ZONE[1]:g} m ball at {ZONE[0]:g}; triangles {triangles}, unlocked {unlocked} -> {OUT}")

