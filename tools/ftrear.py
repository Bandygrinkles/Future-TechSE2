"""Blender-side parts shared by the mod's turret forges (they run inside Blender: tools/*/forge_*.py): the back of a round
barrel housing, lifted from the Ion Cannon's forge (the user: "remove the heat sink fins from the plasma cannon
rear and add the same riveted chrome metal back plate and rounded panels to the rear and bottom of the barrel housing on
the plasma cannon, so it matches the ion cannon rear barrel housing").

For a housing round the Y axis (the head's own space: its elevation axis at the origin, ahead +Y), r round, its back end at
y = back (parts()):
  - its rear cap: a dark disc behind the housing (CAP_DEPTH deep), six chrome hex bolts round its face;
  - on the cap a chrome plate with a chamfered edge, a boss in its middle and twelve domed chrome rivets on dark washers
    round its rim (the Ion Cannon's, the user: "replace the glowing circle on the back with a chrome metal
    plate and some rivets");
  - round the housing's back, a chrome band set into the housing all the way round (before eight panels, a
    strip of the housing's paint between each two, where the Ion Cannon's cooling fins stood; the user, with a screenshot
    of the Plasma Cannon's from below: "it is segmented right now, lets make it wrap fully around"), a painted lip ring
    standing proud of the housing at each end; a dark seam round the housing just ahead of it.
A housing that isn't round (an octagonal one) takes the cap, plate, boss, rivets and bolts
alone (band=False).

The numbers are the Ion Cannon's (its housing 0.22 m round, its back at -0.40): across the housing (the cap, the plate, the
boss, the rivets' and the bolts' rings) they scale with the housing's radius; the rivets, washers and bolts themselves,
the plate's thickness and the panels' depth keep their size; along it, the panels keep their length and their place
from the back.
"""
import math

import ftturret   # (its builders: the forges' own cyl and tube, the same)

ION_R = 0.22                        # the Ion Cannon's housing's radius: the sizes below are for it
CAP = (0.18, 0.04)                  # the dark rear cap: its radius (the Ion's), its depth behind the housing
PLATE = (0.132, 0.009, 0.005)       # the chrome plate on the cap: radius (the Ion's), thickness, its edge's chamfer
BOSS = (0.050, 0.003, 0.004)        # a boss in its middle: radius (the Ion's), height, chamfer
RIVETS = (12, 0.112, 0.0075, 0.0042, 0.0045, 0.0105, 0.0012)   # domed rivets round the plate's rim: how many, at r (the
#                                     Ion's), their foot's and top's radius, height; the dark washer under each (its
#                                     radius, thickness: chrome on chrome alone, they all but vanished in the renders)
BOLTS = (6, 0.155, 0.009, 0.006)   # hex bolts on the cap's face: how many, at r (the Ion's), their radius, height
BAND = (0.055, 0.215)               # the chrome band round the housing: from and to (along it, ahead of its back: the Ion's
#                                     -0.345 to -0.185)
BAND_DEPTH = (0.006, 0.001)         # how far into the housing it goes, how far out of it
LIPS = ((0.043, 0.055), (0.215, 0.225))   # the painted lips at their ends (along the housing, ahead of its back)
LIP_OUT = 0.008                     # how far the lips stand proud of the housing
SEAM = (0.230, 0.008)               # the dark seam round the housing ahead of them: where (ahead of the back), how wide


def depth():
    """How far the cap and its plate stand out behind the housing's back, without the rivets (for a forge's outline)."""
    return CAP[1] + PLATE[1]


def parts(r, back, paint="PaintedMetalColorable", dark="PaintedMetalDarker", chrome="Chrome", band=True):
    """The back of a housing r round whose back end is at y = back: (name, build, material, keep) for each part, keep the
    last of the forge's detail levels it is in (the cap to the third, the plate and the band to the second, the rest the
    nearest). band: False for a housing that isn't round (the cap, plate, boss, rivets and bolts alone)."""
    k = r / ION_R
    cyl, tube = ftturret.cyl, ftturret.tube
    out = []
    cr, cd = CAP
    face = back - cd   # (the cap's face)
    out.append(("RearCap", cyl((0, back - cd / 2, 0), cr * k, cd, axis="Y", segs_scale=0.5), dark, 2))
    pr, pt, pc = PLATE
    out.append(("RearPlate", cyl((0, face - pt / 2, 0), pr * k - pc, pt, axis="Y", radius2=pr * k, segs_scale=0.5), chrome, 1))
    br, bh, bc = BOSS
    out.append(("RearBoss", cyl((0, face - pt - bh / 2, 0), br * k - bc, bh, axis="Y", radius2=br * k, segs_scale=0.5), chrome, 0))
    n, rr, foot, tip, rh, wr, wt = RIVETS
    for j in range(n):
        a = 2 * math.pi * (j + 0.5) / n
        x, z = rr * k * math.cos(a), rr * k * math.sin(a)
        out.append((f"RearWasher{j}", cyl((x, face - pt - wt / 2, z), wr, wt, axis="Y", segs_scale=0.25, min_segs=8), dark, 0))
        out.append((f"RearRivet{j}", cyl((x, face - pt - wt - rh / 2, z), tip, rh, axis="Y", radius2=foot, segs_scale=0.25, min_segs=8),
                    chrome, 0))
    n, at, bolt_r, bolt_h = BOLTS
    for j in range(n):
        a = 2 * math.pi * j / n
        out.append((f"RearBolt{j}", cyl((at * k * math.cos(a), face - bolt_h / 2, at * k * math.sin(a)), bolt_r, bolt_h, axis="Y",
                                        segs_scale=0.0, min_segs=6), chrome, 0))
    if not band:
        return out
    p0, p1 = BAND
    din, dout = BAND_DEPTH
    out.append(("ChromeBand", tube((0, back + (p0 + p1) / 2, 0), r + dout, r - din, p1 - p0, axis="Y", inner=False), chrome, 1))
    for i, (l0, l1) in enumerate(LIPS):
        out.append((f"BandLip{i}", tube((0, back + (l0 + l1) / 2, 0), r + LIP_OUT, r - din, l1 - l0, axis="Y", inner=False), paint, 0))
    sy, sw = SEAM
    out.append(("HousingSeam0", tube((0, back + sy, 0), r + 0.003, r - 0.004, sw, axis="Y", inner=False, segs_scale=0.5), dark, 0))
    return out
