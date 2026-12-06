# Forges the L.A.S.E.R ship guns: tri-barrel naval turrets (the user, with photos of a battleship's main guns firing: "lets do a
# 10m "Cruiser Turret" and a 15m "Battleship Turret" done to look like Tri-barrel ship guns; you can also use the existing
# cannon barrels on the dual heavy photon turret as well as base the initial design off of the 5m heavy artillery so they don't
# look out of place next to each other, just make the ship guns larger and incorporate the turret shape and gun layout from the
# battleship images"):
#   - the base: the Plasma Artillery's (tools/artillery/forge_plasma_artillery.py) M times (its octagonal plinth, trim, deck and
#     ring), the game's large conveyor port and access terminal at their own size;
#   - the gunhouse (S1): a battleship turret's: slab sides leaning in a little, a broad sloped face plate, cut-back shoulders,
#     a flat roof with a bevelled edge, a rangefinder hood out of each flank; painted
#     armour plates with the game's decals, rows of bolts;
#   - the guns (S2): three side by side on one elevation axis just behind the face plate, in a mantlet drum filling the gun
#     opening, each with a blast boot where it leaves the drum, each barrel the Dual Heavy Photon Autocannon's (the artillery's
#     caged glass barrel with its glowing coils) BS times across and stretched LY times along, its bell and oculus at its tip.
# Everything is laid out at the artillery's size (a 5 m block) and scaled M times: the Cruiser Turret 10 x 5 x 10 m (M 2), the
# Battleship Turret 15 x 7.5 x 15 m (M 3), the Super-Heavy Turret 20 x 10 x 20 m (M 4, four guns).
#
#   blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- sdkmod/LASER/Assets/CruiserTurret --cruiser
#   blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- sdkmod/LASER/Assets/BattleshipTurret --battleship
#
# The models are laid out as the turrets': base (block space, from the underside), s1 (the gunhouse, block space), s2 (the guns,
# their own space: the origin on their elevation axis), s2glow (the guns' glowing coils), eye (an oculus, spinning while it
# fires: one in each bell), fractured and deformed (in pieces). Writes tools/shipgun/<cruiser|battleship>.json for
# tools/shipgun/make_ship_turrets.py.
import bpy, sys, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import ftforge  # noqa: E402
import ftlitflower  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
KIND = "superheavy" if "--superheavy" in argv else "battleship" if "--battleship" in argv else "cruiser"
argv = [a for a in argv if a not in ("--cruiser", "--battleship", "--superheavy")]
OUT = os.path.abspath(argv[0] if argv else ".")
os.makedirs(OUT, exist_ok=True)
STEM = {"cruiser": "CruiserTurret", "battleship": "BattleshipTurret", "superheavy": "SuperHeavyTurret"}[KIND]
LAYOUT = os.path.join(HERE, KIND + ".json")
M = {"cruiser": 2.0, "battleship": 3.0, "superheavy": 4.0}[KIND]   # (the artillery's size this many times)

# ---- the fixed guns' forge (and through it the artillery's and the 3.5 m turret's), up to its own forging
FIXED = os.path.join(TOOLS, "fixed", "forge_fixed_heavy.py")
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
H, A = F["H"], F["A"]
F["ZS"] = 0.0                        # (a turret's models are laid out from its underside)
C, LEVELS, FAR, GLOW = A["C"], F["LEVELS"], F["FAR"], F["GLOW"]
P, D, CH = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome"
new, placed = F["new"], F["placed"]
SCALE = Matrix.Scale(M, 4)

# ---- the block (block space, metres)
HALF_B, HALF_Z = 2.5 * M, 1.25 * M   # its half width and half height
TOP = 2.45 * M                       # its collision this high (the artillery's 2.45, M times)
RING_TOP = A["RING"][3] * M          # the head's turning ring's top (its azimuth origin)
TERMINAL_AT = (A["TERMINAL_AT"][0] * M, A["PLINTH_TOP"] * M / 2)   # the game's terminal in the plinth's front: x, its middle's height
# ---- the gunhouse (the artillery's units: x M in block space); the turning axis at (0, 0)
Z0, Z1, Z2 = A["RACE"][3], 1.95, 2.03   # its foot (on the race), its eaves, its roof (a bevel between)
HOUSE_TOP = math.ceil((Z2 + 0.10) * M / 0.05) * 0.05   # (block space: the hoods' top, the gunhouse's highest)
# the top port (the user: "the large conveyor points on the top of the turret housing like we did for the 5m
# artillery, use the large conveyor ports"): the game's large port facing up on a still round pedestal on the turning axis over
# the roof (the head turns under it), its face MOUNT_Z, a grid line. (the user: other turrets "aren't placeable
# on top") none of the block's cells over MOUNT_Z are claimed but one corner's (the block keeps its size). Later that day (the
# user: the port "isn't properly flush on top", and the turrets placed on top "can overhang as well as they don't sit flush
# against the head of the turret ... making the armor on the top of the turret a bit taller and wider") the roof armour rises to
# ARMOR_TOP, just under MOUNT_Z, so what stands on the port sits on it; it reaches out round the turning axis (ARMOR_R, as far
# as the guns let it) so a base on top never hangs over it whichever way the head turns; the port sits in a pocket in its
# pedestal, now sunk in a round hole in the armour (the pedestal 0.35 to 0.5 m over the roof for an hour before)
ROOF_TOP = (Z2 + 0.045) * M          # (the old roof plate's top)
MOUNT_Z = math.ceil((ROOF_TOP + 0.10) / 0.25 - 1e-9) * 0.25
ARMOR_TOP = MOUNT_Z - 0.006          # (block space) the roof armour's top
ARMOR_BEVEL = min(0.04, (ARMOR_TOP / M - Z2) / 2)   # (artillery units) its edge's bevel
ARMOR_IN = 0.18                       # its edge this far in from the eaves (artillery units; the plate's 0.30 before)
BASE_5M = math.hypot(A["HALF"], A["HALF"] - A["CHAMFER"])   # (m) a 5 m Future Tech turret's base: its corners this far out
BASES = (("5 m", BASE_5M), ("3.5 m", BASE_5M * 0.7), ("2.5 m", BASE_5M * 0.5))   # (the 3.5 m and 2.5 m turrets' plinths)
# its plan at its foot and at its eaves (counter-clockwise from the right flank's back; every corner within HEAD_R of the turning
# axis, so it turns inside the block): slab flanks, short shoulders, a broad face plate sloping back 0.58 to the eaves, a square
# back with its corners cut. Widened at the front (the user: the barrels "still look too close together, lets push
# each one apart from the middle by 1m and widen the turret head out a little"): a broader face plate set further back (the
# turning circle allows no more), cut-back shoulders (0.36 wide at 1.80 ahead before) all but gone
FOOT = [(1.95, -1.50), (2.20, -0.60), (2.22, 0.60), (2.08, 1.36), (-2.08, 1.36), (-2.22, 0.60), (-2.20, -0.60), (-1.95, -1.50),
        (-1.45, -1.95), (1.45, -1.95)]
LEAN = [0.07, 0.07, 0.10, 0.58, 0.10, 0.07, 0.07, 0.06, 0.06, 0.06]   # how far each wall (FOOT's edge k to k+1) leans in to the eaves


def leaned(poly, ins):
    """A convex polygon (counter-clockwise) with each edge moved in its own distance: its corners where the moved edges meet
    (each wall a flat face between the two)."""
    n = len(poly)
    lines = []
    for k in range(n):
        a, b_ = Vector(poly[k]), Vector(poly[(k + 1) % n])
        d = (b_ - a).normalized()
        out = Vector((d.y, -d.x))
        lines.append((a - out * ins[k], d))
    pts = []
    for k in range(n):
        (p, d), (q, e) = lines[k - 1], lines[k]
        t = ((q - p).x * e.y - (q - p).y * e.x) / (d.x * e.y - d.y * e.x)
        c = p + d * t
        pts.append((round(c.x, 5), round(c.y, 5)))
    return pts


EAVE = leaned(FOOT, LEAN)
ROOF_IN = 0.08                       # the roof: the eaves moved in this far (the bevel)
FACE = 3                             # (the face plate: FOOT/EAVE's edge 3 to 4)
HEAD_R = 2.49                        # (the gunhouse's reach from the turning axis)
# ---- the guns (their own space: the elevation axis at the origin, ahead +Y, up +Z; the artillery's units)
Y_T, PIVOT = 1.00, 1.38              # the elevation axis in block space (artillery units): ahead of the turning axis, height
BS = 0.80                            # each barrel: the artillery's this many times across ...
LY = 1.30                            # ... and this many times as long
BOOT = (0.30, 0.66, 0.330, 0.285)    # each gun's blast boot: from, to (along it), its radius there and at its front
X0 = A["PLATE"][1]                   # (the artillery's barrel stands on its face plate's front: its parts from here)
# the three guns across: the outer ones 0.92 out (0.74 at first; the user: "widen the barrels out a little bit"), then 1 m further
# out (block space; the user: "push each one apart from the middle by 1m")
OUTER = 0.92 + 1.0 / M
GUN_XS = (-OUTER, 0.0, OUTER)
if KIND == "superheavy": # (the Super-Heavy Turret, 20 m: four guns, the Battleship's 3.76 m apart, the user: "a 20m
    #   "Super-Heavy Turret" ... that has 4 barrels done like the 15m Battleship turret")
    GAP = 3.76 / M
    GUN_XS = (-1.5 * GAP, -0.5 * GAP, 0.5 * GAP, 1.5 * GAP)
    OUTER = 1.5 * GAP
if KIND == "cruiser": # (the Cruiser, 10 m: two guns, the user: "give the 10m cruiser gun 2 barrels instead of
    #   3; keep the tri-barrels on the battleship guns"; as far apart as its three's neighbours were)
    OUTER = (0.92 + 1.0 / M) / 2
    GUN_XS = (-OUTER, OUTER)
# each gun 2.5 m shorter (block space, the user: "scale down the barrels length by 2.5m as well so the bounding boxes
# can be smaller"): its stretch along made less by that much
SHORTER = 2.5
LY -= SHORTER / (BS * (A["BELL_FOOT_Y"] - X0) * M)
DRUM_R, DRUM_X = 0.40, round(OUTER + BS * A["MOUNT_R"] + 0.05, 4)   # the mantlet drum round them: radius, half its length
OPEN = (round(DRUM_X + 0.06, 4), 0.95, 1.82)   # the gun opening in the face plate: half its width, its sill and its head (block z)
Y_OFF = DRUM_R - 0.02 - BS * X0      # (each barrel moved along so its collar stands on the drum's front)
BELL_SHIFT = BS * (LY - 1) * (A["BELL_FOOT_Y"] - X0)   # (its bell and oculus moved out with the stretched barrel's tip)
MUZZLE_G = Y_OFF + BS * A["MUZZLE"] + BELL_SHIFT        # where its shells leave (its own space, along it)
OCULUS_G = Y_OFF + BS * A["OCULUS_Y"] + BELL_SHIFT
MOUTH_G = Y_OFF + BS * A["MOUTH"] + BELL_SHIFT
T = Vector((0, Y_T * M, PIVOT * M))  # the guns' elevation axis, block space
K_E = A["K"] * BS * M                # its oculi: the Plasma Cannon's this many times
BARREL_R = A["SLEEVE"][0] * BS * M   # (a barrel's radius, block space: the outline)
INTACT = "Fracture_05"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]   # the plinth, port and terminal; the deck and ring; the gunhouse; the guns
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]
PLATE_PROUD = A["PLATE_PROUD"]

if max(math.hypot(x, y) for x, y in FOOT + EAVE) > HEAD_R:
    raise SystemExit("forge: the gunhouse would reach past its turning circle")
if max(abs(x) for x in GUN_XS) + BS * A["MOUNT_R"] > DRUM_X - 0.03:
    raise SystemExit("forge: the outer guns' collars would reach past the drum's ends")


