"""The light menu on a turret the mod builds: the game's own light parts on a block copied from a game turret.

The user's rule: a turret with lights on it gets the game's light menu with them (its control panel's colour
picker and brightness slider, as the game's lights have), and its lights follow that menu. The Tesla Coil Turret got it first (its make script,
written before this helper, grafts it itself the same way); the Plasma Cannon and the Ion Cannon use this. A new turret with lights: call light_copies() for its COPIES, and
graft_light() once its definitions are read, before they are written.

What the block gains, as the game's point lights (the Interior Light: Blocks/Lights/Interior/50) have them:
  - its light (PointLightComponent, in both compositions): the menu's colour and brightness, synced to every player;
    its brightness range, start and glow the small Interior Light's own (up to 100, from 60, glow x2: ftblock.light_range
    .light_range, the user: "I think the spotlights might be too bright". Before: the small Spotlight's 200 up
    to 400 with a glow of x2.25, and before that the 2.5 m one's 300 to 700);
  - the toggle with the grid's lights (ToggleWithLightsServerComponent: off unless the player ticks it on its panel);
  - the lit-material swap (ColoringMaterialSwapperComponent, client): while the block works, its block model's parts in
    the LIT slot (EmissiveColorable) glow in the light's colour, glow x its brightness bright (the Interior Light's x2). The game swaps the block's
    own models only (whole, damaged, broken), never a turret's turning parts;
  - its own point light (PointLightRenderComponent, client: drawn at the block model's Light dummy) only when asked
    (render=True).

L.A.S.E.R (no scripts): the fixed guns' body lights (the user: paint colours the block, the light menu its
lights): their own glow slot lit with lit_glow()'s material, no toggle (a gun would go off with the grid's lights). Moving
parts never follow the menu without a script (the game passes the swap to the block's own renderer only).
"""
from pathlib import Path

from fttools import Fail, meta, put, read_json, to_json
from ftblock import (GLOW_SOURCE, GLOW_STRENGTH, LIGHT_KEY, POINT_LIGHT_RENDER, POINT_LIGHT_TYPE, RENDER_KEY, RENDER_TYPE,
                     START_BRIGHTNESS, SWAPPER_KEY, SWAPPER_TYPE, TOGGLE_KEY, TOGGLE_TYPE, glow_material, keyed_insert,
                     light_range, object_builder_keys, tag_slots)

LIGHT = "Blocks/Lights/Interior/50"   # the game's light whose parts are copied
LIGHT_IDS = {"PointLight": "43dbdec4-ab9c-49ff-847d-e228680f85f3",   # its point light definition
             "Swapper": "624382bd-d060-4294-ae0c-977f48e3d797"}      # its lit-material swap
LIT = "EmissiveColorable"   # the material slot the swap lights (the game's colourable glow)
LIT_MATERIAL = "079ff7da-3f4c-4d22-9ae5-7ed723d834d6"   # what it lights them with: the game's light-bulb glow
#                                                         (BlockMaterials/PBRLightBulbColorIndicator_NoShadow)
LIGHT_OB = "Game2:Keen.Game2.Simulation.WorldObjects.Shared.Visuals.Lights.LightObjectBuilder"
TOGGLE_OB = "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.Lights.ToggleWithLightsServerComponentObjectBuilder"
LIT_SOURCE = "PBRLightBulbColorIndicator.def"   # the game's light-bulb glow that casts shadows (PBREmissive: the swap needs
#                                                 that kind or a colour indicator); lit_glow()'s is a copy
OFF_GREY = (152, 152, 152)   # an unlit lamp's grey (sRGB: the game's bulbs' middle, EmissiveOff_albedo's 0.596)


