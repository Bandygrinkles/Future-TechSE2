"""The L.A.S.E.R cannons' shots, seen without a script: particle effects the game itself plays.

No scripts: the game plays every shot itself:
- each shot, the weapon's muzzle effect (ProjectileWeaponEffectsDefinition.OnFireParticle, spawned at the shot's origin
  facing along it: its -Z down the barrel; the weapon moves it with the barrel) is the bolt or the beam;
- where a round strikes, its visuals (ProjectileVisualsDefinition.ImpactMaterialEffectList) play a burst in the cannon's
  colour, with the game's own impact sound for what it struck;
- the Plasma Cannon's orb flies: a round like the game's rocket, carrying a looping effect (plasma_effects);
  where it strikes it explodes (make_plasma_cannon.py).
Colours are baked in (no script tints them). The weapon keeps a ring of muzzle effects (MaxMuzzleEffectsAtTheSameTime)
and a new shot ends the oldest at once, so the ring must outlast a shot's particles (slots()).

What the game's particle shaders do (VRage/GameData/Engine/Shaders/Transparent/Particles, read):
- an axis billboard (axis) lies along the effect's CURRENT forward: world-space particles fired earlier swing with the
  barrel as it turns (the first ion beam bent toward the crosshair, the user's screenshots); a streak (streak) lies along
  the particle's own velocity, radius x speed x streak long, ahead of it, 2 x radius wide;
- a colliding particle (collide) is stopped (its speed times bounce) where it touches something it flies into (the
  depth buffer, within 2 m), and dies only on a second touch: a stopped orb stayed on the hull until its life ran out (the
  user: "the projectiles also seem to linger"). Drawn as streaks, a stopped one has no length: it's gone;
- local-space particles (local) move and turn with the effect: a beam of them stays straight down the barrel; an emitter's
  Offset moves its transform, and those by it AGAIN: half of it is written for them;
- a particle's light is its colour x its alpha x its emissivity x the texture, times the scene's exposure (0.166 in a dark
  scene; white is 11.2 after it). Past that it's a flat white shape (the first flashes, the user: "a little flat
  and 2 dimensional"). With steady, the exposure is taken out again: its emissivity is what's seen, in any light;
- a particle fades within soft x 0.3 m of what's behind it: near the barrel, keep soft small, or it only shows away from it;
- a new particle is drawn once where it's born before it moves: a bolt is dark until its second frame (departs());
- with a size, a particle is flung the way it lies from the emitter's middle (an ellipsoid flattened flings it out flat);
  without a cone they all lie dead ahead (cone 360: all round); without a size, local ones fly at a random part of their speed
  (shell 0: all of it);
- an additive particle's light is also times its OIT weight: oit x (1 / (1 + its distance / 200 m)) ^ 8, at least 0.01 x oit;
- light may be negative (the curves and the transparency buffer are signed; what's summed for a pixel is cut off at 0, so it
  only takes away from other particles', never from what's behind): two alike, one negative, cancel exactly, whatever the
  view. The beams end so at what they strike, though a script-free effect can't know how far off that is. But
  negative light left over (more than what it cancels) takes the light of the game's smoke, dust and fire under it: a dark
  ray through them (the user's screenshot). So a beam is cut only by its exact twin (the same texture, size,
  curves, light), and only what is the same all along it and there all at once can be (nothing flying, random or turning);
- a texture of one effect's own (its numbers in it) is registered by its maker (custom()), and written as the others are;
- an Offset is kept in 8 bits a part of its biggest one, never quite 0 (a 255th of the biggest), and twice so for local ones:
  the ripples of v9, born 13 m behind the muzzle, ran 5 cm aside and up (the user's screenshots): kept();
- an atlas's frame comes from the particle's age, and a random start unless together; with a flow map (FLOWS) each frame
  fades into the next along it;
- a looping effect's emitters start over each loop: a burst goes off again, at its emitter's start time, at most a frame late;
  particles by the second (pps) are counted from the effect's start, the first a whole period after it; as what it's on goes,
  it stops emitting and its light goes out, but its particles live out their lives;
- colours are sRGB (decoded on the GPU), emissivity isn't.

Emitters, each a dict:
    texture: plasma (the mod's own ball of boiling plasma, make_plasma.py's: PLASMA_REACH smaller than the particle), wisp (its
             puff tearing into wisps, WISPS frames, another from that frame on), beam (a beam texture of the mod's own), beam_fade (the same fading out along its far end), line, body and haze (even
             from end to end, so their near end shows as the rest: a bright middle in a glow; flat across; soft), haze_start (what's taken from haze's near end), haze_in (haze fading in over its first rows, blank at both ends), haze_long (haze, as many rows: its twins'), those of
             RIPPLES (the ion beam's ripples: how much is taken from body, line and haze), photon (an atlas of the mod's own: a
             glowing photon in PHOTON_FRAMES, flickering at fps frames a second), helix (two strands of energy twisting round a
             photon, HELIX_FRAMES a turn), cut (even from end to end, flat across but for its soft edge: what takes a photon
             away beyond what it strikes), dot (the game's soft
             dot: a flat disc in a glow), soft (a glow with no flat middle), energy (its welder's: a glow in filaments, 4
             frames), ring (its explosions' wave), glow and stream (the ion thruster flame's), weld_spark, weld_core (the
             welder's contact sparks');
    axis (see above; 2 x radius long, 2 x radius x thickness wide), streak (see above: its
    multiplier), disc (flat, square to the effect's forward; unseen edge-on), up (a hit effect's: along its +Y, the surface's
    normal, as the game's own, or back along the shot: write_visuals' facing), down (the other way), back (along +Z), local, sharpen (at least about 150 x thickness pixels wide on screen), spin, collide, bounce
    (its speed kept on a touch), steady (see above);
    pps or burst (both: the burst as it starts), start (s on, it begins), life, life_var (s), cone (degrees), inner (degrees: none
    nearer the axis than half of it, the cone then outside it: ParticleEmission.hlsl), speed, speed_var
    (m/s, along -Z), size, shell (its emitter's ellipsoid; a negative size puts each particle on the other side of its middle
    from the way it flies: flying in), offset (where it's born, effect space: +Z is back up the barrel), inherit (the effect's own motion it
    takes), accel (m/s/s along its flight over its life; it stops at 0 and stays put), together (its frames from the first on, not a random one), first, frames (other frames of its atlas than FRAMES says),
    bias (m nearer the eye it's drawn), mono (the texture's red as brightness, the colour from here), camsoft (m: what of it
    is nearer the camera than this goes, faded in over the next metre);
    radius, thickness, color (RGB, decoded on the GPU as sRGB, + alpha), emissivity: over each particle's life [(t, value)], four
    at most, the first at 0, the last at 1; soft, oit. (The builder decodes our own pictures as sRGB too.)
"""
import copy
import math
import random
import struct
from pathlib import Path

from fttools import Fail, meta, read_json
from fteffects import EFFECT_TEMPLATE, EMITTER_TEMPLATE, ION, SOFT_DOT, TEXTURE_TEMPLATE, write_texture
from ftpng import write_png

ION_GLOW = "51655612-e035-47c0-9b8f-555338fcc106"     # the ion thruster flame's glow texture (its ThrusterFlame_A)
ION_STREAM = "8041eb1e-29b3-48e8-9b09-6e4dcff7c6b3"   # its dense stream's (ThrusterFlame_B)
WELD_SPARK = "da93ae7e-90a0-4bc7-9b6e-2b453aa907e8"   # the game's welder's contact sparks' streak texture (its Sparks)
WELD_CORE = "201cbff7-5a8d-42da-9f89-bc954da6e931"    # its core's flash (its CoreSparks)
SOFT = "63eaa9aa-e08f-4a87-a3d2-1cb28f681a2b"         # a soft glow (Thorn_A)
ENERGY = "03f166f6-95b3-4e0d-b7a3-3e00e6898db5"       # the welder's energy (Energy_A, 2 x 2 frames)
RING = "4123cee5-6ae8-4c3a-90c5-1e08f44e36cc"         # the explosions' wave (ExplosionBlast)
SMOKE = "21d1be72-f86b-4de1-a125-9fc1485e411b"        # the game's explosion smoke (its MeteorExplosion_Smoke_A's atlas, 8 x 8, 32 frames)
PLASMA_REACH = 1.32      # the plasma's frames: half of one, in its ball's radius (make_plasma.py)
PLASMA_LOOP = 60         # its frames to a loop
PLASMA_DRIFT = 0.0397    # its flow map's strength
WISPS = 32               # a puff's frames
# an atlas texture's frames: across, down, first, how many
FRAMES = {"energy": (2, 2, 0, 4), "plasma": (8, 8, 0, PLASMA_LOOP), "wisp": (8, 8, 0, WISPS), "smoke": (8, 8, 0, 32)}
FLOWS = {"plasma": PLASMA_DRIFT}   # (the strength of an atlas's flow map, where it has one)
GATLING_VISUALS = "Blocks/GatlingCannon/GatlingCannon/200/ProjectileGatling_ProjectileVisualsDefinition.def"   # (its impacts)
FAR = 3000     # m: how far off an effect is drawn
STOP = 0.001   # a flying particle's speed kept where it strikes something (drawn as a streak: no length left)
FADE_FROM = 0.3   # the fading beam texture: full along this much of its length, then fading out to its far end
CUSTOM = {}       # textures of one effect's own: key -> (file name, picture()) (custom())


PHOTON_FRAMES = (1.0, 0.45, 0.85, 0.30)   # a photon's frames: how bright each (it flashes as it flies)


def half(x: float) -> float:
    """The nearest half float."""
    return struct.unpack("<e", struct.pack("<e", x))[0]


def kept(p, local=False) -> tuple:
    """Where a point (an Offset) comes out: each part in 8 bits of the biggest one, a half float (half of it twice, if local)."""
    k = 0.5 if local else 1.0
    n = half(max(abs(c * k) for c in p))
    if not n:
        return tuple(p)
    return tuple(n * (2 * max(0, min(255, round(255 * (0.5 + 0.5 * c * k / n)))) - 255) / 255 / k for c in p)


def photon_atlas(w=64, h=128):
    """The photon's frames side by side: a bright core in a soft halo, longer than wide, gone well before the frame's edge;
    a glint across the bright ones; dithered (its faintest steps show). Returns (width, height, RGBA)."""
    rng = random.Random(20261122)
    px = []
    for y in range(h):
        v = 2 * (y + 0.5) / h - 1
        for bright in PHOTON_FRAMES:
            for x in range(w):
                u = 2 * (x + 0.5) / w - 1
                c = math.exp(-(u / 0.13) ** 2 - (v / 0.28) ** 2) + 0.14 * math.exp(-(u / 0.3) ** 2 - (v / 0.36) ** 2)
                if bright > 0.6:
                    c += 0.3 * math.exp(-(u / 0.03) ** 2 - (v / 0.4) ** 2) + 0.25 * math.exp(-(v / 0.025) ** 2 - (u / 0.33) ** 2)
                g = max(0, min(255, math.floor(255 * min(1.0, c * bright) + rng.random())))
                g = 0 if c * bright < 0.004 else g
                px.append((g, g, g, 255))
    return w * len(PHOTON_FRAMES), h, px


HELIX_FRAMES = 8   # the photon's twisting strands: frames to a turn


def helix_atlas(w=48, h=256, turns=2.5):
    """Two strands of energy twisting round a photon's line, the nearer one brighter and wider, in a faint glow, gone at both
    ends; a turn over HELIX_FRAMES frames side by side (the user: "a bit more detailed and less 2D"). Returns
    (width, height, rows of 0..1)."""
    rows = []
    for y in range(h):
        v = (y + 0.5) / h
        ends = math.sin(math.pi * v) ** 0.8
        row = []
        for f in range(HELIX_FRAMES):
            for x in range(w):
                u = 2 * (x + 0.5) / w - 1
                a = math.tau * (turns * v - f / HELIX_FRAMES)
                lit = 0.22 * math.exp(-(u / 0.45) ** 2)
                for k in (0.0, math.pi):
                    near = 0.5 + 0.5 * math.cos(a + k)
                    lit += (0.35 + 0.65 * near) * math.exp(-((u - 0.62 * math.sin(a + k)) / (0.09 + 0.06 * near)) ** 2)
                row.append(min(1.0, lit * ends))
        rows.append(row)
    return w * HELIX_FRAMES, h, rows


def cut_profile(s: float) -> float:
    """Across what takes a photon away beyond its hit: all of it but its soft edge."""
    return 1 - smooth(0.75, 1.0, s)


def beam_profile(s: float) -> float:
    """Across a beam (s: 0 its middle, 1 its edge): a bright narrow core in a soft glow (as fteffects' beam_texture)."""
    t = min(1.0, max(0.0, (s - 0.85) / 0.15))
    return min(1.0, math.exp(-(s / 0.13) ** 2) + 0.4 * math.exp(-(s / 0.42) ** 2)) * (1 - t * t * (3 - 2 * t))


def body_profile(s: float) -> float:
    """Across a beam's body: round, as a glowing rod seen from its side, its light (1 - s^2)^1.5 as the game reads it (
    the user: our beams "look 2D", the game's effects "neatly 3D looking with no flat, or sharp edges"; it was flat across with
    steep edges). Particles are flat in this game: a streak turns about its own line to face you, so a round profile reads as
    a rod."""
    return srgb(max(0.0, 1.0 - s * s) ** 1.5)


def haze_profile(s: float) -> float:
    """Across the haze round it: soft, no middle to it."""
    return math.exp(-(s / 0.42) ** 2) * (1 - s ** 4)


def even(profile, w=64, h=16):
    """A beam's texture, the same from end to end: (w, h, rows of 0..1)."""
    row = [profile(abs(2 * (x + 0.5) / w - 1)) for x in range(w)]
    return w, h, [row] * h


def graded(profile, gain, w=64, h=64):
    """A beam's texture brightening and dimming along it: gain(v), v 0 at its near end (the particle's) and 1 at its far one."""
    row = [profile(abs(2 * (x + 0.5) / w - 1)) for x in range(w)]
    return w, h, [[a * gain((y + 0.5) / h) for a in row] for y in range(h)]


def lin(v: float) -> float:
    """The light the game makes of our textures' values (it decodes them as sRGB: 0.5 gives 0.214)."""
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def srgb(x: float) -> float:
    x = max(0.0, x)
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def lit(profile, gain, w=64, h=64, blank=()):
    """As graded, but gain(v) takes the light the game makes of it (so two that dim and brighten together add up to an even
    one's: graded ones dimmed to 43% where they met); those rows blank (the game's textures wrap: a row that isn't
    blank at one end shows at the other). Where gain is 1 its rows are even()'s to the bit."""
    light = [lin(round(255 * profile(abs(2 * (x + 0.5) / w - 1))) / 255) for x in range(w)]
    return w, h, [[0.0] * w if y in blank else [srgb(a * gain((y + 0.5) / h)) for a in light] for y in range(h)]


def custom(key: str, name: str, picture) -> str:
    """A texture of one effect's own, written with the others (picture: () -> (w, h, rows)). Returns its key."""
    CUSTOM[key] = (name, picture)
    return key


# ---- the ion beam's ripples: waves running along it, WAVES frames a wave, a wave a pulse (so each pulse's picks up where the last
# one's is), in three stages, each longer and coarser (each drawn from the muzzle: no Offset to go astray, blank where it
# isn't its turn)
WAVES = 8
# (how far it's drawn, m; between where it comes in, and goes; its wave's length)
STAGES = {"near": (12.0, (-2, -1), (9, 12), 0.8), "mid": (40.0, (9, 12), (30, 40), 1.6), "far": (160.0, (30, 40), (110, 160), 5.0),
          "rail": (4.0, (-2, -1), (2.4, 3.6), 0.6)}   # (the railgun's, on its lingering first RAIL_NEAR m: rail_effects)
RAIL_WAVE_S = 0.075   # s: a wave of the railgun's ripples (8 m/s along it)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def waves_atlas(stage, taken, w=64, h=1024, seed=9):
    """A stage's frames side by side: taken(u, s, f, phases) of the light at u (-1 to 1) across the beam, s waves along it, f
    of a wave later. Returns (width, height, rows of 0..1)."""
    reach, (in0, in1), (out0, out1), wave = STAGES[stage]
    rng = random.Random(seed)
    phases = [rng.uniform(0, math.tau) for _ in range(6)]
    rows = []
    for y in range(h):
        z = (y + 0.5) / h * reach
        here = smooth(in0, in1, z) * (1 - smooth(out0, out1, z))
        # (faded in light, as the game decodes our textures: faded in values, two stages handing over took only 43% of the
        # body between them, a bright blob 7-10 m out)
        rows.append([srgb(here * lin(taken(2 * (x + 0.5) / w - 1, z / wave, f / WAVES, phases))) if here else 0.0
                     for f in range(WAVES) for x in range(w)])
    return w * WAVES, h, rows


def strands(u, s, f, ph):
    """What's taken from the beam's body: all but two strands twisting round it, a thinner one the other way, a quick fine one.
    Their swing and spacing vary along it (that much stays put: a frame after the last is the first again). Each part moves
    one of its own waves a pulse (at a pulse every 3 ticks, two a pulse is 2/3 of a wave a frame, which reads as
    running backwards)."""
    swing = 0.48 + 0.15 * math.sin(math.tau * 0.19 * s + ph[3]) + 0.08 * math.sin(math.tau * 0.53 * s + ph[2])
    lag = 0.7 * math.sin(math.tau * 0.31 * s + ph[5]) + 0.45 * math.sin(math.tau * 0.77 * s + ph[4])
    turn = math.tau * (s - f) + ph[0] + lag
    lit = 0.0
    for k in (0, math.pi):   # (nearer the eye: wider, brighter; bright knots running along it)
        near = 0.5 + 0.5 * math.cos(turn + k)
        at = swing * math.sin(turn + k) + 0.05 * math.sin(math.tau * (3 * s - f) + ph[1] + k)
        knot = 0.85 + 0.25 * math.cos(math.tau * (2.3 * s - f) + ph[1] + 2 * k + lag)
        lit += (0.5 + 0.5 * near) * knot * math.exp(-((u - at) / (0.10 + 0.07 * near)) ** 2)
    lit += 0.65 * math.exp(-((u + (0.25 + 0.4 * swing) * math.sin(math.tau * (1.6 * s - f) + ph[2] - lag)) / 0.065) ** 2)
    lit += 0.45 * math.exp(-((u - 0.22 * math.sin(math.tau * (4.3 * s - f) + ph[3] + 2 * lag)) / 0.045) ** 2)
    return body_profile(abs(u)) * (1 - min(1.0, lit * (0.78 + 0.22 * math.cos(math.tau * (0.5 * s - f) + ph[4]))))


def beads(u, s, f, ph):
    """What's taken from its line: all between bright beads running along it."""
    return beam_profile(abs(u)) * (1 - (0.5 + 0.5 * math.cos(math.tau * (1.25 * s - f) + ph[0])) ** 2)


def puffs(u, s, f, ph):
    """What's taken from its haze: it comes in puffs, running along it too."""
    return haze_profile(abs(u)) * (0.5 - 0.5 * math.cos(math.tau * (0.6 * s - f) + ph[0]))


# (what's taken from what, by stage: its texture's key, its name, its picture)
RIPPLES = {f"{kind}_{stage}": ("Laser" + kind.title() + stage.title(), lambda stage=stage, taken=taken, w=w: waves_atlas(stage, taken, w))
           for kind, taken, w, stages in (("strands", strands, 64, ("near", "mid", "far", "rail")), ("beads", beads, 32, ("near", "mid", "rail")),
                                          ("puffs", puffs, 32, ("near", "mid", "rail")))
           for stage in stages}


def haze_start(w=64, h=64):
    """What's taken from the haze's start, all of it at the muzzle: (w, h, rows of 0..1)."""
    return w, h, [[haze_profile(abs(2 * (x + 0.5) / w - 1)) * (1 - ((y + 0.5) / h) ** 2 * (3 - 2 * (y + 0.5) / h)) for x in range(w)] for y in range(h)]


def haze_in(w=64, h=2048, ramp=3):
    """A haze that fades in over its first ramp rows and is blank in its first and last (the game's textures wrap: a row that
    isn't blank at one end shows at the other): the Plasma Railgun's, along all its reach (a row 0.73 m)."""
    def smooth01(x):
        x = min(1.0, max(0.0, x))
        return x * x * (3 - 2 * x)
    across = [haze_profile(abs(2 * (x + 0.5) / w - 1)) for x in range(w)]
    return w, h, [[a * smooth01(y / ramp) * smooth01((h - 1 - y) / 2) for a in across] for y in range(h)]


def ball(w=64, h=64):
    """A round glow with a body to it, as a ball of glowing gas looks: its light (1 - r^2)^1.2, brightest through its middle."""
    return w, h, [[srgb(max(0.0, 1 - (2 * (x + 0.5) / w - 1) ** 2 - (2 * (y + 0.5) / h - 1) ** 2) ** 1.2) for x in range(w)] for y in range(h)]


def lens(w=64, h=64):
    """Light filling a round opening out to its rim: (1 - r^2)^0.6, nearly even across, soft only at its edge."""
    return w, h, [[srgb(max(0.0, 1 - (2 * (x + 0.5) / w - 1) ** 2 - (2 * (y + 0.5) / h - 1) ** 2) ** 0.6) for x in range(w)] for y in range(h)]


SHEATH_FRAMES = 4


def sheath(w=64, h=128, seed=5):
    """Energy crackling round a beam where it leaves the bore (for fixed quads along it), SHEATH_FRAMES frames side by side, a
    pulse showing one at random: a soft glow across with bright threads along it, wavering, brightest at the mouth, fading out
    ahead. A fixed quad's last row is at its back (the shader: v = (offset.y + 1) / 2, its Y turned to +Z, back, by
    RotationAngle X 90), so the mouth is at the bottom; first and last rows blank (the game's textures wrap)."""
    rng = random.Random(seed)
    rows = [[0.0] * (w * SHEATH_FRAMES) for _ in range(h)]
    for f in range(SHEATH_FRAMES):
        threads = [(rng.uniform(-0.5, 0.5), rng.uniform(0.04, 0.08), rng.uniform(0.55, 1.0), rng.uniform(0, math.tau),
                    rng.uniform(1.0, 2.6), rng.uniform(0.45, 0.9)) for _ in range(4)]
        for y in range(h):
            a = 1 - (y + 0.5) / h    # (0 at the mouth, 1 at its front)
            start = smooth(0.0, 0.06, a) * (1 - smooth(0.9, 1.0, a))
            for x in range(w):
                u = 2 * (x + 0.5) / w - 1
                lit = 0.3 * haze_profile(abs(u)) * (1 - a * a) ** 2
                for at, width, light, ph, waves, reach in threads:
                    centre = at * (1 - 0.3 * a) + 0.1 * math.sin(math.tau * waves * a + ph)
                    lit += light * math.exp(-((u - centre) / width) ** 2) * (1 - smooth(0.4 * reach, reach, a))
                rows[y][f * w + x] = srgb(min(1.0, lit * start * (1 - abs(u) ** 6)))
    return w * SHEATH_FRAMES, h, rows


FRAMES.update({key: (WAVES, 1, 0, WAVES) for key in RIPPLES})
FRAMES["helix"] = (HELIX_FRAMES, 1, 0, HELIX_FRAMES)
FRAMES["crackle"] = (SHEATH_FRAMES, 1, 0, SHEATH_FRAMES)


def write_grey(vanilla: Path, assets: Path, put_def, idf, name: str, picture) -> str:
    """A grey particle texture of the mod's own (picture: (w, h, rows of 0..1)), as the game's soft dot's settings have it:
    <name>.png and <name>.comptex. Returns its id."""
    doc = read_json(vanilla.joinpath(*TEXTURE_TEMPLATE))
    sources = doc["$Value"]["PresetModel"]["TextureSourceModels"]
    if not sources or not str(sources[0].get("Texture", "")).startswith("{G}"):
        raise Fail("the game's soft dot texture isn't as it was (its comptex)")
    w, h, rows = picture
    values = [[max(0, min(255, round(255 * v))) for v in row] for row in rows]
    write_png(assets / f"{name}.png", w, h, [(g, g, g, 255) for row in values for g in row])
    meta(assets / f"{name}.png", idf("Image"))
    sources[0]["Texture"] = "{G}" + idf("Image")
    put_def(f"{name}.comptex", doc, idf("Texture"))
    return idf("Texture")


def write_photon(vanilla: Path, assets: Path, put_def, idf) -> str:
    """The photon atlas as a particle texture, as the game's soft dot's settings have it: LaserPhoton.png and .comptex."""
    doc = read_json(vanilla.joinpath(*TEXTURE_TEMPLATE))
    sources = doc["$Value"]["PresetModel"]["TextureSourceModels"]
    if not sources or not str(sources[0].get("Texture", "")).startswith("{G}"):
        raise Fail("the game's soft dot texture isn't as it was (its comptex)")
    write_png(assets / "LaserPhoton.png", *photon_atlas())
    meta(assets / "LaserPhoton.png", idf("Image"))
    sources[0]["Texture"] = "{G}" + idf("Image")
    put_def("LaserPhoton.comptex", doc, idf("Texture"))
    return idf("Texture")


def write_plasma(vanilla: Path, assets: Path, put_def, idf, pictures: Path) -> dict:
    """The orb's plasma (make_plasma.py's pictures) as particle textures, as the game's soft dot's settings have it, and its flow
    map, as its fire's. Returns {picture: id}."""
    ids = {}
    flow = TEXTURE_TEMPLATE[:-2] + ("Color", "Fire_A_FlowMap.comptex")
    for name, template in (("LaserPlasma", TEXTURE_TEMPLATE), ("LaserPlasmaFlow", flow), ("LaserWisps", TEXTURE_TEMPLATE)):
        if pictures is None or not (pictures / f"{name}.png").exists():
            raise Fail("paint the plasma first: blender --background --factory-startup --python tools/make_plasma.py -- assets/effects/LaserPlasma.png")
        doc = read_json(vanilla.joinpath(*template))
        own = {m["Texture"] for m in doc["$Value"]["PresetModel"]["TextureSourceModels"] if m.get("Texture")}
        if len(own) != 1:
            raise Fail("a particle texture of the game's isn't as it was (" + "/".join(template) + ")")
        (assets / f"{name}.png").write_bytes((pictures / f"{name}.png").read_bytes())
        meta(assets / f"{name}.png", idf(name + ":Image"))
        for m in doc["$Value"]["PresetModel"]["TextureSourceModels"]:
            if m.get("Texture"):
                m["Texture"] = "{G}" + idf(name + ":Image")
        put_def(f"{name}.comptex", doc, idf(name + ":Texture"))
        ids[name] = idf(name + ":Texture")
    return ids


EVERY_TICK_RPM = 1e9   # rounds a minute for a shot every tick: its cooldown (TimeSpan.FromSeconds(60f / rpm)) under 100 ns, so zero


def shot_ticks(rpm: float) -> int:
    """The game's 60 Hz ticks between a weapon's shots: its cooldown (60/rpm s) counted down a tick at a time, the
    shot on the tick after it runs out (ProjectileWeaponBaseComponent.ShootJob): 800 a minute is a shot every 6 ticks. A
    cooldown under a TimeSpan tick (100 ns) is zero: a shot every tick."""
    return 1 if 60 / rpm < 1e-7 else math.ceil(3600 / rpm - 1e-6) + 1


def rpm_for(ticks: int) -> float:
    """Rounds a minute for a shot every this many ticks (the middle of the range that gives it)."""
    return EVERY_TICK_RPM if ticks == 1 else round(3600 / (ticks - 1.5), 1)


def slots(shots_per_second: float, life_s: float) -> int:
    """How many muzzle effects the weapon must keep at once so none ends before its particles' life does."""
    return max(5, math.ceil(shots_per_second * life_s * 1.25) + 2)


