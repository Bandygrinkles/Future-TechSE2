"""Paints the Plasma Cannon's orb and what it sheds, made here from nothing (no one else's picture), in Blender (numpy is Blender's): a ball of solar
plasma seen from outside, FRAMES of it side by side: bright filaments of energy winding and boiling over its surface as it
turns, hot regions swelling and fading, a bright limb, a ragged corona. LOOP frames on, it's back where it began (the frames
after that repeat the first: a particle's next frame). Grey: its colour is the particles' (tools/laserfx.py). Beside it
<out>Flow.png: how far each spot moves as it turns to the next frame (the game blends frames along it: red to the right,
green up, in DRIFT of a frame's width); and LaserWisps.png: two puffs of plasma swelling and tearing into wisps, 32 frames each.
(the user: "a similar pulsating green plasma effect similar to the solar plasma energy fluctuation patterns... inside
of delfos", the game's brown dwarf.)

    blender --background --factory-startup --python tools/make_plasma.py -- assets/effects/LaserPlasma.png [--size px a frame]
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from ftpng import write_png  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
SIZE = int(argv[argv.index("--size") + 1]) if "--size" in argv else 256
ACROSS = 8                      # frames across, and down
FRAMES = ACROSS * ACROSS
LOOP = 60                       # frames it takes to come round
REACH = 1.32                    # a frame's half width, in the ball's radius
BEATS = 5                       # the noise's cells through the loop (how much it changes)
TILT = 0.42                     # its axis leans this much (it turns once a loop)
DRIFT = 2 * np.pi / LOOP / (2 * REACH)   # the farthest a spot moves from a frame to the next, in a frame's width
FLOW = 64                       # px a frame in the flow's picture

rng = np.random.default_rng(20261122)
PERM = np.concatenate([rng.permutation(256)] * 3).astype(np.int64)
GRAD = rng.standard_normal((256, 4))
GRAD /= np.linalg.norm(GRAD, axis=1)[:, None]


def noise(p, w, period, seed=0):
    """Gradient noise at points p (n, 3), w along the loop (its cells repeat after period)."""
    q = np.concatenate([p, np.full((len(p), 1), w)], 1)
    i = np.floor(q).astype(np.int64)
    f = q - i
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = np.zeros(len(p))
    for c in range(16):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1, c >> 3 & 1])
        k = i + o
        kw = np.mod(k[:, 3], period)
        h = PERM[PERM[PERM[PERM[(k[:, 0] + seed * 37) & 255] + (k[:, 1] & 255)] + (k[:, 2] & 255)] + (kw + seed * 11 & 255)] & 255
        weight = np.prod(np.where(o == 1, u, 1 - u), 1)
        out += weight * np.einsum("ij,ij->i", GRAD[h], f - o)
    return out * 1.55


def fbm(p, w, period, seed, octaves, gain=0.55):
    s, a, n = 0.0, 1.0, 0.0
    for k in range(octaves):
        s = s + a * noise(p * 2 ** k, w * (1 + k % 2), period * (1 + k % 2), seed + 5 * k)
        n += a
        a *= gain
    return s / n


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def turn(angle):
    """The ball turned that much round its leaning axis."""
    x, y, z = np.sin(TILT), np.cos(TILT), 0.0
    c, s, k = np.cos(angle), np.sin(angle), 1 - np.cos(angle)
    return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
                     [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])


c = (np.arange(SIZE) + 0.5) / SIZE * 2 * REACH - REACH
X, Y = np.meshgrid(c, -c)
R = np.hypot(X, Y)
disc = R < 1.0
Z = np.sqrt(np.clip(1 - R * R, 0, 1))
P = np.stack([X[disc], Y[disc], Z[disc]], 1)
mu = Z[disc]
halo = (R >= 0.94) & (R < REACH)
A = np.stack([X[halo] / R[halo], Y[halo] / R[halo], np.zeros(halo.sum())], 1)


def save(path, light):
    """Light (0 to 1) as a picture: the builder decodes it as a colour; dithered, so its faint edges don't step."""
    g = np.where(light <= 0.0031308, 12.92 * light, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - 0.055)
    v = np.clip(np.floor(255 * g + rng.random(g.shape)), 0, 255).astype(int)
    v[g < 0.02] = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    write_png(path, light.shape[1], light.shape[0], [(int(k), int(k), int(k), 255) for k in v.ravel()])


