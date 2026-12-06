"""The Lorentz Cannon's bolts, without a script: straight bolts of lightning, cut exactly where they strike.

- Each shot, the weapon's muzzle effect (at the shot's origin, facing along it: -Z; the cannon's four barrels fire in turn)
  draws a straight bolt its whole reach: a white-hot line, a pale body, a blue glow (LAYERS), flashing, dimming, striking
  again and gone within STRIKE s, shown from START s. All of it in the world, along the line it was fired on. Past its
  first NEAR m it stays where it was fired, so its cut where it strikes holds however the ship moves; over the first NEAR m
  GRADES pieces (their textures add up to the bolt's) go with the gun less and less (EmitterMotionInheritance: the game
  moves a piece by that much of the gun's every move, not its turns), from all of it at the barrel's oculus (the root) to
  none: on a turning or sliding ship the bolt bends there, still whole. At the barrel: arcs crackling off its mouth onto the
  bolt, a flash, a ring of plasma, sparks, a light. VARIANTS of it (the arcs).
  before the first NEAR m turned with the barrel (local) and the rest stayed put, so on a moving ship the bolt came
  apart (the user: "the beams from the lorentz cannon split in half while the ship is moving"); and a local streak of no
  size comes out a random part of its length (u^(1/3): shell 1), so the near stretch often stopped short of the rest. Then
  for a day all of it went with the gun, and turning the ship to aim slid it off its cut (the user: "the lorentz cannon
  beams don't stop at the target they hit the effect plays through blocks still").
- Where it strikes, its impact (facing back along the shot, at its own size) draws the bolt's exact twin on from there,
  negative: the same textures, rows a metre, size and curves, no Offset (kept in 8 bits, it would lie aside). The two
  cancel, so the bolt ends there seen from anywhere and nothing else is darkened. The game finds the hit in the frame the
  shot is fired, so both are born together. And it bursts as the coil's strike does, smaller: a flash, a ball of energy,
  a ring, arcs leaping and crawling, sparks, embers, a hot spot.
- Our textures are decoded as sRGB: they're written so the light adds up after it.
before the bolt was jagged lightning taken away by a wide strip of negative light, which took the light of smoke,
dust and fire under it too (the user: "this ray behind their shots that blocks out dust and other fire effects").
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "coil"))
import fx  # noqa: E402
import coilfx  # noqa: E402  (its thread and streamer atlases: it adds them to fx's)

STRIKE = 0.22                # s: a bolt's life
START, FULL = 0.028, 0.040   # s: nothing of it till the first, all of it at the second
STAY = 0.01                  # m/s: what stays put (a streak needs a speed)
REACH = 804.0 # m (800 m range, the user; 404 before): how far ahead of the muzzle the bolt runs (the round's reach)
ROWS = 2048                  # the bolt's textures' rows over REACH (the first stretch's and the twins' the same a metre)
ROW = REACH / ROWS           # m
NEAR_ROWS = 128
NEAR = NEAR_ROWS * ROW       # m: the first stretch, bending with the gun; past it the bolt stays put
GRADES = 6                   # pieces over the first stretch, each going with the gun less (from 1 to 1 / GRADES; the rest 0)
BACK = 0.091                 # m: the root starts this far back of the shot's origin: at the barrel's oculus's pupil (the forge's
# layout "pupil": make_lorentz_cannon.py checks; 0.11 before, before the oculi)
ROOT = BACK + 1.5 * ROW      # m: and runs this long (the first stretch comes in over its second row)
VARIANTS = "ABCD"
MOUTH = (0.08, 0.035)        # m: a barrel's mouth: its rim's radius, how far behind the shot's origin
CRACKLE = 0.10               # m: half the width of the arcs off it
# what of the bolt and of the arcs where it strikes goes within so many m of the camera (as the Tesla Coil's: coilfx.NEAR_*)
NEAR_BOLTS, NEAR_ARCS = 1.2, 0.5
LAYERS = {   # (half its width m, its colour, its light at the peak, OIT weight, its life: of STRIKE)
    "line": (0.05, "core", 22, 3, 0.8),
    "body": (0.13, "pale", 8, 1, 0.9),
    "glow": (0.42, "colour", 2.2, 2, 1.0),
}
FLICKER = ((0, 1.0), (0.38, 0.45), (0.55, 0.85), (1, 0.15))   # (its light over its life: struck, dimming, struck again)
W = 64                       # texels across


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


PROFILES = {   # (light across each, s from 0 in its middle to 1 at its edge, where there's none)
    "line": lambda s: math.exp(-(s / 0.42) ** 4) * (1 - smooth(0.8, 1.0, s)),
    "body": lambda s: math.exp(-(s / 0.55) ** 2) * (1 - s ** 4),
    "glow": lambda s: math.exp(-(s / 0.40) ** 2) * (1 - s ** 4),
}


def lin(v):
    """The light the game makes of a texture's value (it decodes our PNGs as sRGB)."""
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def byte(x):
    """A PNG's value for that light."""
    x = max(0.0, x)
    return max(0, min(255, round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))))


