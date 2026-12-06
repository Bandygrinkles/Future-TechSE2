"""Blender-side helpers shared by the mod's turret forges (they run inside Blender: tools/*/forge_*.py): the small camera
the game's Gatling Turret wears, built as its own is (the user's wish: as detailed as
the Gatling Turret's, on every turret).

Measured from the Mod SDK's copy of the game's Gatling Turret (Blocks/GatlingTurret/600, its S2 model's BarrelBase_Main:
its CameraLens and WindowGlass faces and the dark lug round them), in its own size (the 6 m turret's), its axis +Y:
  - the lens: a flat 16-sided disc 0.052 m round, 9 mm back in its bore, on the game's camera lens material (its rings
    and blue sheen are that material's texture; its UVs as the game's own: LENS_UV);
  - the glass over it, 9 mm ahead of the bore's middle (the Gatling's own glass material: CameraGlass);
  - the bore: a 45-degree lip from 0.075 m round at the front face to 0.060, a short step to 0.057, its wall down to
    the lens;
  - the lug round it: a dark plate 66 mm deep, its front face 24 mm ahead of the bore's middle.
The mod's turrets are 2.5 m ones: they wear it at about half that size (parts' scale). As a camera of their own on a
housing's top it is a pod: the lug as its front plate (round over the lens, its lower corners cut), its edges chamfered,
a dark body behind it with a cable gland on its back, two hex screws on the plate's face, a neck and foot under it onto
whatever it stands on, its cable down into that through a small round chrome junction (the user's
screenshots: "lets add a small chrome metal circular junction to where the cable connects to a turret; as well as
remove the green square floating to the right of the camera lens" — the marker beside the lens, glowing in the turret's
light colour, its outer corner past the plate's round edge, is gone).

parts(at, scale, neck) -> [(name, build, material, keep, first)]: each build(bm, segs) as the forges'
components build (a level's round things' segments), its geometry in the forge's own space (the lens's middle at `at`,
looking +Y, up +Z); keep: the last of the forge's levels it is in, first: the first. The forge adds them as its own
components. MATERIALS: the slots it uses beyond the forges' own, and the game's materials for them (copied into the make
scripts' material tables: turretbase.MORE_MATERIALS).
"""
import math

import bmesh
from mathutils import Vector

# the Gatling's camera, in its own size
LENS_R, LENS_Y = 0.052, -0.009
GLASS_R, GLASS_Y = 0.0585, 0.009
BORE = [(0.075, 0.024), (0.060, 0.013), (0.057, 0.008), (0.057, -0.004), (LENS_R, LENS_Y)]   # (r, y): lip to lens
FRONT, BACK = 0.024, -0.042          # the plate's front and back faces
CHAMFER = 0.007                      # its front edge chamfered
# the plate's outline (x, z) round the lens: round over it (0.088 m), straight down its sides, its lower corners cut
ARC_R, ARC_FROM = 0.088, 25.0
PLATE_LOW = [(0.092, -0.075), (0.072, -0.105), (-0.072, -0.105), (-0.092, -0.075)]
BODY = (0.082, -0.100, 0.070, 0.022, 0.15)   # the body behind it: half width, bottom, top, its corners cut, length
# the cable's chrome junction where it goes into what the camera stands on: its profile (r, height over the
# surface) from its foot (sunk 3 mm) up: a flange 21 mm round with a chamfered top, then a collar 14.5 mm round, 2 mm
# wider than the cable all round, its top chamfered and closed round the cable (the cable's own radius is 0.010)
JUNCTION = [(0.021, -0.003), (0.021, 0.004), (0.018, 0.007), (0.0145, 0.007), (0.0145, 0.019), (0.0125, 0.021), (0.0, 0.021)]
# the game's lens texture on the lens (the Gatling's own UVs: its middle, then for x and z across the lens, the
# texture's u and v)
LENS_UV = ((0.5, 0.5), (0.209, -0.112), (-0.112, -0.209))
GLASS_UV = 0.049                     # (the Gatling's glass: 0.451 to 0.549 across it)
MATERIALS = {"CameraLens": "755ee8b1-2c5f-4fd3-8e71-12aa028407c3",   # the game's camera lens (its Gatling's S2 model's)
             "CameraGlass": "83c075f5-f177-460d-94a7-8aca19fd4d6f"}  # its camera's glass


def _outline():
    """The plate's outline (x, z), counter-clockwise from the right: the arc over the lens, its sides, its foot."""
    pts = []
    n = 12
    for i in range(n + 1):
        a = math.radians(ARC_FROM + (180 - 2 * ARC_FROM) * i / n)
        pts.append((ARC_R * math.cos(a), ARC_R * math.sin(a)))
    return pts + PLATE_LOW[::-1]   # (on round: down its left side, along its foot, up its right)


