#!/usr/bin/env python3
"""Writes the L.A.S.E.R Plasma Artillery's Mod SDK content (sdkmod/LASER/Assets/PlasmaArtillery) next to its forged model.

A tank turret 5 m wide and 2.5 m tall (the user: "a 2.5m tall by 5m wide plasma artillery tank turret gun"), no
scripts:
- underneath it the game's 2.5 m Rocket Turret, as the mod's other turrets (its definitions copied, ids swapped: targeting,
  the turret view, ammo through the conveyor port, here the game's large one under its plinth), the 5 m size;
- its barrel, 5 m, holds still: the Heavy Photon Autocannon's caged glass barrel with its glowing coils, larger (the forge). Until
  it was 7.5 m, its front half sliding back while the turret fired (the game moves a block's part only while its
  trigger is held, which a turret does all the while it has a target, never each shot), then held still (the user chose
  "Barrel never moves"), then made the glass barrel, the slide gone. Each shot kicks: a shockwave ring and a round shock at
  the muzzle (laserfx.recoil_blast), and blows a tank gun's fireball in green plasma (laserfx.cannon_blast);
- its oculus spins in the bell at the barrel's tip while it fires (a child of the gun, the Plasma Cannon's oculus, larger);
- a plasma shell every SHOT_EVERY s: the Plasma Cannon's orb x3 (tools/plasma/plasma_orb.py; its look tools/laserfx.py) that
  bursts in a big explosion where it strikes; Plasma Artillery Shells, one shot each (the game's rocket under another name,
  its icon green; its ART badge gone, the user), made in the Gearforge's Ammo tab;
- its glowing coils and trims in the block's paint colour (tools/paint.py), drawn by children of the parts they're on.

Usage:  blender --background --factory-startup --python tools/artillery/forge_plasma_artillery.py -- sdkmod/LASER/Assets/PlasmaArtillery
        blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PlasmaArtillery
            --stem PlasmaArtillery_Shell --nucleus 0.105 --ball 0.08
        python tools/artillery/make_plasma_artillery.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]   (after make_plasma_cannon.py:
            its plasma pictures are the Plasma Cannon's)
"""
import argparse
import colorsys
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plasma"))
from fttools import Fail, find_sdk, meta, projectile, put, read_json, read_text, ROOT, run_main, stable_id, swap, to_json  # noqa: E402
from ftmandel import MANDEL, mandelbrot_glow, uses_mandel  # noqa: E402  (the bowl oculus's picture glow, tools/ftbowl.py)
from ftlight import light_copies  # noqa: E402  (its light menu's definitions)
from turretbase import light_menu, quiet_turret_audio  # noqa: E402  (no idle hum or turning sound: footsteps heard)
from turretbase import scale_recipe # noqa: E402 (the weapons' costs scaled by size)
from turretbase import (QUICK_TARGETING, LOWEST_AIM, AMMO_CONFIG, CAMERA_SYSTEM, FLOATING_CONFIG, GEARFORGE_OUT,  # noqa: E402
                        MIN_BLOCK_MASS, MORE_MATERIALS, PRESS_SOUND, ROCKET, TURRET, TURRET_SUBCATEGORY, URANIUM_ORE,
                        V as TURRET_IDS, added, block_space, by_guid, collision_cells, mass_of, material_unlock, override,
                        type_of, vec, weapon_description, write_ammo_tab)
from turretbase import tech_parts, with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from turretbase import emplacement_fragility  # noqa: E402  (its durability: 3 direct rocket hits)
from ftblock import MATERIAL_SOURCES, hierarchy_of, look_child, static_child, undrawn, write_orb  # noqa: E402
from ftpng import read_png, write_png  # noqa: E402
from fttools import straight  # noqa: E402
import laserfx  # noqa: E402
import lightless  # noqa: E402
import paint  # noqa: E402
import plasma_orb  # noqa: E402

