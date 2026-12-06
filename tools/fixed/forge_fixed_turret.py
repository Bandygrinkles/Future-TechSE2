# Forges the L.A.S.E.R turret copies of the two top-mounted fixed guns (the user: "lets also just make turret copies
# of the fixed 5m dual-barrel top-mounted fixed gun and the 2.5m top mounted fixed gun, so those can be regular turrets that are
# placeable separately"):
#   - the Dual Heavy Photon Autocannon (5 m): the Fixed Heavy Photon Autocannon's base, head and pods; the head turns, the two
#     pods and their artillery barrels tip together on one elevation axis through their trunnions;
#   - the IFV Photon Autocannon (2.5 m, --photon): the Fixed Photon Autocannon's (the Heavy Photon Autocannon whole at 2.5 m);
#     its head turns, its gun tips in its slot.
#
#   blender --background --factory-startup --python tools/fixed/forge_fixed_turret.py -- sdkmod/LASER/Assets/DualHeavyAutocannon
#   blender --background --factory-startup --python tools/fixed/forge_fixed_turret.py -- sdkmod/LASER/Assets/IFVPhotonAutocannon --photon
#
# The parts are the fixed guns' own (forge_fixed_heavy.py, run here up to its forging), laid out as the Heavy Photon
# Autocannon turret's models: base (block space, from the underside), s1 (the head, block space), s2 (the gun, its own space:
# its origin on its elevation axis), s2glow (the gun's glowing parts), eye (an oculus, spinning while it fires: one at each
# bell), fractured and deformed (in pieces). Plus the game's access terminal in the plinth's front, as the turrets have.
# Writes tools/fixed/turret_dual5.json or turret_photon25.json for tools/fixed/make_fixed_turrets.py.
import bpy, sys, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import occupancy  # noqa: E402
import ftforge  # noqa: E402
import ftlitflower  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PHOTON = "--photon" in argv
argv = [a for a in argv if a != "--photon"]
OUT = os.path.abspath(argv[0] if argv else ".")
os.makedirs(OUT, exist_ok=True)
STEM = "IFVPhotonAutocannon" if PHOTON else "DualHeavyAutocannon"
LAYOUT = os.path.join(HERE, "turret_photon25.json" if PHOTON else "turret_dual5.json")

# ---- the fixed guns' forge, up to its own forging
FIXED = os.path.join(HERE, "forge_fixed_heavy.py")
src = open(FIXED, encoding="utf-8").read()
marker = '\nsdk = H["find_sdk_folder"]()\n'
if marker not in src:
    raise SystemExit(f"forge: {FIXED} isn't laid out as it was (no '{marker.strip()}')")
F = {"__name__": "fixed_part", "__file__": FIXED}
saved = sys.argv
sys.argv = ["blender", "--", OUT] + (["--photon"] if PHOTON else [])
try:
    exec(compile(src.split(marker)[0], FIXED, "exec"), F)
finally:
    sys.argv = saved
H = F["H"]
F["ZS"] = 0.0                        # (a turret's models are laid out from its underside, as the Heavy Photon Autocannon's)
C, LEVELS, FAR, GLOW = H["C"], F["LEVELS"], F["FAR"], F["GLOW"]
P, D, CH = F["P"], F["D"], F["CH"]
HALF_B, HALF_Z, TOP = F["HALF_B"], F["HALF_Z"], F["TOP"]
S_B, S_H = F["S_B"], F["S_H"]
if PHOTON:
    T = F["S_P"] * Vector((0, H["Y_T"], H["PIVOT"]))   # the gun's elevation axis (block space): the heavy turret's, at 2.5 m
    K_V = F["S_P"]                   # (its turret view: the heavy's this many times)
else:
    # the pods higher on the housing's flanks and shorter behind than the fixed gun's, so they can tip up (their backs come
    # down over the deck): the trunnions' axis the gun's elevation axis
    F["Z_B"] = F["Z_GUN"] = 1.45
    F["POD_BACK"] = -0.85
    T = Vector((0, F["TRUNNION"][0], F["Z_B"]))
    K_V = 1.4