def lit_glow(vanilla: Path, folder: Path, ids: tuple) -> dict:
    """A glow for graft_light's lit_material, and its look while the block is off: a copy of the game's light-bulb glow
    (while the block works the swap sets its colour and strength: the light's) on the green glow's mask (as evenly bright
    as the mod's own glows; no colour mask, so no paint) over a lamp's grey, and that grey unlit (put on the lit parts' slot
    on the models). folder: where (LaserLitGlow.def, LaserLitGlowOff.*); ids: (image, texture, off, lit). Returns
    {"off": id, "lit": id}."""
    image, texture, off, lit = ids
    glow_material(vanilla, folder, "LaserLitGlowOff", (image, texture, off), OFF_GREY, 0)
    doc = read_json(vanilla / "BlockMaterials" / LIT_SOURCE)
    green = read_json(vanilla / "BlockMaterials" / f"{GLOW_SOURCE}.def")["$Value"]
    v = doc["$Value"]
    if not doc["$Type"].endswith("PBREmissiveMaterialDefinitionObjectBuilder") or not {"EmissiveColor", "ExtensionsTexture"} <= set(v):
        raise Fail(f"the game's light-bulb glow isn't as it was (BlockMaterials/{LIT_SOURCE}: an emissive material)")
    v.update({"Guid": lit, "ColorMetalTexture": "{G}" + texture, "ExtensionsTexture": green["ExtensionsTexture"],
              "EmissivityMultiplier": GLOW_STRENGTH})
    put(folder / "LaserLitGlow.def", to_json(doc))
    meta(folder / "LaserLitGlow.def", lit)
    return {"off": off, "lit": lit}


def light_copies(stem: str) -> list:
    """The light's definitions to copy, as (the game's folder, its file, our file, its id's key): our files
    {stem}_PointLightDefinition and {stem}_ColoringMaterialSwapperDefinition. Their ids are LIGHT_IDS' keys' (swap the
    game's ids for the block's own under those keys)."""
    return [(LIGHT, "InteriorLight50_PointLightDefinition.partialdef", f"{stem}_PointLightDefinition.partialdef", "PointLight"),
            (LIGHT, "InteriorLight50_ColoringMaterialSwapperDefinition.partialdef", f"{stem}_ColoringMaterialSwapperDefinition.partialdef", "Swapper")]