def grade(j, s):
    """How much of the bolt at s m out the first stretch's piece j draws (GRADES of them, each round its knot, j NEAR /
    GRADES out, falling away to the next ones'; j = GRADES is the rest's: all of it past NEAR). They add up to 1."""
    step = NEAR / GRADES
    if j == GRADES:
        return min(1.0, max(0.0, (s - (GRADES - 1) * step) / step))
    return max(0.0, 1.0 - abs(s - j * step) / step)


def textures(t):
    """A layer's textures (rows of bytes): its twins' (all of it everywhere), the rest's (nothing over most of the first
    stretch, coming in over its last piece: blank first and last rows, as the game's textures wrap), the first stretch's
    pieces' (their shares, the last what the others leave of the twins', their first rows blank too) and the root's (all of
    it, going over the first stretch's second row as that comes in; its first row, in the barrel, blank)."""
    full = [byte(PROFILES[t](abs(2 * (x + 0.5) / W - 1))) for x in range(W)]
    light = [lin(b / 255) for b in full]
    rest = [[0] * W if y in (0, ROWS - 1) else [byte(a * grade(GRADES, (y + 0.5) * ROW)) for a in light] for y in range(ROWS)]
    pieces = {}
    for j in range(GRADES - 1):
        pieces[j] = [[0] * W] + [[byte(a * grade(j, (y + 0.5) * ROW)) for a in light] for y in range(1, NEAR_ROWS)]
    pieces[GRADES - 1] = [[0] * W] + [[byte(a - lin(r / 255) - sum(lin(pieces[j][y][x] / 255) for j in range(GRADES - 1)))
                                       for x, (a, r) in enumerate(zip(light, rest[y]))] for y in range(1, NEAR_ROWS)]
    n = 64
    root = [[0] * W] + [[byte(a * min(1.0, max(0.0, 1.5 - (-BACK + (y + 0.5) * ROOT / n) / ROW))) for a in light] for y in range(1, n)]
    return {"even": [full] * ROWS, "far": rest, "root": root, **{f"near{j}": pieces[j] for j in range(GRADES)}}


_MADE = {}


def picture(t, kind):
    def make():
        if t not in _MADE:
            _MADE[t] = textures(t)
        rows = _MADE[t][kind]
        return W, len(rows), [[b / 255 for b in row] for row in rows]
    return make


fx.ATLASES.update({f"lz_{t}_{kind}": (f"Lorentz{kind.title()}{t.title()}", picture(t, kind), 1, 1)
                   for t in LAYERS for kind in ("even", "far", "root") + tuple(f"near{j}" for j in range(GRADES))})


