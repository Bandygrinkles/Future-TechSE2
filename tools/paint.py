"""The L.A.S.E.R guns' lights in their paint colour (the user: the fixed guns' lights "the color regions that the
paint gun could recolor ... so we can hopefully get around needing scripts"; "Lights only", the turrets too). Then the same
day the block's own grey panels too, as the game paints them (the user: "allow the paint gun to recolor where they have the
grey regular block textures on the base like it normally would as well as the lights; so it doesn't recolor anything else"):
on the block's own models (BLOCK_KINDS) PaintedMetalColorable is the game's again (panel()); the turret heads' panels, the
broken models' still copies of them (_Subpart) and the decals stay unpainted. A fixed gun's spinning parts are drawn in the
block's paint, so their panels take it too (panel(moving=True)). the fixed guns' body lights
follow their light menu instead (tools/ftlight.py); their oculi and eyes keep the paint.

A block has one paint colour (CubeBlockComponent.Color): the player's build palette colour when it's built, then the paint
gun's. The game's PBR shaders colourize a material's base colour by it where its mask texture's blue (the colour mask) is
set (Common/Color.hlsli ColorizeGray: the paint's hue and saturation, the texel's value plus the paint's), and a glow is that
base colour times the mask's green (its emissive mask). So, no script:
- the guns' glow materials get a mask texture with the colour mask on: they glow in the paint's colour;
- their paintable panels and decals (PaintedMetalColorable, AtlasDecal_Parts02) are swapped for copies with it off;
- the parts that turn with a turret's head and carry glow are drawn as the pistons' moving parts are
  (BlockSubpartRenderComponent, following the block's paint), not as a turret head's (ModelRenderComponent, which ignores it).
What several guns share is written to Assets/Shared, the same by every gun's make.
"""
import base64
import shutil
import struct
from pathlib import Path

from ftpng import write_png
from fttools import Fail, meta, put, read_json, stable_id, to_json

SHARED = "Shared"
MASK_TEMPLATE = ("BlockMaterials", "EmissiveGreen", "EmissiveGreen_add.comptex")   # (the game's green glow's mask texture)
CONSTANT = "VRage:Keen.VRage.ContentPipeline.Textures.Composite.CompositeTexturePresetModel+SourceConstantValue"
PICTURE = "VRage:Keen.VRage.ContentPipeline.Textures.Composite.CompositeTexturePresetModel+SourceTexture"
GLOW_EMISSIVE = (153, 255, 0)   # the green glow's emissive picture: this colour all over (EmissiveGreen_emissive.png)
PANELS = ("BlockMaterials", "PaintedMetalColorable.def")
DECALS = ("BlockMaterials", "Decals", "Atlases", "AtlasDecal_Parts02", "AtlasDecal_Parts02.def")
DECAL_MAPS = Path(__file__).resolve().parent.parent / "assets" / "paint"   # tools/make_paint_maps.py: the atlas's AO and alpha, half size
PISTON_PART = ("Blocks", "Pistons", "150", "Piston150_S1_BlockModelComponentDefinition.def")
BLOCK_MODEL = "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.Models.BlockModelComponent"
SUBPART_RENDER = "Game2:Keen.Game2.Client.WorldObjects.CubeBlocks.Render.BlockSubpartRenderComponent"
GAME2 = "2.3.0.942"


PART_COLLIDER = 0.01   # half the side of the parts' collision box (m)
BLOCK_KINDS = ("base", "fractured", "deformed")   # (the forges' kinds of a block's own models: their panels take paint)
PANEL = "PaintedMetalColorable"                    # (the game's paintable grey panels' slot)


def I(key: str) -> str:
    return stable_id("laser-paint:" + key)


