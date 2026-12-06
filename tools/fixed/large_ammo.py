"""The 5 m fixed guns' own ammo (sdkmod/LASER/Assets/LargeAmmo, the user: the 5 m Ion beam and railgun shot "a bit
wider to match the increased size of the oculus it is firing from", the 5 m Plasma Cannon's orbs "a bit larger", the 5 m Ion
"twice the ammo capacity"). A shot's look is its round's and each ammo item has one round (the game's
AmmoDefinitionsConfiguration), so the bigger shots come with ammo of their own (the user chose it):
- Large Ion Cannon Ammo: the Ion Cannon's pulse, its beam and strikes as wide as the 5 m oculus is bigger (3x; the beam
  a third wider again, ION_BEAM); twice a charge's pulses, for twice its cost and weight;
- Large Railgun Slugs: the Plasma Railgun's slug, its streak and strikes 4.5x as wide; a slug's cost and weight;
- Large Plasma Cells: the Plasma Cannon's orb 2.4x as big (its oculi's), its explosion as it is; a cell's cost and weight.
How much bigger: the 5 m gun's oculus over the small one's (tools/fixed/<gun>.json and <gun>5.json). Everything else is the
turret's (its item, round and recipe copied: run the turrets' make scripts first); a 5M badge on its icon; in the Gearforge's
Ammo tab after the turret's (turretbase.AMMO_RECIPES). make_fixed_guns.py writes it, once a run. The large orb's model first:
    blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/LargeAmmo
        --stem LargePlasmaCell_Round --nucleus 0.084
"""
import json
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
for sub in ("", "plasma", "ion", "railgun"):
    sys.path.insert(0, str(TOOLS / sub))
from fttools import Fail, ROOT, meta, put, read_json, read_text, stable_id, to_json  # noqa: E402
from turretbase import AMMO_CONFIG, FLOATING_CONFIG, GEARFORGE, GEARFORGE_OUT, added, override, type_of, vec, write_ammo_tab  # noqa: E402
from ftpng import read_png, write_png  # noqa: E402
import laserfx  # noqa: E402
import plasma_orb  # noqa: E402

ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / "LargeAmmo"
LAYOUTS = TOOLS / "fixed"
ORB_STEM = "LargePlasmaCell_Round"
ORB_NUCLEUS = 0.035   # m: the turret's orb's nucleus (forge_plasma_orb.py's), times the scale
ORB_GLOW = "PlasmaGlow"
GATLING_ICON = "Items/Ammo/GatlingAmmo/GatlingAmmo_Icon.png"   # (the Plasma Cell's: the game's box, as it is)
# each: the turret's folder and id namespace; its item, ammo, round and recipe's ids there; our files' stem; its name; the
# times its charge (and cost and weight); the badge's edge (sRGB)
KINDS = {
    "ion": dict(turret="IonCannon", ns="ion-cannon", ids=("AmmoItem", "Ammo", "Pulse", "AmmoRecipe"), stem="LargeIonCannonAmmo",
                name="Large Ion Cannon Ammo (Future Tech)", times=2, edge=(110, 160, 255)),
    "rail": dict(turret="PlasmaRailgun", ns="plasma-railgun", ids=("AmmoItem", "Ammo", "Slug", "AmmoRecipe"), stem="LargeRailgunSlug",
                 name="Large Railgun Slug (Future Tech)", times=1, edge=(60, 255, 80)),
    "plasma": dict(turret="PlasmaCannon", ns="plasma-cannon", ids=("ammo:Item", "ammo:Ammo", "ammo:Projectile", "ammo:Recipe"),
                   stem="LargePlasmaCell", name="Large Plasma Cell (Future Tech)", times=4, edge=(60, 255, 80)), # (20 orbs:,
    #   the user: the large fixed plasma cannon "20 per clip"; 4 Plasma Cells' cost and weight)
}
FX = lambda key: stable_id("large-ammo:fx:" + key)   # noqa: E731
ION_BEAM = 4 / 3 # the 5 m Ion's beam a third wider again than its oculus's size (the user: "a bit wider")


