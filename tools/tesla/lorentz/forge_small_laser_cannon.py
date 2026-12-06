# Forges the small Laser Cannon, a fixed 2 m gun with two barrels (sdkmod/LASER/Assets/LorentzCannonSmall), night,
# the user: "lets make a small 2m laser cannon with 2 barrels, based on the model of the 2m rocket launcher and the laser cannon
# mixed together".
#
#   blender --background --factory-startup --python tools/tesla/lorentz/forge_small_laser_cannon.py -- <out folder> [--sdk <Mod SDK folder>]
#
# The game's Rocket Launcher 2 m's footprint (0.5 x 0.5 x 2 m, firing along +Y here: the block's front) and its sleeve (tools/
# ftlauncher.py) with the small conveyor port underneath; in place of its front box the Laser Cannon's gun a third its size (the 5 m one's forge's shapes and builders, tools/tesla/lorentz/forge_lorentz_cannon.py,
# run up to its own forging):
#   - a dark collar on the sleeve's front;
#   - three dark heat sinks, a glowing octagonal band on the front of the two ahead, two coils between them (dark formers wound
#     with glowing rings), chrome tie rods through them, the copper-faced rails inside;
#   - the muzzle: a dark block and a chrome face, two chrome barrels side by side (fired in turn), braced halfway out, in each a
#     bore lined dark with copper rails down it and the Plasma Cannon's lit Flower of Life oculus in its socket (its own model,
#     _Eye, a part of the block's own that spins while the gun fires: make_small_laser_cannon.py).
# Behind the sleeve (the launcher's open cage there before, the user: "rework the bottom portion of the laser cannon to
# look more like the top portion"): the gun's collar, heat sinks and coils again, its rails between them, then a dark block and
# a chrome face at the block's back, where its inventory opens. Its port's highlight is the launcher's own.
# Writes LorentzCannonSmall_Base*.fbx (+ _collision.gltf with mount faces), _Fractured*.fbx and _Deformed*.fbx (5 pieces), _Eye*.fbx,
# LorentzCannonSmall_200.png (the icon), tools/tesla/lorentz/layout_small.json (for make_small_laser_cannon.py).
# Coordinates: Blender Z up, +Y the block's front, metres, the block's middle at the origin (block space (x, z, -y)).
import bpy, sys, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
OUT = os.path.abspath(argv[0] if argv else ".")
os.makedirs(OUT, exist_ok=True)
STEM = "LorentzCannonSmall"
LAYOUT = os.path.join(HERE, "layout_small.json")

# ---- the 5 m Laser Cannon's forge, up to its own forging: its shapes, building and writing
FORGE = os.path.join(HERE, "forge_lorentz_cannon.py")
src = open(FORGE, encoding="utf-8").read()
marker = "\nsdk = find_sdk_folder()\n"
if src.count(marker) != 1:
    raise SystemExit(f"forge: {FORGE} isn't laid out as it was (no one '{marker.strip()}')")
F = {"__name__": "lorentz_part", "__file__": FORGE}
saved = sys.argv
sys.argv = ["blender", "--", OUT] + (["--sdk", SDK_ARG] if SDK_ARG else [])
try:
    exec(compile(src.split(marker)[0], FORGE, "exec"), F)
finally:
    sys.argv = saved
import ftlauncher  # noqa: E402  (the launcher's body: L.A.S.E.R's tools, on the path through the 5 m forge)
import ftwelder  # noqa: E402  (its mesh data's builder and split)

C, prism_y, box, beam, joined, square = F["C"], F["prism_y"], F["box"], F["beam"], F["joined"], F["square"]
octagon, cyl, tube, torus, around = F["octagon"], F["cyl"], F["tube"], F["torus"], F["around"]
P, D, CH, CU, GLOW, PORT = F["P"], F["D"], F["CH"], F["CU"], F["GLOW"], F["PORT"]
LEVELS, FAR, INVENTORY = F["LEVELS"], F["FAR"], F["INVENTORY"]
ftflower = F["ftflower"]

