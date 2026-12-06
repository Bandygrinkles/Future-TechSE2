# Forges the 15m Artillery (night, the user: "a copy of the 15m fixed artillery, call it just "15m Artillery"; allow
# the 15m copy to be a hinge block as well as a gun without scripts if possible; to hold the gun housing on it's head, so it can
# be aimed up and down with the degree slider from having the hinge options in the grid menu for the gun"; "the gun heads would
# be sub-grids"; "hinges also work as conveyors too"): forge_fixed_artillery.py's howitzer as two blocks.
#   - the base (sdkmod/LASER/Assets/Artillery15, tools/fixed/hinge_base.py): a hinge, the plinth with its underside port and the
#     carriage (two rails, the cheeks with the trunnion bearings), 5 x 15 x 3.5 m as the Fixed Artillery Cannon;
#   - its head (sdkmod/LASER/Assets/Artillery15Gun, make_fixed_guns.py): the gun block the hinge makes on a grid of its own and
#     turns about the trunnions, the cradle and the gun (its part of its own, sliding back as it fires), 2 x 15 x 2.5 m.
# (the 15m Artillery Stand and Gun Mount were pulled: Workshop Mod Content/Unused Mod Content has them.)
# The trunnions moved back to the cradle's back (TY), the carriage with them, its lower half two rails the cradle swings
# between, and a pit in the plinth's top for the breech: the angles it can turn (the hinge's limits) are found here, the head
# swung (and its gun recoiled) over the base's surfaces.
#
#   blender --background --factory-startup --python tools/fixed/forge_hinge_artillery.py -- sdkmod/LASER/Assets/Artillery15 sdkmod/LASER/Assets/Artillery15Gun
#
# Writes tools/fixed/artillery15.json (the head, for make_fixed_guns.py) and tools/fixed/artillery15_base.json (the base).
# Coordinates: Blender Z up, +Y the block's front, metres; laid out in the 15 m forge's space (its underside at -HZ), the base's
# models moved up LIFT into its block, the head's ZH into its own (its block's middle on the bore's line).
import bpy, sys, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    raise SystemExit("usage: blender --background --factory-startup --python tools/fixed/forge_hinge_artillery.py -- <base folder> <head folder>")
OUT_BASE, OUT_HEAD = (os.path.abspath(a) for a in argv[:2])
for d in (OUT_BASE, OUT_HEAD):
    os.makedirs(d, exist_ok=True)
BASE_STEM, HEAD_STEM = "Artillery15", "Artillery15Gun"
LAYOUT_HEAD = os.path.join(HERE, "artillery15.json")
LAYOUT_BASE = os.path.join(HERE, "artillery15_base.json")

# ---- the 15 m howitzer's forge (its toolkit, its parts and their sizes), up to its own forging
BIG = os.path.join(HERE, "forge_fixed_artillery.py")
src = open(BIG, encoding="utf-8").read()
marker = '\nsdk = H["find_sdk_folder"]()\n'
if src.count(marker) != 1:
    raise SystemExit(f"forge: {BIG} isn't laid out as it was (no one '{marker.strip()}')")
A = {"__name__": "artillery_parts", "__file__": BIG}
saved = sys.argv
sys.argv = ["blender", "--", OUT_BASE]
try:
    exec(compile(src.split(marker)[0], BIG, "exec"), A)
finally:
    sys.argv = saved
F, H = A["F"], A["H"]
C, LEVELS, FAR = H["C"], F["LEVELS"], F["FAR"]
P, D, CH, GLOW = A["P"], A["D"], A["CH"], A["GLOW"]
new, moved, chamfered, decal = A["new"], A["moved"], A["chamfered"], A["decal"]
realise = F["realise"]
HX, HY, HZ, BZ, LIFT, TOP = A["HX"], A["HY"], A["HZ"], A["BZ"], A["LIFT"], A["TOP"]
PLINTH_TOP, CRADLE, BREECH, BRAKE, RECOIL = A["PLINTH_TOP"], A["CRADLE"], A["BREECH"], A["BRAKE"], A["RECOIL"]