def wall_reach():
    """The hit drum's radius (artillery units): the nearest of the gunhouse's walls to the turning axis, the face plate aside,
    halfway up them (the drum can't turn with the head, so round at its flanks' and back's distance: a round meets it at their
    face, never in the air beside them)."""
    n, out = len(FOOT), []
    for k in range(n):
        if k == FACE:
            continue
        a = (Vector(FOOT[k]) + Vector(EAVE[k])) / 2
        b_ = (Vector(FOOT[(k + 1) % n]) + Vector(EAVE[(k + 1) % n])) / 2
        d = (b_ - a).normalized()
        out.append(abs(a.x * d.y - a.y * d.x))
    return min(out)


HIT_R = wall_reach()
# the head's fixed collision (and the hidden hit drum, its twin): the head's outline as it faces ahead (its foot's corners, its
# flank hoods) taken together with a circle HEAD_HIT_R round (artillery units), one convex shape (evening, the user,
# screenshots 1-3: players flew inside its sides and back past the round drum at its nearest wall (HIT_R); asked between the
# whole turning circle, the outline alone and this, the user: "Rest shape + rounder corners"). It can't turn with the head
# (SE2's turning parts have no physics): facing ahead it fits the head, turned its walls stay inside the circle and only its
# corners' tips (out to 2.49) pass it.
HEAD_HIT_R = 2.25


def head_outline():
    """The head's fixed collision's outline (artillery units, counter-clockwise, convex): the hull of the foot (FOOT) and a
    24-sided circle HEAD_HIT_R round (the flank hoods boxes of their own: HOOD_BOXES)."""
    pts = [Vector(p) for p in FOOT]
    pts += [Vector((HEAD_HIT_R * math.cos(2 * math.pi * (k + 0.5) / 24), HEAD_HIT_R * math.sin(2 * math.pi * (k + 0.5) / 24))) for k in range(24)]
    pts = sorted(set((round(p.x, 5), round(p.y, 5)) for p in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p_ in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p_) <= 1e-9:
            lower.pop()
        lower.append(p_)
    for p_ in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p_) <= 1e-9:
            upper.pop()
        upper.append(p_)
    return lower[:-1] + upper[:-1]


HEAD_OUTLINE = head_outline()
HOOD = [2.00, 2.40, -0.45, 0.25, 1.58]   # the flank hoods (gunhouse_parts): inner, outer x, back, front (with their caps), foot
#   (inner x set under the roof armour's edge once its plan is known: HOOD_IN below)


def hood_top():
    """The flank hoods' top (artillery units): 1 mm under the roof armour's (night, the user, screenshot 123: "make
    the side armor chunks a bit wider to be flush with the armor on the top": the Battleship's stood 0.1 m under it)."""
    return (ARMOR_TOP - 0.001) / M


def hood_boxes():
    """The flank hoods' boxes as they stand facing ahead, block space: [(low corner, high corner)]."""
    x0, x1, y0, y1, z0 = HOOD
    zt = hood_top()
    return [(Vector((min(s_ * x0, s_ * x1) * M, y0 * M, z0 * M)), Vector((max(s_ * x0, s_ * x1) * M, y1 * M, zt * M))) for s_ in (1, -1)]


def under_hood(x, y, z, r):
    """Whether a round thing (artillery units: its middle, radius r) would be even partly inside a flank hood."""
    x0, x1, y0, y1, z0 = HOOD
    return x0 - r < abs(x) < x1 + r and y0 - r < y < y1 + r and z > z0 - r


def face_y(z):
    """The face plate's front (artillery units) at height z."""
    return FOOT[FACE][1] + (EAVE[FACE][1] - FOOT[FACE][1]) * (z - Z0) / (Z1 - Z0)


def face_half(z):
    return FOOT[FACE][0] + (EAVE[FACE][0] - FOOT[FACE][0]) * (z - Z0) / (Z1 - Z0)


if face_half(PIVOT) - OPEN[0] < 0.15:
    raise SystemExit("forge: the face plate would be too thin either side of the gun opening")
if Y_T + DRUM_R < face_y(PIVOT) + 0.15 or Y_T + DRUM_R * math.cos(math.asin(min(1.0, (OPEN[2] - 0.04 - PIVOT) / DRUM_R))) < face_y(OPEN[2]):
    raise SystemExit("forge: the drum wouldn't stand out of the face plate across the opening")


def side(k, t, h):
    """A point on the gunhouse's wall over its edge k (k to k+1), t along it, h of the way up, and the wall's outward normal."""
    n = len(FOOT)
    a, b_ = Vector((*FOOT[k], Z0)), Vector((*FOOT[(k + 1) % n], Z0))
    c, d = Vector((*EAVE[k], Z1)), Vector((*EAVE[(k + 1) % n], Z1))
    lo, hi = a.lerp(b_, t), c.lerp(d, t)
    p = lo.lerp(hi, h)
    nrm = (b_ - a).cross(hi - lo).normalized()
    if nrm.dot(Vector((p.x, p.y, 0))) < 0:
        nrm = -nrm
    return p, nrm


def head(c):
    """c, made in the artillery's units (block space), the gunhouse's part."""
    return placed(c, SCALE, "Fracture_03", "s1")


# ------------------------------------------------------------------------------------------------------------ the base
def base_parts(port, terminal, decals):
    """The artillery's base M times (its plinth again at the block's size, carved for the game's port and terminal at their own
    size; the labels either side of its terminal left out: they'd stand off it)."""
    cs = []
    for c in A["base_parts"](port, {}, decals):
        if c.name in ("Plinth", "PlinthPlain", "Port", "DecalFrontSerial", "DecalFrontPlate") or c.name.startswith("Terminal"):
            continue
        cs.append(placed(c, SCALE, part="base"))
    tw, th, td = ftforge.TERMINAL_SIZE
    tx, tz = TERMINAL_AT
    top = A["PLINTH_TOP"] * M
    oct_ = A["octagon"](A["HALF"] * M, A["CHAMFER"] * M)
    pocket_port = A["prism_z"](F["ftturret"].grown(port["outline"], 0.0008), -0.05, port["top"] + 0.002)
    pocket_term = A["cbox"]((tx - tw / 2 - 0.004, HALF_B - td - 0.002, tz - th / 2 - 0.004), (tx + tw / 2 + 0.004, HALF_B + 0.05, tz + th / 2 + 0.004))
    cs.append(new("Plinth", A["carved"](A["prism_z"](oct_, 0.0, top), [pocket_port, pocket_term]), P, "Fracture_01", 2))
    cs.append(new("PlinthPlain", A["prism_z"](oct_, 0.001, top), P, "Fracture_01", 3, first=3))
    cs.append(placed(C("Port", A["mesh_data"](port["levels"]), "ConveyorsAtlas", "base", "Fracture_01", 3, {"SECTION": "ConveyorBottom01"}), None))
    for name, levels in sorted(terminal.items()):   # (its case level with the plinth's face)
        cs.append(placed(C(f"Terminal{name}", ftforge.mesh_levels(ftforge.placed(levels, (tx, HALF_B - td, tz)), H["level_of"]), name,
                           "base", "Fracture_01", 2, {"SECTION": ftforge.TERMINAL_SECTION}), None))
    here = []   # (a label under the terminal, at the game's size)
    F["ftturret"]._decal(decals, here, "DecalFrontSerial", "label_serial", (tx, HALF_B + 0.0005, tz - th / 2 - 0.08), (0, 1, 0), None, "base", "Fracture_01")
    cs += [placed(C(*e[:4], e[4], e[5], e[6], e[7]), None) for e in here]
    # the hit drum: the gunhouse's turning circle to its hoods' top, in the base model's detail only, hidden while the
    # turret works (make_ship_turrets hides the base's _Subpart parts then). The game bakes a block's precise mesh once, its
    # turning parts pointing ahead, and a round must meet it as well as the collision, so rounds passed through a head turned
    # aside; the turning parts have none now and this drum stands in for the head wherever it points. (The base's own precise
    # mesh must stay: the game makes a block's mount points from it, and without one no turret could be placed.)
    # (the user: "a bit larger than their model, lets make it flush with the turret head") it reaches the
    # gunhouse's flank and back walls (HIT_R, not its corners' turning circle) and stops at the roof armour's top.
    cs.append(new("HitDrum", A["prism_z"]([(x * M, y * M) for x, y in HEAD_OUTLINE], RING_TOP, ARMOR_TOP), P + "_Subpart", "Fracture_03", 0))
    for i, (lo, hi) in enumerate(hood_boxes()):   # (the hoods' own, as the collision's HoodL/R)
        cs.append(new(f"HitDrumHood{i}", A["cbox"](tuple(lo), tuple(hi)), P + "_Subpart", "Fracture_03", 0))
    # the top port: the underside's large port turned up, its face MOUNT_Z, in a pocket in a still round pedestal (
    # the user: the port "isn't properly flush on top": the pedestal's top had filled it in), the pedestal sunk in the armour's
    # round hole with a dark ring round it at the armour's top (the gunhouse's piece: it goes when that breaks)
    pocket = [(x, -y) for x, y in F["ftturret"].grown(port["outline"], 0.0008)]   # (the port turned over: y the other way)
    cs.append(new("TopPlatform", A["carved"](A["prism_z"](A["ring_poly"](PEDESTAL_R, 32), Z2 * M + 0.002, MOUNT_Z - 0.002),
                                             [A["prism_z"](pocket, MOUNT_Z - port["top"] - 0.002, MOUNT_Z + 0.05)]), P, "Fracture_03", 2))
    cs.append(new("TopPlatformRim", A["tube"]((0, 0, ARMOR_TOP - 0.009), PEDESTAL_R + 0.03, PEDESTAL_R - 0.02, 0.022, segs_scale=1.0,
                                              inner=False), D, "Fracture_03", 1))
    top = C("TopPort", A["mesh_data"](port["levels"]), "ConveyorsAtlas", "base", "Fracture_03", 3, {"SECTION": "ConveyorTop01"},
            xf=Matrix.Translation((0, 0, MOUNT_Z)) @ Matrix.Rotation(math.pi, 4, "X"))
    cs.append(placed(top, None))
    return cs


# ------------------------------------------------------------------------------------------------------------ the gunhouse
SKIRT_R = round(A["RING"][0] + 0.06, 4)        # the head's skirt: its radius (over the base's ring), from, to (artillery units)
SKIRT_Z = (A["DECK_TOP"] + 0.02, Z0 + 0.005)   # (its top at the gunhouse's foot: higher, it buried the frame's sill)


def outside_foot(x, y, margin):
    """Whether (x, y) is at least margin outside the gunhouse's foot (FOOT, counter-clockwise)."""
    n = len(FOOT)
    for k in range(n):
        (ax, ay), (bx, by) = FOOT[k], FOOT[(k + 1) % n]
        ex, ey = bx - ax, by - ay
        if (ex * (y - ay) - ey * (x - ax)) / math.hypot(ex, ey) < -margin:
            return True
    return False


def opening():
    """The gun opening's cutter (artillery units): across the face plate, from just behind the drum's axis out."""
    w, z0, z1 = OPEN
    return A["cbox"]((-w, Y_T - 0.05, z0), (w, 3.0, z1))


