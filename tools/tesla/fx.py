"""The Tesla Gun's lightning, without a script: particle effects the game itself plays (L.A.S.E.R's
tools/laserfx.py, with animated texture atlases).

- The bolt (v8: tools/tesla/gunbolt.py) is 3D lightning in the gun's own muzzle effect, straight out of the orb,
  taken away beyond where the shot strikes by negative light in its impact. v6-v7 it was the round's tracer
  (ProjectileVisualsDefinition.TracerEffect): the game spawns that at the gun's barrel facing back, stretched (the particles'
  aspect ratio) over the shot's own length (its longest 3 to 7 m, at random; at most one every 0.1 to 0.2 s a gun: Core's
  GPUParticlesSettings); but the shot is aimed from the eye, so it climbed toward the crosshair and could run back through
  the player (gunbolt.py).
- Each shot, the gun's muzzle effect (ProjectileWeaponEffectsDefinition.OnFireParticle, spawned at its model's Barrel
  dummy, facing along it: -Z out of the barrel) plays what's on the gun: arcs leaping off the orb, crackle round it, arcs
  crawling along the coil inside its glass housing, a flash.
- Where a round strikes, its visuals (ImpactMaterialEffectList, the rifle's materials) play a burst of sparks, arcs and a
  blue flash.
v2-v5: the bolt flew out of the muzzle effect as colliding segments: they only strike what the camera sees, so from the
side they flew on through things, began a way off the gun and ran past their reach (the user's screenshots, and
22: "the beam is extended out away from the gun as well as a bit too long, since it can still go through objects").
v6: the tracer; its reach 6 m (from 12): far enough off, the game often draws its tracers short (3 to 7 m, at
random: a quarter of them reach 6 m); the coil's arcs inside the glass (the user: "it
should only be sparking on the inside of the glass housing"): they had been put outside it, thought hidden by it, and were
strewn back over the stock by the doubled offset (below).
v7 (the user: "the bolts could be thicker coming out of the barrel"): the tracer's bolts twice as thick at the
gun, thinning toward what they strike; the arcs off the orb thicker; the glow along it wider.
What the game's particle shaders do (read and 22: VRage/GameData/Engine/Shaders/Transparent/Particles):
- a streak lies along its particle's velocity, radius x speed x streak long (ahead of the particle), 2 x radius wide,
  its texture's v from the particle (top) to its far end (bottom); in local space it turns with the effect;
- an axis billboard lies along its emitter's direction, 2 x radius (x the aspect ratio) long, 2 x radius x thickness wide;
- an emitter's Offset moves its transform, and local-space particles by it AGAIN: for those half of it is written here;
- an atlas's frame comes from the particle's age (AnimationFramerate) plus a random start (AnimationStartTimeVariance s);
- a spawn volume is an ellipsoid (EmitterSize its half axes) within the cone, its particles flying out from its middle, on
  its skin only with EmitterShellThickness 0; between ConeInnerAngle / 2 and (ConeInnerAngle + ConeAngle) / 2 off its
  direction (so a long one's middle alone: the coil's);
- glass doesn't hide particles (both are blended in one layer); a particle fades within soft x 0.3 m of what's behind it
  (that hid the first coil arcs, 3 mm off the coil): 0 is the least, 0.3 mm; in first person the gun's own depths, and first
  ones', are squashed near the eye (a tenth of the distance between them at 0.5 m; near plane 2.5 cm), so what sits on the
  gun needs that 0;
- a particle nearer the camera than 1 m dims with the distance, squashed or not: first ones show at about a fifth;
- radiance is colour x alpha x emissivity x texture, times the scene's exposure (white at 11.2 after it); with steady the
  exposure is taken out again: the emissivity is what's seen, in any light;
- an emitter's slanted direction comes out with its Z turned round (x, y, -z; not along Z itself): direction() undoes it;
- an Offset is kept in 8 bits a part of its biggest one: never quite 0 (a 255th of the biggest), so a point 180 m ahead lay
  0.7 m to the side; kept() is where a point comes out; a constant size comes out 254/255 of it (SIZE);
- a hit effect faces along the surface's normal as its +Y (or back along the shot: write_visuals' facing);
- light may be negative: it takes away from other particles' light, never from what's behind them (the transparency buffer is
  signed, what's summed for a pixel is cut off at 0): the Tesla Coil's lightning ends so (tools/tesla/coil/coilfx.py);
- colours are sRGB (decoded on the GPU), emissivity isn't; an additive particle's light is also times its OIT weight, less
  with its distance (oit x (1 / (1 + m / 200)) ^ 8, at least 0.01 x oit).
The gun's muzzle effects sit in a ring (MaxMuzzleEffectsAtTheSameTime); a new shot ends the oldest at once, so the ring
must outlast the longest particle (slots(), longest_life()).
"""
import copy
import math
import random
import struct
import zlib
from pathlib import Path

from modtools import Fail, meta, read_json