S = lambda name: stable_id("plasma-artillery:" + name)   # noqa: E731  (its ids: L.A.S.E.R's own)
NAME, AMMO_NAME = "Plasma Artillery (Future Tech)", "Plasma Artillery Shell (Future Tech)"
ORDER = 7            # its place among the turrets' groups
TIMES = 6            # it costs and weighs this many times the game's 2.5 m Rocket Turret
POWER = 725 # what it draws (a 5 m turret's:, the user's power draws by size)
GLOW = "PlasmaGlow"
PRECISELESS = ("s1glow", "s2glow", "oculus", "oculusglow", "shell")   # (children: no precise collider)
PAINTED_CHILDREN = ("s1glow", "s2glow", "oculusglow")   # (drawn in the block's paint: their own tiny collider)
COLOUR = (0.03, 1.0, 0.08)          # the plasma's green (the Plasma Cannon's)
ORB_CORE = (0.55, 1.0, 0.6)
ORB_SCALE = 3.0                     # its shell: the Plasma Cannon's orb this many times as big, its muzzle's flash too
FIREBALL = 1.0                      # its muzzle's fireball (laserfx.cannon_blast) this many times as big: about 6 x 8 m
OCULUS_SPIN = (720, 720, 720, 240)  # its oculus's spin while it fires, degrees a second (the other guns'); speeding up, slowing
TARGETING = dict(QUICK_TARGETING, AzimuthSpeed=120, ElevationSpeed=90)   # (a heavy turret: slower to turn than the others)
SHELL = "plasma_artillery"          # its row in the projectiles sheet
DIRECT, BLAST = 800.0, 800.0 # (the user's damage table; 2500 / 3000 before) what a shell does to a block it strikes, and its explosion to those round it
HARDNESS = 10                       # the hardest terrain it digs into
COOLDOWN_S = 1.0                    # s: its shot, then this, then its reload (a shell a load): a shell every SHOT_EVERY s
FIRE_SOUND = "event:/LASER/ArtilleryFire" # (its own: a tank gun's report, make_cannon.py artillery)
BLAST_SOUND = "event:/LASER/PlasmaBlast"   # (the mod's own explosion sound: the game's leaves explosions silent after 31)
RELOAD_SOUND = "event:/SFX/Weapons/RocketLauncherBlock/RocketLauncherBlockReload"   # (the 7.5 m Rocket Turret's)
URANIUM_PER_SHELL = 6
AMMO_HUE = 125 / 360

