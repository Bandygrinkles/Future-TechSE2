# Forges the L.A.S.E.R Plasma Warhead (the user: "a 5m large plasma warhead rectangle, two 2.5m armor cubes
# stacked on each other for size; as a placeable block based on the 2.5m warhead block; lets give it a 3x larger blast radius
# and a large plasma explosion, like a small tactical nuclear plasma warhead"): a containment cell 2.5 x 2.5 x 5 m
# (sdkmod/LASER/Assets/PlasmaWarhead).
#
#   blender --background --factory-startup --python tools/warhead/forge_plasma_warhead.py -- <out folder> [--sdk <Mod SDK>]
#
# Upright, its origin the middle of its underside (as the mod's turrets). (the user, with screenshots of it
# beside the game's 2.5 m warheads: "make our plasma warhead look more like the games warhead block, while keeping the light
# up plasma fuel-rod coils"; chose two stacked): the game's own 2.5 m warhead (Blocks/Warheads/250: its frame, its chrome
# rings, its screens and decals, as the Mod SDK has them at each of its detail levels; not its bomb, the moving arming parts)
# twice, one on the other, a column of glowing plasma coil rings in each where its bomb sits (on a dark core between chrome
# collars and rails, the mod's barrels' coils, upright); one screen, its access terminal, in the recess of the lower one's
# top clamp at the block's middle (the game's other screens left off). Until then a containment cell of its own.
# The game's block materials; its glow PlasmaGlow (the make script draws it, and the game's green, in the block's paint).
# Each model in as many detail levels as the Mod SDK asks for, the last a plain outline.
#
# Writes PlasmaWarhead_Base/_Fractured/_Deformed*.fbx, their _collision.gltf (a box; the broken ones a box a piece),
# PlasmaWarhead_200.png (the icon), tools/warhead/layout.json (for make_plasma_warhead.py).
# Coordinates: Blender Z up, +Y the block's front, metres; FBX written with the axes the game reads (block space is (x, z, -y)).
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ftforge  # noqa: E402  (the terminal's highlight section)
import ftturret  # noqa: E402  (glow UVs)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
STEM = "PlasmaWarhead"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)

HALF, HEIGHT = 1.25, 5.0                             # the block: 2.5 x 2.5 x 5 m (its cells)
GAME = ("GameData/Vanilla/Assets/Blocks/Warheads/250/Models/NonFractured/Base", "Warhead250_Base")   # the game's warhead
GAME_LODS = {0: 0, 1: 1, 2: 2, 3: 4}   # our detail level: the game's (its fourth, 336 triangles, is too many twice for our
#                                        fourth's 489: its last, its own far box, instead)
FRAMES = [(1.25, "Fracture_01"), (3.75, "Fracture_02")]   # the game's warhead's middle in each half (it reaches 2 mm past its
#                                                           2.5 m cube, as in the game), its piece
TERMINAL_OBJECT = "Base_Terminal_03"                 # its front screen (+Y): the lower one, moved, is the access terminal;
SCREENS = ("Base_Terminal_", "Base")                 # the game's screens and the posts they stand on: the rest left off
# (the user, screenshot 5: "the one outlined is the only one that works the rest are decorative so just remove
#   them, and move the outline one up to the middle area, into the angled recess decal next to the red and green buttons")
SCREEN_BACK = (0.0, 0.783, -0.006)                   # that screen's back's middle about the game warhead's (a 0.15 x 0.3 face)
SCREEN_AT, SCREEN_SCALE = (0.0, 1.051, 0.9875), 0.94  # where it goes, about the lower warhead's middle: on the back wall of the
#   recess in its top clamp (0.17 x 0.29, its latch taken out), beside the red and green buttons, this much its size
LATCH = ((-0.13, 0.13), (1.0, 1.26), (0.835, 1.18))  # that clamp's latch (and the arrow on it), about the lower warhead's
#                                                      middle: x, y, z (left off)
LATCH_DECALS = 0.085                                 # the decals left off with it: only within the recess (its buttons are
#                                                      just outside, from x 0.091)
CORE_R = 0.14                                        # inside: the dark core
COIL_R, WIRE, PITCH = 0.50, 0.03, 0.075              # its coils' glowing rings: radius, wire, spacing
COLLAR_R, RAIL_R, RAIL_AT = 0.62, 0.022, 0.58        # chrome collars at the coils' ends, chrome rails between them
STACKS = [((0.30, 2.20), "Fracture_03"), ((2.80, 4.70), "Fracture_04")]   # the two coil columns (between their collars), each
#                                                                           in the middle of its half, inside the game's rings
CORE_PAST = 0.15                                     # the dark core on past the collars, into the rings
INTACT = "Fracture_05"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]   # lower casing, upper casing, lower core, upper core
CRITICAL = ["Fracture_03", "Fracture_04"]            # the core: lost, the block is wrecked
LEVELS = [48, 16, 10, 6]                             # the forge's own detail levels: round things' segments
GLOW = "PlasmaGlow"
P, D, CH, GL = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "WindowGlass"
COLOURS = {P: (0.46, 0.48, 0.50, 1), D: (0.13, 0.135, 0.14, 1), CH: (0.78, 0.79, 0.80, 1), "Terminal": (0.05, 0.25, 0.32, 1),
           GL: (0.70, 0.85, 0.90, 0.22), GLOW: (0.15, 1.0, 0.25, 1), "EmissiveGreen": (0.45, 1.0, 0.15, 1), "Plastic": (0.10, 0.10, 0.10, 1)}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name, (0.5, 0.5, 0.5, 1))
    return m


