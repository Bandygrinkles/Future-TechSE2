#!/usr/bin/env python3
"""Writes L.A.S.E.R's Material Synthesizer's Mod SDK content (sdkmod/LASER/Assets/MaterialSynthesizer) next to its forged models.

the user: "a 2.5m production block, "Material Synthesizer" with a plasma orb rotating inside of two intersecting
gyroscopes; that can craft all of the different materials from the smelter, fabricator and refinery blocks; so all the
materials can be crafted with 1 neat looking 2.5m production block". The game's 2.5 m Smelter underneath (its definitions
copied, ids swapped):
- its converter with the Smelter's, the Refinery's, the Fabricator's and the Assembler's own recipe lists,
  a tab each (Smelting, Refining, Fabrication, Assembly; the game's lists, so the game's recipes and times), at the game's
  production speed;
- its input takes any ore or part, its output any part (the three blocks' together), the Refinery's room in each;
- its oculus (the Plasma Cannon's Flower of Life; a gimbal pair and an orb before): the Smelter's turning
  part (its ConditionalSubParts prefab, spun by the Smelter's own animation controller while it works), turning about its
  axle toward the window; drawn in the block's paint;
- its ports, terminal (its screen and keyboard: "Press F" opens the production screen) and input hatch the Smelter's, where
  the Smelter has them (since; the screens and hatch lower on its front before); no module sockets;
- its screens (evening, the user): the Main Display the game's LCD Narrow across its face's top, the Secondary
  Display the terminal's screen; the keyboard drawn, not a screen;
- twice the Smelter's power while it works (POWER_K), PCU 550, the Smelter's cost and parts plus PARTS.

Usage:  blender --background --factory-startup --python tools/synthesizer/forge_material_synthesizer.py -- sdkmod/LASER/Assets/MaterialSynthesizer
        python tools/synthesizer/make_material_synthesizer.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import Fail, ROOT, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from turretbase import MORE_MATERIALS, block_space, by_guid, material_unlock, vec, with_parts  # noqa: E402
from ftblock import GLOW_STRENGTH, LATE, MATERIAL_SOURCES, METAL, PAINTED, glow_material, hierarchy_of, srgb_of, write_orb  # noqa: E402
from ftblock import light_range  # noqa: E402
from ftlight import LIGHT, LIGHT_IDS, graft_light, light_copies, lit_glow  # noqa: E402  (its light menu)
import ftglow  # noqa: E402
import paint  # noqa: E402

S = lambda name: stable_id("material-synthesizer:" + name)   # noqa: E731  (its ids: L.A.S.E.R's own)
STEM = "MaterialSynthesizer"
NAME = "Material Synthesizer (Future Tech)"
DESCRIPTION = "Smelts, refines, fabricates and assembles: everything the Smelter, Refinery, Fabricator and Assembler make, in one block."
SMELTER = "Blocks/Smelter/250"
LISTS = {   # its tabs: (the tab's name, the game's recipe list: the Smelter's, the Refinery's, the Fabricator's, the Assembler's)
    "smelting": ("Smelting", "6eb93391-f5d2-4dea-bd23-512e8f3344cb"),
    "refining": ("Refining", "97670719-c53f-45f0-800a-b94f9c7ab986"),
    "fabrication": ("Fabrication", "0d4cadd8-fb26-4c80-986d-1a878d68f465"),
    "assembly": ("Assembly", "5a4d831d-5608-41ed-8a87-8bc54bd4e1fd"), # (the user: "add the assembler production")
}
TAB_TEMPLATE = "System/ItemConverters/Ingots.def"
POWER_K = 2 # what it draws while it works: the Smelter's this many times (the user: "double the
#                                  smelter power draw while working"; 2000, the tool blocks' line of their table, before)
PCU = 550 # (the user: "lets make the synth use 550 PCU")
ROOM = 25200                     # its input's and output's most mass (kg: the Refinery's)
PARTS = [("Superconductor", 4), ("GravityCore", 4), ("Laser", 8), ("PermanentMagnet", 8)] # on top (turretbase.PART,
#   the user: "make the material synth cost more to build, use laser materials as well as permanent magnets")
# its cost: the four blocks it does the work of, their parts together, COST times, PARTS on top (the user's screenshots:
# the 5 m Assembler 160 items in the build screen, "our material cost numbers should be higher for the synth"; the game shows a
# block's recipe times its 2.5 m cells: the Assembler's 20 x 8, ours x 1). The Smelter's parts twice before (32 in all)
COST_OF = ("Smelter/250/Smelter250_CubeBlockRecipeDefinition.partialdef", "Refinery/Recipe/Refinery_RecipeDefinition.partialdef",
           "Fabricator/1000/Fabricator1000_CubeBlockRecipeDefinition.partialdef", "Assembler/Recipe/Assembler_RecipeDefinition.partialdef")
COST = 1.5
# then (later, the user: "remove the titanium sheets and electronic parts from the material synth cost and make it cost
# 10 extra motherboards, 15 extra chemical synthesizers and 25 extra gold thread"): items left out, and extras on its critical
# parts (after COST)
DROP = {"25708e8a-c097-434c-96c2-56641fb0c3d1": "TitaniumSheet", "3df97616-e714-4ddc-baa6-d8fa2df800ce": "ElectronicParts"}
EXTRA = {"828c2c1e-25e0-44c7-870a-a20810725726": 10, "c736b732-4ef4-4728-be76-5cfbc6d6c01d": 15, "d92a5083-ff39-4fd9-a876-fef754d08c13": 25}
#   (Motherboard, ChemicalSynthesizer, GoldThread)
POWER = 2000 # what it draws while it works (the user: "change the power draw to be 2000"; the
#                                  Smelter's twice, 1600, before)
SPIN = 120                       # its oculus's spin while it works, degrees a second
GREEN = (0.03, 1.0, 0.08)        # its glow's starting colour (linear): the Plasma Cannon's plasma (drawn in the block's paint)
GLOW = "PlasmaGlow"
FILES = {   # the Smelter's file: (ours, its id's key)
    "Smelter250.partialdef": (f"{STEM}.partialdef", "Binding"),
    "Smelter250_BlockModelDefinition.partialdef": (f"{STEM}_BlockModelDefinition.partialdef", "BlockModel"),
    "Smelter250_BreakableBlockDefinition.partialdef": (f"{STEM}_BreakableBlockDefinition.partialdef", "Breakable"),
    "Smelter250_Client.partialdef": (f"{STEM}_Client.partialdef", "ClientPrefab"),
    "Smelter250_ClientComposition.partialdef": (f"{STEM}_ClientComposition.partialdef", "ClientComp"),
    "Smelter250_Client_BlockMaterialSwapperDefinition.def": (f"{STEM}_BlockMaterialSwapperDefinition.def", "WorkSwapper"),
    "Smelter250_Client_ConditionalSubPartsDefinition.def": (f"{STEM}_ConditionalSubPartsDefinition.def", "Conditional"),
    "Smelter250_Client_ConditionalSubPartsDefinition_DummyTypeDefinition.def": (f"{STEM}_SubpartDummy.def", "SubpartDummy"),
    "Smelter250_CubeBlockRecipeDefinition.partialdef": (f"{STEM}_RecipeDefinition.partialdef", "Recipe"),
    "Smelter250_InventoryInDefinition.partialdef": (f"{STEM}_InventoryInDefinition.partialdef", "InventoryIn"),
    "Smelter250_InventoryOutDefinition.partialdef": (f"{STEM}_InventoryOutDefinition.partialdef", "InventoryOut"),
    "Smelter250_ItemConverterDefinition.partialdef": (f"{STEM}_ItemConverterDefinition.partialdef", "Converter"),
    "Smelter250_LcdMultiPanelDefinition.partialdef": (f"{STEM}_LcdMultiPanelDefinition.partialdef", "Lcd"),
    "Smelter250_ProductionPowerableBlockDefinition.partialdef": (f"{STEM}_PowerableBlockDefinition.partialdef", "Powerable"),
    "Smelter250_Production_BlockEffectsComponentDefinition.partialdef": (f"{STEM}_BlockEffectsComponentDefinition.partialdef", "Effects"),
    "Smelter250_Server.partialdef": (f"{STEM}_Server.partialdef", "ServerPrefab"),
    "Smelter250_ServerComposition.partialdef": (f"{STEM}_ServerComposition.partialdef", "ServerComp"),
    "Subpart/SmelterSubpart01_Client.def": (f"{STEM}_GimbalPrefab.def", "SubPrefab"),
    "Subpart/SmelterSubpart01_Client_Composite.def": (f"{STEM}_GimbalOuter_Composite.def", "SubComp"),
    "Subpart/SmelterSubpart01_Client_InfiniteRotationAnimationDefinition.def": (f"{STEM}_GimbalOuter_SpinDefinition.def", "SubSpin"),
    "Subpart/SmelterSubpart01_Client_ModelComponentDefinition.def": (f"{STEM}_GimbalOuter_ModelComponentDefinition.def", "SubModelComp"),
}
MODELS = {"BaseModel": ("_Base", "base"), "FracturedModel": ("_Fractured", "fractured"), "DeformedModel": ("_Deformed", "deformed"),
          "OculusModel": ("_Oculus", "oculus")}
OWN = ("oculus",)
# the dummies' fracture pieces (forge_material_synthesizer.py's TAKEN: the piece each one's mesh is in; others the body's)
SUPPORT = {"SmelterInput_Front_01": "Fracture_02", "CustomDisplay01": "Fracture_02", "CustomDisplay02": "Fracture_02"}
SMELTER_MODELS = ("Models/NonFractured/Base/Smelter_250.model", "Models/Fractured/Smelter_250_Fractured.model", "Models/Deformed/Smelter_250_Deformed.model")
NARROW_MODEL = "Blocks/LCDPanels/NarrowLCD/250/Models/NonFractured/NarrowLCD250.model"   # (the LCD Narrow's: its materials)
NARROW_LCD = "Blocks/LCDPanels/NarrowLCD/250/LCDNarrow250_LcdMultiPanelDefinition.partialdef"
SCREENS = (("LCDScreen_Off", "Main Display", NARROW_LCD), ("CustomDisplay01", "Secondary Display", None))   # (its screens: the
#   material of the mesh part each is drawn on, its name, whose screen's settings (None: the Smelter's main one's))


def guid_of(doc):
    v = doc["$Value"]
    return v.get("Guid") or (v.get("Manipulator") or {}).get("Guid")


def q_mul(a, b):
    """Quaternions (x, y, z, w): a then... a * b."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def q_of(m):
    """A rotation matrix's (3x3, rows) quaternion (x, y, z, w)."""
    t = m[0][0] + m[1][1] + m[2][2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        return ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, 0.25 * s)
    i = max(range(3), key=lambda k: m[k][k])
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1.0 + m[i][i] - m[j][j] - m[k][k]) * 2
    q = [0.0, 0.0, 0.0, (m[k][j] - m[j][k]) / s]
    q[i] = 0.25 * s
    q[j] = (m[j][i] + m[i][j]) / s
    q[k] = (m[k][i] + m[i][k]) / s
    return tuple(q)


