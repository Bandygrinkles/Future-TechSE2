"""The Fixed Artillery Cannon's own ammo (sdkmod/LASER/Assets/ArtilleryShell, the user chose "its own 155 mm shells"
for the 15 m howitzer, tools/fixed/forge_fixed_artillery.py): the 155 mm Shell, one shot an item, flying (the ship turrets'
round: the game's rocket with our model and look, plasma_orb.py; turrets can shoot it down, as the other flying rounds), bursting
in a big explosion where it strikes. Its numbers are the projectiles sheet's (artillery_cannon_shell). Its look (laserfx.
artillery_effects): each shot the ship guns' flash, kick, fireball and smoke, with fire bursting out of both sides of the muzzle
brake (the user's photo of an M198 firing); a yellow-hot tracer in flight; the ship guns' explosion. Its icon the rocket
magazine's in brass; made at the Gearforge (the Future Tech Ammo tab, turretbase.AMMO_RECIPES) from twice a rocket's parts.
make_fixed_guns.py writes it. Its model first:
    blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/ArtilleryShell
        --stem ArtilleryShell_Round --glow ArtilleryShellGlow --nucleus 0.10 --ball 0.10 --stretch 2.5
The cannon's smaller sizes' shells (night, the user: "a 5m fixed artillery gun and a small 2m fixed artillery gun
... the projectile explosions should be scaled down smaller accordingly"): KINDS, each in its own folder, the 105 mm Shell (the
5 m one's) and the 40 mm Shell (the 2 m one's): smaller blasts, flashes and tracers, less damage, lighter, cheaper:
    blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/ArtilleryShell105
        --stem ArtilleryShell105_Round --glow ArtilleryShell105Glow --nucleus 0.07 --ball 0.07 --stretch 2.5
    blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/ArtilleryShell40
        --stem ArtilleryShell40_Round --glow ArtilleryShell40Glow --nucleus 0.035 --ball 0.04 --stretch 2.5
"""
import colorsys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
import sys  # noqa: E402
for sub in ("", "plasma"):
    sys.path.insert(0, str(TOOLS / sub))
from fttools import Fail, ROOT, meta, projectile, put, read_json, stable_id, to_json  # noqa: E402
from turretbase import AMMO_CONFIG, FLOATING_CONFIG, GEARFORGE_OUT, ROCKET, added, override, type_of, vec, write_ammo_tab  # noqa: E402
from ftblock import glow_material, srgb_of  # noqa: E402
from ftpng import read_png, write_png  # noqa: E402
import ftglow  # noqa: E402
import laserfx  # noqa: E402
import plasma_orb  # noqa: E402

GLOW_STRENGTH = 60                   # its tracer's glow (the game's own glows: 80, going white)
HARDNESS = 10                        # the hardest terrain it digs into (the ship guns')
BLAST_SOUND = "event:/LASER/PlasmaBlast"   # (the mod's own explosion sound: the game's leaves explosions silent after 31)
HUE = 40 / 360                       # its icon: the rocket magazine's in brass
# each kind (its files' stem in its folder; its ids' namespace; its row in design/sheets/projectiles.json; its effects' names;
# direct, blast: a direct hit's damage to a block and its explosion's (the Battleship's 6500 / 7000, the Super-Heavy's 9000);
# fireball: its shot's, the Plasma Artillery's (1: about 12 x 7 m) this many times; tracer: the ship guns' shell's glow and
# streak for a bore this wide (m); inputs: a rocket's parts this many times (at least one of each); mass: kg (None: the
# rocket's 88); orb: its model's nucleus and ball (forge_plasma_orb.py's), see the top)
KINDS = {
    "155": dict(stem="ArtilleryShell", ns="fixed-artillery:shell:", sheet="artillery_cannon_shell", name="155 mm Shell (Future Tech)",
                fx="ArtilleryFx", direct=5000.0, blast=5000.0, fireball=1.6, tracer=0.25, inputs=2, mass=None, orb=(0.10, 0.10),
                gun="Fixed Artillery Cannon"),
    "105": dict(stem="ArtilleryShell105", ns="fixed-artillery5:shell:", sheet="artillery_cannon_shell_105", name="105 mm Shell (Future Tech)",
                fx="Artillery105Fx", direct=900.0, blast=900.0, fireball=0.6, tracer=0.12, inputs=1, mass=40, orb=(0.07, 0.07),
                gun="Fixed Artillery Cannon (5 m)"),
    "40": dict(stem="ArtilleryShell40", ns="fixed-artillery2:shell:", sheet="artillery_cannon_shell_40", name="40 mm Shell (Future Tech)",
               fx="Artillery40Fx", direct=600.0, blast=600.0, fireball=0.3, tracer=0.05, inputs=0.25, mass=12, orb=(0.035, 0.04),
               gun="Fixed Artillery Cannon (2 m)"),
}