def S(kind, name):
    return stable_id(f"large-ammo:{kind}:{name}")


RAIL_RANGE = 1300 # m: the 5 m railgun's reach (the user: "give the large fixed plasma railgun a 1300m range";
#   the turret's and small fixed one's 1000 before; theirs 900 since the same day)
RAIL_INTEGRITY = 4800.0 # (the user's damage table; 9600 before) the 5 m railgun's slug pierces about 6 m of heavy armour (the user: "the large fixed railgun should
#   penetrate 6m of armor"; the sheet's plasma_rail 4800 is about 3 m, the turret's and the small fixed one's); the turret's before
LARGE_FIREBALL = 0.6   # the 5 m Plasma Cannon's shot's fireball: the Plasma Artillery's (1: about 6 x 8 m) this many times as big


def scale_of(kind) -> float:
    """How much bigger its 5 m gun's oculus is than its small one's (the forge's layouts)."""
    small, large = (read_json(LAYOUTS / f"{kind}{n}.json") for n in ("", "5"))
    return round((large.get("eye_scale") or large["oculus_scale"]) / small["oculus_scale"], 4)


# a 5M badge: 5 x 7 glyphs, drawn GLYPH pixels a cell
FONT = {"5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
        "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#")}
GLYPH, PAD, CORNER, EDGE = 4, 7, 6, 3


def badged(w, h, px, edge, text="5M"):
    """The icon with a dark plate in its top right corner, edged in the ammo's colour, the text on it in white."""
    tw = len(text) * 5 * GLYPH + (len(text) - 1) * GLYPH
    pw, ph = tw + 2 * PAD, 7 * GLYPH + 2 * PAD
    x0, y0 = w - pw - 6, 6
    out = list(px)

    def inside(x, y, inset):   # (in the plate's rounded rectangle, inset pixels in)
        cx = min(max(x, x0 + CORNER), x0 + pw - 1 - CORNER)
        cy = min(max(y, y0 + CORNER), y0 + ph - 1 - CORNER)
        return (x - cx) ** 2 + (y - cy) ** 2 <= (CORNER - inset) ** 2 if x0 + inset <= x < x0 + pw - inset and y0 + inset <= y < y0 + ph - inset else False

    def over(i, rgb, a):
        r, g, b, al = out[i]
        k = a / 255
        out[i] = (round(r * (1 - k) + rgb[0] * k), round(g * (1 - k) + rgb[1] * k), round(b * (1 - k) + rgb[2] * k), max(al, a))
    for y in range(y0, y0 + ph):
        for x in range(x0, x0 + pw):
            if inside(x, y, 0):
                over(y * w + x, edge if not inside(x, y, EDGE) else (14, 18, 26), 235)
    for n, ch in enumerate(text):
        gx = x0 + PAD + n * 6 * GLYPH
        for row, line in enumerate(FONT[ch]):
            for col, c in enumerate(line):
                if c == "#":
                    for dy in range(GLYPH):
                        for dx in range(GLYPH):
                            over((y0 + PAD + row * GLYPH + dy) * w + gx + col * GLYPH + dx, (255, 255, 255), 255)
    return out


def turret_defs(folder: Path) -> dict:
    """The turret's definitions by their id: {id: (file, doc)}."""
    out = {}
    for f in sorted(folder.glob("*.def")) + sorted(folder.glob("*.partialdef")):
        d = read_json(f)
        v = d["$Value"].get("Manipulator") or d["$Value"]
        if v.get("Guid"):
            out[v["Guid"]] = (f, d)
    return out


