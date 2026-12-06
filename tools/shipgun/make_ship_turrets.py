#!/usr/bin/env python3
"""Writes the L.A.S.E.R ship guns (sdkmod/LASER/Assets/<stem>) next to their forged models.

the user, with photos of a battleship's main guns firing: "lets do a 10m "Cruiser Turret" and a 15m "Battleship Turret"
done to look like Tri-barrel ship guns", "as well as do a new kinetic explosion effect based on the ship guns firing and the existing
abrams tank firing effect we did, so the muzzle effect and the explosion look nice for the ship guns"; "each barrel from left to
right can fire one after the other with a 0.75 break between each shot, so once per reload it can fire 3 shots, one shot from each
barrel"; no scripts, as the rest of Future Tech.
- cruiser: the Cruiser Turret, 10 x 5 x 10 m; battleship: the Battleship Turret, 15 x 7.5 x 15 m (tools/shipgun/forge_ship_turret.py:
  the Plasma Artillery's base and the Dual Heavy Photon Autocannon's barrels, M times as big, a battleship's gunhouse and its three
  guns side by side);
- each as the mod's other turrets: the game's 2.5 m Rocket Turret underneath (its definitions copied, ids swapped: targeting,
  the turret view, ammo through the large conveyor port under its plinth), the game's access terminal in its plinth's front,
  mounted by its underside only; an oculus in each bell, spinning only while it fires; its glowing coils in its light menu's
  colour, drawn in the block's paint; a lightless copy in its build-menu card (tools/lightless.py);
- its shells: three a load, a shell every 1.5 s from its guns left to right (Barrel1 to Barrel3), then its reload (since
  all three turrets fire as the Super-Heavy: a shell every 1.5 s at 150 m/s; an ammo item is a whole load, so the HUD
  reads 3/3, not 3/1: the HUD's second number is the rounds an item holds); a kinetic shell flying straight (the game's rocket under another name, its round the rocket's entity with a hot shell's look), bursting
  in a big explosion where it strikes and stopping there; made in the Gearforge's Future Tech Ammo tab;
- its effects (laserfx.ship_effects): each shot the barrel's flash and kick, the Abrams fireball in fire and the heavy brown smoke
  of a battleship's broadside; its explosion fire, a shock ring and a pall of smoke.

Usage:  blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- sdkmod/LASER/Assets/CruiserTurret --cruiser
        blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- sdkmod/LASER/Assets/BattleshipTurret --battleship
        blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- sdkmod/LASER/Assets/SuperHeavyTurret --superheavy
        blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/CruiserTurret
            --stem CruiserTurret_Shell --nucleus 0.50 --ball 0.25 --glow MandelbrotShell --picture --levels 4,2,1
            (the battleship's: 0.75, 0.38; the super-heavy's: 1.00, 0.50; its picture: make_mandelbrot_glow.py)
        python tools/shipgun/make_ship_turrets.py [--sdk "<Space Engineers 2 - Mod SDK folder>"] [cruiser|battleship ...]
            (after make_plasma_cannon.py: its plasma pictures are the Plasma Cannon's)
"""
import argparse
import colorsys
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plasma"))
from fttools import Fail, find_sdk, meta, projectile, put, read_json, read_text, ROOT, run_main, stable_id, straight, swap, to_json  # noqa: E402
from ftlight import light_copies  # noqa: E402  (its light menu's definitions)
from turretbase import light_menu, quiet_turret_audio  # noqa: E402
from turretbase import scale_recipe, emplacement_fragility, TECH, with_parts  # noqa: E402
from turretbase import (QUICK_TARGETING, LOWEST_AIM, AMMO_CONFIG, CAMERA_SYSTEM, DECAL_MATERIALS, FLOATING_CONFIG, GEARFORGE_OUT,  # noqa: E402
                        MIN_BLOCK_MASS, MORE_MATERIALS, PRESS_SOUND, ROCKET, TURRET, TURRET_SUBCATEGORY, URANIUM_ORE,
                        V as TURRET_IDS, added, block_space, by_guid, collision_cells, mass_of, material_unlock, override, type_of, vec,
                        weapon_description, write_ammo_tab)