EYE_XS = F["EYE_XS"]
INTACT = "Fracture_05"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]   # the plinth, port and terminal; the deck and ring; the head; the gun
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]
TERMINAL_AT = (H["TERMINAL_AT"][0] * S_B, max(H["PLINTH_TOP"] * S_B / 2, ftforge.TERMINAL_SIZE[1] / 2 + 0.02))   # the game's terminal in
#   the plinth's front: x, its middle's height (the 2.5 m one's plinth is lower than the terminal: it stands up over the trim and
#   deck, cut into them)
RING_TOP = H["RING"][3] * S_B        # the head's turning ring's top (its azimuth origin)


# ------------------------------------------------------------------------------------------------------------ the parts
def terminal_parts(port, terminal):   # (base: the base's parts so far)
    """The plinth again, carved for the port and the game's terminal in its front (its own size), and the terminal."""
    tw, th, td = ftforge.TERMINAL_SIZE
    tx, tz = TERMINAL_AT
    top = H["PLINTH_TOP"] * S_B
    if tz - th / 2 < 0.01 or tz + th / 2 + 0.01 > H["DECK_TOP"] * S_B:
        raise SystemExit(f"forge: the terminal wouldn't fit in the base's front ({H['DECK_TOP'] * S_B:.3f} m tall)")
    oct_ = H["octagon"](H["HALF"] * S_B, H["CHAMFER"] * S_B)
    pocket_port = H["prism_z"](F["ftturret"].grown(port["outline"], 0.0008), -0.05, port["top"] + 0.002)
    lo, hi = (tx - tw / 2 - 0.004, HALF_B - td - 0.002, tz - th / 2 - 0.004), (tx + tw / 2 + 0.004, HALF_B + 0.05, tz + th / 2 + 0.004)
    pocket_term = H["cbox"](lo, hi)
    if tz + th / 2 + 0.01 > top:   # (over the plinth: the trim's and deck's fronts cut for it too, in their own (unscaled) space)
        for c in base:
            if c.name == "Trim" or (c.name == "Deck" and H["DECK_HALF"][0] * S_B > lo[1]):   # (the deck's foot: only where it reaches)
                c.build = H["carved"](c.build, [H["cbox"](tuple(v / S_B for v in lo), tuple(v / S_B for v in hi))])
    out = [F["new"]("Plinth", H["carved"](H["prism_z"](oct_, 0.0, top), [pocket_port, pocket_term]), P, "Fracture_01", 2)]
    for name, levels in sorted(terminal.items()):   # (its case level with the plinth's face)
        out.append(F["placed"](C(f"Terminal{name}", ftforge.mesh_levels(ftforge.placed(levels, (tx, HALF_B - td, tz)), H["level_of"]), name,
                                 "base", "Fracture_01", 2, {"SECTION": ftforge.TERMINAL_SECTION}), None))
    return out


sdk = H["find_sdk_folder"]()
decals = F["ftdecal"].load(sdk)
port = H["load_port"](sdk)
# (the labels either side of the terminal: the 2.5 m one's too near it, the game's decals at their own size)
# (and the trim's bolt under the 2.5 m one's terminal, which stands up over the trim)
base = [c for c in F["base_parts"](port, decals) if c.name != "Plinth" and not (PHOTON and c.name in ("DecalFrontSerial", "DecalFrontPlate", "TrimBolt4_20"))]
base += terminal_parts(port, ftforge.load_terminal(sdk))
head = F["head_parts"](decals)
if PHOTON:
    gun, bells = F["gun_parts"](decals)
else:
    pods = F["pod_parts"](decals)
    barrels, bells = F["barrel_parts"](decals)
    gun = pods + barrels
for c in base:
    c.part = "base"
for c in head:
    c.part, c.piece = "s1", "Fracture_03"
for c in gun + bells:
    c.part, c.piece = ("s2glow" if c.material == GLOW else "s2"), "Fracture_04"
for c in base + head:
    if c.material == GLOW:
        raise SystemExit(f"forge: {c.name} glows but isn't on the gun (only the gun has a glow model)")
if PHOTON:   # (not at the farthest level but the outline: the small block's under the Mod SDK's limit there; the fixed one's)
    for c in base + head + gun:
        if c.name.startswith(("AccelFar", "CameraFar")) or c.name in ("Ring", "Trim", "Nose", "CradleNose"):
            c.keep = min(c.keep, 2)
cs = base + head + gun + bells
for c in cs:
    c.block_place = getattr(c, "place", None)
TO_GUN = Matrix.Translation(-T)


def gun_space(on):
    """The gun's parts laid out in its own space (on) or the block's."""
    for c in gun + bells:
        c.place = (TO_GUN @ (c.block_place or Matrix.Identity(4))) if on else c.block_place