def gunhouse_parts(decals):
    cs = []
    roof = F["ftturret"].grown(EAVE, -ROOF_IN)
    body = A["loft3"]([FOOT, EAVE], [Z0, Z1])
    cs.append(head(C("Gunhouse", A["carved"](body, [opening()]), P, "s1", "Fracture_03", 3)))
    cs.append(head(C("GunhousePlain", A["loft3"]([FOOT, EAVE], [Z0, Z1]), P, "s1", "Fracture_03", 9, first=3)))
    cs.append(head(C("RoofBevel", A["loft3"]([EAVE, roof], [Z1 - 0.001, Z2]), P, "s1", "Fracture_03", 3)))
    # its skirt (evening, the user, screenshots 33/44/77: "the bases of the 10m, 15m and 20m turret heads where they
    # rotate; lets make it so that part is covered by the base of turret head and can't be seen inside of": the base's ring
    # stood out ahead of the face plate and behind the back, a gap over it under the guns): a round apron turning with the head
    # over the ring (the artillery's chrome race on it till then), from just over the deck to the gunhouse's foot,
    # chrome bolts round its shelf where it shows (outside the foot)
    cs.append(head(C("Skirt", A["prism_z"](A["ring_poly"](SKIRT_R, 64), SKIRT_Z[0], SKIRT_Z[1]), P, "s1", "Fracture_03", 3)))
    cs.append(head(C("SkirtLip", A["tube"]((0, 0, SKIRT_Z[0] + 0.03), SKIRT_R + 0.012, SKIRT_R - 0.02, 0.06, segs_scale=1.0, inner=False),
                     D, "s1", "Fracture_03", 2)))
    for k in range(48):
        a_ = 2 * math.pi * (k + 0.5) / 48
        x, y = (SKIRT_R - 0.05) * math.cos(a_), (SKIRT_R - 0.05) * math.sin(a_)
        if not outside_foot(x, y, 0.06):
            continue
        cs.append(head(C(f"SkirtBolt{k}", A["hexagon_bolt"]((x, y, SKIRT_Z[1]), 0.022, 0.012, (0, 0, 1)), CH, "s1", "Fracture_03", 0)))
    # (inside the opening, behind the drum: a dark lining before, removed, the user, screenshot 666: "the panel along
    #  the hinge that I outlined is still there": its top stood above the drum along the hinge; the opening's walls are the
    #  gunhouse's own faces)
    w, s0, s1 = OPEN
    # a frame round the opening on the face plate: four dark bars, chrome bolts along them; laid flat on the face (the
    # user: "the panel along the front of the barrel hinges isn't quite flush with the face of the panel": 0.035 proud before, its
    # inner edges a step at the opening)
    n_face = side(FACE, 0.5, 0.5)[1]
    FRAME_PROUD = 0.004
    # (its top bar, the lintel, was taken off by mistake and put back: the panel meant was the opening's lining)
    # (the sill's foot over the skirt's top night, the user, screenshot 321: "the black panel along the bottom is
    #  clipping into the top of the stand for the turret heads": it reached 0.85, under the gunhouse's foot into the skirt)
    sill_foot = max(s0 - 0.10, SKIRT_Z[1] + 0.015)
    for name, (xa, za, xb, zb) in {"Sill": (-w - 0.12, sill_foot, w + 0.12, s0), "Lintel": (-w - 0.12, s1, w + 0.12, s1 + 0.10),
                                   "JambR": (w, s0, w + 0.12, s1), "JambL": (-w - 0.12, s0, -w, s1)}.items():
        corners = [(xa, face_y(za), za), (xb, face_y(za), za), (xb, face_y(zb), zb), (xa, face_y(zb), zb)]
        cs.append(head(C(f"Frame{name}", A["panel3"](corners, n_face, FRAME_PROUD), D, "s1", "Fracture_03", 2)))
    for k in range(11):   # (bolts along the sill and the lintel)
        x = -w - 0.06 + (2 * w + 0.12) * k / 10
        for z in ((sill_foot + s0) / 2, s1 + 0.05):
            at = Vector((x, face_y(z), z)) + n_face * FRAME_PROUD
            cs.append(head(C(f"FrameBolt{k}_{int(z * 100)}", A["hexagon_bolt"](tuple(at), 0.022, 0.012, tuple(n_face)), CH, "s1", "Fracture_03", 0)))
    # painted armour plates on the walls (not the face plate), the game's decals on them
    walls = {0: [(0.30, ("label_hv_hazard",)), (0.70, ("label_serial",))], 1: [(0.35, ("label_a2", "label_plate")), (0.75, ("label_barcode",))],
             2: [(0.5, ("label_remote", "label_plate"))], 4: [(0.5, ("label_remote", "label_plate"))],
             5: [(0.65, ("label_a2", "label_plate")), (0.25, ("label_barcode",))], 6: [(0.70, ("label_hv_hazard",)), (0.30, ("label_serial",))],
             7: [(0.5, ("vent_dots", "grille"))], 8: [(0.22, ("label_mainframe",)), (0.78, ("vent_dots", "grille", "label_barcode"))],
             9: [(0.5, ("vent_dots", "grille"))]}
    here = []
    for k, labels in walls.items():
        lo_t, hi_t, lo_h, hi_h = 0.10, 0.90, 0.16, 0.82
        if k in (0, 5):   # (the flanks' backs: the rangefinder hoods stand on them)
            lo_t, hi_t = 0.08, 0.92
        if k in (1, 5):   # (the flanks, the hoods over them: the plates reach further back so their back screws stand behind the
            # hoods; night, the user, screenshot 1234: "half of the rivet on the sides near the large armor chunk is
            #   hidden underneath it")
            lo_t, hi_t = min(lo_t, 0.05), max(hi_t, 0.95)
        corners = [side(k, t, h)[0] for t, h in ((lo_t, lo_h), (hi_t, lo_h), (hi_t, hi_h), (lo_t, hi_h))]
        nrm = side(k, 0.5, 0.5)[1]
        cs.append(head(C(f"WallPlate{k}", A["panel3"](corners, nrm, PLATE_PROUD), P, "s1", "Fracture_03", 1)))
        wide = (corners[1] - corners[0]).length * M
        tall = (corners[3] - corners[0]).length * M
        for t, keys in labels:
            key = A["fitting"](decals, keys, (wide * 0.38, tall * 0.7))
            if key:
                p, n = side(k, lo_t + (hi_t - lo_t) * t, (lo_h + hi_h) / 2)
                F["ftturret"]._decal(decals, here, f"DecalWall{k}_{int(t * 100)}", key, tuple(p * M + n * (PLATE_PROUD * M + 0.0008)), tuple(n), None, "s1", "Fracture_03")
        for i, (t, h) in enumerate(((lo_t + 0.03, lo_h + 0.05), (hi_t - 0.03, lo_h + 0.05), (hi_t - 0.03, hi_h - 0.05), (lo_t + 0.03, hi_h - 0.05))):
            p, n = side(k, t, h)
            if under_hood(p.x, p.y, p.z, 0.0375 / M + 0.01):
                raise SystemExit(f"forge: wall {k}'s screw {i} would be under a flank hood")
            F["ftturret"]._decal(decals, here, f"DecalWallScrew{k}_{i}", "screw_big", tuple(p * M + n * (PLATE_PROUD * M + 0.0008)), tuple(n), None, "s1", "Fracture_03")
    cs += [placed(C(*e[:4], e[4], e[5], e[6], e[7]), None, "Fracture_03", "s1") for e in here]
    # a row of chrome bolts along the eaves
    n = len(EAVE)
    for k in range(n):
        if k == FACE:
            continue
        a, b_ = Vector((*EAVE[k], Z1)), Vector((*EAVE[(k + 1) % n], Z1))
        steps = max(2, int((b_ - a).length / 0.32))
        nrm = side(k, 0.5, 0.5)[1]
        for j in range(1, steps):
            at = a.lerp(b_, j / steps) - Vector((nrm.x, nrm.y, 0)).normalized() * (ROOF_IN + 0.04)   # (on the roof, just in from its edge)
            at.z = Z2 - 0.001
            if under_hood(at.x, at.y, at.z, 0.03):
                continue   # (under a flank hood)
            cs.append(head(C(f"EaveBolt{k}_{j}", A["hexagon_bolt"](tuple(at), 0.020, 0.010, (0, 0, 1)), CH, "s1", "Fracture_03", 0)))
    # the roof armour (a raised painted plate with its own bevel before): ARMOR_POLY (in from the eaves, out round the
    # turning axis ahead of the face plate, a brow over the gun opening) up to ARMOR_TOP, its edge bevelled, a round hole on the
    # turning axis for the still pedestal; the game's decals on it (the chevrons ahead of the pedestal, under it before)
    top = ARMOR_TOP / M
    bevel = ARMOR_BEVEL
    armour = A["loft3"]([ARMOR_POLY, ARMOR_POLY, F["ftturret"].grown(ARMOR_POLY, -bevel)], [Z2 - 0.002, top - bevel, top])
    hole = A["prism_z"](A["ring_poly"]((PEDESTAL_R + 0.01) / M, 32), Z2 - 0.01, top + 0.05)
    cs.append(head(C("RoofArmour", A["carved"](armour, [hole]), P, "s1", "Fracture_03", 2)))
    here = []
    chev = F["ftdecal"].get(decals, "chevrons")["size"][0]   # (its length along the roof, m)
    chev_y = (PEDESTAL_R + 0.10 + chev / 2) / M
    for name, key, at in (("RoofChevrons", "chevrons", (0.0, chev_y)), ("RoofHazard", "hazard_stripes", (0.0, -1.05)), ("RoofSerial", "label_serial", (0.9, -0.3)),
                          ("RoofBarcode", "label_barcode", (-0.9, -0.3))):
        if name == "RoofChevrons" and chev_y + chev / 2 / M > ARMOR_R - 0.08:
            continue   # (no room ahead of the pedestal)
        F["ftturret"]._decal(decals, here, f"Decal{name}", key, (at[0] * M, at[1] * M, ARMOR_TOP + 0.0008), (0, 0, 1), (0, 1, 0), "s1", "Fracture_03")
    cs += [placed(C(*e[:4], e[4], e[5], e[6], e[7]), None, "Fracture_03", "s1") for e in here]
    # a rangefinder hood out of each flank (a battleship turret's "ears"): a box with a sloped front and a cut nose (its glass
    # window slits gone, the user: "remove the glass panel from the side armor chunks")
    for s in (1, -1):
        x_in, x_out, y0, y1, zt = HOOD[0], HOOD[1], HOOD[2], HOOD[3] - 0.10, hood_top()   # (under the armour's edge, just under its top)
        sect = [(x_in, HOOD[4]), (x_out, HOOD[4]), (x_out, zt - 0.08), (x_out - 0.08, zt), (x_in, zt)]
        sect = [(s * x, z) for x, z in sect]
        if s < 0:
            sect = list(reversed(sect))
        cs.append(head(C(f"Hood{s}", A["loft_y"](sect, y0, [(x, z) for x, z in sect], y1), P, "s1", "Fracture_03", 3)))
        cs.append(head(C(f"HoodCap{s}", A["loft_y"]([(x * 0.985 if abs(x) > x_in + 0.01 else x, z) for x, z in sect], y1, [(x * 0.96 if abs(x) > x_in + 0.01 else x, z - (0.06 if z > 1.7 else 0)) for x, z in sect], y1 + 0.10),
                           P, "s1", "Fracture_03", 2)))
        for j, y in enumerate((-0.35, -0.15, 0.05)):
            cs.append(head(C(f"HoodBolt{s}_{j}", A["hexagon_bolt"]((s * (x_out + 0.001), y, 1.70), 0.020, 0.010, (s, 0, 0)), CH, "s1", "Fracture_03", 0)))
    # (the sight hoods at the roof's front corners removed, the user: "remove the top chunk outlined in red")
    return cs


# ------------------------------------------------------------------------------------------------------------ the guns
BARREL = F["BARREL"]
BELL = F["BELL"]


BOWL_KINDS = ("battleship", "cruiser", "superheavy")   # (the turrets with the terraced bowl for an oculus: the Cruiser's and the
# Super-Heavy's evening; the Super-Heavy's Mandelbrot ball (mandel_objects) set aside then, the user: "set aside
#   the current oculus on the 20m turret and copy the cruiser oculus for it; then push the detail higher")