def fade_along(v: float) -> float:
    def smooth(a, b, x):
        t = min(1.0, max(0.0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)
    return 1 - smooth(FADE_FROM, 1.0, v)


def plasma_ids(idf) -> dict:
    """The ids write_plasma gives the plasma's textures for an effect writer's idf (to use another's: write_effects' plasma)."""
    return {name: idf(f"plasma:{name}:Texture") for name in ("LaserPlasma", "LaserPlasmaFlow", "LaserWisps")}


def _f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def emitter_life(run: float, start: float) -> float:
    """An emitter's time from its start to its effect's end. The game adds the two in single precision and refuses the whole
    mod (no world opens) if that passes the effect's length: 0.08 + 1.07 came to 1.1500001 in a 1.15 s effect."""
    life = run - start
    while _f32(_f32(start) + _f32(life)) > _f32(run):
        life = round(life - 1e-6, 6)
    if life <= 0:
        raise Fail(f"an emitter starting at {start} s doesn't fit in its {run} s effect")
    return life


def write_effects(vanilla: Path, assets: Path, put_def, idf, effects: dict, pictures: Path = None, plasma: dict = None) -> dict:
    """Particle effects {name: dict(emitters={name: emitter}, once=seconds (played once, then left to fade) or None
    (looping, loop seconds a time), far=m, light=dict(range, intensity, color, life, pulse (times a second, how much; the same
    of a quicker one)) or None)}, each effect and emitter <name>[_<emitter>].def, their ids idf(...). plasma: the plasma's
    textures another's writer wrote (plasma_ids), used instead of copies of them. Returns {name: id}."""
    used = {e["texture"] for spec in effects.values() for e in spec["emitters"].values()}
    textures = {"dot": SOFT_DOT, "glow": ION_GLOW, "stream": ION_STREAM, "weld_spark": WELD_SPARK, "weld_core": WELD_CORE,
                "soft": SOFT, "energy": ENERGY, "ring": RING, "smoke": SMOKE}
    flows = {}
    if used & {"plasma", "wisp"}:
        painted = plasma or write_plasma(vanilla, assets, put_def, lambda key: idf("plasma:" + key), pictures)
        textures.update(plasma=painted["LaserPlasma"], wisp=painted["LaserWisps"])
        flows["plasma"] = painted["LaserPlasmaFlow"]
    if "beam" in used:
        textures["beam"] = write_texture(vanilla, assets, put_def, set(), lambda key: idf("beam:" + key), "LaserBeam")
    if "beam_fade" in used:
        textures["beam_fade"] = write_texture(vanilla, assets, put_def, set(), lambda key: idf("beamfade:" + key), "LaserBeamFade",
                                              along=fade_along)
    for key, name, picture in (("line", "LaserLine", lambda: even(beam_profile)), ("body", "LaserBody", lambda: even(body_profile)),
                               ("haze", "LaserHaze", lambda: even(haze_profile)), ("haze_start", "LaserHazeStart", haze_start),
                               ("haze_in", "LaserHazeIn", haze_in), ("haze_long", "LaserHazeLong", lambda: even(haze_profile, h=2048)),
                               ("line_long", "LaserLineLong", lambda: even(beam_profile, h=2048)),
                               ("body_long", "LaserBodyLong", lambda: even(body_profile, h=2048)),
                               ("cut", "LaserCut", lambda: even(cut_profile)), ("helix", "LaserHelix", helix_atlas),
                               *((key, *v) for key, v in RIPPLES.items()), *((key, *v) for key, v in CUSTOM.items())):
        if key in used:
            textures[key] = write_grey(vanilla, assets, put_def, lambda k, key=key: idf(f"{key}:{k}"), name, picture())
    if "photon" in used:
        textures["photon"] = write_photon(vanilla, assets, put_def, lambda key: idf("photon:" + key))
    template = read_json(vanilla.joinpath(*EMITTER_TEMPLATE))
    tv = template["$Value"]
    want = {"AccelerationFactor", "ParticlesPerSecond", "ParticleLifeSpan", "EmitterSize", "EmitterShellThickness", "ConeAngle",
            "ConeInnerAngle", "LinearVelocity", "LinearVelocityVariance", "Color", "ScatteringIntensity", "Emissivity",
            "ParticleSize", "ParticleThickness", "Offset"}
    flags = {"EnableAxisOrientedBillboard", "EnableLocalSpaceSimulation", "EnableCollisions", "EnhanceVisibility",
             "EnableLighting", "EnableRandomRotation", "EnableStreaks", "EnableLocalRotation", "EnableAlphaAnisotropy",
             "EnableExposureCompensation"}
    if not want <= set(tv["TimeLines"]) or not flags <= set(tv["EmitterFlags"]) or "CollisionCountToKill" not in tv["SimulationParameters"]:
        raise Fail("the game's particle emitters aren't as they were (" + "/".join(EMITTER_TEMPLATE) + ")")
    effect_template = read_json(vanilla.joinpath(*EFFECT_TEMPLATE))
    if set(effect_template["$Value"]["ParticleEmitters"][0]["Value"]["Parameters"]) != {
            "GlobalScaleFactor", "EmitterLifeTime", "EmitterStartTime", "GravityMultiplier", "WindMultiplier"}:
        raise Fail("the game's particle effects aren't as they were (" + "/".join(EFFECT_TEMPLATE) + ")")

    def v4(*c):
        return dict(zip("XYZW", c))

    def emitter(effect, name, e):
        doc = copy.deepcopy(template)
        v = doc["$Value"]
        p = f"{effect}:{name}"
        v["Guid"] = idf(p)
        tl = v["TimeLines"]
        n = 0

        def frame(at, value):
            nonlocal n
            n += 1
            return {"Key": idf(f"{p}:key:{n}"), "Value": {"Value": value, "Key": at}}

        def one(t, value):   # the same all the emitter's life
            tl[t] = {"KeyFrames": {"_data": [frame(0, value)]}}

        def life(t, points):   # over each particle's life
            tl[t] = {"KeyFrames": {"_data": [frame(0, {"KeyFrames": {"_data": [frame(at, value) for at, value in points]}})]}}
        one("ParticlesPerSecond", e.get("pps", 0))
        one("ParticleLifeSpan", e["life"])
        one("EmitterSize", v4(*e.get("size", (0, 0, 0))))
        one("EmitterShellThickness", e.get("shell", 1))
        one("ConeAngle", e.get("cone", 0))
        one("ConeInnerAngle", e.get("inner", 0))
        one("LinearVelocity", e.get("speed", 0))
        one("LinearVelocityVariance", e.get("speed_var", 0))
        one("Offset", v4(*((0.5 if e.get("local") else 1) * c for c in e.get("offset", (0, 0, 0)))))   # (local ones move by it twice)
        life("AccelerationFactor", e.get("accel", [(0, 0), (1, 0)]))
        # (smoke: drawn over what's behind it and lit by the sun, as the game's own explosion smoke, not glowing; its emissivity 0)
        life("ScatteringIntensity", [(0, 1), (0.66, 1), (1, 0)] if e.get("smoke") else [(0, 0), (1, 0)])
        life("Color", [(at, v4(*c)) for at, c in e["color"]])
        life("Emissivity", e["emissivity"])
        life("ParticleSize", e["radius"])
        life("ParticleThickness", e.get("thickness", [(0, 1), (1, 1)]))
        on = {"EnableLighting"}
        for key, flag in (("axis", "EnableAxisOrientedBillboard"), ("local", "EnableLocalSpaceSimulation"), ("sharpen", "EnhanceVisibility"),
                          ("spin", "EnableRandomRotation"), ("streak", "EnableStreaks"), ("collide", "EnableCollisions"),
                          ("disc", "EnableLocalRotation"), ("disc", "EnableAlphaAnisotropy"), ("steady", "EnableExposureCompensation")):
            if e.get(key):
                on.add(flag)
        v["EmitterFlags"] = {k: k in on for k in v["EmitterFlags"]}
        v["EmissionParameters"].update({"ParticleBurst": e.get("burst", 0), "ParticleLifeSpanVariance": e.get("life_var", 0),
                                        "Direction": v4(*e["dir"]) if e.get("dir") else v4(0, 1, 0) if e.get("up") else v4(0, -1, 0)
                                        if e.get("down") else v4(0, 0, 1) if e.get("back") else v4(0, 0, -1),
                                        "AngularVelocity": 0, "AngularVelocityVariance": 0,
                                        "RotationAngle": v4(*e["disc_angle"]) if e.get("disc_angle") else v4(90, 0, 0)
                                        if e.get("up") and e.get("disc") else v4(0, 0, 0),
                                        "RotationAngleVariance": v4(0, 0, 0)})
        v["EmissionParameters"].pop("IsParameterDriven", None)
        v["SimulationParameters"].update({"Bounciness": e.get("bounce", 0), "AngularVelocityCollisionMultiplier": 0,
                                          "CollisionCountToKill": 1 if e.get("collide") else 0,
                                          "EmitterMotionInheritance": e.get("inherit", 1 if e.get("local") else 0)})
        v["RenderingParameters"].update({"AmbientMultiplier": 1 if e.get("smoke") else 10, "HueColorVariance": 0, "SaturationColorVariance": 0,
                                         "ValueColorVariance": 0, "SoftParticleDistanceScale": e.get("soft", 0.5),
                                         "ShadowParticleAlphaMultiplier": 0, "StreakMultiplier": e.get("streak", 0),
                                         "OITWeightFactor": e.get("oit", 1), "CameraSoftRadius": e.get("camsoft", 0), "CameraBias": e.get("bias", 0),
                                         "ParticleSizeVariance": 0, "DistanceScalingFactor": 0, "MaxDistanceScale": 1})
        anim = v["AnimationParameters"]
        for k in ("FlowMapTexture", "FlowMapStrength"):
            anim.pop(k, None)
        across, down, first, frames = FRAMES.get(e["texture"], (len(PHOTON_FRAMES), 1, 0, len(PHOTON_FRAMES)) if e["texture"] == "photon" else (1, 1, 0, 1))
        first, frames = e.get("first", first), e.get("frames", frames)
        if e["texture"] in FLOWS:
            anim.update({"FlowMapTexture": "{G}" + flows[e["texture"]], "FlowMapStrength": FLOWS[e["texture"]]})
        anim.update({"NumFramesInAtlas": {"X": across, "Y": down}, "FirstFrameIndex": first, "NumFramesInAnimation": frames,
                     "AnimationFramerate": e.get("fps", 1),
                     "AnimationStartTimeVariance": frames / e.get("fps", 1) if frames > 1 and not e.get("together") else 0,
                     "AtlasTexture": "{G}" + textures[e["texture"]],
                     "TextureIsMonochromatic": e.get("mono", True), "TextureIsAdditive": not e.get("smoke")})
        put_def(f"{effect}_{name}.def", doc, v["Guid"])
        return v["Guid"]

    def light(effect, spec):
        doc = read_json(vanilla.joinpath(*ION) / "ParticleLightDefinition.def")
        lv = doc["$Value"]
        lv["Guid"] = idf(f"{effect}:Light")
        tl = lv["TimeLines"]
        if not {"Position", "Color", "Range", "Intensity"} <= set(tl):
            raise Fail("the game's ion thruster light isn't as it was (" + "/".join(ION) + "/ParticleLightDefinition.def)")

        def frames(name, value):
            return {"KeyFrames": {"_data": [{"Key": idf(f"{effect}:light:{name}"), "Value": {"Value": value, "Key": 0}}]}}
        tl["Position"] = frames("position", v4(0, 0, 0))
        tl["Color"] = frames("color", v4(*spec["color"], 1))
        tl["Range"] = frames("range", spec["range"])
        tl["Intensity"] = frames("intensity", spec["intensity"])
        lv.update({"FlareDefinition": None, "LifeTime": spec["life"]})
        if spec.get("pulse"):
            if not {"EnableFlickering", "Frequency1", "Amplitude1", "Frequency2", "Amplitude2", "PhaseShift"} <= set(lv["FlickeringParams"]):
                raise Fail("the game's particle lights' flicker isn't as it was")
            f1, a1, f2, a2 = spec["pulse"]
            lv["FlickeringParams"].update({"EnableFlickering": True, "Frequency1": f1, "Amplitude1": a1, "Frequency2": f2, "Amplitude2": a2,
                                           "PhaseShift": 0.5})
        put_def(f"{effect}_Light.def", doc, lv["Guid"])
        return lv["Guid"]

    # (what's drawn on from a hit to take a shot away beyond it must be negative light: the laser gatling's twins were drawn
    # positive, so its bolts showed twice as bright past what they struck instead of ending there)
    for name, spec in effects.items():
        for k, e in spec["emitters"].items():
            if k.startswith("Beyond") and any(v > 0 for _, v in e["emissivity"]):
                raise Fail(f"{name}'s {k} takes a shot away beyond its hit, but its light isn't negative")
    ids = {}
    for name, spec in effects.items():
        doc = copy.deepcopy(effect_template)
        v = doc["$Value"]
        run = spec.get("once") or spec.get("loop", 2.0)
        v.update({"Guid": idf(name), "EffectDuration": run, "EffectDurationVariation": 0, "EffectMaxDistance": spec.get("far", FAR),
                  "IsLooping": spec.get("once") is None, "IsParameterDriven": False, "ParticleAudio": None,
                  "ParticleLight": [{"Key": idf(f"{name}:light"), "Value": light(name, spec["light"])}] if spec.get("light") else []})
        v["ParticleEmitters"] = [{"Key": idf(f"{name}:{k}"),
                                  "Value": {"Definition": emitter(name, k, e),
                                            "Parameters": {"GlobalScaleFactor": 1, "EmitterLifeTime": emitter_life(run, e.get("start", 0)), "EmitterStartTime": e.get("start", 0),
                                                           "GravityMultiplier": 0, "WindMultiplier": 0}}}
                                 for k, e in spec["emitters"].items()]
        put_def(f"{name}.def", doc, v["Guid"])
        ids[name] = v["Guid"]
    return ids


# the material groups the gatling round has no impact for (the game's own would play): the group whose impact they take
STAND_INS = {"BackpackMaterialGroup": "GridMaterialGroup", "CrackedSoilMaterialGroup": "SoilMaterialGroup",
             "DesertRockMaterialGroup": "RockMaterialGroup", "FbxRocksMaterialGroup": "RockMaterialGroup",
             "IceMaterialGroup": "SnowIceMaterialGroup", "MeteorMaterialGroup": "RockMaterialGroup",
             "ProjectileMaterialGroup": "GridMaterialGroup", "RagdollMaterialGroup": "CharacterMaterialGroup",
             "VolcanicSandMaterialGroup": "SandMaterialGroup", "EmptyMaterialGroup": "GridMaterialGroup"}


def write_visuals(vanilla: Path, put_def, idf, stem: str, impact: str, facing="HitNormal", scale=0.0, sound=None) -> str:
    """A round's visuals: no tracer (the muzzle's bolt is drawn instead), and at each kind of thing it strikes the game's
    impact sound for it (the gatling round's), or the sound given, with the impact effect given, its +Y along the surface's
    normal or, facing IncidentDirection, back along the shot; at that scale (0: the game's, half). Returns the visuals' id."""
    game = read_json(vanilla / GATLING_VISUALS)
    gv = game["$Value"]
    effects = {}   # (whole definitions, and partial ones: a copy of another with its own sound; their manipulator's id)
    folder = vanilla / "System" / "Configurations" / "Effects" / "AudioVisualEffects"
    for f in sorted(folder.glob("*.def")) + sorted(folder.glob("*.partialdef")) + [vanilla / "Characters" / "System" / "CharacterHit.def"]:
        d = read_json(f)
        v = d["$Value"].get("Manipulator") or d["$Value"]
        effects[v.get("Guid")] = (d, f.suffix)
    sounds = dict(gv["ImpactMaterialEffectList"])
    groups = {}   # (every group of materials the game knows: a round that strikes one without an impact of ours plays the game's)
    for f in sorted((vanilla / "System" / "Configurations" / "Effects" / "MaterialGroups").glob("*.def")):
        groups[f.stem] = read_json(f)["$Value"]["Guid"]
    for name, guid in groups.items():
        if guid not in sounds:
            stand_in = groups.get(STAND_INS.get(name, "GridMaterialGroup"))
            if stand_in not in sounds:
                raise Fail(f"the game's material group {name} has no impact to stand in for its own")
            sounds[guid] = sounds[stand_in]
    table = {}
    for group, av in sounds.items():
        if av not in effects:
            raise Fail(f"the gatling round's impact for material group {group} ({av}) wasn't found")
        doc, suffix = copy.deepcopy(effects[av][0]), effects[av][1]
        v = doc["$Value"].get("Manipulator") or doc["$Value"]
        v.update({"Guid": idf(f"impact:{group}"), "ParticleEffectDefinition": impact, "ProjectileHitOrientation": facing})
        if sound:
            v["AudioEffect"] = sound
        put_def(f"{stem}_Impact_{group[:8]}{suffix}", doc, v["Guid"])
        table[group] = v["Guid"]
    # (its impacts' size from the voxels' cut: these cut none, so on terrain they had no size: unseen, before)
    gv.update({"Guid": idf("visuals"), "TracerEffect": None, "TracerVelocityMultiplier": 1, "ImpactMaterialEffectList": table,
               "CriticalImpactMaterialEffectList": {}, "ImpactScale": scale, "RespectProjectileAreaEffectsRadius": False})
    put_def(f"{stem}_ProjectileVisualsDefinition.def", game, gv["Guid"])
    return gv["Guid"]


def weapon_effects(manip_doc: dict, muzzle: str, shots_per_second: float, life_s: float):
    """The weapon's muzzle effect set to the shot's: at the shot's own origin, facing along it (no turn, no offset, as the
    game's Gatling Turret's), enough of them kept for every shot's particles' life."""
    manip_doc.update({"OnFireParticle": {"ParticleEffect": muzzle}, "BarrelOrientationOffsetEuler": {"X": 0, "Y": 0, "Z": 0},
                      "BarrelOrientationOffset": {"X": 0, "Y": 0, "Z": 0, "W": 1}, "BarrelOffset": {"X": 0, "Y": 0, "Z": 0},
                      "MaxMuzzleEffectsAtTheSameTime": slots(shots_per_second, life_s), "AlwaysSpawnEffectAtDummy": False})


# ---------------------------------------------------------------- the cannons' shots
def departs(flight: float, rgb, alpha=1.0) -> list:
    """A bolt's colour over its flight: nothing in its first frame, when it would hang at the muzzle, then steady."""
    at = round(1 / 60 / flight, 5)
    return [(0, (*rgb, 0)), (at, (*rgb, alpha)), (1, (*rgb, alpha))]


def muzzle_flash(colour, core, r: float, life: float, jets: int, ring, back=0.0) -> dict:
    """A muzzle's flash, r its size (about the barrel's radius), moving with the barrel and built up in depth: a hot soft
    core at the mouth, energy licking round it, jets flung forward and out, each its own way and length, a glow filling the
    space ahead, and a ring square to the barrel opening round it (ring: its size, first and last). back: the shot leaves
    this far ahead of the mouth. Small enough to stay under the crosshair in the turret view."""
    z = back   # (+Z: back toward the barrel)
    pale = tuple(0.65 * a + 0.35 * b for a, b in zip(colour, core))
    fast = 1.7 * r / life   # (the jets' speed: they grow out by about their own length)

    def layer(**k):
        return dict(local=True, steady=True, soft=0.08, **k)

    def spikes(n, cone, width, length, light):
        return layer(texture="soft", burst=n, life=0.75 * life, life_var=0.25 * life, cone=cone, speed=fast, speed_var=0.5 * fast,
                     size=(0.4 * r, 0.4 * r, 0.4 * r), shell=0.3, offset=(0, 0, z + 0.3 * r), streak=length * r / (width * r * fast),
                     radius=[(0, width * r), (1, 0.6 * width * r)], color=[(0, (*pale, 1)), (0.35, (*colour, 1)), (1, (*colour, 0))],
                     emissivity=[(0, light), (1, 0.4 * light)])
    return {
        "FlashCore": layer(texture="soft", burst=1, life=0.8 * life, offset=(0, 0, z - 0.05 * r), radius=[(0, 1.8 * r), (1, 1.1 * r)],
                           color=[(0, (*core, 1)), (0.3, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 22), (1, 12)]),
        "FlashEnergy": layer(texture="energy", spin=True, fps=45, burst=3, life=0.85 * life, life_var=0.15 * life, cone=360,
                             size=(0.25 * r, 0.25 * r, 0.5 * r), shell=1, offset=(0, 0, z - 0.5 * r), radius=[(0, 1.2 * r), (1, 2.4 * r)],
                             color=[(0, (*pale, 1)), (0.35, (*colour, 1)), (1, (*colour, 0))], emissivity=[(0, 8), (1, 6)]),
        "FlashJets": spikes(jets, 70, 0.3, 3.0, 20),
        "FlashFan": spikes(jets, 150, 0.2, 1.7, 14),
        "FlashGlow": layer(texture="soft", burst=5, life=life, life_var=0.2 * life, cone=360, size=(0.4 * r, 0.4 * r, 1.1 * r), shell=1,
                           offset=(0, 0, z - 1.1 * r), radius=[(0, 2.4 * r), (1, 3.6 * r)],
                           color=[(0, (*colour, 0.8)), (0.3, (*colour, 0.6)), (1, (*colour, 0))], emissivity=[(0, 3.0), (1, 1.6)]),
        "FlashRing": layer(texture="ring", disc=True, spin=True, burst=1, life=0.8 * life, offset=(0, 0, z - 0.1 * r), radius=[(0, ring[0]), (1, ring[1])],
                           color=[(0, (*pale, 1)), (0.3, (*colour, 1)), (1, (*colour, 0))], emissivity=[(0, 20), (1, 6)]),
    }


def along_x(emitters: dict) -> dict:
    """The same emitters for an effect whose front is +X, not -Z: the game's rocket launcher's (a hand gun turns its
    shots by its Barrel dummy's turn, so that dummy stays unturned and the flash is drawn along +X instead)."""
    out = {}
    for name, e in emitters.items():
        e = dict(e)
        if "offset" in e:
            x, y, z = e["offset"]
            e["offset"] = (-z, y, x)
        if "size" in e:
            sx, sy, sz = e["size"]
            e["size"] = (sz, sy, sx)
        if not (e.get("up") or e.get("down")):
            e["dir"] = (-1, 0, 0) if e.pop("back", False) else (1, 0, 0)
        if e.get("disc") and not e.get("up"):
            e["disc_angle"] = (0, 90, 0)
        out[name] = e
    return out


def impact_burst(colour, core, r: float, sparks: dict) -> dict:
    """Where a round strikes (its effect's +Y along the surface's normal): a soft hot core, energy licking round it, a ring
    spreading over the surface, a glow dying away, and its sparks."""
    pale = tuple(0.5 * (a + b) for a, b in zip(colour, core))
    return {
        "Flash": dict(texture="soft", steady=True, burst=1, life=0.1, soft=0.15, radius=[(0, 1.6 * r), (1, 1.1 * r)],
                      color=[(0, (*core, 1)), (0.4, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 26), (1, 10)]),
        "Energy": dict(texture="energy", steady=True, spin=True, fps=45, burst=2, life=0.14, life_var=0.04, soft=0.15, radius=[(0, 0.8 * r), (1, 1.7 * r)],
                       color=[(0, (*pale, 1)), (0.4, (*colour, 1)), (1, (*colour, 0))], emissivity=[(0, 8), (1, 4)]),
        "Ring": dict(texture="ring", steady=True, disc=True, up=True, spin=True, burst=1, life=0.18, soft=0.05, radius=[(0, 0.5 * r), (1, 2.6 * r)],
                     color=[(0, (*pale, 1)), (0.3, (*colour, 1)), (1, (*colour, 0))], emissivity=[(0, 14), (1, 4)]),
        "Glow": dict(texture="soft", steady=True, burst=1, life=0.3, soft=0.3, radius=[(0, 2.6 * r), (1, 3.4 * r)],
                     color=[(0, (*colour, 0.7)), (1, (*colour, 0))], emissivity=[(0, 3), (1, 1.5)]),
        "Sparks": sparks,
    }


def all_round(emitters: dict, soft: float = 0.3) -> dict:
    """A flying round's blast drawn the same whichever way it faces (the user: the photon and artillery blasts "a
    little faint on armor as well"; the CIWS spark's fix): the game turns such a blast by a sphere test's separating normal,
    not the round's hit, and on a flat armor face that can point into the block. So nothing is pushed out along its +Y, what
    was thrown up over the surface is thrown all round (half shows either side), and less of it fades near surfaces (soft
    this many times as much). Discs lying on the surface stay as they are. A copy."""
    out = {}
    for name, e in emitters.items():
        e = dict(e)
        if "offset" in e:
            x, _, z = e["offset"]
            e["offset"] = (x, 0.0, z)
        if e.get("up") and not e.get("disc"):
            e["cone"] = 360
        if "soft" in e:
            e["soft"] = round(e["soft"] * soft, 4)
        out[name] = e
    return out


# the Plasma Cannon's orb: its ball's radius (m); its frames a second; how many of them each part of it shows before the next
# part takes over, and over how many it does; how many times a second it throbs
ORB, ORB_FPS, ORB_HELD, ORB_FADE, ORB_BEAT = 0.30, 20, 5, 2, 4


def _wisps(name, life, **k):
    """The plasma's two puffs of wisps (its "wisp" atlas), each over its particle's life; dark in its first frame, which isn't its first."""
    return {name + "AB"[i]: dict(dict(texture="wisp", spin=True, together=True, first=i * WISPS, fps=round((WISPS - 1) / (life[0] + life[1]), 2),
                                      life=life[0], life_var=life[1]), **k) for i in range(2)}


def _plasma_ball(hot, radius: float, with_it) -> dict:
    """A ball of boiling plasma radius m round (the Plasma Cannon's orb's), in hot: short-lived parts, each going on from the
    last one's frames so it flows without a seam, brightest on each beat (ORB_BEAT); its effect loops PLASMA_LOOP / ORB_FPS s.
    with_it: the orb's emitter defaults (local to it)."""
    held, fade = ORB_HELD / ORB_FPS, ORB_FADE / ORB_FPS
    part, beat = held + fade, 1 / ORB_BEAT
    if abs(held - beat) > 1e-9 or not fade < 0.6 * held:
        raise Fail("the plasma's parts don't keep time with its beat (laserfx.py: ORB_HELD, ORB_FPS, ORB_FADE, ORB_BEAT)")
    ball = dict(texture="plasma", fps=ORB_FPS, together=True, burst=1, oit=2, radius=[(0, PLASMA_REACH * radius), (1, PLASMA_REACH * radius)])
    # (how bright through a beat, the same in the part before and the one after: brightest on it, falling to 0.6 of it)
    most, least, low = 8.5, 4.2, 0.6 * held
    then = most + (least - most) * fade / low
    throb = [(0, most), (low / part, least), (held / part, most), (1, then)]
    return {
        **{f"Ball{n:02d}": with_it(**ball, start=round(n * held, 4), life=part, first=n * ORB_HELD, frames=ORB_HELD + ORB_FADE + 1, emissivity=throb,
                                   color=[(0, (*hot, 0)), (fade / part, (*hot, 1)), (held / part, (*hot, 1)), (1, (*hot, 0))])
           for n in range(PLASMA_LOOP // ORB_HELD)},
        # (there as it leaves: the first part's coming in, made up)
        "BallStart": with_it(**ball, life=fade, frames=ORB_FADE + 1, color=[(0, (*hot, 1)), (1, (*hot, 0))], emissivity=[(0, most), (1, then)]),
    }


def plasma_effects(colour, core, scale: float = 1.0) -> dict:
    """The Plasma Cannon's (the user: "slower firing, like an auto cannon at 1 shot per second with small explosions...
    plasma orbs ... a similar pulsating green plasma effect similar to the solar plasma energy fluctuation patterns, I think there
    is a similar effect that plays inside of delfos"):
    PlasmaMuzzle, each shot's flash;
    PlasmaOrb, what the orb carries (looping, its -Z ahead): a ball of boiling plasma in short-lived parts, each going on from
    the last one's frames, so it flows without a seam and is gone soon after it strikes; energy flickering over it, wisps and
    motes streaming off it, a faint tail; it throbs: a glow swelling, a ring of light leaving it (as the waves inside Delfos),
    its light on what it passes;
    PlasmaBlast, its explosion's (its +Y along the surface's normal), drawn the explosion's radius in metres times this big.
    scale (the user: "make the 5m plasma cannon plasma projectiles a bit larger to match the larger oculus"; its
    oculi are 2.4x the turret's): the orb and the muzzle's flash this many times as big (what flies off it as fast in
    proportion, their lights reaching sqrt(scale) as far); the explosion as it is."""
    ORB_ = ORB * scale
    reach_light = math.sqrt(scale)
    pale = tuple(0.65 * p + 0.35 * q for p, q in zip(colour, core))
    hot = tuple(0.5 * p + 0.5 * q for p, q in zip(colour, core))   # (the plasma's: pale only where it's brightest)

    def fading(p, q, t=0.35):
        return [(0, (*p, 1)), (t, (*q, 1)), (1, (*q, 0))]
    wisps = _wisps

    # ---- the orb
    def with_it(**k):
        return dict(dict(local=True, steady=True, soft=0.1), **k)

    def steady_on(life, rgb, **k):   # (one on another, each half gone as the next is half there: it doesn't waver)
        return with_it(burst=1, pps=2 / life, life=life, color=[(0, (*rgb, 0)), (0.5, (*rgb, 1)), (1, (*rgb, 0))], **k)

    def tail(length, radius, light, rgb):
        return steady_on(0.2, rgb, texture="beam_fade", back=True, shell=0, speed=0.05, streak=length / (radius * 0.05),
                         radius=[(0, radius), (1, radius)], emissivity=[(0, light), (1, light)])
    beat = 1 / ORB_BEAT
    orb = {
        **_plasma_ball(hot, ORB_, with_it),
        "Core": steady_on(0.2, core, texture="soft", radius=[(0, 0.75 * ORB_), (1, 0.75 * ORB_)], emissivity=[(0, 4.5), (1, 4.5)]),
        "Halo": steady_on(0.25, colour, texture="soft", radius=[(0, 3.2 * ORB_), (1, 3.2 * ORB_)], emissivity=[(0, 0.9), (1, 0.9)]),
        "Energy": with_it(texture="energy", spin=True, fps=45, pps=24, life=0.13, life_var=0.03, radius=[(0, 0.8 * ORB_), (1, 1.2 * ORB_)],
                          color=[(0, (*pale, 0)), (0.2, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 2.4), (1, 1.4)]),
        "Throb": with_it(texture="soft", pps=ORB_BEAT, life=beat * 1.2, radius=[(0, 1.2 * ORB_), (1, 3.4 * ORB_)],
                         color=[(0, (*pale, 0)), (0.12, (*pale, 1)), (0.5, (*colour, 0.6)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 2)]),
        "Wave": with_it(texture="ring", spin=True, pps=ORB_BEAT, life=beat * 1.4, radius=[(0, 0.9 * ORB_), (1, 3.2 * ORB_)],
                        color=[(0, (*pale, 0)), (0.12, (*pale, 1)), (0.5, (*colour, 0.7)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 2)]),
        **wisps("Wisps", (0.34, 0.06), **with_it(pps=15, back=True, cone=50, size=(0.6 * ORB_,) * 3, shell=0.3, speed=4.5 * scale,
                                                 speed_var=1.8 * scale, radius=[(0, 0.6 * ORB_), (1, 1.6 * ORB_)], emissivity=[(0, 4.5), (1, 2.2)],
                                                 color=[(0, (*hot, 0)), (0.15, (*hot, 1)), (0.5, (*colour, 0.8)), (1, (*colour, 0))])),
        "Motes": with_it(texture="soft", pps=44, life=0.34, life_var=0.1, back=True, cone=18, size=(0.8 * ORB_,) * 3, shell=0.2, speed=7 * scale,
                         speed_var=2.5 * scale, radius=[(0, 0.22 * ORB_), (1, 0.06 * ORB_)], color=[(0, (*core, 0)), (0.15, (*core, 1)), (1, (*colour, 0))],
                         emissivity=[(0, 7), (1, 3)]),
        "Tail": tail(2.6 * scale, 1.0 * ORB_, 0.3, colour),
    }

    # ---- its explosion
    def burst(**k):
        return dict(dict(steady=True, soft=0.1, oit=2), **k)
    blast = {
        "Flash": burst(texture="soft", burst=1, life=0.15, oit=4, offset=(0, 0.15, 0), radius=[(0, 1.0), (1, 0.7)], color=fading(core, colour),
                       emissivity=[(0, 12), (1, 3)]),
        "Core": burst(texture="soft", burst=1, life=0.26, soft=0.05, oit=4, offset=(0, 0.08, 0), radius=[(0, 0.34), (1, 0.15)], color=fading(core, pale, 0.4),
                      emissivity=[(0, 30), (1, 8)]),
        # (the ball bursting, its fire boiling out and up)
        "Ball": burst(texture="plasma", burst=2, life=0.36, life_var=0.04, spin=True, fps=34, soft=0.6, offset=(0, 0.16, 0), radius=[(0, 0.30), (1, 0.95)],
                      color=[(0, (*hot, 1)), (0.35, (*hot, 0.9)), (1, (*colour, 0))], emissivity=[(0, 8), (1, 3.5)]),
        **wisps("Burst", (0.5, 0.12), **burst(burst=7, soft=0.8, offset=(0, 0.18, 0), size=(0.22, 0.22, 0.22), shell=0.7, cone=360, speed=1.5, speed_var=0.7,
                                              radius=[(0, 0.24), (1, 0.78)], emissivity=[(0, 9), (0.4, 5.5), (1, 2.5)],
                                              color=[(0, (*pale, 0)), (0.08, (*pale, 1)), (0.4, (*hot, 0.9)), (1, (*colour, 0))])),
        **wisps("Rise", (0.8, 0.2), **burst(burst=5, soft=0.8, up=True, cone=110, size=(0.25, 0.1, 0.25), shell=0.7, speed=1.0, speed_var=0.5,
                                            radius=[(0, 0.2), (1, 0.75)], emissivity=[(0, 5), (1, 2)],
                                            color=[(0, (*hot, 0)), (0.15, (*hot, 1)), (0.5, (*colour, 0.7)), (1, (*colour, 0))])),
        "Energy": burst(texture="energy", burst=7, life=0.26, life_var=0.07, spin=True, fps=40, offset=(0, 0.16, 0), size=(0.25, 0.25, 0.25), shell=0.6,
                        cone=360, speed=1.2, speed_var=0.6, radius=[(0, 0.18), (1, 0.42)], color=fading(pale, colour), emissivity=[(0, 8), (1, 3)]),
        "Shell": burst(texture="soft", burst=26, life=0.24, life_var=0.05, up=True, cone=200, size=(0.1, 0.1, 0.1), shell=0, speed=5.5, speed_var=1.6,
                       radius=[(0, 0.06), (1, 0.16)], color=fading(pale, colour, 0.2), emissivity=[(0, 4), (1, 0.8)]),
        "Ring": burst(texture="ring", burst=1, life=0.32, soft=0.05, disc=True, up=True, spin=True, offset=(0, 0.06, 0), radius=[(0, 0.15), (1, 1.8)],
                      color=fading(pale, colour, 0.4), emissivity=[(0, 12), (1, 4)]),
        "Shock": burst(texture="ring", burst=1, life=0.22, spin=True, offset=(0, 0.12, 0), radius=[(0, 0.2), (1, 1.4)],
                       color=[(0, (*pale, 0.9)), (0.4, (*colour, 0.8)), (1, (*colour, 0))], emissivity=[(0, 8), (1, 3)]),
        "Glow": burst(texture="soft", burst=1, life=0.5, soft=0.4, oit=3, offset=(0, 0.35, 0), radius=[(0, 1.3), (1, 1.6)], color=fading(colour, colour),
                      emissivity=[(0, 2.2), (1, 0.8)]),
        "HotSpot": burst(texture="soft", burst=1, life=1.25, soft=0.5, offset=(0, 0.04, 0), radius=[(0, 0.24), (1, 0.13)],
                         color=[(0, (*core, 1)), (0.25, (*pale, 1)), (0.6, (*colour, 0.8)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 1.5)]),
        "Sparks": dict(texture="weld_spark", up=True, burst=46, life=0.5, life_var=0.3, cone=170, speed=4.6, speed_var=3.0, streak=9,
                       size=(0.05, 0.05, 0.05), shell=0, radius=[(0, 0.003), (1, 0.002)], thickness=[(0, 0.25), (1, 0.25)],
                       color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3500), (0.7, 3000), (1, 700)], soft=0, oit=1),
        "Embers": burst(texture="soft", burst=20, life=0.9, life_var=0.3, soft=0.02, up=True, cone=175, size=(0.2, 0.06, 0.2), shell=0.8, speed=1.3,
                        speed_var=0.9, radius=[(0, 0.02), (1, 0.007)], color=fading(core, colour, 0.5), emissivity=[(0, 12), (1, 4)]),
    }
    s = scale
    flash = muzzle_flash(colour, core, r=0.15 * s, life=0.13, jets=16, ring=(0.22 * s, 0.32 * s), back=0.03 * s)
    flash.update(wisps("FlashWisps", (0.22, 0.05), **with_it(burst=4, soft=0.08, cone=70, size=(0.05 * s,) * 3, shell=0.5, speed=2.2 * s,
                                                             speed_var=1.2 * s, radius=[(0, 0.10 * s), (1, 0.30 * s)], emissivity=[(0, 8), (1, 3)],
                                                             color=[(0, (*pale, 0)), (0.1, (*pale, 1)), (0.4, (*hot, 0.9)), (1, (*colour, 0))])))
    return {
        "PlasmaMuzzle": dict(once=0.35, light=dict(range=6.0 * reach_light, intensity=34.0, color=colour, life=0.13), emitters=flash),
        "PlasmaOrb": dict(loop=PLASMA_LOOP / ORB_FPS, emitters=orb,
                          light=dict(range=6.0 * reach_light, intensity=14.0, color=colour, life=PLASMA_LOOP / ORB_FPS,
                                     pulse=(ORB_BEAT, 0.3, 11, 0.12))),
        "PlasmaBlast": dict(once=1.3, light=dict(range=9.0, intensity=50.0, color=colour, life=0.32), emitters=blast),
    }


WARHEAD_SIZE, WARHEAD_TIME = 7.0, 2.5   # the Plasma Warhead's blast: the Plasma Cannon's this many times as big, as long


WARHEAD_SHOWN = 5.0   # the game draws a warhead's explosion this many times its size at most (MaxExplosionEffectRadius)


def plasma_warhead_effects(colour, core, radius=54.0) -> dict:
    """The Plasma Warhead's explosion (the user: "a large plasma explosion, like a small tactical nuclear plasma
    warhead"): PlasmaWarheadBlast, its +Y along the explosion's normal. The game draws a warhead's explosion its radius times
    as big, but no more than 5 times (ExplosionEffectsSessionComponent: MaxExplosionEffectRadius), so it is made big: the
    Plasma Cannon's burst (plasma_effects' PlasmaBlast) WARHEAD_SIZE times as big and WARHEAD_TIME times as long (its sparks
    and embers many more), a shockwave racing out along the ground, a plasma column rising with a cap spreading on it, a
    glow lingering. Made for a 54 m blast (at 5x: a fireball about 33 m round); radius: the blast's (m), all of it that much
    smaller or bigger, the shockwave ending at it (the user: the 25 m blast's look "to match")."""
    k = radius / 54.0
    F, T = WARHEAD_SIZE * k, WARHEAD_TIME
    pale = tuple(0.65 * p + 0.35 * q for p, q in zip(colour, core))
    hot = tuple(0.5 * p + 0.5 * q for p, q in zip(colour, core))

    def scaled(e):
        e = dict(e)
        e["radius"] = [(t, v * F) for t, v in e["radius"]]
        for k in ("offset", "size"):
            if k in e:
                e[k] = tuple(v * F for v in e[k])
        for k in ("speed", "speed_var"):
            if k in e:
                e[k] = e[k] * F / T   # (as far in proportion, over a life as many times longer)
        for k in ("life", "life_var", "start"):
            if k in e:
                e[k] = round(e[k] * T, 4)
        if "fps" in e:
            e["fps"] = round(e["fps"] / T, 2)
        return e
    blast = {k: scaled(e) for k, e in plasma_effects(colour, core)["PlasmaBlast"]["emitters"].items()}
    blast["Sparks"]["burst"], blast["Embers"]["burst"], blast["Shell"]["burst"] = 160, 70, 60

    def wisps(name, life, **k):   # (plasma_effects' puffs: two flipbook halves, dark in their first frame)
        return {name + "AB"[i]: dict(dict(texture="wisp", spin=True, together=True, first=i * WISPS, fps=round((WISPS - 1) / (life[0] + life[1]), 2),
                                          life=life[0], life_var=life[1]), **k) for i in range(2)}
    fading = [(0, (*hot, 0)), (0.1, (*hot, 1)), (0.45, (*colour, 0.8)), (1, (*colour, 0))]
    blast.update({
        # the shockwave racing out along the ground, a ring of light
        "BlastWave": dict(texture="ring", steady=True, disc=True, up=True, spin=True, burst=1, life=1.6, soft=0.2, oit=2, offset=(0, 0.2 * k, 0),
                          radius=[(0, 0.5 * k), (1, radius / WARHEAD_SHOWN)], color=[(0, (*pale, 1)), (0.3, (*colour, 0.8)), (1, (*colour, 0))], emissivity=[(0, 6), (1, 0.5)]),
        # a column of plasma rising, a cap spreading over it
        **wisps("Column", (3.5, 0.5), steady=True, soft=1.0, up=True, cone=25, burst=8, size=(1.2 * k, 0.6 * k, 1.2 * k), shell=0.6, speed=2.2 * k,
                speed_var=0.6 * k, radius=[(0, 2.0 * k), (1, 5.0 * k)], color=fading, emissivity=[(0, 5), (0.5, 2.5), (1, 1)]),
        **wisps("Cap", (3.0, 0.4), steady=True, soft=1.0, up=True, cone=170, burst=8, start=0.8, offset=(0, 9.0 * k, 0), size=(1.5 * k, 0.5 * k, 1.5 * k),
                shell=0.5, speed=1.5 * k, speed_var=0.5 * k, radius=[(0, 3.0 * k), (1, 7.0 * k)], color=fading, emissivity=[(0, 4), (0.5, 2), (1, 0.8)]),
        # a glow lingering over it all
        "Afterglow": dict(texture="soft", steady=True, burst=1, life=3.5, soft=1.0, oit=3, offset=(0, 3.0 * k, 0), radius=[(0, 9.0 * k), (1, 12.0 * k)],
                          color=[(0, (*colour, 0.8)), (0.4, (*colour, 0.5)), (1, (*colour, 0))], emissivity=[(0, 1.5), (1, 0.2)]),
    })
    once = max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in blast.values()) + 0.05
    return {"PlasmaWarheadBlast": dict(once=round(once, 3), light=dict(range=16.0 * k, intensity=60.0, color=colour, life=1.6), emitters=blast)}


