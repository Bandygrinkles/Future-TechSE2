#!/usr/bin/env python3
"""Writes the L.A.S.E.R Camera Turret's Mod SDK content (sdkmod/LASER/Assets/CameraTurret) next to its forged models.

The game has no camera block yet (the Mod SDK's Blocks/Camera is a model with no definitions), and the only
script-free view from a block is a turret's: picked on a cockpit's toolbar (AutomatedWeaponBlockToolControllable: it takes
the mouse, toolbar and utility keys and passes the ship's movement keys on), its view looks out from its head and turns
with the mouse. So this is the game's 1.5 m Interior Turret made a 0.5 m camera on a pan-and-tilt mount, with no gun:
- its own ids, models, name, icon and menu entry (Tools, Detectors);
- it never aims by itself (it looks for targets no further than SEEK) and fires nothing: its weapon (the turret needs one)
  has no ammo types and nothing loaded, no sound, no muzzle effect; its inventory takes only ice;
- its view sits just ahead of the lens's glass (the S2 camera dummy; the Interior Turret's own camera, CameraSystem).

Usage: forge it first,
    blender --background --factory-startup --python tools/cameraturret/forge_camera_turret.py -- sdkmod/LASER/Assets/CameraTurret
then
    python tools/cameraturret/make_camera_turret.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from turretbase import quiet_turret_audio  # noqa: E402  (no idle hum: footsteps heard)
from turretbase import (MORE_MATERIALS, UNLOCK_MATERIALS, added, block_space, by_guid, collision_cells, mass_of,  # noqa: E402
                        material_unlock, override, type_of, vec)

S = lambda name: stable_id("camera-turret:" + name)   # noqa: E731  (its ids)
NAME = "Camera Turret (Future Tech)"
DESCRIPTION = " • Pan-and-tilt camera, no gun\n • Pick it on a cockpit's toolbar to look through it"
TURRET = "Blocks/InteriorTurret/150"
ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / "CameraTurret"
CAMERA_SYSTEM = "System/Controller/CameraSystem.def"
SUBCATEGORY = "e6fc0e69-f6d5-4f08-a625-c649ec706ea8" # build menu: Tools, Detectors (the user: "move the camera
#                                                       blocks ... into the tools section"; Weapons, Turrets before)
ORDER = 1                      # its place among that subcategory's groups
SEEK = 1                       # m: how far it looks for targets by itself (so: never)
# its turning: quick and smooth for a camera; it tips 60 degrees down to straight up
TARGETING = {"AzimuthSpeed": 180, "ElevationSpeed": 180, "MinElevation": -60, "MaxElevation": 90, "MaxEngagementRange": SEEK}
WEAPON = {"RoundsPerMinute": 60, "FilterGrid": True}
ICE = "6ae64849-8c10-4341-88da-dbe385cbb3bb"          # the game's ice (OreIce): the one thing its inventory takes
GATLING_AMMO = "a74caed5-d6ff-4b3d-9c6b-2f55bfb16c31"  # (the gatling template's ammo, which the Interior Turret's copy removes)
# the Pilot Camera (the user asked for a camera that steers the ship where it looks; script-free only this): the
# turret control's mouse (its whole turret context: InputKinds.Rotation, AutomatedWeaponInputHandlerComponent) is passed on
# to the cockpit, whose mouse steering turns the ship; its head never turns (speeds 0), so it looks where the ship points
CONTROLLABLE = "c491b702-1d20-485b-9896-79ffb96a5b0c"   # the turrets' controllable (consumes Rotation, Toolbar, Utility)
CONTROLLABLE_DEF = "Templates/Blocks/BaseDefinitions/AutomatedWeaponBlockToolControllableDefinition.def"
# what its view keeps and what it passes on to the cockpit it's picked from (the user: "add the ship hot-bar to
# the cameras, like the cockpit block has"; the Pilot Camera "doesn't let the player hit F to leave"). Rotation is the
# turret's whole input context (aim, fire, release: F); Toolbar passed on keeps the cockpit's hotbar working in the view;
# the Pilot Camera keeps nothing (the user: it "stopped working to steer the ship"): the turret context binds
# the cockpit's own look actions and captures all input, so while it's on the cockpit never gets the mouse. So its mouse
# and F go to the cockpit: the mouse steers, F stands up
CONTROLS = {False: (["Rotation", "Utility"], ["Movement", "Toolbar"]),
            True: ([], ["Movement", "Rotation", "Utility", "Toolbar"])}
PILOT_TARGETING = dict(TARGETING, AzimuthSpeed=0, ElevationSpeed=0, DirectControlAzimuthSpeed=0, DirectControlElevationSpeed=0)
VARIANTS = [
    dict(stem="CameraTurret", ids="camera-turret:", name=NAME, about=DESCRIPTION, order=ORDER, targeting=TARGETING, pilot=False),
    dict(stem="PilotCamera", ids="pilot-camera:", name="Pilot Camera (Future Tech)", order=ORDER + 1, targeting=PILOT_TARGETING, pilot=True,
         about=" • Forward camera, no gun\n • Pick it on a cockpit's toolbar: the mouse steers the ship"),
]

# the definitions the copies start from (and their own ids' keys): the Interior Turret's
V = dict(
    Binding="572a5d83-a92b-4699-938d-8600e630f282", ServerPrefab="5ac58356-45bf-4d3a-b082-5300d9c354fa",
    ServerComp="cdbf5f67-7033-47ee-94cd-cc160f2306e7", ClientPrefab="15d316aa-007d-4be5-bba7-8e11080cb34d",
    ClientComp="1f3feb26-1784-4eba-846b-28805552a77f", Powerable="4a92225e-2718-4eb6-91d5-7de23dc32853",
    BlockModel="8e7516ca-a7de-492c-bbb4-ae3b2d4a6ebc", Breakable="ae001dbb-10f1-4204-8ab6-baf36d2cc24f",
    Conditional="117222a4-544b-41fc-b187-f6c7904972d2", AutoTargeting="949149c1-4da6-41e1-ae6b-64c17db65ab0",
    Weapon="2e898629-1c70-40c5-a1de-2bf81c87d2fe", Inventory="edd8d126-1610-4f1e-82c7-60f310b17979",
    DirectControl="5d51d567-11e8-41d7-9c48-b8e2582296c5", Recipe="e4edcba2-e53c-496f-ae6f-d77112cdb0c9",
    S1Prefab="b1187711-74d0-48d8-858b-045a9419183c", S1Comp="a8cf2e6e-9f3a-4551-bf23-9e44369676a8",
    S1ModelComp="92fd66e6-1782-4b46-91a8-0d1b8f141f4b", S2ModelComp="38f02389-a3d3-43c3-b4ef-2f1b5c1db73c",
    S2Comp="1f9ee89f-e678-42c4-93b6-b3902988b849",
    Audio="4db7153d-5063-4b96-bbb6-933e3e0da1da", TargetAudio="6da2f9dd-3430-4985-8547-56f76e46e168",
    WeaponFx="5cb10b74-bacc-4aa1-87c6-689c5ee48404",
)
COPIES = [   # (the game's file, ours, its id's key)
    ("InteriorTurret150.partialdef", "CameraTurret.partialdef", "Binding"),
    ("InteriorTurret150_Server.partialdef", "CameraTurret_Server.partialdef", "ServerPrefab"),
    ("InteriorTurret150_ServerComposition.partialdef", "CameraTurret_ServerComposition.partialdef", "ServerComp"),
    ("InteriorTurret150_Client.partialdef", "CameraTurret_Client.partialdef", "ClientPrefab"),
    ("InteriorTurret150_ClientComposition.partialdef", "CameraTurret_ClientComposition.partialdef", "ClientComp"),
    ("InteriorTurret150_GatlingTurretPowerableBlockDefinition.partialdef", "CameraTurret_PowerableBlockDefinition.partialdef", "Powerable"),
    ("InteriorTurret150_BlockModelDefinition.partialdef", "CameraTurret_BlockModelDefinition.partialdef", "BlockModel"),
    ("InteriorTurret150_BreakableBlockDefinition.partialdef", "CameraTurret_BreakableBlockDefinition.partialdef", "Breakable"),
    ("InteriorTurret150_ConditionalSubPartsDefinition.partialdef", "CameraTurret_ConditionalSubPartsDefinition.partialdef", "Conditional"),
    ("InteriorTurret150_GatlingTurret_AutoTargetingDefinition.partialdef", "CameraTurret_AutoTargetingDefinition.partialdef", "AutoTargeting"),
    ("InteriorTurret150_GatlingTurret_ProjectileWeaponDefinition.partialdef", "CameraTurret_ProjectileWeaponDefinition.partialdef", "Weapon"),
    ("InteriorTurret150_Gatling_InventoryDefinition.partialdef", "CameraTurret_InventoryDefinition.partialdef", "Inventory"),
    ("InteriorTurret150_DirectControlConvergeTargetingDefinition - Copy.def", "CameraTurret_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
    ("InteriorTurret150_cubeBlockRecipeDefinition.partialdef", "CameraTurret_RecipeDefinition.partialdef", "Recipe"),
    ("InteriorTurret150_ProjectileWeaponAudioDefinition.partialdef", "CameraTurret_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    ("InteriorTurret150_Client_AutoTargetingAudioDefinition.partialdef", "CameraTurret_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
    ("InteriorTurret_Subpart_ProjectileWeaponEffectsDefinition.def", "CameraTurret_ProjectileWeaponEffectsDefinition.def", "WeaponFx"),
    ("Subparts/InteriorTurret150S1.partialdef", "CameraTurretS1.partialdef", "S1Prefab"),
    ("Subparts/InteriorTurret150S1_Composite.partialdef", "CameraTurretS1_Composite.partialdef", "S1Comp"),
    ("Subparts/InteriorTurret150S1_ModelComponentDefinition.partialdef", "CameraTurretS1_ModelComponentDefinition.partialdef", "S1ModelComp"),
    ("Subparts/InteriorTurret150S2_ModelComponentDefinition.partialdef", "CameraTurretS2_ModelComponentDefinition.partialdef", "S2ModelComp"),
    ("Subparts/InteriorTurret_S2_CompositeDefinition.def", "CameraTurretS2_CompositeDefinition.def", "S2Comp"),
]
MODELS = {   # our models: (file stem, the forge's kind)
    "Model": ("CameraTurret", "base"), "FracturedModel": ("CameraTurret_Fractured", "fractured"),
    "DeformedModel": ("CameraTurret_Deformed", "deformed"), "S1Model": ("CameraTurret_S1", "s1"), "S2Model": ("CameraTurret_S2", "s2"),
}
MATERIAL_SOURCES = [TURRET + "/Models/NonFractured/InteriorTurret150.model", TURRET + "/Models/NonFractured/S1/InteriorTurret150_S1.model",
                    TURRET + "/Models/NonFractured/S2/InteriorTurret150_S2.model"]
PAINTED, METAL = ("PaintedMetalColorable", "PaintedMetalDarker"), ("Chrome",)
LATE = ("CameraLens", "CameraGlass", "AtlasDecal_Parts02", "AtlasDecal_Stickers02")   # (put in halfway)
STAGE_MATERIALS = ("2a8225c1", "4050183d", "d5d7f641", "9f97552e", "857c023a", "0c3be477", "f49fee87", "851d4d6e")


def body(doc):
    v = doc["$Value"]
    return v["Manipulator"] if "Manipulator" in v else v


def keyed(keys, values):
    """A keyed list's delta: these entries, in order."""
    return {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Insert", "Index": i, "Value": v} for i, v in enumerate(values)],
            "Removed": []}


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


