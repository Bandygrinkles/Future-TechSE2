#!/usr/bin/env python3
"""Writes L.A.S.E.R's fixed guns' Mod SDK content (sdkmod/LASER/Assets/Fixed*) next to their forged models.

Small fixed-barrel versions of the Plasma Cannon, the Ion Cannon and the Plasma Railgun (the user: "small fixed
barrel versions of the plasma cannon turret, the ion cannon turret and the plasma railgun ... the base and the conveyor ports
should be the same size" as the game's small fixed gatling gun's). Each is the game's Gatling Cannon underneath (its
definitions copied, ids swapped): fired from the ship's controls along its front, its shots bent onto the crosshair as the
game's fixed weapons' are (up to 30 degrees), its ammo through its two small conveyor ports (back and underside), and:
- its turret's ammo, rounds, shot look, firing rate and sounds (the turret's make script writes them: run it first);
- its turret's oculus at its tip: a part of its own the game adds once the block works, spinning up while it fires and
  slowing after, as the gatling's barrels (its ConditionalSubParts and fixed-weapon animator);
- TIMES the Gatling Cannon's weight, its turret's power draw; its cost COST_SMALL times the Rocket Turret's parts (COST_LARGE the 5 m ones);
- the game's light menu (the user: "paint can color the block still and the lights can colored by the light
  menu"): its body's lights in the menu's colour and brightness while it works (the game's swap, ftlight; unlit while it's
  off), starting in its turret's colour as bright as before; its panels, oculus and eyes take the paint (the swap never
  reaches a moving part). No point light and no toggle with the grid's lights.

Large (5 m) versions (the user: "large 5m versions of the fixed plasma cannon, ion cannon and the plasma railgun;
as well as do a new fixed 5m laser gatling, based on the point defense laser"): the same definitions on the game's 5 m Rocket
Launcher's footprint and large conveyor ports (its dummies), LARGE_TIMES its weight; the Plasma, Ion and Rail ones
a second size of their small ones in the build menu (one block kind), the Fixed Laser Gatling its own, its six emitters the
part that spins. The fixed laser gatlings' photons fly, with their own ammo (Photon Cells: photon_cell.py, written here).
The 5 m Plasma, Ion and Rail ones' shots are as much bigger as their oculi, on ammo of their own (large_ammo.py, written here;
); the 5 m laser gatling loads two Photon Cells.

The Fixed Heavy Photon Autocannon (the user: "a dual-barrel fixed 5m photon auto cannon... top mounted... so it
doesn't rotate like a turret only looks like one"): the Heavy Photon Autocannon's base and head with a Plasma Artillery barrel
on each side (tools/fixed/forge_fixed_heavy.py), 5 x 2.5 x 5 m; the heavy's Heavy Photon Cells and orbs, its barrels firing in
turn, a muzzle effect of its own the size of its bells; its port in the middle of its underside, mounted by its underside only.
The Fixed Photon Autocannon (the user: "a small fixed, top-mounted single barrel photon cannon turret 2.5m in size
... like a smaller IFV turret"): the Heavy Photon Autocannon whole at 2.5 m (forge_fixed_heavy.py --photon), its single barrel
firing the 2.5 m Photon Autocannon's cells and orbs, half the 5 m Rocket Launcher's weight, 3 times the Rocket Turret's parts.
The Fixed Artillery Cannon (the user: "a fixed barrel artillery cannon, that is 15m long based on the design of this
howitzer gun", an M198; 5 x 5 x 15 m, its own 155 mm shells, the realistic look): tools/fixed/forge_fixed_artillery.py, its
shells tools/fixed/artillery_shell.py; its whole gun the part of its own, sliding back in its cradle while it fires; no lights.
Its 5 m and 2 m sizes (night, the user: "a 5m fixed artillery gun and a small 2m fixed artillery gun; set the range to
be 900m for both"; "for the 2m howitzer gun just use the barrel and keep it static"): tools/fixed/forge_small_artillery.py, the
5 m one the howitzer a third its size (1.5 x 5 x 1.25 m, its gun sliding back), the 2 m one its barrel alone (0.5 x 0.5 x 2 m,
static: no part of its own); the Gatling Cannon's small underside port; their own 105 mm and 40 mm Shells (artillery_shell.py).
The 15m Artillery (night, the user: "a copy of the 15m fixed artillery, call it just "15m Artillery" allow the 15m
copy to be a hinge block as well as a gun without scripts"): its cradle and gun the head (artillery15: a gun block with the game's
hinge heads' top and conveyor link) its hinge (tools/fixed/hinge_base.py: the plinth and carriage) turns about the trunnions.

Usage:  blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- plasma sdkmod/LASER/Assets/FixedPlasmaCannon
        (and ion -> FixedIonCannon, rail -> FixedPlasmaRailgun; with --large: plasma, ion, rail, gatling -> ...5)
        blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/LargeAmmo
            --stem LargePlasmaCell_Round --nucleus 0.084
        blender --background --factory-startup --python tools/fixed/forge_fixed_heavy.py -- sdkmod/LASER/Assets/FixedHeavyAutocannon
        blender --background --factory-startup --python tools/fixed/forge_fixed_heavy.py -- sdkmod/LASER/Assets/FixedPhotonAutocannon --photon
        blender --background --factory-startup --python tools/fixed/forge_fixed_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon
        blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/ArtilleryShell
            --stem ArtilleryShell_Round --glow ArtilleryShellGlow --nucleus 0.10 --ball 0.10 --stretch 2.5
        blender --background --factory-startup --python tools/fixed/forge_small_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon5 --size 5
        blender --background --factory-startup --python tools/fixed/forge_small_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon2 --size 2
            (their shells' models: tools/fixed/artillery_shell.py's top)
        blender --background --factory-startup --python tools/fixed/forge_hinge_artillery.py -- sdkmod/LASER/Assets/Artillery15
            sdkmod/LASER/Assets/Artillery15Gun   (the 15m Artillery: its gun here, its hinge tools/fixed/hinge_base.py)
        python tools/fixed/make_fixed_guns.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import Fail, ROOT, find_sdk, meta, projectile, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from ftmandel import MANDEL, lit_mandel, mandelbrot_glow, uses_mandel  # noqa: E402  (the bowl oculus's picture glow, tools/ftbowl.py)
from turretbase import (MIN_BLOCK_MASS, MORE_MATERIALS, block_space, by_guid, collision_cells, mass_of, material_unlock, vec,  # noqa: E402
                        weapon_description)
from turretbase import tech_parts, with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from turretbase import scale_recipe # noqa: E402 (the weapons' costs scaled by size)
from turretbase import emplacement_fragility  # noqa: E402  (the 5 m ones' durability: 3 direct rocket hits)
from ftblock import GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, light_range, welder_side_ports  # noqa: E402
from ftlight import LIGHT_IDS, graft_light, light_copies, lit_glow  # noqa: E402
import laserfx  # noqa: E402
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "heavyautocannon"))
import make_heavy_autocannon as heavy  # noqa: E402  (the Heavy Photon Autocannon's numbers: its range, ammo, orbs' look)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "autocannon"))
import make_photon_autocannon as photon  # noqa: E402  (the Photon Autocannon's)
import paint  # noqa: E402  (its panels, oculus and eyes in its paint colour)
import hinge_base  # noqa: E402  (the 15m Artillery's hinge, under its gun)

GATLING = "Blocks/GatlingCannon/GatlingCannon/200"
STATIC_SUBCATEGORY = "930ce8dc-efb9-478a-bcc5-25359d9cb6f6"   # build menu: Weapons, Static (the game's fixed weapons)
PRESS_SOUND = "event:/LASER/TriggerPress"   # (silent: a shooting sound, so a looped fire sound stops as the trigger is let go)
TIMES = 2                     # each costs and weighs this many times the game's Gatling Cannon (the turrets: twice the Rocket Turret)
SPIN = (720, 720, 240)        # its oculus while it fires: degrees a second, speeding up, slowing (the turrets' fast spin; the
#                               gatling's barrels: 1080, 1080, 360)
GREEN, BLUE = (0.03, 1.0, 0.08), (0.156, 0.352, 1.0)   # its light's starting colour (linear): its turret's glow's
GUNS = {   # (the turret's folder and id namespace, its ammo item / ammo / round, its shot's muzzle effect, its glow material)
    "plasma": dict(stem="FixedPlasmaCannon", turret="PlasmaCannon", ns="plasma-cannon", name="Fixed Plasma Cannon (Future Tech)",
                   ammo=("ammo:Item", "ammo:Ammo", "ammo:Projectile"), fx="fx:PlasmaMuzzle", glow="material:PlasmaGlow", light=GREEN, order=11,
                   reach=projectile("plasma_shell")["rangeM"], about="Plasma Cell (5 m: Large Plasma Cell)",
                   capacity=1), # (a cell a load: 5 orbs (the turret 2); the 5 m one a Large Plasma Cell, 20, the user)
    "ion": dict(stem="FixedIonCannon", turret="IonCannon", ns="ion-cannon", name="Fixed Ion Cannon (Future Tech)",
                ammo=("AmmoItem", "Ammo", "Pulse"), fx="fx:IonPulse", glow="material:EmissiveWhite", light=BLUE, order=12,
                reach=projectile("ion_beam")["rangeM"], about="Ion Cannon Ammo (5 m: Large Ion Cannon Ammo)"),
    "rail": dict(stem="FixedPlasmaRailgun", turret="PlasmaRailgun", ns="plasma-railgun", name="Fixed Plasma Railgun (Future Tech)",
                 ammo=("AmmoItem", "Ammo", "Slug"), fx="fx:RailShot", glow="material:EmissiveWhite", light=GREEN, order=13, slots=5,
                 reach=projectile("plasma_rail")["rangeM"], about="Railgun Slug (5 m: Large Railgun Slug)",
                 description=" • Max Firing Range - 900m (5 m: 1300m)\n • Ammo Type - Railgun Slug (5 m: Large Railgun Slug)"),
}
# (about: the ammo its build-menu entry names, both sizes'; reach: its range. Its description lists only those, as the game's
# own weapons' do:, the user)
# the large (5 m) ones: the small ones' sizes in the build menu (kind_of: that one's block kind), and the fixed laser gatling;
# their shots as much bigger as their oculi, on ammo of their own (a shot's look is its round's, one round to an ammo item:
# tools/fixed/large_ammo.py, the user)
for small in ("plasma", "ion", "rail"):
    GUNS[small + "5"] = dict(GUNS[small], stem=GUNS[small]["stem"] + "5", large=True, kind_of=small, large_ammo=small,
                             slots=19 if small == "rail" else None)   # (the rail: as many slugs as the Rocket Launcher holds rockets)
GUNS["rail5"]["reach"] = 1300 # (large_ammo.RAIL_RANGE: the 5 m railgun's reach, the user)
# (the large Plasma Cannon's barrel: four of its turret's barrels round its axis, each barrel's oculus a part of its own,
# spinning in its bell: tools/fixed/forge_fixed_gun.py's rotary_parts, the user. The barrels hold still and fire in
# turn, a Barrel dummy at each one's mouth (the game's weapon fires its barrel dummies in turn): a turning cluster can't
# keep in step with its shots, its spin starting at a random angle and coasting to a stop anywhere (the user,
# chose "Hold still, fire in turn"). So the cluster sits under the part's root, not its spinner, which turns nothing.)
GUNS["plasma5"].update(eyes=(720, 720, 720, 240))
# what each draws (the user's power draws by size): the small ones 500, the 5 m ones 1000; power= its own
POWER_SMALL, POWER_LARGE, POWER_25 = 250, 500, 400 # (halved, the user: "cut the existing power draw of all the
#                                                       other weapons in half"; POWER_25 the 2.5 m one's)
# the fixed laser gatling: small, the game's Gatling Cannon's size (the user: "a small laser gatling like the
# game's regular small gatling, so the 5m fixed one has a small version of itself as well"), and its 5 m size
# (its photons fly, with ammo of their own, Photon Cells: tools/fixed/photon_cell.py; its shot's look there a muzzle flash, the
# photon the round's own, the user: "the laser it shoots is a bit off from the barrel while strafing, it can be less
# of a beam and more of a photon style projectile")
GUNS["gatling"] = dict(stem="FixedLaserGatling", turret="LaserGatling", ns="laser-gatling", name="Fixed Laser Gatling (Future Tech)",
                       photons="flash", glow="glow:Material", light=BLUE, order=14,
                       spin=(1000, 4000, 360),   # (its turret's emitters' spin: its part's spinner, which turns nothing since
                       #: the gun holds still, its emitters fire in turn, the user: "so the barrel can be static like
                       #   the rest of the fixed guns"; its glow then on the light menu)
                       eyes=(720, 720, 720, 240),   # (each emitter's oculus, spinning in its bell while it fires: the rotary's)
                       fire_sound="event:/LASER/PhotonFireDeepLoop", # (deeper than its turret's: the user; a
                       # seamless loop of those shots: its audio is its turret's, a looped fire sound, so the
                       #   lone shot played once and left gaps)
                       reach=800, about="Photon Cell") # (reach: photon_cell.RANGE, 800)
GUNS["gatling"]["ticks"] = 3 # (20 a second, afternoon, the user: "small laser gatling... 1,200 rounds per minute"; 30 till then)
GUNS["gatling5"] = dict(GUNS["gatling"], stem="FixedLaserGatling5", large=True, kind_of="gatling", photons="flash5", ticks=3,
                        about="Large Photon Cell") # (one Large Photon Cell a load, 300 photons; two Photon Cells
# before, the user)
# the Fixed Heavy Photon Autocannon: its turret's ammo and shots, two barrels in turn (TICKS apart: 4 a second, each barrel 2),
# one cell a load (10 orbs; two before, the user: "set the fixed heavy to one cell too"), its own muzzle effect at its bells' size (heavy_muzzle), its own port, mounted by its underside
BELL_GUNS = ("rail", "rail5") # (their lightless copies: a bell for the claws, forge_fixed_gun.py --bell, the user)
LIGHTLESS = ("autocannon", "heavy5", "plasma", "ion", "rail", "gatling", "plasma5", "ion5", "rail5", "gatling5") # (all the fixed guns) # (the Fixed Photon and Fixed Heavy Photon Autocannons: tools/lightless.py)
GUNS["heavy5"] = dict(stem="FixedHeavyAutocannon", turret="HeavyAutocannon", ns="heavy-autocannon", name="Fixed Heavy Photon Autocannon (Future Tech)",
                      ammo=("AmmoItem", "Ammo", "Round"), fx="fx:PhotonOrbMuzzles", glow="material:PlasmaGlow", light=BLUE, order=15,
                      reach=heavy.RANGE, about=heavy.AMMO_NAME, large=True, capacity=1, ticks=18, eyes=(720, 720, 720, 240),
                      muzzle=("heavy", 2.0, 0.6), mount="Down", parts=heavy.PARTS, forge="forge_fixed_heavy.py",
                      fire_sound="event:/LASER/DualHeavyFire") # (its own: the Abrams and the 130 mm blended)
# (muzzle: whose muzzle effect (heavy or photon: its make script's numbers), its flash and fireball this many times theirs; the
# heavy's bells are 2.8 times its turret's)
# the Fixed Photon Autocannon: the 2.5 m turret's cells, orbs and rate (4 a second, a cell a load), a muzzle effect of its own at
# its bell's size (2.8 times the 2.5 m turret's barrels'), half the 5 m Rocket Launcher's cost and weight
GUNS["autocannon"] = dict(power=POWER_25, stem="FixedPhotonAutocannon", turret="PhotonAutocannon", ns="photon-autocannon", name="Fixed Photon Autocannon (Future Tech)",
                          ammo=("AmmoItem", "Ammo", "Round"), fx="fx:PhotonOrbMuzzles", glow="material:EmissiveWhite", light=BLUE, order=16,
                          reach=photon.RANGE, about=photon.AMMO_NAME, large=True, times=0.5, cost=3, eyes=(720, 720, 720, 240),
                          muzzle=("photon", 1.0, 1.7), mount="Down", parts=photon.PARTS, forge="forge_fixed_heavy.py --photon",
                          fire_sound="event:/LASER/FixedPhotonFire") # (its own: the Abrams and the ARCHER blended, the user)
# the Fixed Artillery Cannon: its own 155 mm shells (own_ammo: artillery_shell.py, their muzzle effect with them), a shell a load,
# RELOAD s to load the next; its whole gun the part of its own, sliding back the forge's recoil in its cradle at recoil m/s while
# the trigger is held and out again as it's let go (the game moves a block's part only while it fires, never each shot: a press
# of the trigger is a kick, its first shot as it starts), a precise collider on it (solid_part: rounds strike the barrel where it
# rests); a light menu with nothing lit (light_only: nothing on it glows:
# evening, the user: "make sure all the new weapons... have the
# white twins for its effects and projectiles", no lights till then), starting amber as the ship turrets'; its own shot; the
# Cruiser Turret's reload and empty sounds (turret); twelve times
# the Rocket Turret's parts and weight (cost, rt_mass) and the 5 m guns' health a kilogram (tier), 725 power (the 5 m turrets')
GUNS["artillery"] = dict(stem="FixedArtilleryCannon", turret="CruiserTurret", ns="cruiser-turret", name="Fixed Artillery Cannon (Future Tech)",
                         own_ammo=True, glow="material:PlasmaGlow", light=(1.0, 0.50, 0.12), light_only=True, solid_part=True, order=17,
                         reach=projectile("artillery_cannon_shell")["rangeM"], about="155 mm Shell", large=True, capacity=1, reload=4.0,
                         recoil=12.0, mount="Down", power=725, cost=12, rt_mass=12, tier="5m",
                         parts=[("UltraResistantPlate", 6), ("AdvancedCompressor", 3)], forge="forge_fixed_artillery.py",
                         fire_sound="event:/LASER/ArtilleryCannonFire",
                         description=" • Max Firing Range - 1500m (5 m: 1200m; 2 m: 900m)\n • Ammo Type - 155 mm Shell (5 m: 105 mm Shell; 2 m: 40 mm Shell)")
TECH_KIND = {"plasma": "plasma", "ion": "ion", "rail": "plasma", "gatling": "laser"}   # the advanced parts each takes on top of its
#   cost (turretbase.TECH: the railgun a plasma weapon, the gatling a laser one)
LAUNCHER = "Blocks/RocketLauncher/500"   # the game's 5 m Rocket Launcher: the large ones' footprint, ports, cost and weight
LARGE_TIMES = 1                          # the large ones weigh this many times the Rocket Launcher
# what each costs: the game's 2.5 m Rocket Turret's parts (plates, tubes, motors, motherboards) this many times (a gun's
# own "cost" else), plus its tech parts (the user: "lets bring the material cost up a bit more to be more in line
# with the heavy artillery turret, so the gun emplacements have more health than regular turrets and cost more to build";
# the artillery 6 times; the Gatling Cannon's and Rocket Launcher's parts before): the 5 m ones the artillery's, the small ones
# a third of it
COST_LARGE, COST_SMALL = 6, 2
# its smaller sizes (sizes of its card: kind_of), on their own shells (own_ammo: artillery_shell.KINDS), 900 m (night,
# the user): the 5 m one the howitzer a third its size, its gun sliding back as the 15 m one's (as fast: recoil m/s for its
# third of the slide), the 5 m guns' health, power and cost (tier, COST_LARGE); the 2 m one its barrel alone, static (no part of
# its own), mounted any side, the Plasma Cannon's health and weight (counterpart), its own parts (own_recipe: the Rocket
# Turret's COST_SMALL times, x1.25 as the small ones'); each its own shot, higher-pitched (tools/audio/mix_naval_shot.py)
GUNS["artillery5"] = dict(GUNS["artillery"], stem="FixedArtilleryCannon5", kind_of="artillery", own_ammo="105",
                          reach=projectile("artillery_cannon_shell_105")["rangeM"], about="105 mm Shell", reload=3.0, recoil=4.0,
                          power=POWER_LARGE, cost=COST_LARGE, rt_mass=None, tier="5m", description=None,
                          parts=[("UltraResistantPlate", 3), ("AdvancedCompressor", 2)], forge="forge_small_artillery.py --size 5",
                          fire_sound="event:/LASER/ArtilleryCannon5Fire")
GUNS["artillery2"] = dict(GUNS["artillery"], stem="FixedArtilleryCannon2", kind_of="artillery", own_ammo="40",
                          reach=projectile("artillery_cannon_shell_40")["rangeM"], about="40 mm Shell", large=False, static=True,
                          recoil=None, reload=1.5, power=POWER_SMALL, cost=COST_SMALL, rt_mass=None, tier=None, mount=None,
                          solid_part=False, counterpart="PlasmaCannon", own_recipe=True, description=None,
                          parts=[("UltraResistantPlate", 1), ("AdvancedCompressor", 1)], forge="forge_small_artillery.py --size 2",
                          fire_sound="event:/LASER/ArtilleryCannon2Fire")
# the 15m Artillery's gun (night, the user: "a copy of the 15m fixed artillery, call it just "15m Artillery" allow the
# 15m copy to be a hinge block as well as a gun without scripts"): the Fixed Artillery Cannon's cradle and gun as the head its
# hinge (tools/fixed/hinge_base.py, written after it) makes on a grid of its own and turns about the trunnions
# (forge_hinge_artillery.py); no card of its own (the hinge makes it), its shots along its barrel (no bending onto the
# crosshair: the hinge aims it), its ammo and power through the hinge (no ports of its own); two thirds of the fixed one's cost
# and weight, the base the rest
GUNS["artillery15"] = dict(GUNS["artillery"], stem="Artillery15Gun", name="15m Artillery Gun", hinge="15m Artillery", mount=None,
                           cost=8, rt_mass=8, parts=[("UltraResistantPlate", 4), ("AdvancedCompressor", 2)], description=None,
                           forge="forge_hinge_artillery.py")
HINGE_TOP = "c694cfe6-d7a0-4e50-9cfa-b892a97c0e4a"         # the game's hinge head's top (its connection groups; ours: its own type)
TOP_TYPES = "System/MechanicalBlockTopTypes/HingeTop.def"   # (the game's hinge heads' type, copied as ours)
MECH_CONVEYOR = "1926d161-dab1-46c9-8cb7-9c52235d6940"      # the game's conveyor link across a joint (the block's one node)
CONVERGE = "b5f08a2c-e0ea-469e-8a6d-3ae42b4d810e"           # the Gatling Cannon's shots bent onto the crosshair (30 degrees)
TOP_KEYS = {"6efd460b-fcaa-4b63-88ea-81c589123e29": ("MechanicalBlockComponent", "MechanicalTopComponent"),   # (the game's
            "516b2cbb-9e59-4d50-bb43-40138d01727f": ("MechanicalConveyorComponent", "MechanicalConveyorComponent")}   # heads' keys)
STATIC = ("Conditional", "SubpartDummy", "SubPrefab", "SubRoot", "SubContainer", "SubModel", "Spin", "SubModelComp")   # (the
#   gatling's spinning part's definitions: a static gun has none)
SUBPART_COMPONENTS = {"2425eae6-b88d-459f-977e-14fbf8c8b43d": "ConditionalSubPartsComponent",   # (the gatling client's own
                      "76b2c32d-d7df-4ac9-a09a-eab280142633": "FixedProjectileWeaponAnimatorComponent"}   # inserts for it)
# the Gatling Cannon's definitions the copies start from (their own ids)
V = dict(
    Binding="b9b0a4b5-5f6f-4e3e-beec-2008182a00ff", ServerPrefab="b5ef9ba0-0683-420d-942c-a113fe3fc7bf",
    ServerComp="0695ae2a-4289-43ba-9fd6-052957c28e13", ClientPrefab="a9a5fc56-596e-4020-95fa-fca5f09ed97d",
    ClientComp="49dece35-7926-43b1-9f21-9fe728117627", Powerable="46562d2d-dee2-4469-85ea-fdf4743e2db3",
    BlockModel="7f26ada9-f600-49ca-bd41-6029302efe98", Breakable="f98c1368-8450-42a1-aa94-5c8cbf8a9a51",
    Conditional="e3be3884-b429-42fd-8b45-5209f2055369", SubpartDummy="1c4e2d84-571a-4574-ab85-3b331bbd9a1e",
    Weapon="bae4fc36-8d93-4be4-a666-27d9b03dba66", Inventory="45967b54-2b2e-4220-bc59-d2d0c151d434",
    Audio="256d6569-6f06-4ada-98a5-c23d5fee3a7f", WeaponFx="5362ad62-3850-4b80-8644-3b04db4716de",
    BlockFx="3dfc1683-c520-4b86-a802-63e3d8e8b9ac", SubPrefab="a8ba22ae-c758-4a33-85c5-ebcb3c490aae",
    SubRoot="6b659ad5-605d-4d6c-a5e1-22e2428478d1", SubContainer="9f0bd421-9d8a-4148-b723-9aeff75e3183",
    SubModel="62c0e932-eb57-4a68-9798-d7f5846ee1cc", Spin="1fba4f03-8dc0-4c9d-a2d4-d7958d8deca1",
    SubModelComp="93ea233f-f9b6-4b81-8d45-3a000329b90b",
    BaseModel="552e77e3-c164-4aa3-827e-d127dd93370c", FracturedModel="eeac7a48-6730-4f46-a69c-b726d8dd4ca1",
    DeformedModel="8fbdd663-796f-4f7e-bd8b-617dce2b6396", OculusModel="ae4f24c8-1b49-4641-99f9-82fa14730ac3",
    Icon="abc79d27-c24a-4a7b-89b9-f33b2c756f27",
)
COPIES = [   # (the gatling's file, ours (with {stem}), its own id's key)
    ("GatlingCannon200.partialdef", "{stem}.partialdef", "Binding"),
    ("GatlingCannon200_Server.partialdef", "{stem}_Server.partialdef", "ServerPrefab"),
    ("GatlingCannon200_ServerComposition.partialdef", "{stem}_ServerComposition.partialdef", "ServerComp"),
    ("GatlingCannon200_Client.partialdef", "{stem}_Client.partialdef", "ClientPrefab"),
    ("GatlingCannon200_ClientComposition.partialdef", "{stem}_ClientComposition.partialdef", "ClientComp"),
    ("GatlingCannon200_WeaponsPowerableBlockDefinition.partialdef", "{stem}_PowerableBlockDefinition.partialdef", "Powerable"),
    ("GatlingCannon200_BlockModelDefinition.partialdef", "{stem}_BlockModelDefinition.partialdef", "BlockModel"),
    ("GatlingCannon200_BreakableBlockDefinition.partialdef", "{stem}_BreakableBlockDefinition.partialdef", "Breakable"),
    ("GatlingCannon200_ConditionalSubPartsDefinition.def", "{stem}_ConditionalSubPartsDefinition.def", "Conditional"),
    ("GatlingCannon200_SubPart.def", "{stem}_SubPartDummy.def", "SubpartDummy"),
    ("GatlingCannon200_ProjectileWeaponDefinition.def", "{stem}_ProjectileWeaponDefinition.def", "Weapon"),
    ("GatlingCannon200_InventoryDefinition.def", "{stem}_InventoryDefinition.def", "Inventory"),
    ("GatlingCannon200_ProjectileWeaponAudioDefinition.partialdef", "{stem}_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    ("GatlingCannon200_Client_ProjectileWeaponEffectsDefinition.def", "{stem}_ProjectileWeaponEffectsDefinition.def", "WeaponFx"),
    ("GatlingCannon200_Client_Weapons(Hitscan)_BlockEffectsComponentDefinition.partialdef", "{stem}_BlockEffectsComponentDefinition.partialdef", "BlockFx"),
    ("Subpart/GatlingGun200_Subpart_Client.def", "{stem}_OculusPrefab.def", "SubPrefab"),
    ("Subpart/GatlingGun200_Subpart_Client_Composite.def", "{stem}_OculusRoot.def", "SubRoot"),
    ("Subpart/GatlingGun200_BarrelContainer.def", "{stem}_OculusSpinner.def", "SubContainer"),
    ("Subpart/GatlingGun200_Barrel.def", "{stem}_Oculus.def", "SubModel"),
    ("Subpart/GatlingGun200_Subpart_Client_InfiniteRotationAnimationDefinition.def", "{stem}_OculusSpin.def", "Spin"),
    ("Subpart/GatlingGun200_Subpart_ModelComponentDefinition.def", "{stem}_OculusModelComponent.def", "SubModelComp"),
]
MODELS = {"BaseModel": "base", "FracturedModel": "fractured", "DeformedModel": "deformed", "OculusModel": "oculus"}
STEMS = {"base": "_Base", "fractured": "_Fractured", "deformed": "_Deformed", "oculus": "_Oculus", "eye": "_Eye"}



def loop_sounds():
    """The mod's looping sound events' names (tools/audio/make_audio.py's SOUNDS with loop)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "audio"))
    import make_audio
    return {e["name"] for e in make_audio.SOUNDS if e.get("loop")}

def mat_of(part):
    m = part.split("-", 1)[1]
    return m[:-len("_Subpart")] if m.endswith("_Subpart") else m


def entities(o):
    """Every entity object builder in a prefab's tree (a dict with Definition and ObjectBuilders)."""
    if isinstance(o, dict):
        if "Definition" in o and "ObjectBuilders" in o:
            yield o
        for v in o.values():
            yield from entities(v)
    elif isinstance(o, list):
        for v in o:
            yield from entities(v)


def drop_inserted(delta, keys):
    """A delta-encoded keyed list (a composition's Components, a prefab's ObjectBuilders) without some of its own inserted
    entries (keys): their keys and inserts gone, the later entries' places moved down."""
    gone = sorted(delta["Keys"].index(k) for k in keys if k in delta["Keys"])
    inserted = {c["Index"] for c in delta["Changed"] if c["Kind"] == "Insert"}
    if len(gone) != len(keys) or any(i not in inserted for i in gone):
        raise Fail(f"the gatling's client doesn't insert {sorted(keys)} of its own any more")
    delta["Keys"] = [k for k in delta["Keys"] if k not in keys]
    delta["Changed"] = [dict(c, Index=c["Index"] - sum(1 for i in gone if i < c["Index"])) for c in delta["Changed"] if c["Index"] not in gone]


def place_entity(ent, pos):
    """An entity's own place in its parent (its child transform), with no turn."""
    for ob in ent["ObjectBuilders"]:
        v = ob.get("Value")
        if isinstance(v, dict) and v.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
            v["TransformWithEulerHint"]["Transform"].update({"Position": vec(*pos), "Orientation": {"X": 0, "Y": 0, "Z": 0, "W": 1}})
            v["TransformWithEulerHint"]["EulerHint"] = vec(0, 0, 0)
            return
    raise Fail("the gatling's barrel part has no place of its own any more (a child transform)")


_DEFS = []
_PHOTONS = {}
_LARGE = {}


def photons(vanilla):
    """The fixed laser gatlings' photons and Photon Cells (photon_cell.py), written once a run. Returns their ids."""
    if not _PHOTONS:
        import photon_cell
        _PHOTONS.update(photon_cell.write(vanilla))
    return _PHOTONS


def large_ammo_of(vanilla):
    """The 5 m guns' own ammo and bigger shots (large_ammo.py), written once a run. Returns their ids by gun (ion, rail, plasma)."""
    if not _LARGE:
        import large_ammo
        _LARGE.update(large_ammo.write(vanilla))
    return _LARGE


def game_defs(vanilla):
    """The mod's definitions and the game's, read down their Copy chains (tools/check_prefabs.py's)."""
    if not _DEFS:
        import check_prefabs
        from fttools import tool_cache
        _DEFS.append(check_prefabs.Defs(check_prefabs.index([ROOT / "sdkmod" / "LASER" / "Assets"]),
                                        check_prefabs.index([vanilla], tool_cache() / "check_prefabs" / "vanilla_index.json")))
    return _DEFS[0]


def resolved_items(defs, guid, key):
    """A keyed list (a recipe's items) down its Copy chain: its base's entries with the copy's changes (updates in place)."""
    f, v, m = defs.get(guid)
    node, base = m.get(key), defs.base(guid)
    if isinstance(node, list):
        return [dict(e, Value=dict(e["Value"])) for e in node]
    items = resolved_items(defs, base, key) if base else []
    if isinstance(node, dict) and node.get("$DeltaEncoded"):
        if node.get("Removed") or any(c["Kind"] != "Update" for c in node.get("Changed", [])) or node.get("Keys") != [e["Key"] for e in items]:
            raise Fail(f"a recipe's {key} ({guid}) changes its base in a way this doesn't know")
        for c in node["Changed"]:
            items[c["Index"]]["Value"].update(c["Value"])
    return items


def own_muzzle(vanilla, assets, put_def, S, lay, muzzle, stem):
    """A fixed photon gun's own muzzle effect: its turret's (laserfx.autocannon_orb_effects' muzzle and the Plasma Artillery's
    fireball, laserfx.cannon_blast) at its own bells' size (the layout's bore and mouth); muzzle: (whose: heavy or photon, its
    flash and its fireball this many times theirs). Returns (its set's id, its particles' longest life)."""
    whose, flash, fireball = muzzle
    src = heavy if whose == "heavy" else photon
    extra = dict(orb=heavy.ORB, trail=heavy.TRAIL, flash=heavy.FLASH * flash, muzzle_light=heavy.MUZZLE_LIGHT, plasma_blast=True) if whose == "heavy" else {}
    spec = laserfx.autocannon_orb_effects(src.COLOUR, src.CORE, lay["bore"], lay["mouth"], src.BLAST, **extra)
    mine = {}
    for v in laserfx.AC_VARIANTS:
        m = spec["PhotonOrbMuzzle" + v]
        m["emitters"].update(laserfx.near_camera(laserfx.cannon_blast(src.COLOUR, src.CORE, src.FIREBALL * fireball), laserfx.AC_NEAR_MUZZLE))
        m["once"] = round(max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for e in m["emitters"].values()) + 0.05, 3)
        mine[f"{stem}Muzzle" + v] = m
    fx = laserfx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), mine,
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))   # (the Plasma Cannon's plasma pictures)
    one = laserfx.write_set(vanilla, put_def, lambda key: S("fx:" + key), f"{stem}Muzzles", list(fx.values()))
    life = max(e.get("start", 0) + e["life"] + e.get("life_var", 0) for m in mine.values() for e in m["emitters"].values())
    return one, life