V = dict(TURRET_IDS)   # (its light's ids too: its light menu, turretbase.light_menu)
COPIES = [(TURRET, src, dst, key) for src, dst, key in [
    ("RocketTurret250.partialdef", "PlasmaArtillery.partialdef", "Binding"),
    ("RocketTurret250_Server.partialdef", "PlasmaArtillery_Server.partialdef", "ServerPrefab"),
    ("RocketTurret250_ServerComposition.partialdef", "PlasmaArtillery_ServerComposition.partialdef", "ServerComp"),
    ("RocketTurret250_Client.partialdef", "PlasmaArtillery_Client.partialdef", "ClientPrefab"),
    ("RocketTurret250_ClientComposition.partialdef", "PlasmaArtillery_ClientComposition.partialdef", "ClientComp"),
    ("RocketTurret250_RocketTurretPowerableBlockDefinition.partialdef", "PlasmaArtillery_PowerableBlockDefinition.partialdef", "Powerable"),
    ("RocketTurret250_BlockModelDefinition.partialdef", "PlasmaArtillery_BlockModelDefinition.partialdef", "BlockModel"),
    ("RocketTurret250_BreakableBlockDefinition.partialdef", "PlasmaArtillery_BreakableBlockDefinition.partialdef", "Breakable"),
    ("RocketTurret250_ConditionalSubPartsDefinition.partialdef", "PlasmaArtillery_ConditionalSubPartsDefinition.partialdef", "Conditional"),
    ("Subpart/RocketTurret250Subpart.partialdef", "PlasmaArtillerySubpart.partialdef", "S1Prefab"),
    ("Subpart/RocketTurret250Subpart_Composite.partialdef", "PlasmaArtillerySubpart_Composite.partialdef", "S1Comp"),
    ("Subpart/RocketTurret250S1Subpart_ModelComponentDefinition.partialdef", "PlasmaArtilleryS1_ModelComponentDefinition.partialdef", "S1ModelComp"),
    ("Subpart/RocketTurret250SubpartS2_ModelComponentDefinition.partialdef", "PlasmaArtilleryS2_ModelComponentDefinition.partialdef", "S2ModelComp"),
    ("Subpart/S2_CompositeDefinition.def", "PlasmaArtilleryS2_CompositeDefinition.def", "S2Comp"),
    ("RocketTurret250_RocketTurret_AutoTargetingDefinition.partialdef", "PlasmaArtillery_AutoTargetingDefinition.partialdef", "AutoTargeting"),
    ("RocketTurret250_RocketTurret_ProjectileWeaponDefinition.partialdef", "PlasmaArtillery_ProjectileWeaponDefinition.partialdef", "Weapon"),
    ("RocketTurret250_Rocket_InventoryDefinition.partialdef", "PlasmaArtillery_InventoryDefinition.partialdef", "Inventory"),
    ("RocketTurret250_DirectControlConvergeTargetingDefinition.def", "PlasmaArtillery_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
]] + [
    ("Blocks/RocketTurret/600", "RocketTurret600_Client_ProjectileWeaponAudioDefinition.partialdef", "PlasmaArtillery_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    (TURRET, "RocketTurret250_Client_AutoTargetingAudioDefinition.partialdef", "PlasmaArtillery_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
    (TURRET, "Subpart/RocketTurret200Subpart_ProjectileWeaponEffectsDefinition.partialdef", "PlasmaArtillery_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
]
MODELS = {   # our models: (file stem, the forge's kind)
    "BaseModel": ("PlasmaArtillery_Base", "base"),
    "S1Model": ("PlasmaArtillery_S1", "s1"),
    "S1GlowModel": ("PlasmaArtillery_S1Glow", "s1glow"),
    "S2Model": ("PlasmaArtillery_S2", "s2"),
    "S2GlowModel": ("PlasmaArtillery_S2Glow", "s2glow"),
    "OculusModel": ("PlasmaArtillery_Oculus", "oculus"),
    "OculusGlowModel": ("PlasmaArtillery_OculusGlow", "oculusglow"),
    "FracturedModel": ("PlasmaArtillery_Fractured", "fractured"),
    "DeformedModel": ("PlasmaArtillery_Deformed", "deformed"),
    "ShellModel": ("PlasmaArtillery_Shell", "shell"),
}
SHELL_LEVELS = 2


def tint_ammo(rgba):
    """The rocket magazine's icon in plasma green: its greys a pale green-white, anything coloured green (the Railgun Slug's)."""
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
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaArtillery"
    layout_file = ROOT / "tools" / "artillery" / "layout.json"
    if not (assets / "PlasmaArtillery_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/artillery/forge_plasma_artillery.py -- " + str(assets))
    if not (assets / "PlasmaArtillery_Shell_collision.gltf").exists():
        raise Fail("forge its shell first: blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- " + str(assets)
                   + " --stem PlasmaArtillery_Shell --nucleus 0.105 --ball 0.08")
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon" / "LaserWisps.png").exists():
        raise Fail("its plasma pictures are the Plasma Cannon's: run tools/plasma/make_plasma_cannon.py first")
    lay = read_json(layout_file)
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              AmmoItem=S("ammo:Item"), Ammo=S("ammo:Ammo"), AmmoRecipe=S("AmmoRecipe"), Round=S("ammo:Projectile"), AmmoIcon=S("ammo:Icon"),
              PaintGlow=S("paint:material:" + GLOW), Glow=S("material:" + GLOW))
    for kind in ("S1Glow", "S2Glow", "OculusGlow"):
        ID.update({f"{kind}ModelComp": S(f"{kind}:ModelComponent"), f"{kind}Comp": S(f"{kind}:Composite")})
    ID.update(OculusModelComp=S("oculus:ModelComponent"), OculusSpin=S("oculus:Spin"), OculusComp=S("oculus:Composite"))
    meta(assets, ID["Folder"])
    for f in sorted(assets.iterdir()): # (the barrel's sliding front half and its glow, gone: their models and parts)
        if f.name.startswith(("PlasmaArtillerySlide", "PlasmaArtillery_Slide")):
            f.unlink()

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)

    # ---- its glow: green, in its paint colour (tools/paint.py: the Plasma Cannon's way)
    from ftblock import GLOW_STRENGTH, glow_material, srgb_of
    import ftglow
    glow_material(vanilla, assets, "PlasmaArtilleryGlow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(COLOUR), GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / "PlasmaArtilleryGlow.def", assets, "PlasmaArtilleryPaintGlow", ID["PaintGlow"], shared["glow"])

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):
        if not m.with_suffix("").exists():
            m.unlink()
    for f in sorted(assets.iterdir()):
        if f.name.startswith("PlasmaArtillery_") and f.suffix.lower() in (".fbx", ".gltf", ".png"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    ids = {GLOW: ID["PaintGlow"]}
    if uses_mandel(lay["materials"]): # (its oculus the Cruiser Turret's terraced bowl: tools/ftbowl.py)
        ids[MANDEL] = mandelbrot_glow(vanilla, assets, "PlasmaArtillery", S)
    for src in MATERIAL_SOURCES:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in MODELS.items():
        used = {str(i): [GLOW] for i in range(SHELL_LEVELS)} if kind == "shell" else lay["materials"][kind]
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            ref = ID["Glow"] if kind == "shell" else ids.get(n) or ids.get(base)
            if not ref:
                raise Fail(f"no game material for slot {n}")
            # (the head's still copies in its broken models take paint too: the head is drawn in it)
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
        if not f.exists() or read_json(f) != model:
            put(f, to_json(model))
        model_ids[key] = S(key)
        meta(f, model_ids[key], None if kind == "shell" else material_unlock(lay, kind))

    # ---- its ammo's icon: the rocket magazine's, green (no ART badge, the user)
    w, h, px = read_png(vanilla / "CharacterTools" / "RocketLauncher" / "RocketLauncher_Magazine_Icon.png")
    write_png(assets / "PlasmaArtilleryShell_Icon.png", w, h, [tint_ammo(p) for p in px])
    meta(assets / "PlasmaArtilleryShell_Icon.png", ID["AmmoIcon"])

    # ---- the definitions: the turret's, ids swapped
    icon = files["PlasmaArtillery_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in MODELS:
        if key in V:
            mapping[V[key]] = model_ids[key]
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in COPIES}
    quiet_turret_audio(docs)   # (the game's turret idle and turning sounds took the footsteps' channels)
    # its light menu (the user): the game's colour picker and brightness slider (turretbase.light_menu)
    for l_folder, l_src, l_dst, l_key in light_copies("PlasmaArtillery"):
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    light_menu(vanilla, docs, "PlasmaArtillery", ID, model_ids, COLOUR, assets)

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    p = manip("PlasmaArtillery_PowerableBlockDefinition.partialdef")
    p["UIData"] = {"Name": NAME, "Icon": "{G}" + icon}
    p["Recipe"] = ID["Recipe"]
    p["Density"] = ID["Density"]
    p["BlockKind"] = ID["Kind"]
    p["DisplaySizeOverride"] = 5.0
    p["MountPointGeneratorSettings"] = {"Directions": "Up, Down"} # (its underside (not its sides, the user) and its
    # top mount's pad (the CIWS's: the forge's pad and mount face)
    p["ConsumedResource"] = {"Amount": POWER}

    # its model and dummies: the shells and their flash at the barrel's tip, its
    # gun's elevation axis ahead of its turning axis, the game's large conveyor port's dummy (the 7.5 m Rocket Turret's), its
    # terminal's
    bm = manip("PlasmaArtillery_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    turret_dummies = {c["Value"]["Name"]: c["Value"] for c in read_json(rt / "RocketTurret250_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    big = {c["Value"]["Name"]: c["Value"] for c in read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    pivot, ahead, tx, ty, tz = lay["pivot"], lay["trunnion"], *lay["terminal"]
    tip = ahead + lay["muzzle"]   # (the shells leave the barrel's tip: it holds still)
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
    def top_port():
        """The top mount's small port (for the CIWS: the Laser Gatling's own small port meets it): the turret's
        port dummy at the small port's size, facing up, on the pad's middle."""
        d = moved(big["Conveyor"], tuple(lay["top_port"]), fracture=lay["top_port_piece"], section="ConveyorTop01", scale=(0.5, 0.5, 0.05))
        d["Name"] = "ConveyorTop"
        d["Transform"]["Transform"]["Orientation"] = {"X": 0.70710677, "Y": 0, "Z": 0, "W": 0.70710677}
        d["Transform"]["EulerHint"] = {"X": 90, "Y": 0, "Z": 0}
        return d
    dummies = [
        moved(turret_dummies["Subpart"], (0, 0, 0)),
        moved(turret_dummies["ParticleEffects"], (0, 0, lay["azimuth"])),   # (its damage's fire and smoke: on its stand, where the head
        # turns, the user: the 2.5 m turrets' fire "floating above the stand where the turret head was blown off")
        moved(turret_dummies["Barrel1"], (0, tip, pivot), scale=(0.1, 0.1, 0.5)),
        moved(big["Conveyor"], tuple(lay["conveyor"]), fracture=lay["port_piece"], section="ConveyorBottom01"),
        top_port(),
        moved(turret_dummies["ConstructionStageParticles"], (0, 0, 1.0)),
        moved(turret_dummies["TurretAzimuthOrigin"], (0, 0, lay["azimuth"])),
        moved(turret_dummies["TurretElevationOrigin"], (0, ahead, pivot)),
        straight(moved(big["TerminalFront"], (tx, ty, tz), fracture=lay["terminal_piece"], section="TerminalFront", scale=(tw, th, 0.05))),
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
    from ftblock import LATE, METAL, PAINTED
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
    manip("PlasmaArtillery_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    cs = manip("PlasmaArtillery_ConditionalSubPartsDefinition.partialdef")
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    cs["MeshPartsToHideWhenActive"] = {"$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
                                       "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # ---- the turning parts: the housing (S1), its glow a still child; the gun (S2) on its elevation axis, ahead of the turning
    # axis; the gun's children: its glow (still) and the oculus (spinning while it fires) with its glow
    s1 = manip("PlasmaArtillerySubpart.partialdef")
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
        return static_child(vanilla, assets, f"PlasmaArtillery{kind}", model_ids[f"{kind}Model"], (ID[f"{kind}ModelComp"], ID[f"{kind}Comp"]),
                            oid, painted=True)
    oculus = write_orb(vanilla, assets, lay, model_ids["OculusModel"], ID, stem="PlasmaArtilleryOculus", name="Oculus", place="oculus",
                       keys=("OculusModelComp", "OculusSpin", "OculusComp"), spin=OCULUS_SPIN)   # ($ObjectId 1)
    hierarchy_of(oculus)["Children"] = [{"Key": S("oculus-glow:child"), "Value": glow_child("OculusGlow", 3)}]
    head["Children"] = [{"Key": S("oculus:child"), "Value": oculus}, {"Key": S("s2-glow:child"), "Value": glow_child("S2Glow", 2)}]
    root["Keys"].append(S("s1-glow:child"))
    root["Changed"].append({"Kind": "Insert", "Index": len(root["Keys"]) - 1, "Value": glow_child("S1Glow", 4)})
    # the head in the block's paint (the user: the turrets' tops "grey still", chose "Paint heads like the base"):
    # the housing (S1) and the gun (S2) keep their models (the turret view, what's hit) but don't draw them; a still child of
    # each draws the same model, its grey panels the paintable ones
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S1Comp"), s1["_entity"]["ObjectBuilders"])
    undrawn(vanilla, next(d for d, k in docs.values() if k == "S2Comp"), gun["ObjectBuilders"])
    looks = {part: look_child(vanilla, assets, shared, f"PlasmaArtillery_{part}Look", assets / f"PlasmaArtillery_{part}.model",
                              (S(f"{part}look:Model"), S(f"{part}look:ModelComponent"), S(f"{part}look:Composite")), oid,
                              material_unlock(lay, part.lower()))
             for part, oid in (("S2", 5), ("S1", 6))}
    head["Children"].append({"Key": S("s2-look:child"), "Value": looks["S2"]})
    root["Keys"].append(S("s1-look:child"))
    root["Changed"].append({"Kind": "Insert", "Index": len(root["Keys"]) - 1, "Value": looks["S1"]})
    manip("PlasmaArtilleryS1_ModelComponentDefinition.partialdef")["Model"] = "{G}" + model_ids["S1Model"]
    s2 = manip("PlasmaArtilleryS2_ModelComponentDefinition.partialdef")
    s2["Model"] = "{G}" + model_ids["S2Model"]
    up, view_ahead = lay["view"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(0, up, -view_ahead)
    shell = projectile(SHELL)
    manip("PlasmaArtillery_DirectControlConvergeTargetingDefinition.def").update(
        {"CameraAdditionalOffset": block_space((0, ahead, pivot)), "MaxConvergenceDistance": shell["rangeM"] + 5})

    # its targeting: up as far as its gun tips, down to its horizon; slower to turn than the others
    manip("PlasmaArtillery_AutoTargetingDefinition.partialdef").update(
        {"MinElevation": max(lay["min_elevation"], LOWEST_AIM), "MaxElevation": lay["max_elevation"], **TARGETING,
         "MaxEngagementRange": shell["rangeM"]}) # (its targets as far as its shells reach:, 1000 m)
    # its weapon: a shell, then COOLDOWN_S, then a reload of the next (the shot interval's rest: a load a shell); its
    # inventory takes the shells (through the conveyor port)
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    every = 60 / shell["roundsPerMinute"]
    reload_s = every - COOLDOWN_S
    if reload_s < 0.5:
        raise Fail("its shot interval is shorter than its cooldown and a reload")
    manip("PlasmaArtillery_ProjectileWeaponDefinition.partialdef").update({
        "RoundsPerMinute": laserfx.rpm_for(round(60 * COOLDOWN_S)), "ReloadTime": round(reload_s * 10_000_000), "MaxCapacity": 1,
        "MaxAngleDeviation": 0.00175, "MaxAngleDeviationTime": 1_000_000, "DeviationResetTime": 6_000_000_000,
        "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ID["AmmoItem"]}], "Removed": []}})
    manip("PlasmaArtillery_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False,
                                                                                "OnShootingAudio": PRESS_SOUND, "OnReloadAudio": RELOAD_SOUND})
    manip("PlasmaArtillery_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ID["AmmoItem"]]}
    # its effects (tools/laserfx.py): the Plasma Cannon's, its shell and muzzle flash ORB_SCALE times as big, its explosion
    # drawn its own size (the plasma's pictures the Plasma Cannon's); each shot's kick with the flash (laserfx.recoil_blast)
    # and, a tank gun's fireball in green plasma (laserfx.cannon_blast), its light as big
    spec = laserfx.plasma_effects(COLOUR, ORB_CORE, ORB_SCALE)
    muzzle = spec["PlasmaMuzzle"]
    muzzle["emitters"].update(laserfx.recoil_blast(COLOUR, ORB_CORE, mouth=lay["bore"]))
    # (its own, more cinematic: laserfx.abrams_blast, after an M1A2 Abrams firing; the user: "like the abrams
    # cannon firing; just without the dust or smoke ... just the fire effect")
    muzzle["emitters"].update(laserfx.abrams_blast(COLOUR, ORB_CORE, FIREBALL))
    muzzle["once"] = round(max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in muzzle["emitters"].values()) + 0.05, 3)
    muzzle["light"] = dict(range=30.0 * FIREBALL, intensity=60.0, color=COLOUR, life=0.45) # (as long as its fireball holds)
    # (its shell's blast drawn all round: the game may turn it into an armor face, the user: "a little faint on armor")
    spec["PlasmaBlast"]["emitters"] = laserfx.all_round(spec["PlasmaBlast"]["emitters"])
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), spec,
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))
    laserfx.weapon_effects(manip("PlasmaArtillery_ProjectileWeaponEffectsDefinition.partialdef"), fx["PlasmaMuzzle"], 1 / every, muzzle["once"])

    # its durability (turretbase.emplacement_fragility: 3 direct rocket hits stop it, the user)
    manip("PlasmaArtillery_PowerableBlockDefinition.partialdef")["Fragility"] = emplacement_fragility(
        vanilla, put_def, S("fragility"), "PlasmaArtillery_Fragility.partialdef", "5m")
    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- the turret view: the game's camera table gives it the 2.5 m turret's camera
    cams = read_json(vanilla / "System" / "Controller" / "CameraSystem.def")
    if cams["$Value"]["Guid"] != CAMERA_SYSTEM:
        raise Fail("the game's camera system isn't where it was (System/Controller/CameraSystem.def)")
    prefabs = cams["$Value"]["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the 2.5 m Rocket Turret's turning part any more")
    put_def("PlasmaArtillery_CameraSystem_Override.partialdef",
            override(CAMERA_SYSTEM, type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
            S("override:camera-system"))

    # ---- its rounds and ammo: the shell and its explosion (plasma_orb.py); one a shell; the game's rocket renamed (its icon
    # green), made at the Gearforge from the rocket's inputs and uranium ore
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    icons = read_json(rounds / "ProjectileGatling.def")["$Value"]
    prefab = plasma_orb.write_orb(vanilla, put_def, S, model_ids["ShellModel"], fx["PlasmaOrb"], stem="PlasmaArtilleryShellRound")
    blast = plasma_orb.write_blast(vanilla, put_def, S, fx["PlasmaBlast"], shell["blastRadiusM"], BLAST, HARDNESS, BLAST_SOUND,
                                   stem="PlasmaArtilleryBlast", group_name="LaserArtilleryMaterialGroup")
    # (marked as falling under gravity, the user's artillery arcs: the game itself never reads the mark, so its shells
    # still fly straight)
    plasma_orb.write_round(vanilla, put_def, ID["Round"], prefab, blast, {k: icons[k] for k in ("AmmoIcon", "AmmoHighlightIcon")},
                           shell["speedMps"], shell["rangeM"], DIRECT, HARDNESS, file="PlasmaArtilleryShell_ProjectileDefinition.def",
                           extra={"IsAffectedByBulletDrop": True})
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": shell["roundsPerItem"], "ProjectileDefinition": ID["Round"]})
    put_def("PlasmaArtilleryShell_AmmoDefinition.def", ammo_def, ID["Ammo"])
    item = read_json(vanilla / "Items" / "Ammo" / "Missile" / "RocketLauncherAmmo.def")
    if item["$Value"]["Guid"] != ROCKET:
        raise Fail("the game's rocket isn't where it was (Items/Ammo/Missile/RocketLauncherAmmo.def)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"],
                           "Description": "1 Shot For Plasma Artillery"})   # (one line in the Gearforge)
    put_def("PlasmaArtilleryShell.def", item, ID["AmmoItem"])
    ammo_recipe = read_json(vanilla / "Items" / "Ammo" / "Missile" / "RocketLauncherAmmoItemRecipeDefinition.def")
    if not any(o["Value"]["Item"] == ROCKET for o in ammo_recipe["$Value"]["Outputs"]):
        raise Fail("the game's rocket recipe isn't as it was (it makes no rocket)")
    ammo_recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    inputs = [dict(e["Value"]) for e in ammo_recipe["$Value"]["Inputs"]] + [{"Item": URANIUM_ORE, "Amount": URANIUM_PER_SHELL}]
    ammo_recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": e} for i, e in enumerate(inputs)]
    ammo_recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("PlasmaArtilleryShell_ItemRecipeDefinition.def", ammo_recipe, ID["AmmoRecipe"])
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def("PlasmaArtilleryShell_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def("PlasmaArtilleryShell_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][ROCKET])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("PlasmaArtilleryShell_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))
    if ID["AmmoRecipe"] not in write_ammo_tab(vanilla):
        raise Fail("the shell's recipe isn't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")

    # ---- cost and weight: TIMES the 2.5 m Rocket Turret's (its recipe mix and build time; its mass from its density's curve
    # and its collision's cells)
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
              "$Value": {"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), tech_parts("plasma", "large"), lambda p: S("recipe:part:" + p)),
                         "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}}
    put_def("PlasmaArtillery_RecipeDefinition.def", {**recipe, "$Value": scale_recipe(recipe["$Value"], "large")}, ID["Recipe"])
    n = lay["cells"]
    k = (TIMES * turret_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    density = {"$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
               "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
               "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(k, 4)}}
    put_def("PlasmaArtillery_Density.def", density, ID["Density"])

    group = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
             "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
             "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": ORDER,
                        "Subcategories": [{"Key": S("group:subcategory"), "Value": TURRET_SUBCATEGORY}], "BlockKinds": []}}
    put_def("PlasmaArtilleryBlockGroupDefinition.def", group, ID["Group"])
    kind = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
            "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Kind"], "Name": NAME,
                       "Description": weapon_description(shell["rangeM"], AMMO_NAME),
                       "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}
    put_def("PlasmaArtilleryBlockKindDefinition.def", kind, ID["Kind"])
    lightless.write(assets, "PlasmaArtillery", LIGHTLESS_NAME, "plasma-artillery-lightless:",
                    overrides={"PlasmaArtillery_S1Glow.model": {GLOW: "PaintedMetalDarker"}})
    print(f"{NAME} written: {assets} (block {ID['Powerable']}): {n} cells -> {mass_of(n, k):.0f} kg ({TIMES} x the 2.5 m Rocket Turret's "
          f"{turret_mass:.0f}); aims {max(lay['min_elevation'], LOWEST_AIM)} to {lay['max_elevation']} degrees; a shell every {every:g} s "
          f"({COOLDOWN_S:g} s + a {reload_s:g} s reload), {shell['speedMps']} m/s to {shell['rangeM']} m, {DIRECT:g} to a block it strikes, "
          f"{BLAST:g} in its {shell['blastRadiusM']} m explosion; a kick and a fireball each shot")


# the lightless one (/12-01, the user; tools/lightless.py): its glass barrel and glowing rings and coils in its
# paintable armor, its housing's glowing trims dark metal, its oculus as it is; cycled to in its build-menu card
LIGHTLESS_NAME = "Plasma Artillery Lightless (Future Tech)"


if __name__ == "__main__":
    run_main(main)
