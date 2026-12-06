"""The 15m Artillery's hinge (night, the user: "a copy of the 15m fixed artillery, call it just "15m Artillery" allow
the 15m copy to be a hinge block as well as a gun without scripts if possible; to hold the gun housing on it's head, so it can be
aimed up and down with the degree slider from having the hinge options in the grid menu for the gun").

The game's 2.5 m Hinge (its definitions copied, ids swapped) as the howitzer's plinth and carriage (tools/fixed/
forge_hinge_artillery.py). Its head is the 15m Artillery Gun (make_fixed_guns.py's artillery15, a type of top of its own): the
hinge makes it on a grid of its own at the trunnions and turns it between the forge's limits (positive: the muzzle up), at most
SPEED, strong enough for the gun (HOLD). The gun's ammo and power go through it (the game's conveyor link across joints, both
sides'); its card is the build menu's static weapons'. make_fixed_guns.py writes it after the gun.

a stand (the hinge without its gun) and a gun mount (the gun's card, keyed into the stand) were tried and pulled (the
user: "only have the gun and stand be placeable together at the same time"; Workshop Mod Content/Unused Mod Content has them).
Its prefabs' direct control is SPEED (the game's 1 rad/s is over it: an error per prefab in every log).
"""
import json
import math

from fttools import Fail, ROOT, meta, put, read_json, read_text, stable_id, swap, to_json
from turretbase import (MIN_BLOCK_MASS, block_space, by_guid, collision_cells, emplacement_fragility, mass_of, material_unlock,
                        scale_recipe, vec, weapon_description, with_parts)
from ftblock import LATE, METAL, PAINTED
import paint

STEM = "Artillery15"
HINGE = ("Blocks", "Hinge", "250")
COPIES = {   # the game's 2.5 m Hinge's definitions: ours ({stem}), its own id's key
    "Hinge250.partialdef": ("{stem}.partialdef", "Binding"),
    "Hinge250_Server.partialdef": ("{stem}_Server.partialdef", "ServerPrefab"),
    "Hinge250_ServerComposition.partialdef": ("{stem}_ServerComposition.partialdef", "ServerComp"),
    "Hinge250_Client.partialdef": ("{stem}_Client.partialdef", "ClientPrefab"),
    "Hinge250_ClientComposition.partialdef": ("{stem}_ClientComposition.partialdef", "ClientComp"),
    "Hinge250_BlockModelDefinition.partialdef": ("{stem}_BlockModelDefinition.partialdef", "BlockModel"),
    "Hinge250_BreakableBlockDefinition.partialdef": ("{stem}_BreakableBlockDefinition.partialdef", "Breakable"),
    "Hinge250_HingePowerableBlockDefinition.partialdef": ("{stem}_PowerableBlockDefinition.partialdef", "Powerable"),
    "Hinge250_HingeDefinition.partialdef": ("{stem}_HingeDefinition.partialdef", "Hinge"),
    "Hinge250_Client_Hinge_BlockEffectsComponentDefinition.partialdef": ("{stem}_BlockEffectsComponentDefinition.partialdef", "Effects"),
}
MODELS = {"Model": "base", "FractureModel": "fractured", "DamagedModel": "deformed"}   # (the hinge's model fields: our kinds)
PIVOT_DUMMY = "b80cb7d1-126f-406e-a1c7-6410109f3c1d"   # the joints' pivot dummies' type
LAUNCHER = ("Blocks", "RocketLauncher", "500")         # its large underside port's dummy (the Fixed Artillery Cannon's)
SPEED = 0.5236     # its fastest turn (rad/s: 30 degrees a second; the game's hinges' a turn a second)
HOLD = 4.0         # its strength: this many times what holds its gun level, its weight 5 m out in a planet's gravity
COST = 4           # the Rocket Turret's parts this many times (its gun the Fixed Artillery Cannon's other 8), x2 as the 5 m guns'
WEIGHT = 4         # the Rocket Turret's weight this many times (its gun 8: the Fixed Artillery Cannon's 12 between them)
PARTS = [("UltraResistantPlate", 2), ("AdvancedCompressor", 1)]
ORDER = 18         # its card's place among the static weapons (the Fixed Artillery Cannon's 17)


