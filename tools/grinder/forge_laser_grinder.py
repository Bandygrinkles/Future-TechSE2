# Forges the Mk5 L.A.S.E.R Grinder (sdkmod/LASER/Assets/LaserGrinder): the game's Mk4 hand grinder (CharacterTools/HandGrinders:
# its body's meshes, UVs and materials from the Mod SDK's copy of the game's content), so the game's hands and grinding
# animations fit it, with a turning barrel and the Plasma Cannon's oculus where its blade and guard were.
#
#   blender --background --factory-startup --python tools/grinder/forge_laser_grinder.py -- <out folder> [--sdk <Mod SDK>] [--preview <folder>]
#
# v2 (the user: "lets try giving it the 15m reach like the drill, as well as a rotating barrel with a bit more fine
# details; also a glowing plasma turret oculus that spins sideways like the grinder wheel"):
# - Body: the Mk4's, without its tier mark, its blade guard and hub arm (the loose parts ahead of CUT_FROM reaching past
#   CUT_REACH); a mount ring with a glowing inner ring and screws over the front blocks; a rail under the barrel to a chrome
#   socket holding the oculus's axle; hazard stripes along the rail.
# - Barrel (turns about its length while the grinder works): a drive shaft into the body, a knurled chrome collar, an
#   eight-sided bevelled breech wearing the game's decals, a chamfer, a glowing ring between dark rings, a chrome core with
#   glowing channels, six rods, three coil packs (a glowing wire wound six times round, dark end rings), cooling fins, two
#   clamp bands with bolt heads, a chrome muzzle cup with a glowing halo and chevrons.
# - Oculus (ahead of the cup; it turns about its own axle, which stands upright, as the Mk4's blade turned): the Plasma Cannon's,
# small, its pupil up, its axle down in the rail's socket; (the user: "can we redo it a bit so the pattern can
#   flow across the entire orb for the grinder") its Flower of Life all round the orb (tools/ftglobeflower.py), every petal lit.
# - Item: the three together (the grinder dropped), and the icon.
# - Where the laser leaves: the beam (the grinder's effects) and the grinder's own reach (a ray from the same dummy: what it
#   grinds is what the beam meets) start at the oculus's front, along the dummy's -Z: straight out along the barrel
# (the grinder's own clips point the barrel where the view looks: tools/handhold).
# Coordinates: Blender, metres, as the game's FBX come in: x the grinder's front, y = -(game z), z up (game y); FBX written
# with the axes the game reads (model space (x, z, -y)). Writes LaserGrinder_Body/_Barrel/_Oculus/_Item(.fbx, _LODn,
# _collision.gltf), LaserGrinder_800.png, tools/grinder/layout.json.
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
sys.path.insert(0, os.path.dirname(HERE))
import ftdecal  # noqa: E402
import ftglobeflower  # noqa: E402  (the Plasma Cannon's oculus, its pattern all round it)
VANILLA = os.path.join(SDK, "GameData", "Vanilla", "Assets")
GRINDER = ("CharacterTools", "HandGrinders", "Shared", "Models", "GrinderMK4")
GRINDER_TEXTURE = ("CharacterTools", "HandGrinders", "Shared", "Materials", "Grinder_albedo.png")
STEM = "LaserGrinder"
GLOW, DARK, CHROME, METAL = "EmissiveWhite", "PaintedMetalDarker", "Chrome", "BrushedMetal"   # (EmissiveWhite: the grinder's glow)
GLOW_UV = (0.42, 0.5)          # a glowing part's place in the glow's picture (tools/ftglow.py): full strength
TIER_MARK = "AtlasDecal_TierIcons"   # its body's "IV": not on a Mk5
CUT_FROM, CUT_REACH = 0.38, 0.45     # the body's loose parts starting this far ahead and reaching past CUT_REACH go (its guard,
#                                      the blade's hub arm and lower hub); the far levels: every face all ahead of CUT_FACES
CUT_FACES = 0.47
BLADE = (0.50296295, 0.0210135, 0.002741027)   # game model space: where the Mk4's blade turned (its child, which the barrel
#                                                becomes: the barrel turns about its line, along x)
AXIS = (-BLADE[2], BLADE[1])   # Blender (y, z) of the barrel's line
BARREL_AT = BLADE[0]           # x of the barrel's own x 0 (where it turns)
REF = 0.36                     # the barrel's parts below are laid out from here (its shaft runs back into the body from it)

