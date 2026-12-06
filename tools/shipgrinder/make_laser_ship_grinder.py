#!/usr/bin/env python3
"""Writes the Laser Ship Grinder's Mod SDK content (sdkmod/LASER/Assets/LaserShipGrinder) next to its forged models. No scripts.

The user: "a ship based tool for a the laser grinder based on the existing grinder blocks for size; for looks lets
base it off the hand-held laser grinder ..., but lets also make the beam a bit wider, so it can hit multiple blocks at the same
time instead of just 1 at a time"; chose the large size and an 8 m reach.
- Underneath, the game's large ship grinder (Blocks/Grinder/400: its definitions copied, ids swapped): 2.5 x 2.5 x 4 m, its
  a conveyor port in its back, switched on from its terminal or the ship's tool key.
- The game's block grinders grind every block (not its own ship's) inside one ball at a fixed place. Ours: ZONE_R m round, its
  middle ZONE_R m ahead of the front face: it grinds from its face out to REACH m, a tier faster than the game's.
- Its model (tools/shipgrinder/forge_laser_ship_grinder.py): the hand grinder's coil barrel and Flower of Life oculus, both
  turning while it's switched on (the game's tool animator), drawn in the block's paint.
- Its beam (tools/shipgrinder/shipfx.py): the hand grinder's, wider, stopping at the first thing it meets; its sounds the
  hand grinder's (the Ion Cannon's hum, the grinding sizzle).
- TIMES the game grinder's cost and weight.

Usage:  blender --background --factory-startup --python tools/shipgrinder/forge_laser_ship_grinder.py -- sdkmod/LASER/Assets/LaserShipGrinder
        python tools/shipgrinder/make_laser_ship_grinder.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]   (after make_plasma_cannon.py:
        its plasma textures)
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from fttools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from turretbase import DECAL_MATERIALS, MIN_BLOCK_MASS, MORE_MATERIALS, block_space, by_guid, collision_cells, mass_of, material_unlock, vec  # noqa: E402
from turretbase import with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from ftblock import GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material, light_range, srgb_of  # noqa: E402
from ftlight import LIGHT_IDS, graft_light, light_copies  # noqa: E402  (its light menu: its beam's colour)
import laserfx  # noqa: E402
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402  (its glow and panels in its paint colour)
import ftglow  # noqa: E402  (its glow's picture)
import shipfx  # noqa: E402  (its beam)

S = lambda name: stable_id("laser-ship-grinder:" + name)   # noqa: E731
NAME = "Laser Grinder (Future Tech)"
POWER = 2000 # what it draws (a tool block's:, the user's power draws by size)
STEM = "LaserShipGrinder"
GRINDER = "Blocks/Grinder/400"
TIMES = 2                          # it costs and weighs this many times the game's large grinder
COST_PARTS = [("Laser", 2), ("Mainframe", 1)] # on top of its cost (turretbase.PART, the user), as the
#   game's large gyroscope takes them
GRINDING = -1.92                   # each block's integrity a second (the game's large grinder -1.5: a tier faster, x1.28)
DAMAGE_BOX = (1.0, 1.0, None)      # m: the box it hurts characters in, half: across, up, along (None: the grinding ball's reach)
COLOUR, CORE = (0.156, 0.352, 1.0), (0.75, 0.86, 1.0)   # the beam's blue and white-hot core (the hand grinder's: the Ion Cannon's)
HOT = (1.0, 0.55, 0.18)            # what it grinds, glowing hot
WIDTH, SPOT = 8.0, 1.3             # the beam: the hand grinder's this many times as wide; its hot spot's radius (m)
GLOW = "EmissiveWhite"             # the forge's glow slot
LIGHT_ONLY = "LightMenuOnly"       # (its light menu's swap's slot: none of its parts', so it lights nothing)
HUM, SIZZLE = "event:/LASER/IonBeam", "event:/LASER/LaserGrind"   # switched on (the Ion Cannon's hum), grinding (the hand grinder's)
SUBCATEGORY = "57d383fb-b3f3-4ce9-bc56-35b1b1ccae92"   # build menu: Tools, Construction (the game's grinders and welders)
ORDER = 1                          # after the game's grinders
ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / STEM
LAYOUT = HERE / "layout.json"
BEAM_DUMMY = "0cdc5a5e-8d33-4f57-b7b3-010102591463"   # the game grinder's effects' dummy type (ours at the oculus's front)
# the game's large grinder's own ids (the copies start from these)
V = dict(
    Binding="52c17136-7f54-4ce4-a936-6ca83b4574f2", ServerPrefab="d0206448-4cdb-491f-8746-51bc20d42e75",
    ServerComp="8cfe58e2-681f-4186-bac2-31f0f066a090", ClientPrefab="c0ca257b-a6df-4f34-afbd-e4e5decc42ab",
    ClientComp="c21ced4f-d2ca-4022-8c4d-afdf8adab50d", Powerable="cc4954a6-bd8d-4dae-92f5-ade1d1503f28",
    BlockModel="45c7c22b-0af5-46f8-99e2-09155bacf462", Breakable="42d3eebf-cbf8-4d36-8d39-426358a697a8",
    Recipe="b697e457-680a-40a0-b058-96cc7d7b5d05", Integrity="294c5abc-f0f9-4465-a4ee-125c36e31117",
    Effects="6a88c93b-a84a-4aaa-9705-fe59ca724ad5", Inventory="96075548-6c13-493f-b912-d762596623ff",
    Sphere="a654a626-ff0f-41cb-afd5-cae32a1c3a16", DamageBox="e75c58f0-8e72-46cd-8494-957523fd3d54",
    BlockFx="969af5c5-0a5e-46b0-ab0e-627accc482af", Conditional="3bbdf16e-62e3-43c4-9cb8-e258dc1358c0",
    BarrelDummy="4dbcb82e-33cd-409a-876c-2ae0e488032d", OculusDummy="4bbef53e-4d83-4030-a3c6-41ade1eddbb6",
    BarrelPrefab="989e21c7-ac89-454c-9d86-9e75b8d32749", BarrelComp="86c85a50-452a-4448-981f-8239a46092b2",
    OculusPrefab="af622953-4110-42ca-be58-caeee5fbd881", OculusComp="fc86feb4-571f-4301-97a0-38802b0bf383",
    BarrelModelComp="53128451-b9d8-45ee-9b7d-c5d9ff33afae", OculusModelComp="304960c6-446a-4b5b-800b-52f4478f1471",
    BaseModel="48aa020f-4f88-4e99-94e6-547eb7a4ce35", FracturedModel="7354144e-4484-452f-a1ab-7de417c6a0a5",
    DeformedModel="cbfc104f-fcd1-4f5e-92ed-341cca769236", BarrelModel="59f496c7-8858-4284-9adb-e937bb160937",
    OculusModel="3ca3b729-8175-43d6-9ce2-05355f90d4f3", Icon="3c20c727-0767-4372-a837-cfce91b2fcd8",
)
SPIN = "37a2edbf-3c4e-4d66-a185-2721a514f276"   # (the game grinder's blades' spin: one for both; ours one each)
COPIES = [   # (the game grinder's file, ours, its own id's key)
    ("Grinder400.partialdef", f"{STEM}.partialdef", "Binding"),
    ("Grinder400_Server.partialdef", f"{STEM}_Server.partialdef", "ServerPrefab"),
    ("Grinder400_ServerComposition.partialdef", f"{STEM}_ServerComposition.partialdef", "ServerComp"),
    ("Grinder400_Client.partialdef", f"{STEM}_Client.partialdef", "ClientPrefab"),
    ("Grinder400_ClientComposition.partialdef", f"{STEM}_ClientComposition.partialdef", "ClientComp"),
    ("Grinder400_GrindersPowerableBlockDefinition.partialdef", f"{STEM}_PowerableBlockDefinition.partialdef", "Powerable"),
    ("Grinder400_BlockModelDefinition.partialdef", f"{STEM}_BlockModelDefinition.partialdef", "BlockModel"),
    ("Grinder400_BreakableBlockDefinition.partialdef", f"{STEM}_BreakableBlockDefinition.partialdef", "Breakable"),
    ("Grinder400IntegrityToolDefinition.def", f"{STEM}_IntegrityToolDefinition.def", "Integrity"),
    ("Grinder400IntegrityToolEffectDefinition.def", f"{STEM}_IntegrityToolEffectDefinition.def", "Effects"),
    ("Grinder400InventoryDefinition.def", f"{STEM}_InventoryDefinition.def", "Inventory"),
    ("Grinder400SphereShapeEntityDetectorDefinition.def", f"{STEM}_SphereShapeEntityDetectorDefinition.def", "Sphere"),
    ("Grinder400DamageBoxShapeEntityDetectorDefinition.def", f"{STEM}_DamageBoxShapeEntityDetectorDefinition.def", "DamageBox"),
    ("Grinder400_Client_Grinders_BlockEffectsComponentDefinition.partialdef", f"{STEM}_BlockEffectsComponentDefinition.partialdef", "BlockFx"),
    ("Grinder400_ConditionalSubPartsDefinition.def", f"{STEM}_ConditionalSubPartsDefinition.def", "Conditional"),
    ("Grinder400_SubpartBladeLeft_DummyTypeDefinition.def", f"{STEM}_BarrelDummyTypeDefinition.def", "BarrelDummy"),
    ("Grinder400_SubpartBladeRight_DummyTypeDefinition.def", f"{STEM}_OculusDummyTypeDefinition.def", "OculusDummy"),
    ("SubParts/Grinder400_Subpart_BladeLeft_Client.def", f"{STEM}_BarrelPrefab.def", "BarrelPrefab"),
    ("SubParts/Grinder400_Subpart_BladeLeft_Client_Composite.def", f"{STEM}_BarrelComposite.def", "BarrelComp"),
    ("SubParts/Grinder400_Subpart_BladeRight_Client.def", f"{STEM}_OculusPrefab.def", "OculusPrefab"),
    ("SubParts/Grinder400_Subpart_BladeRight_Client_Composite.def", f"{STEM}_OculusComposite.def", "OculusComp"),
]
MODELS = {"BaseModel": "base", "FracturedModel": "fractured", "DeformedModel": "deformed", "BarrelModel": "barrel", "OculusModel": "oculus"}
PARTS = ("barrel", "oculus")   # (its turning parts: no place on the grid, no precise collider, the shared collision box)


def mat_of(part):
    m = part.split("-", 1)[1]
    return m[:-len("_Subpart")] if m.endswith("_Subpart") else m


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    gr = vanilla / GRINDER
    for key, file in (("Binding", "Grinder400.partialdef"), ("BlockModel", "Grinder400_BlockModelDefinition.partialdef"),
                      ("Conditional", "Grinder400_ConditionalSubPartsDefinition.def")):
        d = read_json(gr / file)["$Value"]
        if (d.get("Manipulator") or d)["Guid"] != V[key]:
            raise Fail(f"the game's large grinder isn't as it was ({file})")
    if not LAYOUT.exists() or not (ASSETS / f"{STEM}_Base.fbx").exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/shipgrinder/forge_laser_ship_grinder.py -- " + str(ASSETS))
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon" / "LaserPlasma.comptex").exists():
        raise Fail("make the Plasma Cannon first (its plasma is this one's): python tools/plasma/make_plasma_cannon.py")
    lay = read_json(LAYOUT)
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Glow=S("material:" + GLOW),
              PaintGlow=S("paint:material:" + GLOW), BarrelSpin=S("barrel:Spin"), OculusSpin=S("oculus:Spin"))
    ID.update({k: S(k) for k in LIGHT_IDS})
    meta(ASSETS, ID["Folder"])
    written = set()

    def put_def(name, doc, guid):
        put(ASSETS / name, to_json(doc))
        meta(ASSETS / name, guid)
        written.update((name, name + ".meta"))

    # ---- its glow: the hand grinder's blue, drawn in the block's paint (tools/paint.py), as bright as the game's own glows; the
    # Plasma Cannon's picture (ftglow: the oculus's petals less bright than its pupil, the rest on its bright middle)
    glow_material(vanilla, ASSETS, f"{STEM}Glow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(COLOUR), GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    written.update(f"{STEM}Glow{x}" for x in (".png", ".png.meta", "_cm.comptex", "_cm.comptex.meta", ".def", ".def.meta"))
    shared = paint.write(vanilla, ASSETS)
    paint.painted_glow(ASSETS / f"{STEM}Glow.def", ASSETS, f"{STEM}PaintGlow", ID["PaintGlow"], shared["glow"])
    written.update((f"{STEM}PaintGlow.def", f"{STEM}PaintGlow.def.meta"))

    # ---- the models: the forged files' metas, the .model files (the game's materials on our slots; its glow ours)
    files = {}
    for m in sorted(ASSETS.glob("*.fbx.meta")) + sorted(ASSETS.glob("*.gltf.meta")):   # (a level the forge no longer makes)
        if not m.with_suffix("").exists():
            m.unlink()
    for f in sorted(ASSETS.iterdir()):
        if f.name.startswith(STEM + "_") and f.suffix.lower() in (".fbx", ".gltf", ".png"):
            files[f.name] = S("file:" + f.name)
            meta(f, files[f.name])
            written.update((f.name, f.name + ".meta"))
    ids = {GLOW: ID["PaintGlow"]}
    for src in MATERIAL_SOURCES + [GRINDER + "/Models/NonFractured/Grinder400.model"]:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in {**MORE_MATERIALS, **DECAL_MATERIALS}.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    stems = {"base": "_Base", "fractured": "_Fractured", "deformed": "_Deformed", "barrel": "_Barrel", "oculus": "_Oculus"}
    for key, kind in MODELS.items():
        used = lay["materials"][kind]
        if any(not m for m in used.values()):
            raise Fail(f"the forged {kind} model has an empty level (the game's renderer asserts on one): forge it again")
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            ref = ids.get(n) or ids.get(base)
            if not ref:
                raise Fail(f"no game material for slot {n}")
            # (the block's panels take paint, its glow, and its turning parts' still copies: they're drawn in its paint; its
            # body's glow on the light menu till the user took the menu off that evening)
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared, moving=True)})
        part = STEM + stems[kind]
        collision = files.get(part + "_collision.gltf") or (shared["collider"] if kind in PARTS else None)
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": assigns,
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[part + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
                     "UsedMaterials": used[str(lod)],
                     "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 and kind not in PARTS else zero,
                                         "Rotation": zero, "Scale": 1}}
                    for lod in range(len(used))],
                "SnapToGrid": False,
                "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + collision if collision else None, "GroupsByFracture": [],
                                         "GeneratePreciseCollider": kind not in PARTS},
            },
        }
        f = ASSETS / (part + ".model")
        if not f.exists() or read_json(f) != model:   # (keep the builder's own copy when nothing changed)
            put(f, to_json(model))
        model_ids[key] = S("model:" + kind)
        meta(f, model_ids[key], material_unlock(lay, kind))   # (over the SDK's limits: unlocked, as the game's own metas do)
        written.update((f.name, f.name + ".meta"))

    # ---- the definitions: the game grinder's, ids swapped
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = files[f"{STEM}_200.png"]
    for key in MODELS:
        mapping[V[key]] = model_ids[key]
    mapping.update({LIGHT_IDS[k]: ID[k] for k in LIGHT_IDS})
    docs = {dst: (json.loads(swap(read_text(gr / src), mapping)), key) for src, dst, key in COPIES}

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name, icon, recipe, density, menu entry
    manip(f"{STEM}_PowerableBlockDefinition.partialdef").update(
        {"UIData": {"Name": NAME, "Icon": "{G}" + files[f"{STEM}_200.png"]}, "Recipe": ID["Recipe"], "Density": ID["Density"],
         "BlockKind": ID["Kind"], "ConsumedResource": {"Amount": POWER}})

    # its model: whole, damaged, broken; its dummies (the game grinder's, placed on ours: its ports where the game's are, the
    # turning parts' places, the beam's at the oculus's front facing ahead, the grinding ball's middle); its build stages
    bm = manip(f"{STEM}_BlockModelDefinition.partialdef")
    gm = read_json(gr / "Grinder400_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    theirs = {c["Value"]["Name"]: c["Value"] for c in gm["Dummies"]["Changed"]}
    need = ("Particles", "ConveyorBack", "ConveyorLeft", "ConveyorRight", "SubpartBladeLeft", "SubpartBladeRight", "ConstructionStages",
            "ActivationParticles", "DetectionDummy", "DamageDummy")
    if any(n not in theirs for n in need) or theirs["ActivationParticles"]["Type"] != BEAM_DUMMY:
        raise Fail(f"the game's large grinder's dummies aren't as they were (it has {sorted(theirs)})")

    def placed(d, pos=None, name=None, fracture=None, dtype=None):
        d = json.loads(json.dumps(d))
        if pos is not None:   # (moved: square to the block, no highlight section of the game model's)
            d["Transform"]["Transform"]["Position"] = block_space(pos)
            d["Transform"]["Transform"]["Orientation"] = {"X": 0, "Y": 0, "Z": 0, "W": 1}
            d["Transform"]["EulerHint"] = vec(0, 0, 0)
            d["HighlightSection"] = None
        if name:
            d["Name"] = name
        if fracture is not None:
            d["SupportingFracture"] = {"Id": fracture}
        if dtype:
            d["Type"] = dtype
        return d
    ports = lay["pieces"][0]   # (the housing's back, where the forge put the game's ports)
    dummies = [
        placed(theirs["Particles"], lay["particles"]),
        placed(theirs["ConveyorBack"], fracture=ports), # (the back's only: the housing is tube wide)
        placed(theirs["SubpartBladeLeft"], lay["barrel"], "SubpartBarrel", dtype=ID["BarrelDummy"]),
        placed(theirs["SubpartBladeRight"], lay["oculus"], "SubpartOculus", dtype=ID["OculusDummy"]),
        placed(theirs["ConstructionStages"], lay["construction"]),
        placed(theirs["ActivationParticles"], lay["tip"], "Beam"),
        placed(theirs["DetectionDummy"], lay["zone"]),
        placed(theirs["DamageDummy"], lay["zone"]),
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
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE + (GLOW, "AtlasDecal_Stickers01", "AtlasDecal_Stickers02", "AtlasDecal_Parts02",
                                                     "PaintedMetalYellow", "ConveyorsAtlas")]

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    stages = [   # (as the game's blocks go up: raw construction metal, finished more at each stage, then the whole model)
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

    # breaking: losing the housing's back (its ports) or the barrel and oculus wrecks it
    manip(f"{STEM}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}

    # its turning parts: the game blades' parts (added once the block works, turned while it's switched on by its tool animator),
    # ours: the barrel about its length, the oculus about its upright axle, drawn in the block's paint; their still copies in
    # the damaged and broken models hidden while they're there
    cs = manip(f"{STEM}_ConditionalSubPartsDefinition.def")
    cs["SubParts"] = {ID["BarrelDummy"]: ID["BarrelPrefab"], ID["OculusDummy"]: ID["OculusPrefab"]}
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    if not hide:
        raise Fail("its broken models have no still barrel and oculus to hide")
    cs["MeshPartsToHideWhenActive"] = [{"Key": S("hide:" + x), "Value": x} for x in hide]
    spin_doc = read_json(gr / "SubParts" / "Grinder400InfiniteRotationAnimationDefinition.def")
    if spin_doc["$Value"]["Guid"] != SPIN:
        raise Fail("the game grinder's blades' spin isn't as it was")
    for part, axis, (turn, up, down) in (("Barrel", vec(0, 0, 1), lay["spin"]), ("Oculus", vec(0, 1, 0), lay["oculus_spin"])):
        doc = json.loads(json.dumps(spin_doc))
        doc["$Value"].update({"Guid": ID[part + "Spin"], "RotationAxis": axis, "AngularSpeed": turn, "AngularSpeedup": up, "AngularSlowdown": down})
        put_def(f"{STEM}_{part}SpinDefinition.def", doc, ID[part + "Spin"])
        comp = docs[f"{STEM}_{part}Composite.def"][0]
        anims = [c for c in comp["$Value"]["Components"] if c["Value"]["Type"].endswith(".InfiniteRotationAnimationComponent")]
        if len(anims) != 1 or anims[0]["Value"]["Definition"] != SPIN:
            raise Fail("the game grinder's blade parts aren't as they were (one rigid animation, their spin)")
        anims[0]["Value"]["Definition"] = ID[part + "Spin"]
        docs[f"{STEM}_{part}ModelComponent.def"] = (paint.block_model(vanilla, ID[part + "ModelComp"], "{G}" + model_ids[part + "Model"]), part + "ModelComp")
        paint.follow(comp, ID[part + "ModelComp"])
    for name in (f"{STEM}_BarrelPrefab.def", f"{STEM}_OculusPrefab.def"):
        root = manip(name)["_entity"]
        for ob in root["ObjectBuilders"]:
            v = ob.get("Value")
            if isinstance(v, dict) and v.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
                if v["TransformWithEulerHint"]["Transform"]["Position"] != vec(0, 0, 0):
                    raise Fail("the game grinder's blade parts aren't at their dummies any more")
        root["DebugName"] = name.split("_")[1].replace("Prefab.def", "")

    # its grinding: a tier faster; every block in a ball ZONE_R round, its middle ZONE_R ahead of the front face (the interaction
    # point: its DetectionDummy), within reach of the block's origin; characters hurt in a box along the beam
    zone_r = lay["zone_radius"]
    zone = block_space(lay["zone"])
    reach = math.sqrt(sum(v * v for v in zone.values()))
    manip(f"{STEM}_IntegrityToolDefinition.def").update({"IntegrityChange": GRINDING, "MaxInteractionDistance": round(reach + 1.0, 2)})
    manip(f"{STEM}_SphereShapeEntityDetectorDefinition.def")["QueryRadius"] = zone_r
    hx, hy, hz = DAMAGE_BOX
    manip(f"{STEM}_DamageBoxShapeEntityDetectorDefinition.def")["QueryHalfExtents"] = vec(hx, hy, hz or zone_r)

    # its beam, played by the game (shipfx.py): while switched on until it first grinds, then while it grinds; its sounds
    beam = lay["reach"] + lay["front"] - lay["tip"][1]   # (from the oculus to the ball's far side)
    spec = shipfx.ship_grinder_effects(STEM, COLOUR, CORE, HOT, beam, WIDTH, SPOT)
    fx = laserfx.write_effects(vanilla, ASSETS, put_def, lambda k: S("fx:" + k), spec,
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))   # (the Plasma Cannon's plasma)

    def at_beam(effect):
        return {"ParticleEffect": effect, "Dummy": BEAM_DUMMY, "Scale": 1}
    ev = manip(f"{STEM}_IntegrityToolEffectDefinition.def")
    if ev.get("UseV2Audio") is not True or "ContactAudio" not in ev:
        raise Fail("the game grinder's effects aren't as they were (Grinder400IntegrityToolEffectDefinition)")
    ev.update({
        "OnActivationParticleEffect": at_beam(fx[STEM + "Beam"]), "OnPrimaryActionParticleEffect": at_beam(fx[STEM + "Grind"]),
        "OnPrimaryActionConstructionParticleEffect": at_beam(fx[STEM + "Grind"]),
        "OnDamagingEntityParticleEffect": at_beam(fx[STEM + "Contact"]), "CharacterMaterial": "Character", "Blade": None,
        "OnUseAudio": HUM, "UseV2Audio": True, "NoContactAudio": HUM, "ContactAudio": SIZZLE,
        "NoContactStartAudio": None, "NoContactStartFromContactAudio": None, "NoContactEndAudio": None,
        "ContactStartAudio": None, "ContactEndAudio": None})   # (no start or end sounds: a grind tick replays its start)

    # its light menu (evening, the user: "give the ship grinder and ship welder light menus, so their effects can be
    # recolored as well"): lighting nothing: all its glow stays in the block's paint (no light menu till then, the
    # user: "it mostly has moving parts, so it can fully use the paint gun for its color regions"); its swap on a slot nothing
    # of it has (LIGHT_ONLY), starting at the beam's blue; no point light, no toggle with the grid's lights
    docs.update({dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in light_copies(STEM)})
    glow_x = light_range(vanilla)[2]
    graft_light(vanilla, docs, STEM, ID, model_ids, [], COLOUR, glow=glow_x, brightness=GLOW_STRENGTH / glow_x, slot=LIGHT_ONLY,
                toggle=False)

    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- cost and weight: TIMES the game grinder's (its recipe's mix and build time; its mass from its density's curve and its
    # cells, as the game counts them)
    template = by_guid(vanilla / "Templates" / "Blocks" / "BaseDefinitions", read_json(gr / "Grinder400_GrindersPowerableBlockDefinition.partialdef")["$Value"]["BaseDefinition"])
    curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", template["$Value"]["Manipulator"]["Density"])["$Value"]["MassCurveModifier"]
    their_cells = collision_cells(gr / "Models" / "NonFractured" / "Grinder400.gltf")
    their_mass = mass_of(their_cells, curve)
    mix = read_json(gr / "Grinder400_BlockRecipeDefinition.partialdef")["$Value"]["Manipulator"]
    if mix["Guid"] != V["Recipe"] or not mix.get("CriticalItems"):
        raise Fail("the game grinder's recipe isn't as it was")

    def times(items, kind):
        return [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": it["Value"]["Item"], "Amount": it["Value"]["Amount"] * TIMES}}
                for i, it in enumerate(items or [])] or None
    put_def(f"{STEM}_RecipeDefinition.def", {
        "$Bundles": {"Game2": "2.0.1.3813", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.3813"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockRecipeDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Recipe"], "CriticalItems": with_parts(times(mix.get("CriticalItems"), "critical"), COST_PARTS,
                                                                      lambda p: S("recipe:part:" + p)),
                   "OptionalItems": times(mix.get("OptionalItems"), "optional"), "BuildTimePerItem": mix.get("BuildTimePerItem")}}, ID["Recipe"])
    n = collision_cells(ASSETS / f"{STEM}_Base_collision.gltf")
    if n != lay["cells"]:
        raise Fail(f"its collision has {n} cells, its forge counted {lay['cells']}")
    k = (TIMES * their_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    put_def(f"{STEM}_Density.def", {
        "$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(k, 4)}}, ID["Density"])

    # ---- build menu: Tools, Construction, its own group after the game's grinders
    put_def(f"{STEM}BlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": ORDER,
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": SUBCATEGORY}], "BlockKinds": []}}, ID["Group"])
    put_def(f"{STEM}BlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": NAME,
                   "Description": f" • Grinding Range - {lay['reach']:g}m\n • Grinding Width - {2 * lay['zone_radius']:g}m",   # (range
                   # and width only:, the user)
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    for f in sorted(ASSETS.iterdir()):   # (definitions this no longer writes; the forge's files and the textures stay)
        if f.is_file() and f.name not in written and f.name.endswith((".def", ".partialdef", ".def.meta", ".partialdef.meta")):
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    lightless.write(ASSETS, "LaserShipGrinder", NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "laser-ship-grinder-lightless:") # (the user)
    print(f"{NAME} written: {ASSETS} (block {ID['Powerable']}): {n} cells -> {mass_of(n, k):.0f} kg ({TIMES} x the large grinder's "
          f"{their_mass:.0f}, {their_cells} cells); grinds every block in a {zone_r:g} m ball at {zone} (block space, {reach:.2f} m from its "
          f"origin), {GRINDING} a second; beam {beam:.2f} m, {len(spec[STEM + 'Grind']['emitters'])} emitters grinding; hides {len(hide)} still parts")


if __name__ == "__main__":
    run_main(main)
