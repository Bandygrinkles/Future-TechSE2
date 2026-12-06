#!/usr/bin/env python3
"""Writes the L.A.S.E.R Heavy Photon Autocannon's Mod SDK content (sdkmod/LASER/Assets/HeavyAutocannon) next to its forged model.

A turret 3.5 m wide after the LAV 6's (the user: "examine the turret of the LAV model and do a smaller 3.5m
autocannon turret using the LAV turret"; chose the Photon Autocannon's blue orbs, bigger and harder-hitting, and the first 2
seconds of an M1A2 Abrams firing for its shot), no scripts:
- underneath it the game's 2.5 m Rocket Turret, as the mod's other turrets (its definitions copied, ids swapped: targeting, the
  turret view, ammo through the conveyor port, here the game's large one under its plinth), the 3.5 m size;
- an orb every TICKS ticks from its one barrel: the Photon Autocannon's (tools/plasma/plasma_orb.py: the game's rocket at SPEED,
  taking the ship's speed with it; its look laserfx.autocannon_orb_effects, ORB and TRAIL big, its flash FLASH), each doing
  SCALE of a Tesla Coil strike (a rocket's hit and blast), bursting as the Tesla Coil's strike and the Plasma Cannon's
  explosion in blue, drawn BLAST m big (the user: "a larger explosion radius, like the 2.5m plasma cannon");
- its oculus spins in the bell at the barrel's tip while it fires (a child of the gun, the Plasma Cannon's oculus);
- its glow (the crease, the cradle's lines, the barrel's rings and coils, the oculus) and its head in the block's paint colour.
Its ammo, Heavy Photon Cells: the game's gatling ammo box (twice its inputs; its icon's trim AMMO_HUE), ORBS orbs each, RELOAD
to load; in the Gearforge's Future Tech Ammo tab after the Photon Autocannon Cell (turretbase.AMMO_RECIPES).

Usage:  blender --background --factory-startup --python tools/heavyautocannon/forge_heavy_autocannon.py -- sdkmod/LASER/Assets/HeavyAutocannon
        (its orb:) ORB_FORGE below
        python tools/heavyautocannon/make_heavy_autocannon.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import colorsys
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plasma"))
from fttools import Fail, find_sdk, meta, put, read_json, read_text, ROOT, run_main, stable_id, straight, swap, to_json  # noqa: E402
from ftlight import light_copies  # noqa: E402  (its light menu's definitions)
from turretbase import light_menu, quiet_turret_audio  # noqa: E402  (no idle hum or turning sound: footsteps heard)
from turretbase import scale_recipe # noqa: E402 (the weapons' costs scaled by size)
from turretbase import (QUICK_TARGETING, LOWEST_AIM, AMMO_CONFIG, CAMERA_SYSTEM, FLOATING_CONFIG, GATLING_AMMO,  # noqa: E402
                        GATLING_RECIPE, GEARFORGE_OUT, MIN_BLOCK_MASS, MORE_MATERIALS, PRESS_SOUND, ROCKET, TURRET,
                        TURRET_SUBCATEGORY, V as TURRET_IDS, added, block_space, by_guid, collision_cells, mass_of, material_unlock,
                        override, type_of, vec, weapon_description, write_ammo_tab)
from turretbase import with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from turretbase import emplacement_fragility  # noqa: E402  (its durability: 2 direct rocket hits)
from ftblock import (GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material, hierarchy_of,  # noqa: E402
                     look_child, srgb_of, static_child, undrawn, write_orb)
from ftpng import read_png, write_png  # noqa: E402
import ftglow  # noqa: E402  (its glow's picture)
import laserfx  # noqa: E402  (its orbs and strikes: particle effects the game plays)
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402  (its glow and head in its paint colour)
import plasma_orb  # noqa: E402  (its round: the game's rocket, copied)

S = lambda name: stable_id("heavy-autocannon:" + name)   # noqa: E731  (its ids: L.A.S.E.R's own)
NAME, AMMO_NAME = "Heavy Photon Autocannon (Future Tech)", "Heavy Photon Cell (Future Tech)"
STEM = "HeavyAutocannon"
RANGE = 900 # m: its orbs' reach and its targets' (800 before, the user: "900m range"; the Photon
#                                     Autocannon's 700; the railguns' and artillery's 1000)
SPEED = 150.0                       # m/s: its orbs' (the Photon Autocannon's: slow enough to see in flight)
TICKS = 30                          # a shot every so many ticks: 2 a second (the Photon Autocannon's 4)
SCALE = 0.75                        # a shot's damage and push: this much of a Tesla Coil strike's (a rocket's hit and blast; 0.6 till
#, the user: "a bit more damage"; the Photon Autocannon's 0.2: 3.75 times a shot)
BLAST_BLOCK = 500.0 # its blast's damage to a block at its middle (the user's damage table; SCALE x the rocket blast's 700 = 525 before)
BLAST = 4.5                         # m: its blast's radius (the Photon Autocannon's 3)
CRATER = 1.2                        # m: the soft terrain it digs out
ORBS = 10 # orbs a cell (20 before, the user: "10 rounds for the heavy auto cannon")
ORB, TRAIL = 0.2, 6.0 # m: its orbs' core's radius and their trail's length (0.15 and 5 before, the user:
#                                     "larger projectiles"; the Photon Autocannon's 0.08 and 3)
FLASH, MUZZLE_LIGHT = 0.08, (6.0, 60.0)   # its muzzle flash's size (m), its light's range and intensity (the Photon Autocannon's
#                                     0.036, 4 and 40)
FIREBALL = 0.4                      # each shot's fireball: the Plasma Artillery's (laserfx.cannon_blast) this many times as big,
#                                     in its blue (about 2.6 m across; the artillery's 6.5)
PARTS = [("GravityCore", 2), ("AdvancedCompressor", 3), ("IonAccelerator", 3)]   # on top of its cost (turretbase.PART): the
#   Photon Autocannon's most advanced parts, more
AMMO_PARTS = [("GravityCore", 2)]   # on top of its cell's (the Photon Autocannon Cell's one, twice: its cell is twice the box)
ORB_STEM, ORB_SLOT = f"{STEM}_Orb", "PhotonOrbGlow"   # its orb's forged model (a glowing nucleus, its collision ball) and glow slot
ORB_FORGE = ("blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/HeavyAutocannon "
             f"--stem {ORB_STEM} --glow {ORB_SLOT} --nucleus 0.08 --ball 0.16")   # (0.4 and 0.8 x ORB)
RELOAD = 40_000_000                 # ticks (100 ns): 4 s to load a cell
TIMES = 4.5 # it costs and weighs this many times the game's 2.5 m Rocket Turret (4.5,
#                                     the user: the 3.5 m emplacements "25% cheaper than the 5m ones"; 4 before)
POWER = 600 # what it draws (a 3.5 m turret's:, the user's power draws by size)
ORDER = 9                           # its place among the turrets' groups
COLOUR = (0.156, 0.352, 1.0)        # its orbs' blue (linear: the Photon Autocannon's, the Laser Gatling's photons')
CORE = (0.75, 0.86, 1.0)            # their white-hot middle
GLOW = "PlasmaGlow"                 # its glow's slot (the forge's), the photon blue in the block's paint
AMMO_HUE = 0.80                     # its cell's icon: the gatling ammo box's orange trim violet (the Photon Autocannon Cell's 0.72)
TARGETING = dict(QUICK_TARGETING, AzimuthSpeed=150, ElevationSpeed=120)   # (a heavier turret: a little slower to turn)
FIRE_SOUND = "event:/LASER/HeavyAutocannonFire"   # its shot: an M1A2 Abrams' (tools/audio/cut_abrams.py)
HIT_SOUND = "event:/LASER/BeamHit"           # where it strikes (the mod's beam hit)
RELOAD_SOUND = "event:/SFX/Weapons/Gatling/GatlingReload"   # its reload: the gatling turret's
PRECISELESS = ("s1glow", "s2glow", "oculus", "oculusglow")   # (children: no precise collider)
PAINTED_CHILDREN = ("s1glow", "s2glow", "oculusglow")        # (drawn in the block's paint: their own tiny collider)
OCULUS_SPIN = (720, 720, 720, 240)  # its oculus's spin while it fires, degrees a second (the other guns'); speeding up, slowing
BLOCK = "235c92de-c788-46f2-aab0-972b2e305115"   # the game's Block damage type (what a block takes of a round with no integrity)
GATLING_ICON = "Items/Ammo/GatlingAmmo/GatlingAmmo_Icon.png"

V = dict(TURRET_IDS)   # (its light's ids too: its light menu, turretbase.light_menu)
COPIES = [(TURRET, src, dst, key) for src, dst, key in [
    ("RocketTurret250.partialdef", f"{STEM}.partialdef", "Binding"),
    ("RocketTurret250_Server.partialdef", f"{STEM}_Server.partialdef", "ServerPrefab"),
    ("RocketTurret250_ServerComposition.partialdef", f"{STEM}_ServerComposition.partialdef", "ServerComp"),
    ("RocketTurret250_Client.partialdef", f"{STEM}_Client.partialdef", "ClientPrefab"),
    ("RocketTurret250_ClientComposition.partialdef", f"{STEM}_ClientComposition.partialdef", "ClientComp"),
    ("RocketTurret250_RocketTurretPowerableBlockDefinition.partialdef", f"{STEM}_PowerableBlockDefinition.partialdef", "Powerable"),
    ("RocketTurret250_BlockModelDefinition.partialdef", f"{STEM}_BlockModelDefinition.partialdef", "BlockModel"),
    ("RocketTurret250_BreakableBlockDefinition.partialdef", f"{STEM}_BreakableBlockDefinition.partialdef", "Breakable"),
    ("RocketTurret250_ConditionalSubPartsDefinition.partialdef", f"{STEM}_ConditionalSubPartsDefinition.partialdef", "Conditional"),
    ("Subpart/RocketTurret250Subpart.partialdef", f"{STEM}Subpart.partialdef", "S1Prefab"),
    ("Subpart/RocketTurret250Subpart_Composite.partialdef", f"{STEM}Subpart_Composite.partialdef", "S1Comp"),
    ("Subpart/RocketTurret250S1Subpart_ModelComponentDefinition.partialdef", f"{STEM}S1_ModelComponentDefinition.partialdef", "S1ModelComp"),
    ("Subpart/RocketTurret250SubpartS2_ModelComponentDefinition.partialdef", f"{STEM}S2_ModelComponentDefinition.partialdef", "S2ModelComp"),
    ("Subpart/S2_CompositeDefinition.def", f"{STEM}S2_CompositeDefinition.def", "S2Comp"),
    ("RocketTurret250_RocketTurret_AutoTargetingDefinition.partialdef", f"{STEM}_AutoTargetingDefinition.partialdef", "AutoTargeting"),
    ("RocketTurret250_RocketTurret_ProjectileWeaponDefinition.partialdef", f"{STEM}_ProjectileWeaponDefinition.partialdef", "Weapon"),
    ("RocketTurret250_Rocket_InventoryDefinition.partialdef", f"{STEM}_InventoryDefinition.partialdef", "Inventory"),
    ("RocketTurret250_DirectControlConvergeTargetingDefinition.def", f"{STEM}_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
    ("RocketTurret250_Client_AutoTargetingAudioDefinition.partialdef", f"{STEM}_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
    ("Subpart/RocketTurret200Subpart_ProjectileWeaponEffectsDefinition.partialdef", f"{STEM}_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
]] + [
    ("Blocks/RocketTurret/600", "RocketTurret600_Client_ProjectileWeaponAudioDefinition.partialdef", f"{STEM}_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
]
MODELS = {   # our models: (file stem, the forge's kind)
    "BaseModel": (f"{STEM}_Base", "base"),
    "S1Model": (f"{STEM}_S1", "s1"),
    "S2Model": (f"{STEM}_S2", "s2"),
    "S2GlowModel": (f"{STEM}_S2Glow", "s2glow"),
    "OculusModel": (f"{STEM}_Oculus", "oculus"),
    "OculusGlowModel": (f"{STEM}_OculusGlow", "oculusglow"),
    "FracturedModel": (f"{STEM}_Fractured", "fractured"),
    "DeformedModel": (f"{STEM}_Deformed", "deformed"),
}


def tint_ammo(rgba):
    """The gatling ammo box's icon, its orange trim violet."""
    r, g, b, a = rgba
    hue, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if s > 0.3 and (hue < 0.15 or hue > 0.95):
        hue = AMMO_HUE
    return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(hue, s, v)) + (a,)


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
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / STEM
    layout_file = ROOT / "tools" / "heavyautocannon" / "layout.json"
    if not (assets / f"{STEM}_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/heavyautocannon/forge_heavy_autocannon.py -- " + str(assets))
    if not all((assets / f).exists() for f in (ORB_STEM + ".fbx", ORB_STEM + "_LOD1.fbx", ORB_STEM + "_collision.gltf")):
        raise Fail("forge its orb first: " + ORB_FORGE)
    lay = read_json(layout_file)
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              AmmoItem=S("AmmoItem"), AmmoRecipe=S("AmmoRecipe"), Ammo=S("Ammo"), Round=S("Round"), AmmoIcon=S("AmmoIcon"),
              Glow=S("material:" + GLOW), PaintGlow=S("paint:material:" + GLOW), OrbModel=S("OrbModel"))
    for kind in ("S1Glow", "S2Glow", "OculusGlow"):
        ID.update({f"{kind}ModelComp": S(f"{kind}:ModelComponent"), f"{kind}Comp": S(f"{kind}:Composite")})
    ID.update(OculusModelComp=S("oculus:ModelComponent"), OculusSpin=S("oculus:Spin"), OculusComp=S("oculus:Composite"))
    meta(assets, ID["Folder"])
    written = set()

    def put_def(name, doc, guid):
        written.add(name)
        put(assets / name, to_json(doc))
        meta(assets / name, guid)

    # ---- its glow: photon blue as made (its orbs'), drawn in the block's paint (tools/paint.py); the Plasma Cannon's picture
    glow_material(vanilla, assets, f"{STEM}Glow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(COLOUR), GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / f"{STEM}Glow.def", assets, f"{STEM}PaintGlow", ID["PaintGlow"], shared["glow"])

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots; its glow slot ours)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):   # (a model level the forge no longer makes)
        if not m.with_suffix("").exists():
            m.unlink()
    for f in sorted(assets.iterdir()):
        if f.name.startswith(STEM + "_") and f.suffix.lower() in (".fbx", ".gltf", ".png") and not f.name.endswith("_Icon.png"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    ids = {GLOW: ID["PaintGlow"]}
    for src in MATERIAL_SOURCES:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in MODELS.items():
        used = lay["materials"][kind]
        if any(not m for m in used.values()):
            raise Fail(f"the forged {kind} model has an empty level (the game's renderer asserts on one): forge it again")
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            ref = ids.get(n) or ids.get(base)
            if not ref:
                raise Fail(f"no game material for slot {n}")
            # (the block's own panels take paint, and the head's still copies in its broken models: the head is drawn in it)
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared, moving=kind in ("fractured", "deformed"))})
        collision = files.get(stem + "_collision.gltf") or (shared["collider"] if kind in PAINTED_CHILDREN else None)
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
    # its orb: its nucleus in the photon blue (never the paint's: it flies off the block), its collision ball
    orb = {
        "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
        "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
        "$Value": {
            "MaterialAssignments": [{"MaterialName": ORB_SLOT, "MaterialReference": ID["Glow"]}],
            "MaterialStateOverrides": [],
            "GeometryAssets": [{"AssetReference": "{G}" + files[ORB_STEM + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"], "UsedMaterials": [ORB_SLOT],
                                "Transformations": {"Translation": zero, "Rotation": zero, "Scale": 1}} for lod in range(2)],
            "SnapToGrid": False,
            "SuggestedModelSize": None,
            "CollisionShapesAsset": {"AssetReference": "{G}" + files[ORB_STEM + "_collision.gltf"], "GroupsByFracture": [], "GeneratePreciseCollider": False},
        },
    }
    f = assets / (ORB_STEM + ".model")
    if not f.exists() or read_json(f) != orb:
        put(f, to_json(orb))
    meta(f, ID["OrbModel"])

    # ---- its ammo's icon: the gatling ammo box's, its trim violet
    w, h, px = read_png(vanilla / GATLING_ICON)
    write_png(assets / "HeavyPhotonCell_Icon.png", w, h, [tint_ammo(p) for p in px])
    meta(assets / "HeavyPhotonCell_Icon.png", ID["AmmoIcon"])
    written.update(("HeavyPhotonCell_Icon.png", "HeavyPhotonCell_Icon.png.meta"))

    # ---- the definitions: the turret's, ids swapped
    icon = files[f"{STEM}_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in MODELS:
        if key in V:
            mapping[V[key]] = model_ids[key]
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in COPIES}
    quiet_turret_audio(docs)   # (the game's turret idle and turning sounds took the footsteps' channels)
    # its light menu (the user): the game's colour picker and brightness slider (turretbase.light_menu)
    for l_folder, l_src, l_dst, l_key in light_copies(STEM):
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    light_menu(vanilla, docs, STEM, ID, model_ids, COLOUR, assets)

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name (the game adds its size), icon, recipe, density, menu entry, power; mounted on its underside only
    p = manip(f"{STEM}_PowerableBlockDefinition.partialdef")
    p.update({"UIData": {"Name": NAME, "Icon": "{G}" + icon}, "Recipe": ID["Recipe"], "Density": ID["Density"], "BlockKind": ID["Kind"],
              "DisplaySizeOverride": 3.5, "ConsumedResource": {"Amount": POWER},
              "MountPointGeneratorSettings": {"Directions": "Down"}})

    # its model and dummies: its orbs and their flash at the barrel's tip, its gun's elevation axis ahead of its turning axis,
    # the game's large conveyor port's dummy (the 7.5 m Rocket Turret's), its terminal's; its build stages
    bm = manip(f"{STEM}_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    turret_dummies = {c["Value"]["Name"]: c["Value"] for c in read_json(rt / "RocketTurret250_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    big_model = read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    big = {c["Value"]["Name"]: c["Value"] for c in big_model["Dummies"]["Changed"]}
    pivot, ahead, tx, ty, tz = lay["pivot"], lay["trunnion"], *lay["terminal"]
    tip = ahead + lay["muzzle"]   # (the orbs leave the barrel's tip, just ahead of the oculus's pupil)
    tw, th = lay["terminal_size"]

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
        moved(turret_dummies["Barrel1"], (0, tip, pivot), scale=(0.1, 0.1, 0.5)),
        moved(big["Conveyor"], tuple(lay["conveyor"]), fracture=lay["port_piece"], section="ConveyorBottom01"),
        moved(turret_dummies["ConstructionStageParticles"], (0, 0, 0.7)),
        moved(turret_dummies["TurretAzimuthOrigin"], (0, 0, lay["azimuth"])),
        moved(turret_dummies["TurretElevationOrigin"], (0, ahead, pivot)),
        straight(moved(big["TerminalFront"], (tx, ty, tz), fracture=lay["terminal_piece"], section="TerminalFront", scale=(tw, th, 0.05))),
    ]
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
    # as the game's turrets go up: the pieces in raw construction metal (no screen or glow yet), finished more at each stage, then
    # the whole model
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
    # breaking: losing its plinth, its housing or its gun wrecks it; the head's own pieces in the damaged and broken models are
    # hidden while its turning parts are there
    manip(f"{STEM}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    cs = manip(f"{STEM}_ConditionalSubPartsDefinition.partialdef")
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    cs["MeshPartsToHideWhenActive"] = {"$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
                                       "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # ---- the turning parts: the housing (S1), its glow a still child; the gun (S2) on its elevation axis, ahead of the turning
    # axis; the gun's children: its glow (still) and the oculus (spinning while it fires) with its glow
    s1 = manip(f"{STEM}Subpart.partialdef")
    root = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]
    gun = root["Changed"][0]["Value"]
    for ob in gun["ObjectBuilders"]:
        v = ob.get("Value")
        if v and "ChildTransformComponent" in v.get("$Type", ""):
            v["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, pivot, -ahead)
    head = hierarchy_of(gun)
    if head.get("Children"):
        raise Fail("the 2.5 m Rocket Turret's tipping part isn't as it was (its hierarchy, empty, where our parts go)")

    def glow_child(kind, oid):
        return static_child(vanilla, assets, f"{STEM}{kind}", model_ids[f"{kind}Model"], (ID[f"{kind}ModelComp"], ID[f"{kind}Comp"]),
                            oid, painted=True)
    oculus = write_orb(vanilla, assets, lay, model_ids["OculusModel"], ID, stem=f"{STEM}Oculus", name="Oculus", place="oculus",
                       keys=("OculusModelComp", "OculusSpin", "OculusComp"), spin=OCULUS_SPIN)   # ($ObjectId 1)
    hierarchy_of(oculus)["Children"] = [{"Key": S("oculus-glow:child"), "Value": glow_child("OculusGlow", 3)}]
    head["Children"] = [{"Key": S("oculus:child"), "Value": oculus}, {"Key": S("s2-glow:child"), "Value": glow_child("S2Glow", 2)}]
    # (the housing's glow child gone with its crease's glow: the user, "remove the light strips around the head and base")
    for kind in ("Oculus", "OculusGlow", "S2Glow"):
        written.update(f"{STEM}{kind}_{k}.def{m}" for k in ("ModelComponentDefinition", "Composite", "SpinDefinition") for m in ("", ".meta"))
    # the head in the block's paint: the housing (S1) and the gun (S2) keep their models (the turret view, what's hit) but don't
    # draw them; a still child of each draws the same model, its grey panels the paintable ones
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S1Comp"), s1["_entity"]["ObjectBuilders"])
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S2Comp"), gun["ObjectBuilders"])
    looks = {part: look_child(vanilla, assets, shared, f"{STEM}_{part}Look", assets / f"{STEM}_{part}.model",
                              (S(f"{part}look:Model"), S(f"{part}look:ModelComponent"), S(f"{part}look:Composite")), oid,
                              material_unlock(lay, part.lower()))
             for part, oid in (("S2", 5), ("S1", 6))}
    head["Children"].append({"Key": S("s2-look:child"), "Value": looks["S2"]})
    root["Keys"].append(S("s1-look:child"))
    root["Changed"].append({"Kind": "Insert", "Index": len(root["Keys"]) - 1, "Value": looks["S1"]})
    manip(f"{STEM}S1_ModelComponentDefinition.partialdef")["Model"] = "{G}" + model_ids["S1Model"]
    s2 = manip(f"{STEM}S2_ModelComponentDefinition.partialdef")
    s2["Model"] = "{G}" + model_ids["S2Model"]
    up, view_ahead = lay["view"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(0, up, -view_ahead)
    # the direct-control aiming bends its shots onto what the crosshair is on (a ray from the camera, the "Barrel" dummy turned
    # by the aim plus this offset, in the block's space): the offset where the gun tips about; its crosshair's reach its own
    manip(f"{STEM}_DirectControlConvergeTargetingDefinition.def").update(
        {"CameraAdditionalOffset": block_space((0, ahead, pivot)), "MaxConvergenceDistance": RANGE + 5})

    # its targeting: up as far as its gun tips, down to its horizon (LOWEST_AIM), as far as its orbs reach; a little slower to turn
    manip(f"{STEM}_AutoTargetingDefinition.partialdef").update(
        {"MinElevation": max(lay["min_elevation"], LOWEST_AIM), "MaxElevation": lay["max_elevation"], **TARGETING, "MaxEngagementRange": RANGE})
    # its weapon: its cells where the turret took rockets, an orb every TICKS ticks, a cell a load, RELOAD between; the Plasma
    # Cannon's spread of 0.2 degrees (its turret re-checks its line of sight down the line its orbs fly)
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    rate = laserfx.rpm_for(TICKS)
    if laserfx.shot_ticks(rate) != TICKS:
        raise Fail(f"{rate} rounds a minute isn't a shot every {TICKS} ticks")
    manip(f"{STEM}_ProjectileWeaponDefinition.partialdef").update({
        "RoundsPerMinute": rate, "ReloadTime": RELOAD, "MaxCapacity": 1,
        "MaxAngleDeviation": 0.00175, "MaxAngleDeviationTime": 1_000_000, "DeviationResetTime": 6_000_000_000,
        "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ID["AmmoItem"]}], "Removed": []}})
    manip(f"{STEM}_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ID["AmmoItem"]]}
    # its sounds: its shot each orb (played whole), the silent "shooting" sound (PRESS_SOUND), the gatling turret's reload
    manip(f"{STEM}_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False,
                                                                        "OnShootingAudio": PRESS_SOUND, "OnReloadAudio": RELOAD_SOUND})
    # its shots, played by the game (tools/laserfx.py): each shot's muzzle effect at the bell (one of a few at random: its arcs),
    # what each orb carries as it flies, its burst where it strikes; the Photon Autocannon's, bigger
    spec = laserfx.autocannon_orb_effects(COLOUR, CORE, lay["bore"], lay["mouth"], BLAST, orb=ORB, trail=TRAIL, flash=FLASH,
                                          muzzle_light=MUZZLE_LIGHT, plasma_blast=True)
    muzzles = ["PhotonOrbMuzzle" + v for v in laserfx.AC_VARIANTS]
    # each shot's fireball too (the user: "add the artillery explosion effect for the muzzle when it shoots to the
    # 3.5m auto cannon as well, but smaller and in blue plasma"): the Plasma Artillery's (laserfx.cannon_blast), FIREBALL as big
    for b in muzzles:
        spec[b]["emitters"].update(laserfx.near_camera(laserfx.cannon_blast(COLOUR, CORE, FIREBALL), laserfx.AC_NEAR_MUZZLE))
        spec[b]["once"] = round(max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in spec[b]["emitters"].values()) + 0.05, 3)
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), spec,
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))   # (the Plasma Cannon's plasma pictures)
    one = laserfx.write_set(vanilla, put_def, lambda key: S("fx:" + key), "PhotonOrbMuzzles", [fx[b] for b in muzzles])
    life = max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for b in muzzles for e in spec[b]["emitters"].values())
    shots = 60 / TICKS
    laserfx.weapon_effects(manip(f"{STEM}_ProjectileWeaponEffectsDefinition.partialdef"), one, shots, life)

    # its durability (turretbase.emplacement_fragility: 2 direct rocket hits stop it, the user)
    manip(f"{STEM}_PowerableBlockDefinition.partialdef")["Fragility"] = emplacement_fragility(
        vanilla, put_def, S("fragility"), f"{STEM}_Fragility.partialdef", "3.5m")
    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- the turret view: the game's camera table gives the gun the 2.5 m turret's camera
    cams = read_json(vanilla / "System" / "Controller" / "CameraSystem.def")
    if cams["$Value"]["Guid"] != CAMERA_SYSTEM:
        raise Fail("the game's camera system isn't where it was (System/Controller/CameraSystem.def)")
    prefabs = cams["$Value"]["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the 2.5 m Rocket Turret's turning part any more")
    put_def(f"{STEM}_CameraSystem_Override.partialdef",
            override(CAMERA_SYSTEM, type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
            S("override:camera-system"))

    # ---- its round: an orb (plasma_orb.py: the game's rocket at SPEED, taking its ship's speed with it, its look PhotonOrb), no
    # integrity (it stops at the first thing it meets); SCALE of a Tesla Coil strike (a rocket's hit and blast): the hit and its
    # push the round's, the rocket blast's scorch and its hardness for the soft terrain it digs out; its blast the rocket's
    # BLAST m one at SCALE (full at the middle, nothing at its edge), no terrain cut, no scorch: its look the Tesla Coil's strike
    # (PhotonOrbBurst), its sound the beam hit
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    icons = read_json(rounds / "ProjectileGatling.def")["$Value"]
    rocket = read_json(rounds / "ProjectileRocketLauncher.def")["$Value"]
    blast = read_json(vanilla / "System" / "Explosions" / "RocketExplosion.def")["$Value"]
    if rocket["ExplosionDefinition"] != blast["Guid"] or not rocket["Integrity"] > 0 or BLOCK not in blast["DamageTypeToDamage"]:
        raise Fail("the game's rocket isn't as it was (ProjectileRocketLauncher.def, RocketExplosion.def)")
    direct, burst = rocket["DamageTypeToDamage"], blast["DamageTypeToDamage"]
    damage = {t: round(SCALE * d, 2) for t, d in direct.items()}   # (the hit; its blast is the rest)
    damage[BLOCK] = round(SCALE * rocket["Integrity"], 2)
    push = SCALE * rocket["Mass"] * rocket["Velocity"]
    prefab = plasma_orb.write_orb(vanilla, put_def, S, ID["OrbModel"], fx["PhotonOrb"], stem="HeavyPhotonOrbRound")
    strike = plasma_orb.write_blast(vanilla, put_def, S, fx["PhotonOrbBurst"], BLAST, BLAST_BLOCK, 0, HIT_SOUND, stem="HeavyPhotonOrbBurst",
                                    group_name="LaserHeavyPhotonOrbMaterialGroup", decal=False)
    plasma_orb.write_round(vanilla, put_def, ID["Round"], prefab, strike, {k: icons[k] for k in ("AmmoIcon", "AmmoHighlightIcon")}, SPEED, RANGE,
                           damage[BLOCK], blast["MaximumVoxelHardnessAffected"], file="HeavyPhotonCell_ProjectileDefinition.def",
                           damage=dict(sorted(damage.items())), impulse=push,
                           extra={"AreaEffectsRadius": CRATER, "DeformationCoefficient": rocket["DeformationCoefficient"] * SCALE,
                                  "DefaultDecal": blast["ExplosionDecal"]})
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": ORBS, "ProjectileDefinition": ID["Round"]})
    put_def("HeavyPhotonCell_AmmoDefinition.def", ammo_def, ID["Ammo"])
    # the item: the game's gatling ammo box under another name (its look dropped), its icon's trim violet; made at the Gearforge
    # from twice the box's own inputs and the parts on top
    box = vanilla / "Items" / "Ammo" / "GatlingAmmoItem"
    item = read_json(box / "ItemGatlingAmmo.def")
    if item["$Value"]["Guid"] != GATLING_AMMO:
        raise Fail("the game's gatling ammo box isn't where it was (Items/Ammo/GatlingAmmoItem)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"],
                           "Description": f"{ORBS} Shots For Heavy and Fixed Heavy Photon Autocannons"}) # (the Dual's its own) # (short: the Gearforge shows one line)
    put_def("HeavyPhotonCell.def", item, ID["AmmoItem"])
    recipe = read_json(box / "GatlingAmmoItemRecipeDefinition.def")
    if recipe["$Value"]["Guid"] != GATLING_RECIPE:
        raise Fail("the game's gatling ammo recipe isn't where it was")
    recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": dict(e["Value"], Amount=2 * e["Value"]["Amount"])}
                                  for i, e in enumerate(recipe["$Value"]["Inputs"])]
    recipe["$Value"]["Inputs"] = with_parts(recipe["$Value"]["Inputs"], AMMO_PARTS, lambda p: S("ammo:part:" + p))
    recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("HeavyPhotonCell_ItemRecipeDefinition.def", recipe, ID["AmmoRecipe"])
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def("HeavyPhotonCell_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def("HeavyPhotonCell_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][GATLING_AMMO])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("HeavyPhotonCell_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))
    if ID["AmmoRecipe"] not in write_ammo_tab(vanilla):   # (its recipe in the Gearforge's Future Tech Ammo tab, with the mod's others)
        raise Fail("the Heavy Photon Cell's recipe isn't among the Gearforge ammo tab's (turretbase.AMMO_RECIPES)")

    # ---- cost and weight: TIMES the 2.5 m Rocket Turret's (its recipe mix and build time; its mass from its density's curve and
    # its collision's cells, as the game counts them)
    template = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurretPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", template["Density"])["$Value"]["MassCurveModifier"]
    turret_cells = collision_cells(rt / "Models" / "NonFractured" / "Base" / "RocketTurret250_Base_collision.gltf")
    turret_mass = mass_of(turret_cells, curve)
    mix = by_guid(vanilla / "Blocks" / "RocketTurret", template["Recipe"])["$Value"]
    mix = mix.get("Manipulator") or mix

    def times(items, kind):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": math.floor(it["Value"]["Amount"] * TIMES + 0.5)}}
                for i, it in enumerate(items or [])] or None
    put_def(f"{STEM}_RecipeDefinition.def", {
        "$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
        "$Value": scale_recipe({"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), PARTS, lambda p: S("recipe:part:" + p)),
                   "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}, "heavy")}, ID["Recipe"])
    n = lay["cells"]
    dk = (TIMES * turret_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    put_def(f"{STEM}_Density.def", {
        "$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(dk, 4)}}, ID["Density"])

    # ---- build menu: Weapons, Turrets, its own group
    put_def(f"{STEM}BlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": ORDER,
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": TURRET_SUBCATEGORY}], "BlockKinds": []}}, ID["Group"])
    put_def(f"{STEM}BlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": NAME,
                   "Description": weapon_description(RANGE, AMMO_NAME),
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    for f in sorted(assets.iterdir()):   # (effects and textures it no longer writes)
        stem = f.name.split(".")[0]
        if f.is_file() and stem.startswith(("PhotonOrb", "HeavyPhotonOrb", "Laser")) and not written & {stem + ".def", stem + ".partialdef", stem + ".comptex", f.name}:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")

    lightless.write(assets, STEM, NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "heavy-autocannon-lightless:") # (the user)
    print(f"{NAME} written: {assets} (block {ID['Powerable']}, weapon {ID['Weapon']}): {n} cells -> {mass_of(n, dk):.0f} kg "
          f"(the game's 2.5 m Rocket Turret's {turret_mass:.0f} x {TIMES}); aims {max(lay['min_elevation'], LOWEST_AIM)} to {lay['max_elevation']} "
          f"degrees, {RANGE} m; an orb every {TICKS} ticks ({rate} a minute, {SPEED:g} m/s), {ORBS} a cell, {RELOAD / 1e7:g} s to load; "
          f"hit {dict(sorted(damage.items()))}, push {push:g}, crater {CRATER} m; blast {BLAST:g} m, {BLAST_BLOCK:g} to a block at "
          f"its middle; {laserfx.slots(shots, life)} muzzle effects kept ({life:.2f} s); {AMMO_NAME} {ID['AmmoItem']}")


if __name__ == "__main__":
    run_main(main)
