# Forges the L.A.S.E.R Fixed Heavy Photon Autocannon: a fixed gun that looks like a turret (sdkmod/LASER/Assets/
# FixedHeavyAutocannon)., the user: "a dual-barrel fixed 5m photon auto cannon, use the cannon barrel that the plasma
# artillery uses as well, lets make it a top mounted a fixed gun, so it doesn't rotate like a turret only looks like one base it
# on the 3.5m heavy photon autocannon turret head with the dual-barrels mounted on the sides of what would be the turret head
# if it did rotate"; asked, they chose "Artillery-sized": a 5 x 2.5 x 5 m block, two full-size artillery barrels reaching out
# past its front as a turret's barrel does.
#
#   blender --background --factory-startup --python tools/fixed/forge_fixed_heavy.py -- sdkmod/LASER/Assets/FixedHeavyAutocannon
#
# Its parts are the turrets' own, from their forges (run here up to their own forging, their shapes then laid out anew):
#   - the base: the Heavy Photon Autocannon's (tools/heavyautocannon/forge_heavy_autocannon.py) S_B times, 5 m across, the
#     game's large conveyor port in the middle of its underside at its own size (no access terminal: a fixed gun has none);
#   - the head: that turret's housing, S_H times, still, facing ahead; its gun's slot filled with armour (no gun in it);
#   - each side: a breech pod held on a chrome trunnion off the housing's flank, on its front the Plasma Artillery's barrel
#     (tools/artillery/forge_plasma_artillery.py: its collar, sleeve, stations, cage, glass and coils) and its bell; in the
#     bell the artillery's oculus, a part of its own spinning while it fires (make_fixed_guns.py's eyes).
# With --photon, the Fixed Photon Autocannon (the user: "a small fixed, top-mounted single barrel photon cannon
# turret 2.5m in size; similar to the previous top-mounted turret ... a bit smaller, slightly more finer detailed and with a
# single barrel in the middle of the turret, like a smaller IFV turret"): the 3.5 m turret whole, S_P times (2.5 m across, 1 m
# tall), its own gun still in its slot (its caged barrel, its bell and oculus), a little more detail on its head (periscopes on
# its cheeks, grab rails round its bustle, lifting eyes on its roof plate); tools/fixed/autocannon.json.
#   blender --background --factory-startup --python tools/fixed/forge_fixed_heavy.py -- sdkmod/LASER/Assets/FixedPhotonAutocannon --photon
# Writes the fixed guns' models and tools/fixed/heavy5.json for tools/fixed/make_fixed_guns.py (the 5 m fixed Plasma Cannon's
# way: the block's own model holds still, its oculi parts of their own, a Barrel dummy at each bell; the barrels fire in turn).
# Coordinates: Blender Z up, +Y the block's front, metres, the origin the block's middle (its underside at -1.25); the parts
# are laid out from the underside (z 0) and moved down ZS at the end.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import ftdecal  # noqa: E402
import ftforge  # noqa: E402
import ftturret  # noqa: E402
import ftlitflower  # noqa: E402
import ftoculus  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PHOTON = "--photon" in argv          # (the small one: the Fixed Photon Autocannon)
argv = [a for a in argv if a != "--photon"]
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.join(HERE, "autocannon.json" if PHOTON else "heavy5.json")
os.makedirs(OUT, exist_ok=True)
STEM = "FixedPhotonAutocannon" if PHOTON else "FixedHeavyAutocannon"


def forge_module(path):
    """A turret's forge run up to its own forging (its shapes, sizes and parts defined, nothing written): its names."""
    src = open(path, encoding="utf-8").read()
    marker = "\nSDK_FOLDER = find_sdk_folder()"
    if marker not in src:
        raise SystemExit(f"forge: {path} isn't laid out as it was (no '{marker.strip()}')")
    ns = {"__name__": "forge_part", "__file__": path}
    saved = sys.argv
    sys.argv = ["blender", "--", OUT]
    try:
        exec(compile(src.split(marker)[0], path, "exec"), ns)
    finally:
        sys.argv = saved
    return ns


H = forge_module(os.path.join(TOOLS, "heavyautocannon", "forge_heavy_autocannon.py"))   # the 3.5 m turret's
A = None if PHOTON else forge_module(os.path.join(TOOLS, "artillery", "forge_plasma_artillery.py"))   # the Plasma Artillery's