SOFT_DOT = "6e5854ae-5747-4634-80ae-c2529420cc23"     # the game's soft dot (Dot_C_Variant_A)
WELD_SPARK = "da93ae7e-90a0-4bc7-9b6e-2b453aa907e8"   # the game's welder's contact sparks' streak texture
WELD_CORE = "201cbff7-5a8d-42da-9f89-bc954da6e931"    # its core's flash
PARTICLES = ("System", "Particles")
EMITTER_TEMPLATE = PARTICLES + ("Generic", "Smoke", "V1", "ParticleEmitter_Smoke_V1_Smoke_A.def")   # a current emitter: every field
EFFECT_TEMPLATE = PARTICLES + ("Generic", "Smoke", "V1", "SmokeLarge_V1_ParticleEffect.def")
TEXTURE_TEMPLATE = PARTICLES + ("Textures", "Monochrome", "Dot_C_Variant_A.comptex")   # its texture settings (monochrome)
LIGHT_TEMPLATE = PARTICLES + ("Blocks", "Thrusters", "IonThruster", "ParticleLightDefinition.def")   # a particle light
SET_TEMPLATE = PARTICLES + ("Generic", "ShootingSpark", "Gatling", "GatlingShootingSpark_ParticleSet.def")
SOFT = "63eaa9aa-e08f-4a87-a3d2-1cb28f681a2b"         # a soft glow with no flat middle (Thorn_A)
ENERGY = "03f166f6-95b3-4e0d-b7a3-3e00e6898db5"       # the welder's energy (Energy_A, 2 x 2 frames)
RING = "4123cee5-6ae8-4c3a-90c5-1e08f44e36cc"         # the explosions' wave (ExplosionBlast)
RIFLE_VISUALS = "CharacterTools/Rifle/ProjectileRifle_VisualsDefinition.def"   # (its impacts by material)
RIFLE_TRACER = "CharacterTools/Rifle/ProjectileRifle_AudioVisualEffectDefinition.def"   # its tracer's effect and sound
CHARACTER_HIT = "Characters/System/CharacterHit.def"
FAR = 1500     # m: how far off an effect is drawn
STILL = 1.0    # m/s: a streak that stays put (it needs a speed: its length is radius x speed x streak)
TRACER_GAP = 0.2     # s: the longest between two tracers of a gun (Core's GPUParticlesSettings: 0.1 + up to 0.1)

SIZE = 254 / 255     # what a size that doesn't change comes out as (8 bits, signed)


def half(x: float) -> float:
    """The nearest half float."""
    return struct.unpack("<e", struct.pack("<e", x))[0]


def kept(p) -> tuple:
    """Where a point (an Offset) comes out: each part in 8 bits of the biggest one, a half float."""
    n = half(max(abs(c) for c in p))
    return tuple(n * (2 * max(0, min(255, round(255 * (0.5 + 0.5 * c / n)))) - 255) / 255 for c in p)


def direction(d) -> tuple:
    """What to write for an emitter to face along d (unit)."""
    return (d[0], d[1], -d[2]) if math.hypot(d[0], d[1]) > 2e-4 else (0, 0, math.copysign(1, d[2]))


# ---------------------------------------------------------------- textures
FRAMES = 8                  # bolts in the atlas, side by side
FRAME_W, FRAME_H = 64, 512  # each one's texels: across the bolt, along it
COIL_FRAMES, COIL_W, COIL_H = 8, 40, 256   # the coil's arcs: across, along
COIL_OUTER = 0.0217            # m: the coil's own outside (the glass housing's: its layout's)


def png_grey(w, h, rows) -> bytes:
    """An 8-bit grey PNG of rows of 0..1 values."""
    raw = b"".join(b"\x00" + bytes(max(0, min(255, round(255 * v))) for v in row) for row in rows)

    def chunk(t, c):
        return struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def bolt_path(rng, n=9, rough=0.55):
    """A jagged path down a frame: (u, v) points from the top middle (the emitter) to the bottom, by midpoint
    displacement; its sway grows from nothing at the top (the bolt leaves the orb) and fades at its far end."""
    pts = [(0.5, 0.0), (0.5 + rng.uniform(-0.12, 0.12), 1.0)]
    amp = 0.22
    for _ in range(n):
        out = []
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            vm = (v0 + v1) / 2
            room = min(1.0, vm * 6)   # (close to the emitter it hardly sways)
            out += [(u0, v0), ((u0 + u1) / 2 + rng.uniform(-amp, amp) * room, vm)]
        out.append(pts[-1])
        pts = out
        amp *= rough
    return [(min(0.9, max(0.1, u)), v) for u, v in pts]