def _rho(theta, poly):
    """How far the outline is from the lens's middle at angle theta (the ray's first crossing of the polygon)."""
    dx, dz = math.cos(theta), math.sin(theta)
    best = None
    m = len(poly)
    for i in range(m):
        (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % m]
        ex, ez = x1 - x0, z1 - z0
        den = dx * ez - dz * ex
        if abs(den) < 1e-12:
            continue
        t = (x0 * ez - z0 * ex) / den        # along the ray
        u = (x0 * dz - z0 * dx) / den        # along the edge
        if t > 0 and -1e-9 <= u <= 1 + 1e-9 and (best is None or t < best):
            best = t
    return best


def _face(bm, verts, want, smooth=None):
    """A face, turned to face `want` (its normal's way, roughly)."""
    f = bm.faces.new(verts)
    f.normal_update()
    if f.normal.dot(Vector(want)) < 0:
        f.normal_flip()
    if smooth is not None:
        smooth.append(f)
    return f


def _plate(at, s, n_of):
    """The plate: its front face round the bore's lip, its chamfered edge, its sides, its back; the bore down to the
    lens (its wall faces in)."""
    def b(bm, segs):
        n = n_of(segs)
        poly = _outline()
        loops = {}
        sm = []

        def ring(key, pts):
            loops[key] = [bm.verts.new(Vector(p) * s + at) for p in pts]
        th = [2 * math.pi * i / n for i in range(n)]
        rho = [_rho(t, poly) for t in th]
        ring("back", [(r * math.cos(t), BACK, r * math.sin(t)) for r, t in zip(rho, th)])
        ring("edge", [(r * math.cos(t), FRONT - CHAMFER, r * math.sin(t)) for r, t in zip(rho, th)])
        ring("face", [((r - CHAMFER) * math.cos(t), FRONT, (r - CHAMFER) * math.sin(t)) for r, t in zip(rho, th)])
        for k, (r, y) in enumerate(BORE):
            ring(f"bore{k}", [(r * math.cos(t), y, r * math.sin(t)) for t in th])
        centre = at
        for i in range(n):
            j = (i + 1) % n
            mid = th[i] + math.pi / n
            out = (math.cos(mid), 0.0, math.sin(mid))
            _face(bm, [loops["back"][i], loops["back"][j], loops["edge"][j], loops["edge"][i]], out)                  # side
            _face(bm, [loops["edge"][i], loops["edge"][j], loops["face"][j], loops["face"][i]],
                  (out[0], 1.0, out[2]))                                                                             # chamfer
            _face(bm, [loops["face"][i], loops["face"][j], loops["bore0"][j], loops["bore0"][i]], (0, 1, 0))          # face
            for k in range(len(BORE) - 1):                                                                           # bore
                a, c = loops[f"bore{k}"], loops[f"bore{k + 1}"]
                _face(bm, [a[i], a[j], c[j], c[i]], (-out[0], 0.0, -out[2]), sm if k >= 2 else None)
        _face(bm, loops["back"][::-1], (0, -1, 0))   # (its back, against the body)
        return sm
    return b


def _disc(at, r, y, segs_n, uv, material_uv, want=(0, 1, 0)):
    """A flat round face across the axis at y (a fan from its middle), its UVs as the game's: material_uv(x, z)."""
    def b(bm, segs):
        n = segs_n
        uvl = bm.loops.layers.uv.verify()
        c = bm.verts.new(Vector((0, y, 0)) + at)
        rim = [bm.verts.new(Vector((r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n))) + at) for i in range(n)]
        for i in range(n):
            f = _face(bm, [c, rim[i], rim[(i + 1) % n]], want)
            for loop in f.loops:
                p = loop.vert.co - at
                loop[uvl].uv = material_uv(p.x / r, p.z / r)
        return []
    b.own_uv = True
    return b


def _lens_uv(x, z):
    (u0, v0), (ux, vx), (uz, vz) = LENS_UV
    return (u0 + ux * x + uz * z, v0 + vx * x + vz * z)


def _glass_uv(x, z):
    return (0.5 + GLASS_UV * x, 0.5 + GLASS_UV * z)


def _prism_y(at, poly, y0, y1, caps=(False, True)):
    """A flat shape (x, z) extruded along Y from y0 to y1; caps: its back (y0) and front (y1) closed."""
    def b(bm, segs):
        a = [bm.verts.new(Vector((x, y0, z)) + at) for x, z in poly]
        c = [bm.verts.new(Vector((x, y1, z)) + at) for x, z in poly]
        m = len(poly)
        cx = sum(x for x, _ in poly) / m
        cz = sum(z for _, z in poly) / m
        for i in range(m):
            j = (i + 1) % m
            mx, mz = (poly[i][0] + poly[j][0]) / 2 - cx, (poly[i][1] + poly[j][1]) / 2 - cz
            _face(bm, [a[i], a[j], c[j], c[i]], (mx, 0, mz))
        if caps[0]:
            _face(bm, a[::-1], (0, -1, 0))
        if caps[1]:
            _face(bm, c, (0, 1, 0))
        return []
    return b


