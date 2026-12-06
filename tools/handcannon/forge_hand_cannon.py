# Forges the Hand Plasma Cannon (sdkmod/LASER/Assets/HandPlasmaCannon): the game's rocket launcher (CharacterTools/RocketLauncher,
# its meshes, UVs and material from the Mod SDK's copy of the game's content) made a plasma cannon, so the game's hands, sight
# and reload fit it as they fit the launcher; and the plasma cell it takes (the launcher's magazine: on top of the cannon,
# in the left hand while it charges).
#
#   blender --background --factory-startup --python tools/handcannon/forge_hand_cannon.py -- <out folder> [--sdk <Mod SDK>] [--preview <folder>]
#
# The cannon: the launcher whole, and
#   - out of its mouth an emitter: a chrome collar, a dark shroud wound with three glowing coil rings and four chrome rails,
# a chrome muzzle ring; in it (the user: "lets put an oculus into the hand-held plasma cannon barrel on the
#     front") the Plasma Cannon's oculus (tools/ftlitflower.py), half its size and still, in a dark socket down the shroud (the
#     model's Barrel dummy just ahead of its pupil: where the orb leaves);
#   - over its rear tube and the cage round it a radiator jacket (dark, ringed with fins, glowing between them);
# - on its rear bell (the user: "touch up the back of the hand-held plasma cannon, add a smaller chrome metal
#     riveted back plate, like we have on the 2.5m plasma cannon turret"; a glowing vent was deep in it) the turrets' back
#     (tools/ftrear.py), smaller: a dark cap with six hex bolts round its face, a chrome plate with a chamfered edge, a boss
#     in its middle, twelve domed rivets on dark washers round its rim;
#   - on its left side, behind the launcher's sight, a charging handle: a chrome knob in a dark slot (layout.json's handle).
# The cell: a glowing core in a cage of dark bars held by chrome rings, a chrome front cap with a contact, a dark rear cap.
# The glowing parts are on PlasmaGlow (the Plasma Cannon's own glow material, make_plasma_cannon.py: its picture is full green
# across its middle, so their UVs sit there).
# Coordinates: Blender, metres: x the cannon's front, y up (from the grip to the tube), z across; FBX written with the axes
# the game reads (model space (x, z, -y)), the launcher's origin (the right hand's weapon pin) kept.
# Writes HandPlasmaCannon.fbx (+ _LOD1..), HandPlasmaCannon_collision.gltf, HandPlasmaCell.fbx (+ _LOD1..),
# HandPlasmaCell_collision.gltf, HandPlasmaCannon_800.png and HandPlasmaCell_200.png (icons), tools/handcannon/layout.json.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ftlitflower  # noqa: E402  (the Plasma Cannon's oculus)
import ftbowl # noqa: E402 (its oculus: the Cruiser Turret's terraced Mandelbrot bowl)
import ftrear  # noqa: E402  (the turrets' riveted back plate: its sizes)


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
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")
os.makedirs(OUT, exist_ok=True)
VANILLA = os.path.join(SDK, "GameData", "Vanilla", "Assets")
RL = ("CharacterTools", "RocketLauncher", "Models", "RocketLauncher")
RL_TEXTURE = ("CharacterTools", "RocketLauncher", "Materials", "LOD0", "RocketLauncher_albedo.png")
GUN, CELL = "HandPlasmaCannon", "HandPlasmaCell"
GLOW, DARK, CHROME, METAL = "PlasmaGlow", "PaintedMetalDarker", "Chrome", "BrushedMetal"   # (BrushedMetal: the oculus's petals' walls)
GLOW_U = 0.42                    # (where the glow's picture is full: ftglow.FULL)