def game_xf(matrix):
    """A Blender transform (4x4 rows) in the game's block axes ((x, y, z) -> (x, z, -y)): (its 3x3, its move)."""
    A = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]   # (Blender to game)
    R = [r[:3] for r in matrix[:3]]
    t = [matrix[0][3], matrix[1][3], matrix[2][3]]
    AR = [[sum(A[i][k] * R[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    G = [[sum(AR[i][k] * A[j][k] for k in range(3)) for j in range(3)] for i in range(3)]   # (A R A^T: A^-1 = A^T)
    return G, [sum(A[i][k] * t[k] for k in range(3)) for i in range(3)]


def make(vanilla):
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / STEM
    layout_file = ROOT / "tools" / "synthesizer" / "layout.json"
    if not (assets / f"{STEM}_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/synthesizer/forge_material_synthesizer.py -- " + str(assets))
    lay = read_json(layout_file)
    sm = vanilla / SMELTER
    docs, theirs = {}, {}
    for src, (dst, key) in FILES.items():
        text = read_text(sm / src)
        theirs[key] = guid_of(json.loads(text))
        docs[dst] = (text, key)
    ID = {key: S(key) for key in theirs}
    # (the Smelter's working swap keeps the id it had as "Swapper"; the light menu's swap takes that key: ftlight's)
    ID.update(WorkSwapper=S("Swapper"), Swapper=S("light:Swapper"), PointLight=S("PointLight"))
    ID.update(Folder=S("Folder"), Group=S("BlockGroup"), Kind=S("BlockKind"), Glow=S("material:" + GLOW), PaintGlow=S("paint:material:" + GLOW))
    for k in LISTS:
        ID["tab:" + k] = S("tab:" + k)
    meta(assets, ID["Folder"])
    written = set()

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
        written.update((name, name + ".meta"))

    # ---- its glow (the plasma's green as made, drawn in the block's paint: tools/paint.py)
    glow_material(vanilla, assets, f"{STEM}Glow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), srgb_of(GREEN), GLOW_STRENGTH, ftglow.picture(GREEN))
    shared = paint.write(vanilla, assets)
    paint.painted_glow(assets / f"{STEM}Glow.def", assets, f"{STEM}PaintGlow", ID["PaintGlow"], shared["glow"])
    for f in assets.iterdir():
        if f.name.startswith(f"{STEM}Glow") or f.name.startswith(f"{STEM}PaintGlow"):
            written.add(f.name)

    # ---- the models: the forged files' metas, the .model files (the game's materials on our slots, the Smelter's on its meshes)
    files = {}
    for m in sorted(assets.glob("*.fbx.meta")) + sorted(assets.glob("*.gltf.meta")):
        if not m.with_suffix("").exists():
            m.unlink()
    for f in sorted(assets.iterdir()):
        if f.name.startswith(STEM + "_") and f.suffix.lower() in (".fbx", ".gltf", ".png"):
            files[f.name] = S(f.name)
            meta(f, files[f.name])
            written.update((f.name, f.name + ".meta"))
    ids = {GLOW: ID["PaintGlow"]}
    # its lights (the user: "give the material synth the light block menu too, so the lights inside of it can be
    # changed via the menu"): the fixed guns' lit glow (shared ids), unlit while it's off, lit in the light's colour while it
    # works (graft_light below) on its own models' glow (the chamber's rings, the window's); its turning gimbals and orb keep
    # the paint's (the game's swap reaches the block's own models only)
    lights = lit_glow(vanilla, assets.parent / paint.SHARED,
                      tuple(stable_id("laser-light:" + k) for k in ("off:Image", "off:Texture", "off:Material", "lit:Material")))
    for src in [*MATERIAL_SOURCES, *(SMELTER + "/" + m for m in SMELTER_MODELS), NARROW_MODEL]:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (suffix, kind) in MODELS.items():
        used = lay["materials"][kind]
        if any(not m for m in used.values()):
            raise Fail(f"the forged {kind} model has an empty level (the game's renderer asserts on one): forge it again")
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            ref = ids.get(n) or ids.get(base)
            if not ref:
                raise Fail(f"no game material for slot {n}")
            if n == GLOW and kind in paint.BLOCK_KINDS:   # (its own models' glow: the light menu's)
                ref = lights["off"]
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared, moving=kind in OWN or kind in ("fractured", "deformed"))})
        part = STEM + suffix
        collision = files.get(part + "_collision.gltf") or (shared["collider"] if kind in OWN else None)
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": assigns, "MaterialStateOverrides": [],
                "GeometryAssets": [{"AssetReference": "{G}" + files[part + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"], "UsedMaterials": used[str(lod)],
                                    "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 and kind not in OWN else zero,
                                                        "Rotation": zero, "Scale": 1}} for lod in range(len(used))],
                "SnapToGrid": False, "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + collision if collision else None, "GroupsByFracture": [],
                                         "GeneratePreciseCollider": kind not in OWN},
            },
        }
        f = assets / (part + ".model")
        if not f.exists() or read_json(f) != model:
            put(f, to_json(model))
        model_ids[key] = S(key)
        meta(f, model_ids[key], material_unlock(lay, kind))
        written.update((f.name, f.name + ".meta"))

    # ---- the definitions: the Smelter's, ids swapped
    mapping = {theirs[k]: ID[k] for k in theirs}
    parsed = {dst: (json.loads(swap(text, mapping)), key) for dst, (text, key) in docs.items()}
    parsed.update({dst: (json.loads(swap(read_text(vanilla / folder / src), {LIGHT_IDS[k]: ID[k] for k in LIGHT_IDS})), key)
                   for folder, src, dst, key in light_copies(STEM)})

    def manip(name):
        d = parsed[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    icon = files[f"{STEM}_200.png"]
    pw = manip(f"{STEM}_PowerableBlockDefinition.partialdef")
    pw.update({"UIData": {"Name": NAME, "Icon": "{G}" + icon}, "BlockKind": ID["Kind"], "PCU": PCU})
    conv = manip(f"{STEM}_ItemConverterDefinition.partialdef")
    conv["RecipeDefinitions"] = {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": [{"$Key": ID["tab:" + k], "$Value": [lst]} for k, (_, lst) in LISTS.items()]}
    power = POWER
    conv.update({"ConsumedResource": power, "MaxQueueSize": 20})
    tab = read_json(vanilla / TAB_TEMPLATE)
    for k, (title, _) in LISTS.items():   # (its tabs: their names as written)
        t = json.loads(json.dumps(tab))
        t["$Value"].update({"Guid": ID["tab:" + k], "DisplayName": title})
        put_def(f"{STEM}_Tab{title}.def", t, ID["tab:" + k])
    for inv, types in (("InventoryIn", "Ore, Component"), ("InventoryOut", "Component")):
        m = manip(f"{STEM}_{inv}Definition.partialdef")
        m.update({"MaxMass": ROOM, "WhitelistedTypes": types, "WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": []}})

    # its model and dummies: the Smelter's, the moved ones moved with their meshes; its gimbals' dummy at the chamber's middle
    bm = manip(f"{STEM}_BlockModelDefinition.partialdef")
    bm.update({"Model": "{G}" + model_ids["BaseModel"], "FractureModel": "{G}" + model_ids["FracturedModel"],
               "DamagedModel": "{G}" + model_ids["DeformedModel"]})
    dummies = bm["Dummies"]["Changed"]
    terminals = [c for c in dummies if c["Value"]["Name"] == "TerminalFront_01"]
    if len(terminals) != 2:
        raise Fail("the Smelter's dummies aren't as they were (two screens' terminals)")
    terminals.sort(key=lambda c: -c["Value"]["Transform"]["Transform"]["Position"]["Y"])   # (the main screen above the side one)
    moves = {id(terminals[0]): "CustomDisplay01", id(terminals[1]): "CustomDisplay02"}
    for c in dummies:
        v = c["Value"]
        name = v["Name"]
        key = moves.get(id(c)) or (name if name in lay["moved"] else None)
        if name == "Subpart":
            v["Transform"]["Transform"]["Position"] = vec(*(round(x + 0.125, 4) for x in lay["chamber"]))
            v["Type"] = ID["SubpartDummy"]
            continue
        if key is None or key not in lay["moved"]:   # (where the Smelter has it)
            continue
        G, t = game_xf(lay["moved"][key]["matrix"])
        p = v["Transform"]["Transform"]["Position"]
        x, y, z = p["X"] - 0.125, p["Y"] - 0.125, p["Z"] - 0.125
        q = [sum(G[i][j] * (x, y, z)[j] for j in range(3)) + t[i] for i in range(3)]
        v["Transform"]["Transform"]["Position"] = vec(*(round(c_ + 0.125, 4) for c_ in q))
        o = v["Transform"]["Transform"]["Orientation"]
        nq = q_mul(q_of(G), (o["X"], o["Y"], o["Z"], o["W"]))
        v["Transform"]["Transform"]["Orientation"] = dict(zip("XYZW", (round(c_, 7) for c_ in nq)))
        v["Transform"]["EulerHint"] = vec(0, 0, 0)
    if not any(c["Value"]["Name"] == "Subpart" for c in dummies):
        raise Fail("the Smelter's turning part's dummy isn't there any more")
    # no module sockets (the user: their four boxes round the top port removed): their dummies dropped
    sockets = ("EnergyEfficiencyModule_", "ProductionSpeedModule_")
    kept = [(k, c) for k, c in zip(bm["Dummies"]["Keys"], dummies) if not c["Value"]["Name"].startswith(sockets)]
    if len(kept) != len(dummies) - 4:
        raise Fail("the Smelter's module sockets aren't as they were (four dummies)")
    for i, (_, c) in enumerate(kept):
        c["Index"] = i
    bm["Dummies"]["Removed"] = [k for k, c in zip(bm["Dummies"]["Keys"], dummies) if c["Value"]["Name"].startswith(sockets)]   # (a copy
    #   keeps its base's dummies it doesn't list)
    bm["Dummies"]["Keys"] = [k for k, _ in kept]
    bm["Dummies"]["Changed"] = dummies = [c for _, c in kept]
    # each dummy's fracture piece: ours, the one its mesh is in (the Smelter's piece names refuse every world)
    for c in dummies:
        v = c["Value"]
        if v.get("SupportingFracture"):
            key = moves.get(id(c)) or v["Name"]
            v["SupportingFracture"] = {"Id": SUPPORT.get(key, "Fracture_01")}
        if v.get("SupportingFracture") and v["SupportingFracture"]["Id"] not in lay["pieces"]:
            raise Fail(f"dummy {v['Name']}'s fracture piece {v['SupportingFracture']['Id']} isn't one of the model's {lay['pieces']}")
    # its build stages (the fixed guns' way: the Rocket Turret's stage materials on its painted, metal and late parts)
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
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE + (GLOW, "AtlasDecal_Stickers01", "AtlasDecal_Stickers02", "AtlasDecal_Parts02")]

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    stages = [
        (0.0, "{G}" + model_ids["FracturedModel"], [change(x, material=stage_mats["2a8225c1"]) for x in painted] +
                                                   [change(x, material=stage_mats["4050183d"]) for x in metal] + [change(x, show=False) for x in late]),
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
    br = manip(f"{STEM}_BreakableBlockDefinition.partialdef")
    br["CriticalFractures"] = {"$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}

    # its screens: the LCD Narrow's (Main) and the terminal's (Secondary), each on its mesh part in the whole model
    lcd = manip(f"{STEM}_LcdMultiPanelDefinition.partialdef")
    theirs_s = lcd["Surfaces"]["Changed"]
    surfaces = []
    for k, (material, title, src) in enumerate(SCREENS):
        found = [x for x in lay["parts"]["base"] if x.endswith("-" + material)]
        if len(found) != 1:
            raise Fail(f"its screen {title}: {len(found)} mesh parts of {material} in the forged model ({found})")
        v = dict((read_json(vanilla / src)["$Value"]["Manipulator"]["Surfaces"]["Changed"][0] if src else theirs_s[0])["Value"])
        v.update({"MeshPartName": found[0], "DefaultDisplayName": title})
        surfaces.append({"Kind": "Insert", "Index": k, "Value": v})
    lcd["Surfaces"]["Changed"] = surfaces
    lcd["Surfaces"]["Keys"] = lcd["Surfaces"]["Keys"][:len(SCREENS)]

    # its lit screens and hatch while it works (the Smelter's swap, on our parts of the materials it swaps)
    sw = manip(f"{STEM}_BlockMaterialSwapperDefinition.def")
    swaps = {}
    for e in sw["WorkingReplacementsMeshParts"]:
        swaps.setdefault(e["$Key"].split("-", 1)[-1], e["$Value"])
    ours = sorted({p for k in ("base", "fractured", "deformed") for p in lay["parts"][k] if p.split("-", 1)[1] in swaps})
    sw["WorkingReplacementModels"] = ["{G}" + model_ids[k] for k in ("BaseModel", "DeformedModel", "FracturedModel")]
    sw["WorkingReplacementsMeshParts"] = [{"$Key": p, "$Value": swaps[p.split("-", 1)[1]]} for p in ours]

    # its oculus: the Smelter's turning part, ours (its own part, spinning about its axle toward the window while it works),
    # drawn in the block's paint; the broken and damaged models' still copy hidden while it's there
    cs = manip(f"{STEM}_ConditionalSubPartsDefinition.def")
    cs["SubParts"] = {ID["SubpartDummy"]: ID["SubPrefab"]}
    hide = sorted({x for k in ("fractured", "deformed") for x in lay["parts"][k] if x.endswith("_Subpart")})
    cs["MeshPartsToHideWhenActive"] = [{"Key": S("hide:" + x), "Value": x} for x in hide]
    parsed[f"{STEM}_GimbalOuter_ModelComponentDefinition.def"] = (paint.block_model(vanilla, ID["SubModelComp"], "{G}" + model_ids["OculusModel"]), "SubModelComp")
    paint.follow(parsed[f"{STEM}_GimbalOuter_Composite.def"][0], ID["SubModelComp"])
    manip(f"{STEM}_GimbalOuter_SpinDefinition.def").update({"RotationAxis": dict(zip("XYZ", lay["oculus_axis"])), "AngularSpeed": SPIN,
                                                             "AngularSpeedup": SPIN, "AngularSlowdown": SPIN})
    prefab = manip(f"{STEM}_GimbalPrefab.def")
    root_h = [ob["Value"] for ob in prefab["_entity"]["ObjectBuilders"] if isinstance(ob.get("Value"), dict)
              and ob["Value"].get("$Type", "").endswith("HierarchyComponentObjectBuilder")]
    if len(root_h) != 1 or root_h[0].get("Children"):
        raise Fail("the Smelter's turning part isn't as it was (its root's hierarchy, empty)")
    prefab["_entity"]["DebugName"] = "Oculus"

    # its light menu: colour and brightness (its plasma green to start with), its own models' glow lit in them while it works;
    # no point light, no toggle with the grid's lights
    lit_parts = sorted({x for k in paint.BLOCK_KINDS for x in lay["parts"][k] if x.endswith("-" + GLOW)})
    if not lit_parts:
        raise Fail(f"its forged body has no glow ({GLOW}) for its light to light")
    glow_x = light_range(vanilla)[2]
    graft_light(vanilla, parsed, STEM, ID, model_ids, lit_parts, GREEN, glow=glow_x, brightness=GLOW_STRENGTH / glow_x,
                slot=GLOW, lit_material=lights["lit"], toggle=False)

    for dst, (doc, key) in parsed.items():
        put_def(dst, doc, ID[key])

    # ---- its cost: the Smelter's, PARTS on top
    rec = manip(f"{STEM}_RecipeDefinition.partialdef")
    for kind in ("CriticalItems", "OptionalItems"):
        total = {}
        for f in COST_OF:
            v = read_json(vanilla / "Blocks" / f)["$Value"]
            for it in (v.get("Manipulator") or v).get(kind) or []:
                total[it["Value"]["Item"]] = total.get(it["Value"]["Item"], 0) + it["Value"]["Amount"]
        if not total and kind == "CriticalItems":
            raise Fail("the game's production blocks' recipes have no parts listed any more")
        amounts = {item: max(1, int(n * COST + 0.5)) for item, n in total.items() if item not in DROP}
        if kind == "CriticalItems":
            for item, n in EXTRA.items():
                amounts[item] = amounts.get(item, 0) + n
        rec[kind] = [{"Key": S(f"recipe:{kind}:{i}"), "Value": {"Item": item, "Amount": n}}
                     for i, (item, n) in enumerate(sorted(amounts.items()))] or None
    rec["CriticalItems"] = with_parts(rec["CriticalItems"], PARTS, lambda p: S("recipe:part:" + p))
    put_def(f"{STEM}_RecipeDefinition.partialdef", parsed[f"{STEM}_RecipeDefinition.partialdef"][0], ID["Recipe"])

    # ---- build menu: Production, beside the Smelter (its group's subcategory), its own group and kind
    group = by_guid(vanilla / "UI", read_json(vanilla / "UI/Screens/GScreen/Production/Components/Smelter/SmelterBlockKindDefinition.def")["$Value"]["BlockGroups"][0]["Value"])
    put_def(f"{STEM}BlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": 9, "Subcategories": [{"Key": S("group:subcategory"), "Value": group["$Value"]["Subcategories"][0]["Value"]}],
                   "BlockKinds": []}}, ID["Group"])
    put_def(f"{STEM}BlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": NAME, "Description": DESCRIPTION, "OrderingPriority": 0,
                   "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    for f in sorted(assets.iterdir()):   # (what this no longer writes)
        if f.is_file() and f.name not in written:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    print(f"{NAME} written: {assets} (block {ID['Powerable']}): tabs {', '.join(t for t, _ in LISTS.values())}; {power} power while it works, PCU {PCU}; "
          f"in/out {ROOM} kg; hides {len(hide)} still parts while its gimbals are there; {len(ours)} part(s) lit while it works")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    if not (vanilla / SMELTER / "Smelter250.partialdef").exists():
        raise Fail(f"the game's Smelter isn't under {vanilla / SMELTER}")
    make(vanilla)


if __name__ == "__main__":
    run_main(main)
