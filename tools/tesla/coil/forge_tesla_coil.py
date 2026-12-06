# Forges the Tesla Coil Turret, a small fixed turret block about 2.5 m tall (sdkmod/LASER/Assets/TeslaCoil),
#.
#
#   blender --background --factory-startup --python tools/tesla/coil/forge_tesla_coil.py -- <out folder> [--sdk <Mod SDK folder>]
#
# A Tesla coil that never turns: everything you see is the block's own model (the base). Underneath it is the game's
# 2.5 m Rocket Turret (make_tesla_coil.py), whose aim is a turning part (S1) and a tipping part (S2): here they are tiny
# hidden stand-ins in the middle of the orb, turning about its centre, so the game's targeting aims from the orb and its
# shots leave from just outside it (the "barrel", BARREL out from its centre the way it aims). Every mesh is on the game's
# own block materials (the slot names are the game's; make_tesla_coil.py assigns them):
#   - an octagonal plinth 1.5 m across with the game's small conveyor port (the 2.5 m Rocket Turret's, from the Mod SDK's
#     copy of the game's content) sunk into the middle of its underside, a dark trim with chrome bolts on it;
#   - a control cabinet on it, its corners dark, its control panel screen on its front in a dark bezel;
# - the coil on the cabinet: a chrome platform (since; dark, with the copper rings of the primary coil on
#     it, before); the secondary coil, a
#     dark core wound with GLOWING rings (closed loops, as the Plasma Cannon's barrel cables: EmissiveColorable, the light
#     blocks' glowing material), chrome collars at its ends; a chrome neck and the toroid of a Tesla coil's top, and the
#     CHROME orb on it (it glowed once, but the glow's dimpled texture looked like a golf ball on a ball). The block is a
#     light too (make_tesla_coil.py): its point light shines from the orb, and the windings take the colour and
#     brightness set on its control panel.
# Each model in as many detail levels as the Mod SDK asks for (ModelLimitsChecker: by its first level's triangles and its
# size), each the most detailed of the forge's own levels under that level's triangle limit; the last a plain outline in
# one material (the broken and damaged models' bare, in no piece).
#
# Writes:
#   TeslaCoil_Base*.fbx       the base, the block's own model -> TeslaCoil_Base_collision.gltf: the plinth, the cabinet,
#                             the coil and its neck, the orb (a ball: its points on its surface), the underside a mount face
#   TeslaCoil_S1*.fbx         the turning part's stand-in, in the orb (about the vertical through the block's middle)
#   TeslaCoil_S2*.fbx         the tipping part's stand-in, about the orb's centre (its own origin)
#   TeslaCoil_Fractured*.fbx  the whole coil in 4 pieces (Fracture_01 the plinth with the port, 02 the cabinet with the
#                             control panel and the primary, 03 the secondary coil, 04 the neck, toroid and orb) ->
#                             TeslaCoil_Fractured_collision.gltf (one box per piece). The game breaks the block along
#                             these pieces and builds it up through them
#   TeslaCoil_Deformed*.fbx   the same pieces, dented: the block damaged -> TeslaCoil_Deformed_collision.gltf
#   TeslaCoil_200.png         the build menu icon
#   tools/tesla/coil/layout.json   what make_tesla_coil.py needs (the orb, the barrel, dummies, cells, part and material
#                             names; not among the assets: the builder would read it)
# Coordinates: Blender Z up, +Y the block's front, metres; FBX written with the axes the game reads (block space is
# (x, z, -y)). The block origin is the middle of the base's underside, as the game's 2.5 m turret's.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ftforge  # noqa: E402  (the game's small access terminal, shared by the turrets' forges)
import ftdecal  # noqa: E402  (the game's own decals: its turrets' labels, embossed parts, grilles, latches)
import ftturret  # noqa: E402  (the turrets' shared stand: the Ion Cannon's)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
STEM = "TeslaCoil"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)

