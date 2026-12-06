"""The Tesla Coil's and Lorentz Cannon's lights in their paint colour (the user: "make it so the lights on the
tesla coil and lorentz cannon can change color too when painted by the player like the laser ones can"; "Lights only", as
L.A.S.E.R's: its tools/tesla/paint.py, this a copy with the mod's own ids). Then the same day the block's own grey panels too, as
the game paints them (the user: "allow the paint gun to recolor where they have the grey regular block textures on the base
like it normally would as well as the lights; so it doesn't recolor anything else"): on the block's own models
(BLOCK_KINDS) PaintedMetalColorable is the game's again (panel()); parts' panels, still copies (_Subpart) and decals don't.

A block has one paint colour (CubeBlockComponent.Color): the player's build palette colour when it's built, then the paint
gun's. The game's PBR shaders colourize a material's base colour by it where its mask texture's blue (the colour mask) is
set (Common/Color.hlsli ColorizeGray: the paint's hue and saturation, the texel's value plus the paint's), and a glow is that
base colour times the mask's green (its emissive mask). So, no script:
- the glow materials get a mask texture with the colour mask on: they glow in the paint's colour (glow_material);
- the paintable panels and decals (PaintedMetalColorable, AtlasDecal_Parts02) are swapped for copies with it off;
- a part of a block's own (the Lorentz Cannon's oculi) is drawn as the pistons' moving parts are (BlockSubpartRenderComponent,
  following the block's paint: follow, block_model), not as a turret head's (ModelRenderComponent, which ignores it).
What both blocks share is written to Assets/Shared, the same by each block's make. The Tesla Gun itself keeps its glow (a hand
tool wears its suit's colour).
"""
import base64
import shutil
import struct
from pathlib import Path

from modtools import Fail, meta, put, read_json, stable_id, to_json
from tint_icons import write_png

SHARED = "Shared"
MASK_TEMPLATE = ("BlockMaterials", "EmissiveGreen", "EmissiveGreen_add.comptex")   # (the game's green glow's mask texture)
GREEN_GLOW = ("BlockMaterials", "EmissiveGreen.def")
CONSTANT = "VRage:Keen.VRage.ContentPipeline.Textures.Composite.CompositeTexturePresetModel+SourceConstantValue"
PICTURE = "VRage:Keen.VRage.ContentPipeline.Textures.Composite.CompositeTexturePresetModel+SourceTexture"
GLOW_EMISSIVE = (153, 255, 0)   # the green glow's emissive picture: this colour all over (EmissiveGreen_emissive.png)
PANELS = ("BlockMaterials", "PaintedMetalColorable.def")
DECALS = ("BlockMaterials", "Decals", "Atlases", "AtlasDecal_Parts02", "AtlasDecal_Parts02.def")
DECAL_MAPS = Path(__file__).resolve().parent.parent.parent / "assets" / "paint"   # tools/tesla/make_paint_maps.py: the atlas's AO and alpha, half size
PISTON_PART = ("Blocks", "Pistons", "150", "Piston150_S1_BlockModelComponentDefinition.def")
BLOCK_MODEL = "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.Models.BlockModelComponent"
SUBPART_RENDER = "Game2:Keen.Game2.Client.WorldObjects.CubeBlocks.Render.BlockSubpartRenderComponent"
GAME2 = "2.3.0.942"
PART_COLLIDER = 0.01   # half the side of the parts' collision box (m)
BLOCK_KINDS = ("base", "fractured", "deformed")   # (the forges' kinds of a block's own models: their panels take paint)
PANEL = "PaintedMetalColorable"                    # (the game's paintable grey panels' slot)


def I(key: str) -> str:
    return stable_id("tesla-paint:" + key)