def find_sdk_folder():
    if SDK_ARG:
        return SDK_ARG
    try:
        from fttools import find_sdk
        p = find_sdk(None)
        return str(p) if p else None
    except Exception as e:
        print("forge: can't look for the Mod SDK:", e)
        return None


class C:
    def __init__(self, name, build, material, piece, keep, props=None, first=0):
        self.name, self.build, self.material, self.piece, self.keep = name, build, material, piece, keep
        self.props = props or {}
        self.first = first   # (the first of the forge's levels it is in: a plainer stand-in for finer parts)


# --------------------------------------------------------------------------------------------------------------- shapes
def box(center, size):
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(size), verts=geom["verts"])
        bmesh.ops.translate(bm, vec=Vector(center), verts=geom["verts"])
        return []
    return b


def cbox(lo, hi):
    return box(tuple((a + b) / 2 for a, b in zip(lo, hi)), tuple(b - a for a, b in zip(lo, hi)))


def cyl(center, radius, depth, radius2=None, segs_scale=1.0, min_segs=6):
    """A cylinder up Z about center."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        geom = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=radius,
                                     radius2=radius if radius2 is None else radius2, depth=depth)
        bmesh.ops.translate(bm, vec=Vector(center), verts=geom["verts"])
        vs = set(geom["verts"])
        return [f for f in bm.faces if len(f.verts) == 4 and all(v in vs for v in f.verts)]
    return b


def tube(center, r_out, r_in, depth, segs_scale=1.0, min_segs=8, inner=False):
    """A hollow cylinder up Z: its outer wall, its end rings (its inner wall only if asked)."""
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


def torus_z(center, R, r, sides=5, segs_scale=0.5, min_segs=8):
    """A ring of round wire round the upright axis (a coil's ring): sides round its wire up close, fewer further off."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        k = sides if segs >= LEVELS[0] else min(sides, 4)
        rings = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring = []
            for j in range(k):
                c = 2 * math.pi * j / k
                rad = R + r * math.cos(c)
                ring.append(bm.verts.new((center[0] + rad * math.cos(a), center[1] + rad * math.sin(a), center[2] + r * math.sin(c))))
            rings.append(ring)
        smooth = []
        for i in range(n):
            a, b_ = rings[i], rings[(i + 1) % n]
            for j in range(k):
                jj = (j + 1) % k
                smooth.append(bm.faces.new((a[j], b_[j], b_[jj], a[jj])))
        return smooth
    return b


def hexagon_bolt(center, r, h, normal):
    """A chrome hex bolt head: a six-sided prism r across its corners, h tall, standing on a face along normal."""
    def b(bm, segs):
        lo = [bm.verts.new((r * math.cos(2 * math.pi * k / 6 + math.pi / 6), r * math.sin(2 * math.pi * k / 6 + math.pi / 6), 0.0)) for k in range(6)]
        hi = [bm.verts.new((v.co.x, v.co.y, h)) for v in lo]
        bm.faces.new(list(reversed(lo)))
        bm.faces.new(hi)
        for k in range(6):
            j = (k + 1) % 6
            bm.faces.new([lo[k], lo[j], hi[j], hi[k]])
        q = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized())
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=q.to_matrix(), verts=lo + hi)
        bmesh.ops.translate(bm, vec=Vector(center), verts=lo + hi)
        return []
    return b