# the barrel (its own space: x along it, its line through the origin; round it)
SHAFT = (0.0, 0.050, 0.026)    # dark drive shaft: from, to, radius (between the front blocks, 3.5 cm either side)
REAR = (0.046, 0.064, 0.057, 24)   # chrome collar: from, to, radius, its knurl's ridges
BREECH = (0.064, 0.150, 0.058, 0.0025)   # eight flats: from, to, radius round its corners, its edges' bevel
CHAMFER = (0.150, 0.164, 0.044)
GLOW_RING = (0.170, 0.0425, 0.0034)      # x, radius, tube (dark rings either side)
CORE = (0.164, 0.338, 0.020)   # chrome
CHANNELS = (0.172, 0.332, 0.0040, 4)     # glowing strips along the core: from, to, width, how many
RODS = (0.164, 0.338, 0.037, 6, 0.0042)  # from, to, at, how many, radius
PACKS = ((0.184, 0.220), (0.236, 0.272), (0.288, 0.324))   # coil packs: a glowing wire wound round, a dark ring at each end
WIND = (0.0305, 0.0032, 6)     # its winding's radius (to the wire's middle), the wire's radius, its turns
PACK_RING = (0.0035, 0.0415)   # the packs' end rings: width, radius
CLAMPS = (((0.226, 0.232), (0.278, 0.284)), 0.0455, 6)   # dark clamp bands between the packs: (from, to) each, radius, bolts
FINS = (0.0012, 0.022, 0.0425, (0.177, 0.180, 0.332, 0.335))   # cooling fins: thickness, inner and outer radius, where
CUP = (0.338, 0.374, 0.050, 0.0435, 0.346)   # chrome muzzle cup: from, to, outside, bore, its floor (dark)
HALO = (0.3715, 0.0448, 0.0016)          # glowing ring inside the cup's lip: x, radius, tube
SPIN = (360, 720, 360)         # degrees a second: the barrel's speed while it works, its speed-up, its slow-down
# the oculus (its own space: its middle at the origin, its axle up (Blender z, game +y))
OCULUS_SCALE = 0.40            # the Plasma Cannon's oculus at this size (its orb 4.35 cm round)
OCULUS_R = ftglobeflower.R * OCULUS_SCALE
OCULUS_GAP = 0.006             # from the cup's lip to the orb
OCULUS_X = REF + CUP[1] + OCULUS_GAP + OCULUS_R   # (its middle, on the barrel's line)
OCULUS_SPIN = (540, 1080, 540) # its speed while it works, about its upright axle (the Mk4's blade turned about game y)
AXLE_END = ftglobeflower.AXLE[1] * OCULUS_SCALE   # (its axle's stub, below it)
# the body's own new parts (Blender, the body's space)
MOUNT = (0.396, 0.424, 0.0635, 0.0592)  # mount ring over the front blocks: from, to, outside, inside (under the top visor)
MOUNT_GLOW = (0.4245, 0.0613, 0.0019)    # glowing ring on its front face: x, radius, tube
RAIL = (0.396, AXIS[1] - 0.071, 0.014, 0.010)   # rail under the barrel: from, its middle's height, width, height (to the socket)
SOCKET = (0.0105, 0.016)                 # the oculus's socket: radius, height (up to the axle's stub)
BEAM_BACK = 0.006              # the beam starts this far inside the orb's front
# the game's decals (tools/ftdecal.py): on the breech's flats (flat k faces 45 k degrees round from the top: piece, flat, x,
# scale, its print's right along the barrel (else across), at the second level too)
BREECH_MID = (BREECH[0] + BREECH[1]) / 2
DECALS = [("label_hv_hazard", 0, BREECH_MID, 0.36, True, True), ("slot_dark", 1, BREECH_MID, 0.5, False, True),
          ("vent_dots", 2, BREECH_MID, 0.3, True, True), ("slot_dark", 3, BREECH_MID, 0.5, False, True),
          ("label_serial", 4, BREECH_MID, 0.44, True, True), ("slot_dark", 5, BREECH_MID, 0.5, False, True),
          ("strip_marked", 6, BREECH_MID, 0.24, True, True), ("slot_dark", 7, BREECH_MID, 0.5, False, True)]
