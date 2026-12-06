#!/usr/bin/env python3
"""Writes the L.A.S.E.R Laser Gatling's Mod SDK content (sdkmod/LASER/Assets/LaserGatling) next to its forged models.

A copy of the user's Point Defense Turret (tools/turret/make_pd_turret.py there; the game's 1.5 m Interior Turret with its
own ids underneath) made over as a small laser gatling (the user: "make a copy of the point defense gun, then
redo it as a small laser gatling and add that into the L.A.S.E.R turrets ... with projectiles that flash like blue photons
out of the barrel"). No scripts:
- it aims as that turret does: rockets and meteors first, 300 degrees a second, out to RANGE m, level to straight up;
- it fires full auto, a photon every SHOT_TICKS of the game's 60 Hz ticks: the game's hitscan, each shot's damage so it does
  the Point Defense Turret's a second; no tracer, no bullet holes, no terrain cut;
- the photons are the game's own particles (tools/laserfx.py): each shot's muzzle effect a bolt of blue light along the
  shot, all of it at once, flashing and gone, cut where it strikes (till then a photon flew out at 700 m/s, and
  what took it away beyond its hit darkened smoke and fire there); there a blue flash and sparks, with the game's sound for
  what it struck;
- its emitters spin while it fires (the 6 m Gatling Turret's barrels' part), each firing as it comes round to the top, where its
  shots leave (the user: "fires out of the center of all the barrels"); its glowing parts always blue;
- its shot's sound the mod's own (tools/audio/make_shot.py); its barrels' spin the Interior Turret's;
- it fires Laser Cells: CLIP shots each, in the Gearforge's Ammo tab with the other L.A.S.E.R ammo, at half a Gatling box's
  cost; it costs twice the Interior Turret's parts.

Usage: forge it first,
    blender --background --factory-startup --python tools/gatling/forge_laser_gatling.py -- sdkmod/LASER/Assets/LaserGatling
then
    python tools/gatling/make_laser_gatling.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import colorsys
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plasma"))
from fttools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from ftlight import LIGHT_IDS, light_copies  # noqa: E402  (its light menu)
from turretbase import light_menu, quiet_turret_audio  # noqa: E402  (no idle hum or turning sound: footsteps heard)
from turretbase import scale_recipe # noqa: E402 (the weapons' costs scaled by size)
from turretbase import (MORE_MATERIALS, added, block_space, by_guid, collision_cells, mass_of, material_unlock,  # noqa: E402
                        override, type_of, vec, weapon_description, write_ammo_tab)
from turretbase import AMMO_TECH, tech_parts, with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from ftblock import GLOW_STRENGTH, glow_material, srgb_of  # noqa: E402
from ftpng import read_png, write_png  # noqa: E402
import laserfx  # noqa: E402
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402  (its glow in its paint colour)
import plasma_orb  # noqa: E402  (its flying rounds)

S = lambda name: stable_id("laser-gatling:" + name)   # noqa: E731  (the turret's ids)
NAME = "CIWS (Future Tech)" # (the Laser Gatling before, then Laser CIWS, the user: "just CIWS")
TURRET = "Blocks/InteriorTurret/150"
GATLING = "Blocks/GatlingTurret/600"
ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / "LaserGatling"
CAMERA_SYSTEM = "System/Controller/CameraSystem.def"
SHOT_TICKS = 3 # (the user's damage table: 20 a second; 2 before) a photon every 2 ticks: 30 a second (15 before, the user: "25 rounds per second";
#                                        the game fires on whole ticks, the user chose 30), each photon half as strong
RATE = laserfx.rpm_for(SHOT_TICKS)     # rounds a minute (the middle of those that give it)
SHOTS = 60 / SHOT_TICKS                # a second, in fact
RANGE = 400                            # m: its reach and its targets'
BLOCK_DAMAGE = 40 # a photon's damage to blocks (later, the user: "make the CIWS do 40 damage per
#                                        shot to blocks"; the game's gatling round does 34; 22 before: "lets do 22 damage then so
#                                        heavy armor takes some damage", its flat 20 leaving 2; 13.6 before that). Its own: the fixed laser
#                                        gatlings' Photon Cells keep theirs (fixed/photon_cell.py)
GATLING_BLOCK = 34                     # (the game's gatling round's, its damage to blocks: the rest of its damage scaled alike)
DAMAGE_EACH = round(BLOCK_DAMAGE / GATLING_BLOCK, 4)   # a photon's damage, times the gatling round's
# point defense: fast tracking, quick to fire once aimed, a hair of spread
TARGETING = {"AzimuthSpeed": 300, "ElevationSpeed": 300, "MinElevation": 0, "MaxElevation": 90, "MaxEngagementRange": RANGE,
             "ShootDelayOnTargetAlign": 1000000}
# (VisualsPerRound is also the rounds each shot spends: one)
WEAPON = {"RoundsPerMinute": RATE, "VisualsPerRound": 1, "MaxAngleDeviation": 0.0035, "FilterGrid": True}
SPIN = (2700, 5400, 675) # (25% slower than 3600, 7200, 900, the user) its emitters' spin (degrees a second), up to it in half a second and down again in four:
# the game's most (the user: "spin faster when its shoots"; 1000, 4000, 360
#                                        till then). (Not in step with its shots: the game starts it at a random angle.)
COST = 2                               # its parts: the Interior Turret's, times this (as the Point Defense Turret)
POWER = 100 # what it draws (the user: "make the CIWS use 100 power")
COLOUR = (0.156, 0.352, 1.0)           # its photons' and its glow's blue (linear; the Ion Cannon's)
CORE = (0.75, 0.86, 1.0)               # the photons' white-hot middle
GLOW = "EmissiveWhite"                 # its glowing parts' slot (the forge's)
# its rounds (the user: "more like the red glowing bullet projectiles in the C-RAM video... the CIWS just won't
# fire beams"; till then each shot was the game's hitscan with a blue bolt drawn along it, cut at the hit by its negative
# twin, and with many CIWS firing the game dropped some hits' twins, so bolts showed through what they struck): they fly,
# the Plasma Cannon's orb's way (tools/plasma/plasma_orb.py, the fixed gatlings' photon_cell.py), each a red tracer bolt
# behind it (laserfx.tracer_round_effects), gone where it strikes; the same damage and push a shot
TRACER_RED = (1.0, 0.045, 0.015)       # the tracers' red (linear) and their hot middle
TRACER_CORE = (1.0, 0.42, 0.25)
TRACER = 5.0                           # m: a tracer's bolt, all behind its round (6 at 800 m/s)
SPEED = 228.0 # m/s (190 x 1.2, the user: "20% faster"; 800 before evening, the user: "190m/s should be on target while still
#                                        having a visible tracer")
IMPULSE = 10                           # its push (N s): the game's gatling round's
ROUND_STEM = "LaserGatling_Round"      # (the forged round: its red nucleus and collision ball)
ROUND_GLOW = "TracerGlow"
ROUND_FORGE = ("blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/LaserGatling "
               f"--stem {ROUND_STEM} --glow {ROUND_GLOW} --nucleus 0.012 --ball 0.04 --stretch 4")
FIRE_SOUND = "event:/LASER/CiwsFire" # its fire: a C-RAM's roar, looped while it fires (the user; PhotonFire once a
#   photon before): the game stops it as firing stops, its shooting sound being the Interior Turret's spin

# its ammo, Laser Cells: the Gatling Turret's ammo copied (item, recipe, ammo, round), half the box's weight and cost, CLIP
# photons each; the box's icon with its orange trim turned blue
AMMO_NAME = "CIWS Rounds (Future Tech)" # (Laser Cells before)
CLIP = 150                             # photons a cell: five seconds' fire
AMMO_DESCRIPTION = f"{CLIP} Shots For CIWS"   # (short: the Gearforge shows one line, about 45 letters)
GATLING_AMMO = "Items/Ammo/GatlingAmmoItem"                 # its item and recipe
GATLING_ICON = "Items/Ammo/GatlingAmmo/GatlingAmmo_Icon.png"
PROJECTILES = "Templates/BaseDefinitions/Projecticles"     # its ammo (AmmoGatling) and round (ProjectileGatling)
AMMO_ICON = "LaserGatlingAmmo_Icon.png"
AMMO_HUE = 0.61                        # (blue)
CONFIGS = "System/Configurations"
AMMO_CONFIG = "07ee91a5-d57d-420e-a5e2-7c912cc26120"        # the game's table of which ammo an item is
FLOATING_CONFIG = "f26ed8fd-6e7c-48ee-84ed-1d978040ae54"    # what each item looks like dropped
GEARFORGE = "Blocks/Gearforge/250"
GEARFORGE_OUT = "e5ae1e13-4966-4d98-a0bb-4bf891c6dc86"        # what its output may hold

# the definitions the copies start from (and their own ids' keys): the Interior Turret's, and the Gatling Turret's
# spinning barrels (S3)
V = dict(
    Binding="572a5d83-a92b-4699-938d-8600e630f282", ServerPrefab="5ac58356-45bf-4d3a-b082-5300d9c354fa",
    ServerComp="cdbf5f67-7033-47ee-94cd-cc160f2306e7", ClientPrefab="15d316aa-007d-4be5-bba7-8e11080cb34d",
    ClientComp="1f3feb26-1784-4eba-846b-28805552a77f", Powerable="4a92225e-2718-4eb6-91d5-7de23dc32853",
    BlockModel="8e7516ca-a7de-492c-bbb4-ae3b2d4a6ebc", Breakable="ae001dbb-10f1-4204-8ab6-baf36d2cc24f",
    Conditional="117222a4-544b-41fc-b187-f6c7904972d2", AutoTargeting="949149c1-4da6-41e1-ae6b-64c17db65ab0",
    Weapon="2e898629-1c70-40c5-a1de-2bf81c87d2fe", Inventory="edd8d126-1610-4f1e-82c7-60f310b17979",
    DirectControl="5d51d567-11e8-41d7-9c48-b8e2582296c5", Recipe="e4edcba2-e53c-496f-ae6f-d77112cdb0c9",
    S1Prefab="b1187711-74d0-48d8-858b-045a9419183c", S1Comp="a8cf2e6e-9f3a-4551-bf23-9e44369676a8",
    S1ModelComp="92fd66e6-1782-4b46-91a8-0d1b8f141f4b", S2ModelComp="38f02389-a3d3-43c3-b4ef-2f1b5c1db73c",
    S2Comp="1f9ee89f-e678-42c4-93b6-b3902988b849",
    S3Comp="0221b22b-9e07-4490-a895-15d46d166cbd", S3ModelComp="6860a419-fe05-4a27-9d55-29e7ec1a3179",
    S3Spin="1bc6bb2d-d14f-4112-9a94-697bbb89c721",
    Audio="4db7153d-5063-4b96-bbb6-933e3e0da1da", WeaponFx="5cb10b74-bacc-4aa1-87c6-689c5ee48404",
    TargetAudio="6da2f9dd-3430-4985-8547-56f76e46e168",
)
V.update(LIGHT_IDS)   # (the light's too: its light menu, turretbase.light_menu)
COPIES = [   # (folder, the game's file, ours, its id's key)
    (TURRET, "InteriorTurret150.partialdef", "LaserGatling.partialdef", "Binding"),
    (TURRET, "InteriorTurret150_Server.partialdef", "LaserGatling_Server.partialdef", "ServerPrefab"),
    (TURRET, "InteriorTurret150_ServerComposition.partialdef", "LaserGatling_ServerComposition.partialdef", "ServerComp"),
    (TURRET, "InteriorTurret150_Client.partialdef", "LaserGatling_Client.partialdef", "ClientPrefab"),
    (TURRET, "InteriorTurret150_ClientComposition.partialdef", "LaserGatling_ClientComposition.partialdef", "ClientComp"),
    (TURRET, "InteriorTurret150_GatlingTurretPowerableBlockDefinition.partialdef", "LaserGatling_PowerableBlockDefinition.partialdef", "Powerable"),
    (TURRET, "InteriorTurret150_BlockModelDefinition.partialdef", "LaserGatling_BlockModelDefinition.partialdef", "BlockModel"),
    (TURRET, "InteriorTurret150_BreakableBlockDefinition.partialdef", "LaserGatling_BreakableBlockDefinition.partialdef", "Breakable"),
    (TURRET, "InteriorTurret150_ConditionalSubPartsDefinition.partialdef", "LaserGatling_ConditionalSubPartsDefinition.partialdef", "Conditional"),
    (TURRET, "InteriorTurret150_GatlingTurret_AutoTargetingDefinition.partialdef", "LaserGatling_AutoTargetingDefinition.partialdef", "AutoTargeting"),
    (TURRET, "InteriorTurret150_GatlingTurret_ProjectileWeaponDefinition.partialdef", "LaserGatling_ProjectileWeaponDefinition.partialdef", "Weapon"),
    (TURRET, "InteriorTurret150_Gatling_InventoryDefinition.partialdef", "LaserGatling_InventoryDefinition.partialdef", "Inventory"),
    (TURRET, "InteriorTurret150_DirectControlConvergeTargetingDefinition - Copy.def", "LaserGatling_DirectControlConvergeTargetingDefinition.def", "DirectControl"),
    (TURRET, "InteriorTurret150_cubeBlockRecipeDefinition.partialdef", "LaserGatling_RecipeDefinition.partialdef", "Recipe"),
    (TURRET, "Subparts/InteriorTurret150S1.partialdef", "LaserGatlingS1.partialdef", "S1Prefab"),
    (TURRET, "Subparts/InteriorTurret150S1_Composite.partialdef", "LaserGatlingS1_Composite.partialdef", "S1Comp"),
    (TURRET, "Subparts/InteriorTurret150S1_ModelComponentDefinition.partialdef", "LaserGatlingS1_ModelComponentDefinition.partialdef", "S1ModelComp"),
    (TURRET, "Subparts/InteriorTurret150S2_ModelComponentDefinition.partialdef", "LaserGatlingS2_ModelComponentDefinition.partialdef", "S2ModelComp"),
    (TURRET, "Subparts/InteriorTurret_S2_CompositeDefinition.def", "LaserGatlingS2_CompositeDefinition.def", "S2Comp"),
    (TURRET, "InteriorTurret150_ProjectileWeaponAudioDefinition.partialdef", "LaserGatling_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    (TURRET, "InteriorTurret150_Client_AutoTargetingAudioDefinition.partialdef", "LaserGatling_AutoTargetingAudioDefinition.partialdef", "TargetAudio"),
    (TURRET, "InteriorTurret_Subpart_ProjectileWeaponEffectsDefinition.def", "LaserGatling_ProjectileWeaponEffectsDefinition.def", "WeaponFx"),
    (GATLING, "Subpart/Gatling600_S3.def", "LaserGatlingS3_CompositeDefinition.def", "S3Comp"),
    (GATLING, "Subpart/Gatling600_Subpart_S3_ModelComponentDefinition.def", "LaserGatlingS3_ModelComponentDefinition.def", "S3ModelComp"),
    (GATLING, "Subpart/Gatling600_Subpart_InfiniteRotationAnimationDefinition.def", "LaserGatlingS3_SpinDefinition.def", "S3Spin"),
]
MODELS = {   # our models: (file stem, the forge's kind, the copied definition and field naming the game's model)
    "Model": ("LaserGatling", "base"), "FracturedModel": ("LaserGatling_Fractured", "fractured"),
    "DeformedModel": ("LaserGatling_Deformed", "deformed"), "S1Model": ("LaserGatling_S1", "s1"),
    "S2Model": ("LaserGatling_S2", "s2"), "S3Model": ("LaserGatling_S3", "s3"),
}
MATERIAL_SOURCES = [TURRET + "/Models/NonFractured/InteriorTurret150.model", TURRET + "/Models/NonFractured/S1/InteriorTurret150_S1.model",
                    TURRET + "/Models/NonFractured/S2/InteriorTurret150_S2.model"]
PRECISELESS = ("s3",)   # (the barrels, a child of a child: the game would place their precise collider at the block's foot)
PAINTED, METAL = ("PaintedMetalColorable", "PaintedMetalDarker", "ConveyorsAtlas"), ("Chrome",)   # (its port: as the Interior Turret's)
LATE = (GLOW, "CameraLens", "CameraGlass", "AtlasDecal_Parts02", "AtlasDecal_Stickers01", "AtlasDecal_Stickers02", "AtlasDecal_Trims03")   # (put in halfway)
STAGE_MATERIALS = ("2a8225c1", "4050183d", "d5d7f641", "9f97552e", "857c023a", "0c3be477", "f49fee87", "851d4d6e")


def body(doc):
    v = doc["$Value"]
    return v["Manipulator"] if "Manipulator" in v else v


def keyed(keys, values):
    """A keyed list's delta: these entries, in order."""
    return {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Insert", "Index": i, "Value": v} for i, v in enumerate(values)],
            "Removed": []}