from ftblock import GLOW_STRENGTH, MATERIAL_SOURCES, glow_material, look_child, srgb_of, static_child, undrawn, write_orb as write_eye  # noqa: E402
from ftpng import read_png, write_png  # noqa: E402
import ftglow  # noqa: E402
import laserfx  # noqa: E402
import lightless  # noqa: E402
import paint  # noqa: E402
import plasma_orb  # noqa: E402
from ftmandel import MANDEL, mandelbrot_glow  # noqa: E402  (the oculi's picture glow, shared with the plasma guns' bowls)

TURRETS = {
    # (fire: their own shots, tools/audio/cut_howitzer.py and mix_ship_shot.py; power: the artillery's 725 twice and three times; cost and weight: the artillery's 6 x the 2.5 m Rocket Turret's, times its
    # size squared; its shells' numbers: design/sheets/projectiles.json)
    "cruiser": dict(stem="CruiserTurret", ns="cruiser-turret", name="Cruiser Turret (Future Tech)", ammo="Cruiser Shell (Future Tech)",
                    layout="cruiser.json", fire="event:/LASER/CruiserFire", size=10.0, power=1450, times=24, order=13, shell="cruiser_shell", direct=1000.0, blast_damage=1000.0,
                    reload=6.0, fireball=2.0, blast=9.0, shell_model=(0.50, 0.25), inputs=2, uranium=8, parts=8,
                    targeting=dict(QUICK_TARGETING, AzimuthSpeed=70, ElevationSpeed=50)),
    "battleship": dict(stem="BattleshipTurret", ns="battleship-turret", name="Battleship Turret (Future Tech)", ammo="Battleship Shell (Future Tech)",
                       layout="battleship.json", fire="event:/LASER/BattleshipFire", size=15.0, power=2175, times=54, order=14, shell="battleship_shell", direct=3000.0, blast_damage=3000.0,
                       reload=8.0, fireball=3.0, blast=13.0, shell_model=(0.75, 0.38), inputs=3, uranium=12, parts=12,
                       targeting=dict(QUICK_TARGETING, AzimuthSpeed=50, ElevationSpeed=35)),
    # the Super-Heavy Turret (the user: "a 20m "Super-Heavy Turret"... 4 barrels done like the 15m Battleship turret, it
    # can use the same shot sound, muzzle effect and explosion effects as the 15m battleship turret ... fire in sequence ... a much
    # large explosion radius ... similar to the 2.5m warhead explosion radius; and a much slower shot projectile speed of around
    # 150m/s"): the Battleship's shot and effects, its blast the game's 2.5 m warhead's 18 m, its shells 150 m/s
    "superheavy": dict(stem="SuperHeavyTurret", ns="super-heavy-turret", name="Super-Heavy Turret (Future Tech)", ammo="Super-Heavy Shell (Future Tech)",
                       layout="superheavy.json", fire="event:/LASER/SuperHeavyFire", size=20.0, power=2900, times=96, order=15, shell="superheavy_shell",
                       direct=5000.0, blast_damage=5000.0, reload=10.0, fireball=3.0, blast=18.0, shell_model=(1.00, 0.50), inputs=4, uranium=16, parts=16,
                       targeting=dict(QUICK_TARGETING, AzimuthSpeed=40, ElevationSpeed=28)),
}
COLOUR = (1.0, 0.50, 0.12)           # its coils' glow and its light menu's start: amber
GLOW = "PlasmaGlow"                  # its glow's slot (the forge's)
SHOT_TICKS = 90 # a shell every 90 ticks: 1.5 s (the Super-Heavy's, the user: "1.5 seconds per
                                     # shot in its step"; the Cruiser and Battleship too: "the same fire rate, and slow
                                     # projectile speed like the 20m super heavy turret"; they had a shell every 0.75 s)