def recoil_blast(colour, core, mouth: float) -> dict:
    """A heavy gun's kick at each shot, for a barrel that holds still (the Plasma Artillery; the user chose "Barrel
    never moves": the game moves a block's part only while its trigger is held, never each shot): a ring of shock spreading
    square to the barrel from its mouth, a round shock swelling round it (plasma jetting from its muzzle brake's vents too,
    until the brake went with its glass barrel the same day). mouth: the bore's radius, m. Emitters to add to a muzzle effect
    (its front -Z)."""
    pale = tuple(0.5 * (a + b) for a, b in zip(colour, core))

    def kick(**k):
        return dict(dict(local=True, steady=True, soft=0.1), **k)
    return {
        "KickRing": kick(texture="ring", disc=True, spin=True, burst=1, life=0.38, offset=(0, 0, -0.1), radius=[(0, 1.2 * mouth), (1, 12 * mouth)],
                         color=[(0, (*pale, 1)), (0.25, (*colour, 0.8)), (1, (*colour, 0))], emissivity=[(0, 7), (1, 1)]),
        "KickShock": kick(texture="ring", spin=True, burst=1, life=0.26, offset=(0, 0, -0.6 * mouth), radius=[(0, 1.0 * mouth), (1, 8 * mouth)],
                          color=[(0, (*pale, 0.9)), (0.4, (*colour, 0.6)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 0.8)]),
    }


def cannon_blast(colour, core, size: float = 1.0) -> dict:
    """A tank gun's blast at each shot, in plasma (the Plasma Artillery; the user: "more like a cannon explosion,
    but with green plasma instead of orange and yellow fire", with a photo of an M1A1 firing: a fireball bigger than its
    turret, ahead of its muzzle). Emitters to add to a muzzle effect (its front -Z), size times as big: billows flung from the
    mouth, stopping 1-6 m ahead and swelling into a ball about 6 m across and 8 m long, its back at the mouth; white-hot in its
    heart for a tenth of a second, burnt out green in half a second; puffs bursting out round the mouth; sparks and embers; a
    faint haze left a second and a half. World space: left where it's blown, moving with the ship, not turning with the gun."""
    s = size
    pale = tuple(0.65 * p + 0.35 * q for p, q in zip(colour, core))
    hot = tuple(0.5 * p + 0.5 * q for p, q in zip(colour, core))

    def blown(**k):
        return dict(dict(steady=True, inherit=1, soft=1.0, oit=2), **k)

    def billows(name, life, first, frames, **k):   # (plasma_effects' puffs, from a later frame on: born swollen)
        fps = round((frames - 1) / (life[0] + life[1]), 2)
        return {name + "AB"[i]: blown(texture="wisp", spin=True, together=True, first=i * WISPS + first, frames=frames, fps=fps,
                                      life=life[0], life_var=life[1], **k) for i in range(2)}
    burning = [(0, (*pale, 1)), (0.16, (*hot, 1)), (0.5, (*colour, 0.7)), (1, (*colour, 0))]
    return {
        # (its body, long: billows flung ahead, stopping 1.3-6.6 m out; lumps round it, flung wider, stopping nearer)
        **billows("Fireball", (0.5, 0.12), 8, 24, burst=5, offset=(0, 0, -0.35 * s), size=(0.3 * s,) * 3, cone=50, speed=72 * s,
                  speed_var=28 * s, accel=[(0, -760 * s), (1, -760 * s)], radius=[(0, 0.6 * s), (0.18, 2.9 * s), (1, 3.3 * s)],
                  color=burning, emissivity=[(0, 15), (0.16, 8), (0.5, 3.2), (1, 1.2)]),
        **billows("Lobe", (0.45, 0.12), 8, 24, burst=6, offset=(0, 0, -0.35 * s), size=(0.3 * s,) * 3, inner=20, cone=80, speed=58 * s,
                  speed_var=22 * s, accel=[(0, -700 * s), (1, -700 * s)], radius=[(0, 0.4 * s), (0.2, 1.7 * s), (1, 2.1 * s)],
                  color=burning, emissivity=[(0, 12), (0.16, 6.5), (0.5, 2.6), (1, 1)]),
        "FireballHeart": blown(texture="soft", burst=1, life=0.3, oit=3, offset=(0, 0, -3.4 * s), radius=[(0, 1.2 * s), (0.2, 3.4 * s), (1, 4.0 * s)],
                               color=[(0, (*core, 1)), (0.3, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 11), (0.35, 4.5), (1, 0.5)]),
        "FireballBoil": blown(texture="plasma", burst=3, life=0.34, life_var=0.06, spin=True, fps=30, offset=(0, 0, -3.0 * s),
                              size=(0.9 * s, 0.9 * s, 1.6 * s), cone=360, speed=4 * s, speed_var=2 * s,
                              radius=[(0, 1.0 * s), (0.25, 3.2 * s), (1, 3.8 * s)],
                              color=[(0, (*pale, 1)), (0.3, (*hot, 0.95)), (1, (*colour, 0))], emissivity=[(0, 9), (0.35, 4.5), (1, 1)]),
        **billows("Mouth", (0.36, 0.08), 8, 24, burst=4, offset=(0, 0, -0.2 * s), size=(0.2 * s,) * 3, inner=90, cone=130, speed=24 * s,
                  speed_var=8 * s, accel=[(0, -380 * s), (1, -380 * s)], radius=[(0, 0.3 * s), (0.3, 1.3 * s), (1, 1.7 * s)],
                  color=burning, emissivity=[(0, 12), (0.3, 6), (1, 0.8)]),
        **billows("Haze", (1.3, 0.3), 16, 16, burst=4, start=0.12, soft=1.5, offset=(0, 0, -3.8 * s), size=(2.2 * s, 1.8 * s, 3.2 * s),
                  shell=0.8, cone=360, speed=1.4 * s, speed_var=0.8 * s, radius=[(0, 2.4 * s), (1, 4.2 * s)],
                  color=[(0, (*colour, 0)), (0.12, (*colour, 0.5)), (0.5, (*colour, 0.3)), (1, (*colour, 0))],
                  emissivity=[(0, 1.6), (0.4, 1.0), (1, 0.5)]),
        "BlastSparks": dict(texture="weld_spark", inherit=1, burst=28, life=0.35, life_var=0.2, offset=(0, 0, -0.3 * s), size=(0.15 * s,) * 3,
                            shell=0, cone=70, speed=36 * s, speed_var=16 * s, accel=[(0, -40 * s), (1, -40 * s)], streak=6,
                            radius=[(0, 0.004), (1, 0.003)], thickness=[(0, 0.25), (1, 0.25)],
                            color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3500), (0.7, 3000), (1, 700)],
                            soft=0, oit=1),
        "BlastEmbers": blown(texture="soft", burst=22, life=0.9, life_var=0.3, soft=0.02, oit=1, offset=(0, 0, -0.5 * s), size=(0.3 * s,) * 3,
                             shell=0.5, cone=110, speed=11 * s, speed_var=6 * s, accel=[(0, -14 * s), (1, -14 * s)],
                             radius=[(0, 0.07 * s), (1, 0.02 * s)], color=[(0, (*core, 1)), (0.5, (*colour, 1)), (1, (*colour, 0))],
                             emissivity=[(0, 12), (1, 4)]),
    }


def abrams_blast(colour, core, size: float = 1.0) -> dict:
    """The Plasma Artillery's blast at each shot (the user, with an M1A2 Abrams firing in "Soldiers Complete Tank
    Live Fire Training" from 56 s: "make the plasma artillery shot effect look a bit more cinematic, like the abrams cannon
    firing; just without the dust or smoke, or vibrations; just the fire effect"). What the video shows, frame by frame: a jet
    of flame from the mouth, then within two or three frames a fireball blooming some way downrange, wider than it is tall
    (about 12 m by 7 m), its heart white-hot and burnt out at its edges, holding its brightness about 0.4 s, then torn into
    tongues of flame that rise and burn out by about 0.9 s. In the artillery's plasma green; no haze (it read as smoke).
    Emitters to add to a muzzle effect (its front -Z), size times as big; world space, as cannon_blast's."""
    s = size
    pale = tuple(0.65 * p + 0.35 * q for p, q in zip(colour, core))
    hot = tuple(0.5 * p + 0.5 * q for p, q in zip(colour, core))

    def blown(**k):
        return dict(dict(steady=True, inherit=1, soft=1.0, oit=2), **k)

    def billows(name, life, first, frames, **k):
        fps = round((frames - 1) / (life[0] + life[1]), 2)
        return {name + "AB"[i]: blown(texture="wisp", spin=True, together=True, first=i * WISPS + first, frames=frames, fps=fps,
                                      life=life[0], life_var=life[1], **k) for i in range(2)}
    # (white-hot a third of its life, then burnt out: the fireball holds its light, as the video's)
    held = [(0, (*core, 1)), (0.35, (*pale, 1)), (0.7, (*hot, 0.75)), (1, (*colour, 0))]
    # (what's left glows to its end, so it burns out rather than lingering dim: dim green wisps read as smoke)
    return {
        # the jet: flame flung straight out of the mouth, stopping 5-11 m ahead (the line between the gun and the ball)
        **billows("Jet", (0.22, 0.05), 8, 24, burst=4, offset=(0, 0, -0.3 * s), size=(0.15 * s,) * 3, cone=6, speed=130 * s,
                  speed_var=30 * s, accel=[(0, -950 * s), (1, -950 * s)], radius=[(0, 0.35 * s), (0.4, 1.1 * s), (1, 1.4 * s)],
                  color=[(0, (*core, 1)), (0.5, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 20), (0.5, 9), (1, 2)]),
        # its body: billows flung ahead, stopping 3-12 m out, swelling into a ball wider than it is tall
        **billows("Ball", (0.7, 0.12), 8, 24, burst=7, offset=(0, 0, -2.0 * s), size=(1.2 * s, 0.5 * s, 1.0 * s), cone=28, speed=100 * s,
                  speed_var=35 * s, accel=[(0, -820 * s), (1, -820 * s)], radius=[(0, 1.0 * s), (0.15, 3.6 * s), (0.6, 4.4 * s), (1, 4.8 * s)],
                  color=held, emissivity=[(0, 18), (0.35, 13), (0.7, 8), (1, 4)]),
        # its flanks: lumps flung wider and stopping nearer, so it spreads sideways as the video's
        **billows("Flank", (0.6, 0.12), 8, 24, burst=6, offset=(0, 0, -2.0 * s), size=(0.8 * s, 0.3 * s, 0.8 * s), inner=24, cone=80,
                  speed=78 * s, speed_var=25 * s, accel=[(0, -820 * s), (1, -820 * s)], radius=[(0, 0.8 * s), (0.18, 2.8 * s), (1, 3.4 * s)],
                  color=held, emissivity=[(0, 15), (0.35, 10), (0.7, 7), (1, 3.5)]),
        # its heart: a white-hot glow inside it, ahead of the mouth, holding a while
        "Heart": blown(texture="soft", burst=1, life=0.5, oit=3, offset=(0, 0, -7.0 * s), radius=[(0, 2.0 * s), (0.2, 5.6 * s), (1, 6.4 * s)],
                       color=[(0, (*core, 1)), (0.45, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 13), (0.45, 7), (1, 0.6)]),
        "Boil": blown(texture="plasma", burst=4, life=0.5, life_var=0.08, spin=True, fps=30, offset=(0, 0, -6.5 * s),
                      size=(3.0 * s, 1.2 * s, 2.4 * s), cone=360, speed=3 * s, speed_var=2 * s,
                      radius=[(0, 1.4 * s), (0.25, 3.6 * s), (1, 4.2 * s)],
                      color=[(0, (*pale, 1)), (0.4, (*hot, 0.95)), (1, (*colour, 0))], emissivity=[(0, 10), (0.4, 6), (1, 1)]),
        # then torn into tongues of flame rising and burning out (fire, not smoke: nothing is left)
        "Tongue": blown(texture="plasma", burst=6, start=0.3, life=0.45, life_var=0.1, spin=True, fps=30, offset=(0, 0.8 * s, -7.0 * s),
                        size=(4.0 * s, 1.0 * s, 3.2 * s), shell=0.6, up=True, cone=30, speed=8 * s, speed_var=3 * s,
                        radius=[(0, 1.6 * s), (0.5, 2.2 * s), (1, 2.4 * s)],
                        color=[(0, (*pale, 1)), (0.45, (*hot, 0.85)), (1, (*colour, 0))], emissivity=[(0, 12), (0.5, 7), (1, 3)]),
        "BlastSparks": dict(texture="weld_spark", inherit=1, burst=28, life=0.35, life_var=0.2, offset=(0, 0, -0.3 * s), size=(0.15 * s,) * 3,
                            shell=0, cone=60, speed=40 * s, speed_var=16 * s, accel=[(0, -40 * s), (1, -40 * s)], streak=6,
                            radius=[(0, 0.004), (1, 0.003)], thickness=[(0, 0.25), (1, 0.25)],
                            color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3500), (0.7, 3000), (1, 700)],
                            soft=0, oit=1),
        "BlastEmbers": blown(texture="soft", burst=22, life=0.8, life_var=0.25, soft=0.02, oit=1, offset=(0, 0, -4.0 * s), size=(2.0 * s,) * 3,
                             shell=0.5, cone=120, speed=9 * s, speed_var=5 * s, accel=[(0, -12 * s), (1, -12 * s)],
                             radius=[(0, 0.07 * s), (1, 0.02 * s)], color=[(0, (*core, 1)), (0.5, (*colour, 1)), (1, (*colour, 0))],
                             emissivity=[(0, 12), (1, 4)]),
    }


