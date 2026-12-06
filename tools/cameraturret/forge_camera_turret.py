# Forges the L.A.S.E.R Camera Turret: a 0.5 m block, the turrets' camera (ftcamera, at the Gatling Turret's own
# size) on a small pan-and-tilt mount. The game has no camera block yet (the Mod SDK's Blocks/Camera is a model only), so it is a
# turret without a gun: picked on a cockpit's toolbar, its view looks through the lens and turns with the mouse while the
# ship's keys still fly the ship (make_camera_turret.py).
#
#   blender --background --factory-startup --python tools/cameraturret/forge_camera_turret.py -- <out folder> [--preview <folder>] [--sdk <Mod SDK>]
#
# Parts: the base (a round mount plate, a bearing column), S1 (a yoke: a bar on the bearing, two arms up to the trunnions)
# turning about the vertical, S2 (the camera pod on chrome trunnions) tipping about its axis. Every turning point stays within
# SWEEP of the pivot, so the pod turns freely between the arms and over the bar.
# Writes CameraTurret (the base), _S1, _S2, _Fractured, _Deformed .fbx (+ LODs), the collision .gltf files, the icon and
# tools/cameraturret/layout.json. Blender axes: +Y forward, +Z up, the block's middle the origin; S1 and S2 round the pivot.
import base64
import json
import math
import os
import struct
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, TOOLS)
import ftcamera  # noqa: E402  (the turrets' shared camera)
import ftdecal   # noqa: E402  (the game's own decals)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = SDK_ARG = None
for flag in ("--preview", "--sdk"):
    if flag in argv:
        i = argv.index(flag)
        if flag == "--preview":
            PREVIEW = os.path.abspath(argv[i + 1])
        else:
            SDK_ARG = argv[i + 1]
        del argv[i:i + 2]
STEM = "CameraTurret"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")

BLOCK_HALF = 0.25
BOTTOM = -BLOCK_HALF
# the camera: the Gatling Turret's own size (scale 1), its lens LENS ahead of and over the pivot, so the pod's middle is on it
CAMERA_SCALE = 1.0
LENS = Vector((0, 0.085, 0.015))
SWEEP = 0.165                   # every tipping point within this of the pivot (the pod's reach is 0.144: checked)
PLATE = (0.15, BOTTOM, BOTTOM + 0.022)        # the mount plate: radius, from, to
COLUMN = (0.05, PLATE[2], BOTTOM + 0.045)     # the bearing column on it: radius, from, to
BAR = (0.126, 0.04, 0.015)                    # the yoke's bar: half length, half depth, height (on the column)
PIVOT = Vector((0, 0, COLUMN[2] + BAR[2] + SWEEP))
ARM_X, ARM_T, ARM_D = 0.115, 0.022, 0.07      # the arms: their middle (|x|), thickness, depth
ARM_TOP = 0.035                               # how far over the pivot they reach (rounded)
TRUNNION = (0.022, 0.082)                     # the chrome trunnions: radius, from |x| (the pod's side) out past the arms
MUZZLE = round(LENS.y + 0.03, 4)              # where its (empty) shots leave and its view sits: just ahead of the glass
INTACT = "Fracture_04"
PIECES = ["Fracture_01", "Fracture_02"]   # base; yoke and camera (the SDK allows 1 for its size, but builds no
#                                          breakable collider from 1: make_camera_turret.py unlocks the limit)
CRITICAL = list(PIECES)
LEVELS = [32, 16, 8, 6]
BEVEL = [3, 2, 1, 0]
P, D, CH, LENSM, GLASS = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "CameraLens", "CameraGlass"

COLOURS = {P: (0.55, 0.58, 0.62, 1), D: (0.13, 0.135, 0.145, 1), CH: (0.85, 0.86, 0.88, 1), LENSM: (0.05, 0.08, 0.12, 1),
           GLASS: (0.5, 0.6, 0.7, 1), "AtlasDecal_Parts02": (0.3, 0.3, 0.32, 1), "AtlasDecal_Stickers02": (0.85, 0.85, 0.8, 1)}


def find_sdk_folder():
    if SDK_ARG:
        return SDK_ARG
    from fttools import find_sdk
    p = find_sdk()
    if not p:
        raise SystemExit("forge: the Mod SDK wasn't found (its copy of the game's decals is needed): pass --sdk <folder>")
    return str(p)


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name.replace("_Subpart", ""), (0.5, 0.5, 0.5, 1))
    return m


