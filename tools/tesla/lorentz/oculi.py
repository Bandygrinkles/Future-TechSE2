"""The Lorentz Cannon's oculi (the user: "the front inside of the barrels of the lorentz cannon could we hollow
them out a bit; add more fine details to the inside so they don't look flat, like an oculus that spins with an array of
electrodes on it, in the flower of life pattern that lights up, similarly to the plasma cannon").

A part of the block's own, as the game's small gyroscope's spinning parts are (Blocks/Gyroscopes/Gyroscopes/50: a
ConditionalSubParts part the game adds at the block's dummy of its type once the block works): its root (the gatling's
barrel part's: a hierarchy and a place) holds four oculi, one in each barrel's socket (the forge's layout "eyes"), each the
gyroscope's sphere's composite with our model (the Plasma Cannon's lit Flower of Life, forged with the cannon) spinning
about its barrel while the block works (the gyroscopes' animation controller, in both its compositions), drawn in the
block's paint (paint.py): its petals light up in the paint colour. The broken models' still copies are hidden while they're
there.
firing (the small Laser Cannon; the user's rule: oculi still at rest, spinning only while their gun fires): the
Gatling Cannon's fixed-weapon animator on the block's client instead of the gyroscopes' controller: the oculi spin (faster,
FIRING_SPIN) only while it fires."""
import json
from pathlib import Path

from modtools import Fail, read_json
from turretbase import by_guid

import paint

GYRO = Path("Blocks/Gyroscopes/Gyroscopes/50")
GATLING_PART = Path("Blocks/GatlingCannon/GatlingCannon/200/Subpart")
PAINT_GUN_SPIN = Path("CharacterTools/PaintGun/PaintGun_FrontCanister_Client_InfiniteRotationAnimationDefinition.def")
# the gyroscope's keys for its part and its animation controller (as its compositions and prefabs have them)
PART_KEY = "05d0b6a8-785d-4817-9e63-2826c675df5b"
PART_TYPE = "Game2:Keen.Game2.Client.WorldObjects.CubeBlocks.Effects.ConditionalSubPartsComponent"
ANIMATION_KEY = "bac92e12-5b47-43d9-9280-ee26b3e40bbc"
ANIMATION_TYPE = "Game2:Keen.Game2.Simulation.GameSystems.RigidAnimations.FunctionalBlockAnimationControllerComponent"
SPIN = (240, 240, 120)   # degrees a second while it works; speeding up, slowing down (degrees a second, a second)
# (firing: the Gatling Cannon's fixed-weapon animator, its key and type in its client composition and prefab; it runs the
# spins of the parts below the block only while it fires)
FIRE_ANIMATOR = ("76b2c32d-d7df-4ac9-a09a-eab280142633", "Game2:Keen.Game2.Client.WorldObjects.Weapons.FixedProjectileWeaponAnimatorComponent")
FIRING_SPIN = (720, 720, 240)   # while it fires (the fixed guns' oculi's: tools/fixed/make_fixed_guns.py SPIN)


def keyed_insert(delta, key, value):
    """A keyed list's delta with one more entry, inserted at its end."""
    if not isinstance(delta, dict) or "Keys" not in delta:
        raise Fail("a list to add to isn't a keyed list's delta")
    if key in delta["Keys"]:
        raise Fail(f"{key} is already in the list")
    delta["Keys"].append(key)
    delta["Changed"].append({"Kind": "Insert", "Index": len(delta["Keys"]) - 1, "Value": value})


