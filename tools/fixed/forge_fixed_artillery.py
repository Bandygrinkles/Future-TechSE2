# Forges the L.A.S.E.R Fixed Artillery Cannon (sdkmod/LASER/Assets/FixedArtilleryCannon)., the user: "a fixed barrel
# artillery cannon, that is 15m long based on the design of this howitzer gun" (an M198 155 mm towed howitzer, then an M777's
# barrel housing "with more details" and how it looks firing: U.S. military photos on Wikimedia Commons, public domain, used
# only as a reference); asked, they chose a 5 x 5 x 15 m block, its own 155 mm shells, and the realistic look (paintable
# armour, dark metal and chrome, no glow).
#
#   blender --background --factory-startup --python tools/fixed/forge_fixed_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon
#
# What it is, front to back (Blender: +Y the block's front, Z up, metres from the block's middle; the bore on the middle line):
#   - the gun (a part of its own the game adds once the block works, sliding back in its cradle while it fires and out again:
#     make_fixed_guns.py's recoil): the M198's double-baffle muzzle brake (a bevelled box, two big ports through each side),
#     a long tube tapering to it with a bourrelet and a band, the breech ring and its block, the operating handle;
#   - the cradle (the M777's long barrel housing): side plates with a row of lightening holes, a floor, a front block the tube
#     slides through, a guide at its back; two recuperator cylinders along its top and two recoil cylinders under it, strapped;
#   - the carriage: trunnions on the cradle's flanks in cheek brackets on the lower carriage;
#   - the deck mount: a low armoured plinth under the rear half, the game's large conveyor port in its underside (rear left
#     cell); its back port (in a slim frame) removed later that day, the user: "lets also remove the conveyor port from the
#     back of the fixed artillery".
# The same day, the user (screenshots, outlined in red): "lets remove the parts outlined in red" (the equilibrators, the cheeks'
# ribs, gearboxes and handwheels, the turntable ring, the sight, the ammo housing round the back port), "then lets make it look
# more detailed with added decals on the model": the game's decals (ftdecal) at DECAL_SCALE on the cradle, the cheeks, the
# lower carriage, the plinth, the breech and the tube.
# The front half of the block under the barrel is open. Mounted by its underside. The gun recoils RECOIL back, inside the block.
# Writes tools/fixed/artillery.json for make_fixed_guns.py.
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else ".")
os.makedirs(OUT, exist_ok=True)
STEM = "FixedArtilleryCannon"
LAYOUT = os.path.join(HERE, "artillery.json")

# ---- the fixed guns' forge (its toolkit), up to its own forging
FIXED = os.path.join(HERE, "forge_fixed_heavy.py")
src = open(FIXED, encoding="utf-8").read()
marker = '\nsdk = H["find_sdk_folder"]()\n'
if marker not in src:
    raise SystemExit(f"forge: {FIXED} isn't laid out as it was (no '{marker.strip()}')")
F = {"__name__": "fixed_part", "__file__": FIXED}
saved = sys.argv
sys.argv = ["blender", "--", OUT]
try:
    exec(compile(src.split(marker)[0], FIXED, "exec"), F)
finally:
    sys.argv = saved
H = F["H"]
import ftrear  # noqa: E402  (the Plasma Cannon's rear plate: the breech's back)
F["ZS"] = 0.0                        # (set to LIFT below: everything laid out as for the 5 m tall block, then moved up)
C, LEVELS, FAR = H["C"], F["LEVELS"], F["FAR"]
P, D, CH = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome"
GLOW = "PlasmaGlow"                  # (no glow on it: the slot named for the make script's tables only)
new, realise, placed = F["new"], F["realise"], F["placed"]
grown = F["ftturret"].grown
INTACT = "Fracture_05"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]   # the deck mount; the carriage; the cradle; the gun
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]
HX, HY, HZ = 2.5, 7.5, 2.5           # the block's half width, half length, and the layout's half height (laid out 5 m tall)
# (3.5 m tall evening, the user, screenshot 6: "the bounding box on the top is a bit taller than the model"
# (the model 3.4 m tall in a 5 m box): the layout stays as it was (its underside at -HZ), every model moved up LIFT, the
# block's cells -BZ to BZ, its top 0.1 m over the model's)
BZ = 1.75                            # the block's half height
LIFT = HZ - BZ                       # the models moved up this far (the layout's underside -HZ to the block's -BZ)
TOP = -HZ + 2 * BZ                   # the block's top in the layout (1.0: the model's 0.90)
F["ZS"] = LIFT

