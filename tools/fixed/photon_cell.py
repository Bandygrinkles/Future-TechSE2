"""The fixed laser gatlings' photons and their ammo, Photon Cells, without scripts (sdkmod/LASER/Assets/PhotonCell,
the user: "the laser it shoots is a bit off from the barrel while strafing, it can be less of a beam and more of a photon style
projectile like the point defense laser fires"):
- each photon flies, the Plasma Cannon's orb's way (tools/plasma/plasma_orb.py: the game's rocket, SPEED m/s out to RANGE m),
  taking its ship's own speed with it, so it leaves the barrel however the ship moves; it carries the Laser Gatling's first
  photon (laserfx.photon_round_effects), all of it behind the round, gone where the round stops;
- it strikes with its own damage (the game's gatling round's, scaled to CELLS' damage to blocks) and the turret photon's push; there a burst of no damage, no push and no cut plays
  the turret's blue spark and hit sound;
- Photon Cells: CLIP photons, a Laser Cell's cost, in the Gearforge's Ammo tab. (Each item is one ammo to the game: the
  turret's Laser Cells keep firing its own instant photons.)
make_fixed_guns.py writes this before the fixed laser gatlings, after the Laser Gatling's make script (its glow, its photon's
damage). The photon's model is forged first:
    blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PhotonCell
        --stem PhotonCell_Round --glow PhotonGlow --nucleus 0.012 --ball 0.04 --stretch 4
"""
import colorsys
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plasma"))
from fttools import Fail, ROOT, meta, put, read_json, read_text, stable_id, to_json  # noqa: E402
from turretbase import AMMO_CONFIG, FLOATING_CONFIG, GEARFORGE, GEARFORGE_OUT, added, override, type_of, vec, write_ammo_tab  # noqa: E402
from turretbase import AMMO_TECH, with_parts  # noqa: E402
from ftpng import read_png, write_png  # noqa: E402
import laserfx  # noqa: E402
import plasma_orb  # noqa: E402

S = lambda name: stable_id("photon-cell:" + name)     # noqa: E731
T = lambda name: stable_id("laser-gatling:" + name)   # noqa: E731  (the Laser Gatling's: its glow, its photon)
ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / "PhotonCell"
TURRET = ROOT / "sdkmod" / "LASER" / "Assets" / "LaserGatling"
STEM = "PhotonCell_Round"          # (the forged photon: its nucleus and collision ball)
GLOW_SLOT = "PhotonGlow"
FORGE = ("blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PhotonCell "
         "--stem PhotonCell_Round --glow PhotonGlow --nucleus 0.012 --ball 0.04 --stretch 4")
SPEED = 700.0                      # m/s: the first Laser Gatling's photons'
RANGE = 800 # m (the user: "give the laser gatlings... 800m range, keep the CIWS at 400m"; the Laser Gatling's 400 before)
IMPULSE = 10                       # its push (N s): the Laser Gatling's round's (the game's gatling round's)
GATLING_BLOCK = 34                 # (the game's gatling round's damage to blocks: the rest of a photon's damage scaled alike)
CLIP = 150                         # photons a cell (a Laser Cell's)
# the two cells (later, the user: "make the fixed small laser gatling do 34 per shot as well and the 5m fixed laser
# gatling can do 58 per shot"; one round an ammo item, so the 5 m one has its own cell, as the other 5 m guns' Large ammo; both
# 13.6 before): its name, description (one Gearforge line, about 45 letters), damage to blocks, photons, times a Photon Cell's
# cost and weight, its icon's trim hue
CELLS = {"": dict(name="Photon Cell (Future Tech)", about=f"{CLIP} Shots For Small Fixed Laser Gatling", block=38, clip=CLIP, times=1, hue=0.53),
         "large": dict(name="Large Photon Cell (Future Tech)", about=f"{2 * CLIP} Shots For 5 m Fixed Laser Gatling", block=44, clip=2 * CLIP,
                       times=2, hue=0.60)}
COLOUR = (0.156, 0.352, 1.0)       # the Laser Gatling's blue (linear) and its photons' white-hot middle
CORE = (0.75, 0.86, 1.0)
HIT_SOUND = "event:/LASER/BeamHit"   # (the turret's hits': the mod's own, not one of the game's pooled explosion sounds)
# the muzzle flashes, about each gun's emitter mouth: the turret's (0.042) times the forge's emitters' scale (KG: small 1.4, 5 m 6)
FLASHES = {"PhotonFlash": round(0.042 * 1.4, 4), "PhotonFlash5": round(0.042 * 6.0, 4)}
GATLING_AMMO = "Items/Ammo/GatlingAmmoItem"
GATLING_ICON = "Items/Ammo/GatlingAmmo/GatlingAmmo_Icon.png"
PROJECTILES = "Templates/BaseDefinitions/Projecticles"
CONFIGS = "System/Configurations"


def SV(cell, name):
    """A cell's id: the Photon Cell's as they were, the large one's its own."""
    return S(name) if not cell else S(f"{cell}:{name}")


