"""The Tesla Coil Turret's lightning, without a script: particle effects the game plays (tools/tesla/fx.py writes them).

- Each strike, the weapon's muzzle effect (at the shot's own origin, facing along it: -Z) draws BOLTS bolts at once, each from
  its own spot on the orb's face along the shot, its whole reach: streaks end to end, jagged themselves, between joints strewn
  round the shot's line, so they bend in depth as well (v2, the user: "look a little bit 2D", "not enough of the bolt
  projectiles coming out at once", "coming inside of the orb model"). They flick through their atlases' frames and flash in
  turn (STRIKE s); VARIANTS of it, one picked at random. thick and layered (bolt_atlas), each with a
  thinner strand twisting round it in 3D out to STRAND m (the user: "very small and 2D still"). Round the orb streamers, arcs, a corona, a light: none rising
  in front of the turret view's crosshair (the make script's VIEW).
  The bolts are drawn in the coil's own space (local), so they go with it on a moving ship and turn with
  its aim (the user: "while they are in motion on a ship the bolts can be detached from the tesla coil"); their pieces'
  offsets land where the world's did (the game adds a local one twice: fx writes half, and 2 x kept(p / 2) is kept(p)), and
  they keep their whole lengths (shell 0: a local streak's speed is otherwise a random part of it).
- Where it strikes, the round's impact (at its own size, facing back along the shot) takes the rest of the bolts away: a strip
  of negative light as wide as they stray (what's summed for a pixel is cut off at 0: it only takes away from other particles'
  light). So they end there, seen from anywhere (seen in game). Nothing of them shows for START s, so the impact, a
  tick late at most, is there first; they're all born at once, as they must be.
  And there bolts fan in, a ball of energy bursts, arcs leap and crawl in waves, sparks and embers fly, arcs linger.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import fx  # noqa: E402

STRIKE = 0.45            # s: a bolt's life
START, FULL = 0.028, 0.042   # s: nothing of it till the first, all of it at the second
STAY = 0.01              # m/s: what stays put (a streak needs a speed: its length is radius x speed x streak)
REACH = 254.0            # m: how far ahead of the muzzle the bolts run
VARIANTS = "ABC"
BOLTS = 5                # at once; the first two run all the way, the others join them at MERGE
MERGE = 48
JOINTS = (0.6, 1.35, 2.35, 3.7, 5.5, 8.0, 11.5, 16, 22.5, 32, 48, 74, 104, REACH)   # m ahead
STRAY = 0.55             # m: how far off the shot's line the bolts run (about), from 5 m on
STRAND = 32              # m: how far out each bolt's thinner strand runs beside it
SPREAD = 230             # degrees: how far round that line they're spread, about straight down
LOW = 0.10               # m: the highest over that line they come within 8 m (the turret view's is VIEW over it)
STRIP = 1.35             # m: half the width of what's taken away beyond the hit (as far as any bolt strays, and over; 1.1
# until the bolts' glows widened)
# as its victim sees it (the user: struck, it "looks like it is 2D and missing half of its effect from the players
# perspective"): what of the bolts passes the eye drew as huge flat ribbons, and the strip taking away the bolts beyond the hit,
# starting at the victim, covered the lower half of their screen. Now what of the bolts from NEAR_FROM m on, the arcs where it
# strikes and that strip go within so many m of the camera (the shader's CameraSoftRadius: faded in over the metre after)
NEAR_FROM = 3.0          # m ahead: from here on the bolts fade near the camera (nearer, the turret view's own bolts stay)
NEAR_BOLTS, NEAR_ARCS, NEAR_STRIP = 1.2, 0.5, 1.5
# a bolt's stretches, by their length: (up to so many m, the atlas, half its width m, its weight in the game's layer)
# (the weights 1.5 and 2.4 for the last two before: a step in brightness where they meet, seen from the side)
STRETCHES = ((1.3, "zag_short", 0.13, 1.0), (4.0, "zag_near", 0.21, 1.1), (18, "zag_mid", 0.40, 1.6), (999, "zag_far", 0.70, 2.0))


def zag_path(rng, metres, kink, sway=0.37, fine=0.05):
    """A jagged path down a frame, a stretch that many metres long with a kink every so many: (u, v) points from its top middle
    to its bottom middle, swaying from side to side between, with finer kinks."""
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


def twig(rng, path, reach, lean=0.30):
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


def born(v):
    """What dies out far off begins faintly: the game's textures wrap round, and its first row shows at its far end."""
    return min(1.0, v / 0.012)


