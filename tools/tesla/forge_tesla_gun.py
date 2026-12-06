# Forges the Tesla Gun's model: the game's assault rifle (CharacterTools/Rifle, RifleIronSight) with a Tesla coil in a
# glass housing along its top, an emitter in place of its barrel and a capacitor tube along each side
# (sdkmod/LASER/Assets/TeslaGun).
#
#   blender --background --factory-startup --python tools/tesla/forge_tesla_gun.py -- <out folder> [--sdk <Mod SDK folder>] [--preview <folder>]
#
# The rifle is the game's own (its meshes, UVs and material from the Mod SDK's copy of the game's content), all but its
# barrel and charging handle, so the game's hands, sights and animations fit it as they fit the rifle. On it:
#   - a trough cut along its top from the receiver out through its nose (Blender's exact boolean), a glass tube in it in
#     chrome end rings, the front sight standing on two chrome bands round it; under the sights' line;
#   - inside, from the receiver out past the nose: a glowing core wound with a long copper coil, a grey insulator disc
#     where it leaves the housing, a second disc with a chrome ring;
#   - a chrome stem holding a glowing orb, three chrome electrodes curling round it, ball-tipped: where the bolts leave
#     (the model's Barrel dummy, make_tesla_gun.py);
#   - along each side of the body, under the housing, a glass capacitor tube in chrome caps, a glowing filament in it, a
#     copper lead from its front cap into the housing's front ring.
# The glowing parts are on TeslaGlow, the mod's own glowing material (make_tesla_gun.py: the game's green glow in
# electric blue). Each model in as many detail levels as the Mod SDK asks for (ModelLimitsChecker); the first is the rifle's own detail, over the SDK's suggestion for its size, as
# the rifle's is (make_tesla_gun.py unlocks that limit in the model's settings); the second the rifle's own simpler level
# and a simple emitter; the last the rifle's own outline.
#
# Writes:
#   TeslaGun.fbx, _LOD1, _LOD2   the gun (in the hand and dropped)
#   TeslaGun_collision.gltf      a convex outline of it (what the dropped gun collides with)
#   TeslaGun_800.png             its icon (a render, as the game's are: transparent)
#   tools/layout.json            what make_tesla_gun.py needs (the barrel, materials, triangles, the SDK's plans)
# Coordinates: Blender Z up, +Y the gun's front, metres; FBX written with the axes the game reads (model space is
# (x, z, -y)). The origin is the rifle's (the hand holds it there).
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def option(name):
    if name in argv:
        i = argv.index(name)
        value = argv[i + 1]
        del argv[i:i + 2]
        return value
    return None


SDK_ARG = option("--sdk")
PREVIEW = option("--preview")
STEM = "TeslaGun"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)

RIFLE = ("CharacterTools", "Rifle", "Models", "RifleIronSight")
RIFLE_TEXTURE = ("CharacterTools", "Rifle", "Materials", "LOD0", "Rifle_Albedo.png")   # (the icon's render only)
DROP0 = ("Barrel_low", "Charging Handle_low")   # the rifle's parts left out: its barrel (the emitter takes its place) and
                                                # its charging handle (where the housing goes)
DROP1 = ("RifleBody_LOD1.005", "RifleChargingHandle_LOD1")   # the same at its second level
SPARE1 = ("RifleIronSightBack_LOD1",)   # left out of the second level if the emitter needs its triangles
SIGHTS = ("IronSight", "RifleIronSight")   # never cut: the front sight stands on the housing

GLOW = "TeslaGlow"                    # the mod's own glowing material (make_tesla_gun.py)
GLASS = "Glass"                       # the housing's and capacitor tubes' glass (make_tesla_gun.py: the game's ClearGlass)
AX = (0.0, 0.034)                     # the coil's line (x, z): up in the rifle's upper body (its barrel's was z -0.0025), so
                                      # the housing round it stays under the sights' line (z 0.083)
