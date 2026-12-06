"""Shared helpers for the mod's turret blocks, copied from the game's 2.5 m Rocket Turret: the game's materials they
use, the light parts a block gains (the small Interior Light's), compositions' and prefabs' deltas, a turning part's own
spinning part (write_orb) and turning parts spinning while the block works (spin_while_working). The turrets and
ftlight.py use them."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import Fail, meta, put, read_json, to_json  # noqa: E402
from turretbase import by_guid  # noqa: E402

GYRO = "Blocks/Gyroscopes/Gyroscopes/50"   # the game's small gyroscope: its sphere (Subparts/Gyroscope50_S3*) is the orb's
PAINT_GUN = "CharacterTools/PaintGun"      # its canisters' spin definition (with the variable speed the orbs use)
ORB_SPIN, ORB_SPIN_FAST = 90, 540          # the orb's spin, degrees a second: working, and while the beam holds (the gun's)
ORB_SPINUP, ORB_SPINDOWN = 360, 180        # how fast it speeds up and slows down (degrees a second, a second)
IDLE_SLOW = 10_000_000   # its idle wander's speed divided by this (the game's turrets: 4): so slow its head stays put

# the gyroscopes' animation controller (its key and type as their compositions have it), and the turret's fixed-weapon
# animator it replaces (its key in the turret's template, Templates/Blocks/Breakable/RocketTurret_ClientComposition)
ANIMATION_KEY = "bac92e12-5b47-43d9-9280-ee26b3e40bbc"
ANIMATION_TYPE = "Game2:Keen.Game2.Simulation.GameSystems.RigidAnimations.FunctionalBlockAnimationControllerComponent"
FIXED_ANIMATOR = ("fcfdac74-3e73-4a46-96cd-055e9eac00b2", "FixedProjectileWeaponAnimatorComponent")

LIGHT = "Blocks/Lights/Interior/50"
# the game's models whose materials ours use (their slot names -> the game's material ids)
MATERIAL_SOURCES = [
    "Blocks/RocketTurret/250/Models/NonFractured/Base/RocketTurret250_Base.model",
    "Blocks/RocketTurret/250/Models/NonFractured/S2/RocketTurret250_S2.model",
    "Blocks/RocketTurret/600/Models/NonFractured/Base/RocketTurret600_Base.model",
    "Blocks/RocketTurret/600/Models/NonFractured/S2/RocketTurret600_S2.model",
    "Blocks/Lights/Interior/50/Models/NonFractured/InteriorLight.model",
    "Blocks/CablesSet/Straight/250/Models/NonFractured/CablesStraight250.model",
    "Blocks/Gyroscopes/Gyroscopes/50/Models/NonFractured/S3 - Sphere/Gyroscope50_S3_Sphere.model",
]
PAINTED = ("PaintedMetalColorable", "PaintedMetalDarker", "PaintedMetalGrey")
METAL = ("Chrome", "Copper", "BrushedMetal")
LATE = ("Terminal", "WindowGlass", "EmissiveColorable", "EmissiveWhite", "GravityGlow", "AtlasDecal_Parts01", "CameraLens", "CameraGlass")   # (put in late as
#                                                                          the block goes up)
# the light components the turret gains (their keys and types as the game's point lights have them: Templates/Blocks/
# Breakable/Lights(Point)_ServerComposition and _ClientComposition)
LIGHT_KEY, TOGGLE_KEY, RENDER_KEY, SWAPPER_KEY = ("569ce990-cb2b-47a0-abdd-19c462773bae", "00daada0-495a-46d5-8e4a-8156e4d63db6",
                                                  "a2aac52e-4be7-4158-80ae-6a36c3ad546e", "1bb0bc9a-352f-434f-85bb-8f141bb14bf0")
POINT_LIGHT_TYPE = "Game2:Keen.Game2.Simulation.WorldObjects.Shared.Visuals.Lights.Point.PointLightComponent"
TOGGLE_TYPE = "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.Lights.ToggleWithLightsServerComponent"
RENDER_TYPE = "Game2:Keen.Game2.Client.WorldObjects.Shared.Render.Lights.PointLightRenderComponent"
SWAPPER_TYPE = "Game2:Keen.Game2.Client.WorldObjects.CubeBlocks.Render.ColoringMaterialSwapperComponent"
POINT_LIGHT_RENDER = "13368fb5-87b5-4441-9c11-ffb99e0834d9"   # the game's point light render definition
# the mod's turrets' lights as they are built: this bright on their light menu's slider (the user: "place all
# of our turrets at around 7 brightness on the light slider when they are built"; the small Interior Light's own start,
# 60 (light_range), before)
START_BRIGHTNESS = 7


def light_range(vanilla: Path) -> tuple:
    """The mod's turrets' and teleporters' lights: the game's small (0.5 m) Interior Light's (the user: "lets
    also change the turrets and both teleporter lights to use the small interior light glow and brightness sliders, I
    think the spotlights might be too bright"; before, the small Spotlight's 200 up to 400, glow x2.25, and the 2.5 m
    Spotlight's 300 up to 700 on the Teleporter). Returns its (top, start, glow): its brightness slider's top (its point
    light's MaxLightBrightness, 100), the brightness it starts at (its prefab's LightBrightness, 60) and its glowing
    parts' brightness for each unit of the light's (its lit-material swap's BrightnessMultiplier, 2)."""
    top = read_json(vanilla / LIGHT / "InteriorLight50_PointLightDefinition.partialdef")["$Value"]["Manipulator"].get("MaxLightBrightness")
    start = found(read_json(vanilla / LIGHT / "InteriorLight50_Server.partialdef"), "LightBrightness")
    glow = read_json(vanilla / LIGHT / "InteriorLight50_ColoringMaterialSwapperDefinition.partialdef")["$Value"]["Manipulator"].get("BrightnessMultiplier")
    if not top or start is None or not glow:
        raise Fail(f"the game's small Interior Light ({LIGHT}) has no brightness range or glow any more: look at light_range()")
    return top, start, glow


def found(o, key):
    """The first value of key anywhere in a document."""
    if isinstance(o, dict):
        if key in o:
            return o[key]
        o = list(o.values())
    if isinstance(o, list):
        for x in o:
            v = found(x, key)
            if v is not None:
                return v
    return None


def keyed_insert(delta, key, value):
    """A keyed list's delta with one more entry, inserted at its end."""
    if key in delta["Keys"]:
        raise Fail(f"{key} is already in the list")
    delta["Keys"].append(key)
    delta["Changed"].append({"Kind": "Insert", "Index": len(delta["Keys"]) - 1, "Value": value})


def tag_slots(m, slots):
    """A composition's tag slots (a dictionary's delta), with these added."""
    ts = m.setdefault("TagSlots", {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": []})
    ts["ModifiedKeys"] += [{"$Key": k, "$Value": v} for k, v in slots]


def remove_inherited(delta, key):
    """A keyed list's delta without one of its base's entries: its key out of the list and named in Removed (the changes
    after it move down one), as the game's own copies drop what they don't want."""
    if key not in delta["Keys"]:
        raise Fail(f"{key} isn't in the list")
    i = delta["Keys"].index(key)
    if any(c["Index"] == i for c in delta["Changed"]):
        raise Fail(f"{key} is changed here, not only its base's")
    delta["Keys"].pop(i)
    delta["Changed"] = [dict(c, Index=c["Index"] - (c["Index"] > i)) for c in delta["Changed"]]
    delta.setdefault("Removed", []).append(key)


def child_of(o, definition):
    """The child entity (in a prefab's hierarchy, at any depth) made from a composite."""
    if isinstance(o, dict):
        if o.get("Definition") == definition and "ObjectBuilders" in o:
            return o
        o = list(o.values())
    if isinstance(o, list):
        for x in o:
            c = child_of(x, definition)
            if c is not None:
                return c
    return None


def write_orb(vanilla: Path, assets: Path, lay: dict, model: str, ids: dict, stem: str = "TurretOrb", name: str = "Orb",
              place: str = "orb", keys: tuple = ("OrbModelComp", "OrbSpin", "OrbComp"),
              spin: tuple = (ORB_SPIN, ORB_SPIN_FAST, ORB_SPINUP, ORB_SPINDOWN)) -> dict:
    """The orb as a part of the head's own, as the game's small gyroscope's sphere is the gyroscope's (Subparts/
    Gyroscope50_S3: a composite of its hierarchy, its place, its render, its model and the game's infinite rotation): its
    model component (ours), its spin (about its axle, the beam's line; at its variable speed's far end while the beam
    holds: the paint gun's canisters' spin definition, as the gun's orb, which has that speed), its composite. Returns the
    child entity for the head's hierarchy (the gyroscope's sphere's, ours: at the head's elevation axis).
    Any turret's spinning part the same way (the Ion Cannon's oculus): stem its files', name its entity's,
    place the layout's key for where it sits in the head's space (and place + "_axis" for its axle), keys its ids' keys
    in ids (model component, spin, composite), spin its speeds (degrees a second: working, fast; speeding up, slowing)."""
    gyro = vanilla / GYRO / "Subparts"
    k_model, k_spin, k_comp = keys
    turn, fast, up, down = spin

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
    mc = read_json(gyro / "S3_ModelComponentDefinition.def")
    mc["$Value"].update({"Guid": ids[k_model], "Model": "{G}" + model, "Dummies": []})
    put_def(f"{stem}_ModelComponentDefinition.def", mc, ids[k_model])
    rotation = read_json(vanilla / PAINT_GUN / "PaintGun_FrontCanister_Client_InfiniteRotationAnimationDefinition.def")
    rotation["$Value"].update({"Guid": ids[k_spin], "RotationAxis": dict(zip("XYZ", lay[place + "_axis"])), "AngularSpeed": turn,
                               "AngularSpeedup": up, "AngularSlowdown": down, "VariableAngularInterpolatedSpeed": fast})
    put_def(f"{stem}_SpinDefinition.def", rotation, ids[k_spin])
    comp = read_json(gyro / "Gyroscope50_S3.def")
    v = comp["$Value"]
    sphere = v["Guid"]
    kinds = {c["Value"]["Type"].rsplit(".", 1)[-1]: c["Value"] for c in v["Components"]}
    if not {"ModelComponent", "ModelRenderComponent", "ParentRenderAdapterComponent", "InfiniteRotationAnimationComponent"} <= set(kinds):
        raise Fail("the gyroscope's sphere isn't as it was (its model, render and spin: Gyroscope50_S3.def)")
    kinds["ModelComponent"]["Definition"] = ids[k_model]
    kinds["InfiniteRotationAnimationComponent"]["Definition"] = ids[k_spin]
    v["Guid"] = ids[k_comp]
    put_def(f"{stem}_Composite.def", comp, ids[k_comp])
    child = child_of(read_json(gyro / "Gyroscope50_Subparts.def"), sphere)
    if child is None:
        raise Fail("the gyroscope's subparts aren't as they were (its sphere's child entity: Gyroscope50_Subparts.def)")
    child = json.loads(json.dumps(child))
    child.update({"$ObjectId": 1, "Definition": ids[k_comp], "DebugName": name})   # (the head is 0)
    placed = False
    for ob in child["ObjectBuilders"]:
        val = ob.get("Value")
        if isinstance(val, dict) and val.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
            val["TransformWithEulerHint"]["Transform"].update({"Position": dict(zip("XYZ", lay[place])), "Orientation": {"X": 0, "Y": 0, "Z": 0, "W": 1}})
            val["TransformWithEulerHint"]["EulerHint"] = {"X": 0, "Y": 0, "Z": 0}
            placed = True
        elif isinstance(val, dict) and val.get("$Type", "").endswith("HierarchyComponentObjectBuilder"):
            val["Children"] = []
    if not placed:
        raise Fail("the gyroscope's sphere has no place of its own (a child transform) any more")
    return child


def slide_child(vanilla: Path, assets: Path, stem: str, model: str, ids: tuple, object_id: int, translation, speed: float) -> dict:
    """A child entity (of the head) showing a model where its parent is that slides by translation (its parent's space, game
    axes) at speed m/s while its controller is on, and back at the same speed when it's off (the game's translation
    animation, as the warheads' parts slide: the Plasma Artillery's barrel's front half slid back so while it fired under the
    turret's fixed-weapon animator, seen in game; unused since its glass barrel). The game's small gyroscope's
    sphere's composite with the translation
    in place of its spin ({stem}_ModelComponentDefinition.def, {stem}_SlideDefinition.def, {stem}_Composite.def). ids:
    (model component, translation, composite). Returns the child entity (its hierarchy empty, for its own children)."""
    gyro = vanilla / GYRO / "Subparts"
    mc_id, slide_id, comp_id = ids

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
    mc = read_json(gyro / "S3_ModelComponentDefinition.def")
    mc["$Value"].update({"Guid": mc_id, "Model": "{G}" + model, "Dummies": []})
    put_def(f"{stem}_ModelComponentDefinition.def", mc, mc_id)
    put_def(f"{stem}_SlideDefinition.def", {
        "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.1401"},
        "$Type": "VRage:Keen.VRage.Core.Game.GameSystems.RigidAnimations.TranslationAnimationDefinitionObjectBuilder",
        "$Value": {"Guid": slide_id, "Speed": speed, "Translation": dict(zip("XYZ", translation))}}, slide_id)
    comp = read_json(gyro / "Gyroscope50_S3.def")
    v = comp["$Value"]
    sphere = v["Guid"]
    kinds = {c["Value"]["Type"].rsplit(".", 1)[-1]: c["Value"] for c in v["Components"]}
    if not {"ModelComponent", "InfiniteRotationAnimationComponent"} <= set(kinds):
        raise Fail("the gyroscope's sphere isn't as it was (its model and spin: Gyroscope50_S3.def)")
    kinds["ModelComponent"]["Definition"] = mc_id
    spin = kinds["InfiniteRotationAnimationComponent"]
    spin.update({"Definition": slide_id, "Type": spin["Type"].replace("InfiniteRotationAnimationComponent", "TranslationAnimationComponent")})
    v["Guid"] = comp_id
    put_def(f"{stem}_Composite.def", comp, comp_id)
    child = child_of(read_json(gyro / "Gyroscope50_Subparts.def"), sphere)
    if child is None:
        raise Fail("the gyroscope's subparts aren't as they were (its sphere's child entity: Gyroscope50_Subparts.def)")
    child = json.loads(json.dumps(child))
    child.update({"$ObjectId": object_id, "Definition": comp_id, "DebugName": stem})
    placed = False
    for ob in child["ObjectBuilders"]:
        val = ob.get("Value")
        if isinstance(val, dict) and val.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
            val["TransformWithEulerHint"]["Transform"].update({"Position": {"X": 0, "Y": 0, "Z": 0}, "Orientation": {"X": 0, "Y": 0, "Z": 0, "W": 1}})
            val["TransformWithEulerHint"]["EulerHint"] = {"X": 0, "Y": 0, "Z": 0}
            placed = True
        elif isinstance(val, dict) and val.get("$Type", "").endswith("HierarchyComponentObjectBuilder"):
            val["Children"] = []
    if not placed:
        raise Fail("the gyroscope's sphere has no place of its own (a child transform) any more")
    return child


def undrawn(vanilla: Path, composite_doc: dict, prefab_obs) -> str:
    """A turret head's part (the 2.5 m Rocket Turret's S1 or S2) that keeps its model (its dummies: the turret view; its precise
    collider: what's hit and picked) but doesn't draw it: its model render out of its composite (composite_doc: the whole
    document, a full one or a delta on the game's) and out of its prefab's object builders (prefab_obs: its entity's, a list or
    a delta). A painted child draws it instead (look_child, the user chose "Paint heads like the base": a turret head
    drawn as the Rocket Turret's ignores the block's paint, the Interior Turret's draws in it). Returns the render's key."""
    v = composite_doc["$Value"]
    m = v.get("Manipulator") or v
    comps = m["Components"]
    if isinstance(comps, list):
        keys = [c["Key"] for c in comps if c["Value"].get("Type", "").endswith(".ModelRenderComponent")]
        if len(keys) != 1:
            raise Fail(f"a turret head's composite ({v.get('Guid')}) has no one model render")
        key = keys[0]
        m["Components"] = [c for c in comps if c["Key"] != key]
        m["TagSlots"] = [s for s in m.get("TagSlots", []) if s.get("$Value") != key]
    else:
        base = None
        for folder in ("Templates", "Blocks"):
            try:
                base = by_guid(vanilla / folder, v["BaseDefinition"])["$Value"]
                break
            except Fail:
                continue
        keys = [c["Key"] for c in (base or {}).get("Components", []) if c["Value"].get("Type", "").endswith(".ModelRenderComponent")
                and c["Key"] in comps["Keys"]]
        if len(keys) != 1:
            raise Fail(f"a turret head's composite ({v.get('Guid')}): no one model render in its base ({v.get('BaseDefinition')})")
        key = keys[0]
        remove_inherited(comps, key)
        ts = m.setdefault("TagSlots", {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": []})
        ts["ModifiedKeys"] = [x for x in ts.get("ModifiedKeys", []) if x.get("$Value") != key]
        ts.setdefault("RemovedKeys", []).extend(s["$Key"] for s in base.get("TagSlots", []) if s.get("$Value") == key)
    if isinstance(prefab_obs, list):
        prefab_obs[:] = [o for o in prefab_obs if o.get("Key") != key]
    elif key in prefab_obs.get("Keys", []):
        remove_inherited(prefab_obs, key)
    return key


def look_child(vanilla: Path, assets: Path, shared: dict, stem: str, model_file: Path, ids: tuple, object_id: int, unlock=None) -> dict:
    """The child drawing a turret head's part (undrawn) in the block's paint: the part's .model copied (paint.painted_copy:
    its grey panels the paintable ones) as {stem}.model, a still child in the block's paint (static_child). ids: (the copy's
    model, its model component, its composite). Returns the child entity."""
    import paint
    model, mc_id, comp_id = ids
    paint.painted_copy(model_file, assets / f"{stem}.model", model, shared, unlock)
    return static_child(vanilla, assets, stem, model, (mc_id, comp_id), object_id, painted=True)


def hierarchy_of(entity: dict) -> dict:
    """A child entity's own hierarchy object builder (where its children go)."""
    hs = [ob["Value"] for ob in entity["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
          and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(hs) != 1:
        raise Fail(f"{entity.get('DebugName')} has no hierarchy of its own for its children")
    return hs[0]


def spin_while_working(vanilla: Path, docs: dict, stem: str):
    """A turret copied from the game's 2.5 m Rocket Turret whose turning parts' own parts spin while it works (on and
    powered), as a gyroscope's sphere does (the Ion Cannon's oculus): the gyroscopes' animation controller in both its compositions (as theirs) in place of the turret's
    fixed-weapon animator, which lets the turret's parts move only while it fires; its prefabs likewise (the animator's
    object builder gone, the controller's added). docs: {our file: (its document, its id's key)}: its copies, read and
    ids swapped, not yet written (any light grafted first: ftlight.graft_light)."""
    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d
    sc = manip(f"{stem}_ServerComposition.partialdef")
    cc = manip(f"{stem}_ClientComposition.partialdef")
    remove_inherited(cc["Components"], FIXED_ANIMATOR[0])
    ts = cc.setdefault("TagSlots", {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": []})
    ts["ModifiedKeys"] = [x for x in ts.get("ModifiedKeys", []) if x["$Key"] != FIXED_ANIMATOR[1]]
    ts.setdefault("RemovedKeys", []).append(FIXED_ANIMATOR[1])
    for comp in (sc, cc):
        keyed_insert(comp["Components"], ANIMATION_KEY, {"Definition": None, "Type": ANIMATION_TYPE})
        tag_slots(comp, [("FunctionalBlockAnimationControllerComponent", ANIMATION_KEY)])
    for name in (f"{stem}_Server.partialdef", f"{stem}_Client.partialdef"):
        doc = docs[name][0]
        ent = manip(name)["_entity"]
        ob = ent.get("ObjectBuilders")
        if ob is None:   # (none of its own: its base's keys, and ours after them)
            ob = ent["ObjectBuilders"] = {"$DeltaEncoded": True, "Keys": object_builder_keys(vanilla, doc), "Changed": [], "Removed": []}
        if FIXED_ANIMATOR[0] in ob["Keys"]:   # (the fixed-weapon animator's, gone with it)
            remove_inherited(ob, FIXED_ANIMATOR[0])
        keyed_insert(ob, ANIMATION_KEY, None)


def object_builder_keys(vanilla: Path, prefab_doc: dict) -> list:
    """A prefab's component object builders' keys, in order: its own delta's, or (none of its own) its base's."""
    v = prefab_doc["$Value"]
    ob = (v.get("Manipulator") or v).get("_entity", {}).get("ObjectBuilders")
    if ob and ob.get("Keys"):
        return list(ob["Keys"])
    base = v.get("BaseDefinition")
    if not base:
        raise Fail("a prefab with no object builders in its chain")
    for folder in ("Templates", "Blocks"):
        try:
            return object_builder_keys(vanilla, by_guid(vanilla / folder, base))
        except Fail:
            continue
    raise Fail(f"prefab {base} not found")


# ---- glow without a script (L.A.S.E.R): each glowing part shows in one
# colour of its own, always (the game's light swap reaches a block's own model only, never its turning parts)
GLOW_SOURCE = "EmissiveGreen"   # the game's green glow (BlockMaterials): a colour's material is a copy, its colour a PNG
GLOW_STRENGTH = 80              # the glow's emissivity: the game's own glows' (EmissiveGreen, EmissiveWhite: 80)


def srgb_of(linear) -> tuple:
    """A linear colour (the light menu's, 0..1) in sRGB 0..255, at full strength (its brightest channel 255)."""
    top = max(max(linear), 1e-6)

    def enc(c):
        c = max(0.0, c / top)
        return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return tuple(int(round(255 * enc(c))) for c in linear[:3])


def glow_material(vanilla: Path, assets: Path, stem: str, ids: tuple, srgb: tuple, emissivity: float, painted=None) -> str:
    """A glow material in one colour: the game's green glow with its colour texture a PNG of srgb (or painted: its width, height
    and RGBA pixels), emissivity bright ({stem}.png, {stem}_cm.comptex, {stem}.def). ids: (image, texture, material). Returns
    the material's id."""
    from ftpng import write_png
    image, texture, material = ids
    folder = vanilla / "BlockMaterials"
    mat = read_json(folder / f"{GLOW_SOURCE}.def")
    cm = read_json(folder / GLOW_SOURCE / f"{GLOW_SOURCE}_cm.comptex")
    sources = cm["$Value"]["PresetModel"]["TextureSourceModels"]
    picture = next((s["Texture"] for s in sources if s.get("Texture")), None)
    if not picture:
        raise Fail(f"the game's green glow isn't as it was (BlockMaterials/{GLOW_SOURCE}: its colour texture)")
    png = assets / f"{stem}.png"
    write_png(png, *(painted or (16, 16, [tuple(srgb) + (255,)] * 256)))
    meta(png, image)
    for s in sources:
        if s.get("Texture") == picture:
            s["Texture"] = "{G}" + image
    put(assets / f"{stem}_cm.comptex", to_json(cm))
    meta(assets / f"{stem}_cm.comptex", texture)
    mat["$Value"].update({"Guid": material, "ColorMetalTexture": "{G}" + texture, "EmissivityMultiplier": emissivity})
    put(assets / f"{stem}.def", to_json(mat))
    meta(assets / f"{stem}.def", material)
    return material


def static_child(vanilla: Path, assets: Path, stem: str, model: str, ids: tuple, object_id: int, painted: bool = False) -> dict:
    """A child entity (of the head, or of a part of its) showing a model where its parent is, still: the game's small
    gyroscope's sphere's composite without its spin ({stem}_ModelComponentDefinition.def, {stem}_Composite.def). ids:
    (model component, composite). painted: drawn in the block's paint, as the pistons' moving parts are (tools/paint.py).
    Returns the child entity."""
    gyro = vanilla / GYRO / "Subparts"
    mc_id, comp_id = ids
    if painted:
        import paint
        mc = paint.block_model(vanilla, mc_id, "{G}" + model)
    else:
        mc = read_json(gyro / "S3_ModelComponentDefinition.def")
        mc["$Value"].update({"Guid": mc_id, "Model": "{G}" + model, "Dummies": []})
    put(assets / f"{stem}_ModelComponentDefinition.def", to_json(mc))
    meta(assets / f"{stem}_ModelComponentDefinition.def", mc_id)
    comp = read_json(gyro / "Gyroscope50_S3.def")
    v = comp["$Value"]
    sphere = v["Guid"]
    kinds = {c["Value"]["Type"].rsplit(".", 1)[-1]: c for c in v["Components"]}
    if "InfiniteRotationAnimationComponent" not in kinds or "ModelComponent" not in kinds:
        raise Fail("the gyroscope's sphere isn't as it was (its model and spin: Gyroscope50_S3.def)")
    spin_key = kinds["InfiniteRotationAnimationComponent"]["Key"]
    v["Components"] = [c for c in v["Components"] if c["Key"] != spin_key]
    v["TagSlots"] = [s for s in v.get("TagSlots", []) if s.get("$Value") != spin_key]
    kinds["ModelComponent"]["Value"]["Definition"] = mc_id
    v["Guid"] = comp_id
    if painted:
        import paint
        paint.follow(comp, mc_id)
    put(assets / f"{stem}_Composite.def", to_json(comp))
    meta(assets / f"{stem}_Composite.def", comp_id)
    child = child_of(read_json(gyro / "Gyroscope50_Subparts.def"), sphere)
    if child is None:
        raise Fail("the gyroscope's subparts aren't as they were (its sphere's child entity: Gyroscope50_Subparts.def)")
    child = json.loads(json.dumps(child))
    child["ObjectBuilders"] = [ob for ob in child["ObjectBuilders"] if ob["Key"] != spin_key]
    child.update({"$ObjectId": object_id, "Definition": comp_id, "DebugName": stem})
    placed = False
    for ob in child["ObjectBuilders"]:
        val = ob.get("Value")
        if isinstance(val, dict) and val.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
            val["TransformWithEulerHint"]["Transform"].update({"Position": {"X": 0, "Y": 0, "Z": 0}, "Orientation": {"X": 0, "Y": 0, "Z": 0, "W": 1}})
            val["TransformWithEulerHint"]["EulerHint"] = {"X": 0, "Y": 0, "Z": 0}
            placed = True
        elif isinstance(val, dict) and val.get("$Type", "").endswith("HierarchyComponentObjectBuilder"):
            val["Children"] = []
    if not placed:
        raise Fail("the gyroscope's sphere has no place of its own (a child transform) any more")
    return child


WELDER_MODEL = "Blocks/Welder/350/Welder350_BlockModelDefinition.partialdef"   # (the 5 m stands' welder: its side ports' dummies)


def welder_side_ports(vanilla, places, moved):
    """The game's small ship welder's side port dummies (ConveyorLeft, ConveyorRight: small ports, their highlight sections the
    forged port meshes' SECTION) moved to places {name: its face's middle (Blender)}, on the stand's piece: [(name, dummy)]."""
    wm = read_json(vanilla / WELDER_MODEL)["$Value"]["Manipulator"]
    theirs = {c["Value"]["Name"]: c["Value"] for c in wm["Dummies"]["Changed"]}
    out = []
    for name, pos in places.items():
        d = theirs.get(name)
        if not d or (d.get("HighlightSection") or {}).get("Id") != name or d.get("Type") != "29d45e5b-2ddf-4ba5-9031-885260550947":
            raise Fail(f"the game's welder's {name} port dummy isn't as it was ({WELDER_MODEL})")
        out.append((name, moved(d, tuple(pos), "Fracture_01")))
    return out
