# Forges one of L.A.S.E.R's fixed guns: small fixed-barrel versions of the Plasma Cannon, the Ion Cannon and
# the Plasma Railgun on the game's small fixed Gatling Cannon's body (sdkmod/LASER/Assets/Fixed*).
#
#   blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- <plasma|ion|rail|gatling> <out folder> [--large] [--sdk <Mod SDK folder>]
#
# --large (the user: "large 5m versions of the fixed plasma cannon, ion cannon and the plasma railgun; as well as
# ... a new fixed 5m laser gatling, based on the point defense laser"): the game's 5 m Rocket Launcher's footprint (2.5 x 2.5 x
# 5 m), its large conveyor ports in the back and underside (the game's own meshes), a square housing (the back 2.2 m);
# ahead of it each turret's barrel at its turret's length (not lengthened), 3 times its size, its oculus too; the gatling
# (large only): the Laser Gatling's laser gun (six emitters round a glowing core), 6 times its size, spinning ahead of a
# motor drum. Writes <Stem>5 models and tools/fixed/<gun>5.json. The large Plasma Cannon's barrel is rotary (four barrels,
# rotary_parts); the large railgun 7.5 m long (RAIL_XL: its barrel 4.5 times, the block to y 5).
#
# The user: "small fixed barrel versions of the plasma cannon turret, the ion cannon turret and the plasma railgun; examine the
# games small fixed gatling gun because it has a rotating part and most of ours will as well, the base and the conveyor ports
# should be the same size; but the barrels can be longer than the small fixed gatling guns barrel".
# The game's Gatling Cannon (Blocks/GatlingCannon/200): a 0.5 m body, the game's small conveyor ports set into its back and its
# underside (3.1 cm pockets), its barrels ahead of it, 2 m in all; its barrels are a part of their own the game adds once the
# block works (ConditionalSubParts) and spins while it fires (FixedProjectileWeaponAnimator).
# Ours: the same body (0.5 m, its ports the game's own meshes from that model, in the same places), each turret's barrel ahead
# of it, longer (2.5 m in all), and at its tip that turret's oculus: the part of its own that spins while it fires.
#   plasma  the glass barrel round a glowing coil, four chrome rails and dark clamps, the chrome bell with the lit Flower of
#           Life oculus (ftoculus, ftlitflower)
#   ion     a dark barrel through glowing accelerator rings between chrome collars, the bell with the Flower of Life oculus
#           (ftflower)
#   rail    the Rail Cannon's jacket, the glass coil in its brackets, the chrome cables, the recoil mount and the muzzle brake
#           with the Plasma Cannon's oculus at half its size spinning in its chamber
#
# Writes (<Stem>: FixedPlasmaCannon, FixedIonCannon, FixedPlasmaRailgun):
#   <Stem>_Base*.fbx         the block's own model, without the oculus -> <Stem>_Base_collision.gltf (the body's box and
#                            the barrel's; mount faces on the body's back, underside, top and sides)
#   <Stem>_Fractured*.fbx    the block in 3 pieces (Fracture_01 the body with its ports, 02 the barrel's back half, 03 its
#                            front with the tip and a still copy of the oculus) -> <Stem>_Fractured_collision.gltf; the game
#                            breaks it along these and builds it up through them
#   <Stem>_Deformed*.fbx     the same, dented -> <Stem>_Deformed_collision.gltf
#   <Stem>_Oculus*.fbx       the oculus alone, its middle at its origin, its axle along the barrel (the spinning part)
#   <Stem>_200.png           the build menu icon
#   tools/fixed/<gun>.json   what make_fixed_guns.py needs
# Coordinates: Blender Z up, +Y ahead along the barrel, metres; the body's middle at the origin (as the game's model: block
# space is (x, z, -y) + 0.125). The block's cells: x and z -0.25..0.25, y -0.25..2.25.
import bpy, bmesh, sys, os, json, math, struct, base64, copy
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ftturret  # noqa: E402  (shapes, glow, decals)
import ftoculus  # noqa: E402  (the bell the oculus spins in)
import ftlitflower  # noqa: E402  (the Plasma Cannon's oculus)
import ftbowl # noqa: E402 (the plasma guns' oculus: the Cruiser Turret's terraced Mandelbrot bowl)
import ftglobeflower # noqa: E402 (the railguns': its Flower of Life all round, seen through the brake's slits)
import ftflower  # noqa: E402  (the Ion Cannon's)
import ftdecal  # noqa: E402  (the game's own decals)
import ftmount # noqa: E402 (the railguns' barrel mounts: plates, glands, clips, the cables' path)
import ftclaws # noqa: E402 (the railguns' muzzle: capacitor claws round the oculus)
import ftwelder # noqa: E402 (the large guns' stand: the game's welder's body)
from ftturret import box, cyl, tube  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK_ARG = None
if "--sdk" in argv:
    i = argv.index("--sdk")
    SDK_ARG = argv[i + 1]
    del argv[i:i + 2]
LARGE = "--large" in argv
if LARGE:
    argv.remove("--large")
# --bell (the railguns only): their lightless copy's shape (the user: "remove the prongs and put the oculus inside of
# the barrel and give it the same chrome metal muzzle the plasma cannons use"): no claws, the Plasma Cannon's chrome bell on the
# glass's front flange and the oculus at its own size in it; its files under Bell<stem> (make_fixed_guns.py, tools/lightless.py)
BELL = "--bell" in argv
if BELL:
    argv.remove("--bell")
if len(argv) < 2 or argv[0] not in ("plasma", "ion", "rail", "gatling"):
    raise SystemExit("usage: forge_fixed_gun.py -- <plasma|ion|rail|gatling> <out folder> [--large] [--sdk <Mod SDK folder>]")
GUN = argv[0]
OUT = os.path.abspath(argv[1])
SUFFIX = "5" if LARGE else ""
if BELL and GUN != "rail":
    raise SystemExit("forge_fixed_gun.py: --bell is the railguns' only")
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{GUN}{SUFFIX}{'_bell' if BELL else ''}.json")
os.makedirs(OUT, exist_ok=True)
STEM = ("Bell" if BELL else "") + {"plasma": "FixedPlasmaCannon", "ion": "FixedIonCannon", "rail": "FixedPlasmaRailgun", "gatling": "FixedLaserGatling"}[GUN] + SUFFIX
GLOW = {"plasma": "PlasmaGlow", "ion": "EmissiveWhite", "rail": "EmissiveWhite", "gatling": "EmissiveWhite"}[GUN]   # (the turret's glow slot)
P, D, CH = "PaintedMetalColorable", "PaintedMetalDarker", "Chrome"
PORT = "ConveyorsAtlas"

# ---- the block: the Gatling Cannon's body, a longer barrel
HALF = 0.25                  # the body: a 0.5 m cube, its middle at the origin (the game's)
FRONT = 1.75 if GUN == "gatling" else 2.25   # the block's front face (y): 2.5 m long (the game's: 1.75, 2 m; the gatling as the game's)
EDGE = 0.02                  # the body's edges chamfered
POCKET = 0.2185              # the ports' pockets' floors: the game's ports reach 0.219 in from the faces (their frames' backs)
SPLIT = 1.25                 # the barrel's two pieces meet here
INTACT = "Fracture_04"       # the group of the whole (unbroken) model
PIECES = ["Fracture_01", "Fracture_02", "Fracture_03"]
CRITICAL = ["Fracture_01", "Fracture_03"]   # lost, it's wrecked: its body (ports, works) or its tip
LEVELS = [48, 16, 10, 6]     # the forge's own levels: round things' segments (a part is in levels first..keep)
FAR = len(LEVELS)            # (the outline: after them)
GATLING = ("Blocks", "GatlingCannon", "GatlingCannon", "200", "Models", "NonFractured")
GATLING_FILES = ("GatlingCannon.fbx", "GatlingCannon_LOD1.fbx", "GatlingCannon_LOD2.fbx")

# ---- the large block (--large): the game's 5 m Rocket Launcher's footprint; the barrel is made in the small gun's units
# ("barrel units": its foot at HALF) and set K times its size on the housing's front (FACE)
# the large railgun 7.5 m long (the user: "rework the 5m plasma railgun to be a little longer so it doesn't look
# out of place against the stand that holds it ... a bit longer a thicker looking around the barrel, maybe 7.5m long, or 3 of
# the games large 2.5m armor blocks in length"): the same housing and ports, its barrel 4.5 times the turret's, to y 5
RAIL_XL = LARGE and GUN == "rail"
K = 4.5 if RAIL_XL else 3.0 if LARGE else 1.0   # the barrel's scale
BLOCK_FRONT = 5.0 if RAIL_XL else 2.5           # (large) the block's front (y): it runs from -2.5
BLOCK = 1.25                 # (large) the block's half width (x, z); it runs y -2.5 .. 2.5
FACE = -0.30 # (large) where the barrel starts (the housing's front face before)
HOUSING_FRONT = 0.0          # (large) the housing's front face: 2.5 m from its back, flush with a 2.5 m armor block beside it
# (the user, screenshots 4/5/55: "make them a little taller so they are flush with
#                              the 2.5m armor blocks"); the barrels stay where they were (their foot inside it), their muzzles
#                              within the block
# (large) the housing as wide and high as the game's large straight conveyor tube (1.52 m; its cells 1.5 m), round the
# barrel's line (the user: "the same for the 5m long fixed guns that we did for the stands of the ship welder and
# ship grinder ... so the stands match with the conveyor port width they are placed on"; chose width and height, as the
# ship tools'): its back's port only (its underside's is gone with the underside: off the block's face), mounting by its back
TUBE = 0.75                  # (large) the tube's half width
RIM = TUBE                   # (large) the housing's rims
SHELL = TUBE - 0.01          # (large) its painted shell
# (both square, the user's screenshots 1-3: "the corners of the fixed weapon blocks should be flush against
# the other armor blocks"; the octagon's cut corners left holes beside armor)
CORE, CORE_CH = 0.60, 0.12   # (large) the dark core inside it (seen in its recesses)
BACK_RIM = (-2.50, -2.40)
FRONT_RIM = (FACE - 0.12, FACE) if not LARGE else None   # (large: set below, at HOUSING_FRONT)
CHANNEL = 0.26               # (large) the channel down its top: half width
PANEL = (-2.05, -0.75, 0.30)  # (large) the recess down each side: from, to (y), half height (z)
STRIP_Z = 0.21               # (large) its outer glowing lines' middles (z), the third along its middle
if LARGE:
    SPLIT = 0.82 if RAIL_XL else 0.65   # (barrel units) the barrel's two pieces meet here
    FRONT_RIM = (HOUSING_FRONT - 0.12, HOUSING_FRONT)


def to_block(y):
    """A place along the barrel (barrel units) in the block's own (large: on the housing's front, K times)."""
    return FACE + K * (y - HALF) if LARGE else y


# the oculus: where it spins, how big, where the shots leave (just ahead of its pupil, as on the turrets: their shots' looks
# are drawn about that point, so the same tips keep them right); the large guns' barrels are the turrets' length, not
# lengthened as the small ones' (so they fit ahead of the housing)
# the large Plasma Cannon's barrel (the user: "a multi-barrel auto cannon style barrel for the 5m plasma cannon
# that is a bit larger ... the barrel can rotate as well keeping the multiple oculus, one for each barrel and 4 barrels in
# total"): four of its turret's barrels, K_B times their size, round its axis, the whole spinning (the part the game spins
# while it fires) on a still motor drum; each barrel's oculus its own part, spinning in its bell (make_fixed_guns.py)
ROTARY = LARGE and GUN == "plasma"
# (rotary) the cluster 0.68 times its size before (the user, screenshot 12: its barrels and their plates "hang off
# the stand ... shrink the barrels and housing to fit the stand"): its plates' rims (1.09 m round before) within the tube-wide
# housing's 0.75
FIT = 0.56 # (0.68 till the welder stand, then 0.62: the plates 0.605 m out, in from the welder face's rim (later, the user's screenshots 888/999/99: "the overhang still"))
K_B, RB = 2.4, round(0.62 * FIT, 4)   # (rotary) each barrel's scale along it (its length kept: the block's cells run to its
#                                       front); their axes this far off the gun's
K_BR = round(2.4 * FIT, 4)             # (rotary) each barrel's scale across (and its oculus's)
Y_BASE = 0.15                # (rotary, the spinning part's own y: its origin at block y 0, its hub's back) the barrels' feet
ANGLES = (90, 0, 270, 180)   # (rotary) the barrels round it (degrees from +x toward +z): the first at the top, where shots leave
PLATE_R = round(1.08 * FIT, 4)   # (rotary) the clamp plates' radius
if GUN in ("plasma", "ion"):
    TIP_FOOT = 1.02 if ROTARY else 0.975 if LARGE else 1.998   # the bell's foot (its mouth 0.172 further; large: the pupil inside the block)
    OCULUS_Y = ftoculus.centre(TIP_FOOT)
    OCULUS_SCALE = 1.0
    PUPIL = ftflower.PUPIL_TIP               # (ftlitflower's is ftflower's)
    TIP_END = TIP_FOOT + (ftoculus.BELL_TOP - ftoculus.BELL_FOOT)
    BARREL_R = ftoculus.BELL_R + 0.004       # (the barrel's collision: as far out as its widest)
