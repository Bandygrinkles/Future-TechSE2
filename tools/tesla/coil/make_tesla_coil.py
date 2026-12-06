#!/usr/bin/env python3
"""Writes the Tesla Coil Turret's Mod SDK content (sdkmod/LASER/Assets/TeslaCoil) next to its forged model. No scripts.

A Tesla Coil Turret that needs no scripts:
- underneath it the game's 2.5 m Rocket Turret (its definitions copied, ids swapped): the game's turret targeting and view,
  its ammo through the conveyor port under its plinth. Its turning parts are tiny, hidden in the orb, and aim at once;
- its strikes: the game's hitscan, one a second out to RANGE m, stopping at the first thing it meets. Each does to one
  block the rocket's direct hit and its blast, and BLOCK_TIMES as much: hitscan has no blast and
  can't arc on to other targets. A rocket's push, a scorch mark, a ball of soft terrain (CRATER m) dug out;
- its lightning drawn by the game (tools/tesla/coil/coilfx.py): each strike's muzzle effect, one of a few picked at random, and its
  impact, which ends it there;
- the game's light menu;
- its windings glow in the block's paint colour (tools/tesla/paint.py, the user: "lights only", as L.A.S.E.R's: its
  panels and decals no longer take paint);
- its sounds: the mod's own discharge each strike (tools/tesla/audio/make_zap.py), the rocket's bang, its thunder, where it strikes.
Its ammo, Tesla Coil Ammo: the game's gatling ammo box (its icon tinted, its cost), BOLTS strikes each; its recipe goes in
the Gearforge's Ammo tab with the Tesla Cell's (make_tesla_gun.py writes both: run it after this).

Usage:  blender --background --factory-startup --python tools/tesla/coil/forge_tesla_coil.py -- sdkmod/LASER/Assets/TeslaCoil
        python tools/tesla/coil/make_tesla_coil.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
        python tools/tesla/make_tesla_gun.py
"""
import argparse
import colorsys
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from modtools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, straight, swap, to_json  # noqa: E402
from tint_icons import read_png, write_png  # noqa: E402
from turretbase import (AMMO_CONFIG, CAMERA_SYSTEM, DECAL_MATERIALS, FLOATING_CONFIG, GATLING_AMMO, GATLING_RECIPE,  # noqa: E402
                        GEARFORGE_OUT, LATE, MATERIAL_SOURCES, METAL, MIN_BLOCK_MASS, PAINTED, ROCKET, TURRET, TURRET_SUBCATEGORY,
                        V, added, block_space, by_guid, collision_cells, mass_of, material_unlock, override, type_of, vec)
import coilfx  # noqa: E402
import fx  # noqa: E402
import paint  # noqa: E402

S = lambda name: stable_id("tesla-coil:" + name)   # noqa: E731  (its ids: this mod's own)
NAME, AMMO_NAME = "Tesla Coil Turret (Future Tech)", "Tesla Coil Ammo (Future Tech)"
RANGE = 250                          # m: what it engages (its round reaches a little farther)
RATE = 60                            # strikes a minute
BOLTS = 10 # strikes an ammo item (20 before, the user: "10 shots per clip")
BLOCK_TIMES = 1.0                    # a strike's damage to a block: the rocket's direct hit and blast, times this (1.4 until
#, the user: "the explosion could do a little bit less damage")
CRATER = 1.5                         # m: the radius it digs in soft terrain (the rocket's blast: 3), none in the hardest
TIMES = 1                            # it costs and weighs this many times the game's 2.5 m Rocket Turret
POWER = 400 # what it draws (a 2.5 m turret's:, the user's power draws by size)
COLOUR = (0.30, 0.55, 1.0)           # its lightning's glow, the Tesla Gun's
CORE = (0.85, 0.92, 1.0)             # and its white-hot core
AMMO_HUE = 0.60                      # its ammo's icon: tinted electric blue
VIEW = (0.40, 0.30)                  # m: where a player at its controls sees from: above and ahead of the orb's middle
RELOAD_TIME = 20_000_000             # ticks: 2 s to load an ammo item
AIM_SPEED, ALIGNED = 1440, 3         # degrees a second its hidden parts aim (at once); degrees: aimed enough to fire
SHOOT_DELAY = 500_000                # ticks after aiming before it fires (0.05 s)
GLOW = "EmissiveColorable"           # its windings' slot (the forge's): the Tesla Gun's glow in the paint (paint.tesla_glow)
FIRE_SOUND = "event:/LASER/CoilZap"   # its strike: the mod's own (tools/audio/make_audio.py), once a strike, played whole. It was
# the game's electricity crackle, held while it fires: FMOD plays two of those at most, the nearest, within 30 m (
#   the user: "the tesla coil noise cuts out when a bunch of them are firing")
THUNDER = "event:/LASER/CoilStrike" # where it strikes: the mod's own crack (the game's explosion sound, a strike
#   a second a coil, rang over everything; and an explosion sound the game plays from its own pool is never freed, so after 31
#   no explosion in the game was heard)
# the game's damage types
BLOCK, FLOATING_OBJECT, FLORA = ("235c92de-c788-46f2-aab0-972b2e305115", "1a83ac16-b2e3-4fa5-869f-fa1cd63b290e",
                                 "9fc2643b-1e26-4aa6-957d-e72b7292d505")
