#!/usr/bin/env python3
"""Writes the Tesla Gun's Mod SDK content (sdkmod/LASER/Assets/TeslaGun) next to its forged model. No scripts.

The Tesla Gun (the user: "a hand-held tesla gun that fires sustained lightning bolts... without scripts")
is the game's assault rifle (CharacterTools/Rifle): its definitions copied, ids swapped, its hands, sights and reload
as they are, with a model of its own (tools/tesla/forge_tesla_gun.py: the rifle with a Tesla emitter for its barrel).
- one shot a cell (CELL), then it reloads: the Tesla Coil's strike (hitscan, its damage) out to RANGE m, no
  spread, no recoil: its aim's, and the characters' recoil animation (tools/tesla/no_recoil.py). (Till then full auto,
  15 a second, 4 m.)
- Its lightning is the game's own particles: each shot's muzzle effect, one of a set at random: the Tesla Coil's bolts
  (tools/tesla/coil/coilfx.py) from the gun's orb, RANGE m long and narrower, with the gun's own arcs off the orb and along
  its coil (tools/tesla/fx.py); where it strikes, the coil's impact, which takes the lightning away beyond it.
- Its sound: the Tesla Coil's strike, played whole (FIRE_SOUND), and its crack where it strikes.
- Its ammo: Tesla Cells (the rifle magazine copied, its icon tinted: tools/tesla/tint_icons.py), CELL shots each.
- Both made at the Gearforge: the gun in its Weapons tab after the rifle, the cells in its Ammo tab after the rifle
  magazine (inserted into the game's lists: other mods adding to them merge). The Tesla Coil Turret's ammo goes in the Ammo
  tab with them, after the gatling's (tools/tesla/coil/make_tesla_coil.py writes it: run that first), and the Lorentz Cannon's
  after that (tools/tesla/lorentz/make_lorentz_cannon.py).

Usage:  blender --background --factory-startup --python tools/tesla/forge_tesla_gun.py -- sdkmod/LASER/Assets/TeslaGun
        python tools/tesla/tint_icons.py
        python tools/tesla/make_tesla_gun.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import copy
import json
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modtools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
import fx  # noqa: E402
import gunbolt  # noqa: E402
import coilfx # noqa: E402 (since: its shot the Tesla Coil's strike; tools/tesla/coil, on the path through gunbolt)
import no_recoil  # noqa: E402

GUN_NAME, AMMO_NAME = "RFHV Rifle (Future Tech)", "Tesla Cell (Future Tech)" # (the Tesla Gun before, the user: "rename the Tesla Gun to \"RFHV Rifle\"")
SHOT_TICKS = 4                        # a shot every 4 ticks: 15 a second
RATE = fx.rpm_for(SHOT_TICKS)         # rounds a minute (the middle of those that give it)
SHOTS = 60 / SHOT_TICKS               # a second, in fact
RANGE = 40.0 # m: its strike's, and its lightning's (the user: "40m range"; 150 before., the user: "fire a single-shot per clip using
#   the tesla coil projectile instead with 150m length"; a stream of lightning 4 m long before: tools/tesla/gunbolt.py)
GUN_DESCRIPTION = f"Rapid-Fire High-Voltage, {RANGE:g}m" # (the user's words) # (short: the Gearforge cuts long ones off)
# its lightning: the Tesla Coil's bolts (tools/tesla/coil/coilfx.py) from the gun's orb, RANGE m long, its stretches this much as
# wide as the coil's (a hand gun's, close to the eye), without the coil's orb glows (a turret's size: they'd fill the view)
BOLT_WIDTH = (0.4, 0.45, 0.7, 0.8)
COIL_PARTS = ("Bolt", "Strand", "Fork")
LEAD = 0.85                           # m: where along the aim a shot starts (the rifle's 0.2): the orb's own depth in first person.
#   A player's shot starts at the eye (in third person the camera's pivot by the head) and its lightning is drawn from the orb
#   to where the shot ends, so with anything between the eye and the orb (a railing the gun pokes over, a wall it pokes
# through) the lightning went back from the orb through the player (the user: "can fire backwards through the
#   player randomly")
NO_KICK = 1e-7                        # radians up a shot: its recoil
CELL = 5 # shots a cell, then it reloads (the user: "5 shots per clip"; 1 before, 150
#                                       till that day: 10 s of lightning)
AMMO_DESCRIPTION = f"{CELL} Shots For RFHV Rifle"
DAMAGE_PER_SECOND = 1.25              # its damage a second, times the rifle's (the rifle: 600 a minute, a shot every 7 ticks)
DAMAGE_EACH = round(DAMAGE_PER_SECOND * (60 / fx.shot_ticks(600)) / SHOTS, 4)
# a shot's damage to blocks (the user: "a little bit more damage to functional blocks only, without increasing
# the damage it does to armor blocks"; was the rifle's x DAMAGE_EACH, 3.57): a block takes its fragility's flat reduction
# off a hit, then its multiplier (Blocks/Shared/Fragility: functional 2.4 x0.5, structural 4, light armor 4.5, heavy armor
# 20), so up to 4 hurts functional blocks more (0.59 -> 0.80 a hit) and armor and structural blocks still not at all
BLOCK_DAMAGE = 4.0
BLOCK = "235c92de-c788-46f2-aab0-972b2e305115"   # (the game's Block damage type)
UNHURT = {"Structural": "c748fae2-a8fe-4012-9936-cf2a570fa685", "LightArmor": "e41d91c7-4202-4e08-ae71-c9b875af9ccc",
          "HeavyArmor": "ad32019f-0f1e-4b1c-828d-279243fe3b57"}
BEYOND_GAP = 3.0 # m past the hit: where its impact's strip starts taking the bolts away (make:)
IMPULSE = 3                           # its push on what it strikes (the rifle's 10)
COLOUR = (0.30, 0.55, 1.0)            # its lightning's glow (linear): electric blue
CORE = (0.85, 0.92, 1.0)              # and its white-hot core
GLOW = "TeslaGlow"                    # the glowing parts' slot (the forge's)
GLOW_SRGB = (120, 180, 255)           # their colour: the lightning's blue
GLOW_EMISSIVITY = 120                 # how brightly they glow (the game's own glows: 80)
FIRE_SOUND = "event:/LASER/CoilZap" # the Tesla Coil's strike, played whole (the game's electricity loop before)
STRIKE_SOUND = "event:/LASER/CoilStrike" # where it strikes: the Tesla Coil's crack
PRESS_SOUND = "event:/LASER/TriggerPress"              # the mod's silent "shooting" sound (stops the loop on release)
PROJECT = ROOT / "sdkmod" / "LASER"
FORGE_LAYOUT = ROOT / "tools" / "tesla" / "layout.json"
MODEL_STEM, COLLISION = "TeslaGun", "TeslaGun_collision.gltf"
TOOLS_CONFIG = "e4de8d3f-b37e-4427-8fff-0e13a28ff3b7"      # the game's tools table (tool prefab -> item, gun -> item)
AMMO_CONFIG = "07ee91a5-d57d-420e-a5e2-7c912cc26120"       # which ammo an item is
FLOATING_CONFIG = "f26ed8fd-6e7c-48ee-84ed-1d978040ae54"   # what an item looks like dropped
GEARFORGE = "Blocks/Gearforge/250"
GEARFORGE_OUT = "e5ae1e13-4966-4d98-a0bb-4bf891c6dc86"     # its output inventory (what it may hold)
WEAPONS_LIST = ("WeaponItemRecipes.def", "1ee3cb91")        # its Weapons tab's list (the rifle's recipe in it)
AMMO_LIST = ("AmmoItemRecipes.def", "22665bc0")            # its Ammo tab's list (the rifle magazine's)
GATLING_RECIPE = "0d9a3337-cd51-4bd0-9eb5-c0c5d3e5d651"    # (in it: the gatling ammo's)
COIL_RECIPE = stable_id("tesla-coil:AmmoRecipe")           # the Tesla Coil Turret's ammo's (tools/tesla/coil/make_tesla_coil.py)
LORENTZ_RECIPE = stable_id("lorentz-cannon:AmmoRecipe")    # the Lorentz Cannon's ammo's (tools/tesla/lorentz/make_lorentz_cannon.py)
RIFLE_MODEL = "86637bc5-a80c-49b5-a8bf-ada7917416eb"      # the rifle's model (the dropped rifle shows it too)
# the game's materials on the model's slots: the rifle's own (its model's), the block materials, the glass
MATERIAL_MODELS = (("CharacterTools", "Rifle", "Models", "RifleIronSight", "RifleIronSight.model"),)
MATERIAL_DEFS = {"Chrome": "Chrome", "Copper": "Copper", "PaintedMetalGrey": "PaintedMetalGrey", "Glass": "ClearGlass"}
UNLOCK_LOD0 = {"VRage:Keen.VRage.ContentPipeline.Models.ModelAssetSettings": {
    "UnlockLOD0TriangleLimits": True, "UnlockAllLODTriangleLimits": False, "UnlockHigherLODMaterialLimits": False,
    "UnlockMaterialLimits": False, "UnlockMeshPartLimits": False, "UnlockColliderLimits": False,
    "UnlockFracturesLimits": False, "UnlockLODCountLimits": False}}   # (the game's own metas carry these)
# the rifle's own ids (the copies start from these)
V = dict(
    Binding="e91e7d11-8181-4ffe-85c5-b890cfb2eb34", ServerPrefab="eb2e3c27-2542-4274-adfc-a1c82dab9b47",
    ServerComp="c74f053c-b013-4e62-82b5-16a17bf6e822", ClientPrefab="5a7b2926-8141-4b3f-9d45-9c9aebc47611",
    ClientComp=None, GunTool="15598221-dc91-4fd4-9a16-9fb00c9bb90b", Controllable="1f2f3f17-4b97-4b34-b70b-097891ea5dab",
    Audio="c5bb0ace-736d-408d-9357-6c5df3daa131", Effects="6159c5f2-cd80-4202-9caa-817647eed978",
    Recoil="31e95ee3-455e-4c5c-8d6a-bf215b139386", ToolComp="ab8ef5fd-2b2c-45f7-9a20-bd483d7499cc",
    Tile="6cd26304-7e61-4529-a072-e970bda99d55", GunItem="759a8207-9953-4b2d-bd78-8ec3d2e6fe8c",
    GunRecipe="c4c9a667-1e4c-4a80-bf50-0928352631d7",
    AmmoItem="64ceb520-d2f0-433f-88fa-5ddc900b5f60", AmmoRecipe="3b7fe44f-bcb5-444d-8b1c-9da6985e1a3d",
    Ammo="c95b8a8b-4741-4147-99ad-2a8f4b500a05", Projectile="12953d5b-2c87-4f9b-8375-edbe4b25fbdb",
    HandModel="32a9d71e-9385-4b85-b4c0-17cbcd317c3e",
)
# the dropped rifle's look (CharacterTools/Rifle/Items), copied for the gun's own
ITEM_LOOK = dict(Binding="d161a667-25bb-4058-a7cd-391ed659d0f9", ServerPrefab="151ad1c3-e0d8-4346-833c-91234cf09dc5",
                 ServerComp="9c9e2bf4-7d66-40e0-ac09-8fbbeac31c15", ClientPrefab="86a4ef9c-5b6a-443e-aaad-bc4ebf977363",
                 ClientComp="d72fc3a7-ceff-4a0e-843c-0fc25b8ea415", ModelComp="67599566-4430-4008-92b2-b7b5e4fc03c2")
ITEM_FILES = {"RifleItem.partialdef": "TeslaGunItem.partialdef",
              "RifleItem Base_Server.partialdef": "TeslaGunItem_Server.partialdef",
              "RifleItem Base_ServerComposition.partialdef": "TeslaGunItem_ServerComposition.partialdef",
              "RifleItem Base_Client.partialdef": "TeslaGunItem_Client.partialdef",
              "RifleItem Base_ClientComposition.partialdef": "TeslaGunItem_ClientComposition.partialdef",
              "RifleItem_FloatingObjectModelComponent.partialdef": "TeslaGunItem_ModelComponent.partialdef"}
# the game's parts the recipes take besides the rifle's and the magazine's (read from the recipes that make them)
PART_RECIPES = {"PlatinumElectrode": "Components/Refined/PlatinumElectrode/PlatinumElectrodeRefinery_ItemRecipeDefinition.def",
                "GoldThread": "Components/Simple/GoldThread/GoldThreadSmelter_ItemRecipeDefinition.def"}
GUN_EXTRA = [("PlatinumElectrode", 2), ("GoldThread", 2)]   # (its electrodes and its coil)
AMMO_EXTRA = [("GoldThread", 1)]
S = lambda part: stable_id("tesla-gun:" + part)   # noqa: E731
ID = {k: S(k) for k in V} | {"GunIcon": S("GunIcon"), "AmmoIcon": S("AmmoIcon"), "Folder": S("Folder"), "Model": S("model"),
                             "Glow": S("glow:Material"), "GlowTexture": S("glow:Texture"), "GlowImage": S("glow:Image")}


def override(target: str, definition_type: str, manipulator: dict, bundles: dict) -> dict:
    """An Override partial definition: additions to one of the game's own definitions (its tables)."""
    return {"$Bundles": bundles, "$Type": "VRage:Keen.VRage.ContentPipeline.Definitions.PartialDefinitionDiff",
            "$Value": {"BaseDefinition": target, "PartialDefinitionKind": "Override", "Manipulator": manipulator,
                       "DefinitionType": definition_type, "PriorityOverride": False}}