# the stand: the turrets' shared one (ftturret: the Ion Cannon's, the user: keep its glowing coil
# pillars and add the shared stand;
# no rotating plate, no yoke, no camera on it; before, its own plinth and control cabinet, 0.78 m), its coil on it
HALF, CHAMFER = ftturret.HALF, ftturret.CHAMFER
PLINTH_TOP, TRIM_TOP = ftturret.PLINTH_TOP, ftturret.TRIM_TOP
PED_HALF, PED_CHAMFER = ftturret.PED_HALF, ftturret.PED_CHAMFER
PED_TOP = ftturret.PED_TOP
TERMINAL = ftturret.TERMINAL       # the game's small access terminal on the pedestal's front (the stand's)
PLAT_R, PLAT_TOP = 0.43, PED_TOP + 0.06   # the platform on the pedestal, under the coil (inside its bevelled top)
CORE_R = 0.12                       # the secondary coil: its dark core, from the platform up to COIL_TOP
COIL_R, WIRE = 0.132, 0.011         # its glowing windings (ring radius, wire radius)
COIL_LO, COIL_TOP = PLAT_TOP + 0.07, 1.90 # (from 8 cm higher: the pedestal is taller than the old
#                                            cabinet; its top and the orb where they were, inside the block's 2.5 m)
PITCH = 0.042                       # windings this far apart
NECK_R, NECK_TOP = 0.05, 2.03       # the chrome neck over the coil
TOROID_R, TOROID_T = 0.20, 0.038    # the toroid under the orb (its ring's radius, its tube's)
ORB_R, ORB_Z = 0.22, 2.25           # the glowing orb: its radius, its centre's height (its top ~2.47 m)
BARREL = ORB_R + 0.05               # where the game's shots leave: this far out from the orb's centre, the way it aims
VIEW = ORB_R + 0.12                 # the turret view (at its controls): this far ahead of the orb's centre
INTACT = "Fracture_05"              # the group of the whole (unbroken) models
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]
CRITICAL = ["Fracture_01", "Fracture_03", "Fracture_04"]   # lost, the block is wrecked: its plinth, its coil, its orb
LEVELS = [48, 16, 10, 6]            # the forge's own detail levels: round things' segments (a part is in levels <= its keep)
S2_AT = Vector((0, 0, ORB_Z))      # (the tipping part's origin in the block)

# the game's materials (slot names), with a colour for the icon render
COLOURS = {
    "PaintedMetalColorable": (0.46, 0.48, 0.50, 1), "PaintedMetalDarker": (0.13, 0.135, 0.14, 1),
    "Chrome": (0.78, 0.79, 0.80, 1), "Terminal": (0.05, 0.25, 0.32, 1), "EmissiveColorable": (0.55, 0.8, 1.0, 1),
    "Copper": (0.72, 0.42, 0.22, 1), "ConveyorsAtlas": (0.32, 0.33, 0.34, 1),
}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name.replace("_Subpart", ""), (0.5, 0.5, 0.5, 1))
    return m


# ------------------------------------------------------------------------------------------- the game's conveyor port
def find_sdk_folder():
    if SDK_ARG:
        return SDK_ARG
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    try:
        from modtools import find_sdk
        p = find_sdk(None)
        return str(p) if p else None
    except Exception as e:
        print("forge: can't look for the Mod SDK:", e)
        return None


class C:
    def __init__(self, name, build, material, part, piece, keep, props=None, first=0):
        self.name, self.build, self.material, self.part, self.piece, self.keep = name, build, material, part, piece, keep
        self.props = props or {}
        self.first = first


def box(center, size):
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def obox(center, size, angle):
    """A box turned about the vertical by angle."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(angle, 3, "Z"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def cyl(center, radius, depth, radius2=None, segs_scale=1.0, min_segs=6):
    """An upright cylinder (or cone)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        geom = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=radius,
                                     radius2=radius if radius2 is None else radius2, depth=depth)
        bmesh.ops.translate(bm, vec=Vector(center), verts=geom["verts"])
        return [f for f in bm.faces if len(f.verts) == 4]
    return b