def joint(v):
    """A stretch's glow, less at its ends (where the next one's, at another angle, would leave a seam)."""
    t = min(1.0, v / 0.07, (1 - v) / 0.07)
    return 0.2 + 0.8 * t * t * (3 - 2 * t)


def zag_atlas(metres, kink, frames, height, core, glow, twigs, seed, width=64, sway=0.37, ends=lambda v: 1.0):
    """Jagged stretches of lightning side by side: each from its top middle to its bottom middle, with a few forks."""
    def picture():
        rng = random.Random(seed)
        paths = []
        for _ in range(frames):
            main = zag_path(rng, metres, kink, sway)
            forks = twigs + rng.choice((0, 1)) if twigs else 0
            paths.append([(main, 1.0)] + [(twig(rng, main, 1.4 / metres), 0.5) for _ in range(forks)])
        return fx.drawn(width, height, frames, paths, core, glow, 0.13, ends, joint)
    return picture


def kept_in(path, room, about=None):
    """A path drawn in toward about (else its first point) till it's within room of its frame's middle."""
    a = path[0][0] if about is None else about
    s = 1.0
    for u, v in path:
        if abs(u - 0.5) > room and abs(u - a) > 1e-9:
            s = min(s, max(0.0, (0.5 + math.copysign(room, u - 0.5) - a) / (u - a)))
    return [(a + (u - a) * s, v) for u, v in path]


def swelling(rng, vary):
    """A channel's width along it (times): swelling and thinning, 1 at both ends (where the next piece takes over)."""
    a, b = rng.uniform(0.55, 0.75), rng.uniform(0.25, 0.45)
    f1, f2, p1, p2 = rng.uniform(1.5, 3.5), rng.uniform(5.0, 9.0), rng.uniform(0, math.tau), rng.uniform(0, math.tau)
    return lambda v: 1.0 + vary * math.sin(math.pi * v) ** 0.5 * (a * math.sin(math.tau * f1 * v + p1) + b * math.sin(math.tau * f2 * v + p2))


def twin_path(rng, main, metres, kink, sway, fine, room):
    """A channel beside a path: splitting off it at its top, wandering round it, crossing it now and then, and joining it
    again at its bottom."""
    other = zag_path(rng, metres, kink * 0.8, sway, fine)
    out, j = [], 0
    for u, v in main:
        while j < len(other) - 2 and other[j + 1][1] < v:
            j += 1
        (ua, va), (ub, vb) = other[j], other[j + 1]
        o = ua + (ub - ua) * ((v - va) / (vb - va) if vb > va else 0.0)
        out.append((min(0.5 + room, max(0.5 - room, u + math.sin(math.pi * v) ** 0.7 * (o - 0.5))), v))
    return out


def bolt_atlas(metres, kink, frames, height, half, core, glow, seed, width=128, swing=0.1, fine=0.01, twigs=1, fork=1.4,
               twin=0.55, vary=0.22, bold=1.25, sheath=0.06, glow_at=0.16, ends=lambda v: 1.0):
    """Jagged stretches of lightning side by side, for streaks half m half-wide, each from its top middle to its bottom
    middle (the user: "a bit thicker looking", "more detailed and not completely flat"): a bold core (core m
    half-wide) swelling and thinning along it, in a glow (glow m), a soft sheath round it, a thinner channel splitting off
    it and joining it again (twin: its brightness), forks fork m long; swinging about swing m either side, with fine
    kinks of fine m. What would reach its frame's sides is drawn in."""
    per = 2 * half / width                                   # (m a texel)
    cw, gw = core / per, glow / per
    sway, fine = swing / (2 * half), fine / (2 * half)

    def room(w):   # (how far off the frame's middle a channel w times as wide as the core may run)
        return 0.5 - (2.2 * cw * w * (1 + 1.2 * vary) + 3) / width

    def picture():
        rng = random.Random(seed)
        paths = []
        for _ in range(frames):
            main = kept_in(zag_path(rng, metres, kink, sway, fine), room(1.0), 0.5)
            out = [(main, 1.0, swelling(rng, vary))]
            if twin:
                thin = swelling(rng, vary)
                out.append((twin_path(rng, main, metres, kink, sway, fine, room(0.5)), twin, lambda v, t=thin: 0.5 * t(v)))
            for _ in range(twigs + rng.choice((0, 1)) if twigs else 0):
                tw = [p for p in twig(rng, main, fork / metres) if p[1] < 0.998]   # (not along the frame's bottom)
                if len(tw) > 2:
                    out.append((kept_in(tw, room(0.6)), 0.5, lambda v: 0.6))
            paths.append(out)
        return fx.layered(width, height, frames, paths, cw, gw, glow_at, ends, joint, bold=bold, sheath=sheath)
    return picture