def _box_collision(half: float) -> dict:
    """A collision model (glTF, the forges' kind: one convex mesh) of a small box about the origin. The game refuses a block
    part whose model has no collision shape (BlockModelValidator: "BlockModel is missing any collider"); a part's own
    physics come from its precise collider only (ConditionalSubPartsDefinition), so this box is never solid."""
    corners = [(x, y, z) for x in (-half, half) for y in (-half, half) for z in (-half, half)]
    faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    points = b"".join(struct.pack("<3f", *c) for c in corners)
    index = b"".join(struct.pack("<3H", *f) for f in faces)
    return {
        "asset": {"generator": "Tesla Gun tools/tesla/paint.py", "version": "2.0"},
        "extensionsUsed": ["MSFT_collision_primitives", "MSFT_rigid_bodies"],
        "extensions": {"MSFT_collision_primitives": {"colliders": [{"collisionSystems": ["System_0"], "collideWithSystems": ["System_0"],
                                                                     "convex": {"mesh": 0}}]},
                       "MSFT_rigid_bodies": {"physicsMaterials": [{"staticFriction": 0.5, "dynamicFriction": 0.5, "restitution": 0}]}},
        "scene": 0,
        "scenes": [{"name": "Scene", "nodes": [0]}],
        "nodes": [{"extensions": {"MSFT_rigid_bodies": {"rigidBody": {"inverseMass": 1}, "collider": 0, "physicsMaterial": 0}},
                   "mesh": 0, "name": "Collision"}],
        "meshes": [{"name": "Collision", "primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(corners), "type": "VEC3", "min": [-half] * 3, "max": [half] * 3},
                      {"bufferView": 1, "componentType": 5123, "count": 3 * len(faces), "type": "SCALAR"}],
        "bufferViews": [{"buffer": 0, "byteLength": len(points), "byteOffset": 0, "target": 34962},
                        {"buffer": 0, "byteLength": len(index), "byteOffset": len(points), "target": 34963}],
        "buffers": [{"byteLength": len(points) + len(index),
                     "uri": "data:application/octet-stream;base64," + base64.b64encode(points + index).decode("ascii")}],
    }


def _mask(vanilla: Path, sources) -> dict:
    """A mask texture on the game's preset (AO, emissive, colour mask, alpha): a number is a constant, a str a picture's id."""
    doc = read_json(vanilla.joinpath(*MASK_TEMPLATE))
    model = doc["$Value"]["PresetModel"]
    if len(model["TextureSourceModels"]) != 4:
        raise Fail("the game's mask textures aren't as they were (" + "/".join(MASK_TEMPLATE) + ": four sources)")
    model["TextureSourceModels"] = [{"$Type": CONSTANT, "ConstantValue": s} if isinstance(s, (int, float)) else {"$Type": PICTURE, "Texture": "{G}" + s}
                                    for s in sources]
    return doc


def write(vanilla: Path, assets: Path) -> dict:
    """Writes Assets/Shared (assets: a block's own folder, Assets/<block>). Returns {"glow": the glows' mask texture's id,
    "unpainted": {slot name: material id}} (to put on the models instead of the game's paintable ones), "collider": the
    collision model for the parts drawn in the block's paint (their models need one; see _box_collision)}."""
    shared = assets.parent / SHARED
    shared.mkdir(exist_ok=True)
    meta(shared, I("Folder"))
    box = shared / "TeslaPartCollider_collision.gltf"
    put(box, to_json(_box_collision(PART_COLLIDER)))
    meta(box, I("collider"))
    # the glows' mask: AO 1, the green glow's own emissive (its picture, one colour: 16 px), the colour mask on, solid
    png = shared / "TeslaPaintGlow_emissive.png"
    write_png(png, 16, 16, [GLOW_EMISSIVE + (255,)] * 256)
    meta(png, I("glow:emissive"))
    put(shared / "TeslaPaintGlow_add.comptex", to_json(_mask(vanilla, [1, I("glow:emissive"), 1, 1])))
    meta(shared / "TeslaPaintGlow_add.comptex", I("glow:mask"))
    # the panels: the game's paintable painted metal, its mask constant (AO 1: its own averages 0.97; no glow; no colour)
    put(shared / "TeslaUnpaintedMetal_add.comptex", to_json(_mask(vanilla, [1, 0, 0, 1])))
    meta(shared / "TeslaUnpaintedMetal_add.comptex", I("metal:mask"))
    # the decals: the Parts02 atlas, its AO and alpha half size, no glow, no colour
    for kind in ("ao", "alphamask"):
        src = DECAL_MAPS / f"TeslaUnpaintedDecals_{kind}.png"
        if not src.exists():
            raise Fail("make the decals' half-size maps first: blender --background --factory-startup --python tools/tesla/make_paint_maps.py")
        dst = shared / src.name
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dst)
        meta(dst, I(f"decal:{kind}"))
    put(shared / "TeslaUnpaintedDecals_add.comptex", to_json(_mask(vanilla, [I("decal:ao"), 0, 0, I("decal:alphamask")])))
    meta(shared / "TeslaUnpaintedDecals_add.comptex", I("decal:mask"))
    out = {}
    for name, rel, key in (("PaintedMetalColorable", PANELS, "metal"), ("AtlasDecal_Parts02", DECALS, "decal")):
        doc = read_json(vanilla.joinpath(*rel))
        if "ExtensionsTexture" not in doc["$Value"]:
            raise Fail("the game's material isn't as it was (" + "/".join(rel) + ": its mask texture)")
        doc["$Value"].update({"Guid": I(key), "ExtensionsTexture": "{G}" + I(key + ":mask")})
        file = shared / f"TeslaUnpainted{'Metal' if key == 'metal' else 'Decals'}.def"
        put(file, to_json(doc))
        meta(file, I(key))
        out[name] = out[name + "_Subpart"] = I(key)
    paintable = read_json(vanilla.joinpath(*PANELS))["$Value"]["Guid"]
    return {"glow": I("glow:mask"), "unpainted": out, "collider": I("collider"), "paintable": paintable}