# ---- the layout (from the underside, before ZS)
if PHOTON:   # (the small one: the 3.5 m turret whole, S_P times, its gun in its slot at no elevation)
    S_P = 2.5 / (2 * H["HALF"])
    S_B = S_H = S_P
    HALF_B, HALF_Z, TOP = 1.25, 0.5, 1.0   # the block's half width and half height; its collision this high (4 cells)
    GUN = Matrix.Scale(S_P, 4) @ Matrix.Translation((0, H["Y_T"], H["PIVOT"]))   # (its gun's own space to the block's)
    Z_GUN, EYE_XS = H["PIVOT"] * S_P, (0.0,)
    K_E = H["K"] * S_P                   # its bell and oculus: the Plasma Cannon's this many times
    OCULUS_Y = (H["Y_T"] + H["OCULUS_Y"]) * S_P
    MUZZLE = round((H["Y_T"] + H["MUZZLE"]) * S_P, 4)
    BORE, MOUTH_D, BARREL_R = round(H["BORE"] * S_P, 4), round((H["MOUTH"] - H["MUZZLE"]) * S_P, 4), H["SLEEVE"][0] * S_P
else:
    S_B = 5.0 / (2 * H["HALF"])          # the base: the 3.5 m turret's this many times (5 m across)
    S_H = 1.25                           # the head: its housing this many times (room either side for the barrels' pods)
    HALF_B, HALF_Z, TOP = 2.5, 1.25, 2.45   # the block's half width and half height; its collision this high (10 cells: the artillery's)
    X_B, Z_B, Y0 = 2.06, 1.30, -0.10     # each barrel's axis: how far out (|x|), how high; the artillery gun's origin along it
    POD = (0.43, 0.10)                   # a breech pod: half its width and height, its edges' chamfer
    POD_BACK, POD_CAP = -1.15, 0.18      # its body from here (y) to the barrel's collar, a bevelled cap behind
    POD_FRONT = Y0 + A["PLATE"][1]       # (the artillery's face plate's front: the barrel's collar stands on it)
    TRUNNION = (-0.45, 0.14, 1.32)       # the trunnion from the housing's flank into the pod: y, radius, from |x|
    Z_GUN, EYE_XS = Z_B, (X_B, -X_B)
    K_E = A["K"]                         # the artillery's bell and oculus: the Plasma Cannon's this many times
    OCULUS_Y = Y0 + A["OCULUS_Y"]        # each oculus's middle along the block (Blender y)
    MUZZLE = round(Y0 + A["MUZZLE"], 4)  # where the orbs leave, just ahead of each pupil
    BORE, MOUTH_D, BARREL_R = A["BORE"], round(A["MOUTH"] - A["MUZZLE"], 4), A["SLEEVE"][0]
DZ = H["RING"][3] * S_B - H["RACE"][2] * S_H   # (the head lifted onto the base's ring)
ZS = -HALF_Z                         # (the origin: the block's middle)
HEAD_R = 1.62 * S_H                  # the housing's reach from its middle
LEVELS = H["LEVELS"]
FAR = len(LEVELS)
INTACT = "Fracture_04"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03"]   # the plinth and port; the deck, ring and housing; the pods and barrels (the gun)
CRITICAL = ["Fracture_01", "Fracture_03"]
GLOW = H["GLOW"]
P, D, CH = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome"
C = H["C"]
SIDES = (1, -1)
if not PHOTON and X_B - POD[0] < H["WIDEST"][0][0] * S_H + 0.02:
    raise SystemExit("forge: the pods would sink into the housing's flanks")
if not PHOTON and (X_B + POD[0] > 2.5 or X_B + A["ACOLLAR"][0] > 2.5):
    raise SystemExit("forge: the pods or the barrels' rings would reach past the block's sides")

COLOURS = {P: (0.46, 0.48, 0.50, 1), D: (0.13, 0.135, 0.14, 1), CH: (0.78, 0.79, 0.80, 1), "WindowGlass": (0.70, 0.85, 0.90, 0.22),
           "ConveyorsAtlas": (0.32, 0.33, 0.34, 1), GLOW: (0.25, 0.5, 1.0, 1), "BrushedMetal": (0.5, 0.5, 0.52, 1),
           "CameraLens": (0.05, 0.1, 0.3, 1), "CameraGlass": (0.3, 0.5, 0.7, 1)}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name.replace("_Subpart", ""), (0.5, 0.5, 0.5, 1))
    return m


def placed(c, place, piece=None, part=None):
    """c laid out: place after its own transform (decals keep their size, only their middle moved), in piece."""
    c.place = place
    if piece:
        c.piece = piece
    if part:
        c.part = part
    return c


def new(name, build, material, piece, keep, first=0):
    return placed(C(name, build, material, "base", piece, keep, None, first), None)