def builders(entity, kind):
    """An entity's object builders of a type (by the end of its name)."""
    return [ob["Value"] for ob in entity["ObjectBuilders"] if isinstance(ob.get("Value"), dict) and ob["Value"].get("$Type", "").endswith(kind)]


def write_def(name, doc, guid):
    put(ASSETS / name, to_json(doc))
    meta(ASSETS / name, guid)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    ap.add_argument("--assets", help="write here instead (a trial run; the forged models must be there)")
    a = ap.parse_args()
    global ASSETS
    if a.assets:
        ASSETS = Path(a.assets)
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    if not (vanilla / TURRET / "InteriorTurret150.partialdef").exists():
        raise Fail(f"the game's Interior Turret isn't where it was ({vanilla / TURRET})")
    layout_file = ROOT / "tools" / "cameraturret" / "layout.json"
    if not (ASSETS / "CameraTurret.fbx").exists() or not layout_file.exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/cameraturret/forge_camera_turret.py -- " + str(ASSETS))
    lay = read_json(layout_file)
    meta(ASSETS, S("Folder"))

    def game(name):
        return read_json(vanilla / TURRET / name)

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots)
    files = {}
    for f in sorted(ASSETS.iterdir()):
        if f.suffix.lower() in (".fbx", ".gltf", ".png"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    mats = dict(MORE_MATERIALS)
    for src in MATERIAL_SOURCES:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            mats.setdefault(m["MaterialName"], m["MaterialReference"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in MODELS.items():
        used = lay["materials"][kind]
        slots = sorted({m for lod in used.values() for m in lod})
        missing = [n for n in slots if n.replace("_Subpart", "") not in mats]
        if missing:
            raise Fail(f"no game material for {missing}")
        in_block = kind in ("base", "fractured", "deformed")   # (the block's own models sit on its grid; the turning parts don't)
        collision = files.get(stem + "_collision.gltf")
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": [{"MaterialName": n, "MaterialReference": mats[n.replace("_Subpart", "")]} for n in slots],
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[stem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
                     "UsedMaterials": used[str(lod)],
                     "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 and in_block else zero, "Rotation": zero, "Scale": 1}}
                    for lod in range(len(used))],
                "SnapToGrid": False,
                "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + collision if collision else None, "GroupsByFracture": [],
                                         "GeneratePreciseCollider": True},
            },
        }
        f = ASSETS / (stem + ".model")
        if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
            put(f, to_json(model))
        model_ids[key] = S(key)
        settings = material_unlock(lay, kind)
        if kind in ("fractured", "deformed"):   # (two pieces: the SDK allows one for its size and builds nothing from one)
            settings = copy.deepcopy(settings or UNLOCK_MATERIALS)
            flags = next(iter(settings.values()))
            flags["UnlockMaterialLimits"] = bool(material_unlock(lay, kind))
            flags["UnlockFracturesLimits"] = flags["UnlockColliderLimits"] = True
        meta(f, model_ids[key], settings)

    for v in VARIANTS:
        write_block(v, vanilla, lay, files, model_ids, game)