def panel(slot: str, kind: str, ref: str, shared: dict) -> str:
    """A model's material for a slot: the game's paintable panels on a block's own models (kind one of BLOCK_KINDS; not their
    _Subpart still copies of parts), else ref (shared: write's)."""
    return shared["paintable"] if slot == PANEL and kind in BLOCK_KINDS else ref


def glow_material(vanilla: Path, folder: Path, stem: str, guid: str, colour_texture: str, emissivity: float) -> str:
    """A glow material that takes the block's paint: the game's green glow with colour_texture (a texture's id: only its
    brightness counts, the paint gives its hue) as bright as emissivity, its mask the glows' (write's). {stem}.def in folder."""
    doc = read_json(vanilla.joinpath(*GREEN_GLOW))
    if not {"ColorMetalTexture", "ExtensionsTexture", "EmissivityMultiplier"} <= set(doc["$Value"]):
        raise Fail("the game's green glow isn't as it was (" + "/".join(GREEN_GLOW) + ")")
    doc["$Value"].update({"Guid": guid, "ColorMetalTexture": "{G}" + colour_texture, "EmissivityMultiplier": emissivity,
                          "ExtensionsTexture": "{G}" + I("glow:mask")})
    put(folder / f"{stem}.def", to_json(doc))
    meta(folder / f"{stem}.def", guid)
    return guid


TESLA_GLOW_TEXTURE = stable_id("tesla-gun:glow:Texture")   # (the Tesla Gun's glow's colour texture: make_tesla_gun.py)
TESLA_GLOW_EMISSIVITY = 120                                 # (as bright as the Tesla Gun's glow: make_tesla_gun.py GLOW_EMISSIVITY)


def tesla_glow(vanilla: Path, assets: Path) -> str:
    """The Tesla Gun's glow, taking the block's paint (Shared/TeslaPaintGlow.def): the coil's and the cannon's lights."""
    return glow_material(vanilla, assets.parent / SHARED, "TeslaPaintGlow", I("tesla-glow"), TESLA_GLOW_TEXTURE, TESLA_GLOW_EMISSIVITY)


def block_model(vanilla: Path, guid: str, model: str, dummies=None) -> dict:
    """A part's model as a block's moving part has it (BlockModelComponentDefinition, the piston's): no build stages, its
    broken model its own (a moving part is never drawn broken: BlockSubpartRenderComponent; the game checks it's there).
    model: "{G}<id>"; dummies: a delta-encoded list."""
    doc = read_json(vanilla.joinpath(*PISTON_PART))
    v = doc["$Value"]
    want = {"Guid", "Model", "Dummies", "SubpartColliderOffset", "FractureModel", "DamagedModel", "BuildProgressModels"}
    if not want <= set(v):
        raise Fail("the game's piston parts aren't as they were (" + "/".join(PISTON_PART) + ")")
    v.update({"Guid": guid, "Model": model, "Dummies": dummies if dummies is not None else [], "SubpartColliderOffset": {"X": 0, "Y": 0, "Z": 0},
              "FractureModel": model, "DamagedModel": None, "BuildProgressModels": []})
    for k in ("DamagedReplacementModels", "FractureReplacementModels"):
        if k in v:
            v[k] = []
    return doc


def follow(doc: dict, model_def: str = None) -> dict:
    """A part's composite (a whole one) drawn as the pistons' moving parts are, following the block's paint: its model a
    block's moving part's (model_def: that definition's id), its render the pistons'. The components keep their keys (the
    prefabs' object builders for them are null)."""
    v = doc["$Value"]
    kinds = [c["Value"]["Type"] for c in v["Components"]]
    if sum(t.endswith(".ModelComponent") for t in kinds) != 1 or sum(t.endswith(".ModelRenderComponent") for t in kinds) != 1:
        raise Fail(f"a part's composite ({v.get('Guid')}) isn't a model and its render as expected: {kinds}")
    for c in v["Components"]:
        t = c["Value"]["Type"]
        if t.endswith(".ModelComponent"):
            c["Value"]["Type"] = BLOCK_MODEL
            if model_def:
                c["Value"]["Definition"] = model_def
        elif t.endswith(".ModelRenderComponent"):
            c["Value"].update({"Type": SUBPART_RENDER, "Definition": None})
    for s in v.get("TagSlots", []):
        if s["$Key"] == "ModelRenderBaseComponent":
            s["$Key"] = "BlockSubpartRenderComponent"
    doc.setdefault("$Bundles", {}).setdefault("Game2", GAME2)
    return doc