WRITTEN = set()   # (the definitions this make wrote: those of its shot's it no longer writes go)


def write_def(name, doc, guid):
    put(ASSETS / name, to_json(doc))
    meta(ASSETS / name, guid)
    WRITTEN.add(name)


def child_of(o, definition):
    """The child entity (in a prefab's hierarchy, at any depth) made from a composite."""
    if isinstance(o, dict):
        if o.get("Definition") == definition and "ObjectBuilders" in o:
            return o
        o = list(o.values())
    if isinstance(o, list):
        for x in o:
            c = child_of(x, definition)
            if c is not None:
                return c
    return None


def builders(entity, kind):
    """An entity's object builders of a type (by the end of its name)."""
    return [ob["Value"] for ob in entity["ObjectBuilders"] if isinstance(ob.get("Value"), dict) and ob["Value"].get("$Type", "").endswith(kind)]


SUBPART_TEMPLATE = "Templates/Blocks/Subparts/Subpart_Composite.def"   # (the ring's composite: the Interior Turret copies it)
OLD_PARTIALS = ("LaserGatlingS1_Composite.partialdef", "LaserGatlingS1_ModelComponentDefinition.partialdef",
                "LaserGatlingS2_ModelComponentDefinition.partialdef")


def painted_parts(vanilla: Path, docs: dict, ID: dict, model_ids: dict):
    """The turning parts (ring, ball, barrels) drawn in the block's paint, as the pistons' moving parts are, so their glow
    takes the paint colour (tools/paint.py): whole definitions in place of the Interior Turret's partial copies."""
    # the ring: the subpart template with the Interior Turret's changes (its model, its turning)
    s1 = docs.pop("LaserGatlingS1_Composite.partialdef")[0]
    base = read_json(vanilla / SUBPART_TEMPLATE)
    m, v = s1["$Value"]["Manipulator"], base["$Value"]
    delta = m.get("Components") or {}
    keys = [c["Key"] for c in v["Components"]]
    if s1["$Value"]["BaseDefinition"] != v["Guid"] or delta.get("Removed") or delta.get("Keys", [])[:len(keys)] != keys \
            or set(m) - {"Guid", "TagSlots", "Components"} or m.get("TagSlots", {}).get("RemovedKeys"):
        raise Fail("the Interior Turret's ring isn't the subpart template's copy it was (InteriorTurret150S1_Composite.partialdef)")
    for c in delta["Changed"]:
        if c["Kind"] == "Update":
            v["Components"][c["Index"]]["Value"].update(c["Value"])
        elif c["Kind"] == "Insert":
            v["Components"].insert(c["Index"], {"Key": delta["Keys"][c["Index"]], "Value": c["Value"]})
        else:
            raise Fail(f"the Interior Turret's ring changes its template in a way this doesn't know ({c['Kind']})")
    for s in m.get("TagSlots", {}).get("ModifiedKeys", []):
        v["TagSlots"] = [t for t in v["TagSlots"] if t["$Key"] != s["$Key"]] + [s]
    v["Guid"] = m["Guid"]
    docs["LaserGatlingS1_Composite.def"] = (paint.follow(base, ID["S1ModelComp"]), "S1Comp")
    # their models: the ring's and the ball's (the template's, no dummies of its own; the ball's view dummy), the barrels'
    template = read_json(vanilla / "Templates/BaseDefinitions/ModelComponentDefinition.def")["$Value"]
    s2 = docs.pop("LaserGatlingS2_ModelComponentDefinition.partialdef")[0]["$Value"]["Manipulator"]
    docs.pop("LaserGatlingS1_ModelComponentDefinition.partialdef")
    view = s2["Dummies"]
    if template["Dummies"] or view.get("Removed") or any(c["Kind"] != "Insert" for c in view["Changed"]):
        raise Fail("the Interior Turret's ball's dummies aren't as they were")
    view = [{"Key": view["Keys"][c["Index"]], "Value": c["Value"]} for c in view["Changed"]]
    s3 = docs["LaserGatlingS3_ModelComponentDefinition.def"][0]["$Value"]
    for part, dummies in (("S1", []), ("S2", view), ("S3", s3.get("Dummies") or [])):
        docs[f"LaserGatling{part}_ModelComponentDefinition.def"] = (
            paint.block_model(vanilla, ID[f"{part}ModelComp"], "{G}" + model_ids[f"{part}Model"], dummies), f"{part}ModelComp")
    for name, part in (("LaserGatlingS2_CompositeDefinition.def", "S2"), ("LaserGatlingS3_CompositeDefinition.def", "S3")):
        paint.follow(docs[name][0], ID[f"{part}ModelComp"])