class C:
    """A component: name, builder, material, part (base, s1, s2), fracture piece, the last detail level it's in (and the
    first), custom properties."""
    def __init__(self, name, build, material, part, piece, keep=3, props=None, first=0):
        self.name, self.build, self.material, self.part, self.piece, self.keep = name, build, material, part, piece, keep
        self.props, self.first = props or {}, first


# --------------------------------------------------------------------------------------------------------- shapes
def new_verts(bm, before):
    return [v for v in bm.verts if v not in before]


def round_edges(bm, vs, radius, segs):
    if radius <= 0 or segs <= 0:
        return []
    edges = list({e for v in vs for e in v.link_edges})
    return bmesh.ops.bevel(bm, geom=edges + list(vs), offset=radius, segments=segs, profile=0.5, affect="EDGES",
                           clamp_overlap=True)["faces"]


def rbox(center, size, radius=0.0):
    """A box with rounded edges."""
    def b(bm, segs, bevel):
        before = set(bm.verts)
        vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        for v in vs:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        smooth = round_edges(bm, vs, min(radius, min(size) * 0.45), bevel)
        bmesh.ops.translate(bm, vec=Vector(center), verts=new_verts(bm, before))
        return smooth
    return b


def cyl(center, radius, depth, radius2=None, axis="Z", min_segs=6, mult=1.0):
    """A cylinder (or cone) along Z or X."""
    def b(bm, segs, bevel):
        before = set(bm.verts)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=max(min_segs, int(segs * mult)), radius1=radius,
                              radius2=radius if radius2 is None else radius2, depth=depth)
        vs = new_verts(bm, before)
        if axis == "X":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        vset = set(vs)
        return [f for f in bm.faces if len(f.verts) == 4 and f.verts[0] in vset]
    return b


def torus(center, R, r, axis="Z"):
    """A ring of round section: its middle circle R about an axis through center."""
    def b(bm, segs, bevel):
        n, sides = max(12, segs * 2), (8 if segs >= LEVELS[0] else 6 if segs >= LEVELS[1] else 4)
        before = set(bm.verts)
        rings = []
        for i in range(n):
            a = 2 * math.pi * i / n
            out = Vector((math.cos(a), math.sin(a), 0))
            rings.append([bm.verts.new(out * (R + r * math.cos(2 * math.pi * k / sides)) + Vector((0, 0, r * math.sin(2 * math.pi * k / sides))))
                          for k in range(sides)])
        faces = []
        for i in range(n):
            r0, r1 = rings[i], rings[(i + 1) % n]
            for k in range(sides):
                faces.append(bm.faces.new([r0[k], r1[k], r1[(k + 1) % sides], r0[(k + 1) % sides]]))
        vs = new_verts(bm, before)
        if axis == "X":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return faces
    return b