# ---- the split
OLD_TY, TZ = A["TRUNNION"]           # the 15 m one's trunnions (y, z)
TY = -5.00                           # theirs moved back to the cradle's back (its guide ring), the carriage with them
DY = TY - OLD_TY
ZH = 0.125                           # the head's models moved up this far (its block 2.5 m tall about the bore)
HEAD_HX, HEAD_HZ = 1.0, 1.25         # the head block's half width and half height (its length the base's)
RAIL_X = (0.78, 1.40)                # the carriage's rails under the cheeks: inside, outside (x); the cradle swings between them
                                     # (inside flush with the cheeks' inner faces: 0.80 left their feet overhanging)
RAIL_CH = 0.08                       # the rails' corners cut this far (the cheeks' feet carried down over the inner ones)
RAIL_Y = (-5.50 + DY, -1.90 + DY)    # (the 15 m one's lower carriage's length, moved back)
RAIL_Z = (-2.02, -1.22)
PIT = (0.68, -7.30, -4.70)           # the breech's pit in the plinth's top between the rails: half width, from, to (y)
PIT_FLOOR = PLINTH_TOP - 0.10        # its floor (16 cm under the plinth's bevelled top)
DECK = PLINTH_TOP + 0.06             # the plinth's top (its bevelled middle)
CLEAR = 0.02                         # what the head keeps off the base's faces as it turns (m)
MOST_UP, MOST_DOWN = 60, 15          # the angles looked at (degrees): the limits found are rounded down to 5 and 1
B_INTACT, B_PIECES = "Fracture_03", ["Fracture_01", "Fracture_02"]   # the base: the plinth; the carriage
H_INTACT, H_PIECES = "Fracture_03", ["Fracture_01", "Fracture_02"]   # the head: the cradle; the gun
GUN_LEVELS = A["GUN_LEVELS"]


def shifted(c, xf):
    c.xf = xf if c.xf is None else xf @ c.xf
    return c


def footed(build, drop):
    """A solid's bottom carried down drop along its sides (each bottom corner along its edge up, the slopes carried on)."""
    def b(bm, segs):
        before = set(bm.verts)
        out = build(bm, segs)
        made = [v for v in bm.verts if v not in before]
        z0 = min(v.co.z for v in made)
        moves = []
        for v in made:
            if abs(v.co.z - z0) > 1e-6:
                continue
            ups = [e.other_vert(v) for e in v.link_edges if e.other_vert(v).co.z > z0 + 1e-6]
            if len(ups) != 1:
                raise SystemExit(f"forge: a foot's corner has {len(ups)} edges up, not 1")
            u = ups[0]
            moves.append((v, v.co + (v.co - u.co) * (drop / (u.co.z - v.co.z))))
        for v, co in moves:
            v.co = co
        return out
    return b


# ============================================================================================================ the parts
sdk = H["find_sdk_folder"]()
port = H["load_port"](sdk)
decals = F["ftdecal"].load(sdk)
gun = A["gun_parts"](decals)
every = A["base_parts"](port, decals)
pieces_of = lambda p: [c for c in every if c.piece == p]   # noqa: E731
base_cs, head_cs = [], []

# ---- the base: the plinth (a pit in its top for the breech), the carriage moved back with the trunnions (its lower half two
# rails with a tie at their front), their decals
pit_cut = H["cbox"]((-PIT[0], PIT[1], PIT_FLOOR), (PIT[0], PIT[2], PLINTH_TOP + 0.5))
for c in pieces_of("Fracture_01"):
    if c.name.startswith(("DecalDeckStripes", "DecalDeckCaution")):   # (on the plinth's top where the pit is: in the pit below)
        continue
    if c.name in ("Plinth", "PlinthPlain", "PlinthBevel"):
        c.build = H["carved"](c.build, [pit_cut])
    base_cs.append(c)