# the launcher's tube (x along it; its axis this far up from the grip, on the middle)
AXIS = 0.2088
MOUTH = 0.432                    # its front
MAGAZINE = (-0.10746413, 0.24877574)   # where its magazine sits (x, up): the cell's middle (its model's origin)
# the emitter (x)
COLLAR = (0.426, 0.452, 0.113)   # from, to, radius
SHROUD = (0.452, 0.600, 0.086)
COILS = ((0.482, 0.522, 0.562), 0.0885, 0.0078)   # where, their radius, their tube's
RAILS = (0.452, 0.600, 0.091, 0.012)              # from, to, out to, square
MUZZLE = (0.600, 0.628, 0.093, 0.064)             # from, to, outer, inner radius
# the oculus in the muzzle: the Plasma Cannon's at half its size (its orb 5.4 cm round), its front a fifth of it out of the
# muzzle ring (as the turret's out of its bell), its axle along the cannon; the dark socket round it down the shroud, the
# muzzle ring's bore, to a floor behind it
OCULUS_SCALE = 0.5
OCULUS_R = ftlitflower.R * OCULUS_SCALE
OCULUS_X = round(MUZZLE[1] - 0.8 * OCULUS_R, 4)   # its middle
OCULUS_EDGE = 80.0               # its pattern out to here (degrees from its front): the socket hides the rest
OCULUS_LEVELS = (1, 3, 4)        # (ftbowl's levels at the cannon's first three: its middle grid near, a hand gun's oculus is small)
SOCKET_FLOOR = round(OCULUS_X - ftlitflower.AXLE[1] * OCULUS_SCALE + 0.004, 4)   # (its axle's stub 4 mm into it)
BARREL = round(OCULUS_X + ftlitflower.PUPIL_TIP * OCULUS_SCALE + 0.003, 4)       # the Barrel dummy (x): just ahead of its pupil
# the rear: a radiator jacket over the launcher's thin rear tube and its cage
JACKET = (-0.790, -0.565, 0.090)                  # from, to, radius (the cage reaches 0.085)
RING_FINS = (7, 0.113, 0.005)                     # fins round it: how many, out to, thickness
JACKET_GLOW = 0.0905                              # the glowing bands between them (their radius)
# its back plate on the rear bell: ftrear's (the Ion Cannon's) at REAR_K its size across, its rivets, washers, bolts and
# thicknesses at REAR_SMALL of theirs; the cap CAP_DEPTH out of the bell (its front 2 mm into it)
BELL = (-0.9125, 0.053, 0.096, 0.1077)            # the launcher's rear bell: its face (x), its rim's inside and outside, the bell
REAR_K, REAR_SMALL, CAP_DEPTH = 0.5, 0.6, 0.012
# the charging handle: a knob on the tube's left side (-z), behind the launcher's sight, in a slot it's pulled back
# along (the reload's last move, make_hand_clips.py); its knob stays put (nothing in the game moves a hand gun's part on reload)
HANDLE = dict(x=-0.05, ang=-98.0, surface=0.0855, stem=(0.006, 0.116), head=(0.0145, 0.134), pull=0.05, slot=(0.022, 0.008))
# the cell (its own space: x along it, y up, z across; its middle at the magazine's place)
CELL_CORE = (-0.100, 0.092, 0.046)
CELL_BARS = (-0.100, 0.092, 0.056, 6, 0.017)      # from, to, at radius, how many, width
CELL_RINGS = ((-0.062, 0.0, 0.062), 0.064, 0.0055)
CELL_FRONT = (0.092, 0.114, 0.069)                # front cap: from, to, radius
CELL_NUB = (0.114, 0.128, 0.024)
CELL_REAR = (-0.128, -0.100, 0.069)
COLOURS = {"RocketLauncher": (0.42, 0.44, 0.40, 1), DARK: (0.09, 0.09, 0.10, 1), CHROME: (0.85, 0.86, 0.88, 1),
           METAL: (0.6, 0.6, 0.62, 1), GLOW: (0.03, 1.0, 0.08, 1)}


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


def launcher(level):
    return import_game(RL, "RocketLauncher" + ("" if level == 0 else f"_LOD{level}") + ".fbx")


