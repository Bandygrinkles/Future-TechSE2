# Forges the Mk5 L.A.S.E.R Drill (sdkmod/LASER/Assets/LaserDrill): the game's Mk4 hand drill (CharacterTools/HandDrills,
# its body's meshes, UVs and materials from the Mod SDK's copy of the game's content), so the game's hands and drilling
# animations fit it, with a turning barrel and a turning oculus where its drill head was.
#
#   blender --background --factory-startup --python tools/drill/forge_laser_drill.py -- <out folder> [--sdk <Mod SDK>] [--preview <folder>]
#
# - Body: the Mk4's, without its tier mark and its head's collar, a glowing tip on each of its four little emitter pods.
# - Barrel (the drill head's place; it turns about its length while the drill works; v2, the user: "extend a bit
#   further back ... push the level of details up a bit higher and add some decals ... sink the oculus into the barrel a bit
#   more at the tip"): from where the head's collar was, a chrome ring closing the drill's shaft, an eight-sided dark breech
#   with bevelled edges wearing the game's own decals (tools/ftdecal.py: screws, slots, warning labels, vent dots), a chamfer
#   down to a chrome neck, a chrome core with three glowing channels, three rounded rods bound by four coil packs (a glowing
#   coil between dark rings) and two dark clamp bands, a chrome cup at its end, chevrons on it, a glowing halo in its lip.
# - Oculus (in the cup, sunk to past its middle; it turns the other way): the Ion Cannon's own oculus (tools/ion's forge: the
#   Flower of Life, its glowing rings and pupil), small; two levels (the second the Ion's third with its glow's second), so
#   seen from a third person's distance it keeps its look.
# - Item: the three together (the drill dropped), and the icon.
# - Where the laser leaves: the beam is the drill's effect at its "Effects" dummy, along the dummy's -Z: straight out along
# the barrel (the drill's own clips point the barrel where the view looks, and its third-person probe runs along
#   the beam: tools/handhold).
# Coordinates: Blender, metres: x the drill's front, y up (from its axis), z across; FBX written with the axes the game reads
# (model space (x, z, -y)). Writes LaserDrill_Body/_Barrel/_Oculus/_Item(.fbx, _LODn, _collision.gltf), LaserDrill_800.png,
# tools/drill/layout.json.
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


SDK = option("--sdk") or r"D:\SteamLibrary\steamapps\common\Space Engineers 2 - Mod SDK"
PREVIEW = option("--preview")
OUT = os.path.abspath(argv[0] if argv else ".")
HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUT = os.path.join(HERE, "layout.json")
os.makedirs(OUT, exist_ok=True)
VANILLA = os.path.join(SDK, "GameData", "Vanilla", "Assets")
DRILL = ("CharacterTools", "HandDrills", "Shared", "Models", "BodyMK4")
DRILL_TEXTURE = ("CharacterTools", "HandDrills", "Shared", "Materials", "HandDrill_albedo.png")
ION = os.path.join(os.path.dirname(HERE), "..", "sdkmod", "LASER", "Assets", "IonCannon")
STEM = "LaserDrill"
GLOW, DARK, CHROME, METAL = "EmissiveWhite", "PaintedMetalDarker", "Chrome", "BrushedMetal"   # (EmissiveWhite: the Ion Cannon's glow slot)
HEAD = (0.85, 0.0010144813, 0.017166948)   # game model space: where the Mk4's drill head turns (its DrillHead child)
TIER_MARK = "AtlasDecal_TierIcons"          # its body's "IV": not on a Mk5

# the barrel (its own space: x along it from where it turns, round its own line)
COLLAR_CUT = 0.742                          # game x: the body's faces all ahead of this go (the Mk4's head collar, 0.745 on)
REAR = -0.105                               # the barrel's back: where that collar began
REAR_RING = (REAR, -0.097, 0.060)           # chrome: from, to, radius (it closes the drill's shaft)
BREECH = (-0.097, -0.012, 0.066, 0.0025)    # eight flats: from, to, round its corners, its edges' bevel
CHAMFER = (-0.012, 0.010, 0.045)            # down to a round neck this big
NECK = (0.010, 0.022, 0.047)                # chrome
CORE = (0.022, 0.236, 0.024)                # chrome
CHANNELS = (0.030, 0.228, 0.0042)           # glowing strips along the core between the rods: from, to, width
RODS = (0.020, 0.240, 0.038, 3, 0.0072)     # from, to, at, how many, radius (eight-sided, chamfered ends)
CLAMPS = (((0.022, 0.032), (0.226, 0.236)), 0.046)   # dark bands round the rods: (from, to) each, radius
COILS = ((0.062, 0.106, 0.150, 0.194), 0.0405, 0.0042, 0.0068)   # where, radius, tube, the dark rings either side of it
CUP = (0.236, 0.300, 0.056, 0.0445, 0.2375)  # chrome: from, to, outside, bore, its floor (dark)
HALO = (0.2958, 0.0452, 0.0016)             # glowing ring inside the cup's lip: x, radius, tube
# the oculus (its own space: its middle at the origin, its pupil to +x)
OCULUS_AT = 0.282                           # its middle, along the barrel (1.8 cm inside the cup's lip; v1 stood clear of it)
OCULUS_R = 0.042                            # its orb's radius (the Ion Cannon's: 0.11)
ION_R = 0.11
BEAM_BACK = 0.012                           # the beam starts this far inside the oculus's front
SPIN = (540, 720, 360)                      # degrees a second: the barrel's speed, its speed-up, its slow-down
OCULUS_SPIN = (-720, 1440, 540)             # the oculus's (the other way)
# body accents (game model space x, Blender y up, z across, round the drill's axis)
POD_TIPS = 0.7235                           # x: the four emitter pods' fronts
# the game's decals (tools/ftdecal.py: their own pictures at their own size times scale), on the breech's flats (flat k faces
# 45 k degrees round from the top) and round the cup: (piece, flat, x, scale, along: its print's right along the barrel (else
# across), at the second level too)
BREECH_MID = (BREECH[0] + BREECH[1]) / 2
DECALS = [("slot_dark", 0, BREECH_MID, 0.55, False, True), ("label_hv_hazard", 1, BREECH_MID, 0.42, True, True),
          ("slot_dark", 2, BREECH_MID, 0.55, False, True), ("vent_dots", 3, BREECH_MID, 0.33, True, True),
          ("slot_dark", 4, BREECH_MID, 0.55, False, True), ("label_serial", 5, BREECH_MID, 0.5, True, True),
          ("slot_dark", 6, BREECH_MID, 0.55, False, True), ("strip_marked", 7, BREECH_MID, 0.27, True, True)]
DECALS += [("screw", k, BREECH_MID + s * 0.031, 0.18, True, False) for k in (0, 2, 4, 6) for s in (-1, 1)]
CUP_DECALS = [("chevrons", a, (CUP[0] + CUP[1]) / 2 - 0.004, 0.4) for a in (45, 135, 225, 315)]
DECAL_TEXTURES = {   # (the icon's and previews' look of the game's decal atlases: their folder, then albedo and alpha mask)
    "AtlasDecal_Parts02": ("BlockMaterials", "Decals", "Atlases", "Stickers", "AtlasDecal_Parts02",
                           ("AtlasDecal_Parts02_albedo.png", "AtlasDecal_Parts02_alphamask.png")),
    "AtlasDecal_Stickers01": ("BlockMaterials", "Decals", "Atlases", "Stickers", "AtlasSticker01", "Merged",
                              ("AtlasDecal_Stickers01_albedo.png", "AtlasDecal_Stickers01_alphamask.png")),
    "AtlasDecal_Stickers02": ("BlockMaterials", "Decals", "Atlases", "Stickers", "AtlasSticker02",
                              ("Atlas_Sticker02_albedo.png", "Atlas_Sticker02_alphamask.png"))}
COLOURS = {"HandDrill": (0.5, 0.48, 0.4, 1), DARK: (0.09, 0.09, 0.10, 1), CHROME: (0.85, 0.86, 0.88, 1), METAL: (0.6, 0.6, 0.62, 1),
           GLOW: (0.45, 0.65, 1.0, 1)}


def game_file(parts, name):
    p = os.path.join(VANILLA, *parts, name)
    if not os.path.exists(p):
        raise SystemExit(f"forge: {p} isn't there (the Mod SDK's copy of the game's content)")
    return p


def mat(name):
    name = name.split(".")[0]
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name, (0.5, 0.5, 0.5, 1))
    return m


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    """The scene's meshes joined (one mesh part a material: the SDK counts parts) and written."""
    objs = meshes()
    if len(objs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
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
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def materials_of(objs):
    return sorted({s.material.name for o in objs for s in o.material_slots if s.material})


def import_fbx(path, scale=1.0):
    """An FBX into the scene, its placement baked into its meshes (times scale), its empty objects gone."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    bpy.context.view_layer.update()
    objs = []
    for o in set(bpy.data.objects) - before:
        if o.type != "MESH" or not len(o.data.vertices):
            bpy.data.objects.remove(o)
            continue
        o.data.transform(Matrix.Scale(scale, 4) @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        for s in o.material_slots:
            if s.material:
                s.material = mat(s.material.name)
        objs.append(o)
    return objs


def body_level(level):
    """The Mk4's body at a level, without its tier mark and its head's collar (every face all ahead of COLLAR_CUT: the
    barrel's back takes its place)."""
    objs = import_fbx(game_file(DRILL, "HandDrillMK4" + ("" if level == 0 else f"_LOD{level}") + ".fbx"))
    for o in list(objs):
        if any(s.material and s.material.name == TIER_MARK for s in o.material_slots):
            if len(o.material_slots) > 1:
                raise SystemExit("forge: the Mk4's tier mark shares a mesh with other parts now: look at it")
            objs.remove(o)
            bpy.data.objects.remove(o)
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        gone = [f for f in bm.faces if all(v.co.x > COLLAR_CUT for v in f.verts)]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
        if not len(o.data.polygons):
            objs.remove(o)
            bpy.data.objects.remove(o)
    # (what's left of it ahead of the cut must hide inside the barrel's back; not its last level, a box over shaft and collar)
    reach = max((math.hypot(v.co.y - AXIS[0], v.co.z - AXIS[1]) for o in objs for v in o.data.vertices if v.co.x > HEAD[0] + REAR), default=0.0)
    if level < 3 and reach > REAR_RING[2] - 0.003:
        raise SystemExit(f"forge: the Mk4's body reaches {reach:.3f} m from its axis past the barrel's back: look at COLLAR_CUT")
    return objs


# ---------------------------------------------------------------------------------------------------- our own shapes
def box_uv(bm, scale=2.0):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            co = lp.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            lp[uv].uv = (u * scale, v * scale)


def make(name, bm, material, smooth=False):
    if all(e.is_manifold for e in bm.edges):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    box_uv(bm)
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


def at(x, r, ang, centre=(0.0, 0.0)):
    """A point r from the line along x through centre (y, z) at angle ang (degrees, from up toward +z)."""
    a = math.radians(ang)
    return (x, centre[0] + r * math.cos(a), centre[1] + r * math.sin(a))


def cylinder(x0, x1, r, segs, centre=(0.0, 0.0), caps=True):
    return loft([[at(x, r, 360 * i / segs, centre) for i in range(segs)] for x in (x0, x1)], caps)


def annulus(x0, x1, outer, inner, segs, centre=(0.0, 0.0)):
    bm = bmesh.new()
    rings = [[bm.verts.new(at(x, r, 360 * i / segs, centre)) for i in range(segs)] for x, r in ((x0, outer), (x1, outer), (x1, inner), (x0, inner))]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return bm


def disc(x, r, segs, centre=(0.0, 0.0)):
    bm = bmesh.new()
    vs = [bm.verts.new(at(x, r, 360 * i / segs, centre)) for i in range(segs)]
    bm.faces.new(vs)   # (facing +x)
    return bm


def torus(x, big, small, segs, sides, centre=(0.0, 0.0)):
    stations = []
    for i in range(segs):
        a = math.radians(360 * i / segs)
        c = Vector((x, centre[0] + big * math.cos(a), centre[1] + big * math.sin(a)))
        out = Vector((0, math.cos(a), math.sin(a)))
        stations.append([tuple(c + small * (math.cos(math.radians(360 * k / sides)) * out
                                            + math.sin(math.radians(360 * k / sides)) * Vector((1, 0, 0)))) for k in range(sides)])
    bm = loft(stations + [stations[0]], caps=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    return bm


def bar(x0, x1, r, ang, width, depth):
    a = math.radians(ang)
    out = Vector((0, math.cos(a), math.sin(a)))
    side = Vector((0, -math.sin(a), math.cos(a)))
    corners = [r * out + side * (s * width / 2) + out * (t * depth / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return loft([[tuple(Vector((x, 0, 0)) + p) for p in corners] for x in (x0, x1)])


# the drill's axis in Blender space (its head's line): game (x, y, z) -> Blender (x, -z, y)
AXIS = (-HEAD[2], HEAD[1])


def body(level, count):
    clear()
    objs = body_level(level)
    if level < count - 2:   # (its glowing pod tips: the near levels)
        for name, (y, z) in pod_fronts.items():   # (each pod's front: a glowing disc on it)
            objs.append(make("PodTip" + name, disc(POD_TIPS + 0.0008, 0.0075, 12 if level == 0 else 6, (y, z)), GLOW))
    return objs


def ring_points(x, r, segs, ang0=0.0):
    return [at(x, r, ang0 + 360 * i / segs) for i in range(segs)]


def octagon(x, r, bevel, inset=0.0):
    """The breech's outline at x: an octagon r round its corners (flat k facing 45 k degrees round from the top), each corner
    cut back bevel along its two flats; inset: all of it that much smaller (its ends' chamfers)."""
    pts = []
    apothem = r * math.cos(math.radians(22.5)) - inset
    half = apothem * math.tan(math.radians(22.5))
    for k in range(8):
        n = math.radians(45 * k)
        normal, tangent = Vector((0, math.cos(n), math.sin(n))), Vector((0, -math.sin(n), math.cos(n)))
        centre = Vector((x, 0, 0)) + normal * apothem
        if bevel > 0:
            pts += [tuple(centre - tangent * (half - bevel)), tuple(centre + tangent * (half - bevel))]
        else:
            pts.append(tuple(centre - tangent * half))
    return pts


def rod(x0, x1, r, ang, radius, sides):
    """A rounded rod along x, r from the line at angle ang, its ends chamfered."""
    a = math.radians(ang)
    c = Vector((0, r * math.cos(a), r * math.sin(a)))
    out, side = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))

    def ring(x, rr):
        return [tuple(Vector((x, 0, 0)) + c + rr * (math.cos(math.tau * i / sides) * out + math.sin(math.tau * i / sides) * side)) for i in range(sides)]
    ch = radius * 0.4
    return loft([ring(x0, radius - ch), ring(x0 + ch, radius), ring(x1 - ch, radius), ring(x1, radius - ch)])


def make_decal(name, faces, material):
    """One of the game's decal pieces laid on a face (ftdecal.lay's corners and their atlas UVs: its own)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    for poly in faces:
        f = bm.faces.new([bm.verts.new(p) for p, _ in poly])
        for lp, (_, tex) in zip(f.loops, poly):
            lp[uv].uv = tex
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(material))
    return o


def barrel_decals(level):
    out = []
    apothem = BREECH[2] * math.cos(math.radians(22.5))
    for i, (key, k, x, scale, along, far) in enumerate(DECALS):
        if level > 0 and not far:
            continue
        piece = ftdecal.get(DECAL_LIB, key)
        n = math.radians(45 * k)
        normal = Vector((0, math.cos(n), math.sin(n)))
        right = Vector((1, 0, 0)) if along else Vector((0, -math.sin(n), math.cos(n)))
        out.append(make_decal(f"Decal{i}", ftdecal.lay(piece, Vector((x, 0, 0)) + normal * apothem, normal, right, scale), piece["mat"]))
    for i, (key, ang, x, scale) in enumerate(CUP_DECALS):
        piece = ftdecal.get(DECAL_LIB, key)
        n = math.radians(ang)
        normal = Vector((0, math.cos(n), math.sin(n)))
        out.append(make_decal(f"CupDecal{i}", ftdecal.lay(piece, Vector((x, 0, 0)) + normal * CUP[2], normal, Vector((1, 0, 0)), scale, lift=0.0009),
                              piece["mat"]))
    return out


def barrel_parts(level, count, x0=0.0, centre=(0.0, 0.0)):
    """The barrel at a level of count (its own space, or put at x0 on the line through centre: the dropped drill's)."""
    if level == count - 1:   # (its outline: a dark eight-sided prism)
        objs = [make("Barrel", loft([octagon(x, BREECH[2] - 0.006, 0.0) for x in (REAR, CUP[1])]), DARK)]
    else:
        fine = level == 0
        segs = 48 if fine else 12
        x0r, x1r, rr = REAR_RING
        bx0, bx1, br, bev = BREECH
        objs = [make("RearRing", cylinder(x0r, x1r, rr, segs), CHROME, True)]
        if fine:   # (bevelled edges, chamfered ends)
            stations = [octagon(bx0, br, bev, 0.002), octagon(bx0 + 0.002, br, bev), octagon(bx1 - 0.002, br, bev), octagon(bx1, br, bev, 0.002)]
        else:
            stations = [octagon(bx0, br, 0.0), octagon(bx1, br, 0.0)]
        objs.append(make("Breech", loft(stations), DARK))
        cx0, cx1, cr = CHAMFER
        ring = len(stations[-1])
        objs.append(make("Chamfer", loft([stations[-1], ring_points(cx1, cr, ring, -180 / ring if fine else -22.5)], caps=False), DARK, fine))
        objs.append(make("Neck", cylinder(NECK[0], NECK[1], NECK[2], segs), CHROME, True))
        objs.append(make("Core", cylinder(CORE[0], CORE[1], CORE[2], segs), CHROME, True))
        r0, r1, at_r, n, radius = RODS
        objs += [make(f"Rod{i}", rod(r0, r1, at_r, 360 * i / n, radius, 8 if fine else 6), METAL if fine else DARK, True) for i in range(n)]
        if fine:
            objs += [make(f"Channel{i}", bar(CHANNELS[0], CHANNELS[1], CORE[2] + 0.0003, 360 * i / n + 180 / n, CHANNELS[2], 0.0006), GLOW)
                     for i in range(n)]
        spans, cr2 = CLAMPS
        objs += [make(f"Clamp{i}", cylinder(a_, b_, cr2, segs), DARK, True) for i, (a_, b_) in enumerate(spans)]
        xs, big, small, side = COILS
        for i, x in enumerate(xs):
            if fine:
                objs.append(make(f"Coil{i}", torus(x, big, small, 40, 8), GLOW, True))
                objs += [make(f"CoilRing{i}{s}", torus(x + s * side, big - 0.0006, 0.0026, 36, 6), DARK, True) for s in (-1, 1)]
            else:
                objs.append(make(f"Coil{i}", cylinder(x - small, x + small, big + small, segs, caps=False), GLOW))
        ux0, ux1, outer, bore, floor = CUP
        objs.append(make("Cup", annulus(ux0, ux1, outer, bore, segs), CHROME, True))
        objs.append(make("CupFloor", disc(floor, bore + 0.0005, segs), DARK))
        hx, hr, ht = HALO
        objs.append(make("Halo", torus(hx, hr, ht, segs, 6) if fine else cylinder(hx - ht, hx + ht, hr - ht, segs, caps=False), GLOW, fine))
        objs += barrel_decals(level)
    if x0 or centre != (0.0, 0.0):
        for o in objs:
            o.data.transform(Matrix.Translation((x0, centre[0], centre[1])))
    return objs


def barrel(level, count):
    clear()
    return barrel_parts(level, count)


ION_LEVELS = {0: (1, 1), 1: (3, 2), 2: (4, None)}   # our level: the Ion Cannon's oculus's level and its glow's (2: the dropped drill's far)


def oculus_parts(level, offset=Vector()):
    """The Ion Cannon's oculus (and its glow), small: its pupil to +x, its middle at offset."""
    lo, glow = ION_LEVELS[level]
    s = 100 * OCULUS_R / ION_R   # (its FBX comes in at a hundredth: written in centimetres)
    objs = import_fbx(os.path.join(ION, f"IonCannon_Oculus{'' if lo == 0 else f'_LOD{lo}'}.fbx"), s)
    if glow is not None:
        objs += import_fbx(os.path.join(ION, f"IonCannon_OculusGlow{'' if glow == 0 else f'_LOD{glow}'}.fbx"), s)
    turn = Matrix.Translation(offset) @ Matrix.Rotation(math.radians(-90), 4, "Z")   # (its pupil, Blender +y, to +x)
    for o in objs:
        o.data.transform(turn)
    return objs


def oculus(level, count):
    clear()
    return oculus_parts(level)


def item(level, count):
    """The drill dropped: its body, barrel and oculus together (as held, the barrel and oculus still)."""
    clear()
    objs = body_level(level)
    if level == count - 1:   # (its outline: the body's own)
        return objs
    x = HEAD[0]
    far = 0 if level == 0 else 2   # (a dropped drill is seen close up only at its first level: past it, the barrel's outline)
    objs += barrel_parts(far, 3, x, AXIS)
    objs += oculus_parts(far, Vector((x + OCULUS_AT, AXIS[0], AXIS[1])))
    return objs


# the Mod SDK's triangle limits by model size (ModelLimitsChecker, decompiled)
ROWS = [(0.25, [4000, 700, 32]), (0.5, [12000, 2000, 400, 32]), (2.5, [24000, 7000, 3000, 400, 32]), (5.0, [40000, 14000, 6000, 800, 32])]
STEPS = [(6 * s * s, v) for s, v in ROWS]


def sdk_plan(lo, hi, lod0):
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


report, plans, mats, tris, unlocks = {}, {}, {}, {}, {}


def material_limits(size, count):
    """The SDK's materials a level (ModelLimitsChecker.GetMaxMaterialCount: by the largest side; the last level one)."""
    big = max(size)
    row = [18, 18, 12, 7] if big > 2 else [8, 8, 6, 4] if big >= 0.5 else [4, 3]
    return [1 if i == count - 1 else row[min(i, len(row) - 1)] for i in range(count)]


def forge_model(key, fname, build, levels_made, levels=None):
    """levels: make this many levels, not the SDK's (its LOD count unlocked)."""
    objs = build(0, 4)
    lo, hi = bounds(objs)
    count, limits, surface = sdk_plan(lo, hi, triangles_of(objs))
    if count not in levels_made:
        raise SystemExit(f"forge: the SDK would want {count} levels of {fname}, not the {levels_made} this forge makes")
    planned = count
    count = levels or count
    limits = (limits + [limits[-1]] * count)[:count]
    objs = build(0, count)
    levels_t, levels_m = [triangles_of(objs)], {"0": materials_of(objs)}
    export_fbx(os.path.join(OUT, fname + ".fbx"))
    for lod in range(1, count):
        objs = build(lod, count)
        t, m = triangles_of(objs), materials_of(objs)
        export_fbx(os.path.join(OUT, f"{fname}_LOD{lod}.fbx"))
        if t > limits[lod]:
            raise SystemExit(f"forge: {fname} level {lod} has {t} triangles, over the SDK's {limits[lod]}")
        levels_t.append(t)
        levels_m[str(lod)] = m
    for stale in range(count, 6):
        p = os.path.join(OUT, f"{fname}_LOD{stale}.fbx")
        for gone in (p, p + ".meta"):   # (a level it no longer makes, and its meta)
            if os.path.exists(gone):
                os.remove(gone)
    plans[key] = {"count": count, "limits": limits, "surface": round(surface, 4), "size": [round(v, 4) for v in (hi - lo)]}
    tris[key] = levels_t
    mats[key] = levels_m
    most = material_limits(hi - lo, count)
    unlocks[key] = sorted(({"LOD0"} if levels_t[0] > limits[0] else set())
                          | ({"Material"} if len(levels_m["0"]) > most[0] else set())
                          | ({"HigherLODMaterial"} if any(len(levels_m[str(i)]) > most[i] for i in range(1, count)) else set())
                          | ({"LODCount"} if count != planned else set()))
    report[key] = f"{fname}: {levels_t} triangles (the SDK's limits {limits}, first {'unlocked' if levels_t[0] > limits[0] else 'kept'}), materials {levels_m}"
    return lo, hi


# the game's decal pieces (read before anything is built: ftdecal.load starts from empty scenes)
sys.path.insert(0, os.path.dirname(HERE))
import ftdecal  # noqa: E402
DECAL_LIB = ftdecal.load(SDK)
# the emitter pods' fronts (Blender y, z of each: the Mk4's LaserUp/Bottom/Left/Right parts' middles)
clear()
pod_fronts = {}
for o in import_fbx(game_file(DRILL, "HandDrillMK4.fbx")):
    for part in ("LaserUp", "LaserBottom", "LaserLeft", "LaserRight"):
        if o.name.startswith("HandDrill_" + part + ".") or o.name == "HandDrill_" + part:
            vs = [v.co for v in o.data.vertices if v.co.x > POD_TIPS - 0.004]
            if vs:
                pod_fronts[part] = (sum(v.y for v in vs) / len(vs), sum(v.z for v in vs) / len(vs))
if len(pod_fronts) != 4:
    raise SystemExit(f"forge: the Mk4's emitter pods aren't as they were (found {sorted(pod_fronts)})")

forge_model("body", STEM + "_Body", body, (3, 4))
forge_model("barrel", STEM + "_Barrel", barrel, (3,))
forge_model("oculus", STEM + "_Oculus", oculus, (3,), levels=2)
forge_model("item", STEM + "_Item", item, (3, 4))


# --------------------------------------------------------------------------------------------------------- collision
def write_gltf(path, shapes):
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
        "asset": {"generator": "L.A.S.E.R forge_laser_drill.py", "version": "2.0"},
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


def outline_of(objs, extra=()):
    return [tuple(o.matrix_world @ v.co) for o in objs for v in o.data.vertices] + list(extra)


ends = [at(x, BREECH[2], 360 * i / 8) for i in range(8) for x in (REAR, CUP[1])]
for key, build, extra in (("body", body, ()), ("barrel", barrel, ()), ("oculus", oculus, ()),
                          ("item", item, [(HEAD[0] + p[0], AXIS[0] + p[1], AXIS[1] + p[2]) for p in ends])):
    pts, tri = hull(outline_of(build(plans[key]["count"] - 1, plans[key]["count"]), extra))
    write_gltf(os.path.join(OUT, f"{STEM}_{key.title()}_collision.gltf"), [("Outline", pts, tri)])


# ---------------------------------------------------------------------------------------------- where the beam leaves
beam_dir = Vector((1, 0, 0))                                      # straight out along the barrel
q = Vector((0, 0, -1)).rotation_difference(beam_dir)              # the dummy's turn: its -Z along the beam
tip = Vector((HEAD[0] + OCULUS_AT + OCULUS_R - BEAM_BACK, HEAD[1], HEAD[2]))


# --------------------------------------------------------------------------------------------- the icon (and preview)
def look_materials():
    tex = bpy.data.images.load(game_file(DRILL_TEXTURE[:-1], DRILL_TEXTURE[-1]))
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()   # (an imported material's own nodes point at texture files that aren't there: magenta)
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(b.outputs["BSDF"], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        col = COLOURS.get(m.name, (0.5, 0.5, 0.5, 1))
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = {CHROME: 1.0, DARK: 0.3, METAL: 0.9}.get(m.name, 0.6)
        b.inputs["Roughness"].default_value = {CHROME: 0.12, DARK: 0.5, METAL: 0.3}.get(m.name, 0.45)
        if m.name.startswith("HandDrill"):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = tex
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if m.name in DECAL_TEXTURES:   # (the game's decal atlas: its picture, its shape from its alpha mask)
            albedo, mask = (os.path.join(VANILLA, *DECAL_TEXTURES[m.name][:-1], name) for name in DECAL_TEXTURES[m.name][-1])
            for path, socket in ((albedo, "Base Color"), (mask, "Alpha")):
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = bpy.data.images.load(path, check_existing=True)
                if socket == "Alpha":
                    t.image.colorspace_settings.name = "Non-Color"
                nt.links.new(t.outputs["Color"], b.inputs[socket])
            b.inputs["Metallic"].default_value = 0.3
        if m.name == GLOW:
            b.inputs["Emission Color"].default_value = col
            b.inputs["Emission Strength"].default_value = 6.0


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


item(0, plans["item"]["count"])
for o in meshes():   # (standing as held: Blender's z up)
    o.matrix_world = Matrix.Rotation(math.radians(90), 4, "X") @ o.matrix_world
look_materials()
centre = Vector((0.55, 0.0, 0.02))
render(os.path.join(OUT, STEM + "_800.png"), 800, (0.45, -1.6, 0.35), centre, 1.45)
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    for name, frm, tgt, ortho in (("side", (0, -2, 0), centre, 1.4), ("muzzle", (0.8, -0.9, 0.35), Vector((1.05, 0, 0.0)), 0.36),
                                  ("front", (2, 0.0001, 0), Vector((1.0, 0, 0.0)), 0.4), ("breech", (0.45, -0.8, 0.45), Vector((0.80, 0, 0.0)), 0.26), ("top", (0, -0.001, 2), centre, 1.4)):
        render(os.path.join(PREVIEW, f"drill_{name}.png"), 900, frm, tgt, ortho, transparent=False)

layout = {
    "head": list(HEAD),                                            # game model space: where the barrel turns (the Mk4's head)
    "oculus": [round(HEAD[0] + OCULUS_AT, 4), HEAD[1], HEAD[2]],    # and the oculus
    "effects": {"position": [round(v, 5) for v in tip], "orientation": [round(q.x, 6), round(q.y, 6), round(q.z, 6), round(q.w, 6)]},
    "beam_dir": [round(v, 5) for v in beam_dir],
    "spin": list(SPIN), "oculus_spin": list(OCULUS_SPIN),
    "materials": mats, "triangles": tris, "plans": plans, "unlocks": unlocks,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
for line in report.values():
    print("forge:", line)
print(f"forged laser drill: beam from {layout['effects']['position']} along {layout['beam_dir']} (dummy turn {layout['effects']['orientation']}) -> {OUT}")