def brake_blast(colour, core, size: float = 1.0, ports=(0.5,), half: float = 0.4) -> dict:
    """A howitzer's muzzle brake at each shot (the Fixed Artillery Cannon; the user, with a photo of an M198
    firing: fire bursting out of both sides of its double-baffle brake, wider than the gun is long). Out of each side port
    (ports: how far behind the mouth, m; half: the brake's half width) a lobe of fire flung out square to the barrel and a
    little back, swelling to 4-5 m across and stopping 3-4 m out, yellow-white for a tenth of a second, burnt out orange in
    half a second; a white-hot heart in each side's lobes. Emitters to add to a muzzle effect (its front -Z, x across), size
    times as big; world space, as abrams_blast's."""
    s = size
    pale = tuple(0.65 * p + 0.35 * q for p, q in zip(colour, core))
    hot = tuple(0.5 * p + 0.5 * q for p, q in zip(colour, core))
    mid = sum(ports) / len(ports)

    def blown(**k):
        return dict(dict(steady=True, inherit=1, soft=1.0, oit=2), **k)

    def billows(name, life, first, frames, **k):
        fps = round((frames - 1) / (life[0] + life[1]), 2)
        return {name + "AB"[i]: blown(texture="wisp", spin=True, together=True, first=i * WISPS + first, frames=frames, fps=fps,
                                      life=life[0], life_var=life[1], **k) for i in range(2)}
    held = [(0, (*core, 1)), (0.3, (*pale, 1)), (0.65, (*hot, 0.75)), (1, (*colour, 0))]
    out = {}
    for side, tag in ((1, "R"), (-1, "L")):
        for n, back in enumerate(ports):
            out.update(billows(f"Brake{tag}{n}", (0.5, 0.1), 8, 24, burst=4, offset=(side * half, 0, back), size=(0.1 * s, 0.3 * s, 0.2 * s),
                               dir=(side, 0, 0.12), cone=30, speed=60 * s, speed_var=20 * s, accel=[(0, -600 * s), (1, -600 * s)],
                               radius=[(0, 0.4 * s), (0.15, 1.7 * s), (1, 2.2 * s)], color=held,
                               emissivity=[(0, 9), (0.3, 6), (0.65, 3), (1, 1.2)]))
        out[f"BrakeHeart{tag}"] = blown(texture="soft", burst=1, life=0.3, oit=3, offset=(side * (half + 2.6 * s), 0, mid),
                                        radius=[(0, 0.8 * s), (0.2, 2.6 * s), (1, 3.0 * s)],
                                        color=[(0, (*core, 1)), (0.4, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 8), (0.4, 4), (1, 0.4)])
    return out


KINETIC = (1.0, 0.24, 0.015)         # the ship guns' fire: orange ...
KINETIC_CORE = (1.0, 0.58, 0.16)     # ... yellow-hot at its heart (whiter, it read white all over)
SMOKE_RGB = (0.24, 0.19, 0.15)       # their smoke: a dark brown (lit by the sun, as the game's)
BLAST_SHOWN = 5.0                    # (an explosion's effect is drawn its radius times as big, no more than this many: author it so)


MANDEL_GOLD, MANDEL_BLUE = (1.0, 0.85, 0.30), (0.30, 0.38, 1.0)   # (the Mandelbrot shells' glow round them and their streak)


def ship_effects(size: float, mouth: float, radius: float, orb: float = None) -> dict:
    """The ship guns' (the user, with photos of a battleship's main guns firing: "a new kinetic explosion effect
    based on the ship guns firing and the existing abrams tank firing effect we did, so the muzzle effect and the explosion look
    nice for the ship guns as well"). size: the muzzle blast's (1: the Plasma Artillery's fireball, about 12 x 7 m); mouth: the
    bore's radius (m); radius: the shells' explosion's (m).
    ShipMuzzle, each shot's (its front -Z): the barrel's flash and kick, then the Abrams blast (abrams_blast) in fire, bigger, and
    what the photos show after it: the fireball rolling on into heavy brown smoke, lit by the sun, that drifts and spreads for
    a few seconds;
    ShipShell, what a shell carries (looping, its -Z ahead): a white-hot glow (a tracer) and a short streak behind it;
    ShipBlast, where a shell strikes (its +Y along the surface's normal): a white flash, a fireball of billowing fire thrown up
    and out, burning out in a second, a shock ring racing out along the surface, a round shock, debris streaks and embers flung
    out, a column of fire, then a pall of smoke rising and spreading for four seconds. Drawn the explosion's radius times as big
    (no more than BLAST_SHOWN): made so its fireball is about the radius across its middle."""
    c, core = KINETIC, KINETIC_CORE
    pale = tuple(0.65 * p + 0.35 * q for p, q in zip(c, core))
    hot = tuple(0.5 * p + 0.5 * q for p, q in zip(c, core))
    s = size

    def drawn(e):   # (smoke billows in the game's own smoke pictures)
        return dict(dict(steady=False, smoke=True, texture="smoke", spin=True, together=False, fps=8, soft=1.0, oit=1), **e)
    smoke = [(0, (*SMOKE_RGB, 0)), (0.12, (*SMOKE_RGB, 0.85)), (0.6, (*SMOKE_RGB, 0.6)), (1, (*SMOKE_RGB, 0))]
    # ---- each shot
    muzzle = muzzle_flash(c, core, r=1.3 * mouth, life=0.16, jets=18, ring=(1.6 * mouth, 3.2 * mouth), back=0.04 * mouth)
    muzzle.update(recoil_blast(c, core, mouth))
    fire = abrams_blast(c, core, s)
    for name, e in fire.items():   # (as bright as the plasma's, the fire read white-yellow all over: kept orange with yellow in it)
        if not name.startswith(("BlastSparks", "BlastEmbers")):
            e["emissivity"] = [(at, round(v * 0.45, 3)) for at, v in e["emissivity"]]
    muzzle.update(fire)
    muzzle.update({
        # the fire rolling on into smoke: billows flung ahead after the ball, slowing, spreading and drifting up
        "Smoke": drawn(dict(burst=14, start=0.16, life=4.0, life_var=0.8, inherit=1, offset=(0, 0, -6.5 * s), size=(3.0 * s, 1.4 * s, 4.0 * s), shell=0.6,
                            cone=50, speed=24 * s, speed_var=8 * s, accel=[(0, -30 * s), (0.25, 0), (1, 0)], radius=[(0, 3.2 * s), (0.3, 6.0 * s), (1, 9.0 * s)],
                            color=smoke, emissivity=[(0, 0), (1, 0)])),
        "SmokeRise": drawn(dict(burst=8, start=0.3, life=3.0, life_var=0.6, inherit=1, up=True, offset=(0, 1.0 * s, -9.0 * s), size=(4.0 * s, 1.0 * s, 4.0 * s),
                                shell=0.6, cone=40, speed=3.5 * s, speed_var=1.5 * s, radius=[(0, 3.0 * s), (1, 6.5 * s)],
                                color=[(0, (*SMOKE_RGB, 0)), (0.15, (*SMOKE_RGB, 0.7)), (0.6, (*SMOKE_RGB, 0.45)), (1, (*SMOKE_RGB, 0))],
                                emissivity=[(0, 0), (1, 0)])),
        "MouthSmoke": drawn(dict(burst=4, start=0.12, life=2.2, life_var=0.5, inherit=1, offset=(0, 0, -1.0 * mouth), size=(1.0 * mouth,) * 3, shell=0.5,
                                 cone=120, speed=6 * mouth, speed_var=3 * mouth, radius=[(0, 2.0 * mouth), (1, 6.0 * mouth)],
                                 color=[(0, (*SMOKE_RGB, 0)), (0.15, (*SMOKE_RGB, 0.7)), (1, (*SMOKE_RGB, 0))], emissivity=[(0, 0), (1, 0)])),
    })
    muzzle_once = max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in muzzle.values()) + 0.05

    # ---- the shell in flight
    def with_it(**k):
        return dict(dict(local=True, steady=True, soft=0.1), **k)

    def steady_on(life, rgb, **k):
        return with_it(burst=1, pps=2 / life, life=life, color=[(0, (*rgb, 0)), (0.5, (*rgb, 1)), (1, (*rgb, 0))], **k)
    r = 0.6 * mouth
    # (orb: the shell's own orb's radius, m (the user: the shells "larger, so it is easier to see", the Mandelbrot set on
    # them): no white-hot core (the orb hides it), a soft gold glow round it and a blue streak behind, as big as it)
    shell = {
        "Halo": steady_on(0.25, MANDEL_GOLD, texture="soft", radius=[(0, 1.8 * orb), (1, 1.8 * orb)], emissivity=[(0, 1.2), (1, 1.2)]),
        "Tail": steady_on(0.2, MANDEL_BLUE, texture="beam_fade", back=True, shell=0, speed=0.05, streak=(10 * orb) / (0.6 * orb * 0.05),
                          radius=[(0, 0.6 * orb), (1, 0.6 * orb)], emissivity=[(0, 2.0), (1, 2.0)]),
    } if orb else {
        "Core": steady_on(0.2, core, texture="soft", radius=[(0, r), (1, r)], emissivity=[(0, 9), (1, 9)]),
        "Halo": steady_on(0.25, c, texture="soft", radius=[(0, 3.0 * r), (1, 3.0 * r)], emissivity=[(0, 1.6), (1, 1.6)]),
        "Tail": steady_on(0.2, hot, texture="beam_fade", back=True, shell=0, speed=0.05, streak=(14 * r) / (0.7 * r * 0.05),
                          radius=[(0, 0.7 * r), (1, 0.7 * r)], emissivity=[(0, 2.2), (1, 2.2)]),
    }

    # ---- where it strikes: made at 1 / k of its size (the game draws it k times as big)
    k = radius / min(radius, BLAST_SHOWN)   # (its sizes below: metres at the explosion's own scale, then over the game's)
    u = radius / k / 9.0                    # (made for a 9 m blast: this many times that)

    def burst(**e):
        return dict(dict(steady=True, soft=0.5, oit=2), **e)
    burning = [(0, (*core, 1)), (0.18, (*pale, 1)), (0.5, (*c, 0.8)), (1, (*c, 0))]
    blast = {
        "Flash": burst(texture="soft", burst=1, life=0.16, oit=4, offset=(0, 0.3 * u, 0), radius=[(0, 2.6 * u), (1, 1.8 * u)],
                       color=[(0, (*core, 1)), (1, (*pale, 0))], emissivity=[(0, 10), (1, 3)]),
        **{f"Fireball{'AB'[i]}": burst(texture="wisp", spin=True, together=True, first=i * WISPS + 4, frames=28, fps=round(27 / 1.2, 2), soft=0.9,
                                       burst=7, life=0.95, life_var=0.25, up=True, cone=150, offset=(0, 0.4 * u, 0), size=(0.6 * u, 0.3 * u, 0.6 * u),
                                       shell=0.6, speed=7.0 * u, speed_var=3.0 * u, accel=[(0, -9 * u), (0.4, 0), (1, 0)],
                                       radius=[(0, 0.8 * u), (0.25, 2.0 * u), (1, 2.5 * u)], color=burning,
                                       emissivity=[(0, 8), (0.2, 5.5), (0.55, 2.6), (1, 1.0)]) for i in range(2)},
        "Boil": burst(texture="plasma", burst=4, life=0.7, life_var=0.12, spin=True, fps=30, soft=0.7, up=True, cone=120,
                      offset=(0, 0.6 * u, 0), size=(0.8 * u, 0.4 * u, 0.8 * u), speed=1.5 * u, speed_var=0.8 * u,
                      radius=[(0, 0.9 * u), (0.3, 2.2 * u), (1, 2.6 * u)], color=[(0, (*pale, 1)), (0.4, (*hot, 0.9)), (1, (*c, 0))],
                      emissivity=[(0, 6), (0.4, 3), (1, 0.8)]),
        "Column": burst(texture="plasma", burst=5, start=0.12, life=0.75, life_var=0.15, spin=True, fps=30, soft=0.7, up=True, cone=25,
                        offset=(0, 1.0 * u, 0), size=(0.5 * u, 0.5 * u, 0.5 * u), speed=6.0 * u, speed_var=2.0 * u,
                        radius=[(0, 0.8 * u), (1, 1.6 * u)], color=[(0, (*hot, 1)), (0.5, (*c, 0.8)), (1, (*c, 0))], emissivity=[(0, 9), (1, 2)]),
        "Ring": burst(texture="ring", burst=1, life=0.45, soft=0.05, disc=True, up=True, spin=True, offset=(0, 0.1 * u, 0),
                      radius=[(0, 0.4 * u), (1, 5.0 * u)], color=[(0, (*pale, 1)), (0.3, (*c, 0.8)), (1, (*c, 0))], emissivity=[(0, 10), (1, 2)]),
        "Shock": burst(texture="ring", burst=1, life=0.28, spin=True, offset=(0, 0.5 * u, 0), radius=[(0, 0.5 * u), (1, 3.6 * u)],
                       color=[(0, (*core, 0.9)), (0.4, (*pale, 0.6)), (1, (*c, 0))], emissivity=[(0, 8), (1, 2)]),
        "Debris": dict(texture="weld_spark", up=True, burst=28, life=0.7, life_var=0.4, cone=160, speed=16 * u, speed_var=9 * u, streak=3,
                       accel=[(0, -6 * u), (1, -6 * u)], size=(0.4 * u, 0.1 * u, 0.4 * u), shell=0, radius=[(0, 0.012 * u), (1, 0.008 * u)],
                       thickness=[(0, 0.3), (1, 0.3)], color=[(0, (*core, 1)), (0.6, (*c, 1)), (1, (0, 0, 0, 0))],
                       emissivity=[(0, 1200), (0.7, 900), (1, 200)], soft=0, oit=1),
        "Embers": burst(texture="soft", burst=40, life=1.6, life_var=0.5, soft=0.02, oit=1, up=True, cone=170, size=(0.8 * u, 0.3 * u, 0.8 * u),
                        shell=0.8, speed=5.0 * u, speed_var=3.0 * u, accel=[(0, -4 * u), (1, -4 * u)], radius=[(0, 0.08 * u), (1, 0.03 * u)],
                        color=[(0, (*core, 1)), (0.5, (*c, 1)), (1, (*c, 0))], emissivity=[(0, 12), (1, 4)]),
        "Glow": burst(texture="soft", burst=1, life=0.8, soft=0.5, oit=3, offset=(0, 1.0 * u, 0), radius=[(0, 3.0 * u), (1, 3.6 * u)],
                      color=[(0, (*c, 0.9)), (0.4, (*c, 0.5)), (1, (*c, 0))], emissivity=[(0, 3), (1, 0.6)]),
        "Pall": drawn(dict(burst=8, start=0.25, life=4.0, life_var=0.8, up=True, cone=110, offset=(0, 1.2 * u, 0), size=(1.6 * u, 0.6 * u, 1.6 * u),
                           shell=0.6, speed=1.6 * u, speed_var=0.8 * u, radius=[(0, 1.6 * u), (0.3, 3.0 * u), (1, 4.4 * u)],
                           color=[(0, (*SMOKE_RGB, 0)), (0.1, (*SMOKE_RGB, 0.9)), (0.6, (*SMOKE_RGB, 0.6)), (1, (*SMOKE_RGB, 0))],
                           emissivity=[(0, 0), (1, 0)])),
    }
    blast_once = max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in blast.values()) + 0.05
    return {
        "ShipMuzzle": dict(once=round(muzzle_once, 3), light=dict(range=40.0 * s, intensity=90.0, color=c, life=0.5), emitters=muzzle),
        "ShipShell": dict(loop=1.0, emitters=shell, light=dict(range=12.0 * s, intensity=20.0, color=MANDEL_GOLD if orb else c, life=1.0)),
        "ShipBlast": dict(once=round(blast_once, 3), light=dict(range=3.5 * radius, intensity=90.0, color=c, life=0.6), emitters=blast),
    }


def artillery_effects(size: float, mouth: float, radius: float, ports, half: float, tracer: float) -> dict:
    """The Fixed Artillery Cannon's: the ship guns' (ship_effects: each shot's flash, kick, fireball and smoke
    ahead; the shell's glow and streak; its explosion), with brake_blast's side blasts out of its brake's ports (ports: how far
    behind the mouth, m; half: the brake's half width), its shell's glow and streak a tracer's: as a bore tracer m across's."""
    fx = ship_effects(size, mouth, radius)
    m = fx["ShipMuzzle"]
    m["emitters"].update(brake_blast(KINETIC, KINETIC_CORE, size, ports, half))
    m["once"] = round(max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in m["emitters"].values()) + 0.05, 3)
    fx["ShipShell"] = ship_effects(size, tracer, radius)["ShipShell"]
    return fx


# ---- beams on a moving gun (the user: the beams "are detached from the barrel of the point defense laser, the
# plasma railgun and the ion beams while they fire from a moving ship still, lets stop that from happening the same way we did
# with the tesla turret"; "the ion beams are split in half still while the ship is in motion"). What's cut where a shot
# strikes has to stay where it was fired: its twin there can't move (the game hangs an impact on what it strikes), so a beam
# moving with the gun slides off it and shows on past the hit. A beam left where it was fired is left behind by a moving
# ship: 1.1 m a tick at 65 m/s; the railgun's lingered 1.6 s (100 m) and the laser gatling's 0.14 s. So each beam is in
# stretches: the first with the gun (local: it moves and turns with it, as the Tesla Coil's bolts), the last where it was
# fired (cut at the hit by its twin), and pieces between, each taking a step less of the gun's motion (EmitterMotionInheritance
# 1 - k / (pieces + 1)) and fading into the next (their light adds up to the beam): on a moving gun the beam bends over them,
# whole, instead of splitting in two where the first stretch ends. What's left where it was fired shows only for a few
# ticks (the single shots') or one pulse at a time (the Ion's), so the bend stays small; what lingers lingers with the gun.
def handover(near: float, graded: float, pieces: int) -> list:
    """The knots of a beam's stretches, t[-1] .. t[pieces + 2] (list index j + 1), a step apart: all of the first stretch
    (with the gun) up to near = t[-1], all of the rest (where it was fired) from graded = t[pieces + 2]; piece j (1 .. pieces)
    centred on t[j], over t[j - 2] .. t[j + 2], taking 1 - j / (pieces + 1) of the gun's motion. Each is a cubic B-spline
    there (they add up to one; with three or four overlapping everywhere, a moving gun's beam bends smoothly rather than in
    steps); the first stretch is all of them before piece 1, the rest all of them after the last."""
    step = (graded - near) / (pieces + 3)
    return [near + (j + 1) * step for j in range(-1, pieces + 3)]


def _bspline(x: float) -> float:
    x = abs(x)
    return (4 - 6 * x * x + 3 * x ** 3) / 6 if x < 1 else (2 - x) ** 3 / 6 if x < 2 else 0.0


def stretch_windows(knots: list):
    """near(z), piece(j)(z), far(z): how much of a beam each stretch draws z m out (handover()'s knots); they add up to one."""
    step, pieces = knots[1] - knots[0], len(knots) - 4

    def b(j, z):
        return _bspline((z - (knots[0] + (j + 1) * step)) / step)

    def near(z):   # (all of them before piece 1)
        return 1.0 if z <= knots[0] else sum(b(j, z) for j in range(-4, 1))

    def far(z):    # (all of them after the last piece)
        return 1.0 if z >= knots[-1] else sum(b(j, z) for j in range(pieces + 1, pieces + 6))
    return near, (lambda j: lambda z: b(j, z)), far


STRETCH_ROWS = 1024   # the first stretch's and the pieces' textures' rows (all on one grid: 6 cm a row on the Ion's 60 m)
_LIN = [v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in range(256)]   # (a byte's light)


def _byte_for(light: float) -> int:
    """The byte whose light (as the game decodes it) is nearest."""
    b = max(0, min(255, round(255 * srgb(max(0.0, light)))))
    return min((c for c in (b - 1, b, b + 1) if 0 <= c <= 255), key=lambda c: abs(_LIN[c] - light))


def _floor_byte(light: float) -> int:
    """The brightest byte whose light is no more than this."""
    b = max(0, min(255, round(255 * srgb(max(0.0, light)))))
    while b > 0 and _LIN[b] > light:
        b -= 1
    while b < 255 and _LIN[b + 1] <= light:
        b += 1
    return b


def stretch_textures(stem: str, title: str, profile, knots: list, reach: float, inside: float = 0.0, fade_in: float = 0.0) -> dict:
    """A beam layer's textures (its profile across) for its stretches (handover()'s knots). The first stretch and the pieces
    on one grid: from inside m behind the muzzle to t[pieces + 2], STRETCH_ROWS rows (the first fading in over its first
    fade_in m, if any); the rest from the muzzle, reach long, 2048 rows (its twin's even texture's). Rounded to bytes together,
    row by row, so their light, as the game decodes and samples it, adds up to the even beam's (rounded alone, 0.5%
    of the beam was left past a hit within the stretches, seen in the preview); the rows the game wraps blank. Returns
    {"near": key, "graded": [keys], "far": key}."""
    near_w, piece_w, far_w = stretch_windows(knots)
    pieces, w, rows, far_rows = len(knots) - 4, 64, STRETCH_ROWS, 2048
    length = knots[-1] + inside
    done = {}

    def build():
        if done:
            return done
        across = [round(255 * profile(abs(2 * (x + 0.5) / w - 1))) for x in range(w)]   # (the even texture's bytes)
        light = [_LIN[b] for b in across]
        far = [[0] * w if y in (0, far_rows - 1) else [_byte_for(a * far_w((y + 0.5) / far_rows * reach)) for a in light]
               for y in range(far_rows)]

        def far_at(z):   # (its light there, as the game samples it: between rows, wrapping)
            t = z / reach * far_rows - 0.5
            i = math.floor(t)
            f = t - i
            r0, r1 = far[i % far_rows], far[(i + 1) % far_rows]
            return [(1 - f) * _LIN[a] + f * _LIN[b] for a, b in zip(r0, r1)]
        out = [[[0] * w for _ in range(rows)] for _ in range(pieces + 1)]   # (0: the first stretch; 1..: the pieces)
        for y in range(1, rows - 1):
            z = (y + 0.5) / rows * length - inside
            share = [near_w(z)] + [piece_w(j)(z) for j in range(1, pieces + 1)]
            total = sum(share)
            if total <= 1e-9:
                continue
            fade = smooth(0.0, fade_in, z) if fade_in else 1.0
            rest = far_at(z) if z > knots[-5] else [0.0] * w
            drawn = [k for k in range(pieces + 1) if share[k] > 1e-6] or [max(range(pieces + 1), key=lambda k: share[k])]
            here = list(range(max(0, drawn[0] - 1), min(pieces, drawn[-1] + 1) + 1))
            order = sorted(here, key=lambda k: -share[k])
            for x in range(w):
                target = max(0.0, light[x] * fade - rest[x])
                # (all but the faintest rounded down, the faintest, with the finest steps in light, taking what's left: at a
                # knot, where the faintest still draws a sixth, the next piece along takes a trace)
                q = [0] * (pieces + 1)
                for k in order[:-1]:
                    q[k] = _floor_byte(target * share[k] / total)
                q[order[-1]] = _byte_for(target - sum(_LIN[q[k]] for k in order[:-1]))
                for k in range(pieces + 1):
                    out[k][y][x] = q[k]
        done.update(near=out[0], graded=out[1:], far=far)
        return done

    def picture(rows_of):
        return lambda: (w, len(rows_of()), [[b / 255 for b in row] for row in rows_of()])
    return {
        "near": custom(f"{stem}_near", f"{title}Near", picture(lambda: build()["near"])),
        "graded": [custom(f"{stem}_g{j}", f"{title}G{j}", picture(lambda j=j: build()["graded"][j - 1])) for j in range(1, pieces + 1)],
        "far": custom(f"{stem}_far", f"{title}Far", picture(lambda: build()["far"])),
    }


def stretches(name: str, tex: dict, knots: list, make, reach: float, inside: float = 0.0, near=None, graded=None, far=None,
              linger=None) -> dict:
    """A beam layer as its stretches' emitters: <name>Near (all the gun's motion) and <name>1..n (each taking less of it), all
    from inside m behind the muzzle, t[n + 2] + inside m long, on one texture grid; <name> (where it was fired) from the muzzle
    itself (an Offset is kept in 8 bits: it would lie aside of its twin). The first stretch is world space, taking its motion
    (inherit 1) but not its turns, as the pieces after it (the user: the ion beam "can still split apart while the
    ship is in motion and it turns": a local first stretch turned with the barrel and the pieces didn't, a fan of lines; now a
    turning gun's beam lags its turn by a tick or three, in one piece). linger: a <name>Linger of the first stretch's texture,
    local (with the barrel, turning with it), for what stays on after the rest has gone. make(texture, length, **k) -> an
    emitter along the shot, length m; near, graded, far, linger: what each takes besides (dicts). tex: stretch_textures() of
    the same knots, reach, inside."""
    n = len(knots) - 4
    at = dict(offset=(0, 0, inside)) if inside else {}
    out = {name + "Near": make(tex["near"], knots[-1] + inside, **dict(dict(at, inherit=1), **(near or {})))}
    if linger is not None:
        out[name + "Linger"] = make(tex["near"], knots[-1] + inside, **dict(dict(at, local=True), **linger))
    for j in range(1, n + 1):
        out[f"{name}{j}"] = make(tex["graded"][j - 1], knots[-1] + inside, **dict(dict(at, inherit=round(1 - j / (n + 1), 4)), **(graded or {})))
    out[name] = make(tex["far"], reach, **dict(dict(inherit=0), **(far or {})))
    return out


ION_NEAR, ION_GRADED, ION_PIECES = 12.0, 60.0, 9   # m, m, pieces: the ion beam's stretches (handover())
# every pulse wholly with its barrel, one straight piece that moves and turns with it (the user chose: "make the ion
# beam move with the ship (straight, but it shows past what it hits while moving for now)"): its cut where it struck stays there,
# so while the ship moves or turns the beam shows past what it hits. False: the stretches above (the far part where it was
# fired, cut exactly; bending by a tick of the ship's motion)
ION_ATTACHED = True


def attached(emitters: dict) -> dict:
    """The same emitters, each local to the barrel (ION_ATTACHED)."""
    out = {}
    for k, e in emitters.items():
        e = dict(e, local=True)
        e.pop("inherit", None)
        out[k] = e
    return out
ION_BORE, ION_MOUTH = 0.164, 0.03   # m: the oculus bell's mouth round (ftoculus), and how far behind where shots leave (x width)
# (the ripples: what they take, how much; the strands 0.93 before: seen at a slant, a flat zigzag)
ION_TAKEN = {"strands": ("Body", 0.65), "beads": ("Line", 0.55), "puffs": ("Haze", 0.75)}


