# Forges the L.A.S.E.R Material Synthesizer: a 2.5 m production block (sdkmod/LASER/Assets/MaterialSynthesizer).,
# the user: "a 2.5m production block, "Material Synthesizer" with a plasma orb rotating inside of two intersecting gyroscopes;
# that can craft all of the different materials from the smelter, fabricator and refinery blocks".
#
#   blender --background --factory-startup --python tools/synthesizer/forge_material_synthesizer.py -- sdkmod/LASER/Assets/MaterialSynthesizer
#
# The game's Smelter underneath (make_material_synthesizer.py): its conveyor ports, and its front's terminal (screen, keyboard,
# frame: "Press F" opens the production screen) and input hatch where the Smelter has them, are the Smelter's own meshes, read
# from its models. Around them, ours: a painted 2.5 m body, its edges chamfered, a spherical chamber in it behind a window of
# the Smelter's window's size and place (a chrome bezel with bolts, a glowing line), lined dark with glowing bands. In it the
# Plasma Cannon's Flower of Life oculus, a part of its own spinning while the block works (the Smelter's turning part's way),
# held by the Plasma Railgun's four capacitor claws on a mount off the chamber's back wall (the user; till then
# a gimbal pair and a plasma orb behind a big round window, the terminal's screens moved to the front's lower band). Since
# evening the game's LCD Narrow across its top (the Main Display), the window at eye height, finer face detail.
# Late its front's middle sunk to the Smelter's depth (BAY), the Smelter's window, pipes and decals in it, the
# oculus on the window's axis.
# Writes: MaterialSynthesizer_Base*, _Fractured*, _Deformed* (and their collisions), _Oculus* (the part), the icon,
# tools/synthesizer/layout.json.
# Coordinates: Blender Z up, +Y the block's front, metres, the origin the block's middle (the game's block space is (x, z, -y)).
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import ftdecal  # noqa: E402
import ftturret  # noqa: E402
import ftlitflower  # noqa: E402  (its oculus)
import ftclaws  # noqa: E402  (the claws round it)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else ".")
LAYOUT = os.path.join(HERE, "layout.json")
os.makedirs(OUT, exist_ok=True)
STEM = "MaterialSynthesizer"


def forge_module(path):
    """A turret's forge run up to its own forging (its shapes defined, nothing written): its names (the fixed guns' way)."""
    src = open(path, encoding="utf-8").read()
    marker = "\nSDK_FOLDER = find_sdk_folder()"
    if marker not in src:
        raise SystemExit(f"forge: {path} isn't laid out as it was (no '{marker.strip()}')")
    ns = {"__name__": "forge_part", "__file__": path}
    saved = sys.argv
    sys.argv = ["blender", "--", OUT]
    try:
        exec(compile(src.split(marker)[0], path, "exec"), ns)
    finally:
        sys.argv = saved
    return ns


H = forge_module(os.path.join(TOOLS, "heavyautocannon", "forge_heavy_autocannon.py"))   # (its shapes: cyl, tube, carved, ...)
C = H["C"]
LEVELS = H["LEVELS"]
FAR = len(LEVELS)
P, D, CH, GLOW = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "PlasmaGlow"
HALF = 1.25
EDGE = 0.07                          # the body's edges chamfered this much
# (the Smelter's front: its terminal at x -0.99..0.23, its hatch under the window; the chamber behind the
# window, clear of their recesses: they reach in to y 0.72 and 0.84)
WINDOW_DZ = 0.26                     # the window: the Smelter's own (its deep frame, glass and rim) this much higher than the
# Smelter has it (at eye height against the block evening, the user: "the player can't see into it when
#   standing against the block")
WINDOW_AT = Matrix.Translation((0.0, 0.0, WINDOW_DZ))
WINDOW = (0.664, 0.0985 + WINDOW_DZ, 0.387, 0.1855, 0.069)   # its opening: its middle (x, z), half its width and height, its
#   corners' radius (the Smelter's window's rim)
CHAMBER = (Vector((WINDOW[0], 0.30, WINDOW[1])), 0.455) # the chamber: its middle (on the window's axis late,
#   the user: "our synth oculus is a bit out of center from the viewport"), its radius (clear of the side port's recess)
BAY = ((-1.11, 0.99, -1.0), (1.11, 1.30, 0.655))   # the front's middle sunk to the Smelter's depth (its back wall at y 0.99),
# the Smelter's terminal, hatch, pipes and window standing in it (late, the user: "lets push the level of detail
#   up higher on the synth"; a flat face with a pocket for each before)
LCD_K, LCD_TOP = 0.93, 1.17 # the game's LCD Narrow 2.5 m across the face's top (the user: "I added a 2.5m
#   narrow LCD block to the synth in game, can we add that as part of the block"): this many times its size (clear of the
#   chamfered edges), its top here, sunk flush; its screen the Main Display (make_material_synthesizer.py)
LCD_HALF = (0.5 * 0.512 * LCD_K, 0.068 * LCD_K)   # (half its height, half its depth)
LCD_AT = Matrix.Translation((0.0, 1.25 - LCD_HALF[1] + 0.002, LCD_TOP - LCD_HALF[0])) @ Matrix.Scale(LCD_K, 4)
SEAM_X = 0.229                       # the terminal's side's edge (the Smelter's ledge cut to it: the window over it here)
CLAW_K = 2.6                         # the claws: the Plasma Railgun's (ftclaws) this many times its size
OCULUS_K = 0.06 * CLAW_K / ftlitflower.R   # the oculus: the Plasma Cannon's (ftlitflower) this many times (its orb 0.06 of the
#                                            claws' units, as on the railgun)
INTACT = "Fracture_04"
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03"]   # the body and its ports; its front (window, screens, hatch); the chamber
CRITICAL = ["Fracture_01"]
SMELTER = ("Blocks", "Smelter", "250", "Models", "NonFractured", "Base")
NARROW = ("Blocks", "LCDPanels", "NarrowLCD", "250", "Models", "NonFractured")
SOURCES = [(SMELTER, [f"Smelter_250_LOD{lod}.fbx" for lod in range(5)]),   # (the game's models the meshes come from, their levels)
           (NARROW, ["NarrowLCD250.fbx", "NarrowLCD250_LOD1.fbx", "NarrowLCD250_LOD2.fbx"])]
