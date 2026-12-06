# Forges the L.A.S.E.R Laser Gatling: the Point Defense Turret (the user's: a gatling on a ball head in a flared armored
# collar) made over as a small laser gatling (the user: "lets also make a copy of the point defense gun, then
# redo it as a small laser gatling and add that into the L.A.S.E.R turrets"). The collar, its hatch and port, the gimbal
# ring, the ball with its camera seat are that turret's; new are the gun (six emitters with glowing lenses round a glowing
# core, in three accelerator rings, spinning as it fires), the energy capsules on the ball with their conduits to the gun,
# and the glow: round the collar's top, down its ribs, in the bearings' hubs, round the gun's mount.
#
#   blender --background --factory-startup --python tools/gatling/forge_laser_gatling.py -- <out folder> [--preview <folder>] [--sdk <Mod SDK>]
#
# Writes LaserGatling (the collar), _S1/_S2/_S3, _Fractured and _Deformed .fbx (+ LODs), the collision .gltf files, the
# icon and tools/gatling/layout.json for make_laser_gatling.py. Blender axes: +Y forward, +Z up, the block's middle the
# origin; S1, S2 and S3 each round the pivot (the ball's middle). Its glow is the slot EmissiveWhite (the make script's).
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
import ftcamera as camera   # noqa: E402
import ftdecal as decals   # noqa: E402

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
STEM = "LaserGatling"
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json")

BOTTOM = -0.75
PIVOT = Vector((0, 0, -0.28))   # the ball's middle: both turning axes
RB = 0.44                       # the ball
# the emitters' tips, ahead of the pivot: inside the block at any angle, so they don't poke into the next block
MUZZLE = 0.74
EMITTERS = 0.046                # the emitters' circle
BLOCK_HALF = 0.75
INTACT = "Fracture_05"          # the whole models' group
# its pieces when broken, a collider each (the SDK allows 4 for its size): collar, sole, gimbal ring, ball and gun
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03", "Fracture_04"]
CRITICAL = list(PIECES)
LEVELS = [32, 16, 8, 6]
UNLOCKED = ("s3",)              # models over the SDK's limits in their middle levels (the make script unlocks them)
BEVEL = [3, 2, 1, 0]
P, D, CH, LENS, GLASS = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "CameraLens", "CameraGlass"
GLOW = "EmissiveWhite"          # its glowing parts' slot
# the collar's side (r, z): its shoulder up from the sole to the ring's seat, a flat top, the ball's socket inside
SHOULDER = [(0.70, -0.72), (0.695, -0.68), (0.665, -0.61), (0.615, -0.53), (0.555, -0.46), (0.51, -0.40)]
SOCKET_R = 0.465
HATCH = ((0.665, -0.61), (0.555, -0.46))   # the ammo hatch sits on the shoulder between these, at the back
RIBS = (30, 90, 150, 210, 330)             # armor ribs up the shoulder (degrees round from +X; the hatch at 270)
GRILLES = (0, 60, 120, 180, 240, 300)      # vent grilles between them
CAMERA_AT = (-0.15, 0.10)                  # the camera on the ball's top, left of the gun (x, y in S2's space)
CAMERA_SCALE, CAMERA_NECK = 0.5, 0.03
# its seat: a level flat cut into the ball (which slopes about 20° there: a flat foot stood clear of it on one side and
# sank in on the other) round its foot and cable junction: the room round them, its corners' radius, its
# floor under the ball's surface at the shallowest point of its edge
SEAT_MARGIN, SEAT_ROUND, SEAT_LIP = 0.005, 0.012, 0.0015
# its conveyor port: the game's small one (the 1.5 m Cockpit's front port, from the Mod SDK's copy of the game's content),
# turned to face down, in the middle of the underside, in a square cut through the sole
PORT_FROM = ("Blocks", "Cockpit", "Cockpit", "150", "Models", "Non_Fractured")
PORT_SECTION, PORT_AT = "ConveyorBottom_01", Vector((0, 0, -0.7375))
PORT_WAS = Vector((0, 0.7375, -0.5))   # (where the cockpit has it: its front face, low)

COLOURS = {GLOW: (0.35, 0.62, 1.0, 1), P: (0.55, 0.58, 0.62, 1), D: (0.13, 0.135, 0.145, 1), CH: (0.85, 0.86, 0.88, 1), LENS: (0.05, 0.08, 0.12, 1),
           GLASS: (0.5, 0.6, 0.7, 1), "ConveyorsAtlas": (0.35, 0.33, 0.22, 1), "AtlasDecal_Parts02": (0.3, 0.3, 0.32, 1), "AtlasDecal_Stickers01": (0.9, 0.75, 0.1, 1),
           "AtlasDecal_Stickers02": (0.85, 0.85, 0.8, 1)}


def find_sdk_folder():
    if SDK_ARG:
        return SDK_ARG
    from fttools import find_sdk
    p = find_sdk(None)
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
    """A component: name, builder, material, part (base, s1, s2, s3), fracture piece, the last detail level it's in (and
    the first), custom properties."""
    def __init__(self, name, build, material, part, piece, keep=3, props=None, first=0):
        self.name, self.build, self.material, self.part, self.piece, self.keep = name, build, material, part, piece, keep
        self.props, self.first = props or {}, first


# --------------------------------------------------------------------------------------------------------- shapes
def new_verts(bm, before):
    return [v for v in bm.verts if v not in before]


def place(bm, vs, center, rot=(0, 0, 0)):
    m = Matrix.Rotation(math.radians(rot[2]), 3, "Z") @ Matrix.Rotation(math.radians(rot[1]), 3, "Y") @ Matrix.Rotation(math.radians(rot[0]), 3, "X")
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=m, verts=vs)
    bmesh.ops.translate(bm, vec=Vector(center), verts=vs)