# ---- the block: 0.5 x 0.5 across, y -1 .. 1
HALF, LONG = 0.25, 1.0
CUT = ftlauncher.FRONT               # the launcher's body to here (its sleeve's collar's front)
BACK_CUT = -0.5015                   # the launcher's body from here: its sleeve (its cage behind left out)
SLEEVE_BACK, SLEEVE_RECESS = -0.500, -0.474   # the sleeve's back: its ring's back face, the plate sunk in the ring (+-0.224)
BACK_BLOCK = (-0.880, -0.977)        # the back's dark block: its top, its bottom (y)
BACK_FACE = (-0.977, -0.990)         # its chrome face under it, where the inventory opens (studs on it to -0.998)
# ---- the gun: the 5 m one's a third the size (its heat sinks 0.215 out, the 5 m's 0.64)
COLLAR = (0.215, 0.068, CUT + 0.026)  # the collar: half width, chamfer, its front (y); from just inside the cut
CLAMP, CLAMP_CH, CLAMP_T = 0.215, 0.068, 0.05   # the heat sinks: half width, chamfer, thickness
HEATSINKS, COIL_LEN = 3, 0.09        # heat sinks along it, a coil this long between each two
FORMER_R, WIND_R, WIRE, PITCH = 0.196, 0.203, 0.008, 0.023   # a coil: its former, its windings' radius, wire, pitch
SINK_GLOW = ((0.210, 0.066), (0.200, 0.062))   # a heat sink's glowing band: its outer and inner octagons (as the 5 m's)
TIE_RODS = ((0.178, 0.145), (-0.178, 0.145), (0.178, -0.145), (-0.178, -0.145))   # (clear of the windings, inside the sinks)
TIE_R = 0.012
RAIL = (0.128, 0.074, 0.155)         # a rail's casing: half width, its face's and its back's distance from the bore's middle
BORE = 0.067                         # the bore's half width
INSULATOR = (BORE, 0.1075)
MUZZLE = (0.700, 0.730, 0.743)       # the muzzle block from, to; its chrome face to
TIP = 0.985                          # the barrels' mouths (y): inside the block
BRACE = 0.865                        # the brace between the barrels (y)
SPACING = 0.105                      # the barrels' axes this far either side of the middle
BARREL_R, BORE_R = 0.072, 0.058      # a barrel's outside, its bore
EYE_R = 0.044                        # its oculus's radius (the 5 m's 0.056)
EYE_SCALE = EYE_R / ftflower.R
EYE_Y = TIP - 0.09                   # its middle (y)
PUPIL = EYE_Y + EYE_SCALE * ftflower.PUPIL_TIP   # (where the bolts start: lorentzfx.BACK behind the shots' origins)
BACK = 0.0914                        # (lorentzfx.BACK, as the 5 m's: make_small_laser_cannon.py checks it)
SOCKET = (EYE_Y - 0.005, 0.0125)     # the chrome socket round its middle: its middle (y), its length
RAILS = 6
# where the shots leave, in the order the game fires them (it takes its barrels in turn, as the model lists them): just
# ahead of the block (outside its collision)
BARRELS = [(SPACING, round(PUPIL + BACK, 4), 0.0), (-SPACING, round(PUPIL + BACK, 4), 0.0)]
INTACT = "Fracture_06"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04", "Fracture_05"]   # back, sleeve, breech and coil, rails, muzzle
CRITICAL = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]
# (the 5 m forge's building reads these from its own globals)
F.update(BARRELS=BARRELS, EYE_Y=EYE_Y, EYE_SCALE=EYE_SCALE, INTACT=INTACT, PIECES=PIECES)

if any(b[1] <= LONG for b in BARRELS):
    raise SystemExit("forge: the barrels' shots must leave ahead of the block (the game's shots would start in its collision)")
if TIP > LONG - 0.005 or max(CLAMP, SPACING + 0.094) > HALF:
    raise SystemExit("forge: the gun would reach out of the block")
if math.hypot(*TIE_RODS[0]) - TIE_R < WIND_R + WIRE + 0.003:
    raise SystemExit("forge: the tie rods would touch the coils' windings")


