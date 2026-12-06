#!/usr/bin/env python3
"""Writes the L.A.S.E.R Photon Autocannon's Mod SDK content (sdkmod/LASER/Assets/PhotonAutocannon) next to its forged model.

The user: "a small 2.5m photon auto cannon turret with the 4-multi barrel laser projectiles that the lorentz cannon
uses with a similar fire rate"; chose L.A.S.E.R, the Laser Gatling's photon blue, its own ammo and the Lorentz's four barrels.
No scripts:
- underneath it the game's 2.5 m Rocket Turret (its definitions copied, ids swapped: targeting, the turret view, ammo through
  the conveyor port under its plinth), as the mod's other 2.5 m turrets;
- its four barrels fire in turn (a Barrel dummy each: the game takes a weapon's barrels in turn, as the block lists them), a
  shot every TICKS ticks (4 a second; the Lorentz Cannon's 6 before), each doing SCALE of a Tesla Coil strike (the Lorentz's bolt: a
  rocket's hit and blast), a push, a scorch, a little soft terrain dug out;
- its shots glowing blue orbs flying at SPEED (the user: its bolts bent "in half too while the ship is flying and
  shooting; instead of doing a beam ... lets do glowing blue orbs that move 700m/s and keep their same small explosion damage"):
  the fixed laser gatlings' photon's way (tools/plasma/plasma_orb.py: the game's rocket, taking the ship's speed with it), its
  look tools/laserfx.py autocannon_orb_effects; until then hitscan bolts, the Lorentz Cannon's (laserfx.autocannon_effects);
- (the user: "slow them down to 300m/s for now, also lets make the projectiles a bit larger and give them the
  electrical explosion effect and area damage from the tesla coil projectile hitting its target"; chose a 3 m blast at a
  quarter strength): SPEED 300, the orbs 1.5x as big, each exploding as the Tesla Coil's strike looks (laserfx.tesla_strike)
  in its blast's BLAST m (the game's rocket blast's), at SCALE of its damage; the
  block struck takes what it took before, those round it less the farther they are; the blast digs no terrain;
- in each bore an oculus (the Plasma Cannon's lit Flower of Life, small), spinning only while it fires (the turret's
  fixed-weapon animator); the head and its glow in the block's paint (tools/paint.py, ftblock.undrawn/look_child);
- its sounds the mod's own: the fixed laser gatlings' deep photon shot, the beam hit, the gatling turret's reload.
Its ammo, Photon Autocannon Cells: the game's gatling ammo box (its cost; its icon's trim violet-blue), ORBS orbs each, RELOAD
to load; in the Gearforge's Ammo tab after the Photon Cell (turretbase.AMMO_RECIPES).

Usage:  blender --background --factory-startup --python tools/autocannon/forge_photon_autocannon.py -- sdkmod/LASER/Assets/PhotonAutocannon
        (its orb:) ORB_FORGE below
        python tools/autocannon/make_photon_autocannon.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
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
from turretbase import (QUICK_TARGETING, LOWEST_AIM, AMMO_CONFIG, CAMERA_SYSTEM, DECAL_MATERIALS, FLOATING_CONFIG,  # noqa: E402
                        GATLING_AMMO, GATLING_RECIPE, GEARFORGE_OUT, MIN_BLOCK_MASS, MORE_MATERIALS, PRESS_SOUND, ROCKET, TURRET,
                        TURRET_SUBCATEGORY, V as TURRET_IDS, added, block_space, by_guid, collision_cells, mass_of, material_unlock,
                        override, type_of, vec, weapon_description, write_ammo_tab)
from turretbase import AMMO_TECH, with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from ftblock import (GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material,  # noqa: E402
                     look_child, srgb_of, static_child, undrawn, write_orb)
from ftpng import read_png, write_png  # noqa: E402
import ftglow  # noqa: E402  (its glow's picture)
import laserfx  # noqa: E402  (its orbs and strikes: particle effects the game plays)
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402  (its glow and head in its paint colour)
import plasma_orb  # noqa: E402  (its round: the game's rocket, copied)

S = lambda name: stable_id("photon-autocannon:" + name)   # noqa: E731  (its ids: L.A.S.E.R's own)
NAME, AMMO_NAME = "Photon Autocannon (Future Tech)", "Photon Autocannon Cell (Future Tech)"
STEM = "PhotonAutocannon"
RANGE = 700 # m: its orbs' reach and its targets' (400, the Lorentz's, before, the user: "700m range")
SPEED = 150.0 # m/s: its orbs' (the user: 700 hard to see, then 300 "for now", then "around 220m/s",
#                                     then "around 150m/s for now, so I can see them in flight better")
TICKS = 15 # a shot every so many ticks: 4 a second (the Lorentz's 6 before, the user: "a little slower")
SCALE = 0.2                         # a shot's damage and push: this much of a Tesla Coil strike's (a rocket's hit and blast; 0.25 till
#, the user: "a bit less damage")
FIREBALL = 0.15                     # each shot's fireball: the Plasma Artillery's (laserfx.cannon_blast) this many times as big, in
# its blue (about 1 m across, the user: the 3.5 m turret's "just smaller to match the
#                                     barrels size as well as since 4 will be firing": its 0.4 x its barrels' 0.56, smaller again)
BLAST = 3.0                         # m: its blast's radius (the Tesla Coil's: the game's rocket blast's)
CRATER = 0.9                        # m: the soft terrain it digs out
ORBS = 30 # orbs a cell (50 before, the user: "less ammo per clip")
PARTS = [("GravityCore", 1), ("AdvancedCompressor", 2), ("IonAccelerator", 2)]   # on top of its cost (turretbase.PART): the
# most advanced parts (the user: "because they are strong turrets")
ORB_STEM, ORB_SLOT = f"{STEM}_Orb", "PhotonOrbGlow"   # its orb's forged model (a glowing nucleus, its collision ball) and glow slot
ORB_FORGE = ("blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PhotonAutocannon "
             f"--stem {ORB_STEM} --glow {ORB_SLOT} --nucleus 0.032 --ball 0.064")   # (0.4 and 0.8 x laserfx.AC_ORB)
RELOAD = 30_000_000                 # ticks (100 ns): 3 s to load a cell
TIMES = 2                           # it costs and weighs this many times the game's 2.5 m Rocket Turret
POWER = 400 # what it draws (a 2.5 m turret's:, the user's power draws by size)
ORDER = 8                           # its place among the turrets' groups
COLOUR = (0.156, 0.352, 1.0)        # its orbs' blue (linear: the Laser Gatling's photons')
CORE = (0.75, 0.86, 1.0)            # their white-hot middle
GLOW = "EmissiveWhite"              # its glow's slot (the forge's)
AMMO_HUE = 0.72                     # its cell's icon: the gatling ammo box's orange trim violet-blue (the Laser Cell's 0.61, the
#                                     Photon Cell's 0.53)
FIRE_SOUND = "event:/LASER/AutocannonFire"   # its shot, once a shot: a 35 mm autocannon's thud (tools/audio/make_cannon.py autocannon;
#, the user: "like a real life 35mm autocannon, on an infantry fighting vehicle"; the fixed gatlings' PhotonFireDeep before)
HIT_SOUND = "event:/LASER/BeamHit"           # where it strikes (the mod's beam hit)
RELOAD_SOUND = "event:/SFX/Weapons/Gatling/GatlingReload"   # its reload: the gatling turret's
PRECISELESS = ("s2glow", "eye")     # the head's children: no precise collider (a game bug places a child of a child's at the
#                                     block's foot)
EYE_SPIN = (720, 720, 720, 240)     # its oculi's spin while it fires, degrees a second (the fixed guns'); speeding up, slowing
BLOCK = "235c92de-c788-46f2-aab0-972b2e305115"   # the game's Block damage type (what a block takes of a round with no integrity)
GATLING_ICON = "Items/Ammo/GatlingAmmo/GatlingAmmo_Icon.png"

# the 2.5 m Rocket Turret's ids its copies start from (not the light's: it has none)
V = dict(TURRET_IDS)   # (its light's ids too: its light menu, turretbase.light_menu)
COPIES = [(TURRET, src, dst, key) for src, dst, key in [   # (vanilla folder, its file, our file, its own id's key)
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
    "S2GlowModel": (f"{STEM}_S2Glow", "s2glow"),   # (its glow: a still child of the cannon)
    "EyeModel": (f"{STEM}_Eye", "eye"),            # (each bore's oculus: four parts of the cannon's own, spinning)
    "FracturedModel": (f"{STEM}_Fractured", "fractured"),
    "DeformedModel": (f"{STEM}_Deformed", "deformed"),
}


def tint_ammo(rgba):
    """The gatling ammo box's icon, its orange trim violet-blue."""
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
    layout_file = ROOT / "tools" / "autocannon" / "layout.json"
    if not (assets / f"{STEM}_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/autocannon/forge_photon_autocannon.py -- " + str(assets))
    if not all((assets / f).exists() for f in (ORB_STEM + ".fbx", ORB_STEM + "_LOD1.fbx", ORB_STEM + "_collision.gltf")):
        raise Fail("forge its orb first: " + ORB_FORGE)
    lay = read_json(layout_file)
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              AmmoItem=S("AmmoItem"), AmmoRecipe=S("AmmoRecipe"), Ammo=S("Ammo"), Round=S("Round"), AmmoIcon=S("AmmoIcon"),
              Glow=S("material:" + GLOW), PaintGlow=S("paint:material:" + GLOW), GlowModelComp=S("glow:ModelComponent"), GlowComp=S("glow:Composite"),
              EyeModelComp=S("eye:ModelComponent"), EyeSpin=S("eye:Spin"), EyeComp=S("eye:Composite"), OrbModel=S("OrbModel"))
    meta(assets, ID["Folder"])

    written = set()

    def put_def(name, doc, guid):
        written.add(name)
        put(assets / name, to_json(doc))
        meta(assets / name, guid)

    # ---- its glow: photon blue as made, drawn in the block's paint (tools/paint.py), as bright as the game's own glows; the
    # Plasma Cannon's picture (ftglow: the oculi's petals less bright than their pupils; the rest on its bright middle)
    glow_material(vanilla, assets, f"{STEM}Glow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(COLOUR), GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / f"{STEM}Glow.def", assets, f"{STEM}PaintGlow", ID["PaintGlow"], shared["glow"])

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots; its glow slot ours)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):   # (a model level the forge no longer makes)
        if not m.with_suffix("").exists():
            m.unlink()
            print(f"  {m.name}: its model level is gone (the forge makes fewer now): its meta removed")
    for f in sorted(assets.iterdir()):
        if f.name.startswith(STEM + "_") and f.suffix.lower() in (".fbx", ".gltf") or f.name == f"{STEM}_200.png":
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
        collision = files.get(stem + "_collision.gltf") or (shared["collider"] if kind in ("s2glow", "eye") else None)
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

    # ---- its ammo's icon: the gatling ammo box's, its trim violet-blue
    w, h, px = read_png(vanilla / GATLING_ICON)
    write_png(assets / "PhotonAutocannonCell_Icon.png", w, h, [tint_ammo(p) for p in px])
    meta(assets / "PhotonAutocannonCell_Icon.png", ID["AmmoIcon"])
    written.update(("PhotonAutocannonCell_Icon.png", "PhotonAutocannonCell_Icon.png.meta"))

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

    # the block: its name (the game adds its size), icon, recipe, density, menu entry, power
    p = manip(f"{STEM}_PowerableBlockDefinition.partialdef")
    p.update({"UIData": {"Name": NAME, "Icon": "{G}" + icon}, "Recipe": ID["Recipe"], "Density": ID["Density"], "BlockKind": ID["Kind"],
              "DisplaySizeOverride": 2.5, "ConsumedResource": {"Amount": POWER},
              "MountPointGeneratorSettings": {"Directions": "Down"}}) # (its underside only: not on its side, the user)

    # its model: whole, damaged, broken; its dummies (the turret's, placed on ours: a Barrel dummy at each barrel, where its
    # shots leave, in the order the game fires them; the damage fire and smoke's on the head; the control panel's, as the
    # large turret's); its build stages
    bm = manip(f"{STEM}_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    turret_dummies = {c["Value"]["Name"]: c["Value"] for c in read_json(rt / "RocketTurret250_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    big = {c["Value"]["Name"]: c["Value"] for c in read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    pivot, muzzle, tx, ty, tz = lay["pivot"], lay["muzzle"], *lay["terminal"]
    tw, th = lay["terminal_size"]

    def moved(d, pos, name=None, fracture=None, section=None, scale=None):
        d = json.loads(json.dumps(d))
        d["Transform"]["Transform"]["Position"] = block_space(pos)
        if name:
            d["Name"] = name
        if fracture is not None:
            d["SupportingFracture"] = {"Id": fracture} if fracture else None
        if section is not None:
            d["HighlightSection"] = {"Id": section} if section else None
        if scale is not None:
            d["Scale"] = vec(*scale)
        return d
    if len(lay["barrels"]) != 4:
        raise Fail("the forged autocannon hasn't four barrels (its layout's)")
    dummies = [
        moved(turret_dummies["Subpart"], (0, 0, 0)),
        moved(turret_dummies["ParticleEffects"], (0, 0, lay["azimuth"])),   # (its damage's fire and smoke: on its stand, where the head
        # turns, the user: the 2.5 m turrets' fire "floating above the stand where the turret head was blown off")
        *[moved(turret_dummies["Barrel1"], (bx, by, pivot + bz), name=f"Barrel{i + 1}", scale=(0.1, 0.1, 0.5))
          for i, (bx, by, bz) in enumerate(lay["barrels"])],
        moved(turret_dummies["Conveyor"], tuple(lay["conveyor"]), fracture=lay["port_piece"], section="ConveyorBottom01"),
        moved(turret_dummies["ConstructionStageParticles"], (0, 0, 1.0)),
        moved(turret_dummies["TurretAzimuthOrigin"], (0, 0, lay["azimuth"])),
        moved(turret_dummies["TurretElevationOrigin"], (0, 0, pivot)),
        straight(moved(big["TerminalFront"], (tx, ty, tz), fracture=lay["terminal_piece"], section="TerminalFront", scale=(tw, th, 0.05))),
    ]
    bm["Dummies"] = {"$DeltaEncoded": True, "Keys": [S("dummy:" + d["Name"]) for d in dummies],
                     "Changed": [{"Kind": "Insert", "Index": i, "Value": d} for i, d in enumerate(dummies)], "Removed": []}
    stage_mats = {}
    for kv in big_model(vanilla)["BuildProgressModels"]:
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
    # as the game's turrets go up: the pieces in raw construction metal (scaffold chrome, no screen or glow yet), finished more at
    # each stage, then the whole model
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

    # breaking: losing its plinth, its yoke or its cannon wrecks it; the turret's own pieces in the damaged and broken models are
    # hidden while its turning parts are there
    manip(f"{STEM}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    cs = manip(f"{STEM}_ConditionalSubPartsDefinition.partialdef")
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    cs["MeshPartsToHideWhenActive"] = {"$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
                                       "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # the turning parts: the cannon's elevation axis this far up; their models; the cannon's "Barrel" dummy, where a player at
    # its controls sees from (the turret camera and the direct-control aiming read it)
    s1 = manip(f"{STEM}Subpart.partialdef")
    child = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]["Changed"][0]["Value"]
    for ob in child["ObjectBuilders"]:
        v = ob.get("Value")
        if v and "ChildTransformComponent" in v.get("$Type", ""):
            v["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, pivot, 0)
    head = [ob["Value"] for ob in child["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
            and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(head) != 1 or head[0].get("Children"):
        raise Fail("the 2.5 m Rocket Turret's tipping part isn't as it was (its hierarchy, empty, where its parts go)")
    # its oculi, one in each bore (tools/ftlitflower.py, small): parts of the cannon's own (the gyroscope's sphere's way:
    # ftblock.write_orb), spinning while it fires (the turret's fixed-weapon animator turns every part below the block), drawn in
    # the block's paint; one model and composite, four copies
    first = write_orb(vanilla, assets, {"eye": lay["eyes"][0], "eye_axis": lay["eye_axis"]}, model_ids["EyeModel"], ID,
                      stem=f"{STEM}Eye", name="Eye0", place="eye", keys=("EyeModelComp", "EyeSpin", "EyeComp"), spin=EYE_SPIN)
    put_def(f"{STEM}Eye_ModelComponentDefinition.def", paint.block_model(vanilla, ID["EyeModelComp"], "{G}" + model_ids["EyeModel"]), ID["EyeModelComp"])
    put_def(f"{STEM}Eye_Composite.def", paint.follow(read_json(assets / f"{STEM}Eye_Composite.def"), ID["EyeModelComp"]), ID["EyeComp"])
    written.update((f"{STEM}Eye_SpinDefinition.def", f"{STEM}Eye_SpinDefinition.def.meta"))
    children = []
    for i, place in enumerate(lay["eyes"]):
        e = json.loads(json.dumps(first))
        e.update({"$ObjectId": 6 + i, "DebugName": f"Eye{i}"})   # (the head 0, its glow 2, its painted looks 4 and 5)
        for ob in e["ObjectBuilders"]:
            v = ob.get("Value")
            if isinstance(v, dict) and v.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
                v["TransformWithEulerHint"]["Transform"]["Position"] = vec(*place)
        children.append({"Key": S(f"eye:child:{i}"), "Value": e})
    # its glow (the receiver's rings, the barrels' bands): a still child of the cannon, drawn in the block's paint
    glow = static_child(vanilla, assets, f"{STEM}Glow", model_ids["S2GlowModel"], (ID["GlowModelComp"], ID["GlowComp"]), 2, painted=True)
    written.update(f"{STEM}Glow_{k}.def{m}" for k in ("ModelComponentDefinition", "Composite") for m in ("", ".meta"))
    head[0]["Children"] = children + [{"Key": S("glow:child"), "Value": glow}]
    # the head in the block's paint (the mod's turrets): the turntable and yoke (S1) and the cannon (S2) keep
    # their models (the turret view, what's hit) but don't draw them; a still child of each draws the same model, its grey
    # panels the paintable ones
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S1Comp"), s1["_entity"]["ObjectBuilders"])
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S2Comp"), child["ObjectBuilders"])
    looks = {part: look_child(vanilla, assets, shared, f"{STEM}_{part}Look", assets / f"{STEM}_{part}.model",
                              (S(f"{part}look:Model"), S(f"{part}look:ModelComponent"), S(f"{part}look:Composite")), oid,
                              material_unlock(lay, part.lower()))
             for part, oid in (("S2", 4), ("S1", 5))}
    for part in looks:
        written.update(f"{STEM}_{part}Look{x}" for x in (".model", ".model.meta", "_ModelComponentDefinition.def",
                                                         "_ModelComponentDefinition.def.meta", "_Composite.def", "_Composite.def.meta"))
    head[0]["Children"].append({"Key": S("s2-look:child"), "Value": looks["S2"]})
    root = s1["_entity"]["ObjectBuilders"]["Changed"][0]["Value"]["Children"]
    root["Keys"].append(S("s1-look:child"))
    root["Changed"].append({"Kind": "Insert", "Index": len(root["Keys"]) - 1, "Value": looks["S1"]})
    manip(f"{STEM}S1_ModelComponentDefinition.partialdef")["Model"] = "{G}" + model_ids["S1Model"]
    s2 = manip(f"{STEM}S2_ModelComponentDefinition.partialdef")
    s2["Model"] = "{G}" + model_ids["S2Model"]
    up, ahead = lay["view"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(0, up, -ahead)
    # the direct-control aiming bends its shots onto what the crosshair is on (a ray from the camera, the "Barrel" dummy turned
    # by the aim plus this offset, in the block's space): the offset where the head turns about, as the game's 2.5 m turret's;
    # its crosshair's reach all its own
    manip(f"{STEM}_DirectControlConvergeTargetingDefinition.def").update(
        {"CameraAdditionalOffset": block_space((0, 0, pivot)), "MaxConvergenceDistance": RANGE + 5})

    # its targeting: up as far as the cannon tips, down to its horizon (LOWEST_AIM), as far as its orbs reach
    at = manip(f"{STEM}_AutoTargetingDefinition.partialdef")
    at.update({"MinElevation": max(lay["min_elevation"], LOWEST_AIM), "MaxElevation": lay["max_elevation"], "MaxEngagementRange": RANGE,
               **QUICK_TARGETING})
    # its weapon: its cells where the turret took rockets, a shot every TICKS ticks, a cell a load, RELOAD between; the Plasma
    # Cannon's spread of 0.2 degrees (its turret re-checks its line of sight down the line its orbs fly, and an orb in the way
    # dropped its target; flying orbs, no spread till then)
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
    # its shots, played by the game (tools/laserfx.py): each shot's muzzle effect at the barrel that fires (one of a few at
    # random: its arcs), what each orb carries as it flies, its burst where it strikes
    spec = laserfx.autocannon_orb_effects(COLOUR, CORE, lay["bore"], lay["mouth"], BLAST)
    muzzles = ["PhotonOrbMuzzle" + v for v in laserfx.AC_VARIANTS]
    for b in muzzles:   # (each shot's fireball too: the 3.5 m turret's, FIREBALL as big; added before the effects are written)
        spec[b]["emitters"].update(laserfx.near_camera(laserfx.cannon_blast(COLOUR, CORE, FIREBALL), laserfx.AC_NEAR_MUZZLE))
        spec[b]["once"] = round(max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in spec[b]["emitters"].values()) + 0.05, 3)
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), spec,   # (its orbs' plasma: the Plasma Cannon's pictures)
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))
    one = laserfx.write_set(vanilla, put_def, lambda key: S("fx:" + key), "PhotonOrbMuzzles", [fx[b] for b in muzzles])
    life = max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for b in muzzles for e in spec[b]["emitters"].values())
    shots = 60 / TICKS
    laserfx.weapon_effects(manip(f"{STEM}_ProjectileWeaponEffectsDefinition.partialdef"), one, shots, life)

    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- the turret view: the game's camera table gives the cannon the 2.5 m turret's camera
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
    # BLAST m one at SCALE (the game's: full at the middle, nothing at its edge), its push the rocket blast's reach, no terrain
    # cut, no scorch: its look the Tesla Coil's strike (PhotonOrbBurst), its sound the beam hit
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
    prefab = plasma_orb.write_orb(vanilla, put_def, S, ID["OrbModel"], fx["PhotonOrb"], stem="PhotonOrbRound")
    strike = plasma_orb.write_blast(vanilla, put_def, S, fx["PhotonOrbBurst"], BLAST, SCALE * burst[BLOCK], 0, HIT_SOUND, stem="PhotonOrbBurst",
                                    group_name="LaserPhotonOrbMaterialGroup", decal=False)
    plasma_orb.write_round(vanilla, put_def, ID["Round"], prefab, strike, {k: icons[k] for k in ("AmmoIcon", "AmmoHighlightIcon")}, SPEED, RANGE,
                           damage[BLOCK], blast["MaximumVoxelHardnessAffected"], file="PhotonAutocannonCell_ProjectileDefinition.def",
                           damage=dict(sorted(damage.items())), impulse=push,
                           extra={"AreaEffectsRadius": CRATER, "DeformationCoefficient": rocket["DeformationCoefficient"] * SCALE,
                                  "DefaultDecal": blast["ExplosionDecal"]})
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": ORBS, "ProjectileDefinition": ID["Round"]})
    put_def("PhotonAutocannonCell_AmmoDefinition.def", ammo_def, ID["Ammo"])
    # the item: the game's gatling ammo box under another name (its look dropped), its icon's trim violet-blue; made at the
    # Gearforge from the box's own inputs
    box = vanilla / "Items" / "Ammo" / "GatlingAmmoItem"
    item = read_json(box / "ItemGatlingAmmo.def")
    if item["$Value"]["Guid"] != GATLING_AMMO:
        raise Fail("the game's gatling ammo box isn't where it was (Items/Ammo/GatlingAmmoItem)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"],
                           "Description": f"{ORBS} Shots For Photon, IFV Photon and Fixed Photon Autocannons"})   # (short: the Gearforge shows one line, about 45 letters)
    put_def("PhotonAutocannonCell.def", item, ID["AmmoItem"])
    recipe = read_json(box / "GatlingAmmoItemRecipeDefinition.def")
    if recipe["$Value"]["Guid"] != GATLING_RECIPE:
        raise Fail("the game's gatling ammo recipe isn't where it was")
    recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": dict(e["Value"])} for i, e in enumerate(recipe["$Value"]["Inputs"])]
    recipe["$Value"]["Inputs"] = with_parts(recipe["$Value"]["Inputs"], AMMO_TECH["autocannon"], lambda p: S("ammo:part:" + p))
    recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("PhotonAutocannonCell_ItemRecipeDefinition.def", recipe, ID["AmmoRecipe"])
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def("PhotonAutocannonCell_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def("PhotonAutocannonCell_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][GATLING_AMMO])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("PhotonAutocannonCell_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))
    if ID["AmmoRecipe"] not in write_ammo_tab(vanilla):   # (its recipe in the Gearforge's Ammo tab, with the mod's others)
        raise Fail("the Photon Autocannon Cell's recipe isn't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")

    # ---- cost and weight: TIMES the 2.5 m Rocket Turret's (its recipe mix and build time; its mass from its density's curve and
    # its collision's cells, as the game counts them)
    template = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurretPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", template["Density"])["$Value"]["MassCurveModifier"]
    turret_cells = collision_cells(rt / "Models" / "NonFractured" / "Base" / "RocketTurret250_Base_collision.gltf")
    turret_mass = mass_of(turret_cells, curve)
    mix = by_guid(vanilla / "Blocks" / "RocketTurret", template["Recipe"])["$Value"]
    mix = mix.get("Manipulator") or mix

    def times(items, kind):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": it["Value"]["Amount"] * TIMES}}
                for i, it in enumerate(items or [])] or None
    put_def(f"{STEM}_RecipeDefinition.def", {
        "$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
        "$Value": scale_recipe({"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), PARTS, lambda p: S("recipe:part:" + p)),
                   "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}, "turret")}, ID["Recipe"])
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

    for f in sorted(assets.iterdir()):   # (effects, textures and definitions it no longer writes)
        stem = f.name.split(".")[0]
        if f.is_file() and stem.startswith(("PhotonBolt", "PhotonOrb", "Laser")) and not written & {stem + ".def", stem + ".partialdef", stem + ".comptex", f.name}:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")

    lightless.write(assets, STEM, NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "photon-autocannon-lightless:") # (the user)
    print(f"{NAME} written: {assets} (block {ID['Powerable']}, weapon {ID['Weapon']}): {n} cells -> {mass_of(n, dk):.0f} kg "
          f"(the game's 2.5 m Rocket Turret's {turret_mass:.0f} x {TIMES}); aims {max(lay['min_elevation'], LOWEST_AIM)} to {lay['max_elevation']} "
          f"degrees, {RANGE} m; an orb every {TICKS} ticks ({rate} a minute, {SPEED:g} m/s) from 4 barrels in turn, {ORBS} a cell, "
          f"{RELOAD / 1e7:g} s to load; hit {dict(sorted(damage.items()))}, push {push:g}, crater {CRATER} m; blast {BLAST:g} m, "
          f"{SCALE * burst[BLOCK]:g} to a block at its middle; {laserfx.slots(shots, life)} muzzle effects kept "
          f"({life:.2f} s); {AMMO_NAME} {ID['AmmoItem']}")


def big_model(vanilla):
    """The game's 6 m Rocket Turret's block model (its build stages' materials)."""
    return read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]


if __name__ == "__main__":
    run_main(main)
