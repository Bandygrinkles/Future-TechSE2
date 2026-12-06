#!/usr/bin/env python3
"""Writes the Laser Ship Welder's Mod SDK content (sdkmod/LASER/Assets/LaserShipWelder) next to its forged models. No scripts.

The user: "a laser area welder based on the large welder tool block for ships"; chose a body of its own and a 12 m
reach.
- Underneath, the game's large ship welder (Blocks/Welder/400: its definitions copied, ids swapped): 2.5 x 2.5 x 4 m, its three
  conveyor ports (it takes its parts through them, as the game's), switched on from its terminal or the ship's tool key.
- The game's block welders weld every block (its own ship's too) inside one ball at a fixed place. Ours: ZONE_R m round, its
  middle ZONE_R m ahead of the front face: it welds from its face out to REACH m, a tier faster than the game's.
- Its model (tools/shipwelder/forge_laser_ship_welder.py): a projector head and a Flower of Life oculus, turning opposite ways
  while it's switched on (the game grinder's turning parts and tool animator, added), drawn in the block's paint.
- Its beam (tools/shipgrinder/shipfx.py): the Laser Grinder's, in the Plasma Cannon's green, stopping at the first thing it
  meets; its sounds the Laser Grinder's.
- TIMES the game welder's cost and weight.

Usage:  blender --background --factory-startup --python tools/shipwelder/forge_laser_ship_welder.py -- sdkmod/LASER/Assets/LaserShipWelder
        python tools/shipwelder/make_laser_ship_welder.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]   (after make_plasma_cannon.py:
        its plasma textures)
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "shipgrinder"))
from fttools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from turretbase import DECAL_MATERIALS, MIN_BLOCK_MASS, MORE_MATERIALS, block_space, by_guid, collision_cells, mass_of, material_unlock, vec  # noqa: E402
from turretbase import with_parts  # noqa: E402  (the game's advanced parts on top of its cost)
from ftblock import GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material, light_range, srgb_of  # noqa: E402
from ftlight import LIGHT_IDS, graft_light, light_copies, lit_glow  # noqa: E402  (its body's lights: the light menu's)
import laserfx  # noqa: E402
import lightless  # noqa: E402  (its lightless copy, cycled to in its card)
import paint  # noqa: E402  (its glow and panels in its paint colour)
import ftglow  # noqa: E402  (its glow's picture)
import shipfx  # noqa: E402  (its beam: the Laser Grinder's)

S = lambda name: stable_id("laser-ship-welder:" + name)   # noqa: E731
NAME = "Laser Welder (Future Tech)"
POWER = 2000 # what it draws (a tool block's:, the user's power draws by size)
STEM = "LaserShipWelder"
WELDER = "Blocks/Welder/400"
GRINDER = "Blocks/Grinder/400"     # (its turning parts' definitions: the game's welder has none)
TIMES = 2                          # it costs and weighs this many times the game's large welder
COST_PARTS = [("Laser", 2), ("Mainframe", 1)] # on top of its cost (turretbase.PART, the user), as the
#   Laser Ship Grinder and the game's large gyroscope take them
WELDING = 1.6                      # each block's integrity a second (the game's large welder 1.25: a tier faster, x1.28)
DAMAGE_BOX = (1.0, 1.0, None)      # m: the box it hurts characters in, half: across, up, along (None: the welding ball's reach)
COLOUR, CORE = (0.03, 1.0, 0.08), (0.55, 1.0, 0.6)   # the beam's green and white-hot core (the Plasma Cannon's)
HOT = (1.0, 0.72, 0.30)            # what it welds, glowing hot
WIDTH, SPOT = 8.0, 1.6             # the beam: the hand grinder's this many times as wide; its hot spot's radius (m)
GLOW = "EmissiveWhite"             # the forge's glow slot
HUM, SIZZLE = "event:/LASER/IonBeam", "event:/LASER/LaserGrind"   # switched on (the Ion Cannon's hum), welding (the hand grinder's sizzle)
SUBCATEGORY = "57d383fb-b3f3-4ce9-bc56-35b1b1ccae92"   # build menu: Tools, Construction (the game's grinders and welders)
ORDER = 2                          # after the game's welders and the Laser Grinder
ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / STEM
LAYOUT = HERE / "layout.json"
FLOW = 80.0   # m/s: its plasma flowing out, twice the grinder's: its longer beam came apart turning (shipfx: slow)
BEAM_DUMMY = "0cdc5a5e-8d33-4f57-b7b3-010102591463"   # the game welder's effects' dummy type (ours at the oculus's front)
ANIMATOR = "c5bef786-c5e4-4673-9f10-317c6d57338c"     # the game grinder's tool animator (turns child parts while switched on)
# the game's large welder's own ids (the copies start from these)
V = dict(
    Binding="5fbf0d9b-c139-4be1-8acf-1a5f93bd9b67", ServerPrefab="05c57716-a54e-4ced-9b48-28c25f2d0056",
    ServerComp="87709ce7-b99f-4b62-9ea6-e92ea22e6f9f", ClientPrefab="d6cca102-ab22-4f8a-a881-6bee82b39946",
    ClientComp="b4f522e3-36dc-41cd-95e3-6924e6e66ac3", Powerable="8d93186f-5ce4-4234-8724-d3d43443a56a",
    BlockModel="568a43fb-fafe-4f7e-9916-2543509f4be1", Breakable="bc732397-eeb3-414f-b462-8fcfb2a05b18",
    Recipe="6ff5a51e-d953-4892-9341-77561cb57a42", Integrity="c4962746-78b3-447f-8e32-a435314ab93d",
    Effects="d36aff35-c494-40c4-9b2d-98bb077f0936", Inventory="525fd8a6-d93e-46b2-9692-4cb295e9ca57",
    Sphere="566195f6-c343-4142-97c7-b41e9098d569", DamageBox="a20d19d1-e1dc-4ef1-bfb6-8c2d5da193fe",
    BlockFx="8715b937-b816-4876-af9c-066299559e27",
    BaseModel="3d37cbd1-6d52-4303-ad20-04e759b78724", FracturedModel="60b138e9-9b35-4623-bfd7-c89267b361a0",
    DeformedModel="99199895-b50d-46c4-b669-54c91203f11d", Icon="8bd71a64-49a1-4d25-bdbb-696a0c47efee",
)
# the game's large grinder's turning parts' ids (copied for ours)
G = dict(
    Conditional="3bbdf16e-62e3-43c4-9cb8-e258dc1358c0",
    HeadDummy="4dbcb82e-33cd-409a-876c-2ae0e488032d", OculusDummy="4bbef53e-4d83-4030-a3c6-41ade1eddbb6",
    HeadPrefab="989e21c7-ac89-454c-9d86-9e75b8d32749", HeadComp="86c85a50-452a-4448-981f-8239a46092b2",
    OculusPrefab="af622953-4110-42ca-be58-caeee5fbd881", OculusComp="fc86feb4-571f-4301-97a0-38802b0bf383",
    HeadModelComp="53128451-b9d8-45ee-9b7d-c5d9ff33afae", OculusModelComp="304960c6-446a-4b5b-800b-52f4478f1471",
)
SPIN = "37a2edbf-3c4e-4d66-a185-2721a514f276"   # (the game grinder's blades' spin: one for both; ours one each)
COPIES = [   # (the game's file (welder or grinder folder), ours, its own id's key)
    (WELDER, "Welder400.partialdef", f"{STEM}.partialdef", "Binding"),
    (WELDER, "Welder400_Server.partialdef", f"{STEM}_Server.partialdef", "ServerPrefab"),
    (WELDER, "Welder400_ServerComposition.partialdef", f"{STEM}_ServerComposition.partialdef", "ServerComp"),
    (WELDER, "Welder400_Client.partialdef", f"{STEM}_Client.partialdef", "ClientPrefab"),
    (WELDER, "Welder400_ClientComposition.partialdef", f"{STEM}_ClientComposition.partialdef", "ClientComp"),
    (WELDER, "Welder400_WeldersPowerableBlockDefinition.partialdef", f"{STEM}_PowerableBlockDefinition.partialdef", "Powerable"),
    (WELDER, "Welder400_BlockModelDefinition.partialdef", f"{STEM}_BlockModelDefinition.partialdef", "BlockModel"),
    (WELDER, "Welder400_BreakableBlockDefinition.partialdef", f"{STEM}_BreakableBlockDefinition.partialdef", "Breakable"),
    (WELDER, "Welder400IntegrityToolDefinition.def", f"{STEM}_IntegrityToolDefinition.def", "Integrity"),
    (WELDER, "Welder400IntegrityToolEffectDefinition.def", f"{STEM}_IntegrityToolEffectDefinition.def", "Effects"),
    (WELDER, "Welder400InventoryDefinition.def", f"{STEM}_InventoryDefinition.def", "Inventory"),
    (WELDER, "Welder400SphereShapeEntityDetectorDefinition.def", f"{STEM}_SphereShapeEntityDetectorDefinition.def", "Sphere"),
    (WELDER, "Welder400DamageBoxShapeEntityDetectorDefinition.def", f"{STEM}_DamageBoxShapeEntityDetectorDefinition.def", "DamageBox"),
    (WELDER, "Welder400_Client_Welders_BlockEffectsComponentDefinition.partialdef", f"{STEM}_BlockEffectsComponentDefinition.partialdef", "BlockFx"),
    (GRINDER, "Grinder400_ConditionalSubPartsDefinition.def", f"{STEM}_ConditionalSubPartsDefinition.def", "Conditional"),
    (GRINDER, "Grinder400_SubpartBladeLeft_DummyTypeDefinition.def", f"{STEM}_HeadDummyTypeDefinition.def", "HeadDummy"),
    (GRINDER, "Grinder400_SubpartBladeRight_DummyTypeDefinition.def", f"{STEM}_OculusDummyTypeDefinition.def", "OculusDummy"),
    (GRINDER, "SubParts/Grinder400_Subpart_BladeLeft_Client.def", f"{STEM}_HeadPrefab.def", "HeadPrefab"),
    (GRINDER, "SubParts/Grinder400_Subpart_BladeLeft_Client_Composite.def", f"{STEM}_HeadComposite.def", "HeadComp"),
    (GRINDER, "SubParts/Grinder400_Subpart_BladeRight_Client.def", f"{STEM}_OculusPrefab.def", "OculusPrefab"),
    (GRINDER, "SubParts/Grinder400_Subpart_BladeRight_Client_Composite.def", f"{STEM}_OculusComposite.def", "OculusComp"),
]
MODELS = {"BaseModel": "base", "FracturedModel": "fractured", "DeformedModel": "deformed", "HeadModel": "head", "OculusModel": "oculus"}
PARTS = ("head", "oculus")   # (its turning parts: no place on the grid, no precise collider, the shared collision box)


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
    we, gr = vanilla / WELDER, vanilla / GRINDER
    for folder, key, file in ((we, "Binding", "Welder400.partialdef"), (we, "BlockModel", "Welder400_BlockModelDefinition.partialdef"),
                              (gr, "Conditional", "Grinder400_ConditionalSubPartsDefinition.def")):
        d = read_json(folder / file)["$Value"]
        if (d.get("Manipulator") or d)["Guid"] != {**V, **G}[key]:
            raise Fail(f"the game's large welder or grinder isn't as it was ({file})")
    if not LAYOUT.exists() or not (ASSETS / f"{STEM}_Base.fbx").exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/shipwelder/forge_laser_ship_welder.py -- " + str(ASSETS))
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon" / "LaserPlasma.comptex").exists():
        raise Fail("make the Plasma Cannon first (its plasma is this one's): python tools/plasma/make_plasma_cannon.py")
    lay = read_json(LAYOUT)
    ID = {k: S(k) for k in {**V, **G}}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), Glow=S("material:" + GLOW),
              PaintGlow=S("paint:material:" + GLOW), HeadSpin=S("head:Spin"), OculusSpin=S("oculus:Spin"),
              PartsKey=S("component:ConditionalSubParts"), AnimatorKey=S("component:ToolAnimator"))
    ID.update({k: S(k) for k in LIGHT_IDS})
    meta(ASSETS, ID["Folder"])
    written = set()

    def put_def(name, doc, guid):
        put(ASSETS / name, to_json(doc))
        meta(ASSETS / name, guid)
        written.update((name, name + ".meta"))

    # ---- its glow: the Plasma Cannon's green, drawn in the block's paint (tools/paint.py), as bright as the game's own glows;
    # the Plasma Cannon's picture (ftglow: the oculus's petals less bright than its pupil, the rest on its bright middle)
    glow_material(vanilla, ASSETS, f"{STEM}Glow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(COLOUR), GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    written.update(f"{STEM}Glow{x}" for x in (".png", ".png.meta", "_cm.comptex", "_cm.comptex.meta", ".def", ".def.meta"))
    shared = paint.write(vanilla, ASSETS)
    paint.painted_glow(ASSETS / f"{STEM}Glow.def", ASSETS, f"{STEM}PaintGlow", ID["PaintGlow"], shared["glow"])
    written.update((f"{STEM}PaintGlow.def", f"{STEM}PaintGlow.def.meta"))
    lights = lit_glow(vanilla, ASSETS.parent / paint.SHARED,   # (its body's lights: the light menu's, as the fixed guns'; shared with them)
                      tuple(stable_id("laser-light:" + k) for k in ("off:Image", "off:Texture", "off:Material", "lit:Material")))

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
    for src in MATERIAL_SOURCES + [WELDER + "/Models/NonFractured/Welder400.model", GRINDER + "/Models/NonFractured/Grinder400.model"]:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in {**MORE_MATERIALS, **DECAL_MATERIALS}.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    stems = {"base": "_Base", "fractured": "_Fractured", "deformed": "_Deformed", "head": "_Head", "oculus": "_Oculus"}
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
            if n == GLOW and kind in paint.BLOCK_KINDS:   # (its body's lights: unlit; lit in the light's colour while it works,
                ref = lights["off"]                         # graft_light below; its turning parts and their still copies keep paint)
            # (the block's panels take paint, and its turning parts' still copies: they're drawn in its paint)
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

    # ---- the definitions: the game welder's (and the game grinder's turning parts'), ids swapped
    mapping = {v: ID[k] for k, v in {**V, **G}.items() if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = files[f"{STEM}_200.png"]
    for key in ("BaseModel", "FracturedModel", "DeformedModel"):
        mapping[V[key]] = model_ids[key]
    mapping.update({LIGHT_IDS[k]: ID[k] for k in LIGHT_IDS})
    docs = {dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in COPIES}

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name, icon, recipe, density, menu entry
    manip(f"{STEM}_PowerableBlockDefinition.partialdef").update(
        {"UIData": {"Name": NAME, "Icon": "{G}" + files[f"{STEM}_200.png"]}, "Recipe": ID["Recipe"], "Density": ID["Density"],
         "BlockKind": ID["Kind"], "ConsumedResource": {"Amount": POWER}})

    # its turning parts on the client: the game grinder's two (its conditional parts, its tool animator), after the welder's own
    comp = manip(f"{STEM}_ClientComposition.partialdef")
    keys = comp["Components"]["Keys"]
    if ID["PartsKey"] in keys or len(keys) != 13 or keys[-1] != "be99858c-b512-4bd3-92ea-e0a25068c49d":
        raise Fail("the game welder's client composition isn't as it was")
    for key, definition, kind in ((ID["PartsKey"], ID["Conditional"], "Game2:Keen.Game2.Client.WorldObjects.CubeBlocks.Effects.ConditionalSubPartsComponent"),
                                  (ID["AnimatorKey"], ANIMATOR, "Game2:Keen.Game2.Client.WorldObjects.Shared.Render.Drills.DrillAnimatorComponent")):
        comp["Components"]["Changed"].append({"Kind": "Insert", "Index": len(keys), "Value": {"Definition": definition, "Type": kind}})
        keys.append(key)
    comp["TagSlots"]["ModifiedKeys"] += [{"$Key": "ConditionalSubPartsComponent", "$Value": ID["PartsKey"]},
                                         {"$Key": "DrillAnimatorComponent", "$Value": ID["AnimatorKey"]}]
    obs = manip(f"{STEM}_Client.partialdef")["_entity"]["ObjectBuilders"]
    if sorted(obs["Keys"]) != sorted(keys[:13]):
        raise Fail("the game welder's client prefab doesn't match its composition")
    for key in (ID["PartsKey"], ID["AnimatorKey"]):
        obs["Changed"].append({"Kind": "Insert", "Index": len(obs["Keys"]), "Value": None})
        obs["Keys"].append(key)

    # its model: whole, damaged, broken; its dummies (the game welder's, placed on ours: its ports where the game's are, the beam's
    # at the oculus's front facing ahead, the welding ball's middle; the game grinder's two for the turning parts); its build stages
    bm = manip(f"{STEM}_BlockModelDefinition.partialdef")
    wm = read_json(we / "Welder400_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    gm = read_json(gr / "Grinder400_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    theirs = {c["Value"]["Name"]: c["Value"] for c in wm["Dummies"]["Changed"]}
    blades = {c["Value"]["Name"]: c["Value"] for c in gm["Dummies"]["Changed"]}
    need = ("Particles", "ConveyorBack", "ConveyorLeft", "ConveyorRight", "WelderParticle", "WelderDummy", "WelderDamage")
    if any(n not in theirs for n in need) or theirs["WelderParticle"]["Type"] != BEAM_DUMMY or "SubpartBladeLeft" not in blades:
        raise Fail(f"the game's large welder's dummies aren't as they were (it has {sorted(theirs)})")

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
    ports = lay["pieces"][0]   # (the back, where the forge put the game's ports)
    dummies = [
        placed(theirs["Particles"], lay["particles"]),
        placed(theirs["ConveyorBack"], fracture=ports), # (the back's only: the grinder's tube-wide housing)
        placed(blades["SubpartBladeLeft"], lay["head"], "SubpartHead", dtype=ID["HeadDummy"]),
        placed(blades["SubpartBladeRight"], lay["oculus"], "SubpartOculus", dtype=ID["OculusDummy"]),
        placed(theirs["WelderParticle"], lay["tip"], "Beam"),
        placed(theirs["WelderDummy"], lay["zone"]),
        placed(theirs["WelderDamage"], lay["zone"]),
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

    # breaking: losing the back (its ports) or the head and oculus wrecks it
    manip(f"{STEM}_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}

    # its turning parts (added once the block works, turned while it's switched on by its tool animator): the head about the
    # beam's line, the oculus the other way, drawn in the block's paint; their still copies in the damaged and broken models
    # hidden while they're there
    cs = manip(f"{STEM}_ConditionalSubPartsDefinition.def")
    cs["SubParts"] = {ID["HeadDummy"]: ID["HeadPrefab"], ID["OculusDummy"]: ID["OculusPrefab"]}
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    if not hide:
        raise Fail("its broken models have no still head and oculus to hide")
    cs["MeshPartsToHideWhenActive"] = [{"Key": S("hide:" + x), "Value": x} for x in hide]
    spin_doc = read_json(gr / "SubParts" / "Grinder400InfiniteRotationAnimationDefinition.def")
    if spin_doc["$Value"]["Guid"] != SPIN:
        raise Fail("the game grinder's blades' spin isn't as it was")
    for part, axis, (turn, up, down) in (("Head", vec(0, 0, 1), lay["spin"]), ("Oculus", vec(0, 0, -1), lay["oculus_spin"])):
        doc = json.loads(json.dumps(spin_doc))
        doc["$Value"].update({"Guid": ID[part + "Spin"], "RotationAxis": axis, "AngularSpeed": turn, "AngularSpeedup": up, "AngularSlowdown": down})
        put_def(f"{STEM}_{part}SpinDefinition.def", doc, ID[part + "Spin"])
        comp_doc = docs[f"{STEM}_{part}Composite.def"][0]
        anims = [c for c in comp_doc["$Value"]["Components"] if c["Value"]["Type"].endswith(".InfiniteRotationAnimationComponent")]
        if len(anims) != 1 or anims[0]["Value"]["Definition"] != SPIN:
            raise Fail("the game grinder's blade parts aren't as they were (one rigid animation, their spin)")
        anims[0]["Value"]["Definition"] = ID[part + "Spin"]
        docs[f"{STEM}_{part}ModelComponent.def"] = (paint.block_model(vanilla, ID[part + "ModelComp"], "{G}" + model_ids[part + "Model"]), part + "ModelComp")
        paint.follow(comp_doc, ID[part + "ModelComp"])
    for name in (f"{STEM}_HeadPrefab.def", f"{STEM}_OculusPrefab.def"):
        root = manip(name)["_entity"]
        for ob in root["ObjectBuilders"]:
            v = ob.get("Value")
            if isinstance(v, dict) and v.get("$Type", "").endswith("ChildTransformComponentObjectBuilder"):
                if v["TransformWithEulerHint"]["Transform"]["Position"] != vec(0, 0, 0):
                    raise Fail("the game grinder's blade parts aren't at their dummies any more")
        root["DebugName"] = name.split("_")[1].replace("Prefab.def", "")

    # its welding: a tier faster; every block in a ball ZONE_R round, its middle ZONE_R ahead of the front face (the interaction
    # point: its WelderDummy), within reach of the block's origin; characters hurt in a box along the beam
    zone_r = lay["zone_radius"]
    zone = block_space(lay["zone"])
    reach = math.sqrt(sum(v * v for v in zone.values()))
    tool = manip(f"{STEM}_IntegrityToolDefinition.def")
    if tool["IntegrityChange"] <= 0 or tool["AllowParentTarget"] is not True:
        raise Fail("the game welder's tool isn't as it was")
    tool.update({"IntegrityChange": WELDING, "MaxInteractionDistance": round(reach + 1.0, 2)})
    manip(f"{STEM}_SphereShapeEntityDetectorDefinition.def")["QueryRadius"] = zone_r
    hx, hy, hz = DAMAGE_BOX
    manip(f"{STEM}_DamageBoxShapeEntityDetectorDefinition.def")["QueryHalfExtents"] = vec(hx, hy, hz or zone_r)

    # its beam, played by the game (shipfx.py): while switched on until it first welds, then while it welds; its sounds
    beam = lay["reach"] + lay["front"] - lay["tip"][1]   # (from the oculus to the ball's far side)
    spec = shipfx.ship_grinder_effects(STEM, COLOUR, CORE, HOT, beam, WIDTH, SPOT, slow=FLOW)
    fx = laserfx.write_effects(vanilla, ASSETS, put_def, lambda k: S("fx:" + k), spec,
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))   # (the Plasma Cannon's plasma)

    def at_beam(effect):
        return {"ParticleEffect": effect, "Dummy": BEAM_DUMMY, "Scale": 1}
    ev = manip(f"{STEM}_IntegrityToolEffectDefinition.def")
    if ev.get("UseV2Audio") is not True or "ContactAudio" not in ev:
        raise Fail("the game welder's effects aren't as they were (Welder400IntegrityToolEffectDefinition)")
    ev.update({
        "OnActivationParticleEffect": at_beam(fx[STEM + "Beam"]), "OnPrimaryActionParticleEffect": at_beam(fx[STEM + "Grind"]),
        "OnPrimaryActionConstructionParticleEffect": at_beam(fx[STEM + "Grind"]),
        "OnDamagingEntityParticleEffect": at_beam(fx[STEM + "Contact"]), "CharacterMaterial": "Character",
        "OnUseAudio": HUM, "UseV2Audio": True, "NoContactAudio": HUM, "ContactAudio": SIZZLE,
        "NoContactStartAudio": None, "NoContactStartFromContactAudio": None, "NoContactEndAudio": None,
        "ContactStartAudio": None, "ContactEndAudio": None})   # (no start or end sounds: a weld tick replays its start)

    # its lights: the game's light menu (colour and brightness, its beam's colour to start with, as bright as its glow was); its
    # body's glow lit in them while it works (the game's swap of the block's own models); no point light, no toggle with the
    # grid's lights. Its turning parts and oculus keep the block's paint (moving parts can't follow the menu script-free)
    docs.update({dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in light_copies(STEM)})
    lit_parts = sorted({f"{lay['intact_group']}-{GLOW}"} | {x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("-" + GLOW)})
    glow_x = light_range(vanilla)[2]
    graft_light(vanilla, docs, STEM, ID, model_ids, lit_parts, COLOUR, glow=glow_x, brightness=GLOW_STRENGTH / glow_x, slot=GLOW,
                lit_material=lights["lit"], toggle=False)

    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- cost and weight: TIMES the game welder's (its recipe's mix and build time; its mass from its density's curve and its
    # cells, as the game counts them)
    template = by_guid(vanilla / "Templates" / "Blocks" / "BaseDefinitions",
                       read_json(we / "Welder400_WeldersPowerableBlockDefinition.partialdef")["$Value"]["BaseDefinition"])
    curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", template["$Value"]["Manipulator"]["Density"])["$Value"]["MassCurveModifier"]
    their_cells = collision_cells(we / "Models" / "NonFractured" / "Welder400.gltf")
    their_mass = mass_of(their_cells, curve)
    mix = read_json(we / "Welder400_BlockRecipeDefinition.partialdef")["$Value"]["Manipulator"]
    if mix["Guid"] != V["Recipe"] or not mix.get("CriticalItems"):
        raise Fail("the game welder's recipe isn't as it was")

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

    # ---- build menu: Tools, Construction, its own group after the game's welders
    put_def(f"{STEM}BlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": ORDER,
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": SUBCATEGORY}], "BlockKinds": []}}, ID["Group"])
    put_def(f"{STEM}BlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": NAME,
                   "Description": f" • Welding Range - {lay['reach']:g}m\n • Welding Width - {2 * lay['zone_radius']:g}m",   # (range
                   # and width only:, the user)
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    for f in sorted(ASSETS.iterdir()):   # (definitions this no longer writes; the forge's files and the textures stay)
        if f.is_file() and f.name not in written and f.name.endswith((".def", ".partialdef", ".def.meta", ".partialdef.meta")):
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    lightless.write(ASSETS, STEM, NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "laser-ship-welder-lightless:") # (the user)
    print(f"{NAME} written: {ASSETS} (block {ID['Powerable']}): {n} cells -> {mass_of(n, k):.0f} kg ({TIMES} x the large welder's "
          f"{their_mass:.0f}, {their_cells} cells); welds every block in a {zone_r:g} m ball at {zone} (block space, {reach:.2f} m from its "
          f"origin), {WELDING} a second; beam {beam:.2f} m, {len(spec[STEM + 'Grind']['emitters'])} emitters welding; hides {len(hide)} still parts")


if __name__ == "__main__":
    run_main(main)