CRITICAL = {"086749bf-91d2-4089-b62e-71764eb54fc2": "a28e367b-9919-4601-99f6-d333fcbdb0ba",   # player, NPC: {critical: plain}
            "b10eb750-79e5-4393-84d7-55a535184fa2": "798fe06a-94c8-4b50-9732-c7e957941646"}
COPIES = [   # (vanilla folder, vanilla file, our file, its own id's key)
    (TURRET, "RocketTurret250.partialdef", "TeslaCoil.partialdef", "Binding"),
    (TURRET, "RocketTurret250_Server.partialdef", "TeslaCoil_Server.partialdef", "ServerPrefab"),
    (TURRET, "RocketTurret250_ServerComposition.partialdef", "TeslaCoil_ServerComposition.partialdef", "ServerComp"),
    (TURRET, "RocketTurret250_Client.partialdef", "TeslaCoil_Client.partialdef", "ClientPrefab"),
    (TURRET, "RocketTurret250_ClientComposition.partialdef", "TeslaCoil_ClientComposition.partialdef", "ClientComp"),
    (TURRET, "RocketTurret250_RocketTurretPowerableBlockDefinition.partialdef", "TeslaCoil_PowerableBlockDefinition.partialdef", "Powerable"),
    (TURRET, "RocketTurret250_BlockModelDefinition.partialdef", "TeslaCoil_BlockModelDefinition.partialdef", "BlockModel"),
    (TURRET, "RocketTurret250_BreakableBlockDefinition.partialdef", "TeslaCoil_BreakableBlockDefinition.partialdef", "Breakable"),
    (TURRET, "RocketTurret250_ConditionalSubPartsDefinition.partialdef", "TeslaCoil_ConditionalSubPartsDefinition.partialdef", "Conditional"),
    (TURRET, "Subpart/RocketTurret250Subpart.partialdef", "TeslaCoilSubpart.partialdef", "S1Prefab"),
    (TURRET, "Subpart/RocketTurret250Subpart_Composite.partialdef", "TeslaCoilSubpart_Composite.partialdef", "S1Comp"),
    (TURRET, "Subpart/RocketTurret250S1Subpart_ModelComponentDefinition.partialdef", "TeslaCoilS1_ModelComponentDefinition.partialdef", "S1ModelComp"),
    (TURRET, "Subpart/RocketTurret250SubpartS2_ModelComponentDefinition.partialdef", "TeslaCoilS2_ModelComponentDefinition.partialdef", "S2ModelComp"),
    (TURRET, "Subpart/S2_CompositeDefinition.def", "TeslaCoilS2_CompositeDefinition.def", "S2Comp"),
    (TURRET, "RocketTurret250_RocketTurret_AutoTargetingDefinition.partialdef", "TeslaCoil_AutoTargetingDefinition.partialdef", "AutoTargeting"),
    (TURRET, "RocketTurret250_RocketTurret_ProjectileWeaponDefinition.partialdef", "TeslaCoil_ProjectileWeaponDefinition.partialdef", "Weapon"),
    (TURRET, "RocketTurret250_Rocket_InventoryDefinition.partialdef", "TeslaCoil_InventoryDefinition.partialdef", "Inventory"),
    (TURRET, "RocketTurret250_DirectControlConvergeTargetingDefinition.def", "TeslaCoil_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
    ("Blocks/RocketTurret/600", "RocketTurret600_Client_ProjectileWeaponAudioDefinition.partialdef", "TeslaCoil_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    (TURRET, "RocketTurret250_Client_AutoTargetingAudioDefinition.partialdef", "TeslaCoil_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
    (TURRET, "Subpart/RocketTurret200Subpart_ProjectileWeaponEffectsDefinition.partialdef", "TeslaCoil_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
]
MODELS = {   # our models: (file stem, the forge's kind)
    "BaseModel": ("TeslaCoil_Base", "base"),
    "S1Model": ("TeslaCoil_S1", "s1"),
    "S2Model": ("TeslaCoil_S2", "s2"),
    "FracturedModel": ("TeslaCoil_Fractured", "fractured"),
    "DeformedModel": ("TeslaCoil_Deformed", "deformed"),
}
PRECISELESS = ("s1", "s2")   # its turning parts: no precise collider (a game bug puts a child's child's at the block's foot,
#                              over the conveyor port)


def mat_of(part):
    m = part.split("-", 1)[1]
    return m[:-len("_Subpart")] if m.endswith("_Subpart") else m


def tint_ammo(rgba):
    """The gatling ammo box's icon in electric blue: its greys a cool blue, anything coloured blue."""
    r, g, b, a = rgba
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    out = (v * 0.74, v * 0.90, min(1.0, v * 1.22)) if s < 0.15 else colorsys.hsv_to_rgb(AMMO_HUE, max(s, 0.6), min(1.0, v * 1.15))
    return tuple(round(c * 255) for c in out) + (a,)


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
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / "TeslaCoil"
    layout_file = ROOT / "tools" / "tesla" / "coil" / "layout.json"
    if not (assets / "TeslaCoil_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge the coil first: blender --background --factory-startup --python tools/tesla/coil/forge_tesla_coil.py -- " + str(assets))
    lay = read_json(layout_file)
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              AmmoItem=S("AmmoItem"), AmmoRecipe=S("AmmoRecipe"), Ammo=S("Ammo"), Projectile=S("Projectile"), AmmoIcon=S("AmmoIcon"))
    meta(assets, ID["Folder"])
    written = {"TeslaCoilAmmo_Icon.png", "TeslaCoilAmmo_Icon.png.meta"}

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
        written.update((name, name + ".meta"))

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots; the windings' glow)
    files = {}
    for f in sorted(assets.iterdir()):
        if f.suffix.lower() in (".fbx", ".gltf") or f.name == "TeslaCoil_200.png":
            files[f.name] = S(f.name)
            meta(f, files[f.name])
            written.update((f.name, f.name + ".meta"))
    shared = paint.write(vanilla, assets)
    ids = {GLOW: paint.tesla_glow(vanilla, assets)}   # (its lights in the block's paint; its panels and decals not: paint.py)
    for src in MATERIAL_SOURCES:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in DECAL_MATERIALS.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in MODELS.items():
        used = lay["materials"][kind]
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            ref = ids.get(n) or ids.get(base)
            if not ref:
                raise Fail(f"no game material for slot {n}")
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared)})   # (the block's own panels take paint)
        collision = files.get(stem + "_collision.gltf")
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
        meta(f, model_ids[key], material_unlock(lay, kind))   # (over the SDK's material limits: unlocked, as the game's own metas do)
        written.update((f.name, f.name + ".meta"))

    # ---- its ammo's icon: the gatling ammo box's, blue
    w, h, px = read_png(vanilla / "Items" / "Ammo" / "GatlingAmmo" / "GatlingAmmo_Icon.png")
    write_png(assets / "TeslaCoilAmmo_Icon.png", w, h, [tint_ammo(p) for p in px])
    meta(assets / "TeslaCoilAmmo_Icon.png", ID["AmmoIcon"])

    # ---- the definitions: the turret's, ids swapped
    icon = files["TeslaCoil_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in MODELS:
        mapping[V[key]] = model_ids[key]
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in COPIES}
    # no idle hum (the game's turret hums took every sound channel; L.A.S.E.R tools/quiet_turret.py, loaded by path)
    import importlib.util
    spec = importlib.util.spec_from_file_location("quiet_turret", Path(__file__).resolve().parents[2] / "quiet_turret.py")
    quiet = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(quiet)
    if not quiet.quiet_effects(docs, vanilla, ROOT, put, meta, stable_id, to_json):
        raise Fail("the Tesla Coil's copies don't name the Rocket Turret's block effects any more")
    # its light menu (the user): the game's colour picker and brightness slider (L.A.S.E.R's turretbase.light_menu)
    sys.path.append(str(Path(__file__).resolve().parents[2]))   # (L.A.S.E.R's tools: its ftlight, after this one's own)
    import ftlight
    for k, v in ftlight.LIGHT_IDS.items():   # (the light's ids: ours, its copies' mapped to them)
        ID[k] = S(k)
        mapping[v] = ID[k]
    for l_folder, l_src, l_dst, l_key in ftlight.light_copies("TeslaCoil"):
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    spec = importlib.util.spec_from_file_location("laser_turretbase", Path(__file__).resolve().parents[2] / "turretbase.py")
    laser_turretbase = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(laser_turretbase)
    # (its windings' glow is in fracture groups, "Fracture_03-EmissiveColorable": listed, or the menu never colours them)
    ftlight.graft_light(vanilla, docs, "TeslaCoil", ID, model_ids, laser_turretbase.block_glow(assets), COLOUR, toggle=False)
    scale_recipe, tech_parts, with_parts = laser_turretbase.scale_recipe, laser_turretbase.tech_parts, laser_turretbase.with_parts # (its cost)
    laser_turretbase.add_moving_glow(docs, "TeslaCoil", laser_turretbase.moving_glow(assets))   # (its moving glow, in the light's swap)

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name (the game adds its size), icon, recipe, density, menu entry, power
    p = manip("TeslaCoil_PowerableBlockDefinition.partialdef")
    p.update({"UIData": {"Name": NAME, "Icon": "{G}" + icon}, "Recipe": ID["Recipe"], "Density": ID["Density"], "BlockKind": ID["Kind"],
              "DisplaySizeOverride": 2.5, "ConsumedResource": {"Amount": POWER}})

    # its model: whole, damaged, broken; its dummies (the turret's: its turning parts' origins at the orb's centre, its barrel
    # just outside the orb, ahead; the control panel's, as the large turret's); its build stages
    bm = manip("TeslaCoil_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    turret_dummies = {c["Value"]["Name"]: c["Value"] for c in read_json(rt / "RocketTurret250_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    large = read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    big = {c["Value"]["Name"]: c["Value"] for c in large["Dummies"]["Changed"]}
    pivot, (tx, ty, tz), (tw, th) = lay["pivot"], lay["terminal"], lay["terminal_size"]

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
        moved(turret_dummies["Barrel1"], (0, lay["barrel"], pivot), scale=(0.1, 0.1, 0.1)),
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
    for kv in large["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            m = ch["Value"]["SetMaterial"]
            if m:
                stage_mats[m[:8]] = m
    parts = lay["parts"]["fractured"]
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE]

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    # as the game's turrets go up: the pieces in raw construction metal (scaffold chrome, no screen or glow yet), finished
    # more at each stage, then the whole model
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

    # breaking: losing its plinth, its coil or its orb wrecks it; its damaged and broken models have none of the turning parts'
    # pieces (hidden stand-ins): nothing to hide
    manip("TeslaCoil_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    manip("TeslaCoil_ConditionalSubPartsDefinition.partialdef")["MeshPartsToHideWhenActive"] = {
        "$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
        "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # the turning parts: the tipping part's axis at the orb's centre; their stand-in models; the tipping part's "Barrel" dummy,
    # where a player at its controls sees from (the turret camera and the direct-control aiming read it): over the orb's front
    child = manip("TeslaCoilSubpart.partialdef")["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]["Changed"][0]["Value"]
    tipped = [ob["Value"] for ob in child["ObjectBuilders"] if "ChildTransformComponent" in ((ob.get("Value") or {}).get("$Type") or "")]
    if len(tipped) != 1:
        raise Fail("the 2.5 m Rocket Turret's tipping part isn't as it was (its place on the turning part)")
    tipped[0]["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, pivot, 0)
    manip("TeslaCoilS1_ModelComponentDefinition.partialdef")["Model"] = "{G}" + model_ids["S1Model"]
    s2 = manip("TeslaCoilS2_ModelComponentDefinition.partialdef")
    s2["Model"] = "{G}" + model_ids["S2Model"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(0, VIEW[0], -VIEW[1])
    # the direct-control aiming bends its shots onto what the crosshair is on (a ray from the camera, the "Barrel" dummy turned by
    # the aim plus this offset, in the block's space): the offset is where the head turns about, its reach all of the round's
    manip("TeslaCoil_DirectControlConvergeTargetingDefinition.def").update(
        {"CameraAdditionalOffset": block_space((0, 0, pivot)), "MaxConvergenceDistance": RANGE + 5})

    # its targeting: all round, straight down to straight up (nothing turns that anyone sees); its hidden parts aim at once, and
    # it fires as soon as they have
    manip("TeslaCoil_AutoTargetingDefinition.partialdef").update(
        {"MinElevation": -90, "MaxElevation": 90, "MaxEngagementRange": RANGE, "AzimuthSpeed": AIM_SPEED,
         "ElevationSpeed": AIM_SPEED, "AlignmentPrecisionThreshold": ALIGNED, "ShootDelayOnTargetAlign": SHOOT_DELAY})
    # its weapon: Tesla Coil Ammo where the turret took rockets; strikes a minute; an ammo item a load
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    manip("TeslaCoil_ProjectileWeaponDefinition.partialdef").update(
        {"RoundsPerMinute": RATE, "ReloadTime": RELOAD_TIME, "MaxCapacity": 1, "MaxAngleDeviation": 0,
         "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ID["AmmoItem"]}], "Removed": []}})
    manip("TeslaCoil_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ID["AmmoItem"]]}
    # its sounds: its discharge each strike, the rocket block's loading and dry click; none from its hidden turning parts
    manip("TeslaCoil_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False})
    manip("TeslaCoil_AutoTargetingAudioDefinition.partialdef").update({"OnAlignAudio": None, "OnIdleAudio": None})

    # ---- its lightning, played by the game (tools/tesla/coil/coilfx.py): each strike's muzzle effect, one of a set, at the shot's own
    # origin and facing along it (no turn, no offset); where it strikes the impact, facing back along the shot, at its own size
    spec = coilfx.coil_effects(COLOUR, CORE, lay["barrel"], lay["orb_radius"])
    reach = RANGE + 5
    drawn = coilfx.REACH
    if not reach - 2 < drawn <= reach:
        raise Fail(f"its lightning is drawn {drawn:g} m long, its round reaches {reach} m (coilfx.REACH)")
    effects = fx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), spec)
    bolts = ["CoilBolt" + v for v in coilfx.VARIANTS]
    manip("TeslaCoil_ProjectileWeaponEffectsDefinition.partialdef").update(
        {"OnFireParticle": {"ParticleEffect": fx.write_set(vanilla, put_def, lambda key: S("fx:" + key), "CoilBolts",
                                                           [effects[b] for b in bolts])},
         "BarrelOrientationOffsetEuler": vec(0, 0, 0), "BarrelOrientationOffset": {"X": 0, "Y": 0, "Z": 0, "W": 1}, "BarrelOffset": vec(0, 0, 0),
         "MaxMuzzleEffectsAtTheSameTime": fx.slots(RATE / 60, max(fx.longest_life(spec[b]) for b in bolts)), "AlwaysSpawnEffectAtDummy": False})
    visuals = fx.write_visuals(vanilla, put_def, lambda key: S("round:" + key), "CoilBolt", effects["CoilImpact"],
                               facing="IncidentDirection", scale=1, sound=THUNDER, everything=True)

    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- the turret view: the game's camera table gives the coil's tipping part the 2.5 m turret's camera
    cams = read_json(vanilla / "System" / "Controller" / "CameraSystem.def")
    if cams["$Value"]["Guid"] != CAMERA_SYSTEM:
        raise Fail("the game's camera system isn't where it was (System/Controller/CameraSystem.def)")
    prefabs = cams["$Value"]["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the 2.5 m Rocket Turret's turning part any more")
    put_def("TeslaCoil_CameraSystem_Override.partialdef",
            override(CAMERA_SYSTEM, type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
            S("override:camera-system"))

    # ---- its round: the game's gatling round (hitscan), with no integrity (it stops at the first thing it meets, and a block
    # takes the table's Block entry; its cut in terrain a ball there); a rocket's damage, push and scorch
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    gat_doc = read_json(rounds / "ProjectileGatling.def")
    gat = gat_doc["$Value"]
    rocket = read_json(rounds / "ProjectileRocketLauncher.def")["$Value"]
    blast = read_json(vanilla / "System" / "Explosions" / "RocketExplosion.def")["$Value"]
    if "HitscanProjectileDefinition" not in gat_doc["$Type"] or not {"Integrity", "Impulse", "AreaEffectsRadius"} <= set(gat):
        raise Fail("the game's gatling round isn't as it was (Templates/BaseDefinitions/Projecticles/ProjectileGatling.def)")
    if rocket["ExplosionDefinition"] != blast["Guid"] or not rocket["Integrity"] > 0:
        raise Fail("the game's rocket isn't as it was (ProjectileRocketLauncher.def, RocketExplosion.def)")
    direct, burst = rocket["DamageTypeToDamage"], blast["DamageTypeToDamage"]
    if not {BLOCK, FLOATING_OBJECT, FLORA} | set(CRITICAL.values()) <= set(burst):
        raise Fail("the game's rocket blast isn't as it was (its damage by kind of target)")
    damage = {t: direct.get(t, 0) + burst.get(CRITICAL.get(t, t), 0) for t in {**direct, **burst}}
    damage[BLOCK] = round((rocket["Integrity"] + burst[BLOCK]) * BLOCK_TIMES)
    gat.update({"Guid": ID["Projectile"], "Range": reach, "DamageTypeToDamage": dict(sorted(damage.items())), "Integrity": 0,
                "MaximumVoxelHardnessAffected": blast["MaximumVoxelHardnessAffected"], "AreaEffectsRadius": CRATER,
                "DefaultDecal": blast["ExplosionDecal"], "DeformationCoefficient": rocket["DeformationCoefficient"],
                "Visuals": visuals, "Impulse": rocket["Mass"] * rocket["Velocity"]})
    put_def("CoilBolt_ProjectileDefinition.def", gat_doc, ID["Projectile"])

    # ---- its ammo: the gatling ammo box's look and cost
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": BOLTS, "ProjectileDefinition": ID["Projectile"]})
    put_def("TeslaCoilAmmo_AmmoDefinition.def", ammo_def, ID["Ammo"])
    box = vanilla / "Items" / "Ammo" / "GatlingAmmoItem"
    item = read_json(box / "ItemGatlingAmmo.def")
    if item["$Value"]["Guid"] != GATLING_AMMO:
        raise Fail("the game's gatling ammo box isn't where it was (Items/Ammo/GatlingAmmoItem)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"],
                           "Description": f"{BOLTS} Shots For Tesla Coil Turret"})
    put_def("TeslaCoilAmmo.def", item, ID["AmmoItem"])
    recipe = read_json(box / "GatlingAmmoItemRecipeDefinition.def")
    if recipe["$Value"]["Guid"] != GATLING_RECIPE:
        raise Fail("the game's gatling ammo recipe isn't where it was")
    recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": dict(e["Value"])} for i, e in enumerate(recipe["$Value"]["Inputs"])]
    recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("TeslaCoilAmmo_ItemRecipeDefinition.def", recipe, ID["AmmoRecipe"])
    # the game's tables: which ammo the item is, what it looks like dropped (the gatling ammo box), that the Gearforge may hold it
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def("TeslaCoilAmmo_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def("TeslaCoilAmmo_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][GATLING_AMMO])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("TeslaCoilAmmo_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))

    # ---- cost and weight: TIMES the 2.5 m Rocket Turret's (its recipe mix and build time; its mass from its density's curve and
    # its collision's cells, as the game counts them)
    template = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurretPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", template["Density"])["$Value"]["MassCurveModifier"]
    turret_mass = mass_of(collision_cells(rt / "Models" / "NonFractured" / "Base" / "RocketTurret250_Base_collision.gltf"), curve)
    mix = by_guid(vanilla / "Blocks" / "RocketTurret", template["Recipe"])["$Value"]
    mix = mix.get("Manipulator") or mix

    def times(items, kind, k=TIMES):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": it["Value"]["Amount"] * k}}
                for i, it in enumerate(items or [])] or None
    put_def("TeslaCoil_RecipeDefinition.def", {
        "$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
        # (its cost a 2.5 m turret's: the Rocket Turret's parts twice, the laser weapons' advanced parts, scaled)
        "$Value": scale_recipe({"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical", 2), tech_parts("laser", "turret"),
                                                                                lambda p: S("recipe:part:" + p)),
                   "OptionalItems": times(mix.get("OptionalItems"), "optional", 2), "BuildTimePerItem": mix.get("BuildTimePerItem")}, "turret")}, ID["Recipe"])
    n = lay["cells"]
    dk = (TIMES * turret_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    put_def("TeslaCoil_Density.def", {
        "$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(dk, 4)}}, ID["Density"])

    # ---- build menu: Weapons, Turrets, its own group
    put_def("TeslaCoilBlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": 4,
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": TURRET_SUBCATEGORY}], "BlockKinds": []}}, ID["Group"])
    put_def("TeslaCoilBlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": NAME,
                   "Description": f" • Max Firing Range - {RANGE:g}m\n • Ammo Type - {AMMO_NAME.replace(' (Future Tech)', '')}",   # (L.A.S.E.R's
                   #   weapons' style, turretbase.weapon_description)
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    for f in sorted(assets.iterdir()):   # (what this no longer writes; a particle texture's picture stays with its settings)
        if f.is_file() and f.name not in written and f.name.split(".")[0] + ".comptex" not in written:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    # the Gearforge's Ammo tab and the glow material: make_tesla_gun.py writes both
    gun = ROOT / "sdkmod" / "LASER" / "Assets" / "TeslaGun"
    tab = ROOT / "sdkmod" / "LASER" / "Assets" / "Gearforge" / "FutureTech_AmmoRecipes.def"   # (L.A.S.E.R's Future Tech Ammo tab:
    #   tools/turretbase.py AMMO_RECIPES, written by L.A.S.E.R's make scripts)
    if not (gun / "TeslaGlow.def").exists() or not tab.exists() or ID["AmmoRecipe"] not in read_text(tab):
        print("  NOW run python tools/tesla/make_tesla_gun.py and a L.A.S.E.R make script (it writes the Future Tech Ammo tab)")
    import lightless   # (L.A.S.E.R's tools: on the path since the light menu above)
    lightless.write(assets, "TeslaCoil", NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "tesla-coil-lightless:",
                    overrides={f"TeslaCoil_{k}.model": {"EmissiveColorable": "Chrome"} for k in ("Base", "Fractured", "Deformed")})   # (its coil chrome, the user)
    print(f"{NAME} written: {assets} (block {ID['Powerable']}, weapon {ID['Weapon']}): {n} cells -> {mass_of(n, dk):.0f} kg "
          f"(the game's 2.5 m Rocket Turret's {turret_mass:.0f} x {TIMES}); {RATE} strikes a minute (one every "
          f"{fx.shot_ticks(RATE)} ticks), {RANGE} m, damage {dict(sorted(damage.items()))}, push {gat['Impulse']:g}, a crater of "
          f"{CRATER:g} m; its lightning drawn {drawn:g} m, {manip('TeslaCoil_ProjectileWeaponEffectsDefinition.partialdef')['MaxMuzzleEffectsAtTheSameTime']} "
          f"muzzle effects kept; {AMMO_NAME} {ID['AmmoItem']}: {BOLTS} strikes an item")


if __name__ == "__main__":
    run_main(main)
