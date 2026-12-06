# Forges the Laser Ship Grinder (L.A.S.E.R): a ship grinder block on the game's large grinder's footprint (Blocks/
# Grinder/400: 2.5 x 2.5 x 4 m, its large conveyor port in the back where the game's is; the housing only as
# wide as the large straight conveyor tube, so no side ports), the
# Mk5 hand grinder's look (tools/grinder/forge_laser_grinder.py) at block size: its coil barrel turning about its length,
# its Flower of Life oculus (tools/ftglobeflower.py) on an upright axle in a socket on a rail under the barrel.
# The user: "a ship based tool for a the laser grinder based on the existing grinder blocks for size; for looks lets base it
# off the hand-held laser grinder"; chose the large size only.
#
#   blender --background --factory-startup --python tools/shipgrinder/forge_laser_ship_grinder.py -- <out folder> [--sdk <Mod SDK>] [--preview <folder>]
#
# Writes (<out>: sdkmod/LASER/Assets/LaserShipGrinder):
#   LaserShipGrinder_Base*.fbx       the block without its turning parts -> _Base_collision.gltf (housing, barrel and rail,
#                                    the front's cells as occupancy, mount faces on the housing's back and sides)
#   LaserShipGrinder_Fractured*.fbx  in 3 pieces (Fracture_01 the housing's back with the ports, 02 its front and the rail's
#                                    root, 03 the rest with still copies of the barrel and oculus) -> _Fractured_collision.gltf
#   LaserShipGrinder_Deformed*.fbx   the same, dented -> _Deformed_collision.gltf
#   LaserShipGrinder_Barrel*.fbx     the barrel alone (turning about its length), its origin on its axis at its foot
#   LaserShipGrinder_Oculus*.fbx     the oculus alone (turning about its upright axle), its middle at its origin
#   LaserShipGrinder_200.png         the build menu icon
#   tools/shipgrinder/layout.json    what make_laser_ship_grinder.py needs
# Coordinates: Blender, metres, Z up, +Y ahead (the grinding end); the block's middle at the origin; the game's model space is
# (x, z, -y), block space that + 0.125.
import bpy, bmesh, sys, os, json, math, struct, base64
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ftturret  # noqa: E402  (shapes)
import ftdecal  # noqa: E402  (the game's own decals)
import ftglobeflower  # noqa: E402  (the hand grinder's oculus: its Flower of Life all round)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def option(name):
    if name in argv:
        i = argv.index(name)
        value = argv[i + 1]
        del argv[i:i + 2]
        return value
    return None


SDK = option("--sdk")
PREVIEW = option("--preview")
if not argv:
    raise SystemExit("usage: forge_laser_ship_grinder.py -- <out folder> [--sdk <Mod SDK folder>] [--preview <folder>]")
OUT = os.path.abspath(argv[0])
os.makedirs(OUT, exist_ok=True)
LAYOUT = os.path.join(HERE, "layout.json")
STEM = "LaserShipGrinder"
P, D, CH, METAL = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome", "BrushedMetal"
GLOW = "EmissiveWhite"            # its glow's slot (the make script: its own glow, in the block's paint)
YELLOW, PORT = "PaintedMetalYellow", "ConveyorsAtlas"
GLOW_UV = (0.42, 0.5)             # a glowing part's place in the glow's picture (tools/ftglow.py): full strength

# ---- the block
HALF, BACK, FRONT = 1.25, -2.0, 2.0
REACH = 8.0                       # m: it grinds from its front face out this far (the user: "8 m reach"): a ball REACH round,
ZONE = (FRONT + REACH / 2, REACH / 2)   # its middle (y) and radius (the game's block grinders grind one ball's blocks)
# the housing as wide and high as the game's large straight conveyor tube (LargeConveyorStraight: 1.52 m across, ports only
# front and back), so a tube carries it end on (the user: "trim the stand down... the same width size as the
# straight large conveyor section piece"); the block keeps the large grinder's 2.5 x 2.5 x 4 m cells
TUBE = 0.75                       # the tube's half width (its model 0.761; its cells, as ours, 0.75: six of 0.25 m)
RIM, RIM_CH = TUBE, 0.14          # the housing's dark rims (an octagon: half width, corner cut)
SHELL, SHELL_CH = TUBE - 0.01, 0.135   # its painted shell
CORE, CORE_CH = 0.60, 0.12        # the dark core inside it
LEVELS = [48, 16, 10, 6]          # the forge's levels: round things' segments
FAR = len(LEVELS)                 # (the outline: after them)
INTACT = "Fracture_04"            # the whole model's group
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03"]
CRITICAL = ["Fracture_01", "Fracture_03"]   # lost, it's wrecked: the housing's back (its ports) or the barrel and oculus