def ion_effects(colour, core, reach: float, interval: float, width: float = 1.0, beam: float = 1.0) -> dict:
    """The Ion Cannon's (the user: "isn't going right through objects and appearing on the other side... a bit more
    detailed with energy rippling through it ... appearing where the muzzle is and not ... detached in front of it").
    Each pulse holds a straight beam on along its own shot, from inside the oculus, its whole reach, for nearly two pulses'
    time, rising and falling so the pulses add up to an even beam: a white-hot line, a pale flat body, a blue haze. Where it
    strikes, the impact draws the same beam on from there, negative, for the same time: the two cancel, so it ends at what
    it strikes, seen from anywhere (its impacts at scale 1, facing back along the shot: write_visuals). What isn't drawn so
    is kept to the muzzle.
    (the user: on a moving ship the fixed cannons' beams "appear detached from the barrel"; "this ray behind their
    shots that blocks out dust and other fire effects"): each pulse's first ION_NEAR m move and turn with the barrel (local),
    the rest stays where it was fired (so its twin at the hit still meets it), taking over over ION_BLEND m (their textures
    dim and brighten there, summing to the beam); the twins cancel exactly (they took 2% more: left over, that took the
    light of smoke and fire beyond the hit).
    The ripples (v10): on each pulse's own line, waves running out along it: taking from the beam's body all but strands
    twisting round it, from its line all but beads, from its haze all but puffs: negative too, so there is nothing of them
    where there is no beam. (v9's ran 5 cm off it, too fast to see: "off to the side of the ripples", "hard to see".) Since
    only in the first stretch, with it (none beyond the hit to leave a dark trace).
    At the muzzle a glow round the oculus, energy licking over it, a root to the beam, a blue light.
    Where it strikes a hot spot, energy, rings, sparks, a glow and a blue light.
    width (the user: the 5 m guns' beams "a bit wider to match the increased size of the oculus it is firing from";
    the 5 m Fixed Ion Cannon's oculus is 3x the turret's): the beam, what's at the muzzle and where it strikes this many times
    as wide (its twins too, so they still cancel), its lengths as they are; its light reaching sqrt(width) as far.
    beam (the user: the 5 m one's beam "a bit wider"): the beam, its root and where it strikes this many times
    wider again; what's at the muzzle stays the oculus's size.
    (the user: it "still looks flat and 2D, the effect doesn't actually fill the barrel"; "splitting in half still
    when ships change angles"): each pulse comes on in a tick and goes in a tick as the next comes on (it took 3 ticks
    each way, so two pulses showed at once, two lines when turning), at a pulse every 3 ticks (make_ion_cannon); its first
    stretch 16 m (was 45; the first stretch and its ripples had come out random lengths: shell, in beam()), the ripples past
    their first stage where the pulse was fired, with the rest; the body as wide as the bore; a ball of light filling the
    bell's mouth, round from any side; three fixed planes of crackling energy crossed along the first metres, which don't
    turn to face you (as the welder's).
    again (the user: "detached from the barrel... while they fire from a moving ship still"; "split in half still
    while the ship is in motion"): the first ION_NEAR m with the barrel, the rest where it was fired from ION_GRADED m on,
    ION_PIECES pieces between taking less and less of the barrel's motion (handover(), stretches()): on a moving ship the beam
    bends over them instead of splitting; the ripples only in the first stretch (their next stage, where it was fired, lay
    over the pieces).
    late (the user chose it over the bend): with ION_ATTACHED every part of each pulse is local to the barrel, the
    stretches all together: one straight beam moving and turning with it, its cut at the hit off it while the ship moves."""
    tick = 1 / 60
    life = interval + tick
    held = [(0, 0), (tick / life, 1), (interval / life, 1), (1, 0)]   # (each pulse's beam: pulses an interval apart sum to one)
    # (what each pulse adds where it strikes, and its lights, its share of what 20 a second added: as bright at any rate; a
    # pulse a tick, the user: the beam "can still bend in the middle while flying sideways": each pulse shows a
    # tick, not three, so the barrel's motion bends it a third as much)
    per = interval / 0.05
    pulse_light = 26.0 * (4 / 3) * interval / life   # (its overlapping lights at 20 a second: 4/3 of one)
    STAY = 0.05         # m/s: the beam's particles hardly move (a streak needs a speed)
    INSIDE = 0.055 * width   # m: how far behind the muzzle it starts: in the orb
    reach_light = math.sqrt(width)
    bw = width * beam   # (the beam's own width)
    pale = tuple(0.5 * (a + b) for a, b in zip(colour, core))
    # (once more, the user: the turret's beam "a bit too wide": body 26 cm across (was 32, the bell's mouth's 33),
    # haze 44 (was 68); the mouth filled by light of its own instead, below)
    LAYERS = {   # (half its width, colour, light, OIT weight)
        "Line": ("line", 0.045 * bw, core, 8, 3),
        "Body": ("body", 0.13 * bw, tuple(0.62 * a + 0.38 * b for a, b in zip(colour, core)), 11, 1),
        "Haze": ("haze", 0.22 * bw, colour, 1.0, 2),
    }

    def beam(texture, radius, rgb, light, weight, length=reach, **k):
        # (shell 0: a local streak's direction isn't normalised, so with shell 1 each came out a random cube root of its
        # length, a different one a pulse: the first stretch and its ripples ended short, at random, before)
        return dict(dict(texture=texture, burst=1, life=life, speed=STAY, streak=length / (radius * STAY), steady=True, soft=0, inherit=0,
                         shell=0, oit=weight, radius=[(0, radius), (1, radius)], color=[(t, (*rgb, a)) for t, a in held],
                         emissivity=[(0, light), (1, light)]), **k)

    # the stretches' textures (stretch_textures: their light adds up to the beam's; the first stretch's rows short, so it comes
    # in within the orb; the ends the game wraps blank: else the first stretch's end showed half its start, a bright notch)
    c = handover(ION_NEAR, ION_GRADED, ION_PIECES)
    profiles = {"line": beam_profile, "body": body_profile, "haze": haze_profile}
    # (all from the muzzle itself, as the twins: from in the orb, an Offset kept in 8 bits laid the stretches 0.2 mm aside of
    # them, a thin line past a hit; the root and the ball of light fill the mouth)
    tex = {t: stretch_textures(f"{t}_ion", f"LaserIon{t.title()}", profiles[t], c, reach) for t in profiles}
    # (and the twins': full all along, as many rows as the rest's: at a distance a texture is drawn from a smaller copy of it,
    # picked by how many of its rows a pixel spans; the same rows a metre, the same copy, so the twins still cancel)
    even_far = {t: f"{t}_long" for t in profiles}

    def ripple(texture, layer, share):   # (on the pulse's own line, in the first stretch, taking the barrel's motion as it does)
        _, radius, rgb, light, weight = LAYERS[layer]
        stage = texture.split("_")[1]
        return dict(beam(texture, radius, rgb, -share * light, weight, offset=(0, 0, INSIDE), inherit=1), fps=WAVES / interval,
                    together=True, streak=STAGES[stage][0] / (radius * STAY))
    if STAGES["near"][2][1] > ION_NEAR:
        raise Fail("the ion beam's first ripples reach past its first stretch")
    taken = ION_TAKEN

    def at_muzzle(**k):
        return dict(dict(local=True, steady=True, soft=0.03, burst=1, life=life, offset=(0, 0, -0.05 * width)), **k)
    glow = [(t, (*colour, a)) for t, a in held]
    w = width
    # (the bell's mouth filled: a ball of light in it, as wide as the mouth or the beam; crossed planes from the mouth on,
    # their middles half their length ahead of it)
    bore, mouth = ION_BORE * w, ION_MOUTH * w
    ball_key = custom("ball", "LaserBall", ball)
    lens_key = custom("lens", "LaserLens", lens)
    sheath_key = custom("crackle", "LaserCrackle", sheath)
    across, half = 0.24 * bw, 1.0 * bw

    def plane(roll):
        return at_muzzle(texture=sheath_key, disc=True, disc_angle=(90, roll, 0), fps=1, soft=0.05, offset=(0, 0, mouth - half),
                         radius=[(0, across)] * 2, thickness=[(0, half / across)] * 2, color=[(t, (*pale, a)) for t, a in held],
                         emissivity=[(0, 2.6)] * 2)
    pulse = {
            # (every stretch from the muzzle itself: no Offset, which is kept in 8 bits of its biggest part, so (0, 0, INSIDE)
            # lies 0.2 mm aside: on so bright a line enough to show past the hit, off its twin)
            **{k: v for name, (t, r, rgb, light, w) in LAYERS.items()
               for k, v in stretches(name, tex[t], c, lambda tx, length, t=t, r=r, rgb=rgb, light=light, w=w, **k: beam(tx, r, rgb, light, w, length=length, **k),
                                     reach).items()},
            **{"".join(p.title() for p in key.split("_")): ripple(key, *taken[key.split("_")[0]]) for key in RIPPLES
               if key.endswith("_near")},
            # (the haze is wider than the muzzle: it fades in over its first metre; wider, over more, up to the root's length;
            # it and the root take the barrel's motion as the beam does, not its turns)
            "HazeStart": at_muzzle(texture="haze_start", speed=STAY, shell=0, streak=1.0 * min(bw, 2.4) / (LAYERS["Haze"][1] * STAY), soft=0,
                                   offset=(0, 0, INSIDE), oit=LAYERS["Haze"][4], radius=[(0, LAYERS["Haze"][1])] * 2, local=False, inherit=1,
                                   color=[(t, (*colour, a)) for t, a in held], emissivity=[(0, -LAYERS["Haze"][3])] * 2),
            # (its root: 2.4 m, fading out; kept that long however wide: nothing takes it away past a hit)
            "Root": at_muzzle(texture="beam_fade", speed=STAY, shell=0, streak=2.4 / (0.15 * bw * STAY), offset=(0, 0, INSIDE), local=False,
                              inherit=1, radius=[(0, 0.15 * bw), (1, 0.15 * bw)], color=[(t, (*pale, a)) for t, a in held],
                              emissivity=[(0, 1.6), (1, 1.6)]),
            # (the bell's mouth filled with light (once more, the user: the oculus "at the bottom... still visibly
            # empty"): the oculus stands 2-3 cm out of the mouth, so a ball of light just ahead of it was hidden behind its curve
            # seen from below. Now a disc lying in the mouth, tilting with it, and the ball, both drawn nearer the eye by
            # CameraBias (they keep their place on screen) so the oculus can't hide them from any side)
            "Mouth": at_muzzle(texture=lens_key, disc=True, soft=0.01, offset=(0, 0, mouth), bias=0.08 * w, radius=[(0, 0.16 * w)] * 2,
                               color=[(t, (*pale, a)) for t, a in held], emissivity=[(0, 4.0)] * 2),
            "Plug": at_muzzle(texture=ball_key, soft=0.01, bias=0.12 * w, radius=[(0, max(1.0 * bore, LAYERS["Body"][1]))] * 2,
                              color=[(t, (*pale, a)) for t, a in held], emissivity=[(0, 5.0)] * 2),
            **{f"Sheath{n}": plane(roll) for n, roll in enumerate((0, 60, 120))},
            "Glow": at_muzzle(texture="soft", radius=[(0, 0.30 * w), (1, 0.30 * w)], color=glow, emissivity=[(0, 2.6), (1, 2.6)]),
            "Core": at_muzzle(texture="soft", radius=[(0, 0.11 * w), (1, 0.11 * w)], color=[(t, (*core, a)) for t, a in held], emissivity=[(0, 16), (1, 16)]),
            "Energy": at_muzzle(texture="energy", spin=True, fps=45, burst=2, radius=[(0, 0.13 * w), (1, 0.19 * w)], color=[(t, (*pale, a)) for t, a in held],
                                emissivity=[(0, 6), (1, 4)]),
    }
    return {
        "IonPulse": dict(once=life + 0.02, light=dict(range=5.0 * reach_light, intensity=round(pulse_light, 2), color=colour, life=life),
                         emitters=attached(pulse) if ION_ATTACHED else pulse),
        "IonImpact": dict(once=0.5, far=FAR, light=dict(range=6.0 * reach_light, intensity=round(26.0 * per, 2), color=colour, life=0.14), emitters={
            # (the beam taken away again beyond what it strikes: the same lines, the same light, negative: exactly)
            **{"Beyond" + name: beam(even_far[t], r, rgb, -light, wt, down=True) for name, (t, r, rgb, light, wt) in LAYERS.items()},
            "Flash": dict(texture="soft", steady=True, burst=1, life=0.12, soft=0.05, oit=3, offset=(0, 0.12 * bw, 0), radius=[(0, 0.34 * bw), (1, 0.24 * bw)],
                          color=[(0, (*core, 1)), (0.5, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 7 * per), (1, 3 * per)]),
            "Energy": dict(texture="energy", steady=True, spin=True, fps=45, burst=2, life=0.15, life_var=0.03, soft=0.05, oit=2, offset=(0, 0.12 * bw, 0),
                           radius=[(0, 0.2 * bw), (1, 0.55 * bw)], color=[(0, (*pale, 1)), (0.4, (*colour, 1)), (1, (*colour, 0))],
                           emissivity=[(0, 9 * per), (1, 5 * per)]),
            "Ring": dict(texture="ring", steady=True, disc=True, up=True, spin=True, burst=1, life=0.26, soft=0.03, oit=2, offset=(0, 0.05 * bw, 0),
                         radius=[(0, 0.1 * bw), (1, 0.9 * bw)], color=[(0, (*pale, 1)), (0.3, (*colour, 1)), (1, (*colour, 0))],
                         emissivity=[(0, 5 * per), (1, 2 * per)]),
            "Glow": dict(texture="soft", steady=True, burst=1, life=0.2, soft=0.3, oit=3, offset=(0, 0.3 * bw, 0), radius=[(0, 0.9 * bw), (1, 1.2 * bw)],
                         color=[(0, (*colour, 0.7)), (1, (*colour, 0))], emissivity=[(0, 1.8 * per), (1, 0.9 * per)]),
            "Sparks": dict(texture="weld_spark", up=True, burst=max(1, round(8 * per)), life=0.25, life_var=0.3, cone=170, speed=3.0, speed_var=1.8, streak=15,
                           size=(0.03, 0.03, 0.03), shell=0, radius=[(0, 0.0016), (1, 0.0016)], thickness=[(0, 0.2), (1, 0.2)],
                           color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 4000), (0.7, 3500), (1, 800)],
                           soft=0, oit=1),
        }),
    }


RAIL_NEAR, RAIL_GRADED, RAIL_PIECES = 4.0, 40.0, 6   # m, m, pieces: the railgun streak's stretches (handover())
RAIL_FLASH = (2, 3)   # ticks: the whole streak all there till the first, gone at the second (its first stretch lingers)


def rail_effects(colour, core, reach: float, claws=None, width: float = 1.0) -> dict:
    """The Plasma Railgun's. Its slug is the game's piercing hitscan round, so its streak is all there at once, from the muzzle along the shot.
    RailShot, each shot's muzzle effect (its -Z down the barrel): a white-hot line, a pale body and a green haze the whole
    reach, lingering near the barrel (the haze fading in over its first 2 m, not round the barrel: haze_in; the
    three lingering together with the Ion's ripples on them, the wide afterglow gone); boiling plasma wisps left in the air along it, more and bigger farther
    out; energy crackling along its first metres, motes drifting off it; with the barrel, a small flash, plasma blown out of
    the muzzle's side vents, a green light. Nothing of what runs along the shot shows for START s: the impact, a tick late at
    most, is there first to take away what's beyond the hit.
    RailImpact (facing back along the shot, at its own size): the streak's exact twin from there on, negative (a
    strip of negative light over all of it took the light of smoke and fire beyond the hit too, the user: "this ray behind
    their shots that blocks out dust and other fire effects"); the wisps of plasma left in the air near what it struck (the
    shot's own only near the muzzle: random, nothing can take them away exactly); a white-hot flash, energy, a ring, plasma
    splashing back, sparks, molten drops, a glowing hot spot, a glow, a green light.
    width (the 5 m Fixed Plasma Railgun's: its oculus 4.5x the small one's): the streak, the muzzle's flash,
    the plasma left in the air and what plays where it strikes this many times as wide (the twins too), what runs along the
    shot as long as it is; its lights reaching sqrt(width) as far.
    claws (the user: capacitor claws "holding the oculus in place with magnetic waves while the railgun fires";
    the forge's layout, ftclaws.field: the oculus and the claws' tips from where the shots leave, in the block's metres): the
    field each shot raises round the oculus (it took the place of plasma blown out of the old brake's side slits): waves
    closing in on it from the tips one after another, a glow swelling round it, each tip glowing, energy flickering across
    each tip's gap.
    again (the user: "detached from the barrel... while they fire from a moving ship"; the streak lingered where it
    was fired, 1.6 s: 100 m behind a ship at 65 m/s): along the shot in stretches (handover(), stretches(): RAIL_NEAR m with the
    barrel, the rest where it was fired from RAIL_GRADED m on, pieces between), all of it there for RAIL_FLASH ticks; then
    only the first stretch lingers, with the barrel, as the haze did along it all. The impact's twins go with
    the flash. What's left in the air near the muzzle (wisps, crackle, motes) goes with the ship (inherit 1)."""
    w = width
    reach_light = math.sqrt(width)
    STAY = 0.05                  # m/s: what stays put (a streak needs a speed)
    START = 0.025                # s: the wisps, crackle and motes left along it come in after this
    pale = tuple(0.62 * a + 0.38 * b for a, b in zip(colour, core))
    hot = tuple(0.5 * (a + b) for a, b in zip(colour, core))
    orange, red = (1.0, 0.62, 0.25), (0.9, 0.22, 0.04)
    hold, gone = RAIL_FLASH
    FLASH = gone / 60   # s: the whole streak's life

    def flash(rgb):   # (all of it at once from its first frame (its impact comes in the same frame), gone after a few)
        return [(0, (*rgb, 1)), (hold / gone, (*rgb, 1)), (1, (*rgb, 0))]

    def lingering(rgb, life):   # (the first stretch's linger, with the barrel: coming on as the flash goes, fading over its old life)
        return [(0, (*rgb, 0)), (hold / 60 / life, (*rgb, 0)), (gone / 60 / life, (*rgb, 1)), (1, (*rgb, 0))]

    def streak(texture, radius, rgb, light, weight, length, **k):   # (along the shot from the muzzle (with no Offset: kept in 8
        return dict(dict(texture=texture, burst=1, life=FLASH, speed=STAY, streak=length / (radius * STAY), steady=True, soft=0,   # bits,
                         inherit=0, shell=0, oit=weight, radius=[(0, radius), (1, radius)], color=flash(rgb),   # it'd lie aside of its twin)
                         emissivity=[(0, light), (1, light)]), **k)

    def along(length, n, **k):   # (born along the shot's first length m, left in the air with the ship: an ellipsoid that long, its front half)
        return dict(dict(burst=n, size=(0.03 * w, 0.03 * w, length), shell=0, cone=180, steady=True, inherit=1), **k)

    def wisps(name, life_s, var, **k):   # (the plasma's two puffs, each over its particle's life)
        return {name + "AB"[i]: dict(dict(texture="wisp", spin=True, together=True, first=i * WISPS, fps=round((WISPS - 1) / (life_s + var), 2),
                                          life=life_s, life_var=var), **k) for i in range(2)}

    def puffs(name, length, n, life_s, grow, light, back=False):   # (wisps of plasma left along the shot, growing as they fade;
        where = (dict(burst=n, size=(0.03 * w, length, 0.03 * w), shell=0, cone=180, up=True, steady=True, inherit=0) if back   # back:
                 else along(length, n))                                                                   # from the hit, back along it)
        return wisps(name, life_s, 0.25 * life_s, **where, speed=0.25 * w, speed_var=0.15 * w, soft=0.4, radius=[(0, grow[0] * w), (1, grow[1] * w)],
                     color=[(0, (*hot, 0)), (START / life_s, (*hot, 0)), (0.2, (*pale, 0.85)), (1, (*colour, 0))],
                     emissivity=[(0, light), (1, 0.3 * light)])

    def field(c):   # (the claws' magnetic field round the oculus, with the barrel; +Z back toward it from where the shots leave)
        zc, orb, gap_out, (tr, tz) = c["center"], c["orb"], c["reach"], c["tip"]
        gap = gap_out - orb
        out = {}
        for i in range(4):   # (waves closing in on the oculus from the tips: the ring texture's ring lies at 0.78 of a particle)
            out[f"FieldWave{i}"] = dict(texture="ring", local=True, steady=True, disc=True, spin=True, burst=1, start=round(0.16 * i, 3), life=0.34,
                                        soft=0.02, oit=2, offset=(0, 0, zc), radius=[(0, (gap_out + 0.3 * gap) / 0.78), (1, (orb + 0.1 * gap) / 0.78)],
                                        color=[(0, (*pale, 0)), (0.25, (*pale, 1)), (0.7, (*colour, 0.8)), (1, (*colour, 0))],
                                        emissivity=[(0, 7), (1, 3)])
        out["FieldShell"] = dict(texture="soft", local=True, steady=True, burst=1, life=0.95, soft=0.02, oit=2, offset=(0, 0, zc),
                                 radius=[(0, 1.15 * gap_out), (1, 1.45 * gap_out)], emissivity=[(0, 2.4), (1, 1.2)],
                                 color=[(0, (*colour, 0)), (0.15, (*colour, 0.65)), (0.6, (*colour, 0.35)), (1, (*colour, 0))])
        f = (orb + 0.5 * gap) / gap_out   # (the middle of each tip's gap, along its line in to the oculus's middle)
        for k, deg in enumerate(c["angles"]):
            ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            out[f"Tip{k}"] = dict(texture="soft", local=True, steady=True, burst=1, life=0.9, soft=0.02, oit=3, offset=(tr * ca, tr * sa, tz),
                                  radius=[(0, 0.4 * gap), (1, 0.28 * gap)], color=[(0, (*core, 1)), (0.3, (*pale, 1)), (1, (*colour, 0))],
                                  emissivity=[(0, 16), (1, 5)])
            out[f"Arc{k}"] = dict(texture="energy", local=True, steady=True, spin=True, fps=45, pps=20, life=0.12, life_var=0.05, soft=0.02, oit=2,
                                  offset=(tr * f * ca, tr * f * sa, zc - (zc - tz) * f), radius=[(0, 0.5 * gap), (1, 0.7 * gap)],
                                  color=[(0, (*pale, 1)), (0.5, (*colour, 1)), (1, (*colour, 0))], emissivity=[(0, 9), (1, 4)])
        return out
    # (the user: the streak "wider than the barrel which they come out of... thinner and more 3D, so they don't look
    # 2D, flat and like they have sharp edges": line, body, haze, afterglow 4, 10, 22, 32 cm across (were 7, 20, 64, 150; the
    # small railguns' tips are 15 cm across, their barrels 29 at most); at the muzzle a ball of light and three short crossed
    # planes of crackling energy, which don't turn to face you, as the Ion Cannon's)
    # (again, the user: it "still looks a bit flat... can we make it more rounded looking like we did with the ion
    # beam": the Ion's make-up, a white-hot line in a bright round body in a faint haze (the haze had over half the body's light
    # and twice its width, and with a wide afterglow lingered on after the line and body had gone: a flat green band); the
    # three lingering together, so it stays round as it fades; the Ion's ripples on what lingers (below))
    haze = 0.085 * w   # (the haze's half width)
    whiter = tuple(0.4 * a + 0.6 * b for a, b in zip(colour, core))   # (the body nearer white than the haze: a hot middle, as the Ion's)
    BEAM = {   # (profile, half width, colour, light, OIT weight, how long its first stretch lingers, s)
        "Line": ("line", 0.022 * w, core, 12, 3, 0.45),
        "Body": ("body", 0.05 * w, whiter, 7.0, 1, 0.5),
        "Haze": ("haze", haze, colour, 1.1, 2, 0.55),
    }
    if STAGES["rail"][2][1] > RAIL_NEAR:
        raise Fail("the railgun's ripples reach past its lingering first stretch")
    # (the stretches' textures; the haze's first stretch fading in over its first 2 m, not round the barrel, as haze_in did)
    c = handover(RAIL_NEAR, RAIL_GRADED, RAIL_PIECES)
    profiles = {"line": beam_profile, "body": body_profile, "haze": haze_profile}
    tex = {t: stretch_textures(f"{t}_rail", "LaserRail" + t.title(), profiles[t], c, reach, fade_in=2.0 if t == "haze" else 0.0)
           for t in profiles}
    ball_key = custom("ball", "LaserBall", ball)
    sheath_key = custom("crackle", "LaserCrackle", sheath)
    lit_up = [(0, (*pale, 0)), (0.1, (*pale, 1)), (0.55, (*pale, 0.8)), (1, (*pale, 0))]

    def plane(roll, across=0.045 * w, half=0.6 * w):   # (from the muzzle on, its middle half its length ahead: crossed through the shot's line)
        return dict(texture=sheath_key, local=True, steady=True, burst=1, life=0.22, disc=True, disc_angle=(90, roll, 0), fps=1, soft=0.05,
                    offset=(0, 0, -half), radius=[(0, across)] * 2, thickness=[(0, half / across)] * 2, color=lit_up, emissivity=[(0, 3.0)] * 2)

    def ripple(texture, layer, share, flashing):   # (on a layer's first stretch, as it flashes (world space, with the ship) or
        t, r, rgb, light, wt, life = BEAM[layer]     # lingers (with the barrel): taking share of its light but the strands, beads,
        how = dict(inherit=1) if flashing else dict(local=True, life=life, color=lingering(rgb, life))   # puffs running along it, negative)
        return streak(texture, r, rgb, -share * light, wt, STAGES["rail"][0], fps=round(WAVES / RAIL_WAVE_S, 2), together=True, **how)
    shot = {
        **{k: v for name, (t, r, rgb, light, wt, linger) in BEAM.items()
           for k, v in stretches(name, tex[t], c, lambda tx, length, r=r, rgb=rgb, light=light, wt=wt, **k: streak(tx, r, rgb, light, wt, length, **k),
                                 reach, linger=dict(life=linger, color=lingering(rgb, linger))).items()},
        **{name + when: ripple(f"{kind}_rail", layer, ION_TAKEN[kind][1], when == "Flash") for name, kind, layer in
           (("Strands", "strands", "Body"), ("Beads", "beads", "Line"), ("Puffs", "puffs", "Haze")) for when in ("Flash", "Linger")},
        "Plug": dict(texture=ball_key, local=True, steady=True, burst=1, life=0.22, soft=0.01, offset=(0, 0, -0.012 * w), radius=[(0, 0.045 * w)] * 2,
                     color=lit_up, emissivity=[(0, 6.0)] * 2),
        **{f"Sheath{n}": plane(roll) for n, roll in enumerate((0, 60, 120))},
        **puffs("WispsNear", 12, 20, 0.9, (0.04, 0.2), 3.5),
        "Crackle": along(8, 14, texture="energy", spin=True, fps=45, life=0.18, life_var=0.06, soft=0.1, radius=[(0, 0.06 * w), (1, 0.12 * w)],
                         color=[(0, (*pale, 0)), (START / 0.18, (*pale, 0)), (0.35, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 7), (1, 3)]),
        "Motes": along(12, 20, texture="soft", speed=0.4 * w, speed_var=0.3 * w, life=0.8, life_var=0.3, soft=0.2, radius=[(0, 0.018 * w), (1, 0.008 * w)],
                       color=[(0, (*core, 0)), (START / 0.8, (*core, 0)), (0.1, (*core, 1)), (1, (*colour, 0))], emissivity=[(0, 9), (1, 3)]),
        **muzzle_flash(colour, core, r=0.05 * w, life=0.14, jets=10, ring=(0.08 * w, 0.15 * w)),
        **(field(claws) if claws else {}),
    }
    longest = max(e["life"] + e.get("life_var", 0) for e in shot.values())
    hit = dict(steady=True, soft=0.1)
    impact = {
        # (the streak taken away again beyond the hit for its flash: its exact twin, negative, even from the hit on, as many rows
        # a metre as the stretch where it was fired)
        **{"Beyond" + name: streak(f"{t}_long", r, rgb, -light, wt, reach, down=True)
           for name, (t, r, rgb, light, wt, _) in BEAM.items()},
        # (plasma left in the air on the way in: the shot's own wisps go only 12 m from the muzzle)
        **puffs("WispsHit", 40, 24, 1.2, (0.12, 0.6), 2.6, back=True),
        "Flash": dict(hit, texture="soft", burst=1, life=0.12, oit=3, offset=(0, 0.12 * w, 0), radius=[(0, 0.55 * w), (1, 0.35 * w)],
                      color=[(0, (*core, 1)), (0.4, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 26), (1, 10)]),
        "Energy": dict(hit, texture="energy", spin=True, fps=45, burst=3, life=0.22, life_var=0.05, oit=2, offset=(0, 0.1 * w, 0),
                       radius=[(0, 0.25 * w), (1, 0.7 * w)], color=[(0, (*pale, 1)), (0.4, (*colour, 1)), (1, (*colour, 0))], emissivity=[(0, 9), (1, 4)]),
        "Ring": dict(hit, texture="ring", disc=True, up=True, spin=True, burst=1, life=0.3, soft=0.05, oit=2, offset=(0, 0.05 * w, 0),
                     radius=[(0, 0.15 * w), (1, 1.6 * w)], color=[(0, (*pale, 1)), (0.3, (*colour, 1)), (1, (*colour, 0))], emissivity=[(0, 8), (1, 2)]),
        **wisps("Splash", 0.7, 0.2, up=True, cone=120, burst=6, speed=2.0 * w, speed_var=1.0 * w, size=(0.1 * w,) * 3, shell=0.5, steady=True,
                soft=0.5, oit=2, radius=[(0, 0.12 * w), (1, 0.55 * w)], color=[(0, (*hot, 1)), (0.3, (*pale, 0.8)), (1, (*colour, 0))],
                emissivity=[(0, 5), (1, 1.2)]),
        "Sparks": dict(texture="weld_spark", up=True, burst=40, life=0.5, life_var=0.3, cone=170, speed=7.0 * w, speed_var=4.0 * w, streak=12,
                       size=(0.05 * w,) * 3, shell=0, radius=[(0, 0.002), (1, 0.002)], thickness=[(0, 0.2), (1, 0.2)],
                       color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 4000), (0.7, 3500), (1, 800)],
                       soft=0, oit=1),
        "Molten": dict(hit, texture="soft", up=True, burst=16, life=0.9, life_var=0.3, cone=150, speed=3.0 * w, speed_var=1.5 * w, size=(0.05 * w,) * 3,
                       shell=0.5, oit=2, radius=[(0, 0.02 * w), (1, 0.008 * w)], color=[(0, (*core, 1)), (0.3, (*orange, 1)), (0.7, (*red, 0.8)), (1, (*red, 0))],
                       emissivity=[(0, 14), (1, 3)]),
        "HotSpot": dict(hit, texture="soft", burst=1, life=1.6, soft=0.5, oit=2, offset=(0, 0.03 * w, 0), radius=[(0, 0.3 * w), (1, 0.18 * w)],
                        color=[(0, (*core, 1)), (0.25, (*orange, 1)), (0.6, (*red, 0.8)), (1, (0.4, 0.04, 0.0, 0))], emissivity=[(0, 6), (1, 2)]),
        "Glow": dict(hit, texture="soft", burst=1, life=0.45, soft=0.4, oit=3, offset=(0, 0.4 * w, 0), radius=[(0, 1.4 * w), (1, 1.9 * w)],
                     color=[(0, (*colour, 0.7)), (1, (*colour, 0))], emissivity=[(0, 2.2), (1, 0.9)]),
    }
    return {
        "RailShot": dict(once=round(longest + 0.05, 3), far=FAR, light=dict(range=10.0 * reach_light, intensity=60.0, color=colour, life=0.25),
                         emitters=shot),
        "RailImpact": dict(once=round(longest + 0.2, 3), far=FAR, light=dict(range=10.0 * reach_light, intensity=80.0, color=colour, life=0.35),
                           emitters=impact),
    }