def graft_light(vanilla: Path, docs: dict, stem: str, ids: dict, model_ids: dict, lit_parts: list, colour: tuple,
                glow: float = None, render: bool = False, brightness: float = None, slot: str = LIT, lit_material: str = None,
                toggle: bool = True) -> dict:
    """The light put on the block's copied definitions (docs: {our file: (its document, its id's key)}, read and ids
    swapped, not written yet; ids: the block's own, with PointLight and Swapper; model_ids: its BaseModel, FracturedModel
    and DeformedModel). lit_parts: its block models' mesh parts in the slot (each "{group}-{slot}"; the slot's own name is
    added); slot: LIT, or the block's own glow's; lit_material: what lights them (None: the game's light-bulb glow; else an
    emissive material, lit_glow()'s). colour: the light's starting colour (linear RGB, as the menu's); glow: its lit parts'
    brightness for each unit of the light's (None: the small Interior Light's own, light_range); brightness: the light's
    starting brightness (None: the mod's turrets', ftblock.START_BRIGHTNESS); toggle: with the toggle with the grid's
    lights. Each document gains the Game2 bundle (the light's object builders are the game's types). Returns the light's
    {"start": its starting brightness, "top": its highest, "glow": its glow}."""
    def manip(name):
        if name not in docs:
            raise Fail(f"{name} isn't among the block's copies (light_copies() in its COPIES?)")
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    if any(not p.endswith("-" + slot) for p in lit_parts):
        raise Fail(f"lit parts must be in the {slot} slot: {[p for p in lit_parts if not p.endswith('-' + slot)]}")
    top, _, own_glow = light_range(vanilla)
    start = START_BRIGHTNESS if brightness is None else brightness
    glow = own_glow if glow is None else glow
    manip(f"{stem}_PointLightDefinition.partialdef")["MaxLightBrightness"] = top

    # the swap: the block's own models, their lit parts in the game's light-bulb glow while it works
    sw = manip(f"{stem}_ColoringMaterialSwapperDefinition.partialdef")
    sw["WorkingReplacementModels"]["Added"] = ["{G}" + model_ids[k] for k in ("BaseModel", "FracturedModel", "DeformedModel")]
    lit = sw["WorkingReplacementsMeshParts"]["ModifiedKeys"][0]["$Value"]
    if lit != LIT_MATERIAL:
        raise Fail(f"the Interior Light's swap lights its glow with {lit} now, not {LIT_MATERIAL}: look at tools/ftlight.py")
    lit = lit_material or lit
    sw["WorkingReplacementsMeshParts"]["ModifiedKeys"] = [{"$Key": x, "$Value": lit} for x in [slot] + sorted(set(lit_parts))]
    sw["BrightnessMultiplier"] = glow

    # the compositions: the light's components under the tags the game's point lights give them (server: the light,
    # its toggle; client: the light, the swap, its render if asked; the turret has its render adapter already)
    sc = manip(f"{stem}_ServerComposition.partialdef")
    keyed_insert(sc["Components"], LIGHT_KEY, {"Definition": ids["PointLight"], "Type": POINT_LIGHT_TYPE})
    if toggle:
        keyed_insert(sc["Components"], TOGGLE_KEY, {"Definition": None, "Type": TOGGLE_TYPE})
    tag_slots(sc, [("LightComponent", LIGHT_KEY)] + ([("ToggleWithLightsServerComponent", TOGGLE_KEY)] if toggle else []))
    cc = manip(f"{stem}_ClientComposition.partialdef")
    keyed_insert(cc["Components"], LIGHT_KEY, {"Definition": ids["PointLight"], "Type": POINT_LIGHT_TYPE})
    if render:
        keyed_insert(cc["Components"], RENDER_KEY, {"Definition": POINT_LIGHT_RENDER, "Type": RENDER_TYPE})
    keyed_insert(cc["Components"], SWAPPER_KEY, {"Definition": ids["Swapper"], "Type": SWAPPER_TYPE})
    tag_slots(cc, [("LightComponent", LIGHT_KEY)] + ([("LightRenderComponent", RENDER_KEY)] if render else []))

    # the prefabs: the light's starting colour and brightness (the toggle with the grid's lights off)
    light_ob = {"$Type": LIGHT_OB, "LightBrightness": start, "LightColor": {"X": colour[0], "Y": colour[1], "Z": colour[2], "W": 1}}
    toggle_ob = {"$Type": TOGGLE_OB, "CockpitControl": False}
    client = [(LIGHT_KEY, light_ob)] + ([(RENDER_KEY, None)] if render else []) + [(SWAPPER_KEY, None)]
    for name, extra in ((f"{stem}_Server.partialdef", [(LIGHT_KEY, light_ob)] + ([(TOGGLE_KEY, toggle_ob)] if toggle else [])),
                        (f"{stem}_Client.partialdef", client)):
        doc = docs[name][0]
        ent = manip(name)["_entity"]
        ob = ent.get("ObjectBuilders")
        if ob is None:   # (none of its own: its base's keys, and ours after them)
            ob = ent["ObjectBuilders"] = {"$DeltaEncoded": True, "Keys": object_builder_keys(vanilla, doc), "Changed": [], "Removed": []}
        for k, v in extra:
            keyed_insert(ob, k, v)
    for name in (f"{stem}_{k}.partialdef" for k in ("PointLightDefinition", "ColoringMaterialSwapperDefinition", "ServerComposition",
                                                     "ClientComposition", "Server", "Client")):   # (the documents it touched)
        doc = docs[name][0]
        doc["$Bundles"].setdefault("Game2", doc["$Bundles"]["VRage"])
    return {"start": start, "top": top, "glow": glow}
