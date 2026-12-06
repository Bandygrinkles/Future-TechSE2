# Forges the Fixed Artillery Cannon's smaller sizes (night, the user: "lets also do a 5m fixed artillery gun and a small
# 2m fixed artillery gun; set the range to be 900m for both of them as well; use the 15m fixed howitzer model we did already,
# shrink it down and make them a bit more detailed, the decal placement seems a little random"; then: "for the 2m howitzer gun
# just use the barrel and keep it static so it doesn't recoil when it fires").
#
#   blender --background --factory-startup --python tools/fixed/forge_small_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon5 --size 5
#   blender --background --factory-startup --python tools/fixed/forge_small_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon2 --size 2
#
# --size 5: the 15 m howitzer (forge_fixed_artillery.py's parts, laid out in its metres) a third its size, 1.5 x 1.25 x 5 m, its gun
#   the part of its own that slides back as it fires; its plinth narrowed to the block; the game's small conveyor port (the
#   Gatling Cannon's, its real size) in its underside; more hardware (bolted cover plates on the cheeks, bolt rows along the
#   cradle, lifting eyes, tie-down lugs, bolts on the brake and the breech); its decals in ordered places (each in the middle of
#   a panel or a row, the same on both sides) instead of the 15 m's spread.
# --size 2: the howitzer's barrel only, all of it the block's own model (nothing moves): its breech ring as the body (0.5 m,
#   the Plasma Cannon's rear plate on its back, the Gatling Cannon's port in its underside, as the small fixed guns'), a dark
#   collar, the tube tapering to the double-baffle muzzle brake with its bourrelet and band; 0.5 x 0.5 x 2 m.
# Writes tools/fixed/artillery5.json or artillery2.json for make_fixed_guns.py.
# Coordinates: Blender Z up, +Y the block's front, metres.
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SIZE = None
if "--size" in argv:
    i = argv.index("--size")
    SIZE = argv[i + 1] if i + 1 < len(argv) else None
    del argv[i:i + 2]
if SIZE not in ("5", "2") or not argv:
    raise SystemExit("usage: blender --background --factory-startup --python tools/fixed/forge_small_artillery.py -- <out folder> --size 5|2")
OUT = os.path.abspath(argv[0])
os.makedirs(OUT, exist_ok=True)
STEM = "FixedArtilleryCannon" + SIZE
LAYOUT = os.path.join(HERE, f"artillery{SIZE}.json")

# ---- the 15 m howitzer's forge (its toolkit, its parts and their sizes), up to its own forging
BIG = os.path.join(HERE, "forge_fixed_artillery.py")
src = open(BIG, encoding="utf-8").read()
marker = '\nsdk = H["find_sdk_folder"]()\n'
if src.count(marker) != 1:
    raise SystemExit(f"forge: {BIG} isn't laid out as it was (no one '{marker.strip()}')")
A = {"__name__": "artillery_parts", "__file__": BIG}
saved = sys.argv
sys.argv = ["blender", "--", OUT]
try:
    exec(compile(src.split(marker)[0], BIG, "exec"), A)
finally:
    sys.argv = saved
F, H = A["F"], A["H"]
import ftrear  # noqa: E402
C, LEVELS, FAR = H["C"], F["LEVELS"], F["FAR"]
P, D, CH, GLOW = A["P"], A["D"], A["CH"], A["GLOW"]
new, placed, grown, moved, chamfered = A["new"], A["placed"], A["grown"], A["moved"], A["chamfered"]
PORT_SECTION = "ConveyorBottom01"   # (the Gatling Cannon's underside port's highlight section: its dummy's)
POCKET_DEPTH = 0.0315               # its pocket: the game's port reaches this far in from the face (forge_fixed_gun.py POCKET)
GATLING = ("Blocks", "GatlingCannon", "GatlingCannon", "200", "Models", "NonFractured")
GATLING_FILES = ("GatlingCannon.fbx", "GatlingCannon_LOD1.fbx", "GatlingCannon_LOD2.fbx")

if SIZE == "5":
    K = 1 / 3                        # the 15 m one's size, this many times
    HX = 0.75                        # the block's half width (its plinth narrowed to it: the 15 m one's 2.5 m a third is 0.83)
    HY = 2.5
    Z0, Z1 = -0.75, 0.5              # the block's underside and top (its cells; the model's top 0.45, a lifting eye)
    LIFT = Z0 + A["HZ"] * K          # (the layout's underside, -HZ, at the block's)
    PORT = (0.0, -2.0)               # its underside port's middle (x, y): under the plinth's back, where the breech recoils over
    DECAL_K = 1.0                    # the game's decals at their own size (the 15 m one's: twice)
    INTACT, PIECES, CRITICAL = A["INTACT"], A["PIECES"], A["CRITICAL"]
else:
    K, HX, HY, Z0, Z1, LIFT = 1.0, 0.25, None, -0.25, 0.25, 0.0
    DECAL_K = 0.6
    INTACT = "Fracture_04"
    PIECES = ["Fracture_01", "Fracture_02", "Fracture_03"]   # the body (breech, port); the tube's back half; its front and the brake
    CRITICAL = ["Fracture_01", "Fracture_03"]
SCALE = Matrix.Scale(K, 4)
F["ZS"] = LIFT                       # (every model moved up this far, after its size)
A["LIFT"] = LIFT                     # (the icon's aim)
base_realise = F["realise"]


def realise(c, segs, suffix="", group=None, props=None, dent=0.0, bare=False):
    """A part as the 15 m forge makes it, laid out in the 15 m one's metres and made K times its size (before its UVs, so the
    painted metal keeps its own scale); parts made at their real size (c.real: the conveyor port) as they are."""
    if K == 1.0 or getattr(c, "real", False):
        return base_realise(c, segs, suffix=suffix, group=group, props=props, dent=dent, bare=bare)
    xf = c.xf
    c.xf = SCALE if xf is None else SCALE @ xf
    try:
        return base_realise(c, segs, suffix=suffix, group=group, props=props, dent=dent * K, bare=bare)
    finally:
        c.xf = xf