def added(entries) -> dict:
    """A dictionary's added entries [(key, value)], as a partial definition writes them."""
    return {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": [{"$Key": k, "$Value": v} for k, v in entries]}


def type_of(doc):
    t = doc["$Type"]
    return t[:-len("ObjectBuilder")] if t.endswith("ObjectBuilder") else t


def solid_png(width, height, rgb) -> bytes:
    row = b"\x00" + bytes(rgb) * width
    raw = row * height

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def game_part(vanilla, name):
    """A game part's item id (what its recipe makes)."""
    f = vanilla / PART_RECIPES[name]
    if not f.exists():
        raise Fail(f"the game's {name} recipe isn't where it was ({f})")
    outs = read_json(f)["$Value"]["Outputs"]
    if len(outs) != 1:
        raise Fail(f"the game's {name} recipe makes {len(outs)} things, not one")
    return outs[0]["Value"]["Item"]


def insert_after(vanilla, list_file, list_guid8, recipes):
    """An Override putting recipes [(after which, key, recipe)] in one of the Gearforge's tabs' lists, each right after
    another (a keyed list: other mods' insertions merge with it)."""
    lst = read_json(vanilla / GEARFORGE / list_file[0])
    v = lst["$Value"]
    entries = [(e["Key"], e["Value"]) for e in v["Recipes"]]
    for after, key, recipe in recipes:
        at = next((i for i, e in enumerate(entries) if e[1] == after), None)
        if not v["Guid"].startswith(list_guid8) or at is None:
            raise Fail(f"the Gearforge's list {list_file[0]} isn't as it was (with {after} in it)")
        entries.insert(at + 1, (key, recipe))
    new = {key for _, key, _ in recipes}
    return override(v["Guid"], type_of(lst), {"Recipes": {"$DeltaEncoded": True, "Keys": [k for k, _ in entries],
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
    rifle = vanilla / "CharacterTools" / "Rifle"
    if not (rifle / "Rifle.partialdef").exists():
        raise Fail(f"Mod SDK game data not found under {sdk}")
    assets = PROJECT / "Assets" / "TeslaGun"
    if not FORGE_LAYOUT.exists() or not (assets / "TeslaGun.fbx").exists() or not (assets / "TeslaGun_800.png").exists():
        raise Fail("forge the gun first: blender --background --factory-startup --python tools/tesla/forge_tesla_gun.py -- " + str(assets))
    if not (assets / "TeslaCell_200.png").exists():
        raise Fail("TeslaCell_200.png missing: run python tools/tesla/tint_icons.py first")
    lay = read_json(FORGE_LAYOUT)
    meta(assets, ID["Folder"])
    meta(assets / "TeslaGun_800.png", ID["GunIcon"])
    meta(assets / "TeslaCell_200.png", ID["AmmoIcon"])
    written = {"TeslaGun_800.png", "TeslaGun_800.png.meta", "TeslaCell_200.png", "TeslaCell_200.png.meta"}

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
        written.update((name, name + ".meta"))

    def own(doc):
        v = doc["$Value"]
        return v["Manipulator"]["Guid"] if "Manipulator" in v else v["Guid"]

    client = read_json(rifle / "Rifle_Client.partialdef")
    V["ClientComp"] = client["$Value"]["Manipulator"]["_entity"]["Definition"]
    if read_json(rifle / "Rifle.partialdef")["$Value"]["Manipulator"]["Guid"] != V["Binding"]:
        raise Fail("the game's rifle isn't where it was (CharacterTools/Rifle)")
    mapping = {V[k]: ID[k] for k in V}

    # ---- its glow: the game's green glow in the lightning's blue
    green = vanilla / "BlockMaterials"
    mat0 = read_json(green / "EmissiveGreen.def")
    cm = read_json(green / "EmissiveGreen" / "EmissiveGreen_cm.comptex")
    picture = next((s["Texture"] for s in cm["$Value"]["PresetModel"]["TextureSourceModels"] if s.get("Texture")), None)
    if not picture:
        raise Fail("the game's green glow isn't as it was (BlockMaterials/EmissiveGreen)")
    png = solid_png(16, 16, GLOW_SRGB)
    if not (assets / "TeslaGlow.png").exists() or (assets / "TeslaGlow.png").read_bytes() != png:
        (assets / "TeslaGlow.png").write_bytes(png)
    meta(assets / "TeslaGlow.png", ID["GlowImage"])
    written.update(("TeslaGlow.png", "TeslaGlow.png.meta"))
    for s in cm["$Value"]["PresetModel"]["TextureSourceModels"]:
        if s.get("Texture") == picture:
            s["Texture"] = "{G}" + ID["GlowImage"]
    put_def("TeslaGlow_cm.comptex", cm, ID["GlowTexture"])
    mat0["$Value"].update({"Guid": ID["Glow"], "ColorMetalTexture": "{G}" + ID["GlowTexture"], "EmissivityMultiplier": GLOW_EMISSIVITY})
    put_def("TeslaGlow.def", mat0, ID["Glow"])

    # ---- its model: the forged levels' metas, the .model (the game's materials on its slots)
    files = {}
    for f in sorted(assets.iterdir()):
        if f.name.startswith(MODEL_STEM) and f.suffix.lower() in (".fbx", ".gltf"):
            files[f.name] = S("file:" + f.name)
            meta(f, files[f.name])
            written.update((f.name, f.name + ".meta"))
    materials = {GLOW: ID["Glow"]}
    for parts in MATERIAL_MODELS:
        for m in read_json(vanilla.joinpath(*parts))["$Value"]["MaterialAssignments"]:
            materials.setdefault(m["MaterialName"], m["MaterialReference"])
    for slot, name in MATERIAL_DEFS.items():
        materials[slot] = read_json(vanilla / "BlockMaterials" / f"{name}.def")["$Value"]["Guid"]
    used = lay["materials"]["gun"]
    zero = {"X": 0, "Y": 0, "Z": 0}
    levels = []
    for lod in range(len(used)):
        fbx = MODEL_STEM + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"
        if fbx not in files:
            raise Fail(f"{fbx} missing: forge the gun again")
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
                        "CollisionShapesAsset": {"AssetReference": "{G}" + files[COLLISION], "GroupsByFracture": [],
                                                 "GeneratePreciseCollider": True}}}
    f = assets / (MODEL_STEM + ".model")
    if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
        put(f, to_json(model))
    over = lay["triangles"]["gun"][0] > lay["plans"]["gun"]["limits"][0]
    meta(f, ID["Model"], UNLOCK_LOD0 if over else None)
    written.update((f.name, f.name + ".meta"))

    # its model in the hand, its Barrel dummy at the orb (where the bolts leave)
    hand = read_json(rifle / "Rifle_HandToolModelComponentDefinition.partialdef")
    hm = hand["$Value"]["Manipulator"]
    if hm["Guid"] != V["HandModel"] or hm["Model"] != "{G}" + RIFLE_MODEL:
        raise Fail("the rifle's model in the hand isn't as it was (Rifle_HandToolModelComponentDefinition)")
    hm.update({"Guid": ID["HandModel"], "Model": "{G}" + ID["Model"]})
    barrel = [c["Value"] for c in hm["Dummies"]["Changed"] if isinstance(c.get("Value"), dict) and c["Value"].get("Name") == "Barrel"]
    if len(barrel) != 1:
        raise Fail("the rifle's model in the hand has no Barrel dummy as it had")
    barrel[0]["Transform"]["Transform"]["Position"] = dict(zip("XYZ", lay["barrel"]))
    put_def("TeslaGun_HandToolModelComponentDefinition.partialdef", hand, ID["HandModel"])

    # ---- the gun: the rifle's binding, prefabs and compositions, ids swapped (it comes loaded with a cell)
    for src, dst in (("Rifle.partialdef", "TeslaGun.partialdef"), ("Rifle_Server.partialdef", "TeslaGun_Server.partialdef"),
                     ("Rifle_ServerComposition.partialdef", "TeslaGun_ServerComposition.partialdef"),
                     ("Rifle_Client.partialdef", "TeslaGun_Client.partialdef"),
                     ("Rifle_ClientComposition.partialdef", "TeslaGun_ClientComposition.partialdef")):
        doc = json.loads(swap(read_text(rifle / src), mapping))
        if dst == "TeslaGun_Server.partialdef":
            loaded = False
            for c in doc["$Value"]["Manipulator"]["_entity"]["ObjectBuilders"]["Changed"]:
                if isinstance(c.get("Value"), dict) and "LoadedAmmoItem" in c["Value"]:
                    c["Value"].update({"Projectile": ID["Projectile"], "LoadedAmmoType": ID["Ammo"], "LoadedAmmoItem": ID["AmmoItem"],
                                       "Ammo": CELL})
                    loaded = True
            if not loaded:
                raise Fail("the rifle's server prefab isn't as it was (its loaded magazine)")
        put_doc = put_def
        put_doc(dst, doc, own(doc))
    if ID["Recoil"] not in read_text(assets / "TeslaGun_ClientComposition.partialdef"):
        raise Fail("the rifle's client composition no longer names its recoil (Rifle_RecoilPatternDefinition)")

    # its gun definition: its own ammo and round, its rate, no spread
    gun = json.loads(swap(read_text(rifle / "Rifle_GunToolDefinition.partialdef"), mapping))
    gm = gun["$Value"]["Manipulator"]
    if ID["AmmoItem"] not in json.dumps(gm["AmmoTypes"]) or gm["Projectile"] != ID["Projectile"]:
        raise Fail("the rifle's gun definition isn't as it was (its ammo or round)")
    gm.update({"RoundsPerMinute": RATE, "MaxAngleDeviation": 0, "MinAngleDeviation": 0, "MaxADSAngleDeviation": 0,
               "ProjectileLead": LEAD})
    put_def("TeslaGun_GunToolDefinition.partialdef", gun, ID["GunTool"])
    if fx.shot_ticks(RATE) != SHOT_TICKS:
        raise Fail(f"{RATE} a minute isn't a shot every {SHOT_TICKS} ticks")
    # its controllable, recoil, sounds and effects
    ctrl = read_json(rifle / "Rifle_Client_GunToolControllableDefinition.def")
    ctrl["$Value"]["Guid"] = ID["Controllable"]
    put_def("TeslaGun_GunToolControllableDefinition.def", ctrl, ID["Controllable"])
    recoil = read_json(rifle / "Rifle_RecoilPatternDefinition.def")
    rv = recoil["$Value"]
    if rv["Guid"] != V["Recoil"]:
        raise Fail("the rifle's recoil isn't where it was")
    if not {"VerticalStep", "FirstShotVerticalMultiplier", "HorizontalAmplitude", "HorizontalNoiseAmplitude", "ShakePowerPerRadian"} <= set(rv):
        raise Fail("the rifle's recoil isn't as it was (Rifle_RecoilPatternDefinition)")
    # (no kick and no shake. Not quite none: the game wants a step over 0 and quietly makes a 0 into 1, a radian up each shot,
    #, the user: "the aim gets [forced] into the sky while firing")
    rv.update({"Guid": ID["Recoil"], "VerticalStep": NO_KICK, "FirstShotVerticalMultiplier": 1, "HorizontalAmplitude": 0,
               "HorizontalNoiseAmplitude": 0, "ShakePowerPerRadian": 0})
    put_def("TeslaGun_RecoilPatternDefinition.def", recoil, ID["Recoil"])
    # its tool: the rifle's, by a name of its own, which the characters' animation controllers know as the rifle but for
    # its recoil (tools/tesla/no_recoil.py)
    tool = read_json(rifle / "Rifle_ToolComponentDefinition.partialdef")
    tm = tool["$Value"]["Manipulator"]
    if tm["Guid"] != V["ToolComp"] or tm["Name"] != no_recoil.RIFLE:
        raise Fail("the rifle's tool isn't as it was (Rifle_ToolComponentDefinition)")
    tm.update({"Guid": ID["ToolComp"], "Name": no_recoil.TOOL_NAME})
    put_def("TeslaGun_ToolComponentDefinition.partialdef", tool, ID["ToolComp"])
    for f in ("TeslaGun_ServerComposition.partialdef", "TeslaGun_ClientComposition.partialdef"):
        if ID["ToolComp"] not in read_text(assets / f):
            raise Fail(f"the rifle's compositions no longer name its tool ({f})")
    still = no_recoil.write(vanilla, put_def, lambda k: S("controllers:" + k), override)
    audio = read_json(rifle / "Rifle_ProjectileWeaponAudioDefinition.partialdef")
    audio["$Value"]["Manipulator"].update({"Guid": ID["Audio"], "OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False,
                                           "OnShootingAudio": PRESS_SOUND})
    put_def("TeslaGun_ProjectileWeaponAudioDefinition.partialdef", audio, ID["Audio"])
    interval = SHOT_TICKS / 60
    if "housing" not in lay:
        raise Fail("the forge's layout has no housing: forge the gun again")
    spec = fx.tesla_effects(COLOUR, CORE, interval, tuple(lay["housing"]))
    # (since: each shot one of the Tesla Coil's strikes, its bolts from the gun's orb RANGE m out with the gun's own
    # arcs; its impact (the bolts beyond the hit taken away) the coil's)
    on_gun = spec.pop("TeslaBolt")
    spec.pop("TeslaImpact")
    saved = coilfx.REACH, coilfx.JOINTS, coilfx.STRETCHES, coilfx.MERGE
    coilfx.REACH = RANGE
    coilfx.JOINTS = tuple(z for z in saved[1] if z < RANGE) + (RANGE,)
    if coilfx.MERGE >= RANGE:   # (its outer bolts joining the first two short of its reach: a joint by 0.6 of the way)
        coilfx.MERGE = max(z for z in coilfx.JOINTS if z <= 0.6 * RANGE)
    coilfx.STRETCHES = tuple((m, atlas, half * w, weight) for (m, atlas, half, weight), w in zip(saved[2], BOLT_WIDTH))
    try:
        coil = coilfx.coil_effects(COLOUR, CORE, gunbolt.ORB[0], gunbolt.ORB[1])
    finally:
        coilfx.REACH, coilfx.JOINTS, coilfx.STRETCHES, coilfx.MERGE = saved
    for v in coilfx.VARIANTS:
        strike = coil["CoilBolt" + v]
        bolts_only = {k: e for k, e in strike["emitters"].items() if k.startswith(COIL_PARTS)}
        spec["TeslaBolt" + v] = dict(on_gun, once=strike["once"], emitters={**on_gun["emitters"], **bolts_only})
    spec["TeslaImpact"] = copy.deepcopy(coil["CoilImpact"])
    # (its strip taking the bolts away beyond the hit starts BEYOND_GAP m past it, the user: "the rapid-fire
    # high-voltage shot effect has black boxes in it that cover the effect": negative light over the struck block's fire, sparks
    # and smoke (they have alpha) erased their light, a dark flat wedge. The bolts in that gap are mostly in or behind what
    # was struck. The Tesla Coil Turret's impact keeps its strip at the hit)
    beyond = spec["TeslaImpact"]["emitters"]["Beyond"]
    if beyond.get("offset", (0, 0, 0)) != (0, 0, 0):
        raise Fail("the Tesla Coil's strip beyond the hit isn't at the hit any more")
    beyond["offset"] = (0, -BEYOND_GAP, 0)
    effects = fx.write_effects(vanilla, assets, put_def, lambda k: S("fx:" + k), spec)
    bolts = fx.write_set(vanilla, put_def, lambda k: S("fx:" + k), "TeslaBoltSet", [effects["TeslaBolt" + v] for v in coilfx.VARIANTS])
    kept = fx.slots(SHOTS, max(fx.longest_life(spec["TeslaBolt" + v]) for v in coilfx.VARIANTS))   # (the ring outlasts its particles)
    muzzle = read_json(rifle / "Rifle_ClientGunToolEffectsDefinition.partialdef")
    muzzle["$Value"]["Manipulator"].update({"Guid": ID["Effects"], "OnFireParticle": {"ParticleEffect": bolts},
                                            "MaxMuzzleEffectsAtTheSameTime": kept})
    put_def("TeslaGun_EffectsDefinition.partialdef", muzzle, ID["Effects"])
    # (no tracer since v8; its impacts on everything, facing back along the shot at their own size: gunbolt.beyond)
    visuals = fx.write_visuals(vanilla, put_def, lambda k: S("round:" + k), "TeslaBolt", effects["TeslaImpact"], None,
                               facing="IncidentDirection", scale=1.0, sound=STRIKE_SOUND, everything=True)

    # its hotbar tile, the gun as an item, its recipe (the rifle's, and electrodes and gold for its coil)
    tile = read_json(rifle / "Rifle_ToolTileDefinition.def")
    tv = tile["$Value"]
    tv.update({"Guid": ID["Tile"], "Name": GUN_NAME, "ToolPrefab": ID["ServerPrefab"], "Icon": "{G}" + ID["GunIcon"],
               "Description": GUN_DESCRIPTION}) # (the Gearforge's: the user)
    tv["Subcategories"] = [{"Key": S(f"tile:sub:{i}"), "Value": e["Value"]} for i, e in enumerate(tv["Subcategories"])]
    put_def("TeslaGun_ToolTileDefinition.def", tile, ID["Tile"])
    item = read_json(rifle / "Items" / "Rifle_ItemDefinition.def")
    item["$Value"].update({"Guid": ID["GunItem"], "DisplayName": GUN_NAME, "Icon": "{G}" + ID["GunIcon"], "Description": GUN_DESCRIPTION})
    put_def("TeslaGun_Item.def", item, ID["GunItem"])
    recipe = read_json(rifle / "Items" / "RifleItemRecipeDefinition.def")
    if recipe["$Value"]["Guid"] != V["GunRecipe"]:
        raise Fail("the rifle's recipe isn't where it was")
    recipe["$Value"]["Guid"] = ID["GunRecipe"]
    recipe["$Value"]["Inputs"] = ([{"Key": S(f"gun:input:{i}"), "Value": dict(e["Value"])} for i, e in enumerate(recipe["$Value"]["Inputs"])]
                                  + [{"Key": S(f"gun:extra:{n}"), "Value": {"Item": game_part(vanilla, n), "Amount": k}} for n, k in GUN_EXTRA])
    recipe["$Value"]["Outputs"] = [{"Key": S("gun:output"), "Value": {"Item": ID["GunItem"], "Amount": 1}}]
    put_def("TeslaGun_ItemRecipeDefinition.def", recipe, ID["GunRecipe"])

    # ---- its ammo: the rifle magazine copied, CELL shots of its round
    mag = vanilla / "Items" / "Ammo" / "RifleMagazine"
    ammo_item = read_json(mag / "RifleMagazineItem.def")
    if ammo_item["$Value"]["Guid"] != V["AmmoItem"]:
        raise Fail("the rifle magazine isn't where it was")
    ammo_item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"],
                                "Description": AMMO_DESCRIPTION, "ExplosiveRisk": 0})
    put_def("TeslaCell.def", ammo_item, ID["AmmoItem"])
    ammo_recipe = read_json(mag / "RifleMagazineItemRecipeDefinition.def")
    ammo_recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    ammo_recipe["$Value"]["Inputs"] = ([{"Key": S(f"ammo:input:{i}"), "Value": dict(e["Value"])} for i, e in enumerate(ammo_recipe["$Value"]["Inputs"])]
                                       + [{"Key": S(f"ammo:extra:{n}"), "Value": {"Item": game_part(vanilla, n), "Amount": k}} for n, k in AMMO_EXTRA])
    ammo_recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("TeslaCell_ItemRecipeDefinition.def", ammo_recipe, ID["AmmoRecipe"])
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    ammo = read_json(rounds / "AmmoRifle.def")
    if ammo["$Value"]["Guid"] != V["Ammo"]:
        raise Fail("the rifle's ammo definition isn't where it was")
    ammo["$Value"].update({"Guid": ID["Ammo"], "ProjectileDefinition": ID["Projectile"], "ExplosiveRisk": 0, "Capacity": CELL})
    put_def("TeslaCell_AmmoDefinition.def", ammo, ID["Ammo"])
    # its round: the Tesla Coil's strike (tools/tesla/coil/make_tesla_coil.py: its damage, push, crater,
    # stopping at the first thing it meets), RANGE m long, its look the gun's
    coil_round = assets.parent / "TeslaCoil" / "CoilBolt_ProjectileDefinition.def"
    if not coil_round.exists():
        raise Fail(f"make the Tesla Coil first: python tools/tesla/coil/make_tesla_coil.py ({coil_round})")
    rnd = read_json(coil_round)
    rv = rnd["$Value"]
    if "HitscanProjectileDefinition" not in rnd["$Type"] or BLOCK not in rv["DamageTypeToDamage"]:
        raise Fail("the Tesla Coil's strike isn't as it was (hitscan, with block damage)")
    rv.update({"Guid": ID["Projectile"], "Range": RANGE, "Visuals": visuals})
    damage = rv["DamageTypeToDamage"]
    put_def("TeslaBolt_ProjectileDefinition.def", rnd, ID["Projectile"])

    # ---- the game's tables (Overrides: additions)
    configs = vanilla / "System" / "Configurations"
    tools = read_json(configs / "ToolsConfiguration.def")
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if (tools["$Value"]["Guid"], ammo_cfg["$Value"]["Guid"], floating["$Value"]["Guid"]) != (TOOLS_CONFIG, AMMO_CONFIG, FLOATING_CONFIG):
        raise Fail("the game's tools, ammo or dropped-item tables aren't where they were (System/Configurations)")
    if tools["$Value"]["ItemPrefabs"].get(V["ServerPrefab"]) != V["GunItem"] or tools["$Value"]["GunItems"].get(V["GunTool"]) != V["GunItem"]:
        raise Fail("the game's tools table isn't as it was (the rifle's entries)")
    put_def("TeslaGun_Tools_Override.partialdef",
            override(TOOLS_CONFIG, type_of(tools), {"ItemPrefabs": added([(ID["ServerPrefab"], ID["GunItem"])]),
                                                    "GunItems": added([(ID["GunTool"], ID["GunItem"])])}, tools["$Bundles"]),
            S("override:tools"))
    put_def("TeslaGun_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}, ammo_cfg["$Bundles"]),
            S("override:ammo-types"))
    looks = floating["$Value"]["ItemPrefabs"]
    if looks.get(V["GunItem"]) != ITEM_LOOK["ServerPrefab"]:
        raise Fail("the dropped rifle's look isn't as it was (FloatingObjectPrefabsConfiguration)")
    item_map = {ITEM_LOOK[k]: S("item:" + k) for k in ITEM_LOOK} | {RIFLE_MODEL: ID["Model"]}
    for src, dst in ITEM_FILES.items():   # (the dropped gun: the dropped rifle's look, the gun's model)
        doc = json.loads(swap(read_text(rifle / "Items" / src), item_map))
        put_def(dst, doc, own(doc))
    put_def("TeslaGun_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["GunItem"], S("item:ServerPrefab")),
                                                                                (ID["AmmoItem"], looks[V["AmmoItem"]])])},
                     floating["$Bundles"]),
            S("override:dropped-look"))

    # ---- the Gearforge: the gun after the rifle in its Weapons tab; the cells, the coil's ammo and the Laser Cannon's in
    # L.A.S.E.R's own Future Tech Ammo tab (tools/turretbase.py AMMO_RECIPES, written by L.A.S.E.R's make scripts:
    # till then one Override of the game's Ammo list here)
    put_def("TeslaGun_GearforgeWeapons_Override.partialdef",
            insert_after(vanilla, WEAPONS_LIST, WEAPONS_LIST[1], [(V["GunRecipe"], S("gearforge:gun"), ID["GunRecipe"])]),
            S("override:gearforge-weapons"))
    out = read_json(vanilla / GEARFORGE / "Gearforge250_InventoryOutDefinition.partialdef")
    if out["$Value"]["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("TeslaGun_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["$Value"]["DefinitionType"],
                     {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["GunItem"], ID["AmmoItem"]]}},
                     out["$Bundles"]),
            S("override:gearforge-output"))

    for f in sorted(assets.iterdir()):   # (what this no longer writes; a particle texture's picture stays with its settings)
        if f.is_file() and f.name not in written and f.name.split(".")[0] + ".comptex" not in written:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    print(f"{GUN_NAME} written: {assets} (gun {ID['GunItem']}, ammo {ID['AmmoItem']}): the Tesla Coil's strike, {RANGE:g} m, "
          f"damage {damage}, {CELL} shot(s) a cell; no recoil ({still}); "
          f"{kept} muzzle effects kept; its model {lay['triangles']['gun']} triangles")


if __name__ == "__main__":
    run_main(main)