def octagon(half, chamfer):
    h, c = half, chamfer
    return [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]


def prism_z(poly, z0, z1):
    """A prism up Z over a convex polygon ((x, y), counter-clockwise), from z0 to z1."""
    def b(bm, segs):
        lo = [bm.verts.new((x, y, z0)) for x, y in poly]
        hi = [bm.verts.new((x, y, z1)) for x, y in poly]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def loft3(polys, zs):
    """A solid through convex polygons (as many corners, in step) at heights zs."""
    def b(bm, segs):
        rings = [[bm.verts.new((x, y, z)) for x, y in p] for p, z in zip(polys, zs)]
        n = len(polys[0])
        faces = [bm.faces.new(rings[0]), bm.faces.new(rings[-1])]
        for a, c in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                faces.append(bm.faces.new([a[i], a[j], c[j], c[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def edge_bar(a, b_, z, size, out_dir, lift=0.0):
    """A thin bar along the edge a-b (x, y points) at height z: size (across, tall); pushed out along out_dir."""
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    d = b_ - a
    mid = (a + b_) / 2 + Vector((out_dir[0], out_dir[1], 0)).normalized() * lift

    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector((d.length, size[0], size[1])), verts=vs)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector((mid.x, mid.y, z)), verts=vs)
        return []
    return b


def carved(base, cutters):
    """A builder: base's shape with the cutters' shapes cut out of it (Blender's exact boolean)."""
    def b(bm, segs):
        scene = bpy.context.scene
        whole = bmesh.new()
        base(whole, segs)
        me = bpy.data.meshes.new("carve")
        whole.to_mesh(me)
        whole.free()
        before = len(me.polygons)
        target = bpy.data.objects.new("carve", me)
        scene.collection.objects.link(target)
        coll = bpy.data.collections.new("carvers")
        scene.collection.children.link(coll)
        tools = []
        for i, cut in enumerate(cutters):
            t = bmesh.new()
            cut(t, segs)
            bmesh.ops.recalc_face_normals(t, faces=t.faces[:])
            cm = bpy.data.meshes.new(f"carver{i}")
            t.to_mesh(cm)
            t.free()
            o = bpy.data.objects.new(f"carver{i}", cm)
            coll.objects.link(o)
            tools.append(o)
        mod = target.modifiers.new("carve", "BOOLEAN")
        mod.operation, mod.operand_type, mod.collection, mod.solver = "DIFFERENCE", "COLLECTION", coll, "EXACT"
        ev = target.evaluated_get(bpy.context.evaluated_depsgraph_get())
        em = ev.to_mesh()
        bm.from_mesh(em)
        after = len(em.polygons)
        ev.to_mesh_clear()
        for o in tools:
            m = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(m)
        bpy.data.collections.remove(coll)
        bpy.data.objects.remove(target)
        bpy.data.meshes.remove(me)
        if after <= before:
            raise SystemExit(f"forge: a cut didn't take (Blender's boolean: {before} faces before, {after} after)")
        return []
    return b


def level_of(segs):
    return LEVELS.index(segs) if segs in LEVELS else len(LEVELS)


def windings(lo, hi):
    """A coil's rings between its collars at lo and hi: about PITCH apart, the first and last 0.06 in from them."""
    a, b_ = lo + 0.06, hi - 0.06
    n = int(round((b_ - a) / PITCH)) + 1
    return [a + (b_ - a) * i / (n - 1) for i in range(n)]


# ------------------------------------------------------------------------------------------------------------- the design
def load_game(sdk):
    """The game's warhead (its base model: frame, chrome rings, screens, decals; not its bomb) at our detail levels
    (GAME_LODS): {level: [(its object, a material, its vertices (Blender space, m), its faces in that material: (vertex
    indices, UVs, normals, each a corner's))]}. The Mod SDK's FBX, its normals its own (its hard edges)."""
    folder = os.path.join(sdk, *GAME[0].split("/"))
    out = {}
    for level, glod in GAME_LODS.items():
        path = os.path.join(folder, GAME[1] + ("" if glod == 0 else f"_LOD{glod}") + ".fbx")
        if not os.path.exists(path):
            raise SystemExit(f"forge: the game's warhead isn't in the Mod SDK as it was ({path})")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=path)
        parts = []
        for o in sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name):
            me, mw = o.data, o.matrix_world
            turn = mw.to_3x3().inverted_safe().transposed()
            verts = [tuple(mw @ v.co) for v in me.vertices]
            uvs = me.uv_layers.active.data if me.uv_layers else None
            normals = me.corner_normals
            by_mat = {}
            for poly in me.polygons:
                m = o.material_slots[poly.material_index].material.name.split(".")[0] if o.material_slots else D
                ls = list(poly.loop_indices)
                by_mat.setdefault(m, []).append(([me.loops[i].vertex_index for i in ls], [tuple(uvs[i].uv) for i in ls] if uvs else None,
                                                 [tuple((turn @ normals[i].vector).normalized()) for i in ls]))
            for m, faces in sorted(by_mat.items()):
                parts.append((o.name.split(".")[0], m, verts, faces))
        out[level] = parts
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return out