# ---- the gun (a part of its own: block space, its dummy at the origin)
BREECH = (-6.20, -5.30)              # the breech ring: from, to (y)
BREECH_HALF = (0.56, 0.60)           # its half width, half height
TUBE = [(-5.30, 0.43), (-1.00, 0.40), (-1.00, 0.36), (6.15, 0.25)]   # the tube's radius along it (a step inside the cradle)
BOURRELET = (3.20, 3.42, 0.33)       # a raised ring ahead of the cradle (clear of it at full recoil): from, to, radius
BAND = (4.90, 5.15, 0.29)            # a band near its muzzle: from, to, radius
BRAKE = (6.15, 7.42)                 # the muzzle brake: from, to
BRAKE_HALF = (0.40, 0.33)            # its half width, half height
PORTS = ((6.62, 0.18, 0.22), (7.06, 0.18, 0.22))   # its ports through each side: middle (y), half their length, half their height
BORE_R = 0.155                       # its bore's radius (155 mm, twice: the gun is the M198's about twice)
MUZZLE = 7.48                        # where its shells leave (just ahead of the brake)
RECOIL = 1.15                        # how far it slides back as it fires (m): its breech then just inside the block's back
# ---- the cradle and carriage (still)
CRADLE = (-5.10, 1.62)               # from, to (y): its front block's face at the end
CRADLE_HALF = 0.72                   # its half width (its side plates' outsides)
COLLAR_R = 0.375                     # the hole the tube slides through (its front block's, clear of the tube at full recoil)
TRUNNION = (-3.30, -0.05)            # the trunnions' axis: y, z
RECUP = ((0.32, 0.62, 0.21), (0.32, -0.92, 0.17))   # the cylinders above and under it: x out, z, radius
RECUP_Y = (-5.00, 1.30)
# ---- the deck mount
PLINTH_TOP = -2.08                   # the plinth's top (its bevelled middle 6 cm higher)
BOTTOM_PORT = (-1.25, -6.25)         # the underside port's middle (x, y): the rear left 2.5 m cell's
REAR_K, HUB_K = 2.3, 2.8 # the Plasma Cannon's rear plate and yoke hub, this many times
DECAL_SCALE = 2.0                    # the game's decals at twice their size (the gun is about twice an M198)


def chamfered(hw, hh, c, dz=0.0):
    """A rectangle (x, z) hw x hh about z = dz with its corners cut c."""
    return [(x, z + dz) for x, z in H["chamfered_rect"](hw, hh, c)]


def moved(build, xf):
    """A builder's shape, transformed."""
    def b(bm, segs):
        before = set(bm.verts)
        out = build(bm, segs)
        bmesh.ops.transform(bm, matrix=xf, verts=[v for v in bm.verts if v not in before])
        return out
    return b


def through_x(y, hl, hh, c=0.05):
    """A cutter through the block side to side (along X): a rounded-off rectangle hl long (y) and hh high, its middle at y."""
    yz = [(y - hl + c, -hh), (y + hl - c, -hh), (y + hl, -hh + c), (y + hl, hh - c), (y + hl - c, hh), (y - hl + c, hh), (y - hl, hh - c), (y - hl, -hh + c)]
    return H["solid"]([(x, a, b_) for x in (-2.0, 2.0) for a, b_ in yz])


def decal(decals, out, name, key, at, normal, right=None, piece="Fracture_03", scale=DECAL_SCALE):
    """One of the game's decals (ftdecal's CATALOGUE) on a face: its middle at at (on the face), facing normal, its print's
    right along right (None: upright, read from outside), scale times its own size; the nearest level only."""
    n = Vector(normal).normalized()
    here = []
    F["ftturret"]._decal(decals, here, name, key, tuple(Vector(at) + n * 0.0005), tuple(n), right, "base", piece, scale)
    out += [placed(C(*e[:4], e[4], e[5], e[6], e[7]), None) for e in here]


def tube_r(y):
    """The tube's radius at y (TUBE)."""
    for (y0, r0), (y1, r1) in zip(TUBE, TUBE[1:]):
        if y1 > y0 and y0 <= y <= y1:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    raise SystemExit(f"forge: no tube at y {y}")


