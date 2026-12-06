#!/usr/bin/env python3
"""Writes the L.A.S.E.R turret copies of the two top-mounted fixed guns (sdkmod/LASER/Assets/<stem>) next to their forged models.

the user: "lets also just make turret copies of the fixed 5m dual-barrel top-mounted fixed gun and the 2.5m top
mounted fixed gun, so those can be regular turrets that are placeable separately". No scripts; the fixed guns stay as they are.
- dual: the Dual Heavy Photon Autocannon, 5 m: the Fixed Heavy Photon Autocannon as a turret (its head turns, its two pods and
  artillery barrels tip together); its Heavy Photon Cells, two a load, a shot every 15 ticks from its barrels in turn, 900 m;
- ifv: the IFV Photon Autocannon, 2.5 m: the Fixed Photon Autocannon as a turret (the Heavy Photon Autocannon at 2.5 m);
  its Photon Autocannon Cells, a cell a load, 4 shots a second, 700 m.
Each as the mod's other turrets: the game's 2.5 m Rocket Turret underneath (its definitions copied, ids swapped: targeting,
the turret view, ammo through the large conveyor port under its plinth), the game's access terminal in its plinth's front,
mounted by its underside only; an oculus in each bell, spinning only while it fires; the head and glow in the block's paint;
its shots the turret's own orbs (their round and burst: its ammo's, stopping at what they hit), each barrel's muzzle effect
and fireball its fixed gun's (make_fixed_guns.own_muzzle, its bells' size); power by the user's size table.

Usage:  blender --background --factory-startup --python tools/fixed/forge_fixed_turret.py -- sdkmod/LASER/Assets/DualHeavyAutocannon
        blender --background --factory-startup --python tools/fixed/forge_fixed_turret.py -- sdkmod/LASER/Assets/IFVPhotonAutocannon --photon
        python tools/fixed/make_fixed_turrets.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import Fail, find_sdk, meta, put, read_json, read_text, ROOT, run_main, stable_id, straight, swap, to_json  # noqa: E402
from ftlight import light_copies  # noqa: E402  (its light menu's definitions)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plasma"))
import plasma_orb  # noqa: E402  (its blast's reach: plasma_orb.REACH)
from turretbase import light_menu, quiet_turret_audio  # noqa: E402  (no idle hum or turning sound: footsteps heard)
from turretbase import scale_recipe # noqa: E402 (the weapons' costs scaled by size)
from turretbase import emplacement_fragility  # noqa: E402  (its durability: by tier)
from turretbase import AMMO_CONFIG, FLOATING_CONFIG, GATLING_AMMO, GEARFORGE_OUT, write_ammo_tab  # noqa: E402  (the dual's own cells)
from turretbase import (QUICK_TARGETING, LOWEST_AIM, CAMERA_SYSTEM, DECAL_MATERIALS, MIN_BLOCK_MASS, MORE_MATERIALS,  # noqa: E402
                        PRESS_SOUND, ROCKET, TURRET, TURRET_SUBCATEGORY, V as TURRET_IDS, added, block_space, by_guid,
                        collision_cells, mass_of, material_unlock, override, type_of, vec, weapon_description, with_parts)
from ftblock import (GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material,  # noqa: E402
                     look_child, srgb_of, static_child, undrawn, write_orb)
import ftglow  # noqa: E402
import laserfx  # noqa: E402
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402
import make_fixed_guns as fixed  # noqa: E402  (its fixed guns' muzzle effects: own_muzzle)
heavy, photon = fixed.heavy, fixed.photon

TURRETS = {
    # the 5 m one: the artillery's cost and slower turning, the heavy turret's cells and orbs (1 a load, the user:
    # "showing 20, when it should have 10"; 2 before; 4 shots a second
    # from its two barrels in turn), the fixed gun's muzzle effect (2.0 x the heavy's flash, 0.6 x its fireball)
    "dual": dict(stem="DualHeavyAutocannon", ns="dual-heavy-autocannon", name="Dual Heavy Photon Autocannon (Future Tech)",
                 layout="turret_dual5.json", forge="forge_fixed_turret.py", size=5.0, ammo_ns="heavy-autocannon", src=heavy,
                 capacity=1, ticks=18, power=725, times=6, tier="5m", order=11, muzzle=("heavy", 2.0, 0.6), fire="event:/LASER/DualHeavyFire", # (its own: mix_dual_shot.py)
                
                 targeting=dict(QUICK_TARGETING, AzimuthSpeed=120, ElevationSpeed=90), parts=heavy.PARTS,
                 # its own cells (the user: "the 5m dual heavy photon cannon can have a larger blast radius, like
                 # the 5m plasma artillery shell"): the Heavy Photon Cell's, its blast 6 m round (the Heavy's 4.5; the shell's 6)
                 own_ammo=dict(name="Dual Heavy Photon Cell (Future Tech)", blast=6.0)),
    # the 2.5 m one: the Photon Autocannon's cost, cells and orbs, the fixed gun's own shot and muzzle effect
    "ifv": dict(stem="IFVPhotonAutocannon", ns="ifv-photon-autocannon", name="IFV Photon Autocannon (Future Tech)",
                layout="turret_photon25.json", forge="forge_fixed_turret.py --photon", size=2.5, ammo_ns="photon-autocannon", src=photon,
                capacity=1, ticks=15, power=400, times=3, order=12, muzzle=("photon", 1.0, 1.7), fire=fixed.GUNS["autocannon"]["fire_sound"],
                # (times 3: the 2.5 m tier, half the artillery's; 2 before)
                targeting=QUICK_TARGETING, parts=photon.PARTS),
}
COLOUR = heavy.COLOUR                # its glow's blue (the photon guns')
GLOW = "PlasmaGlow"                  # its glow's slot (the forge's)
HIT_SOUND = "event:/LASER/BeamHit"
RELOAD_SOUND = "event:/SFX/Weapons/Gatling/GatlingReload"
PRECISELESS = ("s2glow", "eye")      # (the head's children: no precise collider)
EYE_SPIN = (720, 720, 720, 240)      # its oculi's spin while it fires (the other guns')
V = dict(TURRET_IDS)   # (its light's ids too: its light menu, turretbase.light_menu)


def copies(stem):
    return [(TURRET, src, dst, key) for src, dst, key in [
        ("RocketTurret250.partialdef", f"{stem}.partialdef", "Binding"),
        ("RocketTurret250_Server.partialdef", f"{stem}_Server.partialdef", "ServerPrefab"),
        ("RocketTurret250_ServerComposition.partialdef", f"{stem}_ServerComposition.partialdef", "ServerComp"),
        ("RocketTurret250_Client.partialdef", f"{stem}_Client.partialdef", "ClientPrefab"),
        ("RocketTurret250_ClientComposition.partialdef", f"{stem}_ClientComposition.partialdef", "ClientComp"),
        ("RocketTurret250_RocketTurretPowerableBlockDefinition.partialdef", f"{stem}_PowerableBlockDefinition.partialdef", "Powerable"),
        ("RocketTurret250_BlockModelDefinition.partialdef", f"{stem}_BlockModelDefinition.partialdef", "BlockModel"),
        ("RocketTurret250_BreakableBlockDefinition.partialdef", f"{stem}_BreakableBlockDefinition.partialdef", "Breakable"),
        ("RocketTurret250_ConditionalSubPartsDefinition.partialdef", f"{stem}_ConditionalSubPartsDefinition.partialdef", "Conditional"),
        ("Subpart/RocketTurret250Subpart.partialdef", f"{stem}Subpart.partialdef", "S1Prefab"),
        ("Subpart/RocketTurret250Subpart_Composite.partialdef", f"{stem}Subpart_Composite.partialdef", "S1Comp"),
        ("Subpart/RocketTurret250S1Subpart_ModelComponentDefinition.partialdef", f"{stem}S1_ModelComponentDefinition.partialdef", "S1ModelComp"),
        ("Subpart/RocketTurret250SubpartS2_ModelComponentDefinition.partialdef", f"{stem}S2_ModelComponentDefinition.partialdef", "S2ModelComp"),
        ("Subpart/S2_CompositeDefinition.def", f"{stem}S2_CompositeDefinition.def", "S2Comp"),
        ("RocketTurret250_RocketTurret_AutoTargetingDefinition.partialdef", f"{stem}_AutoTargetingDefinition.partialdef", "AutoTargeting"),
        ("RocketTurret250_RocketTurret_ProjectileWeaponDefinition.partialdef", f"{stem}_ProjectileWeaponDefinition.partialdef", "Weapon"),
        ("RocketTurret250_Rocket_InventoryDefinition.partialdef", f"{stem}_InventoryDefinition.partialdef", "Inventory"),
        ("RocketTurret250_DirectControlConvergeTargetingDefinition.def", f"{stem}_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
        ("RocketTurret250_Client_AutoTargetingAudioDefinition.partialdef", f"{stem}_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
        ("Subpart/RocketTurret200Subpart_ProjectileWeaponEffectsDefinition.partialdef", f"{stem}_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
    ]] + [
        ("Blocks/RocketTurret/600", "RocketTurret600_Client_ProjectileWeaponAudioDefinition.partialdef", f"{stem}_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    ]


def own_cells(vanilla, put_def, S, A, t):
    """Its own cells (t["own_ammo"]): the cells it shares otherwise (its ammo turret's, as that make wrote them: their item,
    recipe, ammo, round and blast) under its own ids, the blast t["own_ammo"]["blast"] m round (its look and sound the same:
    the same burst's material, the same orb). Returns its item's id."""
    o = t["own_ammo"]
    src = ROOT / "sdkmod" / "LASER" / "Assets" / t["src"].STEM
    cell, burst = "HeavyPhotonCell", "HeavyPhotonOrbBurst"
    stem = t["stem"] + "Cell"
    their = {k: read_json(src / f) for k, f in (("item", f"{cell}.def"), ("recipe", f"{cell}_ItemRecipeDefinition.def"),
                                                ("ammo", f"{cell}_AmmoDefinition.def"), ("round", f"{cell}_ProjectileDefinition.def"),
                                                ("blast", f"{burst}_ExplosionDefinition.def"))}
    if their["round"]["$Value"]["ExplosionDefinition"] != their["blast"]["$Value"]["Guid"] or \
            their["ammo"]["$Value"]["ProjectileDefinition"] != their["round"]["$Value"]["Guid"] or their["item"]["$Value"]["Guid"] != A("AmmoItem"):
        raise Fail(f"{t['src'].STEM}'s cells aren't as they were: make it first")
    ids = {k: S("cell:" + k) for k in ("item", "ammo", "round", "blast")}
    ids["recipe"] = S("AmmoRecipe")   # (turretbase.AMMO_RECIPES: its recipe in the Gearforge's Future Tech Ammo tab)
    blast = their["blast"]
    blast["$Value"].update({"Guid": ids["blast"], "ExplosionRadius": o["blast"]})
    if stem in plasma_orb.REACH:   # (its reach set too: plasma_orb.REACH)
        plasma_orb.set_reach(blast["$Value"], plasma_orb.REACH[stem])
    put_def(f"{stem}_ExplosionDefinition.def", blast, ids["blast"])
    rnd = their["round"]
    rnd["$Value"].update({"Guid": ids["round"], "ExplosionDefinition": ids["blast"]})
    put_def(f"{stem}_ProjectileDefinition.def", rnd, ids["round"])
    ammo = their["ammo"]
    ammo["$Value"].update({"Guid": ids["ammo"], "ProjectileDefinition": ids["round"]})
    put_def(f"{stem}_AmmoDefinition.def", ammo, ids["ammo"])
    item = their["item"]
    item["$Value"].update({"Guid": ids["item"], "DisplayName": o["name"],
                           "Description": f"{ammo['$Value']['Capacity']} Shots For Dual Heavy Photon Autocannon"})
    put_def(f"{stem}.def", item, ids["item"])
    rec = their["recipe"]["$Value"]
    rec["Guid"] = ids["recipe"]
    rec["Inputs"] = [{"Key": S(f"cell:input:{i}"), "Value": dict(e["Value"])} for i, e in enumerate(rec["Inputs"])]
    rec["Outputs"] = [{"Key": S("cell:output"), "Value": {"Item": ids["item"], "Amount": 1}}]
    put_def(f"{stem}_ItemRecipeDefinition.def", their["recipe"], ids["recipe"])
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def(f"{stem}_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ids["item"], ids["ammo"])])}), S("cell:override:ammo-types"))
    put_def(f"{stem}_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ids["item"], floating["$Value"]["ItemPrefabs"][GATLING_AMMO])])}),
            S("cell:override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def(f"{stem}_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ids["item"]]}}),
            S("cell:override:gearforge-output"))
    if ids["recipe"] not in write_ammo_tab(vanilla):
        raise Fail(f"{o['name']}'s recipe isn't among the Gearforge ammo tab's (turretbase.AMMO_RECIPES)")
    return ids["item"]


def make(key, vanilla):
    t = TURRETS[key]
    stem, name = t["stem"], t["name"]
    S = lambda n: stable_id(f"{t['ns']}:" + n)   # noqa: E731
    A = lambda n: stable_id(f"{t['ammo_ns']}:" + n)   # noqa: E731  (its ammo's: the turret's whose cells it takes)
    rt = vanilla / TURRET
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / stem
    layout_file = ROOT / "tools" / "fixed" / t["layout"]
    if not (assets / f"{stem}_Base.fbx").exists() or not layout_file.exists():
        raise Fail(f"forge it first: blender --background --factory-startup --python tools/fixed/{t['forge'].split()[0]} -- {assets}"
                   + (" --photon" if "--photon" in t["forge"] else ""))
    lay = read_json(layout_file)
    src = t["src"]
    models = {"BaseModel": (f"{stem}_Base", "base"), "S1Model": (f"{stem}_S1", "s1"), "S2Model": (f"{stem}_S2", "s2"),
              "S2GlowModel": (f"{stem}_S2Glow", "s2glow"), "EyeModel": (f"{stem}_Eye", "eye"),
              "FracturedModel": (f"{stem}_Fractured", "fractured"), "DeformedModel": (f"{stem}_Deformed", "deformed")}
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              Glow=S("material:" + GLOW), PaintGlow=S("paint:material:" + GLOW), GlowModelComp=S("glow:ModelComponent"), GlowComp=S("glow:Composite"),
              EyeModelComp=S("eye:ModelComponent"), EyeSpin=S("eye:Spin"), EyeComp=S("eye:Composite"))
    ammo_item = A("AmmoItem")
    meta(assets, ID["Folder"])

    def put_def(n, doc, guid):
        put(assets / n, to_json(doc))
        meta(assets / n, guid)
    if t.get("own_ammo"):
        ammo_item = own_cells(vanilla, put_def, S, A, t)

    # ---- its glow: photon blue, drawn in the block's paint
    glow_material(vanilla, assets, f"{stem}Glow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(COLOUR), GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / f"{stem}Glow.def", assets, f"{stem}PaintGlow", ID["PaintGlow"], shared["glow"])

    # ---- the models
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):
        if not m.with_suffix("").exists():
            m.unlink()
    for f in sorted(assets.iterdir()):
        if f.name.startswith(stem + "_") and f.suffix.lower() in (".fbx", ".gltf") or f.name == f"{stem}_200.png":
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    ids = {GLOW: ID["PaintGlow"]}
    for s_ in MATERIAL_SOURCES:
        for m in read_json(vanilla / s_)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in {**MORE_MATERIALS, **DECAL_MATERIALS}.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for mk, (mstem, kind) in models.items():
        used = lay["materials"][kind]
        if any(not m for m in used.values()):
            raise Fail(f"the forged {kind} model has an empty level (the game's renderer asserts on one): forge it again")
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            ref = ids.get(n) or ids.get(base)
            if not ref:
                raise Fail(f"no game material for slot {n}")
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared, moving=kind in ("fractured", "deformed"))})
        collision = files.get(mstem + "_collision.gltf") or (shared["collider"] if kind in ("s2glow", "eye") else None)
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": assigns,
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[mstem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
                     "UsedMaterials": used[str(lod)],
                     "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 and kind in ("base", "fractured", "deformed") else zero,
                                         "Rotation": zero, "Scale": 1}}
                    for lod in range(len(used))],
                "SnapToGrid": False,
                "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + collision if collision else None, "GroupsByFracture": [],
                                         "GeneratePreciseCollider": kind not in PRECISELESS},
            },
        }
        f = assets / (mstem + ".model")
        if not f.exists() or read_json(f) != model:
            put(f, to_json(model))
        model_ids[mk] = S(mk)
        meta(f, model_ids[mk], material_unlock(lay, kind))

    # ---- the definitions: the turret's, ids swapped
    icon = files[f"{stem}_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in models and k != "Icon"}
    mapping[V["Icon"]] = icon
    for mk in models:
        if mk in V:
            mapping[V[mk]] = model_ids[mk]
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / s_), mapping)), k) for folder, s_, dst, k in copies(stem)}
    quiet_turret_audio(docs)   # (the game's turret idle and turning sounds took the footsteps' channels)
    # its light menu (the user): the game's colour picker and brightness slider (turretbase.light_menu)
    for l_folder, l_src, l_dst, l_key in light_copies(stem):
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    light_menu(vanilla, docs, stem, ID, model_ids, COLOUR, assets)

    def manip(n):
        d = docs[n][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    p = manip(f"{stem}_PowerableBlockDefinition.partialdef")
    p.update({"UIData": {"Name": name, "Icon": "{G}" + icon}, "Recipe": ID["Recipe"], "Density": ID["Density"], "BlockKind": ID["Kind"],
              "DisplaySizeOverride": t["size"], "ConsumedResource": {"Amount": t["power"]},
              "MountPointGeneratorSettings": {"Directions": "Down"}})   # (its underside only)

    # its model and dummies: a Barrel dummy at each barrel's muzzle (the game fires them in turn), its effects' at the gun's
    # middle ahead, its elevation axis where its trunnions (or its drum) turn, the large port's and the terminal's; build stages
    bm = manip(f"{stem}_BlockModelDefinition.partialdef")
    bm.update({"Model": "{G}" + model_ids["BaseModel"], "FractureModel": "{G}" + model_ids["FracturedModel"],
               "DamagedModel": "{G}" + model_ids["DeformedModel"]})
    turret_dummies = {c["Value"]["Name"]: c["Value"] for c in read_json(rt / "RocketTurret250_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    big_model = read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    big = {c["Value"]["Name"]: c["Value"] for c in big_model["Dummies"]["Changed"]}
    pivot, ahead, tx, ty, tz = lay["pivot"], lay["trunnion"], *lay["terminal"]
    tw, th = lay["terminal_size"]

    def moved(d, pos, nm=None, fracture=None, section=None, scale=None):
        d = json.loads(json.dumps(d))
        d["Transform"]["Transform"]["Position"] = block_space(pos)
        if nm:
            d["Name"] = nm
        if fracture is not None:
            d["SupportingFracture"] = {"Id": fracture} if fracture else None
        if section is not None:
            d["HighlightSection"] = {"Id": section} if section else None
        if scale is not None:
            d["Scale"] = vec(*scale)
        return d
    dummies = [
        moved(turret_dummies["Subpart"], (0, 0, 0)),
        moved(turret_dummies["ParticleEffects"], (0, 0, lay["azimuth"])),   # (its damage's fire and smoke: on its stand, where the head
        # turns, the user: the 2.5 m turrets' fire "floating above the stand where the turret head was blown off")
        *[moved(turret_dummies["Barrel1"], tuple(b), nm=f"Barrel{i + 1}", scale=(0.1, 0.1, 0.5)) for i, b in enumerate(lay["barrels"])],
        moved(big["Conveyor"], tuple(lay["conveyor"]), fracture=lay["port_piece"], section="ConveyorBottom01"),
        moved(turret_dummies["ConstructionStageParticles"], (0, 0, lay["azimuth"])),
        moved(turret_dummies["TurretAzimuthOrigin"], (0, 0, lay["azimuth"])),
        moved(turret_dummies["TurretElevationOrigin"], (0, ahead, pivot)),
        straight(moved(big["TerminalFront"], (tx, ty, tz), fracture=lay["terminal_piece"], section="TerminalFront", scale=(tw, th, 0.05))),
    ]
    for d in dummies:
        if d.get("SupportingFracture") and d["SupportingFracture"]["Id"] not in lay["pieces"]:
            raise Fail(f"dummy {d['Name']}'s fracture piece {d['SupportingFracture']['Id']} isn't one of the model's {lay['pieces']}")
    bm["Dummies"] = {"$DeltaEncoded": True, "Keys": [S("dummy:" + d["Name"]) for d in dummies],
                     "Changed": [{"Kind": "Insert", "Index": i, "Value": d} for i, d in enumerate(dummies)], "Removed": []}
    stage_mats = {}
    for kv in big_model["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            m = ch["Value"]["SetMaterial"]
            if m:
                stage_mats[m[:8]] = m
    parts = lay["parts"]["fractured"]

    def mat_of(part):
        m = part.split("-", 1)[1]
        return m[:-len("_Subpart")] if m.endswith("_Subpart") else m
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE + (GLOW,)]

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
    manip(f"{stem}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    cs = manip(f"{stem}_ConditionalSubPartsDefinition.partialdef")
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    cs["MeshPartsToHideWhenActive"] = {"$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
                                       "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # ---- the turning parts: the head (S1); the gun (S2) on its elevation axis, ahead of the turning axis; the gun's children:
    # its glow (still) and an oculus at each bell (spinning while it fires), all drawn in the block's paint
    s1 = manip(f"{stem}Subpart.partialdef")
    root = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]
    gun = root["Changed"][0]["Value"]
    for ob in gun["ObjectBuilders"]:
        v = ob.get("Value")
        if v and "ChildTransformComponent" in v.get("$Type", ""):
            v["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, pivot, -ahead)
    head = [ob["Value"] for ob in gun["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
            and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(head) != 1 or head[0].get("Children"):
        raise Fail("the 2.5 m Rocket Turret's tipping part isn't as it was (its hierarchy, empty, where its parts go)")
    first = write_orb(vanilla, assets, {"eye": lay["eyes"][0], "eye_axis": lay["eye_axis"]}, model_ids["EyeModel"], ID,
                      stem=f"{stem}Eye", name="Eye0", place="eye", keys=("EyeModelComp", "EyeSpin", "EyeComp"), spin=EYE_SPIN)
    put_def(f"{stem}Eye_ModelComponentDefinition.def", paint.block_model(vanilla, ID["EyeModelComp"], "{G}" + model_ids["EyeModel"]), ID["EyeModelComp"])
    put_def(f"{stem}Eye_Composite.def", paint.follow(read_json(assets / f"{stem}Eye_Composite.def"), ID["EyeModelComp"]), ID["EyeComp"])
    children = []
    for i, place in enumerate(lay["eyes"]):
        e = json.loads(json.dumps(first))
        e.update({"$ObjectId": 6 + i, "DebugName": f"Eye{i}"})   # (the head 0, its glow 2, its painted looks 4 and 5)
        for ob in e["ObjectBuilders"]:
            v = ob.get("Value")
            if isinstance(v, dict) and v.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
                v["TransformWithEulerHint"]["Transform"]["Position"] = vec(*place)
        children.append({"Key": S(f"eye:child:{i}"), "Value": e})
    glow = static_child(vanilla, assets, f"{stem}Glow", model_ids["S2GlowModel"], (ID["GlowModelComp"], ID["GlowComp"]), 2, painted=True)
    head[0]["Children"] = children + [{"Key": S("glow:child"), "Value": glow}]
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S1Comp"), s1["_entity"]["ObjectBuilders"])
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S2Comp"), gun["ObjectBuilders"])
    looks = {part: look_child(vanilla, assets, shared, f"{stem}_{part}Look", assets / f"{stem}_{part}.model",
                              (S(f"{part}look:Model"), S(f"{part}look:ModelComponent"), S(f"{part}look:Composite")), oid,
                              material_unlock(lay, part.lower()))
             for part, oid in (("S2", 4), ("S1", 5))}
    head[0]["Children"].append({"Key": S("s2-look:child"), "Value": looks["S2"]})
    root["Keys"].append(S("s1-look:child"))
    root["Changed"].append({"Kind": "Insert", "Index": len(root["Keys"]) - 1, "Value": looks["S1"]})
    manip(f"{stem}S1_ModelComponentDefinition.partialdef")["Model"] = "{G}" + model_ids["S1Model"]
    s2 = manip(f"{stem}S2_ModelComponentDefinition.partialdef")
    s2["Model"] = "{G}" + model_ids["S2Model"]
    up, view_ahead = lay["view"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(0, up, -view_ahead)
    reach = src.RANGE
    manip(f"{stem}_DirectControlConvergeTargetingDefinition.def").update(
        {"CameraAdditionalOffset": block_space((0, ahead, pivot)), "MaxConvergenceDistance": reach + 5})

    # its targeting: up as far as its gun tips, down to its horizon, as far as its orbs reach
    manip(f"{stem}_AutoTargetingDefinition.partialdef").update(
        {"MinElevation": max(lay["min_elevation"], LOWEST_AIM), "MaxElevation": lay["max_elevation"], **t["targeting"], "MaxEngagementRange": reach})
    # its weapon: its turret's cells where the Rocket Turret took rockets, a shot every ticks ticks from its barrels in turn,
    # capacity cells a load, its turret's reload; the Plasma Cannon's spread of 0.2 degrees
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    rate = laserfx.rpm_for(t["ticks"])
    if laserfx.shot_ticks(rate) != t["ticks"]:
        raise Fail(f"{rate} rounds a minute isn't a shot every {t['ticks']} ticks")
    manip(f"{stem}_ProjectileWeaponDefinition.partialdef").update({
        "RoundsPerMinute": rate, "ReloadTime": src.RELOAD, "MaxCapacity": t["capacity"],
        "MaxAngleDeviation": 0.00175, "MaxAngleDeviationTime": 1_000_000, "DeviationResetTime": 6_000_000_000,
        "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ammo_item}], "Removed": []}})
    manip(f"{stem}_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ammo_item]}
    manip(f"{stem}_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": t["fire"], "FireAudioIsLooped": False,
                                                                       "OnShootingAudio": PRESS_SOUND, "OnReloadAudio": RELOAD_SOUND})
    # each shot's muzzle effect and fireball at the barrel that fires: its fixed gun's, its bells' size
    one, life = fixed.own_muzzle(vanilla, assets, put_def, S, lay, t["muzzle"], stem)
    shots = 60 / t["ticks"]
    laserfx.weapon_effects(manip(f"{stem}_ProjectileWeaponEffectsDefinition.partialdef"), one, shots, life)

    # its durability (turretbase.emplacement_fragility: the 5 m one 3 direct rocket hits; the 2.5 m one the game's, 1 hit)
    if t.get("tier"):
        manip(f"{stem}_PowerableBlockDefinition.partialdef")["Fragility"] = emplacement_fragility(
            vanilla, put_def, S("fragility"), f"{stem}_Fragility.partialdef", t["tier"])
    for dst, (doc, k) in docs.items():
        put_def(dst, doc, ID[k])

    # ---- the turret view: the game's camera table gives the gun the 2.5 m turret's camera
    cams = read_json(vanilla / "System" / "Controller" / "CameraSystem.def")
    if cams["$Value"]["Guid"] != CAMERA_SYSTEM:
        raise Fail("the game's camera system isn't where it was (System/Controller/CameraSystem.def)")
    prefabs = cams["$Value"]["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the 2.5 m Rocket Turret's turning part any more")
    put_def(f"{stem}_CameraSystem_Override.partialdef",
            override(CAMERA_SYSTEM, type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
            S("override:camera-system"))

    # ---- cost and weight: times the 2.5 m Rocket Turret's
    template = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurretPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", template["Density"])["$Value"]["MassCurveModifier"]
    turret_mass = mass_of(collision_cells(rt / "Models" / "NonFractured" / "Base" / "RocketTurret250_Base_collision.gltf"), curve)
    mix = by_guid(vanilla / "Blocks" / "RocketTurret", template["Recipe"])["$Value"]
    mix = mix.get("Manipulator") or mix

    def times(items, kind):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": it["Value"]["Amount"] * t["times"]}}
                for i, it in enumerate(items or [])] or None
    put_def(f"{stem}_RecipeDefinition.def", {
        "$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
        "$Value": scale_recipe({"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), t["parts"], lambda q: S("recipe:part:" + q)),
                   "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}, "large" if t.get("tier") == "5m" else "turret")}, ID["Recipe"])
    n = lay["cells"]
    dk = (t["times"] * turret_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    put_def(f"{stem}_Density.def", {
        "$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(dk, 4)}}, ID["Density"])

    # ---- build menu: Weapons, Turrets, its own group
    put_def(f"{stem}BlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": name, "Order": t["order"],
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": TURRET_SUBCATEGORY}], "BlockKinds": []}}, ID["Group"])
    put_def(f"{stem}BlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": name, "Description": weapon_description(reach, t.get("own_ammo", {}).get("name") or src.AMMO_NAME),
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    lightless.write(assets, stem, name.replace(" (Future Tech)", " Lightless (Future Tech)"), t["ns"] + "-lightless:") # (the user)
    print(f"{name} written: {assets} (block {ID['Powerable']}): {n} cells -> {mass_of(n, dk):.0f} kg (the 2.5 m Rocket Turret's "
          f"{turret_mass:.0f} x {t['times']}); aims {max(lay['min_elevation'], LOWEST_AIM)} to {lay['max_elevation']} degrees, {reach} m; "
          f"a shot every {t['ticks']} ticks ({rate} a minute) from {len(lay['barrels'])} barrel(s) in turn, {t['capacity']} {t.get('own_ammo', {}).get('name') or src.AMMO_NAME} a load, "
          f"{src.RELOAD / 1e7:g} s to load; {t['power']} power; {laserfx.slots(shots, life)} muzzle effects kept ({life:.2f} s)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    ap.add_argument("turrets", nargs="*", choices=[[]] + list(TURRETS), help="which (default: both)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    if not (vanilla / TURRET / "RocketTurret250.partialdef").exists():
        raise Fail(f"Mod SDK game data not found under {sdk}")
    for k in a.turrets or TURRETS:
        make(k, vanilla)


if __name__ == "__main__":
    run_main(main)