# the housing (v2): a trough cut along the rifle's top from its receiver out through its nose, a glass tube in
# it, the coil inside from end to end
TROUGH = (0.045, 0.43, 0.0305)        # the cut: from, to (y), its radius round the line (and everything above the line)
HOUSING = (0.045, 0.405, 0.0295)      # the glass tube: from, to, radius
END_RINGS = ((0.041, 0.049), (0.401, 0.411))   # chrome rings on its ends
END_R = 0.0315
SIGHT_BANDS = ((0.3195, 0.3255), (0.3635, 0.3695))   # chrome bands round it under the front sight (its base's ends)
SIGHT_R = 0.033                       # (the sight's base is 0.0672 up)
# along the line (y, m)
CORE = (0.050, 0.528, 0.0115)         # the glowing core, from the housing's back to the front disc
COIL = (0.053, 0.5245, 0.0185, 0.0032, 59)   # the copper coil round it: from, to, its radius, its wire's, turns
COIL_SPLIT = 0.410                    # (in the housing's front ring: the coil finer ahead of it, where it's seen closest)
PLUG = (0.400, 0.4085, 0.0205)        # a grey plug in the nose's barrel recess (on the rifle's barrel line, z -0.0025)
BARREL_Z = -0.0025
DISC_A = (0.411, 0.418, 0.033)        # the insulator disc at the housing's front (the nose's front is 0.4074)
DISC_B = (0.528, 0.535, 0.033)        # the front insulator disc
RING = (0.5365, 0.030, 0.0025)        # the chrome ring on its front: y, radius, its tube's
STEM_ = (0.535, 0.562, 0.0055)        # the chrome stem holding the orb
ORB = (0.581, 0.021)                  # the glowing orb: its middle (y), radius
PRONG = [(0.027, 0.535), (0.036, 0.559), (0.033, 0.585), (0.021, 0.606)]   # an electrode's path: (distance from the line, y)
PRONG_ANGLES = (90.0, 210.0, 330.0)   # round the line (degrees from +X, toward +Z)
PRONG_SECTION = (0.0064, 0.0052)
TIP_R = 0.0052                        # the electrodes' ball tips
BARREL_Y = ORB[0] + ORB[1] + 0.002    # where the bolts leave: just ahead of the orb
# the capacitor tubes along the body's sides, under the housing (the body's side at |x| 0.027)
TUBE_X, TUBE_Z = 0.0335, 0.006
TUBE = (0.160, 0.370, 0.0055)         # the glass: from, to, radius
FILAMENT = (0.165, 0.365, 0.0022)     # the glowing filament in it
CAP = (0.010, 0.0066)                 # the chrome end caps: length, radius
LEAD = [(0.0305, 0.394, 0.012), (0.024, 0.404, 0.021)]   # the copper lead from the front cap into the housing's front ring

COLOURS = {   # (the preview and icon renders only: the game's look is the game's materials)
    "PaintedMetalGrey": (0.55, 0.57, 0.6, 1), "Chrome": (0.86, 0.87, 0.9, 1), "Copper": (0.85, 0.42, 0.2, 1),
    GLOW: (0.35, 0.65, 1.0, 1), GLASS: (0.70, 0.85, 0.90, 0.22), "Rifle": (0.2, 0.21, 0.24, 1),
    "RifleIronSight": (0.2, 0.21, 0.24, 1), "EmissiveColorable": (1.0, 0.3, 0.1, 1),
    "RifleIronSight_LOD1": (0.2, 0.21, 0.24, 1), "RifleIronSight_LastLOD": (0.2, 0.21, 0.24, 1),
}


def find_sdk_folder():
    if SDK_ARG:
        return SDK_ARG
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        from modtools import find_sdk
        p = find_sdk(None)
        return str(p) if p else None
    except Exception as e:
        print("forge: can't look for the Mod SDK:", e)
        return None


SDK = find_sdk_folder()
if not SDK:
    raise SystemExit("forge: the Mod SDK wasn't found (its copy of the game's rifle is needed): pass --sdk <folder>")
VANILLA = os.path.join(SDK, "GameData", "Vanilla", "Assets")