def drill_effects(colour, core, reach: float, cuts) -> dict:
    """The Mk5 L.A.S.E.R Drill's (v2, the user: "a plasma styled laser beam effect, as well as a removal effect for
    when terrain is destroyed ... so it doesn't just look like the terrain is vanishing into thin air, but rather looks like it is
    being atomized and absorbed by the laser").
    LaserDrillBeam, while the drill runs (its activation effect, looping, at its oculus, its -Z along the barrel): a white-hot
    line in a blue haze, boiling plasma, energy and motes streaming out along it, all stopping at the first surface the camera
    sees (a stream: STREAM_SPEED; v3, the user: "do the drill beam too": it was drawn its whole reach, showing past
    what it met), wisps peeling off near the oculus, a soft glow where it touches; at the oculus a ball of plasma, a glow, a
    white-hot core, energy licking round it; a flickering blue light.
    LaserDrillAtomize, where each cut is made (the drill's mined-voxel effect: at the contact, its -Z along the view; spawned
    there and not moved, so all of it bursts as it starts): the face over the cut lit and crackling, a ring of light on the
    cut's edge closing in on the beam's point, sparks and motes torn off the face and drawn in with vapour, a white-hot core
    gathering there, then drawn up the beam toward the drill; all on the face and in front of it (v3). cuts: (radius, how deep
    its middle is) for each click's cut (DrillToolComponent.GetShapeArgs): the edge is between where the two meet the face.
    LaserDrillContact: a flicker at the oculus while it cuts grids, plants or characters (looping: the game won't load a
    drill whose contact effects play once)."""
    life = 0.16
    SLOW = STREAM_SLOW

    def mix(t):
        return tuple((1 - t) * a + t * b for a, b in zip(colour, core))
    pale, hot, plasma = mix(0.5), mix(0.65), mix(0.3)

    def held(rgb):
        return [(0, (*rgb, 0)), (0.5, (*rgb, 1)), (1, (*rgb, 0))]

    def on(**k):   # (on the drill, moving with it)
        return dict(dict(local=True, steady=True, soft=0, shell=0, pps=2 / life, life=life), **k)

    def wisps(name, life_s, var, **k):   # (the plasma's two puffs, each over its particle's life)
        return {name + "AB"[i]: dict(dict(texture="wisp", steady=True, spin=True, together=True, first=i * WISPS,
                                          fps=round((WISPS - 1) / (life_s + var), 2), life=life_s, life_var=var), **k) for i in range(2)}
    beam_fx = { # (in stations: moving as one piece)
        **stations("Line", stream("seg_line", 0.008, core, 9, 3, reach)),
        **stations("Haze", stream("seg_haze", 0.08, colour, 1.2, 2, reach)),
        # (its root, with the drill: the stream comes in from 0.15 m out)
        "LineRoot": stream_root("seg_root_line", 0.008, core, 9, 3, life),
        "HazeRoot": stream_root("seg_root_haze", 0.08, colour, 1.2, 2, life),
        # (boiling plasma, energy and motes streaming out along it)
        **stations("Plasma", flying(texture="plasma", fps=24, speed=SLOW, life=reach / SLOW, pps=110, streak=0.5 / (0.028 * SLOW),
                                    radius=[(0, 0.022), (0.2, 0.028), (1, 0.034)], color=stream_out(plasma, end=colour),
                                    emissivity=[(0, 4), (1, 2.5)]), STATION_GAP_SLOW),
        **stations("Energy", flying(texture="energy", fps=45, speed=SLOW, life=reach / SLOW, pps=48, streak=0.35 / (0.04 * SLOW),
                                    radius=[(0, 0.03), (1, 0.05)], color=stream_out(pale, end=colour), emissivity=[(0, 4), (1, 2.5)]),
                   STATION_GAP_SLOW),
        **stations("Motes", flying(texture="soft", pps=20, speed=SLOW, life=reach / SLOW, oit=2, radius=[(0, 0.014), (1, 0.009)],
                                   color=stream_out(core, end=colour), emissivity=[(0, 7), (1, 3)]), STATION_GAP_SLOW),
        # (peeling off near the oculus: drifting out slowly, trailing as it turns)
        **wisps("Wisps", 0.4, 0.0, **flying(speed=4.0, pps=40, cone=6, soft=0.3, radius=[(0, 0.03), (1, 0.12)],
                                            emissivity=[(0, 3), (1, 1.2)],
                                            color=[(0, (*hot, 0)), (0.15, (*hot, 0.8)), (0.5, (*colour, 0.6)), (1, (*colour, 0))])),
        # (a soft glow where it touches)
        **surface_spot("Touch", 0.1, pale, 4.5, 0.2, 0.08, reach),
        # (at the oculus's front)
        "Ball": on(texture="plasma", fps=20, spin=True, pps=12, soft=0.03, radius=[(0, 0.05), (1, 0.055)], color=held(hot),
                   emissivity=[(0, 6), (1, 6)]),
        "Glow": on(texture="soft", soft=0.03, radius=[(0, 0.07), (1, 0.07)], color=held(colour), emissivity=[(0, 2.6), (1, 2.6)]),
        "Core": on(texture="soft", soft=0.03, radius=[(0, 0.022), (1, 0.022)], color=held(core), emissivity=[(0, 14), (1, 14)]),
        "Licks": on(texture="energy", soft=0.03, spin=True, fps=45, pps=24, life=0.12, life_var=0.03, radius=[(0, 0.03), (1, 0.045)],
                    color=[(0, (*pale, 0)), (0.2, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 3)]),
    }

    # ---- each cut (v3, the user, circling the hole a cut leaves: "play an effect on that sphere radius that makes
    # it look like the voxels are being ionized and absorbed by the drill beam"). All of it on the rock's face over the cut and
    # in front of it, so it shows at once: the cut's sphere lies mostly inside the rock (its middle 0.35-0.5 m in), where v2's
    # motes were born, hidden till the hole showed. The face over the cut lights up and crackles; a ring of light on the cut's
    # edge closes in on the beam's point; sparks and motes come off the face and are drawn into it (from the rim, and from a low
    # band above the face: all as far out, so they arrive together; going on past it, they go into the rock, unseen); vapour
    # with them; what's gathered glows at the beam's point, then is drawn up the beam toward the drill.
    (r0, p0), (r1, p1) = sorted(cuts)
    rim = 0.5 * (math.sqrt(r0 ** 2 - p0 ** 2) + math.sqrt(r1 ** 2 - p1 ** 2))   # (where the cut's sphere meets the face)
    T = 0.45                                                                       # s: drawn into the beam's point
    RING = 0.775                                                                   # (the ring texture's ring: a share of its radius)

    def burst(**k):   # (where it's cut, left there)
        return dict(dict(steady=True, soft=0.08, oit=2), **k)

    def drawn(n, r, low, high, t, start=0.0, **k):   # (born r out round the beam's point, low to high degrees above the face,
        a = r / t ** 2                               # flying into it from half their mean speed, there at t)
        return burst(**dict(dict(burst=n, start=start, life=t + 0.04, size=(-r,) * 3, shell=0, inner=180 - 2 * high, cone=2 * (high - low),
                                 speed=0.5 * r / t, accel=[(0, a), (1, a)]), **k))

    def ion(**k):   # (a mote of it: flaring up as it's torn off, white-hot to blue as it goes in)
        return dict(dict(texture="soft", color=[(0, (*core, 0)), (0.08, (*core, 1)), (0.7, (*pale, 1)), (1, (*colour, 0))]), **k)
    vapour = dict(soft=0.4, radius=[(0, 0.28), (0.5, 0.42), (1, 0.2)], emissivity=[(0, 2.2), (1, 1.2)],
                  color=[(0, (*hot, 0)), (0.15, (*hot, 0.7)), (0.6, (*colour, 0.5)), (1, (*colour, 0))])
    atomize = {
        "Flash": burst(texture="soft", burst=1, life=0.12, offset=(0, 0, 0.15), radius=[(0, 0.45), (1, 0.75)],
                       color=[(0, (*core, 1)), (1, (*pale, 0))], emissivity=[(0, 10), (1, 3)]),
        # (the face over the cut lit up, crackling)
        "Glow": burst(texture="soft", burst=1, life=0.55, soft=0.06, offset=(0, 0, 0.06), radius=[(0, 1.15 * rim), (1, 0.55 * rim)],
                      color=[(0, (*colour, 0)), (0.08, (*colour, 0.6)), (0.6, (*colour, 0.35)), (1, (*colour, 0))], emissivity=[(0, 3.2), (1, 1.6)]),
        **{name: burst(texture="energy", spin=True, fps=45, burst=n, start=at, life=0.3, life_var=0.1, size=(r * rim, r * rim, 0.04), shell=1,
                       offset=(0, 0, 0.05), radius=[(0, 0.09), (1, 0.16)], color=[(0, (*pale, 0)), (0.15, (*pale, 1)), (1, (*colour, 0))],
                       emissivity=[(0, 10), (1, 5)])
           for name, n, at, r in (("Crackle", 60, 0.0, 1.0), ("Crackle2", 40, 0.12, 0.7))},   # (a second flicker as it's drawn in)
        "Arcs": burst(texture="weld_spark", steady=False, soft=0, oit=1, burst=36, life=0.16, life_var=0.08, size=(-rim, -rim, -0.04), shell=1,
                      cone=360, offset=(0, 0, 0.05), speed=1.6, speed_var=0.8, streak=10, radius=[(0, 0.0016), (1, 0.0014)],
                      thickness=[(0, 0.2), (1, 0.2)], color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))],
                      emissivity=[(0, 3500), (0.7, 3000), (1, 700)]),
        # (the cut's edge: a ring of light on the face, closing in on the beam's point)
        "Rim": burst(texture="ring", disc=True, spin=True, burst=1, life=T + 0.1, offset=(0, 0, 0.03),
                     radius=[(0, rim / RING), (0.25, rim / RING), (1, 0.06)],
                     color=[(0, (*core, 0)), (0.05, (*core, 1)), (0.3, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 12), (0.3, 9), (1, 4)]),
        "RimSparks": drawn(110, rim, 1, 3, T, **ion(streak=2.0, radius=[(0, 0.02), (1, 0.012)], emissivity=[(0, 14), (1, 8)])),
        # (the rock, ionized, torn off the face and drawn into the beam's point: a wave from the cut's edge, one from nearer in)
        "Ions": drawn(180, rim, 5, 35, T, **ion(streak=2.5, life_var=0.03, radius=[(0, 0.018), (1, 0.01)], emissivity=[(0, 12), (1, 7)])),
        "IonsIn": drawn(120, 0.65 * rim, 4, 30, 0.8 * T, start=0.08, **ion(streak=2.5, radius=[(0, 0.016), (1, 0.01)], emissivity=[(0, 12), (1, 7)])),
        **{"Vapour" + "AB"[i]: drawn(4, 0.85 * rim, 6, 26, 0.6, **dict(vapour, texture="wisp", steady=True, spin=True, together=True,
                                                                         first=i * WISPS, fps=round((WISPS - 1) / 0.64, 2)))
           for i in range(2)},
        # (gathered at the beam's point, in front of the face)
        "Core": burst(texture="soft", burst=1, life=0.9, soft=0.1, offset=(0, 0, 0.12), radius=[(0, 0.08), (0.45, 0.32), (0.8, 0.16), (1, 0.05)],
                      color=[(0, (*core, 0.6)), (0.45, (*core, 1)), (0.75, (*pale, 0.8)), (1, (*colour, 0))], emissivity=[(0, 6), (0.45, 18), (1, 4)]),
        "Swirl": burst(texture="energy", burst=4, spin=True, fps=45, life=0.5, life_var=0.05, offset=(0, 0, 0.14),
                       radius=[(0, 0.55), (0.6, 0.3), (1, 0.12)], color=[(0, (*pale, 0)), (0.2, (*pale, 1)), (1, (*colour, 0))],
                       emissivity=[(0, 6), (1, 4)]),
        # (then drawn up the beam toward the drill: waiting in the glow, then speeding off along +Z)
        "Rise": burst(texture="soft", burst=120, life=0.95, life_var=0.12, offset=(0, 0, 0.12), size=(0.08,) * 3, shell=1, back=True, cone=14,
                      speed=0, accel=[(0, 0), (0.4, 0), (0.48, 28), (1, 28)], streak=5, radius=[(0, 0.016), (1, 0.009)],
                      color=[(0, (*core, 0)), (0.42, (*core, 0)), (0.5, (*core, 1)), (1, (*pale, 0))], emissivity=[(0, 14), (1, 7)]),
    }
    return {
        "LaserDrillBeam": dict(loop=1.0, light=dict(range=3.0, intensity=10.0, color=colour, life=1.0, pulse=(9, 0.2, 23, 0.1)), emitters=beam_fx),
        "LaserDrillAtomize": dict(once=1.15, far=300, light=dict(range=4.5, intensity=24.0, color=colour, life=0.45), emitters=atomize),
        "LaserDrillContact": dict(loop=0.5, light=dict(range=2.0, intensity=8.0, color=colour, life=0.5, pulse=(12, 0.3, 27, 0.15)), emitters={
            "Flicker": on(texture="soft", soft=0.03, pps=16, life=0.1, radius=[(0, 0.05), (1, 0.03)],
                          color=[(0, (*core, 1)), (1, (*colour, 0))], emissivity=[(0, 10), (1, 4)]),
            "Energy": on(texture="energy", soft=0.03, spin=True, fps=45, pps=18, life=0.14, radius=[(0, 0.03), (1, 0.06)],
                         color=[(0, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 6), (1, 3)]),
        }),
    }


def hann(v: float) -> float:
    """A soft window along a segment (0 at its ends, 1 at its middle): two of them half a length apart add up to one."""
    return math.sin(math.pi * v) ** 2


SEGMENT_ROWS = 64
custom("seg_line", "LaserSegLine", lambda: lit(beam_profile, hann, h=SEGMENT_ROWS, blank=(0, SEGMENT_ROWS - 1)))
custom("seg_haze", "LaserSegHaze", lambda: lit(haze_profile, hann, h=SEGMENT_ROWS, blank=(0, SEGMENT_ROWS - 1)))

# ---- beams that stop where they meet something (the user: "lets try not to let that happen with projectiles"): a
# stream of short segments flying out of the tool (world space), each going out where it meets the first surface the camera
# sees. The game's particle collisions test a particle's depth against the screen's, up to 2 m behind it, so at most 2 m a
# frame; a stopped streak has no length. Four segments overlap everywhere, their soft ends (a Hann window along) adding up to
# an even beam. What the camera can't see doesn't stop it: a surface hidden behind another, or more than 2 m behind the one
# it sees. Turning the tool bent the stream (its far end 0.18 s old) until it was split into stations (stations(), below).
STREAM_SPEED = 80.0              # m/s: the beam's segments (2 m a frame at 40 fps)
STREAM_SEG = 0.6                 # m: a segment (a streak: radius x speed x streak long, ahead of its particle)
STREAM_GAP = STREAM_SEG / 4      # m between them: four overlap everywhere (a lower particle quality, emitting fewer, leaves
#                                  two: as even, dimmer)
STREAM_SLOW = 40.0               # m/s: what flows out slower along it (plasma, energy, motes)

# ---- the beams in one piece (the user: the drill's and grinder's beams "are segmented strangely when it moves...
# so the beams moves cleanly as 1 piece"). A stream's particles keep the line they were fired along: each frame's are a
# straight piece, set aside from the next as the tool turns (17 cm at 10 m, turning 1 rad/s), the whole bending behind the
# turn. Local particles would turn with the tool but can't collide (the test takes their positions as world ones). So each
# layer is split into stations along the beam (stations()): each fires the whole stream from the oculus (it stops where the
# beam would) but shows it only on its own stretch, a tent from the station before to the one after (they add up to one),
# and its particles take its own motion (inherit 1: an emitter's Offset moves its transform), so they move as the beam does
# there. Turning, a stretch leans about its station by the turn since its particles were fired (at 15 m, 11 degrees at 1
# rad/s); on their way out they run ahead of the beam, so at the edge of something small a stretch beyond it can show or go
# a few frames early while turning fast.
BEAM_TILT = 1 / 255   # the beams run this far toward +X and +Y for each metre along -Z (0.32 degrees): an Offset's other
#                       parts are kept as a 255th of its biggest (kept()), so stations on this line are kept exactly
BEAM_DIR = tuple(c / math.sqrt(1 + 2 * BEAM_TILT ** 2) for c in (BEAM_TILT, BEAM_TILT, 1.0))   # (written: the game mirrors
#                                                                       a slanted Direction's Z, se2 particle notes)
STATION_GAP = 0.5     # m between a beam layer's stations (as near as fits)
STATION_GAP_SLOW = 0.75   # those of what flows out slower


def beam_point(d: float) -> tuple:
    """d m out along the beams, as an Offset the game keeps exactly (d a half float)."""
    return (d * BEAM_TILT, d * BEAM_TILT, -d)


def flying(**k):
    """Flying out of the tool (world space, taking its motion), stopping where it meets the first surface the camera sees."""
    return dict(dict(local=False, collide=True, bounce=0.001, inherit=1, steady=True, soft=0, shell=0, cone=0, size=(0, 0, 0),
                     dir=BEAM_DIR), **k)


def _value_at(points, t: float) -> float:
    for (t0, a), (t1, b) in zip(points, points[1:]):
        if t <= t1:
            return a + (b - a) * (t - t0) / (t1 - t0) if t1 > t0 else b
    return points[-1][1]