def tag_slot(m, key, value):
    """A composition's tag slots (a dictionary's delta) with one more."""
    ts = m.get("TagSlots")
    if ts is None:
        ts = m["TagSlots"] = {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": []}
    ts.setdefault("ModifiedKeys", []).append({"$Key": key, "$Value": value})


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


def write(vanilla: Path, docs: dict, put_def, S, lay: dict, eye_model: str, stem: str = "LorentzCannon", firing: bool = False) -> dict:
    """The oculi's definitions (put_def), and the block's copies (docs: {our file: (its document, its id's key)}, read and
    ids swapped, not yet written) given the part and the animation controller. eye_model: the oculus's model's id; S: the
    block's ids. Returns {"dummy": the dummy type to put where the part goes (the block's middle), ...}."""
    ids = {k: S("oculi:" + k) for k in ("Dummy", "Spin", "EyeModelComp", "EyeComp", "RootComp", "Prefab", "Part")}

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d
    gyro = vanilla / GYRO
    # where the part goes: a dummy type of its own (the gyroscope's)
    dt = read_json(gyro / "Gyroscope50_SubParts_DummyTypeDefinition.def")
    dt["$Value"]["Guid"] = ids["Dummy"]
    put_def(f"{stem}_OculiDummy.def", dt, ids["Dummy"])
    # their spin (the paint gun's canisters' definition) about their barrels (the part's Z)
    spin = read_json(vanilla / PAINT_GUN_SPIN)
    if not {"RotationAxis", "AngularSpeed", "AngularSpeedup", "AngularSlowdown"} <= set(spin["$Value"]):
        raise Fail(f"the paint gun's spin isn't as it was ({PAINT_GUN_SPIN})")
    turn, up, down = FIRING_SPIN if firing else SPIN
    spin["$Value"].update({"Guid": ids["Spin"], "RotationAxis": {"X": 0, "Y": 0, "Z": 1}, "AngularSpeed": turn, "AngularSpeedup": up,
                           "AngularSlowdown": down})
    put_def(f"{stem}_Eye_SpinDefinition.def", spin, ids["Spin"])
    # each oculus: its model a block's moving part's, its composite the gyroscope's sphere's (its hierarchy, place, render,
    # model, spin), drawn in the block's paint
    put_def(f"{stem}_Eye_ModelComponentDefinition.def", paint.block_model(vanilla, ids["EyeModelComp"], "{G}" + eye_model), ids["EyeModelComp"])
    comp = read_json(gyro / "Subparts" / "Gyroscope50_S3.def")
    v = comp["$Value"]
    sphere = v["Guid"]
    kinds = {c["Value"]["Type"].rsplit(".", 1)[-1]: c["Value"] for c in v["Components"]}
    if not {"ModelComponent", "ModelRenderComponent", "ParentRenderAdapterComponent", "InfiniteRotationAnimationComponent"} <= set(kinds):
        raise Fail("the gyroscope's sphere isn't as it was (its model, render and spin: Gyroscope50_S3.def)")
    kinds["ModelComponent"]["Definition"] = ids["EyeModelComp"]
    kinds["InfiniteRotationAnimationComponent"]["Definition"] = ids["Spin"]
    v["Guid"] = ids["EyeComp"]
    put_def(f"{stem}_Eye_Composite.def", paint.follow(comp, ids["EyeModelComp"]), ids["EyeComp"])
    template = child_of(read_json(gyro / "Subparts" / "Gyroscope50_Subparts.def"), sphere)
    if template is None:
        raise Fail("the gyroscope's parts aren't as they were (its sphere's child entity: Gyroscope50_Subparts.def)")
    children = []
    for i, p in enumerate(lay["eyes"]):
        e = json.loads(json.dumps(template))
        e.update({"$ObjectId": i, "Definition": ids["EyeComp"], "DebugName": f"Eye{i}"})
        placed = False
        for ob in e["ObjectBuilders"]:
            val = ob.get("Value")
            if isinstance(val, dict) and val.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
                val["TransformWithEulerHint"]["Transform"].update({"Position": dict(zip("XYZ", p)), "Orientation": {"X": 0, "Y": 0, "Z": 0, "W": 1}})
                val["TransformWithEulerHint"]["EulerHint"] = {"X": 0, "Y": 0, "Z": 0}
                placed = True
            elif isinstance(val, dict) and val.get("$Type", "").endswith("HierarchyComponentObjectBuilder"):
                val["Children"] = []
        if not placed:
            raise Fail("the gyroscope's sphere has no place of its own (a child transform) any more")
        children.append({"Key": S(f"oculi:child:{i}"), "Value": e})
    # the part: the gatling's barrel part's root (a hierarchy, a place) holding them
    root = read_json(vanilla / GATLING_PART / "GatlingGun200_Subpart_Client_Composite.def")
    theirs = root["$Value"]["Guid"]
    if sorted(c["Value"]["Type"].rsplit(".", 1)[-1] for c in root["$Value"]["Components"]) != ["ChildTransformComponent", "HierarchyComponent"]:
        raise Fail("the gatling's barrel part's root isn't as it was (a hierarchy and a place)")
    root["$Value"]["Guid"] = ids["RootComp"]
    put_def(f"{stem}_Oculi_Root.def", root, ids["RootComp"])
    prefab = read_json(vanilla / GATLING_PART / "GatlingGun200_Subpart_Client.def")
    ent = prefab["$Value"]["_entity"]
    held = [ob["Value"] for ob in ent["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
            and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if ent["Definition"] != theirs or len(held) != 1:
        raise Fail("the gatling's barrel part isn't as it was (its root, its hierarchy)")
    held[0]["Children"] = children
    ent.update({"Definition": ids["RootComp"], "DebugName": "Oculi"})
    prefab["$Value"]["Guid"] = ids["Prefab"]
    put_def(f"{stem}_Oculi.def", prefab, ids["Prefab"])
    # the game adds it at the block's dummy once the block works (the gyroscope's way); the broken models' still oculi hidden
    # while it's there
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    if not hide:
        raise Fail("the broken models have no still oculi to hide (the forge's still copies)")
    part = read_json(gyro / "Gyroscope50_ConditionalSubPartsDefinition.def")
    if not {"SubParts", "MeshPartsToHideWhenActive"} <= set(part["$Value"]):
        raise Fail("the gyroscope's parts definition isn't as it was")
    part["$Value"].update({"Guid": ids["Part"], "SubParts": {ids["Dummy"]: ids["Prefab"]},
                           "MeshPartsToHideWhenActive": [{"Key": S("oculi:hide:" + x), "Value": x} for x in hide]})
    put_def(f"{stem}_ConditionalSubPartsDefinition.def", part, ids["Part"])
    # the block: the part on its client; the gyroscopes' animation controller on both (it spins them while the block works);
    # an object builder (none: null) for each in its prefabs
    cc = manip(f"{stem}_ClientComposition.partialdef")
    keyed_insert(cc["Components"], PART_KEY, {"Definition": ids["Part"], "Type": PART_TYPE})
    tag_slot(cc, "ConditionalSubPartsComponent", PART_KEY)
    if firing:   # (the fixed-weapon animator on its client only, as the Gatling Cannon's; nothing on its server)
        if FIRE_ANIMATOR[0] in cc["Components"]["Keys"]:
            raise Fail(f"{stem}'s client already has a fixed-weapon animator")
        keyed_insert(cc["Components"], FIRE_ANIMATOR[0], {"Definition": None, "Type": FIRE_ANIMATOR[1]})
        tag_slot(cc, "FixedProjectileWeaponAnimatorComponent", FIRE_ANIMATOR[0])
        name = f"{stem}_Client.partialdef"
        ent = manip(name)["_entity"]
        if not (ent.get("ObjectBuilders") or {}).get("Keys"):   # (none of its own: its base's, then ours)
            ent["ObjectBuilders"] = {"$DeltaEncoded": True, "Keys": object_builder_keys(vanilla, docs[name][0]), "Changed": [], "Removed": []}
        for k in (PART_KEY, FIRE_ANIMATOR[0]):
            keyed_insert(ent["ObjectBuilders"], k, None)
        return {"dummy": ids["Dummy"], "part": ids["Part"], "prefab": ids["Prefab"], "hidden": hide}
    for comp_name, prefab_name, keys in ((f"{stem}_ClientComposition.partialdef", f"{stem}_Client.partialdef", (PART_KEY, ANIMATION_KEY)),
                                         (f"{stem}_ServerComposition.partialdef", f"{stem}_Server.partialdef", (ANIMATION_KEY,))):
        c = manip(comp_name)
        keyed_insert(c["Components"], ANIMATION_KEY, {"Definition": None, "Type": ANIMATION_TYPE})
        tag_slot(c, "FunctionalBlockAnimationControllerComponent", ANIMATION_KEY)
        ent = manip(prefab_name)["_entity"]
        if not (ent.get("ObjectBuilders") or {}).get("Keys"):   # (none of its own: its base's, then ours)
            ent["ObjectBuilders"] = {"$DeltaEncoded": True, "Keys": object_builder_keys(vanilla, docs[prefab_name][0]), "Changed": [], "Removed": []}
        for k in keys:
            keyed_insert(ent["ObjectBuilders"], k, None)
    return {"dummy": ids["Dummy"], "part": ids["Part"], "prefab": ids["Prefab"], "hidden": hide}