def game_part(verts, faces, dz, keep=None, xf=None):
    """A builder: one of the game's warhead's parts in one material, dz m up; its own UVs and its own normals (realise
    sets them: b.normals, a corner's each, in the order its faces are made). keep: which faces (by their middle, about the
    game warhead's); xf: a matrix moving it first."""
    turn = xf.to_3x3().inverted_safe().transposed() if xf else None

    def b(bm, segs):
        uvl = bm.loops.layers.uv.verify()
        made, smooth, normals = {}, [], []
        for idx, uvs, ns in faces:
            if keep and not keep(tuple(sum(verts[i][k] for i in idx) / len(idx) for k in range(3))):
                continue
            if turn is not None:
                ns = [tuple((turn @ Vector(n)).normalized()) for n in ns]
            vs = []
            for i in idx:
                if i not in made:
                    p = Vector(verts[i])
                    if xf:
                        p = xf @ p
                    made[i] = bm.verts.new((p.x, p.y, p.z + dz))
                vs.append(made[i])
            try:
                f = bm.faces.new(vs)
            except ValueError:   # (a face twice, or a corner twice)
                continue
            if uvs:
                for lp, uv in zip(f.loops, uvs):
                    lp[uvl].uv = uv
            smooth.append(f)
            normals.extend(ns)
        b.normals = normals
        return smooth
    b.own_uv = True
    return b


