"""Forges the Plasma Cannon's orb, inside Blender: a small glowing nucleus (its look is its effect's: tools/laserfx.py) in two
detail levels, and the ball the game flies through the world to see what it strikes (its collision: a round without one
can't be made). With options, another round's (the fixed laser gatlings' photon, tools/fixed/photon_cell.py): its files'
stem, its glow slot, its nucleus's and ball's radius (m), the nucleus that many times longer along its flight.

    blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PlasmaCannon
        [--stem PlasmaCannon_Orb] [--glow PlasmaGlow] [--nucleus 0.035] [--ball 0.06] [--stretch 1] [--picture] [--levels 3,1]
--picture (the ship turrets' shells: the Mandelbrot set on them, make_mandelbrot_glow.py): a picture on each of its
six sides (each sixth of the ball laid over the whole picture from its middle, the cube's way; the picture fills its square,
so the sides' corners aren't dark), not the glow strip's place.
"""
import argparse
import base64
import json
import os
import struct
import sys

import bmesh
import bpy

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--stem", default="PlasmaCannon_Orb")
ap.add_argument("--glow", default="PlasmaGlow")       # the cannon's glow (its picture is full in the middle: ftglow.py)
ap.add_argument("--nucleus", type=float, default=0.035)   # m: its radius
ap.add_argument("--ball", type=float, default=0.06)  # m: its collision's (small: a turret's line of sight to its target may stop at its own orb)
ap.add_argument("--stretch", type=float, default=1.0)   # (along its flight: Blender's Y, the game's Z)
ap.add_argument("--picture", action="store_true")      # (a picture on its six sides, not the glow strip)
ap.add_argument("--levels", default="3,1")             # (its icosphere's subdivisions, by detail level)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
OUT, STEM, GLOW, NUCLEUS, BALL = A.out, A.stem, A.glow, A.nucleus, A.ball
LEVELS = tuple(int(x) for x in A.levels.split(","))   # the icosphere's subdivisions (3, 1: 320 and 20 triangles; the SDK has a
#   model this small in two levels)


def ball(radius, level):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=level, radius=radius)
    return bm


for lod, level in enumerate(LEVELS):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = ball(NUCLEUS, level)
    if A.stretch != 1:
        bmesh.ops.scale(bm, vec=(1, A.stretch, 1), verts=bm.verts)
        bm.normal_update()
    bm.normal_update()   # (each face's normal: which side of the cube it's on)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        f.smooth = True
        x, y = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[max(range(3), key=lambda i: abs(f.normal[i]))]
        c = 3 - x - y   # (the face's main axis: the cube's side it's on)
        for lp in f.loops:
            if A.picture:
                d = max(abs(lp.vert.co[c]), 1e-6)
                lp[uv].uv = tuple(0.5 + 0.5 * max(-1.0, min(1.0, lp.vert.co[i] / d)) for i in (x, y))
            else:
                lp[uv].uv = (0.42 + lp.vert.co[x] * 0.5, 0.5 + lp.vert.co[y] * 0.5)
    me = bpy.data.meshes.new(STEM)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new(GLOW))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(STEM, me))
    path = os.path.join(OUT, STEM + (f"_LOD{lod}" if lod else "") + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE", use_tspace=True, path_mode="STRIP",
                             use_triangles=True, bake_anim=False, use_custom_props=True, global_scale=0.01)   # (as the cannon's forge)
    print(f"ORB {path}: {len(me.polygons)} triangles")

bm = ball(BALL, 1)
verts = [(v.co.x, v.co.z, -v.co.y) for v in bm.verts]
bm.verts.index_update()
tris = [v.index for f in bm.faces for v in f.verts]
pos, idx = b"".join(struct.pack("<3f", *v) for v in verts), b"".join(struct.pack("<H", t) for t in tris)
blob = pos + idx
gltf = {
    "asset": {"generator": "L.A.S.E.R forge_plasma_orb.py", "version": "2.0"},
    "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
    "extensions": {"MSFT_collision_primitives": {"colliders": [{"collisionSystems": ["System_0"], "collideWithSystems": ["System_0"], "convex": {"mesh": 0}}]},
                   "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
    "scene": 0, "scenes": [{"name": "Scene", "nodes": [0]}],
    "nodes": [{"extensions": {"MSFT_rigid_bodies": {"rigidBody": {"inverseMass": 1}, "collider": 0, "physicsMaterial": 0}}, "mesh": 0, "name": "Collision"}],
    "meshes": [{"name": "Collision", "primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
    "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(verts), "type": "VEC3",
                   "min": [min(v[j] for v in verts) for j in range(3)], "max": [max(v[j] for v in verts) for j in range(3)]},
                  {"bufferView": 1, "componentType": 5123, "count": len(tris), "type": "SCALAR"}],
    "bufferViews": [{"buffer": 0, "byteLength": len(pos), "byteOffset": 0, "target": 34962},
                    {"buffer": 0, "byteLength": len(idx), "byteOffset": len(pos), "target": 34963}],
    "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
}
with open(os.path.join(OUT, STEM + "_collision.gltf"), "w") as f:
    json.dump(gltf, f, indent=1)
print(f"ORB collision: {len(verts)} points, {BALL} m")