def _box_collision(half: float) -> dict:
    """A collision model (glTF, the forges' kind: one convex mesh) of a small box about the origin. The game refuses a block
    part whose model has no collision shape (BlockModelValidator: "BlockModel is missing any collider"); a part's own
    physics come from its precise collider only (ConditionalSubPartsDefinition), so this box is never solid."""
    corners = [(x, y, z) for x in (-half, half) for y in (-half, half) for z in (-half, half)]
    faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    points = b"".join(struct.pack("<3f", *c) for c in corners)
    index = b"".join(struct.pack("<3H", *f) for f in faces)
    return {
        "asset": {"generator": "L.A.S.E.R tools/paint.py", "version": "2.0"},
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
    """Writes Assets/Shared (assets: a gun's own folder, Assets/<gun>). Returns {"glow": the glows' mask texture's id,
    "unpainted": {slot name: material id}} (to put on the guns' models instead of the game's paintable ones), "collider":
    the collision model for the parts drawn in the block's paint (their models need one; see _box_collision)}."""
    shared = assets.parent / SHARED
    shared.mkdir(exist_ok=True)
    meta(shared, I("Folder"))
    box = shared / "LaserPartCollider_collision.gltf"
    put(box, to_json(_box_collision(PART_COLLIDER)))
    meta(box, I("collider"))
    # the glows' mask: AO 1, the green glow's own emissive (its picture, one colour: 16 px), the colour mask on, solid
    png = shared / "LaserPaintGlow_emissive.png"
    write_png(png, 16, 16, [GLOW_EMISSIVE + (255,)] * 256)
    meta(png, I("glow:emissive"))
    put(shared / "LaserPaintGlow_add.comptex", to_json(_mask(vanilla, [1, I("glow:emissive"), 1, 1])))
    meta(shared / "LaserPaintGlow_add.comptex", I("glow:mask"))
    # the panels: the game's paintable painted metal, its mask constant (AO 1: its own averages 0.97; no glow; no colour)
    put(shared / "LaserUnpaintedMetal_add.comptex", to_json(_mask(vanilla, [1, 0, 0, 1])))
    meta(shared / "LaserUnpaintedMetal_add.comptex", I("metal:mask"))
    # the decals: the Parts02 atlas, its AO and alpha half size, no glow, no colour
    for kind in ("ao", "alphamask"):
        src = DECAL_MAPS / f"LaserUnpaintedDecals_{kind}.png"
        if not src.exists():
            raise Fail("make the decals' half-size maps first: blender --background --factory-startup --python tools/make_paint_maps.py")
        dst = shared / src.name
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dst)
        meta(dst, I(f"decal:{kind}"))
    put(shared / "LaserUnpaintedDecals_add.comptex", to_json(_mask(vanilla, [I("decal:ao"), 0, 0, I("decal:alphamask")])))
    meta(shared / "LaserUnpaintedDecals_add.comptex", I("decal:mask"))
    out = {}
    for name, rel, key in (("PaintedMetalColorable", PANELS, "metal"), ("AtlasDecal_Parts02", DECALS, "decal")):
        doc = read_json(vanilla.joinpath(*rel))
        if "ExtensionsTexture" not in doc["$Value"]:
            raise Fail("the game's material isn't as it was (" + "/".join(rel) + ": its mask texture)")
        doc["$Value"].update({"Guid": I(key), "ExtensionsTexture": "{G}" + I(key + ":mask")})
        file = shared / f"LaserUnpainted{'Metal' if key == 'metal' else 'Decals'}.def"
        put(file, to_json(doc))
        meta(file, I(key))
        out[name] = out[name + "_Subpart"] = I(key)
    paintable = read_json(vanilla.joinpath(*PANELS))["$Value"]["Guid"]
    return {"glow": I("glow:mask"), "unpainted": out, "collider": I("collider"), "paintable": paintable}


def panel(slot: str, kind: str, ref: str, shared: dict, moving: bool = False) -> str:
    """A model's material for a slot: the game's paintable panels on a block's own models (kind one of BLOCK_KINDS; not their
    _Subpart still copies of the turning parts), else ref (shared: write's). moving: the block's moving parts are drawn in its
    paint (follow()), so their panels and the still copies of them take it too (the user, of the 5 m Fixed Plasma
    Cannon's spinning barrels' grey housings: they "should be receiving the same color as the rest of the block gets painted")."""
    if slot == PANEL and kind in BLOCK_KINDS or moving and slot in (PANEL, PANEL + "_Subpart"):
        return shared["paintable"]
    return ref


def painted_copy(model_file: Path, out_file: Path, guid: str, shared: dict, unlock=None) -> str:
    """A copy of a turret head's part's.model to be drawn in the block's paint by a child of the part (the user:
    the turrets' heads "grey still", chose "Paint heads like the base"): the same detail levels, its grey panels the game's
    paintable ones, the shared collision box and no precise collider (the part keeps its own). Returns guid."""
    doc = read_json(model_file)
    v = doc["$Value"]
    for a in v["MaterialAssignments"]:
        if a["MaterialName"] in (PANEL, PANEL + "_Subpart"):
            a["MaterialReference"] = shared["paintable"]
    v["CollisionShapesAsset"] = {"AssetReference": "{G}" + shared["collider"], "GroupsByFracture": [], "GeneratePreciseCollider": False}
    put(out_file, to_json(doc))
    meta(out_file, guid, unlock)
    return guid


def painted_glow(glow_def: Path, assets: Path, stem: str, guid: str, mask: str) -> str:
    """A copy of a gun's glow material (glow_def: its .def) that takes the block's paint: its mask texture the glows' (write's
    "glow"). {stem}.def in assets. (The glow itself stays as it is: the hand tools wear it, in their own colour.)"""
    doc = read_json(glow_def)
    doc["$Value"].update({"Guid": guid, "ExtensionsTexture": "{G}" + mask})
    put(assets / f"{stem}.def", to_json(doc))
    meta(assets / f"{stem}.def", guid)
    return guid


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
