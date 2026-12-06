#!/usr/bin/env python3
"""Writes the Hand Plasma Cannon's Mod SDK content (sdkmod/LASER/Assets/HandPlasmaCannon) next to its forged models and clips.
No scripts.

The Hand Plasma Cannon (the user: "a hand-held plasma cannon into the LASER mod, sort of like the rocket launcher;
but with a custom charge and firing animation, the hand-held one can also use the plasma cannon explosive green projectile,
only able to fire once per magazine before needing a new plasma cell though and with shorter range maybe 300m") is the game's
rocket launcher (CharacterTools/RocketLauncher): its definitions copied, ids swapped, held, aimed and carried as it is, with
- its model (tools/handcannon/forge_hand_cannon.py: the launcher made a plasma cannon);
- the Plasma Cannon's orb (its round copied to RANGE m: the same orb, look and explosion), one a Small Plasma Cell: the game
  loads a hand gun with a whole item at a time (an item's ammo definition's capacity times the items), so the cell is an item
  of its own, a rocket's;
- its own fire and reload clips (tools/handcannon/make_hand_clips.py), in its own states in the characters' animation
  controllers (tools/handcannon/hand_states.py), its reload the launcher's: the spent cell taken off the top, a fresh one
  seated, then the charging handle pulled back (RELOAD: the clip's length). The cell rides on the cannon and in
  the left hand as the launcher's magazine does (its entity: the launcher's magazine's, our cell's model);
- its sounds: the Plasma Cannon's shot (since; with a charge's whine over it before, make_hand_shot.py), the
  launcher's reload (the user: no "electric charge sound when it reloads just when it fires"); a muzzle flash its
  size.
Both made at the Gearforge: the cannon in its Weapons tab after the launcher, the cells in its Ammo tab after the Plasma Cells.

Usage:  blender --background --factory-startup --python tools/handcannon/forge_hand_cannon.py -- sdkmod/LASER/Assets/HandPlasmaCannon
        blender --background --factory-startup --python tools/handcannon/make_hand_clips.py -- sdkmod/LASER/Assets/HandPlasmaCannon/Animations
        python tools/handcannon/make_hand_cannon.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]   (after make_plasma_cannon.py)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from ftmandel import MANDEL, mandelbrot_tinted, uses_mandel  # noqa: E402  (the bowl oculus's picture glow, tools/ftbowl.py)
from turretbase import (AMMO_CONFIG, AMMO_RECIPES, FLOATING_CONFIG, GEARFORGE_OUT, MORE_MATERIALS, URANIUM_ORE, added, override,  # noqa: E402
                        type_of, write_ammo_tab)
from turretbase import tech_parts, with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from ftblock import MATERIAL_SOURCES  # noqa: E402
import laserfx  # noqa: E402
import hand_states  # noqa: E402

S = lambda name: stable_id("hand-cannon:" + name)   # noqa: E731
GUN_NAME = "Hand Plasma Cannon (Future Tech)"
AMMO_NAME = "Small Plasma Cell (Future Tech)"
RANGE = 300.0                         # m: its orb's reach (the Plasma Cannon's 800), where it bursts if it strikes nothing
RELOAD = 33_333_333                   # ticks: its reload (the launcher's 3 s, then the charging handle): its reload clip's length
SPREAD = (0.0044, 0.087)              # rad: its least and most spread from the hip (the launcher's 1 and 15 degrees), none aimed
CELL_MASS = 12                        # kg (a rocket's 88)
COLOUR, CORE = (0.03, 1.0, 0.08), (0.55, 1.0, 0.6)   # its flash (the Plasma Cannon's green, and its white-hot core)
FIREBALL = 0.1   # each shot's fireball: the Plasma Artillery's (laserfx.cannon_blast) this many times as big, about 0.6 x 0.8 m
FIRE_SOUND = "event:/LASER/HandPlasmaFire"  # its shot (the Plasma Cannon's takes, make_audio.py); its reload sound the launcher's
GLOW = "PlasmaGlow"                         # its glow: the Plasma Cannon's material
GLOW_SRGB = (48, 255, 80)                   # that glow's green (make_plasma_cannon.GLOW_SRGB): its oculus's picture in it
GLOW_ID = stable_id("plasma-cannon:material:" + GLOW)
ROUND_FILE = ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon" / "PlasmaCell_ProjectileDefinition.def"
PROJECT = ROOT / "sdkmod" / "LASER"
ASSETS = PROJECT / "Assets" / "HandPlasmaCannon"
CLIPS = ASSETS / "Animations"
LAYOUT = ROOT / "tools" / "handcannon" / "layout.json"
CLIPS_INFO = ROOT / "tools" / "handcannon" / "clips.json"   # (make_hand_clips.py's: each clip's length and events)
RL = "CharacterTools/RocketLauncher"
TOOLS_CONFIG = "e4de8d3f-b37e-4427-8fff-0e13a28ff3b7"
INVENTORY_CONFIG = "d0ed6c94-7146-4d25-94ff-d12b5745c1de"   # (its EssentialItems: what "deposit all" leaves on the engineer)
GEARFORGE = "Blocks/Gearforge/250"
WEAPONS_LIST = ("WeaponItemRecipes.def", "1ee3cb91")
ROCKET = "248b2687-a9c6-4806-8c55-d0fe4ba65784"            # the launcher's rocket (its ammo item)
ROCKET_AMMO = "158ea0f6-0466-4570-8e4a-8bc1f4e7f6be"       # its ammo definition
ROCKET_RECIPE = "9b5f3c7e-88ac-4c76-b69f-ca520d713bde"
RL_MODEL = "21682b41-6ecf-4d67-b2bd-d4ceb6e18feb"          # the launcher's model, its magazine's
MAG_MODEL = "e34ca092-815b-48f8-aa09-03eb85450c31"
GOLD_THREAD = "Components/Simple/GoldThread/GoldThreadSmelter_ItemRecipeDefinition.def"
UNLOCK_LOD0 = {"VRage:Keen.VRage.ContentPipeline.Models.ModelAssetSettings": {
    "UnlockLOD0TriangleLimits": True, "UnlockAllLODTriangleLimits": False, "UnlockHigherLODMaterialLimits": False,
    "UnlockMaterialLimits": False, "UnlockMeshPartLimits": False, "UnlockColliderLimits": False,
    "UnlockFracturesLimits": False, "UnlockLODCountLimits": False}}
# (every level's triangle limits: the cannon's second level, with the oculus in its muzzle, is over its own)
UNLOCK_ALL = {k: dict(v, UnlockAllLODTriangleLimits=True) for k, v in UNLOCK_LOD0.items()}
# the launcher's own ids (the copies start from these)
V = dict(Binding="22edd648-0d6d-48d5-ae21-22a6401c30e8", ServerPrefab="a2b476b8-6a2c-4df9-b200-96b81785a8ff",
         ServerComp="0bab94df-8043-4c62-b951-6a67918f6e91", ClientPrefab="dea54a54-19a3-4ad9-b41b-14660e70df21",
         ClientComp="4718d43d-7bf3-466c-b527-4bd2fff5431a", GunTool="4f74a415-652c-4142-90dc-4431e7d821a2",
         ToolComp="3f4f5537-9e5b-4a89-88f6-5fdb1eb3926b", HandModel="ad95326d-3dcc-4027-abd4-77b7027aed40",
         Effects="0011d6e3-4b72-4bd4-9f95-e21a49bdc6f6", Audio="7a16ccdc-6c9b-4cd2-98a0-d8777520fd30",
         Animation="2dfa1577-db8f-4ff9-9e77-536a348a425a", Tile="2bfb5a39-43ea-4d63-b8de-366e161480ef",
         GunItem="081f7c14-9d34-4552-9fae-27600e9311eb", GunRecipe="838540b5-b264-44be-bbc7-daea390f3a46",
         MagPrefab="203b065e-49ed-4637-9efe-741b4163801a", MagComp="951952a4-6294-48ca-adde-a2df106d9920",
         MagModelComp="50fa4fac-0144-4499-9c18-c616bbb8284e")
COPIES = [("RocketLauncher.partialdef", "HandPlasmaCannon.partialdef"), ("RocketLauncher_Server.partialdef", "HandPlasmaCannon_Server.partialdef"),
          ("RocketLauncher_ServerComposition.partialdef", "HandPlasmaCannon_ServerComposition.partialdef"),
          ("RocketLauncher_Client.partialdef", "HandPlasmaCannon_Client.partialdef"),
          ("RocketLauncher_ClientComposition.partialdef", "HandPlasmaCannon_ClientComposition.partialdef")]
ITEM_LOOK = "Item"                    # the dropped launcher's look (CharacterTools/RocketLauncher/Item), and the dropped rocket's
CELL_LOOK = "Items/Ammo/Missile"
CELL_LOOK_FILES = ("RocketLauncherMagazine.partialdef", "RocketLauncherMagazine Base_Server.partialdef",
                   "RocketLauncherMagazine Base_ServerComposition.partialdef", "RocketLauncherMagazine Base_Client.partialdef",
                   "RocketLauncherMagazine Base_ClientComposition.partialdef", "RocketLauncherMagazine_FloatingObjectModelComponent.partialdef")
DESCRIPTION = f"Launches Plasma, {RANGE:g}m" # (the user's words; its tile and its item)


def own(doc):
    v = doc["$Value"]
    return v["Manipulator"]["Guid"] if "Manipulator" in v else v["Guid"]


def bundled(target, kind, manipulator, bundles):
    doc = override(target, kind, manipulator)
    doc["$Bundles"] = bundles
    return doc


def insert_after(vanilla, list_file, list_guid8, recipes):
    """An Override putting recipes [(after which, key, recipe)] in one of the Gearforge's tabs' lists, each right after another
    (a keyed list: other mods' insertions merge with it)."""
    lst = read_json(vanilla / GEARFORGE / list_file)
    v = lst["$Value"]
    entries = [(e["Key"], e["Value"]) for e in v["Recipes"]]
    for after, key, recipe in recipes:
        at = next((i for i, e in enumerate(entries) if e[1] == after), None)
        if not v["Guid"].startswith(list_guid8) or at is None:
            raise Fail(f"the Gearforge's list {list_file} isn't as it was (with {after} in it)")
        entries.insert(at + 1, (key, recipe))
    new = {key for _, key, _ in recipes}
    return bundled(v["Guid"], type_of(lst), {"Recipes": {"$DeltaEncoded": True, "Keys": [k for k, _ in entries],
                   "Changed": [{"Kind": "Insert", "Index": i, "Value": r} for i, (k, r) in enumerate(entries) if k in new],
                   "Removed": []}}, lst["$Bundles"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    rl = vanilla / RL
    if not (rl / "RocketLauncher.partialdef").exists():
        raise Fail(f"Mod SDK game data not found under {sdk}")
    if not LAYOUT.exists() or not (ASSETS / "HandPlasmaCannon.fbx").exists() or not (ASSETS / "HandPlasmaCell.fbx").exists():
        raise Fail("forge the cannon first: blender --background --factory-startup --python tools/handcannon/forge_hand_cannon.py -- " + str(ASSETS))
    clips_info = CLIPS_INFO
    if not clips_info.exists() or not CLIPS.exists():
        raise Fail("make its clips first: blender --background --factory-startup --python tools/handcannon/make_hand_clips.py -- " + str(CLIPS))
    if not ROUND_FILE.exists():
        raise Fail("make the Plasma Cannon first (its orb is this one's): python tools/plasma/make_plasma_cannon.py")
    if read_json(rl / "RocketLauncher.partialdef")["$Value"]["Manipulator"]["Guid"] != V["Binding"]:
        raise Fail("the game's rocket launcher isn't where it was (CharacterTools/RocketLauncher)")
    lay = read_json(LAYOUT)
    clips = read_json(clips_info)
    ID = {k: S(k) for k in V} | {"GunIcon": S("GunIcon"), "AmmoIcon": S("AmmoIcon"), "Folder": S("Folder"), "Model": S("model"),
                                 "CellModel": S("cell-model"), "AmmoItem": S("AmmoItem"), "AmmoRecipe": S("AmmoRecipe"),
                                 "Ammo": S("Ammo"), "Round": S("Round"), "Clips": S("clips:Folder")}
    if S("AmmoRecipe") != stable_id(next(r for r in AMMO_RECIPES if r.startswith("hand-cannon:"))):
        raise Fail("the Small Plasma Cell's recipe isn't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")
    written = set()

    def put_def(name, doc, guid, folder=ASSETS):
        put(folder / name, to_json(doc))
        meta(folder / name, guid)
        written.update((folder / name, folder / (name + ".meta")))

    def keep(path, guid, settings=None):
        meta(path, guid, settings)
        written.update((path, Path(str(path) + ".meta")))

    keep(ASSETS, ID["Folder"])
    keep(ASSETS / "HandPlasmaCannon_800.png", ID["GunIcon"])
    keep(ASSETS / "HandPlasmaCell_200.png", ID["AmmoIcon"])
    mapping = {V[k]: ID[k] for k in V}

    # ---- the models: the forged levels' metas, the .model files (the game's materials on their slots)
    materials = {GLOW: GLOW_ID}
    if uses_mandel(lay["materials"]): # (its oculus the Cruiser Turret's terraced bowl, tools/ftbowl.py: the
        # picture glowing in its own lights' green, as its other glow: a hand gun takes no block paint; the Plasma Cannon's
        # white-lit picture till the user: "the white parts of the oculus shares the same color as the green lights")
        materials[MANDEL] = mandelbrot_tinted(vanilla, ASSETS, "HandPlasmaCannon", S, GLOW_SRGB)
        written.update(f for f in ASSETS.iterdir() if f.name.startswith("HandPlasmaCannonMandelbrot"))
    for src in MATERIAL_SOURCES + [RL + "/Models/RocketLauncher/RocketLauncher.model"]:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            materials.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():   # (BrushedMetal: the oculus's petals' walls)
        materials.setdefault(n, ref)
    zero = {"X": 0, "Y": 0, "Z": 0}
    for key, stem, id_key in (("gun", "HandPlasmaCannon", "Model"), ("cell", "HandPlasmaCell", "CellModel")):
        used = lay["materials"][key]
        files = {}
        for f in sorted(ASSETS.iterdir()):
            if f.name.startswith(stem) and f.suffix.lower() in (".fbx", ".gltf") and (f.stem == stem or f.stem.startswith(stem + "_")):
                files[f.name] = S("file:" + f.name)
                keep(f, files[f.name])
        levels = []
        for lod in range(len(used)):
            fbx = stem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"
            if fbx not in files:
                raise Fail(f"{fbx} missing: forge the cannon again")
            levels.append({"AssetReference": "{G}" + files[fbx], "UsedMaterials": used[str(lod)],
                           "Transformations": {"Translation": zero, "Rotation": zero, "Scale": 1}})
        assigns = []
        for n in sorted({m for lod in used.values() for m in lod}):
            if n not in materials:
                raise Fail(f"no game material for the forge's slot {n}")
            assigns.append({"MaterialName": n, "MaterialReference": materials[n]})
        model = {"$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
                 "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
                 "$Value": {"MaterialAssignments": assigns, "MaterialStateOverrides": [], "GeometryAssets": levels,
                            "SnapToGrid": False, "SuggestedModelSize": None,
                            "CollisionShapesAsset": {"AssetReference": "{G}" + files[stem + "_collision.gltf"], "GroupsByFracture": [],
                                                     "GeneratePreciseCollider": True}}}
        f = ASSETS / (stem + ".model")
        if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
            put(f, to_json(model))
        tris, limits = lay["triangles"][key], lay["plans"][key]["limits"]
        over = [t > lim for t, lim in zip(tris, limits)]
        keep(f, ID[id_key], UNLOCK_ALL if any(over[1:]) else UNLOCK_LOD0 if over[0] else None)

    # its model in the hand: its Barrel dummy at the muzzle, unturned as the launcher's (a hand gun turns its shots by it: turned,
    # the orbs flew off to the right), its flash drawn along +X instead (laserfx.along_x); the magazine's place the
    # launcher's
    hand = json.loads(swap(read_text(rl / "RocketLauncher_HandToolModelComponentDefinition.partialdef"), mapping))
    hm = hand["$Value"]["Manipulator"]
    if hm["Model"] != "{G}" + RL_MODEL:
        raise Fail("the launcher's model in the hand isn't as it was (RocketLauncher_HandToolModelComponentDefinition)")
    hm["Model"] = "{G}" + ID["Model"]
    dummies = {c["Value"]["Name"]: c["Value"] for c in hm["Dummies"]["Changed"] if isinstance(c.get("Value"), dict) and "Name" in c["Value"]}
    if "Barrel" not in dummies or "Magazine" not in dummies:
        raise Fail("the launcher's model in the hand has no Barrel or Magazine dummy as it had")
    mag = dummies["Magazine"]["Transform"]["Transform"]["Position"]
    if abs(mag["X"] - lay["magazine"][0]) > 1e-4 or abs(mag["Z"] - lay["magazine"][2]) > 1e-4:
        raise Fail("the launcher's magazine isn't where the forge put the cell (tools/handcannon/forge_hand_cannon.py MAGAZINE)")
    dummies["Barrel"]["Transform"] = {"Transform": {"Position": dict(zip("XYZ", lay["barrel"])), "Orientation": {"X": 0, "Y": 0, "Z": 0, "W": 1}},
                                      "EulerHint": {"X": 0, "Y": 0, "Z": 0}}
    put_def("HandPlasmaCannon_HandToolModelComponentDefinition.partialdef", hand, ID["HandModel"])

    # ---- the cannon: the launcher's binding, prefabs and compositions, ids swapped (it comes with a cell in it)
    for src, dst in COPIES:
        doc = json.loads(swap(read_text(rl / src), mapping))
        if dst == "HandPlasmaCannon_Server.partialdef":
            loaded = False
            for c in doc["$Value"]["Manipulator"]["_entity"]["ObjectBuilders"]["Changed"]:
                if isinstance(c.get("Value"), dict) and "LoadedAmmoItem" in c["Value"]:
                    c["Value"].update({"Ammo": 1, "Projectile": ID["Round"], "LoadedAmmoType": ID["Ammo"], "LoadedAmmoItem": ID["AmmoItem"]})
                    loaded = True
            if not loaded:
                raise Fail("the launcher's server prefab isn't as it was (its loaded rocket)")
        put_def(dst, doc, own(doc))
    for f, wanted in (("HandPlasmaCannon_ServerComposition.partialdef", ("ToolComp", "HandModel", "GunTool")),
                      ("HandPlasmaCannon_ClientComposition.partialdef", ("ToolComp", "HandModel", "Effects", "Audio", "Animation"))):
        text = read_text(ASSETS / f)
        if any(ID[k] not in text for k in wanted):
            raise Fail(f"the launcher's compositions no longer name what they did ({f})")
    # its gun: its cells and round, its reload, its spread
    gun = json.loads(swap(read_text(rl / "RocketLauncher_RocketLauncherGunToolDefinition.partialdef"), mapping))
    gm = gun["$Value"]["Manipulator"]
    if ROCKET not in json.dumps(gm["AmmoTypes"]) or gm.get("MaxCapacity") != 1:
        raise Fail("the launcher's gun definition isn't as it was (its rocket, one at a time)")
    gm["AmmoTypes"] = json.loads(json.dumps(gm["AmmoTypes"]).replace(ROCKET, ID["AmmoItem"]))
    gm.update({"Projectile": ID["Round"], "ReloadTime": RELOAD, "MinAngleDeviation": SPREAD[0], "MaxAngleDeviation": SPREAD[1],
               "MaxADSAngleDeviation": 0})
    put_def("HandPlasmaCannon_GunToolDefinition.partialdef", gun, ID["GunTool"])
    reload = clips["HandPlasmaCannon_Reload"]["length"]
    if abs(reload - RELOAD / 1e7) > 0.02:
        raise Fail(f"its reload clip is {reload} s, its reload {RELOAD / 1e7} s: make them the same")
    # its tool: by a name of its own (the animation controllers know it: hand_states.py)
    tool = json.loads(swap(read_text(rl / "RocketLauncher_ToolComponentDefinition.partialdef"), mapping))
    tm = tool["$Value"]["Manipulator"]
    if tm.get("Name") != hand_states.LAUNCHER:
        raise Fail("the launcher's tool isn't as it was (RocketLauncher_ToolComponentDefinition)")
    tm.update({"Name": hand_states.TOOL_NAME, "DisplayName": GUN_NAME})
    put_def("HandPlasmaCannon_ToolComponentDefinition.partialdef", tool, ID["ToolComp"])
    # its sounds and flash
    audio = json.loads(swap(read_text(rl / "RocketLauncher_ProjectileWeaponAudioDefinition.partialdef"), mapping))
    if "RocketLauncherReload" not in audio["$Value"]["Manipulator"].get("OnReloadAudio", ""):
        raise Fail("the launcher's reload sound isn't as it was (RocketLauncher_ProjectileWeaponAudioDefinition)")
    audio["$Value"]["Manipulator"].update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False})
    put_def("HandPlasmaCannon_ProjectileWeaponAudioDefinition.partialdef", audio, ID["Audio"])
    # (with the Plasma Artillery's fireball, FIREBALL as big: the user, smaller versions on every plasma cannon)
    flash = laserfx.along_x({**laserfx.muzzle_flash(COLOUR, CORE, r=0.075, life=0.12, jets=12, ring=(0.11, 0.17), back=0.0),
                             **laserfx.cannon_blast(COLOUR, CORE, FIREBALL)})
    once = round(max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in flash.values()) + 0.05, 3)
    fx = laserfx.write_effects(vanilla, ASSETS, put_def, lambda k: S("fx:" + k),
                               {"HandPlasmaMuzzle": dict(once=once, light=dict(range=4.0, intensity=22.0, color=COLOUR, life=0.12), emitters=flash)},
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))   # (the Plasma Cannon's plasma pictures)
    effects = json.loads(swap(read_text(rl / "RocketLauncher_ProjectileWeaponEffectsDefinition.partialdef"), mapping))
    em = effects["$Value"]["Manipulator"]
    if not em.get("AlwaysSpawnEffectAtDummy"):
        raise Fail("the launcher's effects aren't as they were (its flash at its Barrel dummy)")
    em["OnFireParticle"] = {"ParticleEffect": fx["HandPlasmaMuzzle"], "Scale": 1}
    em["MaxMuzzleEffectsAtTheSameTime"] = 3   # (2 till its fireball: 1.6 s now, a shot a second at most)
    put_def("HandPlasmaCannon_ProjectileWeaponEffectsDefinition.partialdef", effects, ID["Effects"])

    # ---- its cell on it and in the hand: the launcher's magazine (its prefab, composite, model), our cell's model
    anim = read_json(rl / "RocketLauncher_Client_ProjectileWeaponAnimationDefinition.def")
    av = anim["$Value"]
    if av["Guid"] != V["Animation"] or av["Magazine"] != V["MagPrefab"] or (av["ReloadStartEvent"], av["ReloadEndEvent"]) != ("ReloadStart", "ReloadEnd"):
        raise Fail("the launcher's reload isn't as it was (RocketLauncher_Client_ProjectileWeaponAnimationDefinition)")
    av.update({"Guid": ID["Animation"], "Magazine": ID["MagPrefab"]})
    put_def("HandPlasmaCannon_ProjectileWeaponAnimationDefinition.def", anim, ID["Animation"])
    for src, dst in (("RocketLaunchMagazineSubpart.def", "HandPlasmaCell_Prefab.def"), ("RocketLaunchMagazineSubpart_Composite.def", "HandPlasmaCell_Composite.def"),
                     ("RocketLaunchMagazineSubpart_ModelComponentDefinition.def", "HandPlasmaCell_ModelComponentDefinition.def")):
        raw = read_text(rl / src)
        doc = json.loads(swap(raw, mapping | {MAG_MODEL: ID["CellModel"]}))
        if src.endswith("ModelComponentDefinition.def") and doc["$Value"]["Model"] != "{G}" + ID["CellModel"]:
            raise Fail("the launcher's magazine isn't as it was (its model)")
        put_def(dst, doc, own(doc))

    # ---- its hotbar tile, the cannon as an item, its recipe (the launcher's, and gold thread for its coils)
    tile = read_json(rl / "RocketLauncherToolTileDefinition.def")
    tv = tile["$Value"]
    if tv["Guid"] != V["Tile"]:
        raise Fail("the launcher's tile isn't where it was")
    tv.update({"Guid": ID["Tile"], "Name": GUN_NAME, "ToolPrefab": ID["ServerPrefab"], "Icon": "{G}" + ID["GunIcon"],
               "Description": DESCRIPTION})
    tv["Subcategories"] = [{"Key": S(f"tile:sub:{i}"), "Value": e["Value"]} for i, e in enumerate(tv["Subcategories"])]
    put_def("HandPlasmaCannon_ToolTileDefinition.def", tile, ID["Tile"])
    item = read_json(rl / "Item" / "RocketLauncherItemDefinition.def")
    if item["$Value"]["Guid"] != V["GunItem"]:
        raise Fail("the launcher's item isn't where it was")
    item["$Value"].update({"Guid": ID["GunItem"], "DisplayName": GUN_NAME, "Icon": "{G}" + ID["GunIcon"],
                           "Description": DESCRIPTION})
    put_def("HandPlasmaCannon_Item.def", item, ID["GunItem"])
    gold = read_json(vanilla / GOLD_THREAD)["$Value"]["Outputs"]
    if len(gold) != 1:
        raise Fail("the game's gold thread recipe isn't as it was")
    recipe = read_json(rl / "Item" / "RocketLauncherItemRecipeDefinition.def")
    if recipe["$Value"]["Guid"] != V["GunRecipe"]:
        raise Fail("the launcher's recipe isn't where it was")
    recipe["$Value"]["Guid"] = ID["GunRecipe"]
    recipe["$Value"]["Inputs"] = ([{"Key": S(f"gun:input:{i}"), "Value": dict(e["Value"])} for i, e in enumerate(recipe["$Value"]["Inputs"])]
                                  + [{"Key": S("gun:extra:gold"), "Value": {"Item": gold[0]["Value"]["Item"], "Amount": 2}}])
    recipe["$Value"]["Inputs"] = with_parts(recipe["$Value"]["Inputs"], tech_parts("plasma", "hand"), lambda p: S("gun:part:" + p))
    recipe["$Value"]["Outputs"] = [{"Key": S("gun:output"), "Value": {"Item": ID["GunItem"], "Amount": 1}}]
    put_def("HandPlasmaCannon_ItemRecipeDefinition.def", recipe, ID["GunRecipe"])

    # ---- its ammo: the rocket's item, a Small Plasma Cell; one round of its own (the Plasma Cannon's orb, RANGE m)
    missile = vanilla / CELL_LOOK
    cell = read_json(missile / "RocketLauncherAmmo.def")
    if cell["$Value"]["Guid"] != ROCKET:
        raise Fail("the game's rocket isn't where it was (Items/Ammo/Missile)")
    cell["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"], "MassPerUnit": CELL_MASS,
                           "Description": "1 Shot For Hand Plasma Cannon", "ExplosiveRisk": 0})
    put_def("HandPlasmaCell.def", cell, ID["AmmoItem"])
    cell_recipe = read_json(missile / "RocketLauncherAmmoItemRecipeDefinition.def")
    if cell_recipe["$Value"]["Guid"] != ROCKET_RECIPE:
        raise Fail("the game's rocket recipe isn't where it was")
    inputs = [dict(e["Value"]) for e in cell_recipe["$Value"]["Inputs"]] + [{"Item": URANIUM_ORE, "Amount": 1}]
    cell_recipe["$Value"].update({"Guid": ID["AmmoRecipe"], "Inputs": [{"Key": S(f"ammo:input:{i}"), "Value": e} for i, e in enumerate(inputs)],
                                  "Outputs": [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]})
    put_def("HandPlasmaCell_ItemRecipeDefinition.def", cell_recipe, ID["AmmoRecipe"])
    ammo = read_json(vanilla / "Templates" / "BaseDefinitions" / "Projecticles" / "AmmoRocketLauncher.def")
    if ammo["$Value"]["Guid"] != ROCKET_AMMO or ammo["$Value"]["Capacity"] != 1:
        raise Fail("the rocket's ammo definition isn't as it was (one rocket)")
    ammo["$Value"].update({"Guid": ID["Ammo"], "ProjectileDefinition": ID["Round"], "ExplosiveRisk": 0})
    put_def("HandPlasmaCell_AmmoDefinition.def", ammo, ID["Ammo"])
    rnd = read_json(ROUND_FILE)
    if rnd["$Value"].get("Range", 0) <= RANGE or "ExplosionDefinition" not in rnd["$Value"]:
        raise Fail("the Plasma Cannon's round isn't as it was (PlasmaCell_ProjectileDefinition.def)")
    # (marked as falling under gravity:, the user: its shots
    # "were vanishing at the end of their range in 1g")
    rnd["$Value"].update({"Guid": ID["Round"], "Range": RANGE, "IsAffectedByBulletDrop": True})
    put_def("HandPlasmaOrb_ProjectileDefinition.def", rnd, ID["Round"])

    # ---- its clips: one .animation each (the reload's with the launcher's reload events, where our clip has the cell)
    keep(CLIPS, ID["Clips"])
    clip_ids = {}
    for name, info in clips.items():
        fbx = CLIPS / (name + ".fbx")
        if not fbx.exists():
            raise Fail(f"{fbx.name} missing: make the clips again")
        keep(fbx, S("clip-file:" + name))
        clip_ids[name] = S("clip:" + name)
        doc = {"$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.246"},
               "$Type": "VRage:Keen.VRage.ContentPipeline.Models.Animations.AnimationsAssetData",
               "$Value": {"AssetInformation": {"AssetReference": "{G}" + S("clip-file:" + name)}, "SkipProcessingMissingBones": False,
                          "Events": info["events"], "ReferencePose": "FirstKeyframe", "ReferencePoseSource": None}}
        put_def(name + ".animation", doc, clip_ids[name], folder=CLIPS)
    states = hand_states.write(vanilla, put_def, lambda k: S("controllers:" + k), bundled, clip_ids)

    # ---- the game's tables (Overrides: additions)
    configs = vanilla / "System" / "Configurations"
    tools = read_json(configs / "ToolsConfiguration.def")
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if (tools["$Value"]["Guid"], ammo_cfg["$Value"]["Guid"], floating["$Value"]["Guid"]) != (TOOLS_CONFIG, AMMO_CONFIG, FLOATING_CONFIG):
        raise Fail("the game's tools, ammo or dropped-item tables aren't where they were (System/Configurations)")
    if tools["$Value"]["ItemPrefabs"].get(V["ServerPrefab"]) != V["GunItem"] or tools["$Value"]["GunItems"].get(V["GunTool"]) != V["GunItem"]:
        raise Fail("the game's tools table isn't as it was (the launcher's entries)")
    put_def("HandPlasmaCannon_Tools_Override.partialdef",
            bundled(TOOLS_CONFIG, type_of(tools), {"ItemPrefabs": added([(ID["ServerPrefab"], ID["GunItem"])]),
                                                   "GunItems": added([(ID["GunTool"], ID["GunItem"])])}, tools["$Bundles"]),
            S("override:tools"))
    inventory = read_json(configs / "InventoryConfiguration.def")
    if inventory["$Value"]["Guid"] != INVENTORY_CONFIG or not {V["GunItem"], ROCKET} <= set(inventory["$Value"]["EssentialItems"]):
        raise Fail("the game's inventory table isn't as it was (the launcher and its rocket essential)")
    put_def("HandPlasmaCannon_Essential_Override.partialdef",
            bundled(INVENTORY_CONFIG, type_of(inventory), {"EssentialItems": {"$DeltaEncoded": True, "Removed": [],
                                                                              "Added": [ID["GunItem"], ID["AmmoItem"]]}}, inventory["$Bundles"]),
            S("override:essential"))
    put_def("HandPlasmaCell_AmmoTypes_Override.partialdef",
            bundled(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}, ammo_cfg["$Bundles"]),
            S("override:ammo-types"))
    # (dropped: the launcher's look with the cannon's model; the rocket's with the cell's)
    looks = floating["$Value"]["ItemPrefabs"]
    dropped = {}
    for folder, names, model, ours, item in ((rl / ITEM_LOOK, sorted(p.name for p in (rl / ITEM_LOOK).glob("*.partialdef")), RL_MODEL, ID["Model"], V["GunItem"]),
                                             (missile, CELL_LOOK_FILES, None, ID["CellModel"], ROCKET)):
        docs = {n: read_json(folder / n) for n in names}
        swapped = {own(d): S(f"look:{folder.name}:{n}") for n, d in docs.items()}
        for d in docs.values():
            m = d["$Value"].get("Manipulator") or {}
            if "Model" in m:
                swapped[m["Model"].replace("{G}", "")] = ours
        if looks.get(item) not in swapped:
            raise Fail(f"the dropped look of {item} isn't as it was (FloatingObjectPrefabsConfiguration)")
        for n in names:
            doc = json.loads(swap(read_text(folder / n), swapped))
            stem = ("HandPlasmaCannon" if item == V["GunItem"] else "HandPlasmaCell") + "_Dropped" + n.split(".")[0].replace("RocketLauncherMagazine", "").replace("RocketLauncher", "").replace(" ", "")
            put_def(stem + ".partialdef", doc, own(doc))
        dropped[item] = swapped[looks[item]]
    put_def("HandPlasmaCannon_DroppedLook_Override.partialdef",
            bundled(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["GunItem"], dropped[V["GunItem"]]),
                                                                               (ID["AmmoItem"], dropped[ROCKET])])}, floating["$Bundles"]),
            S("override:dropped-look"))

    # ---- the Gearforge: the cannon after the launcher in its Weapons tab; the cells in its Ammo tab (L.A.S.E.R's list)
    put_def("HandPlasmaCannon_GearforgeWeapons_Override.partialdef",
            insert_after(vanilla, WEAPONS_LIST[0], WEAPONS_LIST[1], [(V["GunRecipe"], S("gearforge:gun"), ID["GunRecipe"])]),
            S("override:gearforge-weapons"))
    if ID["AmmoRecipe"] not in write_ammo_tab(vanilla):
        raise Fail("the Small Plasma Cell's recipe isn't among the Gearforge Ammo tab's")
    out = read_json(vanilla / GEARFORGE / "Gearforge250_InventoryOutDefinition.partialdef")
    if out["$Value"]["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("HandPlasmaCannon_GearforgeOutput_Override.partialdef",
            bundled(GEARFORGE_OUT, out["$Value"]["DefinitionType"],
                    {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["GunItem"], ID["AmmoItem"]]}}, out["$Bundles"]),
            S("override:gearforge-output"))

    for f in sorted(ASSETS.rglob("*")):   # (definitions this no longer writes; the forge's and the clips' files stay)
        if f.is_file() and f not in written and f.name.endswith((".def", ".partialdef", ".animation", ".def.meta", ".partialdef.meta",
                                                                ".animation.meta", ".json")):
            f.unlink()
            print(f"  removed {f.relative_to(ASSETS)} (no longer written)")
    print(f"{GUN_NAME} written: {ASSETS} (gun {ID['GunItem']}, cell {ID['AmmoItem']}): a cell a shot, its orb to {RANGE:g} m, "
          f"its reload {RELOAD / 1e7:g} s; clips {', '.join(f'{n} {c['length']} s' for n, c in clips.items())}; "
          f"controllers {states}; its model {lay['triangles']['gun']} triangles, its cell's {lay['triangles']['cell']}")


if __name__ == "__main__":
    run_main(main)