# ------------------------------------------------------------------------------------------------------------ the parts
def base_parts(port, decals):
    """The 3.5 m turret's base S_B times: its plinth (the port at its own size in its underside, no terminal), trim, deck,
    ring, their decals."""
    cs = []
    scale = Matrix.Scale(S_B, 4)
    for c in H["base_parts"](port, {}, decals):
        if c.name in ("Plinth", "PlinthPlain", "Port") or c.name.startswith("Terminal"):
            continue
        cs.append(placed(c, scale))
    oct_ = H["octagon"](H["HALF"] * S_B, H["CHAMFER"] * S_B)
    pocket = H["prism_z"](ftturret.grown(port["outline"], 0.0008), -0.05, port["top"] + 0.002)
    top = H["PLINTH_TOP"] * S_B
    cs.append(new("Plinth", H["carved"](H["prism_z"](oct_, 0.0, top), [pocket]), P, "Fracture_01", 2))
    cs.append(new("PlinthPlain", H["prism_z"](oct_, 0.001, top), P, "Fracture_01", 3, first=3))
    cs.append(placed(C("Port", H["mesh_data"](port["levels"]), "ConveyorsAtlas", "base", "Fracture_01", 2, {"SECTION": "ConveyorBottom01"}), None))
    # (not at the farthest level but the outline: the whole block's under the Mod SDK's limit there)
    return cs


def filler():
    """The housing's gun slot filled: its hull within the slot (the turret's own space), and its crease's edge across it."""
    hull, zs = H["HULL"], H["HULL_Z"]
    sx, wy, chin = H["SLOT_X"], H["WALL_Y"], H["CHIN_TOP"]

    def section(z):
        i = 0 if z <= zs[1] else 1
        t = (z - zs[i]) / (zs[i + 1] - zs[i])
        return [tuple(Vector(a).lerp(Vector(b_), t)) for a, b_ in zip(hull[i], hull[i + 1])]
    pts = []
    for z in (chin, zs[1], zs[2]):
        poly = H["clip"](H["clip"](H["clip"](section(z), lambda x, y: sx - x), lambda x, y: x + sx), lambda x, y: y - wy)
        pts += [(x, y, z) for x, y in poly]
    a, b_ = H["WIDEST"][H["FRONT_EDGE"]], H["WIDEST"][H["FRONT_EDGE"] + 1]
    out = [C("SlotFill", H["solid"](pts), P, "s1", "Fracture_03", 3),
           C("CreaseFill", H["edge_bar"]((sx + 0.01, a[1]), (-sx - 0.01, b_[1]), zs[1], (0.018, 0.022), H["out_of"](a, b_), 0.005),
             P, "s1", "Fracture_03", 2)] # (painted, as the housing's: no glow strips)
    corners = [H["face_at"](H["FRONT_EDGE"], t, h)[0] for t, h in ((0.30, 0.30), (0.70, 0.30), (0.70, 0.84), (0.30, 0.84))]
    nrm = H["face_at"](H["FRONT_EDGE"], 0.5, 0.5)[1]
    out.append(C("SlotFillPlate", H["panel3"](corners, nrm, H["PLATE_PROUD"]), P, "s1", "Fracture_03", 1))
    return out


def head_parts(decals):
    """The 3.5 m turret's housing S_H times, on the base's ring: (the large one) its gun's slot filled, no labels on its flanks
    (the trunnions go through them); (the small one) its finer detail (detail_parts)."""
    place = Matrix.Translation((0, 0, DZ)) @ Matrix.Scale(S_H, 4)
    cs = []
    for c in H["s1_parts"](decals) + (detail_parts() if PHOTON else filler()):
        if not PHOTON and (c.name == "SlotFloor" or c.name.startswith(("DecalPlate0_", "DecalPlate6_"))):
            continue
        if c.name == "Race":   # (not at the farthest level but the outline: the SDK's limit there)
            c.keep = 2
        cs.append(placed(c, place, "Fracture_02"))
    return cs