LOAD = 3                             # shells a load: one from each gun (the Cruiser's two, the Super-Heavy's four: LOADS)
LOADS = {"cruiser": 2, "superheavy": 4} # (the Cruiser two guns, the user: "give the 10m cruiser gun 2 barrels instead of 3")
HARDNESS = 10                        # the hardest terrain its shells dig into
BLAST_SOUND = "event:/LASER/PlasmaBlast"   # (the mod's own explosion sound: the game's leaves explosions silent after 31)
RELOAD_SOUND = "event:/SFX/Weapons/RocketLauncherBlock/RocketLauncherBlockReload"   # (the 7.5 m Rocket Turret's)
# no precise meshes on the turning parts (the user: "the 10m, 15m and 20m turrets don't have proper collision on their
# turret heads, or barrels, projectiles can go right through them"): the game bakes a block's precise mesh once, its turning parts
# pointing ahead (RuntimeBakedBlockPreciseCollidersComponent through the ConditionalSubParts), and a round must meet that as well
# as the block's collision (BlockPhysicsUtils.RaycastBlockPrecisely), so rounds passed through a head turned aside. The base keeps
# its own (with none at all no mount points were made, GeneratedBlockDataLoader, and nothing could be placed:).
PRECISELESS = ("s1", "s2", "s2glow", "eye", "shell")   # (the base keeps its own: its mount points are made from it; its hit
#   drum, forge_ship_turret.base_parts, stands in for the head)
EYE_SPIN = (720, 720, 720, 240)      # its oculi's spin while it fires (the other guns')
# the Super-Heavy's oculi (the user: "Mandelbrot Set Video 2" by Aokoroko, Wikimedia Commons, CC0, "into moving
# sub-part that spins inside the barrel like the oculus did"): forge_ship_turret.py's ball, its front glowing in MANDEL, a
# material of its own: the turrets' glow all over, drawn in the block's paint, its mask's glow the picture
# (make_mandelbrot_glow.py), so the picture's dark stays dark whatever the paint; spinning as the oculi do (EYE_SPIN)
# the shells (the same day, the user: "use that video as well to make a new plasma orb effect ... as well as make the projectile
# larger, so it is easier to see"): an orb 0.85 times the bore's radius (the plain nucleus a third of that before), the
# Mandelbrot set on its six sides in the video's own colours (a shell takes no paint), glowing SHELL_STRENGTH (low enough that
# its blue and yellow stay theirs: the game's glows go white at 80); its collision half as big
SHELL_GLOW = "MandelbrotShell"
SHELL_PICTURE = ROOT / "assets" / "textures" / "mandelbrot_shell.png"
SHELL_STRENGTH = 24
SHELL_LODS = 3                        # (its detail levels: the SDK wants three of a shell this big, forge_plasma_orb --levels 4,2,1)
AMMO_HUE = 28 / 360                  # its shells' icon: the rocket magazine's, orange
V = dict(TURRET_IDS)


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


def tint_ammo(rgba):
    """The rocket magazine's icon in hot orange: its greys a warm white, anything coloured orange."""
    r, g, b, a = rgba
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    out = (min(1.0, v * 1.12), v * 0.95, v * 0.80) if s < 0.15 else colorsys.hsv_to_rgb(AMMO_HUE, max(s, 0.65), min(1.0, v * 1.15))
    return tuple(round(c * 255) for c in out) + (a,)