def round_edges(bm, vs, radius, segs):
    if radius <= 0 or segs <= 0:
        return []
    edges = list({e for v in vs for e in v.link_edges})
    return bmesh.ops.bevel(bm, geom=edges + list(vs), offset=radius, segments=segs, profile=0.5, affect="EDGES",
                           clamp_overlap=True)["faces"]


def frame(normal, right=None):
    """Axes for a thing laid on a face: right, up, normal (right: Z x normal, so it reads upright from outside)."""
    n = Vector(normal).normalized()
    r = Vector(right) if right is not None else Vector((0, 0, 1)).cross(n)
    if r.length < 1e-6:
        r = Vector((1, 0, 0))
    r = (r - n * r.dot(n)).normalized()
    return r, n.cross(r), n


def rbox(center, size, radius=0.0, rot=(0, 0, 0), axes=None):
    """A box with rounded edges; turned by rot (degrees about X, Y, Z) or laid on axes (right, up, normal)."""
    def b(bm, segs, bevel):
        before = set(bm.verts)
        vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        for v in vs:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        smooth = round_edges(bm, vs, min(radius, min(size) * 0.45), bevel)
        moved = new_verts(bm, before)
        if axes:
            m = Matrix((axes[0], axes[1], axes[2])).transposed()
            for v in moved:
                v.co = m @ v.co + Vector(center)
        else:
            place(bm, moved, center, rot)
        return smooth
    return b


def cyl(center, radius, depth, radius2=None, axis="Z", min_segs=6, mult=1.0):
    """A cylinder (or cone) along Z, X or Y."""
    def b(bm, segs, bevel):
        before = set(bm.verts)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=max(min_segs, int(segs * mult)), radius1=radius,
                              radius2=radius if radius2 is None else radius2, depth=depth)
        vs = new_verts(bm, before)
        if axis == "X":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=vs)
        elif axis == "Y":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, "X"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        vset = set(vs)
        return [f for f in bm.faces if len(f.verts) == 4 and f.verts[0] in vset]
    return b


