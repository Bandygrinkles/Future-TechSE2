#!/usr/bin/env python3
"""Writes the L.A.S.E.R Plasma Warhead's Mod SDK content (sdkmod/LASER/Assets/PlasmaWarhead) next to its forged model.

The user: "a 5m large plasma warhead rectangle, two 2.5m armor cubes stacked on each other for size; as a
placeable block based on the 2.5m warhead block; lets give it a 3x larger blast radius and a large plasma explosion, like a
small tactical nuclear plasma warhead". No scripts:
- the game's 2.5 m Warhead underneath (its definitions copied, ids swapped: arming, the countdown, detonation, its terminal
  menu), without its moving arming parts (its conditional subparts left out); 2.5 x 2.5 x 5 m, mounting on any face; its
  look the forge's: the game's warhead twice, stacked, a glowing plasma coil column in each where its bomb
  sits (the user: "make our plasma warhead look more like the games warhead block, while keeping the light up plasma
  fuel-rod coils"), its materials the game warhead's own;
- its explosion the Warhead's, RADIUS m wide (the same damage; 3x, 54 m, before: the user, "down to about 25m so
  it doesn't cause as much lag"), drawn with the mod's plasma explosion
  (laserfx.plasma_warhead_effects, sized to RADIUS) and the Warhead's own sound;
- its grey panels in the block's paint colour (tools/paint.py); its glowing coils and the warhead's green
  lights in its own light menu's colour (ftlight, LIT_SLOTS), apart from the paint;
- built from TIMES the Warhead's parts plus 15 enriched uranium and 5 reactor cores (NUCLEAR), in the build
  menu beside the game's warheads; its description short, in the game's weapons' style.

Usage:  blender --background --factory-startup --python tools/warhead/forge_plasma_warhead.py -- sdkmod/LASER/Assets/PlasmaWarhead
        python tools/warhead/make_plasma_warhead.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]   (after make_plasma_cannon.py:
            its plasma pictures are the Plasma Cannon's)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plasma"))
from fttools import Fail, find_sdk, meta, put, read_json, read_text, ROOT, run_main, stable_id, straight, swap, to_json  # noqa: E402
from turretbase import MORE_MATERIALS, block_space, material_unlock, vec, with_parts  # noqa: E402
from ftblock import GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material, light_range, srgb_of  # noqa: E402
from ftlight import LIGHT_IDS, graft_light, light_copies, lit_glow  # noqa: E402  (its light menu)
import laserfx  # noqa: E402
import paint  # noqa: E402
import plasma_orb  # noqa: E402  (without(): a partial definition's list less some of its keys)
import ftglow  # noqa: E402

S = lambda name: stable_id("plasma-warhead:" + name)   # noqa: E731  (its ids: L.A.S.E.R's own)
NAME = "Plasma Warhead (Future Tech)" # (the mod renamed "Future Tech: Weapons & Tools"; was "(L.A.S.E.R)")
STEM = "PlasmaWarhead"
WARHEAD = "Blocks/Warheads/250"
EXPLOSIVES = "9c682686-1439-419f-bb86-9936e0469c33"   # build menu: Weapons, Explosives (the game's warheads' subcategory)
RADIUS = 25.0                                         # m: its explosion's reach (the 2.5 m Warhead's 18)
TIMES = 3                                             # it costs this many times the Warhead's parts
NUCLEAR = [("EnrichedUranium", 15), ("ReactorCore", 5)] # and these on top (turretbase.PART, the user)
GLOW = "PlasmaGlow"
COLOUR = (0.03, 1.0, 0.08)                            # the plasma's green (the Plasma Cannon's)
CORE = (0.55, 1.0, 0.6)
CONDITIONAL = "ce750779-0626-4793-aee4-ae824142d415"  # the Warhead's arming parts' component (left out: ours has none)
COPIES = [   # (the Warhead's file, ours, its id's key)
    ("Warhead250.partialdef", f"{STEM}.partialdef", "Binding"),
    ("Warhead250_Server.partialdef", f"{STEM}_Server.partialdef", "ServerPrefab"),
    ("Warhead250_ServerComposition.partialdef", f"{STEM}_ServerComposition.partialdef", "ServerComp"),
    ("Warhead250_Client.partialdef", f"{STEM}_Client.partialdef", "ClientPrefab"),
    ("Warhead250_ClientComposition.partialdef", f"{STEM}_ClientComposition.partialdef", "ClientComp"),
    ("Warhead250_WarheadPowerableBlockDefinition.partialdef", f"{STEM}_PowerableBlockDefinition.partialdef", "Powerable"),
    ("Warhead250_BlockModelDefinition.partialdef", f"{STEM}_BlockModelDefinition.partialdef", "BlockModel"),
    ("Warhead250_BreakableBlockDefinition.partialdef", f"{STEM}_BreakableBlockDefinition.partialdef", "Breakable"),
    ("Warhead250_TimerExplosiveBlockDefinition.def", f"{STEM}_TimerExplosiveBlockDefinition.def", "Timer"),
    ("Warhead250_ExplosionDefinition.def", f"{STEM}_ExplosionDefinition.def", "Explosion"),
    ("Warhead250_Client_ExplosiveBlockEffectsDefinition.def", f"{STEM}_ExplosiveBlockEffectsDefinition.def", "BlockFx"),
]
# its lights (the user: "add the light menu to the plasma warhead so its lights are separate from the paint gun"):
# its plasma coils and the game warhead's green ring lights in the light menu's colour and brightness (the fixed guns' way:
# the block's own models, so no script), unlit grey while it's off; no toggle with the grid's lights
LIT_SLOTS = (GLOW, "EmissiveGreen")
MODELS = {"BaseModel": (f"{STEM}_Base", "base"), "FracturedModel": (f"{STEM}_Fractured", "fractured"), "DeformedModel": (f"{STEM}_Deformed", "deformed")}


def body(doc):
    v = doc["$Value"]
    return v["Manipulator"] if "Manipulator" in v else v


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    wh = vanilla / WARHEAD
    if not (wh / "Warhead250.partialdef").exists():
        raise Fail(f"the game's 2.5 m Warhead isn't in the Mod SDK under {sdk}")
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / STEM
    layout_file = ROOT / "tools" / "warhead" / "layout.json"
    if not (assets / f"{STEM}_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/warhead/forge_plasma_warhead.py -- " + str(assets))
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon" / "LaserWisps.png").exists():
        raise Fail("its plasma pictures are the Plasma Cannon's: run tools/plasma/make_plasma_cannon.py first")
    lay = read_json(layout_file)
    ID = {key: S(key) for _, _, key in COPIES}
    ID.update(Folder=S("Folder"), Recipe=S("Recipe"), Kind=S("BlockKind"), Group=S("BlockGroup"), Look=S("explosion:Look"),
              Glow=S("material:" + GLOW), PaintGlow=S("paint:material:" + GLOW), PaintGreen=S("paint:material:EmissiveGreen"))
    ID.update({k: S(k) for k in LIGHT_IDS})   # (its light's: the light menu)
    meta(assets, ID["Folder"])

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)

    # ---- its glow: the plasma's green, in its paint colour (tools/paint.py: the Plasma Cannon's way)
    glow_material(vanilla, assets, f"{STEM}Glow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(COLOUR), GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / f"{STEM}Glow.def", assets, f"{STEM}PaintGlow", ID["PaintGlow"], shared["glow"])
    # (the game warhead's green lights, on its rings: its own glow, in the paint colour too)
    paint.painted_glow(vanilla / "BlockMaterials" / "EmissiveGreen.def", assets, f"{STEM}PaintGreen", ID["PaintGreen"], shared["glow"])

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):
        if not m.with_suffix("").exists():
            m.unlink()
    for f in sorted(assets.iterdir()):
        if f.name.startswith(STEM + "_") and f.suffix.lower() in (".fbx", ".gltf", ".png"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    ids = {GLOW: ID["PaintGlow"], "EmissiveGreen": ID["PaintGreen"]}
    for src in [f"{WARHEAD}/Models/NonFractured/Base/Warhead250_Base.model"] + MATERIAL_SOURCES:   # (the game warhead's own first)
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    lights = lit_glow(vanilla, assets.parent / paint.SHARED,   # (the lit glow the fixed guns' body lights share)
                      tuple(stable_id("laser-light:" + k) for k in ("off:Image", "off:Texture", "off:Material", "lit:Material")))
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in MODELS.items():
        used = lay["materials"][kind]
        if any(not m for m in used.values()):
            raise Fail(f"the forged {kind} model has an empty level (the game's renderer asserts on one): forge it again")
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            ref = lights["off"] if n in LIT_SLOTS else ids.get(n)   # (its lights: lit by the light while it works)
            if not ref:
                raise Fail(f"no game material for slot {n}")
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared)})
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": assigns,
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[stem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"], "UsedMaterials": used[str(lod)],
                     "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 else zero, "Rotation": zero, "Scale": 1}}
                    for lod in range(len(used))],
                "SnapToGrid": False,
                "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + files[stem + "_collision.gltf"], "GroupsByFracture": [], "GeneratePreciseCollider": True},
            },
        }
        f = assets / (stem + ".model")
        if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
            put(f, to_json(model))
        model_ids[key] = S(key)
        meta(f, model_ids[key], material_unlock(lay, kind))

    # ---- the definitions: the Warhead's, ids swapped
    mapping = {body(read_json(wh / src))["Guid"]: ID[key] for src, _, key in COPIES}
    mapping.update({LIGHT_IDS[k]: ID[k] for k in LIGHT_IDS})
    docs = {dst: (json.loads(swap(read_text(wh / src), mapping)), key) for src, dst, key in COPIES}
    docs.update({dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in light_copies(STEM)})

    def manip(name):
        return body(docs[name][0])

    # the block: name (the game adds its size), icon, recipe, menu entry; it mounts on any face (the Warhead's way)
    manip(f"{STEM}_PowerableBlockDefinition.partialdef").update(
        {"UIData": {"Name": NAME, "Icon": "{G}" + files[f"{STEM}_200.png"]}, "Recipe": ID["Recipe"], "BlockKind": ID["Kind"], "DisplaySizeOverride": 5.0})
    # no moving arming parts: the arming parts' component left out of its look and its prefab
    cc = manip(f"{STEM}_ClientComposition.partialdef")
    slots = cc["TagSlots"]
    slots["ModifiedKeys"] = [k for k in slots["ModifiedKeys"] if k["$Value"] != CONDITIONAL]
    plasma_orb.without(cc["Components"], [CONDITIONAL])
    plasma_orb.without(manip(f"{STEM}_Client.partialdef")["_entity"]["ObjectBuilders"], [CONDITIONAL])
    if CONDITIONAL in json.dumps(docs[f"{STEM}_ClientComposition.partialdef"][0]) + json.dumps(docs[f"{STEM}_Client.partialdef"][0]):
        raise Fail("the Warhead's arming parts' component is still in its look")

    # its model: whole, damaged, broken; its dummies (the Warhead's: its effects' middle, its terminal on ours); its build
    # stages (the broken model in the game's construction materials, the mod's way)
    bm = manip(f"{STEM}_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    theirs = {c["Value"]["Name"]: c["Value"] for c in body(read_json(wh / "Warhead250_BlockModelDefinition.partialdef"))["Dummies"]["Changed"]}
    if any(n not in theirs for n in ("ParticleEffects", "TerminalFront")):
        raise Fail(f"the Warhead's dummies aren't as they were (it has {sorted(theirs)})")
    tw, th = lay["terminal_size"]

    def moved(d, pos, scale=None):
        d = json.loads(json.dumps(d))
        d["Transform"]["Transform"]["Position"] = block_space(pos)
        if scale is not None:
            d["Scale"] = vec(*scale)
        return d
    term = straight(moved(theirs["TerminalFront"], tuple(lay["terminal"]), scale=(tw, th, 0.05)))
    term["HighlightSection"] = {"Id": "TerminalFront"}
    term["SupportingFracture"] = {"Id": "Fracture_01"}
    dummies = [moved(theirs["ParticleEffects"], tuple(lay["particles"])), term]
    bm["Dummies"] = {"$DeltaEncoded": True, "Keys": [S("dummy:" + d["Name"]) for d in dummies],
                     "Changed": [{"Kind": "Insert", "Index": i, "Value": d} for i, d in enumerate(dummies)], "Removed": []}
    stage_mats = {}
    for kv in body(read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef"))["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            m = ch["Value"]["SetMaterial"]
            if m:
                stage_mats[m[:8]] = m
    parts = lay["parts"]["fractured"]
    painted = [x for x in parts if x.split("-", 1)[1] in PAINTED]
    metal = [x for x in parts if x.split("-", 1)[1] in METAL]
    late = [x for x in parts if x.split("-", 1)[1] in LATE + (GLOW, "WindowGlass", "AtlasDecal_Stickers01", "AtlasDecal_Stickers02", "AtlasDecal_Parts02",
                                                              "AtlasDecal_Trims03", "AtlasButton01", "AtlasFont_BarlowCondensed", "EmissiveGreen")]

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    stages = [
        (0.0, "{G}" + model_ids["FracturedModel"], [change(x, material=stage_mats["2a8225c1"]) for x in painted] +
                                                   [change(x, material=stage_mats["4050183d"]) for x in metal] +
                                                   [change(x, show=False) for x in late]),
        (0.1, None, [change(x, material=stage_mats["d5d7f641"]) for x in painted]),
        (0.2, None, [change(x, material=stage_mats["9f97552e"]) for x in painted]),
        (0.3, None, [change(x, material=stage_mats["857c023a"]) for x in painted] + [change(x, material=stage_mats["0c3be477"]) for x in metal]),
        (0.5333, None, [change(x, material=stage_mats["f49fee87"]) for x in painted] + [change(x, show=True) for x in late]),
        (0.7667, None, [change(x, material=stage_mats["851d4d6e"]) for x in painted]),
        (1.0, "{G}" + model_ids["BaseModel"], []),
    ]
    bm["BuildProgressModels"] = [{"Key": S(f"stage:{r}"), "Value": {"BuildRatioLowerBound": r, "Model": model, "PartChanges": {"_data": ch}}}
                                 for r, model, ch in stages]
    for k in ("DamagedReplacementModels", "FractureReplacementModels"):
        bm.pop(k, None)
    # breaking: losing its core wrecks it
    manip(f"{STEM}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}

    # ---- its explosion: the Warhead's, RADIUS m wide; its look the mod's plasma explosion, its sound the Warhead's
    ex = manip(f"{STEM}_ExplosionDefinition.def")
    game_radius, radius = ex["ExplosionRadius"], RADIUS
    ex["ExplosionRadius"] = radius
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), laserfx.plasma_warhead_effects(COLOUR, CORE, RADIUS),
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))
    look = read_json(vanilla / "System/Configurations/Effects/AudioVisualEffects/ExplosionWarhead250.partialdef")
    lm = body(look)
    old_look = lm["Guid"]
    lm.update({"Guid": ID["Look"], "ParticleEffectDefinition": fx["PlasmaWarheadBlast"]})
    put_def(f"{STEM}_Explosion_AudioVisualEffect.partialdef", look, ID["Look"])
    bf = manip(f"{STEM}_ExplosiveBlockEffectsDefinition.def")
    if bf["ExplosionEffects"] != old_look:
        raise Fail("the Warhead's explosion look isn't as it was (its ExplosiveBlockEffects)")
    bf["ExplosionEffects"] = ID["Look"]

    # ---- its lights: the light menu (its plasma green to start with, as bright as its glow was), its coils and ring lights
    lit = sorted({x for k in ("base", "fractured", "deformed") for x in lay["parts"].get(k, []) if x.split("-", 1)[1] in LIT_SLOTS})
    coils = [x for x in lit if x.endswith("-" + GLOW)]
    if not coils or len(coils) == len(lit):
        raise Fail(f"the forged warhead hasn't both its coils ({GLOW}) and ring lights (EmissiveGreen): {lit}")
    glow_x = light_range(vanilla)[2]
    graft_light(vanilla, docs, STEM, ID, model_ids, coils, COLOUR, glow=glow_x, brightness=GLOW_STRENGTH / glow_x, slot=GLOW,
                lit_material=lights["lit"], toggle=False)
    sw = manip(f"{STEM}_ColoringMaterialSwapperDefinition.partialdef")["WorkingReplacementsMeshParts"]["ModifiedKeys"]
    have = {k["$Key"] for k in sw}
    sw += [{"$Key": x, "$Value": lights["lit"]} for x in ["EmissiveGreen"] + [p for p in lit if p not in coils] if x not in have]
    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- cost: TIMES the Warhead's parts (its build time per part as the Warhead's), and NUCLEAR's
    recipe = read_json(wh / "Warhead250_CubeBlockRecipeDefinition.def")
    rv = recipe["$Value"]

    def times(items, kind):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": it["Value"]["Amount"] * TIMES}}
                for i, it in enumerate(items or [])] or None
    rv.update({"Guid": ID["Recipe"], "CriticalItems": with_parts(times(rv.get("CriticalItems"), "critical"), NUCLEAR, lambda p: S("recipe:part:" + p)),
               "OptionalItems": times(rv.get("OptionalItems"), "optional")})
    put_def(f"{STEM}_RecipeDefinition.def", recipe, ID["Recipe"])

    # ---- build menu: Weapons, Explosives, its own group beside the game's warheads
    put_def(f"{STEM}BlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": 1,
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": EXPLOSIVES}], "BlockKinds": []}}, ID["Group"])
    put_def(f"{STEM}BlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": NAME,
                   "Description": f"Tactical Nuclear Plasma Warhead\n • Blast Radius - {radius:g}m",   # (short, in the game's
                   # weapons' style:, the user)
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])
    print(f"{NAME} written: {assets} (block {ID['Powerable']}): {lay['cells']} cells; explosion {radius:g} m "
          f"(the Warhead's {game_radius:g} m), its look {fx['PlasmaWarheadBlast']}; {TIMES} x the Warhead's parts")


if __name__ == "__main__":
    run_main(main)