# the game's meshes and where they go here (their move)
TAKEN = {   # name prefix in its model: (its piece, a transform to its place here (None: as it is))
    "ConveyorLarge_Back01": ("Fracture_01", None), "ConveyorLarge_Left01": ("Fracture_01", None), "ConveyorLarge_Right01": ("Fracture_01", None),
    "ConveyorSmall_Top01": ("Fracture_01", None), "ConveyorSmall_Bottom01": ("Fracture_01", None),
    # its front's terminal (the user: "a terminal on the right side, similar to the smelter"): its screen and
    # keyboard (drawn on its body, Display01: the screen's quad over it the Secondary Display; the keyboard's none since
    # evening, the user: "the small black screen with the green icon can be used for the keyboard texture"), the
    # keyboard's shelf, the frame and legs round them, the ledge over it (cut at SEAM_X: the window above it now); and its hatch
    # with its frame
    "TerminalFront_01": ("Fracture_02", None), "CustomDisplay01": ("Fracture_02_Hide", None),
    **{f"SmelterPart_{n}": ("Fracture_02", None) for n in (11, 12, 20, 50, 53, 54, 55, 59, 63, 64)},
    "SmelterInput_Front_01": ("Fracture_02", None),
    **{f"SmelterPart_{n}": ("Fracture_02", None) for n in (21, 31, 32, 33, 41, 48)},
    # its window, higher (its frame, glass, rim)
    "SmelterPart_58": ("Fracture_02", WINDOW_AT), "SmelterWindowFront_01": ("Fracture_02", WINDOW_AT),
    # the LCD Narrow's body, frame and screen
    **{f"NarrowLCD250_{n}": ("Fracture_02", LCD_AT) for n in ("BodyMerged", "DecalsMerged", "PartsBlack_Merged")},
}
CLIP = {"SmelterPart_64": SEAM_X - 0.007}   # (meshes cut off past this x, the cut closed)
PIPES = ("SmelterPart_32", "SmelterPart_33", "SmelterPart_41", "SmelterPart_48")   # (the Smelter's pipes by the hatch)
RENAME = {"SmelterWindowFront_01": {"BurningMetal": GLOW, "LCDScreen": GLOW}}   # (materials swapped: the window's rim our glow,
#   lit by the light menu; the Smelter's its fire's orange)
DECALS = [   # the Smelter's decals on the parts here too: (our name, the box (x, y, z) their faces' middles are in, their move)
    ("DecalsTerminal", ((-1.11, 0.95, -1.0), (0.226, 1.3, 0.49)), None),
    ("DecalsHatch", ((0.226, 0.95, -1.0), (1.11, 1.3, -0.20)), None),
    ("DecalsWindow", ((0.226, 0.95, -0.20), (1.11, 1.3, 0.41)), WINDOW_AT)]
TAKEN.update({name: ("Fracture_02", xf) for name, _, xf in DECALS})
# its other five faces the Smelter's (late, the user: "lets bring the rest of the faces on the material synth up to
# the same level of detail as the smelter; for the top and bottom we don't need to add a grated top plate, just do the top
# and bottom the same as the sides and back of the smelter"): the Smelter's side and back panels' faces (their middles in a
# face's box: its sides clear of the front's bay, above its foot's band), its back's again turned onto the top and bottom
# round the small ports there (shell_detail fills its large port's well); the body sunk under them (their pockets)
SHELL_PARTS = ("SmelterPart_19", "SmelterPart_46", "SmelterPart_49", "SmelterPart_47", "SmelterPart_39")
TO_TOP, TO_BOTTOM = Matrix.Rotation(math.radians(-90), 4, "X"), Matrix.Rotation(math.radians(90), 4, "X")   # (the back's onto them)
SHELL_DEEP = 1.115                   # (the body sunk under them to this far from the middle: the front's bay's walls at 1.11)
_SIDE_R, _SIDE_L = ((SHELL_DEEP, -1.18, -1.0), (1.3, 1.18, 1.18)), ((-1.3, -1.18, -1.0), (-SHELL_DEEP, 1.18, 1.18))
_BACK, _BACK_MID = ((-1.18, -1.3, -1.0), (1.18, -SHELL_DEEP, 1.18)), ((-1.18, -1.3, -1.0), (1.18, -SHELL_DEEP, 1.0))
# (the panels cut at their boxes' faces; their decals by their middles)
SHELL = [(name, parts, box, xf) for name, box, xf in (("Right", _SIDE_R, None), ("Left", _SIDE_L, None), ("Back", _BACK, None),
                                                     ("Top", _BACK_MID, TO_TOP), ("Bottom", _BACK_MID, TO_BOTTOM))
         for name, parts in ((f"Shell{name}", SHELL_PARTS), (f"DecalsShell{name}", ("Decals",)))]
TAKEN.update({name: ("Fracture_01", xf) for name, _, _, xf in SHELL})
WELL = 0.655                         # (the back's large port's well: half its width; its floor this far under the face)
WELL_FLOOR = 1.25 - 0.121
# (no module sockets, the user: the four boxes round the top port removed; they had stood on the top's corners)

COLOURS = {P: (0.46, 0.48, 0.50, 1), D: (0.13, 0.135, 0.14, 1), CH: (0.78, 0.79, 0.80, 1), "WindowGlass": (0.70, 0.85, 0.90, 0.22),
           "ConveyorsAtlas": (0.32, 0.33, 0.34, 1), GLOW: (0.25, 0.5, 1.0, 1), "PaintedMetalYellow": (0.8, 0.65, 0.1, 1)}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLOURS.get(name.replace("_Subpart", ""), (0.5, 0.5, 0.5, 1))
    return m