def components(body, port):
    cs = []

    def add(name, build, material, piece, keep, props=None, first=0):
        cs.append(C(name, build, material, piece, keep, props, first))

    # ---- the launcher's body: its sleeve (its ring's back face and decals kept, the cage behind left out), the port underneath
    def piece_of_body(x, y, z):
        return None if y < BACK_CUT else "Fracture_02"
    for (material, key), levels in sorted(ftwelder.split(body, piece_of_body).items(), key=lambda kv: (kv[0][1], kv[0][0])):
        add(f"Body{key[-2:]}{material}", ftwelder.builder(levels, LEVELS), material, key, 2)
    for material, levels in sorted(port.items()):
        add(f"PortBottom{material}", ftwelder.builder(levels, LEVELS), material, "Fracture_02", 2, {"SECTION": ftlauncher.PORT_SECTION})
    add("SleeveLow", box((-0.245, SLEEVE_BACK, -0.245), (0.245, CUT, 0.245)), P, "Fracture_02", 3, first=3)   # (far off: whole)

    def sinks_and_coils(start, sign, prefix, first, rest):
        """Heat sinks and coils from start along +y (sign 1) or -y (-1): the first heat sink unlit (in piece first, with the first
        coil), the others with a glowing band on their far faces (in piece rest), a coil between each two; returns where they end."""
        plates, coils = [], []
        y = start
        for k in range(HEATSINKS):
            plates.append(tuple(sorted((y, y + sign * CLAMP_T))))
            y += sign * CLAMP_T
            if k < HEATSINKS - 1:
                coils.append(tuple(sorted((y, y + sign * COIL_LEN))))
                y += sign * COIL_LEN
        w = 0
        for k, (y0, y1) in enumerate(coils):
            piece = first if k == 0 else rest
            add(f"{prefix}Former{k}", cyl((0, (y0 + y1) / 2, 0), FORMER_R, y1 - y0, axis="Y", segs_scale=0.5), D, piece, 3)
            n = int((y1 - y0 - 0.03) / PITCH) + 1   # (as many as fit, the run of them in the coil's middle)
            winds = [y0 + (y1 - y0 - (n - 1) * PITCH) / 2 + j * PITCH for j in range(n)]
            for wy in winds:
                add(f"{prefix}Winding{w:02d}", torus((0, wy, 0), WIND_R, WIRE, axis="Y", sides=6, segs_scale=0.5), GLOW, piece, 1)
                w += 1
            add(f"{prefix}CoilGlow{k}", cyl((0, (winds[0] + winds[-1]) / 2, 0), WIND_R + WIRE * 0.6, winds[-1] - winds[0] + 2 * WIRE, axis="Y",
                                            segs_scale=0.5), GLOW, piece, 3, first=2)
        for k, (y0, y1) in enumerate(plates):
            piece = first if k == 0 else rest
            add(f"{prefix}Clamp{k}", prism_y(octagon(CLAMP, CLAMP_CH), y0, y1), D, piece, 3)
            # (no glowing band on its face, as the 5 m's: the user, "remove the single strips of light on the
            # edges of the face of the heat sinks on the laser cannon")
        return y

    def rails(prefix, near, rail_end, spine_end, piece):
        """The rails from near (the collar's end) to rail_end, their spines to spine_end, the insulators between them (inside the
        coils, seen past the last heat sink)."""
        rw, rf, rb = RAIL
        r0, r1 = sorted((near, rail_end))
        s0, s1 = sorted((near, spine_end))
        for s, sz in (("Top", 1), ("Bottom", -1)):
            z0, z1 = sorted((sz * rf, sz * rb))
            add(f"{prefix}Rail{s}", box((-rw, r0, z0), (rw, r1, z1)), CH, piece, 3)
            f0, f1 = sorted((sz * (BORE - 0.002), sz * rf))
            add(f"{prefix}Copper{s}", box((-BORE, r0, f0), (BORE, r1, f1)), CU, piece, 2)
            k0, k1 = sorted((sz * rb, sz * (rb + 0.0235)))
            add(f"{prefix}Spine{s}", box((-0.047, s0, k0), (0.047, s1, k1)), D, piece, 2)
        i0, i1 = INSULATOR
        for side in (-1, 1):
            a, b = sorted((side * i0, side * i1))
            add(f"{prefix}Insulator{'LR'[side > 0]}", box((a, r0, -rf), (b, r1, rf)), D, piece, 3)

    def tie_rods(prefix, y0, y1, piece):
        for j, (tx, tz) in enumerate(TIE_RODS):
            add(f"{prefix}TieRod{j}", cyl((tx, (y0 + y1) / 2, tz), TIE_R, y1 - y0, axis="Y", segs_scale=0.25), CH, piece, 2)

    # ---- the breech: the collar on the sleeve's front (over the cut)
    hw, hc, hy = COLLAR
    add("Collar", prism_y(octagon(hw, hc), CUT - 0.004, hy), D, "Fracture_03", 3)

    # ---- the gun: heat sinks and coils from the collar to the muzzle (the 5 m's, a third the size; no bolts on the sinks:
    # no room between their bands, the tie rods and the coils)
    # (the first heat sink and coil the collar's piece, the rest the rails')
    y = sinks_and_coils(hy, 1, "", "Fracture_03", "Fracture_04")
    if y > MUZZLE[0] - 0.015:
        raise SystemExit(f"forge: the heat sinks and coils run to {y:.3f}, past the muzzle's foot")

    # ---- the rails inside (seen between the last heat sink and the muzzle), the tie rods outside
    rails("", hy, MUZZLE[1], MUZZLE[0], "Fracture_04")
    tie_rods("", hy, MUZZLE[0], "Fracture_04")

    # ---- the back, the gun's again from the sleeve's back (its piece, the launcher's cage's before): the collar in the ring's
    # recess, the heat sinks and coils, the rails seen past the last heat sink, then a dark block and the chrome face at the
    # block's back (its inventory opens there), two studs on it
    hb = SLEEVE_BACK - (hy - CUT)   # (out of the ring as far as the front's collar out of the sleeve)
    add("BackCollar", prism_y(octagon(hw, hc), hb, SLEEVE_RECESS - 0.002), D, "Fracture_01", 3)
    y = sinks_and_coils(hb, -1, "Back", "Fracture_01", "Fracture_01")
    if y < BACK_BLOCK[0] + 0.015:
        raise SystemExit(f"forge: the back's heat sinks and coils run to {y:.3f}, past its block's top")
    rails("Back", hb, BACK_BLOCK[0] - 0.03, BACK_BLOCK[0], "Fracture_01")
    tie_rods("Back", BACK_BLOCK[0], hb, "Fracture_01")
    add("BackBlock", prism_y(octagon(CLAMP, CLAMP_CH), BACK_BLOCK[1], BACK_BLOCK[0]), D, "Fracture_01", 3)
    add("BackFace", prism_y(octagon(0.195, 0.06), BACK_FACE[1], BACK_FACE[0]), CH, "Fracture_01", 2, {"SECTION": INVENTORY})
    for k, z in enumerate((0.15, -0.15)):
        add(f"BackStud{k}", cyl((0, BACK_FACE[1] - 0.004, z), 0.014, 0.008, axis="Y", segs_scale=0.25), CH, "Fracture_01", 1,
            {"SECTION": INVENTORY})

    # ---- the muzzle: a dark block, its chrome face, two chrome studs on it over and under the barrels; two barrels side by
    # side, each on a dark foot, a glowing band near its mouth, its bore lined dark, copper rails down it, the oculus's socket;
    # halfway out a brace between them
    m0, m1, m2 = MUZZLE
    add("Muzzle", prism_y(octagon(CLAMP, CLAMP_CH), m0, m1), D, "Fracture_05", 3)
    add("MuzzleFace", prism_y(octagon(0.195, 0.06), m1, m2), CH, "Fracture_05", 2)
    for k, z in enumerate((0.15, -0.15)):
        add(f"FaceStud{k}", cyl((0, m2 + 0.004, z), 0.014, 0.008, axis="Y", segs_scale=0.25), CH, "Fracture_05", 1)
    for j, (bx_, _, bz) in enumerate(BARRELS):
        add(f"BarrelFoot{j}", cyl((bx_, m2 + 0.01, bz), 0.094, 0.02, axis="Y", segs_scale=0.5), D, "Fracture_05", 2)
        add(f"Barrel{j}", tube((bx_, (m2 + TIP) / 2, bz), BARREL_R, BORE_R + 0.0015, TIP - m2, axis="Y", segs_scale=0.5, inner=False),
            CH, "Fracture_05", 2)
        add(f"BarrelMouth{j}", tube((bx_, TIP - 0.0055, bz), 0.081, BORE_R, 0.011, axis="Y", segs_scale=0.5, inner=False), CH, "Fracture_05", 1)
        add(f"BarrelBand{j}", tube((bx_, TIP - 0.025, bz), 0.075, BARREL_R - 0.0015, 0.008, axis="Y", segs_scale=0.5, inner=False),
            GLOW, "Fracture_05", 2)
        lining = (SOCKET[0] - SOCKET[1] / 2, TIP - 0.0005)
        add(f"BoreLining{j}", tube((bx_, sum(lining) / 2, bz), BORE_R + 0.0015, BORE_R, lining[1] - lining[0], axis="Y", segs_scale=0.5,
                                   ends=(False, False)), D, "Fracture_05", 1)
        add(f"Socket{j}", tube((bx_, SOCKET[0], bz), BORE_R, EYE_R + 0.0025, SOCKET[1], axis="Y", segs_scale=0.5), CH, "Fracture_05", 1)
        add(f"SocketFloor{j}", cyl((bx_, SOCKET[0] - SOCKET[1] / 2 - 0.0015, bz), BORE_R, 0.003, axis="Y", segs_scale=0.5), D, "Fracture_05", 2)
        r0, r1 = SOCKET[0] + SOCKET[1] / 2, TIP - 0.005
        for k in range(RAILS):
            a = 2 * math.pi * (k + 0.5) / RAILS
            ca, sa = math.cos(a), math.sin(a)
            r = BORE_R - 0.0025
            add(f"BoreRail{j}_{k}", beam((bx_ + r * ca, r0, bz + r * sa), (bx_ + r * ca, r1, bz + r * sa), 0.0075, 0.0045, up=(ca, 0, sa)),
                CU, "Fracture_05", 0)
        add(f"BraceCollar{j}", tube((bx_, BRACE, bz), 0.088, BARREL_R - 0.0005, 0.022, axis="Y", segs_scale=0.5, inner=False), D, "Fracture_05", 1)
        add(f"BarrelLow{j}", cyl((bx_, (m2 + TIP) / 2, bz), 0.074, TIP - m2, axis="Y", segs_scale=0.25), CH, "Fracture_05", 3, first=3)
    gap = SPACING - 0.088 + 0.004   # (the bar between the collars, into each)
    add("BraceBar", beam((-gap, BRACE, 0), (gap, BRACE, 0), 0.02, 0.03, up=(0, 0, 1)), D, "Fracture_05", 2)
    add("BraceBoss", cyl((0, BRACE, 0), 0.012, 0.026, axis="Y", segs_scale=0.25), CH, "Fracture_05", 1)
    return cs