for k, y in enumerate((-6.75, -5.75)):
    decal(decals, base_cs, f"DecalPitStripes{k}", "hazard_stripes", (0, y, PIT_FLOOR), (0, 0, 1), (1, 0, 0), "Fracture_01")
SHIFT = Matrix.Translation((0, DY, 0))
for c in pieces_of("Fracture_02"):
    if c.name in ("LowerCarriage", "DecalCarriageSupply", "DecalCarriageBarcode", "DecalCarriageCaution"):   # (on its front
        continue                                                                                             # and back: the rails' now)
    if c.name in ("CheekL", "CheekR"): # (their feet down over the rails' cut inner corners, else they overhang them:,
        c.build = footed(c.build, RAIL_CH)   # the user, screenshot 999)
    base_cs.append(shifted(c, SHIFT))
for s in (-1, 1):
    side = "LR"[(s + 1) // 2]
    xm = s * (RAIL_X[0] + RAIL_X[1]) / 2
    xz = [(x + xm, z) for x, z in chamfered((RAIL_X[1] - RAIL_X[0]) / 2, (RAIL_Z[1] - RAIL_Z[0]) / 2, RAIL_CH, (RAIL_Z[0] + RAIL_Z[1]) / 2)]
    base_cs.append(new(f"Rail{side}", H["loft_y"](xz, RAIL_Y[0], xz, RAIL_Y[1]), P, "Fracture_02", 9))
    for i, y in enumerate((RAIL_Y[0] + 0.35, RAIL_Y[1] - 0.35)):   # (bolts down into the plinth at its ends, outside the cheeks)
        base_cs.append(new(f"RailBolt{side}{i}", H["hexagon_bolt"]((s * 1.30, y, RAIL_Z[1]), 0.035, 0.022, (0, 0, 1)), CH, "Fracture_02", 0))
TIE = (RAIL_Y[1] - 0.34, RAIL_Y[1] - 0.04, -1.74)   # the tie between the rails' fronts: from, to (y), its top
base_cs.append(new("RailTie", H["cbox"]((-RAIL_X[0] - 0.01, TIE[0], RAIL_Z[0]), (RAIL_X[0] + 0.01, TIE[1], TIE[2])), D, "Fracture_02", 3))
for s, name, key in ((-1, "Barcode", "label_barcode"), (1, "Supply", "label_hv_supply")):
    decal(decals, base_cs, f"DecalRail{name}", key, (s * 1.10, RAIL_Y[1], -1.62), (0, 1, 0), None, "Fracture_02", 1.2)
decal(decals, base_cs, "DecalRailCaution", "label_caution", (1.10, RAIL_Y[0], -1.62), (0, -1, 0), None, "Fracture_02", 1.2)

# ---- the head: the cradle (with a boss round each trunnion on its side plates, bolted) and the gun
for c in pieces_of("Fracture_03"):
    c.piece = "Fracture_01"
    head_cs.append(c)
for s in (-1, 1):
    side = "LR"[(s + 1) // 2]
    head_cs.append(new(f"TrunnionBoss{side}", H["cyl"]((s * 0.74, TY, TZ), 0.36, 0.04, axis="X"), D, "Fracture_01", 2))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        head_cs.append(new(f"TrunnionBossBolt{side}{k}", H["hexagon_bolt"]((s * 0.76, TY + 0.33 * math.cos(a), TZ + 0.33 * math.sin(a)),
                                                                          0.016, 0.01, (s, 0, 0)), CH, "Fracture_01", 0))
for c in gun:
    c.piece = "Fracture_02"
dupes = sorted({c.name for c in base_cs + head_cs + gun if sum(1 for d in base_cs + head_cs + gun if d.name == c.name) > 1})
if dupes:
    raise SystemExit(f"forge: parts named alike: {dupes}")

# (the pit mustn't reach the underside port's pocket)
pocket = [(x + A["BOTTOM_PORT"][0], y + A["BOTTOM_PORT"][1]) for x, y in port["outline"]]
px = (min(p[0] for p in pocket), max(p[0] for p in pocket))
py = (min(p[1] for p in pocket), max(p[1] for p in pocket))
if px[1] > -PIT[0] and px[0] < PIT[0] and py[1] > PIT[1] and py[0] < PIT[2] and PIT_FLOOR - (-HZ + port["top"] + 0.002) < 0.04:
    raise SystemExit(f"forge: the breech's pit comes within {PIT_FLOOR - (-HZ + port['top']):.3f} m of the underside port's pocket")


def outline_gun():
    r = 0.36
    bar = [(r, 0.0), (0.0, r), (-r, 0.0), (0.0, -r)]
    return [new("OutlineGun", H["loft_y"](bar, BREECH[0], [(x * 0.85, z * 0.85) for x, z in bar], BRAKE[1]), P, "Fracture_02", 9)]


def outline_head(pieces):
    out = [new("OutlineCradle", H["cbox"]((-0.76, CRADLE[0], -1.12), (0.76, CRADLE[1], 0.86)), P, "Fracture_01", 9)]
    return out + (outline_gun() if pieces else [])


def outline_base():
    out = [new("OutlineBase", H["cbox"]((-2.45, -7.45, -HZ), (2.45, -0.65, PLINTH_TOP)), P, "Fracture_01", 9)]
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.78, s * RAIL_X[1]))
        side = ((RAIL_Y[0], PLINTH_TOP), (RAIL_Y[1], PLINTH_TOP), (TY + 0.75, 0.32), (TY - 0.75, 0.32))
        out.append(new(f"OutlineCarriage{'LR'[(s + 1) // 2]}", H["solid"]([(x, y, z) for x in (x0, x1) for y, z in side]), P, "Fracture_02", 9))
    return out