# ------------------------------------------------------------------------------------------------ the Smelter's meshes
def clipped(me, m, x):
    """A mesh (its transform m) cut off past x, the cut closed: a new mesh, already in place."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(m)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
    rim = [e for e in bm.edges if e.is_boundary and all(abs(v.co.x - x) < 1e-5 for v in e.verts)]
    bmesh.ops.holes_fill(bm, edges=rim, sides=0)
    out = bpy.data.meshes.new(me.name + "_cut")
    bm.to_mesh(out)
    bm.free()
    return out


def boxed(me, m, box):
    """A mesh (its transform m) cut at a box's faces, what's outside gone: a new mesh, already in place."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(m)
    for axis in range(3):
        for sg, val in ((1, box[1][axis]), (-1, box[0][axis])):
            no, co = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
            no[axis], co[axis] = sg, val
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
    out = bpy.data.meshes.new(me.name + "_boxed")
    bm.to_mesh(out)
    bm.free()
    return out


def load_smelter(sdk):
    """The game's meshes we keep (SOURCES), at each of their levels: {name: [levels: {"verts", "faces", "uvs", "smooth",
    "mats", "props"}]} (LOD0 first), moved to their places here."""
    got = {}
    for parts, files in SOURCES:
        folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", *parts)
        for lod, fname in enumerate(files):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.fbx(filepath=os.path.join(folder, fname))
            bpy.context.view_layer.update()
            read_level(got, lod)
    missing = [k for k in TAKEN if 0 not in got.get(k, {})]
    if missing:
        raise SystemExit(f"forge: the game's Smelter or LCD Narrow has no {missing} any more")
    return got


def read_level(got, lod):
    """One level of the scene's meshes of TAKEN (and the Smelter's decals of DECALS) into got."""
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        base = o.name.split(".")[0]
        if base == "Decals":
            for name, box, _ in DECALS:
                read_mesh(got, lod, o, name, box)
        for name, parts, box, _ in SHELL:
            if base in parts:
                read_mesh(got, lod, o, name, box, clip=not name.startswith("Decals"))
        if base == "Decals":
            continue
        key = next((k for k in TAKEN if base == k), None)
        if key is not None:
            read_mesh(got, lod, o, key)


def read_mesh(got, lod, o, key, box=None, clip=False):
    """One mesh (box: only its faces whose middles are in it, (lo, hi) before its move; clip: cut at its faces instead) into
    got[key][lod]."""
    piece, xf = TAKEN[key]
    me, m = o.data, o.matrix_world
    if key in CLIP:
        me, m = clipped(me, m, CLIP[key]), Matrix.Identity(4)
    if clip:
        me, m, box = boxed(me, m, box), Matrix.Identity(4), None
    move = xf @ m if xf is not None else m
    flip = move.to_3x3().determinant() < 0
    uv = me.uv_layers[0] if me.uv_layers else None
    rename = RENAME.get(key, {})
    d = {"verts": [tuple(move @ v.co) for v in me.vertices], "faces": [], "uvs": [], "smooth": [], "mats": [],
         "props": {k: o[k] for k in o.keys() if k.lower() in ("section", "group", "constructionmeshvisibility", "constructionmeshtype")}}
    for p in me.polygons:
        if box is not None:
            c = m @ p.center
            if not all(box[0][i] <= c[i] <= box[1][i] for i in range(3)):
                continue
        idx = list(p.vertices)
        t = [tuple(uv.data[li].uv) for li in p.loop_indices] if uv else [(0.0, 0.0)] * len(idx)
        if flip:
            idx.reverse(); t.reverse()
        d["faces"].append(idx); d["uvs"].append(t); d["smooth"].append(p.use_smooth)
        name = o.material_slots[p.material_index].material.name.split(".")[0] if o.material_slots else P
        d["mats"].append(rename.get(name, name))
    if box is not None:   # (only the vertices its faces use: its bounds its own)
        used = sorted({i for f in d["faces"] for i in f})
        new = {i: k for k, i in enumerate(used)}
        d["verts"] = [d["verts"][i] for i in used]
        d["faces"] = [[new[i] for i in f] for f in d["faces"]]
    if d["faces"]:
        prev = got.setdefault(key, {}).get(lod)
        if prev is None:
            got[key][lod] = d
        else:   # (another of its meshes: added to it)
            off = len(prev["verts"])
            prev["verts"] += d["verts"]
            prev["faces"] += [[i + off for i in f] for f in d["faces"]]
            for k in ("uvs", "smooth", "mats"):
                prev[k] += d[k]


def smelter_part(key, levels):
    """A builder for one of the Smelter's meshes: at a forge level, its nearest level there is (its own LODs: 0, 1, 2, ...)."""
    def b(bm, segs):
        want = LEVELS.index(segs) if segs in LEVELS else max(levels)
        lod = max([l for l in levels if l <= want] or [min(levels)])
        d = levels[lod]
        vs = [bm.verts.new(co) for co in d["verts"]]
        uv = bm.loops.layers.uv.verify()
        smooth = []
        for idx, t, sm, mi in zip(d["faces"], d["uvs"], d["smooth"], d["mats"]):
            try:
                f = bm.faces.new([vs[i] for i in idx])
            except ValueError:
                continue
            f.material_index = b.slots.index(mi)
            for l, c in zip(f.loops, t):
                l[uv].uv = c
            if sm:
                smooth.append(f)
        return smooth
    b.own_uv = True
    b.slots = sorted({m for d in levels.values() for m in d["mats"]})
    return b