def game_file(parts, name):
    p = os.path.join(VANILLA, *parts, name)
    if not os.path.exists(p):
        raise SystemExit(f"forge: {p} isn't there (the Mod SDK's copy of the game's content)")
    return p


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name, (0.5, 0.5, 0.5, 1))
    return m


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    # (no texture files named in it: Blender writes their full local paths even with path_mode STRIP, and the game binds its
    # materials by name, the user: no personal information in the mod's files)
    for m in bpy.data.materials:
        if m.node_tree:
            for n in [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]:
                m.node_tree.nodes.remove(n)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def triangles_of(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def bounds(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


def materials_of(objs):
    return sorted({s.material.name for o in objs for s in o.material_slots if s.material})


# --------------------------------------------------------------------------------------------- the game's own meshes
def import_game(parts, name):
    """A model of the game's into the scene (its placement baked into its meshes), its empty objects gone."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=game_file(parts, name))
    bpy.context.view_layer.update()
    objs = []
    for o in set(bpy.data.objects) - before:
        if o.type != "MESH" or not len(o.data.vertices):
            bpy.data.objects.remove(o)
            continue
        if o.matrix_world != Matrix.Identity(4):
            o.data.transform(o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
        for s in o.material_slots:
            if s.material:
                s.material = mat(s.material.name.split(".")[0])
        objs.append(o)
    return objs


def pick(objs, drop, what=""):
    """The objects without those named in drop (by the start of their names); every name in drop must be found, so a
    changed game model is noticed."""
    for d in drop:
        if not any(o.name.startswith(d) for o in objs):
            raise SystemExit(f"forge: the game's {what} has no part named {d}... any more: look at it")
    out = []
    for o in objs:
        if any(o.name.startswith(d) for d in drop):
            bpy.data.objects.remove(o)
        else:
            out.append(o)
    return out


def rifle(level, spare=()):
    """The rifle at its level 0, 1 or 2, without its barrel (spare: more of its second level's parts left out); the
    housing's trough cut in its first two levels."""
    if level == 0:
        return cut(pick(import_game(RIFLE, "RifleIronSight.fbx"), DROP0, "rifle"), 24)
    if level == 1:
        return cut(pick(import_game(RIFLE, "RifleIronSight_LOD1.fbx"), DROP1 + tuple(spare), "rifle (its second level)"), 8)
    return import_game(RIFLE, "RifleIronSight_LOD2.fbx")


def trough(segs):
    """The trough's cutter: everything above the coil's line within its radius and a half round below it, from the
    receiver out past the nose (closed; grey painted metal with box UVs, which the cut faces take)."""
    y0, y1, r = TROUGH
    prof = [(-r, AX[1] + 0.12)] + [(r * math.cos(math.pi + math.pi * i / segs), AX[1] + r * math.sin(math.pi + math.pi * i / segs))
                                   for i in range(segs + 1)] + [(r, AX[1] + 0.12)]
    bm = loft([[(AX[0] + x, y, z) for x, z in prof] for y in (y0, y1)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box_uv(bm)
    me = bpy.data.meshes.new("Trough")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:   # (the half round smooth, its ends, sides and top not)
        p.use_smooth = p.normal.z < -0.05
    me.materials.append(mat("PaintedMetalGrey"))
    o = bpy.data.objects.new("Trough", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def cut(objs, segs):
    """The trough cut out of the rifle's parts it reaches, all but the sights (Blender's exact boolean; the cut faces on
    the cutter's material and UVs)."""
    cutter = trough(segs)
    lo, hi = bounds([cutter])
    done = 0
    for o in objs:
        if o.name.startswith(SIGHTS):
            continue
        olo, ohi = bounds([o])
        if any(olo[i] > hi[i] or ohi[i] < lo[i] for i in range(3)):
            continue
        before = len(o.data.polygons)
        mod = o.modifiers.new("trough", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
        mod.material_mode = "TRANSFER"
        mod.use_hole_tolerant = True   # (the rifle's parts aren't all closed)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.remove(mod)
        old, o.data = o.data, me
        bpy.data.meshes.remove(old)
        done += len(me.polygons) != before
    cm = cutter.data
    bpy.data.objects.remove(cutter)
    bpy.data.meshes.remove(cm)
    if not done:
        raise SystemExit("forge: the housing's trough cut nothing out of the rifle: look at it")
    return objs


# ---------------------------------------------------------------------------------------------------- our own shapes
def box_uv(bm, scale=2.0):
    """UVs projected from the box's sides (the game's painted metals tile: 0.5 m a repeat)."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (u * scale, v * scale)


def glow_uv(bm):
    """A light's UVs: a small projection round the texture's middle (the glow's colour is one colour all over)."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (0.5 + u * 0.02, 0.5 + v * 0.02)


def make(name, bm, material, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    (glow_uv if material == GLOW else box_uv)(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = bool(smooth)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(material))
    return o


def loft(stations, caps=True):
    """A solid through rings of points (each the same count, in step), capped at both ends."""
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in st] for st in stations]
    n = len(stations[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if caps:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return bm


def line_point(r, ang, y):
    """A point r from the barrel's line at angle ang (degrees from +X toward +Z), at y."""
    a = math.radians(ang)
    return (AX[0] + r * math.cos(a), y, AX[1] + r * math.sin(a))


def cylinder(y0, y1, r, segs):
    """A solid cylinder on the barrel's line."""
    return loft([[line_point(r, 360 * i / segs, y) for i in range(segs)] for y in (y0, y1)])


def torus(y, R, r, segs, sides):
    """A ring round the barrel's line, in the plane across it at y."""
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ring = []
        for j in range(sides):
            b = 2 * math.pi * j / sides
            rad = R + r * math.cos(b)
            ring.append(bm.verts.new((AX[0] + rad * math.cos(a), y + r * math.sin(b), AX[1] + rad * math.sin(a))))
        rings.append(ring)
    for i in range(segs):
        a, b = rings[i], rings[(i + 1) % segs]
        for j in range(sides):
            k = (j + 1) % sides
            bm.faces.new((a[j], a[k], b[k], b[j]))
    return bm


def helix(y0, y1, R, r, turns, per_turn, sides):
    """The coil: a round wire wound round the barrel's line from y0 to y1 (its ends capped)."""
    n = turns * per_turn
    pts = []
    for i in range(n + 1):
        t = i / n
        a = 2 * math.pi * turns * t
        pts.append(Vector((AX[0] + R * math.cos(a), y0 + (y1 - y0) * t, AX[1] + R * math.sin(a))))
    stations = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        out = Vector((p.x - AX[0], 0, p.z - AX[1])).normalized()
        side = d.cross(out).normalized()
        out = side.cross(d).normalized()
        stations.append([tuple(p + r * (math.cos(2 * math.pi * k / sides) * out + math.sin(2 * math.pi * k / sides) * side))
                         for k in range(sides)])
    return loft(stations)


def tube_along(x, z, y0, y1, r, segs):
    """A solid cylinder along y at (x, z)."""
    return loft([[(x + r * math.cos(2 * math.pi * i / segs), y, z + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
                 for y in (y0, y1)])


def strut(points, width, depth):
    """A bar along a path of points (its section width by depth, turned with the path)."""
    pts = [Vector(p) for p in points]
    stations = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0, 1, 0))) if abs(d.y) < 0.99 else Vector((1, 0, 0))
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side.normalize()
        up = side.cross(d).normalized()
        stations.append([tuple(p + side * sx * width / 2 + up * sz * depth / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return loft(stations)


def ball(centre, r, subdivisions):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=r)
    bmesh.ops.translate(bm, vec=Vector(centre), verts=bm.verts)
    return bm


def prong_path(ang):
    return [line_point(r, ang, y) for r, y in PRONG]


# ------------------------------------------------------------------------------------------------------- the levels
def emitter(level):
    """The housing, the emitter and the capacitor tubes at a level: (name, bmesh, material, smooth, optional) each. Level 0
    in full; level 1 plain (a glass prism, a copper drum, a disc, a ball, three bars; the tubes as glowing bars:
    optional)."""
    if level == 0:
        parts = [
            ("Housing", tube_along(AX[0], AX[1], HOUSING[0], HOUSING[1], HOUSING[2], 40), GLASS, True, False),
            ("Core", cylinder(CORE[0], CORE[1], CORE[2], 24), GLOW, True, False),
            ("Coil", helix(COIL[0], COIL_SPLIT, COIL[2], COIL[3], round(COIL[4] * (COIL_SPLIT - COIL[0]) / (COIL[1] - COIL[0])), 14, 6),
             "Copper", True, False),
            ("CoilFront", helix(COIL_SPLIT, COIL[1], COIL[2], COIL[3], round(COIL[4] * (COIL[1] - COIL_SPLIT) / (COIL[1] - COIL[0])), 20, 6),
             "Copper", True, False),
            ("Plug", tube_along(AX[0], BARREL_Z, PLUG[0], PLUG[1], PLUG[2], 32), "PaintedMetalGrey", False, False),
            ("DiscA", cylinder(DISC_A[0], DISC_A[1], DISC_A[2], 40), "PaintedMetalGrey", False, False),
            ("DiscB", cylinder(DISC_B[0], DISC_B[1], DISC_B[2], 40), "PaintedMetalGrey", False, False),
            ("Ring", torus(RING[0], RING[1], RING[2], 40, 8), "Chrome", True, False),
            ("Stem", cylinder(STEM_[0], STEM_[1], STEM_[2], 16), "Chrome", True, False),
            ("Orb", ball((AX[0], ORB[0], AX[1]), ORB[1], 3), GLOW, True, False),
        ]
        for k, (y0, y1) in enumerate(END_RINGS):
            parts.append((f"EndRing{k}", cylinder(y0, y1, END_R, 40), "Chrome", True, False))
        for k, (y0, y1) in enumerate(SIGHT_BANDS):
            parts.append((f"SightBand{k}", cylinder(y0, y1, SIGHT_R, 40), "Chrome", True, False))
        for k, ang in enumerate(PRONG_ANGLES):
            path = prong_path(ang)
            parts.append((f"Prong{k}", strut(path, *PRONG_SECTION), "Chrome", False, False))
            parts.append((f"Tip{k}", ball(path[-1], TIP_R, 2), "Chrome", True, False))
        for s in (1, -1):
            x = s * TUBE_X
            parts += [
                (f"Tube{s}", tube_along(x, TUBE_Z, TUBE[0], TUBE[1], TUBE[2], 16), GLASS, True, False),
                (f"Filament{s}", tube_along(x, TUBE_Z, FILAMENT[0], FILAMENT[1], FILAMENT[2], 8), GLOW, True, False),
                (f"CapRear{s}", tube_along(x, TUBE_Z, TUBE[0] - CAP[0], TUBE[0], CAP[1], 16), "Chrome", True, False),
                (f"CapFront{s}", tube_along(x, TUBE_Z, TUBE[1], TUBE[1] + CAP[0], CAP[1], 16), "Chrome", True, False),
                (f"Lead{s}", strut([(x, TUBE[1] + CAP[0], TUBE_Z)] + [(s * px, py, pz) for px, py, pz in LEAD], 0.0026, 0.0026),
                 "Copper", False, False),
            ]
        return parts
    parts = [
        ("Housing", tube_along(AX[0], AX[1], HOUSING[0], HOUSING[1], HOUSING[2], 8), GLASS, False, False),
        ("Drum", cylinder(COIL[0], COIL[1], COIL[2] + COIL[3], 8), "Copper", False, False),
        ("Disc", cylinder(DISC_B[0], DISC_B[1], DISC_B[2], 8), "PaintedMetalGrey", False, False),
        ("Orb", ball((AX[0], ORB[0], AX[1]), ORB[1], 0), GLOW, False, False),
    ]
    for k, ang in enumerate(PRONG_ANGLES):
        path = prong_path(ang)
        parts.append((f"Prong{k}", strut([path[0], path[2], path[3]], *PRONG_SECTION), "Chrome", False, True))
    for s in (1, -1):
        parts.append((f"Filament{s}", tube_along(s * TUBE_X, TUBE_Z, TUBE[0], TUBE[1], TUBE[2], 4), GLOW, False, True))
    return parts


def gun(level, count, budget=None):
    """The gun at a level of count (the last the rifle's own outline); budget: the level's triangle limit (optional
    parts added while under it; the rifle's spare parts left out if even the plain emitter wouldn't fit)."""
    clear()
    if level == count - 1:
        return rifle(2)
    if level >= 2:   # (a third of four: the rifle's outline, a copper drum out of its nose and the orb)
        objs = rifle(2)
        objs.append(make("Drum", cylinder(HOUSING[1], DISC_B[1], COIL[2] + COIL[3], 6), "Copper"))
        objs.append(make("Orb", ball((AX[0], ORB[0], AX[1]), ORB[1], 0), GLOW))
        return objs
    objs = rifle(min(level, 1))
    parts = emitter(level)
    if level > 0 and budget is not None:
        need = triangles_of(objs) + sum(len(p[1].faces) * 2 for p in parts if not p[4])   # (quads: two triangles each)
        if need > budget:
            for o in list(objs):
                if any(o.name.startswith(s) for s in SPARE1):
                    objs.remove(o)
                    bpy.data.objects.remove(o)
    for name, bm, material, smooth, optional in parts:
        o = make(name, bm, material, smooth)
        if level > 0 and optional and budget is not None and triangles_of(objs + [o]) > budget:
            bpy.data.objects.remove(o)
            continue
        objs.append(o)
    return objs


# the Mod SDK's triangle limits by model size (ModelLimitsChecker, decompiled)
ROWS = [(0.25, [4000, 700, 32]), (0.5, [12000, 2000, 400, 32]), (2.5, [24000, 7000, 3000, 400, 32]), (5.0, [40000, 14000, 6000, 800, 32])]
STEPS = [(6 * s * s, v) for s, v in ROWS]


def sdk_plan(lo, hi, lod0):
    """The Mod SDK's LOD count and per-level triangle limits for a model this size with lod0 triangles first."""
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
        limits.append(int(STEPS[li][1][-1]) if (ratio < 25 / 74 and idx == len(STEPS[li][1]) - 1) else int(data[idx]))
    return count, limits, surface


report, plans, mats, tris = {}, {}, {}, {}


def forge_model(key, fname, build):
    objs = build(0, 3, None)
    lo, hi = bounds(objs)
    count, limits, surface = sdk_plan(lo, hi, triangles_of(objs))
    export_fbx(os.path.join(OUT, fname + ".fbx"))
    levels_t, levels_m = [triangles_of(objs)], {"0": materials_of(objs)}
    for lod in range(1, count):
        objs = build(lod, count, limits[lod])
        export_fbx(os.path.join(OUT, f"{fname}_LOD{lod}.fbx"))
        t, m = triangles_of(objs), materials_of(objs)
        if t > limits[lod]:
            raise SystemExit(f"forge: {fname} level {lod} has {t} triangles, over the SDK's {limits[lod]}")
        if lod == count - 1 and len(m) != 1:
            raise SystemExit(f"forge: {fname}'s last level should be one material, not {m}")
        levels_t.append(t)
        levels_m[str(lod)] = m
    for stale in range(count, 6):
        p = os.path.join(OUT, f"{fname}_LOD{stale}.fbx")
        if os.path.exists(p):
            os.remove(p)
    plans[key] = {"count": count, "limits": limits, "surface": round(surface, 4), "size": [round(v, 4) for v in (hi - lo)]}
    tris[key] = levels_t
    mats[key] = levels_m
    report[key] = f"{fname}: {levels_t} triangles (the SDK's limits {limits}, first {'unlocked' if levels_t[0] > limits[0] else 'kept'}), materials {levels_m}"
    return lo, hi


gun_lo, gun_hi = forge_model("gun", STEM, lambda level, count, budget: gun(level, count, budget))
if plans["gun"]["count"] not in (3, 4):
    raise SystemExit(f"forge: the SDK would want {plans['gun']['count']} levels, not the three or four this forge makes")


# --------------------------------------------------------------------------------------------------------- collision
def write_gltf(path, shapes):
    """shapes: (name, points (Blender space), triangles). Convex colliders (MSFT_collision_primitives) with the buffers
    inline, Y up."""
    blob = b""
    views, accessors, meshes_, nodes, colliders = [], [], [], [], []
    for i, (name, pts, tri) in enumerate(shapes):
        verts = [(x, z, -y) for x, y, z in pts]
        pos = b"".join(struct.pack("<3f", *v) for v in verts)
        idx = b"".join(struct.pack("<H", t) for t in tri)
        for data, target in ((pos, 34962), (idx, 34963)):
            blob += bytes((4 - len(blob) % 4) % 4)
            views.append({"buffer": 0, "byteLength": len(data), "byteOffset": len(blob), "target": target})
            blob += data
        accessors.append({"bufferView": 2 * i, "componentType": 5126, "count": len(verts), "type": "VEC3",
                          "min": [min(v[j] for v in verts) for j in range(3)], "max": [max(v[j] for v in verts) for j in range(3)]})
        accessors.append({"bufferView": 2 * i + 1, "componentType": 5123, "count": len(tri), "type": "SCALAR"})
        meshes_.append({"name": name, "primitives": [{"attributes": {"POSITION": 2 * i}, "indices": 2 * i + 1}]})
        colliders.append({"collisionSystems": ["System_0"], "collideWithSystems": ["System_0"], "convex": {"mesh": i}})
        nodes.append({"extensions": {"MSFT_rigid_bodies": {"rigidBody": {"inverseMass": 1}, "collider": i, "physicsMaterial": 0}},
                      "mesh": i, "name": name})
    gltf = {
        "asset": {"generator": "Tesla Gun forge_tesla_gun.py", "version": "2.0"},
        "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
        "extensions": {"MSFT_collision_primitives": {"colliders": colliders},
                       "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
        "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes_, "accessors": accessors, "bufferViews": views,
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
    tri = []
    centre = sum((v.co for v in vs), Vector()) / max(1, len(vs))
    for f in bm.faces:
        a, b, c = (index[v] for v in f.verts)
        n = (f.verts[1].co - f.verts[0].co).cross(f.verts[2].co - f.verts[0].co)
        if n.dot(f.verts[0].co - centre) < 0:
            b, c = c, b
        tri += [a, b, c]
    bm.free()
    return out_pts, tri


# the outline: the rifle's own last level (its outline's corners) and the emitter's ends
clear()
outline = [tuple(v.co) for o in rifle(2) for v in o.data.vertices]
outline += [line_point(DISC_A[2], 360 * i / 8, y) for i in range(8) for y in (DISC_A[0], DISC_B[1])]
outline += [line_point(PRONG[2][0] + 0.004, a, BARREL_Y) for a in PRONG_ANGLES]
pts, tri = hull(outline)
write_gltf(os.path.join(OUT, STEM + "_collision.gltf"), [("Outline", pts, tri)])
collider_points = len(pts)


# --------------------------------------------------------------------------------------------- the icon (and preview)
def look_materials():
    """The materials as they look in the game, near enough for the icon: the rifle's own texture on its parts."""
    tex = bpy.data.images.load(game_file(RIFLE_TEXTURE[:-1], RIFLE_TEXTURE[-1]))
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")
        col = COLOURS.get(m.name, (0.5, 0.5, 0.5, 1))
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = {"Chrome": 1.0, "Copper": 1.0, "PaintedMetalGrey": 0.4}.get(m.name, 0.6)
        b.inputs["Roughness"].default_value = {"Chrome": 0.12, "Copper": 0.3, "PaintedMetalGrey": 0.45}.get(m.name, 0.45)
        if m.name in ("Rifle", "RifleIronSight"):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = tex
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if m.name == GLOW:
            b.inputs["Emission Color"].default_value = col
            b.inputs["Emission Strength"].default_value = 3.0
        if m.name == GLASS:
            b.inputs["Alpha"].default_value = 0.25
            m.blend_method = "BLEND" if hasattr(m, "blend_method") else m.blend_method


def render(path, size, cam_from, target, ortho, transparent=True):
    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
        for name, rot, energy in (("Key", (50, 10, 140), 4.5), ("Fill", (60, -10, -40), 2.0), ("Rim", (-30, 0, 90), 2.5)):
            sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
            sun.data.energy = energy
            sun.rotation_euler = tuple(math.radians(a) for a in rot)
            scene.collection.objects.link(sun)
        world = bpy.data.worlds.new("World")
        world.color = (0.18, 0.19, 0.21)
        scene.world = world
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.location = target + Vector(cam_from)
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = transparent
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


gun(0, 3)
look_materials()
centre = Vector((0, 0.06, -0.03))
# as the game's rifle icon: from its left, ahead and above, the muzzle low on the left
render(os.path.join(OUT, STEM + "_800.png"), 800, (-1.35, 1.2, 0.8), centre, 1.05)
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    for name, frm, tgt, ortho in (("side", (2, 0, 0), centre, 1.15), ("front34", (0.9, 1.4, 0.5), Vector((0, 0.5, 0.0)), 0.3),
                                  ("emitter_side", (2, 0, 0), Vector((0, 0.45, 0.02)), 0.4),
                                  ("firstperson", (0.18, -0.9, 0.32), Vector((0, 0.3, 0.02)), 0.55),
                                  ("housing34", (0.7, -0.5, 0.55), Vector((0, 0.25, 0.03)), 0.42),
                                  ("sights", (0, -1.2, 0), Vector((0, 0.3, 0.083)), 0.16),
                                  ("nose", (0.5, 0.9, -0.12), Vector((0, 0.41, 0.01)), 0.14),
                                  ("top", (0.001, 0, 2), centre, 1.15)):
        render(os.path.join(PREVIEW, f"tesla_{name}.png"), 900, frm, tgt, ortho, transparent=False)
    gun(1, plans["gun"]["count"], plans["gun"]["limits"][1])   # (its second level, as the game shows it further off)
    look_materials()
    for name, frm, tgt, ortho in (("lod1_side", (2, 0, 0), centre, 1.15), ("lod1_housing34", (0.7, -0.5, 0.55), Vector((0, 0.25, 0.03)), 0.42)):
        render(os.path.join(PREVIEW, f"tesla_{name}.png"), 900, frm, tgt, ortho, transparent=False)

layout = {
    "barrel": [round(v, 5) for v in (AX[0], AX[1], -BARREL_Y)],   # game model space (x, z, -y): where the bolts leave
    # the coil, as the muzzle effect (at the Barrel dummy, -Z out of it) sees it: its middle that far back (+Z), half its
    # length, its radius out to its wire's outside (its sparks: tools/tesla/fx.py)
    "coil": [round(BARREL_Y - (COIL[0] + COIL[1]) / 2, 4), round((COIL[1] - COIL[0]) / 2, 4), round(COIL[2] + COIL[3] + 0.003, 4)],
    # its glass housing, between its end rings, likewise: its middle, half its length, its radius
    "housing": [round(BARREL_Y - (END_RINGS[0][1] + END_RINGS[1][0]) / 2, 4), round((END_RINGS[1][0] - END_RINGS[0][1]) / 2, 4), HOUSING[2]],
    "materials": mats, "triangles": tris, "plans": plans, "collider_points": collider_points,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
for line in report.values():
    print("forge:", line)
print(f"forged tesla gun: barrel {layout['barrel']}, collider points {collider_points} -> {OUT}")
