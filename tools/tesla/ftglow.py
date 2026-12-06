"""The Plasma Cannon's glow's picture, shared by its forge (Blender) and its make script: one glow material, its colour's picture
at full strength across the middle and falling away to both sides (by the same factor each step), so a spot's place across it
(u) says how bright it glows. The coil and the pupil are in the middle, the oculus's petals (tools/tesla/ftlitflower.py) to the right."""
import math

FULL = (0.30, 0.55)     # full strength between these (u)
DIMMEST = 0.01          # how bright at its edges, a share (both: the picture repeats, and dim meets dim)
SIZE = 64


def glow_u(share):
    """Where (u, right of the middle) it is this share as bright."""
    return FULL[1] + (1 - FULL[1]) * math.log(1 / max(DIMMEST, min(1.0, share))) / math.log(1 / DIMMEST)


def brightness(u):
    """How bright it is at u."""
    lo, hi = FULL
    return DIMMEST ** ((lo - u) / lo if u < lo else (u - hi) / (1 - hi) if u > hi else 0.0)


def picture(colour):
    """The picture (width, height, RGBA pixels) in a linear colour (its brightest channel 1)."""
    def srgb(x):
        return round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))
    row = [tuple(srgb(c * brightness((x + 0.5) / SIZE)) for c in colour) + (255,) for x in range(SIZE)]
    return SIZE, SIZE, row * SIZE