# ------------------------------------------------------------------------------------------------------------ the shapes
def in_window(f):
    """A face of the chamber's lining (or a band on it) in the window's way in: its middle within the window's outline grown a
    little, ahead of the chamber's middle."""
    m = sum((v.co for v in f.verts), Vector()) / len(f.verts)
    cx, cz, hw, hh, r = WINDOW
    return m.y > CHAMBER[0].y and abs(m.x - cx) < hw + 0.03 and abs(m.z - cz) < hh + 0.03


def rounded(cx, cz, hw, hh, r, n=5):
    """A rounded rectangle (x, z): its middle, half its width and height, its corners' radius; n points a corner."""
    out = []
    for (sx, sz), a0 in (((1, -1), -90), ((1, 1), 0), ((-1, 1), 90), ((-1, -1), 180)):
        ox, oz = cx + sx * (hw - r), cz + sz * (hh - r)
        for k in range(n):
            a = math.radians(a0 + 90 * k / (n - 1))
            out.append((ox + r * math.cos(a), oz + r * math.sin(a)))
    return out


def window_ring(grow_out, grow_in, y0, y1):
    """A frame round the window's outline: from grow_in to grow_out out of it, y0 to y1 along."""
    cx, cz, hw, hh, r = WINDOW

    def poly(g):
        return rounded(cx, cz, hw + g, hh + g, r + g)
    return H["carved"](H["loft_y"](poly(grow_out), y0, poly(grow_out), y1), [H["loft_y"](poly(grow_in), y0 - 0.05, poly(grow_in), y1 + 0.05)])


def uv_sphere(center, r, segs_scale=1.0, inward=False, cut_y=None):
    """A sphere (inward: its faces looking in, a lining); cut_y: without its faces wholly ahead of that y, or (a function)
    those it says (the window's way in)."""
    def b(bm, segs):
        n = max(8, int(segs * segs_scale))
        geom = bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(6, n // 2), radius=r)
        vs = geom["verts"]
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        vset = set(vs)
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        if cut_y is not None:
            gone = [f for f in faces if (cut_y(f) if callable(cut_y) else min(v.co.y for v in f.verts) > cut_y)]
            bmesh.ops.delete(bm, geom=gone, context="FACES")
            faces = [f for f in faces if f.is_valid]
        if inward:
            bmesh.ops.reverse_faces(bm, faces=faces)
        return faces
    return b


def lining_band(center, r, z0, z1, cut_y):
    """A glowing band on the chamber's lining: the lining's own sphere (its segments at each level, r a hair inside it) between
    heights z0 and z1 over its middle, its faces looking in, open at the front as the lining is (cut_y) (the
    user: the rings "aren't aligned with the walls"; flat upright bands till then, standing off the sloped wall and through it)."""
    def b(bm, segs):
        n = max(8, int(segs))   # (the lining's segments: uv_sphere at segs_scale 1)
        geom = bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(6, n // 2), radius=r)
        bmesh.ops.translate(bm, vec=Vector(center), verts=geom["verts"])
        cz = Vector(center).z
        all_ = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=all_, plane_co=(0, 0, cz + z1), plane_no=(0, 0, 1), clear_outer=True)
        all_ = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=all_, plane_co=(0, 0, cz + z0), plane_no=(0, 0, 1), clear_inner=True)
        gone = [f for f in bm.faces if (cut_y(f) if callable(cut_y) else min(v.co.y for v in f.verts) > cut_y)]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        return bm.faces[:]
    return b


def chamfered_box(half, edge):
    """The body's box: half its size each way, its edges chamfered (a convex hull of its corners moved in)."""
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for ax in range(3):
                    p = [sx * half, sy * half, sz * half]
                    p[ax] -= [sx, sy, sz][ax] * edge
                    pts.append(tuple(p))
    return H["solid"](pts)


def clamp(p, q, size):
    """A small block on a ring at p (q: out from the ring's middle), turned to sit across it."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(p), verts=vs)
        return []
    return b


def claw_parts():
    """The Plasma Railgun's four capacitor claws round the oculus (ftclaws, CLAW_K times), crossed (45 degrees off the upright),
    their tips GAP off its orb; their mount disc on a dark post back to the chamber's back wall (the user: "4 of
    the plasma railgun prongs inside around the 4 corners of the walls of the sphere")."""
    c0, rc = CHAMBER
    base = -(0.06 + 0.04)   # (the mount's place, behind the orb: the claws' own units, the railgun's spacing)
    claws, _ = ftclaws.parts(base, 0.0, 0.06, -0.06 - 0.01, 10.0, dark=D, chrome=CH, glow=GLOW, fine=True)
    place = Matrix.Translation(c0) @ Matrix.Scale(CLAW_K, 4)
    out = []
    for name, build, material, keep, first in claws:
        c = C(name, build, material, "base", "Fracture_03", keep, first=first)
        c.xf = place
        out.append(c)
    disc_back = c0.y + (base - 0.002) * CLAW_K
    wall = c0.y - math.sqrt(rc ** 2 - 0.06 ** 2)
    out.append(C("ClawPost", H["cyl"]((c0.x, (disc_back + wall) / 2 - 0.01, c0.z), 0.06, disc_back - wall + 0.03, axis="Y", segs_scale=0.5), D, "base", "Fracture_03", 2))
    out.append(C("ClawPostFoot", H["cyl"]((c0.x, wall + 0.01, c0.z), 0.11, 0.03, axis="Y", segs_scale=0.5), CH, "base", "Fracture_03", 1))
    return out