A["realise"] = realise


def sdecal(decals, out, name, key, at, normal, right=None, piece="Fracture_03", scale=1.0):
    """One of the game's decals at DECAL_K x scale its own size (final), its middle at at (laid out in the 15 m one's metres for
    the 5 m size, real metres for the 2 m), half a millimetre off the face."""
    n = Vector(normal).normalized()
    here = []
    F["ftturret"]._decal(decals, here, name, key, tuple(Vector(at) + n * (0.0005 / K)), tuple(n), right, "base", piece, DECAL_K * scale / K)
    out += [placed(C(*e[:4], e[4], e[5], e[6], e[7]), None) for e in here]


def bolt(name, at, r, h, normal, piece, keep=0):
    return new(name, H["hexagon_bolt"](at, r, h, normal), CH, piece, keep)


def load_bottom_port(sdk):
    """The Gatling Cannon's underside conveyor port (the game's own meshes: its yellow frame and handle, its face on the conveyor
    atlas) where it sits in its model (its body's underside at z -0.25, its middle at x 0, y 0), at its first three levels (the
    farthest of ours its plainest): ({material: [level data, ...]}, its frame's outline across its face (x, y))."""
    folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", *GATLING)
    found, outline = {}, []
    for lod, f in enumerate(GATLING_FILES):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, f))
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            names = [s.material.name.split(".")[0] if s.material else "" for s in o.material_slots]
            if not any(n in ("PaintedMetalYellow", "ConveyorsAtlas") for n in names):
                continue
            me, m = o.data, o.matrix_world
            pts = [m @ v.co for v in me.vertices]
            if max(p.z for p in pts) >= -0.2:   # (its back port: not ours)
                continue
            uv = me.uv_layers[0]
            flip = m.to_3x3().determinant() < 0
            for slot, name in enumerate(names):
                polys = [p for p in me.polygons if p.material_index == slot]
                if not polys:
                    continue
                d = found.setdefault(name, [None] * (FAR + 1))[lod] or {"verts": [], "faces": [], "uvs": [], "smooth": []}
                used = sorted({v for p in polys for v in p.vertices})
                base = len(d["verts"])
                remap = {v: base + i for i, v in enumerate(used)}
                d["verts"] += [tuple(pts[v]) for v in used]
                for p in polys:
                    idx, t = [remap[v] for v in p.vertices], [tuple(uv.data[li].uv) for li in p.loop_indices]
                    if flip:
                        idx.reverse(); t.reverse()
                    d["faces"].append(idx); d["uvs"].append(t); d["smooth"].append(p.use_smooth)
                found[name][lod] = d
                if lod == 0 and name == "PaintedMetalYellow":
                    outline += [(pts[v].x, pts[v].y) for v in used]
    if set(found) != {"PaintedMetalYellow", "ConveyorsAtlas"} or any(not lv[0] or not lv[1] or not lv[2] for lv in found.values()):
        raise SystemExit(f"forge: the game's Gatling Cannon's underside port isn't as it was ({ {k: [bool(x) for x in v] for k, v in found.items()} })")
    for lv in found.values():
        lv[3] = lv[2]
    hull = F["ftturret"].convex_hull_2d(outline)
    if max(max(abs(x), abs(y)) for x, y in hull) > 0.205:
        raise SystemExit(f"forge: the game's underside port isn't the size it was ({hull})")
    return found, hull


def level_mesh(levels):
    """A mesh given as data (the game's port's) at each of the forge's levels (forge_fixed_gun.py mesh_data's way)."""
    def b(bm, segs):
        d = levels[LEVELS.index(segs) if segs in LEVELS else FAR]
        if not d:
            return []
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


def port_parts(port, at):
    """The port's meshes (real size) with their face at the block's underside, their middle at at (x, y)."""
    levels, _ = port
    xf = Matrix.Translation((at[0], at[1], Z0 + 0.25 - LIFT))   # (its face at z -0.25 in the gatling; every model moves up LIFT)
    out = []
    for material, lv in sorted(levels.items()):
        c = C(f"PortBottom{material}", level_mesh(lv), material, "base", "Fracture_01", 2 if SIZE == "5" else 3, {"SECTION": PORT_SECTION})
        c.real = True
        out.append(placed(c, xf))
    return out