def gun_level(level, suffix="", group=H_INTACT, props=None):
    """The gun's objects at one of its own levels (the 15 m forge's)."""
    if level >= GUN_LEVELS - 1:
        return [o for c in outline_gun() for o in [realise(c, 8, suffix=suffix, group=group, props=props)] if o]
    return [o for c in gun if c.keep >= level >= c.first for o in [realise(c, LEVELS[level], suffix=suffix, group=group, props=props)] if o]


def build_base(kind, level):
    """kind: base (the block whole), fractured, deformed (in pieces)."""
    F["clear"]()
    F["ZS"] = LIFT
    pieces = kind != "base"
    if level == FAR:
        return [o for c in outline_base() for o in [realise(c, 8, group=B_INTACT, bare=pieces)] if o]
    return [o for c in base_cs if c.first <= level <= c.keep
            for o in [realise(c, LEVELS[level], group=None if pieces else B_INTACT, dent=0.03 if kind == "deformed" else 0.0)] if o]


def build_head(kind, level):
    """kind: base (the block whole, without its gun), fractured, deformed (in pieces, a still copy of the gun in its piece),
    gun (the gun alone: its part of its own, made in the head's space, its dummy at the origin)."""
    F["clear"]()
    F["ZS"] = ZH
    if kind == "gun":
        return gun_level(level, props={"Type": "Subpart"})
    pieces = kind != "base"
    if level == FAR:
        return [o for c in outline_head(pieces) for o in [realise(c, 8, group=H_INTACT, bare=pieces)] if o]
    objs = [o for c in head_cs if c.first <= level <= c.keep
            for o in [realise(c, LEVELS[level], group=None if pieces else H_INTACT, dent=0.03 if kind == "deformed" else 0.0)] if o]
    if pieces:   # (the gun, still, in its piece: hidden while its part of its own is there)
        objs += gun_level(min(level + 1, GUN_LEVELS - 1), suffix="_Subpart", group="Fracture_02")
    return objs