def oculus_objects(level, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, bare=False):
    """The oculus (ftlitflower, OCULUS_K times, its pupil toward the window: +Y) at one of its levels, its middle at offset."""
    objs = []
    for name, material, me in ftlitflower.meshes(level, (0.0, 0.0, 0.0), GLOW):
        me.transform(Matrix.Translation(Vector(offset)) @ Matrix.Scale(OCULUS_K, 4))
        me.materials.append(mat(material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
        if not bare:
            tag(o, group or INTACT, props)
    return objs


def face_detail(decals, here):
    """The front's detail round the game's meshes, the Smelter's way (the user: "make the face of the synth block
    more finer detailed to match the smelter block better"; later "lets push the level of detail up higher on the synth; lets
    add more decals after making the 3D model much more detailed"): a chrome sill under the LCD; the bay's lips (bolted) and
    its stepped sill (hazard stripes, a serial); a status panel over the terminal's ledge (two lights, the light menu's
    glow; a dial, labels); a dark kick plate along its foot (vents, screws, a barcode). Its parts;
    the decals into here."""
    (x0, y0, z0), (x1, _, z1) = BAY
    out = [C("LcdSill", H["cbox"]((-1.16, HALF - 0.004, LCD_TOP - 2 * LCD_HALF[0] - 0.026), (1.16, HALF + 0.010, LCD_TOP - 2 * LCD_HALF[0] - 0.004)), CH, "base", "Fracture_02", 1)]
    # the bay's lips: dark, round its mouth (top and sides), bolted
    lip = 0.022
    out.append(C("BayLipTop", H["cbox"]((x0 - lip, HALF - 0.035, z1 - lip), (x1 + lip, HALF + 0.004, z1 + 0.012)), D, "base", "Fracture_02", 2))
    for s_ in (-1, 1):
        xa, xb = sorted((s_ * (x1 - 0.004), s_ * (x1 + lip)))
        out.append(C(f"BayLip{s_}", H["cbox"]((xa, HALF - 0.035, z0 - 0.04), (xb, HALF + 0.004, z1 - lip)), D, "base", "Fracture_02", 2))
        for k, z in enumerate((-0.80, -0.30, 0.20, 0.55)):
            out.append(C(f"BayLipBolt{s_}{k}", H["hexagon_bolt"]((s_ * (x1 + lip / 2 - 0.002), HALF + 0.005, z), 0.008, 0.006, (0, 1, 0)), CH, "base", "Fracture_02", 0))
    # its stepped sill: a painted step, a chrome nosing, a dark riser under it
    out.append(C("BaySill", H["cbox"]((x0, y0, z0), (x1, HALF - 0.035, z0 + 0.038)), P, "base", "Fracture_02", 2))
    out.append(C("BaySillNose", H["cbox"]((x0 + 0.003, HALF - 0.05, z0 + 0.026), (x1 - 0.003, HALF - 0.025, z0 + 0.046)), CH, "base", "Fracture_02", 1))   # (its ends
    #   short of the sill's: no shared faces)
    out.append(C("BaySillRiser", H["cbox"]((x0 + 0.004, HALF - 0.035, z0 - 0.04), (x1 - 0.004, HALF + 0.004, z0 + 0.003)), D, "base", "Fracture_02", 2))
    #   (the lips and the riser meet without sharing a face, the riser's top a hair over the bay's floor: no flicker where
    # they'd overlap, late, the user: the bottom front edge flickering)
    y_sill = HALF - 0.035 + 0.0005
    for k, x in enumerate((-0.80, 0.80)):
        ftturret._decal(decals, here, f"DecalSillStripes{k}", "hazard_stripes", (x, y_sill, z0 + 0.013), (0, 1, 0), None, "base", "Fracture_02", 0.6)
    ftturret._decal(decals, here, "DecalSillSerial", "label_serial", (0.0, y_sill, z0 + 0.013), (0, 1, 0), None, "base", "Fracture_02", 0.7)
    ftturret._decal(decals, here, "DecalRiserBarcode", "label_barcode", (0.55, HALF + 0.0045, z0 - 0.02), (0, 1, 0), None, "base", "Fracture_02", 0.9)
    # (the Smelter's pipes either side of the hatch end in their own elbows into the back wall: no stubs on them since
    # late, the user: "the small section of pipe isn't attached")
    # the status panel over the terminal's ledge: painted, its front edges chamfered; two lights, a dial, labels
    plo, phi, ch = (x0 + 0.01, y0, 0.50), (SEAM_X - 0.004, 1.19, z1 - 0.004), 0.018
    pts = []
    for x in (plo[0], phi[0]):
        for z in (plo[2], phi[2]):
            pts.append((x, plo[1], z))
            pts.append((x, phi[1] - ch, z))
            pts.append((x + (ch if x == plo[0] else -ch), phi[1], z + (ch if z == plo[2] else -ch)))
    out.append(C("StatusPanel", H["solid"](pts), P, "base", "Fracture_02", 2))
    yf, zm = phi[1], (plo[2] + phi[2]) / 2
    for k, x in enumerate((-0.98, 0.12)):
        out.append(C(f"LedFrame{k}", H["cbox"]((x - 0.026, yf - 0.004, zm - 0.042), (x + 0.026, yf + 0.006, zm + 0.042)), D, "base", "Fracture_02", 1))
        out.append(C(f"Led{k}", H["cbox"]((x - 0.013, yf - 0.004, zm - 0.028), (x + 0.013, yf + 0.010, zm + 0.028)), GLOW, "base", "Fracture_02", 1))
    out.append(C("DialRing", H["cyl"]((-0.33, yf + 0.004, zm), 0.040, 0.010, axis="Y"), D, "base", "Fracture_02", 1))
    out.append(C("DialKnob", H["cyl"]((-0.33, yf + 0.016, zm), 0.026, 0.026, axis="Y"), CH, "base", "Fracture_02", 1))
    out.append(C("DialPointer", H["cbox"]((-0.333, yf + 0.026, zm), (-0.327, yf + 0.031, zm + 0.022)), D, "base", "Fracture_02", 0))
    ftturret._decal(decals, here, "DecalPanelStrip", "strip_marked", (-0.62, yf + 0.0005, zm), (0, 1, 0), None, "base", "Fracture_02")
    ftturret._decal(decals, here, "DecalPanelSupply", "label_hv_supply", (-0.13, yf + 0.0005, zm + 0.014), (0, 1, 0), None, "base", "Fracture_02", 0.9)
    ftturret._decal(decals, here, "DecalPanelSerial", "label_mainframe", (-0.13, yf + 0.0005, zm - 0.036), (0, 1, 0), None, "base", "Fracture_02", 0.9)
    for x in (plo[0] + 0.035, phi[0] - 0.035):
        ftturret._decal(decals, here, f"DecalPanelScrew{x:.2f}", "screw", (x, yf + 0.0005, zm), (0, 1, 0), None, "base", "Fracture_02", 0.6)
    # the kick plate along its foot
    out.append(C("KickPlate", H["cbox"]((-1.08, HALF - 0.004, -1.165), (1.08, HALF + 0.008, -1.06)), D, "base", "Fracture_02", 2))
    y_kick, z_kick = HALF + 0.0085, -1.1125
    for k, x in enumerate((-0.75, -0.45, 0.45, 0.75)):
        ftturret._decal(decals, here, f"DecalKickVents{k}", "vent_dots", (x, y_kick, z_kick), (0, 1, 0), None, "base", "Fracture_02", 0.9)
    for s_ in (-1, 1):
        ftturret._decal(decals, here, f"DecalKickScrew{s_}", "screw", (s_ * 1.03, y_kick, z_kick), (0, 1, 0), None, "base", "Fracture_02")
        ftturret._decal(decals, here, f"DecalKickSlot{s_}", "slot_dark", (s_ * 0.22, y_kick, z_kick), (0, 1, 0), (1, 0, 0), "base", "Fracture_02")
    ftturret._decal(decals, here, "DecalKickBarcode", "label_barcode", (0.0, y_kick, z_kick), (0, 1, 0), None, "base", "Fracture_02")
    return out


def shell_detail(decals, here):
    """Round the Smelter's panels on its other faces: on the top and bottom, its back's large port's well filled (a dark floor,
    a yellow rim, two slatted vents, the small port on a boss); along the foot of its sides and back the front's dark band
    (vents, screws). Its parts; the decals into here."""
    out = []
    for name, sg in (("Top", 1), ("Bottom", -1)):
        def z(d):   # (a height d under the face, on this side)
            return sg * (HALF - d)
        f0, f1 = sorted((z(1.25 - WELL_FLOOR + 0.012), z(1.25 - WELL_FLOOR - 0.004)))
        out.append(C(f"Well{name}Floor", H["cbox"]((-WELL, -WELL, f0), (WELL, WELL, f1)), D, "base", "Fracture_01", 2))
        r0, r1 = sorted((z(1.25 - WELL_FLOOR - 0.004), z(1.25 - WELL_FLOOR - 0.020)))
        rim = H["carved"](H["cbox"]((-WELL + 0.004, -WELL + 0.004, r0), (WELL - 0.004, WELL - 0.004, r1)),
                          [H["cbox"]((-WELL + 0.05, -WELL + 0.05, r0 - 0.01), (WELL - 0.05, WELL - 0.05, r1 + 0.01))])
        out.append(C(f"Well{name}Rim", rim, "PaintedMetalYellow", "base", "Fracture_01", 1))
        b0, b1 = sorted((z(1.25 - WELL_FLOOR - 0.004), z(0.058)))
        out.append(C(f"Well{name}Boss", H["cbox"]((-0.215, -0.215, b0), (0.215, 0.215, b1)), P, "base", "Fracture_01", 2))
        for k, y in enumerate((-0.43, 0.43)):
            for n in range(5):
                yy = y - 0.08 + n * 0.04
                s0, s1 = sorted((z(1.25 - WELL_FLOOR - 0.004), z(1.25 - WELL_FLOOR - 0.022)))
                out.append(C(f"Well{name}Vent{k}{n}", H["cbox"]((-0.30, yy - 0.008, s0), (0.30, yy + 0.008, s1)), D, "base", "Fracture_01", 1))
        for x in (-0.24, 0.24):
            for y in (-0.24, 0.24):
                ftturret._decal(decals, here, f"Decal{name}Screw{x}{y}", "screw", (x, y, z(0.058) + sg * 0.0005), (0, 0, sg), None, "base", "Fracture_01", 0.5)
    # the foot's band along the sides and back (the front's kick plate's)
    for face, (ax, sg) in {"Right": (0, 1), "Left": (0, -1), "Back": (1, -1)}.items():
        lo, hi = [0.0, 0.0, -1.165], [0.0, 0.0, -1.06]
        lo[1 - ax], hi[1 - ax] = -1.08, 1.08
        lo[ax], hi[ax] = sorted((sg * (HALF - 0.004), sg * (HALF + 0.008)))
        out.append(C(f"Kick{face}", H["cbox"](tuple(lo), tuple(hi)), D, "base", "Fracture_01", 2))
        nrm = [0, 0, 0]
        nrm[ax] = sg
        for k, u in enumerate((-0.6, -0.3, 0.3, 0.6)):
            q = [0.0, 0.0, -1.1125]
            q[1 - ax], q[ax] = u, sg * (HALF + 0.0085)
            ftturret._decal(decals, here, f"DecalKick{face}Vents{k}", "vent_dots", tuple(q), tuple(nrm), None, "base", "Fracture_01", 0.9)
        for k, u in enumerate((-1.03, 1.03)):
            q = [0.0, 0.0, -1.1125]
            q[1 - ax], q[ax] = u, sg * (HALF + 0.0085)
            ftturret._decal(decals, here, f"DecalKick{face}Screw{k}", "screw", tuple(q), tuple(nrm), None, "base", "Fracture_01")
    return out


def body_parts(sm, decals):
    """The block's own model: the body (its chamber, window way, the front's bay and the game's meshes' pockets cut out), the
    chamber's lining, its glowing rings, the claws, the game's meshes, the front's detail, decals."""
    c0, rc = CHAMBER
    cs = []
    pockets = []
    for key, levels in sm.items():   # (a pocket for each of the game's meshes not in the bay: its bounds, a hair round)
        vs = [Vector(v) for v in levels[0]["verts"]]
        lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))) - Vector((0.002,) * 3)
        hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))) + Vector((0.002,) * 3)
        if lo.x >= BAY[0][0] - 0.01 and hi.x <= BAY[1][0] + 0.01 and lo.z >= BAY[0][2] - 0.01 and hi.z <= BAY[1][2] + 0.01:
            continue   # (in the bay: what's behind its back wall hidden in the body)
        if key.startswith(("Shell", "DecalsShell")):
            continue   # (the shell: its boxes below)
        for i in range(3):   # (open to the face it's in)
            if hi[i] > HALF - 0.01:
                hi[i] = HALF + 0.05
            if lo[i] < -HALF + 0.01:
                lo[i] = -HALF - 0.05
        if key.startswith("CustomDisplay"):   # (a screen: its well a little deeper, a dark bezel round it)
            lo.y -= 0.02
        pockets.append(H["cbox"](tuple(lo), tuple(hi)))
    cx, cz, hw, hh, wr = WINDOW
    tunnel = H["loft_y"](rounded(cx, cz, hw, hh, wr), c0.y, rounded(cx, cz, hw, hh, wr), HALF + 0.2)
    bay = H["cbox"](*BAY)
    for name, parts, box, xf in SHELL:   # (the body sunk under the shell's panels: their boxes, moved as they are)
        if not name.startswith("Decals"):
            corners = [Vector((box[i][0], box[j][1], box[k][2])) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
            if xf is not None:
                corners = [xf @ v for v in corners]
            lo = Vector([min(v[a] for v in corners) for a in range(3)])
            hi = Vector([max(v[a] for v in corners) for a in range(3)])
            pockets.append(H["cbox"](tuple(lo), tuple(hi)))
    cs.append(C("Body", H["carved"](chamfered_box(HALF, EDGE), [uv_sphere(tuple(c0), rc, segs_scale=1.0), tunnel, bay] + pockets), P, "base", "Fracture_01", 2))
    cs.append(C("BodyPlain", chamfered_box(HALF - 0.001, EDGE), P, "base", "Fracture_01", 3, first=3))
    # the chamber's lining: dark, open where the window looks in; glowing bands round it (on the lining, 3 mm in: its own
    # facets); the way in lined
    cs.append(C("Lining", uv_sphere(tuple(c0), rc - 0.004, segs_scale=1.0, inward=True, cut_y=in_window), D, "base", "Fracture_03", 2))
    for k, z in enumerate((-0.30, 0.30)):
        cs.append(C(f"LiningGlow{k}", lining_band(tuple(c0), rc - 0.007, z - 0.010, z + 0.010, in_window), GLOW, "base", "Fracture_03", 1))
    y_in = c0.y + 0.2
    cs.append(C("WayIn", window_ring(0.004, -0.004, y_in, BAY[0][1] + 0.012), D, "base", "Fracture_02", 2))
    # the claws round the oculus, on their mount
    cs += claw_parts()
    # the Smelter's meshes (their own levels)
    for key, levels in sm.items():
        piece = TAKEN[key][0]
        b = smelter_part(key, levels)
        keep = 1 if key.startswith("Decals") or key in PIPES else 2   # (the Smelter's decals and pipes: the near levels only, the
        #   far ones within the SDK's 12 materials)
        c = C(key, b, b.slots[0], "base", piece, keep, dict(levels[0]["props"]))   # (not at the farthest level but the outline: the SDK's limit)
        c.slots = b.slots
        cs.append(c)
    # dark trims down its four upright edges
    extra = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = Vector((sx * (HALF - EDGE / 2), sy * (HALF - EDGE / 2), 0))
            n = Vector((sx, sy, 0)).normalized()
            cs.append(C(f"EdgeTrim{sx}{sy}", clamp(tuple(p + n * 0.022), n, (0.06, 0.06, 2 * HALF - 0.30)), D, "base", "Fracture_01", 1))
    here = []
    cs += shell_detail(decals, here)
    cs += face_detail(decals, here)
    for name, build, material, part, piece, keep, props, first in here + extra:
        cs.append(C(name, build, material, part, piece, keep, props, first))
    return cs


# ------------------------------------------------------------------------------------------------------------ the objects
def tag(o, g, props):
    o["Group"] = g
    o["ColliderMeshGroups"] = g
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


def realise(c, segs, suffix="", group=None, props=None, offset=Vector((0, 0, 0)), dent=0.0, bare=False):
    me = bpy.data.meshes.new(c.name)
    bm = bmesh.new()
    smooth = c.build(bm, segs) or []
    for f in smooth:
        if f.is_valid:
            f.smooth = True
    if getattr(c, "xf", None) is not None:
        bmesh.ops.transform(bm, matrix=c.xf, verts=bm.verts)
    bmesh.ops.translate(bm, vec=offset, verts=bm.verts)
    if dent > 0:
        from mathutils import noise
        bm.normal_update()
        for v in bm.verts:
            d = noise.noise(v.co * 2.2 + Vector((3.1, 7.7, 1.3)))
            if d > 0.15:
                v.co -= v.normal * dent * (d - 0.15)
    bm.normal_update()
    if not getattr(c.build, "own_uv", False):
        H["box_uv"](bm)
        if c.material in ftturret.GLOW_MATERIALS:
            ftturret.glow_uv(bm)
    if not bm.faces:
        bm.free()
        bpy.data.meshes.remove(me)
        return None
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(c.name, me)
    bpy.context.scene.collection.objects.link(o)
    for m in getattr(c, "slots", None) or [c.material]:
        o.data.materials.append(mat(m + suffix))
    if not bare:
        g = group or c.piece
        hide = c.piece.endswith("_Hide")   # (the Smelter's screens: in the whole model their own group, as the screens name them;
        if hide:                            # in the broken ones their piece's)
            g = c.piece if group == INTACT else c.piece[:-len("_Hide")]
        tag(o, g, {k: v for k, v in {**c.props, **(props or {})}.items() if k.lower() != "group"})
        if hide:
            o["ConstructionMeshVisibility"] = "AlwaysHidden"
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


OWN = ("oculus",)   # (the part of its own)


def outline(kind):
    """The farthest level: the body a box (one material, under 32 triangles)."""
    return [C("OutlineBody", H["cbox"]((-HALF, -HALF, -HALF), (HALF, HALF, HALF)), P, "base", "Fracture_01", 9)]


def build_level(kind, level, cs, own):
    """kind: base (the block whole, without its parts of their own), fractured, deformed (in pieces, still copies of those in the
    chamber's piece), or one of OWN (alone, about its middle)."""
    clear()
    if kind in OWN:
        return oculus_objects(level, props={"Type": "Subpart"})
    pieces = kind != "base"
    if level == FAR:
        return [o for c in outline(kind) for o in [realise(c, 8, group=INTACT, bare=pieces)] if o]
    objs = []
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        o = realise(c, LEVELS[level], group=None if pieces else INTACT, dent=0.015 if kind == "deformed" else 0.0)
        if o:
            objs.append(o)
    if pieces and level < FAR - 1:   # (the oculus, still, in the chamber's piece: hidden while its part of its own is there; not
        # at the farthest level but the outline: the SDK's limit there)
        objs += oculus_objects(min(level + 1, ftlitflower.LEVELS - 1), CHAMBER[0], suffix="_Subpart", group="Fracture_03", props={"Type": "Subpart"})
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


# ------------------------------------------------------------------------------------------------------------ the forge
sdk = H["find_sdk_folder"]()
decals = ftdecal.load(sdk)
sm = load_smelter(sdk)
cs = body_parts(sm, decals)
own = {}
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "oculus": f"{STEM}_Oculus"}
parts_by_kind, materials, triangles, plans, unlocked, piece_boxes = {}, {}, {}, {}, [], {}
for kind, base_name in names.items():
    last = ftlitflower.LEVELS - 1 if kind in OWN else FAR
    counts = []
    for level in range(last + 1):
        objs = build_level(kind, level, cs, own)
        counts.append(triangles_of(objs))
        if os.environ.get("FORGE_DEBUG") == kind:
            print(f"DEBUG {kind} level {level}:", sorted(((triangles_of([o]), o.name) for o in objs), reverse=True)[:16])
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = H["sdk_plan"](lo, hi, counts[0], kind in ("fractured", "deformed"))
    chosen = [0]
    if kind in OWN or counts[0] > limits[0]:
        chosen = list(range(last + 1))   # (all its own levels, its limits unlocked in its meta: the turrets' oculi's way)
        unlocked.append(kind)
    else:
        for limit in limits[1:]:
            level = chosen[-1] + 1
            while level <= last and (counts[level] > limit or counts[level] == 0):
                level += 1
            if level > last:
                chosen = list(range(last + 1))
                unlocked.append(kind)
                break
            chosen.append(level)
    if any(counts[level] == 0 for level in chosen):
        raise SystemExit(f"forge: the {kind} model would have an empty level (the game's renderer asserts on one): {counts}")
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "counts": counts, "size": [round(v, 4) for v in (hi - lo)]}
    for f in os.listdir(OUT):
        if f.startswith(base_name + "_LOD") and f.endswith((".fbx", ".fbx.meta")):
            os.remove(os.path.join(OUT, f))
    for lod, level in enumerate(chosen):
        objs = build_level(kind, level, cs, own)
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
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p]
                    if not po:
                        raise SystemExit(f"forge: piece {p} has nothing in it")
                    piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
    print(f"forge: {kind}: levels {counts} -> LODs {triangles[kind]} (the SDK's {limits}{', unlocked' if kind in unlocked else ''})")