elif GUN == "rail":
    BRAKE_BACK, BRAKE_FRONT = (1.185, 1.425) if RAIL_XL else (0.94, 1.18) if LARGE else (1.98, 2.22)   # the old muzzle brake (the turret's 1.18..1.42)
    # the claws stand on the glass's front flange, its face CLAW_BASE (the user: "take the front plate off that is
    # separating the oculus from the barrel ... bring them back to be more flush with the barrel": a feed plate between them
    # before, its front 4 mm into the brake's back): all of it 1.6 cm further back, as the turret's; the 5 m one's where it
    # was, the glass up to it (its shots must leave in its last cell row, y 4.75 to 5, its collision reaching into it)
    CLAW_BASE = BRAKE_BACK + (0.004 if RAIL_XL else -0.012)
    TIP_END = CLAW_BASE + 0.236
    # a short spindle (ftclaws.OCULUS_OUT): the small one's oculus 3.4 cm further back; the 7.5 m one's
    # stays (its shots must leave past y 4.75: its cells reach y 5), the glass and coil running on to the claws instead
    OCULUS_Y = CLAW_BASE + (0.146 if RAIL_XL else 0.126)
    if RAIL_XL:
        CLAW_BASE = OCULUS_Y - ftclaws.OCULUS_OUT
    else:
        OCULUS_Y = CLAW_BASE + ftclaws.OCULUS_OUT
    OCULUS_SCALE = 0.5
    PUPIL = ftflower.PUPIL_TIP * OCULUS_SCALE
    BARREL_R = 0.146
    if BELL:   # (the Plasma Cannon's bell on the front flange (its foot 0.093 round, the flange 0.092), the oculus at its own size)
        OCULUS_Y = ftoculus.centre(CLAW_BASE)
        OCULUS_SCALE = 1.0
        PUPIL = ftflower.PUPIL_TIP
        TIP_END = CLAW_BASE + (ftoculus.BELL_TOP - ftoculus.BELL_FOOT)
else:   # the gatling: the Laser Gatling's laser gun (tools/gatling/forge_laser_gatling.py, its own units), KG times; the
    # small one (the user: "a small laser gatling like the game's regular small gatling, so the 5m fixed one has
    # a small version of itself as well") as long as the game's Gatling Cannon, its emitters G_STRETCH longer
    KG = 6.0 if LARGE else 1.4
    G_STRETCH = 0.0 if LARGE else 0.706      # (its own units) its emitters this much longer than the turret's
    # (the user, with the 5 m one beside the small one: "make the barrels a bit longer up towards the stand they
    # are held by": its hub ran 0.57 m bare past the motor's bearing) the large one's collar, emitters, core and rings start
    # this much further back, its hub this much shorter (the collar 3 cm clear of the bearing), with a fourth ring
    G_BACK_STRETCH = 0.085 if LARGE else 0.0
    G_RINGS = 4 if LARGE else 3 + int(G_STRETCH / 0.25)
    G_BACK, G_MUZZLE, G_EMITTERS = 0.36, 0.74 + G_STRETCH, 0.046   # its hub's back, its emitters' mouths (along it), their circle
    G_EYE_SCALE = 0.021 / ftoculus.BELL_R    # (its own units) each emitter's bell and oculus: the turrets' at this size (0.021 round)
    G_EYE_LEVELS = (1, 2, 3, 4) if LARGE else (2, 3, 4)   # (the oculi's own levels at the gun's: their Flower of Life to level 2)
    G_EMITTER_ANGLES = [math.pi / 2 + 2 * math.pi * k / 6 for k in range(6)]   # (from +x toward +z, the top first, in firing order)
    G_AT = 0.10 if LARGE else 0.20           # (block y) its hub's back: the spinning part's origin
    OCULUS_Y = G_AT
    OCULUS_SCALE = KG
    PUPIL = 0.0
    TIP_END = G_AT + KG * (G_MUZZLE - G_BACK)
    BARREL_R = 0.45 if LARGE else round(0.075 * KG, 4)   # (block units) its hub's radius, its widest
if GUN != "gatling":
    MUZZLE = round(OCULUS_Y + PUPIL + 0.003, 4)
    OCULUS_Y = round(OCULUS_Y, 4)
    COLLISION_END = min(TIP_END, MUZZLE - 0.02)   # (the shots leave outside the block's own collision)
    # ... in the block's own units (the same as the above for the small guns)
    MUZZLE_B, OCULUS_B, TIP_END_B = round(to_block(MUZZLE), 4), round(to_block(OCULUS_Y), 4), round(to_block(TIP_END), 4)
    COLLISION_END_B, BARREL_R_B, OCULUS_SCALE_B = round(to_block(COLLISION_END), 4), BARREL_R * K, OCULUS_SCALE * K
    MUZZLE_AT = (0.0, MUZZLE_B, 0.0)
else:
    MUZZLE_B = round(TIP_END + 0.003, 4)
    OCULUS_B, TIP_END_B, OCULUS_SCALE_B = OCULUS_Y, round(TIP_END, 4), KG
    COLLISION_END_B, BARREL_R_B = round(MUZZLE_B - 0.02, 4), BARREL_R
    MUZZLE_AT = (0.0, MUZZLE_B, round(G_EMITTERS * KG, 4))   # (the top emitter's mouth: one comes round to it 6 times a turn)
    MUZZLE, TIP_END, COLLISION_END = MUZZLE_B, TIP_END_B, COLLISION_END_B   # (the small one's outline and collision)
def to_cluster(y):
    """(rotary) A place along a barrel (barrel units) in the spinning part's own y (its origin at block y 0, where the
    Subpart dummy is)."""
    return Y_BASE + K_B * (y - HALF)


EYES = []    # (rotary) the oculi's middles in the spinning part's own space
if ROTARY:
    MUZZLE_B, TIP_END_B = round(to_cluster(MUZZLE), 4), round(to_cluster(TIP_END), 4)
    COLLISION_END_B = round(min(TIP_END_B, MUZZLE_B - 0.02), 4)
    OCULUS_B, OCULUS_SCALE_B = 0.0, OCULUS_SCALE * K_BR
    BARREL_R_B = PLATE_R                     # (its widest: the clamp plates)
    MUZZLE_AT = (0.0, MUZZLE_B, RB)          # (the top barrel's: one comes round to it 4 times a turn)
    EYES = [(round(RB * math.cos(math.radians(a)), 4), round(to_cluster(OCULUS_Y), 4), round(RB * math.sin(math.radians(a)), 4)) for a in ANGLES]
BARRELS = None   # (where the shots leave, in turn: the rotary's barrels' mouths, the gatling's emitters')
if ROTARY:
    BARRELS = [[round(RB * math.cos(math.radians(a)), 4), MUZZLE_B, round(RB * math.sin(math.radians(a)), 4)] for a in ANGLES]
if GUN == "gatling":
    # (the user: "fire in turn around the barrel, so the barrel can be static like the rest of the fixed guns; then
    # the rest of the lights ... can be recolored with the light menu"): its gun holds still, its six emitters fire in turn (a
    # Barrel dummy at each one's mouth, round from the top), each emitter's oculus a part of its own spinning in its bell while
    # it fires (the rotary's way), its glow in the block's own models (the light menu's)
    G_FOOT = G_MUZZLE - G_EYE_SCALE * (ftoculus.CENTRE - ftoculus.BELL_FOOT + ftflower.PUPIL_TIP)   # (each bell's foot, its own units)
    G_EYE_Y = G_FOOT + G_EYE_SCALE * (ftoculus.CENTRE - ftoculus.BELL_FOOT)                          # (each oculus's middle)
    G_RIM = [(G_EMITTERS * math.cos(a), G_EMITTERS * math.sin(a)) for a in G_EMITTER_ANGLES]
    EYES = [(round(KG * x, 4), round(KG * (G_EYE_Y - G_BACK), 4), round(KG * z, 4)) for x, z in G_RIM]   # (the part's own space)
    BARRELS = [[round(KG * x, 4), MUZZLE_B, round(KG * z, 4)] for x, z in G_RIM]

COLOURS = {
    "PaintedMetalColorable": (0.46, 0.48, 0.50, 1), "PaintedMetalDarker": (0.13, 0.135, 0.14, 1), "Chrome": (0.78, 0.79, 0.80, 1),
    "BrushedMetal": (0.55, 0.55, 0.57, 1), "WindowGlass": (0.70, 0.85, 0.90, 0.22), "ConveyorsAtlas": (0.32, 0.33, 0.34, 1),
    "PaintedMetalYellow": (0.80, 0.65, 0.10, 1), "PlasmaGlow": (0.15, 1.0, 0.25, 1),
    "EmissiveWhite": (0.15, 1.0, 0.25, 1) if GUN == "rail" else (0.43, 0.63, 1.0, 1),
}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        base = name.replace("_Subpart", "")
        m.diffuse_color = COLOURS.get(base, (0.9, 0.6, 0.1, 1) if base.startswith("AtlasDecal") else (0.5, 0.5, 0.5, 1))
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
    """A part: its builder, material, piece, the levels it is in (first..keep), custom properties."""
    def __init__(self, name, build, material, piece, keep, first=0, props=None):
        self.name, self.build, self.material, self.piece, self.keep, self.first = name, build, material, piece, keep, first
        self.props = props or {}


# ---------------------------------------------------------------------------------------------------------------- shapes
def square(h):
    """A square across the barrel ((x, z) points, half width h), counter-clockwise."""
    return [(-h, -h), (h, -h), (h, h), (-h, h)]


def octagon_xz(hw, hh, ch):
    """An octagon across the barrel ((x, z) points: half width, half height, its corners cut), counter-clockwise."""
    return [(-hw + ch, -hh), (hw - ch, -hh), (hw, -hh + ch), (hw, hh - ch), (hw - ch, hh), (-hw + ch, hh), (-hw, hh - ch), (-hw, -hh + ch)]


def prism_y(poly, y0, y1):
    """A prism along the barrel over a convex polygon across it ((x, z) points), from y0 to y1."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x, y0, z)) for x, z in poly]
        hi = [bm.verts.new((x, y1, z)) for x, z in poly]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def prism_z(poly, z0, z1):
    """A prism up the Z axis over a convex polygon ((x, y) points), from z0 to z1."""
    def b(bm, segs):
        n = len(poly)
        lo = [bm.verts.new((x, y, z0)) for x, y in poly]
        hi = [bm.verts.new((x, y, z1)) for x, y in poly]
        faces = [bm.faces.new(lo), bm.faces.new(hi)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def bevelled_box(lo, hi, bevel):
    """A box from lo to hi, its edges chamfered by bevel."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(hi) - Vector(lo), verts=vs)
        bmesh.ops.translate(bm, vec=(Vector(hi) + Vector(lo)) / 2, verts=vs)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in vs], offset=bevel, segments=1, affect="EDGES",
                        profile=0.5, clamp_overlap=True)
        return []
    return b