def ammo_icon(vanilla: Path):
    """The ammo's icon: the game's Gatling Turret ammo box, its orange trim turned cyan."""
    w, h, px = read_png(vanilla / GATLING_ICON)
    out = []
    for r, g, b, a in px:
        hue, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s > 0.3 and (hue < 0.15 or hue > 0.95):
            hue = AMMO_HUE
        r2, g2, b2 = colorsys.hsv_to_rgb(hue, s, v)
        out.append((round(r2 * 255), round(g2 * 255), round(b2 * 255), a))
    write_png(ASSETS / AMMO_ICON, w, h, out)


SPARKS = "System/Particles/Generic/ShootingSpark/Gatling"   # the game's gatling round's metal-impact sparks (its two takes)
SPARK_TAKES = ("GatlingShootingSpark_V1_ParticleEffect.def", "GatlingShootingSpark_V2_ParticleEffect.def")


def bright_sparks(vanilla: Path) -> str:
    """The CIWS's hit (the user: "lets use the existing bright sparks effect for the hit effect on the lasers"):
    the game's gatling impact sparks, both takes, one at random. Copies of them, each emitter with a twin thrown the other
    way: the game turns a flying round's blast by a sphere test's normal, which on flat armor can point into the block, so
    sparks thrown only along it were hidden there. Returns the set's id."""
    folder = vanilla / SPARKS
    takes = []
    for t, name in enumerate(SPARK_TAKES):
        doc = read_json(folder / name)
        v = doc["$Value"]
        if "ParticleEmitters" not in v:
            raise Fail(f"the game's gatling sparks aren't as they were ({name})")
        refs = []
        for i, ref in enumerate(list(v["ParticleEmitters"])):
            refs.append(ref)
            src = next((f for f in folder.glob("ParticleEmitter_*.def") if f'"Guid": "{ref["Value"]["Definition"]}"' in read_text(f)), None)
            if src is None:   # (an emitter kept elsewhere: used as it is, unmirrored)
                continue
            em = read_json(src)
            ev = em["$Value"]
            d = ev.get("EmissionParameters", {}).get("Direction")
            if not d:
                continue
            ev["Guid"] = S(f"sparks:{t}:emitter:{i}")
            ev["EmissionParameters"]["Direction"] = {"X": -d["X"], "Y": -d["Y"], "Z": -d["Z"]}
            for key in (ev.get("TimeLines") or {}).get("Offset", {}).get("KeyFrames", {}).get("_data", []):
                o = key["Value"]["Value"]
                key["Value"]["Value"] = {"X": o["X"], "Y": -o["Y"], "Z": o["Z"]}
            write_def(f"CiwsSparks{t}_Mirror{i}.def", em, ev["Guid"])
            refs.append({"Key": S(f"sparks:{t}:ref:{i}"), "Value": dict(ref["Value"], Definition=ev["Guid"])})
        v["ParticleEmitters"] = refs
        v["Guid"] = S(f"sparks:{t}")
        for j, light in enumerate(v.get("ParticleLight") or []):
            light["Key"] = S(f"sparks:{t}:light:{j}")
        write_def(f"CiwsSparks{t}.def", doc, v["Guid"])
        takes.append(v["Guid"])
    return laserfx.write_set(vanilla, write_def, lambda k: S("sparks-set:" + k), "CiwsSparks", takes)


