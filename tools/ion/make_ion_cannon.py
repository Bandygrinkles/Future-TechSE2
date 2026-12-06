#!/usr/bin/env python3
"""Writes the L.A.S.E.R Ion Cannon's Mod SDK content (sdkmod/LASER/Assets/IonCannon) next to its forged model.

An ion cannon turret that needs no scripts:
- underneath it the game's 2.5 m Rocket Turret (its definitions copied, ids swapped: targeting, the turret view, ammo
  through the conveyor port under its plinth);
- its beam: the weapon fires piercing pulses itself, full auto, a shot every PULSE_TICKS of the game's 60 Hz
  ticks: the game's hitscan, piercing (each wears its integrity off the first block on its line, and only what it breaks
  lets it on), as far, as much damage a second; a charge fires as long as its beams did (the sheet's ion_beam row). No
  terrain cuts;
- its beam drawn by the game (tools/laserfx.py): each pulse's muzzle effect holds a straight beam on along its shot, its full
  reach, and where it strikes the impact takes it away again from there on (the user: "isn't going right through
  objects and appearing on the other side"): white-hot, strands of energy rippling along it in a sky-blue haze, from inside
  the oculus; where it strikes a hot spot, rings and sparks (with the game's impact sound for what it struck);
- its turning parts glow sky blue, always; no light menu or point light (the user: "probably doesn't need to be there");
  the oculus, with the Flower of Life carved into it (tools/ftflower.py), spins while it fires;
- its beam's sound the mod's own loop (tools/audio/make_audio.py).

Usage:  blender --background --factory-startup --python tools/ion/forge_ion_cannon.py -- sdkmod/LASER/Assets/IonCannon
        python tools/ion/make_ion_cannon.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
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
from turretbase import (QUICK_TARGETING, LOWEST_AIM, AMMO_CONFIG, CAMERA_SYSTEM, DECAL_MATERIALS, FLOATING_CONFIG, GATLING_AMMO, GATLING_RECIPE,  # noqa: E402
                        GEARFORGE_OUT, MIN_BLOCK_MASS, MORE_MATERIALS, PRESS_SOUND, RELOAD_TIME, ROCKET, TURRET, TURRET_SUBCATEGORY,
                        V as TURRET_IDS, added, block_space, by_guid, collision_cells, mass_of, material_unlock, override,
                        type_of, vec, weapon_description, write_ammo_tab)
from turretbase import AMMO_TECH, tech_parts, with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from ftblock import (GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material,  # noqa: E402
                     look_child, srgb_of, static_child, undrawn, write_orb)
from ftpng import read_png, write_png  # noqa: E402
import laserfx  # noqa: E402  (its pulses and their strikes: particle effects the game plays)
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402  (its glow in its paint colour)

S = lambda name: stable_id("ion-cannon:" + name)   # noqa: E731  (its ids: L.A.S.E.R's own)
NAME, AMMO_NAME = "Ion Cannon (Future Tech)", "Ion Cannon Ammo (Future Tech)"
BEAM = projectile("ion_beam")      # its numbers (design/sheets/projectiles.json)
# its pulses: a shot every PULSE_TICKS ticks (the game fires on 60 Hz ticks, the shot on the tick after its cooldown runs out:
# its first 480 a minute were 6.7 a second, then 8.6, the user: "can we make the ion beam fire faster"; 15:
# each pulse's beam stays where it was fired, so the faster, the closer the beam keeps to the barrel; 20,
# the user: "splitting in half still when ships change angles"; every tick, 60, since that evening, the user: it "can still
# bend in the middle while flying sideways", and chose a pulse every tick: a cooldown of zero, laserfx.EVERY_TICK_RPM), each
# one's integrity so it does as much damage a second to heavy armor (which takes 20 off each hit) as at 15 a second, when it
# was 8 x 120 a 16th more; more to everything else (at 60 a second 1.6 times what 20 a second did)
PULSE_TICKS = 1
PULSE_RATE = laserfx.rpm_for(PULSE_TICKS)            # rounds a minute (the middle of those that give it)
PULSES = 60 / PULSE_TICKS                            # a second, in fact
HEAVY_OFF = 20                                       # integrity heavy armor takes off each hit
PULSE_INTEGRITY = round(HEAVY_OFF + (BEAM["damagePerPulse"] * BEAM["pulsesPerSecond"] * 17 / 16 - 15 * HEAVY_OFF) / PULSES, 1)
PULSE_PUSH = round(20 * 60 / 7 / PULSES, 1)          # each one's impulse (20 at 8.6 a second)
PULSES_PER_ITEM = 500 # a charge's pulses (600, 10 s, as its beams did, before, the user:
#   the turret and the small fixed one 500 a clip, the 5 m one 1000: its Large Ion Cannon Ammo is 2 charges, large_ammo.py)
FIRE_SECONDS = PULSES_PER_ITEM / PULSES              # how long a charge fires
assert laserfx.shot_ticks(PULSE_RATE) == PULSE_TICKS
BEAM_SOUND = "event:/LASER/IonCannonBeam"   # its beam's sound (the mod's own loop: tools/audio/make_audio.py) while it fires
# (its own, with overtones heard over thrust: the laser tools keep IonBeam, the hum alone);
#   PRESS_SOUND lets it stop as the trigger is let go (the game stops a looped fire sound on release only if the weapon has one)
TIMES = 2            # it costs and weighs this many times the game's 2.5 m Rocket Turret
POWER = 400 # what it draws, firing or not (a 2.5 m turret's:, the user's power draws by size; 3000 for a while
#                      that day)
AMMO_HUE = 0.50      # its ammo's icon: tinted cyan
COLOUR = (0.156, 0.352, 1.0)        # sky blue (sRGB 110, 160, 255; linear)
GLOW_SRGB = srgb_of(COLOUR)         # its turning parts' glow: that blue, always
BEAM_CORE = (0.75, 0.86, 1.0)       # its beam's white-hot core (linear; its glow the blue)
OCULUS_SPIN = (720, 720, 720, 240)   # its oculus's spin while it fires, degrees a second (the fixed guns'); speeding up, slowing
GLOW = "EmissiveWhite"              # its turning parts' glow slot (the forge's)
PRECISELESS = ("oculus", "oculusglow", "s2glow")   # the head's children: no precise collider (a game bug places a child of a
#                                     child's at the block's foot, under the conveyor port)

# the 2.5 m Rocket Turret's ids its copies start from (not the light's: it has none)
V = dict(TURRET_IDS)   # (its light's ids too: its light menu, turretbase.light_menu)
COPIES = [   # (vanilla folder, vanilla file, our file, its own id's key)
    (TURRET, "RocketTurret250.partialdef", "IonCannon.partialdef", "Binding"),
    (TURRET, "RocketTurret250_Server.partialdef", "IonCannon_Server.partialdef", "ServerPrefab"),
    (TURRET, "RocketTurret250_ServerComposition.partialdef", "IonCannon_ServerComposition.partialdef", "ServerComp"),
    (TURRET, "RocketTurret250_Client.partialdef", "IonCannon_Client.partialdef", "ClientPrefab"),
    (TURRET, "RocketTurret250_ClientComposition.partialdef", "IonCannon_ClientComposition.partialdef", "ClientComp"),
    (TURRET, "RocketTurret250_RocketTurretPowerableBlockDefinition.partialdef", "IonCannon_PowerableBlockDefinition.partialdef", "Powerable"),
    (TURRET, "RocketTurret250_BlockModelDefinition.partialdef", "IonCannon_BlockModelDefinition.partialdef", "BlockModel"),
    (TURRET, "RocketTurret250_BreakableBlockDefinition.partialdef", "IonCannon_BreakableBlockDefinition.partialdef", "Breakable"),
    (TURRET, "RocketTurret250_ConditionalSubPartsDefinition.partialdef", "IonCannon_ConditionalSubPartsDefinition.partialdef", "Conditional"),
    (TURRET, "Subpart/RocketTurret250Subpart.partialdef", "IonCannonSubpart.partialdef", "S1Prefab"),
    (TURRET, "Subpart/RocketTurret250Subpart_Composite.partialdef", "IonCannonSubpart_Composite.partialdef", "S1Comp"),
    (TURRET, "Subpart/RocketTurret250S1Subpart_ModelComponentDefinition.partialdef", "IonCannonS1_ModelComponentDefinition.partialdef", "S1ModelComp"),
    (TURRET, "Subpart/RocketTurret250SubpartS2_ModelComponentDefinition.partialdef", "IonCannonS2_ModelComponentDefinition.partialdef", "S2ModelComp"),
    (TURRET, "Subpart/S2_CompositeDefinition.def", "IonCannonS2_CompositeDefinition.def", "S2Comp"),
    (TURRET, "RocketTurret250_RocketTurret_AutoTargetingDefinition.partialdef", "IonCannon_AutoTargetingDefinition.partialdef", "AutoTargeting"),
    (TURRET, "RocketTurret250_RocketTurret_ProjectileWeaponDefinition.partialdef", "IonCannon_ProjectileWeaponDefinition.partialdef", "Weapon"),
    (TURRET, "RocketTurret250_Rocket_InventoryDefinition.partialdef", "IonCannon_InventoryDefinition.partialdef", "Inventory"),
    (TURRET, "RocketTurret250_DirectControlConvergeTargetingDefinition.def", "IonCannon_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
    ("Blocks/RocketTurret/600", "RocketTurret600_Client_ProjectileWeaponAudioDefinition.partialdef", "IonCannon_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    (TURRET, "RocketTurret250_Client_AutoTargetingAudioDefinition.partialdef", "IonCannon_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
    (TURRET, "Subpart/RocketTurret200Subpart_ProjectileWeaponEffectsDefinition.partialdef", "IonCannon_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
]
MODELS = {   # our models: (file stem, the forge's kind)
    "BaseModel": ("IonCannon_Base", "base"),
    "S1Model": ("IonCannon_S1", "s1"),
    "S2Model": ("IonCannon_S2", "s2"),
    "OculusModel": ("IonCannon_Oculus", "oculus"),
    "S2GlowModel": ("IonCannon_S2Glow", "s2glow"),             # (its rings' glow: a still child of the head)
    "OculusGlowModel": ("IonCannon_OculusGlow", "oculusglow"),   # (its oculus's glowing trims: a still child of the oculus)
    "FracturedModel": ("IonCannon_Fractured", "fractured"),
    "DeformedModel": ("IonCannon_Deformed", "deformed"),
}


def tint_ammo(rgba):
    """The gatling ammo box's icon in cyan: its greys a cool blue-white, anything coloured cyan."""
    r, g, b, a = rgba
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    out = (v * 0.78, v * 0.95, min(1.0, v * 1.2)) if s < 0.15 else colorsys.hsv_to_rgb(AMMO_HUE, max(s, 0.6), min(1.0, v * 1.15))
    return tuple(round(c * 255) for c in out) + (a,)