# ---- the hand grinder's barrel (its units: x along it from where it turns, metres), KL times along it and KR across here (a
# 2.5 m block: thicker than the hand tool's for its length)
KL, KR = 6.0, 8.0
SHAFT = (0.0, 0.050, 0.026)       # dark drive shaft: from, to, radius
REAR = (0.046, 0.064, 0.057, 24)  # chrome collar: from, to, radius, its knurl's ridges
BREECH = (0.064, 0.150, 0.058, 0.0025)   # eight flats: from, to, radius round its corners, its edges' bevel
CHAMFER = (0.150, 0.164, 0.044)
GLOW_RING = (0.170, 0.0425, 0.0034)      # x, radius, tube
CORE_ROD = (0.164, 0.338, 0.020)  # chrome core
CHANNELS = (0.172, 0.332, 0.0040, 4)     # glowing strips along the core: from, to, width, how many
RODS = (0.164, 0.338, 0.037, 6, 0.0042)  # from, to, at, how many, radius
PACKS = ((0.184, 0.220), (0.236, 0.272), (0.288, 0.324))   # coil packs: a glowing wire wound round, a dark ring at each end
WIND = (0.0305, 0.0032, 6)        # its winding's radius, the wire's radius, its turns
PACK_RING = (0.0035, 0.0415)      # the packs' end rings: width, radius
CLAMPS = (((0.226, 0.232), (0.278, 0.284)), 0.0455, 6)   # clamp bands: (from, to) each, radius, bolts
FINS = (0.0012, 0.022, 0.0425, (0.177, 0.180, 0.332, 0.335))   # cooling fins: thickness, inner and outer radius, where
CUP = (0.338, 0.374, 0.050, 0.0435, 0.346)   # chrome muzzle cup: from, to, outside, bore, its floor
HALO = (0.3715, 0.0448, 0.0016)   # glowing ring inside the cup's lip: x, radius, tube
MOUNT = (0.036, 0.064, 0.0635, 0.0592)   # the mount ring round the collar: from, to, outside, inside (its back the housing's face)
OCULUS_GAP = 0.006                # from the cup's lip to the orb
BEAM_BACK = 0.006                 # the beam starts this far inside the orb's front
SPIN = (360, 720, 360)            # the barrel's turn while it works: degrees a second, speeding up, slowing (the hand grinder's)
OCULUS_SPIN = (540, 1080, 540)    # the oculus's, about its axle
# (here)
OCULUS_SCALE = 0.40 * KR          # the Plasma Cannon's oculus at the hand grinder's size, KR times (it fills the cup's bore)
OCULUS_R = ftglobeflower.R * OCULUS_SCALE
ORB_FRONT = 1.94                  # y: the orb's front, just inside the block's front face
Y_OC = ORB_FRONT - OCULUS_R       # the oculus's middle (on the barrel's line, x 0, z 0)
Y0 = Y_OC - KL * (CUP[1] + OCULUS_GAP) - OCULUS_R   # where the barrel turns (its own x 0)
FACE = Y0 + KL * MOUNT[0]         # the housing's front face
AXLE_END = ftglobeflower.AXLE[1] * OCULUS_SCALE   # the oculus's axle stub, this far under its middle
RAIL = (0.26, 0.14, -0.071 * KR)  # the rail under the barrel: width, height, its middle's height
SOCKET = (0.11, 0.10)             # the oculus's socket on the rail's end: radius, its rim's height over the rail
SPLIT = FACE - 0.56               # the housing's two pieces meet here (y)
TIP = ORB_FRONT - BEAM_BACK * KL  # y: where the beam starts (along +y)
STRETCH = Matrix.Diagonal((KL, KR, KR, 1.0))   # (barrel units: KL along, KR across)
BARREL_OWN = Matrix.Rotation(math.pi / 2, 4, "Z") @ STRETCH   # (-> the barrel's own space: its foot at its origin, along +y)
BARREL_XF = Matrix.Translation((0, Y0, 0)) @ BARREL_OWN      # (-> here)
OCULUS_OWN = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Scale(OCULUS_SCALE, 4)   # (its axle up, its pupil on top)
OCULUS_LEVELS = (0, 1, 2, 4)      # ftglobeflower's levels it shows (the hand grinder's)
BARREL_LEVELS = 4                 # the barrel's own: fine, 16 and 10 round, an outline

COLOURS = {P: (0.46, 0.48, 0.50, 1), D: (0.12, 0.125, 0.13, 1), CH: (0.80, 0.81, 0.82, 1), METAL: (0.58, 0.58, 0.60, 1),
           GLOW: (0.43, 0.63, 1.0, 1), YELLOW: (0.85, 0.66, 0.10, 1), PORT: (0.30, 0.31, 0.32, 1)}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        base = name.replace("_Subpart", "")
        m.diffuse_color = COLOURS.get(base, (0.9, 0.6, 0.1, 1) if base.startswith("AtlasDecal") else (0.5, 0.5, 0.5, 1))
    return m


def find_sdk_folder():
    if SDK:
        return SDK
    from fttools import find_sdk
    p = find_sdk(None)
    if not p:
        raise SystemExit("forge: the Mod SDK wasn't found: pass --sdk <folder>")
    return str(p)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ------------------------------------------------------------------------------------------------- making objects
def box_uv(bm, scale=0.5):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            co = lp.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            lp[uv].uv = (u * scale, v * scale)


def make(name, bm, material, smooth=False, xf=None, own_uv=False):
    """An object from a bmesh: in material (a glowing one on the glow picture's full middle), xf applied, faces smooth or not
    (smooth: True, False or a list of faces)."""
    if xf is not None:
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts[:])
    if bm.edges and all(e.is_manifold for e in bm.edges):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    if not own_uv:
        if material.replace("_Subpart", "") == GLOW:
            uv = bm.loops.layers.uv.verify()
            for f in bm.faces:
                for lp in f.loops:
                    lp[uv].uv = GLOW_UV
        else:
            box_uv(bm)
    faces = set(smooth) if isinstance(smooth, list) else None
    for f in bm.faces:
        f.smooth = (f in faces) if faces is not None else bool(smooth)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if not me.polygons:
        bpy.data.meshes.remove(me)
        return None
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(material))
    return o


def built(builder, segs):
    """A bmesh from an ftturret-style builder (bm, segs) -> smooth faces; and those faces."""
    bm = bmesh.new()
    smooth = builder(bm, segs) or []
    return bm, smooth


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
    a = math.radians(ang)
    return (x, centre[0] + r * math.sin(a), centre[1] + r * math.cos(a))


def ring_x(x, r, n, ang0=0.0, centre=(0.0, 0.0)):
    return [at(x, r, ang0 + 360 * i / n, centre) for i in range(n)]


def cylinder(x0, x1, r, n, centre=(0.0, 0.0), caps=True, ang0=0.0):
    return loft([ring_x(x, r, n, ang0, centre) for x in (x0, x1)], caps)


def lathe_x(profile, n, closed=False, caps=False, centre=(0.0, 0.0)):
    return loft([ring_x(x, r, n, 0.0, centre) for x, r in profile], caps=caps, closed=closed)


def annulus_x(x0, x1, outer, inner, n, centre=(0.0, 0.0)):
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
    n = max(2, int(turns * per_turn))
    pts = []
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


def octagon_x(x, r, bevel, inset=0.0):
    """The breech's outline at x (the hand grinder's: flat k facing 45 k degrees round from the top)."""
    pts = []
    apothem = r * math.cos(math.radians(22.5)) - inset
    half_w = apothem * math.tan(math.radians(22.5))
    for k in range(8):
        n = math.radians(45 * k)
        normal, tangent = Vector((0, math.sin(n), math.cos(n))), Vector((0, math.cos(n), -math.sin(n)))
        centre = Vector((x, 0, 0)) + normal * apothem
        if bevel > 0:
            pts += [tuple(centre - tangent * (half_w - bevel)), tuple(centre + tangent * (half_w - bevel))]
        else:
            pts.append(tuple(centre - tangent * half_w))
    return pts


def rod(x0, x1, r, ang, radius, sides):
    a = math.radians(ang)
    c = Vector((0, r * math.sin(a), r * math.cos(a)))
    out, side = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))

    def ring(x, rr):
        return [tuple(Vector((x, 0, 0)) + c + rr * (math.cos(math.tau * i / sides) * out + math.sin(math.tau * i / sides) * side)) for i in range(sides)]
    ch = radius * 0.4
    return loft([ring(x0, radius - ch), ring(x0 + ch, radius), ring(x1 - ch, radius), ring(x1, radius - ch)])


def bolt(x, r, ang, size, height):
    a = math.radians(ang)
    out, side = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))
    base = Vector((x, 0, 0)) + out * (r - 0.0004)

    def ring(h, s):
        return [tuple(base + out * h + s * (math.cos(math.tau * i / 6) * Vector((1, 0, 0)) + math.sin(math.tau * i / 6) * side)) for i in range(6)]
    return loft([ring(0, size), ring(height, size), ring(height + 0.0006, size * 0.75)])