def body(doc):
    v = doc["$Value"]
    return v["Manipulator"] if "Manipulator" in v else v


def write(vanilla: Path) -> dict:
    """Everything above. Returns its ids: item, ammo, round, and the muzzle flashes (flash: small, flash5: 5 m)."""
    if not all((ASSETS / f).exists() for f in (STEM + ".fbx", STEM + "_LOD1.fbx", STEM + "_collision.gltf")):
        raise Fail("forge the photon first: " + FORGE)
    glow, hit = T("glow:Material"), T("Round")
    turret = {}
    for f in TURRET.glob("*.def"):
        text = read_text(f)
        for guid in (glow, hit):
            if f'"Guid": "{guid}"' in text:
                turret[guid] = read_json(f)
    if set(turret) != {glow, hit}:
        raise Fail(f"the Laser Gatling's glow or photon isn't in {TURRET}: run tools/gatling/make_laser_gatling.py first")
    meta(ASSETS, S("Folder"))
    start = time.time() - 1

    def put_def(name, doc, guid):
        put(ASSETS / name, to_json(doc))
        meta(ASSETS / name, guid)

    # ---- the photon's model: its nucleus (the turret's blue glow, never the paint's) and its collision ball
    files = {}
    for f in sorted(ASSETS.iterdir()):
        if f.name.startswith(STEM) and f.suffix.lower() in (".fbx", ".gltf"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
    zero = vec(0, 0, 0)
    model = {
        "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
        "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
        "$Value": {
            "MaterialAssignments": [{"MaterialName": GLOW_SLOT, "MaterialReference": glow}],
            "MaterialStateOverrides": [],
            "GeometryAssets": [{"AssetReference": "{G}" + files[STEM + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"], "UsedMaterials": [GLOW_SLOT],
                                "Transformations": {"Translation": zero, "Rotation": zero, "Scale": 1}} for lod in range(2)],
            "SnapToGrid": False,
            "SuggestedModelSize": None,
            "CollisionShapesAsset": {"AssetReference": "{G}" + files[STEM + "_collision.gltf"], "GroupsByFracture": [], "GeneratePreciseCollider": False},
        },
    }
    f = ASSETS / (STEM + ".model")
    if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
        put(f, to_json(model))
    meta(f, S("RoundModel"))

    # ---- its look, its flight, its spark
    fx = laserfx.write_effects(vanilla, ASSETS, put_def, lambda key: S("fx:" + key), laserfx.photon_round_effects(COLOUR, CORE, FLASHES))
    # (no look in flight, the user: "the laser gatling projectiles are visible half in flight, lets fix that
    # so they aren't visible": PhotonInFlight's short-lived parts showed as blobs along the way; muzzle flash and spark stay)
    prefab = plasma_orb.write_orb(vanilla, put_def, S, S("RoundModel"), None, stem="PhotonRound",
                                  targetable=False) # (the fixed laser gatlings' stream of photons: no priority targets)
    blast = plasma_orb.write_blast(vanilla, put_def, S, fx["PhotonSpark"], 1.0, 0.0, 0, HIT_SOUND, stem="PhotonSpark",
                                   group_name="LaserPhotonMaterialGroup", decal=False, wave=0.2)
    hv = turret[hit]["$Value"]
    rounds = vanilla / PROJECTILES
    icons = read_json(rounds / "ProjectileGatling.def")["$Value"]
    if icons["DamageTypeToDamage"].get(plasma_orb.BLOCK_DAMAGE) != GATLING_BLOCK:
        raise Fail("the game's gatling round's damage to blocks isn't as it was (ProjectileGatling.def)")
    base_icon = read_png(vanilla / GATLING_ICON)
    item0 = read_json(vanilla / GATLING_AMMO / "ItemGatlingAmmo.def")
    gatling_item = item0["$Value"]["Guid"]
    recipe0 = read_json(vanilla / GATLING_AMMO / "GatlingAmmoItemRecipeDefinition.def")
    if [o["Value"]["Item"] for o in recipe0["$Value"]["Outputs"]] != [gatling_item]:
        raise Fail("the game's Gatling ammo recipe doesn't make the Gatling ammo any more")
    damages = {}
    for cell, c in CELLS.items():
        pre = "Large" if cell else ""
        # ---- its photon: the game's gatling round's damage, c["block"] to blocks (the rest alike)
        damage = {k: round(d * c["block"] / GATLING_BLOCK, 4) for k, d in icons["DamageTypeToDamage"].items()}
        damages[cell] = damage
        plasma_orb.write_round(vanilla, put_def, SV(cell, "Round"), prefab, blast, {k: icons[k] for k in ("AmmoIcon", "AmmoHighlightIcon")}, SPEED,
                               RANGE, damage[plasma_orb.BLOCK_DAMAGE], 0, file=f"{pre}PhotonCell_ProjectileDefinition.def", damage=damage,
                               impulse=IMPULSE, extra={k: hv[k] for k in ("DeformationCoefficient", "AreaEffectsRadius")})   # (its dents:
        #   the turret photon's)
        # ---- the cell: the Laser Cell's (the gatling box's, half its weight and parts) c["times"] times, c["clip"] photons
        w, h, px = base_icon
        out = []
        for r, g, b, a in px:   # (its orange trim turned cyan, the large one's blue)
            hue, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s > 0.3 and (hue < 0.15 or hue > 0.95):
                hue = c["hue"]
            out.append(tuple(round(x * 255) for x in colorsys.hsv_to_rgb(hue, s, v)) + (a,))
        write_png(ASSETS / f"{pre}PhotonCell_Icon.png", w, h, out)
        meta(ASSETS / f"{pre}PhotonCell_Icon.png", SV(cell, "PhotonCell_Icon.png"))
        item = json.loads(json.dumps(item0))
        item["$Value"].update({"Guid": SV(cell, "AmmoItem"), "DisplayName": c["name"], "Description": c["about"],
                               "Icon": "{G}" + SV(cell, "PhotonCell_Icon.png"), "MassPerUnit": item0["$Value"]["MassPerUnit"] / 2 * c["times"],
                               "ExplosiveRisk": 0})
        put_def(f"{pre}PhotonCell.def", item, SV(cell, "AmmoItem"))
        recipe = json.loads(json.dumps(recipe0))
        rv = recipe["$Value"]
        rv["Guid"] = SV(cell, "AmmoRecipe")
        rv["Inputs"] = [{"Key": SV(cell, f"ammo:input:{i}"), "Value": dict(e["Value"], Amount=max(1, e["Value"]["Amount"] // 2) * c["times"])}
                        for i, e in enumerate(rv["Inputs"])]
        rv["Inputs"] = with_parts(rv["Inputs"], [(n, a * c["times"]) for n, a in AMMO_TECH["laser"]], lambda p, cell=cell: SV(cell, "ammo:part:" + p))
        rv["Outputs"] = [{"Key": SV(cell, "ammo:output"), "Value": {"Item": SV(cell, "AmmoItem"), "Amount": 1}}]
        put_def(f"{pre}PhotonCell_ItemRecipeDefinition.def", recipe, SV(cell, "AmmoRecipe"))
        ammo = read_json(rounds / "AmmoGatling.def")
        ammo["$Value"].update({"Guid": SV(cell, "Ammo"), "Capacity": c["clip"], "ProjectileDefinition": SV(cell, "Round"), "ExplosiveRisk": 0})
        put_def(f"{pre}PhotonCell_AmmoDefinition.def", ammo, SV(cell, "Ammo"))
    ammo_cfg = read_json(vanilla / CONFIGS / "AmmoDefinitionsConfiguration.def")
    floating = read_json(vanilla / CONFIGS / "FloatingObjectPrefabsConfiguration.def")
    if (ammo_cfg["$Value"]["Guid"], floating["$Value"]["Guid"]) != (AMMO_CONFIG, FLOATING_CONFIG):
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    look = floating["$Value"]["ItemPrefabs"].get(gatling_item)
    if not look:
        raise Fail("the dropped Gatling ammo's look isn't in the game's table (FloatingObjectPrefabsConfiguration)")
    put_def("PhotonCell_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(SV(c, "AmmoItem"), SV(c, "Ammo")) for c in CELLS])}), S("override:ammo-types"))
    put_def("PhotonCell_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(SV(c, "AmmoItem"), look) for c in CELLS])}), S("override:dropped-look"))
    gear = read_json(vanilla / GEARFORGE / "Gearforge250_InventoryOutDefinition.partialdef")
    if body(gear)["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("PhotonCell_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, gear["$Value"]["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [SV(c, "AmmoItem") for c in CELLS]}}),
            S("override:gearforge-output"))
    tab = write_ammo_tab(vanilla)
    if any(SV(c, "AmmoRecipe") not in tab for c in CELLS):   # (in the Gearforge's Ammo tab, after the Laser Cell)
        raise Fail("a Photon Cell's recipe isn't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")
    for f in sorted(ASSETS.iterdir()):   # (what this no longer writes; the forged files and the model aren't rewritten)
        if f.is_file() and f.suffix not in (".meta", ".fbx", ".gltf", ".model") and f.stat().st_mtime < start:
            for gone in (f, f.with_name(f.name + ".meta")):
                gone.unlink(missing_ok=True)
            print(f"  removed {f.name} (no longer written)")
    print(f"Photon Cells written: {ASSETS}: " + "; ".join(f"{c['name']} {c['clip']} photons, {damages[k][plasma_orb.BLOCK_DAMAGE]:g} to a block"
                                                         for k, c in CELLS.items()) + f"; at {SPEED:g} m/s to {RANGE} m")
    return {"item": S("AmmoItem"), "ammo": S("Ammo"), "round": S("Round"), "flash": fx["PhotonFlash"], "flash5": fx["PhotonFlash5"],
            "flash_life": 0.1, "large": {"item": SV("large", "AmmoItem"), "ammo": SV("large", "Ammo"), "round": SV("large", "Round")}}