def obox(center, size, angle):
    """A box turned about the vertical by angle: size across, along its facing (angle), tall."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(angle - math.pi / 2, 3, "Z"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def detail_parts():
    """(the small one) Finer detail on the 3.5 m turret's head (its own space): two periscopes on each cheek's roof facing out
    of it (a dark head, a glass window, a dark collar), chrome grab rails round its bustle above the plates, lifting eyes on the
    roof plate's corners."""
    out = []
    z = H["HULL_Z"][2]
    roof = H["HULL"][2]
    for s, (i, j) in ((1, (2, 3)), (-1, (4, 5))):   # (the cheeks' roof edges: WIDEST's 2-3 and 4-5)
        a, b_ = Vector(roof[i]), Vector(roof[j])
        n = H["out_of"](roof[i], roof[j])
        angle = math.atan2(n.y, n.x)
        for k, t in enumerate((0.33, 0.68)):
            p = a.lerp(b_, t) - n * 0.11
            if abs(p.x) - 0.09 < H["SLOT_X"] + 0.03 or p.y > H["WALL_Y"] + 0.6 or p.y < H["ROOF_PLATE"][1][1] + 0.08:
                raise SystemExit(f"forge: a periscope at {tuple(round(c, 3) for c in p)} would stand in the gun's slot or on the roof plate")
            c = Vector((p.x, p.y, z))
            out.append(C(f"PeriscopeCollar{s}_{k}", obox(c + Vector((0, 0, 0.012)), (0.17, 0.12, 0.024), angle), "PaintedMetalDarker", "s1", "Fracture_03", 1))
            out.append(C(f"Periscope{s}_{k}", obox(c + Vector((0, 0, 0.05)), (0.15, 0.10, 0.06), angle), "PaintedMetalDarker", "s1", "Fracture_03", 1))
            w = c + Vector((n.x, n.y, 0)) * 0.052 + Vector((0, 0, 0.055))
            out.append(C(f"PeriscopeWindow{s}_{k}", obox(w, (0.11, 0.006, 0.032), angle), "CameraGlass", "s1", "Fracture_03", 0))
    for k, (t0, t1) in ((8, (0.28, 0.72)), (9, (0.22, 0.78)), (10, (0.28, 0.72))):   # (the bustle's faces: rails over their plates)
        (pa, na), (pb, nb) = H["face_at"](k, t0, 0.94), H["face_at"](k, t1, 0.94)
        qa, qb = pa + na * 0.05, pb + nb * 0.05
        out.append(C(f"GrabRail{k}", H["rod"](qa, qb, 0.009, segs_scale=0.17), "Chrome", "s1", "Fracture_03", 1))
        for e, (p, q) in enumerate(((pa, qa), (pb, qb))):
            out.append(C(f"GrabStandoff{k}_{e}", H["rod"](p - (q - p) * 0.2, q, 0.009, segs_scale=0.17), "Chrome", "s1", "Fracture_03", 1))
    zt = H["plate_top"]()
    for k, (x, y) in enumerate(((0.55, -0.93), (-0.55, -0.93), (0.62, -0.10), (-0.62, -0.10))):   # (lifting eyes)
        out.append(C(f"LiftPad{k}", H["cbox"]((x - 0.032, y - 0.014, zt - 0.002), (x + 0.032, y + 0.014, zt + 0.009)), "Chrome", "s1", "Fracture_03", 1))
        out.append(C(f"LiftEye{k}", H["torus_y"]((x, y, zt + 0.035), 0.030, 0.007, sides=6, segs_scale=0.34), "Chrome", "s1", "Fracture_03", 0))
    return out


def gun_parts(decals):
    """(the small one) The 3.5 m turret's own gun, still in its slot at no elevation, S_P times: (the gun, its bell)."""
    gun, bells = [], []
    for c in H["s2_parts"](decals):
        (bells if c.name in BELL else gun).append(placed(c, GUN, "Fracture_03"))
    return gun, bells