def prism(profile, x0, x1, radius=0.0):
    """A shape whose side (y, z points round it) runs from x0 to x1, its edges rounded."""
    def b(bm, segs, bevel):
        before = set(bm.verts)
        a = [bm.verts.new((x0, y, z)) for y, z in profile]
        c = [bm.verts.new((x1, y, z)) for y, z in profile]
        bm.faces.new(a)
        bm.faces.new(list(reversed(c)))
        for i in range(len(profile)):
            j = (i + 1) % len(profile)
            bm.faces.new([a[i], a[j], c[j], c[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return round_edges(bm, new_verts(bm, before), radius, bevel)
    return b


def lathe(runs, center=(0, 0, 0)):
    """A shape turned about the vertical axis through center: runs of (r, z) points up its outside; smooth within a run."""
    def b(bm, segs, bevel):
        n = max(8, segs)
        smooth = []
        for run in runs:
            rings = [[bm.verts.new((r * math.cos(2 * math.pi * j / n) + center[0], r * math.sin(2 * math.pi * j / n) + center[1], z + center[2]))
                      for j in range(n)] for r, z in run]
            for r0, r1 in zip(rings, rings[1:]):
                for j in range(n):
                    k = (j + 1) % n
                    smooth.append(bm.faces.new([r0[j], r0[k], r1[k], r1[j]]))
        return smooth
    return b


def frame(normal, right=None):
    n = Vector(normal).normalized()
    r = Vector(right) if right is not None else Vector((0, 0, 1)).cross(n)
    if r.length < 1e-6:
        r = Vector((1, 0, 0))
    r = (r - n * r.dot(n)).normalized()
    return r, n.cross(r), n


def decal(name, centre, normal, right=None, scale=1.0, lift=0.0006):
    """One of the game's decals (ftdecal.CATALOGUE) laid flat on a face; its material is the piece's atlas."""
    piece = ftdecal.get(DECALS, name)
    r, _, n = frame(normal, right)
    faces = ftdecal.lay(piece, centre, n, r, scale, lift)

    def b(bm, segs, bevel):
        uvl = bm.loops.layers.uv.verify()
        for poly in faces:
            f = bm.faces.new([bm.verts.new(p) for p, _ in poly])
            for loop, (_, uv) in zip(f.loops, poly):
                loop[uvl].uv = uv
        return []
    b.own_uv = True
    b.material = piece["mat"]
    return b


def cam(build):
    """A camera part's build (ftcamera: (bm, segs), 48 its nearest) as the forge's."""
    def b(bm, segs, bevel):
        return build(bm, 48 if segs >= LEVELS[0] else segs)
    b.own_uv = getattr(build, "own_uv", False)
    return b


def arm_profile():
    """An arm's side (y, z in S1's space, round the pivot): up from the bar, its top round about the trunnion."""
    z0, h = BAR[2] - SWEEP - BAR[2], ARM_D / 2
    pts = [(-h, -SWEEP), (h, -SWEEP)]
    n = 8
    for i in range(n + 1):   # (the round top: a half circle of radius h over the pivot, raised to ARM_TOP)
        a = math.pi * i / n
        pts.append((h * math.cos(a), ARM_TOP - h + h * math.sin(a)))
    del z0
    return pts


# --------------------------------------------------------------------------------------------------------- the camera turret
def components():
    cs = []
    add = lambda *a, **k: cs.append(C(*a, **k))   # noqa: E731
    o = Vector((0, 0, 0))

    def dec(name, part, piece, *args, **kw):
        b = decal(*args, **kw)
        add(name, b, b.material, part, piece, 0)

    # ---- base: a round mount plate (its edge chamfered), a dark bearing column on it with a chrome ring, four screws
    r, z0, z1 = PLATE
    add("Plate", lathe([[(r - 0.01, z0), (r, z0 + 0.006), (r, z1 - 0.006), (r - 0.008, z1), (COLUMN[0], z1)]]), P, "base", "Fracture_01")
    add("PlateSole", cyl((0, 0, z0 + 0.001), r - 0.01, 0.002, min_segs=8), D, "base", "Fracture_01", 2)
    cr, c0, c1 = COLUMN
    add("Column", cyl((0, 0, (c0 + c1) / 2), cr, c1 - c0, min_segs=8), D, "base", "Fracture_01")
    add("ColumnRing", torus((0, 0, c1 - 0.004), cr + 0.002, 0.004), CH, "base", "Fracture_01", 2)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        dec(f"PlateScrew{k}", "base", "Fracture_01", "screw", (0.11 * math.cos(a), 0.11 * math.sin(a), z1 - 0.002), (0, 0, 1),
            (-math.sin(a), math.cos(a), 0), scale=0.3)
    dec("PlateLabel", "base", "Fracture_01", "label_serial", (0, -0.10, z1 - 0.003), (0, 0, 1), (1, 0, 0), scale=0.45)

    # ---- S1, the yoke (round the pivot): a bar on the column's bearing, two arms up to the trunnions, a chrome cap on each
    # arm's outside round the trunnion
    bz = -SWEEP - BAR[2]
    hx, hy, hz = BAR
    add("Bar", rbox((0, 0, bz + hz / 2), (2 * hx, 2 * hy, hz), 0.006), P, "s1", "Fracture_02")
    add("BarBearing", cyl((0, 0, bz + 0.002), COLUMN[0] + 0.006, 0.004, min_segs=8), CH, "s1", "Fracture_02", 2)
    for s in (-1, 1):
        x0, x1 = s * (ARM_X - ARM_T / 2), s * (ARM_X + ARM_T / 2)
        add(f"Arm{s}", prism(arm_profile(), min(x0, x1), max(x0, x1), 0.004), P, "s1", "Fracture_02")
        add(f"ArmCap{s}", cyl((s * (ARM_X + ARM_T / 2 + 0.003), 0, 0), 0.026, 0.006, axis="X", min_segs=8), CH, "s1", "Fracture_02", 2)
        dec(f"ArmScrew{s}", "s1", "Fracture_02", "screw", (s * (ARM_X + ARM_T / 2), 0, -0.10), (s, 0, 0), (0, s, 0), scale=0.28)

    # ---- S2, the camera (round the pivot): the turrets' pod at the Gatling's own size, no neck or foot (it hangs on its
    # trunnions), chrome trunnions through the arms, a dark boss on each side
    for name, build, material, keep, first in ftcamera.parts(LENS, CAMERA_SCALE, neck=0):
        add(name, cam(build), material, "s2", "Fracture_02", keep, first=first)
    bx = ftcamera.BODY[0] * CAMERA_SCALE
    tr, tx = TRUNNION
    for s in (-1, 1):
        add(f"Boss{s}", cyl((s * (bx + 0.004), 0, 0), 0.03, 0.008, axis="X", min_segs=8), D, "s2", "Fracture_02", 2)
        add(f"Trunnion{s}", cyl((s * (tx + ARM_X + ARM_T / 2 + 0.006) / 2, 0, 0), tr, ARM_X + ARM_T / 2 + 0.006 - tx, axis="X", min_segs=8),
            CH, "s2", "Fracture_02", 2)
    del o
    return cs


def outline(kind):
    """The last detail level of each model: one material, a few faces."""
    if kind == "base":
        return [C("OutlineBase", cyl((0, 0, (PLATE[1] + COLUMN[2]) / 2), PLATE[0], COLUMN[2] - PLATE[1], radius2=COLUMN[0], min_segs=8), D, "base", None)]
    if kind == "s1":
        return [C("OutlineS1", rbox((0, 0, -SWEEP / 2), (2 * (ARM_X + ARM_T / 2), ARM_D, SWEEP + BAR[2])), D, "s1", None)]
    if kind == "s2":
        return [C("OutlineS2", rbox((0, -0.015, 0), (0.17, 0.22, 0.17)), D, "s2", None)]
    return [C("OutlineBase", rbox((0, 0, (BOTTOM + PIVOT.z) / 2), (2 * PLATE[0], 2 * PLATE[0], PIVOT.z - BOTTOM)), D, "base", None)]


# ---------------------------------------------------------------------------------------------------- detail levels
def box_uv(bm, scale=0.5):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            co = loop.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            loop[uv].uv = (u * scale, v * scale)


def realise(c, level, offset=Vector((0, 0, 0)), rot=None, suffix="", group=None, props=None, dent=0.0):
    """The component as a mesh object; rot: turned about X (degrees) before offset (the camera tipped)."""
    me = bpy.data.meshes.new(c.name)
    bm = bmesh.new()
    i = min(level, len(LEVELS) - 1)
    smooth = c.build(bm, LEVELS[i], BEVEL[i] if level < len(LEVELS) else 0) or []
    for f in smooth:
        if f.is_valid:
            f.smooth = True
    if rot:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(rot), 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=offset, verts=bm.verts)
    own_uv = getattr(c.build, "own_uv", False)
    if dent > 0 and not own_uv:
        bm.normal_update()
        for v in bm.verts:
            d = noise.noise(v.co * 9.0 + Vector((3.1, 7.7, 1.3)))
            if d > 0.15:
                v.co -= v.normal * dent * (d - 0.15)
    bm.normal_update()
    if not own_uv:
        box_uv(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(c.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(c.material + suffix))
    for k, v in {**c.props, **(props or {})}.items():
        o[k] = v
    if group:
        o["Group"] = group
        o["ColliderMeshGroups"] = group
        o["ConstructionMeshPreset"] = "Default"
        o["ConstructionMeshType"] = "Default"
        o["ConstructionMeshVisibility"] = "AlwaysVisible"
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # (Blender writes centimetres; the SDK reads the raw numbers as metres)


FAR = len(LEVELS)


def build_level(kind, level, cs):
    """kind: base, s1, s2 (whole parts, each in its own space), fractured, deformed (the whole block in its pieces, the
    turning parts at rest, their materials _Subpart: hidden while the turning parts are there)."""
    clear()
    pieces = kind in ("fractured", "deformed")
    if level == FAR:
        props = {"Type": "Subpart"} if kind in ("s1", "s2") else None
        return [realise(c, level, group=None if pieces else INTACT, props=props) for c in outline(kind)]
    objs = []
    for c in cs:
        if level > c.keep or level < c.first or (not pieces and c.part != kind):
            continue
        turning = c.part != "base"
        if pieces:
            objs.append(realise(c, level, offset=PIVOT if turning else Vector((0, 0, 0)), suffix="_Subpart" if turning else "",
                                group=c.piece, props={"Type": "Subpart"} if turning else None, dent=0.004 if kind == "deformed" else 0.0))
        else:
            objs.append(realise(c, level, group=INTACT, props={"Type": "Subpart"} if turning else None))
    return objs


def triangles_of(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def bounds_box(objs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    return lo, hi


# the Mod SDK's detail-level limits (ModelLimitsChecker, decompiled): rows of triangle limits by the surface of the first
# level's bounding box, interpolated (broken models x1.83425)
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


# ---------------------------------------------------------------------------------------------------------- collision
def write_gltf(path, shapes):
    """shapes: (name, points (Blender space), triangles): convex colliders (MSFT_collision_primitives), Y up."""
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
    gltf = {"asset": {"generator": "L.A.S.E.R forge_camera_turret.py", "version": "2.0"},
            "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
            "extensions": {"MSFT_collision_primitives": {"colliders": colliders},
                           "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
            "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
            "nodes": nodes, "meshes": meshes, "accessors": accessors, "bufferViews": views,
            "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}]}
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
    vs = list(bm.verts)
    index = {v: i for i, v in enumerate(vs)}
    centre = sum((v.co for v in vs), Vector()) / max(1, len(vs))
    tris = []
    for f in bm.faces:
        a, b, c = (index[v] for v in f.verts)
        n = (f.verts[1].co - f.verts[0].co).cross(f.verts[2].co - f.verts[0].co)
        if n.dot(f.verts[0].co - centre) < 0:
            b, c = c, b
        tris += [a, b, c]
    out = [tuple(v.co) for v in vs]
    bm.free()
    return out, tris


def ring_points(r, z, n=8):
    return [(r * math.cos(2 * math.pi * (i + 0.5) / n), r * math.sin(2 * math.pi * (i + 0.5) / n), z) for i in range(n)]


def box_points(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


# -------------------------------------------------------------------------------------------------------- pictures
ICON_ELEVATION = 12


def render(path, size, offset, target=None, scale=0.5, background=None, elevation=ICON_ELEVATION):
    target = target or Vector((0, 0, -0.06))
    clear()
    for c in components():
        if c.first > 0:
            continue
        if c.part == "base":
            realise(c, 0)
        else:
            realise(c, 0, offset=PIVOT, rot=elevation if c.part == "s2" else None)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = scale
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = target + offset
    cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = background is None
    if background is not None:
        scene.world = bpy.data.worlds.new("World")
        scene.world.color = background
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    sh.show_cavity = sh.show_shadows = sh.show_specular_highlight = True
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


DECALS = ftdecal.load(find_sdk_folder())   # (the game's decal pieces, read once: each model in a fresh scene)

if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    for name, off, el in (("front", Vector((0.5, 0.9, 0.4)), ICON_ELEVATION), ("side", Vector((1.0, 0.0, 0.05)), 0),
                          ("back", Vector((-0.5, -0.9, 0.45)), 0), ("up", Vector((0.4, 0.8, 0.2)), 80), ("down", Vector((0.5, 0.8, 0.3)), -40)):
        render(os.path.join(PREVIEW, f"preview_{name}.png"), 900, off, background=(0.08, 0.08, 0.09), elevation=el)
    print("previews written to", PREVIEW)
    sys.exit(0)


# --------------------------------------------------------------------------------------------------------- the forge
os.makedirs(OUT, exist_ok=True)
cs = components()
names = {"base": STEM, "s1": f"{STEM}_S1", "s2": f"{STEM}_S2", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed"}
parts, materials, triangles, plans, piece_boxes = {}, {}, {}, {}, {}
for kind, base_name in names.items():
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
            raise SystemExit(f"forge: the {kind} model has no level under {limit} triangles for LOD{len(chosen)} (levels: {counts})")
        chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "counts": counts,
                   "size": [round(v, 4) for v in (hi - lo)]}
    for f in os.listdir(OUT):   # (stale levels of an earlier forge)
        if f.startswith(base_name + "_LOD") and f.endswith(".fbx"):
            os.remove(os.path.join(OUT, f))
    for lod, level in enumerate(chosen):
        objs = build_level(kind, level, cs)
        if not any(len(o.data.polygons) for o in objs):
            raise SystemExit(f"forge: the {kind} model's LOD{lod} is empty (the game's renderer asserts on that)")
        materials.setdefault(kind, {})[str(lod)] = sorted({s.material.name for o in objs for s in o.material_slots})
        triangles.setdefault(kind, []).append(triangles_of(objs))
        if lod == 0 and kind == "s2":   # (the camera tips freely: every point within SWEEP of the pivot about the X axis)
            sweep = max(math.hypot(v.co.y, v.co.z) for o in objs for v in o.data.vertices if abs(v.co.x) < ARM_X - ARM_T / 2)
            if sweep > SWEEP - 0.002:
                raise SystemExit(f"forge: the camera sweeps {sweep:.3f} m round its axis: it would hit the yoke's bar ({SWEEP})")
            plans[kind]["sweep"] = round(sweep, 4)
        if lod == 0 and kind in ("s1", "s2"):   # (inside the block at any turn)
            reach = max(math.hypot(v.co.x, v.co.y) for o in objs for v in o.data.vertices)
            top = max(v.co.length for o in objs for v in o.data.vertices) + PIVOT.z
            if reach > BLOCK_HALF - 0.003 or top > BLOCK_HALF - 0.003:
                raise SystemExit(f"forge: the {kind} model reaches past the block's face ({reach:.3f}, {top:.3f})")
        if lod == 0:
            parts[kind] = sorted({f"{o['Group']}-{s.material.name}" for o in objs if o.get("Group") for s in o.material_slots})
            if kind == "fractured":
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))

# collision (on the block: the turning parts have none of their own): the mount plate and column, and a ball round the
# pivot (it holds as the camera turns); the underside a mount face
pz = PIVOT.z
# (at most 33 points in all: the Mod SDK's limit for a block its size, which it reckons from the base model alone)
shapes = [("Mount", ring_points(PLATE[0], BOTTOM, 6) + ring_points(PLATE[0], PLATE[2], 6) + ring_points(COLUMN[0], COLUMN[2], 4)),
          ("Head", [p for dz, r, n in ((-SWEEP - BAR[2], ARM_X + ARM_T / 2, 6), (0.0, ARM_X + ARM_T / 2, 6), (0.10, 0.10, 4))
                    for p in ring_points(r, pz + dz, n)])]
shapes = [(n, *hull(p)) for n, p in shapes]
collider_points = sum(len(p) for _, p, _ in shapes)
if collider_points > 33:
    raise SystemExit(f"forge: {collider_points} collision points, over the Mod SDK's 33 for a block this size")
# (the mount face: nearly the whole underside, as the mod's other turrets'. The game makes mount points per 0.25 m cell, and
# at ±0.14 the quad missed most of each cell: the block mounted on nothing)
q = BLOCK_HALF - 0.01
quad = [(-q, -q, BOTTOM), (q, -q, BOTTOM), (q, q, BOTTOM), (-q, q, BOTTOM)]
write_gltf(os.path.join(OUT, f"{STEM}_collision.gltf"), shapes + [("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2])])
for kind in ("fractured", "deformed"):
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
               [(p, *hull(box_points(*piece_boxes[p]))) for p in PIECES if p in piece_boxes])

render(os.path.join(OUT, f"{STEM}_200.png"), 200, Vector((0.55, 0.85, 0.45)))

layout = {"pivot": list(PIVOT), "muzzle": MUZZLE, "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL,
          "camera": [0.0, MUZZLE, LENS.z],   # (the view, in S2's space: just ahead of the lens's glass)
          "hatch": {"center": [0.0, -0.10, round(PLATE[2] + 0.012, 4)], "size": [0.10, 0.06, 0.03], "piece": "Fracture_01"},
          "conveyor": [0.0, 0.0, round(BOTTOM + 0.015, 4)], "conveyor_piece": "Fracture_01",
          "particles": [0.0, 0.0, round(COLUMN[2], 4)], "collider_points": collider_points,
          "parts": parts, "materials": materials, "triangles": triangles, "plans": plans}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged camera turret: {len(cs)} components, {collider_points} collider points, triangles {triangles}, "
      f"levels { {k: v['levels'] for k, v in plans.items()} }, camera sweep {plans['s2'].get('sweep')} -> {OUT}")