HIT_SOUND = "event:/LASER/BeamHit"   # where a pulse strikes: the mod's own soft sizzle (the game's bullet impacts, fifteen a
# second, rang over everything)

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
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / "IonCannon"
    layout_file = ROOT / "tools" / "ion" / "layout.json"
    if not (assets / "IonCannon_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge the cannon first: blender --background --factory-startup --python tools/ion/forge_ion_cannon.py -- " + str(assets))
    lay = read_json(layout_file)
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              AmmoItem=S("AmmoItem"), AmmoRecipe=S("AmmoRecipe"), Ammo=S("Ammo"), Pulse=S("Pulse"), AmmoIcon=S("AmmoIcon"),
              Glow=S("material:" + GLOW), PaintGlow=S("paint:material:" + GLOW), OculusModelComp=S("oculus:ModelComponent"), OculusSpin=S("oculus:Spin"),
              OculusComp=S("oculus:Composite"), RingGlowModelComp=S("ring-glow:ModelComponent"), RingGlowComp=S("ring-glow:Composite"),
              TrimGlowModelComp=S("oculus-glow:ModelComponent"), TrimGlowComp=S("oculus-glow:Composite"))
    meta(assets, ID["Folder"])

    written = set()

    def put_def(name, doc, guid):
        written.add(name)
        put(assets / name, to_json(doc))
        meta(assets / name, guid)

    # ---- its glow: sky blue, always, as bright as the game's own glows
    glow_material(vanilla, assets, "IonCannonGlow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), GLOW_SRGB, GLOW_STRENGTH)
    # (the laser drill wears that one; the turret a copy in its paint colour, its panels not taking paint: tools/paint.py)
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / "IonCannonGlow.def", assets, "IonCannonPaintGlow", ID["PaintGlow"], shared["glow"])

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots; its glow slot ours)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):   # (a model level the forge no
        if not m.with_suffix("").exists():                                            # longer makes: its meta alone)
            m.unlink()
            print(f"  {m.name}: its model level is gone (the forge makes fewer now): its meta removed")
    for f in sorted(assets.iterdir()):
        if f.suffix.lower() in (".fbx", ".gltf") or f.name == "IonCannon_200.png":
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
    model_ids = {}
    for key, (stem, kind) in MODELS.items():
        used = lay["materials"][kind]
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
        model_ids[key] = S(key)
        meta(f, model_ids[key], material_unlock(lay, kind))   # (over the SDK's limits: unlocked, as the game's own metas do)

    # ---- its ammo's icon: the gatling ammo box's, cyan
    w, h, px = read_png(vanilla / "Items" / "Ammo" / "GatlingAmmo" / "GatlingAmmo_Icon.png")
    write_png(assets / "IonCannonAmmo_Icon.png", w, h, [tint_ammo(p) for p in px])
    meta(assets / "IonCannonAmmo_Icon.png", ID["AmmoIcon"])

    # ---- the definitions: the turret's, ids swapped
    icon = files["IonCannon_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in MODELS:
        if key in V:   # (the oculus's is ours alone)
            mapping[V[key]] = model_ids[key]
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in COPIES}
    quiet_turret_audio(docs)   # (the game's turret idle and turning sounds took the footsteps' channels)
    # its light menu (the user): the game's colour picker and brightness slider (turretbase.light_menu)
    for l_folder, l_src, l_dst, l_key in light_copies("IonCannon"):
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    light_menu(vanilla, docs, "IonCannon", ID, model_ids, COLOUR, assets)

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name (the game adds its size: "Ion Cannon 2.5 m"), icon, recipe, density, menu entry, power
    p = manip("IonCannon_PowerableBlockDefinition.partialdef")
    p["UIData"] = {"Name": NAME, "Icon": "{G}" + icon}
    p["Recipe"] = ID["Recipe"]
    p["Density"] = ID["Density"]
    p["BlockKind"] = ID["Kind"]
    p["DisplaySizeOverride"] = 2.5
    p["MountPointGeneratorSettings"] = {"Directions": "Down"} # (its underside only: not on its side, the user)
    p["ConsumedResource"] = {"Amount": POWER}

    # its model: whole, damaged, broken; its dummies (the turret's, placed on ours: the barrel and its effects at the
    # muzzle; the control panel's, as the large turret's); its build stages
    bm = manip("IonCannon_BlockModelDefinition.partialdef")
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

    # breaking: losing its plinth, its yoke or its emitter wrecks it
    manip("IonCannon_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    # the turret's own pieces in the damaged and broken models are hidden while its turning parts are there
    cs = manip("IonCannon_ConditionalSubPartsDefinition.partialdef")
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    cs["MeshPartsToHideWhenActive"] = {"$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
                                       "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # the turning parts: the emitter's elevation axis this far up; their models; the emitter's "Barrel" dummy, where a
    # player at its controls sees from (the turret camera and the direct-control aiming read it): over the emitter,
    # looking out along it
    s1 = manip("IonCannonSubpart.partialdef")
    child = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]["Changed"][0]["Value"]
    for ob in child["ObjectBuilders"]:
        v = ob.get("Value")
        if v and "ChildTransformComponent" in v.get("$Type", ""):
            v["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, pivot, 0)
    # the oculus: a child of the emitter's (its hierarchy empty in the game's turret), spinning in its socket
    if "oculus" not in lay:
        raise Fail("the forged emitter has no oculus (its layout says nothing of it): forge the cannon again")
    oculus = write_orb(vanilla, assets, lay, model_ids["OculusModel"], ID, stem="IonCannonOculus", name="Oculus", place="oculus",
                       keys=("OculusModelComp", "OculusSpin", "OculusComp"), spin=OCULUS_SPIN)
    head = [ob["Value"] for ob in child["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
            and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(head) != 1 or head[0].get("Children"):
        raise Fail("the 2.5 m Rocket Turret's tipping part isn't as it was (its hierarchy, empty, where the oculus goes)")
    # its glow: the rings' (a still child of the head) and the oculus's glowing trims (a still child of the oculus: they
    # spin with it), their own models with the glow, drawn in the block's paint
    rings = static_child(vanilla, assets, "IonCannonRingGlow", model_ids["S2GlowModel"], (ID["RingGlowModelComp"], ID["RingGlowComp"]), 2,
                         painted=True)
    trims = static_child(vanilla, assets, "IonCannonOculusGlow", model_ids["OculusGlowModel"], (ID["TrimGlowModelComp"], ID["TrimGlowComp"]), 3,
                         painted=True)
    hierarchy = [ob["Value"] for ob in oculus["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
                 and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(hierarchy) != 1:
        raise Fail("the oculus has no hierarchy of its own (the gyroscope's sphere's) for its glow")
    hierarchy[0]["Children"] = [{"Key": S("oculus-glow:child"), "Value": trims}]
    head[0]["Children"] = [{"Key": S("oculus:child"), "Value": oculus}, {"Key": S("ring-glow:child"), "Value": rings}]
    # the head in the block's paint (the user: the turrets' tops "grey still", chose "Paint heads like the base"):
    # the turntable and yoke (S1) and the emitter (S2) keep their models (the turret view, what's hit) but don't draw them; a
    # still child of each draws the same model, its grey panels the paintable ones
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S1Comp"), s1["_entity"]["ObjectBuilders"])
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S2Comp"), child["ObjectBuilders"])
    looks = {part: look_child(vanilla, assets, shared, f"IonCannon_{part}Look", assets / f"IonCannon_{part}.model",
                              (S(f"{part}look:Model"), S(f"{part}look:ModelComponent"), S(f"{part}look:Composite")), oid,
                              material_unlock(lay, part.lower()))
             for part, oid in (("S2", 4), ("S1", 5))}
    head[0]["Children"].append({"Key": S("s2-look:child"), "Value": looks["S2"]})
    root = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]
    root["Keys"].append(S("s1-look:child"))
    root["Changed"].append({"Kind": "Insert", "Index": len(root["Keys"]) - 1, "Value": looks["S1"]})
    manip("IonCannonS1_ModelComponentDefinition.partialdef")["Model"] = "{G}" + model_ids["S1Model"]
    s2 = manip("IonCannonS2_ModelComponentDefinition.partialdef")
    s2["Model"] = "{G}" + model_ids["S2Model"]
    up, ahead = lay["view"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(0, up, -ahead)
    # the direct-control aiming bends its shots onto what the crosshair is on (the game's DirectControlConvergeTargeting:
    # a ray from the camera, the "Barrel" dummy turned by the aim plus this offset, in the block's space): the offset is
    # where the head turns about (its TurretElevationOrigin), as on the game's own 2.5 m turret
    manip("IonCannon_DirectControlConvergeTargetingDefinition.def").update(   # (its crosshair's: all its reach, not 100 m)
        {"CameraAdditionalOffset": block_space((0, 0, pivot)), "MaxConvergenceDistance": BEAM["rangeM"] + 5})

    # its targeting: up as far as its emitter tips, down to its horizon (LOWEST_AIM), as far as the sheet's range
    at = manip("IonCannon_AutoTargetingDefinition.partialdef")
    at.update({"MinElevation": max(lay["min_elevation"], LOWEST_AIM), "MaxElevation": lay["max_elevation"], "MaxEngagementRange": BEAM["rangeM"],
               **QUICK_TARGETING})
    # its weapon: Ion Cannon Ammo where the turret took rockets; its pulses in full auto (it fires while its trigger is
    # held); a charge a load
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    wp = manip("IonCannon_ProjectileWeaponDefinition.partialdef")
    wp.update({"RoundsPerMinute": PULSE_RATE, "ReloadTime": RELOAD_TIME, "MaxCapacity": 1, "MaxAngleDeviation": 0,
               "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ID["AmmoItem"]}], "Removed": []}})
    manip("IonCannon_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ID["AmmoItem"]]}
    # its sounds: its beam's hum while it fires, the rocket block's loading and dry click, the turret's own servos
    manip("IonCannon_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": BEAM_SOUND, "FireAudioIsLooped": True,
                                                                          "OnShootingAudio": PRESS_SOUND})
    # its beam, played by the game (tools/laserfx.py): each shot's muzzle effect holds it on for nearly two pulses' time; where
    # it strikes, the impact (facing back along the shot, at its own size) takes the rest of it away
    interval = PULSE_TICKS / 60
    spec = laserfx.ion_effects(COLOUR, BEAM_CORE, BEAM["rangeM"], interval)
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), spec)
    life = max(e["life"] + e.get("life_var", 0) for e in spec["IonPulse"]["emitters"].values())
    laserfx.weapon_effects(manip("IonCannon_ProjectileWeaponEffectsDefinition.partialdef"), fx["IonPulse"], PULSES, life)
    visuals = laserfx.write_visuals(vanilla, put_def, lambda key: S("round:" + key), "IonPulse", fx["IonImpact"],
                                    facing="IncidentDirection", scale=1, sound=HIT_SOUND)

    for f in sorted(assets.iterdir()):   # (the effects, and their textures, it no longer writes)
        stem = f.name.split(".")[0]
        if stem.startswith(("IonPulse_", "IonImpact_", "Laser")) and not written & {stem + ".def", stem + ".partialdef", stem + ".comptex"}:
            if not stem.endswith("_ProjectileDefinition"):   # (its round: written further on)
                f.unlink()
                print(f"  removed {f.name} (no longer written)")

    # its oculus spins only while it fires, under the turret's own fixed-weapon animator (the user: "it should
    # only spin while the gun is firing, so the other ones don't look out of place"; till then it spun whenever the
    # turret was on: spin_while_working), at the fixed guns' 720 degrees a second

    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- the turret view: the game's camera table gives the cannon's emitter the 2.5 m turret's camera
    cams = read_json(vanilla / "System" / "Controller" / "CameraSystem.def")
    if cams["$Value"]["Guid"] != CAMERA_SYSTEM:
        raise Fail("the game's camera system isn't where it was (System/Controller/CameraSystem.def)")
    prefabs = cams["$Value"]["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the 2.5 m Rocket Turret's turning part any more")
    put_def("IonCannon_CameraSystem_Override.partialdef",
            override(CAMERA_SYSTEM, type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
            S("override:camera-system"))

    # ---- its round, the pulse: the game's gatling round, piercing
    # (PULSE_INTEGRITY its integrity), the gatling's damage x1000 (each block it reaches takes its integrity's worth), the
    # sheet's range, no terrain cut, its visuals the strikes; its ammo
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    gat_doc = read_json(rounds / "ProjectileGatling.def")
    gat = gat_doc["$Value"]
    if "Integrity" not in gat or "MaximumVoxelHardnessAffected" not in gat or "HitscanProjectileDefinition" not in gat_doc["$Type"]:
        raise Fail("the game's gatling round isn't as it was (Templates/BaseDefinitions/Projecticles/ProjectileGatling.def)")
    gat.update({"Guid": ID["Pulse"], "Range": BEAM["rangeM"],
                "DamageTypeToDamage": {t: round(d * 1000, 4) for t, d in gat["DamageTypeToDamage"].items()},
                "MaximumVoxelHardnessAffected": 0, "Integrity": PULSE_INTEGRITY,
                "DeformationCoefficient": 1, "AreaEffectsRadius": 0, "Visuals": visuals, "Impulse": PULSE_PUSH})
    put_def("IonPulse_ProjectileDefinition.def", gat_doc, ID["Pulse"])
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": PULSES_PER_ITEM, "ProjectileDefinition": ID["Pulse"]})
    put_def("IonCannonAmmo_AmmoDefinition.def", ammo_def, ID["Ammo"])
    box = vanilla / "Items" / "Ammo" / "GatlingAmmoItem"
    item = read_json(box / "ItemGatlingAmmo.def")
    if item["$Value"]["Guid"] != GATLING_AMMO:
        raise Fail("the game's gatling ammo box isn't where it was (Items/Ammo/GatlingAmmoItem)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"],
                           "Description": f"{PULSES_PER_ITEM} Shots For Ion Cannon and Small Fixed Ion Cannon"})   # (one line in the Gearforge)
    put_def("IonCannonAmmo.def", item, ID["AmmoItem"])
    recipe = read_json(box / "GatlingAmmoItemRecipeDefinition.def")
    if recipe["$Value"]["Guid"] != GATLING_RECIPE:
        raise Fail("the game's gatling ammo recipe isn't where it was")
    recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": dict(e["Value"])} for i, e in enumerate(recipe["$Value"]["Inputs"])]
    recipe["$Value"]["Inputs"] = with_parts(recipe["$Value"]["Inputs"], AMMO_TECH["ion"], lambda p: S("ammo:part:" + p))
    recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("IonCannonAmmo_ItemRecipeDefinition.def", recipe, ID["AmmoRecipe"])
    # the game's tables: which ammo the item is, what it looks like dropped (the gatling ammo box), that the Gearforge
    # may hold it and makes it (its Ammo tab, after the gatling ammo)
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def("IonCannonAmmo_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def("IonCannonAmmo_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][GATLING_AMMO])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("IonCannonAmmo_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))
    if ID["AmmoRecipe"] not in write_ammo_tab(vanilla):   # (its recipe in the Gearforge's Ammo tab, with the Plasma Cell's)
        raise Fail("the Ion Cannon Ammo's recipe isn't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")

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
                    "$Value": {"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), tech_parts("ion", "turret"), lambda p: S("recipe:part:" + p)),
                               "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}}
    put_def("IonCannon_RecipeDefinition.def", {**block_recipe, "$Value": scale_recipe(block_recipe["$Value"], "turret")}, ID["Recipe"])
    n = lay["cells"]
    dk = (TIMES * turret_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    density = {"$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
               "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
               "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(dk, 4)}}
    put_def("IonCannon_Density.def", density, ID["Density"])

    # ---- build menu: Weapons, Turrets, its own group
    group = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
             "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
             "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": 5,
                        "Subcategories": [{"Key": S("group:subcategory"), "Value": TURRET_SUBCATEGORY}], "BlockKinds": []}}
    put_def("IonCannonBlockGroupDefinition.def", group, ID["Group"])
    kind = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
            "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Kind"], "Name": NAME,
                       "Description": weapon_description(BEAM["rangeM"], AMMO_NAME),
                       "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}
    put_def("IonCannonBlockKindDefinition.def", kind, ID["Kind"])

    lightless.write(assets, "IonCannon", NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "ion-cannon-lightless:") # (the user)
    print(f"{NAME} written: {assets} (block {ID['Powerable']}, weapon {ID['Weapon']}): {n} cells -> {mass_of(n, dk):.0f} kg "
          f"(the game's 2.5 m Rocket Turret's {turret_mass:.0f} x {TIMES}); aims {max(lay['min_elevation'], LOWEST_AIM)} to {lay['max_elevation']} degrees, "
          f"{BEAM['rangeM']} m; its glow sRGB {GLOW_SRGB} x{GLOW_STRENGTH}; its pulse {ID['Pulse']}: {PULSE_RATE:g} a minute "
          f"(a shot every {laserfx.shot_ticks(PULSE_RATE)} ticks, {PULSES:.2f} a second), integrity {PULSE_INTEGRITY:g}, "
          f"{BEAM['rangeM']} m; its beam held {spec['IonPulse']['emitters']['Line']['life']:.3f} s a pulse, {laserfx.slots(PULSES, life)} muzzle effects kept; "
          f"{AMMO_NAME} {ID['AmmoItem']}: {PULSES_PER_ITEM} pulses ({FIRE_SECONDS:g} s) an item")


if __name__ == "__main__":
    run_main(main)