def pod_parts(decals):
    """Each side's breech pod: a chamfered painted body with a bevelled cap behind, armour plates on its top and outer side
    (the game's decals on them), bolts round its front; a chrome trunnion from the housing's flank into it between dark
    bosses."""
    cs = []
    hw, ch = POD
    for s in SIDES:
        x = s * X_B

        def sect(half, c):
            return [(x + px, Z_B + pz) for px, pz in H["chamfered_rect"](half, half, c)]
        cs.append(new(f"Pod{s}", H["loft_y"](sect(hw, ch), POD_BACK, sect(hw, ch), POD_FRONT), P, "Fracture_03", 3))
        cs.append(new(f"PodCap{s}", H["loft_y"](sect(hw - 0.12, ch), POD_BACK - POD_CAP, sect(hw, ch), POD_BACK), P, "Fracture_03", 3))
        # (its plates: on its outer side and its top, 1 cm proud, a screw decal in each corner, a label on the side's)
        y0, y1 = POD_BACK + 0.10, POD_FRONT - 0.12
        side = s * (X_B + hw)
        faces = {"Side": ([(side, y0, Z_B - hw + 0.13), (side, y1, Z_B - hw + 0.13), (side, y1, Z_B + hw - 0.13), (side, y0, Z_B + hw - 0.13)], (s, 0, 0)),
                 "Top": ([(x - hw + 0.13, y0, Z_B + hw), (x + hw - 0.13, y0, Z_B + hw), (x + hw - 0.13, y1, Z_B + hw), (x - hw + 0.13, y1, Z_B + hw)], (0, 0, 1))}
        for name, (corners, nrm) in faces.items():
            n = Vector(nrm)
            cs.append(new(f"PodPlate{name}{s}", H["panel3"](corners, n, H["PLATE_PROUD"]), P, "Fracture_03", 1))
            mid = sum((Vector(q) for q in corners), Vector()) / 4
            for i, q in enumerate(corners):
                at = Vector(q) + (mid - Vector(q)).normalized() * 0.06 + n * (H["PLATE_PROUD"] + 0.0008)
                here = []
                ftturret._decal(decals, here, f"DecalPodScrew{name}{s}_{i}", "screw_big", tuple(at), tuple(n), None, "base", "Fracture_03")
                cs += [placed(C(*e[:4], e[4], e[5], e[6], e[7]), None) for e in here]
        wide = (Vector(faces["Side"][0][1]) - Vector(faces["Side"][0][0])).length
        tall = (Vector(faces["Side"][0][3]) - Vector(faces["Side"][0][0])).length
        here = []
        for t, keys in ((0.32, ("label_hv_hazard", "label_plate")), (0.70, ("label_serial", "label_barcode"))):
            key = H["fitting"](decals, keys, (wide * 0.40 - 0.03, tall - 0.14))
            if key:
                at = Vector(faces["Side"][0][0]).lerp(Vector(faces["Side"][0][1]), t) + Vector((0, 0, tall / 2)) + Vector((s, 0, 0)) * (H["PLATE_PROUD"] + 0.0008)
                ftturret._decal(decals, here, f"DecalPod{int(t * 100)}{s}", key, tuple(at), (s, 0, 0), None, "base", "Fracture_03")
        top_mid = sum((Vector(q) for q in faces["Top"][0]), Vector()) / 4 + Vector((0, 0, H["PLATE_PROUD"] + 0.0008))
        ftturret._decal(decals, here, f"DecalPodTop{s}", "chevrons", tuple(top_mid), (0, 0, 1), (0, 1, 0), "base", "Fracture_03")
        cs += [placed(C(*e[:4], e[4], e[5], e[6], e[7]), None) for e in here]
        for i, (bx, bz) in enumerate(((0.31, 0.31), (-0.31, 0.31), (0.31, -0.31), (-0.31, -0.31))):   # (bolts on its front)
            cs.append(new(f"PodBolt{s}_{i}", H["hexagon_bolt"]((x + bx, POD_FRONT - 0.002, Z_B + bz), 0.022, 0.014, (0, 1, 0)), CH, "Fracture_03", 0))
        # the trunnion: chrome, from inside the housing's flank into the pod, a dark boss either end, bolts round the pod's
        ty, tr, tx0 = TRUNNION
        tx1 = X_B - hw + 0.02
        cs.append(new(f"Trunnion{s}", H["cyl"]((s * (tx0 + tx1) / 2, ty, Z_B), tr, tx1 - tx0, axis="X", segs_scale=0.67), CH, "Fracture_03", 2))
        cs.append(new(f"TrunnionBoss{s}", H["cyl"]((s * (X_B - hw - 0.025), ty, Z_B), tr + 0.09, 0.05, axis="X", segs_scale=0.67), D, "Fracture_03", 2))
        cs.append(new(f"TrunnionCollar{s}", H["cyl"]((s * (tx0 + 0.10), ty, Z_B), tr + 0.07, 0.20, axis="X", segs_scale=0.67), D, "Fracture_03", 2))
        for i in range(6):
            a = math.radians(30 + 60 * i)
            r = tr + 0.055
            cs.append(new(f"BossBolt{s}_{i}", H["hexagon_bolt"]((s * (X_B - hw - 0.05), ty + r * math.cos(a), Z_B + r * math.sin(a)), 0.014, 0.008, (-s, 0, 0)),
                          CH, "Fracture_03", 0))
    return cs


BARREL = ("PlateCollar", "CollarBolt", "Nose", "Sleeve", "DecalBarrel", "Glass", "Core", "Hub", "Accel", "Lug", "Longeron", "Rail",
          "CoilCollar", "Winding", "CoilGlow", "CoilFar", "FrontFlange")
BELL = ("Bell", "BellPlain", "BellFar", "SocketWall", "SocketFloor")


def barrel_parts(decals):
    """The Plasma Artillery's barrel on each pod's front (its own gun's space, moved there): (the barrels, the bells)."""
    barrels, bells = [], []
    for s in SIDES:
        place = Matrix.Translation((s * X_B, Y0, Z_B))
        for c in A["s2_parts"](decals):
            if c.name in BELL:
                bells.append(placed(c, place, "Fracture_03"))
            elif c.name.startswith(BARREL) and not c.name.startswith("AccelFar"):   # (its rings' far discs: the SDK's limit there)
                barrels.append(placed(c, place, "Fracture_03"))
            else:
                continue
            c.name = f"{c.name}_{'R' if s > 0 else 'L'}"
    return barrels, bells