def gun_parts(decals):
    """The gun: what slides back as it fires (its own part, block space)."""
    cs = []
    g = "Fracture_04"
    # the muzzle brake: a bevelled box, two big ports through each side, the bore through it; a collar behind, a dark face ring
    b0, b1 = BRAKE
    body = H["loft_y"](chamfered(*BRAKE_HALF, 0.09), b0 + 0.12, chamfered(*BRAKE_HALF, 0.09), b1)
    cutters = [through_x(y, hl, hh) for y, hl, hh in PORTS] + [H["cyl"]((0, (b0 + b1) / 2, 0), BORE_R, 2.0, axis="Y")]
    cs.append(new("Brake", H["carved"](body, cutters), P, g, 9))
    cs.append(new("BrakeCollar", H["tube"]((0, b0 + 0.07, 0), 0.30, 0.20, 0.14, axis="Y"), D, g, 2))
    cs.append(new("BrakeFace", H["tube"]((0, b1 + 0.004, 0), 0.24, BORE_R, 0.008, axis="Y", inner=False), D, g, 1))
    cs.append(new("Bore", H["cyl"]((0, TUBE[-1][0] + 0.012, 0), BORE_R + 0.01, 0.02, axis="Y"), D, g, 2))   # (seen down the brake's bore)
    # the tube: tapering, a step inside the cradle, a bourrelet and a band ahead
    for i, ((y0, r0), (y1, r1)) in enumerate(zip(TUBE, TUBE[1:])):
        if y1 - y0 > 1e-6:
            cs.append(new(f"Tube{i}", H["cyl"]((0, (y0 + y1) / 2, 0), r0, y1 - y0, axis="Y", radius2=r1), P, g, 9))
    for name, (y0, y1, r), keep in (("Bourrelet", BOURRELET, 3), ("Band", BAND, 2)):
        cs.append(new(name, H["cyl"]((0, (y0 + y1) / 2, 0), r, y1 - y0, axis="Y"), D, g, keep))
    # the breech: a bevelled ring, its block in its back face, a collar ahead, the operating handle on its right, bolts
    r0, r1 = BREECH
    cs.append(new("Breech", H["loft_y"](chamfered(*BREECH_HALF, 0.10), r0, chamfered(*BREECH_HALF, 0.10), r1), P, g, 9))
    cs.append(new("BreechCollar", H["tube"]((0, r1 + 0.05, 0), 0.50, 0.42, 0.10, axis="Y"), D, g, 2))
    # (its back: the Plasma Cannon's rear plate (ftrear: a dark cap, a chamfered chrome plate with a boss, domed rivets on
    # washers round its rim, hex bolts on the cap), REAR_K times, all of it; before a dark block, a chrome disc and an
    # operating handle, the user, screenshot 4: "remove the chrome metal handle from the back ... rework the chrome metal
    # plates on the sides and back to be the ones that are on the sides and back of the plasma cannon, just a bit larger and
    # more detailed")
    rear = Matrix.Translation((0, r0, 0)) @ Matrix.Scale(REAR_K, 4)
    for name, build, material, keep in ftrear.parts(ftrear.ION_R, 0.0, P, D, CH, band=False):
        cs.append(new(f"Breech{name}", moved(build, rear), material, g, keep + 1))
    for i, (x, z) in enumerate(((-0.44, 0.47), (0.44, 0.47), (-0.44, -0.47), (0.44, -0.47))):
        cs.append(new(f"BreechBolt{i}", H["hexagon_bolt"]((x, r0 - 0.002, z), 0.035, 0.02, (0, -1, 0)), CH, g, 0))
    # the game's decals: hazard stripes across the breech's top, a caution label and a serial on its sides, a serial and a
    # barcode either side of the tube between its bourrelet and band, chevrons pointing ahead on its crown and the brake's top
    hw, hh = BREECH_HALF
    for k, y in enumerate((r0 + 0.25, r1 - 0.25)):
        decal(decals, cs, f"DecalBreechStripes{k}", "hazard_stripes", (0, y, hh), (0, 0, 1), (1, 0, 0), g)
    for s in (-1, 1):
        side = "LR"[(s + 1) // 2]
        decal(decals, cs, f"DecalBreechCaution{side}", "label_caution", (s * hw, (r0 + r1) / 2, 0.20), (s, 0, 0), None, g)
        decal(decals, cs, f"DecalBreechSerial{side}", "label_serial", (s * hw, (r0 + r1) / 2, -0.18), (s, 0, 0), None, g)
    y = (BOURRELET[1] + BAND[0]) / 2
    for name, key, a in (("DecalTubeSerial", "label_serial", 25), ("DecalTubeBarcode", "label_barcode", 155)):
        n = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        decal(decals, cs, name, key, tuple(n * tube_r(y) + Vector((0, y, 0))), tuple(n), (0, 1 if n.x >= 0 else -1, 0), g)
    y = (BAND[1] + BRAKE[0]) / 2
    decal(decals, cs, "DecalTubeChevrons", "chevrons", (0, y, tube_r(y)), (0, 0, 1), (0, 1, 0), g)
    decal(decals, cs, "DecalBrakeChevrons", "chevrons", (0, (PORTS[0][0] + PORTS[1][0]) / 2, BRAKE_HALF[1]), (0, 0, 1), (0, 1, 0), g, 3.0)
    return cs


def base_parts(port, decals):
    """The still parts: the deck mount, the carriage and the cradle, their decals."""
    cs = []
    # ---- the deck mount (Fracture_01): the plinth under the rear half, its port; the back port in its frame
    plinth = [(-HX, -HY), (HX, -HY), (HX, -0.95), (2.15, -0.60), (-2.15, -0.60), (-HX, -0.95)]
    pocket = grown(port["outline"], 0.0008)
    bottom_at = Matrix.Translation((BOTTOM_PORT[0], BOTTOM_PORT[1], -HZ))
    bottom_pocket = moved(H["prism_z"](pocket, -0.05, port["top"] + 0.002), bottom_at)
    cs.append(new("Plinth", H["carved"](H["prism_z"](plinth, -HZ, PLINTH_TOP), [bottom_pocket]), P, "Fracture_01", 2))
    cs.append(new("PlinthPlain", H["prism_z"](plinth, -HZ + 0.001, PLINTH_TOP), P, "Fracture_01", 3, first=3))
    cs.append(new("PlinthBevel", H["loft3"]([grown(plinth, -0.02), grown(plinth, -0.10)], [PLINTH_TOP, PLINTH_TOP + 0.06]), P, "Fracture_01", 2))
    cs.append(placed(C("PortBottom", H["mesh_data"](port["levels"]), "ConveyorsAtlas", "base", "Fracture_01", 2, {"SECTION": "ConveyorBottom01"}),
                     bottom_at))
    for i in range(9):   # (bolts along the plinth's sides)
        y = -7.15 + i * 0.75
        for s in (-1, 1):
            cs.append(new(f"PlinthBolt{i}{'LR'[(s + 1) // 2]}", H["hexagon_bolt"]((s * 2.30, y, PLINTH_TOP + 0.06), 0.04, 0.025, (0, 0, 1)),
                          CH, "Fracture_01", 0))
    # (its decals: along the plinth's sides, on its front and back; a line of hazard stripes on its top behind the carriage
    # (the breech recoils over it) and a caution label beside it)
    zs = (-HZ + PLINTH_TOP) / 2
    for s in (-1, 1):
        side = "LR"[(s + 1) // 2]
        for name, key, y in (("Serial", "label_serial", -6.60), ("Stripes", "hazard_stripes", -5.40), ("Barcode", "label_barcode", -4.20),
                             ("Strip", "strip_marked", -2.60)):
            decal(decals, cs, f"DecalPlinth{name}{side}", key, (s * HX, y, zs), (s, 0, 0), None, "Fracture_01")
    for name, key, x in (("StripesL", "hazard_stripes", -1.30), ("Mainframe", "label_mainframe", 0.0), ("StripesR", "hazard_stripes", 1.30)):
        decal(decals, cs, f"DecalPlinthFront{name}", key, (x, -0.60, zs), (0, 1, 0), None, "Fracture_01")
    for name, key, x in (("Serial", "label_serial", -1.70), ("Barcode", "label_barcode", -0.70), ("Stripes", "hazard_stripes", 1.25)):
        decal(decals, cs, f"DecalPlinthBack{name}", key, (x, -HY, zs), (0, -1, 0), None, "Fracture_01")
    for k, x in enumerate((-0.69, -0.23, 0.23, 0.69)):
        decal(decals, cs, f"DecalDeckStripes{k}", "hazard_stripes", (x, -5.90, PLINTH_TOP + 0.06), (0, 0, 1), (1, 0, 0), "Fracture_01")
    decal(decals, cs, "DecalDeckCaution", "label_caution", (-1.40, -6.80, PLINTH_TOP + 0.06), (0, 0, 1), (1, 0, 0), "Fracture_01")
    # ---- the carriage (Fracture_02): its lower half on the plinth, cheek brackets up to the trunnions
    cs.append(new("LowerCarriage", H["loft_y"](chamfered(1.40, 0.40, 0.12, -1.62), -5.50, chamfered(1.40, 0.40, 0.12, -1.62), -1.90), P, "Fracture_02", 9))
    ty, tz = TRUNNION
    for s in (-1, 1):
        side = "LR"[(s + 1) // 2]
        x0, x1 = s * 0.78, s * 1.16
        pts = [(x, y, z) for x in (x0, x1) for y, z in ((-5.20, -1.22), (-1.95, -1.22), (-2.55, 0.32), (-4.05, 0.32))]
        cs.append(new(f"Cheek{side}", H["solid"](pts), P, "Fracture_02", 9))
        cs.append(new(f"Trunnion{side}", H["cyl"]((s * 1.01, ty, tz), 0.30, 0.58, axis="X"), D, "Fracture_02", 3))
        # (its outer end: the Plasma Cannon's yoke hub (ftturret's) HUB_K times, a ring of small bolts on its bearing and a hex
        # nut on its spindle added; a chrome cap and six bolts before, the user, screenshot 12)
        # (the ring and collar with their inner walls evening, the user, screenshot 10: "the side yokes... are see
        #  through from the side angles": without them a slanting look went past the bearing to the cheek)
        x = s * 1.30   # (the trunnion's outer face)
        hub = lambda d: x + s * d * HUB_K   # noqa: E731  (along it, out from that face, in the yoke hub's metres)
        cs.append(new(f"HubRing{side}", H["tube"]((hub(0.015), ty, tz), 0.105 * HUB_K, 0.077 * HUB_K, 0.03 * HUB_K, axis="X", segs_scale=0.6),
                      D, "Fracture_02", 2))
        cs.append(new(f"HubBearing{side}", H["cyl"]((hub(0.01), ty, tz), 0.079 * HUB_K, 0.02 * HUB_K, axis="X", segs_scale=0.6), CH, "Fracture_02", 2))
        cs.append(new(f"HubCollar{side}", H["tube"]((hub(0.023), ty, tz), 0.038 * HUB_K, 0.022 * HUB_K, 0.026 * HUB_K, axis="X", segs_scale=0.4),
                      D, "Fracture_02", 1))
        cs.append(new(f"HubNut{side}", H["hexagon_bolt"]((hub(0.036), ty, tz), 0.024 * HUB_K, 0.012 * HUB_K, (s, 0, 0)), CH, "Fracture_02", 1))
        for k in range(10):   # (small bolts round the bearing)
            a = 2 * math.pi * (k + 0.5) / 10
            cs.append(new(f"HubBearingBolt{side}{k}", H["hexagon_bolt"]((hub(0.02), ty + 0.058 * HUB_K * math.cos(a), tz + 0.058 * HUB_K * math.sin(a)),
                                                                       0.0045 * HUB_K, 0.003 * HUB_K, (s, 0, 0)), CH, "Fracture_02", 0))
        for k in range(6):   # (hex bolts round the hub's ring)
            a = 2 * math.pi * k / 6 + math.pi / 6
            cs.append(new(f"TrunnionBolt{side}{k}", H["hexagon_bolt"]((hub(0.03), ty + 0.091 * HUB_K * math.cos(a), tz + 0.091 * HUB_K * math.sin(a)),
                                                                     0.007 * HUB_K, 0.005 * HUB_K, (s, 0, 0)), CH, "Fracture_02", 0))
        # (its decals: on each cheek an access panel, a data plate under the trunnion and a grille; along the lower carriage a
        # marked strip, a tag and a grille)
        for name, key, y, z, scale in (("Panel", "inset_big", -4.25, -0.75, 1.5), ("Plate", "label_plate", -3.30, -0.75, DECAL_SCALE),
                                       ("Grille", "grille", -2.70, -0.80, 1.5)):
            decal(decals, cs, f"DecalCheek{name}{side}", key, (x1, y, z), (s, 0, 0), None, "Fracture_02", scale)
        for name, key, y, scale in (("Strip", "strip_marked", -4.80, DECAL_SCALE), ("Tag", "label_a2", -3.70, DECAL_SCALE), ("Grille", "grille", -2.55, 1.5)):
            decal(decals, cs, f"DecalCarriage{name}{side}", key, (s * 1.40, y, -1.62), (s, 0, 0), None, "Fracture_02", scale)
    decal(decals, cs, "DecalCarriageSupply", "label_hv_supply", (0.70, -1.90, -1.62), (0, 1, 0), None, "Fracture_02")
    decal(decals, cs, "DecalCarriageBarcode", "label_barcode", (-0.70, -1.90, -1.62), (0, 1, 0), None, "Fracture_02")
    decal(decals, cs, "DecalCarriageCaution", "label_caution", (0.0, -5.50, -1.62), (0, -1, 0), None, "Fracture_02")
    # ---- the cradle (Fracture_03): side plates with lightening holes, its floor, a front block, a guide, cylinders, straps
    c0, c1 = CRADLE
    front = (1.30, c1)
    holes = [through_x(y, 0.20, 0.20, 0.07) for y in (-2.10, -1.45, -0.80, -0.15, 0.50)]   # (where the cheeks don't hide them)
    for s in (-1, 1):
        side = "LR"[(s + 1) // 2]
        lo, hi = sorted((s * 0.62, s * CRADLE_HALF))
        plate = H["cbox"]((lo, c0, -0.64), (hi, front[0], 0.48))
        cs.append(new(f"CradleSide{side}", H["carved"](plate, [moved(h, Matrix.Translation((0, 0, -0.08))) for h in holes]), P, "Fracture_03", 2))
        cs.append(new(f"CradleSidePlain{side}", H["cbox"]((lo, c0, -0.64), (hi, front[0], 0.48)), P, "Fracture_03", 3, first=3))
        lo, hi = sorted((s * 0.58, s * 0.78))
        cs.append(new(f"CradleLip{side}", H["cbox"]((lo, c0 + 0.04, 0.48), (hi, front[0], 0.54)), D, "Fracture_03", 2))
    cs.append(new("CradleFloor", H["cbox"]((-CRADLE_HALF, c0, -0.74), (CRADLE_HALF, front[0], -0.64)), P, "Fracture_03", 9))
    block = H["loft_y"](chamfered(0.78, 1.00, 0.16, -0.13), front[0], chamfered(0.78, 1.00, 0.16, -0.13), front[1])
    cs.append(new("CradleFront", H["carved"](block, [H["cyl"]((0, sum(front) / 2, 0), COLLAR_R, 1.0, axis="Y")]), P, "Fracture_03", 9))
    cs.append(new("CradleSeal", H["tube"]((0, front[1] + 0.015, 0), 0.47, COLLAR_R, 0.03, axis="Y", inner=False), D, "Fracture_03", 2))
    for i, (x, z) in enumerate(((-0.62, 0.70), (0.62, 0.70), (-0.62, -0.96), (0.62, -0.96), (-0.62, -0.13), (0.62, -0.13))):
        cs.append(new(f"FrontBolt{i}", H["hexagon_bolt"]((x, front[1] - 0.002, z), 0.035, 0.022, (0, 1, 0)), CH, "Fracture_03", 0))
    cs.append(new("CradleGuide", H["tube"]((0, c0 + 0.08, 0), 0.62, 0.455, 0.16, axis="Y"), D, "Fracture_03", 3))
    y0, y1 = RECUP_Y
    for (x, z, r), name in zip(RECUP, ("Recuperator", "RecoilCylinder")):
        for s in (-1, 1):
            side = "LR"[(s + 1) // 2]
            cs.append(new(f"{name}{side}", H["cyl"]((s * x, (y0 + y1) / 2, z), r, y1 - y0, axis="Y", segs_scale=0.6), P, "Fracture_03", 3))
            cs.append(new(f"{name}Cap{side}", H["cyl"]((s * x, y0 + 0.06, z), r + 0.025, 0.14, axis="Y", segs_scale=0.6), D, "Fracture_03", 2))
            cs.append(new(f"{name}Plug{side}", H["cyl"]((s * x, y0 - 0.02, z), r * 0.45, 0.04, axis="Y", segs_scale=0.3), CH, "Fracture_03", 1))
    # (a cover panel over the cylinders' back ends, above and under the cradle:, the user, screenshot 111: "give it a
    # panel to cover the gap where the red circles are", their caps and plugs seen behind the cradle over the breech)
    for name, (z0, z1) in (("Top", (0.47, 0.90)), ("Under", (-1.15, -0.70))):
        xz = chamfered(0.60, (z1 - z0) / 2, 0.06, (z0 + z1) / 2)
        cs.append(new(f"CylinderCover{name}", H["loft_y"](xz, c0 - 0.05, xz, y0 + 0.02), P, "Fracture_03", 2))
        for i, x in enumerate((-0.50, 0.50)):
            cs.append(new(f"CylinderCoverBolt{name}{i}", H["hexagon_bolt"]((x, c0 - 0.052, (z0 + z1) / 2), 0.026, 0.016, (0, -1, 0)),
                          CH, "Fracture_03", 0))
    decal(decals, cs, "DecalCylinderCover", "hazard_stripes", (0, c0 - 0.05, 0.685), (0, -1, 0))
    for k, y in enumerate((-4.40, -2.80, -1.10, 0.55)):   # (straps over the cylinders above and under the cradle)
        cs.append(new(f"StrapTop{k}", H["cbox"]((-0.58, y - 0.06, 0.47), (0.58, y + 0.06, 0.86)), D, "Fracture_03", 2))
        cs.append(new(f"StrapUnder{k}", H["cbox"]((-0.56, y - 0.06, -1.11), (0.56, y + 0.06, -0.74)), D, "Fracture_03", 2))
    # (its decals: on each side plate a data plate and a barcode behind the cheek, a tag and a serial over the lightening
    # holes, hazard stripes under them, a caution label and a remote-operation label on its front panel; a serial along each
    # recuperator; hazard stripes over the tube on the front block's face, a warning under it)
    for s in (-1, 1):
        side = "LR"[(s + 1) // 2]
        for name, key, y, z in (("Plate", "label_plate", -4.78, 0.14), ("Barcode", "label_barcode", -4.78, -0.16),
                                ("Tag", "label_a2", -1.45, 0.30), ("Serial", "label_serial", 0.175, 0.30),
                                ("Stripes0", "hazard_stripes", -1.125, -0.46), ("Stripes1", "hazard_stripes", 0.175, -0.46),
                                ("Caution", "label_caution", 1.00, 0.22), ("Remote", "label_remote", 1.00, -0.20)):
            decal(decals, cs, f"DecalCradle{name}{side}", key, (s * CRADLE_HALF, y, z), (s, 0, 0))
        x, z, r = RECUP[0]
        n = Vector((s * 0.5, 0, math.sqrt(0.75)))   # (60 degrees up its outer side)
        decal(decals, cs, f"DecalRecuperator{side}", "label_serial", tuple(Vector((s * x, -3.60, z)) + n * r), tuple(n), (0, s, 0))
    decal(decals, cs, "DecalFrontStripes", "hazard_stripes", (0, c1, 0.68), (0, 1, 0))
    decal(decals, cs, "DecalFrontWarning", "label_hv_hazard", (0, c1, -0.80), (0, 1, 0))
    return cs


def outline(kind):
    """The farthest levels: plain boxes and prisms in one material (at most 32 triangles a model)."""
    out = []
    if kind in ("base", "pieces"):   # (the plinth; the carriage and the cradle as one prism, seen from the side)
        out.append(new("OutlineBase", H["cbox"]((-2.45, -7.45, -HZ), (2.45, -0.65, PLINTH_TOP)), P, "Fracture_01", 9))
        side = ((-5.50, PLINTH_TOP), (-1.90, PLINTH_TOP), (CRADLE[1], -1.10), (CRADLE[1], 0.85), (-5.50, 0.85))
        out.append(new("OutlineCradle", H["solid"]([(x, y, z) for x in (-0.95, 0.95) for y, z in side]), P, "Fracture_03", 9))
    if kind in ("gun", "pieces"):   # (a four-sided bar, the gun's length)
        r = 0.36
        bar = [(r, 0.0), (0.0, r), (-r, 0.0), (0.0, -r)]
        out.append(new("OutlineGun", H["loft_y"](bar, BREECH[0], [(x * 0.85, z * 0.85) for x, z in bar], BRAKE[1]), P, "Fracture_04", 9))
    return out


GUN_LEVELS = 4                       # (its own: LEVELS 0 .. 2, the outline)


def gun_level(level, suffix="", group=INTACT, props=None):
    """The gun's objects at one of its own levels."""
    if level >= GUN_LEVELS - 1:
        return [o for c in outline("gun") for o in [realise(c, 8, suffix=suffix, group=group, props=props)] if o]
    return [o for c in gun if c.keep >= level >= c.first for o in [realise(c, LEVELS[level], suffix=suffix, group=group, props=props)] if o]


def build_level(kind, level):
    """kind: base (the block whole, without its gun), fractured, deformed (in pieces, a still copy of the gun in its piece),
    gun (the gun alone: the part of its own, made in block space, its dummy at the origin)."""
    F["clear"]()
    if kind == "gun":
        return gun_level(level, props={"Type": "Subpart"})
    pieces = kind != "base"
    if level == FAR:
        return [o for c in outline("pieces" if pieces else kind) for o in [realise(c, 8, group=INTACT, bare=pieces)] if o]
    objs = []
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        o = realise(c, LEVELS[level], group=None if pieces else INTACT, dent=0.03 if kind == "deformed" else 0.0)
        if o:
            objs.append(o)
    if pieces:   # (the gun, still, in its piece: hidden while the part of its own is there)
        objs += gun_level(min(level + 1, GUN_LEVELS - 1), suffix="_Subpart", group="Fracture_04")
    return objs


# ------------------------------------------------------------------------------------------------------------ the forge
sdk = H["find_sdk_folder"]()
port = H["load_port"](sdk)
decals = F["ftdecal"].load(sdk)
gun = gun_parts(decals)
cs = base_parts(port, decals)
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "oculus": f"{STEM}_Oculus"}
parts_by_kind, materials, triangles, plans, unlocked = {}, {}, {}, {}, []
piece_boxes = {}
for kind, base_name in names.items():
    k = "gun" if kind == "oculus" else kind
    last = GUN_LEVELS - 1 if k == "gun" else FAR
    counts = []
    for level in range(last + 1):
        objs = build_level(k, level)
        counts.append(F["triangles_of"](objs))
        if os.environ.get("FORGE_DEBUG") == kind:
            print(f"DEBUG {kind} level {level}:", sorted(((F['triangles_of']([o]), o.name) for o in objs), reverse=True)[:25])
        if level == 0:
            lo, hi = F["bounds_box"](objs)
    count, limits, surface = H["sdk_plan"](lo, hi, counts[0], kind in ("fractured", "deformed"))
    chosen = [0]
    if kind == "oculus" or counts[0] > limits[0]:
        chosen = list(range(last + 1))   # (all its own levels, its limits unlocked in its meta: the oculi's way)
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
        objs = build_level(k, level)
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
# the block's, in boxes on the cell grid where they can be (a block's cells become boxes as the game loads it: few is best):
# the deck mount (its plinth), the carriage, the cradle, the gun's breech where it slides back to, the
# gun's tube and brake (a round strikes it where it is at rest); a column in a corner (the block stays 3.5 m tall: TOP); its
# underside a mount face (the SDK allows this block 7 colliders)
box = lambda name, lo, hi: (name, *H["hull"](H["box_points"](Vector(lo) + Vector((0, 0, LIFT)), Vector(hi) + Vector((0, 0, LIFT)))))   # noqa: E731
#   (in the layout's space, moved up LIFT as the models are)
shapes = [box("Plinth", (-HX, -HY, -HZ), (HX, -0.50, -2.00)),
          box("Carriage", (-1.50, -5.50, -2.00), (1.50, -1.75, 0.50)),
          box("Cradle", (-0.75, CRADLE[0], -1.25), (0.75, CRADLE[1], 1.00)),
          box("Breech", (-0.50, BREECH[0] - RECOIL - 0.05, -0.50), (0.50, CRADLE[0], 0.50)),
          box("Gun", (-0.40, CRADLE[1], -0.35), (0.40, BRAKE[1], 0.35)),
          box("occupancy_Corner", (HX - 0.25, -HY, -2.00), (HX, -HY + 0.25, TOP))]   # (a column from the plinth: a lone cell
# up there made the block's cells two islands, which the game splits off forever: ftforge.cell_islands)
collider_points = sum(len(p) for n, p, t in shapes if not n.startswith("occupancy"))
quad = [(-2.45, -7.45, -BZ), (2.45, -7.45, -BZ), (2.45, -0.55, -BZ), (-2.45, -0.55, -BZ)]   # (it mounts by its plinth's underside)
shapes.append(("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2]))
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
if span != [(-HX, HX), (-HY, HY), (-BZ, BZ)]:
    raise SystemExit(f"forge: the block's cells span {span}, not 5 x 15 x {2 * BZ} m")


# ------------------------------------------------------------------------------------------------------------- the icon
DECAL_PREVIEW = {"AtlasDecal_Parts02": (0.95, 0.45, 0.05, 1), "AtlasDecal_Stickers01": (0.95, 0.85, 0.05, 1),
                 "AtlasDecal_Stickers02": (0.10, 0.55, 1.00, 1)}   # (the views' decals, bright: Blender has no atlas here)


def render_icon(path, eye, scale, target=(0, 0.3, -0.7), size=200, decals=False):
    F["clear"]()
    for c in cs + gun:
        if c.first == 0 and (decals or not c.material.startswith("AtlasDecal")):   # (the icon without them: too small)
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
    target = Vector(target) + Vector((0, 0, LIFT))   # (the models moved up LIFT)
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


render_icon(os.path.join(OUT, f"{STEM}_200.png"), (16.0, 12.0, 9.0), 15.5)
if os.environ.get("FORGE_VIEWS"):   # (looks from other sides, for checking it: FORGE_VIEWS=<folder>)
    for name, eye, scale, at in (("side", (30, 0, 0), 15.6, (0, 0, 0)), ("back", (12, -20, 9), 15, (0, -2, -1)), ("front", (9, 22, 6), 15, (0, 0, -1)),
                                 ("breech", (6, -9, 4), 6.5, (0, -5.5, -0.8)), ("brake", (5, 4, 2.5), 3.2, (0, 6.8, 0)),
                                 ("cradle", (8, 3, 5), 8.5, (0, -2, -0.5)), ("top", (0.01, 0, 30), 15.6, (0, 0, 0))):
        render_icon(os.path.join(os.environ["FORGE_VIEWS"], f"artillery_{name}.png"), eye, scale, at, 900, decals=True)

layout = {
    "gun": "artillery", "stem": STEM, "glow": GLOW, "size": "large", "half": HX, "front": HY,
    "muzzle": MUZZLE, "muzzle_at": [0.0, MUZZLE, LIFT], "oculus": 0.0, "recoil": RECOIL,
    "bore": BORE_R, "mouth": round(MUZZLE - BRAKE[1], 4),   # (its bore's radius, its mouth ahead of the brake: its flash's size)
    "brake": [round(MUZZLE - y, 3) for y, hl, hh in PORTS], "brake_half": BRAKE_HALF[0],   # (its side ports behind the mouth: its side blasts)
    # (its own ports: the 5 m Rocket Launcher's port dummies moved where its port meshes are, as far inside as theirs)
    "ports": None, "large_ports": {"ConveyorBottom": [BOTTOM_PORT[0], BOTTOM_PORT[1], round(-BZ + 0.0227, 4)]},
    "particles": [0.0, -3.3, -1.0 + LIFT], "construction": [0.0, -3.3, -1.0 + LIFT],
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": len(cells), "collider_points": collider_points,
    "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cs) + len(gun)} parts, {len(cells)} cells, {collider_points} collider points, muzzle {MUZZLE}, "
      f"triangles {triangles}, unlocked {unlocked} -> {OUT}")
