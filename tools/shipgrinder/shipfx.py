"""The Laser Ship Grinder's beam (only its scanner cone, no beam down its middle): the Mk5 hand grinder's (laserfx.grinder_effects) at the block's size and wider
(the user: "make the beam a bit wider, so it can hit multiple blocks at the same time").

- Its stream stops at the first surface the camera sees, as the hand grinder's (laserfx.stream, stations: one piece on a
  moving ship).
- W times the hand grinder's width (its oculus is W times as big), and a round body of soft glows flying with it, so it
  stays round seen from behind the ship (a streak alone reads as a flat ribbon end-on).
- Where it lands: a hot spot SPOT m round in a haze of ions, with vapour glancing off at its middle and round it (the block
  grinds every block in a ball there; laserfx.surface_twin: seen only near the surface). No sparks (the
  user: "4 other beams around it ... remove those so only the large beam effect plays"): their dark twins didn't hide them,
  so each drew a line the beam's length and more.
- Nothing is drawn past its reach, where it stops grinding (the user chose "End at 8 m": its plasma and energy
  streaks had run on to about 13 m): the flowing layers fly short of it by their streaks' length or their sprites' radius.
Effects (all local to the oculus's front, -Z along the beam): <stem>Beam (activation), <stem>Grind (grinding), <stem>Contact
(hurting a character).
- slow: how fast its plasma, energy and motes flow out (m/s). Turning, each stretch of the beam leans by the turn since
  its particles left (laserfx stations): the Laser Welder's 12.5 m beam at 40 m/s came apart in pieces (the user),
  so it flows at 80 (its far end 0.16 s old, the grinder's 8 m at 40 is 0.2 s).
"""
import math

import laserfx as fx
CONE = 0.5    # the scanner cone's radius at its reach, times its reach (the work ball's: as wide as the reach, from the face)
# the cone as bright as the Laser Grinder's, whatever its colour and length (the user: the welder's "has a weird
# overpowering glow when viewed from above while the grinder doesn't"): its discs a constant number deep (their gap grows
# with the reach past the grinder's), their alpha scaled down for a colour brighter to the eye than the grinder's blue (the
# welder's green: 2x; with its 12 m reach it was 3x as bright)
CONE_REF_REACH = 8.1                                   # m: the grinder's beam
CONE_REF_LUMA = 0.2126 * 0.156 + 0.7152 * 0.352 + 0.0722 * 1.0   # the grinder's blue's luminance
from laserfx import (STATION_GAP_SLOW, STREAM_SLOW, STREAM_SPEED, WISPS, flying, stations, stream, stream_out, stream_root,
                     surface_spot, surface_twin)


def _disc(fill, rim, w=128):
    """A flat disc of light (fill) with a bright rim near its edge, soft at the edge itself."""
    def at(s):
        if s >= 1:
            return 0.0
        return min(1.0, (fill + rim * math.exp(-((s - 0.86) / 0.07) ** 2)) * min(1.0, (1 - s) / 0.06))
    return w, w, [[fx.srgb(at(math.hypot(2 * (x + 0.5) / w - 1, 2 * (y + 0.5) / w - 1))) for x in range(w)] for y in range(w)]


SCAN = fx.custom("scan_disc", "LaserScanDisc", lambda: _disc(0.3, 0.9))     # the scanner cone's discs