def _box(at, lo, hi):
    return _prism_y(at, [(lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2])], lo[1], hi[1], caps=(True, True))


def _cable(at, pts, r):
    """A round cable swept along points in a plane across X (rings square to its way), its ends closed."""
    def b(bm, segs):
        n = 8 if segs >= 48 else 6
        P = [Vector(p) for p in pts]
        rings = []
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            u = d.cross(Vector((1, 0, 0))).normalized()
            v = Vector((1, 0, 0))
            rings.append([bm.verts.new(p + at + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * r) for k in range(n)])
        sm = []
        for i in range(len(rings) - 1):
            a, c = rings[i], rings[i + 1]
            mid = (P[i] + P[i + 1]) / 2
            for k in range(n):
                j = (k + 1) % n
                out = ((a[k].co + c[j].co) / 2 - at) - mid
                _face(bm, [a[k], a[j], c[j], c[k]], out, sm)
        _face(bm, rings[0][::-1], tuple(P[0] - P[1]))
        _face(bm, rings[-1], tuple(P[-1] - P[-2]))
        return sm
    return b


def _lathe_z(at, centre, profile, n_of):
    """A round part about an upright axis through centre (x, y, z, from at), its profile (r, dz) from its foot up: its
    foot closed, its top closed (a last r of 0 ends it at the axis); its upright walls smooth, its flats and chamfers
    flat."""
    def b(bm, segs):
        n = n_of(segs)
        c = Vector(centre) + at
        rings = []
        for r, dz in profile:
            if r <= 0:
                rings.append([bm.verts.new(c + Vector((0, 0, dz)))])
            else:
                rings.append([bm.verts.new(c + Vector((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), dz)))
                              for k in range(n)])
        sm = []
        for i in range(len(rings) - 1):
            (r0, z0), (r1, z1) = profile[i], profile[i + 1]
            a, d = rings[i], rings[i + 1]
            upright = abs(z1 - z0) > abs(r1 - r0)
            for k in range(n):
                j = (k + 1) % n
                mid = 2 * math.pi * (k + 0.5) / n
                want = (math.cos(mid) * (z1 - z0), math.sin(mid) * (z1 - z0), -(r1 - r0))
                if len(d) == 1:
                    _face(bm, [a[k], a[j], d[0]], want)
                else:
                    _face(bm, [a[k], a[j], d[j], d[k]], want, sm if upright else None)
        _face(bm, rings[0][::-1], (0, 0, -1))
        if len(rings[-1]) > 1:
            _face(bm, rings[-1], (0, 0, 1))
        return sm
    return b