# ---------------------------------------------------------------------------------------------------- our own shapes
def box_uv(bm, scale=2.0):
    """UVs projected from the box's sides (the game's painted metals tile: 0.5 m a repeat)."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            co = lp.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            lp[uv].uv = (u * scale, v * scale)


def glow_uv(bm):
    """The glow's UVs: all in the middle of its picture, where it is full green."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (GLOW_U + 0.02 * co.z, 0.5 + 0.02 * co.x)


def make(name, bm, material, smooth=False):
    if all(e.is_manifold for e in bm.edges):   # (closed: outward; a single disc keeps the way it was made)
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


def at(x, r, ang, axis=AXIS):
    """A point r from the line along x (axis up, on the middle) at angle ang (degrees, from up toward +z)."""
    a = math.radians(ang)
    return (x, axis + r * math.cos(a), r * math.sin(a))


def cylinder(x0, x1, r, segs, axis=AXIS):
    return loft([[at(x, r, 360 * i / segs, axis) for i in range(segs)] for x in (x0, x1)])


def annulus(x0, x1, outer, inner, segs, axis=AXIS):
    """A thick ring (a pipe's end): outside, front face, inside, back face."""
    bm = bmesh.new()
    rings = [[bm.verts.new(at(x, r, 360 * i / segs, axis)) for i in range(segs)] for x, r in ((x0, outer), (x1, outer), (x1, inner), (x0, inner))]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return bm


def disc(x, r, segs, axis=AXIS, back=False):
    bm = bmesh.new()
    vs = [bm.verts.new(at(x, r, 360 * i / segs, axis)) for i in range(segs)]
    bm.faces.new(vs[::-1] if back else vs)
    return bm