def write_block(v, vanilla, lay, files, model_ids, game):
    """One block on the forged models: the Camera Turret, or the Pilot Camera (VARIANTS)."""
    S = lambda name: stable_id(v["ids"] + name)   # noqa: E731
    N = lambda name: name.replace("CameraTurret", v["stem"], 1)   # noqa: E731
    ID = {k: S(k) for k in V}
    ID.update(Group=S("BlockGroup"), Kind=S("BlockKind"), Controllable=S("Controllable"))

    write_def = lambda name, doc, guid: (put(ASSETS / name, to_json(doc)), meta(ASSETS / name, guid))   # noqa: E731
    # ---- the definitions: the game's, ids swapped (its models and icon for ours)
    bm0 = body(game("InteriorTurret150_BlockModelDefinition.partialdef"))
    vanilla_models = {"Model": bm0["Model"], "FracturedModel": bm0["FractureModel"], "DeformedModel": bm0["DamagedModel"],
                      "S1Model": body(game("Subparts/InteriorTurret150S1_ModelComponentDefinition.partialdef"))["Model"],
                      "S2Model": body(game("Subparts/InteriorTurret150S2_ModelComponentDefinition.partialdef"))["Model"]}
    icon = files["CameraTurret_200.png"]
    mapping = {V[k]: ID[k] for k in V}
    mapping.update({vanilla_models[k][3:]: model_ids[k] for k in MODELS})
    mapping[body(game("InteriorTurret150_GatlingTurretPowerableBlockDefinition.partialdef"))["UIData"]["Icon"][3:]] = icon
    mapping[CONTROLLABLE] = ID["Controllable"]   # (its own controllable: CONTROLS)
    docs = {N(dst): (json.loads(swap(read_text(vanilla / TURRET / src), mapping)), key) for src, dst, key in COPIES}
    quiet_turret_audio(docs)   # (the game's turret hums took every sound channel)

    def manip(name):
        return body(docs[name][0])
    client = json.dumps(docs[N("CameraTurret_ClientComposition.partialdef")][0])
    for k in ("Audio", "TargetAudio", "WeaponFx"):
        if ID[k] not in client:
            raise Fail(f"the Interior Turret's client composition doesn't name its {k} definition any more")

    # the block: name (the game adds its size), icon, menu entry; it mounts on its underside only
    p = manip(N("CameraTurret_PowerableBlockDefinition.partialdef"))
    p["UIData"] = {"Name": v["name"], "Icon": "{G}" + icon}
    p["BlockKind"] = ID["Kind"]
    p["DisplaySizeOverride"] = 0.5
    p["MountPointGeneratorSettings"] = {"Directions": "Down"}

    # its model (whole, damaged, broken), dummies on ours, build stages
    pivot = lay["pivot"]
    bm = manip(N("CameraTurret_BlockModelDefinition.partialdef"))
    van = {c["Value"]["Name"]: c["Value"] for c in bm0["Dummies"]["Changed"]}
    need = ["ConveyorBottom", "Subpart", "Barrel", "Particles", "TurretAzimuthOrigin", "TurretElevationOrigin", "InventoryAccess"]
    if any(n not in van for n in need):
        raise Fail("the Interior Turret's dummies aren't as they were (InteriorTurret150_BlockModelDefinition.partialdef)")

    def moved(d, pos, scale=None, fracture=None):
        d = copy.deepcopy(d)
        d["Transform"]["Transform"]["Position"] = block_space(pos)
        if scale is not None:
            d["Scale"] = vec(*scale)
        if fracture is not None:
            d["SupportingFracture"] = {"Id": fracture}
        return d
    hatch = lay["hatch"]
    dummies = [
        moved(van["ConveyorBottom"], lay["conveyor"], fracture=lay["conveyor_piece"]),   # (the underside's middle, against the hull)
        moved(van["Subpart"], pivot),                                   # (where the turning parts hang)
        moved(van["Barrel"], (0, lay["muzzle"], pivot[2])),             # (its view's line: ahead of the lens)
        moved(van["Particles"], lay["particles"]),
        moved(van["TurretAzimuthOrigin"], pivot),
        moved(van["TurretElevationOrigin"], pivot),
        moved(van["InventoryAccess"], hatch["center"], scale=hatch["size"], fracture=hatch["piece"]),
    ]
    bm["Dummies"] = keyed([S("dummy:" + d["Name"]) for d in dummies], dummies)
    stage_mats = {}
    for kv in bm0["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            m = ch["Value"]["SetMaterial"]
            if m:
                stage_mats[m[:8]] = m
    if any(k not in stage_mats for k in STAGE_MATERIALS):
        raise Fail("the Interior Turret's build stages' materials aren't as they were")
    parts = lay["parts"]["fractured"]
    mat_of = lambda part: part.split("-", 1)[1].replace("_Subpart", "")   # noqa: E731
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE]
    if len(painted) + len(metal) + len(late) != len(parts):
        raise Fail(f"parts without a build stage: {sorted(set(parts) - set(painted + metal + late))}")

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    stages = [
        (0.0, "{G}" + model_ids["FracturedModel"], [change(x, material=stage_mats["2a8225c1"]) for x in painted] +
                                                   [change(x, material=stage_mats["4050183d"]) for x in metal] +
                                                   [change(x, show=False) for x in late]),
        (0.1, None, [change(x, material=stage_mats["d5d7f641"]) for x in painted]),
        (0.2, None, [change(x, material=stage_mats["9f97552e"]) for x in painted]),
        (0.3, None, [change(x, material=stage_mats["857c023a"]) for x in painted] +
                    [change(x, material=stage_mats["0c3be477"]) for x in metal]),
        (0.5333, None, [change(x, material=stage_mats["f49fee87"]) for x in painted] + [change(x, show=True) for x in late]),
        (0.7667, None, [change(x, material=stage_mats["851d4d6e"]) for x in painted]),
        (1.0, "{G}" + model_ids["Model"], []),
    ]
    bm["BuildProgressModels"] = [{"Key": S(f"stage:{r}"), "Value": {"BuildRatioLowerBound": r, "Model": model, "PartChanges": {"_data": ch}}}
                                 for r, model, ch in stages]

    # breaking: losing any piece wrecks it; the turning parts' pieces in the damaged and broken models hidden while the
    # turning parts are there
    manip(N("CameraTurret_BreakableBlockDefinition.partialdef"))["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    manip(N("CameraTurret_ConditionalSubPartsDefinition.partialdef"))["MeshPartsToHideWhenActive"] = keyed([S("hide:" + x) for x in hide], hide)

    # the camera tips about the yoke's middle (S2 at S1's origin); its view just ahead of the lens's glass
    s2 = manip(N("CameraTurretS2_ModelComponentDefinition.partialdef"))
    cx, cy, cz = lay["camera"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(round(cx, 4), round(cz, 4), round(-cy, 4))
    head = child_of(manip(N("CameraTurretS1.partialdef")), ID["S2Comp"])
    moves = builders(head, "ChildTransformComponentObjectBuilder") if head else []
    if not moves:
        raise Fail("the Interior Turret's tipping part isn't as it was (its place on the turning part)")
    for t in moves:
        t["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, 0, 0)
    manip(N("CameraTurret_DirectControlConvergeTargetingDefinition.def")).update({"CameraAdditionalOffset": block_space(pivot)})

    # no gun (the user: "it can't load ammo and has no ammo type it can load... no shooting animation or
    # effects"). The turret can't lose its weapon (AutoTargetingComponent drives it; the turret view needs that), so the weapon
    # has no ammo types and comes loaded with nothing: it never reloads and never fires (ProjectileWeaponBaseComponent shoots
    # only with a loaded projectile). It looks for targets no further than SEEK, sounds and shows nothing, and its inventory
    # (the weapon needs one) takes only ice
    manip(N("CameraTurret_AutoTargetingDefinition.partialdef")).update(v["targeting"])
    w = manip(N("CameraTurret_ProjectileWeaponDefinition.partialdef"))
    w.update(WEAPON)
    if len(w["AmmoTypes"]["Keys"]) != 1:
        raise Fail("the Interior Turret's weapon doesn't change its template's one ammo type any more")
    w["AmmoTypes"] = {"$DeltaEncoded": True, "Keys": [], "Changed": [], "Removed": list(w["AmmoTypes"]["Keys"])}
    loaded = [c["Value"] for c in manip(N("CameraTurret_Server.partialdef"))["_entity"]["ObjectBuilders"]["Changed"]
              if isinstance(c.get("Value"), dict) and c["Value"].get("$Type", "").endswith("ProjectileWeaponObjectBuilder")]
    if len(loaded) != 1:
        raise Fail("the Interior Turret's server prefab has no weapon of its own any more (what it comes loaded with)")
    loaded[0]["Projectile"] = None
    for f in (ASSETS / "CameraTurret_ProjectileDefinition.def", ASSETS / "CameraTurret_ProjectileDefinition.def.meta"):
        f.unlink(missing_ok=True) # (its do-nothing round before)
    inv = manip(N("CameraTurret_InventoryDefinition.partialdef"))
    inv["MaxMass"] = 5
    inv["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [GATLING_AMMO], "Added": [ICE]}
    manip(N("CameraTurret_ProjectileWeaponAudioDefinition.partialdef")).update(
        {"OnFireAudio": "", "FireAudioIsLooped": False, "OnReloadAudio": "", "OnShootingAudio": "", "OnOutOfAmmoAudio": ""})
    manip(N("CameraTurret_AutoTargetingAudioDefinition.partialdef")).update({"OnAlignAudio": "", "OnIdleAudio": ""})
    fx = manip(N("CameraTurret_ProjectileWeaponEffectsDefinition.def"))
    fx["OnFireParticle"] = {"ParticleEffect": None, "Dummy": None, "Scale": 1}

    # cost: half the Interior Turret's parts (at least one of each)
    r = manip(N("CameraTurret_RecipeDefinition.partialdef"))
    if not r.get("CriticalItems"):
        raise Fail("the Interior Turret's recipe has no parts listed any more (InteriorTurret150_cubeBlockRecipeDefinition)")
    for it in (r.get("CriticalItems") or []) + (r.get("OptionalItems") or []):
        it["Value"]["Amount"] = max(1, it["Value"]["Amount"] // 2)

    for dst, (doc, key) in docs.items():
        doc["$Bundles"].setdefault("Game2", doc["$Bundles"]["VRage"])
        write_def(dst, doc, ID[key])
    if CONTROLLABLE[:8] in json.dumps(docs[N("CameraTurretS2_CompositeDefinition.def")][0]) or                 ID["Controllable"] not in json.dumps(docs[N("CameraTurretS2_CompositeDefinition.def")][0]):
        raise Fail("the Interior Turret's camera part doesn't name the turrets' controllable any more")
    ctl = read_json(vanilla / CONTROLLABLE_DEF)
    if ctl["$Value"]["Guid"] != CONTROLLABLE:
        raise Fail(f"the turrets' controllable isn't where it was ({CONTROLLABLE_DEF})")
    consumed, passed = CONTROLS[v["pilot"]]
    ctl["$Value"].update({"Guid": ID["Controllable"], "ConsumedInputKinds": consumed, "PassedInputKinds": passed})
    write_def(N("CameraTurret_ToolControllableDefinition.def"), ctl, ID["Controllable"])

    # ---- the view: the game's camera table gives our camera the Interior Turret's
    cams = read_json(vanilla / CAMERA_SYSTEM)
    prefabs = body(cams)["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the Interior Turret's turning part any more")
    write_def(N("CameraTurret_CameraSystem_Override.partialdef"),
              override(body(cams)["Guid"], type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
              S("override:camera-system"))

    # ---- build menu: Tools, Detectors, its own group
    write_def(N("CameraTurretBlockGroupDefinition.def"), {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": v["name"], "Order": v["order"],
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": SUBCATEGORY}], "BlockKinds": []}}, ID["Group"])
    write_def(N("CameraTurretBlockKindDefinition.def"), {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": v["name"], "Description": v["about"], "OrderingPriority": 0,
                   "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    # its mass, as the game works it out (the Interior Turret's density over our collision's cells)
    curve = body(by_guid(vanilla / "Blocks" / "Shared" / "Density", p["Density"]))["MassCurveModifier"]
    n = collision_cells(ASSETS / "CameraTurret_collision.gltf")
    items = "; ".join(f"{lst} " + ", ".join(f"{it['Value']['Amount']} {it['Value']['Item'][:8]}" for it in r.get(lst) or [])
                      for lst in ("CriticalItems", "OptionalItems"))
    print(f"{v['name']} written: {ASSETS} (block {ID['Powerable']}): {n} cells, {mass_of(n, curve):.0f} kg; parts {items}; "
          f"{len(hide)} parts hidden while its turning parts are there")



if __name__ == "__main__":
    run_main(main)