out = np.zeros((SIZE * ACROSS, SIZE * ACROSS))
for f in range(FRAMES):
    w = f % LOOP / LOOP * BEATS
    ball = P @ turn(f % LOOP / LOOP * 2 * np.pi).T
    warp = np.stack([fbm(ball * 1.7, w, BEATS, s, 2) for s in (1, 2, 3)], 1)
    q = ball * 2.1 + 0.75 * warp
    veins = 1 - np.abs(fbm(q, w, BEATS, 11, 4))
    fine = 1 - np.abs(fbm(q * 2.4 + 3.1, w * 2, BEATS * 2, 17, 3))
    hot = smooth(-0.15, 0.55, fbm(ball * 1.25 + 0.4 * warp, w, BEATS, 23, 2))
    b = 0.07 + 0.80 * smooth(0.80, 1.0, veins) ** 1.4 + 0.34 * smooth(0.82, 1.0, fine) ** 1.5 * (0.35 + 0.65 * hot) + 0.36 * hot ** 1.6
    b = b * (0.55 + 0.45 * mu) + 0.40 * (1 - mu) ** 2.6           # (darker toward its limb, then the limb's own light)
    img = np.zeros((SIZE, SIZE))
    img[disc] = b
    # the corona: tongues of it, licking out
    tongue = fbm(A * 2.6 + 9.0, w * 2, BEATS * 2, 31, 3)
    reach = 0.045 + 0.075 * smooth(-0.35, 0.6, tongue)
    cor = 0.42 * np.exp(-np.maximum(0, R[halo] - 0.985) / reach) * smooth(REACH, REACH - 0.16, R[halo]) * smooth(0.94, 1.0, R[halo])
    img[halo] = np.maximum(img[halo] * smooth(1.004, 0.975, R[halo]), cor)
    y, x = f // ACROSS * SIZE, f % ACROSS * SIZE
    out[y:y + SIZE, x:x + SIZE] = img
out = np.clip(out, 0, None)
out = out / np.percentile(out[out > 0.02], 99.7)
light = np.clip(out, 0, 1) ** 1.6
save(Path(OUT), light)
print(f"PLASMA {OUT}: {FRAMES} frames of {SIZE} ({LOOP} to a loop), mean light in the ball {light[:SIZE, :SIZE][disc].mean():.3f}, "
      f"bright (over 0.8) {(light > 0.8).mean():.3f}")

# ---- the wisps: two puffs, WISPS frames each, from a hot knot to shreds
WISPS, SMALL = 32, SIZE // 2
c = (np.arange(SMALL) + 0.5) / SMALL * 2 - 1
X, Y = np.meshgrid(c, -c)
R = np.hypot(X, Y)
Q = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
out = np.zeros((SMALL * ACROSS, SMALL * ACROSS))
for f in range(2 * WISPS):
    t, seed = f % WISPS / (WISPS - 1), 100 * (f // WISPS + 1)
    grow = 0.40 + 0.52 * t ** 0.6
    w = 0.4 + 1.5 * t
    p = Q / grow
    warp = np.stack([fbm(p * 1.3, w, 64, seed + s, 2) for s in (1, 2, 3)], 1)
    q = p * 1.5 + 0.85 * warp
    veins = 1 - np.abs(fbm(q, w, 64, seed + 11, 4))
    soft = 0.5 + 0.5 * fbm(p * 1.1 + 5, w, 64, seed + 23, 3)
    ragged = np.hypot(X, Y).ravel() / grow + 0.42 * fbm(p * 1.4 + 9 + 0.4 * warp, w, 64, seed + 31, 3)
    body = smooth(1.0, 0.2 + 0.25 * t, ragged)
    b = body * (0.30 * soft * (1 - t) ** 1.2 + 0.85 * smooth(0.70 + 0.16 * t, 1.0, veins) ** 1.4 * (0.35 + 0.65 * soft))
    b = b + 0.8 * np.exp(-(R.ravel() / 0.22) ** 2) * (1 - t) ** 3
    y, x = f // ACROSS * SMALL, f % ACROSS * SMALL
    out[y:y + SMALL, x:x + SMALL] = b.reshape(SMALL, SMALL) * smooth(0.98, 0.80, R)
out = np.clip(out, 0, None)
out = out / np.percentile(out[out > 0.02], 99.5)
light = np.clip(out, 0, 1) ** 1.2
save(Path(OUT).with_name("LaserWisps.png"), light)
print(f"WISPS: 2 of {WISPS} frames of {SMALL}, mean light in one's first, middle and last frame "
      + ", ".join(f"{light[k // ACROSS * SMALL:(k // ACROSS + 1) * SMALL, k % ACROSS * SMALL:(k % ACROSS + 1) * SMALL].mean():.3f}" for k in (0, 15, 31)))

fx = (np.arange(FLOW) + 0.5) / FLOW * 2 * REACH - REACH
FX, FY = np.meshgrid(fx, -fx)
FR = np.hypot(FX, FY)
FZ = np.sqrt(np.clip(1 - FR * FR, 0, 1))
axis = np.array([np.sin(TILT), np.cos(TILT), 0.0])
move = -np.cross(axis, np.stack([FX, FY, FZ], 2)) * smooth(1.0, 0.96, FR)[:, :, None]   # (a spot's, in the ball's radius a radian)
rg = np.clip(np.round(127.5 + 127.5 * move[:, :, :2]), 0, 255).astype(int)
tile = np.tile(rg, (ACROSS, ACROSS, 1))
write_png(Path(OUT.replace(".png", "Flow.png")), FLOW * ACROSS, FLOW * ACROSS, [(int(r), int(g), 0, 255) for r, g in tile.reshape(-1, 2)])
print(f"  its flow: {DRIFT:.4f} of a frame's width at most")