def torus(x, big, small, segs, sides, axis=AXIS):
    """A ring round the line, in the plane across it at x."""
    stations = []
    for i in range(segs):
        a = math.radians(360 * i / segs)
        centre = Vector((x, axis + big * math.cos(a), big * math.sin(a)))
        out = Vector((0, math.cos(a), math.sin(a)))
        stations.append([tuple(centre + small * (math.cos(math.radians(360 * k / sides)) * out
                                                 + math.sin(math.radians(360 * k / sides)) * Vector((1, 0, 0)))) for k in range(sides)])
    bm = loft(stations + [stations[0]], caps=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    return bm


def bar(x0, x1, r, ang, width, depth, axis=AXIS):
    """A square bar along x, its middle r from the line at angle ang, width across, depth outward."""
    a = math.radians(ang)
    out = Vector((0, math.cos(a), math.sin(a)))
    side = Vector((0, -math.sin(a), math.cos(a)))
    c = Vector((0, axis, 0)) + r * out
    corners = [c + side * (s * width / 2) + out * (t * depth / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return loft([[tuple(Vector((x, 0, 0)) + p) for p in corners] for x in (x0, x1)])


def fin(x0, x1, r0, r1, ang, thick, axis=AXIS):
    """A thin plate standing out from the line at angle ang, from r0 to r1."""
    a = math.radians(ang)
    out = Vector((0, math.cos(a), math.sin(a)))
    side = Vector((0, -math.sin(a), math.cos(a)))
    base = Vector((0, axis, 0))
    pts = [base + out * r + side * (s * thick / 2) for r, s in ((r0, -1), (r1, -1), (r1, 1), (r0, 1))]
    return loft([[tuple(Vector((x, 0, 0)) + p) for p in pts] for x in (x0, x1)])


def rod(p0, p1, r, segs, caps=True):
    """A round rod from p0 to p1."""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    ring = [u * (r * math.cos(math.tau * i / segs)) + v * (r * math.sin(math.tau * i / segs)) for i in range(segs)]
    return loft([[tuple(c + p) for p in ring] for c in (a, b)], caps=caps)


def cone(p0, p1, r0, r1, segs, caps=(True, True), inward=False):
    """A round solid from p0 (r0 round) to p1 (r1 round): a rod or a frustum; caps: its ends closed (p0's, p1's); inward: its
    side facing in (a socket's wall). Its first side's middle up from the line, as at()'s."""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    u = (up - d * up.dot(d)).normalized()
    v = d.cross(u)
    bm = bmesh.new()
    rings = [[bm.verts.new(c + (u * math.cos(math.tau * i / segs) + v * math.sin(math.tau * i / segs)) * r) for i in range(segs)]
             for c, r in ((a, r0), (b, r1))]
    for i in range(segs):
        j = (i + 1) % segs
        q = (rings[0][i], rings[0][j], rings[1][j], rings[1][i])
        bm.faces.new(q[::-1] if inward else q)
    if caps[0]:
        bm.faces.new(rings[0][::-1])
    if caps[1]:
        bm.faces.new(rings[1])
    return bm


def handle_parts(level):
    """The charging handle: its slot, the knob's stem and its head."""
    h = HANDLE
    segs = (16, 6)[level]
    x, ang = h["x"], h["ang"]
    return [("HandleSlot", bar(x - h["pull"] - 0.025, x + 0.02, h["surface"] + h["slot"][1] / 2 - 0.002, ang, h["slot"][0], h["slot"][1]), DARK, False),
            ("HandleStem", rod(at(x, h["surface"] - 0.002, ang), at(x, h["stem"][1], ang), h["stem"][0], segs, caps=False), CHROME, True),
            ("HandleKnob", rod(at(x, h["stem"][1], ang), at(x, h["head"][1], ang), h["head"][0], segs), CHROME, True)]


def rear_reach(objs):
    """How far the launcher's rear tube and its cage reach out from the line, where the jacket goes."""
    r = max((math.hypot(v.co.y - AXIS, v.co.z) for o in objs for v in o.data.vertices if JACKET[0] < v.co.x < JACKET[1]), default=0.0)
    if not 0.04 < r < JACKET[2] - 0.002:
        raise SystemExit(f"forge: the launcher's rear isn't as it was (it reaches {r:.3f} m from its line): look at it")
    return r


def fin_places():
    n = RING_FINS[0]
    return [JACKET[0] + 0.015 + (JACKET[1] - JACKET[0] - 0.03) * i / (n - 1) for i in range(n)]


def socket_parts(level):
    """The oculus's socket: the muzzle ring's bore on down the shroud, dark, to its floor."""
    segs = (40, 10, 6)[level]
    return [("Socket", cone(at(MUZZLE[0], 0.0, 0), at(SOCKET_FLOOR, 0.0, 0), MUZZLE[3], MUZZLE[3], segs, caps=(False, False), inward=True), DARK, True),
            ("SocketFloor", disc(SOCKET_FLOOR, MUZZLE[3], segs), DARK, False)]


def rear_parts(level):
    """The back plate on the rear bell (ftrear's, smaller): the dark cap and its bolts, the chamfered chrome plate, its boss,
    the rivets on their washers (the nearest level); the cap and plate (the next); the cap's back (the third)."""
    k, small = REAR_K, REAR_SMALL
    face = BELL[0] - CAP_DEPTH                     # (the cap's back face)
    cr = ftrear.CAP[0] * k
    if level == 2:
        return [("RearCap", disc(face, cr, 6, back=True), DARK, False)]
    segs = (40, 10)[level]
    pr, pt, pc = ftrear.PLATE[0] * k, ftrear.PLATE[1] * small, ftrear.PLATE[2] * small
    parts = [("RearCap", cone(at(face, 0.0, 0), at(BELL[0] + 0.002, 0.0, 0), cr, cr, segs, caps=(True, False)), DARK, True),
             ("RearPlate", cone(at(face - pt, 0.0, 0), at(face, 0.0, 0), pr - pc, pr, segs, caps=(True, False)), CHROME, True)]
    if level:
        return parts
    back = face - pt                               # (the plate's back face)
    br, bh, bc = ftrear.BOSS[0] * k, ftrear.BOSS[1] * small, ftrear.BOSS[2] * small
    parts.append(("RearBoss", cone(at(back - bh, 0.0, 0), at(back, 0.0, 0), br - bc, br, 24, caps=(True, False)), CHROME, True))
    n, rr, foot, tip, rh, wr, wt = ftrear.RIVETS
    foot, tip, rh, wr, wt = (v * small for v in (foot, tip, rh, wr, wt))
    for j in range(n):
        ang = 360 * (j + 0.5) / n
        parts.append((f"RearWasher{j}", cone(at(back - wt, rr * k, ang), at(back + 0.0005, rr * k, ang), wr, wr, 8, caps=(True, False)), DARK, True))
        parts.append((f"RearRivet{j}", cone(at(back - wt - rh, rr * k, ang), at(back - wt + 0.0003, rr * k, ang), tip, foot, 8, caps=(True, False)), CHROME, True))
    n, rb, bolt_r, bolt_h = ftrear.BOLTS
    for j in range(n):
        ang = 360 * j / n
        parts.append((f"RearBolt{j}", cone(at(face - bolt_h * small, rb * k, ang), at(face + 0.0005, rb * k, ang), bolt_r * small, bolt_r * small, 6,
                                         caps=(True, False)), CHROME, False))
    return parts


def plasma_parts(level):
    """Our parts at a level (0 finest): (name, bmesh, material, smooth). (The third level: the launcher's own leaves room
    for an open six-sided shroud, the socket's floor and the back plate's cap only.)"""
    if level == 2:
        return [("Shroud", loft([[at(x, SHROUD[2], 60 * i) for i in range(6)] for x in (COLLAR[0], MUZZLE[1])], caps=False), DARK, False),
                ("SocketFloor", disc(SOCKET_FLOOR, SHROUD[2], 6), DARK, False)] + rear_parts(2)
    segs = (40, 10)[level]
    small = 10
    parts = [("Collar", cylinder(COLLAR[0], COLLAR[1], COLLAR[2], segs), CHROME, True),
             ("Shroud", cone(at(SHROUD[0], 0.0, 0), at(SHROUD[1], 0.0, 0), SHROUD[2], SHROUD[2], segs, caps=(False, False)), DARK, True),
             ("Muzzle", annulus(MUZZLE[0], MUZZLE[1], MUZZLE[2], MUZZLE[3], segs), CHROME, True)]
    parts += socket_parts(level) + rear_parts(level)
    parts += [("Jacket", cylinder(JACKET[0], JACKET[1], JACKET[2], segs), DARK, True)]
    xs = fin_places()
    if level == 0:
        parts += [(f"Coil{i}", torus(x, COILS[1], COILS[2], segs, small), GLOW, True) for i, x in enumerate(COILS[0])]
        parts += [(f"Rail{i}", bar(RAILS[0], RAILS[1], RAILS[2] - RAILS[3] / 2, 45 + 90 * i, RAILS[3], RAILS[3]), CHROME, False) for i in range(4)]
        parts += [(f"Fin{i}", annulus(x - RING_FINS[2] / 2, x + RING_FINS[2] / 2, RING_FINS[1], JACKET[2] - 0.001, segs), DARK, True)
                  for i, x in enumerate(xs)]
        parts += [(f"Glow{i}", cylinder(a + 0.008, b - 0.008, JACKET_GLOW, segs), GLOW, False)
                  for i, (a, b) in enumerate(zip(xs, xs[1:])) if i % 2 == 0]
    else:   # (further off: the coils as glowing bands, no rails or fins)
        parts += [(f"Coil{i}", cylinder(x - COILS[2], x + COILS[2], COILS[1] + 0.002, segs), GLOW, False) for i, x in enumerate(COILS[0])]
    return parts + handle_parts(level)


def oculus_objects(level):
    """The oculus at one of its levels in the muzzle, its axle along the cannon (its own +y ahead): the Cruiser's
    terraced bowl (ftbowl; the user: "give ... the hand-held plasma cannon ... the same new oculus that we did for the 10m cruiser
    turret"), its rim in the muzzle ring, its terraces glowing with the picture (ftbowl.MANDEL)."""
    turn = Matrix.Translation((OCULUS_X, AXIS, 0.0)) @ Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Scale(OCULUS_SCALE, 4)
    objs = []
    for name, material, me in ftbowl.meshes(level, (0.0, 0.0, 0.0), GLOW, edge=OCULUS_EDGE):
        me.transform(turn)
        me.materials.append(mat(material))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs


def cannon(level, count):
    clear()
    objs = launcher(level)
    if level == count - 1:
        return objs
    for name, bm, material, smooth in plasma_parts(min(level, 2)):
        objs.append(make(name, bm, material, smooth))
    return objs + oculus_objects(OCULUS_LEVELS[min(level, 2)])


def cell(level, count):
    """The cell at a level of count (its middle at the origin)."""
    clear()
    return cell_parts(level, count)


def cell_parts(level, count):
    objs = []
    if level == count - 1:   # (its outline: a glowing six-sided prism)
        objs.append(make("Cell", cylinder(CELL_REAR[0], CELL_NUB[1], CELL_FRONT[2], 6, axis=0), GLOW))
        return objs
    segs = (32, 12)[min(level, 1)]
    small = (8, 4)[min(level, 1)]
    objs.append(make("Core", cylinder(CELL_CORE[0], CELL_CORE[1], CELL_CORE[2], segs, axis=0), GLOW, True))
    x0, x1, r, n, w = CELL_BARS
    objs += [make(f"Bar{i}", bar(x0, x1, r, 360 * i / n, w, w * 0.7, axis=0), DARK) for i in range(n)]
    xs, big, tube = CELL_RINGS
    objs += [make(f"Ring{i}", torus(x, big, tube, segs, small, axis=0), CHROME, True) for i, x in enumerate(xs)]
    objs.append(make("FrontCap", cylinder(CELL_FRONT[0], CELL_FRONT[1], CELL_FRONT[2], segs, axis=0), CHROME, True))
    objs.append(make("Nub", cylinder(CELL_NUB[0], CELL_NUB[1], CELL_NUB[2], max(8, segs // 2), axis=0), CHROME, True))
    objs.append(make("RearCap", cylinder(CELL_REAR[0], CELL_REAR[1], CELL_REAR[2], segs, axis=0), DARK, True))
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


def forge_model(key, fname, build, levels_made):
    objs = build(0, 4)
    lo, hi = bounds(objs)
    count, limits, surface = sdk_plan(lo, hi, triangles_of(objs))
    if count not in levels_made:
        raise SystemExit(f"forge: the SDK would want {count} levels of {fname}, not the {levels_made} this forge makes")
    objs = build(0, count)
    export_fbx(os.path.join(OUT, fname + ".fbx"))
    levels_t, levels_m = [triangles_of(objs)], {"0": materials_of(objs)}
    for lod in range(1, count):
        objs = build(lod, count)
        export_fbx(os.path.join(OUT, f"{fname}_LOD{lod}.fbx"))
        t, m = triangles_of(objs), materials_of(objs)   # (a level over the SDK's limit: unlocked in its meta, make_hand_cannon.py)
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


clear()
TUBE_R = rear_reach(launcher(0))
forge_model("gun", GUN, cannon, (3, 4))
forge_model("cell", CELL, cell, (2, 3))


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
        "asset": {"generator": "L.A.S.E.R forge_hand_cannon.py", "version": "2.0"},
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


clear()
outline = [tuple(v.co) for o in launcher(plans["gun"]["count"] - 1) for v in o.data.vertices]
outline += [at(x, MUZZLE[2], 360 * i / 8) for i in range(8) for x in (COLLAR[0], MUZZLE[1])]
outline += [at(BELL[0] - CAP_DEPTH, ftrear.CAP[0] * REAR_K, 360 * i / 8) for i in range(8)] + [at(BARREL - 0.003, 0.0, 0)]   # (the back plate's cap, the oculus's pupil)
pts, tri = hull(outline)
write_gltf(os.path.join(OUT, GUN + "_collision.gltf"), [("Outline", pts, tri)])
gun_points = len(pts)
clear()
pts, tri = hull([at(x, CELL_FRONT[2], 360 * i / 8, axis=0) for i in range(8) for x in (CELL_REAR[0], CELL_NUB[1])])
write_gltf(os.path.join(OUT, CELL + "_collision.gltf"), [("Outline", pts, tri)])


# --------------------------------------------------------------------------------------------- the icons (and preview)
def look_materials():
    """The materials as they look in the game, near enough for the icons: the launcher's own texture on its parts."""
    tex = bpy.data.images.load(game_file(RL_TEXTURE[:-1], RL_TEXTURE[-1]))
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")
        col = COLOURS.get(m.name, (0.5, 0.5, 0.5, 1))
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = {CHROME: 1.0, DARK: 0.3, METAL: 0.9}.get(m.name, 0.6)
        b.inputs["Roughness"].default_value = {CHROME: 0.12, DARK: 0.5, METAL: 0.3}.get(m.name, 0.45)
        if m.name == "RocketLauncher":
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = tex
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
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


def upright():
    """The scene turned so the cannon stands as held (up is Blender's z) for the renders."""
    for o in meshes():
        o.matrix_world = Matrix.Rotation(math.radians(90), 4, "X") @ o.matrix_world


cannon(0, plans["gun"]["count"])
for o in cell_parts(0, plans["cell"]["count"]):   # (seated on it, as it comes)
    o.location = (MAGAZINE[0], MAGAZINE[1], 0)
bpy.context.view_layer.update()
upright()
look_materials()
centre = Vector((-0.12, 0.0, 0.18))
# as the game's launcher icon: from its left, ahead and a little above, the muzzle to the right
render(os.path.join(OUT, GUN + "_800.png"), 800, (0.55, -1.6, 0.35), centre, 1.75)
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    for name, frm, tgt, ortho in (("side", (0, -2, 0), centre, 1.7), ("emitter", (0.9, -1.0, 0.4), Vector((0.53, 0, 0.21)), 0.45),
                                  ("rear", (-1.2, -0.9, 0.3), Vector((-0.7, 0, 0.21)), 0.55), ("top", (0, -0.001, 2), centre, 1.7),
                                  ("muzzle", (1.2, -0.25, 0.1), Vector((0.6, 0, 0.21)), 0.26), ("back", (-1.2, -0.3, 0.15), Vector((-0.92, 0, 0.21)), 0.26)):
        render(os.path.join(PREVIEW, f"hand_{name}.png"), 900, frm, tgt, ortho, transparent=False)
cell(0, plans["cell"]["count"])
upright()
look_materials()
render(os.path.join(OUT, CELL + "_200.png"), 200, (0.45, -0.9, 0.5), Vector((0, 0, 0)), 0.36)
if PREVIEW:
    render(os.path.join(PREVIEW, "hand_cell.png"), 600, (0.45, -0.9, 0.5), Vector((0, 0, 0)), 0.36, transparent=False)

layout = {
    "barrel": [BARREL, 0.0, -AXIS],                      # game model space (x, z, -y): where the orb leaves
    "magazine": [MAGAZINE[0], 0.0, -MAGAZINE[1]],        # where the cell sits on the cannon (the launcher's magazine's place)
    "handle": {"knob": [round(v, 4) for v in (lambda p: (p[0], p[2], -p[1]))(at(HANDLE["x"], (HANDLE["stem"][1] + HANDLE["head"][1]) / 2, HANDLE["ang"]))],
               "out": [round(v, 4) for v in (lambda a: (0.0, math.sin(a), -math.cos(a)))(math.radians(HANDLE["ang"]))],
               "pull": HANDLE["pull"]},                  # its knob's middle and the way it stands out (game model space), how far it's pulled
    "materials": mats, "triangles": tris, "plans": plans, "collider_points": gun_points, "rear_tube_radius": round(TUBE_R, 4),
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
for line in report.values():
    print("forge:", line)
print(f"forged hand plasma cannon: barrel {layout['barrel']}, rear tube {TUBE_R:.3f} m, collider points {gun_points} -> {OUT}")