def components(game):
    cs = []
    # the game's warhead twice, one on the other: each in its piece; the decals left off its second level (its triangles);
    # one screen only, the lower front one, the access terminal (its highlight section), moved into the recess in the lower
    # warhead's top clamp (its latch left off); the other screens and their posts left off
    move = Matrix.Translation(SCREEN_AT) @ Matrix.Scale(SCREEN_SCALE, 4) @ Matrix.Translation(-Vector(SCREEN_BACK))
    (x0, x1), (y0, y1), (z0, z1) = LATCH

    def no_latch(c, half=None):   # (half: as far across, the decals: only the arrow in the recess, not the buttons beside it)
        return not ((-half < c[0] < half) if half else (x0 < c[0] < x1)) or not (y0 < c[1] < y1 and z0 < c[2] < z1)

    def no_arrow(c):
        return no_latch(c, LATCH_DECALS)
    for dz, piece in FRAMES:
        lower = piece == FRAMES[0][1]
        for level, parts in game.items():
            for k, (obj, m, verts, faces) in enumerate(parts):
                if level == 1 and obj.endswith("_Hide"):
                    continue
                terminal = lower and obj == TERMINAL_OBJECT
                if obj.startswith(SCREENS[0]) and not terminal or obj == SCREENS[1]:
                    continue
                keep = (no_latch if m == "Plastic" else no_arrow if m.startswith("Atlas") else None) if lower else None
                props = {"SECTION": ftforge.TERMINAL_SECTION} if terminal else None
                cs.append(C(f"Warhead{piece[-1]}L{level}_{k:02d}_{obj}_{m}", game_part(verts, faces, dz, keep, move if terminal else None),
                            m, piece, level, props, first=level))
    # inside each: the dark core; the coil column between chrome collars, chrome rails along it, its glowing rings (a glowing
    # drum further off)
    for (lo, hi), piece in STACKS:
        cs.append(C(f"Core{piece[-1]}", cyl((0, 0, (lo + hi) / 2), CORE_R, hi - lo + 2 * CORE_PAST, segs_scale=0.5), D, piece, 2))
        for k, z in enumerate((lo, hi)):
            cs.append(C(f"Collar{piece[-1]}{k}", tube((0, 0, z), COLLAR_R, CORE_R - 0.004, 0.06, segs_scale=0.75), CH, piece, 2))
        for k in range(4):
            a = math.radians(45 + 90 * k)
            cs.append(C(f"Rail{piece[-1]}{k}", cyl((RAIL_AT * math.cos(a), RAIL_AT * math.sin(a), (lo + hi) / 2), RAIL_R, hi - lo, segs_scale=0.0, min_segs=6),
                        CH, piece, 1))
        rings = windings(lo, hi)
        for i, z in enumerate(rings):
            cs.append(C(f"Winding{piece[-1]}_{i:02d}", torus_z((0, 0, z), COIL_R, WIRE), GLOW, piece, 0))
        a, b_ = rings[0] - WIRE, rings[-1] + WIRE
        cs.append(C(f"CoilGlow{piece[-1]}", cyl((0, 0, (a + b_) / 2), COIL_R + WIRE * 0.6, b_ - a, segs_scale=0.5), GLOW, piece, 2, first=1))
    return cs


def outline(pieces):
    """The last detail level: plain boxes in one material (the broken models' four, the whole one's one)."""
    if not pieces:
        return [C("Outline", box((0, 0, HEIGHT / 2), (2 * HALF, 2 * HALF, HEIGHT - 0.004)), P, INTACT, 9)]
    out = [C(f"Outline{piece[-1]}", box((0, 0, dz), (2 * HALF, 2 * HALF, 2 * HALF - 0.004)), P, piece, 9) for dz, piece in FRAMES]
    return out + [C(f"OutlineCore{piece[-1]}", box((0, 0, (lo + hi) / 2), (2 * COLLAR_R, 2 * COLLAR_R, hi - lo)), P, piece, 9)
                  for (lo, hi), piece in STACKS]