def strip(x0, x1, r, ang, width, depth):
    a = math.radians(ang)
    out, side = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))
    corners = [r * out + side * (s * width / 2) + out * (t * depth / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return loft([[tuple(Vector((x, 0, 0)) + p) for p in corners] for x in (x0, x1)])


def flipped(bm):
    """Its faces turned the other way (an open shell built inside out: the game draws only faces' fronts)."""
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def knurled(x0, x1, r, ridges, depth=0.0016):
    n = ridges * 2
    out = [(r if i % 2 == 0 else r - depth) for i in range(n)]

    def ring(x, s=0.0):
        return [at(x, out[i] - s, 360 * i / n) for i in range(n)]
    ch = 0.0015
    return loft([ring(x0, ch), ring(x0 + ch), ring(x1 - ch), ring(x1, ch)])


def decal(name, piece, centre, normal, right, scale, xf=None, suffix="", lift=0.0006):
    """One of the game's decal pieces laid on a face (ftdecal.lay), its own atlas UVs; xf: centre, normal and right given in
    barrel units, laid where xf puts them at scale x KR (not stretched with the barrel)."""
    if xf is not None:
        m3 = xf.to_3x3()
        centre, normal, right = xf @ Vector(centre), (m3.inverted().transposed() @ Vector(normal)).normalized(), (m3 @ Vector(right)).normalized()
        scale *= KR
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    for poly in ftdecal.lay(piece, centre, normal, right, scale, lift=lift):
        f = bm.faces.new([bm.verts.new(p) for p, _ in poly])
        for lp, (_, tex) in zip(f.loops, poly):
            lp[uv].uv = tex
    return make(name, bm, piece["mat"] + suffix, own_uv=True)


# ------------------------------------------------------------------------------------------------------- the barrel
# the hand grinder's decals on the breech's flats (flat k faces 45 k degrees round from the top): piece, flat, x, scale (barrel
# units: the game's size times KR x scale), its print along the barrel (else across), at the second level too
BREECH_MID = (BREECH[0] + BREECH[1]) / 2
DECALS = [("label_hv_hazard", 0, BREECH_MID, 0.22, True, True), ("slot_dark", 1, BREECH_MID, 0.3, False, True),
          ("vent_dots", 2, BREECH_MID, 0.2, True, True), ("slot_dark", 3, BREECH_MID, 0.3, False, True),
          ("label_serial", 4, BREECH_MID, 0.26, True, True), ("slot_dark", 5, BREECH_MID, 0.3, False, True),
          ("strip_marked", 6, BREECH_MID, 0.16, True, True), ("slot_dark", 7, BREECH_MID, 0.3, False, True)]
DECALS += [("screw", k, BREECH_MID + s * 0.033, 0.12, True, False) for k in range(8) for s in (-1, 1)]
CUP_DECALS = [("chevrons", a, (CUP[0] + CUP[1]) / 2 - 0.002, 0.24) for a in (45, 135, 225, 315)]


def barrel_objects(level, xf, suffix=""):
    """The barrel at one of its own levels (BARREL_LEVELS: 0 fine, 1 and 2 plainer, the last an eight-sided prism), its parts
    placed by xf (barrel units to here or to its own space); materials with suffix (the broken models' still copy)."""
    def mk(name, bm, material, smooth=False):
        return make(name, bm, material + suffix, smooth, xf)
    out = []
    if level >= BARREL_LEVELS - 1:   # (its outline)
        out.append(mk("BarrelOutline", loft([octagon_x(x, BREECH[2] - 0.004, 0.0) for x in (REAR[0], CUP[1])]), D))
        return [o for o in out if o]
    fine = level == 0
    n = (48, 16, 10)[level]
    if fine:
        out.append(mk("Shaft", cylinder(SHAFT[0], SHAFT[1], SHAFT[2], 16), D))
    out.append(mk("Rear", knurled(REAR[0], REAR[1], REAR[2], REAR[3]) if fine else cylinder(REAR[0], REAR[1], REAR[2], n), CH, True))
    bx0, bx1, br, bev = BREECH
    if fine:
        stations = [octagon_x(bx0, br, bev, 0.002), octagon_x(bx0 + 0.002, br, bev), octagon_x(bx1 - 0.002, br, bev), octagon_x(bx1, br, bev, 0.002)]
    else:
        stations = [octagon_x(bx0, br, 0.0), octagon_x(bx1, br, 0.0)]
    out.append(mk("Breech", loft(stations), D))
    cx0, cx1, cr = CHAMFER
    k = len(stations[-1])
    out.append(mk("Chamfer", flipped(loft([stations[-1], ring_x(cx1, cr, k, -180 / k + 90 if fine else -22.5 + 90)], caps=False)), D, fine))
    gx, gr, gt = GLOW_RING
    if fine:
        out.append(mk("GlowRing", torus_x(gx, gr, gt, 48, 8), GLOW, True))
        out += [mk(f"GlowRingSide{s}", annulus_x(gx + s * 0.0055 - 0.0015, gx + s * 0.0055 + 0.0015, gr + 0.0022, CORE_ROD[2], n), D) for s in (-1, 1)]
    else:
        out.append(mk("GlowRing", cylinder(gx - gt, gx + gt, gr + gt, n), GLOW))
    out.append(mk("Core", cylinder(CORE_ROD[0], CORE_ROD[1], CORE_ROD[2], 24 if fine else 8), CH, True))
    r0, r1, r_at, nr, radius = RODS
    out += [mk(f"Rod{i}", rod(r0, r1, r_at, 360 * i / nr + 30, radius, 8) if level < 2 else strip(r0, r1, r_at, 360 * i / nr + 30, 2 * radius, 2 * radius),
               METAL if level < 2 else D, level < 2) for i in range(nr)]
    if fine:
        c0, c1, cw, nc = CHANNELS
        out += [mk(f"Channel{i}", strip(c0, c1, CORE_ROD[2] + 0.0003, 360 * i / nc, cw, 0.0006), GLOW) for i in range(nc)]
    wr, ww, turns = WIND
    pw, pr = PACK_RING
    for i, (p0, p1) in enumerate(PACKS):
        if fine:
            out.append(mk(f"Winding{i}", helix(p0 + pw, p1 - pw, wr, ww, turns, 20, 6, phase=i * 1.3), GLOW, True))
            out += [mk(f"PackRing{i}{s}", annulus_x(x - pw / 2, x + pw / 2, pr, CORE_ROD[2], n), D) for s, x in ((0, p0 + pw / 2), (1, p1 - pw / 2))]
        else:
            out.append(mk(f"Winding{i}", cylinder(p0 + pw, p1 - pw, wr + ww, n), GLOW))
    spans, clr, nb = CLAMPS
    for i, (a0, a1) in enumerate(spans):
        out.append(mk(f"Clamp{i}", annulus_x(a0, a1, clr, CORE_ROD[2], n) if fine else cylinder(a0, a1, clr, n), D))
        if fine:
            out += [mk(f"Bolt{i}{j}", bolt((a0 + a1) / 2, clr, 360 * j / nb + 15, 0.0024, 0.0016), CH) for j in range(nb)]
    if level < 2:
        ft, fi, fo, xs = FINS
        out += [mk(f"Fin{i}", annulus_x(x - ft / 2, x + ft / 2, fo, fi, 40 if fine else 16), D) for i, x in enumerate(xs)]
    ux0, ux1, outer, bore, floor = CUP
    if fine:
        out.append(mk("Cup", flipped(lathe_x([(ux0, CORE_ROD[2]), (ux0, outer - 0.006), (ux0 + 0.006, outer), (ux1 - 0.002, outer), (ux1, outer - 0.002),
                                              (ux1, bore), (floor, bore)], n)), CH, True))
    else:
        out.append(mk("Cup", flipped(lathe_x([(ux0, outer), (ux1, outer), (ux1, bore), (floor, bore)], n)), CH, True))
    out.append(mk("CupFloor", flipped(lathe_x([(floor, bore + 0.0005), (floor, 0.0)], n)), D)) # (all three were inside out before)
    hx, hr, ht = HALO
    out.append(mk("Halo", torus_x(hx, hr, ht, n, 6) if fine else cylinder(hx - ht, hx + ht, hr - ht, n), GLOW, fine))
    if level < 2:   # (the game's decals: the nearest two levels, the screws the nearest)
        apothem = BREECH[2] * math.cos(math.radians(22.5))
        for i, (key, kk, x, scale, along, far) in enumerate(DECALS):
            if level > 0 and not far:
                continue
            nrm = Vector((0, math.sin(math.radians(45 * kk)), math.cos(math.radians(45 * kk))))
            right = Vector((1, 0, 0)) if along else Vector((0, math.cos(math.radians(45 * kk)), -math.sin(math.radians(45 * kk))))
            out.append(decal(f"Decal{i}", ftdecal.get(DECAL_LIB, key), Vector((x, 0, 0)) + nrm * apothem, nrm, right, scale, xf, suffix,
                             lift=0.0015))
        if fine:
            for i, (key, ang, x, scale) in enumerate(CUP_DECALS):
                nrm = Vector((0, math.sin(math.radians(ang)), math.cos(math.radians(ang))))
                out.append(decal(f"CupDecal{i}", ftdecal.get(DECAL_LIB, key), Vector((x, 0, 0)) + nrm * CUP[2], nrm, Vector((1, 0, 0)), scale, xf,
                                 suffix, lift=0.002))
    return [o for o in out if o]


def oculus_objects(level, xf, suffix=""):
    """The oculus at one of ftglobeflower's levels, placed by xf (its own space: middle at the origin, axle +y)."""
    out = []
    for name, material, me in ftglobeflower.meshes(level, (0.0, 0.0, 0.0), GLOW):
        me.transform(xf)
        me.materials.append(mat(material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    return out


# ---------------------------------------------------------------------------------------- the game's conveyor ports
def load_ports(sdk):
    """The game's large grinder's back conveyor port (its sides' small ones aren't used: their yellow frames,
    handles and faces), where they sit in its model (the same places on ours), from its levels 0, 1 and 2: {(section,
    material): [mesh data at our levels 0..3, None far off]}, and each port's box ((lo, hi) corners)."""
    folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", "Blocks", "Grinder", "400", "Models", "NonFractured")
    found, boxes = {}, {}
    for lod, f in enumerate(("Grinder400.fbx", "Grinder400_LOD1.fbx", "Grinder400_LOD2.fbx")):
        clear()
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, f))
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            section = o.get("SECTION") if o.type == "MESH" else None
            if section != "ConveyorBack":   # (its sides' small ports: not on ours since it's tube wide)
                continue
            me, m = o.data, o.matrix_world
            names = [s.material.name.split(".")[0] if s.material else "" for s in o.material_slots]
            uv = me.uv_layers[0]
            flip = m.to_3x3().determinant() < 0
            pts = [m @ v.co for v in me.vertices]
            for slot, name in enumerate(names):
                if name not in (YELLOW, PORT):
                    continue
                polys = [p for p in me.polygons if p.material_index == slot]
                if not polys:
                    continue
                levels = found.setdefault((section, name), [None] * (FAR + 1))
                d = levels[lod] or {"verts": [], "faces": [], "uvs": [], "smooth": []}
                used = sorted({v for p in polys for v in p.vertices})
                base = len(d["verts"])
                remap = {v: base + i for i, v in enumerate(used)}
                d["verts"] += [tuple(pts[v]) for v in used]
                for p in polys:
                    idx, t = [remap[v] for v in p.vertices], [tuple(uv.data[li].uv) for li in p.loop_indices]
                    if flip:
                        idx.reverse(); t.reverse()
                    d["faces"].append(idx); d["uvs"].append(t); d["smooth"].append(p.use_smooth)
                levels[lod] = d
                if lod == 0:
                    lo, hi = boxes.get(section, ([9.0] * 3, [-9.0] * 3))
                    boxes[section] = ([min(lo[i], min(pts[v][i] for v in used)) for i in range(3)],
                                      [max(hi[i], max(pts[v][i] for v in used)) for i in range(3)])
    for key, levels in found.items():
        if not all(levels[:3]):
            raise SystemExit(f"forge: the game's large grinder's {key[0]} port has no {key[1]} at a level")
        levels[3] = levels[2]
    want = {"ConveyorBack": ((-0.66, -2.01, -0.66), (0.66, -1.87, 0.66))}
    for section, (lo, hi) in want.items():
        got = boxes.get(section)
        if not got or any(got[0][i] < lo[i] or got[1][i] > hi[i] for i in range(3)):
            raise SystemExit(f"forge: the game's large grinder's {section} port isn't where it was ({got})")
    print(f"forge: the game's ports: {sorted((k, [len(l['faces']) if l else 0 for l in v]) for k, v in found.items())}")
    return found, boxes


def port_mesh(name, d, material, section, suffix=""):
    bm = bmesh.new()
    vs = [bm.verts.new(co) for co in d["verts"]]
    uv = bm.loops.layers.uv.verify()
    smooth = []
    for idx, t, sm in zip(d["faces"], d["uvs"], d["smooth"]):
        try:
            f = bm.faces.new([vs[i] for i in idx])
        except ValueError:   # (a face twice over)
            continue
        for lp, c in zip(f.loops, t):
            lp[uv].uv = c
        if sm:
            smooth.append(f)
    o = make(name, bm, material + suffix, smooth, own_uv=True)
    if o:
        o["SECTION"] = section
    return o


# ------------------------------------------------------------------------------------------------------- the housing
def prism_y(poly, y0, y1):
    """A prism along y over a convex polygon across it ((x, z) points), from y0 to y1."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y0, z)) for x, z in poly]
    hi = [bm.verts.new((x, y1, z)) for x, z in poly]
    bm.faces.new(lo)
    bm.faces.new(hi)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def joined(bms):
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("j")
        b.to_mesh(me)
        b.free()
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
    return out


def cbox(lo, hi):
    bm = bmesh.new()
    geom = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(hi) - Vector(lo), verts=geom["verts"])
    bmesh.ops.translate(bm, vec=(Vector(hi) + Vector(lo)) / 2, verts=geom["verts"])
    return bm


def bar(p0, p1, width, height, up=(0, 0, 1)):
    """A box from p0 to p1, width wide and height high (its height along up)."""
    bm = bmesh.new()
    a, c = Vector(p0), Vector(p1)
    ax = (c - a).normalized()
    u = Vector(up)
    u = (u - ax * u.dot(ax)).normalized()
    s = ax.cross(u).normalized()
    vs = [bm.verts.new(t + s * (i * width / 2) + u * (j * height / 2)) for t in (a, c) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(vs[:4])
    bm.faces.new(vs[4:])
    for k in range(4):
        m = (k + 1) % 4
        bm.faces.new([vs[k], vs[m], vs[4 + m], vs[4 + k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def cyl_y(x, z, y0, y1, r, n):
    """A cylinder along y."""
    return lathe_y([(y0, 0.0), (y0, r), (y1, r), (y1, 0.0)], n, x, z)


def lathe_y(profile, n, x=0.0, z=0.0):
    """A profile [(y, r), ...] turned round the line along y through (x, z)."""
    bm = bmesh.new()
    rings = [[bm.verts.new((x + r * math.cos(math.tau * k / n), y, z + r * math.sin(math.tau * k / n))) for k in range(n)] for y, r in profile]
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            try:
                bm.faces.new((a[k], b[k], b[j], a[j]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def less_rect(poly, x0, x1, z0, z1):
    """A convex polygon less a rectangle: convex pieces."""
    clip, area = ftturret.clip, ftturret.area
    out = [clip(poly, lambda x, z: x0 - x), clip(poly, lambda x, z: x - x1)]
    mid = clip(clip(poly, lambda x, z: x - x0), lambda x, z: x1 - x)
    out += [clip(mid, lambda x, z: z0 - z), clip(mid, lambda x, z: z - z1)]
    return [q for q in out if ftturret.area(q) > 1e-6]


BACK_RIM = (BACK, BACK + 0.12)
FRONT_RIM = (FACE - 0.12, FACE)


def housing_objects(level, suffix="", rail=True):
    """The block's own parts at a forge level (FAR: the outline), each with its fracture piece (o["Piece"]): the housing
    (an octagonal painted shell between dark rims round a dark core, the game's ports in its back and sides, a channel down
    its top with chrome bus bars round a glowing line, chrome bolts), the mount ring on its
    face, the rail under the barrel and the oculus's socket (rail: the Laser Welder's housing is this one without them,
    tools/shipwelder); the game's decals."""
    out = []

    def add(o, piece):
        if o:
            o["Piece"] = piece
            out.append(o)
        return o
    if level == FAR:   # (two boxes, one material: the SDK's last level, 32 triangles at most)
        add(make("OutlineHousing", cbox((-RIM, BACK, -RIM), (RIM, FACE, RIM)), P + suffix), "Fracture_01")
        if rail:
            add(make("OutlineRail", cbox((-RAIL[0] / 2, FACE, RAIL[2] - RAIL[1] / 2), (RAIL[0] / 2, Y_OC, RAIL[2] + RAIL[1] / 2)), P + suffix), "Fracture_02")
        return out
    octagon, around = ftturret.octagon, ftturret.around
    back_lo, back_hi = PORT_BOXES["ConveyorBack"]
    back_hole = ftturret.grown([(back_lo[0], back_lo[2]), (back_hi[0], back_lo[2]), (back_hi[0], back_hi[2]), (back_lo[0], back_hi[2])], 0.012)
    if level <= 2:
        add(make("BackRim", joined([prism_y(q, *BACK_RIM) for q in around(octagon(RIM, RIM_CH), back_hole)]), D + suffix), "Fracture_01")
        add(make("FrontRim", prism_y(octagon(RIM, RIM_CH), *FRONT_RIM), D + suffix), "Fracture_02")
        ring = around(octagon(SHELL, SHELL_CH), octagon(CORE, CORE_CH))
        edges = sorted({BACK_RIM[1], SPLIT, FRONT_RIM[0]})
        for s, (y0, y1) in enumerate(zip(edges, edges[1:])):
            mid = (y0 + y1) / 2
            pieces = ring
            # (no channel down its top, the user: "remove the lights... smooth out the recess they were inside of,
            # so that block face is smoothed out paintable armor": its bus bars, glowing line and standoffs gone with it)
            add(make(f"Shell{s}", joined([prism_y(q, y0, y1) for q in pieces]), P + suffix), "Fracture_01" if mid < SPLIT else "Fracture_02")
        add(make("Core", prism_y(octagon(CORE, CORE_CH), BACK_RIM[1] + 0.10, FRONT_RIM[0]), D + suffix), "Fracture_01")
        for (section, material), levels in sorted(PORTS.items()):
            add(port_mesh(f"{section}{'Frame' if material == YELLOW else 'Face'}", levels[level], material, section, suffix), "Fracture_01")
    else:   # (far off: the housing whole)
        add(make("HousingLow", prism_y(octagon(RIM - 0.005, RIM_CH), BACK, FACE), P + suffix), "Fracture_01")
    if level <= 1:
        # (no glowing strips down its chamfers: the user wanted the stand's sides unlit)
        bolts = []   # chrome bolts on the front face's corners and the back's
        for x, z in ((0.56, 0.56), (-0.56, 0.56), (0.56, -0.56), (-0.56, -0.56), (0.69, 0.0), (-0.69, 0.0), (0.0, 0.69)):
            bolts.append(cyl_y(x, z, FACE - 0.005, FACE + 0.025, 0.05, 8 if level else 12))
        add(make("FaceBolts", joined(bolts), CH + suffix, True), "Fracture_02")
        bolts = [cyl_y(x, z, BACK - 0.0015, BACK + 0.02, 0.035, 8 if level else 12) for x, z in ((0.71, 0.0), (-0.71, 0.0), (0.0, -0.71), (0.0, 0.71))]
        add(make("BackBolts", joined(bolts), CH + suffix, True), "Fracture_01")
    # the mount ring round the barrel's collar on the face (the hand grinder's), a chrome bezel round it
    n = LEVELS[level]
    x0, x1, outer, inner = MOUNT
    add(make("Mount", lathe_y([(FACE, KR * inner), (FACE, KR * outer), (Y0 + KL * x1, KR * outer), (Y0 + KL * x1, KR * inner), (FACE, KR * inner)], n), D + suffix,
             level == 0), "Fracture_02")
    add(make("Collar", lathe_y([(FACE - 0.01, KR * outer), (FACE - 0.01, 0.63), (FACE + 0.04, 0.63), (FACE + 0.06, 0.61), (FACE + 0.06, KR * outer)],
                                max(12, n)), CH + suffix, level == 0), "Fracture_02")
    # (no glowing ring on the mount's face: the user, with the light menu gone)
    # the rail: from the face forward under the barrel to the socket (its top edges bevelled near), a foot where it meets the face
    rw, rh, rz = RAIL
    end = Y_OC + SOCKET[0] + 0.05
    if not rail:
        return housing_decals(out, add, level, suffix, rail)
    b = 0.012 if level == 0 else 0.0

    def section(y):
        return [(-rw / 2, y, rz - rh / 2), (rw / 2, y, rz - rh / 2), (rw / 2, y, rz + rh / 2 - b), (rw / 2 - b, y, rz + rh / 2),
                (-rw / 2 + b, y, rz + rh / 2), (-rw / 2, y, rz + rh / 2 - b)] if b else \
               [(-rw / 2, y, rz - rh / 2), (rw / 2, y, rz - rh / 2), (rw / 2, y, rz + rh / 2), (-rw / 2, y, rz + rh / 2)]
    mid_rail = (FACE + end) / 2   # (the rail: the grinder's only)
    add(make("RailBack", loft([section(FACE), section(mid_rail)]), D + suffix), "Fracture_02")
    add(make("RailFront", loft([section(mid_rail), section(end)]), D + suffix), "Fracture_03")
    if level <= 2:
        add(make("RailFoot", loft([[(-0.30, FACE, rz - rh / 2), (0.30, FACE, rz - rh / 2), (0.30, FACE, rz + rh / 2 + 0.10), (-0.30, FACE, rz + rh / 2 + 0.10)],
                                    [(-rw / 2, FACE + 0.30, rz - rh / 2), (rw / 2, FACE + 0.30, rz - rh / 2), (rw / 2, FACE + 0.30, rz + rh / 2),
                                     (-rw / 2, FACE + 0.30, rz + rh / 2)]]), D + suffix), "Fracture_02")
        # the socket: a chrome cup on the rail's end up to the axle's stub
        sr, sh = SOCKET
        top = -AXLE_END + 0.02
        bottom = rz + rh / 2 - 0.002
        nn = 24 if level == 0 else 10
        add(make("Socket", socket_bm(sr, bottom, top, nn), CH + suffix, True), "Fracture_03")
    return housing_decals(out, add, level, suffix, rail)


def housing_decals(out, add, level, suffix, rail):
    """The game's decals: screws round the mount ring's face, stripes down the rail (the grinder's), labels on the housing."""
    x0, x1, outer, inner = MOUNT
    rw, rh, rz = RAIL
    end = Y_OC + SOCKET[0] + 0.05
    if level == 0:
        for i in range(6):
            a = math.radians(30 + 60 * i)
            rr = KR * (outer + inner) / 2
            add(decal(f"MountScrew{i}", ftdecal.get(DECAL_LIB, "screw"), (rr * math.cos(a), Y0 + KL * x1, rr * math.sin(a)), (0, 1, 0), (1, 0, 0), 0.9,
                      suffix=suffix), "Fracture_02")
        for s in ((-1, 1) if rail else ()):
            add(decal(f"RailStripes{s}", ftdecal.get(DECAL_LIB, "hazard_stripes"), (s * rw / 2, (FACE + 0.3 + end) / 2, rz), (s, 0, 0), (0, 1, 0), 2.2,
                      suffix=suffix), "Fracture_02")
        specs = []
        for side in (1, -1):
            sx = "R" if side > 0 else "L"
            n_ = (side, 0, 0)
            specs += [(f"DecalHV{sx}", "label_hv_hazard", (side * SHELL, -1.25, 0.30), n_, None, 1.4),
                      (f"DecalStripes{sx}", "hazard_stripes", (side * SHELL, -1.25, -0.30), n_, None, 1.4),
                      (f"DecalGrille{sx}", "grille", (side * SHELL, -1.70, 0.0), n_, None, 0.9),
                      (f"DecalInset{sx}", "inset_tall", (side * SHELL, -0.80, 0.0), n_, None, 0.9)]
        top = (0, 0, 1)
        for side in (1, -1):
            sx = "R" if side > 0 else "L"
            specs += [(f"DecalA2{sx}", "label_a2", (side * 0.44, -1.70, SHELL), top, (0, -side, 0), 1.1),
                      (f"DecalVents{sx}", "vent_dots", (side * 0.44, -1.05, SHELL), top, (1, 0, 0), 1.0)]
        bottom_ = (0, 0, -1)
        specs += [("DecalUnderPlate", "label_plate", (0.32, -1.3, -SHELL), bottom_, (1, 0, 0), 1.3),
                  ("DecalUnderCode", "label_barcode", (-0.32, -1.3, -SHELL), bottom_, (-1, 0, 0), 1.3)]
        # (none on the back, all port now, or on the face round its collar)
        for name, key, p, nrm, right, scale in specs:
            nn_ = Vector(nrm)
            r = Vector(right) if right is not None else Vector((0, 0, 1)).cross(nn_)
            add(decal(name, ftdecal.get(DECAL_LIB, key), p, nn_, r, scale, suffix=suffix), "Fracture_01" if p[1] < SPLIT else "Fracture_02")
    return out


def socket_bm(sr, bottom, top, n):
    bm = bmesh.new()
    rings = []
    for zz, rr in ((bottom, sr), (top - 0.012, sr), (top, sr - 0.012), (top, sr * 0.55)):
        rings.append([bm.verts.new((rr * math.cos(math.tau * i / n), Y_OC + rr * math.sin(math.tau * i / n), zz)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


# ------------------------------------------------------------------------------------------------------ the models
def tag(o, group, props=None):
    o["Group"] = group
    o["ColliderMeshGroups"] = group
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


def dent(o, depth):
    me = o.data
    for v in me.vertices:
        d = noise.noise(v.co * 2.2 + Vector((3.1, 7.7, 1.3)))
        if d > 0.15:
            v.co -= v.normal * depth * (d - 0.15)
    me.update()


def build_level(kind, level):
    """kind: base (the block whole without its turning parts), fractured / deformed (in its pieces, still copies of the
    barrel and oculus in the last), barrel, oculus (their own spaces, at their own levels)."""
    clear()
    if kind == "barrel":
        return barrel_objects(level, BARREL_OWN)
    if kind == "oculus":
        return oculus_objects(OCULUS_LEVELS[level], OCULUS_OWN)
    pieces = kind != "base"
    objs = housing_objects(level)
    for o in objs:
        piece = o.pop("Piece")
        section = o.get("SECTION")
        tag(o, piece if pieces else INTACT, {"SECTION": section} if section else None)
        if kind == "deformed":
            dent(o, 0.02)
    if pieces and level < FAR:   # (the turning parts still, in the last piece: hidden while the turning ones are there)
        still = barrel_objects(min(level + 1, BARREL_LEVELS - 1), BARREL_XF, "_Subpart") + \
                oculus_objects(OCULUS_LEVELS[min(level + 1, len(OCULUS_LEVELS) - 1)], Matrix.Translation((0, Y_OC, 0)) @ OCULUS_OWN, "_Subpart")
        for o in still:
            tag(o, "Fracture_03")
        objs += still
    return objs


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


def triangles_of(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def bounds_box(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


# the Mod SDK's triangle limits by model size (ModelLimitsChecker, decompiled: tools/fixed/forge_fixed_gun.py's)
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
        "asset": {"generator": "L.A.S.E.R forge_laser_ship_grinder.py", "version": "2.0"},
        "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
        "extensions": {"MSFT_collision_primitives": {"colliders": colliders},
                       "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
        "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes, "accessors": accessors, "bufferViews": views,
        "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
    }
    with open(path, "w") as f:
        json.dump(gltf, f, indent=1)


BOX_TRIS = [0, 1, 2, 1, 3, 2, 4, 6, 5, 5, 6, 7, 0, 4, 1, 1, 4, 5, 2, 3, 6, 3, 7, 6, 0, 2, 4, 2, 6, 4, 1, 5, 3, 3, 5, 7]


def box_shape(name, lo, hi):
    return name, [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], BOX_TRIS


def hull(pts):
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
        if (f.verts[1].co - f.verts[0].co).cross(f.verts[2].co - f.verts[0].co).dot(f.verts[0].co - centre) < 0:
            b, c = c, b
        tris += [a, b, c]
    out = [tuple(v.co) for v in vs]
    bm.free()
    return out, tris


def quad(face, a0, a1, b0, b1):
    """A mount face on one of the block's faces (x faces (y, z), y faces (x, z), z faces (x, y)), facing out."""
    axis, sign = "xyz".index(face[0]), 1 if face[1] == "+" else -1
    where = sign * ((FRONT if sign > 0 else -BACK) if axis == 1 else HALF)
    others = [i for i in range(3) if i != axis]
    pts = []
    for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
        p = [0.0, 0.0, 0.0]
        p[axis], p[others[0]], p[others[1]] = where, a, b
        pts.append(tuple(p))
    tris = [0, 1, 2, 0, 2, 3]
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
    if n[axis] * sign < 0:
        tris = [0, 2, 1, 0, 3, 2]
    return pts, tris


# ----------------------------------------------------------------------------------------------------------- the forge
SDK = find_sdk_folder()
PORTS, PORT_BOXES = load_ports(SDK)
DECAL_LIB = ftdecal.load(SDK)   # (each source in a fresh scene: before anything is built)
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "barrel": f"{STEM}_Barrel",
         "oculus": f"{STEM}_Oculus"}
own_levels = {"base": FAR + 1, "fractured": FAR + 1, "deformed": FAR + 1, "barrel": BARREL_LEVELS, "oculus": len(OCULUS_LEVELS)}
parts_by_kind, materials, triangles, plans, unlocked, piece_boxes = {}, {}, {}, {}, [], {}
for kind, base_name in names.items():
    last = own_levels[kind] - 1
    counts = []
    for level in range(last + 1):
        objs = build_level(kind, level)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    chosen = [0]
    if kind == "oculus" or counts[0] > limits[0]:
        chosen = list(range(last + 1))   # (its own levels, its limits unlocked in its meta: the hand grinder's oculus's way)
        unlocked.append(kind)
    else:
        for limit in limits[1:]:
            level = chosen[-1] + 1
            while level <= last and counts[level] > limit:
                level += 1
            if level > last:
                chosen = list(range(last + 1))
                unlocked.append(kind)
                break
            chosen.append(level)
    plans[kind] = {"surface": round(surface, 2), "limits": limits, "levels": chosen, "counts": counts, "size": [round(v, 4) for v in (hi - lo)]}
    for f in os.listdir(OUT):   # (stale detail levels of an earlier forge)
        if f.startswith(base_name + "_LOD") and f.endswith((".fbx", ".fbx.meta")):
            os.remove(os.path.join(OUT, f))
    for lod, level in enumerate(chosen):
        objs = build_level(kind, level)
        used = sorted({s.material.name for o in objs for s in o.material_slots})
        if not used:
            raise SystemExit(f"forge: {kind}'s level {lod} is empty (the game's renderer asserts on an empty level)")
        materials.setdefault(kind, {})[str(lod)] = used
        triangles.setdefault(kind, []).append(triangles_of(objs))
        if lod == 0 and kind in ("fractured", "deformed"):
            parts_by_kind[kind] = sorted({f"{o['Group']}-{s.material.name}" for o in objs for s in o.material_slots if o.get("Group")})
            if kind == "fractured":
                for p in PIECES:
                    po = [o for o in objs if o.get("Group") == p]
                    if not po:
                        raise SystemExit(f"forge: piece {p} has nothing in it")
                    piece_boxes[p] = bounds_box(po)
        export_fbx(os.path.join(OUT, base_name + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"))
    print(f"forge: {kind}: levels {counts} -> LODs {triangles[kind]} (the SDK's {limits}{', unlocked' if kind in unlocked else ''})")

# collision: the housing's octagon, the barrel with the rail and the oculus (one hull), the front's cells as occupancy (the game's
# grinder's whole 2.5 x 2.5 x 4 m), a mount face over the housing's back (tube wide: nothing else reaches the
# block's faces)
shapes = [("Housing", *hull([(x, y, z) for x, z in ftturret.octagon(RIM, RIM_CH) for y in (BACK, FACE)]))]
br = BREECH[2] * KR
front_pts = [(x, y, z) for x in (-br, br) for z in (-br, br) for y in (FACE, Y0 + KL * CUP[1])]
front_pts += [(x, y, z) for x in (-RAIL[0] / 2, RAIL[0] / 2) for z in (RAIL[2] - RAIL[1] / 2,) for y in (FACE, Y_OC + SOCKET[0] + 0.05)]
front_pts += [(x, y, z) for x in (-OCULUS_R, OCULUS_R) for y in (Y_OC - OCULUS_R, ORB_FRONT) for z in (-AXLE_END, OCULUS_R)]
shapes.append(("Barrel", *hull(front_pts)))
shapes.append(box_shape("occupancy_Front", (-HALF, FACE, -HALF), (HALF, FRONT, HALF)))
MOUNTS = [("y-", -(TUBE - 0.02), TUBE - 0.02, -(TUBE - 0.02), TUBE - 0.02)]   # (its whole back: where a tube's end meets it)
for k, mount in enumerate(MOUNTS):
    q, t = quad(*mount)
    shapes.append(("Mountpoints_Collider" + (f".{k:03d}" if k else ""), q, t))
write_gltf(os.path.join(OUT, f"{STEM}_Base_collision.gltf"), shapes)
for kind in ("fractured", "deformed"):
    write_gltf(os.path.join(OUT, f"{STEM}_{kind.capitalize()}_collision.gltf"),
               [box_shape(p, tuple(piece_boxes[p][0]), tuple(piece_boxes[p][1])) for p in PIECES])

# the block's cells, as the game counts them: every cell of the 0.25 m grid its collision reaches into
GRID = 0.25
cells = set()
for name, pts, tris in shapes:
    if name.startswith("Mountpoints"):
        continue
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    for ix in range(int(math.floor(lo[0] / GRID + 1e-6)), int(math.ceil(hi[0] / GRID - 1e-6))):
        for iy in range(int(math.floor(lo[1] / GRID + 1e-6)), int(math.ceil(hi[1] / GRID - 1e-6))):
            for iz in range(int(math.floor(lo[2] / GRID + 1e-6)), int(math.ceil(hi[2] / GRID - 1e-6))):
                cells.add((ix, iy, iz))
spans = [(min(c[i] for c in cells) * GRID, (max(c[i] for c in cells) + 1) * GRID) for i in range(3)]
if spans != [(-HALF, HALF), (BACK, FRONT), (-HALF, HALF)]:
    raise SystemExit(f"forge: the block's cells span {spans}, not the game's large grinder's")


# ------------------------------------------------------------------------------------------------- icon and preview
def whole(level=0):
    """The block whole: its parts, the barrel and the oculus in their places (no fracture tags)."""
    clear()
    objs = housing_objects(level)
    for o in objs:
        o.pop("Piece", None)
    objs += barrel_objects(0 if level == 0 else min(level, BARREL_LEVELS - 1), BARREL_XF)
    objs += oculus_objects(OCULUS_LEVELS[min(level, len(OCULUS_LEVELS) - 1)], Matrix.Translation((0, Y_OC, 0)) @ OCULUS_OWN)
    return objs


def camera(scene, ortho, frm, target):
    cam = scene.camera
    if cam is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.location = Vector(target) + Vector(frm)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def render_icon():
    objs = whole(0)
    scene = bpy.context.scene
    camera(scene, 6.4, (8.5, 7.0, 5.0), (0, 0.0, 0.0))
    cam = scene.camera   # (framed to the block's outline as the camera sees it, a margin round it)
    bpy.context.view_layer.update()
    to_cam = cam.matrix_world.inverted()
    pts = [to_cam @ (o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    x0, x1, y0, y1 = min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)
    cam.data.ortho_scale = s = 1.06 * max(x1 - x0, y1 - y0)
    cam.data.shift_x, cam.data.shift_y = (x0 + x1) / 2 / s, (y0 + y1) / 2 / s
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


def render_previews(folder):
    os.makedirs(folder, exist_ok=True)
    whole(0)
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(b.outputs["BSDF"], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        base = m.name.replace("_Subpart", "")
        col = COLOURS.get(base, (0.85, 0.65, 0.15, 1) if base.startswith("AtlasDecal") else (0.5, 0.5, 0.5, 1))
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = {CH: 1.0, D: 0.3, METAL: 0.9}.get(base, 0.5)
        b.inputs["Roughness"].default_value = {CH: 0.12, D: 0.5, METAL: 0.3}.get(base, 0.45)
        if base in (GLOW, "GlobeGlow"):
            b.inputs["Emission Color"].default_value = COLOURS[GLOW]
            b.inputs["Emission Strength"].default_value = 6.0
    scene = bpy.context.scene
    for name, rot, energy in (("Key", (50, 10, 140), 4.5), ("Fill", (60, -10, -40), 2.0), ("Rim", (-30, 0, 90), 2.5)):
        sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sun.data.energy = energy
        sun.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.color = (0.18, 0.19, 0.21)
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = False
    scene.render.resolution_x = scene.render.resolution_y = 900
    for name, frm, tgt, ortho in (("persp", (7.0, 6.5, 4.5), (0, 0.0, 0), 6.6), ("side", (9, 0, 0), (0, 0, 0), 5.0),
                                  ("top", (0, 0.001, 9), (0, 0, 0), 5.0), ("front", (0.0001, 9, 0.0), (0, 0, 0), 3.2),
                                  ("back", (2.5, -6, 2.5), (0, -1.2, 0), 4.0), ("tip", (1.5, 2.6, 1.0), (0, 1.3, -0.1), 1.9),
                                  ("under", (3.5, 3.5, -3.0), (0, 0.5, -0.3), 4.5)):
        camera(scene, ortho, frm, tgt)
        scene.render.filepath = os.path.join(folder, f"shipgrinder_{name}.png")
        bpy.ops.render.render(write_still=True)


render_icon()
if PREVIEW:
    render_previews(PREVIEW)


def game(p):
    """Blender -> the game's model space."""
    return [round(p[0], 5), round(p[2], 5), round(-p[1], 5)]


layout = {
    "stem": STEM, "half": HALF, "back": BACK, "front": FRONT, "face": round(FACE, 4), "k": [KL, KR], "oculus_scale": OCULUS_SCALE,
    # (Blender (x, y, z); block space is game() + 0.125)
    "barrel": [0.0, round(Y0, 5), 0.0], "oculus": [0.0, round(Y_OC, 5), 0.0], "tip": [0.0, round(TIP, 5), 0.0],
    "zone": [0.0, ZONE[0], 0.0], "zone_radius": ZONE[1], "reach": REACH,
    "particles": [0.0, round((BACK + FACE) / 2, 4), 0.0], "construction": [0.0, round((BACK + FACE) / 2, 4), 0.0],
    "spin": list(SPIN), "oculus_spin": list(OCULUS_SPIN),
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": len(cells),
    "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cells)} cells, face {FACE:.3f}, barrel {Y0:.3f}, oculus {Y_OC:.3f} (r {OCULUS_R:.3f}), beam from {TIP:.3f}, "
      f"grinds a {ZONE[1]:g} m ball at {ZONE[0]:g}; triangles {triangles}, unlocked {unlocked} -> {OUT}")
