"""The Tesla Gun's lightning from v8, without a script: the gun's own muzzle effect draws it, straight out of the
orb along the barrel, in 3D; where a shot strikes, its impact takes the rest away.

Why not the round's tracer any more (v6-v7): a player's shot is aimed from the eye (in third person the camera's pivot by the
head) at what the crosshair is on, and the tracer runs from the orb to where the shot ends. So in third person it climbed from
the gun toward a point 4 m along the camera's line ("angled slightly upwards"), and with the camera's line meeting a railing
just behind the gun's tip, the game aimed the shot back at it: it slipped through the railing's gaps (the game's hits count
only a block's solid parts) and ran 4 m back through the player (the user's screenshots 5 and 7, "can shoot bolts behind the
player still"). Neither can be changed without a script (GunToolComponent.ConvergeFromHolderMuzzle).

Now:
- each shot (one of VARIANTS, at random: a set) BOLTS jagged bolts leave the orb's face and run REACH m along the barrel,
  strewn round its line, most PEAK m out, meeting again at the end (v9, the user: "make it so the lightning can
  meet up at the end of the bolt like the tesla coil does"), in 3D: streaks end to end between joints, each jagged itself
  and flicking through its atlas's frames; forks leap off them; a soft glow fills the space round them. They move with the
  player, nothing of them shows for START s, they're full at FULL and gone by LIFE: 15 shots a second, each its own shape,
  they flicker as lightning does;
- where the shot strikes (its impact facing back along it, at its own size), a strip of negative light STRIP either side of
  the shot's line, from there on, takes away what's beyond: negative light only takes from other particles' light (what's
  summed for a pixel is cut off at 0), never from what's behind them. And bolts fan in to the hit along the shot's own line
  (v9: the user, "the tesla gun hit markers show above where the beam is actually hitting something"). In third person
  the game aims the shot from the barrel to where the crosshair's line meets something (ConvergeFromHolderMuzzle), while
  the muzzle effect faces along the aim (GetProjectileVisualsTransform): the bolts run below the crosshair's line, the hit
  is on it. Neither can be moved without a script, so the hit draws its own end of the lightning.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "coil"))
import fx  # noqa: E402
import coilfx  # noqa: E402  (its jagged atlases' drawing; its own atlases are written only where used)

VARIANTS = "ABCDEF"      # each shot one of them, at random
BOLTS = 3                # at once
LIFE = 0.12              # s: a shot's bolts (shots 1/15 s apart: one shot's fade into the next's)
START, FULL = 0.017, 0.032   # s: nothing of them till the first (the impact, a tick late at most, is there first), all at the second
STAY = 0.01              # m/s: what stays put (a streak needs a speed: its length is radius x speed x streak)
ORB = (0.023, 0.021)     # m: the orb's middle behind the Barrel dummy, its radius
STRAY, PEAK = 0.15, 1.9  # m: the most a bolt strays from the barrel's line, and how far out (0.11 from 3 m on until v9)
STRIP = 0.6              # m: half the width of what's taken away beyond a hit
# a bolt's stretches, by their length: (up to so many m, the atlas, half its width m, its weight in the game's layer)
STRETCHES = ((0.30, "gzag_s", 0.05, 1.0), (99, "gzag_m", 0.075, 1.2))
INCOMING = (1.1, 0.07)   # m: the bolts fanning in to a hit: how far back along the shot they reach (about), half their width

fx.ATLASES.update({
    # (v9: cores 5 and 6.5 mm half-wide, 1.45 times v8's, bold and swelling, in glows 3 times that, a sheath; the longer
    # pieces with a thinner twin channel and forks; the incoming bolts brightest where they meet, fading back toward the gun)
    "gzag_s": ("TeslaZagShort", coilfx.bolt_atlas(0.22, 0.035, 8, 384, 0.05, 0.0051, 0.015, 41, width=96, swing=0.024,
                                                  fine=0.004, twigs=0, twin=0), 8, 1),
    "gzag_m": ("TeslaZagMid", coilfx.bolt_atlas(0.6, 0.07, 8, 512, 0.075, 0.0065, 0.020, 42, width=96, swing=0.044, fine=0.006,
                                                twigs=1, fork=0.12, twin=0.5), 8, 1),
    "gzag_in": ("TeslaZagIn", coilfx.bolt_atlas(1.0, 0.07, 8, 512, INCOMING[1], 0.0065, 0.020, 43, width=96, swing=0.04,
                                                fine=0.006, twigs=1, fork=0.15, twin=0.45,
                                                ends=lambda v: coilfx.born(v) * (1 - v) ** 1.2), 8, 1),
    "cut": ("TeslaCut", coilfx.even(coilfx.flat), 1, 1),
})


def kept_local(p) -> tuple:
    """Where a local emitter's Offset comes out: half of it is written and kept (8 bits a part of its biggest), then taken twice."""
    return tuple(2 * c for c in fx.kept(tuple(0.5 * c for c in p)))