def outline():
    """The farthest level: the body a box, each barrel a three-sided bar (one material, under 32 triangles)."""
    def prism(name, x, y0, y1):
        r = BARREL_R
        tri = [(x, Z_GUN + r), (x - r * 0.87, Z_GUN - r * 0.5), (x + r * 0.87, Z_GUN - r * 0.5)]
        return new(name, H["loft_y"](tri, y0, tri, y1), P, "Fracture_03", 9)
    top = H["HULL_Z"][2] * S_H + DZ
    body = new("OutlineBody", H["cbox"]((-HALF_B, -HALF_B, 0.0), (HALF_B, HALF_B, top)), P, "Fracture_01", 9)
    if PHOTON:
        return [body, prism("OutlineBarrel", 0.0, (H["Y_T"] + H["JACKET"][1]) * S_P, (H["Y_T"] + H["MOUTH"]) * S_P)]
    return [body, prism("OutlineBarrelR", X_B, POD_BACK, Y0 + A["MOUTH"]), prism("OutlineBarrelL", -X_B, POD_BACK, Y0 + A["MOUTH"])]


# ---------------------------------------------------------------------------------------------------------- the objects
def tag(o, g, props):
    o["Group"] = g
    o["ColliderMeshGroups"] = g
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


def realise(c, segs, suffix="", group=None, props=None, dent=0.0, bare=False):
    me = bpy.data.meshes.new(c.name)
    bm = bmesh.new()
    if c.name.startswith("Winding"):   # (the coils' rings: plainer up close, two barrels' worth under the Mod SDK's limits)
        segs = min(segs, 32)
    smooth = c.build(bm, segs) or []
    for f in smooth:
        if f.is_valid:
            f.smooth = True
    if getattr(c, "xf", None) is not None:
        bmesh.ops.transform(bm, matrix=c.xf, verts=bm.verts)
    place = getattr(c, "place", None)
    if place is not None:
        if c.material.startswith("AtlasDecal") and bm.verts:   # (a decal: the game's size, only its middle moved)
            mid = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
            bmesh.ops.translate(bm, vec=place @ mid - mid, verts=bm.verts)
        else:
            bmesh.ops.transform(bm, matrix=place, verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector((0, 0, ZS)), verts=bm.verts)
    if dent > 0:
        bm.normal_update()
        for v in bm.verts:
            d = noise.noise(v.co * 2.2 + Vector((3.1, 7.7, 1.3)))
            if d > 0.15:
                v.co -= v.normal * dent * (d - 0.15)
    bm.normal_update()
    if not getattr(c.build, "own_uv", False):
        H["box_uv"](bm)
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
    if not bare:
        tag(o, group or c.piece, {**c.props, **(props or {})})
    return o


EYES = [(x, OCULUS_Y, Z_GUN + ZS) for x in EYE_XS]
BARRELS = [[x, MUZZLE, round(Z_GUN + ZS, 4)] for x in EYE_XS]