def streamer_atlas(seed, frames=8, width=128, height=768):
    """Streamers side by side: each wandering off from its top middle, kinked, forking, dying out toward its far end."""
    def picture():
        rng = random.Random(seed)
        paths = []
        for _ in range(frames):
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
            paths.append([(main, 1.0)] + [(twig(rng, main[:len(main) * 3 // 4], rng.uniform(0.10, 0.28), rng.uniform(0.22, 0.40)),
                                           rng.uniform(0.45, 0.65)) for _ in range(rng.choice((3, 4, 4, 5)))])
        return fx.drawn(width, height, frames, paths, 1.35, 6.5, 0.11, lambda v: born(v) * (1.0 - max(0.0, (v - 0.5) / 0.5) ** 1.4))
    return picture


def even(profile, w=64, h=16):
    """The same from end to end: (w, h, rows of 0..1); profile(s), s from 0 in its middle to 1 at its edge."""
    return lambda: (w, h, [[profile(abs(2 * (x + 0.5) / w - 1)) for x in range(w)]] * h)


def flat(s):
    t = min(1.0, max(0.0, (s - 0.90) / 0.10))
    return 1 - t * t * (3 - 2 * t)


# the bolts (bolt_atlas): cores and glows thicker (the user: "a bit thicker") and 23 ("in first person look kind
# of thin"); (the user: "especially look very small and 2D still", "more detailed and not completely flat") about
# twice as thick again: flat-topped cores swelling and thinning, a sheath, a thinner twin channel, more forks; the streaks
# wider, so they swing as far. Half widths (m): core 1.8/3/5.4/11 cm, glow 2.7 times that, short/near/mid/far. The streamers,
# threads and forks keep theirs. Every stretch is drawn at least SHARP wide on screen
SHARP = 0.04 # (EnhanceVisibility: about 150 x this pixels at the least, 0.025 before; the strip is far wider)
fx.ATLASES.update({
    "zag_short": ("CoilZagShort", bolt_atlas(1.1, 0.13, 8, 512, 0.13, 0.018, 0.048, 10, width=96, swing=0.06, fine=0.010, twigs=0, twin=0.4), 8, 1),
    "zag_near": ("CoilZagNear", bolt_atlas(3.0, 0.26, 8, 768, 0.21, 0.030, 0.082, 11, swing=0.115, fine=0.016, twigs=2), 8, 1),
    "zag_mid": ("CoilZagMid", bolt_atlas(10, 0.48, 6, 1536, 0.40, 0.054, 0.15, 12, swing=0.20, fine=0.028, twigs=3), 6, 1),
    "zag_far": ("CoilZagFar", bolt_atlas(60, 1.10, 4, 2048, 0.70, 0.11, 0.28, 13, width=96, swing=0.36, fine=0.05, twigs=7), 4, 1),
    "thread": ("CoilThread", zag_atlas(0.9, 0.11, 8, 384, 1.8, 7.0, 0, 14, width=96, sway=0.30, ends=lambda v: born(v) * (1 - v) ** 0.8), 8, 1),
    "streamer": ("CoilStreamer", streamer_atlas(17), 8, 1),
    "flat": ("CoilFlat", even(flat), 1, 1),
})


# ---------------------------------------------------------------- the bolts' shapes
def spot(barrel, orb, tilt, way):
    """A place on the orb's skin (the muzzle at the origin, the shot along -Z): tilted off the shot's way, to that side."""
    return (orb * math.sin(tilt) * math.cos(way), orb * math.sin(tilt) * math.sin(way), barrel - orb * math.cos(tilt))


def bolt_joints(rng, barrel, orb, home):
    """A bolt's joints: on the orb's face, then strewn round the shot's line, on its side of it (as the game keeps them)."""
    out = [fx.kept(spot(barrel, orb, rng.uniform(0.35, 0.85), home + rng.uniform(-0.2, 0.2)))]
    for z in JOINTS:
        off = min(STRAY, 0.10 + 0.085 * z) * rng.uniform(0.45, 1.25)
        way = home + rng.uniform(-1.0, 1.0) * min(1.0, 0.35 + z / 4)
        x, y = off * math.cos(way), off * math.sin(way)
        p = (x, min(y, LOW) if z <= 8 else y, -z)
        out.append(fx.kept(p) if z < REACH else p)
    return out


def coil_effects(colour, core, barrel: float, orb: float) -> dict:
    """The coil's: CoilBoltA, B, C (its muzzle effects: the muzzle that far ahead of the orb's middle, the orb that big) and
    CoilImpact."""
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    middle = (0, 0, barrel)
    stay = fx.half(STAY)

    def struck(rgb, life, begin=START, full=FULL):
        return [(0, (*rgb, 0)), (begin / life, (*rgb, 0)), (full / life, (*rgb, 1)), (1, (*rgb, 0))]

    def fading(a, b, t=0.5):
        return [(0, (*a, 0)), (0.06, (*a, 1)), (t, (*a, 1)), (1, (*b, 0))]

    def streak(length, radius):   # (one that stays put, that long)
        return dict(speed=STAY, streak=length / (radius * fx.SIZE * stay), radius=[(0, radius), (1, radius)])

    def line(length, radius):   # (all of it: shell 0)
        return dict(streak(length, radius), burst=1, life=STRIKE, steady=True, soft=0, shell=0, oit=3)

    def arc(length, radius, **k):   # (one leaping off: shell 0, so all of it)
        return dict(streak(length, radius), **dict(dict(texture="streamer", shell=0, fps=30, steady=True, soft=0.05), **k))

    def fading_near(p):   # (how near the camera a bolt's piece starting at p may come)
        return NEAR_BOLTS if -p[2] >= NEAR_FROM else 0

    def between(p, q, scale=1.0, **k):
        """A streak from one place to another (scale: that many times as wide), in the coil's space."""
        d = [b - a for a, b in zip(p, q)]
        length = math.sqrt(sum(c * c for c in d))
        atlas, half, weight = next(s[1:] for s in STRETCHES if length <= s[0])
        return dict(dict(line(length, half * scale), texture=atlas, local=True, offset=p, dir=tuple(c / length for c in d), oit=weight), **k)

    def bolts(seed):
        rng = random.Random(seed)
        out, shapes = {}, []
        homes = [math.radians(-90 + SPREAD * ((i + 0.5) / BOLTS - 0.5)) + rng.uniform(-0.2, 0.2) for i in range(BOLTS)]
        rng.shuffle(homes)
        # (how they come and go: from, full at, gone at; their light over that; each its colour, its frames a second)
        ways = [(START, FULL, STRIKE, (17, 7, 14, 3), pale, 22), (START, FULL, 0.34, (12, 5, 11, 3), pale, 26),
                (START, FULL + 0.02, 0.26, (10, 9, 5, 2), colour, 24), (0.09, 0.11, STRIKE, (11, 11, 6, 2), colour, 28),
                (0.16, 0.18, STRIKE, (10, 12, 7, 2), pale, 24)]
        for i, (begin, full, life, (e0, e1, e2, e3), rgb, fps) in enumerate(ways):
            joints = bolt_joints(rng, barrel, orb, homes[i])
            if i >= 2:   # (joining one of the two that run on)
                m = JOINTS.index(MERGE) + 1
                joints = joints[:m] + [shapes[i % 2][m]]
            shapes.append(joints)
            for j, (p, q) in enumerate(zip(joints, joints[1:])):
                out[f"Bolt{i}_{j}"] = between(p, q, life=life, fps=fps, color=struck(rgb, life, begin, full),
                                              emissivity=[(0, e0), (0.38, e1), (0.55, e2), (1, e3)],
                                              sharpen=True, thickness=[(0, SHARP), (1, SHARP)], camsoft=fading_near(p))
            # (a thinner strand beside it, parting from it at its root and joining it again STRAND m out: in 3D, so the two
            # cross and part as they're seen from anywhere, the user: "not completely flat")
            k = min(len(joints) - 1, 1 + sum(1 for z in JOINTS if z < STRAND))
            strand = [joints[0]]
            for p in joints[1:k]:
                z = -p[2]
                off = min(0.4, 0.06 + 0.03 * z) * rng.uniform(0.5, 1.0)
                a = rng.uniform(0, math.tau)
                y = p[1] + off * math.sin(a)
                strand.append(fx.kept((p[0] + off * math.cos(a), min(y, LOW) if z <= 8 else y, p[2])))
            strand.append(joints[k])
            for j, (p, q) in enumerate(zip(strand, strand[1:])):
                out[f"Strand{i}_{j}"] = between(p, q, scale=0.6, life=life, fps=fps + 6, color=struck(rgb, life, begin, full),
                                                emissivity=[(0, 0.6 * e0), (0.38, 0.6 * e1), (0.55, 0.6 * e2), (1, 0.6 * e3)],
                                                sharpen=True, thickness=[(0, 0.6 * SHARP), (1, 0.6 * SHARP)], camsoft=fading_near(p))
            # (its root: a spot of fire on the orb, two threads to it from beside it)
            root = joints[0]
            out[f"Root{i}"] = dict(texture="soft", burst=1, life=life, steady=True, soft=0.05, local=True, oit=1,
                                   offset=fx.kept((root[0] * 1.05, root[1] * 1.05, root[2] - 0.012)),
                                   radius=[(0, 0.075), (1, 0.05)], color=struck(core, life, begin, full), emissivity=[(0, 20), (1, 6)])
            tilt = math.acos(max(-1.0, min(1.0, (barrel - root[2]) / orb)))
            way = math.atan2(root[1], root[0])
            for side in (-1, 1):
                p = fx.kept(spot(barrel, orb, tilt + rng.uniform(-0.15, 0.45), way + side * rng.uniform(0.5, 1.0)))
                out[f"Thread{i}_{'ab'[side > 0]}"] = between(p, joints[1], life=life * 0.8, fps=30, color=struck(rgb, life * 0.8, begin, full),
                                                             emissivity=[(0, 11), (1, 4)], texture="thread", oit=1)
        for n in range(10): # (forks off the bolts, into the air; 8 within 11.5 m before)
            shape = shapes[n % BOLTS]
            j = rng.randrange(2, 9)
            d = [b - a for a, b in zip(shape[j - 1], shape[j + 1])]
            s = math.sqrt(sum(c * c for c in d))
            side = rng.uniform(math.pi, math.tau)   # (down, or level)
            d = [c / s + t for c, t in zip(d, (0.65 * math.cos(side), 0.65 * math.sin(side), 0))]
            s = math.sqrt(sum(c * c for c in d))
            length = rng.uniform(0.5, 1.0) * (1 + 0.04 * JOINTS[j - 1]) # (0.9 to 2 m and more before: into nearby grids)
            life = rng.uniform(0.18, 0.34)
            out[f"Fork{n}"] = dict(arc(length, 0.13 * length, burst=1, life=life, cone=22, local=True, oit=1.2, color=struck(pale, life),
                                       emissivity=[(0, 11), (1, 4)]), offset=shape[j], dir=tuple(c / s for c in d), camsoft=fading_near(shape[j]))
        return out

    def near(**k):   # (on the orb, with the aim)
        return dict(dict(local=True, steady=True, soft=0.05, offset=middle), **k)
    skin = (orb - 0.005,) * 3
    lit = dict(color=fading(pale, colour), emissivity=[(0, 11), (1, 4)], size=skin)
    glow = {
        # (streamers off the orb: its face's lower half, its sides and back, below)
        "StreamersFace": near(**arc(1.3, 0.17, burst=4, life=0.26, life_var=0.10, cone=64, **lit), dir=(0, -0.46, -0.888)),
        "StreamersBack": near(**arc(0.9, 0.12, burst=6, life=0.28, life_var=0.10, inner=50, cone=120, **lit), back=True),
        "StreamersDown": near(**arc(0.8, 0.10, burst=5, life=0.28, life_var=0.10, cone=120, **lit), down=True),
        "StreamersLater": near(**arc(0.9, 0.12, burst=5, life=0.20, life_var=0.06, inner=40, cone=150, start=0.20, **lit), back=True),
        # (the corona on its face, crackle over the rest of it, energy licking over it, its glow)
        "Corona": near(**arc(0.30, 0.055, burst=12, life=0.26, life_var=0.10, cone=110, **lit), dir=(0, -0.40, -0.9165)),
        "Crackle": near(**arc(0.42, 0.07, burst=12, life=0.30, life_var=0.12, cone=200, **lit), back=True),
        "OrbSkin": near(texture="soft", burst=22, life=STRIKE, life_var=0.05, shell=0, cone=360, size=(orb + 0.02,) * 3, radius=[(0, 0.17), (1, 0.13)],
                        color=fading(pale, colour, 0.3), emissivity=[(0, 2.6), (1, 0.7)]),
        "OrbEnergy": near(texture="energy", spin=True, fps=40, burst=14, life=0.30, life_var=0.10, shell=0, cone=360, size=(orb + 0.02,) * 3,
                          radius=[(0, 0.11), (1, 0.17)], color=fading(pale, colour), emissivity=[(0, 10), (1, 5)]),
        "FaceGlow": dict(texture="soft", local=True, steady=True, burst=1, life=0.36, soft=0.1, offset=(0, 0, barrel - orb - 0.10),
                         radius=[(0, 0.44), (1, 0.32)], color=fading(pale, colour, 0.2), emissivity=[(0, 6), (1, 2)]),
        "OrbGlow": near(texture="soft", burst=1, life=STRIKE, radius=[(0, 1.5), (1, 1.2)], color=fading(colour, colour), emissivity=[(0, 4), (1, 1.6)]),
    }

    def wave(start, burst, length, radius, life, **k):   # (arcs off what's struck, one wave after another)
        return arc(length, radius, **dict(dict(burst=burst, life=life, life_var=life * 0.35, up=True, oit=2, start=start,
                                               color=fading(pale, colour), emissivity=[(0, 14), (1, 5)], camsoft=NEAR_ARCS), **k))
    impact = {
        # (the rest of the bolts taken away, whatever their shape, under a strip; white, so what it half takes stays its colour)
        "Beyond": dict(line(REACH, STRIP), texture="flat", down=True, inherit=0, life=STRIKE + 0.05, camsoft=NEAR_STRIP,
                       color=[(0, (1, 1, 1, 1)), (0.94, (1, 1, 1, 1)), (1, (1, 1, 1, 0))], emissivity=[(0, -70), (1, -70)]),
        "Flash": dict(texture="soft", steady=True, burst=1, life=0.16, soft=0.1, oit=8, offset=(0, 0.30, 0), radius=[(0, 1.5), (1, 1.0)],
                      color=fading(core, colour, 0.3), emissivity=[(0, 10), (1, 3)]),
        "Core": dict(texture="soft", steady=True, burst=1, life=0.24, soft=0.05, oit=6, offset=(0, 0.14, 0), radius=[(0, 0.50), (1, 0.22)],
                     color=fading(core, pale, 0.4), emissivity=[(0, 30), (1, 8)]),
        # (a ball of energy bursting)
        "Plasma": dict(texture="energy", steady=True, spin=True, fps=40, burst=10, life=0.30, life_var=0.08, soft=0.1, oit=2, offset=(0, 0.35, 0),
                       size=(0.45, 0.45, 0.45), shell=0.6, cone=360, speed=1.6, speed_var=0.8, radius=[(0, 0.26), (1, 0.60)],
                       color=fading(pale, colour), emissivity=[(0, 8), (1, 3)]),
        "Shell": dict(texture="soft", up=True, steady=True, burst=34, life=0.24, life_var=0.05, soft=0.1, oit=2, size=(0.2, 0.2, 0.2), shell=0, cone=200,
                      speed=9, speed_var=2.5, radius=[(0, 0.10), (1, 0.26)], color=fading(pale, colour, 0.2), emissivity=[(0, 4), (1, 0.8)]),
        "Ring": dict(texture="ring", steady=True, disc=True, up=True, spin=True, burst=1, life=0.30, soft=0.05, oit=2, offset=(0, 0.12, 0),
                     radius=[(0, 0.3), (1, 3.0)], color=fading(pale, colour, 0.3), emissivity=[(0, 5), (1, 1)]),
        # (bolts fanning in; arcs leaping off it, crawling out over it, lingering on it)
        "FanIn": wave(0.0, 7, 3.6, 0.42, 0.30, cone=58),
        "Leap1": wave(0.0, 10, 2.6, 0.34, 0.22, cone=160),
        "Leap2": wave(0.11, 8, 2.2, 0.29, 0.18, cone=160),
        "Leap3": wave(0.22, 7, 1.8, 0.24, 0.16, cone=160),
        "Crawl1": wave(0.0, 9, 3.4, 0.42, 0.26, inner=146, cone=40, offset=(0, 0.06, 0)),
        "Crawl2": wave(0.14, 8, 2.8, 0.35, 0.22, inner=146, cone=40, offset=(0, 0.06, 0)),
        **{f"Linger{n}": wave(start, 4, 0.9, 0.14, 0.10, cone=175, size=(0.5, 0.12, 0.5), shell=0.9, emissivity=[(0, 10), (1, 5)])
           for n, start in enumerate((0.36, 0.50, 0.66, 0.86, 1.08))},
        "Glow": dict(texture="soft", steady=True, burst=1, life=STRIKE, soft=0.4, oit=3, offset=(0, 0.7, 0), radius=[(0, 2.6), (1, 3.0)],
                     color=fading(colour, colour, 0.3), emissivity=[(0, 2.2), (1, 0.9)]),
        "HotSpot": dict(texture="soft", steady=True, burst=1, life=1.25, soft=0.5, oit=2, offset=(0, 0.08, 0), radius=[(0, 0.42), (1, 0.24)],
                        color=[(0, (*core, 1)), (0.25, (1.0, 0.62, 0.25, 1)), (0.6, (0.9, 0.22, 0.04, 0.8)), (1, (0.4, 0.04, 0.0, 0))],
                        emissivity=[(0, 5), (1, 2)]),
        "Sparks": dict(texture="weld_spark", up=True, camsoft=NEAR_ARCS, burst=70, life=0.55, life_var=0.35, cone=170, speed=9.0, speed_var=6.0, streak=9,
                       size=(0.08, 0.08, 0.08), shell=0, radius=[(0, 0.004), (1, 0.003)], thickness=[(0, 0.25), (1, 0.25)],
                       color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3500), (0.7, 3000), (1, 700)],
                       soft=0, oit=1),
        "Embers": dict(texture="soft", up=True, steady=True, burst=26, life=0.9, life_var=0.3, cone=175, speed=2.4, speed_var=1.6,
                       size=(0.3, 0.1, 0.3), shell=0.8, radius=[(0, 0.035), (1, 0.012)], color=fading(core, colour, 0.5),
                       emissivity=[(0, 12), (1, 4)], soft=0.02, oit=2),
    }
    light = dict(range=18.0, intensity=180.0, color=colour, life=0.30)
    out = {f"CoilBolt{v}": dict(once=STRIKE + 0.05, far=fx.FAR, light=dict(light), emitters={**bolts(101 + n), **glow})
           for n, v in enumerate(VARIANTS)}
    out["CoilImpact"] = dict(once=1.3, far=fx.FAR, light=dict(range=18.0, intensity=260.0, color=colour, life=0.32), emitters=impact)
    return out