def _colour_at(points, t: float):
    """A colour curve at t as the GPU blends it (each key decoded from sRGB and times its alpha): (sRGB rgb, alpha)."""
    for (t0, c0), (t1, c1) in zip(points, points[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
            break
    else:
        (t0, c0), (t1, c1), f = points[-2], points[-1], 1.0
    a = (1 - f) * c0[3] + f * c1[3]
    if a <= 0:
        return tuple(c1[:3]), 0.0
    return tuple(srgb(((1 - f) * lin(x0) * c0[3] + f * lin(x1) * c1[3]) / a) for x0, x1 in zip(c0[:3], c1[:3])), a


def stations(name: str, e: dict, gap: float = STATION_GAP) -> dict:
    """A flying layer (one colour, radius and emissivity curve over its flight) as stations about gap m apart along the
    beam: <name>00, 01, ... Each is born at the oculus (a negative size as far back as its Offset is out), flies the layer's
    whole way, and is seen only on its stretch, sized only there (none drawn on its way out); its colour, radius and light
    are the layer's at its station."""
    v = e["speed"]
    end = v * e["life"]
    n = max(2, round(end / gap))
    at = [half(end * k / n) for k in range(n + 1)]
    out = {}
    for k in range(n):   # (none at the far end: all faded there)
        c, lo, hi = at[k], at[k - 1] if k else 0.0, at[k + 1]
        rgb, a = _colour_at(e["color"], c / end)
        if a <= 0:
            continue
        r, light = _value_at(e["radius"], c / end), _value_at(e["emissivity"], c / end)
        f0, f1 = lo / hi, c / hi
        if k == 0:
            colour, radius = [(0, (*rgb, a)), (1, (*rgb, 0))], [(0, r), (1, r)]
        elif k == 1:
            colour, radius = [(0, (*rgb, 0)), (f1, (*rgb, a)), (1, (*rgb, 0))], [(0, r), (1, r)]
        else:
            colour = [(0, (*rgb, 0)), (f0, (*rgb, 0)), (f1, (*rgb, a)), (1, (*rgb, 0))]
            radius = [(0, 0.0), (f0 - min(0.02, f0 / 2), 0.0), (f0, r), (1, r)]
        back = -half(c * math.sqrt(1 + 2 * BEAM_TILT ** 2))
        out[f"{name}{k:02d}"] = dict(e, life=hi / v, offset=beam_point(c) if k else (0, 0, 0), size=(back,) * 3 if k else (0, 0, 0),
                                     color=colour, radius=radius, emissivity=[(0, light), (1, light)])
    return out


def stream_out(rgb, a=1.0, end=None):
    """All of it as it leaves the tool, gone at its reach."""
    end = end or rgb
    return [(0, (*rgb, a)), (0.8, (*end, a * 0.85)), (1, (*end, 0))]


def stream(texture, radius, rgb, light, weight, reach, a=1.0):
    """A beam's line or haze as a stream of segments (texture: seg_line or seg_haze), its segments' heads reaching reach."""
    each = light * 2 * STREAM_GAP / STREAM_SEG   # (SEG / GAP soft windows over each point add up to half as many)
    return flying(texture=texture, speed=STREAM_SPEED, life=(reach - STREAM_SEG) / STREAM_SPEED, pps=STREAM_SPEED / STREAM_GAP,
                  streak=STREAM_SEG / (radius * STREAM_SPEED), oit=weight, radius=[(0, radius), (1, radius)],
                  color=stream_out(rgb, a), emissivity=[(0, each), (1, each)])


# ---- a stream's root (the user: the drill's and grinder's beams "are detached from the oculus as well when they
# fire"): a stream's first segment is born a gap out (a particle is placed as far on as its age at birth, (1 + i) / pps) and
# fades in over its first half, so its light came in from 0.15 m to 0.6 m out: a dark gap after the oculus's glow. A short
# streak with the tool fills it, fading out as the stream comes in (their sum the beam's light).
ROOT_LEN = STREAM_SEG + STREAM_GAP   # m: past this the stream's segments overlap fully


def stream_ramp(z: float) -> float:
    """How much of a stream's light there is z m from where it leaves (its segments' soft windows from a gap out on)."""
    return sum(hann((z - STREAM_GAP * i) / STREAM_SEG) for i in range(1, 9) if 0 <= z - STREAM_GAP * i <= STREAM_SEG) * 2 * STREAM_GAP / STREAM_SEG


custom("seg_root_line", "LaserSegRootLine", lambda: lit(beam_profile, lambda v: max(0.0, 1 - stream_ramp(v * ROOT_LEN)), h=256, blank=(255,)))
custom("seg_root_haze", "LaserSegRootHaze", lambda: lit(haze_profile, lambda v: max(0.0, 1 - stream_ramp(v * ROOT_LEN)), h=256, blank=(255,)))


def stream_root(texture, radius, rgb, light, weight, life):
    """A stream's root (texture: seg_root_line or seg_root_haze; its radius, colour, light and OIT weight the stream's), with the
    tool, along the stream's own line (BEAM_DIR), lit over a held life of its own (two at once, adding up to one)."""
    return dict(texture=texture, local=True, steady=True, soft=0, shell=0, pps=2 / life, life=life, dir=BEAM_DIR, speed=0.05,
                streak=ROOT_LEN / (radius * 0.05), oit=weight, radius=[(0, radius), (1, radius)], emissivity=[(0, light), (1, light)],
                color=[(0, (*rgb, 0)), (0.5, (*rgb, 1)), (1, (*rgb, 0))])


def surface_twin(name, lit, band):
    """A layer and its dark twin, alike but for the twin's soft-particle fade (within about band m of what's behind it): seen
    only where they meet a surface. Nothing random in either (no cone, size, spin, varied life: each emitter has its own random
    numbers), so the two are the same particles, and stop at the same place."""
    return {name: dict(lit, soft=0.02), name + "Twin": dict(lit, soft=band / 0.3, emissivity=[(t, -e) for t, e in lit["emissivity"]])}


def surface_spot(name, radius, rgb, light, band, gap, reach, a=0.12, speed=30.0):
    """Round soft glows flying out along the beam gap apart, each with its dark twin: seen only within about band m of the
    surface the beam meets. Faint (a) and bright (light / a): the game's transparency averages what overlaps by alpha, so the
    pairs add little alpha where they cancel."""
    return surface_twin(name, flying(texture="soft", speed=speed, life=reach / speed, pps=speed / gap, oit=2,
                                     radius=[(0, radius), (1, radius)], color=[(0, (*rgb, a)), (1, (*rgb, a))],
                                     emissivity=[(0, light / a), (1, light / a)]), band)


def grinder_effects(colour, core, hot, reach: float) -> dict:
    """The Mk5 L.A.S.E.R Grinder's (the user: "a MK5 laser grinder, that shoots a beam that looks like is ionizing and
    absorbing the thing it is grinding, similarly to the laser drill effects we did"; v2: its reach 15 m, from its oculus).
    v3 (the user: its beam "doesn't stop at its target... the effect continues to play through blocks"): nothing
    is drawn the beam's length, nor born out along it: the beam is a stream (STREAM_SPEED), stopping at the first surface the
    camera sees; the hot spot, sparks and vapour fly out with it, each with a dark twin (surface_twin), and stop there too.
    LaserGrinderBeam (its activation effect: from the trigger's press until it first grinds): a white-hot line in a blue haze,
    plasma and energy streaming out along it, wisps peeling off near the oculus; at the oculus a ball of plasma, a glow, a
    white-hot core, energy licking round it; a soft glow where it touches; a flickering blue light.
    LaserGrinderGrind (its primary action, while it grinds; the game stops the first as this starts and doesn't start it again
    while the trigger is held): the same beam, its haze thicker; where it meets what it grinds a hot spot (white-hot in an
    orange glow in a blue haze of ions), sparks and hot vapour glancing off it; a brighter light.
    LaserGrinderContact (its damaging-entity effect: grinding a character; looping): a flicker at the oculus."""
    life = 0.16
    V, SLOW = STREAM_SPEED, STREAM_SLOW

    def mix(t, a=colour, b=core):
        return tuple((1 - t) * x + t * y for x, y in zip(a, b))
    pale, plasma, glowing = mix(0.5), mix(0.3), mix(0.45, hot, core)

    def held(rgb, a=1.0):
        return [(0, (*rgb, 0)), (0.5, (*rgb, a)), (1, (*rgb, 0))]

    def on(**k):   # (on the grinder, moving with it)
        return dict(dict(local=True, steady=True, soft=0, shell=0, pps=2 / life, life=life), **k)

    out = stream_out
    twin = surface_twin

    def spot(name, radius, rgb, light, band, gap, a=0.12, speed=30.0):
        return surface_spot(name, radius, rgb, light, band, gap, reach, a, speed)

    def spot_core(name, radius, rgb, light, band, a=0.12):
        """The same of the beam's white-hot line: a short bright stub where it meets something."""
        return twin(name, stream("seg_line", radius, rgb, light / a, 2, reach, a), band)

    def glancing(name, bounce, band, a=0.12, **k):
        """Flying out with the beam and glancing off what it meets (speed times bounce, the way the surface turns it), each
        with its dark twin: seen only within band m of the surface."""
        e = flying(**dict(dict(speed=V, bounce=bounce, life=reach / V + 0.02, oit=2), **k))
        e["color"] = [(t, (*rgb, alpha * a)) for t, (*rgb, alpha) in e["color"]]
        e["emissivity"] = [(t, v / a) for t, v in e["emissivity"]]
        return twin(name, e, band)

    def wisps(name, life_s, **k):   # (the plasma's two puffs, each over its particle's life)
        return {name + "AB"[i]: dict(dict(texture="wisp", steady=True, together=True, first=i * WISPS, fps=round((WISPS - 1) / life_s, 2),
                                          life=life_s), **k) for i in range(2)}

    def beam_layers(haze):
        return { # (in stations: moving as one piece)
            **stations("Line", stream("seg_line", 0.006, core, 9, 3, reach)),
            **stations("Haze", stream("seg_haze", haze, colour, 1.2, 2, reach)),
            # (its root, with the grinder: the stream comes in from 0.15 m out)
            "LineRoot": stream_root("seg_root_line", 0.006, core, 9, 3, life),
            "HazeRoot": stream_root("seg_root_haze", haze, colour, 1.2, 2, life),
            # (boiling plasma and energy streaming out along it)
            **stations("Plasma", flying(texture="plasma", fps=24, speed=SLOW, life=reach / SLOW, pps=110, streak=0.45 / (0.02 * SLOW),
                                        radius=[(0, 0.016), (0.2, 0.02), (1, 0.026)], color=out(plasma, end=colour),
                                        emissivity=[(0, 4), (1, 2.5)]), STATION_GAP_SLOW),
            **stations("Energy", flying(texture="energy", fps=45, speed=SLOW, life=reach / SLOW, pps=48, streak=0.3 / (0.03 * SLOW),
                                        radius=[(0, 0.022), (1, 0.04)], color=out(pale, end=colour), emissivity=[(0, 4), (1, 2.5)]),
                       STATION_GAP_SLOW),
            **stations("Motes", flying(texture="soft", pps=16, speed=SLOW, life=reach / SLOW, oit=2, radius=[(0, 0.011), (1, 0.007)],
                                       color=out(core, end=colour), emissivity=[(0, 7), (1, 3)]), STATION_GAP_SLOW),
            # (peeling off near the oculus: drifting out slowly, trailing as it turns)
            **wisps("Wisps", 0.4, **flying(speed=4.0, pps=30, cone=6, soft=0.3, radius=[(0, 0.024), (1, 0.09)],
                                           emissivity=[(0, 2.6), (1, 1.1)],
                                           color=[(0, (*pale, 0)), (0.15, (*pale, 0.7)), (0.5, (*colour, 0.5)), (1, (*colour, 0))])),
            # (at the oculus's front)
            "Ball": on(texture="plasma", fps=20, spin=True, pps=12, soft=0.01, radius=[(0, 0.03), (1, 0.034)], color=held(pale),
                       emissivity=[(0, 6), (1, 6)]),
            "Glow": on(texture="soft", soft=0.01, radius=[(0, 0.06), (1, 0.06)], color=held(colour), emissivity=[(0, 2.6), (1, 2.6)]),
            "Core": on(texture="soft", soft=0.01, radius=[(0, 0.015), (1, 0.015)], color=held(core), emissivity=[(0, 14), (1, 14)]),
            "Licks": on(texture="energy", soft=0.01, spin=True, fps=45, pps=24, life=0.12, life_var=0.03, radius=[(0, 0.022), (1, 0.034)],
                        color=[(0, (*pale, 0)), (0.2, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 3)]),
        }

    idle = {**beam_layers(0.06), **spot("Touch", 0.08, pale, 4.5, 0.18, 0.08)}
    grind = {
        **beam_layers(0.075),
        # (the hot spot where it meets what it grinds: white-hot in an orange glow in a haze of ions)
        **spot_core("SpotCore", 0.035, core, 12, 0.12),
        **spot("SpotHot", 0.14, hot, 6, 0.26, 0.1),
        **spot("SpotIons", 0.26, pale, 2.6, 0.45, 0.18),
        # (what it grinds torn off: sparks and hot vapour glancing off the spot, the way its surface turns them)
        **glancing("Sparks", 0.35, 0.3, texture="weld_spark", steady=False, oit=1, pps=90, streak=8, radius=[(0, 0.0018), (1, 0.0015)],
                   thickness=[(0, 0.2), (1, 0.2)], color=[(0, (*core, 1)), (0.6, (*hot, 1)), (1, (*hot, 1))],
                   emissivity=[(0, 3500), (1, 3500)]),
        **glancing("Vapour", 0.2, 0.5, texture="soft", pps=70, radius=[(0, 0.03), (1, 0.05)],
                   color=[(0, (*hot, 1)), (0.5, (*glowing, 1)), (1, (*pale, 1))], emissivity=[(0, 9), (1, 7)]),
    }
    return {
        "LaserGrinderBeam": dict(loop=1.0, light=dict(range=2.5, intensity=8.0, color=colour, life=1.0, pulse=(9, 0.2, 23, 0.1)),
                                 emitters=idle),
        "LaserGrinderGrind": dict(loop=1.0, light=dict(range=3.0, intensity=12.0, color=colour, life=1.0, pulse=(11, 0.3, 27, 0.15)),
                                  emitters=grind),
        "LaserGrinderContact": dict(loop=0.5, light=dict(range=2.0, intensity=8.0, color=colour, life=0.5, pulse=(12, 0.3, 27, 0.15)), emitters={
            "Flicker": on(texture="soft", soft=0.01, pps=16, life=0.1, radius=[(0, 0.04), (1, 0.025)],
                          color=[(0, (*core, 1)), (1, (*colour, 0))], emissivity=[(0, 10), (1, 4)]),
            "Energy": on(texture="energy", soft=0.01, spin=True, fps=45, pps=18, life=0.14, radius=[(0, 0.025), (1, 0.05)],
                         color=[(0, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 6), (1, 3)]),
        }),
    }


BOLT_NEAR, BOLT_GRADED, BOLT_PIECES = 1.5, 30.0, 6   # m, m, pieces: the laser gatling bolt's stretches (handover())
BOLT_FLASH = (1, 2.5)   # ticks: the whole bolt all there till the first, gone at the second (its first stretch lingers)


def photon_effects(colour, core, reach: float) -> dict:
    """The Laser Gatling's: each shot a blue flash at the muzzle and a bolt of light along the shot to its reach, all of it at
    once: a white-hot line, a pale body, a blue glow, flashing and gone within a fifth of a second. Where it strikes a small
    blue burst, and the bolt is taken away beyond it: the impact (facing back along the shot, at its own size: write_visuals)
    draws its exact twin from there on, negative. Nothing along the shot shows for START s: the impact, a tick late at most, is
    there first.
    (the user: "this ray behind their shots that blocks out dust and other fire effects": till then a photon flew
    to its reach (v14-v15: a ball, twisting strands, a flicker, a halo), taken away beyond what it struck by a strip of
    negative light over the rest of its way, which took the light of smoke and fire under it too. Something flying can't be
    cut at its hit any other way without a script; a bolt there all at once can, by its twin.)
    (the user: they "are a bit wider than the barrel and have sharp edges around them, lets make them look more 3D
    and make them a little thinner looking to match the width of the barrel": two fifths narrower, the body round, and the
    glow, wider than the barrel, fading in over its first 0.6 m where it began square across the muzzle (its own texture,
    ROWS rows; its twin's even one has as many, so the two still cancel beyond a hit). The line and body still start at the
    muzzle: faded in too, they looked detached from it.)
    (again, the user: "still wider than its barrel and looks 2D and flat not rounded and 3D": all of it within
    the gun's 13.8 cm front (line, body, glow 2.2, 6.4, 13.2 cm across; the glow was 30); the body dimmer, so its round light
    shows from its middle out (at 10 the game's tone curve made it a flat white band), the glow gone with it, not after;
    at the emitter a ball of light, round from any side, and three short crossed planes of crackling energy, which don't
    turn to face you, as the Ion Cannon's.)
    (once more, the user: "detached from the barrel... while they fire from a moving ship": the bolt stayed where
    it was fired for 0.14 s, 9 m behind a ship at 65 m/s: along the shot in stretches (handover(), stretches(): BOLT_NEAR m
    with the gun, the rest where it was fired from BOLT_GRADED m on, pieces between), all of it there from its first frame for
    BOLT_FLASH ticks (its impact comes in the same frame); its first stretch lingering with the gun as the whole bolt did.)"""
    STAY = 0.05                  # m/s: it stays put (a streak needs a speed)
    pale = tuple(0.5 * (a + b) for a, b in zip(colour, core))
    hold, gone = BOLT_FLASH
    FLASH = gone / 60
    BOLT = {   # (profile, its twin's texture; half width, colour, light, OIT weight, how long its first stretch lingers, s)
        "Line": ("line", "line_long", 0.011, core, 24, 3, 0.10),
        "Body": ("body", "body_long", 0.032, pale, 4.5, 1, 0.13),
        "Glow": ("haze", "haze_long", 0.066, colour, 3.0, 2, 0.14),
    }
    # (the stretches' textures; the glow, wider than the barrel, fading in over its first 0.6 m: it began square across the muzzle)
    c = handover(BOLT_NEAR, BOLT_GRADED, BOLT_PIECES)
    profiles = {"line": beam_profile, "body": body_profile, "haze": haze_profile}
    tex = {t: stretch_textures(f"{t}_bolt", "LaserBolt" + t.title(), profiles[t], c, reach, fade_in=0.6 if t == "haze" else 0.0)
           for t in profiles}
    ball_key = custom("ball", "LaserBall", ball)
    sheath_key = custom("crackle", "LaserCrackle", sheath)
    lit_up = [(0, (*pale, 0)), (0.12, (*pale, 1)), (0.6, (*pale, 0.8)), (1, (*pale, 0))]

    def at_emitter(**k):   # (with the barrel, at the emitter's mouth)
        return dict(dict(local=True, steady=True, burst=1, life=0.09, color=lit_up), **k)

    def plane(roll, across=0.03, half=0.18):   # (from the mouth on, its middle half its length ahead: crossed through the shot's line)
        return at_emitter(texture=sheath_key, disc=True, disc_angle=(90, roll, 0), fps=1, soft=0.05, offset=(0, 0, -half),
                          radius=[(0, across)] * 2, thickness=[(0, half / across)] * 2, emissivity=[(0, 2.6)] * 2)

    def flash(rgb):   # (all of it from its first frame, gone after a few)
        return [(0, (*rgb, 1)), (hold / gone, (*rgb, 1)), (1, (*rgb, 0))]

    def bolt(texture, radius, rgb, light, weight, length, **k):   # (along the shot from the muzzle; a twin: on from the hit;
        return dict(dict(texture=texture, burst=1, life=FLASH, speed=STAY, streak=length / (radius * STAY), steady=True, soft=0,   # no
                         inherit=0, shell=0, oit=weight, radius=[(0, radius), (1, radius)], emissivity=[(0, light), (1, light)],   # Offset:
                         color=flash(rgb)), **k)                                                   # kept in 8 bits, it'd lie aside of its twin)

    def stretched(name, t, _, r, rgb, light, wt, linger):
        return stretches(name, tex[t], c, lambda tx, length, **k: bolt(tx, r, rgb, light, wt, length, **k), reach,
                         linger=dict(life=linger, color=[(0, (*rgb, 0)), (hold / 60 / linger, (*rgb, 0)), (gone / 60 / linger, (*rgb, 1)), (1, (*rgb, 0))]))
    longest = max(v[-1] for v in BOLT.values())
    impact = impact_burst(colour, core, 0.055, dict(
        texture="weld_spark", up=True, burst=7, life=0.2, life_var=0.2, cone=200, speed=2, speed_var=1, streak=12, size=(0.015, 0.015, 0), shell=0,
        radius=[(0, 0.0008), (1, 0.0008)], thickness=[(0, 0.2), (1, 0.2)], color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))],
        emissivity=[(0, 3000), (0.7, 2500), (1, 600)], soft=0, oit=1))
    for name, up in (("Flash", 0.07), ("Energy", 0.07), ("Ring", 0.02), ("Glow", 0.16)):   # (back off the surface, toward the gun:
        impact[name]["offset"] = (0, up, 0)                                                 # none of it beyond the hit)
    impact.update({"Beyond" + name: bolt(twin, r, rgb, -light, wt, reach, down=True) for name, (_, twin, r, rgb, light, wt, _) in BOLT.items()})
    return {
        "Photon": dict(once=round(longest + 0.02, 3), light=dict(range=2.5, intensity=12.0, color=colour, life=0.06), emitters={
            **{k: e for name, v in BOLT.items() for k, e in stretched(name, *v).items()},
            **muzzle_flash(colour, core, r=0.034, life=0.07, jets=8, ring=(0.04, 0.09)),   # (at the one emitter that fires)
            "Plug": at_emitter(texture=ball_key, soft=0.01, offset=(0, 0, -0.012), radius=[(0, 0.03)] * 2, emissivity=[(0, 6.0)] * 2),
            **{f"Sheath{n}": plane(roll) for n, roll in enumerate((0, 60, 120))},
        }),
        "PhotonImpact": dict(once=round(longest + 0.05, 3), far=FAR, light=dict(range=2.5, intensity=14.0, color=colour, life=0.08),
                             emitters=impact),
    }


ROUND_PART = 0.05   # s: each part of a flying photon (re-made all the time; what's left after it strikes is gone this soon)


def photon_round_effects(colour, core, flashes: dict) -> dict:
    """The fixed laser gatlings' (the user: "less of a beam and more of a photon style projectile like the point
    defense laser fires"; their photons fly: tools/fixed/photon_cell.py):
    PhotonInFlight, what a photon carries (looping, its -Z ahead): the Laser Gatling's first photon (v5), a photon flashing as it
    flies, a white-hot core, a soft halo, riding it all behind its own place (nothing of it ahead of what it strikes), in short
    parts made over and over;
    PhotonSpark, where it strikes (an explosion's: its +Y along the surface's normal, radius 1): the turret's small burst;
    flashes {name: r}: a muzzle flash r big (about the emitter's mouth) for each gun."""
    pale = tuple(0.5 * (a + b) for a, b in zip(colour, core))
    STAY = 0.05   # m/s: they stay put on it (a streak needs a speed)

    def trail(length, radius, rgb, alpha, light, **k):   # (a streak this long behind the round, two parts on at once)
        return dict(dict(local=True, steady=True, back=True, burst=1, pps=2 / ROUND_PART, life=ROUND_PART, speed=STAY, soft=0.2,
                         streak=length / (radius * STAY), radius=[(0, radius), (1, radius)], emissivity=[(0, light), (1, light)],
                         color=[(0, (*rgb, 0)), (0.5, (*rgb, alpha)), (1, (*rgb, 0))]), **k)
    sparks = dict(texture="weld_spark", up=True, burst=7, life=0.2, life_var=0.2, cone=200, speed=2, speed_var=1, streak=12, size=(0.015, 0.015, 0),
                  shell=0, radius=[(0, 0.0008), (1, 0.0008)], thickness=[(0, 0.2), (1, 0.2)], color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))],
                  emissivity=[(0, 3000), (0.7, 2500), (1, 600)], soft=0, oit=1)
    spark = impact_burst(colour, core, 0.055, sparks)
    for name, up in (("Flash", 0.07), ("Energy", 0.07), ("Ring", 0.02), ("Glow", 0.16)):   # (off the surface, toward the gun)
        spark[name]["offset"] = (0, up, 0)
    out = {
        "PhotonInFlight": dict(loop=1.0, light=dict(range=2.5, intensity=12.0, color=colour, life=1.0), emitters={
            "Flicker": trail(2.0, 0.2, pale, 1, 45, texture="photon", fps=45),
            "Core": trail(0.9, 0.04, core, 1, 70, texture="soft", sharpen=True, thickness=[(0, 0.012), (1, 0.012)]),
            "Halo": trail(2.4, 0.32, colour, 0.8, 9, texture="soft"),
        }),
        "PhotonSpark": dict(once=0.5, far=FAR, light=dict(range=2.5, intensity=14.0, color=colour, life=0.08), emitters=spark),
    }
    for name, r in flashes.items():
        k = r / 0.042   # (the turret's flash's size)
        out[name] = dict(once=0.1, light=dict(range=2.5 * k ** 0.5, intensity=12.0 * k ** 0.5, color=colour, life=0.06),
                         emitters=muzzle_flash(colour, core, r=r, life=0.07, jets=8, ring=(0.05 * k, 0.11 * k)))
    return out


def tracer_round_effects(colour, core, flash: float, length: float) -> dict:
    """The Laser CIWS's (the user: "more like the red glowing bullet projectiles in the C-RAM video... the CIWS
    just won't fire beams, but they still look like a laser energy projectile"): its rounds fly (make_laser_gatling.py), so
    nothing is drawn past what they strike.
    CiwsTracer, what a round carries (looping, -Z ahead): a red bolt LENGTH m long, all of it behind the round: a white-hot
    line in a red body, a flickering red sheath and a haze, sharpened so it reads far off, as a tracer does;
    CiwsSpark where it strikes (an explosion's, radius 1): a small red burst, the same facing either way;
    CiwsFlash at the muzzle, flash its size (the turret's own was 0.034)."""
    pale = tuple(0.5 * (a + b) for a, b in zip(colour, core))
    STAY = 0.05   # m/s: they stay put on it (a streak needs a speed)

    def trail(length, radius, rgb, alpha, light, **k):   # (a streak this long behind the round, two parts on at once)
        return dict(dict(local=True, steady=True, back=True, burst=1, pps=2 / ROUND_PART, life=ROUND_PART, speed=STAY, soft=0.2,
                         streak=length / (radius * STAY), radius=[(0, radius), (1, radius)], emissivity=[(0, light), (1, light)],
                         color=[(0, (*rgb, 0)), (0.5, (*rgb, alpha)), (1, (*rgb, 0))]), **k)
    # the spark: the same whichever way it faces (the user: no spark on armor blocks, only on conveyors, railings
    # and functional blocks): the game turns a flying round's blast by a sphere test's separating normal, not the round's
    # hit, and on a flat armor face that can point into the block, so a burst pushed out along +Y sat inside it. Now all
    # of it is at the hit point, thrown all round (half of it shows on either side), with little soft fading
    sparks = dict(texture="weld_spark", burst=12, life=0.2, life_var=0.2, cone=360, speed=2, speed_var=1, streak=12, size=(0.015, 0.015, 0.015),
                  shell=0, radius=[(0, 0.0008), (1, 0.0008)], thickness=[(0, 0.2), (1, 0.2)], color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))],
                  emissivity=[(0, 3000), (0.7, 2500), (1, 600)], soft=0, oit=1)
    spark = impact_burst(colour, core, 0.055, sparks)
    for name in ("Flash", "Energy", "Ring", "Glow"):
        spark[name]["soft"] = 0.03
    spark["Flash"]["radius"] = [(0, 0.12), (1, 0.08)]   # (a little bigger: half of it is behind the face)
    spark["Glow"]["radius"] = [(0, 0.2), (1, 0.26)]
    return {
        "CiwsTracer": dict(loop=1.0, light=dict(range=3.0, intensity=10.0, color=colour, life=1.0), emitters={
            "Line": trail(0.75 * length, 0.022, core, 1, 60, texture="soft", sharpen=True, thickness=[(0, 0.012), (1, 0.012)]),
            "Body": trail(length, 0.06, pale, 1, 20, texture="soft", sharpen=True, thickness=[(0, 0.02), (1, 0.02)]),
            "Sheath": trail(length, 0.12, colour, 1, 12, texture="photon", fps=45),
            "Haze": trail(1.1 * length, 0.3, colour, 0.7, 4, texture="soft"),
        }),
        "CiwsSpark": dict(once=0.5, far=FAR, light=dict(range=2.5, intensity=14.0, color=colour, life=0.08), emitters=spark),
        "CiwsFlash": dict(once=0.1, light=dict(range=2.5, intensity=12.0, color=colour, life=0.06),
                          emitters=muzzle_flash(colour, core, r=flash, life=0.07, jets=8, ring=(0.04, 0.09))),
    }


# ---- one of several effects at random each time (the game's hit sparks' way: a particle effect set)
SET_TEMPLATE = ("System", "Particles", "Generic", "ShootingSpark", "Gatling", "GatlingShootingSpark_ParticleSet.def")


def write_set(vanilla: Path, put_def, idf, name: str, effects: list) -> str:
    """A set of effects (ids), one of them picked at random each time it plays (tools/tesla/fx.py's). Returns its id."""
    doc = read_json(vanilla.joinpath(*SET_TEMPLATE))
    if "ParticleEffectSetDefinition" not in doc["$Type"] or set(doc["$Value"]["Effects"][0]["Value"]) != {"Effect", "Weight"}:
        raise Fail("the game's particle effect sets aren't as they were (" + "/".join(SET_TEMPLATE) + ")")
    doc["$Value"] = {"Guid": idf(name), "Effects": [{"Key": idf(f"{name}:{i}"), "Value": {"Effect": e, "Weight": 1}}
                                                    for i, e in enumerate(effects)]}
    put_def(f"{name}.def", doc, idf(name))
    return idf(name)


# ---- the Tesla Coil's arcs (tools/tesla/coil/coilfx.py and tools/tesla/fx.py, adapted for the Photon Autocannon):
# jagged threads crackling off a barrel's mouth, forking streamers leaping where a bolt strikes; ARC_FRAMES side by side
ARC_FRAMES = 8


def _born(v):
    """What dies out far off begins faintly (the game's textures wrap: a first row shows at the far end)."""
    return min(1.0, v / 0.012)


def _joint(v):
    t = min(1.0, v / 0.07, (1 - v) / 0.07)
    return 0.2 + 0.8 * t * t * (3 - 2 * t)


def _zag_path(rng, metres, kink, sway=0.37, fine=0.05):
    """A jagged path down a frame, that many metres long with a kink every so many: (u, v) from its top middle to its bottom
    middle, swaying side to side, with finer kinks."""
    n = max(4, round(metres / kink))
    steps = [rng.uniform(0.55, 1.45) for _ in range(n)]
    total, at, u, side = sum(steps), 0.0, 0.5, rng.choice((-1, 1))
    pts = [(0.5, 0.0)]
    for s in steps[:-1]:
        at += s / total
        room = min(1.0, at * n / 2.5, (1 - at) * n / 2.5)
        if rng.random() < 0.72:
            side = -side
        u = 0.5 + 0.30 * (u - 0.5) + side * rng.uniform(0.25, 1.0) * sway * room
        pts.append((min(0.5 + sway, max(0.5 - sway, u)), at))
    pts.append((0.5, 1.0))
    for amp in (fine, fine * 0.6, fine * 0.4):
        out = []
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            m = rng.uniform(0.35, 0.65)
            out += [(u0, v0), (u0 + (u1 - u0) * m + rng.uniform(-amp, amp), v0 + (v1 - v0) * m)]
        pts = out + [pts[-1]]
    pts[-1] = (0.5, 1.0)
    return [(min(0.93, max(0.07, u)), v) for u, v in pts]