def write_ammo(vanilla: Path, icon: str, prefab: str, blast: str) -> tuple:
    """Laser Cells: their item, recipe, ammo and round (a flying one: prefab, what flies; blast, what plays where it strikes;
    the Gatling Turret's round's damage and dents), the game's tables' new entries (which ammo it is, its dropped look), the
    Gearforge's output told of them. Returns (its item, its round, the Gatling ammo's item)."""
    def game(path):
        return read_json(vanilla / path)
    item = game(f"{GATLING_AMMO}/ItemGatlingAmmo.def")
    gatling_item = item["$Value"]["Guid"]
    item["$Value"].update({"Guid": S("AmmoItem"), "DisplayName": AMMO_NAME, "Description": AMMO_DESCRIPTION, "Icon": "{G}" + icon,
                           "MassPerUnit": item["$Value"]["MassPerUnit"] / 2, "ExplosiveRisk": 0})
    write_def("LaserGatlingAmmo.def", item, S("AmmoItem"))
    recipe = game(f"{GATLING_AMMO}/GatlingAmmoItemRecipeDefinition.def")
    rv = recipe["$Value"]
    if [o["Value"]["Item"] for o in rv["Outputs"]] != [gatling_item]:
        raise Fail("the game's Gatling ammo recipe doesn't make the Gatling ammo any more")
    rv["Guid"] = S("AmmoRecipe")
    rv["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": dict(e["Value"], Amount=max(1, e["Value"]["Amount"] // 2))}
                    for i, e in enumerate(rv["Inputs"])]
    rv["Inputs"] = with_parts(rv["Inputs"], AMMO_TECH["laser"], lambda p: S("ammo:part:" + p))
    rv["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": S("AmmoItem"), "Amount": 1}}]
    write_def("LaserGatlingAmmo_ItemRecipeDefinition.def", recipe, S("AmmoRecipe"))
    ammo_cfg = game(f"{CONFIGS}/AmmoDefinitionsConfiguration.def")
    floating = game(f"{CONFIGS}/FloatingObjectPrefabsConfiguration.def")
    if (ammo_cfg["$Value"]["Guid"], floating["$Value"]["Guid"]) != (AMMO_CONFIG, FLOATING_CONFIG):
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    gatling_ammo = ammo_cfg["$Value"]["AmmoTypes"].get(gatling_item)
    ammo = game(f"{PROJECTILES}/AmmoGatling.def")
    rnd = game(f"{PROJECTILES}/ProjectileGatling.def")
    if gatling_ammo != ammo["$Value"]["Guid"] or ammo["$Value"]["ProjectileDefinition"] != rnd["$Value"]["Guid"]:
        raise Fail("the Gatling ammo's ammo or round isn't where it was (Templates/BaseDefinitions/Projecticles)")
    ammo["$Value"].update({"Guid": S("Ammo"), "Capacity": CLIP, "ProjectileDefinition": S("Round"), "ExplosiveRisk": 0})
    write_def("LaserGatlingAmmo_AmmoDefinition.def", ammo, S("Ammo"))
    if "HitscanProjectileDefinition" not in rnd["$Type"]:
        raise Fail("the game's gatling round isn't hitscan any more")
    # (the round keeps its id: turrets in saved worlds hold it loaded; tools/fixed/photon_cell.py reads its dents, not its damage)
    rv = rnd["$Value"]
    if rv["DamageTypeToDamage"].get(plasma_orb.BLOCK_DAMAGE) != GATLING_BLOCK:
        raise Fail(f"the game's gatling round's damage to blocks isn't {GATLING_BLOCK} any more (GATLING_BLOCK)")
    damage = {k: round(d * DAMAGE_EACH, 4) for k, d in rv["DamageTypeToDamage"].items()}
    damage[plasma_orb.BLOCK_DAMAGE] = BLOCK_DAMAGE
    icons = {k: rv[k] for k in ("AmmoIcon", "AmmoHighlightIcon")}
    plasma_orb.write_round(vanilla, write_def, S("Round"), prefab, blast, icons, SPEED, RANGE, damage[plasma_orb.BLOCK_DAMAGE], 0,
                           file="LaserGatlingAmmo_ProjectileDefinition.def", damage=damage, impulse=IMPULSE,
                           extra={**{k: rv[k] for k in ("DeformationCoefficient", "AreaEffectsRadius")}, "DefaultDecal": None})
    look = floating["$Value"]["ItemPrefabs"].get(gatling_item)
    if not look:
        raise Fail("the dropped Gatling ammo's look isn't in the game's table (FloatingObjectPrefabsConfiguration)")
    write_def("LaserGatlingAmmo_AmmoTypes_Override.partialdef",
              override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(S("AmmoItem"), S("Ammo"))])}), S("override:ammo-types"))
    write_def("LaserGatlingAmmo_DroppedLook_Override.partialdef",
              override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(S("AmmoItem"), look)])}), S("override:dropped-look"))
    out = read_json(vanilla / GEARFORGE / "Gearforge250_InventoryOutDefinition.partialdef")
    if body(out)["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    write_def("LaserGatlingAmmo_GearforgeOutput_Override.partialdef",
              override(GEARFORGE_OUT, out["$Value"]["DefinitionType"],
                       {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [S("AmmoItem")]}}), S("override:gearforge-output"))
    if S("AmmoRecipe") not in write_ammo_tab(vanilla):   # (its recipe in the Gearforge's Ammo tab, with the other L.A.S.E.R ammo)
        raise Fail("the Laser Cell's recipe isn't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")
    return S("AmmoItem"), S("Round"), gatling_item


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    if not (vanilla / TURRET / "InteriorTurret150.partialdef").exists():
        raise Fail(f"the game's Interior Turret isn't where it was ({vanilla / TURRET})")
    layout_file = ROOT / "tools" / "gatling" / "layout.json"
    if not (ASSETS / "LaserGatling.fbx").exists() or not layout_file.exists():
        raise Fail("forge the turret first: blender --background --factory-startup --python tools/gatling/forge_laser_gatling.py -- " + str(ASSETS))
    lay = read_json(layout_file)
    ID = {k: S(k) for k in V}
    ID.update(Group=S("BlockGroup"), Kind=S("BlockKind"))
    meta(ASSETS, S("Folder"))

    def game(folder, name):
        return read_json(vanilla / folder / name)

    ammo_icon(vanilla)   # (before the files' metas: its own)
    # its glow: blue, always, as bright as the game's own glows
    glow_material(vanilla, ASSETS, "LaserGatlingGlow", (S("glow:Image"), S("glow:Texture"), S("glow:Material")), srgb_of(COLOUR), GLOW_STRENGTH)
    # (worn as a copy in its paint colour, its panels not taking paint: tools/paint.py)
    shared = paint.write(vanilla, ASSETS)
    paint.painted_glow(ASSETS / "LaserGatlingGlow.def", ASSETS, "LaserGatlingPaintGlow", S("paint:glow:Material"), shared["glow"])

    # ---- the models: the forged files' metas and the .model files (the game's materials on our slots)
    files = {}
    for f in sorted(ASSETS.iterdir()):
        if f.suffix.lower() in (".fbx", ".gltf", ".png") and f.name not in ("LaserGatlingGlow.png", "LaserGatlingTracerGlow.png", "LaserPhoton.png"):   # (theirs written)
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    mats = dict(MORE_MATERIALS, **{GLOW: S("paint:glow:Material")})
    for src in MATERIAL_SOURCES:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            mats.setdefault(m["MaterialName"], m["MaterialReference"])
    mats.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in MODELS.items():
        used = lay["materials"][kind]
        slots = sorted({m for lod in used.values() for m in lod})
        missing = [n for n in slots if n.replace("_Subpart", "") not in mats]
        if missing:
            raise Fail(f"no game material for {missing}")
        in_block = kind in ("base", "fractured", "deformed")   # (the block's own models sit on its grid; the turning parts don't)
        collision = files.get(stem + "_collision.gltf") or (shared["collider"] if kind in ("s1", "s2", "s3") else None)   # (paint.py)
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": [{"MaterialName": n, "MaterialReference": paint.panel(n, kind, mats[n.replace("_Subpart", "")], shared,
                                                                                             moving=True)}
                                       for n in slots],   # (the block's own panels take paint, its head's too: drawn in its paint as the
                # Interior Turret's, the user chose "Paint heads like the base")
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[stem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
                     "UsedMaterials": used[str(lod)],
                     "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 and in_block else zero, "Rotation": zero, "Scale": 1}}
                    for lod in range(len(used))],
                "SnapToGrid": False,
                "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + collision if collision else None, "GroupsByFracture": [],
                                         "GeneratePreciseCollider": kind not in PRECISELESS},
            },
        }
        f = ASSETS / (stem + ".model")
        if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
            put(f, to_json(model))
        model_ids[key] = S(key)
        meta(f, model_ids[key], material_unlock(lay, kind))

    # ---- the definitions: the game's, ids swapped (its models and icon for ours)
    bm0 = body(game(TURRET, "InteriorTurret150_BlockModelDefinition.partialdef"))
    vanilla_models = {"Model": bm0["Model"], "FracturedModel": bm0["FractureModel"], "DeformedModel": bm0["DamagedModel"],
                      "S1Model": body(game(TURRET, "Subparts/InteriorTurret150S1_ModelComponentDefinition.partialdef"))["Model"],
                      "S2Model": body(game(TURRET, "Subparts/InteriorTurret150S2_ModelComponentDefinition.partialdef"))["Model"],
                      "S3Model": body(game(GATLING, "Subpart/Gatling600_Subpart_S3_ModelComponentDefinition.def"))["Model"]}
    icon = files["LaserGatling_200.png"]
    mapping = {V[k]: ID[k] for k in V}
    mapping.update({vanilla_models[k][3:]: model_ids[k] for k in MODELS})
    mapping[body(game(TURRET, "InteriorTurret150_GatlingTurretPowerableBlockDefinition.partialdef"))["UIData"]["Icon"][3:]] = icon
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in COPIES}
    quiet_turret_audio(docs)   # (the Interior Turret's idle and turning sounds took the footsteps' channels)
    # its light menu (the user): the game's colour picker and brightness slider (turretbase.light_menu)
    for l_folder, l_src, l_dst, l_key in light_copies("LaserGatling"):
        docs[l_dst] = (json.loads(swap(read_text(vanilla / l_folder / l_src), mapping)), l_key)
    light_menu(vanilla, docs, "LaserGatling", ID, {"BaseModel": model_ids["Model"], "FracturedModel": model_ids["FracturedModel"],
                                                     "DeformedModel": model_ids["DeformedModel"]}, COLOUR, ASSETS)

    def manip(name):
        return body(docs[name][0])

    # the block: name (the game adds its size), icon, menu entry; it mounts on its underside only
    p = manip("LaserGatling_PowerableBlockDefinition.partialdef")
    p["UIData"] = {"Name": NAME, "Icon": "{G}" + icon}
    p["BlockKind"] = ID["Kind"]
    p["DisplaySizeOverride"] = 1.5
    p["MountPointGeneratorSettings"] = {"Directions": "Down"}
    p["ConsumedResource"] = dict(p.get("ConsumedResource") or {}, Amount=POWER) # (the Interior Turret's 5 before)

    # its model (whole, damaged, broken), dummies on ours, build stages
    pivot = lay["pivot"]
    bm = manip("LaserGatling_BlockModelDefinition.partialdef")
    van = {c["Value"]["Name"]: c["Value"] for c in bm0["Dummies"]["Changed"]}
    need = ["ConveyorBottom", "Subpart", "Barrel", "Particles", "TurretAzimuthOrigin", "TurretElevationOrigin", "InventoryAccess"]
    if any(n not in van for n in need):
        raise Fail("the Interior Turret's dummies aren't as they were (InteriorTurret150_BlockModelDefinition.partialdef)")

    def moved(d, pos=None, scale=None, fracture=None):
        d = copy.deepcopy(d)
        if pos is not None:
            d["Transform"]["Transform"]["Position"] = block_space(pos)
        if scale is not None:
            d["Scale"] = vec(*scale)
        if fracture is not None:
            d["SupportingFracture"] = {"Id": fracture}
        return d
    hatch = lay["hatch"]
    dummies = [
        moved(van["ConveyorBottom"], fracture=lay["conveyor_piece"]),   # (the game's: the underside's middle)
        moved(van["Subpart"], pivot),                                   # (where the turning parts hang: the ball's middle)
        moved(van["Barrel"], (0, lay["muzzle"], pivot[2] + lay["emitters"])),   # (where its shots leave: the top emitter's
        #                                                                         mouth, the gun level and ahead)
        moved(van["Particles"], lay["particles"]),
        moved(van["TurretAzimuthOrigin"], pivot),
        moved(van["TurretElevationOrigin"], pivot),
        moved(van["InventoryAccess"], hatch["center"], scale=hatch["size"], fracture=hatch["piece"]),   # (the ammo hatch)
    ]
    bm["Dummies"] = keyed([S("dummy:" + d["Name"]) for d in dummies], dummies)
    stage_mats = {}
    for kv in bm0["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            m = ch["Value"]["SetMaterial"]
            if m:
                stage_mats[m[:8]] = m
    if any(k not in stage_mats for k in STAGE_MATERIALS):
        raise Fail("the Interior Turret's build stages' materials aren't as they were")
    parts = lay["parts"]["fractured"]
    mat_of = lambda part: part.split("-", 1)[1].replace("_Subpart", "")   # noqa: E731
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE]
    if len(painted) + len(metal) + len(late) != len(parts):
        raise Fail(f"parts without a build stage: {sorted(set(parts) - set(painted + metal + late))}")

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
        (1.0, "{G}" + model_ids["Model"], []),
    ]
    bm["BuildProgressModels"] = [{"Key": S(f"stage:{r}"), "Value": {"BuildRatioLowerBound": r, "Model": model, "PartChanges": {"_data": ch}}}
                                 for r, model, ch in stages]

    # breaking: losing any piece wrecks it (as the Interior Turret); its turning parts' pieces in the damaged and broken
    # models are hidden while the turning parts are there
    manip("LaserGatling_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    manip("LaserGatling_ConditionalSubPartsDefinition.partialdef")["MeshPartsToHideWhenActive"] = keyed([S("hide:" + x) for x in hide], hide)

    # the turning parts: the ball tips about the gimbal ring's middle (S2 at S1's origin, as it comes); the barrels (S3, the
    # Gatling Turret's spinning part) a child of the ball on its axis; the turret view over the ball
    s1 = manip("LaserGatlingS1.partialdef")
    ball = child_of(s1, ID["S2Comp"])
    if ball is None or len(builders(ball, "HierarchyComponentObjectBuilder")) != 1 or builders(ball, "HierarchyComponentObjectBuilder")[0].get("Children"):
        raise Fail("the Interior Turret's tipping part isn't as it was (its hierarchy, empty, where the barrels go)")
    for t in builders(ball, "ChildTransformComponentObjectBuilder"):
        t["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, 0, 0)
    gatling = json.loads(swap(read_text(vanilla / GATLING / "Subpart/Gatling600_Subpart.def"), mapping))
    barrels = child_of(gatling, ID["S3Comp"])
    if barrels is None or not builders(barrels, "ChildTransformComponentObjectBuilder"):
        raise Fail("the Gatling Turret's barrels aren't as they were (Subpart/Gatling600_Subpart.def)")
    barrels = copy.deepcopy(barrels)
    barrels.update({"$ObjectId": 1, "DebugName": "LaserGatling_S3"})   # (the ball is 0)
    for t in builders(barrels, "ChildTransformComponentObjectBuilder"):
        t["TransformWithEulerHint"]["Transform"]["Position"] = vec(0, 0, 0)
    builders(ball, "HierarchyComponentObjectBuilder")[0]["Children"] = [{"Key": S("s3:child"), "Value": barrels}]
    s2 = manip("LaserGatlingS2_ModelComponentDefinition.partialdef")
    cx, cy, cz = lay["camera"]
    s2["Dummies"]["Changed"][0]["Value"]["Transform"]["Transform"]["Position"] = vec(round(cx, 4), round(cz, 4), round(-cy, 4))
    # its crosshair: the game reckons the view's camera as the aim x its dummy + this offset, the head's pivot in block space,
    # and bends the shots onto what the crosshair is on: at (0, 0, 0), and only in the first 100 m, they missed it
    # (the user: "fires just underneath the reticule")
    manip("LaserGatling_DirectControlConvergeTargetingDefinition.def").update(
        {"CameraAdditionalOffset": block_space(pivot), "MinConvergenceDistance": 4, "ConvergenceSmoothStepDistance": 3,
         "MaxConvergenceDistance": RANGE + 3, "MaxConvergenceAngle": 12})   # (exact from 4 m to its reach)
    manip("LaserGatlingS3_SpinDefinition.def").update(dict(zip(("AngularSpeed", "AngularSpeedup", "AngularSlowdown"), SPIN)))
    s3 = manip("LaserGatlingS3_ModelComponentDefinition.def")
    if s3.get("Model") != "{G}" + model_ids["S3Model"]:
        raise Fail("the barrels' model wasn't swapped for ours")

    # point defense: its targeting and gun (TARGETING, WEAPON); its own ammo in place of the Gatling Turret's (its
    # template's: the Interior Turret swapped in its own), stored as the Gatling Turret stores it; its weapon comes loaded
    # with its round (what it fires in creative, where it never reloads)
    # its photons: each shot's muzzle effect, and the round's strikes (tools/laserfx.py)
    if laserfx.shot_ticks(RATE) != SHOT_TICKS:
        raise Fail(f"{RATE} a minute isn't a shot every {SHOT_TICKS} ticks")
    effects = laserfx.tracer_round_effects(TRACER_RED, TRACER_CORE, 0.034, TRACER)
    fx = laserfx.write_effects(vanilla, ASSETS, write_def, lambda key: S("fx:" + key), effects)
    laserfx.weapon_effects(manip("LaserGatling_ProjectileWeaponEffectsDefinition.def"), fx["CiwsFlash"], SHOTS, effects["CiwsFlash"]["once"] + 0.05)
    # the round that flies: its model (a red nucleus, its collision ball), its tracer, its spark where it strikes (no damage, push
    # or cut of its own: the round's hit does those), with the mod's own hit sound (the game's impacts rang over everything)
    if not all(files.get(ROUND_STEM + x) for x in (".fbx", "_LOD1.fbx", "_collision.gltf")):
        raise Fail("forge the round first: " + ROUND_FORGE)
    red = glow_material(vanilla, ASSETS, "LaserGatlingTracerGlow", (S("tracer:Image"), S("tracer:Texture"), S("tracer:Material")),
                        srgb_of(TRACER_RED), GLOW_STRENGTH)
    round_model = {
        "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
        "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
        "$Value": {
            "MaterialAssignments": [{"MaterialName": ROUND_GLOW, "MaterialReference": red}],
            "MaterialStateOverrides": [],
            "GeometryAssets": [{"AssetReference": "{G}" + files[ROUND_STEM + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"], "UsedMaterials": [ROUND_GLOW],
                                "Transformations": {"Translation": vec(0, 0, 0), "Rotation": vec(0, 0, 0), "Scale": 1}} for lod in range(2)],
            "SnapToGrid": False,
            "SuggestedModelSize": None,
            "CollisionShapesAsset": {"AssetReference": "{G}" + files[ROUND_STEM + "_collision.gltf"], "GroupsByFracture": [],
                                     "GeneratePreciseCollider": False},
        },
    }
    f = ASSETS / (ROUND_STEM + ".model")
    if not f.exists() or read_json(f) != round_model:
        put(f, to_json(round_model))
    meta(f, S("RoundModel"))
    prefab = plasma_orb.write_orb(vanilla, write_def, S, S("RoundModel"), fx["CiwsTracer"], stem="CiwsRound",
                                  body=False, targetable=False)   # (no physics body: its own rounds on its line of sight dropped its target, the user: "rapidly
    #                                              swapping targets and shooting briefly before swapping again")
    blast = plasma_orb.write_blast(vanilla, write_def, S, bright_sparks(vanilla), 1.0, 0.0, 0, "event:/LASER/BeamHit", stem="CiwsSpark",
                                   group_name="LaserCiwsMaterialGroup", decal=False, wave=0.2)
    manip("LaserGatling_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": True})
    # (its shooting sound stays the Interior Turret's spin whir:, the user, "the CIWS can keep the spinning sound";
    #   the fixed gatlings have the silent one, make_fixed_guns.py)
    ammo_item, ammo_round, gatling_item = write_ammo(vanilla, files[AMMO_ICON], prefab, blast)
    manip("LaserGatling_AutoTargetingDefinition.partialdef").update(TARGETING)
    w = manip("LaserGatling_ProjectileWeaponDefinition.partialdef")
    w.update(WEAPON)
    template = body(by_guid(vanilla / "Templates", docs["LaserGatling_ProjectileWeaponDefinition.partialdef"][0]["$Value"]["BaseDefinition"]))
    ammo = [x["Value"] for x in template.get("AmmoTypes") or []]
    if ammo != [gatling_item] or w["AmmoTypes"]["Keys"] != [template["AmmoTypes"][0]["Key"]]:
        raise Fail("the gatling template's ammo isn't as it was")
    w["AmmoTypes"] = {"$DeltaEncoded": True, "Keys": list(w["AmmoTypes"]["Keys"]),
                      "Changed": [{"Kind": "Update", "Index": 0, "Value": ammo_item}], "Removed": []}
    inv = manip("LaserGatling_InventoryDefinition.partialdef")
    inv.pop("MaxMass", None)
    inv["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [gatling_item], "Added": [ammo_item]}
    loaded = [c["Value"] for c in manip("LaserGatling_Server.partialdef")["_entity"]["ObjectBuilders"]["Changed"]
              if isinstance(c.get("Value"), dict) and c["Value"].get("$Type", "").endswith("ProjectileWeaponObjectBuilder")]
    if len(loaded) != 1:
        raise Fail("the Interior Turret's server prefab has no weapon of its own any more (what it comes loaded with)")
    loaded[0]["Projectile"] = ammo_round

    # cost: the Interior Turret's parts (the ones it needs to work and the rest), times COST
    r = manip("LaserGatling_RecipeDefinition.partialdef")
    if not r.get("CriticalItems"):
        raise Fail("the Interior Turret's recipe has no parts listed any more (InteriorTurret150_cubeBlockRecipeDefinition)")
    for it in (r.get("CriticalItems") or []) + (r.get("OptionalItems") or []):
        it["Value"]["Amount"] *= COST
    r["CriticalItems"] = with_parts(r["CriticalItems"], tech_parts("laser", "turret"), lambda p: S("recipe:part:" + p))
    scale_recipe(r, "small") # (x1.25, turretbase.COST_SCALE; and the game's
    #   advanced parts: turretbase.TECH)

    painted_parts(vanilla, docs, ID, model_ids)
    for dst, (doc, key) in docs.items():
        doc["$Bundles"].setdefault("Game2", doc["$Bundles"]["VRage"])
        write_def(dst, doc, ID[key])
    for name in OLD_PARTIALS:   # (now whole definitions: painted_parts)
        for f in (ASSETS / name, ASSETS / (name + ".meta")):
            if f.exists():
                f.unlink()
                print(f"  removed {f.name} (written whole now)")

    # ---- the turret view: the game's camera table gives our ball the Interior Turret's camera
    cams = read_json(vanilla / CAMERA_SYSTEM)
    prefabs = body(cams)["CompositionToCameraPrefabs"].get(V["S2Comp"])
    if not prefabs:
        raise Fail("the game's camera system has no camera for the Interior Turret's turning part any more")
    write_def("LaserGatling_CameraSystem_Override.partialdef",
              override(body(cams)["Guid"], type_of(cams), {"CompositionToCameraPrefabs": added([(ID["S2Comp"], list(prefabs))])}),
              S("override:camera-system"))

    # ---- build menu: Weapons, Turrets (the Interior Turret's place), its own group
    kind0 = body(by_guid(vanilla / "UI", body(game(TURRET, "InteriorTurret150_GatlingTurretPowerableBlockDefinition.partialdef"))["BlockKind"]))
    group0 = body(by_guid(vanilla / "UI", kind0["BlockGroups"][0]["Value"]))
    group = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
             "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
             "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": 5,
                        "Subcategories": [{"Key": S("group:subcategory"), "Value": group0["Subcategories"][0]["Value"]}], "BlockKinds": []}}
    write_def("LaserGatlingBlockGroupDefinition.def", group, ID["Group"])
    kind = {"$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
            "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Kind"], "Name": NAME, "Description": weapon_description(RANGE, AMMO_NAME), "OrderingPriority": 0,
                       "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}
    write_def("LaserGatlingBlockKindDefinition.def", kind, ID["Kind"])

    # its mass, as the game works it out (the Interior Turret's density over our collision's cells)
    curve = body(by_guid(vanilla / "Blocks" / "Shared" / "Density", body(game(TURRET, "InteriorTurret150_GatlingTurretPowerableBlockDefinition.partialdef"))["Density"]))["MassCurveModifier"]
    n = collision_cells(ASSETS / "LaserGatling_collision.gltf")
    items = "; ".join(f"{lst} " + ", ".join(f"{it['Value']['Amount']} {it['Value']['Item'][:8]}" for it in r.get(lst) or [])
                      for lst in ("CriticalItems", "OptionalItems"))
    for f in sorted(ASSETS.iterdir()):   # (its shot's effects, and their textures, it no longer writes)
        stem = f.name.split(".")[0]
        if stem.startswith(("Photon", "LaserCut", "LaserHelix", "LaserPhoton", "LaserLine", "LaserBody", "LaserBolt", "LaserHaze",
                                  "LaserBall", "LaserCrackle", "Ciws")) \
                and not WRITTEN & {stem + ".def", stem + ".partialdef", stem + ".comptex"}:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    lightless.write(ASSETS, "LaserGatling", NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "laser-gatling-lightless:") # (the user)
    print(f"{NAME} written: {ASSETS} (block {ID['Powerable']}): {n} cells, {mass_of(n, curve):.0f} kg; fires {AMMO_NAME} "
          f"(item {ammo_item}, {CLIP} a cell, {RANGE} m, in the Gearforge's Ammo tab); {RATE:g} a minute (a shot every {SHOT_TICKS} "
          f"ticks, {SHOTS:g} a second), each the gatling round's damage x{DAMAGE_EACH:g}; "
          f"parts {items}; {len(hide)} parts hidden while its turning parts are there")


if __name__ == "__main__":
    run_main(main)