# ============================================================================================================ the 5 m size
def gun_parts5(decals):
    """The gun (the part that slides back), the 15 m one's without its decals; bolts on its brake's top and its breech's sides;
    its decals in their places: one hazard stripe across the breech's top and a caution label on each of its sides, a serial on
    each side of the tube between its bourrelet and band, chevrons pointing ahead on the tube by the brake and on the brake."""
    g = "Fracture_04"
    cs = [c for c in A["gun_parts"](decals) if not c.name.startswith("Decal")]
    b0, b1 = A["BRAKE"]
    hw, hh = A["BRAKE_HALF"]
    for i, (x, y) in enumerate(((-0.22, b0 + 0.26), (0.22, b0 + 0.26), (-0.22, b1 - 0.13), (0.22, b1 - 0.13))):
        cs.append(bolt(f"BrakeBolt{i}", (x, y, hh), 0.035, 0.02, (0, 0, 1), g))
    r0, r1 = A["BREECH"]
    bw, bh = A["BREECH_HALF"]
    for s in (-1, 1):
        for i, (y, z) in enumerate(((r0 + 0.20, 0.35), (r1 - 0.20, 0.35), (r0 + 0.20, -0.35), (r1 - 0.20, -0.35))):
            cs.append(bolt(f"BreechSideBolt{'LR'[(s + 1) // 2]}{i}", (s * bw, y, z), 0.035, 0.02, (s, 0, 0), g))
    mid = (r0 + r1) / 2
    sdecal(decals, cs, "DecalBreechStripes", "hazard_stripes", (0, mid, bh), (0, 0, 1), (1, 0, 0), g)
    for s in (-1, 1):
        sdecal(decals, cs, f"DecalBreechCaution{'LR'[(s + 1) // 2]}", "label_caution", (s * bw, mid, 0.0), (s, 0, 0), None, g)
    y = (A["BOURRELET"][1] + A["BAND"][0]) / 2
    r = A["tube_r"](y)
    for s in (-1, 1):
        sdecal(decals, cs, f"DecalTubeSerial{'LR'[(s + 1) // 2]}", "label_serial", (s * r, y, 0.0), (s, 0, 0), (0, s, 0), g)
    y = (A["BAND"][1] + b0) / 2
    sdecal(decals, cs, "DecalTubeChevrons", "chevrons", (0, y, A["tube_r"](y)), (0, 0, 1), (0, 1, 0), g)
    sdecal(decals, cs, "DecalBrakeChevrons", "chevrons", (0, (A["PORTS"][0][0] + A["PORTS"][1][0]) / 2, hh), (0, 0, 1), (0, 1, 0), g, 1.5)
    return cs