def _twig(rng, path, reach, lean=0.30):
    """A fork off a path, about that share of the frame long, angled off to one side."""
    k = rng.randrange(len(path) // 8, len(path) * 7 // 8)
    u0, v0 = path[k]
    side = -1 if u0 > 0.5 else 1
    reach *= rng.uniform(0.6, 1.2)
    pts = [(u0, v0)]
    for i in range(1, 9):
        s = i / 8
        pts.append((min(0.95, max(0.05, u0 + side * (lean * s + rng.uniform(-0.06, 0.06)))), min(0.999, v0 + s * reach)))
    return pts


def _arcs_drawn(W, H, paths, core_w, glow_w, glow, ends, glow_ends=None):
    """ARC_FRAMES frames side by side, each its paths [(points, strength)]: a thin bright core (core_w texels) in a faint glow
    (glow_w, glow as bright), dimmed by ends(v) along it (the glow by glow_ends(v) too). Returns (width, height, rows)."""
    img = [[0.0] * (W * ARC_FRAMES) for _ in range(H)]
    for f in range(ARC_FRAMES):
        for path, strength in paths[f]:
            for (u0, v0), (u1, v1) in zip(path, path[1:]):
                x0, y0, x1, y1 = u0 * W, v0 * H, u1 * W, v1 * H
                dx, dy = x1 - x0, y1 - y0
                ll = dx * dx + dy * dy or 1e-9
                reach = glow_w * 2
                for y in range(max(0, int(min(y0, y1) - reach)), min(H, int(max(y0, y1) + reach) + 1)):
                    k = strength * ends((y + 0.5) / H)
                    g = glow * glow_ends((y + 0.5) / H) if glow_ends else glow
                    for x in range(max(0, int(min(x0, x1) - reach)), min(W, int(max(x0, x1) + reach) + 1)):
                        s = max(0.0, min(1.0, ((x + 0.5 - x0) * dx + (y + 0.5 - y0) * dy) / ll))
                        ex, ey = x + 0.5 - (x0 + s * dx), y + 0.5 - (y0 + s * dy)
                        d2 = ex * ex + ey * ey
                        edge = min(1.0, (x + 0.5) / 3, (W - x - 0.5) / 3)
                        v = k * edge * (math.exp(-d2 / (core_w * core_w)) + g * math.exp(-d2 / (glow_w * glow_w)))
                        if v > img[y][f * W + x]:
                            img[y][f * W + x] = v
    return W * ARC_FRAMES, H, img


def thread_atlas(seed=14, w=96, h=384):
    """Threads of lightning, each from its top middle to its bottom middle, fading out toward it (coilfx's "thread")."""
    rng = random.Random(seed)
    paths = [[(_zag_path(rng, 0.9, 0.11, 0.30), 1.0)] for _ in range(ARC_FRAMES)]
    return _arcs_drawn(w, h, paths, 1.8, 7.0, 0.13, lambda v: _born(v) * (1 - v) ** 0.8, _joint)


def streamer_atlas(seed=17, w=128, h=768):
    """Streamers, each wandering off from its top middle, kinked, forking, dying out toward its far end (coilfx's)."""
    rng = random.Random(seed)
    paths = []
    for _ in range(ARC_FRAMES):
        pts = [(0.5, 0.0), (0.5 + rng.uniform(-0.22, 0.22), 1.0)]
        amp = 0.44
        for _ in range(8):
            out = []
            for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
                m = rng.uniform(0.4, 0.6)
                vm = v0 + (v1 - v0) * m
                out += [(u0, v0), (u0 + (u1 - u0) * m + rng.uniform(-amp, amp) * min(1.0, vm * 7), vm)]
            pts = out + [pts[-1]]
            amp = max(0.018, amp * 0.56)   # (never straight for long)
        wide = max(abs(u - 0.5) for u, v in pts)
        main = [(0.5 + (u - 0.5) * min(1.0, 0.38 / wide), v) for u, v in pts]
        paths.append([(main, 1.0)] + [(_twig(rng, main[:len(main) * 3 // 4], rng.uniform(0.10, 0.28), rng.uniform(0.22, 0.40)),
                                       rng.uniform(0.45, 0.65)) for _ in range(rng.choice((3, 4, 4, 5)))])
    return _arcs_drawn(w, h, paths, 1.35, 6.5, 0.11, lambda v: _born(v) * (1.0 - max(0.0, (v - 0.5) / 0.5) ** 1.4))


def arc_atlases() -> tuple:
    """The thread and streamer atlases' texture keys (custom(), written with the effects that use them)."""
    for key in ("arc_thread", "arc_streamer"):
        FRAMES[key] = (ARC_FRAMES, 1, 0, ARC_FRAMES)
    return custom("arc_thread", "LaserArcThread", thread_atlas), custom("arc_streamer", "LaserArcStreamer", streamer_atlas)


# ---- the Photon Autocannon's bolts: the Lorentz Cannon's (tools/tesla/lorentz/lorentzfx.py)
AC_NEAR, AC_GRADED, AC_PIECES = 2.0, 30.0, 6   # m, m, pieces: the bolt's stretches (handover())
AC_FLASH = (2, 3)        # ticks: the whole bolt all there till the first, gone at the second (the railgun's)
AC_STRIKE = 0.22         # s: its first stretch flickering on at the barrel after it (the Lorentz's bolt's life)
AC_FLICKER = ((0, 1.0), (0.38, 0.45), (0.55, 0.85), (1, 0.15))   # its light over that: struck, dimming, struck again (the Lorentz's)
AC_VARIANTS = "ABC"      # (the muzzle effect's, one at random each shot: its arcs differ)
AC_BURST = 0.5           # the burst where it strikes: this much of the Lorentz Cannon's size
AC_NEAR_ARCS = 0.5       # m: what of the arcs and sparks where it strikes goes within this of the camera (the Lorentz's)
AC_NEAR_BURST = 1.5 # m: what of an orb's burst goes within this of the camera, faded in over the metre after (
#                          the user: "blue discs were appearing around my character, while guns were shooting and I was near the front")
AC_NEAR_MUZZLE = 1.2     # m: the same for its muzzle (the turret camera sits 2.4 m and more behind the mouths: its flash stays)


def near_camera(emitters: dict, metres: float) -> dict:
    """Every emitter gone within metres of the camera, faded in over the metre after (the shader's CameraSoftRadius: view depth,
    not scaled with the effect), unless it already goes further off. A soft glow metres round flying past or bursting by the
    eye otherwise fills the screen as a flat disc."""
    for e in emitters.values():
        e["camsoft"] = round(max(e.get("camsoft", 0), metres), 3)
    return emitters
# the bolt's layers (profile, its twin's texture; half width m (no wider than the barrel: BARREL_R 0.042), colour, light, OIT
# weight, how long its first stretch flickers on: of AC_STRIKE). The Lorentz's line, body, glow, narrower; the body dimmer (the
# game's tone curve made a bright one a flat white band)
AC_BOLT = {
    "Line": ("line", "line_long", 0.007, "core", 22, 3, 0.8),
    "Body": ("body", "body_long", 0.017, "pale", 5.0, 1, 0.9),
    "Glow": ("haze", "haze_long", 0.040, "colour", 2.2, 2, 1.0),
}


AC_ORB, AC_TRAIL = 0.08, 3.0   # m: the Photon Autocannon's orbs' core's radius, their trail of light's length (0.10 and 3.6 till
#, the user: "a little smaller", once they were plasma balls 3x the core round)


def _ac_muzzle(colour, core, bore: float, mouth: float, flash: float = None):
    """The Photon Autocannon's muzzle each shot (its -Z down the barrel that fires): a small flash, a ball of light and three
    crossed planes of crackling energy, sparks; and crackle(seed): three arcs off the mouth's rim (the Lorentz's). bore: a
    barrel's bore's radius; mouth: how far its mouth is ahead of where the shots leave (m); flash: the flash's size (m; the
    Photon Autocannon's 0.036 if None; the Heavy Photon Autocannon's bigger)."""
    STAY = 0.05
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    ball_key = custom("ball", "LaserBall", ball)
    sheath_key = custom("crackle", "LaserCrackle", sheath)
    thread_key, _ = arc_atlases()
    lit_up = [(0, (*pale, 0)), (0.12, (*pale, 1)), (0.6, (*pale, 0.8)), (1, (*pale, 0))]

    def at_barrel(**k):   # (with the barrel, round where the shot leaves)
        return dict(dict(local=True, steady=True, burst=1, life=0.1, color=lit_up), **k)

    def plane(roll, across=0.7 * bore, half=0.14):   # (from where the shot leaves on, crossed through its line)
        return at_barrel(texture=sheath_key, disc=True, disc_angle=(90, roll, 0), fps=1, soft=0.05, offset=(0, 0, -half),
                         radius=[(0, across)] * 2, thickness=[(0, half / across)] * 2, emissivity=[(0, 2.6)] * 2)

    def crackle(seed):   # (three arcs off the mouth's rim onto the shot's line a little ahead, with the barrel: the Lorentz's)
        rng = random.Random(seed)
        out = {}
        a0 = rng.uniform(0, math.tau)
        rim = bore + 0.004
        for j in range(3):
            a = a0 + j * math.tau / 3 + rng.uniform(-0.4, 0.4)
            p = kept((rim * math.cos(a), rim * math.sin(a), -mouth), local=True)
            d = (-p[0], -p[1], -rng.choice((0.12, 0.3)) - p[2])
            n = math.sqrt(sum(x * x for x in d))
            out[f"Crackle{j}"] = dict(texture=thread_key, local=True, shell=0, burst=1, life=0.08, fps=40, steady=True, soft=0, inherit=0,
                                      oit=1, offset=p, dir=tuple(x / n for x in d), speed=STAY, streak=n / (0.04 * STAY),
                                      radius=[(0, 0.04), (1, 0.04)], color=[(0, (*pale, 0)), (0.125, (*pale, 1)), (1, (*pale, 0))],
                                      emissivity=[(0, 16), (1, 5)])
        return out
    muzzle = {
        **muzzle_flash(colour, core, r=0.036 if flash is None else flash, life=0.08, jets=8,
                       ring=(0.045, 0.10) if flash is None else (1.25 * flash, 2.8 * flash), back=-mouth),
        "Plug": at_barrel(texture=ball_key, soft=0.01, offset=(0, 0, -0.004), radius=[(0, 0.8 * bore)] * 2, emissivity=[(0, 6.0)] * 2),
        **{f"Sheath{n}": plane(roll) for n, roll in enumerate((0, 60, 120))},
        "Sparks": dict(texture="weld_spark", burst=10, life=0.22, life_var=0.12, cone=28, speed=10, speed_var=5, streak=9, offset=(0, 0, -mouth),
                       size=(0.02, 0.02, 0.01), shell=0, radius=[(0, 0.003), (1, 0.002)], thickness=[(0, 0.25), (1, 0.25)],
                       color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3000), (0.7, 2400), (1, 600)],
                       soft=0, oit=1, inherit=1),
    }
    return muzzle, crackle


def _ac_strike(colour, core) -> dict:
    """Where a Photon Autocannon shot strikes (its +Y away from what it struck): the Tesla Coil's strike, AC_BURST of the
    Lorentz's size: a flash, a ball of energy, a ring, streamers fanning, leaping and crawling, sparks, embers, a hot spot."""
    STAY = 0.05
    K = AC_BURST
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    _, streamer_key = arc_atlases()

    def fading(a, b, t=0.5):
        return [(0, (*a, 0)), (0.06, (*a, 1)), (t, (*a, 1)), (1, (*b, 0))]

    def wave(start, burst, length, radius, life, **k):   # (streamers leaping off it)
        return dict(dict(texture=streamer_key, speed=STAY, streak=length * K / (radius * K * STAY), radius=[(0, radius * K), (1, radius * K)],
                         shell=0, fps=30, steady=True, soft=0.05, burst=burst, life=life, life_var=round(life * 0.35, 4), up=True, oit=2,
                         start=start, color=fading(pale, colour), emissivity=[(0, 14), (1, 5)], camsoft=AC_NEAR_ARCS), **k)
    return {
        "Flash": dict(texture="soft", steady=True, burst=1, life=0.12, soft=0.1, oit=6, offset=(0, 0.22 * K, 0), radius=[(0, 1.0 * K), (1, 0.7 * K)],
                      color=fading(core, colour, 0.3), emissivity=[(0, 9), (1, 3)]),
        "Core": dict(texture="soft", steady=True, burst=1, life=0.18, soft=0.05, oit=5, offset=(0, 0.1 * K, 0), radius=[(0, 0.36 * K), (1, 0.16 * K)],
                     color=fading(core, pale, 0.4), emissivity=[(0, 28), (1, 8)]),
        "Plasma": dict(texture="energy", steady=True, spin=True, fps=40, burst=6, life=0.24, life_var=0.06, soft=0.1, oit=2, offset=(0, 0.25 * K, 0),
                       size=(0.3 * K,) * 3, shell=0.6, cone=360, speed=1.4 * K, speed_var=0.7 * K, radius=[(0, 0.18 * K), (1, 0.45 * K)],
                       color=fading(pale, colour), emissivity=[(0, 8), (1, 3)]),
        "Shell": dict(texture="soft", up=True, steady=True, burst=18, life=0.2, life_var=0.05, soft=0.1, oit=2, size=(0.15 * K,) * 3, shell=0, cone=200,
                      speed=7 * K, speed_var=2 * K, radius=[(0, 0.08 * K), (1, 0.2 * K)], color=fading(pale, colour, 0.2), emissivity=[(0, 4), (1, 0.8)]),
        "Ring": dict(texture="ring", steady=True, disc=True, up=True, spin=True, burst=1, life=0.24, soft=0.05, oit=2, offset=(0, 0.1 * K, 0),
                     radius=[(0, 0.2 * K), (1, 2.0 * K)], color=fading(pale, colour, 0.3), emissivity=[(0, 5), (1, 1)]),
        "FanIn": wave(0.0, 5, 2.6, 0.32, 0.24, cone=58),
        "Leap1": wave(0.0, 7, 1.9, 0.26, 0.18, cone=160),
        "Leap2": wave(0.09, 5, 1.6, 0.22, 0.15, cone=160),
        "Crawl": wave(0.0, 6, 2.4, 0.3, 0.2, inner=146, cone=40, offset=(0, 0.05 * K, 0)),
        **{f"Linger{n}": wave(start, 3, 0.7, 0.11, 0.09, cone=175, size=(0.4 * K, 0.1 * K, 0.4 * K), shell=0.9, emissivity=[(0, 10), (1, 5)])
           for n, start in enumerate((0.28, 0.42, 0.6))},
        "Glow": dict(texture="soft", steady=True, burst=1, life=0.3, soft=0.4, oit=3, offset=(0, 0.5 * K, 0), radius=[(0, 1.7 * K), (1, 2.0 * K)],
                     color=fading(colour, colour, 0.3), emissivity=[(0, 2.0), (1, 0.8)]),
        "HotSpot": dict(texture="soft", steady=True, burst=1, life=0.9, soft=0.5, oit=2, offset=(0, 0.06 * K, 0), radius=[(0, 0.3 * K), (1, 0.18 * K)],
                        color=[(0, (*core, 1)), (0.25, (1.0, 0.62, 0.25, 1)), (0.6, (0.9, 0.22, 0.04, 0.8)), (1, (0.4, 0.04, 0.0, 0))],
                        emissivity=[(0, 5), (1, 2)]),
        "Sparks": dict(texture="weld_spark", up=True, camsoft=AC_NEAR_ARCS, burst=36, life=0.45, life_var=0.3, cone=170, speed=8.0 * K, speed_var=5.0 * K,
                       streak=9, size=(0.06 * K,) * 3, shell=0, radius=[(0, 0.004), (1, 0.003)], thickness=[(0, 0.25), (1, 0.25)],
                       color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3500), (0.7, 3000), (1, 700)], soft=0, oit=1),
        "Embers": dict(texture="soft", up=True, steady=True, burst=12, life=0.7, life_var=0.25, cone=175, speed=2.0 * K, speed_var=1.4 * K,
                       size=(0.2 * K, 0.08 * K, 0.2 * K), shell=0.8, radius=[(0, 0.03 * K), (1, 0.01 * K)], color=fading(core, colour, 0.5),
                       emissivity=[(0, 12), (1, 4)], soft=0.02, oit=2),
    }


def tesla_strike(colour, core, unit: float = 1.0):
    """The Tesla Coil's strike where it lands (tools/tesla/coil/coilfx.py's CoilImpact, without the strip that ends its bolts;
   , the user: the Photon Autocannon's orbs with "the electrical explosion effect... from the tesla coil"): a flash,
    a white-hot core, a ball of energy bursting, a shell flung out, a ring, streamers fanning in, three waves of leaping arcs,
    two of crawling ones, five lingering, a glow, a hot spot cooling, sparks, embers; its +Y away from what it struck.
    unit: how many times as big the game draws it (an explosion's radius: its EmitterScaleMultiplier scales sizes, offsets,
    speeds and soft distances, a light's brightness by its square; a streak's length is its radius x its own speed x its
    multiplier, its speed given back at drawing, so a streak keeps its length with its multiplier unit times): written 1/unit
    as big, it comes out the coil's own size. Returns (its emitters, its light)."""
    u = float(unit)
    STAY = 0.05
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    _, streamer_key = arc_atlases()

    def m(x):   # (a length or a speed, 1/unit)
        return round(x / u, 5)

    def r(a, b):
        return [(0, m(a)), (1, m(b))]

    def up(y):
        return (0, m(y), 0)

    def fading(a, b, t=0.5):
        return [(0, (*a, 0)), (0.06, (*a, 1)), (t, (*a, 1)), (1, (*b, 0))]

    def wave(start, burst, length, radius, life, **k):   # (arcs off what's struck, one wave after another)
        return dict(dict(texture=streamer_key, speed=m(STAY), streak=round(length * u / (radius * STAY), 4), radius=r(radius, radius), shell=0,
                         fps=30, steady=True, soft=m(0.05), burst=burst, life=life, life_var=round(life * 0.35, 4), up=True, oit=2, start=start,
                         color=fading(pale, colour), emissivity=[(0, 14), (1, 5)], camsoft=AC_NEAR_ARCS), **k)
    emitters = {
        "Flash": dict(texture="soft", steady=True, burst=1, life=0.16, soft=m(0.1), oit=8, offset=up(0.30), radius=r(1.5, 1.0),
                      color=fading(core, colour, 0.3), emissivity=[(0, 10), (1, 3)]),
        "Core": dict(texture="soft", steady=True, burst=1, life=0.24, soft=m(0.05), oit=6, offset=up(0.14), radius=r(0.50, 0.22),
                     color=fading(core, pale, 0.4), emissivity=[(0, 30), (1, 8)]),
        "Plasma": dict(texture="energy", steady=True, spin=True, fps=40, burst=10, life=0.30, life_var=0.08, soft=m(0.1), oit=2, offset=up(0.35),
                       size=(m(0.45),) * 3, shell=0.6, cone=360, speed=m(1.6), speed_var=m(0.8), radius=r(0.26, 0.60),
                       color=fading(pale, colour), emissivity=[(0, 8), (1, 3)]),
        "Shell": dict(texture="soft", up=True, steady=True, burst=34, life=0.24, life_var=0.05, soft=m(0.1), oit=2, size=(m(0.2),) * 3, shell=0,
                      cone=200, speed=m(9), speed_var=m(2.5), radius=r(0.10, 0.26), color=fading(pale, colour, 0.2), emissivity=[(0, 4), (1, 0.8)]),
        "Ring": dict(texture="ring", steady=True, disc=True, up=True, spin=True, burst=1, life=0.30, soft=m(0.05), oit=2, offset=up(0.12),
                     radius=r(0.3, 3.0), color=fading(pale, colour, 0.3), emissivity=[(0, 5), (1, 1)]),
        "FanIn": wave(0.0, 7, 3.6, 0.42, 0.30, cone=58),
        "Leap1": wave(0.0, 10, 2.6, 0.34, 0.22, cone=160),
        "Leap2": wave(0.11, 8, 2.2, 0.29, 0.18, cone=160),
        "Leap3": wave(0.22, 7, 1.8, 0.24, 0.16, cone=160),
        "Crawl1": wave(0.0, 9, 3.4, 0.42, 0.26, inner=146, cone=40, offset=up(0.06)),
        "Crawl2": wave(0.14, 8, 2.8, 0.35, 0.22, inner=146, cone=40, offset=up(0.06)),
        **{f"Linger{n}": wave(start, 4, 0.9, 0.14, 0.10, cone=175, size=(m(0.5), m(0.12), m(0.5)), shell=0.9, emissivity=[(0, 10), (1, 5)])
           for n, start in enumerate((0.36, 0.50, 0.66, 0.86, 1.08))},
        "Glow": dict(texture="soft", steady=True, burst=1, life=0.45, soft=m(0.4), oit=3, offset=up(0.7), radius=r(2.6, 3.0),
                     color=fading(colour, colour, 0.3), emissivity=[(0, 2.2), (1, 0.9)]),
        "HotSpot": dict(texture="soft", steady=True, burst=1, life=1.25, soft=m(0.5), oit=2, offset=up(0.08), radius=r(0.42, 0.24),
                        color=[(0, (*core, 1)), (0.25, (1.0, 0.62, 0.25, 1)), (0.6, (0.9, 0.22, 0.04, 0.8)), (1, (0.4, 0.04, 0.0, 0))],
                        emissivity=[(0, 5), (1, 2)]),
        "Sparks": dict(texture="weld_spark", up=True, camsoft=AC_NEAR_ARCS, burst=70, life=0.55, life_var=0.35, cone=170, speed=m(9.0), speed_var=m(6.0),
                       streak=round(9 * u, 4), size=(m(0.08),) * 3, shell=0, radius=r(0.004, 0.003), thickness=[(0, 0.25), (1, 0.25)],
                       color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3500), (0.7, 3000), (1, 700)], soft=0, oit=1),
        "Embers": dict(texture="soft", up=True, steady=True, burst=26, life=0.9, life_var=0.3, cone=175, speed=m(2.4), speed_var=m(1.6),
                       size=(m(0.3), m(0.1), m(0.3)), shell=0.8, radius=r(0.035, 0.012), color=fading(core, colour, 0.5),
                       emissivity=[(0, 12), (1, 4)], soft=m(0.02), oit=2),
    }
    return emitters, dict(range=m(18.0), intensity=round(260.0 / u ** 2, 3), color=colour, life=0.32)


PHOTON_PLASMA = 3.0 # the photon orbs' ball of plasma: this many times their white core's radius


def photon_orb(colour, core, r: float, trail: float) -> dict:
    """A glowing orb of light flying (its effect's -Z ahead, every part local to it, the user: "larger blue plasma
    orbs with a white glowing photon orb inside of them"): a white photon core r round and its glow, inside a ball of blue
    boiling plasma PHOTON_PLASMA x r round (the Plasma Cannon's orb's, _plasma_ball) throbbing, energy flickering over it,
    wisps and motes streaming off it, a blue halo, a trail of light trail m behind it. Each lives a moment: when the round
    goes, they go with it. Its effect loops PLASMA_LOOP / ORB_FPS s (the plasma's)."""
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    blue = tuple(0.7 * a + 0.3 * b for a, b in zip(colour, core))   # (the plasma: bluer than the Plasma Cannon's mix, so the core reads white)
    white = tuple(0.5 * c + 0.5 for c in core)
    B = PHOTON_PLASMA * r
    k = B / ORB   # (the Plasma Cannon's orb's parts, this many times as big)
    beat = 1 / ORB_BEAT

    def with_it(**kw):
        return dict(dict(local=True, steady=True, soft=0.05), **kw)

    def steady_on(life, rgb, **kw):   # (one on another, each half gone as the next is half there: it doesn't waver)
        return with_it(burst=1, pps=2 / life, life=life, color=[(0, (*rgb, 0)), (0.5, (*rgb, 1)), (1, (*rgb, 0))], **kw)

    def streak(life, rgb, length, radius, light):   # (behind it, fading out along its length)
        return steady_on(life, rgb, texture="beam_fade", back=True, shell=0, speed=0.05, streak=length / (radius * 0.05),
                         radius=[(0, radius)] * 2, emissivity=[(0, light)] * 2)
    return {
        **_plasma_ball(blue, B, lambda **kw: with_it(**dict(dict(soft=0.1), **kw))),
        # (the photon orb: a white ball with a body to it (ball()), a white-hot middle, a glow round it)
        "Photon": steady_on(0.16, white, texture=custom("ball", "LaserBall", ball), oit=6, radius=[(0, 1.2 * r)] * 2, emissivity=[(0, 9)] * 2),
        "Core": steady_on(0.16, white, texture="soft", oit=6, radius=[(0, 1.6 * r)] * 2, emissivity=[(0, 22)] * 2),
        "Glow": steady_on(0.2, tuple(0.5 * a + 0.5 * b for a, b in zip(white, pale)), texture="soft", oit=4, radius=[(0, 2.4 * r)] * 2,
                          emissivity=[(0, 7)] * 2),
        "Halo": steady_on(0.25, colour, texture="soft", oit=2, radius=[(0, 3.2 * B)] * 2, emissivity=[(0, 0.9)] * 2),
        "Energy": with_it(texture="energy", spin=True, fps=45, pps=24, life=0.13, life_var=0.03, oit=2, radius=[(0, 0.8 * B), (1, 1.2 * B)],
                          color=[(0, (*pale, 0)), (0.2, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 2.4), (1, 1.4)]),
        "Throb": with_it(texture="soft", pps=ORB_BEAT, life=beat * 1.2, radius=[(0, 1.2 * B), (1, 3.4 * B)],
                         color=[(0, (*pale, 0)), (0.12, (*pale, 1)), (0.5, (*colour, 0.6)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 2)]),
        "Wave": with_it(texture="ring", spin=True, pps=ORB_BEAT, life=beat * 1.4, radius=[(0, 0.9 * B), (1, 3.2 * B)],
                        color=[(0, (*pale, 0)), (0.12, (*pale, 1)), (0.5, (*colour, 0.7)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 2)]),
        **_wisps("Wisps", (0.34, 0.06), **with_it(pps=15, back=True, soft=0.1, cone=50, size=(0.6 * B,) * 3, shell=0.3, speed=4.5 * k,
                                                  speed_var=1.8 * k, radius=[(0, 0.6 * B), (1, 1.6 * B)], emissivity=[(0, 4.5), (1, 2.2)],
                                                  color=[(0, (*blue, 0)), (0.15, (*blue, 1)), (0.5, (*colour, 0.8)), (1, (*colour, 0))])),
        "Motes": with_it(texture="soft", pps=44, life=0.34, life_var=0.1, back=True, cone=18, size=(0.8 * B,) * 3, shell=0.2, speed=7 * k,
                         speed_var=2.5 * k, radius=[(0, 0.22 * B), (1, 0.06 * B)], color=[(0, (*white, 0)), (0.15, (*white, 1)), (1, (*colour, 0))],
                         emissivity=[(0, 7), (1, 3)]),
        "Trail": streak(0.16, pale, trail, 0.5 * r, 1.8),
        "TrailGlow": streak(0.2, colour, 0.6 * trail, 0.55 * B, 0.5),
    }


def autocannon_orb_effects(colour, core, bore: float, mouth: float, blast: float = 1.0, orb: float = None, trail: float = None,
                           flash: float = None, muzzle_light=(4.0, 40.0), plasma_blast: bool = False) -> dict:
    """The Photon Autocannon's orbs (the user: its bolt "can bend in half too while the ship is flying and
    shooting; instead of doing a beam for the photon autocannon, lets do glowing blue orbs that move 700m/s and keep their same
    small explosion damage they already have"). Flying rounds (tools/plasma/plasma_orb.py), which take the ship's own speed
    with them, so nothing is left behind on a moving ship:
    PhotonOrbMuzzleA.. (one at random each shot: write_set; their arcs differ): the bolts' muzzle (_ac_muzzle);
    PhotonOrb (what each orb carries, looping, its -Z ahead): a white photon core inside a ball of blue plasma (photon_orb),
    its core AC_ORB big;
    PhotonOrbBurst (its explosion's look: +Y along the surface's normal, drawn blast times as big, the explosion's radius in
    m): the Tesla Coil's strike at its own size (tesla_strike, the user: "the electrical explosion effect and
    area damage from the tesla coil"; till then the bolts' strike, _ac_strike). bore, mouth, flash: as _ac_muzzle's. orb, trail:
    the orb's core's radius and its trail's length (AC_ORB, AC_TRAIL if None); muzzle_light: its flash's light's range and
    intensity (the Heavy Photon Autocannon's bigger; the Photon Autocannon's are the defaults); plasma_blast: the
    Plasma Cannon's explosion added to its strike, drawn the blast's radius big (the Heavy Photon Autocannon's)."""
    orb = AC_ORB if orb is None else orb
    trail = AC_TRAIL if trail is None else trail
    muzzle, crackle = _ac_muzzle(colour, core, bore, mouth, flash)
    longest = max(e["life"] + e.get("life_var", 0) for e in muzzle.values())
    out = {f"PhotonOrbMuzzle{v}": dict(once=round(longest + 0.05, 3), far=FAR, light=dict(range=muzzle_light[0], intensity=muzzle_light[1], color=colour,
                                                                                         life=0.08),
                                       emitters={**muzzle, **crackle(301 + n)})
           for n, v in enumerate(AC_VARIANTS)}
    plasma = PHOTON_PLASMA * orb   # (its ball's radius; its light reaching sqrt(its size) as far as the Plasma Cannon's orb's)
    # (gone within its throb's size and a metre of the camera: 1.8 m the Photon Autocannon's, 3 m the heavy ones')
    out["PhotonOrb"] = dict(loop=PLASMA_LOOP / ORB_FPS, emitters=near_camera(photon_orb(colour, core, orb, trail), 1.0 + 3.4 * plasma),
                            light=dict(range=round(6.0 * math.sqrt(plasma / ORB), 2), intensity=14.0, color=colour, life=PLASMA_LOOP / ORB_FPS,
                                       pulse=(ORB_BEAT, 0.3, 11, 0.12)))
    strike, light = tesla_strike(colour, core, blast)
    if plasma_blast:   # (and the Plasma Cannon's explosion in its colour, drawn its blast's radius big as the Plasma Cannon's is)
        strike.update({"Plasma" + n: e for n, e in plasma_effects(colour, core)["PlasmaBlast"]["emitters"].items()})
        light = dict(range=round(22.0 / blast, 4), intensity=round(320.0 / blast ** 2, 3), color=colour, life=0.36)
    out["PhotonOrbBurst"] = dict(once=1.3, far=FAR, light=light, emitters=near_camera(all_round(strike), AC_NEAR_BURST))   # (all round: armor's faces)
    for v in AC_VARIANTS:
        near_camera(out[f"PhotonOrbMuzzle{v}"]["emitters"], AC_NEAR_MUZZLE)
    return out


def autocannon_effects(colour, core, reach: float, bore: float, mouth: float) -> dict:
    """The Photon Autocannon's bolts, until its orbs (autocannon_orb_effects); no longer used (
    the user: "a small 2.5m photon auto cannon turret with the 4-multi barrel laser
    projectiles that the lorentz cannon uses with a similar fire rate"; chose the Laser Gatling's photon blue). Its shots are
    the game's hitscan, so each bolt is all there at once, as the railgun's streak:
    PhotonBoltA.. (one at random each shot: write_set; their arcs differ), at the shot's origin (its -Z down the barrel that
    fires; the four fire in turn): the Lorentz's straight bolt, a white-hot line, a pale body and a blue glow to its reach, in
    stretches (handover(): AC_NEAR m with the barrel, the rest where it was fired from AC_GRADED m on), all of it from its first
    frame for AC_FLASH ticks; then its first stretch flickers on with the barrel (struck, dimming, struck again) as the Lorentz's
    whole bolt did; at the barrel a small flash, a ball of light and three crossed planes of crackling energy, arcs crackling
    off its mouth's rim onto the bolt, sparks.
    PhotonBoltImpact (facing back along the shot, at its own size): the bolt's exact twin from the hit on, negative (it ends
    there); the Tesla Coil's strike, AC_BURST of the Lorentz's size: a flash, a ball of energy, a ring, streamers fanning,
    leaping and crawling, sparks, embers, a hot spot.
    bore: a barrel's bore's radius; mouth: how far its mouth is ahead of where the shots leave (m)."""
    STAY = 0.05                  # m/s: what stays put (a streak needs a speed)
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    tint = {"core": core, "pale": pale, "colour": colour}
    hold, gone = AC_FLASH
    FLASH = gone / 60
    c = handover(AC_NEAR, AC_GRADED, AC_PIECES)
    profiles = {"line": beam_profile, "body": body_profile, "haze": haze_profile}
    tex = {t: stretch_textures(f"{t}_ac", "LaserAutocannon" + t.title(), profiles[t], c, reach, fade_in=0.25 if t == "haze" else 0.0)
           for t in profiles}

    def flash(rgb):   # (all of it from its first frame (its impact comes in the same frame), gone after a few)
        return [(0, (*rgb, 1)), (hold / gone, (*rgb, 1)), (1, (*rgb, 0))]

    def flicker(rgb, life):   # (the first stretch with the barrel: coming on as the flash goes, fading over life)
        return [(0, (*rgb, 0)), (hold / 60 / life, (*rgb, 0)), (gone / 60 / life, (*rgb, 1)), (1, (*rgb, 0))]

    def bolt(texture, radius, rgb, light, weight, length, **k):   # (along the shot from the muzzle, no Offset: kept in 8 bits it'd
        return dict(dict(texture=texture, burst=1, life=FLASH, speed=STAY, streak=length / (radius * STAY), steady=True, soft=0,   # lie
                         inherit=0, shell=0, oit=weight, radius=[(0, radius), (1, radius)], emissivity=[(0, light), (1, light)],   # aside of
                         color=flash(rgb)), **k)                                                                   # its twin)

    def stretched(name, t, _, r, rgb, light, wt, share):
        life = round(AC_STRIKE * share, 4)
        return stretches(name, tex[t], c, lambda tx, length, **k: bolt(tx, r, tint[rgb], light, wt, length, **k), reach,
                         linger=dict(life=life, color=flicker(tint[rgb], life), emissivity=[(at, light * f) for at, f in AC_FLICKER]))
    bolt_emitters = {k: e for name, v in AC_BOLT.items() for k, e in stretched(name, *v).items()}
    muzzle, crackle = _ac_muzzle(colour, core, bore, mouth)
    longest = max(e["life"] + e.get("life_var", 0) for e in {**bolt_emitters, **muzzle}.values())
    out = {f"PhotonBolt{v}": dict(once=round(longest + 0.05, 3), far=FAR, light=dict(range=4.0, intensity=40.0, color=colour, life=0.08),
                                  emitters={**bolt_emitters, **muzzle, **crackle(301 + n)})
           for n, v in enumerate(AC_VARIANTS)}
    # ---- where it strikes (its +Y back along the shot): the bolt taken away beyond the hit for its flash (its exact twins,
    # negative, even from the hit on, as many rows a metre as where it was fired), and the strike
    impact = {**{"Beyond" + name: bolt(twin, r, tint[rgb], -light, wt, reach, down=True) for name, (_, twin, r, rgb, light, wt, _) in AC_BOLT.items()},
              **_ac_strike(colour, core)}
    out["PhotonBoltImpact"] = dict(once=1.0, far=FAR, light=dict(range=6.0, intensity=60.0, color=colour, life=0.2), emitters=impact)
    return out