def forge(out, names, build, pieces, last_of):
    """Every model's levels (the SDK's plan: forge_small_artillery.py's), their files; returns (parts, materials, triangles,
    plans, unlocked, the pieces' boxes)."""
    parts_by_kind, materials, triangles, plans, unlocked, boxes = {}, {}, {}, {}, [], {}
    for kind, base_name in names.items():
        k = "gun" if kind == "oculus" else kind
        last = last_of(k)
        counts = []
        for level in range(last + 1):
            objs = build(k, level)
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
        for f in os.listdir(out):   # (stale detail levels of an earlier forge)
            if f.startswith(base_name + "_LOD") and f.endswith((".fbx", ".fbx.meta")):
                os.remove(os.path.join(out, f))
        for lod, level in enumerate(chosen):
            objs = build(k, level)
            materials.setdefault(kind, {})[str(lod)] = sorted({s.material.name for o in objs for s in o.material_slots})
            triangles.setdefault(kind, []).append(F["triangles_of"](objs))
            if lod == 0:
                parts_by_kind[kind] = sorted({f"{o.get('Group')}-{s.material.name}" for o in objs if o.get("Group") for s in o.material_slots})
                if kind == "fractured":
                    for p in pieces:
                        po = [o for o in objs if o.get("Group") == p and not o.name.startswith("Port")]
                        if not po:
                            raise SystemExit(f"forge: piece {p} of {base_name} has nothing in it")
                        boxes[p] = F["bounds_box"](po)
            F["export_fbx"](os.path.join(out, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
        print(f"forge: {base_name}: levels {counts} -> LODs {triangles[kind]} (the SDK's {limits}{', unlocked' if kind in unlocked else ''})")
    return parts_by_kind, materials, triangles, plans, unlocked, boxes


# ============================================================================================ how far it turns (the limits)
def corners(objs, dy=0.0):
    """Each object's bounding box's corners (the layout's space), moved dy along y."""
    out = []
    for o in objs:
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        if not vs:
            continue
        lo = [min(v[i] for v in vs) for i in range(3)]
        hi = [max(v[i] for v in vs) for i in range(3)]
        out += [(o.name, Vector((x, y + dy, z))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return out


def floor_at(x, y):
    """The base's top under (x, y) (the layout's space), what the head must keep above: the pit's floor, the rails' tie, the
    plinth's top, else the deck it stands on (the block's underside)."""
    if -HY <= y <= -0.60:
        if abs(x) <= PIT[0] and PIT[1] <= y <= PIT[2]:
            return PIT_FLOOR
        if abs(x) <= RAIL_X[0] + 0.01 and TIE[0] <= y <= TIE[1]:
            return TIE[2]
        if RAIL_X[0] <= abs(x) <= RAIL_X[1] and RAIL_Y[0] <= y <= RAIL_Y[1]:
            return RAIL_Z[1]
        return DECK
    return -HZ


def swung(p, deg):
    """p turned deg about the trunnions (positive: the muzzle up)."""
    a = math.radians(deg)
    dy, dz = p.y - TY, p.z - TZ
    return Vector((p.x, TY + dy * math.cos(a) - dz * math.sin(a), TZ + dy * math.sin(a) + dz * math.cos(a)))


def clear_at(points, deg):
    """None if every point clears the base at deg, else the worst (how far under, name, where)."""
    worst = None
    for name, p in points:
        if abs(p.x) > 0.79:   # (nothing of the head out there but the trunnions' bosses, turning in place)
            continue
        q = swung(p, deg)
        under = floor_at(q.x, q.y) + CLEAR - q.z
        if under > 0 and (worst is None or under > worst[0]):
            worst = (round(under, 3), name, tuple(round(v, 2) for v in q))
    return worst


F["clear"]()
F["ZS"] = 0.0
still = [o for c in head_cs if c.first <= 1 <= c.keep for o in [realise(c, LEVELS[1], bare=True)] if o]
gun_objs = [o for c in gun if c.first <= 1 <= c.keep for o in [realise(c, LEVELS[1], bare=True)] if o]
at_rest = corners(still) + corners(gun_objs)
recoiled = corners(still) + corners(gun_objs, -RECOIL)
up = down = 0
for deg in range(1, MOST_UP + 1):
    w = clear_at(at_rest, deg) or clear_at(recoiled, deg)
    if w:
        print(f"forge: at {deg} degrees up the head would touch the base: {w}")
        break
    up = deg
for deg in range(1, MOST_DOWN + 1):
    w = clear_at(at_rest, -deg) or clear_at(recoiled, -deg)
    if w:
        print(f"forge: at {deg} degrees down the head would touch the base: {w}")
        break
    down = deg
w = clear_at(at_rest, 0) or clear_at(recoiled, 0)
if w:
    raise SystemExit(f"forge: level, the head already touches the base: {w}")
ELEVATION, DEPRESSION = up - up % 5, down
if ELEVATION < 30 or DEPRESSION < 3:
    raise SystemExit(f"forge: the head turns only {up} degrees up and {down} down over the base")
print(f"forge: the head clears the base from {-down} to {up} degrees: the hinge's limits {-DEPRESSION} to {ELEVATION}")

# ============================================================================================================ the forge
base_names = {"base": f"{BASE_STEM}_Base", "fractured": f"{BASE_STEM}_Fractured", "deformed": f"{BASE_STEM}_Deformed"}
head_names = {"base": f"{HEAD_STEM}_Base", "fractured": f"{HEAD_STEM}_Fractured", "deformed": f"{HEAD_STEM}_Deformed",
              "oculus": f"{HEAD_STEM}_Oculus"}
b_parts, b_materials, b_triangles, b_plans, b_unlocked, b_boxes = forge(OUT_BASE, base_names, build_base, B_PIECES, lambda k: FAR)
h_parts, h_materials, h_triangles, h_plans, h_unlocked, h_boxes = forge(OUT_HEAD, head_names, build_head, H_PIECES,
                                                                       lambda k: GUN_LEVELS - 1 if k == "gun" else FAR)

# ========================================================================================================= collision
# each block's in boxes (few is best: a block's cells become boxes as the game loads it); occupancy boxes only make cells
CELL, eps = 0.25, 1e-4


def box(name, lo, hi, z):
    return (name, *H["hull"](H["box_points"](Vector(lo) + Vector((0, 0, z)), Vector(hi) + Vector((0, 0, z)))))


def cells_of(shapes, want, what):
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
    F["ftforge"].one_island(cells, what)
    span = [(min(c[i] for c in cells) * CELL, (max(c[i] for c in cells) + 1) * CELL) for i in range(3)]
    if span != want:
        raise SystemExit(f"forge: {what}'s cells span {span}, not {want}")
    return cells


# the base (the layout moved up LIFT): the plinth, each side's rail and cheek; a column in a back corner (its top) and a strip
# along a side of the deck to its front (its length: the head's swing over it), occupancy only; its plinth's underside its mount
base_shapes = [box("Plinth", (-HX, -HY, -HZ), (HX, -0.50, -2.00), LIFT)]
for s in (-1, 1):
    side = "LR"[(s + 1) // 2]
    x0, x1 = sorted((s * 0.78, s * 1.50))
    base_shapes += [box(f"Rail{side}", (x0, RAIL_Y[0], -2.00), (x1, RAIL_Y[1], RAIL_Z[1]), LIFT),
                    box(f"Cheek{side}", (x0, TY - 1.00, RAIL_Z[1]), (x1, TY + 1.00, 0.35), LIFT)]
base_shapes += [box("occupancy_Corner", (HX - 0.25, -HY, -2.00), (HX, -HY + 0.25, TOP), LIFT),
                box("occupancy_Front", (HX - 0.25, -0.50, -HZ), (HX, HY, -HZ + 0.25), LIFT)]
base_points = sum(len(p) for n, p, t in base_shapes if not n.startswith("occupancy"))
if sum(not n.startswith("occupancy") for n, p, t in base_shapes) > 7:   # (the SDK's limit for its size: over, exit 301)
    raise SystemExit("forge: the base has more than 7 colliders")
quad = [(-2.45, -7.45, -BZ), (2.45, -7.45, -BZ), (2.45, -0.55, -BZ), (-2.45, -0.55, -BZ)]
base_shapes.append(("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2]))
H["write_gltf"](os.path.join(OUT_BASE, f"{BASE_STEM}_Base_collision.gltf"), base_shapes)
base_cells = cells_of(base_shapes, [(-HX, HX), (-HY, HY), (-BZ, BZ)], "the base")
# the head (the layout moved up ZH): the cradle, the breech where it slides back to, the tube and brake, the trunnions' bosses
head_shapes = [box("Cradle", (-0.75, CRADLE[0], -1.25), (0.75, CRADLE[1], 1.00), ZH),
               box("Breech", (-0.50, BREECH[0] - RECOIL - 0.05, -0.50), (0.50, CRADLE[0], 0.50), ZH),
               box("Gun", (-0.40, CRADLE[1], -0.35), (0.40, BRAKE[1], 0.35), ZH),
               box("Trunnions", (-0.80, TY - 0.36, TZ - 0.36), (0.80, TY + 0.36, TZ + 0.36), ZH)]
head_points = sum(len(p) for n, p, t in head_shapes)
H["write_gltf"](os.path.join(OUT_HEAD, f"{HEAD_STEM}_Base_collision.gltf"), head_shapes)
head_cells = cells_of(head_shapes, [(-HEAD_HX, HEAD_HX), (-HY, HY), (-HEAD_HZ, HEAD_HZ)], "the head")
for out, stem, pieces, boxes in ((OUT_BASE, BASE_STEM, B_PIECES, b_boxes), (OUT_HEAD, HEAD_STEM, H_PIECES, h_boxes)):
    for kind in ("fractured", "deformed"):
        H["write_gltf"](os.path.join(out, f"{stem}_{kind.capitalize()}_collision.gltf"),
                        [(p, *H["hull"](H["box_points"](*boxes[p]))) for p in pieces])

# ============================================================================================================ the icons
DECAL_PREVIEW = {"AtlasDecal_Parts02": (0.95, 0.45, 0.05, 1), "AtlasDecal_Stickers01": (0.95, 0.85, 0.05, 1),
                 "AtlasDecal_Stickers02": (0.10, 0.55, 1.00, 1)}   # (the views' decals, bright: Blender has no atlas here)
ICON_UP = 15                         # (the icons' gun raised this far: a hinge's)


def render(path, eye, scale, target, size=200, decals_too=False, deg=ICON_UP, head_too=True, base_too=True):
    """The base and its head turned deg (both laid out in the base's block), an orthographic look at target from target + eye."""
    F["clear"]()
    F["ZS"] = LIFT
    for c in base_cs if base_too else []:
        if c.first == 0 and (decals_too or not c.material.startswith("AtlasDecal")):
            realise(c, LEVELS[0], bare=True)
    turn = (Matrix.Translation((0, TY, TZ + LIFT)) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation((0, -TY, -TZ - LIFT)))
    for c in head_cs + gun if head_too else []:
        if c.first == 0 and (decals_too or not c.material.startswith("AtlasDecal")):
            o = realise(c, LEVELS[0], bare=True)
            if o:
                o.matrix_world = turn @ o.matrix_world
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


# (the hinge with its gun; the gun block's own icon, in its grid's terminal, the gun alone)
render(os.path.join(OUT_BASE, f"{BASE_STEM}_200.png"), (16.0, 12.0, 9.0), 15.5, (0, 0.3, 0.05))
render(os.path.join(OUT_HEAD, f"{HEAD_STEM}_200.png"), (16.0, 12.0, 9.0), 15.5, (0, 0.3, 0.05), base_too=False)
if os.environ.get("FORGE_VIEWS"):   # (looks from other sides, for checking it: FORGE_VIEWS=<folder>)
    v = os.environ["FORGE_VIEWS"]
    for name, eye, scale, at, deg in (("side", (30, 0, 0), 15.6, (0, 0, 0.6), 0), ("side_up", (30, 0, 0), 17, (0, -1, 2.5), ELEVATION),
                                      ("side_down", (30, 0, 0), 15.6, (0, 0, 0), -DEPRESSION),
                                      ("back", (12, -20, 9), 15, (0, -2, 0), ICON_UP), ("front", (9, 22, 6), 15, (0, 0, 0), ICON_UP),
                                      ("cheek", (7, -6, 3), 6, (0.9, -5.2, 0.2), 0), ("cheek_up", (7, -6, 3), 6, (0.9, -5.2, 0.2), ELEVATION),
                                      ("pit", (3, 2, 9), 6, (0, -5.8, -1.3), ELEVATION), ("top", (0.01, 0, 30), 15.6, (0, 0, 0), 0)):
        render(os.path.join(v, f"hinge15_{name}.png"), eye, scale, at, 900, decals_too=True, deg=deg)
    render(os.path.join(v, "hinge15_base_only.png"), (12, -12, 10), 15, (0, -3, 0), 900, decals_too=True, head_too=False)

# ============================================================================================================ the layouts
PIVOT_BASE = [0.0, TY, round(TZ + LIFT, 4)]
PIVOT_HEAD = [0.0, TY, round(TZ + ZH, 4)]
head_layout = {
    "gun": "artillery15", "stem": HEAD_STEM, "glow": GLOW, "size": "large", "half": HEAD_HX, "front": HY,
    "muzzle": A["MUZZLE"], "muzzle_at": [0.0, A["MUZZLE"], ZH], "oculus": 0.0, "recoil": RECOIL,
    "bore": A["BORE_R"], "mouth": round(A["MUZZLE"] - BRAKE[1], 4),
    "brake": [round(A["MUZZLE"] - y, 3) for y, hl, hh in A["PORTS"]], "brake_half": A["BRAKE_HALF"][0],
    "ports": None, "large_ports": None, "no_ports": True,   # (its ammo through the hinge: the base's conveyor joined to it)
    "particles": [0.0, -1.0, round(-0.6 + ZH, 4)], "construction": [0.0, -1.0, round(-0.6 + ZH, 4)],
    "pivot": PIVOT_HEAD, "limits": [-DEPRESSION, ELEVATION],
    "intact_group": H_INTACT, "pieces": H_PIECES, "critical": H_PIECES, "cells": len(head_cells), "collider_points": head_points,
    "unlocked": h_unlocked, "parts": h_parts, "materials": h_materials, "triangles": h_triangles, "plans": h_plans,
}
base_layout = {
    "stem": BASE_STEM, "head": HEAD_STEM, "size": "large", "half": HX, "front": HY,
    "pivot": PIVOT_BASE, "limits": [-DEPRESSION, ELEVATION],
    "large_ports": {"ConveyorBottom": [A["BOTTOM_PORT"][0], A["BOTTOM_PORT"][1], round(-BZ + 0.0227, 4)]},
    "particles": PIVOT_BASE, "construction": [0.0, TY, round(-1.0 + LIFT, 4)],
    "intact_group": B_INTACT, "pieces": B_PIECES, "critical": B_PIECES, "cells": len(base_cells), "collider_points": base_points,
    "unlocked": b_unlocked, "parts": b_parts, "materials": b_materials, "triangles": b_triangles, "plans": b_plans,
}
for path, layout in ((LAYOUT_HEAD, head_layout), (LAYOUT_BASE, base_layout)):
    with open(path, "w") as f:
        json.dump(layout, f, indent=1)
print(f"forged {BASE_STEM} ({len(base_cs)} parts, {len(base_cells)} cells, triangles {b_triangles}, unlocked {b_unlocked}) and "
      f"{HEAD_STEM} ({len(head_cs) + len(gun)} parts, {len(head_cells)} cells, triangles {h_triangles}, unlocked {h_unlocked}); "
      f"turns {-DEPRESSION} to {ELEVATION} degrees about {PIVOT_BASE} -> {OUT_BASE}, {OUT_HEAD}")