def lorentz_effects(colour, core) -> dict:
    """LorentzBoltA.. (the muzzle effects) and LorentzImpact."""
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    tint = {"core": core, "pale": pale, "colour": colour}
    stay = fx.half(STAY)

    def struck(rgb, life, begin=START, full=FULL):
        return [(0, (*rgb, 0)), (begin / life, (*rgb, 0)), (full / life, (*rgb, 1)), (1, (*rgb, 0))]

    def fading(a, b, t=0.5):
        return [(0, (*a, 0)), (0.06, (*a, 1)), (t, (*a, 1)), (1, (*b, 0))]

    def streak(length, radius):
        return dict(speed=STAY, streak=length / (radius * fx.SIZE * stay), radius=[(0, radius), (1, radius)])

    def arc(length, radius, **k):
        return dict(streak(length, radius), **dict(dict(texture="streamer", shell=0, fps=30, steady=True, soft=0.05), **k))

    def bolt(t, kind, length, sign=1, **k):   # (a layer of the bolt along the shot, in the world; a twin: negative)
        radius, rgb, light, weight, share = LAYERS[t]
        life = round(STRIKE * share, 4)
        return dict(dict(streak(length, radius), texture=f"lz_{t}_{kind}", burst=1, life=life, steady=True, soft=0, shell=0, inherit=0,
                         oit=weight, camsoft=NEAR_BOLTS, color=struck(tint[rgb], life),
                         emissivity=[(at, sign * light * f) for at, f in FLICKER]), **k)
    the_bolt = {   # (past the first stretch staying put: its cut holds; over it going with the gun less and less; the root all)
        **{"Bolt" + t.title(): bolt(t, "far", REACH, inherit=0) for t in LAYERS},
        **{f"Near{j}{t.title()}": bolt(t, f"near{j}", NEAR, inherit=round(1 - j / GRADES, 4)) for t in LAYERS for j in range(GRADES)},
        **{"Root" + t.title(): bolt(t, "root", ROOT, inherit=1, offset=(0, 0, BACK)) for t in LAYERS},
    }

    def crackle(seed):   # (arcs crackling off the barrel's mouth onto the bolt a little ahead: round it, with the barrel)
        rng = random.Random(seed)
        out = {}
        a0 = rng.uniform(0, math.tau)
        for j in range(3):
            a = a0 + j * math.tau / 3 + rng.uniform(-0.4, 0.4)
            p = fx.kept((MOUTH[0] * math.cos(a), MOUTH[0] * math.sin(a), MOUTH[1]))
            d = (-p[0], -p[1], -rng.choice((0.35, 0.9)) - p[2])
            n = math.sqrt(sum(c * c for c in d))
            out[f"Crackle_{j}"] = dict(streak(n, CRACKLE), texture="thread", local=True, shell=0, burst=1, life=0.08, fps=40, steady=True, soft=0,
                                       inherit=0, oit=1, offset=p, dir=tuple(c / n for c in d), color=struck(pale, 0.08, 0.0, 0.01),
                                       emissivity=[(0, 16), (1, 5)])
        return out

    def near(**k):   # (round the muzzle, with it)
        return dict(dict(local=True, steady=True, soft=0.05), **k)
    muzzle = {
        "Flash": near(texture="soft", burst=1, life=0.08, radius=[(0, 0.42), (1, 0.2)], color=fading(core, pale, 0.3),
                      emissivity=[(0, 10), (1, 2)], offset=(0, 0, MOUTH[1])),
        "Glow": near(texture="soft", burst=1, life=0.14, radius=[(0, 1.0), (1, 0.7)], color=fading(colour, colour, 0.3),
                     emissivity=[(0, 2.8), (1, 0.8)], soft=0.2),
        "Ring": near(texture="ring", disc=True, spin=True, burst=1, life=0.15, radius=[(0, 0.12), (1, 0.75)], color=fading(pale, colour, 0.25),
                     emissivity=[(0, 5), (1, 0.6)], offset=(0, 0, -0.06)),
        "Plasma": near(texture="energy", spin=True, fps=40, burst=4, life=0.12, life_var=0.04, size=(0.1, 0.1, 0.05), shell=0.5, cone=25,
                       speed=6, speed_var=3, radius=[(0, 0.1), (1, 0.28)], color=fading(pale, colour), emissivity=[(0, 7), (1, 2)]),
        "Sparks": dict(texture="weld_spark", burst=10, life=0.22, life_var=0.12, cone=28, speed=16, speed_var=8, streak=9,
                       size=(0.06, 0.06, 0.03), shell=0, radius=[(0, 0.004), (1, 0.003)], thickness=[(0, 0.25), (1, 0.25)],
                       color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3000), (0.7, 2400), (1, 600)],
                       soft=0, oit=1, inherit=1),
    }

    def wave(start, burst, length, radius, life, **k):
        return arc(length, radius, **dict(dict(burst=burst, life=life, life_var=life * 0.35, up=True, oit=2, start=start,
                                               color=fading(pale, colour), emissivity=[(0, 14), (1, 5)], camsoft=NEAR_ARCS), **k))
    impact = {
        # (the bolt taken away beyond the hit: its exact twin, negative)
        **{"Beyond" + t.title(): bolt(t, "even", REACH, sign=-1, down=True) for t in LAYERS},
        "Flash": dict(texture="soft", steady=True, burst=1, life=0.12, soft=0.1, oit=6, offset=(0, 0.22, 0), radius=[(0, 1.0), (1, 0.7)],
                      color=fading(core, colour, 0.3), emissivity=[(0, 9), (1, 3)]),
        "Core": dict(texture="soft", steady=True, burst=1, life=0.18, soft=0.05, oit=5, offset=(0, 0.1, 0), radius=[(0, 0.36), (1, 0.16)],
                     color=fading(core, pale, 0.4), emissivity=[(0, 28), (1, 8)]),
        "Plasma": dict(texture="energy", steady=True, spin=True, fps=40, burst=6, life=0.24, life_var=0.06, soft=0.1, oit=2, offset=(0, 0.25, 0),
                       size=(0.3, 0.3, 0.3), shell=0.6, cone=360, speed=1.4, speed_var=0.7, radius=[(0, 0.18), (1, 0.45)],
                       color=fading(pale, colour), emissivity=[(0, 8), (1, 3)]),
        "Shell": dict(texture="soft", up=True, steady=True, burst=18, life=0.2, life_var=0.05, soft=0.1, oit=2, size=(0.15, 0.15, 0.15), shell=0, cone=200,
                      speed=7, speed_var=2, radius=[(0, 0.08), (1, 0.2)], color=fading(pale, colour, 0.2), emissivity=[(0, 4), (1, 0.8)]),
        "Ring": dict(texture="ring", steady=True, disc=True, up=True, spin=True, burst=1, life=0.24, soft=0.05, oit=2, offset=(0, 0.1, 0),
                     radius=[(0, 0.2), (1, 2.0)], color=fading(pale, colour, 0.3), emissivity=[(0, 5), (1, 1)]),
        "FanIn": wave(0.0, 5, 2.6, 0.32, 0.24, cone=58),
        "Leap1": wave(0.0, 7, 1.9, 0.26, 0.18, cone=160),
        "Leap2": wave(0.09, 5, 1.6, 0.22, 0.15, cone=160),
        "Crawl": wave(0.0, 6, 2.4, 0.3, 0.2, inner=146, cone=40, offset=(0, 0.05, 0)),
        **{f"Linger{n}": wave(start, 3, 0.7, 0.11, 0.09, cone=175, size=(0.4, 0.1, 0.4), shell=0.9, emissivity=[(0, 10), (1, 5)])
           for n, start in enumerate((0.28, 0.42, 0.6))},
        "Glow": dict(texture="soft", steady=True, burst=1, life=0.3, soft=0.4, oit=3, offset=(0, 0.5, 0), radius=[(0, 1.7), (1, 2.0)],
                     color=fading(colour, colour, 0.3), emissivity=[(0, 2.0), (1, 0.8)]),
        "HotSpot": dict(texture="soft", steady=True, burst=1, life=0.9, soft=0.5, oit=2, offset=(0, 0.06, 0), radius=[(0, 0.3), (1, 0.18)],
                        color=[(0, (*core, 1)), (0.25, (1.0, 0.62, 0.25, 1)), (0.6, (0.9, 0.22, 0.04, 0.8)), (1, (0.4, 0.04, 0.0, 0))],
                        emissivity=[(0, 5), (1, 2)]),
        "Sparks": dict(texture="weld_spark", up=True, camsoft=NEAR_ARCS, burst=36, life=0.45, life_var=0.3, cone=170, speed=8.0, speed_var=5.0, streak=9,
                       size=(0.06, 0.06, 0.06), shell=0, radius=[(0, 0.004), (1, 0.003)], thickness=[(0, 0.25), (1, 0.25)],
                       color=[(0, (*core, 1)), (0.6, (*colour, 1)), (1, (0, 0, 0, 0))], emissivity=[(0, 3500), (0.7, 3000), (1, 700)],
                       soft=0, oit=1),
        "Embers": dict(texture="soft", up=True, steady=True, burst=12, life=0.7, life_var=0.25, cone=175, speed=2.0, speed_var=1.4,
                       size=(0.2, 0.08, 0.2), shell=0.8, radius=[(0, 0.03), (1, 0.01)], color=fading(core, colour, 0.5),
                       emissivity=[(0, 12), (1, 4)], soft=0.02, oit=2),
    }
    out = {f"LorentzBolt{v}": dict(once=STRIKE + 0.05, far=fx.FAR, light=dict(range=10.0, intensity=110.0, color=colour, life=0.1),
                                   emitters={**the_bolt, **crackle(301 + n), **muzzle})
           for n, v in enumerate(VARIANTS)}
    out["LorentzImpact"] = dict(once=1.0, far=fx.FAR, light=dict(range=12.0, intensity=170.0, color=colour, life=0.2), emitters=impact)
    return out
