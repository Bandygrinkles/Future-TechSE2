"""Blender-side parts shared by the mod's turret forges (they run inside Blender: tools/*/forge_*.py): the oculus, a cyborg's
eye spinning in a barrel's tip, and the chrome bell it sits in, lifted from the Ion Cannon's forge (the user:
"lets separate the oculus into a module and put it into the barrel of the plasma cannon too").

The tip (tip_parts()): a chrome bell flaring from the barrel to a lipped mouth, stepped down inside as the game's small ion
thruster's nozzle is (Blocks/Thrusters/Ion/100), a dark socket under the steps. In the socket the oculus: the game's small
gyroscope's sphere (its own meshes, the Mod SDK's copy: ball_objects()), its axle along the barrel, its trims glowing, its
front window the iris (iris_parts()): a little chrome nozzle stepped down round a glowing pupil over the axle's end, a
glowing ring on its steps, dark blades over the pupil's edge that show it turning. The oculus is a model of its own,
which the turret's make script makes a spinning part of the head's (tools/ftblock.write_orb).

Everything in the Ion Cannon's size, along +Y, placed by where the bell's foot is on the barrel (y0): the bell from y0,
the oculus's middle at centre(y0), the pupil's tip (where shots leave) at muzzle(y0).
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

# the Ion Cannon's tip, its bell's foot at y 0.990 (BELL_FOOT); profiles (r, y) round a section (either way round), "s"
# where it is smooth (its two bands' vertices shared)
# (the user: the bell "appears to be inside out, I can see inside of the model where it folds over": its inner
# wall ran down to its foot, outside its outer one there, and the socket's floor and wall came through the flare in a dark
# zigzag band. The inner wall now turns in under the socket, whose floor is 1.2 cm higher, all of it at least 1.2 mm inside
# the flare; the floor has the bell's sides, so its corners stay inside at every level)
BELL_FOOT = 0.990
BELL = [(0.093, 0.990), (0.114, 0.990), (0.117, 0.997), (0.124, 1.030, "s"), (0.138, 1.080, "s"), (0.151, 1.118, "s"),
        (0.161, 1.140), (0.166, 1.149), (0.166, 1.157, "s"), (0.163, 1.162, "s"), (0.155, 1.162, "s"), (0.152, 1.158),
        (0.152, 1.150), (0.141, 1.150), (0.141, 1.139), (0.131, 1.139), (0.131, 1.127), (0.1245, 1.127), (0.1245, 1.036),
        (0.108, 1.018)]
BELL_PLAIN = [(0.093, 0.990), (0.116, 0.992), (0.130, 1.050, "s"), (0.152, 1.120, "s"), (0.166, 1.150), (0.164, 1.162),
              (0.150, 1.162), (0.141, 1.150), (0.131, 1.138), (0.1245, 1.127), (0.1245, 1.036), (0.108, 1.018)]   # (its second and third levels)
BELL_TOP = 1.162                    # (the bell's mouth)
BELL_R = 0.166                      # (its widest)
SOCKET = (0.1205, 1.042, 1.127)     # the dark socket in the bell: its wall's radius, its floor, its top (under the steps)
GYRO = ("Blocks", "Gyroscopes", "Gyroscopes", "50", "Models", "NonFractured", "S3 - Sphere")
SCALE = 0.80                        # the gyroscope's sphere (its ball 0.136 m in radius, its axle 0.161 m either side of its
#                                     middle: the Mod SDK's copy, measured) at this size
CENTRE = 1.075                      # its middle, along the barrel (1.2 cm clear of the socket's wall round it)
RADIUS = 0.136 * SCALE
# its iris, on the sphere's front window (a chrome dome, sqrt(0.135^2 - r^2) high, ringed by its glowing trim at r 0.074 to
# 0.080), in the gyroscope's own units: a nozzle stepped down to a floor round the pupil; the glowing ring on its second
# step; the pupil, glowing, domed over the axle's end (0.019 round, to 0.161)
IRIS = [(0.064, 0.116), (0.064, 0.146), (0.062, 0.150, "s"), (0.058, 0.151, "s"), (0.055, 0.149), (0.055, 0.148),
        (0.048, 0.148), (0.048, 0.1445), (0.041, 0.1445), (0.041, 0.141), (0.028, 0.141), (0.028, 0.128)]
IRIS_GLOW = [(0.0418, 0.1446), (0.0472, 0.1446), (0.0472, 0.1452), (0.0418, 0.1452)]
PUPIL = [(0.0, 0.128), (0.0275, 0.128), (0.0275, 0.149), (0.024, 0.159, "s"), (0.016, 0.165, "s"), (0.0, 0.168)]
BLADES = (6, 0.024, 0.038, 0.0035, 0.0025)   # over the pupil's edge, on the floor: how many, from, to (r), width, height
PUPIL_TIP = 0.170                   # where shots leave: just ahead of the pupil (its own units, from its middle)
LEVELS = [48, 16, 10, 6]            # the forges' detail levels: round things' segments


def centre(y0=BELL_FOOT):
    """The oculus's middle along the barrel, its bell's foot at y0."""
    return round(y0 + (CENTRE - BELL_FOOT), 4)


def muzzle(y0=BELL_FOOT):
    """Where shots leave (just ahead of the pupil), its bell's foot at y0."""
    return round(centre(y0) + PUPIL_TIP * SCALE, 4)