# collision: the block's box; its pieces' boxes
box = H["box_points"](Vector((-HALF, -HALF, -HALF)), Vector((HALF, HALF, HALF)))
H["write_gltf"](os.path.join(OUT, f"{STEM}_Base_collision.gltf"), [("Body", *H["hull"](box))])
for kind in ("fractured", "deformed"):
    H["write_gltf"](os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
                    [(p, *H["hull"](H["box_points"](*piece_boxes[p]))) for p in PIECES])


# ------------------------------------------------------------------------------------------------------------- the icon
def render_icon():
    clear()
    for c in cs:
        if c.first == 0:
            realise(c, LEVELS[0], bare=True)
    oculus_objects(0, CHAMBER[0], bare=True)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 4.4
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, 0, 0))
    cam.location = target + Vector((8.0, 12.0, 7.0))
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


def game(p):
    """Blender (x, y, z) to the game's axes (x, z, -y)."""
    return [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]


moved = {}   # the Smelter's dummies that moved with their meshes: their new place (Blender) and turn (the game's quaternion)
for key, (piece, xf) in TAKEN.items():
    if xf is None or key.startswith("NarrowLCD"):
        continue
    moved[key] = {"matrix": [list(r) for r in xf]}
layout = {
    "stem": STEM, "glow": GLOW, "half": HALF, "chamber": game(CHAMBER[0]),
    "oculus_axis": [0, 0, -1],   # (the part of its own: the oculus at the chamber's middle, turning about its axle, toward the window)
    "moved": moved, "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": 1000,
    "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cs)} parts, triangles {triangles}, unlocked {unlocked} -> {OUT}")
