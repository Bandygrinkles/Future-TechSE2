#!/usr/bin/env python3
"""Writes the L.A.S.E.R Plasma Cannon's Mod SDK content (sdkmod/LASER/Assets/PlasmaCannon) next to its forged model.

A plasma cannon turret that needs no scripts:
- underneath it the game's 2.5 m Rocket Turret (its definitions copied, ids swapped: targeting, the turret view, ammo
  through the conveyor port under its plinth);
- an autocannon: a plasma orb a second,
  flying, that bursts in a small explosion where it strikes (tools/plasma/plasma_orb.py; its look tools/laserfx.py); Plasma
  Cells, 15 orbs each, made in the Gearforge's Ammo tab;
- its coil and its oculus glow green, always; no light menu or point light (the user: the light menu
  "probably doesn't need to be there, along with the light since the coils themselves glow"); the oculus, with the Flower of
  Life carved into it and lit (tools/ftlitflower.py), spins while it fires (the turret's fixed-weapon animator);
- its firing sound the mod's own (tools/audio/make_audio.py).

Usage:  blender --background --factory-startup --python tools/plasma/forge_plasma_cannon.py -- sdkmod/LASER/Assets/PlasmaCannon
        blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PlasmaCannon
        blender --background --factory-startup --python tools/make_plasma.py -- assets/effects/LaserPlasma.png
        python tools/plasma/make_plasma_cannon.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import Fail, find_sdk, meta, projectile, put, read_json, read_text, ROOT, run_main, stable_id, straight, swap, to_json  # noqa: E402
from ftmandel import MANDEL, mandelbrot_glow, uses_mandel  # noqa: E402  (the bowl oculus's picture glow, tools/ftbowl.py)
from ftlight import light_copies  # noqa: E402  (its light menu's definitions)
from turretbase import light_menu, quiet_turret_audio  # noqa: E402  (no idle hum or turning sound: footsteps heard)
from turretbase import scale_recipe # noqa: E402 (the weapons' costs scaled by size)
from turretbase import (QUICK_TARGETING, LOWEST_AIM, AMMO_CONFIG, CAMERA_SYSTEM, FLOATING_CONFIG, GATLING_AMMO, GATLING_RECIPE, GEARFORGE_OUT,  # noqa: E402
                        MIN_BLOCK_MASS, MORE_MATERIALS, PRESS_SOUND, ROCKET, TURRET, TURRET_SUBCATEGORY, URANIUM_ORE,
                        V as TURRET_IDS, added, block_space, by_guid, collision_cells, mass_of, material_unlock, override,
                        type_of, vec, weapon_description, write_ammo_tab)
from turretbase import tech_parts, with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from ftblock import (GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material,  # noqa: E402
                     look_child, srgb_of, static_child, undrawn, write_orb)
import laserfx  # noqa: E402  (its bolts and bursts: particle effects the game plays)
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402  (its glow in its paint colour)
import plasma_orb  # noqa: E402  (its round: the game's rocket, copied)
import ftglow  # noqa: E402  (its glow's picture)

S = lambda name: stable_id("plasma-cannon:" + name)   # noqa: E731  (its ids: L.A.S.E.R's own)
NAME = "Plasma Cannon (Future Tech)"
ORDER = 4            # its place among the turrets' groups
TIMES = 2            # it costs and weighs this many times the game's 2.5 m Rocket Turret
POWER = 400 # what it draws (a 2.5 m turret's:, the user's power draws by size)
GLOW = "PlasmaGlow"  # its glow's slot name (the forge's)
LATE_HERE = LATE + (GLOW,)   # (put in late as the block goes up: its screen, glass and glow)
PRECISELESS = ("oculus", "oculusglow", "s2glow", "orb")   # the head's children: no precise collider (a game bug places a child of a
#                                     child's at the block's foot, under the conveyor port: the Ion Cannon's)
COLOUR = (0.03, 1.0, 0.08)         # the plasma's neon green (linear)
GLOW_SRGB = srgb_of(COLOUR)        # its coil's and oculus's glow: that green, always (48, 255, 80)
ORB_COLOUR = COLOUR                # its orbs' glow (linear) and their white-hot core
ORB_CORE = (0.55, 1.0, 0.6)
FIREBALL = 0.3                     # each shot's fireball: the Plasma Artillery's (laserfx.cannon_blast) this many times as big
# (the user: smaller versions of its muzzle effect on every plasma cannon)
OCULUS_SPIN = (720, 720, 720, 240)   # its oculus's spin while it fires, degrees a second (the fixed guns'); speeding up, slowing

# the 2.5 m Rocket Turret's ids its copies start from (not the light's: it has none)
V = dict(TURRET_IDS)   # (its light's ids too: its light menu, turretbase.light_menu)
COPIES = [(TURRET, src, dst, key) for src, dst, key in [   # (vanilla folder, its file, our file, its own id's key)
    ("RocketTurret250.partialdef", "PlasmaCannon.partialdef", "Binding"),
    ("RocketTurret250_Server.partialdef", "PlasmaCannon_Server.partialdef", "ServerPrefab"),
    ("RocketTurret250_ServerComposition.partialdef", "PlasmaCannon_ServerComposition.partialdef", "ServerComp"),
    ("RocketTurret250_Client.partialdef", "PlasmaCannon_Client.partialdef", "ClientPrefab"),
    ("RocketTurret250_ClientComposition.partialdef", "PlasmaCannon_ClientComposition.partialdef", "ClientComp"),
    ("RocketTurret250_RocketTurretPowerableBlockDefinition.partialdef", "PlasmaCannon_PowerableBlockDefinition.partialdef", "Powerable"),
    ("RocketTurret250_BlockModelDefinition.partialdef", "PlasmaCannon_BlockModelDefinition.partialdef", "BlockModel"),
    ("RocketTurret250_BreakableBlockDefinition.partialdef", "PlasmaCannon_BreakableBlockDefinition.partialdef", "Breakable"),
    ("RocketTurret250_ConditionalSubPartsDefinition.partialdef", "PlasmaCannon_ConditionalSubPartsDefinition.partialdef", "Conditional"),
    ("Subpart/RocketTurret250Subpart.partialdef", "PlasmaCannonSubpart.partialdef", "S1Prefab"),
    ("Subpart/RocketTurret250Subpart_Composite.partialdef", "PlasmaCannonSubpart_Composite.partialdef", "S1Comp"),
    ("Subpart/RocketTurret250S1Subpart_ModelComponentDefinition.partialdef", "PlasmaCannonS1_ModelComponentDefinition.partialdef", "S1ModelComp"),
    ("Subpart/RocketTurret250SubpartS2_ModelComponentDefinition.partialdef", "PlasmaCannonS2_ModelComponentDefinition.partialdef", "S2ModelComp"),
    ("Subpart/S2_CompositeDefinition.def", "PlasmaCannonS2_CompositeDefinition.def", "S2Comp"),
    ("RocketTurret250_RocketTurret_AutoTargetingDefinition.partialdef", "PlasmaCannon_AutoTargetingDefinition.partialdef", "AutoTargeting"),
    ("RocketTurret250_RocketTurret_ProjectileWeaponDefinition.partialdef", "PlasmaCannon_ProjectileWeaponDefinition.partialdef", "Weapon"),
    ("RocketTurret250_Rocket_InventoryDefinition.partialdef", "PlasmaCannon_InventoryDefinition.partialdef", "Inventory"),
    ("RocketTurret250_DirectControlConvergeTargetingDefinition.def", "PlasmaCannon_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
]] + [
    ("Blocks/RocketTurret/600", "RocketTurret600_Client_ProjectileWeaponAudioDefinition.partialdef", "PlasmaCannon_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    (TURRET, "RocketTurret250_Client_AutoTargetingAudioDefinition.partialdef", "PlasmaCannon_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
    (TURRET, "Subpart/RocketTurret200Subpart_ProjectileWeaponEffectsDefinition.partialdef", "PlasmaCannon_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
]
MODELS = {   # our models: (file stem, the forge's kind). (The 7.5 m Plasma Cannon's had these names and ids too.)
    "BaseModel": ("PlasmaCannon_Base", "base"),
    "S1Model": ("PlasmaCannon_S1", "s1"),
    "S2Model": ("PlasmaCannon_S2", "s2"),
    "S2GlowModel": ("PlasmaCannon_S2Glow", "s2glow"),   # (its coil's glow: a still child of the head)
    "FracturedModel": ("PlasmaCannon_Fractured", "fractured"),
    "DeformedModel": ("PlasmaCannon_Deformed", "deformed"),
    "OculusModel": ("PlasmaCannon_Oculus", "oculus"),   # (its barrel's spinning eye)
    "OculusGlowModel": ("PlasmaCannon_OculusGlow", "oculusglow"),   # (its glowing trims: a still child of the oculus)
    "OrbModel": ("PlasmaCannon_Orb", "orb"),   # (its orb's nucleus: forge_plasma_orb.py's, two levels, all glow)
}
ORB_LEVELS = 2


# its ammo: the projectiles sheet's plasma_shell row (range, rate, rounds a cell, the orb's speed, its blast's size)
AMMO_NAME = "Plasma Cell (Future Tech)"
DIRECT, BLAST = 180.0, 500.0        # what an orb does to a block it strikes, and its explosion to those round it (together what
#                                     its bolts did to one block in a second; the rocket's: 15 and 700, over half as far again)
HARDNESS = 8                        # the hardest terrain it digs into (the rocket's direct hit: 8; its blast: 10)
FIRE_SOUND = "event:/LASER/PlasmaFire"   # its shot: the mod's own discharge (tools/audio/make_audio.py), once a
#   shot, not looped: the game plays a fire sound that isn't looped once a shot and never stops it (a looped one it stops
# as the trigger is let go, which cut a single shot short)
BLAST_SOUND = "event:/LASER/PlasmaBlast"   # its explosion: the mod's own (the game's leaves explosions silent after 31: plasma_orb.py)
RELOAD_SOUND = "event:/SFX/Weapons/Gatling/GatlingReload"   # its reload: the gatling turret's
GATLING_RELOAD = 10_000_000         # ticks: the gatling turret's reload (1 s)
URANIUM_PER_CELL = 4                # a cell's uranium ore, besides the gatling box's own inputs
CELLS = 1 # cells a load: 5 orbs (the user: "ending up with 10 shots in a clip while
# displaying that it should only be allowed to have 5"); 2 before: 10 orbs (a cell 5, the sheet's roundsPerItem, the user: the turret
#                                     "10 shots per clip", the small fixed one 5: they share the cell, one item to one ammo for the game)


def with_fireball(muzzle: dict, size: float) -> dict:
    """A muzzle effect with the Plasma Artillery's fireball, size times as big (its light reaching as far), lasting as long."""
    muzzle["emitters"].update(laserfx.cannon_blast(ORB_COLOUR, ORB_CORE, size))
    muzzle["once"] = round(max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in muzzle["emitters"].values()) + 0.05, 3)
    muzzle["light"] = dict(muzzle["light"], range=max(muzzle["light"]["range"], 25.0 * size), life=0.25)
    return muzzle


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    rt = vanilla / TURRET
    if not (rt / "RocketTurret250.partialdef").exists():
        raise Fail(f"Mod SDK game data not found under {sdk}")
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon"
    layout_file = ROOT / "tools" / "plasma" / "layout.json"
    if not (assets / "PlasmaCannon_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge the cannon first: blender --background --factory-startup --python tools/plasma/forge_plasma_cannon.py -- " + str(assets))
    if not (assets / "PlasmaCannon_Orb_collision.gltf").exists():
        raise Fail("forge its orb first: blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- " + str(assets))
    for old in sorted(assets.iterdir()):   # (its bolts', until it fired orbs)
        if old.name.startswith(("PlasmaBolt", "PlasmaImpact", "PlasmaCell_Impact_", "PlasmaCell_ProjectileVisuals", "LaserBeam.")):
            old.unlink()
    lay = read_json(layout_file)
    if "light" not in lay:
        raise Fail("tools/plasma/layout.json is the 7.5 m cannon's, not this forge's: forge the cannon again")
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              AmmoItem=S("ammo:Item"), Ammo=S("ammo:Ammo"), AmmoRecipe=S("ammo:Recipe"), Round=S("ammo:Projectile"), Glow=S("material:" + GLOW),
              PaintGlow=S("paint:material:" + GLOW), OculusModelComp=S("oculus:ModelComponent"),
              OculusSpin=S("oculus:Spin"), OculusComp=S("oculus:Composite"),
              CoilGlowModelComp=S("coil-glow:ModelComponent"), CoilGlowComp=S("coil-glow:Composite"),
              TrimGlowModelComp=S("oculus-glow:ModelComponent"), TrimGlowComp=S("oculus-glow:Composite"))
    meta(assets, ID["Folder"])

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)

    # ---- its glow: green, always, as bright as the game's own glows
    # (files PlasmaCannonGlow.*: not PlasmaCannon_*, whose PNGs are the forge's)
    glow_material(vanilla, assets, "PlasmaCannonGlow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), GLOW_SRGB, GLOW_STRENGTH,
                  ftglow.picture(COLOUR))   # (the oculus's petals less bright than its pupil and the coil)
    # (the hand cannon wears that one; the turret a copy in its paint colour, its panels not taking paint: tools/paint.py)
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / "PlasmaCannonGlow.def", assets, "PlasmaCannonPaintGlow", ID["PaintGlow"], shared["glow"])

    # ---- the models: the forged files' metas and the five .model files (the game's materials on our slots)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):   # (a model level the forge no
        if not m.with_suffix("").exists():                                            # longer makes: its meta alone)
            m.unlink()
            print(f"  {m.name}: its model level is gone (the forge makes fewer now): its meta removed")
    for f in sorted(assets.iterdir()):
        if f.name.startswith("PlasmaCannon_") and f.suffix.lower() in (".fbx", ".gltf", ".png"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    ids = {GLOW: ID["PaintGlow"]}
    if uses_mandel(lay["materials"]): # (its oculus the Cruiser Turret's terraced bowl: tools/ftbowl.py)
        ids[MANDEL] = mandelbrot_glow(vanilla, assets, "PlasmaCannon", S)
    for src in MATERIAL_SOURCES:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in MODELS.items():
        used = {str(i): [GLOW] for i in range(ORB_LEVELS)} if kind == "orb" else lay["materials"][kind]
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            ref = ID["Glow"] if kind == "orb" else ids.get(n) or ids.get(base)   # (the flying orb: no block, no paint)
            if not ref:
                raise Fail(f"no game material for slot {n}")
            # (the block's own panels take paint, and the head's still copies in its broken models: the head is drawn in it)
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared, moving=kind in ("fractured", "deformed"))})
        collision = files.get(stem + "_collision.gltf") or (shared["collider"] if kind in ("s2glow", "oculusglow") else None)   # (paint.py)
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": assigns,
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[stem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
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
        f = assets / (stem + ".model")
        if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
            put(f, to_json(model))
        model_ids[key] = S(key)
        meta(f, model_ids[key], None if kind == "orb" else material_unlock(lay, kind))   # (over the SDK's limits: unlocked, as the game's own metas do)

    # ---- the definitions: the turret's, ids swapped
    icon = files["PlasmaCannon_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in MODELS:
        if key in V:   # (the oculus's is ours alone)
            mapping[V[key]] = model_ids[key]
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in COPIES}
    quiet_turret_audio(docs)   # (the game's turret idle and turning sounds took the footsteps' channels)
    # its light menu (the user): the game's colour picker and brightness slider (turretbase.light_menu)
    for l_folder, l_src, l_dst, l_key in light_copies("PlasmaCannon"):
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    light_menu(vanilla, docs, "PlasmaCannon", ID, model_ids, COLOUR, assets)

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name (the game adds its size: "Plasma Cannon 2.5 m"), icon, recipe, density, menu entry, power
    p = manip("PlasmaCannon_PowerableBlockDefinition.partialdef")
    p["UIData"] = {"Name": NAME, "Icon": "{G}" + icon}
    p["Recipe"] = ID["Recipe"]
    p["Density"] = ID["Density"]
    p["BlockKind"] = ID["Kind"]
    p["DisplaySizeOverride"] = 2.5
    p["MountPointGeneratorSettings"] = {"Directions": "Down"} # (its underside only: not on its side, the user)
    p["ConsumedResource"] = {"Amount": POWER}

    # its model: whole, damaged, broken; its dummies (the turret's, placed on ours: its shots and their flash at the
    # muzzle; the control panel's, as the large turret's); its build stages
    bm = manip("PlasmaCannon_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    turret_dummies = {c["Value"]["Name"]: c["Value"] for c in read_json(rt / "RocketTurret250_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    big = {c["Value"]["Name"]: c["Value"] for c in read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    pivot, muzzle, tx, ty, tz = lay["pivot"], lay["muzzle"], *lay["terminal"]
    tw, th = lay["terminal_size"]   # (the game's small access terminal's size)

    def moved(d, pos, fracture=None, section=None, scale=None):
        d = json.loads(json.dumps(d))
        d["Transform"]["Transform"]["Position"] = block_space(pos)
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
        moved(turret_dummies["Barrel1"], (0, muzzle, pivot), scale=(0.1, 0.1, 0.5)),
        moved(turret_dummies["Conveyor"], tuple(lay["conveyor"]), fracture=lay["port_piece"], section="ConveyorBottom01"),
        moved(turret_dummies["ConstructionStageParticles"], (0, 0, 1.0)),
        moved(turret_dummies["TurretAzimuthOrigin"], (0, 0, lay["azimuth"])),
        moved(turret_dummies["TurretElevationOrigin"], (0, 0, pivot)),
        straight(moved(big["TerminalFront"], (tx, ty, tz), fracture=lay["terminal_piece"], section="TerminalFront",
                       scale=(tw, th, 0.05))),   # (on the game's small access terminal, its size, straight: as the game's own)
    ]
    bm["Dummies"] = {"$DeltaEncoded": True, "Keys": [S("dummy:" + d["Name"]) for d in dummies],
                     "Changed": [{"Kind": "Insert", "Index": i, "Value": d} for i, d in enumerate(dummies)], "Removed": []}
    stage_mats = {}
    for kv in read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["BuildProgressModels"]:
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
    late = [x for x in parts if mat_of(x) in LATE_HERE]

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    # as the game's turrets go up: the pieces in raw construction metal (scaffold chrome, no screen, glass or glow yet),
    # finished more at each stage, then the whole model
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

    # breaking: losing its plinth, its yoke or its cannon wrecks it
    manip("PlasmaCannon_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    # the turret's own pieces in the damaged and broken models are hidden while its turning parts are there
    cs = manip("PlasmaCannon_ConditionalSubPartsDefinition.partialdef")
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    cs["MeshPartsToHideWhenActive"] = {"$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
                                       "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # the turning parts: the cannon's elevation axis this far up; their models; the cannon's "Barrel" dummy, where a
    # player at its controls sees from (the turret camera and the direct-control aiming read it): over the cannon,
    # looking out along it
    s1 = manip("PlasmaCannonSubpart.partialdef")
    child = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]["Changed"][0]["Value"]
    for ob in child["ObjectBuilders"]:
        v = ob.get("Value")
        if v and "ChildTransformComponent" in v.get("$Type", ""):
            v["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, pivot, 0)
    # the oculus in its barrel's tip (tools/ftlitflower.py): a child of the cannon's (its hierarchy empty
    # in the game's turret), spinning in its socket while it fires
    if "oculus" not in lay:
        raise Fail("the forged cannon has no oculus (its layout says nothing of it): forge the cannon again")
    oculus = write_orb(vanilla, assets, lay, model_ids["OculusModel"], ID, stem="PlasmaCannonOculus", name="Oculus", place="oculus",
                       keys=("OculusModelComp", "OculusSpin", "OculusComp"), spin=OCULUS_SPIN)
    head = [ob["Value"] for ob in child["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
            and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(head) != 1 or head[0].get("Children"):
        raise Fail("the 2.5 m Rocket Turret's tipping part isn't as it was (its hierarchy, empty, where the oculus goes)")
    # its glow: the coil's (a still child of the head) and the oculus's glowing trims (a still child of the oculus: they
    # spin with it), their own models with the glow, drawn in the block's paint
    coil = static_child(vanilla, assets, "PlasmaCannonCoilGlow", model_ids["S2GlowModel"], (ID["CoilGlowModelComp"], ID["CoilGlowComp"]), 2,
                        painted=True)
    trims = static_child(vanilla, assets, "PlasmaCannonOculusGlow", model_ids["OculusGlowModel"], (ID["TrimGlowModelComp"], ID["TrimGlowComp"]), 3,
                         painted=True)
    hierarchy = [ob["Value"] for ob in oculus["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
                 and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(hierarchy) != 1:
        raise Fail("the oculus has no hierarchy of its own (the gyroscope's sphere's) for its glow")
    hierarchy[0]["Children"] = [{"Key": S("oculus-glow:child"), "Value": trims}]
    head[0]["Children"] = [{"Key": S("oculus:child"), "Value": oculus}, {"Key": S("coil-glow:child"), "Value": coil}]
    # the head in the block's paint (the user: the turrets' tops "grey still", chose "Paint heads like the base"):
    # the turntable and yoke (S1) and the cannon (S2) keep their models (the turret view, what's hit) but don't draw them; a
    # still child of each draws the same model, its grey panels the paintable ones
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S1Comp"), s1["_entity"]["ObjectBuilders"])
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S2Comp"), child["ObjectBuilders"])
    looks = {part: look_child(vanilla, assets, shared, f"PlasmaCannon_{part}Look", assets / f"PlasmaCannon_{part}.model",
                              (S(f"{part}look:Model"), S(f"{part}look:ModelComponent"), S(f"{part}look:Composite")), oid,
                              material_unlock(lay, part.lower()))
             for part, oid in (("S2", 4), ("S1", 5))}
    head[0]["Children"].append({"Key": S("s2-look:child"), "Value": looks["S2"]})
    root = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]
    root["Keys"].append(S("s1-look:child"))
    root["Changed"].append({"Kind": "Insert", "Index": len(root["Keys"]) - 1, "Value": looks["S1"]})
    manip("PlasmaCannonS1_ModelComponentDefinition.partialdef")["Model"] = "{G}" + model_ids["S1Model"]
    s2 = manip("PlasmaCannonS2_ModelComponentDefinition.partialdef")
    s2["Model"] = "{G}" + model_ids["S2Model"]
    up, ahead = lay["view"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(0, up, -ahead)
    # the direct-control aiming bends its shots onto what the crosshair is on (the game's DirectControlConvergeTargeting:
    # a ray from the camera, which it reckons as the "Barrel" dummy turned by the aim plus this offset, in the block's
    # space): the offset is where the head turns about (its TurretElevationOrigin), as on the game's own 2.5 m turret
    # (0.125, 1, 0.125). It was (0, 0, 0) before, so that ray left from well under the view and, under a player's
    # control, the shots and the drawn orbs landed under the crosshair (the user's screenshot of the Plasma Cannon)
    manip("PlasmaCannon_DirectControlConvergeTargetingDefinition.def").update(   # (its crosshair's: all its reach, not 100 m)
        {"CameraAdditionalOffset": block_space((0, 0, pivot)), "MaxConvergenceDistance": projectile("plasma_shell")["rangeM"] + 5})

    # its targeting: up as far as its cannon tips, down to its horizon (LOWEST_AIM)
    at = manip("PlasmaCannon_AutoTargetingDefinition.partialdef")
    at.update({"MinElevation": max(lay["min_elevation"], LOWEST_AIM), "MaxElevation": lay["max_elevation"], **QUICK_TARGETING})
    # its weapon: Plasma Cells where the turret took rockets, an orb a second as long as it fires (the gatling turret's reload;
    # no spread); its inventory (filled through the conveyor port) holds them instead of rockets
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    shell = projectile("plasma_shell")
    ticks = round(3600 / shell["roundsPerMinute"])   # (the game fires on 60 Hz ticks)
    manip("PlasmaCannon_ProjectileWeaponDefinition.partialdef").update({
        "RoundsPerMinute": laserfx.rpm_for(ticks), "ReloadTime": GATLING_RELOAD, "MaxCapacity": CELLS,
        # (a spread of 0.2 degrees, up and across, every shot: its turret re-checks its line of sight down the
        # very line its orbs fly, and an orb in the way drops the target. The game draws it at the full spread after
        # the first shot and lets it fall back only over DeviationResetTime)
        "MaxAngleDeviation": 0.00175, "MaxAngleDeviationTime": 1_000_000, "DeviationResetTime": 6_000_000_000,
        "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ID["AmmoItem"]}], "Removed": []}})
    # its sounds: its shot each orb (FIRE_SOUND, played whole), the silent "shooting" sound (PRESS_SOUND, as the ion's),
    # the gatling turret's reload
    manip("PlasmaCannon_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False,
                                                                             "OnShootingAudio": PRESS_SOUND, "OnReloadAudio": RELOAD_SOUND})
    manip("PlasmaCannon_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ID["AmmoItem"]]}
    # its effects, played by the game (tools/laserfx.py): each shot the muzzle's flash, what its orb carries as it flies, its
    # explosion; the muzzle's the artillery's fireball too, FIREBALL as big (the small fixed cannon plays it too)
    spec = laserfx.plasma_effects(ORB_COLOUR, ORB_CORE)
    with_fireball(spec["PlasmaMuzzle"], FIREBALL)
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), spec, ROOT / "assets" / "effects")
    laserfx.weapon_effects(manip("PlasmaCannon_ProjectileWeaponEffectsDefinition.partialdef"), fx["PlasmaMuzzle"], 60 / ticks,
                           spec["PlasmaMuzzle"]["once"])

    # its oculus spins only while it fires, under the turret's own fixed-weapon animator (the user: "it should
    # only spin while the gun is firing, so the other ones don't look out of place"; till then it spun whenever the
    # turret was on: spin_while_working), at the fixed guns' 720 degrees a second

    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- the turret view: the game's camera table gives the cannon the 2.5 m turret's camera
    cams = read_json(vanilla / "System" / "Controller" / "CameraSystem.def")
    if cams["$Value"]["Guid"] != CAMERA_SYSTEM:
        raise Fail("the game's camera system isn't where it was (System/Controller/CameraSystem.def)")
    prefabs = cams["$Value"]["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the 2.5 m Rocket Turret's turning part any more")
    put_def("PlasmaCannon_CameraSystem_Override.partialdef",
            override(CAMERA_SYSTEM, type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
            S("override:camera-system"))

    # ---- its rounds and ammo: the orb and its explosion (plasma_orb.py); a cell of roundsPerItem; the item the gatling ammo
    # box renamed (its icon, its look dropped), made at the Gearforge (its Ammo tab, after the gatling ammo) from the box's
    # inputs and uranium ore
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    icons = read_json(rounds / "ProjectileGatling.def")["$Value"]
    prefab = plasma_orb.write_orb(vanilla, put_def, S, model_ids["OrbModel"], fx["PlasmaOrb"])
    blast = plasma_orb.write_blast(vanilla, put_def, S, fx["PlasmaBlast"], shell["blastRadiusM"], BLAST, HARDNESS, BLAST_SOUND)
    plasma_orb.write_round(vanilla, put_def, ID["Round"], prefab, blast, {k: icons[k] for k in ("AmmoIcon", "AmmoHighlightIcon")},
                           shell["speedMps"], shell["rangeM"], DIRECT, HARDNESS)
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": shell["roundsPerItem"], "ProjectileDefinition": ID["Round"]})
    put_def("PlasmaCell_AmmoDefinition.def", ammo_def, ID["Ammo"])
    box = vanilla / "Items" / "Ammo" / "GatlingAmmoItem"
    item = read_json(box / "ItemGatlingAmmo.def")
    if item["$Value"]["Guid"] != GATLING_AMMO:
        raise Fail("the game's gatling ammo box isn't where it was (Items/Ammo/GatlingAmmoItem)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME,
                           "Description": f"{shell['roundsPerItem']} Shots For Plasma Cannon and Small Fixed Plasma Cannon"})   # (one line in the Gearforge)
    put_def("PlasmaCell.def", item, ID["AmmoItem"])
    ammo_recipe = read_json(box / "GatlingAmmoItemRecipeDefinition.def")
    if ammo_recipe["$Value"]["Guid"] != GATLING_RECIPE:
        raise Fail("the game's gatling ammo recipe isn't where it was")
    ammo_recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    inputs = [dict(e["Value"]) for e in ammo_recipe["$Value"]["Inputs"]] + [{"Item": URANIUM_ORE, "Amount": URANIUM_PER_CELL}]
    ammo_recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": e} for i, e in enumerate(inputs)]
    ammo_recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("PlasmaCell_ItemRecipeDefinition.def", ammo_recipe, ID["AmmoRecipe"])
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def("PlasmaCell_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def("PlasmaCell_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][GATLING_AMMO])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("PlasmaCell_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))
    if ID["AmmoRecipe"] not in write_ammo_tab(vanilla):   # (its recipe in the Gearforge's Ammo tab, with the Ion Cannon's)
        raise Fail("the Plasma Cell's recipe isn't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")

    # ---- cost and weight: TIMES the 2.5 m Rocket Turret's (its recipe mix and build time; its mass from its density's
    # curve and its collision's cells, as the game counts them)
    template = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurretPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", template["Density"])["$Value"]["MassCurveModifier"]
    turret_cells = collision_cells(rt / "Models" / "NonFractured" / "Base" / "RocketTurret250_Base_collision.gltf")
    turret_mass = mass_of(turret_cells, curve)
    mix = by_guid(vanilla / "Blocks" / "RocketTurret", template["Recipe"])["$Value"]
    mix = mix.get("Manipulator") or mix

    def times(items, kind):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": it["Value"]["Amount"] * TIMES}}
                for i, it in enumerate(items or [])] or None
    recipe = {"$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
              "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
              "$Value": {"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), tech_parts("plasma", "turret"), lambda p: S("recipe:part:" + p)),
                         "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}}
    put_def("PlasmaCannon_RecipeDefinition.def", {**recipe, "$Value": scale_recipe(recipe["$Value"], "turret")}, ID["Recipe"])
    n = lay["cells"]
    k = (TIMES * turret_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    density = {"$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
               "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
               "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(k, 4)}}
    put_def("PlasmaCannon_Density.def", density, ID["Density"])

    # ---- build menu: Weapons, Turrets, its own group (as before)
    group = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
             "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
             "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": ORDER,
                        "Subcategories": [{"Key": S("group:subcategory"), "Value": TURRET_SUBCATEGORY}], "BlockKinds": []}}
    put_def("PlasmaCannonBlockGroupDefinition.def", group, ID["Group"])
    kind = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
            "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Kind"], "Name": NAME,
                       "Description": weapon_description(shell["rangeM"], AMMO_NAME),
                       "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}
    put_def("PlasmaCannonBlockKindDefinition.def", kind, ID["Kind"])

    names = {"292eba9e": "steel plate", "b4216d5c": "steel tube", "13fe6b89": "motor", "828c2c1e": "motherboard"}
    r = recipe["$Value"]
    mix_text = ", ".join(f"{it['Value']['Amount']} {names.get(it['Value']['Item'][:8], it['Value']['Item'])}"
                         for it in (r["CriticalItems"] or []) + (r["OptionalItems"] or []))
    lightless.write(assets, "PlasmaCannon", NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "plasma-cannon-lightless:") # (the user)
    print(f"{NAME} written: {assets} (block {ID['Powerable']}): {n} cells -> density {k:.3f}, {mass_of(n, k):.0f} kg "
          f"({TIMES} x the game's 2.5 m Rocket Turret's {turret_mass:.0f}, {turret_cells} cells); recipe mix {mix_text}; "
          f"aims {max(lay['min_elevation'], LOWEST_AIM)} to {lay['max_elevation']} degrees; "
          f"its glow sRGB {GLOW_SRGB} x{GLOW_STRENGTH}; "
          f"{AMMO_NAME}: {shell['roundsPerItem']} orbs, {60 / laserfx.shot_ticks(laserfx.rpm_for(ticks)):g} a second, {shell['speedMps']} m/s, "
          f"{shell['rangeM'] / shell['speedMps']:.2f} s to its {shell['rangeM']} m; {DIRECT:g} to a block it strikes and {BLAST:g} from its {shell['blastRadiusM']} m explosion")


if __name__ == "__main__":
    run_main(main)