def tint(rgba):
    """The rocket magazine's icon in brass: its greys a warm white, anything coloured brass."""
    r, g, b, a = rgba
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    out = (min(1.0, v * 1.10), v * 1.0, v * 0.82) if s < 0.15 else colorsys.hsv_to_rgb(HUE, max(s, 0.6), min(1.0, v * 1.1))
    return tuple(round(c * 255) for c in out) + (a,)


def write(vanilla: Path, lay: dict, kind: str = "155") -> dict:
    """Everything above, for a kind (KINDS); lay: the gun's layout (its bore, its brake's ports). Returns its item, ammo, round,
    muzzle effect and that effect's life (s)."""
    k = KINDS[kind]
    stem, NAME, SHEET, fxn = k["stem"], k["name"], k["sheet"], k["fx"]
    ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / stem
    ORB_STEM, GLOW = stem + "_Round", stem + "Glow"
    DIRECT, BLAST, FIREBALL, TRACER = k["direct"], k["blast"], k["fireball"], k["tracer"]
    S = lambda name: stable_id(k["ns"] + name)   # noqa: E731
    if not all((ASSETS / f).exists() for f in (ORB_STEM + ".fbx", ORB_STEM + "_LOD1.fbx", ORB_STEM + "_collision.gltf")):
        raise Fail(f"forge the {NAME.replace(' (Future Tech)', '')} first: blender --background --factory-startup --python "
                   f"tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/{stem} --stem {ORB_STEM} --glow {GLOW} "
                   f"--nucleus {k['orb'][0]:g} --ball {k['orb'][1]:g} --stretch 2.5")
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon").exists():
        raise Fail("its fire's pictures are the Plasma Cannon's: run tools/plasma/make_plasma_cannon.py first")
    shell = projectile(SHEET)
    if shell["roundsPerItem"] != 1:
        raise Fail(f"the projectiles sheet's {SHEET} isn't a shell an item")
    meta(ASSETS, S("Folder"))
    start = time.time() - 1

    def put_def(name, doc, guid):
        put(ASSETS / name, to_json(doc))
        meta(ASSETS / name, guid)

    # ---- its look: each shot's, its tracer's and its explosion's (drawn all round: the game may turn it into an armour face)
    spec = laserfx.artillery_effects(FIREBALL, lay["bore"], shell["blastRadiusM"], lay["brake"], lay["brake_half"], TRACER)
    spec["ShipBlast"]["emitters"] = laserfx.all_round(spec["ShipBlast"]["emitters"])
    spec = {fxn + n[4:]: v for n, v in spec.items()}   # (ShipMuzzle -> ArtilleryFxMuzzle, ...: not ArtilleryShell, the item's file)
    fx = laserfx.write_effects(vanilla, ASSETS, put_def, lambda n: S("fx:" + n), spec,
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))

    # ---- its model: a stretched glowing nucleus, yellow-hot; its collision ball as small
    glow = glow_material(vanilla, ASSETS, GLOW, (S("glow:Image"), S("glow:Texture"), S("glow:Material")), srgb_of(laserfx.KINETIC_CORE),
                         GLOW_STRENGTH, ftglow.picture(laserfx.KINETIC_CORE))
    files = {}
    for f in sorted(ASSETS.iterdir()):
        if f.name.startswith(ORB_STEM) and f.suffix.lower() in (".fbx", ".gltf"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    zero = vec(0, 0, 0)
    model = {
        "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
        "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
        "$Value": {
            "MaterialAssignments": [{"MaterialName": GLOW, "MaterialReference": glow}],
            "MaterialStateOverrides": [],
            "GeometryAssets": [{"AssetReference": "{G}" + files[ORB_STEM + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"], "UsedMaterials": [GLOW],
                                "Transformations": {"Translation": zero, "Rotation": zero, "Scale": 1}} for lod in range(2)],
            "SnapToGrid": False,
            "SuggestedModelSize": None,
            "CollisionShapesAsset": {"AssetReference": "{G}" + files[ORB_STEM + "_collision.gltf"], "GroupsByFracture": [], "GeneratePreciseCollider": False},
        },
    }
    f = ASSETS / (ORB_STEM + ".model")
    if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
        put(f, to_json(model))
    meta(f, S("RoundModel"))

    # ---- the round, its explosion, its ammo and item, its icon and recipe
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    icons = read_json(rounds / "ProjectileGatling.def")["$Value"]
    prefab = plasma_orb.write_orb(vanilla, put_def, S, S("RoundModel"), fx[fxn + "Shell"], stem=stem + "Round")
    blast = plasma_orb.write_blast(vanilla, put_def, S, fx[fxn + "Blast"], shell["blastRadiusM"], BLAST, HARDNESS, BLAST_SOUND,
                                   stem=stem + "Blast", group_name=f"Laser{stem}MaterialGroup")
    plasma_orb.write_round(vanilla, put_def, S("Round"), prefab, blast, {n: icons[n] for n in ("AmmoIcon", "AmmoHighlightIcon")},
                           shell["speedMps"], shell["rangeM"], DIRECT, HARDNESS, file=f"{stem}_ProjectileDefinition.def",
                           extra={"IsAffectedByBulletDrop": True}) # (marked as falling under gravity:, the user)
    ammo = read_json(rounds / "AmmoGatling.def")
    ammo["$Value"].update({"Guid": S("Ammo"), "Capacity": shell["roundsPerItem"], "ProjectileDefinition": S("Round")})
    put_def(f"{stem}_AmmoDefinition.def", ammo, S("Ammo"))
    w, h, px = read_png(vanilla / "CharacterTools" / "RocketLauncher" / "RocketLauncher_Magazine_Icon.png")
    write_png(ASSETS / f"{stem}_Icon.png", w, h, [tint(p) for p in px])
    meta(ASSETS / f"{stem}_Icon.png", S("Icon"))
    item = read_json(vanilla / "Items" / "Ammo" / "Missile" / "RocketLauncherAmmo.def")
    if item["$Value"]["Guid"] != ROCKET:
        raise Fail("the game's rocket isn't where it was (Items/Ammo/Missile/RocketLauncherAmmo.def)")
    item["$Value"].update({"Guid": S("Item"), "DisplayName": NAME, "Icon": "{G}" + S("Icon"), "Description": f"1 Shot For {k['gun']}"})
    if k["mass"]:
        item["$Value"]["MassPerUnit"] = k["mass"]
    put_def(f"{stem}.def", item, S("Item"))
    recipe = read_json(vanilla / "Items" / "Ammo" / "Missile" / "RocketLauncherAmmoItemRecipeDefinition.def")
    if not any(o["Value"]["Item"] == ROCKET for o in recipe["$Value"]["Outputs"]):
        raise Fail("the game's rocket recipe isn't as it was (it makes no rocket)")
    recipe["$Value"]["Guid"] = S("AmmoRecipe")
    recipe["$Value"]["Inputs"] = [{"Key": S(f"recipe:input:{i}"), "Value": dict(e["Value"], Amount=max(1, round(e["Value"]["Amount"] * k["inputs"])))}
                                  for i, e in enumerate(recipe["$Value"]["Inputs"])]
    recipe["$Value"]["Outputs"] = [{"Key": S("recipe:output"), "Value": {"Item": S("Item"), "Amount": 1}}]
    put_def(f"{stem}_ItemRecipeDefinition.def", recipe, S("AmmoRecipe"))

    # ---- the game's tables: which ammo the item is, its look dropped (the rocket's), that the Gearforge makes and holds it
    configs = vanilla / "System" / "Configurations"
    ammo_cfg, floating = read_json(configs / "AmmoDefinitionsConfiguration.def"), read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if (ammo_cfg["$Value"]["Guid"], floating["$Value"]["Guid"]) != (AMMO_CONFIG, FLOATING_CONFIG):
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def(f"{stem}_AmmoTypes_Override.partialdef", override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(S("Item"), S("Ammo"))])}),
            S("override:ammo-types"))
    put_def(f"{stem}_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(S("Item"), floating["$Value"]["ItemPrefabs"][ROCKET])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def(f"{stem}_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [S("Item")]}}),
            S("override:gearforge-output"))
    if S("AmmoRecipe") not in write_ammo_tab(vanilla):
        raise Fail(f"{NAME}'s recipe isn't among the Gearforge ammo tab's (turretbase.AMMO_RECIPES)")

    # (what this no longer writes; a texture's picture kept while its comptex is written: fteffects.write_texture)
    fresh = {g.name.split(".")[0] for g in ASSETS.iterdir() if g.suffix == ".comptex" and g.stat().st_mtime >= start}
    for f in sorted(ASSETS.iterdir()):
        if f.is_file() and f.suffix not in (".meta", ".fbx", ".gltf", ".model") and f.stat().st_mtime < start and f.name.split(".")[0] not in fresh:
            for gone in (f, f.with_name(f.name + ".meta")):
                gone.unlink(missing_ok=True)
            print(f"  removed {f.name} (no longer written)")
    print(f"{NAME} written: {ASSETS}: {shell['speedMps']} m/s, {shell['rangeM']} m, a {shell['blastRadiusM']} m blast ({BLAST:g}), a direct hit {DIRECT:g}")
    return {"item": S("Item"), "ammo": S("Ammo"), "round": S("Round"), "effect": fx[fxn + "Muzzle"], "life": spec[fxn + "Muzzle"]["once"]}