def make(gun, vanilla, gat):
    g = GUNS[gun]
    stem = g["stem"]
    S = lambda name: stable_id(f"fixed-{gun}:" + name)   # noqa: E731
    T = lambda name: stable_id(g["ns"] + ":" + name)     # noqa: E731  (the turret's ids)
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / stem
    turret = ROOT / "sdkmod" / "LASER" / "Assets" / g["turret"]
    layout_file = ROOT / "tools" / "fixed" / f"{gun}.json"
    if not (assets / f"{stem}_Base.fbx").exists() or not layout_file.exists():
        script, *args = (g.get("forge") or "forge_fixed_gun.py").split()
        if g.get("hinge"):   # (its hinge's folder first)
            raise Fail(f"forge it first: blender --background --factory-startup --python tools/fixed/{script} -- "
                       f"{assets.parent / hinge_base.STEM} {assets}")
        raise Fail(f"forge it first: blender --background --factory-startup --python tools/fixed/{script} -- "
                   f"{'' if g.get('forge') else gun + ' '}{assets}{''.join(' ' + a for a in args)}")
    lay = read_json(layout_file)
    glow = T("paint:" + g["glow"])   # (its turret's glow in the paint colour: tools/paint.py)
    if g.get("photons"):   # (its own flying photons and their ammo)
        p = photons(vanilla)
        q = p["large"] if g.get("large") else p # (the 5 m one: Large Photon Cells)
        item, ammo, round_, effect = q["item"], q["ammo"], q["round"], p[g["photons"]]
        found = {"glow": (glow, "*.def")}
    elif g.get("large_ammo"):   # (its own ammo, its shot as much bigger as its oculus: large_ammo.py)
        p = large_ammo_of(vanilla)[g["large_ammo"]]
        item, ammo, round_, effect = p["item"], p["ammo"], p["round"], p["effect"]
        found = {"glow": (glow, "*.def")}
    elif g.get("own_ammo"):     # (the Fixed Artillery Cannon's 155 mm shells and its shot's look: artillery_shell.py)
        import artillery_shell
        p = artillery_shell.write(vanilla, lay, g["own_ammo"] if isinstance(g["own_ammo"], str) else "155")
        item, ammo, round_, effect = p["item"], p["ammo"], p["round"], p["effect"]
        found = {}
    else:
        item, ammo, round_ = (T(k) for k in g["ammo"])
        effect = T(g["fx"])
        found = {"ammo item": (item, "*.def"), "ammo": (ammo, "*.def"), "round": (round_, "*def"), "shot's look": (effect, "*.def"),
                 "glow": (glow, "*.def")}
    for what, (guid, pattern) in found.items():   # (the turret's make script writes them)
        if not any(f'"Guid": "{guid}"' in read_text(f) for f in turret.glob(pattern)):
            raise Fail(f"{g['name']}: its turret's {what} ({guid}) isn't in {turret}: run its make script first")

    def tdef(kind):
        f = turret / f"{g['turret']}_{kind}.partialdef"
        d = read_json(f if f.exists() else f.with_suffix(".def"))["$Value"]
        return d.get("Manipulator", d)
    t_weapon, t_audio, t_fx, t_block = (tdef(k) for k in ("ProjectileWeaponDefinition", "ProjectileWeaponAudioDefinition",
                                                          "ProjectileWeaponEffectsDefinition", "PowerableBlockDefinition"))
    for k in ("RoundsPerMinute", "ReloadTime", "MaxCapacity"):   # (what its copy leaves to the game's definition it copies)
        if t_weapon.get(k) is None:
            t_weapon[k] = game_defs(vanilla).field(t_weapon["Guid"], (k,))
            if t_weapon[k] is None:
                raise Fail(f"{g['name']}: its turret's weapon has no {k}, nor the game's definitions it copies")
    large = bool(g.get("large"))
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Recipe=S("Recipe"))
    ID.update({k: S(k) for k in LIGHT_IDS})   # (its light's: the light menu)
    block_kind = stable_id(f"fixed-{g['kind_of']}:BlockKind") if g.get("kind_of") else ID["Kind"]   # (a large one: its small one's)
    if g.get("hinge"):   # (a hinge's head: its top type, its own top definition and its convergence)
        ID.update(Top=S("MechanicalTop"), TopType=S("TopType"), Converge=S("ConvergeTargeting"))
    meta(assets, ID["Folder"])
    written = set()

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
        written.update((name, name + ".meta"))

    # ---- the models: the forged files' metas, the .model files (the game's materials on our slots; the glow its turret's)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):
        if not m.with_suffix("").exists():
            m.unlink()
    for f in sorted(assets.iterdir()):
        if f.name.startswith((stem + "_",) + (("Bell" + stem + "_",) if gun in BELL_GUNS else ())) and f.suffix.lower() in (".fbx", ".gltf", ".png"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
            written.update((f.name, f.name + ".meta"))
    ids = {lay["glow"]: glow}
    if uses_mandel(lay["materials"]): # (the plasma guns' oculus the Cruiser Turret's terraced bowl: tools/ftbowl.py)
        ids[MANDEL] = mandelbrot_glow(vanilla, assets, stem, S)
        written.update(f.name for f in assets.iterdir() if f.name.startswith((stem + "Mandelbrot", stem + "PaintMandelbrot", stem + "LitMandelbrot")))
    for src in MATERIAL_SOURCES + [GATLING + "/Models/NonFractured/GatlingCannon.model", "Blocks/Welder/350/Models/NonFractured/Welder350.model"]: # (the 5 m stands' welder body)
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():
        ids.setdefault(n, ref)
    shared = paint.write(vanilla, assets)
    ids.update(shared["unpainted"])   # (its panels and decals: not taking paint)
    lights = lit_glow(vanilla, assets.parent / paint.SHARED,   # (its body's lights: the light menu's; shared by the fixed guns)
                      tuple(stable_id("laser-light:" + k) for k in ("off:Image", "off:Texture", "off:Material", "lit:Material")))
    zero = vec(0, 0, 0)
    parts_ = ("oculus", "eye")   # (the parts of their own: no place on the grid, no precise collider, the shared collision box)

    def write_models(models, lay_, prefix, idfn):   # (the .model files: the game's materials on the forge's slots)
        out = {}
        for key, kind in models.items():
            used = lay_["materials"][kind]
            assigns = []
            for n in sorted(set(m for lod in used.values() for m in lod)):
                base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
                ref = ids.get(n) or ids.get(base)
                if not ref:
                    raise Fail(f"{g['name']}: no game material for slot {n}")
                if n == lay_["glow"] and kind in paint.BLOCK_KINDS:   # (its body's lights: unlit; lit in the light's colour while it
                    ref = lights["off"]                               # works, graft_light below; the still oculus copies keep paint)
                # (the block's panels take paint, its spinning parts' too: they're drawn in its paint, as its moving parts)
                assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared, moving=True)})
            part = prefix + STEMS[kind]
            collision = files.get(part + "_collision.gltf") or (shared["collider"] if kind in parts_ else None)   # (paint.py)
            model = {
                "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
                "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
                "$Value": {
                    "MaterialAssignments": assigns,
                    "MaterialStateOverrides": [],
                    "GeometryAssets": [
                        {"AssetReference": "{G}" + files[part + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
                         "UsedMaterials": used[str(lod)],
                         "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 and kind not in parts_ else zero,
                                             "Rotation": zero, "Scale": 1}}
                        for lod in range(len(used))],
                    "SnapToGrid": False,
                    "SuggestedModelSize": None,
                    "CollisionShapesAsset": {"AssetReference": "{G}" + collision if collision else None, "GroupsByFracture": [],
                                             "GeneratePreciseCollider": kind not in parts_ or (kind == "oculus" and bool(g.get("solid_part")))},
                # (the oculus: none, as the turrets' oculi; the artillery's whole gun one, so rounds strike its barrel)
                },
            }
            f = assets / (part + ".model")
            if not f.exists() or read_json(f) != model:
                put(f, to_json(model))
            out[key] = idfn(key)
            meta(f, out[key], material_unlock(lay_, kind))
            written.update((f.name, f.name + ".meta"))
        return out
    static = bool(g.get("static"))   # (nothing on it moves: no part of its own, no oculus model)
    models = {k: v for k, v in MODELS.items() if not (static and k == "OculusModel")}
    model_ids = write_models(dict(models, **({"EyeModel": "eye"} if lay.get("eyes") else {})), lay, stem, S)
    lay_bell = None
    if gun in BELL_GUNS:   # (its lightless copy's shape: forge_fixed_gun.py --bell, no claws, the Plasma Cannon's bell)
        bell_file = ROOT / "tools" / "fixed" / f"{gun}_bell.json"
        if not bell_file.exists() or not (assets / f"Bell{stem}_Base.fbx").exists():
            raise Fail(f"forge its lightless copy's shape first: blender --background --factory-startup --python "
                       f"tools/fixed/forge_fixed_gun.py -- rail {assets}{' --large' if large else ''} --bell")
        lay_bell = read_json(bell_file)
        write_models(MODELS, lay_bell, "Bell" + stem, lambda k: S("bell:" + k))

    # ---- the definitions: the gatling's, ids swapped
    icon = files[f"{stem}_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in models:
        mapping[V[key]] = model_ids[key]
    mapping.update({LIGHT_IDS[k]: ID[k] for k in LIGHT_IDS})
    docs = {dst.format(stem=stem): (json.loads(swap(read_text(gat / src), mapping)), key) for src, dst, key in COPIES
            if not (static and key in STATIC)}
    if not g.get("no_light"):
        docs.update({dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in light_copies(stem)})

    def manip(name):
        d = docs[name.format(stem=stem)][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    if static:   # (the gatling's spinning part's components gone from its client: its own inserts, their tag slots)
        comp = manip("{stem}_ClientComposition.partialdef")
        drop_inserted(comp["Components"], SUBPART_COMPONENTS)
        slots = comp["TagSlots"]["ModifiedKeys"]
        if sorted(e["$Key"] for e in slots if e["$Value"] in SUBPART_COMPONENTS) != sorted(SUBPART_COMPONENTS.values()):
            raise Fail("the gatling's client tag slots aren't as they were (its spinning part's components)")
        comp["TagSlots"]["ModifiedKeys"] = [e for e in slots if e["$Value"] not in SUBPART_COMPONENTS]
        drop_inserted(manip("{stem}_Client.partialdef")["_entity"]["ObjectBuilders"], SUBPART_COMPONENTS)
    if g.get("hinge"):
        hinge_head(vanilla, docs, manip, stem, ID)

    # the block: its name, icon, recipe, density, menu entry, power (POWER_SMALL or POWER_LARGE, or its own)
    manip("{stem}_PowerableBlockDefinition.partialdef").update(
        {"UIData": {"Name": g["name"], "Icon": "{G}" + icon}, "Recipe": ID["Recipe"], "Density": ID["Density"], "BlockKind": block_kind,
         "ConsumedResource": {"Amount": g.get("power") or (POWER_LARGE if g.get("large") else POWER_SMALL)}})
    if large:   # (the 5 m Rocket Launcher's breakage and PCU)
        rl_block = read_json(vanilla / LAUNCHER / "RockerLauncher500_RocketLauncherPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
        manip("{stem}_PowerableBlockDefinition.partialdef").update(
            {"Fragility": rl_block["Fragility"], "PCU": game_defs(vanilla).field(rl_block["Guid"], ("PCU",)) or 300})

    # its model: whole, damaged, broken; its dummies (the gatling's, moved: its ports where the gatling's are, its oculus's place,
    # its shots' just ahead of the oculus's pupil); its build stages
    bm = manip("{stem}_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    gm = read_json(gat / "GatlingCannon200_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    theirs = {(c["Value"]["Name"] or c["Value"]["Type"]): c["Value"] for c in gm["Dummies"]["Changed"]}
    need = ("ConveyorBack01", "ConveyorBottom01", "Particles", "82c73d56-c77f-4ba7-a0a5-7f1438dd576b", "Subpart", "Barrel", "MuzzleFlash")
    if any(n not in theirs for n in need):
        raise Fail(f"the game's Gatling Cannon's dummies aren't as they were (it has {sorted(theirs)})")

    def moved(d, pos, fracture=None, dtype=None):
        d = json.loads(json.dumps(d))
        d["Transform"]["Transform"]["Position"] = block_space(pos)
        if fracture is not None:
            d["SupportingFracture"] = {"Id": fracture}
        if dtype:
            d["Type"] = dtype
        return d
    mx, my, mz = lay.get("muzzle_at") or (0, lay["muzzle"], 0)   # (where its shots leave: the gatling's top emitter)
    if lay.get("no_ports"):   # (a hinge's head: its ammo through the hinge)
        ports = []
    elif large and not lay.get("ports"):   # (the 5 m Rocket Launcher's large ports, where its are: ours have its footprint)
        rl_model = read_json(vanilla / LAUNCHER / "RockerLauncher500_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
        rl_dummies = {c["Value"]["Name"]: c["Value"] for c in rl_model["Dummies"]["Changed"]}
        if any(n not in rl_dummies or not rl_dummies[n].get("HighlightSection") for n in ("ConveyorBack", "ConveyorBottom")):
            raise Fail("the game's Rocket Launcher's conveyor port dummies aren't as they were")
        ports = [(n, dict(json.loads(json.dumps(rl_dummies[n])), SupportingFracture={"Id": "Fracture_01"}))
                 for n in (lay.get("large_port_names") or ("ConveyorBack", "ConveyorBottom"))]   # (the 5 m guns' tube-wide housing: its back's only)
        if lay.get("large_ports"):   # (a footprint of its own: its own ports' places, the launcher's dummies moved there)
            ports = [(n, moved(rl_dummies[n], tuple(pos), "Fracture_01")) for n, pos in lay["large_ports"].items()]
        if lay.get("side_ports"): # (the welder stand's small side ports, the welder's own dummies there: night,
            #   the user: "lets give the sides of all the fixed 5m weapons, their small conveyor ports here from the welder model")
            ports += welder_side_ports(vanilla, lay["side_ports"], moved)
    else:   # (the Gatling Cannon's small ones where ours are: the small guns' back and underside; the smaller artillery's underside)
        ports = [(n, moved(theirs[n], lay["ports"][face], "Fracture_01")) for n, face in (("ConveyorBack01", "back"), ("ConveyorBottom01", "bottom"))
                 if face in lay["ports"]]
        if not ports:
            raise Fail(f"{g['name']}: its layout places no port")
    barrels = lay.get("barrels") or [(mx, my, mz)]   # (the rotary's: each barrel's mouth; the weapon fires its barrel dummies in turn)
    dummies = ports + [
        ("Particles", moved(theirs["Particles"], lay["particles"])),
        ("ConstructionParticles", moved(theirs["82c73d56-c77f-4ba7-a0a5-7f1438dd576b"], lay["construction"])),
        *((("Subpart", moved(theirs["Subpart"], (0, lay["oculus"], 0), dtype=ID["SubpartDummy"])),) if not static else ()),
        *((f"Barrel{i or ''}", dict(moved(theirs["Barrel"], tuple(p)), Name=f"Barrel{i or ''}")) for i, p in enumerate(barrels)),
        ("MuzzleFlash", moved(theirs["MuzzleFlash"], (mx, my + 0.05, mz))),
        *((("Pivot", hinge_base.pivot_dummy(lay["pivot"])),) if g.get("hinge") else ()),
    ]
    bm["Dummies"] = {"$DeltaEncoded": True, "Keys": [S("dummy:" + n) for n, _ in dummies],
                     "Changed": [{"Kind": "Insert", "Index": i, "Value": d} for i, (_, d) in enumerate(dummies)], "Removed": []}
    stage_mats = {}
    for kv in read_json(vanilla / "Blocks/RocketTurret/600/RocketTurret600_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            m = ch["Value"]["SetMaterial"]
            if m:
                stage_mats[m[:8]] = m
    parts = lay["parts"]["fractured"]
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE + (lay["glow"], "AtlasDecal_Stickers01", "AtlasDecal_Stickers02", "AtlasDecal_Parts02")]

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

    if g.get("mount"): # (mounted by its underside only, as the turrets it looks like:)
        manip("{stem}_PowerableBlockDefinition.partialdef")["MountPointGeneratorSettings"] = {"Directions": g["mount"]}

    # breaking: losing its body or its tip wrecks it
    manip("{stem}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}

    # its oculus: the gatling's spinning barrels' part (a client part the game adds at the "Subpart" dummy once the block works;
    # the fixed-weapon animator turns it while it fires), ours: its spinner on the oculus's axle, the oculus in it; the broken
    # and damaged models' still copy of it hidden while it's there
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    if static:
        if hide:
            raise Fail(f"{g['name']}: it's static, but its broken models have still copies of a part of its own ({', '.join(hide)})")
    else:
        oculus_part(g, gun, stem, lay, ID, S, docs, manip, model_ids, hide, vanilla, assets, put_def, written)

    # its weapon: its turret's ammo item, rate, load and reload; every shot one round (VisualsPerRound spends that many), no spread
    wpn = manip("{stem}_ProjectileWeaponDefinition.def")
    capacity = g.get("capacity") or t_weapon["MaxCapacity"]   # (items a load)
    if g.get("reload"):   # (its own time to load: s)
        t_weapon["ReloadTime"] = round(g["reload"] * 10_000_000)
    if g.get("ticks"):   # (its own rate: a shot every so many ticks)
        t_weapon["RoundsPerMinute"] = laserfx.rpm_for(g["ticks"])
        if laserfx.shot_ticks(t_weapon["RoundsPerMinute"]) != g["ticks"]:
            raise Fail(f"{g['name']}: {t_weapon['RoundsPerMinute']} rounds a minute isn't a shot every {g['ticks']} ticks")
    wpn.update({"RoundsPerMinute": t_weapon["RoundsPerMinute"], "ReloadTime": t_weapon["ReloadTime"], "MaxCapacity": capacity,
                "VisualsPerRound": 1, "MaxAngleDeviation": 0, "Recoil": 0,
                "AmmoTypes": [{"Key": S("ammo-type"), "Value": item}]})
    inv = manip("{stem}_InventoryDefinition.def")
    inv["WhitelistedItems"] = [item]
    if g.get("slots"):   # (as many of its heavier slugs as the others hold boxes)
        folders = (turret, ROOT / "sdkmod" / "LASER" / "Assets" / "LargeAmmo")
        mass = next(read_json(f)["$Value"].get("MassPerUnit") for folder in folders for f in folder.glob("*.def") if f'"Guid": "{item}"' in read_text(f))
        inv["MaxMass"] = g["slots"] * mass
    elif large:          # (the Rocket Launcher's)
        inv["MaxMass"] = read_json(vanilla / LAUNCHER / "RockerLauncher500_Rocket_InventoryDefinition.partialdef")["$Value"]["Manipulator"]["MaxMass"]
    server = manip("{stem}_Server.partialdef")["_entity"]["ObjectBuilders"]["Changed"]
    loaded = [c["Value"] for c in server if isinstance(c.get("Value"), dict) and c["Value"].get("$Type", "").endswith("ProjectileWeaponObjectBuilder")]
    if len(loaded) != 1:
        raise Fail("the gatling's prefab has no weapon state of its own any more")
    loaded[0].update({"Projectile": round_, "LoadedAmmoType": ammo, "LoadedAmmoItem": item})
    # its sounds: its turret's (the shot, its reload, the dry click), a silent "shooting" sound (the gatling's barrels' whir
    # otherwise: a looped shot stops as the trigger is let go)
    au = manip("{stem}_ProjectileWeaponAudioDefinition.partialdef")
    au.update({k: v for k, v in t_audio.items() if k != "Guid"})
    au["OnShootingAudio"] = PRESS_SOUND if g.get("kind_of", gun) == "gatling" else (t_audio.get("OnShootingAudio") or PRESS_SOUND)
    # (the fixed laser gatlings: no chain whir while they shoot, the user; their turret, the CIWS, keeps it)
    if g.get("fire_sound"):
        au["OnFireAudio"] = g["fire_sound"]
    if au.get("FireAudioIsLooped") and au["OnFireAudio"].rsplit("/", 1)[-1] not in loop_sounds():   # (played looped: a loop, or
        raise Fail(f"{stem}: its fire sound is played looped (its turret's), but {au['OnFireAudio']} isn't a loop")   # gaps)
    # its shot's look: its turret's, at the shot's own origin, facing along it (flying photons: a muzzle flash, kept for each
    # shot's flash's life)
    wfx = manip("{stem}_ProjectileWeaponEffectsDefinition.def")
    wfx.update({k: v for k, v in t_fx.items() if k != "Guid"})
    if g.get("photons"):
        wfx.update({"OnFireParticle": {"ParticleEffect": effect},
                    "MaxMuzzleEffectsAtTheSameTime": laserfx.slots(60 / laserfx.shot_ticks(t_weapon["RoundsPerMinute"]), p["flash_life"])})
    elif g.get("large_ammo"):   # (the turret's shot, bigger: as long-lived, as many kept)
        wfx["OnFireParticle"] = {"ParticleEffect": effect}
    elif g.get("own_ammo"):     # (its own, with its shells: kept for every shot's life)
        laserfx.weapon_effects(wfx, effect, 60 / laserfx.shot_ticks(t_weapon["RoundsPerMinute"]), p["life"])
    elif g.get("muzzle"):   # (its own, its bells' size, kept for every shot at its rate)
        one, life = own_muzzle(vanilla, assets, put_def, S, lay, g["muzzle"], "FixedHeavy" if g["muzzle"][0] == "heavy" else "FixedPhoton")
        laserfx.weapon_effects(wfx, one, 60 / laserfx.shot_ticks(t_weapon["RoundsPerMinute"]), life)
    elif wfx["OnFireParticle"]["ParticleEffect"] != effect:
        raise Fail(f"{g['name']}: its turret's shot isn't the effect it was ({effect})")

    # ---- its lights: the game's light menu (colour and brightness, its turret's glow's to start with, as bright as it was);
    # its body's glow lit in them while it works (the game's swap of the block's own models); no point light, no toggle
    lit_parts = sorted({x for k in paint.BLOCK_KINDS for x in lay["parts"][k] if x.endswith("-" + lay["glow"])})
    light = None
    if g.get("no_light"):   # (nothing on it glows: no light menu)
        if lit_parts:
            raise Fail(f"{g['name']}: its forged body glows ({', '.join(lit_parts)}), but it has no light menu")
    else:
        if not lit_parts and not g.get("light_only"):
            raise Fail(f"{g['name']}: its forged body has no glow ({lay['glow']}) for its light to light")
        if lit_parts and g.get("light_only"):
            raise Fail(f"{g['name']}: its forged body glows ({', '.join(lit_parts)}): give it a light menu that lights it")
        glow_x = light_range(vanilla)[2]
        light = graft_light(vanilla, docs, stem, ID, model_ids, lit_parts, g["light"], glow=glow_x, brightness=GLOW_STRENGTH / glow_x,
                            slot=lay["glow"], lit_material=lights["lit"], toggle=False)
        if MANDEL in ids:   # (its spinning bowl oculus: listed too, lit in its own picture,
            sw = manip("{stem}_ColoringMaterialSwapperDefinition.partialdef") # as the turrets' oculi)
            keys = sw["WorkingReplacementsMeshParts"]["ModifiedKeys"]
            have = {k["$Key"] for k in keys}
            keys += [{"$Key": x, "$Value": None} for x in sorted({x for k, ps in lay["parts"].items() if k not in paint.BLOCK_KINDS
                                                                  for x in ps if x.endswith("-" + MANDEL)}) if x not in have]
            if lit_mandel(sw, assets, stem) == 0:
                raise Fail(f"{g['name']}: its bowl oculus has no lit glow (ftmandel.mandelbrot_lit) or no {MANDEL} parts to light")

    # the 5 m tier's durability (turretbase.emplacement_fragility: 3 direct rocket hits, the user)
    if not large:   # (the small ones: their turret's; counterpart: another's)
        manip("{stem}_PowerableBlockDefinition.partialdef")["Fragility"] = counterpart(vanilla, g.get("counterpart") or g["turret"])[0]
    tier = g.get("tier") or ("5m" if large and g.get("cost", COST_LARGE) == COST_LARGE else None)
    if tier:
        manip("{stem}_PowerableBlockDefinition.partialdef")["Fragility"] = emplacement_fragility(
            vanilla, put_def, S("fragility"), f"{stem}_Fragility.partialdef", tier)
    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- cost and weight: TIMES the Gatling Cannon's (large: LARGE_TIMES the 5 m Rocket Launcher's): its recipe and build
    # time; its mass from its density's curve and its cells, as the game counts them
    if large:
        rl_block = read_json(vanilla / LAUNCHER / "RockerLauncher500_RocketLauncherPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
        defs = game_defs(vanilla)
        curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", defs.field(rl_block["Guid"], ("Density",)))["$Value"]["MassCurveModifier"]
        their_cells = collision_cells(vanilla / LAUNCHER / "Models" / "NonFractured" / "RocketLauncher500_collision.gltf")
        rl_recipe = rl_block["Recipe"]
        mix = {"CriticalItems": resolved_items(defs, rl_recipe, "CriticalItems"), "OptionalItems": resolved_items(defs, rl_recipe, "OptionalItems"),
               "BuildTimePerItem": defs.field(rl_recipe, ("BuildTimePerItem",))}
        times_ = g.get("times", LARGE_TIMES)
    else:
        template = by_guid(vanilla / "Templates" / "Blocks" / "BaseDefinitions", read_json(gat / "GatlingCannon200_WeaponsPowerableBlockDefinition.partialdef")["$Value"]["BaseDefinition"])
        tm = template["$Value"]["Manipulator"]
        curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", tm["Density"])["$Value"]["MassCurveModifier"]
        their_cells = collision_cells(gat / "Models" / "Fractured" / "GatlingCannon_Fractured.gltf")
        mix = by_guid(vanilla / "Blocks" / "GatlingCannon", tm["Recipe"])["$Value"]
        mix = mix.get("Manipulator") or mix
        times_ = TIMES
    their_mass = mass_of(their_cells, curve)
    # (its parts: the Rocket Turret's, cost times; its build time the game's gun's it copies)
    rt_template = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurretPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    rt_mix = by_guid(vanilla / "Blocks" / "RocketTurret", rt_template["Recipe"])["$Value"]
    rt_mix = rt_mix.get("Manipulator") or rt_mix
    mix = dict(mix, CriticalItems=rt_mix.get("CriticalItems"), OptionalItems=rt_mix.get("OptionalItems"))
    cost_ = g.get("cost", COST_LARGE if large else COST_SMALL)
    if not mix.get("CriticalItems"):
        raise Fail(f"{g['name']}: the game's recipe it copies has no parts")

    def times(items, kind):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": max(1, round(it["Value"]["Amount"] * cost_))}}
                for i, it in enumerate(items or [])] or None
    recipe = {"$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
              "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
              "$Value": {"Guid": ID["Recipe"],
                         "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"),
                                                     g.get("parts") or tech_parts(TECH_KIND[g.get("kind_of", gun)], "large" if large else "small"),
                                                     lambda p: S("recipe:part:" + p)),
                         "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}}
    if not large:   # (the small ones: their turret's parts, as many: its cost, health and the rockets that stop it; own_recipe:
        #   its own parts, x1.25 as the small ones' (turretbase.COST_SCALE), its counterpart's weight)
        _, (crit, opt), their_mass_now = counterpart(vanilla, g.get("counterpart") or g["turret"])
        if g.get("own_recipe"):
            scale_recipe(recipe["$Value"], "small")
        else:
            recipe["$Value"].update({"CriticalItems": [{"Key": S(f"recipe:critical:{i}"), "Value": dict(it["Value"])} for i, it in enumerate(crit)],
                                     "OptionalItems": [{"Key": S(f"recipe:optional:{i}"), "Value": dict(it["Value"])} for i, it in enumerate(opt or [])] or None})
    if large: # (x2, the 2.5 m one x1.25, turretbase.COST_SCALE; the small ones' are their turrets', already scaled)
        scale_recipe(recipe["$Value"], "turret" if g.get("power") == POWER_25 else "large")
    put_def(f"{stem}_RecipeDefinition.def", recipe, ID["Recipe"])
    n = collision_cells(assets / f"{stem}_Base_collision.gltf")
    if n != lay["cells"]:
        raise Fail(f"{g['name']}: its collision has {n} cells, its forge counted {lay['cells']}")
    mass = times_ * their_mass if large else their_mass_now   # (the small ones: their turret's mass)
    if large and (cost_ == COST_LARGE or g.get("rt_mass")):   # (the 5 m tier: as heavy as the 5 m turrets, the Rocket Turret's
        #   COST_LARGE times (the Rocket Launcher's before); rt_mass: its own times)
        mass = (g.get("rt_mass") or cost_) * mass_of(collision_cells(vanilla / "Blocks" / "RocketTurret" / "250" / "Models" / "NonFractured" / "Base" / "RocketTurret250_Base_collision.gltf"),
                               by_guid(vanilla / "Blocks" / "Shared" / "Density", rt_template["Density"])["$Value"]["MassCurveModifier"])
    k = (mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    put_def(f"{stem}_Density.def", {
        "$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(k, 4)}}, ID["Density"])

    # ---- build menu: Weapons, Static (beside the game's fixed weapons), its own group (a large one with a small one: that
    # one's kind, a size of it)
    # (a hinge's head: no card, its kind in no group; the hinge builds it as it is placed. A head card and a gun mount were
    # tried and pulled: Workshop Mod Content/Unused Mod Content)
    if g.get("hinge"):
        put_def(f"{stem}BlockKindDefinition.def", {
            "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
            "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Kind"], "Name": g["name"],
                       "Description": weapon_description(g["reach"], g["about"]) + f"\n • Hinge head - the {g['hinge']}'s gun (its hinge builds it)",
                       "OrderingPriority": 0, "BlockGroups": []}}, ID["Kind"])
    elif not g.get("kind_of"):
        put_def(f"{stem}BlockGroupDefinition.def", {
            "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
            "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Group"], "Name": g["name"], "Order": g["order"],
                       "Subcategories": [{"Key": S("group:subcategory"), "Value": STATIC_SUBCATEGORY}], "BlockKinds": []}}, ID["Group"])
        put_def(f"{stem}BlockKindDefinition.def", {
            "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
            "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Kind"], "Name": g["name"], "Description": g.get("description") or weapon_description(g["reach"], g["about"]),
                       "OrderingPriority": 0,
                       "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    for f in sorted(assets.iterdir()):   # (what this no longer writes; an effect's texture's picture kept with its comptex: the
        # picture is rewritten only when it changes, fteffects.write_texture)
        if f.name.endswith((".png", ".png.meta")) and f.name.split(".")[0] + ".comptex" in written:
            continue
        if f.is_file() and f.name not in written:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    if gun in LIGHTLESS: # (the user: lightless copies of the fixed guns shaped like tank turrets)
        if lay_bell is None:
            lightless.write(assets, stem, g["name"].replace(" (Future Tech)", " Lightless (Future Tech)"), f"fixed-{gun}-lightless:")
        else:   # (the railguns: the bell's shape, its shots from the bell's oculus, their shot without the claws' field)
            bell_fx = stable_id("large-ammo:fx:LargeRailShotBell") if large else T("fx:RailShotBell")
            at = {"Barrel": (0, lay_bell["muzzle"], 0), "MuzzleFlash": (0, lay_bell["muzzle"] + 0.05, 0), "Subpart": (0, lay_bell["oculus"], 0)}

            def bell_edit(f, body):
                for c in (body.get("Dummies") or {}).get("Changed", []):
                    d = c.get("Value") or {}
                    if d.get("Name") in at:
                        d["Transform"]["Transform"]["Position"] = block_space(at[d["Name"]])
                if f == f"{stem}_ProjectileWeaponEffectsDefinition.def":
                    body["OnFireParticle"]["ParticleEffect"] = bell_fx
            lightless.write(assets, stem, g["name"].replace(" (Future Tech)", " Lightless (Future Tech)"), f"fixed-{gun}-lightless:",
                            models_from={f"{stem}{STEMS[k]}.model": f"Bell{stem}{STEMS[k]}.model" for k in MODELS.values()},
                            edit=bell_edit, force=[f"{stem}_ProjectileWeaponEffectsDefinition.def"])
    per_second = 60 / laserfx.shot_ticks(t_weapon["RoundsPerMinute"])   # (the game fires on 60 Hz ticks)
    print(f"{g['name']}{' (5 m)' if large else ''} written: {assets} (block {ID['Powerable']}): {n} cells -> {mass_of(n, k):.0f} kg ({times_} x the "
          f"{'Rocket Launcher' if large else 'Gatling Cannon'}'s {their_mass:.0f}, {their_cells} cells); its turret's ammo {item}, {t_weapon['RoundsPerMinute']} a minute (~{per_second:.3g}/s), "
          f"{capacity} item(s) a load, {t_weapon['ReloadTime'] / 1e7:g} s to reload; oculus at {lay['oculus']} m, shots from {lay['muzzle']} m; "
          f"inventory {inv.get('MaxMass')} kg; hides {len(hide)} still oculus parts while it spins; "
          + (f"light menu: {len(lit_parts)} lit part(s), from {light['start']:g} of {light['top']} (glow x{light['glow']:g})" if light else "no lights")
          + (f"; its gun slides {lay['recoil']} m back at {g['recoil']} m/s while it fires" if g.get("recoil") else ""))
    if g.get("hinge"):   # (its hinge: the base it stands on)
        hinge_base.write(vanilla, g, lay, ID, ids, shared, mass_of(n, k), STATIC_SUBCATEGORY, mix.get("BuildTimePerItem"))


def hinge_head(vanilla, docs, manip, stem, ID):
    """A hinge's head (the 15m Artillery's gun): the game's hinge heads' top (a type of its own: only its hinge takes it) and
    their conveyor link (its ammo and power through the joint) added to the gatling's server and client, under the game's
    heads' keys; its own convergence, 0 degrees (its shots along its barrel: the hinge aims it, not the crosshair)."""
    top = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "HingeHead_MechanicalTopDefinition.def")
    if top["$Value"]["Guid"] != HINGE_TOP or not top["$Value"].get("ConnectionGroups"):
        raise Fail("the game's hinge heads' top isn't as it was (HingeHead_MechanicalTopDefinition.def)")
    top["$Value"].update(Guid=ID["Top"], Type=ID["TopType"])
    docs[f"{stem}_MechanicalTop.def"] = (top, "Top")
    kind = read_json(vanilla / TOP_TYPES)
    kind["$Value"] = {"Guid": ID["TopType"]}
    docs[f"{stem}_TopType.def"] = (kind, "TopType")
    conv = read_json(vanilla / GATLING / "GatlingCannon200_ConvergeTargetingDefinition.def")
    if conv["$Value"].get("Guid") != CONVERGE:
        raise Fail("the game's Gatling Cannon's convergence isn't as it was")
    conv["$Value"].update(Guid=ID["Converge"], MaxConvergenceAngle=0)
    docs[f"{stem}_ConvergeTargeting.def"] = (conv, "Converge")
    found = [c for c in manip("{stem}_ServerComposition.partialdef")["Components"]["Changed"]
             if c["Kind"] == "Insert" and (c.get("Value") or {}).get("Definition") == CONVERGE]
    if len(found) != 1:
        raise Fail("the gatling's server doesn't add its convergence as it did")
    found[0]["Value"]["Definition"] = ID["Converge"]
    types = {"MechanicalTopComponent": ("Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.MechanicalBlocks.MechanicalTopComponent", ID["Top"]),
             "MechanicalConveyorComponent": ("Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.ResourceDistribution.Conveyors."
                                             "MechanicalConveyorComponent", MECH_CONVEYOR)}
    for side in ("Server", "Client"):
        comp = manip("{stem}_%sComposition.partialdef" % side)
        obs = manip("{stem}_%s.partialdef" % side)["_entity"]["ObjectBuilders"]
        if any(k in comp["Components"]["Keys"] or k in obs["Keys"] for k in TOP_KEYS):
            raise Fail(f"the gatling's {side.lower()} already has a joint's component")
        for key, (slot, kind_) in TOP_KEYS.items():
            typ, definition = types[kind_]
            comp["Components"]["Keys"].append(key)
            comp["Components"]["Changed"].append({"Kind": "Insert", "Index": len(comp["Components"]["Keys"]) - 1,
                                                  "Value": {"Definition": definition, "Type": typ}})
            comp["TagSlots"]["ModifiedKeys"].append({"$Key": slot, "$Value": key})
            obs["Keys"].append(key)
            obs["Changed"].append({"Kind": "Insert", "Index": len(obs["Keys"]) - 1, "Value": None if kind_ != "MechanicalTopComponent" else
                                   {"$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.MechanicalBlocks.MechanicalBlockObjectBuilder",
                                    "ConnectedEntity": None}})


def oculus_part(g, gun, stem, lay, ID, S, docs, manip, model_ids, hide, vanilla, assets, put_def, written):
    """Its oculus (make()'s, for a gun with a part of its own): the gatling's spinning barrels' part, ours; its spinner or slide;
    the rotary barrels' eyes."""
    cs = manip("{stem}_ConditionalSubPartsDefinition.def")
    cs["SubParts"] = {ID["SubpartDummy"]: ID["SubPrefab"]}
    if not hide:
        raise Fail(f"{g['name']}: its broken models have no still oculus to hide")
    cs["MeshPartsToHideWhenActive"] = [{"Key": S("hide:" + x), "Value": x} for x in hide]
    prefab = manip("{stem}_OculusPrefab.def")
    spinner = [e for e in entities(prefab) if e["Definition"] == ID["SubContainer"]]
    oculus = [e for e in entities(prefab) if e["Definition"] == ID["SubModel"]]
    if len(spinner) != 1 or len(oculus) != 1:
        raise Fail("the gatling's barrel part isn't as it was (one spinner holding one barrel)")
    place_entity(spinner[0], (0, 0, 0))
    place_entity(oculus[0], (0, 0, 0))
    oculus[0]["DebugName"], spinner[0]["DebugName"] = "Oculus", "OculusSpinner"
    if g.get("recoil"):   # (the gun sliding back the forge's recoil (game +Z: back) at recoil m/s while it fires, out again as it
        # stops: the game's translation animation in the spinner's place, as tools/ftblock.py's slide_child)
        docs[f"{stem}_OculusSpin.def"] = ({
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.1401"},
            "$Type": "VRage:Keen.VRage.Core.Game.GameSystems.RigidAnimations.TranslationAnimationDefinitionObjectBuilder",
            "$Value": {"Guid": ID["Spin"], "Speed": g["recoil"], "Translation": vec(0, 0, lay["recoil"])}}, "Spin")
        anim = [c["Value"] for c in manip("{stem}_OculusSpinner.def")["Components"] if c["Value"]["Type"].endswith(".InfiniteRotationAnimationComponent")]
        if len(anim) != 1 or anim[0]["Definition"] != ID["Spin"]:
            raise Fail("the gatling's barrels' spinner isn't as it was (one spin, its own: GatlingGun200_BarrelContainer.def)")
        anim[0]["Type"] = anim[0]["Type"].replace("InfiniteRotationAnimationComponent", "TranslationAnimationComponent")
    else:
        turn, up, down = g.get("spin") or SPIN
        manip("{stem}_OculusSpin.def").update({"RotationAxis": vec(0, 0, 1), "AngularSpeed": turn, "AngularSpeedup": up, "AngularSlowdown": down})
    # (drawn in the block's paint, as the pistons' moving parts are: its glow in the paint colour, tools/paint.py)
    docs[f"{stem}_OculusModelComponent.def"] = (paint.block_model(vanilla, ID["SubModelComp"], "{G}" + model_ids["OculusModel"]), "SubModelComp")
    paint.follow(docs[f"{stem}_Oculus.def"][0], ID["SubModelComp"])
    if lay.get("eyes"):   # (the rotary barrels' oculi: each a part of the spinning part's own, spinning in its bell while it fires
        # (the game's fixed-weapon animator turns every part below the block): the turrets' oculus's way (ftblock.write_orb),
        # drawn in the block's paint
        from ftblock import write_orb
        eye = {"model": S("eye:ModelComponent"), "spin": S("eye:Spin"), "comp": S("eye:Composite")}
        first = write_orb(vanilla, assets, {"eye": lay["eyes"][0], "eye_axis": [0, 0, 1]}, model_ids["EyeModel"],
                          {"EyeModelComp": eye["model"], "EyeSpin": eye["spin"], "EyeComp": eye["comp"]}, stem=f"{stem}_Eye", name="Eye0",
                          place="eye", keys=("EyeModelComp", "EyeSpin", "EyeComp"), spin=g["eyes"])
        put_def(f"{stem}_Eye_ModelComponentDefinition.def", paint.block_model(vanilla, eye["model"], "{G}" + model_ids["EyeModel"]), eye["model"])
        put_def(f"{stem}_Eye_Composite.def", paint.follow(read_json(assets / f"{stem}_Eye_Composite.def"), eye["model"]), eye["comp"])
        written.update((f"{stem}_Eye_SpinDefinition.def", f"{stem}_Eye_SpinDefinition.def.meta"))
        children = []
        for i, at in enumerate(lay["eyes"]):   # (not p: the photons' settings)
            e = json.loads(json.dumps(first))
            e.update({"$ObjectId": 2 + i, "DebugName": f"Eye{i}"})   # (the spinner 0, the barrels 1)
            place_entity(e, (0, 0, 0))
            for ob in e["ObjectBuilders"]:
                v = ob.get("Value")
                if isinstance(v, dict) and v.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
                    v["TransformWithEulerHint"]["Transform"]["Position"] = vec(*at)
            children.append({"Key": S(f"eye:child:{i}"), "Value": e})
        held = [ob["Value"] for ob in oculus[0]["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
                and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
        if len(held) != 1 or held[0].get("Children"):
            raise Fail("the gatling's barrel part has no hierarchy of its own (empty) for the oculi any more")
        held[0]["Children"] = children

        # (the barrels hold still: the cluster, its oculi with it, goes under the part's root, not its spinner,
        # whose spin sets what it holds at a random angle as it's made (InfiniteRotationAnimationComponent.Init) even never
        # turning; so each barrel stays at its Barrel dummy. The spinner turns nothing.)
        def hierarchy(ent):
            hs = [ob["Value"] for ob in ent["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
                  and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
            if len(hs) != 1 or not isinstance(hs[0].get("Children"), list):
                raise Fail("the gatling's barrel part isn't as it was (a hierarchy each, its children listed)")
            return hs[0]["Children"]
        under_spinner, under_root = hierarchy(spinner[0]), hierarchy(prefab["_entity"])
        cluster = [c for c in under_spinner if c["Value"] is oculus[0]]
        if len(cluster) != 1 or len(under_spinner) != 1 or len(under_root) != 1 or under_root[0]["Value"] is not spinner[0]:
            raise Fail("the gatling's barrel part isn't as it was (its root holding the spinner, the spinner the barrel)")
        under_spinner.remove(cluster[0])
        under_root.append(cluster[0])



def counterpart(vanilla, turret):
    """The small fixed guns' turret (the user: "do the small fixed gun emplacements as well, so they match their turret
    counterparts"), as its make wrote it: (its fragility, its recipe's parts lists, its mass)."""
    tdir = ROOT / "sdkmod" / "LASER" / "Assets" / turret

    def body(doc):
        v = doc["$Value"]
        return v.get("Manipulator") or v
    pw = body(read_json(tdir / f"{turret}_PowerableBlockDefinition.partialdef"))
    rec = next((tdir / f"{turret}_RecipeDefinition{x}" for x in (".def", ".partialdef") if (tdir / f"{turret}_RecipeDefinition{x}").exists()), None)
    if rec is None:
        raise Fail(f"its turret {turret} has no recipe written: make it first")
    r = body(read_json(rec))
    if not r.get("CriticalItems"):
        raise Fail(f"its turret {turret}'s recipe lists no parts")
    own = tdir / f"{turret}_Density.def"
    density = read_json(own)["$Value"] if own.exists() and read_json(own)["$Value"]["Guid"] == pw["Density"] else \
        by_guid(vanilla / "Blocks" / "Shared" / "Density", pw["Density"])["$Value"]
    col = next(tdir / f for f in (f"{turret}_Base_collision.gltf", f"{turret}_collision.gltf") if (tdir / f).exists())
    return pw["Fragility"], (r.get("CriticalItems"), r.get("OptionalItems")), mass_of(collision_cells(col), density["MassCurveModifier"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    ap.add_argument("guns", nargs="*", default=list(GUNS), help="which (" + ", ".join(GUNS) + "; default all)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    gat = vanilla / GATLING
    for key, file in (("Binding", "GatlingCannon200.partialdef"), ("BlockModel", "GatlingCannon200_BlockModelDefinition.partialdef")):
        if read_json(gat / file)["$Value"]["Manipulator"]["Guid"] != V[key]:
            raise Fail(f"the game's Gatling Cannon isn't as it was ({file})")
    for gun in a.guns:
        if gun not in GUNS:
            raise Fail(f"no fixed gun '{gun}' ({', '.join(GUNS)})")
        make(gun, vanilla, gat)


if __name__ == "__main__":
    run_main(main)