def ball(center, radius, mult=1.5):
    def b(bm, segs, bevel):
        before = set(bm.verts)
        u = max(8, int(segs * mult))
        bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=max(4, u // 2), radius=radius)
        vs = new_verts(bm, before)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        vset = set(vs)
        return [f for f in bm.faces if f.verts[0] in vset]
    return b


def rounded_rect(x0, x1, y0, y1, radius, n=6):
    """A rectangle's outline (x, y), its corners rounded (n steps each), counterclockwise."""
    pts = []
    for (cx, cy), a0 in (((x1 - radius, y0 + radius), -90), ((x1 - radius, y1 - radius), 0),
                         ((x0 + radius, y1 - radius), 90), ((x0 + radius, y0 + radius), 180)):
        pts += [(cx + radius * math.cos(math.radians(a0 + 90 * i / n)), cy + radius * math.sin(math.radians(a0 + 90 * i / n)))
                for i in range(n + 1)]
    return pts


def inside(poly, x, y):
    """Whether (x, y) is inside a polygon's outline."""
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def carve(body, cutter):
    """body less cutter (bmeshes; Blender's exact boolean), as a new mesh: the cut's faces flat, the body's as they were."""
    temp = []
    for name, b in (("carve_body", body), ("carve_cutter", cutter)):
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        temp.append(o)
    mod = temp[0].modifiers.new("carve", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", temp[1]
    out = bpy.data.meshes.new_from_object(temp[0].evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for o in temp:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    return out


def seated_ball(radius, seat, mult=1.5):
    """The ball with a level seat cut into it (seat: its outline (x, y) and its floor's height)."""
    outline, floor = seat

    def b(bm, segs, bevel):
        u = max(8, int(segs * mult))
        body = bmesh.new()
        bmesh.ops.create_uvsphere(body, u_segments=u, v_segments=max(4, u // 2), radius=radius)
        for f in body.faces:
            f.smooth = True
        cutter = bmesh.new()
        low = [cutter.verts.new((x, y, floor)) for x, y in outline]
        high = [cutter.verts.new((x, y, radius + 0.05)) for x, y in outline]
        cutter.faces.new(low[::-1])
        cutter.faces.new(high)
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            cutter.faces.new([low[i], low[j], high[j], high[i]])
        bmesh.ops.recalc_face_normals(cutter, faces=cutter.faces[:])
        me = carve(body, cutter)
        body.free()
        cutter.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        return [f for f in bm.faces if f.smooth]
    return b


def icoball(center, radius):
    """A ball of 20 faces (the last detail level)."""
    def b(bm, segs, bevel):
        before = set(bm.verts)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius)
        bmesh.ops.translate(bm, vec=Vector(center), verts=new_verts(bm, before))
        return []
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
        elif axis == "Y":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, "X"), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return faces
    return b


def prism(profile, x0, x1, radius=0.0, turn=0.0):
    """A shape whose side (y, z points round it) runs from x0 to x1, its edges rounded, turned about Z (degrees)."""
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
        smooth = round_edges(bm, new_verts(bm, before), radius, bevel)
        if turn:
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(turn), 3, "Z"), verts=new_verts(bm, before))
        return smooth
    return b


def holed_disc(radius, z0, z1, half, reach=None):
    """A flat round plate from z0 to z1 with a square hole (half its side; its corners cut where |x| + |y| passes reach)
    through its middle."""
    def b(bm, segs, bevel):
        n = max(8, (segs // 8) * 8)   # (a multiple of 8: the square's corners on its rays)
        rays = [2 * math.pi * k / n for k in range(n)]

        def ring(r_of, z):
            return [bm.verts.new((r_of(a) * math.cos(a), r_of(a) * math.sin(a), z)) for a in rays]
        square = lambda a: min(half / max(abs(math.cos(a)), abs(math.sin(a))),   # noqa: E731
                               (reach or 9.0) / (abs(math.cos(a)) + abs(math.sin(a))))
        o0, o1 = ring(lambda a: radius, z0), ring(lambda a: radius, z1)
        i0, i1 = ring(square, z0), ring(square, z1)
        smooth = []
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new([o0[k], i0[k], i0[j], o0[j]])
            bm.faces.new([o1[k], o1[j], i1[j], i1[k]])
            smooth.append(bm.faces.new([o0[k], o0[j], o1[j], o1[k]]))
            bm.faces.new([i0[k], i1[k], i1[j], i0[j]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return smooth
    return b


def load_port():
    """The game's small conveyor port at two detail levels (the cockpit's first and third), turned to face down and moved
    to PORT_AT: its points, faces, the faces' UVs and smoothing (every mesh with the port's section)."""
    folder = os.path.join(find_sdk_folder(), "GameData", "Vanilla", "Assets", *PORT_FROM)
    turn = Matrix.Rotation(-math.pi / 2, 4, "X")
    shift = PORT_AT - turn @ PORT_WAS
    levels = []
    for f in ("Cockpit_150_LOD0.fbx", "Cockpit_150_LOD2.fbx"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, f))
        bpy.context.view_layer.update()
        verts, faces, uvs, smooth = [], [], [], []
        for o in bpy.data.objects:
            if o.type != "MESH" or o.get("section") != "ConveyorFront01":
                continue
            me, m = o.data, o.matrix_world
            uv = me.uv_layers[0]
            flip = m.to_3x3().determinant() < 0
            base = len(verts)
            verts += [tuple(turn @ (m @ v.co) + shift) for v in me.vertices]
            for poly in me.polygons:
                idx, uvl = [base + v for v in poly.vertices], [tuple(uv.data[li].uv) for li in poly.loop_indices]
                if flip:
                    idx.reverse()
                    uvl.reverse()
                faces.append(idx)
                uvs.append(uvl)
                smooth.append(poly.use_smooth)
        if not verts:
            if levels:   # (none at that level: the first again)
                levels.append(levels[0])
                continue
            raise SystemExit(f"forge: no small conveyor port (section ConveyorFront01) in {f}")
        lo = [min(v[i] for v in verts) for i in range(3)]
        hi = [max(v[i] for v in verts) for i in range(3)]
        if max(abs(lo[0]), abs(hi[0]), abs(lo[1]), abs(hi[1])) > 0.21 or lo[2] < -0.76 or hi[2] > -0.68:
            raise SystemExit(f"forge: the game's small conveyor port isn't where it was ({lo} .. {hi}): look at {f}")
        levels.append({"verts": verts, "faces": faces, "uvs": uvs, "smooth": smooth})
    return levels


def mesh_data(levels):
    """A mesh given as data (the game's conveyor port): the first level up close, the second below that."""
    def b(bm, segs, bevel):
        d = levels[0] if segs >= LEVELS[0] else levels[1]
        vs = [bm.verts.new(co) for co in d["verts"]]
        uv = bm.loops.layers.uv.verify()
        smooth = []
        for idx, uvl, sm in zip(d["faces"], d["uvs"], d["smooth"]):
            try:
                f = bm.faces.new([vs[i] for i in idx])
            except ValueError:   # (a face twice over)
                continue
            for loop, c in zip(f.loops, uvl):
                loop[uv].uv = c
            if sm:
                smooth.append(f)
        return smooth
    b.own_uv = True
    return b


def gun_barrel(x, z, y0, y1, r_out, r_in, bore):
    """A barrel along Y from y0 to its muzzle at y1, r_out round; its bore r_in round, bore deep, open at the muzzle."""
    def b(bm, segs, bevel):
        n = max(6, segs // 2)

        def ring(r, y):
            return [bm.verts.new((x + r * math.cos(2 * math.pi * k / n), y, z + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
        back, tip, lip, deep = ring(r_out, y0), ring(r_out, y1), ring(r_in, y1), ring(r_in, y1 - bore)
        smooth = []
        for k in range(n):
            j = (k + 1) % n
            smooth.append(bm.faces.new([back[k], back[j], tip[j], tip[k]]))   # (its outside)
            bm.faces.new([tip[k], tip[j], lip[j], lip[k]])                     # (the muzzle's face)
            smooth.append(bm.faces.new([lip[k], lip[j], deep[j], deep[k]]))   # (the bore's wall)
        bm.faces.new(back[::-1])
        bm.faces.new(deep)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return smooth
    return b


def catmull(points, n):
    pts = [Vector(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(pts) - 1)
        k = min(int(t), len(pts) - 2)
        u = t - k
        p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
        out.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    return out


def lathe(runs, center=(0, 0, 0)):
    """A shape turned about the vertical axis through center. runs: lists of (r, z) points, or a function (segments ->
    points), going round its section counterclockwise (up its outside); smooth within a run, sharp between runs."""
    def b(bm, segs, bevel):
        n = max(8, segs)
        smooth = []
        for run in runs:
            pts = run(segs) if callable(run) else run
            rings = [[bm.verts.new((r * math.cos(2 * math.pi * j / n) + center[0], r * math.sin(2 * math.pi * j / n) + center[1], z + center[2]))
                      for j in range(n)] for r, z in pts]
            for r0, r1 in zip(rings, rings[1:]):
                for j in range(n):
                    k = (j + 1) % n
                    smooth.append(bm.faces.new([r0[j], r0[k], r1[k], r1[j]]))
        return smooth
    return b


def rod(p0, p1, r0, r1=None, min_segs=8, mult=0.5):
    """A cylinder (or cone) from p0 (r0 round) to p1 (r1)."""
    p0, p1 = Vector(p0), Vector(p1)

    def b(bm, segs, bevel):
        before = set(bm.verts)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=max(min_segs, int(segs * mult)), radius1=r0,
                              radius2=r0 if r1 is None else r1, depth=(p1 - p0).length)
        vs = new_verts(bm, before)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=(p1 - p0).to_track_quat("Z", "Y").to_matrix(), verts=vs)
        bmesh.ops.translate(bm, vec=(p0 + p1) / 2, verts=vs)
        vset = set(vs)
        return [f for f in bm.faces if len(f.verts) == 4 and f.verts[0] in vset]
    return b


def band(y0, y1, r_out, r_in, min_segs=8, mult=1.0):
    """A hollow ring about Y from y0 to y1."""
    def b(bm, segs, bevel):
        n = max(min_segs, int(segs * mult))

        def ring(r, y):
            return [bm.verts.new((r * math.cos(2 * math.pi * k / n), y, r * math.sin(2 * math.pi * k / n))) for k in range(n)]
        o0, o1, i0, i1 = ring(r_out, y0), ring(r_out, y1), ring(r_in, y0), ring(r_in, y1)
        smooth, faces = [], []
        for k in range(n):
            j = (k + 1) % n
            smooth.append(bm.faces.new([o0[k], o0[j], o1[j], o1[k]]))
            smooth.append(bm.faces.new([i0[j], i0[k], i1[k], i1[j]]))
            faces.append(bm.faces.new([o1[k], o1[j], i1[j], i1[k]]))
            faces.append(bm.faces.new([o0[j], o0[k], i0[k], i0[j]]))
        bmesh.ops.recalc_face_normals(bm, faces=smooth + faces)
        return smooth
    return b


def hose(points, r, steps=18):
    """A round pipe along a smooth line through points, its ends open (sunk in what they meet)."""
    def b(bm, segs, bevel):
        sides = 8 if segs >= LEVELS[0] else 6 if segs >= LEVELS[1] else 4
        line = catmull(points, max(4, steps if segs >= LEVELS[0] else steps // 3))
        rings = []
        for i, p in enumerate(line):
            d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            right = d.cross(Vector((0.31, 0.17, 0.93))).normalized()
            up = right.cross(d)
            rings.append([bm.verts.new(p + (right * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
        faces = []
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(sides):
                j = (k + 1) % sides
                faces.append(bm.faces.new([r0[k], r0[j], r1[j], r1[k]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return faces
    return b


def decal(name, centre, normal, right=None, scale=1.0, lift=0.0006):
    """One of the game's decals (decals.CATALOGUE) laid flat on a face; its material is the piece's atlas."""
    piece = decals.get(DECALS, name)
    r, _, n = frame(normal, right)
    faces = decals.lay(piece, centre, n, r, scale, lift)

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
    """A camera part's build (camera.py: (bm, segs), 48 its nearest) as the forge's."""
    def b(bm, segs, bevel):
        return build(bm, 48 if segs >= LEVELS[0] else segs)
    b.own_uv = getattr(build, "own_uv", False)
    return b


# --------------------------------------------------------------------------------------------------------- the turret
def shoulder(segs):
    return [tuple(p) for p in catmull(SHOULDER, max(4, segs // 3))]


def socket(segs):
    """The ball's socket inside the collar: round the pivot, from the collar's top down to the sole."""
    a0, a1 = math.asin((-0.40 - PIVOT.z) / -SOCKET_R), math.asin((-0.72 - PIVOT.z) / -SOCKET_R)
    n = max(3, segs // 4)
    return [(SOCKET_R * math.cos(a0 + (a1 - a0) * i / (n - 1)), PIVOT.z - SOCKET_R * math.sin(a0 + (a1 - a0) * i / (n - 1))) for i in range(n)]


SHOULDER_DENSE = catmull(SHOULDER, 400)


def shoulder_at(z, az, out=0.0):
    """A point on the collar's shoulder at height z and round from +X by az (degrees), off its face by out, and the
    face's outward normal there."""
    for a, b in zip(SHOULDER_DENSE, SHOULDER_DENSE[1:]):
        if a.y <= z <= b.y:
            r = a.x + (b.x - a.x) * (z - a.y) / (b.y - a.y)
            n2 = Vector((b.y - a.y, -(b.x - a.x))).normalized()   # (out and up, in r, z)
            radial = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0))
            n = radial * n2.x + Vector((0, 0, n2.y))
            return radial * r + Vector((0, 0, z)) + n * out, n
    raise ValueError(z)


def hatch_frame():
    """Where the ammo hatch sits (on the back of the collar's shoulder): its middle, its outward normal, its way up the
    slope, and how far it tips up from level (degrees)."""
    (r0, z0), (r1, z1) = HATCH
    up = Vector((r1 - r0, z1 - z0)).normalized()     # (in r, z: up the shoulder)
    out = Vector((up.y, -up.x))                      # (away from the axis)
    mid = Vector(((r0 + r1) / 2, (z0 + z1) / 2)) + out * 0.006
    lean = math.degrees(math.atan2(out.y, out.x))
    return Vector((0, -mid.x, mid.y)), Vector((0, -out.x, out.y)), Vector((0, -up.x, up.y)), lean


def on_ball(direction, offset=0.0):
    """A point on the ball (S2's space) in a direction, off its face by offset, and the direction."""
    d = Vector(direction).normalized()
    return d * (RB + offset), d


def camera_seat():
    """The camera's seat on the ball (S2's space): its outline round the camera's foot and cable junction, and its floor's
    height (where the foot stands), under the ball's surface all round the outline (by SEAT_LIP at its shallowest)."""
    cx, cy = CAMERA_AT
    (fx0, fx1, fy0, fy1), (jx, jy, jr) = camera.footprint(CAMERA_SCALE)
    x0, x1 = cx + min(fx0, jx - jr) - SEAT_MARGIN, cx + max(fx1, jx + jr) + SEAT_MARGIN
    y0, y1 = cy + min(fy0, jy - jr) - SEAT_MARGIN, cy + max(fy1, jy + jr) + SEAT_MARGIN
    lowest = min(math.sqrt(RB * RB - x * x - y * y) for x, y in rounded_rect(x0, x1, y0, y1, SEAT_ROUND, 32))
    return rounded_rect(x0, x1, y0, y1, SEAT_ROUND), lowest - SEAT_LIP


SEAT = camera_seat()


def seat_check(objs):
    """How deep the camera sinks into the ball outside its seat (its deepest point; <= 0: it stands clear), and where."""
    outline = SEAT[0]
    worst = (0.0, None)
    for o in objs:
        if o.name.startswith("Camera"):
            for v in o.data.vertices:
                x, y, z = v.co
                if x * x + y * y < RB * RB and not inside(outline, x, y):
                    depth = math.sqrt(RB * RB - x * x - y * y) - z
                    if depth > worst[0]:
                        worst = (depth, o.name)
    return worst


def components():
    cs = []
    add = lambda *a, **k: cs.append(C(*a, **k))   # noqa: E731
    o = Vector((0, 0, 0))   # (S1, S2, S3: round the pivot)

    def dec(name, part, piece, *args, **kw):
        b = decal(*args, **kw)
        add(name, b, b.material, part, piece, 0)

    # ---- base: a dark sole with the game's small conveyor port set in its middle, underneath; the collar (its shoulder flaring up to the gimbal ring's
    # seat, two trim lines and five armor ribs up it, vent grilles between them), the ammo hatch on its back; screws round
    # its foot, hazard stripes front and back
    # (the cut: the port's own outline, a hair inside its frame: its sides and its cut corners)
    half = max(max(abs(v[0]), abs(v[1])) for v in PORT[0]["verts"]) - 0.003
    reach = max(abs(v[0]) + abs(v[1]) for v in PORT[0]["verts"]) - 0.006
    add("Sole", holed_disc(0.72, -0.749, -0.72, half, reach), D, "base", "Fracture_02")
    add("Port", mesh_data(PORT), "ConveyorsAtlas", "base", "Fracture_02", 2, props={"section": PORT_SECTION})
    add("Collar", lathe([shoulder, [(0.51, -0.40), (0.449, -0.40)], socket, [(0.15, -0.72), (0.70, -0.72)]]), P, "base", "Fracture_01")
    for name, z in (("TrimLow", -0.665), ("TrimHigh", -0.50)):
        add(name, torus((0, 0, z), shoulder_at(z, 0)[0].x - 0.002, 0.006), D, "base", "Fracture_01", 2)
    zs = [-0.70 + i * 0.27 / 8 for i in range(9)]
    for az in RIBS:
        r_of = [shoulder_at(z, 90)[0].y for z in zs]
        profile = [(r - 0.006, z) for r, z in zip(r_of, zs)] + [(r + 0.024, z) for r, z in reversed(list(zip(r_of, zs)))]
        add(f"Rib{az}", prism(profile, -0.0175, 0.0175, 0.007, turn=az - 90), D, "base", "Fracture_01", 2)
        lit = [z for z in zs if -0.665 <= z <= -0.49]   # (a glowing line down it)
        line = [shoulder_at(z, 90)[0].y for z in lit]
        add(f"RibGlow{az}", prism([(r + 0.020, z) for r, z in zip(line, lit)] + [(r + 0.0262, z) for r, z in reversed(list(zip(line, lit)))],
                                  -0.0055, 0.0055, turn=az - 90), GLOW, "base", "Fracture_01", 1)
    add("CollarGlow", torus((0, 0, -0.437), shoulder_at(-0.437, 0)[0].x - 0.001, 0.008), GLOW, "base", "Fracture_01", 1)
    mid, normal, up, lean = hatch_frame()
    hatch = {"section": "InventoryAccess_01"}
    add("Hatch", rbox(mid, (0.24, 0.04, 0.13), 0.01, rot=(-lean, 0, 0)), D, "base", "Fracture_01", props=hatch)
    add("Handle", rbox(mid + normal * 0.024, (0.10, 0.012, 0.012), 0.004, rot=(-lean, 0, 0)), CH, "base", "Fracture_01", 2, props=hatch)
    dec("HatchLabel", "base", "Fracture_01", "label_hv_hazard", mid + normal * 0.02 + up * 0.038, normal, scale=0.7)
    for az in GRILLES:
        p, n = shoulder_at(-0.575, az)
        dec(f"Grille{az}", "base", "Fracture_01", "grille", p, n, scale=0.32, lift=0.0025)
    for k in range(16):
        p, n = shoulder_at(-0.70, 11.25 + 22.5 * k)
        dec(f"FootScrew{k}", "base", "Fracture_01", "screw", p, n, scale=0.28)
    for az in (90, 270):
        p, n = shoulder_at(-0.70, az)
        dec(f"Stripes{az}", "base", "Fracture_01", "hazard_stripes", p, n, scale=0.8, lift=0.0015)

    # ---- S1, the gimbal ring: a band round the ball on the collar's top, a chrome bar round the dome's foot, bearing
    # caps (chrome rims, bolt circles, chrome hubs) on the ball's sides on brackets; small screws round the band
    z0, z1 = -0.40 - PIVOT.z, -0.36 - PIVOT.z   # (its top clear of the barrels, level)
    add("Ring", lathe([[(0.525, z0), (0.525, z1 - 0.015)], [(0.525, z1 - 0.015), (0.51, z1)], [(0.51, z1), (0.452, z1)],
                       [(0.452, z1), (0.452, z0)], [(0.452, z0), (0.525, z0)]]), P, "s1", "Fracture_03")
    add("ChromeBar", torus((0, 0, z1), 0.452, 0.011), CH, "s1", "Fracture_03")
    for s in (-1, 1):
        add(f"Bracket{s}", rbox((s * 0.488, 0, -0.06), (0.06, 0.15, 0.10), 0.012), P, "s1", "Fracture_03")
        add(f"Bearing{s}", cyl((s * 0.475, 0, 0), 0.095, 0.05, axis="X"), D, "s1", "Fracture_03")
        add(f"BearingRim{s}", torus((s * 0.50, 0, 0), 0.095, 0.006, axis="X"), CH, "s1", "Fracture_03", 2)
        add(f"Hub{s}", cyl((s * 0.49, 0, 0), 0.04, 0.06, axis="X"), CH, "s1", "Fracture_03", 2)
        add(f"HubGlow{s}", cyl((s * 0.5185, 0, 0), 0.024, 0.008, axis="X"), GLOW, "s1", "Fracture_03", 1)
        for k in range(6):
            t = math.radians(30 + 60 * k)
            dec(f"BearingScrew{s}_{k}", "s1", "Fracture_03", "screw", (s * 0.5, 0.068 * math.cos(t), 0.068 * math.sin(t)), (s, 0, 0), scale=0.22)
    for k in range(12):
        a = math.radians(15 + 30 * k)
        dec(f"RingScrew{k}", "s1", "Fracture_03", "screw", (0.525 * math.cos(a), 0.525 * math.sin(a), (z0 + z1 - 0.015) / 2),
            (math.cos(a), math.sin(a), 0), scale=0.2)

    # ---- S2, the ball: armor bands on its sides, a bolted plate on each upper side, the gun's mantlet in front (a chrome
    # rim, bolts round it), the turrets' camera on top in its seat (nothing on its back: that turns into the collar, the
    # gun up); the seat only where the camera's foot is (the first two levels)
    add("Ball", seated_ball(RB, SEAT), P, "s2", "Fracture_04", 1)
    add("BallPlain", ball(o, RB), P, "s2", "Fracture_04", first=2)
    for s in (-1, 1):
        x = s * 0.20
        add(f"Band{s}", torus((x, 0, 0), math.sqrt(RB * RB - x * x) + 0.002, 0.007, axis="X"), D, "s2", "Fracture_04", 2)
        c, d = on_ball((s * 0.68, 0.27, 0.68), -0.006)   # (forward enough to stay over the ring, the gun straight up)
        r, u, n = frame(d)
        ahead = r if r.y > 0 else -r                      # (along the capsule, to the gun)
        add(f"CapsuleBed{s}", rbox(c, (0.215, 0.085, 0.03), 0.008, axes=(r, u, n)), D, "s2", "Fracture_04")
        mid = c + n * 0.034                               # (the capsule: a glowing tube between chrome caps, two bands)
        add(f"Capsule{s}", rod(mid - ahead * 0.075, mid + ahead * 0.075, 0.018, min_segs=8), GLOW, "s2", "Fracture_04", 1)
        for k, e in enumerate((-1, 1)):
            add(f"CapsuleCap{s}{k}", rod(mid + ahead * (e * 0.070), mid + ahead * (e * 0.098), 0.026, 0.020, min_segs=8), CH, "s2", "Fracture_04", 1)
            add(f"CapsuleBand{s}{k}", rod(mid + ahead * (e * 0.025 - 0.004), mid + ahead * (e * 0.025 + 0.004), 0.0215, min_segs=8), CH, "s2", "Fracture_04", 0)
        for i, (dx, dy) in enumerate(((-0.095, -0.031), (0.095, -0.031), (-0.095, 0.031), (0.095, 0.031))):
            dec(f"CapsuleScrew{s}_{i}", "s2", "Fracture_04", "screw", c + n * 0.015 + r * dx + u * dy, n, r, scale=0.16)
        start, end = mid + ahead * 0.094, Vector((s * 0.112, 0.425, 0.045))   # (its conduit, over the ball to the mount)
        way = (start + end).normalized()
        add(f"Conduit{s}", hose([start, start + ahead * 0.03, way * (RB + 0.030), end + Vector((s * 0.02, 0.005, 0.02)), end], 0.0085), CH, "s2", "Fracture_04", 1)
    add("Mantlet", cyl((0, 0.415, 0), 0.13, 0.12, axis="Y"), D, "s2", "Fracture_04")
    add("MantletRim", cyl((0, 0.472, 0), 0.135, 0.012, axis="Y"), CH, "s2", "Fracture_04", 2)
    add("MountGlow", band(0.470, 0.4805, 0.0925, 0.080), GLOW, "s2", "Fracture_04", 1)
    for k in range(6):
        t = math.radians(30 + 60 * k)
        dec(f"MantletScrew{k}", "s2", "Fracture_04", "screw", (0.104 * math.cos(t), 0.478, 0.104 * math.sin(t)), (0, 1, 0), (1, 0, 0), scale=0.26)
    cx, cy = CAMERA_AT
    lens = Vector((cx, cy, SEAT[1] + camera.height_under(CAMERA_SCALE, CAMERA_NECK)))   # (its foot on the seat's floor)
    for name, build, material, keep, first in camera.parts(lens, CAMERA_SCALE, CAMERA_NECK):
        add(name, cam(build), material, "s2", "Fracture_04", keep, first=first)

    # ---- S3, the laser gun: a hub in the mount, a glowing core with a chrome nose, six emitters round it (each a dark
    # tube, a chrome nozzle and a lens ring with a glowing lens deep in it), three accelerator rings round them with a
    # glowing line each, a chrome plate at the front; it spins about its axis (Y)
    add("GunHub", cyl((0, 0.425, 0), 0.075, 0.13, axis="Y"), D, "s3", "Fracture_04")
    add("GunCollar", cyl((0, 0.50, 0), 0.068, 0.03, axis="Y"), CH, "s3", "Fracture_04", 2)
    add("Core", rod((0, 0.51, 0), (0, 0.712, 0), 0.0125, min_segs=6), GLOW, "s3", "Fracture_04", 0)
    add("CoreNose", rod((0, 0.708, 0), (0, 0.732, 0), 0.0145, 0.005, min_segs=6), CH, "s3", "Fracture_04", 0)
    for k in range(6):
        a = 2 * math.pi * k / 6
        x, z = EMITTERS * math.cos(a), EMITTERS * math.sin(a)
        add(f"Emitter{k}", rod((x, 0.50, z), (x, 0.66, z), 0.0135, min_segs=6), D, "s3", "Fracture_04", 2)
        add(f"Nozzle{k}", rod((x, 0.655, z), (x, 0.692, z), 0.0135, 0.019, min_segs=6), CH, "s3", "Fracture_04", 0)
        add(f"LensRing{k}", gun_barrel(x, z, 0.69, MUZZLE, 0.019, 0.0146, 0.026), CH, "s3", "Fracture_04", 2)
        add(f"Lens{k}", rod((x, MUZZLE - 0.028, z), (x, MUZZLE - 0.010, z), 0.0146, 0.007, min_segs=6), GLOW, "s3", "Fracture_04", 1)
    for k, y in enumerate((0.545, 0.598, 0.651)):
        add(f"AccRing{k}", band(y - 0.010, y + 0.010, 0.067, 0.054), D, "s3", "Fracture_04", 1)
        add(f"AccGlow{k}", band(y - 0.0045, y + 0.0045, 0.0692, 0.0655), GLOW, "s3", "Fracture_04", 2)
    # (the user, of the fixed gatlings' gun, this one's: "cover the front where you can see into it, leave the piece
    # of metal sticking up in the middle": the front plate whole, the nose on a chrome seat)
    add("FrontPlate", cyl((0, 0.6905, 0), 0.069, 0.013, axis="Y"), CH, "s3", "Fracture_04", 1)
    add("NoseSeat", rod((0, 0.6965, 0), (0, 0.7085, 0), 0.0165, 0.015, min_segs=6), CH, "s3", "Fracture_04", 0)
    return cs


def outline(kind):
    """The last detail level of each model: one material, a few faces."""
    if kind == "base":
        return [C("OutlineBase", cyl((0, 0, -0.575), 0.70, 0.35, radius2=0.50, min_segs=8), D, "base", None)]
    if kind == "s1":
        return [C("OutlineS1", cyl((0, 0, -0.09), 0.52, 0.055, min_segs=6), D, "s1", None)]
    if kind == "s2":
        return [C("OutlineS2", icoball((0, 0, 0), RB), D, "s2", None)]
    if kind == "s3":
        return [C("OutlineS3", rbox((0, (0.48 + MUZZLE) / 2, 0), (0.09, MUZZLE - 0.48, 0.09)), D, "s3", None)]
    return [C("OutlineBase", rbox((0, 0, -0.575), (1.3, 1.3, 0.35)), D, "base", None),
            C("OutlineBall", rbox(PIVOT, (0.8, 0.8, 0.8)), D, "base", None)]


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
    """The component as a mesh object; rot: turned about X (degrees) before offset (the gun tipped up)."""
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
            d = noise.noise(v.co * 2.6 + Vector((3.1, 7.7, 1.3)))
            if d > 0.15:
                v.co -= v.normal * dent * (d - 0.15)
    bm.normal_update()
    if not own_uv:
        box_uv(bm)
        if c.material == GLOW:
            uv = bm.loops.layers.uv.verify()
            for f in bm.faces:
                for loop in f.loops:
                    loop[uv].uv = (0.5 + loop[uv].uv.x * 0.04, 0.5 + loop[uv].uv.y * 0.04)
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
    """kind: base, s1, s2, s3 (whole parts, each in its own space), fractured, deformed (the whole turret in its pieces,
    the turning parts at rest, their materials _Subpart: hidden while the turning parts are there)."""
    clear()
    pieces = kind in ("fractured", "deformed")
    if level == FAR:
        props = {"Type": "Subpart"} if kind in ("s1", "s2", "s3") else None
        return [realise(c, level, group=None if pieces else INTACT, props=props) for c in outline(kind)]
    objs = []
    for c in cs:
        if level > c.keep or level < c.first or (not pieces and c.part != kind):
            continue
        turning = c.part != "base"
        if pieces:
            objs.append(realise(c, level, offset=PIVOT if turning else Vector((0, 0, 0)), suffix="_Subpart" if turning else "",
                                group=c.piece, props={"Type": "Subpart"} if turning else None, dent=0.02 if kind == "deformed" else 0.0))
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
    gltf = {"asset": {"generator": "L.A.S.E.R forge_laser_gatling.py", "version": "2.0"},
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
ICON_ELEVATION = 18   # (the gun tipped up a little in pictures)


def render(path, size, offset, target=Vector((0, 0.0, -0.3)), scale=1.7, background=None, elevation=ICON_ELEVATION):
    clear()
    for c in components():
        if c.first > 0:
            continue
        if c.part == "base":
            realise(c, 0)
        else:
            realise(c, 0, offset=PIVOT, rot=elevation if c.part in ("s2", "s3") else None)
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


PORT = load_port()
DECALS = decals.load(find_sdk_folder())   # (the game's decal pieces, read once: each model in a fresh scene)

if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    for name, off, el in (("front", Vector((1.6, 2.8, 1.4)), ICON_ELEVATION), ("side", Vector((3.5, 0.0, 0.25)), 0),
                          ("back", Vector((-1.8, -2.8, 1.6)), 35), ("up", Vector((1.2, 2.2, 0.6)), 90), ("up_back", Vector((-1.6, -2.4, 0.5)), 90)):
        render(os.path.join(PREVIEW, f"preview_{name}.png"), 900, off, background=(0.08, 0.08, 0.09), elevation=el)
    for name, off, tgt in (("close_ball", Vector((0.9, 1.3, 0.9)), Vector((0.0, 0.1, 0.05))), ("close_collar", Vector((1.2, -1.6, 0.6)), Vector((0, -0.4, -0.55))),
                           ("under", Vector((0.4, 0.6, -2.0)), Vector((0, 0, -0.75))), ("muzzle", Vector((0.25, 1.2, 0.15)), Vector((0, MUZZLE + 0.015, -0.25)))):
        render(os.path.join(PREVIEW, f"preview_{name}.png"), 900, off, target=tgt, scale=0.75, background=(0.08, 0.08, 0.09))
    seat = PIVOT + Vector((CAMERA_AT[0], CAMERA_AT[1] - 0.03, SEAT[1] + 0.035))   # (the camera in its seat, the gun level)
    for name, off in (("seat_out", Vector((-0.9, 0.55, 0.35))), ("seat_in", Vector((0.75, -0.35, 0.6))), ("seat_top", Vector((-0.04, -0.03, 1.0)))):
        render(os.path.join(PREVIEW, f"preview_{name}.png"), 900, off, target=seat, scale=0.36, background=(0.08, 0.08, 0.09), elevation=0)
    print("previews written to", PREVIEW)
    sys.exit(0)


# --------------------------------------------------------------------------------------------------------- the forge
os.makedirs(OUT, exist_ok=True)
cs = components()
names = {"base": STEM, "s1": f"{STEM}_S1", "s2": f"{STEM}_S2", "s3": f"{STEM}_S3", "fractured": f"{STEM}_Fractured",
         "deformed": f"{STEM}_Deformed"}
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
    # (the gun: all the forge's levels, its middle ones over the SDK's limits (unlocked in its meta): as small as it is, the
    # game shows its second from 2.5 m, and the plan's was 56 triangles)
    chosen = list(range(FAR + 1)) if kind in UNLOCKED else [0]
    for limit in limits[1:] if kind not in UNLOCKED else ():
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
        materials.setdefault(kind, {})[str(lod)] = sorted({s.material.name for o in objs for s in o.material_slots})
        triangles.setdefault(kind, []).append(triangles_of(objs))
        if lod == 0 and kind in ("s2", "s3"):   # (the turning parts: inside the block at any angle; the camera on its seat)
            reach = max(v.co.length for o in objs for v in o.data.vertices)
            if reach > BLOCK_HALF - 0.003:
                raise SystemExit(f"forge: the {kind} model reaches {reach:.3f} m from the pivot: past the block's face ({BLOCK_HALF})")
            depth, part = seat_check(objs)
            if depth > 0.0005:
                raise SystemExit(f"forge: the camera's {part} sinks {depth * 1000:.1f} mm into the ball outside its seat")
            plans[kind]["reach"] = round(reach, 4)
        if lod == 0:
            parts[kind] = sorted({f"{o['Group']}-{s.material.name}" for o in objs if o.get("Group") for s in o.material_slots})
            if kind == "fractured":
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p]
                    if po:
                        piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))

# collision (the whole turret's, on the block: the turning parts have none of their own): the collar and the ball (round
# its pivot, so it holds as the ball turns); the underside a mount face
ball_rings = [(dz, math.sqrt(RB * RB - dz * dz), 8) for dz in (-0.12, 0.12, 0.33)] + [(0.42, math.sqrt(RB * RB - 0.42 * 0.42), 4)]
shapes = [("Collar", ring_points(0.70, BOTTOM) + ring_points(0.50, -0.40)),
          ("Ball", [p for dz, r, n in ball_rings for p in ring_points(r, PIVOT.z + dz, n)])]
shapes = [(n, *hull(p)) for n, p in shapes]
collider_points = sum(len(p) for _, p, _ in shapes)
quad = [(-0.50, -0.50, BOTTOM), (0.50, -0.50, BOTTOM), (0.50, 0.50, BOTTOM), (-0.50, 0.50, BOTTOM)]
write_gltf(os.path.join(OUT, f"{STEM}_collision.gltf"), shapes + [("Mountpoints_Collider", quad, [0, 2, 1, 0, 3, 2])])
for kind in ("fractured", "deformed"):
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
               [(p, *hull(box_points(*piece_boxes[p]))) for p in PIECES if p in piece_boxes])

render(os.path.join(OUT, f"{STEM}_200.png"), 200, Vector((2.0, 3.0, 1.7)))

mid, normal, up, lean = hatch_frame()
layout = {"pivot": list(PIVOT), "ball": RB, "muzzle": MUZZLE, "emitters": EMITTERS, "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL,
          "camera": [0.0, 0.08, RB + 0.14],   # (the turret view, in S2's space: over the ball, a little ahead)
          "hatch": {"center": [round(v, 4) for v in mid], "size": [0.26, 0.14, 0.12], "piece": "Fracture_01", "section": "InventoryAccess_01"},
          "conveyor_piece": "Fracture_02", "particles": [0, -0.35, -0.55], "seat_floor": round(SEAT[1], 4),
          "collider_points": collider_points, "unlocked": list(UNLOCKED), "parts": parts, "materials": materials, "triangles": triangles, "plans": plans}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged laser gatling: {len(cs)} components, {collider_points} collider points, triangles {triangles}, "
      f"levels { {k: v['levels'] for k, v in plans.items()} } -> {OUT}")