# ---- each oculus at its bell (Blender, block space) and each barrel's muzzle (where its orbs leave)
EYES = [Vector((x, F["OCULUS_Y"], T.z)) for x in EYE_XS]
BARRELS = [[x, F["MUZZLE"], round(T.z, 4)] for x in EYE_XS]


def outline(kind):
    """The farthest level: plain boxes in one material (at most 32 triangles a model)."""
    r = F["BARREL_R"]
    hull_top = H["HULL_Z"][2] * S_H + F["DZ"]
    mouth = F["MUZZLE"] + F["MOUTH_D"]
    out = []
    if kind in ("base", "pieces"):
        out.append(F["new"]("OutlineBase", H["cbox"]((-HALF_B, -HALF_B, 0.0), (HALF_B, HALF_B, RING_TOP)), P, "Fracture_01", 9))
    if kind in ("s1", "pieces"):
        w = H["WIDEST"][0][0] * S_H
        out.append(F["new"]("OutlineHead", H["cbox"]((-w, -w, RING_TOP), (w, w * 0.8, hull_top)), P, "Fracture_03", 9))
    if kind in ("s2", "pieces"):
        for x in EYE_XS:
            y0 = F["POD_BACK"] if not PHOTON else (H["Y_T"] + H["JACKET"][1]) * F["S_P"] - 0.2
            out.append(F["new"](f"OutlineBarrel{x:+.1f}", H["cbox"]((x - r, y0, T.z - r), (x + r, mouth, T.z + r)), P, "Fracture_04", 9))
    if kind == "s2glow":
        x = EYE_XS[0]
        out.append(F["new"]("OutlineCoils", H["cbox"]((x - r * 0.6, F["MUZZLE"] - 2.0, T.z - r * 0.6), (x + r * 0.6, F["MUZZLE"] - 0.5, T.z + r * 0.6)), GLOW, "Fracture_04", 9))
    for c in out:
        if kind in ("s2", "s2glow"):
            c.place = TO_GUN
    return out


def eye_objects(level, at=(0.0, 0.0, 0.0), suffix="", group=None, props=None, bare=False):
    return F["eye_objects"](level, at, suffix, group, props, bare)


KINDS = ("base", "s1", "s2", "s2glow")
BELL_LEVELS = F["BELL_LEVELS"]


def build_level(kind, level):
    """kind: one of KINDS (each in its own space: the gun's in its own), eye (an oculus alone), fractured, deformed (the whole
    turret in its pieces, block space: the head's parts the turning parts' still copies, hidden while those are there)."""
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
            moving = c.part != "base"
            o = F["realise"](c, segs, suffix="_Subpart" if moving else "", props={"Type": "Subpart"} if moving else {},
                             dent=0.02 if kind == "deformed" else 0.0)
        if o:
            objs.append(o)
    if pieces:   # (the oculi in the gun's piece, still)
        for at in EYES:
            objs += eye_objects(min(level + 1, ftlitflower.LEVELS - 1), tuple(at), suffix="_Subpart", group="Fracture_04", props={"Type": "Subpart"})
    return objs


# ------------------------------------------------------------------------------------------------------- its elevation
def max_elevation(limit=60):
    """The highest the gun tips (whole degrees, to limit). The 2.5 m one: the heavy turret's own reckoning (its gun in its slot,
    the same shapes). The 5 m one: before a point of a pod or barrel (outside the trunnions, which turn in place) comes
    within 3 cm of the base (its plinth to its ring's top) or into the head."""
    if PHOTON:
        H["clear"]()
        objs = [o for c in H["s2_parts"](decals) if c.first == 0 for o in [H["realise"](c, H["LEVELS"][0])] if o]
        return H["max_elevation"](H["points_of"](objs), limit)
    gun_space(True)
    F["clear"]()
    objs = [o for c in gun + bells if c.first == 0 for o in [F["realise"](c, LEVELS[0], bare=True)] if o]
    inner = F["X_B"] - F["POD"][0] - 0.005
    pts = [Vector(p) for p in H["points_of"](objs) if abs(p[0]) >= inner]
    deck = H["planes_of"]([(x, y, 0.0) for x, y in H["octagon"](HALF_B, H["CHAMFER"] * S_B)] +
                          [(x, y, RING_TOP) for x, y in H["octagon"](H["DECK_HALF"][1] * S_B, (H["CHAMFER"] - 0.05) * S_B)])
    housing = [H["planes_of"]([(x * S_H, y * S_H, za * S_H + F["DZ"]) for x, y in pa] + [(x * S_H, y * S_H, zb * S_H + F["DZ"]) for x, y in pb])
               for (pa, za), (pb, zb) in zip(zip(H["HULL"], H["HULL_Z"]), list(zip(H["HULL"], H["HULL_Z"]))[1:])]
    deg = 0
    while deg < limit:
        rot = Matrix.Rotation(math.radians(deg + 1), 3, "X")
        hit = next((p for p in pts if H["inside"](rot @ p + T, deck, 0.03) or any(H["inside"](rot @ p + T, s, 0.0) for s in housing)), None)
        if hit is not None:
            print(f"forge: the gun tips to {deg} degrees: at {deg + 1} its point {tuple(round(c, 3) for c in hit)} (its own space) "
                  f"meets the turret at {tuple(round(c, 3) for c in rot @ hit + T)}")
            break
        deg += 1
    return deg