def outline():
    """The last detail level: the body and the gun as two boxes in one material."""
    return [C("OutlineBody", box((-HALF, -LONG, -HALF), (HALF, CUT, HALF)), P, None, 9),
            C("OutlineGun", box((-CLAMP, CUT, -CLAMP), (CLAMP, TIP, CLAMP)), P, None, 9)]


F["outline"] = outline   # (the 5 m forge's building draws its last level with it)


def quad(face, a0, a1, b0, b1):
    """A mount face on one of the block's faces: face (x+, x-, y-, z+, z-), the rectangle a0..a1 by b0..b1 on it (its two
    other axes in order: x faces (y, z), y faces (x, z), z faces (x, y)), facing out."""
    if face[0] == "x":
        x = HALF if face[1] == "+" else -HALF
        pts = [(x, a0, b0), (x, a1, b0), (x, a1, b1), (x, a0, b1)]
    elif face[0] == "y":
        y = -LONG if face[1] == "-" else LONG
        pts = [(a0, y, b0), (a1, y, b0), (a1, y, b1), (a0, y, b1)]
    else:
        z = HALF if face[1] == "+" else -HALF
        pts = [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)]
    return pts, [0, 1, 2, 0, 2, 3]


# ----------------------------------------------------------------------------------------------------------- the forge
sdk = F["find_sdk_folder"]()
body, port = ftlauncher.load(sdk, FAR + 1)
cs = components(body, port)
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "eye": f"{STEM}_Eye"}
build_level, triangles_of, bounds_box, sdk_plan, export_fbx = F["build_level"], F["triangles_of"], F["bounds_box"], F["sdk_plan"], F["export_fbx"]
ftlitflower = F["ftlitflower"]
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
    if kind == "eye":   # (all its own levels, its limits unlocked in its meta, as the 5 m's oculi)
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
            if level > FAR:   # (all its own levels, unlocked)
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
missing = [p for p in PIECES if p not in piece_boxes]
if missing:
    raise SystemExit(f"forge: the broken model has no {missing}")