def rbox(center, size, angle, axis="Y"):
    """A box turned about an axis through its middle by angle, then placed at center."""
    def b(bm, segs):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        vs = geom["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(angle, 3, axis), verts=vs)
        bmesh.ops.translate(bm, vec=Vector(center), verts=vs)
        return []
    return b


def carve(bm, cutters):
    """bm with cutters (closed bmeshes) cut out of it (both used up): real holes and recesses (Blender's exact boolean)."""
    scene = bpy.context.scene
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("carve")
    bm.to_mesh(me)
    bm.free()
    before = len(me.polygons)
    target = bpy.data.objects.new("carve", me)
    scene.collection.objects.link(target)
    coll = bpy.data.collections.new("carvers")
    scene.collection.children.link(coll)
    tools = []
    for i, c in enumerate(cutters):
        bmesh.ops.recalc_face_normals(c, faces=c.faces[:])
        cm = bpy.data.meshes.new(f"carver{i}")
        c.to_mesh(cm)
        c.free()
        t = bpy.data.objects.new(f"carver{i}", cm)
        coll.objects.link(t)
        tools.append(t)
    mod = target.modifiers.new("carve", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.operand_type = "COLLECTION"
    mod.collection = coll
    mod.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(dg)
    em = ev.to_mesh()
    out = bmesh.new()
    out.from_mesh(em)
    ev.to_mesh_clear()
    for t in tools:
        m = t.data
        bpy.data.objects.remove(t)
        bpy.data.meshes.remove(m)
    bpy.data.collections.remove(coll)
    bpy.data.objects.remove(target)
    bpy.data.meshes.remove(me)
    if len(out.faces) <= before:
        raise SystemExit(f"forge: a cut didn't take (Blender's boolean: {before} faces before, {len(out.faces)} after)")
    return out


def carved(base, cutters, smooth_within=None):
    """A builder: base's shape with the cutters' shapes cut out of it; the faces along the barrel within smooth_within of
    its axis (a bore's wall) shaded smooth."""
    def b(bm, segs):
        whole = bmesh.new()
        base(whole, segs)
        tools = []
        for cut in cutters:
            t = bmesh.new()
            cut(t, segs)
            tools.append(t)
        out = carve(whole, tools)
        me = bpy.data.meshes.new("carved")
        out.to_mesh(me)
        out.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        if smooth_within is None:
            return []
        bm.normal_update()
        return [f for f in bm.faces if abs(f.normal.y) < 0.3
                and math.hypot(f.calc_center_median().x, f.calc_center_median().z) < smooth_within]
    return b


def torus_y(center, R, r, sides=5, segs_scale=0.32, min_segs=8):
    """A closed ring (a torus) round the Y axis: R its radius, r its wire's (a coil's windings)."""
    def b(bm, segs):
        n = max(min_segs, int(segs * segs_scale))
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s_ = math.cos(a), math.sin(a)
            ring.append([bm.verts.new(Vector(center) + Vector(((R + r * math.cos(2 * math.pi * j / sides)) * c,
                                                                 r * math.sin(2 * math.pi * j / sides),
                                                                 (R + r * math.cos(2 * math.pi * j / sides)) * s_)))
                         for j in range(sides)])
        faces = []
        for i in range(n):
            ra, rb = ring[i], ring[(i + 1) % n]
            for j in range(sides):
                faces.append(bm.faces.new((ra[j], ra[(j + 1) % sides], rb[(j + 1) % sides], rb[j])))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return faces
    return b


def pipe(path, r, angle):
    """A cable swept along path (points all in the plane at angle round the barrel): a ring of sides round each point, its
    ends capped; its sides smooth. Further off fewer sides and half its points."""
    def b(bm, segs):
        sides = 8 if segs >= LEVELS[0] else 4
        pts = path if segs >= LEVELS[0] else path[::3] + ([path[-1]] if (len(path) - 1) % 3 else [])
        side = Vector((-math.sin(angle), 0, math.cos(angle)))
        rings = []
        for i, p in enumerate(pts):
            t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            n = t.cross(side).normalized()
            rings.append([bm.verts.new(Vector(p) + (side * math.cos(2 * math.pi * k / sides) + n * math.sin(2 * math.pi * k / sides)) * r)
                          for k in range(sides)])
        smooth = []
        for ra, rb in zip(rings, rings[1:]):
            for k in range(sides):
                smooth.append(bm.faces.new((ra[k], ra[(k + 1) % sides], rb[(k + 1) % sides], rb[k])))
        caps = [bm.faces.new(rings[0]), bm.faces.new(rings[-1])]
        bmesh.ops.recalc_face_normals(bm, faces=smooth + caps)
        return smooth
    return b


def mesh_data(levels):
    """A mesh given as data (one of the game's ports' meshes) at each forge level; None: not at that level."""
    def b(bm, segs):
        d = levels[LEVELS.index(segs) if segs in LEVELS else FAR]
        if not d:
            return []
        vs = [bm.verts.new(co) for co in d["verts"]]
        uv = bm.loops.layers.uv.verify()
        smooth = []
        for idx, t, sm in zip(d["faces"], d["uvs"], d["smooth"]):
            try:
                f = bm.faces.new([vs[i] for i in idx])
            except ValueError:   # (a face twice over)
                continue
            for l, c in zip(f.loops, t):
                l[uv].uv = c
            if sm:
                smooth.append(f)
        return smooth
    b.own_uv = True
    return b


def spans(y0, y1):
    """[y0, y1] in the barrel's pieces: (from, to, piece) each (split at SPLIT)."""
    if y1 <= SPLIT:
        return [(y0, y1, "Fracture_02")]
    if y0 >= SPLIT:
        return [(y0, y1, "Fracture_03")]
    return [(y0, SPLIT, "Fracture_02"), (SPLIT, y1, "Fracture_03")]


def piece_at(y):
    return "Fracture_01" if y < HALF else "Fracture_02" if y < SPLIT else "Fracture_03"


# (the large housing's shapes: the Lorentz Cannon's, Tesla Gun tools/lorentz/forge_lorentz_cannon.py)
def cbox(lo, hi):
    """A box from corner to corner."""
    return box(tuple((a + b) / 2 for a, b in zip(lo, hi)), tuple(b - a for a, b in zip(lo, hi)))


def joined(builds):
    """Several shapes as one part (fewer parts: a highlight section may have 16 at most)."""
    def b(bm, segs):
        out = []
        for f in builds:
            out += f(bm, segs) or []
        return out
    return b


def beam(p0, p1, width, height, up=(0, 0, 1)):
    """A box from p0 to p1, width wide and height high (its height along up, square to its length)."""
    def b(bm, segs):
        a, c = Vector(p0), Vector(p1)
        ax = (c - a).normalized()
        u = Vector(up)
        u = (u - ax * u.dot(ax)).normalized()
        s = ax.cross(u).normalized()
        vs = []
        for t in (a, c):
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vs.append(bm.verts.new(t + s * (i * width / 2) + u * (j * height / 2)))
        faces = [bm.faces.new(vs[:4]), bm.faces.new(vs[4:])]
        for k in range(4):
            m = (k + 1) % 4
            faces.append(bm.faces.new([vs[k], vs[m], vs[4 + m], vs[4 + k]]))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return []
    return b


def less_rect(poly, x0, x1, z0, z1):
    """A convex polygon less a rectangle: convex pieces."""
    clip, area = ftturret.clip, ftturret.area
    out = [clip(poly, lambda x, z: x0 - x), clip(poly, lambda x, z: x - x1)]
    mid = clip(clip(poly, lambda x, z: x - x0), lambda x, z: x1 - x)
    out += [clip(mid, lambda x, z: z0 - z), clip(mid, lambda x, z: z - z1)]
    return [q for q in out if area(q) > 1e-6]


def gun_barrel(x, z, y0, y1, r_out, r_in, bore):
    """A barrel along Y from y0 to its muzzle at y1, r_out round; its bore r_in round, bore deep, open at the muzzle (the
    Laser Gatling's lens rings: tools/gatling/forge_laser_gatling.py)."""
    def b(bm, segs):
        n = max(6, segs // 2)

        def ring(r, y):
            return [bm.verts.new((x + r * math.cos(2 * math.pi * k / n), y, z + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
        back, tip, lip, deep = ring(r_out, y0), ring(r_out, y1), ring(r_in, y1), ring(r_in, y1 - bore)
        smooth = []
        for k in range(n):
            j = (k + 1) % n
            smooth.append(bm.faces.new([back[k], back[j], tip[j], tip[k]]))
            bm.faces.new([tip[k], tip[j], lip[j], lip[k]])
            smooth.append(bm.faces.new([lip[k], lip[j], deep[j], deep[k]]))
        bm.faces.new(back[::-1])
        bm.faces.new(deep)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return smooth
    return b


# ------------------------------------------------------------------------------------------- the game's conveyor ports
def load_ports(sdk):
    """The Gatling Cannon's two small conveyor ports (the game's own meshes: their yellow frames and handles, their faces on
    the conveyor atlas), from its model at its first three levels, where they sit in it (the same place in ours: its body is
    ours' size): {(face, material): [level data or None, ...]} for our levels, and each port's outline (its frame's convex
    hull across its face) for its pocket."""
    if not sdk:
        raise SystemExit("forge: the Mod SDK wasn't found (the game's conveyor ports are read from it): pass --sdk <folder>")
    folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", *GATLING)
    found = {}
    outline_pts = {"back": [], "bottom": []}
    for lod, f in enumerate(GATLING_FILES):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, f))
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            names = [s.material.name.split(".")[0] if s.material else "" for s in o.material_slots]
            if not any(n in ("PaintedMetalYellow", "ConveyorsAtlas") for n in names):
                continue
            me, m = o.data, o.matrix_world
            uv = me.uv_layers[0]
            flip = m.to_3x3().determinant() < 0
            pts = [m @ v.co for v in me.vertices]
            face = "back" if max(p.y for p in pts) < -0.2 else "bottom" if max(p.z for p in pts) < -0.2 else None
            if face is None:
                raise SystemExit(f"forge: a port mesh of the game's Gatling Cannon isn't on its back or underside ({o.name} in {f})")
            for slot, name in enumerate(names):
                polys = [p for p in me.polygons if p.material_index == slot]
                if not polys:
                    continue
                d = found.setdefault((face, name), [None] * (FAR + 1)).__getitem__(lod) or {"verts": [], "faces": [], "uvs": [], "smooth": []}
                used = sorted({v for p in polys for v in p.vertices})
                base = len(d["verts"])
                remap = {v: base + i for i, v in enumerate(used)}
                d["verts"] += [tuple(pts[v]) for v in used]
                for p in polys:
                    idx, t = [remap[v] for v in p.vertices], [tuple(uv.data[li].uv) for li in p.loop_indices]
                    if flip:
                        idx.reverse(); t.reverse()
                    d["faces"].append(idx); d["uvs"].append(t); d["smooth"].append(p.use_smooth)
                found[(face, name)][lod] = d
                if lod == 0 and name == "PaintedMetalYellow":
                    outline_pts[face] += [(p.x, p.z) if face == "back" else (p.x, p.y) for p in (pts[v] for v in used)]
    for key, levels in found.items():
        if not levels[0] or not levels[1] or not levels[2]:
            raise SystemExit(f"forge: the game's Gatling Cannon's {key[0]} port has no {key[1]} at a level")
        levels[3] = levels[2]   # (the farthest of ours: its plainest)
    lp = {f: ftturret.convex_hull_2d(pts) for f, pts in outline_pts.items()}
    for face, poly in lp.items():
        if not poly or max(max(abs(x), abs(y)) for x, y in poly) > 0.205:
            raise SystemExit(f"forge: the game's {face} port isn't the size it was ({poly})")
    print(f"forge: the game's ports: {sorted((k, [len(l['faces']) if l else 0 for l in v]) for k, v in found.items())}")
    return found, lp


def load_ports_large(sdk):
    """The game's 5 m Rocket Launcher's two large conveyor ports (its back's and its underside's), where they sit in its model
    (the same places on ours), at its LOD0 and LOD2 (Tesla Gun tools/lorentz/forge_lorentz_cannon.py): {face: {"levels":
    mesh data at our levels, "outline": seen face on, "box": (x0, a0, x1, a1)}}."""
    if not sdk:
        raise SystemExit("forge: the Mod SDK wasn't found (the game's conveyor ports are read from it): pass --sdk <folder>")
    folder = os.path.join(sdk, "GameData", "Vanilla", "Assets", "Blocks", "RocketLauncher", "500", "Models", "NonFractured")
    ports = {"back": {"got": []}, "bottom": {"got": []}}
    for f in ("RocketLauncher500.fbx", "RocketLauncher500_LOD2.fbx"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, f))
        bpy.context.view_layer.update()
        got = {k: {"verts": [], "faces": [], "uvs": [], "smooth": []} for k in ports}
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            slots = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name.startswith(PORT)]
            if not slots:
                continue
            me, m = o.data, o.matrix_world
            uv = me.uv_layers[0]
            flip = m.to_3x3().determinant() < 0
            world = [m @ v.co for v in me.vertices]
            for p in me.polygons:
                if p.material_index not in slots:
                    continue
                pts = [world[v] for v in p.vertices]
                which = "back" if all(q.y < -2.2 for q in pts) else "bottom" if all(q.z < -1.0 for q in pts) else None
                if which is None:
                    raise SystemExit(f"forge: a conveyor face in {f} is neither the back port's nor the underside's")
                d = got[which]
                base = len(d["verts"])
                d["verts"] += [tuple(q) for q in pts]
                idx, t = list(range(base, base + len(pts))), [tuple(uv.data[li].uv) for li in p.loop_indices]
                if flip:
                    idx.reverse(); t.reverse()
                d["faces"].append(idx); d["uvs"].append(t); d["smooth"].append(p.use_smooth)
        for k, d in got.items():
            if not d["verts"]:
                raise SystemExit(f"forge: no {k} conveyor port in {f}")
            lo = [min(v[i] for v in d["verts"]) for i in range(3)]
            hi = [max(v[i] for v in d["verts"]) for i in range(3)]
            ok = (lo[1] > -2.51 and hi[1] < -2.3 and max(-lo[0], hi[0], -lo[2], hi[2]) < 0.7) if k == "back" else \
                 (lo[2] > -1.26 and hi[2] < -1.0 and max(-lo[0], hi[0]) < 0.7 and -1.95 < lo[1] and hi[1] < -0.55)
            if not ok:
                raise SystemExit(f"forge: the game's {k} conveyor port isn't where it was ({lo} .. {hi}): look at {f}")
            ports[k]["got"].append(d)
    for k, (a, b) in (("back", (0, 2)), ("bottom", (0, 1))):
        got = ports[k].pop("got")
        ports[k]["levels"] = [got[0], got[1], got[1], got[1], None]   # (its LOD0 nearest, its LOD2 after; not the outline)
        pts = [(v[a], v[b]) for lv in got for v in lv["verts"]]
        ports[k]["outline"] = ftturret.convex_hull_2d(pts)
        ports[k]["box"] = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
        print(f"forge: the game's large {k} port: box {[round(v, 3) for v in ports[k]['box']]}")
    return ports


# ----------------------------------------------------------------------------------------------------------- the body
def body_parts(ports, outlines, decals):
    """The Gatling Cannon's body, ours: a 0.5 m cube with its edges chamfered, the game's ports in pockets in its back and
    underside (flush with the faces, as the game's), a recessed panel in each side; the game's decals. (Its top plain since
   : the user took its glowing strip, and the channel it lay in, off the small guns; the 5 m ones keep theirs.)"""
    cs = []
    out = HALF + 0.01
    back = prism_y([(x, z) for x, z in ftturret.grown(outlines["back"], 0.0008)], -out, -POCKET)
    bottom = prism_z([(x, y) for x, y in ftturret.grown(outlines["bottom"], 0.0008)], -out, -POCKET)
    sides = [box((s * HALF, 0.0, 0.0), (0.006, 0.34, 0.30)) for s in (-1, 1)]
    shell = bevelled_box((-HALF, -HALF, -HALF), (HALF, HALF, HALF), EDGE)
    cs.append(C("Body", carved(shell, [back, bottom] + sides), P, "Fracture_01", 1))
    # further off a plain box, its back and underside a millimetre in under the ports' flat faces
    cs.append(C("BodyPlain", bevelled_box((-HALF, -HALF + 0.001, -HALF + 0.001), (HALF, HALF, HALF), EDGE), P, "Fracture_01", 3, first=2))
    for (face, material), levels in sorted(ports.items()):
        cs.append(C(f"Port{face.title()}{'Frame' if material == 'PaintedMetalYellow' else 'Face'}", mesh_data(levels), material, "Fracture_01", 3))
    here = []
    for s in (-1, 1):
        x = s * (HALF - 0.003)
        ftturret._decal(decals, here, f"DecalPlate{s}", "label_plate", (x, -0.10, 0.07), (s, 0, 0), None, "base", "Fracture_01")
        ftturret._decal(decals, here, f"DecalVents{s}", "vent_dots", (x, 0.08, 0.07), (s, 0, 0), None, "base", "Fracture_01")
        ftturret._decal(decals, here, f"DecalHazard{s}", "label_hv_hazard", (x, 0.0, -0.08), (s, 0, 0), None, "base", "Fracture_01")
    ftturret._decal(decals, here, "DecalChevrons", "chevrons", (0.12, 0.16, HALF), (0, 0, 1), (0, 1, 0), "base", "Fracture_01")
    ftturret._decal(decals, here, "DecalSerial", "label_serial", (-0.125, 0.02, HALF), (0, 0, 1), (0, 1, 0), "base", "Fracture_01")
    ftturret._decal(decals, here, "DecalStripes", "hazard_stripes", (0.0, -0.205, HALF), (0, 0, 1), (1, 0, 0), "base", "Fracture_01", 0.85)
    for i, (x, z) in enumerate(((0.21, 0.21), (-0.21, 0.21), (0.21, -0.21), (-0.21, -0.21))):
        ftturret._decal(decals, here, f"DecalBackScrew{i}", "screw", (x, -HALF, z), (0, -1, 0), (-1, 0, 0), "base", "Fracture_01", 0.3)
        ftturret._decal(decals, here, f"DecalFrontScrew{i}", "screw", (x, HALF, z), (0, 1, 0), (1, 0, 0), "base", "Fracture_01", 0.3)
    for name, build, material, part, piece, keep, props, first in here:
        cs.append(C(name, build, material, piece, keep, first))
    return cs


def body_parts_large(ports, decals):
    """The large guns' stand: the game's small ship welder's body (ftwelder: its panels, latches and decals; no lights) along
    the back 2.5 m, the game's large conveyor port in its back, the welder's own small ports in its sides' pockets; far off a
    plain box. All of it the body's piece (Fracture_01). (Our own housing before: a painted shell with glowing
    recesses and a glowing channel down its top. A plain painted cover in each side pocket before night, the user:
    "lets give the sides of all the fixed 5m weapons, their small conveyor ports here from the welder model as well, so they
    don't just have the large ones on the back to connect to the conveyor system".)"""
    cs = []
    for material, levels in sorted(WELDER.items()):
        cs.append(C(f"Stand{material}", mesh_data(levels), material, "Fracture_01", 2))
    cs.append(C("PortBack", mesh_data(ports["back"]["levels"]), PORT, "Fracture_01", 2, props={"SECTION": "ConveyorBack01"}))
    for section, mats, at in WELDER_PORTS:   # (its frame, handle and face as the welder's; make_fixed_guns puts the welder's
        #   port dummies there: layout "side_ports")
        for material, levels in sorted(mats.items()):
            cs.append(C(f"Side{section[8:]}{material}", mesh_data(levels), material, "Fracture_01", 2, props={"SECTION": section}))
    # its front closed (the welder's head sits in it): a painted cap just in from its rim
    cs.append(C("StandFront", prism_y(ftwelder.front_outline(), HOUSING_FRONT - 0.06, HOUSING_FRONT - 0.004), P, "Fracture_01", 2))
    if ROTARY:   # (the broken model's second piece: a plate on the stand's front under the still motor drum)
        cs.append(C("FrontRim", prism_y(square(0.60), HOUSING_FRONT - 0.005, HOUSING_FRONT + 0.02), P, "Fracture_02", 2))
    cs.append(C("HousingLow", prism_y(square(RIM - 0.005), -2.5, HOUSING_FRONT), P, "Fracture_01", 3, first=3))   # (far off: the stand whole)
    return cs


def decal_parts(parts):
    return [C(name, build, material, piece, keep, first) for name, build, material, part, piece, keep, props, first in parts]


# ------------------------------------------------------------------------------------------------------- the barrels
def plasma_parts(decals):
    """The Plasma Cannon's barrel, longer: a short painted drum on the body's front, the glass from it to the tip with the
    coil inside (a dark core wound with glowing rings; further off one glowing drum), four chrome rails along it on chrome
    flanges, dark clamps round them; the chrome bell at the tip (ftoculus)."""
    cs = []
    DRUM = (HALF, 0.37)
    DRUM_R = 0.17
    GLASS_R, GLASS_T = 0.12, 0.006
    GLASS = (0.37, TIP_FOOT + 0.005)
    RAIL_R, RAIL_AT = 0.011, 0.142
    CORE_R, COIL_R, WIRE, PITCH = 0.034, 0.052, 0.0075, 0.034
    COIL = (0.43, TIP_FOOT - 0.113) if LARGE else (0.47, 1.885)
    CLAMPS = (0.56, 0.72, 0.88) if LARGE else (0.83, 1.29, 1.72)
    cs.append(C("DrumCollar", tube((0, HALF + 0.012, 0), DRUM_R + 0.025, GLASS_R - 0.004, 0.024, axis="Y", inner=False), D, "Fracture_02", 2))
    cs.append(C("Drum", cyl((0, sum(DRUM) / 2, 0), DRUM_R, DRUM[1] - DRUM[0], axis="Y"), P, "Fracture_02", 3))
    cs.append(C("DrumBand", tube((0, DRUM[1] - 0.03, 0), DRUM_R + 0.006, DRUM_R - 0.005, 0.024, axis="Y", inner=False), CH, "Fracture_02", 1))
    cs += decal_parts(ftturret.housing_decals(decals, DRUM_R, [
        ("DecalDrumChevronsR", "chevrons", 45, 0.31, (0.0, 1.0, 0.0)), ("DecalDrumChevronsL", "chevrons", 135, 0.31, (0.0, 1.0, 0.0)),
        ("DecalDrumSlotR", "slot_dark", -30, 0.31), ("DecalDrumSlotL", "slot_dark", -150, 0.31)], part="s2", piece="Fracture_02"))
    for k, (y0, y1, pc) in enumerate(spans(*GLASS)):
        cs.append(C(f"Glass{k}", tube((0, (y0 + y1) / 2, 0), GLASS_R, GLASS_R - GLASS_T, y1 - y0, axis="Y", ends=(False, False), inner=False),
                    "WindowGlass", pc, 3))
    for k, y in enumerate((GLASS[0] + 0.025, GLASS[1] - 0.03)):
        cs.append(C(f"Flange{k}", tube((0, y, 0), RAIL_AT, GLASS_R - 0.004, 0.05, axis="Y", inner=False), CH, piece_at(y), 2))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        for j, (y0, y1, pc) in enumerate(spans(GLASS[0] + 0.01, GLASS[1] - 0.01)):
            cs.append(C(f"Rail{k}{j}", cyl((RAIL_AT * math.cos(a), (y0 + y1) / 2, RAIL_AT * math.sin(a)), RAIL_R, y1 - y0, axis="Y",
                                            segs_scale=0.0, min_segs=6), CH, pc, 1))
    for k, y in enumerate(CLAMPS):
        cs.append(C(f"Clamp{k}", tube((0, y, 0), RAIL_AT + RAIL_R + 0.006, GLASS_R - 0.002, 0.03, axis="Y", inner=False), D, piece_at(y), 1))
    for k, (y0, y1, pc) in enumerate(spans(COIL[0] - 0.06, COIL[1] + 0.06)):
        cs.append(C(f"Core{k}", cyl((0, (y0 + y1) / 2, 0), CORE_R, y1 - y0, axis="Y", segs_scale=0.25), D, pc, 2))
    n = int(round((COIL[1] - COIL[0]) / PITCH)) + 1
    winds = [COIL[0] + i * (COIL[1] - COIL[0]) / (n - 1) for i in range(n)]
    for k, y in enumerate(winds):
        cs.append(C(f"Winding{k:02d}", torus_y((0, y, 0), COIL_R, WIRE, sides=4, segs_scale=0.25), GLOW, piece_at(y), 0))
    lo, hi = winds[0] - WIRE, winds[-1] + WIRE
    for k, (y0, y1, pc) in enumerate(spans(lo, hi)):
        cs.append(C(f"CoilGlow{k}", cyl((0, (y0 + y1) / 2, 0), COIL_R + WIRE * 0.6, y1 - y0, axis="Y", segs_scale=0.5), GLOW, pc, 3, first=1))
    for k, y in enumerate((COIL[0] - 0.04, COIL[1] + 0.04)):
        cs.append(C(f"CoilCollar{k}", tube((0, y, 0), COIL_R + 0.026, CORE_R - 0.004, 0.03, axis="Y", inner=False), CH, piece_at(y), 1))
    for name, build, material, keep, first in ftoculus.tip_parts(TIP_FOOT):
        if name != "SocketFloor":   # (it cut through the bowl's deep middle: the bowl's dark back closes the socket)
            cs.append(C(name, build, material, "Fracture_03", keep, first))
    return cs, {"windings": n}


def ion_parts(decals):
    """The Ion Cannon's barrel, longer: a dark nose tapering from the body's front to the barrel, the dark barrel through its
    accelerator rings (each a glowing ring between two chrome collars), the chrome bell at the tip (ftoculus)."""
    cs = []
    NOSE = (HALF, 0.42)
    NOSE_R = 0.198 if LARGE else 0.21 # (the 5 m one's rings 0.615 m out later: in from the stand's rim)
    BARREL_R = 0.095
    BARREL_END = TIP_FOOT + (1.028 - ftoculus.BELL_FOOT)   # (its end under the socket's floor, as the turret's)
    RING_R, RING_W = 0.165, 0.045
    RINGS = tuple(round(0.53 + i * (0.86 - 0.53) / 3, 4) for i in range(4)) if LARGE else tuple(round(0.58 + i * (1.84 - 0.58) / 7, 4) for i in range(8))
    # the nose's end: a chrome plate riveted round the barrel (the user, of the 5 m one: "two model pieces clipping
    # through each other ... turn it into a chrome metal riveted panel"; the band there cut through the nose and shared its
    # end's plane). The plate reaches 4 mm back into the nose, its rivets (on dark washers, as ftrear's) halfway out.
    NP_R, NP = 0.17, (NOSE[1] - 0.004, NOSE[1] + 0.016)
    cs.append(C("NoseCollar", tube((0, HALF + 0.014, 0), NOSE_R + 0.008, BARREL_R, 0.028, axis="Y", inner=False), CH, "Fracture_02", 2))
    # (its front as round as the plate, a hair under it (the user: "make it flush with the panel that it is tapered
    # towards"; it tapered to 0.135, the plate's rim standing 3.5 cm proud))
    cs.append(C("Nose", cyl((0, sum(NOSE) / 2, 0), NOSE_R, NOSE[1] - NOSE[0], axis="Y", radius2=NP_R - 0.003), D, "Fracture_02", 3))
    cs.append(C("NosePlate", tube((0, sum(NP) / 2, 0), NP_R, BARREL_R, NP[1] - NP[0], axis="Y", inner=False), CH, "Fracture_02",
                2 if LARGE else 1))   # (the small one's third level is at its limit)
    cs += [C(name, build, material, "Fracture_02", keep) for name, build, material, y, keep
           in ftmount.riveted("Nose", NP[1], ftmount.ring_spots((BARREL_R + NP_R) / 2, 12), 1 if LARGE else 0)]
    if LARGE: # (the user of the 5 m one: "the base of the barrel, lets add 1 more glowing chrome metal ring around
        # it here like it currently has along the rest of the barrel": round the nose's middle, as the barrel's rings, a
        # glowing ring between chrome collars, standing off the cone; their insides within it)
        NR_Y, NR_R = (NOSE[0] + NOSE[1]) / 2, NOSE_R - 0.005
        cone_in = BARREL_R + 0.04 - 0.004   # (inside the cone all along the ring: its narrowest is the nose's front)
        cs.append(C("NoseRing", tube((0, NR_Y, 0), NR_R, cone_in, RING_W, axis="Y", inner=False), GLOW, "Fracture_02", 1))
        cs.append(C("NoseRingPlain", cyl((0, NR_Y, 0), NR_R, RING_W, axis="Y", segs_scale=0.75), GLOW, "Fracture_02", 3, first=2))
        for j, dy in enumerate((-1, 1)):
            cs.append(C(f"NoseRingCollar{j}", tube((0, NR_Y + dy * (RING_W / 2 + 0.007), 0), NR_R + 0.012, cone_in, 0.014, axis="Y", inner=False),
                        CH, "Fracture_02", 1))
    for k, (y0, y1, pc) in enumerate(spans(NOSE[1] - 0.01, BARREL_END)):
        cs.append(C(f"Barrel{k}", cyl((0, (y0 + y1) / 2, 0), BARREL_R, y1 - y0, axis="Y"), D, pc, 3))
    for k, y in enumerate(RINGS):
        cs.append(C(f"Ring{k}", tube((0, y, 0), RING_R, BARREL_R, RING_W, axis="Y", inner=False), GLOW, piece_at(y), 1))
        cs.append(C(f"RingPlain{k}", cyl((0, y, 0), RING_R, RING_W, axis="Y", segs_scale=0.75), GLOW, piece_at(y), 3, first=2))   # (further
        # off a plain glowing drum: its third level under the SDK's limit)
        for j, dy in enumerate((-1, 1)):
            cs.append(C(f"Collar{k}{j}", tube((0, y + dy * (RING_W / 2 + 0.007), 0), RING_R + 0.012, BARREL_R, 0.014, axis="Y", inner=False),
                        CH, piece_at(y), 0))   # (up close only: its mid level under the SDK's limit)
    # the game's decals round the barrel in each stretch clear of the rings, the nose plate and the bell (the user:
    # "make the Ion cannons barrels look a bit more nicely detailed with some decals"; chevrons and slots between the rings
    # before): ftturret.barrel_decals, at the game's own sizes on the 5 m one too
    edge = RING_W / 2 + 0.014   # (a ring's collars' outer faces from its middle)
    stretches = [(NP[1], RINGS[0] - edge)] + [(a + edge, b - edge) for a, b in zip(RINGS, RINGS[1:])] + [(RINGS[-1] + edge, TIP_FOOT)]
    cs += decal_parts(ftturret.barrel_decals(decals, BARREL_R, stretches, scale=1 / K, piece_at=piece_at))
    for name, build, material, keep, first in ftoculus.tip_parts(TIP_FOOT):
        cs.append(C(name, build, material, "Fracture_03", keep, first))
    return cs, {"rings": len(RINGS)}


def rail_parts(decals):
    """The Plasma Railgun's barrel, longer (its turret's from the jacket on): the painted jacket out of the body's front with
    two glowing heat bands, the glass with the coil in it between chrome flanges, brackets round it (accelerator coils: two
    dark rings round a glowing band), the recoil mount (a collar and a lug, two recoil cylinders under the jacket, their chrome
    rods into the lug; three chrome cables on top before); the muzzle: four
    capacitor claws round the oculus on the glass's front flange (ftclaws; a brake of dark gun metal with
    slits before), decals."""
    cs = []
    JACKET_R, JACKET_END = 0.092, 0.55 if RAIL_XL else 0.52 if LARGE else 0.62
    GLASS_R, GLASS_T = 0.074, 0.005
    GLASS = (JACKET_END + 0.01, CLAW_BASE - 0.01)
    FLANGES = ((JACKET_END - 0.005, JACKET_END + 0.045, 0.099), (CLAW_BASE - 0.028, CLAW_BASE, 0.092))
    CORE_R, WIND_R, WIRE, PITCH = 0.020, 0.033, 0.0045, 0.030
    COIL = (JACKET_END + 0.085, CLAW_BASE - (0.079 if RAIL_XL else 0.063))   # (BRAKE_BACK - 0.075 until the claws moved)
    RINGS = (0.66, 0.80, 0.94, 1.08) if RAIL_XL else (0.62, 0.73, 0.84) if LARGE else (0.80, 1.07, 1.34, 1.61, 1.88)   # the brackets (their middles): the first the recoil mount's collar
    RING2_R = 0.097
    GRIP = GLASS_R - 0.003
    COIL_RING, COIL_BAND, COIL_SINK = 0.013, 0.012, 0.005
    OCULUS_R = ftlitflower.R * OCULUS_SCALE
    CLAMP_R, CLAMP_L = 0.11, 0.045
    LUG_HW, LUG_TOP, LUG_BOTTOM = (0.116 if RAIL_XL else 0.075), -0.076, (-0.130 if RAIL_XL else -0.160)   # (the 5 m one's wider, its
    #                                                                       bottom within the welder stand's front band)
    LUG_Y = (RINGS[0] - (CLAMP_L - 0.006) / 2, RINGS[0] + (CLAMP_L - 0.006) / 2)   # (the lug's back and front faces)
    COLLAR_R = JACKET_R + (0.016 if RAIL_XL else 0.026)   # (the chrome collar round the jacket at the body; the 5 m one's thinner since
    #: room for its recoil cylinders on the smaller plate)
    # the recoil cylinders (the user: the barrel's mounting bracket "is clipping into the mount for the piston
    # under the barrel": at x 0.058, z -0.118 the cylinders reached 1 cm into the collar and their 6 cm flanges 2.6 cm):
    # lower and further apart, their flanges 5.2 cm, all of it at least 3 mm clear of the collar
    RECOIL_X, RECOIL_Z, RECOIL_FLANGE = (0.101, -0.108, 0.026) if RAIL_XL else (0.062, -0.142, 0.026)   # (the 5 m one's on its
    # smaller plate, within the tube-wide stand)
    if math.hypot(RECOIL_X - RECOIL_FLANGE, RECOIL_Z + RECOIL_FLANGE) < COLLAR_R + 0.003 or math.hypot(RECOIL_X, RECOIL_Z) - ftmount.CYLINDER_R < COLLAR_R + 0.003:
        raise SystemExit("forge: the recoil cylinders' flanges reach into the collar round the jacket")
    if LUG_HW < RECOIL_X + 0.011 + 0.002 or LUG_BOTTOM > RECOIL_Z - 0.011 - 0.006 or -LUG_TOP < GLASS_R + 0.0015:
        raise SystemExit("forge: the recoil mount's lug doesn't hold the rods' ends, or reaches into the glass")
    # the barrel's mounts (ftmount, the user of the 5 m one: "some of the pipe is clipping into the mounting bracket
    # ... so the bars have proper mounting points on the base of the stand and the muzzle"; then "do the same for the turret and
    # small fixed railgun"): a chrome mount plate riveted on the body's front, the recoil cylinders bolted to it. The 5 m one's
    # finer. (the user: "remove the top saggy looking pipes"; the plate "a bit smaller... the only fixed weapon with
    # a square chrome front plate"): no cables (nor their glands, brackets and clips); the plate 0.18 across its flats with
    # wide corners (a 0.205 square with 0.05 corners before), its rivets round its edge clear of the flanges and the collar
    PLATE = (0.138, 0.138, 0.010) if RAIL_XL else (0.18, 0.18, 0.07)   # (the 5 m one's 0.621 m out, in from the stand's rim, small corners: within the welder stand's front
    # band, the user: "bottom plate... flush")
    if RECOIL_Z - RECOIL_FLANGE < -(PLATE[1] - 0.003) or RECOIL_X + RECOIL_FLANGE + RECOIL_FLANGE - RECOIL_Z > 2 * PLATE[0] - PLATE[2] - 0.004:
        raise SystemExit("forge: the recoil cylinders' flanges reach off the mount plate")

    def mounted(parts):
        return [C(name, build, material, piece_at(y), keep) for name, build, material, y, keep in parts]
    reach = ftmount.RIVET[2] + 0.005   # (a rivet's washer and a gap)
    avoid = [(side * RECOIL_X - RECOIL_FLANGE, RECOIL_Z - RECOIL_FLANGE, side * RECOIL_X + RECOIL_FLANGE, RECOIL_Z + RECOIL_FLANGE, reach)
             for side in (-1, 1)] + [(0.0, 0.0, COLLAR_R + reach)]
    # (the 5 m one's on the housing's front: the housing reaches y 0 now, 0.3 m past where the barrel starts)
    BASE = HALF + (HOUSING_FRONT - FACE) / K if LARGE else HALF
    cs += mounted(ftmount.mount(BASE, PLATE, ftmount.outline_spots(PLATE, 0.016, 20, avoid), 0.0, (), LARGE))

    cs.append(C("FrontCollar", tube((0, BASE + 0.012, 0), COLLAR_R, JACKET_R - 0.01, 0.03, axis="Y", inner=False), CH, "Fracture_02", 2))
    cs.append(C("Jacket", cyl((0, (BASE + JACKET_END) / 2, 0), JACKET_R, JACKET_END - BASE, axis="Y"), P, "Fracture_02", 3))
    # (no glowing heat bands at the jacket's front, the user: "remove the two rings of light at the lowest point on the illuminated plasma [railgun] barrels")
    for k, (y0, y1, pc) in enumerate(spans(*GLASS)):
        cs.append(C(f"Glass{k}", tube((0, (y0 + y1) / 2, 0), GLASS_R, GLASS_R - GLASS_T, y1 - y0, axis="Y", ends=(False, False), inner=False),
                    "WindowGlass", pc, 3))
    for k, (y0, y1, r) in enumerate(FLANGES):
        cs.append(C(f"GlassFlange{k}", tube((0, (y0 + y1) / 2, 0), r, GRIP, y1 - y0, axis="Y", inner=False, segs_scale=1.0 if k == 0 or LARGE else 0.5),
                    CH, piece_at(y0), 2))
    for k, (y0, y1, pc) in enumerate(spans(COIL[0] - 0.03, COIL[1] + 0.03)):
        cs.append(C(f"Core{k}", cyl((0, (y0 + y1) / 2, 0), CORE_R, y1 - y0, axis="Y", segs_scale=0.25), D, pc, 0))
    n = int(round((COIL[1] - COIL[0]) / PITCH)) + 1
    winds = [COIL[0] + i * (COIL[1] - COIL[0]) / (n - 1) for i in range(n)]
    for k, y in enumerate(winds):
        cs.append(C(f"Winding{k:02d}", torus_y((0, y, 0), WIND_R, WIRE, sides=4, segs_scale=0.25), GLOW, piece_at(y), 0))
    lo, hi = winds[0] - WIRE, winds[-1] + WIRE
    for k, (y0, y1, pc) in enumerate(spans(lo, hi)):
        cs.append(C(f"CoilGlow{k}", cyl((0, (y0 + y1) / 2, 0), WIND_R + WIRE * 0.6, y1 - y0, axis="Y", segs_scale=0.5), GLOW, pc, 3, first=1))
    for k, y in enumerate((COIL[0] - 0.022, COIL[1] + 0.022)):
        cs.append(C(f"CoilCollar{k}", tube((0, y, 0), WIND_R + 0.012, CORE_R - 0.003, 0.018, axis="Y", inner=False), CH, piece_at(y), 0))
    for k, y in enumerate(RINGS[1:], start=1):
        for j, dy in enumerate((-(COIL_RING + COIL_BAND) / 2, (COIL_RING + COIL_BAND) / 2)):
            cs.append(C(f"BarrelRing{k}{j}", tube((0, y + dy, 0), RING2_R, GRIP, COIL_RING, axis="Y", inner=False, segs_scale=0.5), D, piece_at(y), 1))
        cs.append(C(f"BracketPlain{k}", cyl((0, y, 0), RING2_R, 2 * COIL_RING + COIL_BAND, axis="Y", segs_scale=0.5), D, piece_at(y), 3, first=2))
        cs.append(C(f"CoilBand{k}", tube((0, y, 0), RING2_R - COIL_SINK, GRIP, COIL_BAND + 0.002, axis="Y", inner=False, segs_scale=0.5), GLOW,
                    piece_at(y), 1))
    rz = RECOIL_Z
    rod0, rod1 = BASE + 0.29, LUG_Y[1] + 0.008   # (the rods through the lug, a nut each side)
    for side in (-1, 1):
        rx = side * RECOIL_X
        cs.append(C(f"RecoilCylinder{side}", cyl((rx, BASE + 0.15, rz), ftmount.CYLINDER_R, 0.28, axis="Y", segs_scale=0.5), D, "Fracture_02", 2))
        cs.append(C(f"RecoilRod{side}", cyl((rx, (rod0 + rod1) / 2, rz), 0.011, rod1 - rod0, axis="Y", segs_scale=0.25), CH, "Fracture_02",
                    1 if LARGE else 0))
    cs += mounted(ftmount.recoil(BASE, (-RECOIL_X, RECOIL_X), rz, rod0, LUG_Y, LARGE, half=RECOIL_FLANGE))
    cs.append(C("MountCollar", tube((0, RINGS[0], 0), CLAMP_R, GRIP, CLAMP_L, axis="Y", inner=False, segs_scale=0.5), D, "Fracture_02", 2))
    cs.append(C("MountLug", ftmount.bevelled_box((-LUG_HW, LUG_Y[0], LUG_BOTTOM), (LUG_HW, LUG_Y[1], LUG_TOP), 0.003), D, "Fracture_02", 1))

    # the muzzle (the user: "redo the muzzle break so it looks like 4 angled glowing claws that look like
    # capacitors and have some space between them and the oculus"): ftclaws' mount, spindle and claws round the oculus, on
    # the glass's front flange (the turret's the same: their shots' field, laserfx.rail_effects claws, matches)
    if BELL:   # (its lightless copy's: the Plasma Cannon's chrome bell instead, the oculus spinning in its socket)
        cs += [C(name, build, material, "Fracture_03", keep, first) for name, build, material, keep, first in ftoculus.tip_parts(CLAW_BASE)]
    else:
        claws, claw_at = ftclaws.parts(CLAW_BASE, OCULUS_Y, OCULUS_R, OCULUS_Y - ftflower.AXLE[1] * OCULUS_SCALE, TIP_END,
                                       dark=D, chrome=CH, glow=GLOW, fine=LARGE)
        cs += [C(name, build, material, "Fracture_03", keep, first) for name, build, material, keep, first in claws]

    jd = ftturret.housing_decals(decals, JACKET_R, [
        ("DecalJacketSerial", "label_serial", 0, 0.42), ("DecalJacketHazard", "label_hv_hazard", 180, 0.41),
        ("DecalJacketBarcode", "label_barcode", 120, 0.36), ("DecalJacketChevrons", "chevrons", 60, 0.505, (0.0, 1.0, 0.0)),
        *((f"DecalJacketSlot{side}{i}", "slot_dark", ang, y) for side, ang in (("R", -30), ("L", -150)) for i, y in enumerate((0.355, 0.45)))],
        part="s2", piece="Fracture_02")
    cs += decal_parts(jd)
    here = []
    mount_r = (GRIP + CLAMP_R) / 2
    mount_screws = [(mount_r * math.cos(math.radians(d)), mount_r * math.sin(math.radians(d))) for d in (0, 180, 225, 315)]
    # (none on the muzzle's front, the user of the 5 m one's: "the small rivets on the front muzzle break...
    # can be removed"; then the small one's too)
    if LARGE: # (the 5 m one's chrome hex bolts, the user: the rivets round the barrels "a chrome metal texture")
        cs.append(C("MountBolts", joined([cyl((x, RINGS[0] + CLAMP_L / 2 + 0.001, z), 0.0065, 0.004, axis="Y", segs_scale=0.125)
                                          for x, z in mount_screws]), CH, "Fracture_02", 1))
    else:
        for i, (x, z) in enumerate(mount_screws):
            ftturret._decal(decals, here, f"DecalMountScrew{i}", "screw", (x, RINGS[0] + CLAMP_L / 2, z), (0, 1, 0), (1, 0, 0), "s2", "Fracture_02", 0.25)
    cs += decal_parts(here)
    return cs, {"windings": n, "claws": {} if BELL else ftclaws.field(claw_at, OCULUS_Y, OCULUS_R, MUZZLE, K)}


def gatling_parts(decals):
    """The large gatling's still parts ahead of the housing (block units): a dark motor drum on a chrome collar, two glowing
    rings round it, chrome bolts on its face, a chrome bearing its gun's hub turns in; decals on the drum. The gun itself
    spins (cluster_parts). The small one: a chrome collar on the body's front round its gun's hub, a glowing ring on it."""
    if not LARGE:
        hub = 0.075 * KG
        # (the rings round the turning hub with their inner walls; without them the game showed through them)
        return [C("Collar", tube((0, HALF + 0.02, 0), hub + 0.03, hub + 0.004, 0.04, axis="Y", segs_scale=0.75), CH, "Fracture_02", 2),
                C("CollarGlow", tube((0, HALF + 0.041, 0), hub + 0.024, hub + 0.012, 0.003, axis="Y", segs_scale=0.75), GLOW, "Fracture_02", 1),
                C("CollarFoot", tube((0, HALF + 0.004, 0), hub + 0.05, hub + 0.004, 0.008, axis="Y", segs_scale=0.75), D, "Fracture_02", 1)], \
            {"emitters": round(G_EMITTERS * KG, 4)}
    cs = []
    R, front = 0.59, 0.25 # (0.62 before later: its collar 0.625 m out, in from the stand's rim)
    hf = HOUSING_FRONT # (on the housing's front: it was on FACE, now inside the taller housing)
    cs.append(C("MotorCollar", tube((0, hf + 0.03, 0), R + 0.035, R - 0.06, 0.06, axis="Y", inner=False, segs_scale=0.75), CH, "Fracture_02", 2))
    cs.append(C("MotorDrum", cyl((0, (hf + front) / 2, 0), R, front - hf, axis="Y", segs_scale=0.75), D, "Fracture_02", 3))
    for k, y in enumerate((hf + 0.075, hf + 0.18)):
        cs.append(C(f"MotorGlow{k}", tube((0, y, 0), R + 0.012, R - 0.01, 0.035, axis="Y", inner=False, segs_scale=0.75), GLOW, "Fracture_02", 2))
    # (the user's screenshots: the face ring flickered with the drum's front, flush with it; its bolts cut into
    # the bearing; the labels on the drum's sides ran under its glowing rings. Now the face 2 mm proud, the bolts clear of
    # the bearing, the labels on the drum's front band)
    cs.append(C("MotorFace", tube((0, front - 0.004, 0), R - 0.01, 0.47, 0.012, axis="Y", inner=False, segs_scale=0.75), CH, "Fracture_02", 1))
    cs.append(C("Bearing", tube((0, front + 0.03, 0), 0.53, 0.455, 0.06, axis="Y", segs_scale=0.75), CH, "Fracture_02", 1)) # (its inner wall:)
    cs.append(C("MotorBolts", joined([cyl((0.555 * math.cos(math.radians(a)), front + 0.004, 0.555 * math.sin(math.radians(a))), 0.025, 0.02,
                                           axis="Y", segs_scale=0.125) for a in range(15, 360, 30)]), CH, "Fracture_02", 1))
    cs += decal_parts(ftturret.housing_decals(decals, R, [
        ("DecalDrumChevronsR", "chevrons", 30, -0.06, (0.0, 1.0, 0.0)), ("DecalDrumChevronsL", "chevrons", 150, -0.06, (0.0, 1.0, 0.0)),
        ("DecalDrumSerial", "label_serial", 0, 0.138), ("DecalDrumHazard", "label_hv_hazard", 180, 0.138),
        ("DecalDrumSlotR", "slot_dark", -40, -0.06), ("DecalDrumSlotL", "slot_dark", -140, -0.06)], part="s2", piece="Fracture_02"))
    return cs, {"emitters": round(G_EMITTERS * KG, 4)}


def cluster_parts():
    """The Laser Gatling's laser gun (tools/gatling/forge_laser_gatling.py, its own units: its hub's back at G_BACK, the axis
    along Y): a dark hub, a chrome collar, a glowing core with a chrome nose, six emitters round it (a dark tube, a chrome
    nozzle and a lens ring with a glowing lens deep in it), three accelerator rings with a glowing line each, a chrome plate
    at the front. Its own part (its origin at its hub's back), still: its glow goes in the block's own models
    and its emitters' oculi are parts of their own (eye_objects)."""
    cs = []
    s = G_STRETCH   # (the small one's: its emitters, core and rings this much longer, their fronts this much further out)
    b = G_BACK_STRETCH   # (the large one's: they start this much further back, toward the motor's bearing)
    cs.append(C("GunHub", cyl((0, (G_BACK + 0.49 - b) / 2, 0), 0.075, 0.49 - b - G_BACK, axis="Y", segs_scale=0.75), D, None, 3))
    cs.append(C("GunCollar", cyl((0, 0.50 - b, 0), 0.068, 0.03, axis="Y", segs_scale=0.75), CH, None, 2))
    cs.append(C("Core", cyl((0, (0.51 - b + 0.712 + s) / 2, 0), 0.0125, 0.202 + s + b, axis="Y", segs_scale=0.25), GLOW, None, 2))
    cs.append(C("CoreNose", cyl((0, 0.72 + s, 0), 0.0145, 0.024, axis="Y", radius2=0.005, segs_scale=0.25), CH, None, 1))
    # (the user: the emitters "look a little plain compared to the other barrels... make the inside of the gatling
    # barrels look a bit more like the oculus barrels, they don't need rotating": each emitter's mouth the turrets' bell, its
    # lit Flower of Life oculus in it, G_EYE_SCALE their size, its pupil at the emitter's front; the oculi: oculus_objects)
    foot = G_FOOT   # (the bell's foot)

    def small(build):   # (half the segments: the bells are small)
        return lambda bm, segs: build(bm, max(12, segs // 2))
    for k, (x, z) in enumerate(G_RIM):
        cs.append(C(f"Emitter{k}", cyl((x, 0.58 + (s - b) / 2, z), 0.0135, 0.16 + s + b, axis="Y", segs_scale=0.25), D, None, 2))
        # (where it leaves the hub's chrome collar, a chrome seat ring round it, 1 mm into the collar's face)
        cs.append(C(f"Seat{k}", tube((x, 0.5185 - b, z), 0.0165, 0.013, 0.009, axis="Y", inner=False, segs_scale=0.25), CH, None, 1))
        cs.append(C(f"Nozzle{k}", cyl((x, 0.6735 + s, z), 0.0135, 0.037, axis="Y", radius2=0.019, segs_scale=0.25), CH, None, 1))
        cs.append(C(f"Neck{k}", tube((x, (0.69 + s + foot + 0.002) / 2, z), 0.0155, 0.008, foot + 0.002 - (0.69 + s), axis="Y", inner=False,
                                     segs_scale=0.25), CH, None, 2))
        bell = Matrix.Translation((x, foot, z)) @ Matrix.Scale(G_EYE_SCALE, 4) @ Matrix.Translation((0, -ftoculus.BELL_FOOT, 0))
        for name, build, material, keep, first in ftoculus.tip_parts():
            if name == "Bell":
                continue   # (its stepped bell: too small to see; the plainer one from the nearest level)
            c = C(f"{name}{k}", small(build), material, None, keep, 0 if name == "BellPlain" else first)
            c.xf = bell
            cs.append(c)
    # (the user's screenshots: "there is a spot at the back where the barrel meets the stand where the two different
    # parts of the model are clipping through each other awkwardly": the rings had no inner walls, so past the rearmost the
    # game showed the hub's collar through them; now they have them, as the turret's. And "cover the front where you can see
    # into it, leave the piece of metal sticking up in the middle": the front plate whole, the nose on a chrome seat)
    rings = G_RINGS
    for k in range(rings):
        y = 0.545 - b + k * (0.106 + s + b) / (rings - 1)   # (the turret's three: 0.545, 0.598, 0.651)
        cs.append(C(f"AccRing{k}", tube((0, y, 0), 0.067, 0.054, 0.02, axis="Y", segs_scale=0.75), D, None, 2))
        cs.append(C(f"AccGlow{k}", tube((0, y, 0), 0.0692, 0.0655, 0.009, axis="Y", inner=False, segs_scale=0.75), GLOW, None, 2))
    cs.append(C("FrontPlate", cyl((0, 0.6905 + s, 0), 0.069, 0.013, axis="Y", segs_scale=0.75), CH, None, 2))
    cs.append(C("NoseSeat", cyl((0, 0.7025 + s, 0), 0.0165, 0.012, axis="Y", radius2=0.015, segs_scale=0.25), CH, None, 1))
    cs.append(C("GunLow", cyl((0, (0.49 - b + G_MUZZLE) / 2, 0), 0.068, G_MUZZLE - 0.49 + b, axis="Y", segs_scale=0.25), D, None, 3, first=3))
    return cs


def rotary_parts(decals):
    """The large Plasma Cannon's barrel: a still motor drum on the housing's front (block units: a chrome collar, two
    glowing rings, a chrome lip; decals), and the barrel cluster, a part of its own (its own units: its origin at its hub's
    back; it holds still, its barrels fired in turn): a dark hub with a chrome rim and a glowing ring round
    its axle, four of the turret's barrels round the chrome axle (each turned to face out, its drum on the hub), two dark
    clamp plates holding them (chrome rims, glowing rings), a chrome nose with a glowing tip. The barrels' oculi are parts of
    their own (eye_objects)."""
    barrel, extra = plasma_parts(decals)
    one = [c for c in barrel if c.name != "DrumCollar"]   # (the hub holds them)
    still = []
    R = 1.0
    # (its still motor drum (FACE to 0.03, r 1.0) is gone: the housing reaches y 0 now, where the spinning part
    # starts)
    if HOUSING_FRONT < FACE + 0.05:
        still.append(C("MotorCollar", tube((0, FACE + 0.03, 0), R + 0.07, R - 0.06, 0.06, axis="Y", inner=False, segs_scale=0.75), CH, "Fracture_02", 2))
        still.append(C("MotorDrum", cyl((0, (FACE + 0.02) / 2, 0), R, 0.02 - FACE, axis="Y", segs_scale=0.75), D, "Fracture_02", 3))
        for k, y in enumerate((-0.22, -0.02)):
            still.append(C(f"MotorGlow{k}", tube((0, y, 0), R + 0.012, R - 0.01, 0.035, axis="Y", inner=False, segs_scale=0.75), GLOW, "Fracture_02", 2))
        still.append(C("MotorLip", tube((0, 0.03, 0), R + 0.01, 0.955, 0.03, axis="Y", inner=False, segs_scale=0.75), CH, "Fracture_02", 1))
    if HOUSING_FRONT < FACE + 0.05:
        still += decal_parts(ftturret.housing_decals(decals, R, [
            ("DecalDrumChevronsR", "chevrons", 30, -0.12, (0.0, 1.0, 0.0)), ("DecalDrumChevronsL", "chevrons", 150, -0.12, (0.0, 1.0, 0.0)),
            ("DecalDrumSerial", "label_serial", 0, -0.12), ("DecalDrumHazard", "label_hv_hazard", 180, -0.12),
            ("DecalDrumSlotR", "slot_dark", -40, -0.12), ("DecalDrumSlotL", "slot_dark", -140, -0.12)], part="s2", piece="Fracture_02"))
    cluster = []
    for i, deg in enumerate(ANGLES):
        a = math.radians(deg)
        m = (Matrix.Translation((RB * math.cos(a), Y_BASE - K_B * HALF, RB * math.sin(a))) @ Matrix.Diagonal((K_BR, K_B, K_BR, 1.0))
             @ Matrix.Rotation(math.radians(90 - deg), 4, "Y"))   # (turned so its top faces out: the top barrel as made)
        for c in one:
            cc = copy.copy(c)
            cc.name, cc.xf = f"{c.name}_{i}", m
            cluster.append(cc)
    # (the user: the barrels "don't fully line up flush at the bottom with the pad": their drums reached past the
    # hub (RB + 0.408 out, the hub 0.94). The hub now holds all of each foot, its face 1 cm into them, its rim 2 mm proud of
    # its face: no faces flush with another's, which flickered)
    HUB_R = round(1.05 * FIT, 4)
    HUB_FRONT = Y_BASE + 0.01
    cluster.append(C("Hub", cyl((0, HUB_FRONT / 2, 0), HUB_R, HUB_FRONT, axis="Y"), D, None, 3))
    cluster.append(C("HubRim", tube((0, HUB_FRONT - 0.018, 0), HUB_R + 0.012, HUB_R - 0.06, 0.04, axis="Y", inner=False), CH, None, 2))
    cluster.append(C("HubGlow", tube((0, HUB_FRONT + 0.003, 0), 0.18, 0.14, 0.006, axis="Y", inner=False, segs_scale=0.5), GLOW, None, 2))
    axle_end = to_cluster(TIP_FOOT - 0.06)
    cluster.append(C("Axle", cyl((0, (Y_BASE + axle_end) / 2, 0), 0.12, axle_end - Y_BASE, axis="Y", segs_scale=0.5), CH, None, 2))
    cluster.append(C("Nose", cyl((0, axle_end + 0.07, 0), 0.12, 0.14, axis="Y", radius2=0.05, segs_scale=0.5), CH, None, 2))
    cluster.append(C("NoseGlow", cyl((0, axle_end + 0.15, 0), 0.05, 0.02, axis="Y", segs_scale=0.5), GLOW, None, 1))
    hole = (0.142 + 0.011 + 0.006) * K_BR + 0.004   # (round each barrel's clamp: plasma_parts' RAIL_AT + RAIL_R + 0.006)
    for k, bu in enumerate((0.56, 0.88)):          # (at its first and last clamps: plasma_parts' CLAMPS)
        y = to_cluster(bu)
        disc = cyl((0, y, 0), PLATE_R, 0.07, axis="Y")
        holes = [cyl((RB * math.cos(math.radians(d)), y, RB * math.sin(math.radians(d))), hole, 0.2, axis="Y", segs_scale=0.5) for d in ANGLES]
        holes.append(cyl((0, y, 0), 0.121, 0.2, axis="Y", segs_scale=0.5))
        cluster.append(C(f"Plate{k}", carved(disc, holes), D, None, 2))
        cluster.append(C(f"PlateLow{k}", disc, D, None, 3, first=3))
        cluster.append(C(f"PlateRim{k}", tube((0, y, 0), PLATE_R + 0.01, PLATE_R - 0.03, 0.076, axis="Y", inner=False), CH, None, 1))
        cluster.append(C(f"PlateGlow{k}", tube((0, y + 0.037, 0), PLATE_R - 0.035, PLATE_R - 0.06, 0.004, axis="Y", inner=False), GLOW, None, 2))
    return still, cluster, extra


# ---------------------------------------------------------------------------------------------------------- realising
def glow_uv(bm):
    """A glowing part's UVs: projected as box_uv, but all within a few texels of (0.43, 0.5): the light-bulb glow's bright
    middle and, in the turrets' painted glows (ftglow), the full-strength band (u 0.30..0.55) wherever along the barrel."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co - Vector((0, 1.0, 0))
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (0.43 + u * 0.02, 0.5 + v * 0.02)


def box_uv(bm, scale=0.5):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (u * scale, v * scale)


def tag(o, group, props=None):
    o["Group"] = group
    o["ColliderMeshGroups"] = group
    o["ConstructionMeshPreset"] = "Default"
    o["ConstructionMeshType"] = "Default"
    o["ConstructionMeshVisibility"] = "AlwaysVisible"
    for k, v in (props or {}).items():
        o[k] = v


BARREL_XF = Matrix.Translation((0, FACE - K * HALF, 0)) @ Matrix.Scale(K, 4)   # (large: barrel units onto the housing's front)


def realise(c, segs, suffix="", group=None, props=None, dent=0.0, bare=False, xf=None):
    """The part as a mesh object; bare: without a part's custom properties; xf: a transform (else the part's own, if any:
    the large guns' barrels')."""
    me = bpy.data.meshes.new(c.name)
    bm = bmesh.new()
    smooth = c.build(bm, segs) or []
    m = xf if xf is not None else getattr(c, "xf", None)
    if m is not None:
        bmesh.ops.transform(bm, matrix=m, verts=bm.verts[:])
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
        if c.material == GLOW:
            glow_uv(bm)
        else:
            box_uv(bm)
    bm.to_mesh(me)
    bm.free()
    if not me.polygons:
        bpy.data.meshes.remove(me)
        return None
    o = bpy.data.objects.new(c.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(c.material + suffix))
    if not bare:
        tag(o, group or c.piece, {**c.props, **(props or {})})
    return o


SPIN_LEVELS = FAR + 1 if GUN == "gatling" or ROTARY else ftflower.LEVELS   # (the spinning part's own levels)


def oculus_objects(level, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, bare=False, eyes=False):
    """The part that spins at one of its own levels, its origin at offset: the oculus (eye_objects), or the gatling's laser
    gun (cluster_parts, KG times, its hub's back there), or the rotary barrels (rotary_parts; eyes: with their oculi, as
    the still copy and the icon show them); the last level of the last two a plain cylinder: its objects, a material each
    (with suffix)."""
    objs = []
    if GUN == "gatling" or ROTARY:
        if GUN == "gatling":
            m = Matrix.Translation(Vector(offset)) @ Matrix.Scale(KG, 4) @ Matrix.Translation((0, -G_BACK, 0))
            outline = C("GunOutline", cyl((0, (G_BACK + G_MUZZLE) / 2, 0), 0.07, G_MUZZLE - G_BACK, axis="Y", segs_scale=0.0, min_segs=6), D, None, 9)
        else:
            m = Matrix.Translation(Vector(offset))
            outline = C("BarrelsOutline", cyl((0, (Y_BASE + TIP_END_B) / 2, 0), 0.8 * PLATE_R, TIP_END_B - Y_BASE, axis="Y", segs_scale=0.0, min_segs=8),
                        D, None, 9)
        parts, segs = ([outline], 8) if level == FAR else ([c for c in CLUSTER if c.first <= level <= c.keep], LEVELS[level])
        for c in parts:
            own = getattr(c, "xf", None)
            o = realise(c, segs, suffix=suffix, group=group or INTACT, props=props, bare=bare, xf=m @ own if own is not None else m)
            if o:
                objs.append(o)
        if GUN == "gatling" and eyes and level < len(G_EYE_LEVELS):   # (each emitter's oculus in its bell: the still copy's,
            # the icon's; the working gun's are parts of their own)
            for x, z in G_RIM:
                objs += eye_objects(G_EYE_LEVELS[level], suffix=suffix, group=group, props=props, bare=bare,
                                    matrix=m @ Matrix.Translation((x, G_EYE_Y, z)) @ Matrix.Scale(G_EYE_SCALE, 4))
        if eyes and ROTARY:
            for p in EYES:
                objs += eye_objects(min(level, ftflower.LEVELS - 1), Vector(offset) + Vector(p), suffix, group, props, bare)
        return objs
    return eye_objects(level, offset, suffix, group, props, bare)


def eye_objects(level, offset=Vector((0, 0, 0)), suffix="", group=None, props=None, bare=False, matrix=None):
    """The oculus at one of its own levels (ftflower's or ftlitflower's, at OCULUS_SCALE_B), its middle at offset (or
    matrix: its own place and size): its objects, a material each (with suffix)."""
    objs = []
    made = ftflower.meshes(level, (0.0, 0.0, 0.0)) if GUN == "ion" else ftglobeflower.meshes(level, (0.0, 0.0, 0.0), GLOW) if GUN == "rail" \
        else ftbowl.meshes(level, (0.0, 0.0, 0.0), GLOW) if GUN == "plasma" else ftlitflower.meshes(level, (0.0, 0.0, 0.0), GLOW)
    # (the plasma guns': the Cruiser's bowl (ftbowl), the user: "give... the fixed plasma cannons the same new
    # oculus that we did for the 10m cruiser turret"; its terraces glowing with the picture, ftbowl.MANDEL)
    for name, material, me in made:
        me.transform(matrix if matrix is not None else Matrix.Translation(Vector(offset)) @ Matrix.Scale(OCULUS_SCALE_B, 4))
        me.materials.append(mat(material + suffix))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
        if not bare:
            tag(o, group or INTACT, props)
    return objs


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"MESH"}, mesh_smooth_type="FACE",
                             use_tspace=True, path_mode="STRIP", use_triangles=True, bake_anim=False, use_custom_props=True,
                             global_scale=0.01)   # Blender writes FBX in centimetres; the SDK reads the raw numbers as metres


def outline(pieces):
    """The farthest level: the body and the barrel as two plain boxes in one material (the broken models' bare)."""
    if LARGE:
        w = 2 * BARREL_R_B * 0.8
        return [C("OutlineBody", cbox((-RIM, -2.5, -RIM), (RIM, HOUSING_FRONT, RIM)), P, "Fracture_01", 9),
                C("OutlineBarrel", cbox((-w / 2, FACE, -w / 2), (w / 2, TIP_END_B, w / 2)), P, "Fracture_03", 9)]
    return [C("OutlineBody", box((0, 0, 0), (2 * HALF, 2 * HALF, 2 * HALF)), P, "Fracture_01", 9),
            C("OutlineBarrel", box((0, (HALF + TIP_END) / 2, 0), (2 * BARREL_R * 0.8, TIP_END - HALF, 2 * BARREL_R * 0.8)), P, "Fracture_03", 9)]


def build_level(kind, level, cs):
    """kind: base (the block whole, without its oculus), fractured, deformed (in its pieces, the oculus a still copy in its
    tip's), oculus (the part that spins alone at one of its own levels), eye (rotary: a barrel's oculus alone); level: one
    of LEVELS, or FAR (the outline)."""
    clear()
    if kind == "oculus":
        return oculus_objects(level, props={"Type": "Subpart"})
    if kind == "eye":
        if GUN == "gatling":   # (an emitter's oculus, its size and its own levels)
            return eye_objects(G_EYE_LEVELS[level], props={"Type": "Subpart"}, matrix=Matrix.Scale(KG * G_EYE_SCALE, 4))
        return eye_objects(level, props={"Type": "Subpart"})
    pieces = kind != "base"
    objs = []
    if level == FAR:
        for c in outline(pieces):
            o = realise(c, 8, group=INTACT, bare=pieces)
            if o:
                objs.append(o)
        return objs
    segs = LEVELS[level]
    for c in cs:
        if c.keep < level or c.first > level:
            continue
        o = realise(c, segs, group=None if pieces else INTACT, dent=0.02 if kind == "deformed" and not getattr(c, "nodent", False) else 0.0)
        if o:
            objs.append(o)
    if pieces:   # (the oculus, still, in the tip's piece: hidden while the spinning one is there)
        objs += oculus_objects(min(level + 1, SPIN_LEVELS - 1), offset=Vector((0, OCULUS_B, 0)), suffix="_Subpart", group="Fracture_03", eyes=True)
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
# ModelLimitsChecker (decompiled): per size (the surface of a cube that size, 6 s^2) a row of triangle limits; a model's row
# is interpolated between the rows round its LOD0's surface; it wants as many LODs as the row has from the last limit its LOD0
# is under; each LOD under its limit (x1.83425 for broken models)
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
        "asset": {"generator": "L.A.S.E.R forge_fixed_gun.py", "version": "2.0"},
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
    """A box: its corners (x, y, z each low/high) and outward triangles."""
    return name, [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], BOX_TRIS


def check_box_tris():
    name, pts, tris = box_shape("t", (-1, -1, -1), (1, 1, 1))
    for k in range(0, len(tris), 3):
        a, b, c = (Vector(pts[i]) for i in tris[k:k + 3])
        if (b - a).cross(c - a).dot((a + b + c) / 3) <= 0:
            raise SystemExit(f"forge: box triangle {tris[k:k + 3]} faces in")


# ----------------------------------------------------------------------------------------------------------- the forge
check_box_tris()
SDK = find_sdk_folder()
if LARGE:
    large_ports = load_ports_large(SDK)
    WELDER = ftwelder.load(SDK, FAR + 1)   # (the stand: the game's welder's body)
    WELDER_PORTS = ftwelder.side_ports()   # (its small side ports, on ours)
else:
    ports, port_outlines = load_ports(SDK)
decals = ftdecal.load(SDK)
cs = body_parts_large(large_ports, decals) if LARGE else body_parts(ports, port_outlines, decals)
if ROTARY:
    barrel, CLUSTER, extra = rotary_parts(decals)
    # (the user: the barrels don't turn any more, "so the lights should be able to be recolored by the light
    # menu": the light menu reaches only the block's own models. So the cluster's glow goes in them, in the tip's piece,
    # undented, where the still cluster is; the part keeps the rest, the oculi their paint)
    lit = [c for c in CLUSTER if c.material == GLOW]
    CLUSTER = [c for c in CLUSTER if c.material != GLOW]
    for c in lit:
        c.piece, c.nodent = "Fracture_03", True
    barrel += lit
else:
    barrel, extra = {"plasma": plasma_parts, "ion": ion_parts, "rail": rail_parts, "gatling": gatling_parts}[GUN](decals)
    if LARGE and GUN != "gatling":
        for c in barrel:
            c.xf = BARREL_XF   # (made in barrel units: K times its size, on the housing's front)
    CLUSTER = cluster_parts() if GUN == "gatling" else []
    if GUN == "gatling": # (still: its glow in the block's own models, which the light menu reaches, in the
        # tip's piece, undented, where the gun is; the part keeps the rest, the oculi their paint)
        at = Matrix.Translation((0, G_AT, 0)) @ Matrix.Scale(KG, 4) @ Matrix.Translation((0, -G_BACK, 0))
        lit = [c for c in CLUSTER if c.material == GLOW]
        CLUSTER = [c for c in CLUSTER if c.material != GLOW]
        for c in lit:
            own = getattr(c, "xf", None)
            c.xf = at @ own if own is not None else at
            c.piece, c.nodent = "Fracture_03", True
        barrel += lit
cs += barrel
names = {"base": f"{STEM}_Base", "fractured": f"{STEM}_Fractured", "deformed": f"{STEM}_Deformed", "oculus": f"{STEM}_Oculus"}
if ROTARY or GUN == "gatling":
    names["eye"] = f"{STEM}_Eye"
parts_by_kind, materials, triangles, plans, unlocked = {}, {}, {}, {}, []
piece_boxes = {}
for kind, base_name in names.items():
    last = (len(G_EYE_LEVELS) - 1 if GUN == "gatling" else ftflower.LEVELS - 1) if kind == "eye" else SPIN_LEVELS - 1 if kind == "oculus" else FAR
    counts = []
    for level in range(last + 1):
        objs = build_level(kind, level, cs)
        counts.append(triangles_of(objs))
        if level == 0:
            lo, hi = bounds_box(objs)
    count, limits, surface = sdk_plan(lo, hi, counts[0], kind in ("fractured", "deformed"))
    chosen = [0]
    if kind in ("oculus", "eye") or counts[0] > limits[0]:
        chosen = list(range(last + 1))   # (all its own levels, its limits unlocked in its meta: the turrets' oculi's way)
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
        objs = build_level(kind, level, cs)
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

# collision of the whole block: the body's box (the cell's own), the barrel's up to just short of where the shots leave; mount
# faces on the body's back, underside, top and sides (as the game's fixed weapons mount by their bodies)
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
        if (f.verts[1].co - f.verts[0].co).cross(f.verts[2].co - f.verts[0].co).dot(f.verts[0].co - centre) < 0:
            b, c = c, b
        tris += [a, b, c]
    out = [tuple(v.co) for v in vs]
    bm.free()
    return out, tris


# (large) the mount faces: the 5 m Rocket Launcher's way (two strips under the housing fore and aft of its port, its back
# round its port, its top and sides fore and aft of the recesses: the Lorentz Cannon's): face, the rectangle on it (x faces
# (y, z), y faces (x, z), z faces (x, y))
# (the housing is tube wide: only its back reaches the block's faces, mounted over all of it, as the ship
# tools' backs)
LARGE_MOUNTS = [("y-", -(TUBE - 0.02), TUBE - 0.02, -(TUBE - 0.02), TUBE - 0.02)]


def large_quad(face, a0, a1, b0, b1):
    """A mount face on one of the large block's faces, facing out."""
    axis, sign = "xyz".index(face[0]), 1 if face[1] == "+" else -1
    at = sign * (2.5 if axis == 1 else BLOCK)
    others = [i for i in range(3) if i != axis]
    pts = []
    for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
        p = [0.0, 0.0, 0.0]
        p[axis], p[others[0]], p[others[1]] = at, a, b
        pts.append(tuple(p))
    tris = [0, 1, 2, 0, 2, 3]
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
    if n[axis] * sign < 0:
        tris = [0, 2, 1, 0, 3, 2]
    return pts, tris


I = 0.02
if LARGE:
    pts, tris = hull([(x, y, z) for x, z in square(RIM) for y in (-2.5, HOUSING_FRONT)])
    shapes = [("Housing", pts, tris)]
    if GUN == "gatling" or ROTARY:   # (the motor drum's box, the spinning part's)
        drum, front = (0.625, 0.25) if GUN == "gatling" else (1.0, Y_BASE)
        shapes += [box_shape("Drum", (-drum, HOUSING_FRONT, -drum), (drum, front, drum)),
                   box_shape("Gun", (-BARREL_R_B, front, -BARREL_R_B), (BARREL_R_B, COLLISION_END_B, BARREL_R_B))]
    else:
        shapes.append(box_shape("Barrel", (-BARREL_R_B, HOUSING_FRONT, -BARREL_R_B), (BARREL_R_B, COLLISION_END_B, BARREL_R_B)))
    for k, mount in enumerate(LARGE_MOUNTS):
        q, t = large_quad(*mount)
        shapes.append(("Mountpoints_Collider" + (f".{k:03d}" if k else ""), q, t))
else:
    shapes = [box_shape("Body", (-HALF, -HALF, -HALF), (HALF, HALF, HALF)),
              box_shape("Barrel", (-BARREL_R, HALF, -BARREL_R), (BARREL_R, COLLISION_END, BARREL_R))]
    h = HALF - I
    for name, quad in {
            "Back": [(-h, -HALF, -h), (h, -HALF, -h), (h, -HALF, h), (-h, -HALF, h)],
            "Bottom": [(-h, -h, -HALF), (h, -h, -HALF), (h, h, -HALF), (-h, h, -HALF)],
            "Top": [(-h, -h, HALF), (h, -h, HALF), (h, h, HALF), (-h, h, HALF)],
            "Right": [(HALF, -h, -h), (HALF, h, -h), (HALF, h, h), (HALF, -h, h)],
            "Left": [(-HALF, -h, -h), (-HALF, h, -h), (-HALF, h, h), (-HALF, -h, h)]}.items():
        shapes.append((f"Mountpoints_Collider_{name}", quad, [0, 2, 1, 0, 3, 2]))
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
ys = sorted({c[1] for c in cells})
want = (-2.5, BLOCK_FRONT) if LARGE else (-HALF, FRONT)
if ys[0] * GRID != want[0] or (ys[-1] + 1) * GRID != want[1]:
    raise SystemExit(f"forge: the block's cells run {ys[0] * GRID} to {(ys[-1] + 1) * GRID} along it, not {want[0]} to {want[1]}")
if MUZZLE_B < COLLISION_END_B + 0.015:
    raise SystemExit(f"forge: the shots must leave ahead of the block's collision (muzzle {MUZZLE_B}, collision to {COLLISION_END_B})")


# ------------------------------------------------------------------------------------------------------------- icons
def render_icon():
    clear()
    for c in cs:
        if c.first == 0:
            realise(c, LEVELS[0], bare=True)
    oculus_objects(0, offset=Vector((0, OCULUS_B, 0)), bare=True, eyes=True)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    length = BLOCK_FRONT + 2.5   # (large: its length)
    cam_data.ortho_scale = 6.2 * length / 5.0 if LARGE else 2.05
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((0, (BLOCK_FRONT - 2.5) / 2 + 0.05, -0.1)) if LARGE else Vector((0, 0.95, 0))
    cam.location = target + (Vector((8.5, 7.0, 5.0)) * (length / 5.0) if LARGE else Vector((3.6, 4.4, 3.0)))   # (from ahead, right and above)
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

layout = {
    "gun": GUN, "stem": STEM, "glow": GLOW, "size": "large" if LARGE else "small", "half": BLOCK if LARGE else HALF,
    "front": BLOCK_FRONT if LARGE else FRONT, "muzzle": MUZZLE_B, "muzzle_at": list(MUZZLE_AT), "oculus": OCULUS_B, "oculus_scale": OCULUS_SCALE_B,
    "tip_end": TIP_END_B, "collision_end": COLLISION_END_B, "barrel_r": BARREL_R_B,
    # (the ports' dummies' places: the small guns the game's Gatling Cannon's; the large ones take the Rocket Launcher's own)
    "ports": None if LARGE else {"back": [0.0, -(HALF - 0.016), 0.0], "bottom": [0.0, 0.0, -(HALF - 0.011)]},
    "large_port_names": ["ConveyorBack"] if LARGE else None, # (the tube-wide housing's: its back's only)
    # (the stand's small side ports, the welder's (night): each one's section (the welder's dummy's name), its
    # face's middle)
    "side_ports": {section: list(at) for section, mats, at in WELDER_PORTS} if LARGE else None,
    "particles": [0.0, -1.4, 0.0] if LARGE else [0.0, 0.0, 0.0], "construction": [0.0, -1.0, 0.0] if LARGE else [0.0, 1.0, 0.0],
    # (rotary and gatling: each barrel's or emitter's oculus, a part of its own on the gun's part: its middle there, in the
    # game's axes)
    "eyes": [[x, z, -y] for x, y, z in EYES], "eye_scale": OCULUS_SCALE_B if ROTARY else KG * G_EYE_SCALE if GUN == "gatling" else None,
    # (rotary and gatling: each barrel's or emitter's mouth, where its shots leave, in turn: they hold still, /28)
    "barrels": BARRELS,
    "intact_group": INTACT, "pieces": PIECES, "critical": CRITICAL, "cells": len(cells),
    "unlocked": unlocked, "parts": parts_by_kind, "materials": materials, "triangles": triangles, "plans": plans, **extra,
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)
print(f"forged {STEM}: {len(cs)} parts, {len(cells)} cells, muzzle {MUZZLE_AT}, oculus {OCULUS_B}, triangles {triangles}, "
      f"unlocked {unlocked}, {extra} -> {OUT}")