# ---------------------------------------------------------------------------------------------------------- the objects
def tag(o, g, props):
    o["Group"] = g
    o["ColliderMeshGroups"] = g
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


def box_uv(bm, scale=0.5):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (u * scale, v * scale)


def realise(c, segs, group, dent=0.0):
    me = bpy.data.meshes.new(c.name)
    bm = bmesh.new()
    smooth = c.build(bm, segs) or []
    for f in smooth:
        if f.is_valid:
            f.smooth = True
    if dent > 0:
        bm.normal_update()
        for v in bm.verts:
            d = noise.noise(v.co * 2.2 + Vector((3.1, 7.7, 1.3)))
            if d > 0.15:
                v.co -= v.normal * dent * (d - 0.15)
    bm.normal_update()
    if not getattr(c.build, "own_uv", False):
        box_uv(bm)
        if c.material in ftturret.GLOW_MATERIALS:
            ftturret.glow_uv(bm)
    if not bm.faces:
        bm.free()
        bpy.data.meshes.remove(me)
        return None
    bm.to_mesh(me)
    bm.free()
    normals = getattr(c.build, "normals", None)   # (the game's parts: their own normals, so their hard edges stay hard)
    if normals is not None and len(normals) == len(me.loops):
        me.normals_split_custom_set(normals)
    o = bpy.data.objects.new(c.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(c.material))
    tag(o, group, c.props)
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


FAR = len(LEVELS)


def build_level(kind, level, cs):
    """kind: base (the whole block, one group), fractured or deformed (in its pieces); level: one of LEVELS, or FAR."""
    clear()
    pieces = kind != "base"
    objs = []
    if level == FAR:
        for c in outline(pieces):
            o = realise(c, 8, c.piece)
            if o:
                objs.append(o)
        return objs
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        o = realise(c, LEVELS[level], c.piece if pieces else INTACT, dent=0.03 if kind == "deformed" else 0.0)
        if o:
            objs.append(o)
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
        "asset": {"generator": "L.A.S.E.R forge_plasma_warhead.py", "version": "2.0"},
        "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
        "extensions": {"MSFT_collision_primitives": {"colliders": colliders},
                       "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
        "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes, "accessors": accessors, "bufferViews": views,
        "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
    }
    with open(path, "w") as f:
        json.dump(gltf, f, indent=1)


BOX_TRIS = [0, 2, 1, 1, 2, 3, 4, 5, 6, 5, 7, 6, 0, 1, 4, 1, 5, 4, 2, 6, 3, 3, 6, 7, 0, 4, 2, 2, 4, 6, 1, 3, 5, 3, 7, 5]