def joints_ahead(reach: float) -> tuple:
    """Where a bolt's joints are, m ahead of the orb: closer near it."""
    return (0.06, 0.15, 0.28, 0.45, 0.68, 0.96, 1.3, 1.7, 2.15, 2.65, 3.25, reach)


def spread(z: float, reach: float) -> float:
    """The most a bolt strays from the barrel's line z m out: more and more to PEAK m, then less, to meet at the end."""
    if z <= PEAK:
        return 0.008 + (STRAY - 0.008) * (z / PEAK) ** 1.2
    return STRAY * max(0.0, (reach - z) / (reach - PEAK)) ** 0.8


def spot(tilt, way):
    """A place on the orb's face (the Barrel dummy at the origin, the barrel along -Z): tilted off it, to that side."""
    z, r = ORB
    return (r * math.sin(tilt) * math.cos(way), r * math.sin(tilt) * math.sin(way), z - r * math.cos(tilt))


def bolt_joints(rng, home, reach):
    """A bolt's joints: on the orb's face, then strewn round the barrel's line on its side of it, meeting the others at the end."""
    out = [kept_local(spot(rng.uniform(0.3, 0.8), home + rng.uniform(-0.3, 0.3)))]
    for z in joints_ahead(reach):
        off = spread(z, reach) * rng.uniform(0.55, 1.15)
        way = home + rng.uniform(-1.0, 1.0) * min(1.2, 0.4 + z / 2)
        out.append(kept_local((off * math.cos(way), off * math.sin(way), -z)))
    return out