def paint(glow):
    """The gyroscope sphere's materials swapped: its paint dark, its trims the turret's glow (lit in its light colour)."""
    return {"PaintedMetalColorable": "PaintedMetalDarker", "AtlasDecal_Trims01": glow}


# ---------------------------------------------------------------------------------------------------------------- shapes
def place(bm, vs, center, axis):
    """Turns geometry made along Z to lie along the axis (+Z to +axis), and moves it to center."""
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=vs)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, "X"), verts=vs)
    bmesh.ops.translate(bm, vec=Vector(center), verts=vs)


def cyl(center, radius, depth, axis="Z", radius2=None, segs_scale=1.0, min_segs=6):
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        geom = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=radius,
                                     radius2=radius if radius2 is None else radius2, depth=depth)
        place(bm, geom["verts"], center, axis)
        return [f for f in bm.faces if len(f.verts) == 4]
    return b


def tube(center, r_out, r_in, depth, axis="Z", segs_scale=1.0, min_segs=8, ends=(True, True), inner=True):
    """A hollow cylinder along an axis: outer wall, inner wall, the rings at its ends (-axis, +axis)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        h = depth / 2

        def loop(r, z):
            return [bm.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
        ob, ot, ib, it = loop(r_out, -h), loop(r_out, h), loop(r_in, -h), loop(r_in, h)
        smooth = []
        for k in range(n):
            j = (k + 1) % n
            smooth.append(bm.faces.new([ob[k], ob[j], ot[j], ot[k]]))
            if inner:
                smooth.append(bm.faces.new([ib[j], ib[k], it[k], it[j]]))
            if ends[1]:
                bm.faces.new([ot[k], ot[j], it[j], it[k]])
            if ends[0]:
                bm.faces.new([ob[j], ob[k], ib[k], ib[j]])
        place(bm, ob + ot + ib + it, center, axis)
        return smooth
    return b


def lathe(profile, segs_scale=1.0, min_segs=8):
    """A closed profile turned about the Y axis: a ring, or a solid where it touches the axis. profile: (r, y) points
    round a section, either way round; a third item "s" where it is smooth (its two bands share their vertices there; the
    others are sharp corners, each band its own). Every face turned to the profile's outside (worked out from which way
    round it goes, not left to chance: a ring wound inward once looked hollow)."""
    pts = [(float(p[0]), float(p[1]), len(p) > 2 and p[2] == "s") for p in profile]
    m = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % m][1] - pts[(i + 1) % m][0] * pts[i][1] for i in range(m))
    turn = 1.0 if area > 0 else -1.0   # (counter-clockwise in (r, y): the outside on each edge's right)

    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))

        def ring(r, y):
            if r <= 0:
                return [bm.verts.new((0.0, y, 0.0))]
            return [bm.verts.new((r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n))) for i in range(n)]
        shared = {a: ring(r, y) for a, (r, y, smooth) in enumerate(pts) if smooth}
        faces = []
        for a in range(m):
            c = (a + 1) % m
            (r0, y0, _), (r1, y1, _) = pts[a], pts[c]
            if r0 <= 0 and r1 <= 0:
                continue   # (along the axis: nothing)
            p = shared.get(a) or ring(r0, y0)
            q = shared.get(c) or ring(r1, y1)
            nr, ny = turn * (y1 - y0), -turn * (r1 - r0)   # (the edge's outside, in (r, y))
            for i in range(n):
                j = (i + 1) % n
                quad = [p[i % len(p)], p[j % len(p)], q[j % len(q)], q[i % len(q)]]
                vs = [v for k, v in enumerate(quad) if all(v is not w for w in quad[:k])]   # (at the axis: a triangle)
                f = bm.faces.new(vs)
                th = 2 * math.pi * (i + 0.5) / n
                f.normal_update()
                if f.normal.dot(Vector((nr * math.cos(th), ny, nr * math.sin(th)))) < 0:
                    f.normal_flip()
                faces.append(f)
        return faces
    return b


def blade(angle, r0, r1, y, width, height):
    """A small bar lying across the Y axis's plane, from r0 to r1 out from the axis at angle, its foot at y."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector((r1 - r0, height, width)), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(((r0 + r1) / 2, y + height / 2, 0.0)), verts=vs)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-angle, 3, "Y"), verts=vs)
        return []
    return b