DECALS += [("screw", k, BREECH_MID + s * 0.033, 0.16, True, False) for k in range(8) for s in (-1, 1)]
CUP_DECALS = [("chevrons", a, (CUP[0] + CUP[1]) / 2 - 0.002, 0.36) for a in (45, 135, 225, 315)]
MOUNT_SCREWS = [("screw", 30 + 60 * k, 0.11) for k in range(6)]
DECAL_TEXTURES = {   # (the icon's and previews' look of the game's decal atlases: their folder, then albedo and alpha mask)
    "AtlasDecal_Parts02": ("BlockMaterials", "Decals", "Atlases", "Stickers", "AtlasDecal_Parts02",
                           ("AtlasDecal_Parts02_albedo.png", "AtlasDecal_Parts02_alphamask.png")),
    "AtlasDecal_Stickers01": ("BlockMaterials", "Decals", "Atlases", "Stickers", "AtlasSticker01", "Merged",
                              ("AtlasDecal_Stickers01_albedo.png", "AtlasDecal_Stickers01_alphamask.png")),
    "AtlasDecal_Stickers02": ("BlockMaterials", "Decals", "Atlases", "Stickers", "AtlasSticker02",
                              ("Atlas_Sticker02_albedo.png", "Atlas_Sticker02_alphamask.png"))}