def tube(center, r_out, r_in, depth, segs_scale=1.0, min_segs=8, inner=True):
    """An upright hollow cylinder: outer wall, inner wall (left out where it is never seen), the rings at its ends."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        h = depth / 2
        cx, cy, cz = center

        def loop(r, z):
            return [bm.verts.new((cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n), cz + z)) for k in range(n)]
        ob, ot, ib, it = loop(r_out, -h), loop(r_out, h), loop(r_in, -h), loop(r_in, h)
        smooth = []
        for k in range(n):
            j = (k + 1) % n
            smooth.append(bm.faces.new([ob[k], ob[j], ot[j], ot[k]]))
            if inner:
                smooth.append(bm.faces.new([ib[j], ib[k], it[k], it[j]]))
            bm.faces.new([ot[k], ot[j], it[j], it[k]])
            bm.faces.new([ob[j], ob[k], ib[k], ib[j]])
        return smooth
    return b


def torus(center, R, r, segs_scale=1.0, min_segs=8, sides_full=8, sides_min=3):
    """A ring of round wire about the vertical (a closed loop, as the Plasma Cannon's cables): R its radius, r the wire's;
    fewer sides at coarser levels."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        sides = max(sides_min, round(sides_full * segs / LEVELS[0]))
        cx, cy, cz = center
        rings = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring = []
            for j in range(sides):
                t = 2 * math.pi * j / sides
                rad = R + r * math.cos(t)
                ring.append(bm.verts.new((cx + rad * math.cos(a), cy + rad * math.sin(a), cz + r * math.sin(t))))
            rings.append(ring)
        smooth = []
        for i in range(n):
            a, c = rings[i], rings[(i + 1) % n]
            for j in range(sides):
                k = (j + 1) % sides
                smooth.append(bm.faces.new([a[j], c[j], c[k], a[k]]))
        return smooth
    return b


def sphere(center, radius, segs_scale=1.0, min_segs=8):
    """A ball (latitude and longitude: half as many rings as segments)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        geom = bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(4, n // 2), radius=radius)
        bmesh.ops.translate(bm, vec=Vector(center), verts=geom["verts"])
        return list(bm.faces)
    return b


def octahedron(center, radius, height):
    """A plain stand-in for a ball far off: 8 triangles."""
    def b(bm, segs):
        cx, cy, cz = center
        ring = [bm.verts.new((cx + radius * math.cos(k * math.pi / 2), cy + radius * math.sin(k * math.pi / 2), cz)) for k in range(4)]
        top, bot = bm.verts.new((cx, cy, cz + height)), bm.verts.new((cx, cy, cz - height))
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new([ring[k], ring[j], top])
            bm.faces.new([ring[j], ring[k], bot])
        return []
    return b


def screen(center, size, region=(0.0, 0.0, 1.0, 1.0)):
    """A screen: a thin box whose front (+Y) shows region (u0, v0, u1, v1) of its picture the right way round, as the
    game's own screens; its edges take the region's corner."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        bm.normal_update()
        uv = bm.loops.layers.uv.verify()
        u0, v0, u1, v1 = region
        x0, x1 = center[0] - size[0] / 2, center[0] + size[0] / 2
        z0, z1 = center[2] - size[2] / 2, center[2] + size[2] / 2
        for f in bm.faces:
            front = f.normal.y > 0.9
            for l in f.loops:
                if front:   # (facing +Y, the viewer's right is -X)
                    l[uv].uv = (u0 + (x1 - l.vert.co.x) / (x1 - x0) * (u1 - u0), v0 + (l.vert.co.z - z0) / (z1 - z0) * (v1 - v0))
                else:
                    l[uv].uv = (u0 + 0.002, v0 + 0.002)
        return []
    b.own_uv = True
    return b


def octagon(half, chamfer):
    h, c = half, chamfer
    return [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]


def clip(poly, keep):
    """A convex polygon cut by a half plane keep(x, y) -> signed distance (>= 0 kept)."""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        da, db = keep(*a), keep(*b)
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def area(poly):
    n = len(poly)
    return abs(sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))) / 2 if n > 2 else 0.0