def branch(rng, path, length=0.25):
    """A fork off a path: from one of its points, angled off to one side, jagged too."""
    k = rng.randrange(len(path) // 6, len(path) * 3 // 4)
    u0, v0 = path[k]
    side = rng.choice((-1, 1))
    pts = [(u0, v0)]
    steps = 10
    for i in range(1, steps + 1):
        t = i / steps
        pts.append((u0 + side * t * rng.uniform(0.18, 0.3) + rng.uniform(-0.03, 0.03), v0 + t * length))
    return [(min(0.95, max(0.05, u)), min(1.0, v)) for u, v in pts]


def lightning_atlas(seed=7):
    """The bolts' atlas, FRAMES across: each a white-hot core along a jagged path in a soft glow, a fork or two dimmer,
    fading out toward its far end. Returns (width, height, rows)."""
    rng = random.Random(seed)
    W, H = FRAME_W * FRAMES, FRAME_H
    img = [[0.0] * W for _ in range(H)]
    core_w, glow_w = 1.9, 6.0   # texels: the core's and the glow's width (across a frame; 1.3 and 5 until v7)

    def draw(f, path, strength):
        segs = list(zip(path, path[1:]))
        for (u0, v0), (u1, v1) in segs:
            x0, y0, x1, y1 = u0 * FRAME_W, v0 * FRAME_H, u1 * FRAME_W, v1 * FRAME_H
            lo_y, hi_y = int(min(y0, y1) - glow_w * 2), int(max(y0, y1) + glow_w * 2) + 1
            lo_x, hi_x = int(min(x0, x1) - glow_w * 2), int(max(x0, x1) + glow_w * 2) + 1
            dx, dy = x1 - x0, y1 - y0
            ll = dx * dx + dy * dy or 1e-9
            for y in range(max(0, lo_y), min(H, hi_y)):
                fade = 1.0 - max(0.0, (y / H - 0.78) / 0.22) ** 1.5   # (its far end dissipating)
                for x in range(max(0, lo_x), min(FRAME_W, hi_x)):
                    t = max(0.0, min(1.0, ((x + 0.5 - x0) * dx + (y + 0.5 - y0) * dy) / ll))
                    ex, ey = x + 0.5 - (x0 + t * dx), y + 0.5 - (y0 + t * dy)
                    d2 = ex * ex + ey * ey
                    v = strength * fade * (math.exp(-d2 / (core_w * core_w)) + 0.35 * math.exp(-d2 / (glow_w * glow_w)))
                    px = f * FRAME_W + x
                    if v > img[y][px]:
                        img[y][px] = v
    for f in range(FRAMES):
        main = bolt_path(rng)
        draw(f, main, 1.0)
        for _ in range(rng.choice((1, 2, 2, 3))):
            draw(f, branch(rng, main, rng.uniform(0.12, 0.3)), 0.55)
    return W, H, img


def reach_path(rng, n=9, amp=0.30, rough=0.56):
    """A jagged path down a frame from its top middle to its bottom middle (the gun to what it strikes), swaying between."""
    pts = [(0.5, 0.0), (0.5, 1.0)]
    for _ in range(n):
        out = []
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            vm = (v0 + v1) / 2
            out += [(u0, v0), ((u0 + u1) / 2 + rng.uniform(-amp, amp) * min(1.0, vm * 7, (1 - vm) * 7), vm)]
        out.append(pts[-1])
        pts = out
        amp *= rough
    return [(min(0.9, max(0.1, u)), v) for u, v in pts]


def drawn(W, H, frames, paths, core_w, glow_w, glow, ends, glow_ends=None, taper=None):
    """An atlas of frames side by side, each its paths [(points, strength)]: a thin bright core in a faint glow, dimmed by
    ends(v) along it (the glow by glow_ends(v) too), both taper(v) times as wide. Returns (width, height, rows)."""
    img = [[0.0] * (W * frames) for _ in range(H)]
    widest = max(taper(i / 64) for i in range(65)) if taper else 1.0
    for f in range(frames):
        for path, strength in paths[f]:
            for (u0, v0), (u1, v1) in zip(path, path[1:]):
                x0, y0, x1, y1 = u0 * W, v0 * H, u1 * W, v1 * H
                dx, dy = x1 - x0, y1 - y0
                ll = dx * dx + dy * dy or 1e-9
                reach = glow_w * 2 * widest
                for y in range(max(0, int(min(y0, y1) - reach)), min(H, int(max(y0, y1) + reach) + 1)):
                    k = strength * ends((y + 0.5) / H)
                    g = glow * glow_ends((y + 0.5) / H) if glow_ends else glow
                    t = taper((y + 0.5) / H) if taper else 1.0
                    cw, gw = core_w * t, glow_w * t
                    for x in range(max(0, int(min(x0, x1) - reach)), min(W, int(max(x0, x1) + reach) + 1)):
                        s = max(0.0, min(1.0, ((x + 0.5 - x0) * dx + (y + 0.5 - y0) * dy) / ll))
                        ex, ey = x + 0.5 - (x0 + s * dx), y + 0.5 - (y0 + s * dy)
                        d2 = ex * ex + ey * ey
                        edge = min(1.0, (x + 0.5) / 3, (W - x - 0.5) / 3)
                        v = k * edge * (math.exp(-d2 / (cw * cw)) + g * math.exp(-d2 / (gw * gw)))
                        if v > img[y][f * W + x]:
                            img[y][f * W + x] = v
    return W * frames, H, img


def layered(W, H, frames, paths, core_w, glow_w, glow, ends, glow_ends, bold=1.0, sheath=0.0, sheath_w=0.16, side=0.16):
    """As drawn(), bolder and quicker with wide glows: paths [(points, strength, width(v))]; the core bold
    times as bright, cut off at 1 (a flat top); the glow drawn on a grid a quarter as fine and smoothed up; a sheath, a
    soft glow down each frame's middle (sheath_w of its width either side, dimmed as the glow), the air glowing round the
    bolt; everything fading out within side of the frame's width of its sides. Returns (width, height, rows)."""
    q = 4
    cw_, ch = W // q, H // q
    core = [[0.0] * (W * frames) for _ in range(H)]
    halo = [[0.0] * (cw_ * frames) for _ in range(ch)]

    def stroke(img, w, h, base, path, strength, width, size, reach, flat, k_of):
        for (u0, v0), (u1, v1) in zip(path, path[1:]):
            x0, y0, x1, y1 = u0 * w, v0 * h, u1 * w, v1 * h
            dx, dy = x1 - x0, y1 - y0
            ll = dx * dx + dy * dy or 1e-9
            for y in range(max(0, int(min(y0, y1) - reach)), min(h, int(max(y0, y1) + reach) + 1)):
                vv = (y + 0.5) / h
                k = strength * k_of(vv)
                r = size * width(vv)
                inv = 1 / (r * r)
                row = img[y]
                for x in range(max(0, int(min(x0, x1) - reach)), min(w, int(max(x0, x1) + reach) + 1)):
                    s = ((x + 0.5 - x0) * dx + (y + 0.5 - y0) * dy) / ll
                    s = 0.0 if s < 0 else 1.0 if s > 1 else s
                    ex, ey = x + 0.5 - x0 - s * dx, y + 0.5 - y0 - s * dy
                    e = flat * math.exp(-(ex * ex + ey * ey) * inv)
                    e = k * (1.0 if e > 1.0 else e)
                    if e > row[base + x]:
                        row[base + x] = e
    for f in range(frames):
        for path, strength, width in paths[f]:
            most = max(width(i / 64) for i in range(65))
            stroke(core, W, H, f * W, path, strength, width, core_w, 2.2 * core_w * most, bold, ends)
            stroke(halo, cw_, ch, f * cw_, path, strength, width, glow_w / q, 2.0 * glow_w * most / q, 1.0,
                   lambda v: glow * ends(v) * glow_ends(v))
    fade = max(3.0, side * W)
    sides = [min(1.0, (x + 0.5) / fade, (W - x - 0.5) / fade) for x in range(W)]
    sides = [s * s * (3 - 2 * s) for s in sides]
    across = [sheath * math.exp(-(((x + 0.5) / W - 0.5) / sheath_w) ** 2) for x in range(W)]
    # (the glow smoothed up: each texel between its 4 nearest cells, within its own frame)
    cols = []
    for x in range(W):
        c = min(cw_ - 1.0, max(0.0, (x + 0.5) / q - 0.5))
        i = min(cw_ - 2, int(c))
        cols.append((i, c - i))
    img = []
    for y in range(H):
        vv = (y + 0.5) / H
        c = min(ch - 1.0, max(0.0, (y + 0.5) / q - 0.5))
        j = min(ch - 2, int(c))
        b = c - j
        lo, hi = halo[j], halo[j + 1]
        dim = ends(vv) * glow_ends(vv)
        crow = core[y]
        row = [0.0] * (W * frames)
        for f in range(frames):
            o, oc = f * W, f * cw_
            for x in range(W):
                i, a = cols[x]
                g = (lo[oc + i] * (1 - a) + lo[oc + i + 1] * a) * (1 - b) + (hi[oc + i] * (1 - a) + hi[oc + i + 1] * a) * b
                row[o + x] = sides[x] * (crow[o + x] + g + dim * across[x])
        img.append(row)
    return W * frames, H, img


def reach_atlas(seed=31):
    """The tracer's bolts, FRAMES across: from end to end (no fading out: it ends at what it strikes), two or three forks;
    thickest at the gun (v 0), 0.6 as thick where it strikes (cores 1.15 texels across until v7)."""
    rng = random.Random(seed)
    paths = []
    for _ in range(FRAMES):
        main = reach_path(rng)
        paths.append([(main, 1.0)] + [(branch(rng, main, rng.uniform(0.08, 0.2)), 0.5) for _ in range(rng.choice((2, 2, 3)))])
    return drawn(FRAME_W, FRAME_H, FRAMES, paths, 2.5, 7.0, 0.12, lambda v: min(1.0, v / 0.01, 0.35 + (1 - v) / 0.06),
                 taper=lambda v: 1.0 - 0.4 * v)


def coil_atlas(seed=23):
    """The coil's arcs, COIL_FRAMES across: each a jagged arc along its frame, fading at both ends, sometimes forked."""
    rng = random.Random(seed)
    paths = []
    for _ in range(COIL_FRAMES):
        pts, amp = [(rng.uniform(0.25, 0.75), 0.04), (rng.uniform(0.25, 0.75), 0.96)], 0.34
        for _ in range(6):
            out = []
            for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
                out += [(u0, v0), ((u0 + u1) / 2 + rng.uniform(-amp, amp), (v0 + v1) / 2)]
            out.append(pts[-1])
            pts = out
            amp *= 0.55
        main = [(min(0.88, max(0.12, u)), v) for u, v in pts]
        paths.append([(main, 1.0)] + ([(branch(rng, main, 0.2), 0.6)] if rng.random() < 0.6 else []))
    return drawn(COIL_W, COIL_H, COIL_FRAMES, paths, 1.5, 4.5, 0.25, lambda v: min(1.0, v / 0.16, (1 - v) / 0.16))


def glow_strip(w=64, h=256):
    """A soft glow along a bolt: bright down its middle, soft to its sides, fading out toward its far end."""
    rows = []
    for y in range(h):
        v = (y + 0.5) / h
        along = min(1.0, v / 0.01) * (1.0 - max(0.0, (v - 0.6) / 0.4) ** 1.2)
        rows.append([along * math.exp(-((2 * (x + 0.5) / w - 1) / 0.38) ** 2) for x in range(w)])
    return w, h, rows


# the mod's own textures: {key: (name, its picture, frames across, down)}
ATLASES = {"bolts": ("TeslaBolts", lightning_atlas, FRAMES, 1), "reach": ("TeslaReach", reach_atlas, FRAMES, 1),
           "coil": ("TeslaCoilArcs", coil_atlas, COIL_FRAMES, 1), "strip": ("TeslaGlowStrip", glow_strip, 1, 1)}


def write_texture(vanilla: Path, assets: Path, put_def, idf, name: str, picture) -> str:
    """A monochrome particle texture of the mod's own (picture: (w, h, rows)), as the game's soft dot's settings have
    it: <name>.png and <name>.comptex, their ids idf("Image") and idf("Texture"). Returns the texture's id."""
    doc = read_json(vanilla.joinpath(*TEXTURE_TEMPLATE))
    sources = doc["$Value"]["PresetModel"]["TextureSourceModels"]
    if not sources or not str(sources[0].get("Texture", "")).startswith("{G}"):
        raise Fail("the game's soft dot texture isn't as it was (its comptex)")
    png = png_grey(*picture)
    path = assets / f"{name}.png"
    if not path.exists() or path.read_bytes() != png:
        path.write_bytes(png)
    meta(path, idf("Image"))
    sources[0]["Texture"] = "{G}" + idf("Image")
    put_def(f"{name}.comptex", doc, idf("Texture"))
    return idf("Texture")


# ---------------------------------------------------------------- effects
def write_effects(vanilla: Path, assets: Path, put_def, idf, effects: dict) -> dict:
    """Particle effects {name: dict(emitters={name: emitter}, once=seconds or None (looping), far=m, light=dict(range,
    intensity, color, life) or None)}, each effect and emitter <name>[_<emitter>].def, ids idf(...). An emitter:
        texture: bolts (the lightning atlas), reach (the same end to end), coil (the coil's arcs), strip (a soft glow along a
        bolt), others of ATLASES, soft, energy, ring, dot, weld_spark, weld_core;
        streak (its multiplier), axis (an axis billboard), back (facing back, +Z), up (a hit effect's: along its +Y), down (the
        other way), dir (any way: a unit vector), disc (flat, square to its way), local, start (s after the effect's start),
        sharpen, spin, collide, steady, first (drawn over the gun in first person: only for what sits on it); pps or burst,
        life, life_var (s), inner, cone (degrees: from inner to inner + cone),
        speed, speed_var, size, shell, offset, inherit, mono; radius, thickness, color (linear RGB + alpha),
        emissivity over each particle's life [(t, value)]; soft, oit; fps (the atlas's frames a second: the bolts'); camsoft
        (m: what of it is nearer the camera than this goes, faded in over the next metre: the shader's CameraSoftRadius).
    Returns {name: id}."""
    used = {e["texture"] for spec in effects.values() for e in spec["emitters"].values()}
    textures = {"dot": SOFT_DOT, "weld_spark": WELD_SPARK, "weld_core": WELD_CORE, "soft": SOFT, "energy": ENERGY, "ring": RING}
    for key, (name, picture, _, _) in ATLASES.items():
        if key in used:
            textures[key] = write_texture(vanilla, assets, put_def, lambda k, key=key: idf(f"{key}:{k}"), name, picture())
    template = read_json(vanilla.joinpath(*EMITTER_TEMPLATE))
    tv = template["$Value"]
    want = {"AccelerationFactor", "ParticlesPerSecond", "ParticleLifeSpan", "EmitterSize", "EmitterShellThickness", "ConeAngle",
            "ConeInnerAngle", "LinearVelocity", "LinearVelocityVariance", "Color", "ScatteringIntensity", "Emissivity",
            "ParticleSize", "ParticleThickness", "Offset"}
    flags = {"EnableAxisOrientedBillboard", "EnableLocalSpaceSimulation", "EnableCollisions", "EnhanceVisibility",
             "EnableLighting", "EnableRandomRotation", "EnableStreaks", "AlwaysVisibleInFirstPersonView", "EnableExposureCompensation"}
    if not want <= set(tv["TimeLines"]) or not flags <= set(tv["EmitterFlags"]) or "NumFramesInAtlas" not in tv["AnimationParameters"]:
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

        def one(t, value):
            tl[t] = {"KeyFrames": {"_data": [frame(0, value)]}}

        def life(t, points):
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
        life("AccelerationFactor", [(0, 0), (1, 0)])
        life("ScatteringIntensity", [(0, 0), (1, 0)])
        life("Color", [(at, v4(*c)) for at, c in e["color"]])
        life("Emissivity", e["emissivity"])
        life("ParticleSize", e["radius"])
        life("ParticleThickness", e.get("thickness", [(0, 1), (1, 1)]))
        on = {"EnableLighting"}
        for key, flag in (("local", "EnableLocalSpaceSimulation"), ("sharpen", "EnhanceVisibility"), ("spin", "EnableRandomRotation"),
                          ("streak", "EnableStreaks"), ("collide", "EnableCollisions"), ("first", "AlwaysVisibleInFirstPersonView"),
                          ("axis", "EnableAxisOrientedBillboard"), ("steady", "EnableExposureCompensation"),
                          ("disc", "EnableLocalRotation"), ("disc", "EnableAlphaAnisotropy")):
            if e.get(key):
                on.add(flag)
        v["EmitterFlags"] = {k: k in on for k in v["EmitterFlags"]}
        v["EmissionParameters"].update({"ParticleBurst": e.get("burst", 0), "ParticleLifeSpanVariance": e.get("life_var", 0),
                                        "Direction": v4(*direction(e["dir"])) if e.get("dir") else v4(0, 1, 0) if e.get("up")
                                        else v4(0, -1, 0) if e.get("down") else v4(0, 0, 1 if e.get("back") else -1),
                                        "AngularVelocity": 0, "AngularVelocityVariance": 0,
                                        "RotationAngle": v4(90, 0, 0) if e.get("up") and e.get("disc") else v4(0, 0, 0),
                                        "RotationAngleVariance": v4(0, 0, 0)})
        v["EmissionParameters"].pop("IsParameterDriven", None)
        v["SimulationParameters"].update({"Bounciness": e.get("bounce", 0), "AngularVelocityCollisionMultiplier": 0,
                                          "CollisionCountToKill": 1 if e.get("collide") else 0,
                                          "EmitterMotionInheritance": e.get("inherit", 1 if e.get("local") else 0)})
        v["RenderingParameters"].update({"AmbientMultiplier": 10, "HueColorVariance": 0, "SaturationColorVariance": 0,
                                         "ValueColorVariance": 0, "SoftParticleDistanceScale": e.get("soft", 0.5),
                                         "ShadowParticleAlphaMultiplier": 0, "StreakMultiplier": e.get("streak", 0),
                                         "OITWeightFactor": e.get("oit", 1), "CameraSoftRadius": e.get("camsoft", 0), "CameraBias": 0,
                                         "ParticleSizeVariance": 0, "DistanceScalingFactor": 0, "MaxDistanceScale": 1})
        anim = v["AnimationParameters"]
        for k in ("FlowMapTexture", "FlowMapStrength"):
            anim.pop(k, None)
        across, down = ATLASES[e["texture"]][2:] if e["texture"] in ATLASES else (2, 2) if e["texture"] == "energy" else (1, 1)
        frames = across * down
        anim.update({"NumFramesInAtlas": {"X": across, "Y": down}, "FirstFrameIndex": 0,
                     "NumFramesInAnimation": frames, "AnimationFramerate": e.get("fps", 1),
                     "AnimationStartTimeVariance": frames / e.get("fps", 1) if frames > 1 else 0,
                     "AtlasTexture": "{G}" + textures[e["texture"]],
                     "TextureIsMonochromatic": e.get("mono", True), "TextureIsAdditive": True})
        put_def(f"{effect}_{name}.def", doc, v["Guid"])
        return v["Guid"]

    def light(effect, spec, run):
        doc = read_json(vanilla.joinpath(*LIGHT_TEMPLATE))
        lv = doc["$Value"]
        lv["Guid"] = idf(f"{effect}:Light")
        tl = lv["TimeLines"]
        if not {"Position", "Color", "Range", "Intensity"} <= set(tl):
            raise Fail("the game's ion thruster light isn't as it was (" + "/".join(LIGHT_TEMPLATE) + ")")

        def frames(name, value):
            return {"KeyFrames": {"_data": [{"Key": idf(f"{effect}:light:{name}"), "Value": {"Value": value, "Key": 0}}]}}
        tl["Position"] = frames("position", v4(0, 0, 0))
        tl["Color"] = frames("color", v4(*spec["color"], 1))
        tl["Range"] = frames("range", spec["range"])
        tl["Intensity"] = frames("intensity", spec["intensity"])
        # (no longer than its effect: the game refuses the effect otherwise, and with it the world: "Lights duration
        # cannot exceed the duration of the effect", a 0.1 s light on the 0.077 s shot effect)
        lv.update({"FlareDefinition": None, "LifeTime": min(spec["life"], run)})
        put_def(f"{effect}_Light.def", doc, lv["Guid"])
        return lv["Guid"]

    ids = {}
    for name, spec in effects.items():
        doc = copy.deepcopy(effect_template)
        v = doc["$Value"]
        run = spec.get("once") or 2.0
        v.update({"Guid": idf(name), "EffectDuration": run, "EffectDurationVariation": 0, "EffectMaxDistance": spec.get("far", FAR),
                  "IsLooping": spec.get("once") is None, "IsParameterDriven": False, "ParticleAudio": None,
                  "ParticleLight": [{"Key": idf(f"{name}:light"), "Value": light(name, spec["light"], run)}] if spec.get("light") else []})
        v["ParticleEmitters"] = [{"Key": idf(f"{name}:{k}"),
                                  "Value": {"Definition": emitter(name, k, e),
                                            "Parameters": {"GlobalScaleFactor": 1, "EmitterLifeTime": round(run - e["start"] - 0.005, 4) if e.get("start") else run,
                                                           "EmitterStartTime": e.get("start", 0),
                                                           "GravityMultiplier": 0, "WindMultiplier": 0}}}
                                 for k, e in spec["emitters"].items()]
        put_def(f"{name}.def", doc, v["Guid"])
        ids[name] = v["Guid"]
    return ids


def write_set(vanilla: Path, put_def, idf, name: str, effects: list) -> str:
    """A set of effects (ids), one of them picked at random each time (as the game's hit sparks have). Returns its id."""
    doc = read_json(vanilla.joinpath(*SET_TEMPLATE))
    if "ParticleEffectSetDefinition" not in doc["$Type"] or set(doc["$Value"]["Effects"][0]["Value"]) != {"Effect", "Weight"}:
        raise Fail("the game's particle effect sets aren't as they were (" + "/".join(SET_TEMPLATE) + ")")
    doc["$Value"] = {"Guid": idf(name), "Effects": [{"Key": idf(f"{name}:{i}"), "Value": {"Effect": e, "Weight": 1}}
                                                    for i, e in enumerate(effects)]}
    put_def(f"{name}.def", doc, idf(name))
    return idf(name)


# the material groups the rifle's round has no impact for (the game's own would play): the group whose impact they take
STAND_INS = {"CrackedSoilMaterialGroup": "SoilMaterialGroup", "DesertRockMaterialGroup": "RockMaterialGroup",
             "FbxRocksMaterialGroup": "RockMaterialGroup", "IceMaterialGroup": "SnowIceMaterialGroup",
             "MeteorMaterialGroup": "RockMaterialGroup", "RagdollMaterialGroup": "CharacterMaterialGroup",
             "VolcanicSandMaterialGroup": "SandMaterialGroup"}   # (any other: the grids')


def write_visuals(vanilla: Path, put_def, idf, stem: str, impact: str, tracer=None, facing="HitNormal", scale=0, sound=None,
                  everything=False) -> str:
    """A round's visuals: its tracer the effect given (silent), and at each kind of thing it strikes the impact effect given,
    facing along the surface's normal or (IncidentDirection) back along the shot, at that scale (0: the game's, half); with
    that sound (none: bullet ricochets don't suit lightning) but on characters (they sound hit). The rifle's own table of
    materials (everything: with the groups it hasn't), its AV effects copied (whole definitions and partial ones). Returns
    the visuals' id."""
    game = read_json(vanilla / RIFLE_VISUALS)
    gv = game["$Value"]
    if tracer:
        trail = read_json(vanilla / RIFLE_TRACER)
        if trail["$Value"]["Guid"] != gv["TracerEffect"] or "ParticleEffectDefinition" not in trail["$Value"]:
            raise Fail("the rifle round's tracer isn't as it was (" + RIFLE_TRACER + ")")
        trail["$Value"].update({"Guid": idf("tracer"), "AudioEffect": None, "ParticleEffectDefinition": tracer})
        put_def(f"{stem}_Tracer_AudioVisualEffectDefinition.def", trail, idf("tracer"))
    character = read_json(vanilla / CHARACTER_HIT)["$Value"]["Guid"]
    effects = {}
    configs = vanilla / "System" / "Configurations" / "Effects"
    folder = configs / "AudioVisualEffects"
    for f in sorted(folder.glob("*.def")) + sorted(folder.glob("*.partialdef")) + [vanilla / CHARACTER_HIT]:
        d = read_json(f)
        v = d["$Value"].get("Manipulator") or d["$Value"]
        effects[v.get("Guid")] = (d, f.suffix)
    hits = dict(gv["ImpactMaterialEffectList"])
    if everything:
        groups = {f.stem: read_json(f)["$Value"]["Guid"] for f in sorted((configs / "MaterialGroups").glob("*.def"))}
        for name, guid in groups.items():
            if guid not in hits:
                stand_in = groups.get(STAND_INS.get(name, "GridMaterialGroup"))
                if stand_in not in hits:
                    raise Fail(f"the game's material group {name} has no impact to stand in for its own")
                hits[guid] = hits[stand_in]
    table = {}
    for group, av in hits.items():
        if av not in effects:
            raise Fail(f"the rifle round's impact for material group {group} ({av}) wasn't found")
        doc, suffix = copy.deepcopy(effects[av][0]), effects[av][1]
        v = doc["$Value"].get("Manipulator") or doc["$Value"]
        v.update({"Guid": idf(f"impact:{group}"), "ParticleEffectDefinition": impact, "ProjectileHitOrientation": facing})
        if av != character:
            v["AudioEffect"] = sound
        put_def(f"{stem}_Impact_{group[:8]}{suffix}", doc, v["Guid"])
        table[group] = v["Guid"]
    gv.update({"Guid": idf("visuals"), "TracerEffect": idf("tracer") if tracer else None, "TracerVelocityMultiplier": 1,
               "ImpactMaterialEffectList": table, "CriticalImpactMaterialEffectList": {}, "ImpactScale": scale,
               "RespectProjectileAreaEffectsRadius": False})
    put_def(f"{stem}_ProjectileVisualsDefinition.def", game, gv["Guid"])
    return gv["Guid"]


def shot_ticks(rpm: float) -> int:
    """The game's 60 Hz ticks between a weapon's shots (its cooldown counted down a tick at a time, the shot on the tick
    after it runs out: ProjectileWeaponBaseComponent.ShootJob)."""
    return math.ceil(3600 / rpm - 1e-6) + 1


def rpm_for(ticks: int) -> float:
    """Rounds a minute for a shot every this many ticks (the middle of the range that gives it)."""
    return round(3600 / (ticks - 1.5), 1)


def slots(shots_per_second: float, life_s: float) -> int:
    """How many muzzle effects the gun must keep at once so none ends before its particles' life does."""
    return max(5, math.ceil(shots_per_second * life_s * 1.25) + 2)


def longest_life(effect: dict) -> float:
    """An effect's longest-lived particle (s): its emission time and the longest life after it."""
    return (effect.get("once") or 0) + max(e["life"] + e.get("life_var", 0) for e in effect["emitters"].values())


# ---------------------------------------------------------------- the gun's
def tesla_effects(colour, core, interval: float, housing: tuple) -> dict:
    """The gun's (its bolt itself: tools/tesla/gunbolt.py):
      - each shot, on the gun and moving with it: short arcs leaping off the orb along the barrel and round it, crackle and
        energy on it, a small flash with a blue light; and inside the glass housing (housing: its middle behind the Barrel
        dummy along +Z, its half length between its end rings, its radius, m) arcs crawling along the coil and tiny sparks
        on it: on a long ellipsoid's middle, outside the coil, none wider than the glass.
    Where it strikes (facing back along the shot, at its own size since v8: write_visuals' IncidentDirection, scale 1): a
    flash of energy, sparks and short arcs flying back off it, a blue glow, all a little back off the hit (what's beyond it
    is taken away: gunbolt.beyond)."""
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    behind, half, radius = housing
    ARC, WIDE, SPARK = 0.052, 0.0040, 0.0050             # (a coil arc's length, half its width; a spark's radius)
    BAND = 0.4                                           # (the share of the ellipsoid's length they're on)
    orb = (0, 0, 0.023)                                  # (the orb's middle, behind the Barrel dummy)

    def stay(length, r):   # (a streak that stays put: this long)
        return dict(speed=STILL, streak=length / (r * STILL), local=True, steady=True, soft=0.05, oit=1)

    def fading(a, b, at=0.6):
        return [(0, (*a, 1)), (at, (*a, 1)), (1, (*b, 0))]

    def in_glass(wide, long):   # (sitting inside the glass, this far across and along either way from its middle)
        out = radius - wide - 0.0003
        if out * math.sqrt(1 - BAND * BAND) < COIL_OUTER:
            raise Fail("the coil's arcs would be inside it")
        off = math.degrees(math.acos(BAND))
        return dict(local=True, steady=True, first=True, shell=0, inner=2 * off, cone=360 - 4 * off, soft=0, oit=1,
                    size=(out, out, (half - long - 0.004) / BAND))
    gun = {
        # (leaping off the orb: along the barrel, and round it)
        "Root": dict(stay(0.42, 0.05), texture="bolts", burst=1, life=0.06, life_var=0.02, cone=14, offset=(0, 0, 0.006),
                     radius=[(0, 0.05), (1, 0.05)], color=fading(pale, colour), emissivity=[(0, 14), (1, 6)], fps=60),
        "Forks": dict(stay(0.28, 0.04), texture="bolts", burst=3, life=0.05, life_var=0.02, cone=70, offset=(0, 0, 0.01),
                      radius=[(0, 0.04), (1, 0.04)], color=fading(pale, colour), emissivity=[(0, 12), (1, 5)], fps=60),
        "Crackle": dict(stay(0.07, 0.012), texture="bolts", first=True, burst=6, life=0.05, life_var=0.025, cone=250, offset=orb,
                        size=(0.016, 0.016, 0.016), shell=0, radius=[(0, 0.012), (1, 0.012)], color=fading(pale, colour), emissivity=[(0, 16), (1, 7)], fps=60),
        "Energy": dict(texture="energy", local=True, steady=True, first=True, spin=True, fps=45, burst=2, life=0.06, life_var=0.02, offset=orb, soft=0.05,
                       radius=[(0, 0.055), (1, 0.075)], color=fading(pale, colour, 0.4), emissivity=[(0, 6), (1, 3)]),
        "Flash": dict(texture="soft", local=True, steady=True, burst=1, life=0.05, offset=orb, soft=0.05, radius=[(0, 0.11), (1, 0.08)],
                      color=fading(pale, colour, 0.3), emissivity=[(0, 5), (1, 2)]),
        "CoilArcs": dict(in_glass(WIDE, ARC / 2), texture="coil", axis=True, burst=22, life=0.05, life_var=0.025, fps=40,
                         offset=(0, 0, behind + ARC / 2), radius=[(0, ARC / 2), (1, ARC / 2)],
                         thickness=[(0, 2 * WIDE / ARC), (1, 2 * WIDE / ARC)], color=fading(pale, colour), emissivity=[(0, 30), (1, 14)]),
        "CoilSparks": dict(in_glass(SPARK, SPARK), texture="soft", burst=12, life=0.04, life_var=0.02, offset=(0, 0, behind),
                           radius=[(0, SPARK), (1, 0.6 * SPARK)], color=fading(pale, colour, 0.3), emissivity=[(0, 30), (1, 10)]),
    }
    return {
        "TeslaBolt": dict(once=interval * 1.15, far=FAR, light=dict(range=4.0, intensity=10.0, color=colour, life=0.1), emitters=gun),
        # (at its own size since v8: half the old radii, speeds and sizes, which the game's default impact scale halved)
        "TeslaImpact": dict(once=0.5, far=FAR, light=dict(range=3.0, intensity=18.0, color=colour, life=0.1), emitters={
            "Flash": dict(texture="soft", steady=True, burst=1, life=0.08, soft=0.1, offset=(0, 0.07, 0), radius=[(0, 0.1), (1, 0.065)],
                          color=fading(core, colour, 0.4), emissivity=[(0, 22), (1, 8)]),
            "Energy": dict(texture="energy", steady=True, spin=True, fps=45, burst=2, life=0.1, life_var=0.03, soft=0.1, offset=(0, 0.06, 0),
                           radius=[(0, 0.05), (1, 0.1)], color=fading(pale, colour, 0.4), emissivity=[(0, 7), (1, 4)]),
            "Sparks": dict(texture="weld_spark", up=True, burst=12, life=0.2, life_var=0.3, cone=200, speed=1.5, speed_var=0.75, streak=15,
                           size=(0.02, 0.02, 0.02), shell=0, radius=[(0, 0.001), (1, 0.001)], thickness=[(0, 0.2), (1, 0.2)],
                           color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3500), (0.7, 3000), (1, 700)],
                           soft=0, oit=1),
            # (arcs leaping back off what it strikes, small and many)
            "Arcs": dict(texture="bolts", up=True, steady=True, speed=STILL, streak=0.15 / (0.0225 * STILL), burst=6, life=0.07, life_var=0.03, cone=200,
                         radius=[(0, 0.0225), (1, 0.0225)], color=fading(pale, colour), emissivity=[(0, 14), (1, 6)], fps=60, soft=0.05, oit=1),
            "Glow": dict(texture="soft", steady=True, burst=1, life=0.15, soft=0.2, offset=(0, 0.16, 0), radius=[(0, 0.22), (1, 0.3)],
                         color=[(0, (*colour, 0.7)), (1, (*colour, 0))], emissivity=[(0, 2.4), (1, 1.2)]),
        }),
    }