def pivot_dummy(at):
    """A joint's pivot dummy at at (Blender), turned so its axis (its +Z) runs along the block's X: the hinge turns its head
    about it, positive angles (the game's: right-handed about the pivot's +Z, as its own heads' 0 to 180 show) raising the
    block's front."""
    h = 0.70710677
    return {"Name": "Pivot", "Transform": {"Transform": {"Position": block_space(at), "Orientation": {"X": 0, "Y": h, "Z": 0, "W": h}},
                                         "EulerHint": vec(0, 90, 0)},
            "Scale": vec(1, 1, 1), "Type": PIVOT_DUMMY, "SupportingFracture": None, "HighlightSection": None}


def mat_of(part):
    m = part.split("-", 1)[1]
    return m[:-len("_Subpart")] if m.endswith("_Subpart") else m


def write(vanilla, g, lay_head, head_ids, ids, shared, head_mass, subcategory, build_time):
    """The hinge under the gun g (make_fixed_guns.py's: its layout, its ids, the materials' ids and paint it used, its mass)."""
    S = lambda name: stable_id("artillery15-hinge:" + name)   # noqa: E731
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / STEM
    layout_file = ROOT / "tools" / "fixed" / "artillery15_base.json"
    if not (assets / f"{STEM}_Base.fbx").exists() or not layout_file.exists():
        raise Fail(f"forge it first: blender --background --factory-startup --python tools/fixed/forge_hinge_artillery.py -- "
                   f"{assets} {assets.parent / g['stem']}")
    lay = read_json(layout_file)
    if lay["head"] != g["stem"] or lay["pivot"][1] != lay_head["pivot"][1] or lay["limits"] != lay_head["limits"]:
        raise Fail("the 15m Artillery's hinge and gun weren't forged together: forge them again")
    lo, hi = lay["limits"]
    if not lo < 0 < hi:
        raise Fail(f"the 15m Artillery's limits {lay['limits']} don't hold 0 (its menu crashes the game on such a hinge)")
    folder = vanilla.joinpath(*HINGE)
    meta(assets, S("Folder"))
    written = set()
    game2 = read_json(vanilla / "Templates" / "Blocks" / "Breakable" / "Hinges_Server.partialdef")["$Bundles"]["Game2"]

    def put_def(name, doc, guid):
        if "Game2:" in json.dumps(doc["$Value"]) and "Game2" not in doc["$Bundles"]:   # (a game type named: its bundle in the header)
            doc["$Bundles"] = {"Game2": game2, **doc["$Bundles"]}
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
        written.update((name, name + ".meta"))

    # ---- its models: the forged files' metas, the .model files (the game's materials, its panels in the block's paint)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):
        if not m.with_suffix("").exists():
            m.unlink()
    for f in sorted(assets.iterdir()):
        if f.name.startswith(STEM + "_") and f.suffix.lower() in (".fbx", ".gltf", ".png"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
            written.update((f.name, f.name + ".meta"))
    model_ids = {}
    for kind in MODELS.values():
        used = lay["materials"][kind]
        assigns = []
        for n in sorted({m for lod in used.values() for m in lod}):
            ref = ids.get(n) or ids.get(n[:-len("_Subpart")] if n.endswith("_Subpart") else n)
            if not ref:
                raise Fail(f"{g['hinge']}: no game material for slot {n}")
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared)})
        part = STEM + {"base": "_Base", "fractured": "_Fractured", "deformed": "_Deformed"}[kind]
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": assigns,
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[part + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
                     "UsedMaterials": used[str(lod)],
                     "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 else vec(0, 0, 0), "Rotation": vec(0, 0, 0), "Scale": 1}}
                    for lod in range(len(used))],
                "SnapToGrid": False,
                "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + files[part + "_collision.gltf"], "GroupsByFracture": [],
                                         "GeneratePreciseCollider": True},
            },
        }
        f = assets / (part + ".model")
        if not f.exists() or read_json(f) != model:
            put(f, to_json(model))
        model_ids[kind] = S("model:" + kind)
        meta(f, model_ids[kind], material_unlock(lay, kind))
        written.update((f.name, f.name + ".meta"))

    # ---- the definitions: the hinge's, ids swapped (its own, its models', its icon's)
    their_model = read_json(folder / "Hinge250_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    their_block = read_json(folder / "Hinge250_HingePowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    ID = {key: S(key) for _, key in COPIES.values()}
    ID.update(Recipe=S("Recipe"), Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"))
    mapping = {read_json(folder / src)["$Value"]["Manipulator"]["Guid"]: ID[key] for src, (_, key) in COPIES.items()}
    for field, kind in MODELS.items():
        mapping[their_model[field].replace("{G}", "")] = model_ids[kind]
    mapping[their_block["UIData"]["Icon"].replace("{G}", "")] = files[f"{STEM}_200.png"]
    docs = {dst.format(stem=STEM): (json.loads(swap(read_text(folder / src), mapping)), key) for src, (dst, key) in COPIES.items()}

    def manip(name):
        d = docs[name.format(stem=STEM)][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name and icon, recipe, weight, card, the 5 m guns' durability; mounted by its plinth's underside
    manip("{stem}_PowerableBlockDefinition.partialdef").update(
        {"UIData": {"Name": g["hinge"], "Icon": "{G}" + files[f"{STEM}_200.png"]}, "Recipe": ID["Recipe"], "Density": ID["Density"],
         "BlockKind": ID["Kind"], "MountPointGeneratorSettings": {"Directions": "Down"},
         "Fragility": emplacement_fragility(vanilla, put_def, S("fragility"), f"{STEM}_Fragility.partialdef", "5m")})
    # the joint: its head the gun (only its type), between the forge's limits, slow and strong
    force = round(HOLD * head_mass * 9.81 * 5.0, -3)
    manip("{stem}_HingeDefinition.partialdef").update(
        {"TopPrefab": head_ids["ServerPrefab"], "AllowedTopTypes": [head_ids["TopType"]], "Limits": {"X": lo, "Y": hi},
         "VelocityMin": -SPEED, "VelocityMax": SPEED, "ForceMax": force})
    # breaking: losing its plinth or its carriage wrecks it
    manip("{stem}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    # its model: whole, damaged, broken; its dummies (the pivot at the trunnions, the Fixed Artillery Cannon's port, the hinge's
    # effects' place); its build stages (the fixed guns')
    bm = manip("{stem}_BlockModelDefinition.partialdef")
    bm.update({field: "{G}" + model_ids[kind] for field, kind in MODELS.items()})
    theirs = {c["Value"]["Name"]: c["Value"] for c in their_model["Dummies"]["Changed"] if c.get("Value")}
    rl_model = read_json(vanilla.joinpath(*LAUNCHER) / "RockerLauncher500_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    rl = {c["Value"]["Name"]: c["Value"] for c in rl_model["Dummies"]["Changed"] if c.get("Value")}
    if "ParticleEffects" not in theirs or not (rl.get("ConveyorBottom") or {}).get("HighlightSection"):
        raise Fail("the game's hinge's or Rocket Launcher's dummies aren't as they were")

    def moved(d, pos, fracture=None):
        d = json.loads(json.dumps(d))
        d["Transform"]["Transform"]["Position"] = block_space(pos)
        if fracture:
            d["SupportingFracture"] = {"Id": fracture}
        return d
    dummies = [("Pivot", pivot_dummy(lay["pivot"])), ("ParticleEffects", moved(theirs["ParticleEffects"], lay["particles"]))]
    dummies += [(n, moved(rl[n], tuple(pos), "Fracture_01")) for n, pos in lay["large_ports"].items()]
    bm["Dummies"] = {"$DeltaEncoded": True, "Keys": [S("dummy:" + n) for n, _ in dummies],
                     "Changed": [{"Kind": "Insert", "Index": i, "Value": d} for i, (_, d) in enumerate(dummies)], "Removed": []}
    stage_mats = {}
    for kv in read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            if ch["Value"]["SetMaterial"]:
                stage_mats[ch["Value"]["SetMaterial"][:8]] = ch["Value"]["SetMaterial"]
    parts = lay["parts"]["fractured"]
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE + ("AtlasDecal_Stickers01", "AtlasDecal_Stickers02", "AtlasDecal_Parts02")]

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    stages = [
        (0.0, "{G}" + model_ids["fractured"], [change(x, material=stage_mats["2a8225c1"]) for x in painted] +
                                              [change(x, material=stage_mats["4050183d"]) for x in metal] + [change(x, show=False) for x in late]),
        (0.1, None, [change(x, material=stage_mats["d5d7f641"]) for x in painted]),
        (0.2, None, [change(x, material=stage_mats["9f97552e"]) for x in painted]),
        (0.3, None, [change(x, material=stage_mats["857c023a"]) for x in painted] + [change(x, material=stage_mats["0c3be477"]) for x in metal]),
        (0.5333, None, [change(x, material=stage_mats["f49fee87"]) for x in painted] + [change(x, show=True) for x in late]),
        (0.7667, None, [change(x, material=stage_mats["851d4d6e"]) for x in painted]),
        (1.0, "{G}" + model_ids["base"], []),
    ]
    bm["BuildProgressModels"] = [{"Key": S(f"stage:{r}"), "Value": {"BuildRatioLowerBound": r, "Model": model, "PartChanges": {"_data": ch}}}
                                 for r, model, ch in stages]
    for k in ("DamagedReplacementModels", "FractureReplacementModels"):
        bm.pop(k, None)
    # its prefabs: the game's hinge's, its direct control no faster than it turns (the game's 1 rad/s is over SPEED: the game
    # logged each prefab and slowed it)
    templates = vanilla / "Templates" / "Blocks" / "Breakable"
    for side in ("Server", "Client"):
        prefab = manip("{stem}_%s.partialdef" % side)
        t = read_json(templates / f"Hinges_{side}.partialdef")["$Value"]["Manipulator"]
        obs = t["_entity"]["ObjectBuilders"]
        at = [c for c in obs["Changed"] if (c.get("Value") or {}).get("$Type", "").endswith(".HingeObjectBuilder")]
        if t["Guid"] != docs[f"{STEM}_{side}.partialdef"][0]["$Value"]["BaseDefinition"] or len(at) != 1                 or "DirectControlVelocity" not in at[0]["Value"]:
            raise Fail(f"{g['hinge']}: the game's Hinges_{side}.partialdef isn't as it was (its hinge's prefab)")
        prefab["_entity"]["ObjectBuilders"] = {   # (in this order: the game's reader wants Changed before Removed)
            "$DeltaEncoded": True, "Keys": list(obs["Keys"]),
            "Changed": [{"Kind": "Update", "Index": at[0]["Index"], "Value": dict(at[0]["Value"], DirectControlVelocity=SPEED)}],
            "Removed": []}
    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- its cost and weight: the Rocket Turret's parts COST times and its plates, x2 as the 5 m guns'; WEIGHT times its weight
    rt_template = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurretPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    rt_mix = by_guid(vanilla / "Blocks" / "RocketTurret", rt_template["Recipe"])["$Value"]
    rt_mix = rt_mix.get("Manipulator") or rt_mix

    def times(items, kind):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": max(1, round(it["Value"]["Amount"] * COST))}}
                for i, it in enumerate(items or [])] or None
    recipe = {"$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
              "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
              "$Value": {"Guid": ID["Recipe"], "CriticalItems": with_parts(times(rt_mix.get("CriticalItems"), "critical"), PARTS, lambda p: S("recipe:part:" + p)),
                         "OptionalItems": times(rt_mix.get("OptionalItems"), "optional"), "BuildTimePerItem": build_time}}
    scale_recipe(recipe["$Value"], "large")
    put_def(f"{STEM}_RecipeDefinition.def", recipe, ID["Recipe"])
    n = collision_cells(assets / f"{STEM}_Base_collision.gltf")
    if n != lay["cells"]:
        raise Fail(f"{g['hinge']}: its collision has {n} cells, its forge counted {lay['cells']}")
    rt_mass = mass_of(collision_cells(vanilla / "Blocks" / "RocketTurret" / "250" / "Models" / "NonFractured" / "Base" / "RocketTurret250_Base_collision.gltf"),
                      by_guid(vanilla / "Blocks" / "Shared" / "Density", rt_template["Density"])["$Value"]["MassCurveModifier"])
    mass = WEIGHT * rt_mass
    k = (mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    put_def(f"{STEM}_Density.def", {
        "$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(k, 4)}}, ID["Density"])

    # ---- its card: the static weapons', its own
    put_def(f"{STEM}BlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": g["hinge"], "Order": ORDER,
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": subcategory}], "BlockKinds": []}}, ID["Group"])
    put_def(f"{STEM}BlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": g["hinge"],
                   "Description": weapon_description(g["reach"], g["about"]) + f"\n • Elevation - {lo:g} to {hi:g} degrees (a hinge: its gun on its head)",
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    for f in sorted(assets.iterdir()):   # (what this no longer writes)
        if f.is_file() and f.name not in written:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    print(f"{g['hinge']} written: {assets} (block {ID['Powerable']}): {n} cells -> {mass_of(n, k):.0f} kg ({WEIGHT} x the Rocket Turret's "
          f"{rt_mass:.0f}); its head {g['name']} ({head_mass:.0f} kg) turned {lo:g} to {hi:g} degrees about {lay['pivot']}, at most "
          f"{math.degrees(SPEED):.0f} degrees a second, {force:.3g} N m")
