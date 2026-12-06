"""The Mandelbrot oculi's glow material (MANDEL) for a gun's assets folder: the ship turrets' (make_ship_turrets.py) and, since
the plasma guns' bowl oculi (tools/ftbowl.py).

mandelbrot_glow(vanilla, assets, stem, S): the picture (MANDEL_PICTURE, make_mandelbrot_glow.py) as its mask's glow; its colour
mask the picture's glowing parts, full (PAINT_FULL: from that brightness up) and off where it is black, so the glow takes the
paint as the Flower of Life's does and the dark stays dark when lit (the mask on all over before evening, the user:
"washed out in the light", lit, the dark parts showed the paint; then the picture itself for an hour: "no longer paintable",
the glow only partly painted showed the picture's white); its own colour the picture too, as bright as the turrets' glow;
drawn in the block's paint. Returns its painted material's id; its unpainted one is S("mandelbrot:material") (a hand gun's:
no block paint).
"""
from ftblock import GLOW_STRENGTH, glow_material
from ftpng import read_png, write_png
from fttools import Fail, ROOT, meta, put, to_json
import paint

MANDEL = "MandelbrotGlow"
MANDEL_PICTURE = ROOT / "assets" / "textures" / "mandelbrot_oculus.png"
PAINT_FULL = 24                  # (the picture's brightness, of 255, from which the oculi's glow takes the paint fully)


def uses_mandel(materials):
    """Whether a forge's layout materials ({kind: {lod: [names]}}) name MANDEL (its oculus the bowl, or the ball)."""
    return any(n.split("_Subpart")[0] == MANDEL for lods in materials.values() for names in lods.values() for n in names)


def mandelbrot_glow(vanilla, assets, stem, S):
    if not MANDEL_PICTURE.exists():
        raise Fail("make the oculi's picture first: blender --background --factory-startup --python tools/shipgun/make_mandelbrot_glow.py "
                   "-- <Mandelbrot_Set_Video_2.webm>")
    png = assets / f"{stem}Mandelbrot_emissive.png"
    if not png.exists() or png.read_bytes() != MANDEL_PICTURE.read_bytes():
        png.write_bytes(MANDEL_PICTURE.read_bytes())
    meta(png, S("mandelbrot:emissive"))
    w, h, px = read_png(MANDEL_PICTURE)
    cover = assets / f"{stem}Mandelbrot_paintmask.png"
    write_png(cover, w, h, [(m, m, m, 255) for m in (min(255, round(255 * p[0] / PAINT_FULL)) for p in px)])
    meta(cover, S("mandelbrot:paintmask"))
    put(assets / f"{stem}Mandelbrot_add.comptex", to_json(paint._mask(vanilla, [1, S("mandelbrot:emissive"), S("mandelbrot:paintmask"), 1])))
    meta(assets / f"{stem}Mandelbrot_add.comptex", S("mandelbrot:mask"))
    glow_material(vanilla, assets, f"{stem}Mandelbrot", (S("mandelbrot:Image"), S("mandelbrot:Texture"), S("mandelbrot:material")),
                  (255, 255, 255), GLOW_STRENGTH, read_png(MANDEL_PICTURE))
    mandelbrot_lit(vanilla, assets, stem, S)
    return paint.painted_glow(assets / f"{stem}Mandelbrot.def", assets, f"{stem}PaintMandelbrot", S("paint:mandelbrot"), S("mandelbrot:mask"))


LIGHT_BULB = "PBRLightBulbColorIndicator_NoShadow"   # (BlockMaterials: the game's light-bulb glow, ftlight.LIT_MATERIAL)


def mandelbrot_lit(vanilla, assets, stem, S):
    """The picture as a light's glow ({stem}LitMandelbrot.def, S("mandelbrot:lit")): an emissive material of the light bulb's
    kind (the game's light swap puts a copy of it on, in the light's colour, its textures kept),
    its emissive mask the picture, no colour mask (the paint stays out of it). The light swaps list it for the oculi's MANDEL
    parts (lit_mandel): they had the light bulb's flat glow in place of the picture
    (the user: the oculus "doesn't get recolored properly by the light menu and looks blurred")."""
    from ftlight import LIT_MATERIAL
    from fttools import read_json
    put(assets / f"{stem}Mandelbrot_lit.comptex", to_json(paint._mask(vanilla, [1, S("mandelbrot:emissive"), 0, 1])))
    meta(assets / f"{stem}Mandelbrot_lit.comptex", S("mandelbrot:litmask"))
    doc = read_json(vanilla / "BlockMaterials" / f"{LIGHT_BULB}.def")
    v = doc["$Value"]
    if v.get("Guid") != LIT_MATERIAL or "EmissiveColor" not in v or not doc["$Type"].endswith("PBREmissiveMaterialDefinitionObjectBuilder"):
        raise Fail(f"the game's light-bulb glow isn't as it was (BlockMaterials/{LIGHT_BULB}.def)")
    v.update({"Guid": S("mandelbrot:lit"), "ColorMetalTexture": "{G}" + S("mandelbrot:Texture"),
              "ExtensionsTexture": "{G}" + S("mandelbrot:litmask"), "EmissivityMultiplier": GLOW_STRENGTH})
    put(assets / f"{stem}LitMandelbrot.def", to_json(doc))
    meta(assets / f"{stem}LitMandelbrot.def", S("mandelbrot:lit"))
    return S("mandelbrot:lit")


def lit_mandel(swapper, assets, stem):
    """A light swap's (its definition's manipulator) MANDEL parts lit with the gun's picture glow (mandelbrot_lit's, if
    mandelbrot_glow made one in assets), not the light bulb's. Returns how many parts it lights."""
    from fttools import read_json
    lit_def = assets / f"{stem}LitMandelbrot.def"
    if not lit_def.exists():
        return 0
    lit = read_json(lit_def)["$Value"]["Guid"]
    n = 0
    for k in swapper["WorkingReplacementsMeshParts"]["ModifiedKeys"]:
        if k["$Key"] == MANDEL or k["$Key"].endswith("-" + MANDEL):
            k["$Value"] = lit
            n += 1
    return n


def mandelbrot_tinted(vanilla, assets, stem, S, srgb):
    """The picture glowing in one colour (srgb: its brightest), unpainted: a hand gun's (no block paint, the user:
    "fix the hand-held plasma cannon so the white parts of the oculus shares the same color as the green lights"). Its files
    {stem}Mandelbrot*; returns its material's id, S("mandelbrot:material")."""
    if not MANDEL_PICTURE.exists():
        raise Fail("make the oculi's picture first: blender --background --factory-startup --python tools/shipgun/make_mandelbrot_glow.py "
                   "-- <Mandelbrot_Set_Video_2.webm>")
    w, h, px = read_png(MANDEL_PICTURE)
    tinted = [tuple(round(p[0] * c / 255) for c in srgb) + (255,) for p in px]   # (grey: its brightness times the colour)
    return glow_material(vanilla, assets, f"{stem}Mandelbrot", (S("mandelbrot:Image"), S("mandelbrot:Texture"), S("mandelbrot:material")),
                         srgb, GLOW_STRENGTH, (w, h, tinted))
