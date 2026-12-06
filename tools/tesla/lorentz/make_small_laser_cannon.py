#!/usr/bin/env python3
"""Writes the small Laser Cannon's Mod SDK content (sdkmod/LASER/Assets/LorentzCannonSmall) next to its forged model. No scripts.

The Laser Cannon's 2 m size (the user: "a small 2m laser cannon with 2 barrels, based on the model of the 2m
rocket launcher and the laser cannon mixed together"), in the Laser Cannon's build-menu card (its kind and name):
- underneath it the game's 2 m Rocket Launcher (its definitions copied, ids swapped): fired from the ship's controls along its
  front, its ammo through the launcher's small conveyor port underneath, its inventory opened at its back (the cage);
- the Laser Cannon's ammo, bolts and their look (one round: its hits cut these bolts as the 5 m one's), from its two barrels
  in turn, a bolt every TICKS ticks (half the 5 m one's rate), a box a load;
- its oculi spin only while it fires (oculi.write firing, the user's rule: oculi still at rest);
- its cost, durability and weight the Laser Gatling turret's (as the small fixed guns' are their turrets'), its draw the small
  fixed guns'; its glow lit by the light menu as the 5 m one's; a lightless copy cycled to in the card.

Usage:  blender --background --factory-startup --python tools/tesla/lorentz/forge_small_laser_cannon.py -- sdkmod/LASER/Assets/LorentzCannonSmall
        python tools/tesla/lorentz/make_small_laser_cannon.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
(after make_lorentz_cannon.py: the 5 m one's ammo, bolts, oculi's glow and build-menu card are shared)
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "coil"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from modtools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from turretbase import (DECAL_MATERIALS, LATE, MATERIAL_SOURCES, METAL, MIN_BLOCK_MASS, PAINTED, ROCKET, block_space,  # noqa: E402
                        by_guid, collision_cells, mass_of, material_unlock, vec)
import lorentzfx  # noqa: E402
import fx  # noqa: E402
import oculi  # noqa: E402
import paint  # noqa: E402
sys.path.append(str(Path(__file__).resolve().parents[2]))   # (L.A.S.E.R's own tools, after the Tesla tools)
from ftblock import GLOW_STRENGTH, light_range  # noqa: E402
from ftlight import LIGHT_IDS, graft_light, light_copies, lit_glow  # noqa: E402

STEM = "LorentzCannonSmall"
S = lambda name: stable_id("lorentz-cannon-small:" + name)   # noqa: E731
BIG = lambda name: stable_id("lorentz-cannon:" + name)       # noqa: E731   (the 5 m one's: make_lorentz_cannon.py)
NAME = "Laser Cannon (Future Tech)"   # (the 5 m one's: a size of it)
TICKS = 20                            # a bolt every this many ticks (3 a second: the 5 m one's every 10)
RATE = fx.rpm_for(TICKS)
MAGAZINE = 1                          # boxes loaded at once (the 5 m one's)
RELOAD = 30_000_000                   # ticks (100 ns): 3 s to load (the 5 m one's)
POWER = 250                           # what it draws (the small fixed guns': tools/fixed/make_fixed_guns.py POWER_SMALL)
COUNTERPART = "LaserGatling"          # its cost, durability and weight: this turret's (as the small fixed guns' their turrets')
COLOUR = (0.30, 0.55, 1.0)            # its glow's light to start with (the 5 m one's)
CORE = (0.85, 0.92, 1.0)
GLOW = "EmissiveColorable"            # its glow's slot (the forge's)
FIRE_SOUND = "event:/LASER/LaserCannonFire"   # (the 5 m one's)
LAUNCHER = "Blocks/RocketLauncher/200"
# the 2 m Rocket Launcher's definitions the copies start from (its own ids)
V = dict(
    Binding="941a3934-bce0-4993-aea0-6870e4928b3d", ServerPrefab="859aba43-4f55-43e9-9171-75ca91f83bf9",
    ServerComp="94eac795-edf5-48eb-8837-6618972b08bf", ClientPrefab="1075a9b1-0335-4fec-9aa2-da2e85d4b0a5",
    ClientComp="72c0119b-65cc-4886-995b-3e592f49fff5", Powerable="8823b61e-a47f-4955-820c-7f746495bbe1",
    BlockModel="386f0df1-3901-4527-99b6-db5c19cdd3f7", Breakable="6954fc52-6a81-436a-92dc-73313f66f53c",
    Weapon="b8e8c23b-d74d-4892-8f23-226ee5bec2ce", Inventory="518b319c-5393-46a2-aaa1-53de0d04af49",
    WeaponFx="40bb0794-f9f5-4bc7-bf52-cb78b8c0ffeb", Audio="d350977c-9ca1-4200-b0e0-c858beb5d7ce",
    BlockFx="717a6586-0d54-4279-abd7-4ebb6c875a49",
    BaseModel="19f69bfb-12d9-48f6-b36a-6d56ad584308", FracturedModel="33956d9f-155e-4c7b-b2ce-67060272f532",
    DeformedModel="3f0ea357-6bf3-4958-b800-0df9775e0493", Icon="fcc51198-1bc4-4242-9b04-bbf4119de220",
)
COPIES = [   # (the launcher's file, ours, its own id's key)
    ("RockerLauncher200.partialdef", f"{STEM}.partialdef", "Binding"),
    ("RockerLauncher200_Server.partialdef", f"{STEM}_Server.partialdef", "ServerPrefab"),
    ("RockerLauncher200_ServerComposition.partialdef", f"{STEM}_ServerComposition.partialdef", "ServerComp"),
    ("RockerLauncher200_Client.partialdef", f"{STEM}_Client.partialdef", "ClientPrefab"),
    ("RockerLauncher200_ClientComposition.partialdef", f"{STEM}_ClientComposition.partialdef", "ClientComp"),
    ("RockerLauncher200_RocketLauncherPowerableBlockDefinition.partialdef", f"{STEM}_PowerableBlockDefinition.partialdef", "Powerable"),
    ("RockerLauncher200_BlockModelDefinition.partialdef", f"{STEM}_BlockModelDefinition.partialdef", "BlockModel"),
    ("RockerLauncher200_BreakableBlockDefinition.partialdef", f"{STEM}_BreakableBlockDefinition.partialdef", "Breakable"),
    ("RockerLauncher200_RocketTurret_ProjectileWeaponDefinition.partialdef", f"{STEM}_ProjectileWeaponDefinition.partialdef", "Weapon"),
    ("RockerLauncher200_Rocket_InventoryDefinition.partialdef", f"{STEM}_InventoryDefinition.partialdef", "Inventory"),
    ("RockerLauncher200_ProjectileWeaponEffectsDefinition.partialdef", f"{STEM}_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
    ("RockerLauncher200_ProjectileWeaponAudioDefinition.partialdef", f"{STEM}_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    ("RockerLauncher200_Weapons(Hitscan)_BlockEffectsComponentDefinition.partialdef", f"{STEM}_BlockEffectsComponentDefinition.partialdef", "BlockFx"),
]
MODELS = {"BaseModel": (f"{STEM}_Base", "base"), "FracturedModel": (f"{STEM}_Fractured", "fractured"),
          "DeformedModel": (f"{STEM}_Deformed", "deformed")}
EYE = (f"{STEM}_Eye", "eye")   # (the oculus: a part of its own, not one of the launcher's models)
GYRO_DUMMY = ("Blocks/Gyroscopes/Gyroscopes/50/Gyroscope50_BlockModelDefinition.partialdef", "RotatingSubparts")   # (its part's dummy)


def mat_of(part):
    return part.split("-", 1)[1]


def body(doc):
    v = doc["$Value"]
    return v.get("Manipulator") or v


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    rl = vanilla / LAUNCHER
    for key, file in (("Binding", "RockerLauncher200.partialdef"), ("BlockModel", "RockerLauncher200_BlockModelDefinition.partialdef"),
                      ("Weapon", "RockerLauncher200_RocketTurret_ProjectileWeaponDefinition.partialdef"),
                      ("Powerable", "RockerLauncher200_RocketLauncherPowerableBlockDefinition.partialdef")):
        if not (rl / file).exists() or read_json(rl / file)["$Value"]["Manipulator"]["Guid"] != V[key]:
            raise Fail(f"the game's 2 m Rocket Launcher isn't as it was ({file})")
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / STEM
    big = ROOT / "sdkmod" / "LASER" / "Assets" / "LorentzCannon"
    layout_file = ROOT / "tools" / "tesla" / "lorentz" / "layout_small.json"
    if not (assets / f"{STEM}_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/tesla/lorentz/forge_small_laser_cannon.py -- " + str(assets))
    # (the 5 m one's: its ammo, its bolts' set, its oculi's glow, its build-menu card)
    shared_ids = {"LorentzAmmo.def": BIG("AmmoItem"), "LorentzBolts.def": BIG("fx:LorentzBolts"),
                  "LorentzEyeGlow.def": BIG("eye-glow:Material"), "LorentzCannonBlockKindDefinition.def": BIG("BlockKind")}
    for f, guid in shared_ids.items():
        if not (big / f).exists() or f'"{guid}"' not in read_text(big / f):
            raise Fail(f"make the 5 m Laser Cannon first (tools/tesla/lorentz/make_lorentz_cannon.py: its {f})")
    lay = read_json(layout_file)
    if lay.get("stem") != STEM:
        raise Fail(f"{layout_file.name} isn't the small Laser Cannon's layout")
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Recipe=S("Recipe"), Folder=S("Folder"))
    ID.update({k: S(k) for k in LIGHT_IDS})   # (its light's: the light menu)
    meta(assets, ID["Folder"])
    written = set()

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
        written.update((name, name + ".meta"))

    # ---- the models: the forged files' metas, the .model files (the game's materials on our slots; the glow the 5 m one's)
    files = {}
    for f in sorted(assets.iterdir()):
        if f.suffix.lower() in (".fbx", ".gltf") or f.name == f"{STEM}_200.png":
            files[f.name] = S(f.name)
            meta(f, files[f.name])
            written.update((f.name, f.name + ".meta"))
    shared = paint.write(vanilla, assets)
    lights = lit_glow(vanilla, assets.parent / paint.SHARED,
                      tuple(stable_id("laser-light:" + k) for k in ("off:Image", "off:Texture", "off:Material", "lit:Material")))
    ids = {GLOW: paint.tesla_glow(vanilla, assets), lay["eye_glow"]: BIG("eye-glow:Material")}
    for src in MATERIAL_SOURCES + [LAUNCHER + "/Models/NonFractured/RocketLauncher200.model"]:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in DECAL_MATERIALS.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in {**MODELS, "EyeModel": EYE}.items():
        used = lay["materials"][kind]
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n   # (the broken models' still oculi: the same materials)
            ref = ids.get(n) or ids.get(base)
            if not ref and (vanilla / "BlockMaterials" / f"{base}.def").exists():
                ref = ids[base] = read_json(vanilla / "BlockMaterials" / f"{base}.def")["$Value"]["Guid"]
            if not ref:
                raise Fail(f"no game material for slot {n}")
            if n == GLOW and kind in paint.BLOCK_KINDS:   # (its body's glow: the light menu's; the oculi keep the paint)
                ref = lights["off"]
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared)})
        part = kind == "eye"   # (a part of its own: no place on the grid, no precise collider, the shared collision box)
        collision = shared["collider"] if part else files.get(stem + "_collision.gltf")
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": assigns,
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[stem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
                     "UsedMaterials": used[str(lod)],
                     "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 and not part else zero, "Rotation": zero, "Scale": 1}}
                    for lod in range(len(used))],
                "SnapToGrid": False,
                "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + collision if collision else None, "GroupsByFracture": [],
                                         "GeneratePreciseCollider": not part},
            },
        }
        f = assets / (stem + ".model")
        if not f.exists() or read_json(f) != model:
            put(f, to_json(model))
        model_ids[key] = S(key)
        meta(f, model_ids[key], material_unlock(lay, kind))
        written.update((f.name, f.name + ".meta"))

    # ---- the definitions: the launcher's, ids swapped
    icon = files[f"{STEM}_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in MODELS:
        mapping[V[key]] = model_ids[key]
    mapping.update({LIGHT_IDS[k]: ID[k] for k in LIGHT_IDS})
    docs = {dst: (json.loads(swap(read_text(rl / src), mapping)), key) for src, dst, key in COPIES}
    docs.update({dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in light_copies(STEM)})

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # its cost, durability and weight: the Laser Gatling turret's (as its make wrote them)
    turret = ROOT / "sdkmod" / "LASER" / "Assets" / COUNTERPART
    their_block = body(read_json(turret / f"{COUNTERPART}_PowerableBlockDefinition.partialdef"))
    their_recipe = turret / f"{COUNTERPART}_RecipeDefinition.partialdef"
    if not their_recipe.exists() or not body(read_json(their_recipe)).get("CriticalItems"):
        raise Fail(f"make the {COUNTERPART} turret first (its recipe: {their_recipe.name})")
    own = turret / f"{COUNTERPART}_Density.def"
    curve = (read_json(own)["$Value"] if own.exists() and read_json(own)["$Value"]["Guid"] == their_block["Density"] else
             by_guid(vanilla / "Blocks" / "Shared" / "Density", their_block["Density"])["$Value"])["MassCurveModifier"]
    their_mass = mass_of(collision_cells(next(turret / f for f in (f"{COUNTERPART}_Base_collision.gltf", f"{COUNTERPART}_collision.gltf")
                                              if (turret / f).exists())), curve)

    # the block: its name (the 5 m one's), icon, recipe, density, menu entry (the 5 m one's card), power, durability
    manip(f"{STEM}_PowerableBlockDefinition.partialdef").update(
        {"UIData": {"Name": NAME, "Icon": "{G}" + icon}, "Recipe": ID["Recipe"], "Density": ID["Density"], "BlockKind": BIG("BlockKind"),
         "ConsumedResource": {"Amount": POWER}, "Fragility": their_block["Fragility"]})

    # its model: whole, damaged, broken; its dummies: the launcher's, moved (its inventory over its back, first, so the conveyor
    # port's comes before it where it's looked at; its port underneath where the launcher's is; its two barrels, in firing
    # order, just ahead of their mouths); its build stages
    bm = manip(f"{STEM}_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    launcher = read_json(rl / "RockerLauncher200_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    theirs = {c["Value"]["Name"]: c["Value"] for c in launcher["Dummies"]["Changed"]}
    for n in ("Barrel1", "Inventory", "ConveyorBottom", "ParticleEffects"):
        if n not in theirs:
            raise Fail(f"the game's 2 m Rocket Launcher has no {n} dummy any more")
    if (theirs["ConveyorBottom"].get("HighlightSection") or {}).get("Id") != "ConveyorBottom01":
        raise Fail("the game's 2 m Rocket Launcher's port isn't as it was (its highlight section, the forge's port meshes')")

    def moved(d, pos=None, fracture=None, section=None, scale=None):
        d = json.loads(json.dumps(d))
        if pos is not None:
            d["Transform"]["Transform"]["Position"] = block_space(pos)
        if fracture is not None:
            d["SupportingFracture"] = {"Id": fracture} if fracture else None
        if section is not None:
            d["HighlightSection"] = {"Id": section} if section else None
        if scale is not None:
            d["Scale"] = vec(*scale)
        return d
    inv = lay["inventory"]
    sx, sy, sz = inv["size"]
    # its oculi (oculi.py): the part the game adds once it works, at the block's middle (the oculi placed from there), spinning
    # only while it fires
    eyes = oculi.write(vanilla, docs, put_def, S, lay, model_ids["EyeModel"], stem=STEM, firing=True)
    gyro_dummy = next((c["Value"] for c in read_json(vanilla / GYRO_DUMMY[0])["$Value"]["Manipulator"]["Dummies"]["Changed"]
                       if c["Value"].get("Name") == GYRO_DUMMY[1]), None)
    if gyro_dummy is None or "Type" not in gyro_dummy:
        raise Fail(f"the game's gyroscope has no {GYRO_DUMMY[1]} dummy any more ({GYRO_DUMMY[0]})")
    dummies = [
        moved(theirs["Inventory"], tuple(inv["at"]), fracture=inv["piece"], section="InventoryAccess", scale=(sx, sz, sy)),
        moved(theirs["ConveyorBottom"], fracture=lay["port_pieces"]["bottom"]),
        *[dict(moved(theirs["Barrel1"], tuple(b)), Name=f"Barrel{k + 1}") for k, b in enumerate(lay["barrels"])],
        moved(theirs["ParticleEffects"]),
        dict(moved(gyro_dummy, (0, 0, 0), fracture=False, scale=(1, 1, 1)), Name="Oculi", Type=eyes["dummy"]),
    ]
    # (its bolts start at the oculi's pupils: lorentzfx.BACK behind the shots' origins, as the 5 m one's, whose hits cut them)
    back = lay["barrels"][0][1] - lay["pupil"]
    if abs(back - lorentzfx.BACK) > 0.003:
        raise Fail(f"its bolts start {lorentzfx.BACK} m behind the shots' origins, the oculi's pupils are {back:.4f} m (lorentzfx.BACK)")
    bm["Dummies"] = {"$DeltaEncoded": True, "Keys": [S("dummy:" + d["Name"]) for d in dummies],
                     "Changed": [{"Kind": "Insert", "Index": i, "Value": d} for i, d in enumerate(dummies)], "Removed": []}
    stage_mats = {}
    for kv in launcher["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            m = ch["Value"]["SetMaterial"]
            if m:
                stage_mats[m[:8]] = m
    need = ("2a8225c1", "4050183d", "d5d7f641", "9f97552e", "857c023a", "0c3be477", "f49fee87", "851d4d6e")
    missing = [k for k in need if k not in stage_mats]
    if missing:
        raise Fail(f"the game's 2 m Rocket Launcher's build stages aren't as they were (no stage materials {missing}; it has {sorted(stage_mats)})")
    parts = lay["parts"]["fractured"]
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE]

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
        (1.0, "{G}" + model_ids["BaseModel"], []),
    ]
    bm["BuildProgressModels"] = [{"Key": S(f"stage:{r}"), "Value": {"BuildRatioLowerBound": r, "Model": model, "PartChanges": {"_data": ch}}}
                                 for r, model, ch in stages]
    for k in ("DamagedReplacementModels", "FractureReplacementModels"):
        bm.pop(k, None)

    # breaking: losing its cage, its sleeve, its coil or its rails wrecks it
    manip(f"{STEM}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}

    # its weapon: Laser Cannon Ammo where the launcher took rockets; bolts a minute; boxes a load
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    if docs[f"{STEM}_ProjectileWeaponDefinition.partialdef"][0]["$Value"]["BaseDefinition"] != base_weapon["$Value"]["Guid"]:
        raise Fail("the game's 2 m Rocket Launcher's weapon isn't the rocket turrets' any more (its ammo slots)")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    manip(f"{STEM}_ProjectileWeaponDefinition.partialdef").update(
        {"RoundsPerMinute": RATE, "ReloadTime": RELOAD, "MaxCapacity": MAGAZINE, "MaxAngleDeviation": 0,
         "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": BIG("AmmoItem")}], "Removed": []}})
    if fx.shot_ticks(RATE) != TICKS:
        raise Fail(f"{RATE} bolts a minute isn't one every {TICKS} ticks")
    inventory = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "Rocket_InventoryDefinition.def")["$Value"]
    if inventory.get("WhitelistedItems") != [ROCKET] or docs[f"{STEM}_InventoryDefinition.partialdef"][0]["$Value"]["BaseDefinition"] != inventory["Guid"]:
        raise Fail("the game's rocket launchers' inventory isn't as it was (Rocket_InventoryDefinition: rockets only)")
    manip(f"{STEM}_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [BIG("AmmoItem")]}
    # its sounds: the 5 m one's crack each bolt (whole, not looped); the launcher's loading and dry click
    manip(f"{STEM}_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False})

    # ---- its lightning: the 5 m one's bolts (tools/tesla/lorentz/lorentzfx.py; their hits on the shared round cut them), each
    # at its shot's own origin, facing along it
    spec = lorentzfx.lorentz_effects(COLOUR, CORE)
    bolts = ["LorentzBolt" + v for v in lorentzfx.VARIANTS]
    kept = fx.slots(RATE / 60, max(fx.longest_life(spec[b]) for b in bolts))
    manip(f"{STEM}_ProjectileWeaponEffectsDefinition.partialdef").update(
        {"OnFireParticle": {"ParticleEffect": BIG("fx:LorentzBolts")},
         "BarrelOrientationOffsetEuler": vec(0, 0, 0), "BarrelOrientationOffset": {"X": 0, "Y": 0, "Z": 0, "W": 1}, "BarrelOffset": vec(0, 0, 0),
         "MaxMuzzleEffectsAtTheSameTime": kept, "AlwaysSpawnEffectAtDummy": False})

    # its lights: the game's light menu (the 5 m one's): its glow lit in its colour while it works; no point light, no toggle
    lit_parts = sorted({x for k in paint.BLOCK_KINDS for x in lay["parts"][k] if x.endswith("-" + GLOW)})
    if not lit_parts:
        raise Fail(f"its forged body has no glow ({GLOW}) for its light to light")
    glow_x = light_range(vanilla)[2]
    graft_light(vanilla, docs, STEM, ID, model_ids, lit_parts, COLOUR, glow=glow_x, brightness=GLOW_STRENGTH / glow_x,
                slot=GLOW, lit_material=lights["lit"], toggle=False)
    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- its recipe: the Laser Gatling's parts, as many (its base and build time too)
    recipe = read_json(their_recipe)
    rb = body(recipe)
    rb["Guid"] = ID["Recipe"]
    for kind in ("CriticalItems", "OptionalItems"):
        if rb.get(kind):
            rb[kind] = [{"Key": S(f"recipe:{kind}:{i}"), "Value": dict(it["Value"])} for i, it in enumerate(rb[kind])]
    put_def(f"{STEM}_RecipeDefinition.partialdef", recipe, ID["Recipe"])

    # ---- weight: the Laser Gatling's (its mass from its density's curve and its collision's cells, as the game counts them)
    n = collision_cells(assets / f"{STEM}_Base_collision.gltf")
    if n < 2:
        raise Fail(f"its collision has {n} cells")
    dk = (their_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    put_def(f"{STEM}_Density.def", {
        "$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(dk, 4)}}, ID["Density"])

    for f in sorted(assets.iterdir()):   # (what this no longer writes)
        if f.is_file() and f.name not in written and not f.name.startswith(STEM + "Lightless"):
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    import lightless   # (L.A.S.E.R's tools: on the path since the top)
    # (its glowing rings chrome in the lightless copy, as the 5 m one's)
    lightless.write(assets, STEM, NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "lorentz-cannon-small-lightless:",
                    overrides={f"{STEM}_{k}.model": {"EmissiveColorable": "Chrome", "EmissiveColorable_Subpart": "Chrome_Subpart"}
                               for k in ("Base", "Fractured", "Deformed")})
    per_second = 60 / fx.shot_ticks(RATE)
    print(f"{NAME} (2 m) written: {assets} (block {ID['Powerable']}, weapon {ID['Weapon']}): {n} cells -> {mass_of(n, dk):.0f} kg "
          f"(the {COUNTERPART}'s); {RATE} bolts a minute ({per_second:g} a second, one every {fx.shot_ticks(RATE)} ticks), {MAGAZINE} box a "
          f"load, {RELOAD / 1e7:g} s to reload; {kept} muzzle effects kept; {len(eyes['hidden'])} still oculus parts hidden while it works; "
          f"draws {POWER}")


if __name__ == "__main__":
    run_main(main)
