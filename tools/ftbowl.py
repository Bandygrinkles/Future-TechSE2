"""Blender-side: the Cruiser Turret's oculus for other guns (the user: "give the plasma cannon turret, the plasma
artillery turret, the hand-held plasma cannon and the fixed plasma cannons the same new oculus that we did for the 10m cruiser
turret").

The terraced Mandelbrot bowl of tools/shipgun/forge_ship_turret.py (its bowl_field and bowl_mesh, run here with the Cruiser's
settings), in ftlitflower's space and size: the old ball's middle at the origin, its axle +Y; the bowl BOWL_GROW times the
ball across, its rim BOWL_AHEAD ahead (as in the Cruiser's bells); its back the ball's back half, dark.

meshes(level, offset) gives (name, material, mesh) as ftlitflower.meshes does: levels 0-2 the Cruiser's three terrace grids,
3 and on a plain disc with the picture. The bowl glows in MANDEL (the make scripts' Mandelbrot material, ftmandel.py).
The meshes are made once and kept in assets/models/oculus_bowl.json, made again when that code, its settings or the picture
change. A bell's socket floor cuts through the bowl's deep middle, so the guns leave it out (as the Cruiser's bells do).
"""
import ast
import hashlib
import json
import math
import os

import bpy
from mathutils import Vector

import ftflower

TOOLS = os.path.dirname(os.path.abspath(__file__))
SHIP_FORGE = os.path.join(TOOLS, "shipgun", "forge_ship_turret.py")
PICTURE = os.path.join(TOOLS, "..", "assets", "textures", "mandelbrot_oculus.png")
CACHE = os.path.join(TOOLS, "..", "assets", "models", "oculus_bowl.json")
MANDEL = "MandelbrotGlow"
DARK = "PaintedMetalDarker"
LEVELS = 5
BACK_SEGS = [(96, 30), (48, 15), (32, 10), (16, 6), (8, 3)]   # (its back's grid by level: the ship forge's DOME_SEGS)
_got = {}


def _ship_code():
    """The ship forge's bowl code and the Cruiser's settings for it: (source, namespace)."""
    src = open(SHIP_FORGE, encoding="utf-8").read()
    tree = ast.parse(src)
    keep, funcs = [], []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in ("bowl_field", "bowl_mesh"):
            funcs.append(node)
        elif isinstance(node, (ast.Assign, ast.If)):
            names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
            if names and all(n.startswith("BOWL_") for n in names):
                keep.append(node)
    if len(funcs) != 2 or not keep:
        raise SystemExit("ftbowl: the ship forge's bowl code isn't where it was (bowl_field, bowl_mesh, BOWL_*)")
    code = "\n".join(ast.get_source_segment(src, n) for n in keep + funcs)
    ns = {"bpy": bpy, "math": math, "os": os, "Vector": Vector, "KIND": "cruiser", "MANDEL_PICTURE": PICTURE, "_bowl": {}}
    exec(compile(code, SHIP_FORGE, "exec"), ns)
    return code, ns


def _made():
    """The three terrace grids' meshes (unit radius, the rim's middle at the origin): {level: {"treads", "risers"}}."""
    if "levels" in _got:
        return _got["levels"]
    code, ns = _ship_code()
    settings = {k: ns[k] for k in sorted(ns) if k.startswith("BOWL_")}
    with open(PICTURE, "rb") as f:
        key = hashlib.sha256((code + repr(settings)).encode() + f.read()).hexdigest()
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            cached = json.load(f)
        if cached.get("key") == key:
            _got.update(levels={int(k): v for k, v in cached["levels"].items()}, settings=cached["settings"])
            return _got["levels"]
    levels = {lv: ns["bowl_mesh"](lv) for lv in range(len(ns["BOWL_SEGS"]))}
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    out = {lv: {part: [[list(v) for v in vs], [[ids, [list(t) for t in uvs]] for ids, uvs in faces]] for part, (vs, faces) in m.items()}
           for lv, m in levels.items()}
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump({"key": key, "settings": {k: v for k, v in settings.items()}, "levels": out}, f)
    print(f"ftbowl: the Cruiser's bowl made again -> {CACHE}")
    _got.update(levels=out, settings=settings)
    return out


def _mesh(name, vs, faces, r, base, smooth, outward=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(base + Vector(v) * r) for v in vs], [], [ids for ids, _ in faces])
    uv = me.uv_layers.new(name="UVMap")
    for poly, (_, uvs) in zip(me.polygons, faces):
        for li, t in zip(poly.loop_indices, uvs):
            uv.data[li].uv = t
        poly.use_smooth = smooth
    if outward:   # (its faces turned out from its middle)
        me.update()
        for poly in me.polygons:
            if poly.normal.dot(poly.center - base) < 0:
                poly.flip()
    me.update()
    return me


def meshes(level, offset=(0.0, 0.0, 0.0), slot=None, edge=None):
    """The bowl at one of LEVELS: (name, material, mesh) of each part, the old ball's middle at offset (ftlitflower's size).
    slot and edge are ftlitflower's (unused: its glow is MANDEL, and a socket hides none of a bowl)."""
    levels = _made()
    s = _got["settings"]
    r = ftflower.R * s["BOWL_GROW"]
    base = Vector(offset) + Vector((0.0, s["BOWL_AHEAD"] * ftflower.R, 0.0))
    n_round, n_along = BACK_SEGS[min(level, len(BACK_SEGS) - 1)]
    out = []
    if level in levels:
        m = levels[level]
        out.append(("OculusBowl", MANDEL, _mesh("OculusBowl", *m["treads"], r, base, False)))
        if m["risers"][1]:
            out.append(("OculusRisers", DARK, _mesh("OculusRisers", *m["risers"], r, base, False)))
    else:   # (far off: a disc a little in, the picture on it)
        d = 0.25 * s["BOWL_DEPTH"]
        vs = [(0.0, -d, 0.0)] + [(math.cos(2 * math.pi * j / n_round), -d, math.sin(2 * math.pi * j / n_round)) for j in range(n_round)]
        faces = [[0, 1 + (j + 1) % n_round, 1 + j] for j in range(n_round)]
        faces = [(ids, [(0.5 + 0.5 * vs[n][0], 0.5 + 0.5 * vs[n][2]) for n in ids]) for ids in faces]
        out.append(("OculusBowl", MANDEL, _mesh("OculusBowl", vs, faces, r, base, False)))
    # its back: the ball's back half (from its widest, round behind), dark
    rows = max(2, n_along // 2)
    vs, faces = [], []
    for k in range(rows + 1):
        th = math.radians(90.0 + 90.0 * k / rows)
        if k == rows:
            vs.append((0.0, math.cos(th), 0.0))
        else:
            vs += [(math.sin(th) * math.cos(2 * math.pi * j / n_round), math.cos(th), math.sin(th) * math.sin(2 * math.pi * j / n_round))
                   for j in range(n_round)]
    pole = len(vs) - 1
    for k in range(rows):
        for j in range(n_round):
            a, b = k * n_round + j, k * n_round + (j + 1) % n_round
            ids = [a, b, pole] if k == rows - 1 else [a, b, b + n_round, a + n_round]
            faces.append((ids, [(0.5, 0.5)] * len(ids)))
    out.append(("OculusBack", DARK, _mesh("OculusBack", vs, faces, r, base, True, outward=True)))
    return out