COLOURS = {"Grinder": (0.5, 0.5, 0.5, 1), DARK: (0.09, 0.09, 0.10, 1), CHROME: (0.85, 0.86, 0.88, 1), METAL: (0.6, 0.6, 0.62, 1),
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


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def export_fbx(path):
    """The scene's meshes joined (one mesh part a material: the SDK counts parts) and written."""
    objs = meshes()
    if len(objs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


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


def cut_front(o, level):
    """The body's guard, hub arm and lower hub gone: its loose parts starting past CUT_FROM and reaching past CUT_REACH (its
    simpler levels: every face all past CUT_FACES as well)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    seen, gone = set(), set()
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, isl = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        xs = [v.co.x for g in isl for v in g.verts]
        if min(xs) >= CUT_FROM and max(xs) >= CUT_REACH:
            gone.update(isl)
    if level > 0:
        gone.update(f for f in bm.faces if all(v.co.x > CUT_FACES for v in f.verts))
    bmesh.ops.delete(bm, geom=list(gone), context="FACES")
    bm.to_mesh(o.data)
    bm.free()


def body_level(level):
    """The Mk4's body at a level, without its tier mark and its front (its last level as it is: the game's far outline)."""
    objs = import_fbx(game_file(GRINDER, "GrinderMK4" + ("" if level == 0 else f"_LOD{level}") + ".fbx"))
    for o in list(objs):
        if any(s.material and s.material.name == TIER_MARK for s in o.material_slots):
            if len(o.material_slots) > 1:
                raise SystemExit("forge: the Mk4's tier mark shares a mesh with other parts now: look at it")
            objs.remove(o)
            bpy.data.objects.remove(o)
            continue
        if level < 3:
            cut_front(o, level)
        if not len(o.data.polygons):
            objs.remove(o)
            bpy.data.objects.remove(o)
    if not objs:
        raise SystemExit(f"forge: nothing left of the Mk4 grinder's level {level}")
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
    if material == GLOW:   # (all of it in the glow picture's full part)
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            for lp in f.loops:
                lp[uv].uv = GLOW_UV
    else:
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
    """A point r from the line along x through centre (y, z) at angle ang (degrees, from up toward +y... round x)."""
    a = math.radians(ang)
    return (x, centre[0] + r * math.sin(a), centre[1] + r * math.cos(a))


def ring_x(x, r, n, ang0=0.0, centre=(0.0, 0.0)):
    return [at(x, r, ang0 + 360 * i / n, centre) for i in range(n)]


def cylinder(x0, x1, r, n, centre=(0.0, 0.0), caps=True, ang0=0.0):
    return loft([ring_x(x, r, n, ang0, centre) for x in (x0, x1)], caps)


def lathe_x(profile, n, closed=False, caps=False, centre=(0.0, 0.0)):
    """A profile [(x, r), ...] turned round the line along x."""
    return loft([ring_x(x, r, n, 0.0, centre) for x, r in profile], caps=caps, closed=closed)


def annulus(x0, x1, outer, inner, n, centre=(0.0, 0.0)):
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


def helix(x0, x1, r, wire, turns, per_turn, sides, phase=0.0):
    """A wire wound round the line along x: from x0 to x1, its middle r out, turns times round."""
    n = max(2, int(turns * per_turn))
    pts, ts = [], []
    for i in range(n + 1):
        t = i / n
        a = phase + math.tau * turns * t
        pts.append(Vector((x0 + (x1 - x0) * t, r * math.sin(a), r * math.cos(a))))
    stations = []
    for i, p in enumerate(pts):
        tan = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        out = Vector((0, p.y, p.z)).normalized()
        side = tan.cross(out).normalized()
        out = side.cross(tan).normalized()
        stations.append([tuple(p + wire * (math.cos(math.tau * k / sides) * out + math.sin(math.tau * k / sides) * side)) for k in range(sides)])
    return loft(stations, caps=True)


def octagon(x, r, bevel, inset=0.0):
    """The breech's outline at x: an octagon r round its corners (flat k facing 45 k degrees round from the top), each corner
    cut back bevel along its two flats; inset: all of it that much smaller (its ends' chamfers)."""
    pts = []
    apothem = r * math.cos(math.radians(22.5)) - inset
    half = apothem * math.tan(math.radians(22.5))
    for k in range(8):
        n = math.radians(45 * k)
        normal, tangent = Vector((0, math.sin(n), math.cos(n))), Vector((0, math.cos(n), -math.sin(n)))
        centre = Vector((x, 0, 0)) + normal * apothem
        if bevel > 0:
            pts += [tuple(centre - tangent * (half - bevel)), tuple(centre + tangent * (half - bevel))]
        else:
            pts.append(tuple(centre - tangent * half))
    return pts


def rod(x0, x1, r, ang, radius, sides):
    """A rounded rod along x, r from the line at angle ang, its ends chamfered."""
    a = math.radians(ang)
    c = Vector((0, r * math.sin(a), r * math.cos(a)))
    out, side = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))

    def ring(x, rr):
        return [tuple(Vector((x, 0, 0)) + c + rr * (math.cos(math.tau * i / sides) * out + math.sin(math.tau * i / sides) * side)) for i in range(sides)]
    ch = radius * 0.4
    return loft([ring(x0, radius - ch), ring(x0 + ch, radius), ring(x1 - ch, radius), ring(x1, radius - ch)])


def bolt(x, r, ang, size, height):
    """A hex bolt head standing out of a round surface r from the line, at angle ang."""
    a = math.radians(ang)
    out, side = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))
    base = Vector((x, 0, 0)) + out * (r - 0.0004)

    def ring(h, s):
        return [tuple(base + out * h + s * (math.cos(math.tau * i / 6) * Vector((1, 0, 0)) + math.sin(math.tau * i / 6) * side)) for i in range(6)]
    return loft([ring(0, size), ring(height, size), ring(height + 0.0006, size * 0.75)])


def strip(x0, x1, r, ang, width, depth):
    """A flat strip along x on a round surface (a glowing channel)."""
    a = math.radians(ang)
    out, side = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))
    corners = [r * out + side * (s * width / 2) + out * (t * depth / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return loft([[tuple(Vector((x, 0, 0)) + p) for p in corners] for x in (x0, x1)])


def knurled(x0, x1, r, ridges, depth=0.0016):
    """A ring with ridges round it (a knurled collar), its edges chamfered."""
    n = ridges * 2
    out = [(r if i % 2 == 0 else r - depth) for i in range(n)]

    def ring(x, s=0.0):
        return [at(x, out[i] - s, 360 * i / n) for i in range(n)]
    ch = 0.0015
    return loft([ring(x0, ch), ring(x0 + ch), ring(x1 - ch), ring(x1, ch)])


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
        normal = Vector((0, math.sin(n), math.cos(n)))
        right = Vector((1, 0, 0)) if along else Vector((0, math.cos(n), -math.sin(n)))
        out.append(make_decal(f"Decal{i}", ftdecal.lay(piece, Vector((x, 0, 0)) + normal * apothem, normal, right, scale), piece["mat"]))
    if level == 0:
        for i, (key, ang, x, scale) in enumerate(CUP_DECALS):
            piece = ftdecal.get(DECAL_LIB, key)
            n = math.radians(ang)
            normal = Vector((0, math.sin(n), math.cos(n)))
            out.append(make_decal(f"CupDecal{i}", ftdecal.lay(piece, Vector((x, 0, 0)) + normal * CUP[2], normal, Vector((1, 0, 0)), scale,
                                                              lift=0.0009), piece["mat"]))
    return out


def barrel_parts(level, count, place=None):
    """The barrel at a level of count (its own space, or put where it turns on the body: the dropped grinder's)."""
    if level == count - 1:   # (its outline: a dark eight-sided prism)
        objs = [make("Barrel", loft([octagon(x, BREECH[2] - 0.004, 0.0) for x in (REAR[0], CUP[1])]), DARK)]
    else:
        fine = level == 0
        n = 48 if fine else 10
        objs = [make("Shaft", cylinder(SHAFT[0], SHAFT[1], SHAFT[2], 16), DARK)] if fine else []   # (inside the body: near only)
        objs.append(make("Rear", knurled(REAR[0], REAR[1], REAR[2], REAR[3]) if fine else cylinder(REAR[0], REAR[1], REAR[2], n), CHROME, fine))
        bx0, bx1, br, bev = BREECH
        if fine:   # (bevelled edges, chamfered ends)
            stations = [octagon(bx0, br, bev, 0.002), octagon(bx0 + 0.002, br, bev), octagon(bx1 - 0.002, br, bev), octagon(bx1, br, bev, 0.002)]
        else:
            stations = [octagon(bx0, br, 0.0), octagon(bx1, br, 0.0)]
        objs.append(make("Breech", loft(stations), DARK))
        cx0, cx1, cr = CHAMFER
        k = len(stations[-1])
        objs.append(make("Chamfer", loft([stations[-1], ring_x(cx1, cr, k, -180 / k + 90 if fine else -22.5 + 90)], caps=False), DARK, fine))
        gx, gr, gt = GLOW_RING
        if fine:
            objs.append(make("GlowRing", torus_x(gx, gr, gt, 48, 8), GLOW, True))
            objs += [make(f"GlowRingSide{s}", annulus(gx + s * 0.0055 - 0.0015, gx + s * 0.0055 + 0.0015, gr + 0.0022, CORE[2], n), DARK)
                     for s in (-1, 1)]
        else:
            objs.append(make("GlowRing", cylinder(gx - gt, gx + gt, gr + gt, n), GLOW))
        objs.append(make("Core", cylinder(CORE[0], CORE[1], CORE[2], 24 if fine else 6), CHROME, True))
        r0, r1, r_at, nr, radius = RODS
        objs += [make(f"Rod{i}", rod(r0, r1, r_at, 360 * i / nr + 30, radius, 8) if fine else strip(r0, r1, r_at, 360 * i / nr + 30, 2 * radius, 2 * radius),
                      METAL if fine else DARK, fine) for i in range(nr)]
        if fine:
            c0, c1, cw, nc = CHANNELS
            objs += [make(f"Channel{i}", strip(c0, c1, CORE[2] + 0.0003, 360 * i / nc, cw, 0.0006), GLOW) for i in range(nc)]
        wr, ww, turns = WIND
        pw, pr = PACK_RING
        for i, (p0, p1) in enumerate(PACKS):
            if fine:
                objs.append(make(f"Winding{i}", helix(p0 + pw, p1 - pw, wr, ww, turns, 20, 6, phase=i * 1.3), GLOW, True))
                objs += [make(f"PackRing{i}{s}", annulus(x - pw / 2, x + pw / 2, pr, CORE[2], n), DARK) for s, x in ((0, p0 + pw / 2), (1, p1 - pw / 2))]
            else:
                objs.append(make(f"Winding{i}", cylinder(p0 + pw, p1 - pw, wr + ww, n), GLOW))
        spans, clr, nb = CLAMPS
        for i, (a0, a1) in enumerate(spans):
            objs.append(make(f"Clamp{i}", annulus(a0, a1, clr, CORE[2], n) if fine else cylinder(a0, a1, clr, n), DARK))
            if fine:
                objs += [make(f"Bolt{i}{j}", bolt((a0 + a1) / 2, clr, 360 * j / nb + 15, 0.0024, 0.0016), CHROME) for j in range(nb)]
        if fine:
            ft, fi, fo, xs = FINS
            objs += [make(f"Fin{i}", annulus(x - ft / 2, x + ft / 2, fo, fi, 40), DARK) for i, x in enumerate(xs)]
        ux0, ux1, outer, bore, floor = CUP
        if fine:
            objs.append(make("Cup", lathe_x([(ux0, CORE[2]), (ux0, outer - 0.006), (ux0 + 0.006, outer), (ux1 - 0.002, outer), (ux1, outer - 0.002),
                                             (ux1, bore), (floor, bore)], n, closed=False), CHROME, True))
        else:
            objs.append(make("Cup", lathe_x([(ux0, outer), (ux1, outer), (ux1, bore), (floor, bore)], n, closed=False), CHROME, True))
        objs.append(make("CupFloor", lathe_x([(floor, bore + 0.0005), (floor, 0.0)], n), DARK))
        hx, hr, ht = HALO
        objs.append(make("Halo", torus_x(hx, hr, ht, n, 6) if fine else cylinder(hx - ht, hx + ht, hr - ht, n), GLOW, fine))
        objs += barrel_decals(level)
    for o in objs:   # (laid out from REF: its own x 0 is where it turns)
        o.data.transform(Matrix.Translation((REF - BARREL_AT, 0, 0)))
    if place is not None:
        for o in objs:
            o.data.transform(Matrix.Translation(place))
    return objs


def oculus_parts(level, place=None):
    """The Plasma Cannon's oculus (and its glow) at one of its levels, small, its axle up (its pupil on top), its middle at
    the origin or at place."""
    objs = []
    turn = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Scale(OCULUS_SCALE, 4)   # (its axle, its own +y, up)
    if place is not None:
        turn = Matrix.Translation(place) @ turn
    for name, material, me in ftglobeflower.meshes(level, (0.0, 0.0, 0.0), GLOW):
        me.transform(turn)
        me.materials.append(mat(material))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs


def mount_parts(level):
    """The body's own new parts: the mount ring, the rail and the oculus's socket (and the rail's stripes, the ring's
    screws)."""
    fine = level == 0
    n = 48 if fine else (12 if level == 1 else 4)
    y, z = AXIS
    x0, x1, outer, inner = MOUNT
    objs = [make("Mount", annulus(x0, x1, outer, inner, n, AXIS), DARK)]
    rx0, rz, rw, rh = RAIL
    ox = OCULUS_X
    if level < 2:
        gx, gr, gt = MOUNT_GLOW
        objs.append(make("MountGlow", torus_x(gx, gr, gt, 48, 6, AXIS) if fine else annulus(gx - gt, gx + gt, gr + gt, gr - gt, n, AXIS), GLOW, fine))
    # the rail: from the ring's bottom forward under the barrel to the socket (its top edges bevelled near)
    b = 0.0015 if fine else 0.0

    def section(x):
        return [(x, y - rw / 2, rz - rh / 2), (x, y + rw / 2, rz - rh / 2), (x, y + rw / 2, rz + rh / 2 - b), (x, y + rw / 2 - b, rz + rh / 2),
                (x, y - rw / 2 + b, rz + rh / 2), (x, y - rw / 2, rz + rh / 2 - b)] if fine else \
               [(x, y - rw / 2, rz - rh / 2), (x, y + rw / 2, rz - rh / 2), (x, y + rw / 2, rz + rh / 2), (x, y - rw / 2, rz + rh / 2)]
    objs.append(make("Rail", loft([section(rx0), section(ox + SOCKET[0] + 0.004)]), DARK))
    if level >= 2:   # (far off: the ring and the rail)
        return objs
    # the socket: a chrome cup on the rail's end up to the axle's stub
    sr, sh = SOCKET
    top = z - AXLE_END + 0.004
    bottom = rz + rh / 2 - 0.001
    sb = bmesh.new()
    rings = []
    for zz, rr in ((bottom, sr), (top - 0.002, sr), (top, sr - 0.002), (top, sr * 0.65)):
        rings.append([sb.verts.new((ox + rr * math.cos(math.tau * i / (24 if fine else 8)), y + rr * math.sin(math.tau * i / (24 if fine else 8)), zz))
                      for i in range(24 if fine else 8)])
    for a_, b_ in zip(rings, rings[1:]):
        k = len(a_)
        for i in range(k):
            sb.faces.new((a_[i], a_[(i + 1) % k], b_[(i + 1) % k], b_[i]))
    sb.faces.new(rings[0][::-1])
    sb.faces.new(rings[-1])
    objs.append(make("Socket", sb, CHROME, fine))
    if fine:   # (the game's decals: screws on the ring's face, stripes along the rail's sides)
        for i, (key, ang, scale) in enumerate(MOUNT_SCREWS):
            piece = ftdecal.get(DECAL_LIB, key)
            a = math.radians(ang)
            centre = Vector((x1, y + (outer + inner) / 2 * math.sin(a), z + (outer + inner) / 2 * math.cos(a)))
            objs.append(make_decal(f"MountScrew{i}", ftdecal.lay(piece, centre, Vector((1, 0, 0)), Vector((0, 1, 0)), scale), piece["mat"]))
        piece = ftdecal.get(DECAL_LIB, "hazard_stripes")
        for s in (-1, 1):
            centre = Vector(((rx0 + ox) / 2, y + s * rw / 2, rz))
            objs.append(make_decal(f"RailStripes{s}", ftdecal.lay(piece, centre, Vector((0, s, 0)), Vector((1, 0, 0)), 0.42), piece["mat"]))
    return objs


def body(level, count):
    clear()
    objs = body_level(level)
    if level < count - 1:
        objs += mount_parts(level)
    return objs


def barrel(level, count):
    clear()
    return barrel_parts(level, count)


# (the oculus's levels, ftglobeflower's: its first, the petals flat on a ball (to 5 m: third person shows the pattern), a ball in
# an even glow)
OCULUS_LEVELS = (0, 1, 2, 4)


def oculus(level, count):
    clear()
    return oculus_parts(OCULUS_LEVELS[level])


BARREL_PLACE = Vector((BARREL_AT, AXIS[0], AXIS[1]))
OCULUS_PLACE = Vector((OCULUS_X, AXIS[0], AXIS[1]))


def item(level, count):
    """The grinder dropped: its body, barrel and oculus together (still)."""
    clear()
    objs = body_level(level)
    if level == count - 1:   # (its outline: the body's own)
        return objs
    if level < 2:
        objs += mount_parts(level)
    objs += barrel_parts(0 if level == 0 else 2, 3, BARREL_PLACE)
    objs += oculus_parts(2 if level == 0 else 4, OCULUS_PLACE)   # (dropped: its petals flat, near)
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


def forge_model(key, fname, build, levels_made, levels=None, unlock_all=False):
    """levels: make this many levels, not the SDK's (its LOD count unlocked); unlock_all: every level's limits unlocked (the
    oculus: the Plasma Cannon's own levels)."""
    objs = build(0, 4)
    lo, hi = bounds(objs)
    count, limits, surface = sdk_plan(lo, hi, triangles_of(objs))
    if count not in levels_made and not unlock_all:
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
        if t > limits[lod] and not unlock_all:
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
                          | ({"LODCount"} if count != planned else set())
                          | ({"All", "LOD0", "LODCount", "Material", "HigherLODMaterial"} if unlock_all else set()))
    report[key] = f"{fname}: {levels_t} triangles (the SDK's limits {limits}, first {'unlocked' if levels_t[0] > limits[0] else 'kept'}), materials {levels_m}"
    return lo, hi


# the game's decal pieces (read before anything is built: ftdecal.load starts from empty scenes)
DECAL_LIB = ftdecal.load(SDK)

forge_model("body", STEM + "_Body", body, (3, 4))
forge_model("barrel", STEM + "_Barrel", barrel, (3,))
forge_model("oculus", STEM + "_Oculus", oculus, (2, 3), levels=len(OCULUS_LEVELS), unlock_all=True)
forge_model("item", STEM + "_Item", item, (3, 4))
for stale in ("Disc",):   # (v1's lens disc: its files gone)
    for f in os.listdir(OUT):
        if f.startswith(f"{STEM}_{stale}"):
            os.remove(os.path.join(OUT, f))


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
        "asset": {"generator": "L.A.S.E.R forge_laser_grinder.py", "version": "2.0"},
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


for key, build in (("body", body), ("barrel", barrel), ("oculus", oculus), ("item", item)):
    objs = build(plans[key]["count"] - 1, plans[key]["count"])
    if key == "item":   # (the dropped grinder's outline: the body's last level and its barrel's and oculus's places)
        objs = objs + barrel_parts(2, 3, BARREL_PLACE) + oculus_parts(4, OCULUS_PLACE)
    pts, tri = hull([tuple(o.matrix_world @ v.co) for o in objs for v in o.data.vertices])
    write_gltf(os.path.join(OUT, f"{STEM}_{key.title()}_collision.gltf"), [("Outline", pts, tri)])


# ---------------------------------------------------------------------------------------------- where the beam leaves
centre_game = Vector((OCULUS_X, AXIS[1], -AXIS[0]))   # game model space: the oculus's middle
beam_dir = Vector((1, 0, 0))                          # straight out along the barrel
tip = centre_game + beam_dir * (OCULUS_R - BEAM_BACK)   # game model space: where the beam (and the grinder's reach) starts
q = Vector((0, 0, -1)).rotation_difference(beam_dir)     # the dummy's turn: its -Z along the beam


# --------------------------------------------------------------------------------------------- the icon (and preview)
def look_materials():
    tex = bpy.data.images.load(game_file(GRINDER_TEXTURE[:-1], GRINDER_TEXTURE[-1]))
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
        if m.name.startswith("Grinder"):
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
        if m.name == GLOW:   # (the glow's picture: full in its middle, a share of it to the sides, by u)
            import ftglow
            w_, h_, px = ftglow.picture(tuple(c for c in col[:3]))
            img = bpy.data.images.new("GlowPicture", w_, h_)
            img.pixels.foreach_set([c / 255.0 for p in px for c in p] if max(max(p) for p in px) > 1 else [c for p in px for c in p])
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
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
look_materials()
centre = Vector((0.40, 0.03, 0.0))
render(os.path.join(OUT, STEM + "_800.png"), 800, (0.6, -1.1, 0.7), centre, 0.98)
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    for name, frm, tgt, ortho in (("side", (0, -2, 0), centre, 0.95), ("top", (0, -0.001, 2), centre, 0.95),
                                  ("barrel", (0.35, -0.75, 0.45), Vector((0.57, 0, 0.02)), 0.42),
                                  ("oculus", (0.6, -0.55, 0.5), OCULUS_PLACE, 0.2), ("front", (2, 0.0001, 0.02), OCULUS_PLACE, 0.34),
                                  ("persp", (1.0, -1.2, 0.8), centre, 1.0), ("under", (0.4, -0.9, -0.6), Vector((0.6, 0, -0.02)), 0.5)):
        render(os.path.join(PREVIEW, f"grinder_{name}.png"), 900, frm, tgt, ortho, transparent=False)

layout = {
    "barrel": list(BLADE),                                          # game model space: where the barrel turns (the blade's child)
    "oculus": [round(OCULUS_X, 5), AXIS[1], -AXIS[0]],              # and the oculus (about game +y)
    "effects": {"position": [round(v, 5) for v in tip], "orientation": [round(q.x, 6), round(q.y, 6), round(q.z, 6), round(q.w, 6)]},
    "beam_dir": [round(v, 5) for v in beam_dir],
    "spin": list(SPIN), "oculus_spin": list(OCULUS_SPIN),
    "materials": mats, "triangles": tris, "plans": plans, "unlocks": unlocks,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
for line in report.values():
    print("forge:", line)
print(f"forged laser grinder: beam from {layout['effects']['position']} along {layout['beam_dir']} (dummy turn {layout['effects']['orientation']}) -> {OUT}")