max_elev = max_elevation()

# ------------------------------------------------------------------------------------------------------------ the forge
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
                    if p == "Fracture_04":   # (the gun's middle only: its barrels reach out of the block)
                        po = [o for o in po if o.name.startswith(("Drum", "Trunnion") if PHOTON else ("Pod", "Trunnion"))]
                    if not po:
                        raise SystemExit(f"forge: piece {p} has nothing in it")
                    piece_boxes[p] = F["bounds_box"](po)
        F["export_fbx"](os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
    print(f"forge: {kind}: levels {counts} -> LODs {triangles[kind]} (the SDK's {limits}{', unlocked' if kind in unlocked else ''})")

# --------------------------------------------------------------------------------------------------------- collision
# the whole block's: the plinth, the deck, the head round about its turning axis to TOP (the 5 m one's reaching its pods), the
# underside a mount face; the plinth's upright to over the terminal (one sloped hull to the deck before: up to 10 cm
# behind the terminal, which the game then skips)
reach = HALF_B - 0.05 if not PHOTON else F["HEAD_R"]
plinth_top = max(H["PLINTH_TOP"] * S_B, TERMINAL_AT[1] + ftforge.TERMINAL_SIZE[1] / 2 + 0.01)
shapes = [("Plinth", *H["hull"](H["prism_points"](H["octagon"](HALF_B, H["CHAMFER"] * S_B), 0.0, plinth_top))),
          ("Deck", *H["hull"](H["prism_points"](H["octagon"](H["DECK_HALF"][0] * S_B, (H["CHAMFER"] - 0.02) * S_B), plinth_top, RING_TOP))),
          ("Housing", *H["hull"](H["prism_points"](H["ring_poly"](reach), RING_TOP, TOP)))]
# its guns' sweep claimed (the user: screenshots 1 and 2, the IFV's and the Dual Heavy's barrels out over the
# neighbouring blocks: "fix the bounding boxes ... so their barrels can't clip into neighboring blocks"): a band of occupancy
# boxes round its turning axis as far as its level guns reach (tools/occupancy.py)
gun_pts = [tuple(Vector(p) + T) for p in H["points_of"](build_level("s2", 0))]
# (the Dual Heavy's only halfway along its barrels, from the pods' fronts where they start: the user, for the
# 5 m and bigger turrets, let them "clip through things half way up the barrel"; the IFV's still as far as they reach)
BARREL_ROOT = None if PHOTON else math.hypot(F["X_B"], F["POD_FRONT"])
REACH, SWEEP_R, SWEEP_Z0, SWEEP_Z1, sweep_boxes = occupancy.sweep(gun_pts, HALF_B, root=BARREL_ROOT)
if SWEEP_Z1 > 2 * HALF_Z:
    raise SystemExit(f"forge: its guns' band ({SWEEP_Z1} m) would pass the block's top")
shapes += occupancy.sweep_shapes(sweep_boxes, SWEEP_Z0, SWEEP_Z1)
SWEEP_HALF = max(hx for hx, hy in sweep_boxes)
collider_points = sum(len(p) for n, p, t in shapes)
m = HALF_B - 0.05
shapes.append(("Mountpoints_Collider", [(-m, -m, 0.0), (m, -m, 0.0), (m, m, 0.0), (-m, m, 0.0)], [0, 2, 1, 0, 3, 2]))
H["write_gltf"](os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
for kind in ("fractured", "deformed"):
    H["write_gltf"](os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
                    [(p, *H["hull"](H["box_points"](*piece_boxes[p]))) for p in PIECES])

# the block's cells, as the game counts them (turretbase.collision_cells): each cell of the 0.25 m grid a shape reaches into
CELL, eps = 0.25, 1e-4
cells = set()
for name, pts, tris in shapes:
    if name.startswith("Mountpoints"):
        continue
    planes = H["planes_of"](pts)
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    for ix in range(math.floor(lo[0] / CELL), math.ceil(hi[0] / CELL)):
        for iy in range(math.floor(lo[1] / CELL), math.ceil(hi[1] / CELL)):
            for iz in range(math.floor(lo[2] / CELL), math.ceil(hi[2] / CELL)):
                c0 = (ix * CELL, iy * CELL, iz * CELL)
                if any(c0[i] + CELL <= lo[i] + eps or c0[i] >= hi[i] - eps for i in range(3)):
                    continue
                corners = [Vector((c0[0] + x * CELL, c0[1] + y * CELL, c0[2] + z * CELL)) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
                if any(all(n.dot(p) - d >= -eps for p in corners) for n, d in planes):
                    continue
                cells.add((ix, iy, iz))
span = [(min(c[i] for c in cells) * CELL, (max(c[i] for c in cells) + 1) * CELL) for i in range(3)]
if span != [(-SWEEP_HALF, SWEEP_HALF), (-SWEEP_HALF, SWEEP_HALF), (0.0, 2 * HALF_Z)]:
    raise SystemExit(f"forge: the block's cells span {span}, not {2 * SWEEP_HALF} x {2 * SWEEP_HALF} x {2 * HALF_Z} m")
cell_boxes = occupancy.check(cells, STEM)
print(f"forge: its guns' sweep claimed: {len(sweep_boxes)} boxes round a {SWEEP_R:.2f} m circle (their reach {REACH:.2f} m), "
      f"{SWEEP_HALF} m out at most, {SWEEP_Z0} to {SWEEP_Z1} m up ({len(cells)} cells in {cell_boxes} boxes)")


# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    F["clear"]()
    gun_space(False)
    rot = Matrix.Translation(T) @ Matrix.Rotation(math.radians(min(12, max_elev)), 4, "X") @ Matrix.Translation(-T)   # (its gun a little up)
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
    k = HALF_B / 2.5
    cam_data.ortho_scale = 9.6 * k
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 1.5, 0.85)) * k
    cam.location = target + Vector((14.0, 9.0, 8.5)) * k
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
    "stem": STEM, "glow": GLOW, "half": HALF_B, "bottom": 0.0, "pivot": round(T.z, 4), "trunnion": round(T.y, 4), "azimuth": round(RING_TOP, 4),
    "barrels": BARRELS,   # (each barrel's muzzle, block space (Blender): where its orbs leave, in turn)
    "muzzle": [0.0, F["MUZZLE"], round(T.z, 4)], "bore": F["BORE"], "mouth": F["MOUTH_D"],
    "eyes": [[e.x, e.z - T.z, -round(e.y - T.y, 4)] for e in EYES], "eye_axis": [0, 0, 1], "eye_scale": F["K_E"],   # (the gun's space, game axes)
    "view": [round(0.44 * K_V, 4), round(0.10 * K_V, 4)],   # (the turret view: this high over the elevation axis, this far ahead)
    "terminal": [TERMINAL_AT[0], HALF_B - td / 2, TERMINAL_AT[1]], "terminal_size": [tw, th],
    "conveyor": [0, 0, 0.02], "port_piece": "Fracture_01", "terminal_piece": "Fracture_01",
    "min_elevation": 0, "max_elevation": max_elev,
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": len(cells), "collider_points": collider_points,
    "sweep": [round(SWEEP_R, 3), SWEEP_Z0, SWEEP_Z1], "sweep_half": SWEEP_HALF, "cell_groups": cell_boxes,
    "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cs)} parts, {len(cells)} cells, {collider_points} collider points, tips up to {max_elev} degrees, "
      f"gun axis {tuple(round(c, 3) for c in T)}, muzzles {BARRELS}, triangles {triangles}, unlocked {unlocked} -> {OUT}")