def gun_parts(decals):
    """The guns (block space, laid out at no elevation): the mantlet drum (dark rims and chrome hubs at its ends, a trunnion
    into each cheek), and for each gun a blast boot and the artillery's barrel BS times across, LY times along, its bell and
    oculus at its tip. Returns (the guns, their bells)."""
    g = Matrix.Translation(T) @ SCALE   # (the guns' own space, artillery units, to block space)
    gun, bells = [], []

    def add(c, m=Matrix.Identity(4)):
        gun.append(placed(c, g @ m, "Fracture_04", "s2glow" if c.material == GLOW else "s2"))
    add(C("Drum", A["cyl"]((0, 0, 0), DRUM_R, 2 * DRUM_X, axis="X", segs_scale=1.0), P, "s2", "Fracture_04", 3))
    for s in (-1, 1):
        add(C(f"DrumRim{s}", A["tube"]((s * (DRUM_X - 0.015), 0, 0), DRUM_R + 0.012, DRUM_R - 0.06, 0.04, axis="X", segs_scale=1.0, inner=False), D, "s2", "Fracture_04", 2))
        add(C(f"DrumHub{s}", A["cyl"]((s * (DRUM_X + 0.01), 0, 0), 0.16, 0.04, axis="X", segs_scale=0.5), CH, "s2", "Fracture_04", 2))
        add(C(f"Trunnion{s}", A["cyl"]((s * (DRUM_X + 0.035), 0, 0), 0.10, 0.04, axis="X", segs_scale=0.5), CH, "s2", "Fracture_04", 1))   # (in the
        # opening, short of its sides: 0.12 long before, its end through the face plate, the user: "move the chrome
        #   metal pins down so they can't be seen clipping into the model")
    for k in range(12):   # (bolts round the drum's crown between the guns)
        x = -DRUM_X + 0.10 + (2 * DRUM_X - 0.20) * k / 11
        if min(abs(x - gx) for gx in GUN_XS) < 0.40:
            continue
        for a in (60, 90, 120):
            r = math.radians(a)
            at = Vector((x, DRUM_R * math.cos(r), DRUM_R * math.sin(r)))
            add(C(f"DrumBolt{k}_{a}", A["hexagon_bolt"](tuple(at), 0.020, 0.010, tuple(Vector((0, math.cos(r), math.sin(r))))), CH, "s2", "Fracture_04", 0))
    stretch = Matrix.Translation((0, X0, 0)) @ Matrix.Diagonal((1, LY, 1, 1)) @ Matrix.Translation((0, -X0, 0))
    for i, x in enumerate(GUN_XS):
        tag = "RCL"[i] if len(GUN_XS) == 3 else "ABCD"[i]
        y0, y1, r0, r1 = BOOT
        add(C(f"Boot{tag}", A["cyl"]((x, (y0 + y1) / 2, 0), r0, y1 - y0, axis="Y", radius2=r1), D, "s2", "Fracture_04", 3))
        for j, t in enumerate((0.35, 0.62, 0.86)):   # (its folds)
            y = y0 + (y1 - y0) * t
            r = r0 + (r1 - r0) * t
            add(C(f"BootFold{tag}{j}", A["torus_y"]((x, y, 0), r, 0.016, sides=6, segs_scale=0.5), D, "s2", "Fracture_04", 1))
        place = Matrix.Translation((x, Y_OFF, 0)) @ Matrix.Scale(BS, 4)
        for c in A["s2_parts"](decals):
            if c.name in BELL:
                if KIND in BOWL_KINDS and c.name == "SocketFloor":   # (its bowl oculus (OCULUS); it cut through the bowl's middle: see BOWL_GROW)
                    continue
                c.name = f"{c.name}_{tag}"
                bells.append(placed(c, g @ Matrix.Translation((0, BELL_SHIFT, 0)) @ place, "Fracture_04", "s2"))
            elif c.name.startswith(BARREL) and not c.name.startswith(("AccelFar", "DecalBarrel")):   # (its far discs: the SDK's limit
                #   there; its decals: made for its own radius)
                c.name = f"{c.name}_{tag}"
                add(c, place @ stretch)
    return gun, bells


def outline(kind):
    """The farthest level: plain boxes in one material (at most 32 triangles a model)."""
    out = []
    if kind in ("base", "pieces"):
        out.append(new("OutlineBase", A["cbox"]((-HALF_B, -HALF_B, 0.0), (HALF_B, HALF_B, RING_TOP)), P, "Fracture_01", 9))
    if kind in ("s1", "pieces"):
        out.append(new("OutlineHead", A["cbox"]((-2.20 * M, -1.92 * M, RING_TOP), (2.20 * M, max(1.20, ARMOR_R) * M, ARMOR_TOP)), P, "Fracture_03", 9))
    if kind in ("s2", "pieces"):
        mouth = T.y + MOUTH_G * M
        out.append(new("OutlineGuns", A["cbox"]((GUN_XS[0] * M - BARREL_R, T.y, T.z - BARREL_R), (GUN_XS[-1] * M + BARREL_R, mouth, T.z + BARREL_R)), P, "Fracture_04", 9))
    if kind == "s2glow":
        y = T.y + (Y_OFF + BS * (X0 + LY * (A["STATIONS"][0] - X0))) * M
        y1 = T.y + (Y_OFF + BS * (X0 + LY * (A["STATIONS"][-1] - X0))) * M
        r = BARREL_R * 0.5
        out.append(new("OutlineCoils", A["cbox"]((GUN_XS[0] * M - r, y, T.z - r), (GUN_XS[-1] * M + r, y1, T.z + r)), GLOW, "Fracture_04", 9))
    for c in out:
        if kind in ("s2", "s2glow"):
            c.place = Matrix.Translation(-T)
    return out


# ------------------------------------------------------------------------------------------------------- the roof armour
def armour_poly(r):
    """The roof armour's plan (artillery units, counter-clockwise): the roof ARMOR_IN in from its eaves, and round the turning
    axis r out (ahead of the face plate: a brow)."""
    ring = [(r * math.cos(2 * math.pi * i / 48), r * math.sin(2 * math.pi * i / 48)) for i in range(48)]
    return F["ftturret"].convex_hull_2d(F["ftturret"].grown(EAVE, -ARMOR_IN) + ring)


def armour_reach(want, limit=45, margin=0.03):
    """How far round the turning axis the roof armour may reach (artillery units, want at most): its plan clear, by margin
    (m), of every point of the guns (but the drum's, turning in place under it) between the roof and the armour's top as they
    tip from level to limit degrees. The guns laid out in block space (gun_parts'; before gun_space)."""
    import numpy as np
    F["clear"]()
    objs = [o for c in gun + bells if c.first == 0 and not c.name.startswith(("Drum", "Trunnion"))
            for o in [F["realise"](c, LEVELS[0], bare=True)] if o]
    p = np.array([tuple(v) for v in A["points_of"](objs)]) - np.array(tuple(T))
    F["clear"]()
    lo, hi = Z2 * M - margin, ARMOR_TOP + margin
    band = []
    for deg in range(limit + 1):
        a = math.radians(deg)
        y = p[:, 1] * math.cos(a) - p[:, 2] * math.sin(a) + T.y
        z = p[:, 1] * math.sin(a) + p[:, 2] * math.cos(a) + T.z
        keep = (z >= lo) & (z <= hi)
        band.append(np.stack([p[keep, 0], y[keep]], axis=1) / M)
    band = np.concatenate(band)

    def clear(r):
        poly = np.array(armour_poly(r))
        e = np.roll(poly, -1, axis=0) - poly
        n = np.stack([e[:, 1], -e[:, 0]], axis=1)
        n /= np.linalg.norm(n, axis=1)[:, None]
        d = ((band[:, None, :] - poly[None, :, :]) * n[None, :, :]).sum(axis=2)
        return not (d <= margin / M).all(axis=1).any()
    if clear(want):
        return want, len(band)
    lo_r, hi_r = 0.0, want
    if not clear(lo_r):
        raise SystemExit("forge: the guns meet the roof armour even at its smallest")
    for _ in range(24):
        mid = (lo_r + hi_r) / 2
        lo_r, hi_r = (mid, hi_r) if clear(mid) else (lo_r, mid)
    return lo_r, len(band)


# ------------------------------------------------------------------------------------------------------------ the forge
sdk = H["find_sdk_folder"]()
decals = F["ftdecal"].load(sdk)
port = A["load_port"](sdk)
PEDESTAL_R = max(math.hypot(x, y) for x, y in port["outline"]) + 0.10   # (the top port's still pedestal, m)
gun, bells = gun_parts(decals)
ARMOR_R, banded = armour_reach((BASE_5M + 0.05) / M)
ARMOR_POLY = armour_poly(ARMOR_R)


def poly_x(poly, y):
    """The outermost x of a convex plan (artillery units) at y."""
    xs = []
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if min(ay, by) <= y <= max(ay, by) and ay != by:
            xs.append(abs(ax + (bx - ax) * (y - ay) / (by - ay)))
    return max(xs)


# the flank hoods reach in under the roof armour's bevelled edge (night, the user, screenshot 123: "make the side armor
# chunks a bit wider to be flush with the armor on the top": a groove between them, the hoods 2.00 in): their tops just under its
# top, so the armour's top runs on over them without a seam
HOOD[0] = round(min(poly_x(ARMOR_POLY, HOOD[2] + (HOOD[3] - HOOD[2]) * j / 20) for j in range(21)) - ARMOR_BEVEL - 0.04, 4)
fits = [name for name, r in BASES if r + 0.02 <= ARMOR_R * M]
print(f"forge: the roof armour reaches {ARMOR_R * M:.2f} m round the turning axis ({banded} gun points checked), to "
      f"{ARMOR_TOP:.3f} m up: {', '.join(fits) or 'no'} turrets' bases sit on it without hanging over")
base = base_parts(port, ftforge.load_terminal(sdk), decals)
head_ = gunhouse_parts(decals)
for c in base:
    c.part = "base"
for c in base + head_:
    if c.material == GLOW:
        raise SystemExit(f"forge: {c.name} glows but isn't on the guns (only the guns have a glow model)")
cs = base + head_ + gun + bells
for c in cs:
    c.block_place = getattr(c, "place", None)
TO_GUN = Matrix.Translation(-T)


def gun_space(on):
    """The guns' parts laid out in their own space (on) or the block's."""
    for c in gun + bells:
        c.place = (TO_GUN @ (c.block_place or Matrix.Identity(4))) if on else c.block_place


EYES = [Vector((x * M, T.y + OCULUS_G * M, T.z)) for x in GUN_XS]
BARRELS = [[round(x * M, 4), round(T.y + MUZZLE_G * M, 4), round(T.z, 4)] for x in GUN_XS]
F["K_E"] = K_E   # (eye_objects' scale)

# ---- the Super-Heavy's oculi: a Mandelbrot set (the user: "Mandelbrot Set Video 2" by Aokoroko, Wikimedia Commons,
# CC0: "lets make this effect into moving sub-part that spins inside the barrel like the oculus did"; nested turning squares for
# an hour before, "isn't very detailed"). The old orb's ball in each bell, its front half glowing with the picture
# (make_mandelbrot_glow.py: the brightness of one of the video's frames; make_ship_turrets puts it in the glow's mask, so it
# shines in the block's paint as the orb's petals did and the dark stays dark), its back dark; spinning as the oculi do.
OCULUS = "bowl" if KIND in BOWL_KINDS else "flower" # (the bowl: below; "mandelbrot", the Super-Heavy's ball before
#   evening, kept: mandel_objects)
MANDEL = "MandelbrotGlow"            # (its glow's slot: a material of its own, make_ship_turrets)
DOME_SEGS = [(96, 30), (48, 15), (32, 10), (16, 6), (8, 3)]   # (round it, front to middle: by its detail level)
DOME_BACK = 115.0                     # (degrees from its front: the dark back reaches this far round, into the socket)