def prism(poly, z0, z1, bottom=True):
    """A prism over a convex polygon (counter-clockwise); bottom: with its underside."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x, y, z0)) for x, y in poly]
        hi = [bm.verts.new((x, y, z1)) for x, y in poly]
        if bottom:
            bm.faces.new(list(reversed(lo)))
        bm.faces.new(hi)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        return []
    return b


def mesh_data(levels):
    """A mesh given as data (the game's conveyor port): the first level up close, the second below that."""
    def b(bm, segs):
        d = levels[0] if segs >= LEVELS[0] else levels[1]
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


def windings():
    """The secondary coil's windings: their heights, PITCH apart from COIL_LO to COIL_TOP less a wire."""
    n = int((COIL_TOP - WIRE * 3 - COIL_LO) / PITCH) + 1
    return [COIL_LO + k * PITCH for k in range(n)]



def level_of(segs):
    """Which of the game's terminal's levels a forge level shows (by its round things' segments)."""
    return LEVELS.index(segs) if segs in LEVELS else len(LEVELS)

# ------------------------------------------------------------------------------------------------------------- the design
def components(port, terminal, decals):
    cs = []
    P, D, CH = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome"
    GLOW = "EmissiveColorable"

    def add(name, build, material, part, piece, keep, props=None, first=0):
        cs.append(C(name, build, material, part, piece, keep, props, first))

    # the stand (the plinth with the game's conveyor port flush in its underside, the pedestal with the game's access
    # terminal and decals): the turrets' shared one (ftturret)
    for part in ftturret.stand(port, terminal, decals, ("Fracture_01", "Fracture_02")):
        add(*part)

    # the platform under the coil: chrome, as the orb on top (the user: "remove the copper rings and make the
    # black baseplate into a chrome metal baseplate to match the orb on top"; it was dark, the primary coil's three
    # copper rings on it)
    add("Platform", cyl((0, 0, (PED_TOP + PLAT_TOP) / 2), PLAT_R, PLAT_TOP - PED_TOP), CH, "base", "Fracture_02", 3)

    # the secondary coil: a dark core wound with glowing rings (from afar, one glowing drum), chrome collars at its ends
    add("Core", cyl((0, 0, (PLAT_TOP + COIL_TOP) / 2), CORE_R, COIL_TOP - PLAT_TOP, segs_scale=0.5), D, "base", "Fracture_03", 3)
    for k, z in enumerate(windings()):
        add(f"Winding{k:02d}", torus((0, 0, z), COIL_R, WIRE, segs_scale=0.5, sides_full=6), GLOW, "base", "Fracture_03", 1)
    lo, hi = windings()[0] - WIRE, windings()[-1] + WIRE
    add("CoilGlow", cyl((0, 0, (lo + hi) / 2), COIL_R + WIRE * 0.6, hi - lo, segs_scale=0.5), GLOW, "base", "Fracture_03", 3, first=2)
    add("CollarLow", tube((0, 0, PLAT_TOP + 0.025), COIL_R + 0.03, CORE_R - 0.01, 0.05, inner=False), CH, "base", "Fracture_03", 2)
    add("CollarHigh", tube((0, 0, COIL_TOP - 0.02), COIL_R + 0.03, CORE_R - 0.01, 0.04, inner=False), CH, "base", "Fracture_03", 2)

    # the top: a chrome neck, the toroid, the chrome orb on it
    add("Neck", cyl((0, 0, (COIL_TOP + NECK_TOP) / 2), NECK_R, NECK_TOP - COIL_TOP, segs_scale=0.25), CH, "base", "Fracture_04", 2)
    add("Toroid", torus((0, 0, NECK_TOP), TOROID_R, TOROID_T, segs_scale=0.75, sides_full=10), CH, "base", "Fracture_04", 2)
    add("Orb", sphere((0, 0, ORB_Z), ORB_R, segs_scale=0.75), CH, "base", "Fracture_04", 3)   # (chrome: the glow's
    #   dimpled texture looked like a golf ball on it)

    # the turret's turning parts: tiny stand-ins hidden in the orb (S1 about the vertical through the block's middle, in
    # the block's space; S2 about the orb's centre, in its own)
    add("TurnStandIn", box((0, 0, ORB_Z), (0.03, 0.03, 0.03)), D, "s1", None, 9)
    add("TipStandIn", box((0, 0, 0), (0.03, 0.03, 0.03)), D, "s2", None, 9)
    return cs


def outline(kind):
    """The last detail level: plain shapes in one material (the plinth, the cabinet and coil, the orb), at most 32
    triangles a model."""
    P = "PaintedMetalColorable"
    return [C("OutlinePlinth", box(*ftturret.outline_stand()[0][1:]), P, "base", None, 9),
            C("OutlineCoil", box((0, 0, (TRIM_TOP + NECK_TOP) / 2), (0.6, 0.6, NECK_TOP - TRIM_TOP)), P, "base", None, 9),   # (the pedestal and the coil)
            C("OutlineOrb", octahedron((0, 0, ORB_Z), ORB_R * 1.2, ORB_R), P, "base", None, 9)]


def box_uv(bm, scale=0.5):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (u * scale, v * scale)


def realise(c, segs, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, dent=0.0, bare=False):
    """The component as a mesh object; bare: without the custom properties (group, construction) of a part."""
    me = bpy.data.meshes.new(c.name)
    bm = bmesh.new()
    smooth = c.build(bm, segs) or []
    for f in smooth:
        if f.is_valid:
            f.smooth = True
    bmesh.ops.translate(bm, vec=offset, verts=bm.verts)
    if dent > 0:
        bm.normal_update()
        for v in bm.verts:
            d = noise.noise(v.co * 2.2 + Vector((3.1, 7.7, 1.3)))
            if d > 0.15:
                v.co -= v.normal * dent * (d - 0.15)
    bm.normal_update()
    if not getattr(c.build, "own_uv", False):
        box_uv(bm)
        if c.material in ftturret.GLOW_MATERIALS:   # (its lights: on the light-bulb glow's bright middle, ftturret)
            ftturret.glow_uv(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(c.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(c.material + suffix))
    if bare:
        return o
    g = group or c.piece
    o["Group"] = g
    o["ColliderMeshGroups"] = g
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in {**c.props, **(props or {})}.items():
        o[k] = v
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


FAR = len(LEVELS)   # (the outline: after the forge's own levels)


def build_level(kind, level, cs):
    """kind: base, s1, s2 (whole parts, each in its own space), fractured, deformed (the whole coil in its pieces: the
    turning parts' stand-ins aren't among them); level: one of LEVELS, or FAR (the outline; the broken and damaged
    models' bare, in no piece)."""
    clear()
    objs = []
    pieces = kind in ("fractured", "deformed")
    if level == FAR:
        for c in outline(kind):
            objs.append(realise(c, 8, bare=pieces, group=INTACT))
        return objs
    segs = LEVELS[level]
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        if kind in ("base", "s1", "s2"):
            if c.part != kind:
                continue
            props = {"Type": "Subpart"} if kind != "base" else {}
            objs.append(realise(c, segs, group=INTACT, props=props))
        elif c.part == "base":
            objs.append(realise(c, segs, dent=0.025 if kind == "deformed" else 0.0))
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


# ---------------------------------------------------------------------------------------- the Mod SDK's detail levels
# ModelLimitsChecker (decompiled): each size's triangle limits.
ROWS = [(0.25, [4000, 700, 32]), (0.5, [12000, 2000, 400, 32]), (2.5, [24000, 7000, 3000, 400, 32]), (5.0, [40000, 14000, 6000, 800, 32])]
STEPS = [(6 * s * s, v) for s, v in ROWS]


def sdk_plan(lo, hi, lod0, fractured):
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
        v = int(STEPS[li][1][-1]) if (ratio < 25 / 74 and idx == len(STEPS[li][1]) - 1) else int(data[idx])
        limits.append(int(math.floor(v * 1.83425)) if fractured else v)
    return count, limits, surface


# --------------------------------------------------------------------------------------------------------- collision
def write_gltf(path, shapes):
    """shapes: (name, points (Blender space), triangles). Convex colliders (MSFT_collision_primitives) with the buffers
    inline, Y up."""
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
        "asset": {"generator": "Tesla Gun forge_tesla_coil.py", "version": "2.0"},
        "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
        "extensions": {"MSFT_collision_primitives": {"colliders": colliders},
                       "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
        "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes, "accessors": accessors, "bufferViews": views,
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
    tris = []
    centre = sum((v.co for v in vs), Vector()) / max(1, len(vs))
    for f in bm.faces:
        a, b, c = (index[v] for v in f.verts)
        n = (f.verts[1].co - f.verts[0].co).cross(f.verts[2].co - f.verts[0].co)
        if n.dot(f.verts[0].co - centre) < 0:
            b, c = c, b
        tris += [a, b, c]
    bm.free()
    return out_pts, tris


def prism_points(poly, z0, z1):
    return [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]


def ring_poly(r, n=8):
    """A ring about the vertical axis whose flat sides touch the radius (its corners a little outside it)."""
    k = 1 / math.cos(math.pi / n)
    return [(r * k * math.cos(2 * math.pi * (i + 0.5) / n), r * k * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]


def ball_points(centre, r, around=6):
    """Points on a ball (its poles and three rings): a hull of them lies inside it, so the game's shots, leaving from
    just outside it, are never in the block's own way."""
    cx, cy, cz = centre
    pts = [(cx, cy, cz + r), (cx, cy, cz - r)]
    for lat in (-45, 0, 45):
        a = math.radians(lat)
        for k in range(around):
            t = 2 * math.pi * (k + 0.5 * (lat == 0)) / around
            pts.append((cx + r * math.cos(a) * math.cos(t), cy + r * math.cos(a) * math.sin(t), cz + r * math.sin(a)))
    return pts


def box_points(lo, hi):
    return [(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


# ----------------------------------------------------------------------------------------------------------- the forge
cs = components(ftturret.load_port(find_sdk_folder()), ftforge.load_terminal(find_sdk_folder()), ftdecal.load(find_sdk_folder()))
names = {"base": f"{STEM}_Base", "s1": f"{STEM}_S1", "s2": f"{STEM}_S2",
         "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed"}
parts_by_kind, materials, triangles, plans = {}, {}, {}, {}
top = 0.0
piece_boxes = {}
for kind, base_name in names.items():
    # every level first (its triangles), then the SDK's plan from the first: which level each LOD is
    counts = []
    for level in range(FAR + 1):
        objs = build_level(kind, level, cs)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    if counts[0] > limits[0]:
        raise SystemExit(f"forge: the {kind} model has {counts[0]} triangles, over the SDK's {limits[0]}")
    chosen = [0]
    for limit in limits[1:]:
        level = chosen[-1] + 1
        while level <= FAR and counts[level] > limit:
            level += 1
        if level > FAR:
            raise SystemExit(f"forge: the {kind} model has no level under {limit} triangles for its LOD{len(chosen)} (levels: {counts})")
        chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "size": [round(v, 4) for v in (hi - lo)]}   # (size: the SDK's material limits go by its longest edge)
    for f in os.listdir(OUT):   # (stale detail levels of an earlier forge)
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
                top = bounds_box(objs)[1].z
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p and o.name != "Port"]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))

# collision of the whole block: the plinth, the cabinet and the platform, the coil and its neck, the orb (a ball whose
# points are on its surface, so a shot leaving BARREL from its centre starts outside the block), the underside a mount face
shapes = []
for name, pts in (("Plinth", prism_points(octagon(HALF, CHAMFER), 0.0, TRIM_TOP)),
                  ("Cabinet", prism_points(octagon(PED_HALF, PED_CHAMFER), TRIM_TOP, PLAT_TOP)),   # (the pedestal and the platform)
                  ("Coil", prism_points(ring_poly(COIL_R + 0.03, 6), PLAT_TOP, NECK_TOP)),
                  ("Orb", ball_points((0, 0, ORB_Z), ORB_R))):
    p, t = hull(pts)
    shapes.append((name, p, t))
quad = [(-HALF + 0.05, -HALF + 0.05, 0.0), (HALF - 0.05, -HALF + 0.05, 0.0), (HALF - 0.05, HALF - 0.05, 0.0), (-HALF + 0.05, HALF - 0.05, 0.0)]
shapes.append(("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2]))
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
collider_points = sum(len(p) for n, p, t in shapes if n != "Mountpoints_Collider")
if BARREL <= ORB_R:
    raise SystemExit("forge: the barrel must be outside the orb (the game's shots would start in the block)")
for kind in ("fractured", "deformed"):
    sh = []
    for p in PIECES:
        if p in piece_boxes:
            lo, hi = piece_boxes[p]
            pts, tris = hull(box_points(lo, hi))
            sh.append((p, pts, tris))
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"), sh)

# the block's cells, as the game counts them: every cell of the 0.25 m grid its collision reaches into
GRID = 0.25
SLABS = [(octagon(HALF, CHAMFER), 0.0, TRIM_TOP), (octagon(PED_HALF, PED_CHAMFER), TRIM_TOP, PLAT_TOP),
         (ring_poly(COIL_R + 0.03, 6), PLAT_TOP, NECK_TOP), (ring_poly(ORB_R, 8), ORB_Z - ORB_R, ORB_Z + ORB_R)]
cells = 0
z = 0.0
while z < ORB_Z + ORB_R - 1e-9:
    z0, z1 = z, z + GRID
    polys = [poly for poly, a, b in SLABS if min(z1, b) - max(z0, a) > 1e-9]
    n = int(round(2 * HALF / GRID))
    for ix in range(n):
        for iy in range(n):
            x0, y0 = -HALF + ix * GRID, -HALF + iy * GRID
            for poly in polys:
                q = clip(clip(clip(clip(poly, lambda x, y: x - x0), lambda x, y: x0 + GRID - x), lambda x, y: y - y0), lambda x, y: y0 + GRID - y)
                if area(q) > 1e-6:
                    cells += 1
                    break
    z += GRID


# ------------------------------------------------------------------------------------------------------------- icons
def render_icon():
    clear()
    for c in cs:
        if c.first == 0 and c.part == "base":
            realise(c, LEVELS[0])
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.9
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 0, 1.24))
    cam.location = target + Vector((5.6, 6.8, 3.2))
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
    "half": HALF, "bottom": 0.0, "pivot": ORB_Z, "azimuth": ORB_Z, "barrel": BARREL, "view": VIEW,
    "orb": [0, 0, ORB_Z], "orb_radius": ORB_R, "top": round(top, 3), "light": [0, 0, ORB_Z],
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": cells, "collider_points": collider_points,
    "terminal": list(ftturret.terminal_middle()), # (sunk into the pedestal)
    "terminal_size": list(ftforge.TERMINAL_SIZE[:2]),
    "conveyor": [0, 0, 0.015], "port_piece": "Fracture_01", "terminal_piece": "Fracture_02",
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print("forged tesla coil: %d components, top %.2f m, %d cells, %d collider points, windings %d, triangles %s, plans %s -> %s"
      % (len(cs), top, cells, collider_points, len(windings()), triangles, plans, OUT))