def make(key, vanilla):
    t = TURRETS[key]
    stem, name = t["stem"], t["name"]
    S = lambda n: stable_id(f"{t['ns']}:" + n)   # noqa: E731
    rt = vanilla / TURRET
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / stem
    layout_file = ROOT / "tools" / "shipgun" / t["layout"]
    if not (assets / f"{stem}_Base.fbx").exists() or not layout_file.exists():
        raise Fail(f"forge it first: blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- {assets} --{key}")
    if not (assets / f"{stem}_Shell_collision.gltf").exists():
        n, b = t["shell_model"]
        raise Fail(f"forge its shell first: blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- {assets} "
                   f"--stem {stem}_Shell --nucleus {n} --ball {b} --glow {SHELL_GLOW} --picture --levels 4,2,1")
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon").exists():
        raise Fail("its fire's pictures are the Plasma Cannon's: run tools/plasma/make_plasma_cannon.py first")
    lay = read_json(layout_file)
    shell = projectile(t["shell"])
    # an ammo item is a whole load (the user: "it shows 3/1 when they reload, lets make them show 3/3"): the HUD shows the
    # rounds loaded over the rounds an item holds (ProjectileWeaponBaseComponent.TryGetHudData: the ammo's Capacity), so an item holds
    # LOADS shells and a reload takes one (MaxCapacity 1); its weight and recipe LOADS times a shell's, so a shot costs as before
    load = LOADS.get(key, LOAD)
    if shell["blastRadiusM"] != t["blast"] or shell["roundsPerItem"] != load:
        raise Fail(f"the projectiles sheet's {t['shell']} isn't as the make script's (a {t['blast']} m blast, {load} shells an item)")
    models = {"BaseModel": (f"{stem}_Base", "base"), "S1Model": (f"{stem}_S1", "s1"), "S2Model": (f"{stem}_S2", "s2"),
              "S2GlowModel": (f"{stem}_S2Glow", "s2glow"), "EyeModel": (f"{stem}_Eye", "eye"),
              "FracturedModel": (f"{stem}_Fractured", "fractured"), "DeformedModel": (f"{stem}_Deformed", "deformed"),
              "ShellModel": (f"{stem}_Shell", "shell")}
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"),
              Glow=S("material:" + GLOW), ShellGlow=S("material:" + SHELL_GLOW), PaintGlow=S("paint:material:" + GLOW), GlowModelComp=S("glow:ModelComponent"), GlowComp=S("glow:Composite"),
              EyeModelComp=S("eye:ModelComponent"), EyeSpin=S("eye:Spin"), EyeComp=S("eye:Composite"),
              AmmoItem=S("ammo:Item"), Ammo=S("ammo:Ammo"), AmmoRecipe=S("AmmoRecipe"), Round=S("ammo:Projectile"), AmmoIcon=S("ammo:Icon"))
    meta(assets, ID["Folder"])

    def put_def(n, doc, guid):
        put(assets / n, to_json(doc))
        meta(assets / n, guid)

    # ---- its glow: hot orange, drawn in the block's paint
    glow_material(vanilla, assets, f"{stem}Glow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(COLOUR), GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    shared = paint.write(vanilla, assets)
    if not SHELL_PICTURE.exists():
        raise Fail("make the shells' picture first: blender --background --factory-startup --python tools/shipgun/make_mandelbrot_glow.py "
                   "-- <Mandelbrot_Set_Video_2.webm>")
    glow_material(vanilla, assets, f"{stem}ShellGlow", (S("shellglow:Image"), S("shellglow:Texture"), ID["ShellGlow"]), (255, 255, 255),
                  SHELL_STRENGTH, read_png(SHELL_PICTURE))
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
    if lay.get("oculus") in ("mandelbrot", "bowl"):   # (the Super-Heavy's ball, the Battleship's bowl: the same picture)
        ids[MANDEL] = mandelbrot_glow(vanilla, assets, stem, S)
    for s_ in MATERIAL_SOURCES:
        for m in read_json(vanilla / s_)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in {**MORE_MATERIALS, **DECAL_MATERIALS}.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for mk, (mstem, kind) in models.items():
        used = {str(i): [SHELL_GLOW] for i in range(SHELL_LODS)} if kind == "shell" else lay["materials"][kind]
        if any(not m for m in used.values()):
            raise Fail(f"the forged {kind} model has an empty level (the game's renderer asserts on one): forge it again")
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            ref = ID["ShellGlow"] if kind == "shell" else ids.get(n) or ids.get(base)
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
        meta(f, model_ids[mk], None if kind == "shell" else material_unlock(lay, kind))

    # ---- its shells' icon: the rocket magazine's, orange
    w, h, px = read_png(vanilla / "CharacterTools" / "RocketLauncher" / "RocketLauncher_Magazine_Icon.png")
    write_png(assets / f"{stem}Shell_Icon.png", w, h, [tint_ammo(p) for p in px])
    meta(assets / f"{stem}Shell_Icon.png", ID["AmmoIcon"])

    # ---- the definitions: the turret's, ids swapped
    icon = files[f"{stem}_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in models and k != "Icon"}
    mapping[V["Icon"]] = icon
    for mk in models:
        if mk in V:
            mapping[V[mk]] = model_ids[mk]
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / s_), mapping)), k) for folder, s_, dst, k in copies(stem)}
    quiet_turret_audio(docs)
    for l_folder, l_src, l_dst, l_key in light_copies(stem):   # (its light menu: its coils follow it)
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    light_menu(vanilla, docs, stem, ID, model_ids, COLOUR, assets)

    def manip(n):
        d = docs[n][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    p = manip(f"{stem}_PowerableBlockDefinition.partialdef")
    p.update({"UIData": {"Name": name, "Icon": "{G}" + icon}, "Recipe": ID["Recipe"], "Density": ID["Density"], "BlockKind": ID["Kind"],
              "DisplaySizeOverride": t["size"], "ConsumedResource": {"Amount": t["power"]},
              "MountPointGeneratorSettings": {"Directions": "Up, Down"}})   # (its underside, and its top port's face: forge_ship_turret MOUNT_Z)

    # its model and dummies: a Barrel dummy at each gun's muzzle, left to right (the game fires them in turn), its effects' at its
    # stand, its elevation axis, the large port's and the terminal's; build stages
    bm = manip(f"{stem}_BlockModelDefinition.partialdef")
    bm.update({"Model": "{G}" + model_ids["BaseModel"], "FractureModel": "{G}" + model_ids["FracturedModel"],
               "DamagedModel": "{G}" + model_ids["DeformedModel"]})
    turret_dummies = {c["Value"]["Name"]: c["Value"] for c in read_json(rt / "RocketTurret250_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["Dummies"]["Changed"]}
    big_model = read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    big = {c["Value"]["Name"]: c["Value"] for c in big_model["Dummies"]["Changed"]}
    pivot, ahead, tx, ty, tz = lay["pivot"], lay["trunnion"], *lay["terminal"]
    tw, th = lay["terminal_size"]
    barrels = sorted(lay["barrels"], key=lambda b: b[0])   # (left to right: -x is the gunner's left)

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
    def top_port():
        """The top port (the user: "the large conveyor points on the top of the turret housing like we did for the
        5m artillery"): the turret's large port dummy facing up, just under its face (the artillery's top port's way)."""
        d = moved(big["Conveyor"], tuple(lay["top_port"]), fracture=lay["top_port_piece"], section="ConveyorTop01")
        d["Name"] = "ConveyorTop"
        d["Transform"]["Transform"]["Orientation"] = {"X": 0.70710677, "Y": 0, "Z": 0, "W": 0.70710677}
        d["Transform"]["EulerHint"] = {"X": 90, "Y": 0, "Z": 0}
        return d
    dummies = [
        moved(turret_dummies["Subpart"], (0, 0, 0)),
        moved(turret_dummies["ParticleEffects"], (0, 0, lay["azimuth"])),
        *[moved(turret_dummies["Barrel1"], tuple(b), nm=f"Barrel{i + 1}", scale=(0.1, 0.1, 0.5)) for i, b in enumerate(barrels)],
        moved(big["Conveyor"], tuple(lay["conveyor"]), fracture=lay["port_piece"], section="ConveyorBottom01"),
        top_port(),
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
    from ftblock import LATE, METAL, PAINTED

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
    hide = sorted({x for k in ("base", "fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})   # (the base's: its hit drum)
    cs["MeshPartsToHideWhenActive"] = {"$DeltaEncoded": True, "Keys": [S("hide:" + x) for x in hide],
                                       "Changed": [{"Kind": "Insert", "Index": i, "Value": x} for i, x in enumerate(hide)], "Removed": []}

    # ---- the turning parts: the gunhouse (S1); the guns (S2) on their elevation axis; the guns' children: their glow (still) and
    # an oculus in each bell (spinning while it fires), all drawn in the block's paint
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
    first = write_eye(vanilla, assets, {"eye": lay["eyes"][0], "eye_axis": lay["eye_axis"]}, model_ids["EyeModel"], ID,
                      stem=f"{stem}Eye", name="Eye0", place="eye", keys=("EyeModelComp", "EyeSpin", "EyeComp"), spin=EYE_SPIN)
    put_def(f"{stem}Eye_ModelComponentDefinition.def", paint.block_model(vanilla, ID["EyeModelComp"], "{G}" + model_ids["EyeModel"]), ID["EyeModelComp"])
    put_def(f"{stem}Eye_Composite.def", paint.follow(read_json(assets / f"{stem}Eye_Composite.def"), ID["EyeModelComp"]), ID["EyeComp"])
    children = []

    def at(child, place):
        for ob in child["ObjectBuilders"]:
            v = ob.get("Value")
            if isinstance(v, dict) and v.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
                v["TransformWithEulerHint"]["Transform"]["Position"] = vec(*place)
        return child
    for i, place in enumerate(lay["eyes"]):
        e = json.loads(json.dumps(first))
        e.update({"$ObjectId": 6 + i, "DebugName": f"Eye{i}"})   # (the head 0, its glow 2, its painted looks 4 and 5)
        children.append({"Key": S(f"eye:child:{i}"), "Value": at(e, place)})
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
    reach = shell["rangeM"]
    manip(f"{stem}_DirectControlConvergeTargetingDefinition.def").update(
        {"CameraAdditionalOffset": block_space((0, ahead, pivot)), "MaxConvergenceDistance": reach + 5})

    # its targeting: up as far as its guns tip, down to its horizon, as far as its shells reach; slow to turn (a heavy turret)
    manip(f"{stem}_AutoTargetingDefinition.partialdef").update(
        {"MinElevation": max(lay["min_elevation"], LOWEST_AIM), "MaxElevation": lay["max_elevation"], **t["targeting"], "MaxEngagementRange": reach})
    # its weapon: its shells where the Rocket Turret took rockets, LOAD a load, a shell every SHOT_TICKS ticks from its guns in turn
    # (left to right), then its reload; the Plasma Cannon's spread of 0.2 degrees
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    ticks = SHOT_TICKS
    if len(lay["barrels"]) != LOADS.get(key, LOAD):
        raise Fail(f"{name}: {len(lay['barrels'])} guns forged, {LOADS.get(key, LOAD)} shells a load: forge it again")
    rate = laserfx.rpm_for(ticks)
    if laserfx.shot_ticks(rate) != ticks:
        raise Fail(f"{rate} rounds a minute isn't a shot every {ticks} ticks")
    manip(f"{stem}_ProjectileWeaponDefinition.partialdef").update({
        "RoundsPerMinute": rate, "ReloadTime": round(t["reload"] * 10_000_000), "MaxCapacity": 1,   # (one item a reload: a whole load)
        "MaxAngleDeviation": 0.00175, "MaxAngleDeviationTime": 1_000_000, "DeviationResetTime": 6_000_000_000,
        "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ID["AmmoItem"]}], "Removed": []}})
    manip(f"{stem}_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ID["AmmoItem"]]}
    manip(f"{stem}_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": t["fire"], "FireAudioIsLooped": False,
                                                                       "OnShootingAudio": PRESS_SOUND, "OnReloadAudio": RELOAD_SOUND})
    # its effects (laserfx.ship_effects); its explosion drawn all round (the game may turn it into an armour face)
    spec = laserfx.ship_effects(t["fireball"], lay["bore"], t["blast"], orb=t["shell_model"][0])
    spec["ShipBlast"]["emitters"] = laserfx.all_round(spec["ShipBlast"]["emitters"])
    spec = {f"{stem}Fx{k[4:]}": v for k, v in spec.items()}   # (ShipMuzzle -> <stem>FxMuzzle: each turret's own; not <stem>Shell: its ammo item's)
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda k: S("fx:" + k), spec,
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))
    shots = 60 / ticks
    laserfx.weapon_effects(manip(f"{stem}_ProjectileWeaponEffectsDefinition.partialdef"), fx[f"{stem}FxMuzzle"], shots, spec[f"{stem}FxMuzzle"]["once"])

    # its durability (turretbase.emplacement_fragility: the 5 m emplacements' health a kilogram: it weighs many times theirs)
    manip(f"{stem}_PowerableBlockDefinition.partialdef")["Fragility"] = emplacement_fragility(
        vanilla, put_def, S("fragility"), f"{stem}_Fragility.partialdef", key)
    for dst, (doc, k) in docs.items():
        put_def(dst, doc, ID[k])

    # ---- the turret view: the game's camera table gives the guns the 2.5 m turret's camera
    cams = read_json(vanilla / "System" / "Controller" / "CameraSystem.def")
    if cams["$Value"]["Guid"] != CAMERA_SYSTEM:
        raise Fail("the game's camera system isn't where it was (System/Controller/CameraSystem.def)")
    prefabs = cams["$Value"]["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the 2.5 m Rocket Turret's turning part any more")
    put_def(f"{stem}_CameraSystem_Override.partialdef",
            override(CAMERA_SYSTEM, type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
            S("override:camera-system"))

    # ---- its shells: the round (plasma_orb.py's: the rocket's entity, our model and look), its explosion, its ammo and item (the
    # game's rocket renamed, its icon orange), made at the Gearforge from the rocket's inputs times inputs and uranium ore
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    icons = read_json(rounds / "ProjectileGatling.def")["$Value"]
    prefab = plasma_orb.write_orb(vanilla, put_def, S, model_ids["ShellModel"], fx[f"{stem}FxShell"], stem=f"{stem}ShellRound")
    blast = plasma_orb.write_blast(vanilla, put_def, S, fx[f"{stem}FxBlast"], shell["blastRadiusM"], t["blast_damage"], HARDNESS, BLAST_SOUND,
                                   stem=f"{stem}Blast", group_name=f"Laser{stem}MaterialGroup")
    # (marked as falling under gravity, the user's artillery arcs: the game itself never reads the mark, so its shells
    # still fly straight)
    plasma_orb.write_round(vanilla, put_def, ID["Round"], prefab, blast, {k: icons[k] for k in ("AmmoIcon", "AmmoHighlightIcon")},
                           shell["speedMps"], shell["rangeM"], t["direct"], HARDNESS, file=f"{stem}Shell_ProjectileDefinition.def",
                           extra={"IsAffectedByBulletDrop": True})
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": shell["roundsPerItem"], "ProjectileDefinition": ID["Round"]})
    put_def(f"{stem}Shell_AmmoDefinition.def", ammo_def, ID["Ammo"])
    item = read_json(vanilla / "Items" / "Ammo" / "Missile" / "RocketLauncherAmmo.def")
    if item["$Value"]["Guid"] != ROCKET:
        raise Fail("the game's rocket isn't where it was (Items/Ammo/Missile/RocketLauncherAmmo.def)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": t["ammo"], "Icon": "{G}" + ID["AmmoIcon"],
                           "MassPerUnit": item["$Value"]["MassPerUnit"] * load,
                           "Description": f"{load} Shots For {name.replace(' (Future Tech)', '')}"})
    put_def(f"{stem}Shell.def", item, ID["AmmoItem"])
    ammo_recipe = read_json(vanilla / "Items" / "Ammo" / "Missile" / "RocketLauncherAmmoItemRecipeDefinition.def")
    if not any(o["Value"]["Item"] == ROCKET for o in ammo_recipe["$Value"]["Outputs"]):
        raise Fail("the game's rocket recipe isn't as it was (it makes no rocket)")
    ammo_recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    inputs = [dict(e["Value"], Amount=e["Value"]["Amount"] * t["inputs"] * load) for e in ammo_recipe["$Value"]["Inputs"]] +         [{"Item": URANIUM_ORE, "Amount": t["uranium"] * load}]
    ammo_recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": e} for i, e in enumerate(inputs)]
    ammo_recipe["$Value"]["TimeToConvert"] = ammo_recipe["$Value"]["TimeToConvert"] * load   # (a shell's time as before)
    ammo_recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def(f"{stem}Shell_ItemRecipeDefinition.def", ammo_recipe, ID["AmmoRecipe"])
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def(f"{stem}Shell_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def(f"{stem}Shell_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][ROCKET])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def(f"{stem}Shell_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))
    if ID["AmmoRecipe"] not in write_ammo_tab(vanilla):
        raise Fail(f"{t['ammo']}'s recipe isn't among the Gearforge ammo tab's (turretbase.AMMO_RECIPES)")

    # ---- cost and weight: times the 2.5 m Rocket Turret's, the plasma guns' advanced parts (their coils), the big guns' scale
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
        "$Value": scale_recipe({"Guid": ID["Recipe"],
                                "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), [(p, t["parts"]) for p in TECH["plasma"]],
                                                            lambda q: S("recipe:part:" + q)),
                                "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}, "large")}, ID["Recipe"])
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
        "$Value": {"Guid": ID["Kind"], "Name": name, "Description": weapon_description(reach, t["ammo"]),
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    lightless.write(assets, stem, name.replace(" (Future Tech)", " Lightless (Future Tech)"), t["ns"] + "-lightless:")
    print(f"{name} written: {assets} (block {ID['Powerable']}): {n} cells -> {mass_of(n, dk):.0f} kg (the 2.5 m Rocket Turret's "
          f"{turret_mass:.0f} x {t['times']}); aims {max(lay['min_elevation'], LOWEST_AIM)} to {lay['max_elevation']} degrees, {reach} m; "
          f"{LOADS.get(key, LOAD)} shells a load (an item), one every {SHOT_TICKS / 60:g} s from its guns left to right, {t['reload']:g} s to reload; "
          f"{shell['speedMps']} m/s, {t['direct']:g} to a block it strikes, {t['blast_damage']:g} in its {shell['blastRadiusM']} m explosion; "
          f"{t['power']} power")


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