# Its engraving (the same day, the user: "engrave the new oculus model for the 20m heavy turret with the mandala that we did for
# it; so the emissive part of the pattern is cut into the model, like the flower of life emissive pattern is on the other
# oculus"): at its nearest level the picture's lit bands are grooves ENGRAVE_DEPTH (of its radius) deep, their floors glowing
# with the picture, their walls chrome, the rest of its front dark metal. Where: the picture's brightness, blurred ENGRAVE_BLUR
# cells (the fractal's specks joined into its bands), over ENGRAVE_LIT, on a grid of ENGRAVE_N cells across the picture, each
# groove's edge where the brightness crosses that (marching squares); none near the picture's rim (it fades out there).
MANDEL_PICTURE = os.path.join(TOOLS, "..", "assets", "textures", "mandelbrot_oculus.png")
ENGRAVE_N, ENGRAVE_BLUR, ENGRAVE_LIT, ENGRAVE_DEPTH, ENGRAVE_RIM = 88, 0.7, 0.24, 0.012, 0.96
_engrave = {}


def engrave_field():
    """The blurred picture's brightness less ENGRAVE_LIT at the grid's points ([i][j]: u = i / N, v = j / N): over 0 is cut."""
    if "field" not in _engrave:
        import numpy as np
        im = bpy.data.images.load(os.path.abspath(MANDEL_PICTURE))
        w, h = im.size
        px = np.array(im.pixels[:]).reshape(h, w, 4)[:, :, 0]   # (its rows from the bottom: v up, as its UVs)
        bpy.data.images.remove(im)
        n = ENGRAVE_N
        sigma = ENGRAVE_BLUR * w / n
        k = np.arange(-int(3 * sigma) - 1, int(3 * sigma) + 2)
        g = np.exp(-0.5 * (k / sigma) ** 2)
        g /= g.sum()
        px = np.apply_along_axis(lambda a: np.convolve(a, g, "same"), 1, px)
        px = np.apply_along_axis(lambda a: np.convolve(a, g, "same"), 0, px)
        field = [[0.0] * (n + 1) for _ in range(n + 1)]
        for i in range(n + 1):
            for j in range(n + 1):
                u, v = i / n, j / n
                if 2 * math.hypot(u - 0.5, v - 0.5) >= ENGRAVE_RIM:
                    field[i][j] = -1.0
                else:
                    f = float(px[min(h - 1, int(v * h)), min(w - 1, int(u * w))]) - ENGRAVE_LIT
                    field[i][j] = f if f != 0.0 else -1e-6
        _engrave["field"] = field
    return _engrave["field"]


def engraved_cells():
    """The grid's cells split where the brightness crosses ENGRAVE_LIT: [(lit, [(u, v, crossing), ...]), ...], each piece
    counter-clockwise in the picture (a saddle cell by its middle's brightness)."""
    if "cells" in _engrave:
        return _engrave["cells"]
    f, n = engrave_field(), ENGRAVE_N
    out = []
    for i in range(n):
        for j in range(n):
            corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(2 * math.hypot(a / n - 0.5, b / n - 0.5) > 1.0 for a, b in corners):
                continue
            val = [f[a][b] for a, b in corners]
            pts = [(a / n, b / n) for a, b in corners]
            lit = [x > 0 for x in val]

            def cross(k):
                m = (k + 1) % 4
                t = val[k] / (val[k] - val[m])
                return (pts[k][0] + (pts[m][0] - pts[k][0]) * t, pts[k][1] + (pts[m][1] - pts[k][1]) * t, True)
            if all(lit) or not any(lit):
                out.append((lit[0], [(*p, False) for p in pts]))
                continue
            if lit == [True, False, True, False] or lit == [False, True, False, True]:   # (a saddle)
                s = lit.index(True)   # (the lit corners s, s + 2)
                c = [(*pts[(s + k) % 4], False) for k in range(4)]
                p = [cross((s + k) % 4) for k in range(4)]   # (p[k]: on the edge from corner s + k to s + k + 1)
                if sum(val) / 4 > 0:   # (the lit corners joined through the middle)
                    out += [(True, [c[0], p[0], p[1], c[2], p[2], p[3]]), (False, [p[0], c[1], p[1]]), (False, [p[2], c[3], p[3]])]
                else:
                    out += [(False, [p[0], c[1], p[1], p[2], c[3], p[3]]), (True, [p[3], c[0], p[0]]), (True, [p[1], c[2], p[2]])]
                continue
            for side in (True, False):
                poly = []
                for k in range(4):
                    if lit[k] == side:
                        poly.append((*pts[k], False))
                    if lit[k] != lit[(k + 1) % 4]:
                        poly.append(cross(k))
                out.append((side, poly))
    _engrave["cells"] = out
    return out


def mandel_engraved(r, at):
    """The engraved front (engraved_cells): its glowing floors, its dark face, its chrome walls, as bmeshes with their UVs."""
    import bmesh
    at = Vector(at)

    def place(u, v, radius):
        du, dv = u - 0.5, v - 0.5
        rho = min(1.0, 2 * math.hypot(du, dv))
        ph = math.atan2(dv, du)
        th = math.radians(90.0 * rho)
        return (Vector((radius * math.sin(th) * math.cos(ph), radius * math.cos(th), radius * math.sin(th) * math.sin(ph))) + at,
                (0.5 + 0.5 * rho * math.cos(ph), 0.5 + 0.5 * rho * math.sin(ph)))
    depth = ENGRAVE_DEPTH * r
    meshes = {}
    for name in ("floor", "face", "walls"):
        bm = bmesh.new()
        meshes[name] = (bm, bm.loops.layers.uv.new("UVMap"), {})

    def vert(name, u, v, radius):
        bm, _, seen = meshes[name]
        key = (round(u, 7), round(v, 7))
        if name == "walls" or key not in seen:
            co, uv = place(u, v, radius)
            seen[key] = (bm.verts.new(co), uv)
        return seen[key]

    def face(name, vs, outward, smooth):
        bm, uvl, _ = meshes[name]
        ring = []
        for v in vs:
            if not ring or ring[-1][0] is not v[0]:
                ring.append(v)
        if len(ring) > 1 and ring[0][0] is ring[-1][0]:
            ring.pop()
        if len(ring) < 3:
            return
        try:
            fc = bm.faces.new([v for v, _ in ring])
        except ValueError:   # (a sliver folded onto itself where the grid meets the rim)
            return
        fc.normal_update()
        if fc.normal.dot(outward(fc)) < 0:
            fc.normal_flip()
        for loop in fc.loops:
            loop[uvl].uv = next(uv for vv, uv in ring if vv is loop.vert)
        fc.smooth = smooth
    radial = lambda fc: fc.calc_center_median() - at   # noqa: E731
    for lit, poly in engraved_cells():
        name, radius = ("floor", r - depth) if lit else ("face", r)
        face(name, [vert(name, u, v, radius) for u, v, _ in poly], radial, True)
        if not lit:
            continue
        mid = sum((place(u, v, r - depth)[0] for u, v, _ in poly), Vector()) / len(poly)
        for k in range(len(poly)):   # (its walls: along its edges between two crossings, facing into the groove)
            a, b = poly[k], poly[(k + 1) % len(poly)]
            if a[2] and b[2]:
                quad = [vert("walls", a[0], a[1], r), vert("walls", b[0], b[1], r), vert("walls", b[0], b[1], r - depth),
                        vert("walls", a[0], a[1], r - depth)]
                face("walls", quad, lambda fc, m=mid: m - fc.calc_center_median(), False)
    return {name: (bm, uvl) for name, (bm, uvl, _) in meshes.items()}