def base_parts5(port, decals):
    """The still parts, as the 15 m one's (forge_fixed_artillery.py base_parts) with the plinth narrowed to the block and the
    small port in its underside, more hardware, and its decals in order (see above)."""
    cs = []
    HZ, HY_, PLINTH_TOP = A["HZ"], A["HY"], A["PLINTH_TOP"]
    hx = HX / K   # (the block's half width in the layout's metres)
    top = PLINTH_TOP + 0.06
    # ---- the deck mount (Fracture_01): the plinth, its port in its underside, bolts along its sides, a tie-down lug at each corner
    plinth = [(-hx, -HY_), (hx, -HY_), (hx, -0.95), (hx - 0.35, -0.60), (-hx + 0.35, -0.60), (-hx, -0.95)]
    pocket = [(x / K, y / K) for x, y in grown(port[1], 0.0008)]
    cut = moved(H["prism_z"](pocket, -0.05, POCKET_DEPTH / K + 0.002), Matrix.Translation((PORT[0] / K, PORT[1] / K, -HZ)))
    cs.append(new("Plinth", H["carved"](H["prism_z"](plinth, -HZ, PLINTH_TOP), [cut]), P, "Fracture_01", 2))
    cs.append(new("PlinthPlain", H["prism_z"](plinth, -HZ + 0.003 / K, PLINTH_TOP), P, "Fracture_01", 3, first=3))
    cs.append(new("PlinthBevel", H["loft3"]([grown(plinth, -0.02), grown(plinth, -0.10)], [PLINTH_TOP, top]), P, "Fracture_01", 2))
    cs += port_parts(port, PORT)
    for i in range(9):
        y = -7.15 + i * 0.75
        for s in (-1, 1):
            cs.append(bolt(f"PlinthBolt{i}{'LR'[(s + 1) // 2]}", (s * (hx - 0.20), y, top), 0.045, 0.03, (0, 0, 1), "Fracture_01"))
    for k, (x, y) in enumerate(((-1.75, -6.775), (1.75, -6.775), (-1.75, -1.525), (1.75, -1.525))):
        cs.append(new(f"Lug{k}", H["cbox"]((x - 0.16, y - 0.16, top), (x + 0.16, y + 0.16, top + 0.12)), D, "Fracture_01", 2))
        cs.append(new(f"LugRing{k}", H["tube"]((x, y, top + 0.215), 0.11, 0.06, 0.06, axis="Y", segs_scale=0.5), CH, "Fracture_01", 1))
    zs = (-HZ + PLINTH_TOP) / 2
    for s in (-1, 1):
        side = "LR"[(s + 1) // 2]
        for k, y in enumerate((-6.75, -1.35)):   # (hazard stripes at both ends of each side, a serial in its middle)
            sdecal(decals, cs, f"DecalPlinthStripes{side}{k}", "hazard_stripes", (s * hx, y, zs), (s, 0, 0), None, "Fracture_01")
        sdecal(decals, cs, f"DecalPlinthSerial{side}", "label_serial", (s * hx, -4.05, zs), (s, 0, 0), None, "Fracture_01")
    for name, key, x in (("StripesL", "hazard_stripes", -1.0), ("Mainframe", "label_mainframe", 0.0), ("StripesR", "hazard_stripes", 1.0)):
        sdecal(decals, cs, f"DecalPlinthFront{name}", key, (x, -0.60, zs), (0, 1, 0), None, "Fracture_01")
    sdecal(decals, cs, "DecalPlinthBack", "label_serial", (0.0, -HY_, zs), (0, -1, 0), None, "Fracture_01")
    for k, x in enumerate((-0.69, 0.0, 0.69)):   # (the breech recoils over the deck behind the carriage: a row of stripes, end to end)
        sdecal(decals, cs, f"DecalDeckStripes{k}", "hazard_stripes", (x, -6.80, top), (0, 0, 1), (1, 0, 0), "Fracture_01")
    # ---- the carriage (Fracture_02): the 15 m one's (its cheeks, trunnions and hubs), a bolted cover plate on each cheek
    cs += carriage_and_cradle(decals)
    return cs


def carriage_and_cradle(decals):
    """The 15 m one's carriage (Fracture_02) and cradle (Fracture_03), as forge_fixed_artillery.py base_parts makes them, without
    its decals; and ours: cover plates on the cheeks, bolt rows along the cradle's side plates, lifting eyes on its front block."""
    whole = A["base_parts"](FAKE_PORT, decals)
    cs = [c for c in whole if c.piece in ("Fracture_02", "Fracture_03") and not c.name.startswith("Decal")]
    ty, tz = A["TRUNNION"]
    for s in (-1, 1):
        side = "LR"[(s + 1) // 2]
        x1 = s * 1.16
        lo, hi = sorted((x1, x1 + s * 0.04))
        cs.append(new(f"CheekPlate{side}", H["cbox"]((lo, -4.40, -1.05), (hi, -2.60, -0.50)), D, "Fracture_02", 2))
        for i, (y, z) in enumerate((y, z) for y in (-4.25, -2.75) for z in (-0.95, -0.60)):
            cs.append(bolt(f"CheekPlateBolt{side}{i}", (hi if s > 0 else lo, y, z), 0.035, 0.02, (s, 0, 0), "Fracture_02"))
        sdecal(decals, cs, f"DecalCheekCaution{side}", "label_caution", (hi if s > 0 else lo, -3.50, -0.775), (s, 0, 0), None, "Fracture_02")
        sdecal(decals, cs, f"DecalCarriageStrip{side}", "strip_marked", (s * 1.40, -3.70, -1.62), (s, 0, 0), None, "Fracture_02")
    c0, c1 = A["CRADLE"]
    half = A["CRADLE_HALF"]
    for s in (-1, 1):
        side = "LR"[(s + 1) // 2]
        x = s * half
        ys = [c0 + 0.20 + 0.5 * k for k in range(13)]
        for k, y in enumerate(ys):   # (a row along the top of each side plate, the length of it)
            cs.append(bolt(f"CradleBoltTop{side}{k}", (x, y, 0.40), 0.035, 0.02, (s, 0, 0), "Fracture_03"))
        for k, y in enumerate(y for y in ys if y > -1.90):   # (and along its bottom ahead of the cheeks)
            cs.append(bolt(f"CradleBoltLow{side}{k}", (x, y, -0.56), 0.035, 0.02, (s, 0, 0), "Fracture_03"))
        sdecal(decals, cs, f"DecalCradleStripes{side}", "hazard_stripes", (x, -0.80, 0.26), (s, 0, 0))   # (over the middle hole)
        sdecal(decals, cs, f"DecalCradleSerial{side}", "label_serial", (x, -0.80, -0.44), (s, 0, 0))     # (under it)
        sdecal(decals, cs, f"DecalCradlePlate{side}", "label_plate", (x, 1.00, -0.08), (s, 0, 0))        # (on the front panel)
        rx, rz, rr = A["RECUP"][0]
        n = Vector((s * 0.5, 0, math.sqrt(0.75)))
        sdecal(decals, cs, f"DecalRecuperator{side}", "label_serial", tuple(Vector((s * rx, -0.80, rz)) + n * rr), tuple(n), (0, s, 0))
    for s in (-1, 1):   # (two lifting eyes on the front block's top)
        x = s * 0.40
        cs.append(new(f"LiftEyeBase{'LR'[(s + 1) // 2]}", H["cbox"]((x - 0.10, 1.38, 0.86), (x + 0.10, 1.54, 0.93)), D, "Fracture_03", 2))
        cs.append(new(f"LiftEye{'LR'[(s + 1) // 2]}", H["tube"]((x, 1.46, 1.02), 0.10, 0.055, 0.05, axis="X", segs_scale=0.5), CH, "Fracture_03", 1))
    sdecal(decals, cs, "DecalCylinderCover", "hazard_stripes", (0, c0 - 0.05, 0.685), (0, -1, 0))
    sdecal(decals, cs, "DecalFrontStripes", "hazard_stripes", (0, c1, 0.68), (0, 1, 0))
    sdecal(decals, cs, "DecalFrontWarning", "label_hv_hazard", (0, c1, -0.80), (0, 1, 0))
    return cs


def outline5(kind):
    """The farthest levels (the 15 m one's, its plinth the block's width)."""
    out = []
    hx = HX / K - 0.05
    if kind in ("base", "pieces"):
        out.append(new("OutlineBase", H["cbox"]((-hx, -7.45, -A["HZ"]), (hx, -0.65, A["PLINTH_TOP"])), P, "Fracture_01", 9))
        side = ((-5.50, A["PLINTH_TOP"]), (-1.90, A["PLINTH_TOP"]), (A["CRADLE"][1], -1.10), (A["CRADLE"][1], 0.85), (-5.50, 0.85))
        out.append(new("OutlineCradle", H["solid"]([(x, y, z) for x in (-0.95, 0.95) for y, z in side]), P, "Fracture_03", 9))
    if kind in ("gun", "pieces"):
        r = 0.36
        bar = [(r, 0.0), (0.0, r), (-r, 0.0), (0.0, -r)]
        out.append(new("OutlineGun", H["loft_y"](bar, A["BREECH"][0], [(x * 0.85, z * 0.85) for x, z in bar], A["BRAKE"][1]), P, "Fracture_04", 9))
    return out


# ============================================================================================================ the 2 m size
KB = 0.25 / A["BREECH_HALF"][1]      # the breech ring as the body: the 15 m one's this many times (0.5 m tall)
BODY = (-0.25, 0.25)                 # the body (y)
BODY_X = 0.242                       # its half width (its side panels out to the block's side)
COLLAR = (0.25, 0.29)                # a dark collar ahead of it (the 15 m breech's, KB times)
JACKET = (0.29, 0.40, 0.44, 0.105)   # a thicker jacket round the tube's back: from, to, its shoulder's end, its radius
VIS = A["CRADLE"][1]                 # the 15 m tube as it's seen: from its cradle's front (to its brake's front, ours at END)
END = 1.73
KT = (END - COLLAR[1]) / (A["BRAKE"][1] - VIS)   # the tube and the brake: the 15 m one's this many times (0.248)
BRAKE2 = (END - (A["BRAKE"][1] - A["BRAKE"][0]) * KT, END)
BORE2 = A["BORE_R"] * KT
MUZZLE2 = END + (A["MUZZLE"] - A["BRAKE"][1]) * KT


def at15(y):
    """Where the 15 m one's tube's y is along ours."""
    return COLLAR[1] + (y - VIS) * KT


def tube2_r(y):
    """The tube's radius at y: the 15 m one's there, KT times."""
    return A["tube_r"](VIS + (y - COLLAR[1]) / KT) * KT


def parts2(port, decals):
    """The 2 m size: the barrel on its breech ring, all still (see the top)."""
    cs = []
    b = "Fracture_01"
    lo, hi = BODY
    # ---- the body (Fracture_01): the breech ring 0.5 m across, the port in its underside, the rear plate on its back, bolts
    ring = chamfered(BODY_X, 0.25, 0.04)   # (its sides 8 mm in: a bolted panel on each reaches the block's side)
    pocket = H["prism_z"](grown(port[1], 0.0008), -0.27, -0.25 + POCKET_DEPTH + 0.0005)
    cs.append(new("Breech", H["carved"](H["loft_y"](ring, lo, ring, hi), [pocket]), P, b, 2))
    plain = chamfered(BODY_X, 0.2495, 0.04, 0.0005)   # (further off: its underside a millimetre in over the port's face)
    cs.append(new("BreechPlain", H["loft_y"](plain, lo, plain, hi), P, b, 3, first=3))
    cs += port_parts(port, (0.0, 0.0))
    rear = Matrix.Translation((0, lo, 0)) @ Matrix.Scale(A["REAR_K"] * KB, 4)
    for name, build, material, keep in ftrear.parts(ftrear.ION_R, 0.0, P, D, CH, band=False):
        cs.append(new(f"Breech{name}", moved(build, rear), material, b, keep + 1))
    for i, (x, z) in enumerate(((-0.19, 0.19), (0.19, 0.19), (-0.19, -0.19), (0.19, -0.19))):
        cs.append(bolt(f"BreechBolt{i}", (x * BODY_X / 0.25, lo - 0.001, z), 0.0146, 0.0085, (0, -1, 0), b))
        cs.append(bolt(f"FrontBolt{i}", (x * BODY_X / 0.25, hi + 0.001, z), 0.0146, 0.0085, (0, 1, 0), b))
    for s in (-1, 1):   # (a dark panel on each side, bolted at its corners; a caution label over a serial in its middle)
        side = "LR"[(s + 1) // 2]
        x0, x1 = sorted((s * BODY_X, s * 0.25))
        cs.append(new(f"SidePanel{side}", H["cbox"]((x0, -0.17, -0.14), (x1, 0.17, 0.14)), D, b, 2))
        for i, (y, z) in enumerate(((-0.145, 0.115), (0.145, 0.115), (-0.145, -0.115), (0.145, -0.115))):
            cs.append(bolt(f"SidePanelBolt{side}{i}", (s * 0.25, y, z), 0.0110, 0.0065, (s, 0, 0), b))
        sdecal(decals, cs, f"DecalBodyCaution{side}", "label_caution", (s * 0.25, 0.0, 0.035), (s, 0, 0), None, b)
        sdecal(decals, cs, f"DecalBodySerial{side}", "label_serial", (s * 0.25, 0.0, -0.035), (s, 0, 0), None, b)
    sdecal(decals, cs, "DecalBodyStripes", "hazard_stripes", (0.0, -0.08, 0.25), (0, 0, 1), (1, 0, 0), b)
    sdecal(decals, cs, "DecalBodyPlate", "label_plate", (0.0, 0.13, 0.25), (0, 0, 1), (1, 0, 0), b)
    # ---- the barrel: a dark collar, a jacket round the tube's back and its shoulder, the tube with its bourrelet and band (the
    # 15 m one's as seen ahead of its cradle, KT times; its back half Fracture_02, the rest Fracture_03)
    cs.append(new("Collar", H["cyl"]((0, sum(COLLAR) / 2, 0), 0.21, COLLAR[1] - COLLAR[0], axis="Y"), D, "Fracture_02", 2))
    j0, j1, j2, rj = JACKET
    cs.append(new("Jacket", H["cyl"]((0, (j0 + j1) / 2, 0), rj, j1 - j0, axis="Y"), P, "Fracture_02", 9))
    cs.append(new("JacketRing", H["tube"]((0, j1 - 0.012, 0), rj + 0.006, rj - 0.01, 0.016, axis="Y"), D, "Fracture_02", 2))
    cs.append(new("Shoulder", H["cyl"]((0, (j1 + j2) / 2, 0), rj, j2 - j1, axis="Y", radius2=tube2_r(j2)), P, "Fracture_02", 9))
    split = 0.86
    cs.append(new("Tube0", H["cyl"]((0, (j2 + split) / 2, 0), tube2_r(j2), split - j2, axis="Y", radius2=tube2_r(split)), P, "Fracture_02", 9))
    cs.append(new("Tube1", H["cyl"]((0, (split + BRAKE2[0]) / 2, 0), tube2_r(split), BRAKE2[0] - split, axis="Y",
                                    radius2=tube2_r(BRAKE2[0])), P, "Fracture_03", 9))
    for name, (ya, yb, r), keep in (("Bourrelet", A["BOURRELET"], 3), ("Band", A["BAND"], 2)):
        y_a, y_b = at15(ya), at15(yb)
        cs.append(new(name, H["cyl"]((0, (y_a + y_b) / 2, 0), r * KT, y_b - y_a, axis="Y"), D, "Fracture_02" if y_b < split else "Fracture_03", keep))
    # ---- the muzzle brake (Fracture_03): the 15 m one's, KT times
    b0, b1 = BRAKE2
    hw, hh = A["BRAKE_HALF"][0] * KT, A["BRAKE_HALF"][1] * KT
    body = H["loft_y"](chamfered(hw, hh, 0.09 * KT), b0 + 0.12 * KT, chamfered(hw, hh, 0.09 * KT), b1)
    ports = [(b0 + (y - A["BRAKE"][0]) * KT, hl * KT, ph * KT) for y, hl, ph in A["PORTS"]]
    cutters = [A["through_x"](y, hl, ph, 0.05 * KT) for y, hl, ph in ports] + [H["cyl"]((0, (b0 + b1) / 2, 0), BORE2, 1.0, axis="Y")]
    cs.append(new("Brake", H["carved"](body, cutters), P, "Fracture_03", 9))
    cs.append(new("BrakeCollar", H["tube"]((0, b0 + 0.07 * KT, 0), 0.30 * KT, 0.20 * KT, 0.14 * KT, axis="Y"), D, "Fracture_03", 2))
    cs.append(new("BrakeFace", H["tube"]((0, b1 + 0.001, 0), 0.24 * KT, BORE2, 0.002, axis="Y", inner=False), D, "Fracture_03", 1))
    cs.append(new("Bore", H["cyl"]((0, b0 + 0.004, 0), BORE2 + 0.002, 0.005, axis="Y"), D, "Fracture_03", 2))
    for i, (x, y) in enumerate(((-0.05, b0 + 0.06), (0.05, b0 + 0.06), (-0.05, b1 - 0.03), (0.05, b1 - 0.03))):
        cs.append(bolt(f"BrakeBolt{i}", (x, y, hh), 0.009, 0.005, (0, 0, 1), "Fracture_03"))
    # ---- its decals (the 5 m one's places): a serial on each side of the tube between its bourrelet and band, chevrons pointing
    # ahead on the tube between the band and the brake and on the brake's top
    y = (at15(A["BOURRELET"][1]) + at15(A["BAND"][0])) / 2
    for s in (-1, 1):
        sdecal(decals, cs, f"DecalTubeSerial{'LR'[(s + 1) // 2]}", "label_serial", (s * tube2_r(y), y, 0.0), (s, 0, 0), (0, s, 0), "Fracture_03")
    y = (at15(A["BAND"][1]) + b0) / 2
    sdecal(decals, cs, "DecalTubeChevrons", "chevrons", (0, y, tube2_r(y)), (0, 0, 1), (0, 1, 0), "Fracture_03")
    sdecal(decals, cs, "DecalBrakeChevrons", "chevrons", (0, (ports[0][0] + ports[1][0]) / 2, hh), (0, 0, 1), (0, 1, 0), "Fracture_03", 1.2)
    return cs


def outline2():
    """The farthest level: the body a box, the barrel a four-sided bar."""
    r = 0.09
    bar = [(r, 0.0), (0.0, r), (-r, 0.0), (0.0, -r)]
    return [new("OutlineBody", H["cbox"]((-0.249, -0.25, -0.249), (0.249, 0.25, 0.25)), P, "Fracture_01", 9),
            new("OutlineBarrel", H["loft_y"](bar, COLLAR[0], [(x * 0.7, z * 0.7) for x, z in bar], BRAKE2[1]), P, "Fracture_03", 9)]


def build_level2(kind, level):
    """kind: base (whole), fractured, deformed (in its pieces)."""
    F["clear"]()
    pieces = kind != "base"
    if level == FAR:
        return [o for c in outline2() for o in [realise(c, 8, group=INTACT, bare=pieces)] if o]
    out = []
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        o = realise(c, LEVELS[level], group=None if pieces else INTACT, dent=0.008 if kind == "deformed" else 0.0)
        if o:
            out.append(o)
    return out


# ============================================================================================================ the forge
sdk = H["find_sdk_folder"]()
port = load_bottom_port(sdk)
decals = F["ftdecal"].load(sdk)
FAKE_PORT = H["load_port"](sdk) if SIZE == "5" else None   # (the 15 m one's parts need its large port: its plinth isn't used)
if SIZE == "5":
    gun = gun_parts5(decals)
    cs = base_parts5(port, decals)
    A["gun"], A["cs"], A["outline"] = gun, cs, outline5
    names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "oculus": f"{STEM}_Oculus"}
else:
    gun = []
    cs = parts2(port, decals)
    A["gun"], A["cs"] = gun, cs
    names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed"}
dupes = sorted({c.name for c in cs + gun if sum(1 for d in cs + gun if d.name == c.name) > 1})
if dupes:
    raise SystemExit(f"forge: parts named alike: {dupes}")
parts_by_kind, materials, triangles, plans, unlocked = {}, {}, {}, {}, []
piece_boxes = {}
for kind, base_name in names.items():
    k = "gun" if kind == "oculus" else kind
    last = A["GUN_LEVELS"] - 1 if k == "gun" else FAR
    level_of = (lambda lv: A["build_level"](k, lv)) if SIZE == "5" else (lambda lv: build_level2(k, lv))
    counts = []
    for level in range(last + 1):
        objs = level_of(level)
        counts.append(F["triangles_of"](objs))
        if level == 0:
            lo, hi = F["bounds_box"](objs)
    count, limits, surface = H["sdk_plan"](lo, hi, counts[0], kind in ("fractured", "deformed"))
    chosen = [0]
    if kind == "oculus" or counts[0] > limits[0]:
        chosen = list(range(last + 1))
        unlocked.append(kind)
    else:
        for limit in limits[1:]:
            level = chosen[-1] + 1
            while level <= last and (counts[level] > limit or counts[level] == 0):
                level += 1
            if level > last:
                chosen = list(range(last + 1))
                unlocked.append(kind)
                break
            chosen.append(level)
    if any(counts[level] == 0 for level in chosen):
        raise SystemExit(f"forge: the {kind} model would have an empty level (the game's renderer asserts on one): {counts}")
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "counts": counts, "size": [round(v, 4) for v in (hi - lo)]}
    for f in os.listdir(OUT):   # (stale detail levels of an earlier forge)
        if f.startswith(base_name + "_LOD") and f.endswith((".fbx", ".fbx.meta")):
            os.remove(os.path.join(OUT, f))
    for lod, level in enumerate(chosen):
        objs = level_of(level)
        materials.setdefault(kind, {})[str(lod)] = sorted({s.material.name for o in objs for s in o.material_slots})
        triangles.setdefault(kind, []).append(F["triangles_of"](objs))
        if lod == 0:
            parts = set()
            for o in objs:
                grp = o.get("Group")
                if grp:
                    for s in o.material_slots:
                        parts.add(f"{grp}-{s.material.name}")
            parts_by_kind[kind] = sorted(parts)
            if kind == "fractured":
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p and not o.name.startswith("Port")]
                    if not po:
                        raise SystemExit(f"forge: piece {p} has nothing in it")
                    piece_boxes[p] = F["bounds_box"](po)
        F["export_fbx"](os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
    print(f"forge: {kind}: levels {counts} -> LODs {triangles[kind]} (the SDK's {limits}{', unlocked' if kind in unlocked else ''})")

# --------------------------------------------------------------------------------------------------------- collision
box = lambda name, lo, hi: (name, *H["hull"](H["box_points"](Vector(lo), Vector(hi))))   # noqa: E731  (in the block's metres)


def quad(face, a0, a1, b0, b1):
    """A mount face (Mountpoints_Collider): a rectangle on one of the block's faces, its triangles facing out."""
    at = {"x+": HX, "x-": -HX, "y-": BODY[0] if SIZE == "2" else -HY, "z-": Z0, "z+": Z1}[face]
    if face[0] == "x":
        pts = [(at, a, b) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
    elif face[0] == "y":
        pts = [(a, at, b) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
    else:
        pts = [(a, b, at) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
    n = Vector(pts[1]) - Vector(pts[0])
    m = Vector(pts[3]) - Vector(pts[0])
    out = {"x+": (1, 0, 0), "x-": (-1, 0, 0), "y-": (0, -1, 0), "z-": (0, 0, -1), "z+": (0, 0, 1)}[face]
    tris = [0, 1, 2, 0, 2, 3] if n.cross(m).dot(Vector(out)) > 0 else [0, 2, 1, 0, 3, 2]
    return pts, tris


if SIZE == "5":
    L = lambda v: v * K   # noqa: E731
    Z = lambda z: z * K + LIFT   # noqa: E731
    BR, CR, BK = A["BREECH"], A["CRADLE"], A["BRAKE"]
    shapes = [box("Plinth", (-HX, -HY, Z0), (HX, L(-0.50), Z(-2.00))),
              box("Carriage", (L(-1.50), L(-5.50), Z(-2.00)), (L(1.50), L(-1.75), Z(0.50))),
              box("Cradle", (L(-0.75), L(CR[0]), Z(-1.25)), (L(0.75), L(CR[1]), Z(1.00))),
              box("Breech", (L(-0.50), L(BR[0] - A["RECOIL"] - 0.05), Z(-0.50)), (L(0.50), L(CR[0]), Z(0.50))),
              box("Gun", (L(-0.40), L(CR[1]), Z(-0.35)), (L(0.40), L(BK[1]), Z(0.35)))]
    mounts = [quad("z-", -HX + 0.02, HX - 0.02, -HY + 0.02, L(-0.55))]
else:
    shapes = [box("Body", (-0.25, BODY[0], -0.25), (0.25, COLLAR[1], 0.25)),
              box("Barrel", (-0.105, COLLAR[1], -0.105), (0.105, BRAKE2[1], 0.105))]
    e = 0.23
    mounts = [quad("y-", -e, e, -e, e), quad("z-", -e, e, BODY[0] + 0.02, BODY[1] - 0.02), quad("z+", -e, e, BODY[0] + 0.02, BODY[1] - 0.02),
              quad("x+", BODY[0] + 0.02, BODY[1] - 0.02, -e, e), quad("x-", BODY[0] + 0.02, BODY[1] - 0.02, -e, e)]
collider_points = sum(len(p) for n, p, t in shapes)
for k, (pts, tris) in enumerate(mounts):
    shapes.append(("Mountpoints_Collider" + (f".{k:03d}" if k else ""), pts, tris))
H["write_gltf"](os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
for kind in ("fractured", "deformed"):
    H["write_gltf"](os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
                    [(p, *H["hull"](H["box_points"](*piece_boxes[p]))) for p in PIECES])

# the block's cells, as the game counts them (each cell of the 0.25 m grid a shape reaches into)
CELL, eps = 0.25, 1e-4
cells = set()
for name, pts, tris in shapes:
    if name.startswith("Mountpoints"):
        continue
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    for ix in range(math.floor(lo[0] / CELL + eps), math.ceil(hi[0] / CELL - eps)):
        for iy in range(math.floor(lo[1] / CELL + eps), math.ceil(hi[1] / CELL - eps)):
            for iz in range(math.floor(lo[2] / CELL + eps), math.ceil(hi[2] / CELL - eps)):
                cells.add((ix, iy, iz))
F["ftforge"].one_island(cells)
span = [(min(c[i] for c in cells) * CELL, (max(c[i] for c in cells) + 1) * CELL) for i in range(3)]
want = [(-HX, HX), (-HY, HY), (Z0, Z1)] if SIZE == "5" else [(-0.25, 0.25), (BODY[0], 1.75), (Z0, Z1)]
if span != want:
    raise SystemExit(f"forge: the block's cells span {span}, not {want}")

# ------------------------------------------------------------------------------------------------------------- the icon
DECAL_PREVIEW = {"AtlasDecal_Parts02": (0.95, 0.45, 0.05, 1), "AtlasDecal_Stickers01": (0.95, 0.85, 0.05, 1),
                 "AtlasDecal_Stickers02": (0.10, 0.55, 1.00, 1)}   # (the views' decals, bright: Blender has no atlas here)


def render_icon(path, eye, scale, target, size=200, decals=False):
    """forge_fixed_artillery.py's (its parts at their nearest level, an orthographic look at target from target + eye)."""
    F["clear"]()
    for c in cs + gun:
        if c.first == 0 and (decals or not c.material.startswith("AtlasDecal")):
            realise(c, LEVELS[0], bare=True)
    for m in bpy.data.materials:
        for name, colour in DECAL_PREVIEW.items():
            if m.name.startswith(name):
                m.diffuse_color = colour
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = scale
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector(target)
    cam.location = target + Vector(eye)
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
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if SIZE == "5":   # (the 15 m one's look, a third its size; targets in the block's metres)
    render_icon(os.path.join(OUT, f"{STEM}_200.png"), (16.0 * K, 12.0 * K, 9.0 * K), 15.5 * K, (0, 0.1, -0.15))
    views = (("side", (10, 0, 0), 5.2, (0, 0, -0.1)), ("back", (4, -6.7, 3), 5, (0, -0.67, -0.25)), ("front", (3, 7.3, 2), 5, (0, 0, -0.25)),
             ("breech", (2, -3, 1.4), 2.2, (0, -1.83, -0.2)), ("brake", (1.7, 1.4, 0.9), 1.1, (0, 2.27, 0.08)),
             ("cradle", (2.7, 1, 1.7), 2.9, (0, -0.67, -0.1)), ("top", (0.01, 0, 10), 5.2, (0, 0, 0)), ("under", (2, -2, -4), 3, (0, -1.5, -0.6)),
             ("cheek", (3, -0.6, 0.4), 1.6, (0.4, -1.1, -0.35)))
else:
    render_icon(os.path.join(OUT, f"{STEM}_200.png"), (2.9, 2.2, 1.6), 2.3, (0, 0.72, -0.02))
    views = (("side", (5, 0.75, 0), 2.2, (0, 0.75, 0)), ("back", (1.6, -1.8, 1.0), 1.0, (0, -0.1, 0)), ("front", (1.0, 3.2, 0.7), 1.0, (0, 1.4, 0)),
             ("top", (0.01, 0.75, 5), 2.2, (0, 0.75, 0)), ("under", (1.2, 0.2, -1.8), 1.1, (0, 0.0, -0.1)), ("brake", (0.5, 2.3, 0.35), 0.5, (0, 1.6, 0)))
if os.environ.get("FORGE_VIEWS"):   # (looks from other sides, for checking it: FORGE_VIEWS=<folder>)
    for name, eye, scale, aim in views:
        render_icon(os.path.join(os.environ["FORGE_VIEWS"], f"artillery{SIZE}_{name}.png"), eye, scale, aim, 900, decals=True)

# ------------------------------------------------------------------------------------------------------------- the layout
if SIZE == "5":
    layout = {
        "gun": "artillery5", "stem": STEM, "glow": GLOW, "size": "large", "half": HX, "front": HY,
        "muzzle": round(A["MUZZLE"] * K, 4), "muzzle_at": [0.0, round(A["MUZZLE"] * K, 4), round(LIFT, 4)], "oculus": 0.0,
        "recoil": round(A["RECOIL"] * K, 4), "bore": round(A["BORE_R"] * K, 4), "mouth": round((A["MUZZLE"] - A["BRAKE"][1]) * K, 4),
        "brake": [round((A["MUZZLE"] - y) * K, 4) for y, hl, hh in A["PORTS"]], "brake_half": round(A["BRAKE_HALF"][0] * K, 4),
        "ports": {"bottom": [PORT[0], PORT[1], round(Z0 + 0.011, 4)]}, "large_ports": None,
        "particles": [0.0, round(-3.3 * K, 4), round(-1.0 * K + LIFT, 4)], "construction": [0.0, round(-3.3 * K, 4), round(-1.0 * K + LIFT, 4)],
    }
else:
    layout = {
        "gun": "artillery2", "stem": STEM, "glow": GLOW, "size": "small", "half": 0.25, "front": 1.75, "static": True,
        "muzzle": round(MUZZLE2, 4), "muzzle_at": [0.0, round(MUZZLE2, 4), 0.0], "oculus": None, "recoil": None,
        "bore": round(BORE2, 4), "mouth": round(MUZZLE2 - BRAKE2[1], 4),
        "brake": [round(MUZZLE2 - (BRAKE2[0] + (y - A["BRAKE"][0]) * KT), 4) for y, hl, hh in A["PORTS"]],
        "brake_half": round(A["BRAKE_HALF"][0] * KT, 4),
        "ports": {"bottom": [0.0, 0.0, -0.239]}, "large_ports": None, "particles": [0.0, 0.0, 0.0], "construction": [0.0, 0.0, 0.0],
    }
layout.update({"intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": len(cells), "collider_points": collider_points,
               "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans})
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cs) + len(gun)} parts, {len(cells)} cells, {collider_points} collider points, muzzle {layout['muzzle']}, "
      f"triangles {triangles}, unlocked {unlocked} -> {OUT}")