def box_uv(bm, scale=0.5):
    """Box-mapped UVs (the game's builder wants every mesh's UVs)."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (u * scale, v * scale)


def _shift(profile, dy):
    return [(p[0], p[1] + dy) + tuple(p[2:]) for p in profile]


# ------------------------------------------------------------------------------------------------------------- the tip
def tip_parts(y0=BELL_FOOT, chrome="Chrome", dark="PaintedMetalDarker"):
    """The barrel's tip the oculus spins in, its bell's foot at y0 along the barrel (the head's own space, +Y ahead):
    (name, build, material, keep, first): the chrome bell (the nearest level stepped as the ion thruster's nozzle, the
    next two plainer, the farthest a plain flare), the dark socket in it, its floor over the barrel's end."""
    dy = y0 - BELL_FOOT
    sr, s0, s1 = SOCKET
    return [("Bell", lathe(_shift(BELL, dy), segs_scale=0.75), chrome, 0, 0),
            ("BellPlain", lathe(_shift(BELL_PLAIN, dy), segs_scale=0.75), chrome, 2, 1),
            ("BellFar", cyl((0, (BELL[0][1] + BELL_TOP) / 2 + dy, 0), 0.114, BELL_TOP - BELL[0][1], axis="Y", radius2=BELL_R), chrome, 3, 3),
            ("SocketWall", tube((0, (s0 + s1) / 2 + dy, 0), 0.1245, sr, s1 - s0, axis="Y", segs_scale=0.75, ends=(False, True)), dark, 1, 0),
            ("SocketFloor", lathe(_shift([(0.0, s0 - 0.004), (0.1245, s0 - 0.004), (0.1245, s0), (0.0, s0)], dy), segs_scale=0.75), dark, 2, 0)]


# ------------------------------------------------------------------------------------------------------------ the oculus
def iris_parts(glow, chrome="Chrome", dark="PaintedMetalDarker"):
    """The oculus's iris on its sphere's front window, in its own space (its middle at the origin, its axle along +Y):
    (name, build, material, keep): the chrome nozzle, the glowing ring on its steps, the glowing pupil (glow: the turret's
    glowing material), the dark blades over its edge (the nearest level; the next without them)."""
    k = SCALE

    def sc(profile):
        return [(p[0] * k, p[1] * k) + tuple(p[2:]) for p in profile]
    out = [("Iris", lathe(sc(IRIS), segs_scale=0.5), chrome, 1),
           ("IrisGlow", lathe(sc(IRIS_GLOW), segs_scale=0.5), glow, 1),
           ("Pupil", lathe(sc(PUPIL), segs_scale=0.5), glow, 1)]
    n, r0, r1, w, h = BLADES
    for i in range(n):
        out.append((f"Blade{i}", blade(2 * math.pi * i / n, r0 * k, r1 * k, IRIS[9][1] * k, w * k, h * k), dark, 0))
    return out


def ball_objects(sdk, level, offset=Vector((0, 0, 0))):
    """The oculus's ball at one of the forges' levels, its middle at offset (the head's space, its axle along +Y): at
    levels 0 and 1 the game's small gyroscope's sphere (its first two levels; at 1 its decals taken off: too small to see
    that far, and the SDK's 3 materials there), its materials as the game's (the caller swaps them: paint()); at 2 and 3
    a plain ball of 80 and 20 triangles (the gyroscope's last level is a text FBX Blender can't read), in no material.
    Returns its objects (linked into the scene)."""
    place_m = Matrix.Translation(offset) @ Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Scale(SCALE, 4)
    objs = []
    if level <= 1:
        if not sdk:
            raise SystemExit("forge: the Mod SDK wasn't found (its copy of the game's gyroscope is needed): pass --sdk <folder>")
        folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", *GYRO)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, "Gyroscope50_S3_Sphere.fbx" if level == 0 else "Gyroscope50_S3_Sphere_LOD1.fbx"))
        bpy.context.view_layer.update()
        for o in set(bpy.data.objects) - before:
            if o.type != "MESH" or not len(o.data.vertices):
                bpy.data.objects.remove(o)
                continue
            if o.matrix_world != Matrix.Identity(4):   # (the game's are placed in their meshes; kept so)
                o.data.transform(o.matrix_world)
                o.matrix_world = Matrix.Identity(4)
            o.data.transform(place_m)
            if level >= 1:
                decals = {i for i, sl in enumerate(o.material_slots) if sl.material and sl.material.name.split(".")[0] == "AtlasDecal_Parts01"}
                if decals:
                    bm = bmesh.new()
                    bm.from_mesh(o.data)
                    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in decals], context="FACES")
                    bm.to_mesh(o.data)
                    bm.free()
                    bpy.context.view_layer.objects.active = o
                    o.select_set(True)
                    bpy.ops.object.material_slot_remove_unused()
                    o.select_set(False)
            o.name = "OculusBall"
            objs.append(o)
        if not objs:
            raise SystemExit("forge: the game's gyroscope sphere had no meshes: look at " + folder)
    else:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2 if level == 2 else 1, radius=RADIUS)   # (80 triangles, 20)
        bmesh.ops.translate(bm, vec=offset, verts=bm.verts)
        bm.normal_update()
        box_uv(bm)
        me = bpy.data.meshes.new("OculusBall")
        bm.to_mesh(me)
        bm.free()
        for poly in me.polygons:
            poly.use_smooth = True
        o = bpy.data.objects.new("OculusBall", me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs
