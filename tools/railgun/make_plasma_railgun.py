#!/usr/bin/env python3
"""Writes the L.A.S.E.R Plasma Railgun's Mod SDK content (sdkmod/LASER/Assets/PlasmaRailgun) next to its forged model.

A plasma railgun turret (its model: tools/railgun/forge_plasma_railgun.py) without scripts:
- underneath it the game's 2.5 m Rocket Turret (its definitions copied, ids swapped: targeting, the turret view, ammo
  through the conveyor port under its plinth);
- its slug: the weapon fires the game's piercing round itself, one a load (a Railgun Slug), RELOAD between them: the game's hitscan, its
  integrity the sheet's (plasma_rail): each block on its line takes what's left of it and wears it down by what it loses,
  so it goes through about 5 m of heavy armour, more of lighter blocks; no terrain cut;
- its streak drawn by the game (tools/laserfx.py rail_effects): each shot's muzzle effect lays a white-hot line, a green
  haze and boiling plasma wisps along the shot, its whole reach for a few ticks, its first metres lingering with the
  barrel (on a moving ship the streak was left behind); where it strikes the impact takes it away from there
  on, and bursts;
- its barrel the Plasma Cannon's glass and coil, smaller, in the Rail Cannon's brackets; in its muzzle the
  Plasma Cannon's oculus, spinning while it fires (as the Plasma Cannon's: a child of the cannon, the gyroscopes' animation
  controller), seen through the muzzle's slits and mouth;
- its glow plasma green, always (its heat bands, coil, brackets and the oculus's petals; no light menu);
- its sounds the mod's own: the shot, a capacitor charging up as it reloads, the hit (tools/audio/make_rail.py).

Usage:  blender --background --factory-startup --python tools/railgun/forge_plasma_railgun.py -- sdkmod/LASER/Assets/PlasmaRailgun
        python tools/railgun/make_plasma_railgun.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
(after tools/plasma/make_plasma_cannon.py: its plasma wisps are the Plasma Cannon's pictures)
"""
import argparse
import colorsys
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import Fail, find_sdk, meta, projectile, put, read_json, read_text, ROOT, run_main, stable_id, straight, swap, to_json  # noqa: E402
from ftlight import light_copies  # noqa: E402  (its light menu's definitions)
from turretbase import light_menu, quiet_turret_audio  # noqa: E402  (no idle hum or turning sound: footsteps heard)
from turretbase import scale_recipe # noqa: E402 (the weapons' costs scaled by size)
from turretbase import (QUICK_TARGETING, LOWEST_AIM, AMMO_CONFIG, CAMERA_SYSTEM, DECAL_MATERIALS, FLOATING_CONFIG,  # noqa: E402
                        GEARFORGE_OUT, MIN_BLOCK_MASS, MORE_MATERIALS, ROCKET, TURRET, TURRET_SUBCATEGORY, URANIUM_ORE,
                        V as TURRET_IDS, added, block_space, by_guid, collision_cells, mass_of, material_unlock, override,
                        type_of, vec, weapon_description, write_ammo_tab)
from turretbase import tech_parts, with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from ftblock import (GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material,  # noqa: E402
                     look_child, srgb_of, static_child, undrawn, write_orb)
from ftpng import read_png, write_png  # noqa: E402
import ftglow  # noqa: E402  (its glow's picture: the Plasma Cannon's)
import laserfx  # noqa: E402  (its streak and its strikes: particle effects the game plays)
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402  (its glow in its paint colour)

S = lambda name: stable_id("plasma-railgun:" + name)   # noqa: E731  (its ids: L.A.S.E.R's own)
NAME, AMMO_NAME = "Plasma Railgun (Future Tech)", "Railgun Slug (Future Tech)"
SLUG = projectile("plasma_rail")    # its numbers (design/sheets/projectiles.json): reach, one a load, its integrity
RELOAD = 50_000_000                 # ticks: its reload after each slug (5 s, the Rail Cannon's)
TIMES = 2                           # it costs and weighs this many times the game's 2.5 m Rocket Turret
POWER = 400 # what it draws (a 2.5 m turret's:, the user's power draws by size)
ORDER = 6                           # its place among the turrets' groups
URANIUM_PER_SLUG = 2                # a slug's uranium ore, besides the rocket's own inputs
AMMO_HUE = 125 / 360                # its ammo's icon: the rocket magazine's, tinted green
COLOUR = (0.03, 1.0, 0.08)          # the plasma's neon green (linear: the Plasma Cannon's)
CORE = (0.55, 1.0, 0.6)             # its white-hot core
GLOW_SRGB = srgb_of(COLOUR)         # its glow: that green, always (48, 255, 80)
GLOW = "EmissiveWhite"              # its glow's slot (the forge's)
FIRE_SOUND = "event:/LASER/RailFire"       # its shot: the mod's own (tools/audio/make_rail.py), once a slug
CHARGE_SOUND = "event:/LASER/RailCharge" # its reload: a capacitor charging up, RELOAD long (for a while a
#                                            breech loaded with a new shell: event:/LASER/RailLoad, set aside)
HIT_SOUND = "event:/LASER/RailHit"         # where it strikes
PRECISELESS = ("s2glow", "oculus", "oculusglow")   # the head's children: no precise collider (a game bug places a child's at
#                                     the block's foot)
OCULUS_SPIN = (720, 720, 720, 240)   # its oculus's spin while it fires, degrees a second (the fixed guns'); speeding up, slowing

# the 2.5 m Rocket Turret's ids its copies start from (not the light's: it has none)
V = dict(TURRET_IDS)   # (its light's ids too: its light menu, turretbase.light_menu)
COPIES = [   # (vanilla folder, vanilla file, our file, its own id's key)
    (TURRET, "RocketTurret250.partialdef", "PlasmaRailgun.partialdef", "Binding"),
    (TURRET, "RocketTurret250_Server.partialdef", "PlasmaRailgun_Server.partialdef", "ServerPrefab"),
    (TURRET, "RocketTurret250_ServerComposition.partialdef", "PlasmaRailgun_ServerComposition.partialdef", "ServerComp"),
    (TURRET, "RocketTurret250_Client.partialdef", "PlasmaRailgun_Client.partialdef", "ClientPrefab"),
    (TURRET, "RocketTurret250_ClientComposition.partialdef", "PlasmaRailgun_ClientComposition.partialdef", "ClientComp"),
    (TURRET, "RocketTurret250_RocketTurretPowerableBlockDefinition.partialdef", "PlasmaRailgun_PowerableBlockDefinition.partialdef", "Powerable"),
    (TURRET, "RocketTurret250_BlockModelDefinition.partialdef", "PlasmaRailgun_BlockModelDefinition.partialdef", "BlockModel"),
    (TURRET, "RocketTurret250_BreakableBlockDefinition.partialdef", "PlasmaRailgun_BreakableBlockDefinition.partialdef", "Breakable"),
    (TURRET, "RocketTurret250_ConditionalSubPartsDefinition.partialdef", "PlasmaRailgun_ConditionalSubPartsDefinition.partialdef", "Conditional"),
    (TURRET, "Subpart/RocketTurret250Subpart.partialdef", "PlasmaRailgunSubpart.partialdef", "S1Prefab"),
    (TURRET, "Subpart/RocketTurret250Subpart_Composite.partialdef", "PlasmaRailgunSubpart_Composite.partialdef", "S1Comp"),
    (TURRET, "Subpart/RocketTurret250S1Subpart_ModelComponentDefinition.partialdef", "PlasmaRailgunS1_ModelComponentDefinition.partialdef", "S1ModelComp"),
    (TURRET, "Subpart/RocketTurret250SubpartS2_ModelComponentDefinition.partialdef", "PlasmaRailgunS2_ModelComponentDefinition.partialdef", "S2ModelComp"),
    (TURRET, "Subpart/S2_CompositeDefinition.def", "PlasmaRailgunS2_CompositeDefinition.def", "S2Comp"),
    (TURRET, "RocketTurret250_RocketTurret_AutoTargetingDefinition.partialdef", "PlasmaRailgun_AutoTargetingDefinition.partialdef", "AutoTargeting"),
    (TURRET, "RocketTurret250_RocketTurret_ProjectileWeaponDefinition.partialdef", "PlasmaRailgun_ProjectileWeaponDefinition.partialdef", "Weapon"),
    (TURRET, "RocketTurret250_Rocket_InventoryDefinition.partialdef", "PlasmaRailgun_InventoryDefinition.partialdef", "Inventory"),
    (TURRET, "RocketTurret250_DirectControlConvergeTargetingDefinition.def", "PlasmaRailgun_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
    ("Blocks/RocketTurret/600", "RocketTurret600_Client_ProjectileWeaponAudioDefinition.partialdef", "PlasmaRailgun_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    (TURRET, "RocketTurret250_Client_AutoTargetingAudioDefinition.partialdef", "PlasmaRailgun_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
    (TURRET, "Subpart/RocketTurret200Subpart_ProjectileWeaponEffectsDefinition.partialdef", "PlasmaRailgun_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
]
BELL_LAYOUT = ROOT / "tools" / "railgun" / "layout_bell.json"   # its lightless copy's shape (forge_plasma_railgun.py --bell)
BELL_MODELS = ("S2Model", "S2GlowModel", "OculusModel", "OculusGlowModel", "FracturedModel", "DeformedModel")   # (its others the lit one's)
MODELS = {   # our models: (file stem, the forge's kind)
    "BaseModel": ("PlasmaRailgun_Base", "base"),
    "S1Model": ("PlasmaRailgun_S1", "s1"),
    "S2Model": ("PlasmaRailgun_S2", "s2"),
    "S2GlowModel": ("PlasmaRailgun_S2Glow", "s2glow"),   # (its glow: a still child of the cannon)
    "OculusModel": ("PlasmaRailgun_Oculus", "oculus"),   # (the Plasma Cannon's oculus in its muzzle, spinning)
    "OculusGlowModel": ("PlasmaRailgun_OculusGlow", "oculusglow"),   # (its glowing petals and pupil: a still child of the oculus)
    "FracturedModel": ("PlasmaRailgun_Fractured", "fractured"),
    "DeformedModel": ("PlasmaRailgun_Deformed", "deformed"),
}


def tint_ammo(rgba):
    """The rocket magazine's icon in plasma green: its greys a pale green-white, anything coloured green."""
    r, g, b, a = rgba
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    out = (v * 0.84, min(1.0, v * 1.12), v * 0.86) if s < 0.15 else colorsys.hsv_to_rgb(AMMO_HUE, max(s, 0.6), min(1.0, v * 1.15))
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
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaRailgun"
    layout_file = ROOT / "tools" / "railgun" / "layout.json"
    if not (assets / "PlasmaRailgun_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge the railgun first: blender --background --factory-startup --python tools/railgun/forge_plasma_railgun.py -- " + str(assets))
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon" / "LaserWisps.png").exists():
        raise Fail("its plasma wisps are the Plasma Cannon's pictures: run tools/plasma/make_plasma_cannon.py first")
    lay = read_json(layout_file)
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              AmmoItem=S("AmmoItem"), AmmoRecipe=S("AmmoRecipe"), Ammo=S("Ammo"), Slug=S("Slug"), AmmoIcon=S("AmmoIcon"),
              Glow=S("material:" + GLOW), PaintGlow=S("paint:material:" + GLOW), GlowModelComp=S("glow:ModelComponent"), GlowComp=S("glow:Composite"),
              OculusModelComp=S("oculus:ModelComponent"), OculusSpin=S("oculus:Spin"), OculusComp=S("oculus:Composite"),
              TrimGlowModelComp=S("oculus-glow:ModelComponent"), TrimGlowComp=S("oculus-glow:Composite"))
    meta(assets, ID["Folder"])

    written = set()

    def put_def(name, doc, guid):
        written.add(name)
        put(assets / name, to_json(doc))
        meta(assets / name, guid)

    # ---- its glow: plasma green, always, as bright as the game's own glows; the Plasma Cannon's picture (ftglow: the oculus's
    # petals less bright than its pupil; the rest on its bright middle)
    glow_material(vanilla, assets, "PlasmaRailgunGlow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), GLOW_SRGB, GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    # (worn as a copy in its paint colour, its panels not taking paint: tools/paint.py)
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / "PlasmaRailgunGlow.def", assets, "PlasmaRailgunPaintGlow", ID["PaintGlow"], shared["glow"])

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots; its glow slot ours)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):   # (a model level the forge no
        if not m.with_suffix("").exists():                                            # longer makes: its meta alone)
            m.unlink()
            print(f"  {m.name}: its model level is gone (the forge makes fewer now): its meta removed")
    for f in (assets / "BellPlasmaRailgun_200.png", assets / "BellPlasmaRailgun_200.png.meta"):   # (the --bell forge's icon: unused)
        f.unlink(missing_ok=True)
    for f in sorted(assets.iterdir()):
        if f.suffix.lower() in (".fbx", ".gltf") or f.name == "PlasmaRailgun_200.png":
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    ids = {GLOW: ID["PaintGlow"]}
    for src in MATERIAL_SOURCES:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in {**MORE_MATERIALS, **DECAL_MATERIALS}.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    def write_models(models, lay_, idfn):   # (the .model files: the game's materials on the forge's slots)
        out = {}
        for key, (stem, kind) in models.items():
            used = lay_["materials"][kind]
            assigns = []
            for n in sorted(set(m for lod in used.values() for m in lod)):
                base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
                ref = ids.get(n) or ids.get(base)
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
            out[key] = idfn(key)
            meta(f, out[key], material_unlock(lay_, kind))   # (over the SDK's limits: unlocked, as the game's own metas do)
        return out
    model_ids = write_models(MODELS, lay, S)
    # its lightless copy's shape (forge_plasma_railgun.py --bell: no claws, the Plasma Cannon's bell): its own models
    lay_bell = read_json(BELL_LAYOUT) if BELL_LAYOUT.exists() and (assets / "BellPlasmaRailgun_S2.fbx").exists() else None
    if lay_bell is None:
        raise Fail("forge its lightless copy's shape first: blender --background --factory-startup --python "
                   "tools/railgun/forge_plasma_railgun.py -- " + str(assets) + " --bell")
    write_models({k: ("Bell" + st, kind) for k, (st, kind) in MODELS.items() if k in BELL_MODELS}, lay_bell, lambda k: S("bell:" + k))
    paint.painted_copy(assets / "BellPlasmaRailgun_S2.model", assets / "BellPlasmaRailgun_S2Look.model", S("bell:S2Look"), shared,
                       material_unlock(lay_bell, "s2"))

    # ---- its ammo's icon: the rocket magazine's, green
    w, h, px = read_png(vanilla / "CharacterTools" / "RocketLauncher" / "RocketLauncher_Magazine_Icon.png")
    write_png(assets / "RailgunSlug_Icon.png", w, h, [tint_ammo(p) for p in px])
    meta(assets / "RailgunSlug_Icon.png", ID["AmmoIcon"])

    # ---- the definitions: the turret's, ids swapped
    icon = files["PlasmaRailgun_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in MODELS:
        if key in V:
            mapping[V[key]] = model_ids[key]
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in COPIES}
    quiet_turret_audio(docs)   # (the game's turret idle and turning sounds took the footsteps' channels)
    # its light menu (the user): the game's colour picker and brightness slider (turretbase.light_menu)
    for l_folder, l_src, l_dst, l_key in light_copies("PlasmaRailgun"):
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    light_menu(vanilla, docs, "PlasmaRailgun", ID, model_ids, COLOUR, assets)

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name (the game adds its size: "Plasma Railgun 2.5 m"), icon, recipe, density, menu entry, power
    p = manip("PlasmaRailgun_PowerableBlockDefinition.partialdef")
    p["UIData"] = {"Name": NAME, "Icon": "{G}" + icon}
    p["Recipe"] = ID["Recipe"]
    p["Density"] = ID["Density"]
    p["BlockKind"] = ID["Kind"]
    p["DisplaySizeOverride"] = 2.5
    p["MountPointGeneratorSettings"] = {"Directions": "Down"} # (its underside only: not on its side, the user)
    p["ConsumedResource"] = {"Amount": POWER}

    # its model: whole, damaged, broken; its dummies (the turret's, placed on ours: the barrel and its effects at the
    # muzzle; the control panel's, as the large turret's); its build stages
    bm = manip("PlasmaRailgun_BlockModelDefinition.partialdef")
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
    late = [x for x in parts if mat_of(x) in LATE]

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    # as the game's turrets go up: the pieces in raw construction metal (scaffold chrome, no screen or glow yet),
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

    # breaking: losing its plinth or its turret wrecks it
    manip("PlasmaRailgun_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    # the turret's own pieces in the damaged and broken models are hidden while its turning parts are there
    cs = manip("PlasmaRailgun_ConditionalSubPartsDefinition.partialdef")
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    cs["MeshPartsToHideWhenActive"] = {"$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
                                       "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # the turning parts: the cannon's elevation axis this far up; their models; the cannon's "Barrel" dummy, where a
    # player at its controls sees from (the turret camera and the direct-control aiming read it): over the cannon, looking
    # out along it
    s1 = manip("PlasmaRailgunSubpart.partialdef")
    child = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]["Changed"][0]["Value"]
    for ob in child["ObjectBuilders"]:
        v = ob.get("Value")
        if v and "ChildTransformComponent" in v.get("$Type", ""):
            v["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, pivot, 0)
    head = [ob["Value"] for ob in child["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
            and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(head) != 1 or head[0].get("Children"):
        raise Fail("the 2.5 m Rocket Turret's tipping part isn't as it was (its hierarchy, empty, where the glow goes)")
    # the oculus in its muzzle (tools/ftlitflower.py, half the Plasma Cannon's size): a child of the cannon's, spinning in
    # its chamber while it fires; its glowing petals and pupil a still child of its own (they spin with it)
    if "oculus" not in lay:
        raise Fail("the forged railgun has no oculus (its layout says nothing of it): forge it again")
    oculus = write_orb(vanilla, assets, lay, model_ids["OculusModel"], ID, stem="PlasmaRailgunOculus", name="Oculus", place="oculus",
                       keys=("OculusModelComp", "OculusSpin", "OculusComp"), spin=OCULUS_SPIN)
    trims = static_child(vanilla, assets, "PlasmaRailgunOculusGlow", model_ids["OculusGlowModel"], (ID["TrimGlowModelComp"], ID["TrimGlowComp"]), 3,
                         painted=True)
    hierarchy = [ob["Value"] for ob in oculus["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
                 and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(hierarchy) != 1:
        raise Fail("the oculus has no hierarchy of its own (the gyroscope's sphere's) for its glow")
    hierarchy[0]["Children"] = [{"Key": S("oculus-glow:child"), "Value": trims}]
    # its glow (heat bands, coil, brackets): a still child of the cannon, its own model with the glow, drawn in the block's
    # paint
    glow = static_child(vanilla, assets, "PlasmaRailgunGlow", model_ids["S2GlowModel"], (ID["GlowModelComp"], ID["GlowComp"]), 2,
                        painted=True)
    head[0]["Children"] = [{"Key": S("oculus:child"), "Value": oculus}, {"Key": S("glow:child"), "Value": glow}]
    # the head in the block's paint (the user: the turrets' tops "grey still", chose "Paint heads like the base"):
    # the turntable and yoke (S1) and the cannon (S2) keep their models (the turret view, what's hit) but don't draw them; a
    # still child of each draws the same model, its grey panels the paintable ones
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S1Comp"), s1["_entity"]["ObjectBuilders"])
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S2Comp"), child["ObjectBuilders"])
    looks = {part: look_child(vanilla, assets, shared, f"PlasmaRailgun_{part}Look", assets / f"PlasmaRailgun_{part}.model",
                              (S(f"{part}look:Model"), S(f"{part}look:ModelComponent"), S(f"{part}look:Composite")), oid,
                              material_unlock(lay, part.lower()))
             for part, oid in (("S2", 4), ("S1", 5))}
    head[0]["Children"].append({"Key": S("s2-look:child"), "Value": looks["S2"]})
    root = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]
    root["Keys"].append(S("s1-look:child"))
    root["Changed"].append({"Kind": "Insert", "Index": len(root["Keys"]) - 1, "Value": looks["S1"]})
    manip("PlasmaRailgunS1_ModelComponentDefinition.partialdef")["Model"] = "{G}" + model_ids["S1Model"]
    s2 = manip("PlasmaRailgunS2_ModelComponentDefinition.partialdef")
    s2["Model"] = "{G}" + model_ids["S2Model"]
    up, ahead = lay["view"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(0, up, -ahead)
    # the direct-control aiming bends its shots onto what the crosshair is on (a ray from the camera, the "Barrel" dummy
    # turned by the aim plus this offset, in the block's space): the offset is where the head turns about (its
    # TurretElevationOrigin), as on the game's own 2.5 m turret; its crosshair's reach all its own, not 100 m
    manip("PlasmaRailgun_DirectControlConvergeTargetingDefinition.def").update(
        {"CameraAdditionalOffset": block_space((0, 0, pivot)), "MaxConvergenceDistance": SLUG["rangeM"] + 5})

    # its targeting: up as far as the cannon tips, down to its horizon (LOWEST_AIM), as far as the sheet's range
    at = manip("PlasmaRailgun_AutoTargetingDefinition.partialdef")
    at.update({"MinElevation": max(lay["min_elevation"], LOWEST_AIM), "MaxElevation": lay["max_elevation"], "MaxEngagementRange": SLUG["rangeM"],
               **QUICK_TARGETING})
    # its weapon: Railgun Slugs where the turret took rockets, one a load, RELOAD between them; no spread
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    wp = manip("PlasmaRailgun_ProjectileWeaponDefinition.partialdef")
    wp.update({"RoundsPerMinute": 60, "ReloadTime": RELOAD, "MaxCapacity": 1, "MaxAngleDeviation": 0,
               "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ID["AmmoItem"]}], "Removed": []}})
    manip("PlasmaRailgun_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ID["AmmoItem"]]}
    # its sounds: its shot once a slug, a capacitor charging up as it reloads (the game plays a reload's sound as it starts),
    # the rocket block's dry click, the turret's own servos
    manip("PlasmaRailgun_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False,
                                                                              "OnReloadAudio": CHARGE_SOUND})
    # its streak, played by the game (tools/laserfx.py): each shot's muzzle effect lays it along the shot; where it strikes,
    # the impact (facing back along the shot, at its own size) takes the rest of it away and bursts
    spec = laserfx.rail_effects(COLOUR, CORE, SLUG["rangeM"], claws=lay["claws"])   # (its claws round the oculus: their field)
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), spec,
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))   # (the Plasma Cannon's wisps)
    # (its lightless copy's shot: the same, without the claws' field, which the bell has none of)
    fx.update(laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key),
                                    {"RailShotBell": laserfx.rail_effects(COLOUR, CORE, SLUG["rangeM"])["RailShot"]},
                                    plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k))))
    life = max(e["life"] + e.get("life_var", 0) for e in spec["RailShot"]["emitters"].values())
    shots = 1e7 / RELOAD   # (a second: one a reload)
    laserfx.weapon_effects(manip("PlasmaRailgun_ProjectileWeaponEffectsDefinition.partialdef"), fx["RailShot"], shots, life)
    visuals = laserfx.write_visuals(vanilla, put_def, lambda key: S("round:" + key), "RailSlug", fx["RailImpact"],
                                    facing="IncidentDirection", scale=1, sound=HIT_SOUND)

    for f in sorted(assets.iterdir()):   # (the effects, and their textures, it no longer writes)
        stem = f.name.split(".")[0]
        if stem.startswith(("RailShot_", "RailImpact_", "Laser")) and not written & {stem + ".def", stem + ".partialdef", stem + ".comptex"}:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")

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
    put_def("PlasmaRailgun_CameraSystem_Override.partialdef",
            override(CAMERA_SYSTEM, type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
            S("override:camera-system"))

    # ---- its round, the slug: the game's gatling round, piercing (the sheet's damagePerPulse its integrity: each block on
    # its line takes what's left of it), the gatling's damage x1000 for what takes a table's, the sheet's range, no terrain
    # cut (a piercing hitscan cuts along all its reach), a rocket's push and scorch mark, its visuals the strikes; its ammo
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    gat_doc = read_json(rounds / "ProjectileGatling.def")
    gat = gat_doc["$Value"]
    rocket = read_json(rounds / "ProjectileRocketLauncher.def")["$Value"]
    blast = read_json(vanilla / "System" / "Explosions" / "RocketExplosion.def")["$Value"]
    if "Integrity" not in gat or "MaximumVoxelHardnessAffected" not in gat or "HitscanProjectileDefinition" not in gat_doc["$Type"]:
        raise Fail("the game's gatling round isn't as it was (Templates/BaseDefinitions/Projecticles/ProjectileGatling.def)")
    if rocket["ExplosionDefinition"] != blast["Guid"] or not blast.get("ExplosionDecal"):
        raise Fail("the game's rocket isn't as it was (ProjectileRocketLauncher.def, RocketExplosion.def)")
    gat.update({"Guid": ID["Slug"], "Range": SLUG["rangeM"],
                "DamageTypeToDamage": {t: round(d * 1000, 4) for t, d in gat["DamageTypeToDamage"].items()},
                "MaximumVoxelHardnessAffected": 0, "Integrity": float(SLUG["damagePerPulse"]), "DefaultDecal": blast["ExplosionDecal"],
                "DeformationCoefficient": 1, "AreaEffectsRadius": 0, "Visuals": visuals, "Impulse": rocket["Mass"] * rocket["Velocity"]})
    put_def("RailgunSlug_ProjectileDefinition.def", gat_doc, ID["Slug"])
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": SLUG["roundsPerItem"], "ProjectileDefinition": ID["Slug"]})
    put_def("RailgunSlug_AmmoDefinition.def", ammo_def, ID["Ammo"])
    # the item: the game's rocket under another name (its look dropped), its icon green; made at the Gearforge from the
    # rocket's inputs and uranium ore (its Ammo tab: turretbase.AMMO_RECIPES)
    item = read_json(vanilla / "Items" / "Ammo" / "Missile" / "RocketLauncherAmmo.def")
    if item["$Value"]["Guid"] != ROCKET:
        raise Fail("the game's rocket isn't where it was (Items/Ammo/Missile/RocketLauncherAmmo.def)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"],
                           "Description": "1 Shot For Plasma Railgun and Small Fixed Plasma Railgun"})   # (one line in the Gearforge)
    put_def("RailgunSlug.def", item, ID["AmmoItem"])
    ammo_recipe = read_json(vanilla / "Items" / "Ammo" / "Missile" / "RocketLauncherAmmoItemRecipeDefinition.def")
    if not any(o["Value"]["Item"] == ROCKET for o in ammo_recipe["$Value"]["Outputs"]):
        raise Fail("the game's rocket recipe isn't as it was (it makes no rocket)")
    ammo_recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    inputs = [dict(e["Value"]) for e in ammo_recipe["$Value"]["Inputs"]] + [{"Item": URANIUM_ORE, "Amount": URANIUM_PER_SLUG}]
    ammo_recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": e} for i, e in enumerate(inputs)]
    ammo_recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("RailgunSlug_ItemRecipeDefinition.def", ammo_recipe, ID["AmmoRecipe"])
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def("RailgunSlug_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def("RailgunSlug_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][ROCKET])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("RailgunSlug_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))
    if ID["AmmoRecipe"] not in write_ammo_tab(vanilla):   # (its recipe in the Gearforge's Ammo tab, with the mod's others)
        raise Fail("the Railgun Slug's recipe isn't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")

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
    block_recipe = {"$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
                    "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
                    "$Value": {"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), tech_parts("plasma", "turret"), lambda p: S("recipe:part:" + p)),
                               "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}}
    put_def("PlasmaRailgun_RecipeDefinition.def", {**block_recipe, "$Value": scale_recipe(block_recipe["$Value"], "turret")}, ID["Recipe"])
    n = lay["cells"]
    dk = (TIMES * turret_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    density = {"$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
               "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
               "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(dk, 4)}}
    put_def("PlasmaRailgun_Density.def", density, ID["Density"])

    # ---- build menu: Weapons, Turrets, its own group
    group = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
             "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
             "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": ORDER,
                        "Subcategories": [{"Key": S("group:subcategory"), "Value": TURRET_SUBCATEGORY}], "BlockKinds": []}}
    put_def("PlasmaRailgunBlockGroupDefinition.def", group, ID["Group"])
    kind = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
            "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Kind"], "Name": NAME,
                       "Description": weapon_description(SLUG["rangeM"], AMMO_NAME),
                       "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}
    put_def("PlasmaRailgunBlockKindDefinition.def", kind, ID["Kind"])

    # its lightless copy (tools/lightless.py, the user): the bell's shape (no claws), its shots from the bell's oculus
    def bell_edit(f, body):
        def walk(o):
            if isinstance(o, dict):
                if o.get("Name") == "Barrel1" and "Transform" in o:   # (where its shots leave)
                    o["Transform"]["Transform"]["Position"] = block_space((0, lay_bell["muzzle"], pivot))
                if o.get("Position") == dict(zip("XYZ", lay["oculus"])):   # (its oculus, spinning in the bell)
                    o["Position"] = dict(zip("XYZ", lay_bell["oculus"]))
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(body)
        if f == "PlasmaRailgun_ProjectileWeaponEffectsDefinition.partialdef":
            body["OnFireParticle"]["ParticleEffect"] = fx["RailShotBell"]
    lightless.write(assets, "PlasmaRailgun", NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "plasma-railgun-lightless:",
                    models_from={f"PlasmaRailgun_{k}.model": f"BellPlasmaRailgun_{k}.model"
                                 for k in ("S2", "S2Glow", "S2Look", "Oculus", "OculusGlow", "Fractured", "Deformed")},
                    edit=bell_edit, force=["PlasmaRailgun_ProjectileWeaponEffectsDefinition.partialdef"])
    print(f"{NAME} written: {assets} (block {ID['Powerable']}, weapon {ID['Weapon']}): {n} cells -> {mass_of(n, dk):.0f} kg "
          f"(the game's 2.5 m Rocket Turret's {turret_mass:.0f} x {TIMES}); aims {max(lay['min_elevation'], LOWEST_AIM)} to {lay['max_elevation']} "
          f"degrees, {SLUG['rangeM']} m; its glow sRGB {GLOW_SRGB} x{GLOW_STRENGTH}; its slug {ID['Slug']}: integrity {SLUG['damagePerPulse']:g}, "
          f"push {rocket['Mass'] * rocket['Velocity']:g}, a shot then {RELOAD / 1e7:g} s to reload; its streak {life:.2f} s, "
          f"{laserfx.slots(shots, life)} muzzle effects kept; {AMMO_NAME} {ID['AmmoItem']}")


if __name__ == "__main__":
    run_main(main)