def eye_objects(level, at=(0.0, 0.0, 0.0), suffix="", group=None, props=None, bare=False):
    """An oculus (the artillery's: ftlitflower K_A times) at one of its own levels, its middle at at."""
    objs = []
    for name, material, me in ftlitflower.meshes(level, (0.0, 0.0, 0.0), GLOW):
        me.transform(Matrix.Translation(Vector(at)) @ Matrix.Scale(K_E, 4))
        me.materials.append(mat(material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
        if not bare:
            tag(o, group or INTACT, props)
    return objs


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


BELL_LEVELS = 4


def build_level(kind, level, cs, bells):
    """kind: base (the block whole, without its bells and oculi), fractured, deformed (in pieces, still copies of them in the
    barrels' piece), oculus (the bells: the part of its own at the block's middle), eye (an oculus alone)."""
    clear()
    if kind == "eye":
        return eye_objects(level, props={"Type": "Subpart"})
    if kind == "oculus":
        return [o for c in bells if c.keep >= level >= c.first for o in [realise(c, LEVELS[level], group=INTACT, props={"Type": "Subpart"})] if o]
    pieces = kind != "base"
    objs = []
    if level == FAR:
        return [o for c in outline() for o in [realise(c, 8, group=INTACT, bare=pieces)] if o]
    segs = LEVELS[level]
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        o = realise(c, segs, group=None if pieces else INTACT, dent=0.02 if kind == "deformed" else 0.0)
        if o:
            objs.append(o)
    if pieces:   # (the bells and oculi, still, in the barrels' piece: hidden while the parts of their own are there)
        for c in bells:
            if c.keep >= min(level + 1, BELL_LEVELS - 1) >= c.first:
                o = realise(c, LEVELS[min(level + 1, BELL_LEVELS - 1)], suffix="_Subpart", group="Fracture_03")
                if o:
                    objs.append(o)
        for at in EYES:
            objs += eye_objects(min(level + 1, ftlitflower.LEVELS - 1), at, suffix="_Subpart", group="Fracture_03")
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


# ------------------------------------------------------------------------------------------------------------ the forge
# (forge_fixed_turret.py runs this file up to the next line: keep it as it is)
sdk = H["find_sdk_folder"]()
decals = ftdecal.load(sdk)
barrels, bells = gun_parts(decals) if PHOTON else barrel_parts(decals)
cs = base_parts(H["load_port"](sdk), decals) + head_parts(decals) + ([] if PHOTON else pod_parts(decals)) + barrels
if PHOTON:   # (not at the farthest level but the outline: the small block's under the Mod SDK's limit there)
    for c in cs:
        if c.name.startswith(("AccelFar", "CameraFar")) or c.name in ("Ring", "Trim", "Nose", "CradleNose"):
            c.keep = min(c.keep, 2)
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "oculus": f"{STEM}_Oculus",
         "eye": f"{STEM}_Eye"}
parts_by_kind, materials, triangles, plans, unlocked = {}, {}, {}, {}, []
piece_boxes = {}
barrel_boxes = {}   # (each barrel's bounds, for its collision: see below)
for kind, base_name in names.items():
    last = ftlitflower.LEVELS - 1 if kind == "eye" else BELL_LEVELS - 1 if kind == "oculus" else FAR
    counts = []
    for level in range(last + 1):
        objs = build_level(kind, level, cs, bells)
        counts.append(triangles_of(objs))
        if os.environ.get("FORGE_DEBUG") == kind:
            print(f"DEBUG {kind} level {level}:", sorted(((triangles_of([o]), o.name) for o in objs), reverse=True)[:25])
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = H["sdk_plan"](lo, hi, counts[0], kind in ("fractured", "deformed"))
    chosen = [0]
    if kind in ("oculus", "eye") or counts[0] > limits[0]:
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
        objs = build_level(kind, level, cs, bells)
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
                    po = [o for o in objs if o.get("Group") == p and o.name != "Port"]
                    if p == "Fracture_03":   # (the pods (the gun's drum) only: the barrels reach out of the block)
                        po = [o for o in po if o.name.startswith(("Drum", "Trunnion") if PHOTON else ("Pod", "Trunnion"))]
                    if not po:
                        raise SystemExit(f"forge: piece {p} has nothing in it")
                    piece_boxes[p] = bounds_box(po)
                # (each barrel, its bell and rings: their bounds, for collision boxes round what reaches out of the block)
                gun = [o for o in objs if o.get("Group") == "Fracture_03"
                       and not o.name.startswith(("Drum", "Trunnion") if PHOTON else ("Pod", "Trunnion"))]
                for side in ((0,) if PHOTON else SIDES):
                    mine = [o for o in gun if PHOTON or sum(bounds_box([o])[i].x for i in (0, 1)) * side > 0]   # (by its middle's side)
                    if mine:
                        barrel_boxes[side] = bounds_box(mine)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
    print(f"forge: {kind}: levels {counts} -> LODs {triangles[kind]} (the SDK's {limits}{', unlocked' if kind in unlocked else ''})")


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
        "asset": {"generator": "L.A.S.E.R forge_fixed_heavy.py", "version": "2.0"},
        "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
        "extensions": {"MSFT_collision_primitives": {"colliders": colliders},
                       "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
        "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes, "accessors": accessors, "bufferViews": views,
        "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
    }
    with open(path, "w") as f:
        json.dump(gltf, f, indent=1)


def shift(pts):
    return [(x, y, z + ZS) for x, y, z in pts]


ring_top = H["RING"][3] * S_B
hw = 0.0 if PHOTON else POD[0]
shapes = [("Base", *H["hull"](shift([(x, y, 0.0) for x, y in H["octagon"](HALF_B, H["CHAMFER"] * S_B)] +
                                    [(x, y, ring_top) for x, y in H["octagon"](H["DECK_HALF"][1] * S_B, (H["CHAMFER"] - 0.05) * S_B)]))),
          ("Housing", *H["hull"](shift(H["prism_points"](H["ring_poly"](HEAD_R), ring_top, TOP))))]
for s in () if PHOTON else SIDES:
    lo, hi = (s * X_B - hw, POD_BACK - POD_CAP, Z_B - hw), (s * X_B + hw, POD_FRONT, Z_B + hw)
    lo, hi = Vector(tuple(map(min, lo, hi))), Vector(tuple(map(max, lo, hi)))
    shapes.append((f"Pod{'R' if s > 0 else 'L'}", *H["hull"](shift(H["box_points"](lo, hi)))))
# each barrel boxed (the user: "the fixed emplacements can have their barrels placed inside of each other... prevent
# them from being placed like this ... without changing the model shape"): the game reserves the grid cells a block's collision
# reaches, and the barrels had none past the block; now a box round each, from the block's front to just short of its muzzle
# (the shots start outside the block's own collision)
for side, (lo, hi) in sorted(barrel_boxes.items()):
    lo = Vector((max(lo.x, -HALF_B + 0.01), max(lo.y, HALF_B - 0.5), max(lo.z, -HALF_Z + 0.01)))   # (within the block's width and height:
    hi = Vector((min(hi.x, HALF_B - 0.01), min(hi.y, MUZZLE - 0.06), min(hi.z, HALF_Z - 0.01)))     # only its length grows)
    if hi.y > lo.y:
        shapes.append((f"Barrel{'RLC'[(1 - side) // 2 if side else 2]}", *H["hull"](H["box_points"](lo, hi))))
collider_points = sum(len(p) for n, p, t in shapes)
m = HALF_B - 0.05
quad = [(-m, -m, ZS), (m, -m, ZS), (m, m, ZS), (-m, m, ZS)]   # (it mounts by its underside only)
shapes.append(("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2]))
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
for kind in ("fractured", "deformed"):
    sh = []
    for p in PIECES:
        lo, hi = piece_boxes[p]
        sh.append((p, *H["hull"](H["box_points"](lo, hi))))
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"), sh)

# the block's cells, as the game counts them (turretbase.collision_cells): each cell of the 0.25 m grid a shape reaches into
CELL, eps = 0.25, 1e-4
cells = set()
for name, pts, tris in shapes:
    if name.startswith("Mountpoints"):
        continue
    centre = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    planes = []
    for k in range(0, len(tris), 3):
        a, b_, c = (Vector(pts[tris[k + j]]) for j in range(3))
        n = (b_ - a).cross(c - a)
        if n.length < 1e-9:
            continue
        n.normalize()
        d = n.dot(a)
        if n.dot(Vector(centre)) > d:
            n, d = -n, -d
        planes.append((n, d))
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
FRONT = max([HALF_B] + [math.ceil((min(hi.y, MUZZLE - 0.06) - eps) / CELL) * CELL for lo, hi in barrel_boxes.values()])   # (its barrels' cells ahead)
if span != [(-HALF_B, HALF_B), (-HALF_B, FRONT), (-HALF_Z, HALF_Z)]:
    raise SystemExit(f"forge: the block's cells span {span}, not {2 * HALF_B} x {HALF_B + FRONT} (to {FRONT}) x {2 * HALF_Z} m")
print(f"forge: its cells reach {FRONT} m ahead of its middle (its barrels'; the block {HALF_B} m each way)")


# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    clear()
    for c in cs + bells:
        if c.first == 0:
            realise(c, LEVELS[0], bare=True)
    for at in EYES:
        eye_objects(0, at, bare=True)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    k = HALF_B / 2.5   # (the small one: its size)
    cam_data.ortho_scale = 9.6 * k
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 1.5, -0.4)) * k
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

layout = {
    "gun": "autocannon" if PHOTON else "heavy", "stem": STEM, "glow": GLOW, "size": "large", "half": HALF_B, "front": HALF_B,
    "muzzle": MUZZLE, "muzzle_at": BARRELS[0], "oculus": 0.0, "oculus_scale": K_E, "barrel_r": BARREL_R,
    "bore": BORE, "mouth": MOUTH_D,   # (its bells' mouth round, and its mouth ahead of the muzzle: its flash's size)
    # (its own port: the 5 m Rocket Launcher's bottom port dummy moved under the middle of its plinth, where the port's mesh is;
    # no back port)
    "ports": None, "large_ports": {"ConveyorBottom": [0.0, 0.0, round(ZS + 0.0227, 4)]},
    "particles": [0.0, 0.0, 0.0], "construction": [0.0, 0.0, 0.0],
    "eyes": [[x, z, -y] for x, y, z in EYES], "eye_scale": K_E,   # (each barrel's oculus, a part of its own: the game's axes)
    "barrels": BARRELS,   # (each barrel's mouth, where its orbs leave, in turn)
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": len(cells), "collider_points": collider_points,
    "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cs) + len(bells)} parts, {len(cells)} cells, {collider_points} collider points, muzzles {BARRELS}, "
      f"triangles {triangles}, unlocked {unlocked} -> {OUT}")