def write(vanilla: Path) -> dict:
    """Everything above. Returns, for ion, rail and plasma: item, ammo, round, effect (the 5 m gun's muzzle effect)."""
    if not all((ASSETS / f).exists() for f in (ORB_STEM + ".fbx", ORB_STEM + "_LOD1.fbx", ORB_STEM + "_collision.gltf")):
        raise Fail("forge the large plasma orb first: blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- "
                   f"sdkmod/LASER/Assets/LargeAmmo --stem {ORB_STEM} --nucleus {round(ORB_NUCLEUS * scale_of('plasma'), 4)}")
    import make_ion_cannon as ion_turret
    import make_plasma_railgun as rail_turret
    import make_plasma_cannon as plasma_turret
    meta(ASSETS, stable_id("large-ammo:Folder"))
    start = time.time() - 1

    def put_def(name, doc, guid):
        put(ASSETS / name, to_json(doc))
        meta(ASSETS / name, guid)

    found = {}
    for kind, k in KINDS.items():
        T = lambda name, k=k: stable_id(k["ns"] + ":" + name)   # noqa: E731
        defs = turret_defs(ROOT / "sdkmod" / "LASER" / "Assets" / k["turret"])
        ids = [T(x) for x in k["ids"]]
        missing = [x for x, guid in zip(k["ids"], ids) if guid not in defs]
        if missing:
            raise Fail(f"the {k['turret']}'s {', '.join(missing)} isn't in its folder: run its make script first")
        found[kind] = (T, defs, ids)

    # ---- the shots, bigger: one writer for all (their textures shared), the plasma's pictures the Plasma Cannon's own
    sizes = {kind: scale_of(kind) for kind in KINDS}
    rail_lay = read_json(LAYOUTS / "rail5.json")
    spec = {}
    for name, e in laserfx.ion_effects(ion_turret.COLOUR, ion_turret.BEAM_CORE, ion_turret.BEAM["rangeM"], ion_turret.PULSE_TICKS / 60,
                                       width=sizes["ion"], beam=ION_BEAM).items():
        spec["Large" + name] = e
    for name, e in laserfx.rail_effects(rail_turret.COLOUR, rail_turret.CORE, RAIL_RANGE, claws=rail_lay["claws"],
                                        width=sizes["rail"]).items():
        spec["Large" + name] = e
    # (the 5 m railgun's lightless copy's shot: the same, without the claws' field: it has a bell instead)
    spec["LargeRailShotBell"] = laserfx.rail_effects(rail_turret.COLOUR, rail_turret.CORE, RAIL_RANGE, width=sizes["rail"])["RailShot"]
    for name, e in laserfx.plasma_effects(plasma_turret.ORB_COLOUR, plasma_turret.ORB_CORE, scale=sizes["plasma"]).items():
        if name != "PlasmaBlast":   # (its explosion: the turret's)
            spec["Large" + name] = e
    # (its muzzle's fireball: the Plasma Artillery's, LARGE_FIREBALL as big; the small cannon's is the turret's)
    plasma_turret.with_fireball(spec["LargePlasmaMuzzle"], LARGE_FIREBALL)
    T_plasma = found["plasma"][0]
    fx = laserfx.write_effects(vanilla, ASSETS, put_def, FX, spec, plasma=laserfx.plasma_ids(lambda key: T_plasma("fx:" + key)))

    # ---- the large orb's model: its nucleus, the Plasma Cannon's glow (never the paint's); its collision ball as small
    files = {}
    for f in sorted(ASSETS.iterdir()):
        if f.name.startswith(ORB_STEM) and f.suffix.lower() in (".fbx", ".gltf"):
            files[f.name] = S("plasma", f.name)
            meta(f, files[f.name])
    zero = vec(0, 0, 0)
    model = {
        "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
        "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
        "$Value": {
            "MaterialAssignments": [{"MaterialName": ORB_GLOW, "MaterialReference": T_plasma("material:" + ORB_GLOW)}],
            "MaterialStateOverrides": [],
            "GeometryAssets": [{"AssetReference": "{G}" + files[ORB_STEM + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"], "UsedMaterials": [ORB_GLOW],
                                "Transformations": {"Translation": zero, "Rotation": zero, "Scale": 1}} for lod in range(2)],
            "SnapToGrid": False,
            "SuggestedModelSize": None,
            "CollisionShapesAsset": {"AssetReference": "{G}" + files[ORB_STEM + "_collision.gltf"], "GroupsByFracture": [], "GeneratePreciseCollider": False},
        },
    }
    f = ASSETS / (ORB_STEM + ".model")
    if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
        put(f, to_json(model))
    meta(f, S("plasma", "RoundModel"))

    # ---- each: its round (the turret's, its visuals or its flying orb ours), its ammo, item, recipe and icon
    configs = vanilla / "System" / "Configurations"
    ammo_cfg, floating = read_json(configs / "AmmoDefinitionsConfiguration.def"), read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if (ammo_cfg["$Value"]["Guid"], floating["$Value"]["Guid"]) != (AMMO_CONFIG, FLOATING_CONFIG):
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    hits = {"ion": ("LargeIonPulse", "LargeIonImpact", ion_turret.HIT_SOUND), "rail": ("LargeRailSlug", "LargeRailImpact", rail_turret.HIT_SOUND)}
    muzzles = {"ion": "LargeIonPulse", "rail": "LargeRailShot", "plasma": "LargePlasmaMuzzle"}
    out, types, looks = {}, [], []
    for kind, k in KINDS.items():
        T, defs, (item_id, ammo_id, round_id, recipe_id) = found[kind]
        stem = k["stem"]
        rnd = json.loads(json.dumps(defs[round_id][1]))
        rv = rnd["$Value"]
        rv["Guid"] = S(kind, "Round")
        if kind == "rail":
            rv["Integrity"] = RAIL_INTEGRITY
            if "Range" not in rv:
                raise Fail("the railgun's slug has no Range any more")
            rv["Range"] = RAIL_RANGE
        if kind in hits:   # (a hitscan round: its strikes ours, at its own size, facing back along the shot)
            vstem, impact, sound = hits[kind]
            rv["Visuals"] = laserfx.write_visuals(vanilla, put_def, lambda key, kind=kind: S(kind, "round:" + key), vstem, fx[impact],
                                                  facing="IncidentDirection", scale=1, sound=sound)
        else:              # (the flying orb: ours, the turret's explosion)
            rv["ProjectilePrefab"] = plasma_orb.write_orb(vanilla, put_def, lambda name: S("plasma", name), S("plasma", "RoundModel"),
                                                          fx["LargePlasmaOrb"], stem="LargePlasmaOrbRound")
        put_def(f"{stem}_ProjectileDefinition.def", rnd, rv["Guid"])
        ammo = json.loads(json.dumps(defs[ammo_id][1]))
        capacity = ammo["$Value"]["Capacity"] * k["times"]
        ammo["$Value"].update({"Guid": S(kind, "Ammo"), "Capacity": capacity, "ProjectileDefinition": rv["Guid"]})
        put_def(f"{stem}_AmmoDefinition.def", ammo, S(kind, "Ammo"))
        # its icon: the turret's ammo's (the Plasma Cell's: the game's box) with a 5M badge
        icon_file = next((f for f in defs[item_id][0].parent.glob("*_Icon.png")
                          if read_json(f.with_name(f.name + ".meta"))["$Value"]["AssetID"] == defs[item_id][1]["$Value"]["Icon"][3:]), None)
        w, h, px = read_png(icon_file if icon_file else vanilla / GATLING_ICON)
        write_png(ASSETS / f"{stem}_Icon.png", w, h, badged(w, h, px, k["edge"]))
        meta(ASSETS / f"{stem}_Icon.png", S(kind, "Icon"))
        item = json.loads(json.dumps(defs[item_id][1]))
        iv = item["$Value"]
        about = {"ion": f"{capacity} Shots For 5 m Fixed Ion Cannon", "rail": f"{capacity} Shot For 5 m Fixed Plasma Railgun",
                 "plasma": f"{capacity} Shots For 5 m Fixed Plasma Cannon"}[kind]   # (one line in the Gearforge)
        iv.update({"Guid": S(kind, "Item"), "DisplayName": k["name"], "Description": about, "Icon": "{G}" + S(kind, "Icon"),
                   "MassPerUnit": iv["MassPerUnit"] * k["times"]})
        put_def(f"{stem}.def", item, S(kind, "Item"))
        recipe = json.loads(json.dumps(defs[recipe_id][1]))
        pv = recipe["$Value"]
        if [o["Value"]["Item"] for o in pv["Outputs"]] != [item_id]:
            raise Fail(f"the {k['turret']}'s ammo recipe doesn't make its ammo any more")
        pv["Guid"] = S(kind, "AmmoRecipe")
        pv["Inputs"] = [{"Key": S(kind, f"recipe:input:{i}"), "Value": dict(e["Value"], Amount=e["Value"]["Amount"] * k["times"])}
                        for i, e in enumerate(pv["Inputs"])]
        pv["Outputs"] = [{"Key": S(kind, "recipe:output"), "Value": {"Item": S(kind, "Item"), "Amount": 1}}]
        put_def(f"{stem}_ItemRecipeDefinition.def", recipe, S(kind, "AmmoRecipe"))
        # (what it looks like dropped: its turret's ammo's)
        look = [e["$Value"] for f in defs[item_id][0].parent.glob("*_DroppedLook_Override.partialdef")
                for e in read_json(f)["$Value"]["Manipulator"]["ItemPrefabs"]["ModifiedKeys"] if e["$Key"] == item_id]
        if len(look) != 1:
            raise Fail(f"the {k['turret']}'s ammo has no dropped look of its own")
        types.append((S(kind, "Item"), S(kind, "Ammo")))
        looks.append((S(kind, "Item"), look[0]))
        out[kind] = {"item": S(kind, "Item"), "ammo": S(kind, "Ammo"), "round": rv["Guid"], "effect": fx[muzzles[kind]], "size": sizes[kind],
                     "capacity": capacity}

    # ---- the game's tables: which ammo each item is, its look dropped, that the Gearforge makes and holds it, its Ammo tab
    put_def("LargeAmmo_AmmoTypes_Override.partialdef", override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added(types)}),
            stable_id("large-ammo:override:ammo-types"))
    put_def("LargeAmmo_DroppedLook_Override.partialdef", override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added(looks)}),
            stable_id("large-ammo:override:dropped-look"))
    gear = read_json(vanilla / GEARFORGE / "Gearforge250_InventoryOutDefinition.partialdef")
    if gear["$Value"]["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("LargeAmmo_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, gear["$Value"]["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [],
                                                                                           "Added": [o["item"] for o in out.values()]}}),
            stable_id("large-ammo:override:gearforge-output"))
    tab = write_ammo_tab(vanilla)
    if any(S(kind, "AmmoRecipe") not in tab for kind in KINDS):
        raise Fail("the large ammo's recipes aren't among the Gearforge Ammo tab's (turretbase.AMMO_RECIPES)")
    # (a texture's picture is rewritten only when it changes (fteffects.write_texture): kept while its comptex is written)
    fresh = {g.name.split(".")[0] for g in ASSETS.iterdir() if g.suffix == ".comptex" and g.stat().st_mtime >= start}
    for f in sorted(ASSETS.iterdir()):   # (what this no longer writes; the forged files and the model aren't rewritten)
        if f.is_file() and f.suffix not in (".meta", ".fbx", ".gltf", ".model") and f.stat().st_mtime < start \
                and f.name.split(".")[0] not in fresh:
            for gone in (f, f.with_name(f.name + ".meta")):
                gone.unlink(missing_ok=True)
            print(f"  removed {f.name} (no longer written)")
    print("Large ammo written: " + "; ".join(f"{KINDS[k]['name']} x{o['size']:g} ({o['capacity']} a load)" for k, o in out.items()))
    return out