# collision of the whole block: the body, the gun, the barrels; mount faces on its back and along its body (its four sides)
hull, write_gltf, prism_y_points, box_points = F["hull"], F["write_gltf"], F["prism_y_points"], F["box_points"]
shapes = []
for name, pts in (("Body", box_points(Vector((-HALF, -LONG, -HALF)), Vector((HALF, CUT, HALF)))),
                  ("Gun", prism_y_points(octagon(CLAMP + 0.004, CLAMP_CH + 0.002), CUT, MUZZLE[2])),
                  ("Barrels", box_points(Vector((-(SPACING + 0.094), MUZZLE[2], -0.094)), Vector((SPACING + 0.094, TIP, 0.094))))):
    p, t = hull(pts)
    shapes.append((name, p, t))
e = HALF - 0.02
mounts = [("y-", -e, e, -e, e)] + [(face, -LONG + 0.02, CUT - 0.02, -e, e) for face in ("x+", "x-")] + \
         [(face, -e, e, -LONG + 0.02, CUT - 0.02) for face in ("z+", "z-")]
for k, (face, a0, a1, b0, b1) in enumerate(mounts):
    pts, tris = quad(face, a0, a1, b0, b1)
    shapes.append(("Mountpoints_Collider" + (f".{k:03d}" if k else ""), pts, tris))
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
collider_points = sum(len(p) for n, p, t in shapes if not n.startswith("Mountpoints"))
for kind in ("fractured", "deformed"):
    sh = []
    for p in PIECES:
        lo, hi = piece_boxes[p]
        pts, tris = hull(box_points(lo, hi))
        sh.append((p, pts, tris))
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"), sh)


# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    F["clear"]()
    for c in cs:
        if c.first == 0:
            F["realise"](c, LEVELS[0])
    for bx_, _, bz in BARRELS:   # (its oculi, lit)
        F["eye_objects"](0, Matrix.Translation((bx_, EYE_Y, bz)) @ Matrix.Scale(EYE_SCALE, 4))
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.35
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 0.02, -0.02))
    cam.location = target + Vector((3.4, 2.8, 2.0))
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
    "stem": STEM, "barrels": [list(b) for b in BARRELS], "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL,
    "collider_points": collider_points, "port_pieces": {"bottom": "Fracture_02"},
    # (its inventory opens at its back, the launcher's tube ends: the launcher's inventory dummy moved there)
    "inventory": {"at": [0, -LONG + 0.02, 0], "size": [2 * HALF - 0.06, 0.05, 2 * HALF - 0.06], "piece": "Fracture_01"},
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans, "unlocked": unlocked,
    # (the oculi: where each sits from the block's middle, in the game's axes (x, z, -y); its glow's slot; where the bolts start)
    "eyes": [[round(bx_, 4), round(bz, 4), round(-EYE_Y, 4)] for bx_, _, bz in BARRELS], "eye_glow": F["EYE_GLOW"], "pupil": round(PUPIL, 4),
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print("forged small laser cannon: %d components, %d collider points, triangles %s, plans %s -> %s"
      % (len(cs), collider_points, triangles, {k: (v["limits"], v["levels"], v["counts"]) for k, v in plans.items()}, OUT))