def mandel_objects(level, at=(0.0, 0.0, 0.0), suffix="", group=None, props=None, bare=False):
    """The Super-Heavy's oculus at one of its levels, its middle at at (block metres; its axle +Y): the old orb's ball, its
    front half the picture's circle laid on from its front point as far across the picture as round the ball (azimuthal
    equidistant: its middle as big as its rim), engraved at its nearest level (mandel_engraved), its back dark (its own
    levels: DOME_SEGS)."""
    import bmesh
    n_round, n_along = DOME_SEGS[min(level, len(DOME_SEGS) - 1)]
    r = ftlitflower.R * K_E
    objs = []
    if level == 0:
        made = mandel_engraved(r, at)
        for name, material, key in (("MandelbrotFront", MANDEL, "floor"), ("MandelbrotFace", MANDEL, "face"), ("MandelbrotWalls", CH, "walls")):
            bm, _ = made[key]
            bm.normal_update()
            me = bpy.data.meshes.new(name)
            bm.to_mesh(me)
            bm.free()
            me.materials.append(F["mat"](material + suffix))
            o = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(o)
            if not bare:
                F["tag"](o, group or INTACT, props)
            objs.append(o)
    for name, material, a0, a1, rows in (("MandelbrotFront", MANDEL, 0.0, 90.0, n_along),
                                        ("MandelbrotBack", D, 90.0, DOME_BACK, max(1, n_along // 3))):
        if level == 0 and a0 == 0.0:
            continue
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")

        def point(t, ph):
            th = math.radians(t)
            return (Vector((r * math.sin(th) * math.cos(ph), r * math.cos(th), r * math.sin(th) * math.sin(ph))) + Vector(at),
                    (0.5 + 0.5 * t / 90.0 * math.cos(ph), 0.5 + 0.5 * t / 90.0 * math.sin(ph)))
        angles = [a0 + (a1 - a0) * k / rows for k in range(rows + 1)]
        rings = []
        for t in angles:
            ring = [point(t, 2 * math.pi * j / n_round) for j in range(n_round)] if t > 0 else [point(0.0, 0.0)]
            rings.append([(bm.verts.new(co), u) for co, u in ring])
        for lo, hi in zip(rings, rings[1:]):
            for j in range(n_round):
                k = (j + 1) % n_round
                quad = [lo[j % len(lo)], hi[j], hi[k], lo[k % len(lo)]]
                if len(lo) == 1:
                    quad = [lo[0], hi[j], hi[k]]
                face = bm.faces.new([v for v, _ in reversed(quad)])
                for loop, (_, u) in zip(face.loops, reversed(quad)):
                    loop[uv].uv = u
                face.smooth = True
        bm.normal_update()
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(F["mat"](material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        if not bare:
            F["tag"](o, group or INTACT, props)
        objs.append(o)
    return objs


# ---- the Battleship's oculi (the user, with screenshots of the Super-Heavy's: "lets copy it onto the 15m battleship
# turret; then rework the battleship oculus to be a concave dome that rotates inside the barrel; make the mandelbrot pattern on
# it look terraced extending downwards into the middle of the dome"): a bowl where the ball was, its rim at the ball's widest,
# open out of the bell, spinning about its axle as the oculi do. The Super-Heavy's picture is laid across it (its rim the
# picture's rim). Each whole ring of the picture's bands is a step down from the rim: its brightness blurred BOWL_BLUR px, lit
# over BOWL_LIT, a lit piece that goes BOWL_COVER of the way round counted as a ring, each crossing of one along a ray from the
# rim a level deeper. The terraces glow with the picture, their risers are dark metal, down to a deep middle BOWL_DEPTH of its
# radius down (each level held BOWL_MARGIN inside the old ball, so it clears the bell); its back the ball's back half, dark.
BOWL_BLUR, BOWL_LIT, BOWL_MINW, BOWL_COVER, BOWL_RIM = 6.0, 0.14, 0.010, 0.85, 0.96
# (the Cruiser's copy, evening, the user: "copy the battleship turret oculus onto the cruiser turret; make the cruiser
# copy look more detailed, since it will be a bit smaller": its picture less blurred and narrower bands counted, so more and
# finer terraces, on a finer grid)
if KIND == "cruiser":
    BOWL_BLUR, BOWL_LIT = 5.0, 0.12
elif KIND == "superheavy":   # (finer still: its field and grid finer than the Cruiser's (finer yet drew spokes: 720 x 1296))
    BOWL_BLUR, BOWL_LIT = 5.0, 0.12
BOWL_DEPTH, BOWL_MARGIN = 0.85, 0.05
# (evening, the user, screenshot 11: the bowl "is covered by the inside of the barrel": it sat at the ball's place, at
# the bottom of the bell's dark socket (its wall 1.108 balls' radii round, its lip 0.478 ahead), whose floor cut through its deep
# middle and whose wall hid its rim. Now the socket has no floor in the Battleship's bells, and the bowl is BOWL_GROW times the
# ball across, its rim BOWL_AHEAD of the ball's middle (both in the ball's radii): at the lip, just inside the wall.)
BOWL_GROW, BOWL_AHEAD = 1.09, 0.46
BOWL_FIELD = (400, 720)                   # (its level field's grid: rings, round)
BOWL_SEGS = [(120, 192), (40, 72), (16, 40)]   # (its terraces' grid by detail level, rings and round; past them a plain disc)
if KIND == "cruiser":
    BOWL_FIELD, BOWL_SEGS = (560, 1008), [(168, 288), (48, 96), (16, 40)]
elif KIND == "superheavy":
    BOWL_FIELD, BOWL_SEGS = (640, 1152), [(216, 384), (56, 112), (16, 40)]
_bowl = {}


def bowl_field():
    """The terraces' levels over the picture: {"F": a level at each (rho, phi) of BOWL_FIELD, smoothed so its half-integer
    lines are the rings' edges; "depth": each level's depth (of the bowl's radius); "at": F at a place (rho 0 to 1)}."""
    if "F" in _bowl:
        return _bowl
    import numpy as np
    im = bpy.data.images.load(os.path.abspath(MANDEL_PICTURE))
    w, h = im.size
    px = np.array(im.pixels[:]).reshape(h, w, 4)[:, :, 0]   # (its rows from the bottom: v up, as its UVs)
    bpy.data.images.remove(im)
    k = np.arange(-int(3 * BOWL_BLUR) - 1, int(3 * BOWL_BLUR) + 2)
    g = np.exp(-0.5 * (k / BOWL_BLUR) ** 2)
    g /= g.sum()
    px = np.apply_along_axis(lambda a: np.convolve(a, g, "same"), 1, px)
    px = np.apply_along_axis(lambda a: np.convolve(a, g, "same"), 0, px)
    NR, NA = BOWL_FIELD
    rho = (np.arange(NR) + 0.5) / NR
    phi = 2 * np.pi * np.arange(NA) / NA
    R, P = np.meshgrid(rho, phi, indexing="ij")
    fx, fy = (0.5 + 0.5 * R * np.cos(P)) * w - 0.5, (0.5 + 0.5 * R * np.sin(P)) * h - 0.5
    x0 = np.clip(np.floor(fx).astype(int), 0, w - 2)
    y0 = np.clip(np.floor(fy).astype(int), 0, h - 2)
    tx, ty = fx - x0, fy - y0
    val = px[y0, x0] * (1 - tx) * (1 - ty) + px[y0, x0 + 1] * tx * (1 - ty) + px[y0 + 1, x0] * (1 - tx) * ty + px[y0 + 1, x0 + 1] * tx * ty
    lit = (val > BOWL_LIT) & (R < BOWL_RIM)
    # (along each ray, runs narrower than BOWL_MINW joined to their neighbours)
    narrow = max(1, int(BOWL_MINW * NR))
    for j in range(NA):
        col = lit[:, j]
        while True:
            runs, i = [], 0
            while i < NR:
                s = i
                while i < NR and col[i] == col[s]:
                    i += 1
                runs.append((s, i))
            short = next(((s, e) for s, e in runs if e - s < narrow and s > 0 and e < NR), None)
            if short is None:
                break
            col[short[0]:short[1]] = not col[short[0]]
        lit[:, j] = col
    # (the lit pieces, round the wrap: only those going BOWL_COVER of the way round are rings)
    label = -np.ones((NR, NA), int)
    rings = np.zeros((NR, NA), bool)
    for i0 in range(NR):
        for j0 in range(NA):
            if not lit[i0, j0] or label[i0, j0] >= 0:
                continue
            label[i0, j0] = 1
            stack, cells = [(i0, j0)], []
            while stack:
                a, b = stack.pop()
                cells.append((a, b))
                for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    na, nb = a + da, (b + db) % NA
                    if 0 <= na < NR and lit[na, nb] and label[na, nb] < 0:
                        label[na, nb] = 1
                        stack.append((na, nb))
            if len({b for _, b in cells}) >= BOWL_COVER * NA:
                for a, b in cells:
                    rings[a, b] = True
    # (each place's level: the rings' edges crossed from the rim in; then each ray set to its neighbours' middle (a thread of
    # the picture running along one ray put it out of step), and never shallower going in)
    lvl = np.zeros((NR, NA), int)
    for j in range(NA):
        n, prev = 0, False
        for i in range(NR - 1, -1, -1):
            if rings[i, j] != prev:
                n, prev = n + 1, rings[i, j]
            lvl[i, j] = n
    wide = max(3, round(3 * NA / 720))   # (as wide an angle on a finer field as the Battleship's 3 of 720: narrower, a ray drew a
    # spoke on the Cruiser's and the Super-Heavy's finer fields, evening)
    lvl = np.round(np.median(np.stack([np.roll(lvl, s, axis=1) for s in range(-wide, wide + 1)]), axis=0)).astype(int)
    for i in range(NR - 2, -1, -1):
        lvl[i] = np.maximum(lvl[i], lvl[i + 1])
    # (smoothed a cell and a half either way (of the Battleship's field: as far on a finer one): its half-integer lines the
    # edges, between the cells)
    def kernel(sigma):
        h_ = int(math.ceil(3.4 * sigma))
        k_ = np.arange(-h_, h_ + 1)
        g_ = np.exp(-0.5 * (k_ / sigma) ** 2)
        return h_, g_ / g_.sum()
    hr, gr = kernel(1.5 * NR / 400)
    ha, ga = kernel(1.5 * NA / 720)
    fl = lvl.astype(float)
    fl = np.apply_along_axis(lambda a: np.convolve(np.pad(a, hr, mode="edge"), gr, "valid"), 0, fl)
    fl = np.apply_along_axis(lambda a: np.convolve(np.concatenate([a[-ha:], a, a[:ha]]), ga, "valid"), 1, fl)
    top = int(lvl.max())
    depth = []
    for n in range(top + 1):
        rows = np.where((lvl == n).any(axis=1))[0]
        reach = (rows.max() + 1) / NR if len(rows) else 1.0
        d = min(n * BOWL_DEPTH / max(1, top), math.sqrt(max(0.0, 1 - reach * reach)) - BOWL_MARGIN)
        depth.append(max(d, depth[-1] if depth else 0.0))

    def at(r, p):
        fi = min(max(r * NR - 0.5, 0.0), NR - 1.0)
        i0 = min(int(fi), NR - 2)
        ti = fi - i0
        fj = (p % (2 * math.pi)) / (2 * math.pi) * NA
        j0 = int(fj) % NA
        tj = fj - int(fj)
        j1 = (j0 + 1) % NA
        return float((fl[i0, j0] * (1 - tj) + fl[i0, j1] * tj) * (1 - ti) + (fl[i0 + 1, j0] * (1 - tj) + fl[i0 + 1, j1] * tj) * ti)
    _bowl.update({"F": fl, "depth": depth, "at": at})
    print(f"forge: the Battleship's oculus: {top} levels, depths (of its radius) {[round(d, 3) for d in depth]}")
    return _bowl


def bowl_mesh(level):
    """The terraced bowl at one of BOWL_SEGS' levels, about its rim's middle at the origin, radius 1 (cached): {"treads",
    "risers"}: (vertices, faces, each face's UVs). Marching squares over a polar grid on the level field, each level's pieces
    flat at its depth, a riser down each edge between two levels; each level's flat pieces then merged (dissolved) and cut
    into triangles again (the picture's place on it is even across them, so big triangles keep it)."""
    if level in _bowl:
        return _bowl[level]
    import bmesh
    fld = bowl_field()
    field, depth = fld["at"], fld["depth"]
    nr, na = BOWL_SEGS[level]
    nodes = {}

    def node(i, j):   # (a grid node: its key, x, z (the rim at 1), its level value)
        if i == 0:
            return ("c",), 0.0, 0.0, field(0.0, 0.0)
        key = ("g", i, j % na)
        if key not in nodes:
            r, p = i / nr, 2 * math.pi * (j % na) / na
            nodes[key] = (key, r * math.cos(p), r * math.sin(p), field(r, p))
        return nodes[key]
    crossings = {}

    def cross(a, b, t):   # (where the level crosses t between two nodes: sampled along them, the same from either side)
        if a[0] > b[0]:
            a, b = b, a
        key = ("x", a[0], b[0], t)
        if key not in crossings:
            steps = 10
            prev_s, prev_f = 0.0, a[3]
            s_at = None
            for n in range(1, steps + 1):
                s = n / steps
                x, z = a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s
                f = field(math.hypot(x, z), math.atan2(z, x)) if n < steps else b[3]
                if (prev_f - t) * (f - t) <= 0 and prev_f != f:
                    s_at = prev_s + (s - prev_s) * (t - prev_f) / (f - prev_f)
                    break
                prev_s, prev_f = s, f
            if s_at is None:
                s_at = (t - a[3]) / (b[3] - a[3]) if b[3] != a[3] else 0.5
            crossings[key] = (key, a[1] + (b[1] - a[1]) * s_at, a[2] + (b[2] - a[2]) * s_at, t)
        return crossings[key]

    def clip(poly, t, above):
        out = []
        for n in range(len(poly)):
            a, b = poly[n], poly[(n + 1) % len(poly)]
            ina, inb = (a[3] >= t) == above, (b[3] >= t) == above
            if ina:
                out.append(a)
            if ina != inb:
                out.append(cross(a, b, t))
        return out
    pieces = []   # (level, its nodes)
    for i in range(nr):
        for j in range(na):
            cell = [node(i, j), node(i + 1, j), node(i + 1, j + 1)] + ([] if i == 0 else [node(i, j + 1)])
            fs = [c[3] for c in cell]
            lo, hi = int(math.floor(min(fs) + 0.5)), int(math.floor(max(fs) + 0.5))
            for lv in range(lo, hi + 1):
                poly = cell
                if lv > lo:
                    poly = clip(poly, lv - 0.5, True)
                if lv < hi and len(poly) >= 3:
                    poly = clip(poly, lv + 0.5, False)
                if len(poly) >= 3:
                    pieces.append((min(lv, len(depth) - 1), poly))
    out = {}
    for name in ("treads", "risers"):
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        verts = {}

        def vert(nd, lv, own=False):
            key = (nd[0], lv)
            if own or key not in verts:
                v = bm.verts.new((nd[1], -depth[lv], nd[2]))
                if own:
                    return v
                verts[key] = v
            return verts[key]
        for lv, poly in pieces:
            if name == "treads":
                vs = []
                for nd in poly:
                    v = vert(nd, lv)
                    if not vs or vs[-1] is not v:
                        vs.append(v)
                if len(vs) > 1 and vs[0] is vs[-1]:
                    vs.pop()
                if len(vs) < 3 or len(set(vs)) < len(vs):
                    continue
                try:
                    f = bm.faces.new(vs)
                except ValueError:
                    continue
                f.normal_update()
                if f.normal.y < 0:
                    f.normal_flip()
                continue
            # (its risers: down each edge between two crossings of the next level's line, facing the deeper side)
            area = sum(poly[n][1] * poly[(n + 1) % len(poly)][2] - poly[(n + 1) % len(poly)][1] * poly[n][2] for n in range(len(poly)))
            for n in range(len(poly)):
                a, b = poly[n], poly[(n + 1) % len(poly)]
                if not (a[0][0] == "x" and b[0][0] == "x" and a[3] == b[3] == lv + 0.5 and lv + 1 < len(depth)):
                    continue
                if depth[lv + 1] - depth[lv] < 1e-4 or (abs(a[1] - b[1]) < 1e-7 and abs(a[2] - b[2]) < 1e-7):
                    continue
                dx, dz = b[1] - a[1], b[2] - a[2]
                away = Vector((dz, 0.0, -dx)) * (1 if area > 0 else -1)   # (out of this level's piece)
                quad = [bm.verts.new((a[1], -depth[lv], a[2])), bm.verts.new((b[1], -depth[lv], b[2])),
                        bm.verts.new((b[1], -depth[lv + 1], b[2])), bm.verts.new((a[1], -depth[lv + 1], a[2]))]
                f = bm.faces.new(quad)
                f.normal_update()
                if f.normal.dot(away) < 0:
                    f.normal_flip()
        if name == "treads":
            bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts[:], edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="EAR_CLIP")
        bm.normal_update()
        vs = [tuple(v.co) for v in bm.verts]
        index = {v: n for n, v in enumerate(bm.verts)}
        faces = []
        for f in bm.faces:
            ids = [index[l.vert] for l in f.loops]
            faces.append((ids, [(0.5 + 0.5 * vs[n][0], 0.5 + 0.5 * vs[n][2]) for n in ids]))
        bm.free()
        out[name] = (vs, faces)
    _bowl[level] = out
    return out


def bowl_objects(level, at=(0.0, 0.0, 0.0), suffix="", group=None, props=None, bare=False):
    """The Battleship's oculus at one of its levels, its middle at at (block metres; its axle +Y): the terraced bowl (bowl_mesh)
    the old ball's radius across, its rim at the ball's widest; past BOWL_SEGS a plain disc a little in; its back the ball's
    back half, dark."""
    r = ftlitflower.R * K_E * BOWL_GROW
    base = Vector(at) + Vector((0.0, BOWL_AHEAD * ftlitflower.R * K_E, 0.0))
    objs = []

    def made(name, material, vs, faces, smooth, outward=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(base + Vector(v) * r) for v in vs], [], [ids for ids, _ in faces])
        uv = me.uv_layers.new(name="UVMap")
        for poly, (_, uvs) in zip(me.polygons, faces):
            for li, t in zip(poly.loop_indices, uvs):
                uv.data[li].uv = t
            poly.use_smooth = smooth
        if outward:   # (its faces turned out from its middle)
            me.update()
            for poly in me.polygons:
                if poly.normal.dot(poly.center - base) < 0:
                    poly.flip()
            me.update()
        me.materials.append(F["mat"](material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        if not bare:
            F["tag"](o, group or INTACT, props)
        objs.append(o)
    n_round, n_along = DOME_SEGS[min(level, len(DOME_SEGS) - 1)]
    if level < len(BOWL_SEGS):
        m = bowl_mesh(level)
        made("MandelbrotBowl", MANDEL, *m["treads"], False)
        if m["risers"][1]:
            made("MandelbrotRisers", D, *m["risers"], False)   # (dark, as the picture's own edges: chrome made them stripes)
    else:   # (far off: a disc a little in, the picture on it)
        d = 0.25 * BOWL_DEPTH
        vs = [(0.0, -d, 0.0)] + [(math.cos(2 * math.pi * j / n_round), -d, math.sin(2 * math.pi * j / n_round)) for j in range(n_round)]
        faces = [([0, 1 + (j + 1) % n_round, 1 + j], None) for j in range(n_round)]
        faces = [(ids, [(0.5 + 0.5 * vs[n][0], 0.5 + 0.5 * vs[n][2]) for n in ids]) for ids, _ in faces]
        made("MandelbrotBowl", MANDEL, vs, faces, False)
    # its back: the ball's back half (from its widest, round behind), dark
    rows = max(2, n_along // 2)
    vs, faces = [], []
    for k in range(rows + 1):
        th = math.radians(90.0 + 90.0 * k / rows)
        if k == rows:
            vs.append((0.0, math.cos(th), 0.0))
        else:
            vs += [(math.sin(th) * math.cos(2 * math.pi * j / n_round), math.cos(th), math.sin(th) * math.sin(2 * math.pi * j / n_round)) for j in range(n_round)]
    pole = len(vs) - 1
    for k in range(rows):
        for j in range(n_round):
            a, b = k * n_round + j, k * n_round + (j + 1) % n_round
            if k == rows - 1:
                ids = [a, b, pole]
            else:
                ids = [a, b, b + n_round, a + n_round]
            faces.append((ids, [(0.5, 0.5)] * len(ids)))
    made("MandelbrotBowlBack", D, vs, faces, True, outward=True)
    return objs


def eye_objects(level, at=(0.0, 0.0, 0.0), suffix="", group=None, props=None, bare=False):
    if OCULUS == "mandelbrot":
        return mandel_objects(level, at, suffix, group, props, bare)
    if OCULUS == "bowl":
        return bowl_objects(level, at, suffix, group, props, bare)
    return F["eye_objects"](level, at, suffix, group, props, bare)


KINDS = ("base", "s1", "s2", "s2glow")


def build_level(kind, level):
    """kind: one of KINDS (each in its own space: the guns' in theirs), eye (an oculus alone), fractured, deformed (the whole
    turret in its pieces, block space: the turning parts' still copies, hidden while those are there)."""
    F["clear"]()
    if kind == "eye":
        return eye_objects(level, group=INTACT, props={"Type": "Subpart"})
    pieces = kind in ("fractured", "deformed")
    gun_space(kind in ("s2", "s2glow"))
    if level == FAR:
        return [o for c in outline("pieces" if pieces else kind)
                for o in [F["realise"](c, 8, group=INTACT, bare=pieces, props=None if (pieces or kind == "base") else {"Type": "Subpart"})] if o]
    objs = []
    segs = LEVELS[level]
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        if kind in KINDS:
            if c.part != kind:
                continue
            o = F["realise"](c, segs, group=INTACT, props={"Type": "Subpart"} if kind != "base" else {})
        else:
            if c.name.startswith("HitDrum"):   # (the intact model's only, its hoods' too)
                continue
            moving = c.part != "base"
            o = F["realise"](c, segs, suffix="_Subpart" if moving else "", props={"Type": "Subpart"} if moving else {},
                             dent=0.02 * M if kind == "deformed" else 0.0)
        if o:
            objs.append(o)
    if pieces:   # (the oculi in the guns' piece, still)
        for at in EYES:
            objs += eye_objects(min(level + 1, ftlitflower.LEVELS - 1), tuple(at), suffix="_Subpart", group="Fracture_04", props={"Type": "Subpart"})
    return objs


# ------------------------------------------------------------------------------------------------------- its elevation
def max_elevation(limit=45):
    """The highest the guns tip (whole degrees, to limit): before a point of a gun outside the drum (which turns in place)
    comes into the gunhouse (outside its gun opening) or within 3 cm of the base."""
    gun_space(True)
    F["clear"]()
    objs = [o for c in gun + bells if c.first == 0 and not c.name.startswith(("Drum", "Trunnion"))
            for o in [F["realise"](c, LEVELS[0], bare=True)] if o]
    pts = [Vector(p) for p in A["points_of"](objs) if p[1] ** 2 + p[2] ** 2 > (DRUM_R * M + 0.01) ** 2]
    house = A["planes_of"]([(x * M, y * M, Z0 * M) for x, y in FOOT] + [(x * M, y * M, Z2 * M) for x, y in EAVE])
    w, s0, s1 = (v * M for v in OPEN)

    def in_opening(q):
        return abs(q.x) < w and s0 < q.z < s1 and q.y > (Y_T - 0.05) * M
    deck = A["planes_of"]([(x, y, 0.0) for x, y in A["octagon"](HALF_B, A["CHAMFER"] * M)] +
                          [(x, y, RING_TOP) for x, y in A["octagon"](A["DECK_HALF"][1] * M, (A["CHAMFER"] - 0.05) * M)])
    deg = 0
    while deg < limit:
        rot = Matrix.Rotation(math.radians(deg + 1), 3, "X")
        hit = next((p for p in pts for q in [rot @ p + T] if A["inside"](q, deck, 0.03) or (A["inside"](q, house, 0.0) and not in_opening(q))), None)
        if hit is not None:
            print(f"forge: the guns tip to {deg} degrees: at {deg + 1} their point {tuple(round(c, 3) for c in hit)} (their own space) "
                  f"meets the turret at {tuple(round(c, 3) for c in rot @ hit + T)}")
            break
        deg += 1
    # (at no elevation: nothing of them in the gunhouse but in its opening)
    bad = next((p for p in pts for q in [p + T] if A["inside"](q, house, -0.005) and not in_opening(q)), None)
    if bad is not None:
        raise SystemExit(f"forge: a gun's point {tuple(round(c, 3) for c in bad + T)} is inside the gunhouse at no elevation")
    return deg


max_elev = max_elevation()


def barrel_sweep():
    """How far the guns reach from the turning axis, and how low and high they lie, level (block space)."""
    F["clear"]()
    objs = [o for c in gun + bells if c.first == 0 for o in [F["realise"](c, LEVELS[0], bare=True)] if o]
    qs = [Vector(p) + T for p in A["points_of"](objs)]
    return max(math.hypot(q.x, q.y) for q in qs), min(q.z for q in qs), max(q.z for q in qs)


# the guns' sweep reserved (the user: screenshot 1, two turrets side by side with their barrels through each other's
# gunhouses: "can't be placed this close to each other and their barrels can't clip into other things, so they have a larger
# bounding box"): a slab round the turning axis as far as the muzzles reach, as high as the level guns, claimed as the block's
# cells but not solid (an occupancy shape: the game's cells come from a block's collision, BlockOccupancyGenerator; placing a
# block in claimed cells is refused). Since 22:30 (the user: "a lot of stuttering now with the new turret bounding boxes, maybe lets
# make them a little smaller"; the game crashed removing one: BlockOctreeComponent keeps a block's cells as boxes, BuildGroups
# grows them greedily, and the round slab's stair-steps made hundreds; at 128 or more a block takes the octree's large-index path,
# which threw in LogOperationDataMismatch): grid-aligned boxes only, the base one box, the band SWEEP_STEPS boxes stepping round
# a circle 0.9 of the muzzles' reach (its inner corners on it), so a few dozen groups (checked below, BuildGroups as the game's).
# (the user: "shrink the bounding boxes... so the barrels can be allowed to clip through things half way up the
# barrel ... more manageable with placing them down") the circle is halfway along the barrels: from the mantlet drum's front,
# where they leave the gunhouse (BARREL_ROOT), to their tips.
SWEEP_STEPS, MAX_GROUPS = 10, 100
SWEEP_REACH, SWEEP_LO, SWEEP_HI = barrel_sweep()
BARREL_ROOT = T.y + DRUM_R * M
SWEEP_R = (BARREL_ROOT + SWEEP_REACH) / 2
SWEEP_Z = (math.floor((SWEEP_LO - 0.10) / 0.25) * 0.25, math.ceil((SWEEP_HI + 0.10) / 0.25) * 0.25)

# ------------------------------------------------------------------------------------------------------------ the models
names = {"base": f"{STEM}_Base", "s1": f"{STEM}_S1", "s2": f"{STEM}_S2", "s2glow": f"{STEM}_S2Glow", "eye": f"{STEM}_Eye",
         "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed"}
parts_by_kind, materials, triangles, plans, unlocked = {}, {}, {}, {}, []
piece_boxes = {}
for kind, base_name in names.items():
    last = ftlitflower.LEVELS - 1 if kind == "eye" else FAR
    counts = []
    for level in range(last + 1):
        objs = build_level(kind, level)
        counts.append(F["triangles_of"](objs))
        if os.environ.get("FORGE_DEBUG") == kind:
            print(f"DEBUG {kind} level {level}:", sorted(((F['triangles_of']([o]), o.name) for o in objs), reverse=True)[:25])
        if level == 0:
            lo, hi = F["bounds_box"](objs)
    count, limits, surface = H["sdk_plan"](lo, hi, counts[0], kind in ("fractured", "deformed"))
    chosen = [0]
    if kind == "eye" or counts[0] > limits[0]:
        chosen = list(range(last + 1))   # (all its own levels, its limits unlocked in its meta: the turrets' oculi's way)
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
        objs = build_level(kind, level)
        materials.setdefault(kind, {})[str(lod)] = sorted({s.material.name for o in objs for s in o.material_slots})
        triangles.setdefault(kind, []).append(F["triangles_of"](objs))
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
                    po = [o for o in objs if o.get("Group") == p and o.name != "Port"]
                    if p == "Fracture_04":   # (the guns' middle only: their barrels reach out of the block)
                        po = [o for o in po if o.name.startswith(("Drum", "Trunnion", "Boot"))]
                    if not po:
                        raise SystemExit(f"forge: piece {p} has nothing in it")
                    piece_boxes[p] = F["bounds_box"](po)
        F["export_fbx"](os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
    print(f"forge: {kind}: levels {counts} -> LODs {triangles[kind]} (the SDK's {limits}{', unlocked' if kind in unlocked else ''})")

# --------------------------------------------------------------------------------------------------------- collision
# the whole block's: the plinth (upright to over the terminal), the deck, the gunhouse round about its turning axis to TOP, the
# underside a mount face
reach = HALF_B - 0.05
plinth_top = max(A["PLINTH_TOP"] * M, TERMINAL_AT[1] + ftforge.TERMINAL_SIZE[1] / 2 + 0.01)
shapes = [("Plinth", *A["hull"](A["prism_points"](A["octagon"](HALF_B, A["CHAMFER"] * M), 0.0, plinth_top))),
          ("Deck", *A["hull"](A["prism_points"](A["octagon"](A["DECK_HALF"][0] * M, (A["CHAMFER"] - 0.02) * M), plinth_top, RING_TOP))),
          # (the gunhouse's turning circle to its hoods' top, 16-sided: the precise meshes are off (make_ship_turrets
          # PRECISELESS), so a round stops on this wherever the head points; the block's corners and the air over the roof no longer do)
          # (round the hit drum, just outside its flats, to the roof armour's top; the still pedestal its own)
          # (evening the head's outline facing ahead with rounded corners: HEAD_OUTLINE, the hit drum's own)
          ("Housing", *A["hull"](A["prism_points"]([(x * M, y * M) for x, y in HEAD_OUTLINE], RING_TOP, ARMOR_TOP))),
          *[(f"Hood{'RL'[i]}", *A["hull"](A["box_points"](lo, hi))) for i, (lo, hi) in enumerate(hood_boxes())],
          ("Pedestal", *A["hull"](A["prism_points"](A["ring_poly"](PEDESTAL_R / math.cos(math.pi / 8), 8), Z2 * M, MOUNT_Z)))]
# (pieces round the port's column over the housing took the colliders over the SDK's 120 points for the Cruiser's and the
# Super-Heavy's size)


def snap(v):
    return max(HALF_B, math.floor(v / 0.25 + 0.5) * 0.25)


shapes.append(("occupancy_Block", *A["hull"](A["box_points"](Vector((-HALF_B, -HALF_B, 0.0)), Vector((HALF_B, HALF_B, MOUNT_Z))))))
# (over MOUNT_Z only a column of cells in the back left corner, so the block's cells still span its whole height (its size and
# where the game puts its model unchanged) and anything may stand on the top port:, the user: turrets "aren't
# placeable on top". A column, joined to the cells below: a lone top cell made the block's cells two islands, and the game
# split such a block off its grid forever (a crash on placing one, the same day: ftforge.cell_islands))
shapes.append(("occupancy_BlockCorner", *A["hull"](A["box_points"](Vector((-HALF_B, -HALF_B, MOUNT_Z)),
                                                                    Vector((-HALF_B + 0.25, -HALF_B + 0.25, 2 * HALF_Z))))))
steps = [i * (math.pi / 2) / SWEEP_STEPS for i in range(SWEEP_STEPS + 1)]
sweep_boxes = sorted({(snap(SWEEP_R * math.cos(steps[i])), snap(SWEEP_R * math.sin(steps[i + 1]))) for i in range(SWEEP_STEPS)})
for i, (hx, hy) in enumerate(sweep_boxes):
    shapes.append((f"occupancy_Sweep{i + 1}", *A["hull"](A["box_points"](Vector((-hx, -hy, SWEEP_Z[0])), Vector((hx, hy, SWEEP_Z[1]))))))
SWEEP_HALF = max(hx for hx, hy in sweep_boxes)
collider_points = sum(len(p) for n, p, t in shapes)
m = HALF_B - 0.05
shapes.append(("Mountpoints_Collider", [(-m, -m, 0.0), (m, -m, 0.0), (m, m, 0.0), (-m, m, 0.0)], [0, 2, 1, 0, 3, 2]))
xs, ys = [p[0] for p in port["outline"]], [p[1] for p in port["outline"]]   # (the top mount: a face over the top port, looking up)
mx0, mx1, my0, my1 = min(xs) + 0.01, max(xs) - 0.01, min(ys) + 0.01, max(ys) - 0.01
shapes.append(("Mountpoints_Collider.001", [(mx0, my0, MOUNT_Z), (mx1, my0, MOUNT_Z), (mx1, my1, MOUNT_Z), (mx0, my1, MOUNT_Z)], [0, 1, 2, 0, 2, 3]))
A["write_gltf"](os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
for kind in ("fractured", "deformed"):
    A["write_gltf"](os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
                    [(p, *A["hull"](A["box_points"](*piece_boxes[p]))) for p in PIECES])

# the block's cells, as the game counts them (turretbase.collision_cells): each cell of the 0.25 m grid a shape reaches into
CELL, eps = 0.25, 1e-4
cells = set()
for name, pts, tris in shapes:
    if name.startswith("Mountpoints"):
        continue
    planes = A["planes_of"](pts)
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    for ix in range(math.floor(lo[0] / CELL), math.ceil(hi[0] / CELL)):
        for iy in range(math.floor(lo[1] / CELL), math.ceil(hi[1] / CELL)):
            for iz in range(math.floor(lo[2] / CELL), math.ceil(hi[2] / CELL)):
                if (ix, iy, iz) in cells:
                    continue
                c0 = (ix * CELL, iy * CELL, iz * CELL)
                corners = [Vector((c0[0] + x * CELL, c0[1] + y * CELL, c0[2] + z * CELL)) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
                if any(all(n.dot(p) - d >= -eps for p in corners) for n, d in planes):
                    continue
                cells.add((ix, iy, iz))
ftforge.one_island(cells)
span = [(min(c[i] for c in cells) * CELL, (max(c[i] for c in cells) + 1) * CELL) for i in range(3)]
wide = max(HALF_B, SWEEP_HALF)
if span != [(-wide, wide), (-wide, wide), (0.0, max(2 * HALF_Z, SWEEP_Z[1]))]:
    raise SystemExit(f"forge: the block's cells span {span}, not {2 * wide} x {2 * wide} x {max(2 * HALF_Z, SWEEP_Z[1])} m")


def cell_groups(cells_in):
    """The boxes the game keeps a block's cells as (GeneratedBlockDataHelpers.BuildGroups: from a cell, grow each way while a
    whole face of cells is there)."""
    left = set(cells_in)
    groups = 0
    for start in sorted(cells_in):
        if start not in left:
            continue
        left.discard(start)
        lo, hi = list(start), list(start)
        dirs = [(a, d) for a in range(3) for d in (1, -1)]
        while dirs:
            for a, d in list(dirs):
                n = hi[a] + 1 if d > 0 else lo[a] - 1
                b, c = (a + 1) % 3, (a + 2) % 3
                face = []
                for i in range(lo[b], hi[b] + 1):
                    for j in range(lo[c], hi[c] + 1):
                        q = [0, 0, 0]
                        q[a], q[b], q[c] = n, i, j
                        face.append(tuple(q))
                if all(q in left for q in face):
                    left.difference_update(face)
                    if d > 0:
                        hi[a] += 1
                    else:
                        lo[a] -= 1
                else:
                    dirs.remove((a, d))
        groups += 1
    return groups


groups = cell_groups(cells)
if groups > MAX_GROUPS:
    raise SystemExit(f"forge: the block's cells make {groups} boxes (the game's octree misbehaves at 128 or more): keep it under {MAX_GROUPS}")
print(f"forge: its guns' sweep claimed: {len(sweep_boxes)} boxes round a {SWEEP_R:.2f} m circle (halfway along their barrels, {BARREL_ROOT:.2f} to {SWEEP_REACH:.2f} m out), "
      f"{SWEEP_HALF} m out at most, {SWEEP_Z[0]} to {SWEEP_Z[1]} m up ({len(cells)} cells in {groups} boxes)")


# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    F["clear"]()
    gun_space(False)
    rot = Matrix.Translation(T) @ Matrix.Rotation(math.radians(min(12, max_elev)), 4, "X") @ Matrix.Translation(-T)   # (its guns a little up)
    for c in cs:
        if c.first == 0:
            o = F["realise"](c, LEVELS[0], bare=True)
            if o and c in gun + bells:
                o.matrix_world = rot
    for at in EYES:
        for o in eye_objects(0, tuple(at), bare=True):
            o.matrix_world = rot
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 13.0 * M
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 2.6, 0.9)) * M
    cam.location = target + Vector((14.0, 9.0, 8.5)) * M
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

tw, th, td = ftforge.TERMINAL_SIZE
layout = {
    "stem": STEM, "glow": GLOW, "half": HALF_B, "height": 2 * HALF_Z, "bottom": 0.0, "pivot": round(T.z, 4), "trunnion": round(T.y, 4),
    "azimuth": round(RING_TOP, 4), "scale": M,
    "barrels": BARRELS,   # (each gun's muzzle, block space (Blender): where its shells leave, in turn)
    "muzzle": [0.0, round(T.y + MUZZLE_G * M, 4), round(T.z, 4)], "bore": round(A["BORE"] * BS * M, 4), "mouth": round((MOUTH_G - MUZZLE_G) * M, 4),
    "eyes": [[e.x, e.z - T.z, -round(e.y - T.y, 4)] for e in EYES], "eye_axis": [0, 0, 1], "eye_scale": K_E,   # (the guns' space, game axes)
    "view": [round(0.95 * M, 4), round(0.30 * M, 4)],   # (the turret view: this high over the elevation axis, this far ahead)
    "terminal": [TERMINAL_AT[0], HALF_B - td / 2, TERMINAL_AT[1]], "terminal_size": [tw, th],
    "conveyor": [0, 0, 0.02], "port_piece": "Fracture_01", "terminal_piece": "Fracture_01",
    "top_port": [0, 0, round(MOUNT_Z - 0.015, 4)], "top_port_piece": "Fracture_03", "mount_z": MOUNT_Z,
    "oculus": OCULUS,   # (its oculi: the orb with the Flower of Life, or the Super-Heavy's Mandelbrot set: its own glow material)
    "min_elevation": 0, "max_elevation": max_elev,
    "sweep": [round(SWEEP_R, 3), *SWEEP_Z], "sweep_half": SWEEP_HALF, "cell_groups": groups,   # (the guns' sweep its cells claim)
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": len(cells), "collider_points": collider_points,
    "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cs)} parts, {len(cells)} cells, {collider_points} collider points, tips up to {max_elev} degrees, "
      f"gun axis {tuple(round(c, 3) for c in T)}, muzzles {BARRELS}, triangles {triangles}, unlocked {unlocked} -> {OUT}")