def ship_grinder_effects(stem, colour, core, hot, reach, w=8.0, spot=1.3, slow=STREAM_SLOW):
    """colour, core, hot: the beam's blue, its white-hot core, what it grinds glowing; reach: m from the oculus; w: the
    hand grinder's beam this many times as wide; spot: the hot spot's radius (m)."""
    life = 0.16
    V, SLOW = STREAM_SPEED, slow
    more = SLOW / STREAM_SLOW   # (as many a metre at any speed)

    def mix(t, a=colour, b=core):
        return tuple((1 - t) * x + t * y for x, y in zip(a, b))
    pale, plasma, glowing = mix(0.5), mix(0.3), mix(0.45, hot, core)

    def held(rgb, a=1.0):
        return [(0, (*rgb, 0)), (0.5, (*rgb, a)), (1, (*rgb, 0))]

    def on(**k):   # (on the grinder, moving with it)
        return dict(dict(local=True, steady=True, soft=0, shell=0, pps=2 / life, life=life), **k)

    def spot_glow(name, radius, rgb, light, band, gap, a=0.12, speed=30.0):
        return surface_spot(name, radius, rgb, light, band, gap, reach, a, speed)

    def glancing(name, bounce, band, a=0.12, **k):
        """Flying out with the beam and glancing off what it meets, each with its dark twin: seen only within band m of
        the surface (the hand grinder's)."""
        e = flying(**dict(dict(speed=V, bounce=bounce, life=reach / V + 0.02, oit=2), **k))
        e["color"] = [(t, (*rgb, alpha * a)) for t, (*rgb, alpha) in e["color"]]
        e["emissivity"] = [(t, v / a) for t, v in e["emissivity"]]
        return surface_twin(name, e, band)

    def wisps(name, life_s, **k):
        return {name + "AB"[i]: dict(dict(texture="wisp", steady=True, together=True, first=i * WISPS, fps=round((WISPS - 1) / life_s, 2),
                                          life=life_s), **k) for i in range(2)}

    def short_of(e):
        """A flying layer flown only so far that what it draws ends at the beam's reach: a streak (drawn ahead of its particle,
        its radius x speed x streak long) or a sprite's edge."""
        r = max(v for _, v in e["radius"])
        return dict(e, life=(reach - r * (e["speed"] * e.get("streak", 0) + 1)) / e["speed"])

    def beam_layers(haze):
        return { # (no beam down the cone's middle: the user, screenshots 2/4/44/5555/66666, "remove the
            # cylindrical beam from inside of the scanner cone beam and just keep the scanner cone beams": its haze, plasma body,
            # streaks, motes and the wisps peeling off it are gone; the cone is the beam. Only the oculus's own glow stays)
            # (at the oculus's front)
            "Ball": on(texture="plasma", fps=20, spin=True, pps=12, soft=0.01, radius=[(0, 0.03 * w), (1, 0.034 * w)], color=held(pale),
                       emissivity=[(0, 6), (1, 6)]),
            "Glow": on(texture="soft", soft=0.01, radius=[(0, 0.06 * w), (1, 0.06 * w)], color=held(colour), emissivity=[(0, 2.6), (1, 2.6)]),
            "Core": on(texture="soft", soft=0.01, radius=[(0, 0.015 * w), (1, 0.015 * w)], color=held(core), emissivity=[(0, 14), (1, 14)]),
            "Licks": on(texture="energy", soft=0.01, spin=True, fps=45, pps=24, life=0.12, life_var=0.03, radius=[(0, 0.022 * w), (1, 0.034 * w)],
                        color=[(0, (*pale, 0)), (0.2, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 5), (1, 3)]),
        }

    # vapour where it grinds: at its middle and round it (each its own emitter, offset across the beam: twins may use nothing
    # random), flying no further than its reach. No sparks: see the top
    def torn(k, at):
        off = fx.kept((at[0], at[1], 0.0)) if at != (0.0, 0.0) else (0, 0, 0)
        return glancing(f"Vapour{k}", 0.2, 0.5 * w ** 0.5, texture="soft", pps=40, offset=off, life=reach / V,
                        radius=[(0, 0.03 * w), (1, 0.05 * w)], color=[(0, (*hot, 1)), (0.5, (*glowing, 1)), (1, (*pale, 1))],
                        emissivity=[(0, 9), (1, 7)])
    ring = [(0.0, 0.0)] + [(round(0.55 * spot * math.cos(math.tau * i / 5), 3), round(0.55 * spot * math.sin(math.tau * i / 5), 3)) for i in range(5)]
    vapour = {}
    for k, at in enumerate(ring):
        vapour.update(torn(k, at))
    # its scanner cone (the user: "widen the beams out into a cone effect so it looks like a scanner; the plasma clouds
    # flying off doesn't look right"; for an hour that day a spray of plasma over its work ball): the beam's haze widening from
    # the oculus to CONE x its reach round at its reach (the work ball's width), a faint glow filling it, brighter bands sweeping
    # out along it, and where it meets a surface a disc as wide as the cone is there. All flying with the beam (stations: one
    # piece on a moving ship), each stopping at the first surface (the disc seen only there: surface_twin)
    def scanner(a):
        r_far = CONE * reach
        luma = 0.2126 * colour[0] + 0.7152 * colour[1] + 0.0722 * colour[2]
        a *= min(1.0, CONE_REF_LUMA / luma)         # (as bright to the eye as the grinder's blue)
        gap = max(1.0, reach / CONE_REF_REACH)      # (as many discs deep as the grinder's: wider discs further apart)
        out = {}
        # (flat discs with a bright rim (SCAN: the game's soft glow is all middle, so its 4 m sprites only thickened the beam,
        # screenshots 5-6), growing as they fly, close enough to run together: a cone with lit edges from the side, a ring end
        # on; no streaks, so none is drawn on past where it stops)
        out.update(stations("Cone", flying(texture=SCAN, speed=SLOW, life=reach / SLOW, pps=SLOW / (0.12 * gap), oit=2,
                                           radius=[(0, 0.1 * w ** 0.5), (1, r_far)], color=stream_out(colour, 0.07 * a, end=pale),
                                           emissivity=[(0, 2.5), (1, 2.0)]), STATION_GAP_SLOW))
        # (no rings sweeping out along it: the user, "remove the circles that pulse out")
        out.update(surface_twin("ConeTouch", flying(texture=SCAN, speed=30.0, life=reach / 30.0, pps=30.0 / (0.15 * gap), oit=2,
                                                    radius=[(0, 0.1 * w ** 0.5), (1, r_far)], color=[(0, (*pale, 0.2 * a)), (1, (*colour, 0.2 * a))],
                                                    emissivity=[(0, 3.5 / 0.2), (1, 2.5 / 0.2)]), 0.8))
        return out
    idle = {**beam_layers(0.06), **scanner(0.6), **spot_glow("Touch", 0.3 * spot, pale, 4.5, 0.5, 0.15)}
    grind = {
        **beam_layers(0.075),
        **scanner(1.0),
        # (the hot spot where it grinds: white-hot in an orange glow in a haze of ions, as wide as the blocks it works on)
        **surface_twin("SpotCore", stream("seg_line", 0.035 * w, core, 12 / 0.12, 2, reach, 0.12), 0.5),
        **spot_glow("SpotHot", spot, hot, 3.5, 1.0, 0.25),
        **spot_glow("SpotIons", 2 * spot, pale, 3.0, 1.8, 0.4),
        **vapour,
    }
    return {
        stem + "Beam": dict(loop=1.0, light=dict(range=2.5 * w, intensity=10.0, color=colour, life=1.0, pulse=(9, 0.2, 23, 0.1)), emitters=idle),
        stem + "Grind": dict(loop=1.0, light=dict(range=3.0 * w, intensity=14.0, color=colour, life=1.0, pulse=(11, 0.3, 27, 0.15)), emitters=grind),
        stem + "Contact": dict(loop=0.5, light=dict(range=2.0 * w, intensity=10.0, color=colour, life=0.5, pulse=(12, 0.3, 27, 0.15)), emitters={
            "Flicker": on(texture="soft", soft=0.01, pps=16, life=0.1, radius=[(0, 0.04 * w), (1, 0.025 * w)],
                          color=[(0, (*core, 1)), (1, (*colour, 0))], emissivity=[(0, 10), (1, 4)]),
            "Energy": on(texture="energy", soft=0.01, spin=True, fps=45, pps=18, life=0.14, radius=[(0, 0.025 * w), (1, 0.05 * w)],
                         color=[(0, (*pale, 1)), (1, (*colour, 0))], emissivity=[(0, 6), (1, 3)]),
        }),
    }