def _hex(at, centre, r, depth, axis_y=True):
    """A small hex screw head facing +Y (centre: its foot's middle)."""
    pts = [(r * math.cos(math.pi / 6 + k * math.pi / 3), r * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
    cx, cy, cz = centre
    return _prism_y(at + Vector((cx, 0, cz)), pts, cy, cy + depth, caps=(False, True))


def parts(at, scale=0.5, neck=0.05, foot=True, far=3):
    """The camera's pieces: (name, build, material, keep, first). at: its lens's middle in the forge's space (Vector);
    scale: of the Gatling's own size (0.5: a 2.5 m turret's); neck: how far under its body the thing it stands on is
    (m, at this scale), its foot a plate there (foot), its cable down into it through a chrome junction. far: the first
    of the forge's levels showing only its stand-in box (3; 2 where a model's third level has no room for more: the Ion
    Cannon's emitter)."""
    at = Vector(at)
    s = scale
    D, CH = "PaintedMetalDarker", "Chrome"
    hw, bottom, top, cut, length = BODY
    body = [(hw, bottom + cut), (hw, top - cut), (hw - cut, top), (-hw + cut, top), (-hw, top - cut), (-hw, bottom + cut),
            (-hw + cut, bottom), (hw - cut, bottom)]
    body = [(x * s, z * s) for x, z in body]
    yb0, yb1 = (BACK - length) * s, BACK * s
    out = [
        ("CameraPlate", _plate(at, s, lambda segs: 32 if segs >= 48 else 16 if segs >= 16 else 10), D, 2, 0),
        ("CameraLens", _disc(at, LENS_R * s, LENS_Y * s, 16, None, _lens_uv), "CameraLens", 2, 0),
        ("CameraGlass", _disc(at, GLASS_R * s, GLASS_Y * s, 16, None, _glass_uv), "CameraGlass", 1, 0),
        ("CameraBody", _prism_y(at, body, yb0, yb1, caps=(True, False)), D, 2, 0),
        # a cable gland at the body's back, low; its cap
        ("CameraGland", _prism_y(at, [(0.018 * s * math.cos(k * math.pi / 4), (-0.045 + 0.018 * math.sin(k * math.pi / 4)) * s)
                                      for k in range(8)], yb0 - 0.022 * s, yb0, caps=(True, False)), CH, 0, 0),
        # two hex screws on the plate's face, low
        ("CameraScrewL", _hex(at, (-0.068 * s, FRONT * s, -0.084 * s), 0.008 * s, 0.004 * s), CH, 0, 0),
        ("CameraScrewR", _hex(at, (0.068 * s, FRONT * s, -0.084 * s), 0.008 * s, 0.004 * s), CH, 0, 0),
        # (the nearest level: the body's own detail) a chrome band round it behind the plate; a raised panel on each
        # side; heat-sink fins along its top
        ("CameraBand", _prism_y(at, [(x * (1 + 0.035), z * (1 + 0.035) + 0.0005 * s) for x, z in body],
                                (BACK - 0.014) * s, (BACK - 0.006) * s, caps=(True, True)), CH, 0, 0),
        ("CameraPanelL", _box(at, ((-hw - 0.003) * s, (BACK - 0.125) * s, (bottom + 0.03) * s), (-hw * s, (BACK - 0.03) * s, (top - 0.03) * s)), D, 0, 0),
        ("CameraPanelR", _box(at, (hw * s, (BACK - 0.125) * s, (bottom + 0.03) * s), ((hw + 0.003) * s, (BACK - 0.03) * s, (top - 0.03) * s)), D, 0, 0),
    ] + [
        (f"CameraFin{k}", _box(at, ((x - 0.003) * s, (BACK - 0.135) * s, (top - 0.001) * s), ((x + 0.003) * s, (BACK - 0.03) * s, (top + 0.011) * s)), D, 0, 0)
        for k, x in enumerate((-0.042, -0.014, 0.014, 0.042))
    ] + [
        # the far level's stand-in: one box round it all
        ("CameraFar", _box(at, (-hw * s, yb0, bottom * s), (hw * s, FRONT * s, top * s)), D, 3, 3),
    ]
    if neck > 0:   # (a neck under the body down to what it stands on, a foot plate there; the cable down to it)
        yn = (yb0 + yb1) / 2
        zs = bottom * s - neck
        out.append(("CameraCable", _cable(at, [(0, yb0 - 0.012 * s, -0.045 * s), (0, yb0 - 0.040 * s, -0.045 * s), (0, yb0 - 0.062 * s, -0.056 * s),
                                               (0, yb0 - 0.075 * s, -0.078 * s), (0, yb0 - 0.080 * s, (-0.078 * s + zs) / 2),
                                               (0, yb0 - 0.082 * s, zs - 0.004)], 0.010 * s), D, 0, 0))
        # where the cable goes into what it stands on: a small round chrome junction, a flange on the surface (its foot
        # a little sunk into it) and a collar round the cable (JUNCTION's profile), where the cable crosses the surface
        out.append(("CameraJunction", _lathe_z(at, (0, yb0 - 0.0816 * s, zs), [(r * s, dz * s) for r, dz in JUNCTION],
                                               lambda segs: 16 if segs >= 48 else 10), CH, 0, 0))
        out.append(("CameraNeck", _box(at, (-0.04 * s, yn - 0.045 * s, bottom * s - neck), (0.04 * s, yn + 0.045 * s, bottom * s)), D, 2, 0))
        if foot:
            out.append(("CameraFoot", _box(at, (-0.06 * s, yn - 0.065 * s, bottom * s - neck), (0.06 * s, yn + 0.065 * s, bottom * s - neck + 0.012 * s)),
                        D, 1, 0))
    if far != 3:   # (the stand-in from that level on, everything else up to the level before)
        out = [(n, b, m, 3, far) if n == "CameraFar" else (n, b, m, min(keep, far - 1), first) for n, b, m, keep, first in out]
    return out


def height_under(scale=0.5, neck=0.05):
    """How far the camera's foot is under its lens's middle (where it stands: the forge puts the lens this high over the
    surface it stands on)."""
    return -BODY[1] * scale + neck


def footprint(scale=0.5):
    """Where the camera meets what it stands on, from its lens's middle: its foot plate (x0, x1, y0, y1) and its cable's
    junction (x, y, radius)."""
    s = scale
    yb0, yb1 = (BACK - BODY[4]) * s, BACK * s
    yn = (yb0 + yb1) / 2
    return (-0.06 * s, 0.06 * s, yn - 0.065 * s, yn + 0.065 * s), (0.0, yb0 - 0.0816 * s, JUNCTION[0][0] * s)