def gun_bolts(colour, core, reach: float) -> dict:
    """{name: emitters} for each of VARIANTS: the bolts, their roots on the orb, forks, a glow round them."""
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    stay = fx.half(STAY)

    def struck(rgb, life=LIFE, peak=1.0):
        return [(0, (*rgb, 0)), (START / life, (*rgb, 0)), (FULL / life, (*rgb, peak)), (1, (*rgb, 0))]

    def between(p, q, **k):   # (a streak from one place to another, moving with the gun)
        d = [b - a for a, b in zip(p, q)]
        length = math.sqrt(sum(c * c for c in d))
        atlas, r, weight = next(s[1:] for s in STRETCHES if length <= s[0])
        return dict(dict(texture=atlas, local=True, steady=True, soft=0.05, oit=weight, burst=1, life=LIFE, speed=STAY, shell=0,
                         streak=length / (r * fx.SIZE * stay), radius=[(0, r), (1, r)], offset=p, dir=tuple(c / length for c in d)), **k)

    out = {}
    for n, v in enumerate(VARIANTS):
        rng = random.Random(701 + n)
        first = rng.uniform(0, math.tau)
        homes = [first + math.tau * i / BOLTS + rng.uniform(-0.35, 0.35) for i in range(BOLTS)]
        emitters, shapes = {}, []
        # (each its colour, light over its life, frames a second)
        ways = [(pale, (24, 18, 11, 4), 40), (pale, (20, 15, 9, 3), 34), (colour, (16, 12, 8, 3), 45)]
        for i, (rgb, (e0, e1, e2, e3), fps) in enumerate(ways):
            joints = bolt_joints(rng, homes[i], reach)
            shapes.append(joints)
            for j, (p, q) in enumerate(zip(joints, joints[1:])):
                emitters[f"Bolt{i}_{j}"] = between(p, q, fps=fps, color=struck(rgb), emissivity=[(0, e0), (0.4, e1), (0.7, e2), (1, e3)])
            root = joints[0]   # (a spot of fire on the orb where it leaves)
            emitters[f"Root{i}"] = dict(texture="soft", local=True, steady=True, soft=0.02, burst=1, life=LIFE,
                                        offset=kept_local((root[0] * 1.1, root[1] * 1.1, root[2] - 0.004)), radius=[(0, 0.022), (1, 0.016)],
                                        color=struck(core), emissivity=[(0, 18), (1, 6)])
        for f in range(3):   # (forks leaping off them into the air)
            shape = shapes[f % 2]
            j = rng.randrange(3, len(shape) - 2)
            d = [b - a for a, b in zip(shape[j - 1], shape[j + 1])]
            s = math.sqrt(sum(c * c for c in d))
            side = rng.uniform(0, math.tau)
            d = [c / s + t for c, t in zip(d, (0.8 * math.cos(side), 0.8 * math.sin(side), 0))]
            s = math.sqrt(sum(c * c for c in d))
            length = rng.uniform(0.12, 0.32) * (1 + 0.25 * abs(shape[j][2]))
            r = 0.13 * length
            emitters[f"Fork{f}"] = dict(texture="bolts", local=True, steady=True, soft=0.05, oit=1, burst=1, life=LIFE * 0.8, speed=STAY,
                                        shell=0, streak=length / (r * fx.SIZE * stay), radius=[(0, r), (1, r)], offset=shape[j],
                                        dir=tuple(c / s for c in d), fps=60, color=struck(pale, LIFE * 0.8), emissivity=[(0, 12), (1, 4)])
        # (a soft glow down the middle of them, fading out ahead)
        emitters["Glow"] = dict(texture="strip", local=True, steady=True, soft=0.3, oit=1, burst=1, life=LIFE, speed=STAY, shell=0,
                                streak=0.9 * reach / (0.12 * fx.SIZE * stay), radius=[(0, 0.12), (1, 0.12)], offset=(0, 0, 0.0),
                                color=struck(colour, peak=0.6), emissivity=[(0, 2.2), (1, 1.0)])
        out[v] = emitters
    return out


def at_hit(colour, core, reach: float) -> dict:
    """The impact's (facing back along the shot): what ends the bolts beyond the hit, and bolts fanning in to it."""
    pale = tuple(0.55 * a + 0.45 * b for a, b in zip(colour, core))
    stay = fx.half(STAY)

    def fanning(n, length, r, cone, rgb, light, fps):
        # (from the hit back along the shot, about that long, the cone round it; brightest where they meet, on as the
        # shots' bolts are)
        return dict(texture="gzag_in", up=True, steady=True, soft=0.05, oit=1.2, inherit=0, burst=n, life=LIFE, cone=cone, shell=0,
                    speed=STAY, speed_var=0.3 * STAY, streak=length / (r * fx.SIZE * stay), radius=[(0, r), (1, r)], fps=fps,
                    color=[(0, (*rgb, 0)), (0.12, (*rgb, 1)), (0.5, (*rgb, 1)), (1, (*rgb, 0))], emissivity=light)
    length, r = INCOMING
    return {"Beyond": beyond(reach),
            "FanIn": fanning(5, length, r, 24, pale, [(0, 26), (0.4, 19), (1, 6)], 40),
            "FanWide": fanning(5, 0.42 * length, 0.6 * r, 70, colour, [(0, 18), (1, 6)], 50)}


def beyond(reach: float) -> dict:
    """The impact's: a strip of negative light from the hit on along the shot, as long as the bolts reach (white, so what it
    half takes stays its colour), as long as they last and the last shot's do."""
    stay = fx.half(STAY)
    life = LIFE + 0.07
    return dict(texture="cut", down=True, burst=1, life=life, speed=STAY, shell=0, steady=True, soft=0, inherit=0, oit=2,
                streak=(reach + 0.3) / (STRIP * fx.SIZE * stay), radius=[(0, STRIP), (1, STRIP)],
                color=[(0, (1, 1, 1, 1)), (0.9, (1, 1, 1, 1)), (1, (1, 1, 1, 0))], emissivity=[(0, -60), (1, -60)])