def box_points(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def box_shape(name, lo, hi):
    """A box collider: its 8 corners (x outermost, then y, then z) and its 12 triangles, outward."""
    pts = box_points(lo, hi)
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    tris = []
    for k in range(0, len(BOX_TRIS), 3):
        a, b_, cc = BOX_TRIS[k:k + 3]
        n = (Vector(pts[b_]) - Vector(pts[a])).cross(Vector(pts[cc]) - Vector(pts[a]))
        tris += [a, b_, cc] if n.dot(Vector(pts[a]) - c) > 0 else [a, cc, b_]
    return name, pts, tris


# ----------------------------------------------------------------------------------------------------------- the forge
SDK_FOLDER = find_sdk_folder()
if not SDK_FOLDER:
    raise SystemExit("forge: the Mod SDK wasn't found (the game's warhead is read from it): pass --sdk <folder>")
cs = components(load_game(SDK_FOLDER))
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed"}
parts_by_kind, materials, triangles, plans, piece_boxes = {}, {}, {}, {}, {}
top = 0.0
for kind, base_name in names.items():
    counts = []
    for level in range(FAR + 1):
        objs = build_level(kind, level, cs)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind != "base")
    unlocked = counts[0] > limits[0]
    chosen = [0]
    for limit in limits[1:]:
        level = chosen[-1] + 1
        while level <= FAR and (counts[level] > limit or counts[level] == 0):   # (never an empty level)
            level += 1
        if level > FAR:
            raise SystemExit(f"forge: the {kind} model has no level under {limit} triangles for its LOD{len(chosen)} (levels: {counts})")
        chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "size": [round(v, 4) for v in (hi - lo)], "unlocked": unlocked}
    for f in os.listdir(OUT):   # (stale detail levels of an earlier forge)
        if f.startswith(base_name + "_LOD") and f.endswith(".fbx"):
            os.remove(os.path.join(OUT, f))
    for lod, level in enumerate(chosen):
        objs = build_level(kind, level, cs)
        materials.setdefault(kind, {})[str(lod)] = sorted({s.material.name for o in objs for s in o.material_slots})
        triangles.setdefault(kind, []).append(triangles_of(objs))
        if lod == 0:
            parts_by_kind[kind] = sorted({f"{o['Group']}-{s.material.name}" for o in objs for s in o.material_slots})
            if kind == "base":
                top = bounds_box(objs)[1].z
            if kind == "fractured":
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
if top > HEIGHT + 0.005:   # (the game's warhead reaches 2 mm past its own cube)
    raise SystemExit(f"forge: the model reaches {top:.3f} m, over the block's {HEIGHT} m")

# collision: the whole block a box (its cells: 10 x 10 x 20), its underside also a mount face; the broken ones a box a piece
lo, hi = (-HALF, -HALF, 0.0), (HALF, HALF, HEIGHT - 0.005)
quad = [(-HALF + 0.05, -HALF + 0.05, 0.0), (HALF - 0.05, -HALF + 0.05, 0.0), (HALF - 0.05, HALF - 0.05, 0.0), (-HALF + 0.05, HALF - 0.05, 0.0)]
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), [box_shape("Body", lo, hi), ("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2])])
for kind in ("fractured", "deformed"):
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
               [box_shape(p, tuple(piece_boxes[p][0]), tuple(piece_boxes[p][1])) for p in PIECES if p in piece_boxes])
GRID = 0.25
cells = round(2 * HALF / GRID) ** 2 * math.ceil((HEIGHT - 0.005) / GRID)


# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    clear()
    for c in cs:
        if c.first == 0 and not c.material.startswith("Atlas"):   # (its decals: grey cards, untextured here)
            realise(c, LEVELS[0], INTACT)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 6.2
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 0, 2.5))
    cam.location = target + Vector((9.0, 7.0, 4.5))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    sh.show_cavity = sh.show_shadows = sh.show_specular_highlight = True
    scene.render.resolution_x = scene.render.resolution_y = 200
    scene.render.filepath = os.path.join(OUT, f"{STEM}_200.png")
    bpy.ops.render.render(write_still=True)


render_icon()

tw, th, td = ftforge.TERMINAL_SIZE   # (the game's warhead's screen: the same 0.15 x 0.3)
layout = {
    "half": HALF, "height": HEIGHT, "top": round(top, 3), "cells": cells,
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "glow": GLOW,
    "terminal": [SCREEN_AT[0], round(SCREEN_AT[1] + SCREEN_SCALE * td / 2, 4), round(FRAMES[0][0] + SCREEN_AT[2], 4)],
    "terminal_size": [round(tw * SCREEN_SCALE, 4), round(th * SCREEN_SCALE, 4)],
    "particles": [0.0, 0.0, HEIGHT / 2], "construction": [0.0, 0.0, HEIGHT / 2],
    "unlocked": [k for k, v in plans.items() if v["unlocked"]],
    "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged plasma warhead: {len(cs)} components, top {top:.3f} m, {cells} cells, triangles {triangles}, plans "
      f"{ {k: v['levels'] for k, v in plans.items()} } -> {OUT}")
