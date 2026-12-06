#!/usr/bin/env python3
"""Writes the Mk5 L.A.S.E.R Drill's Mod SDK content (sdkmod/LASER/Assets/LaserDrill) next to its forged models. No scripts.

The Mk5 L.A.S.E.R Drill (the user: "a hand-held laser drill that can drill at range; which would work as an upgrade
from the Mk4 drill to be a Mk5 L.A.S.E.R Drill ... base it off the Mk4 drill upgrade cost at the gear forge; give it a rotating
barrel with a rotating oculus muzzle on the end of the barrel that looks like a smaller version of our Ion Cannon oculus") is
the game's Mk4 hand drill (CharacterTools/HandDrills/DrillMk4): its definitions copied, ids swapped, held and animated as it
is but for its own clips (its tool's own name, tools/handhold: held still and pointed where the view looks while
it works, no swing), with
- its reach RANGE m (the Mk4's 1.8): how far its probe looks along the view in first person and along its beam in third (from
  a little behind the drill's tip in its own level aim: tools/handhold/holds.json; the client's probe reads its own drill
  definition: a copy of the hand drills' shared one), how far from the shoulder the server lets it drill; and a tier faster
  (DRILLING);
- its models (tools/drill/forge_laser_drill.py): the Mk4's body without its tier mark, and where its drill head turned a
  barrel turning one way and the Ion Cannon's oculus, small, turning the other (each a child of the drill with the game's
  turning while the tool works);
- its laser (tools/laserfx.py drill_effects): a plasma beam, the drill's activation effect at its Effects dummy, at the oculus,
  straight out along the barrel (its clips point the barrel at the middle of the view); the drill's own dust and sparks at its tip gone; where it cuts, every voxel material's
  mined effect is the cut atomized and drawn into the beam, as big as the game's two cuts, and no rock chunks are
  thrown out (its marks stay); its sound the Ion Cannon's hum, its contact sound the mod's beam hit, each cut a low atomize;
- its recipe the Mk4's upgrade ("we can work out the material cost later"): the Mk4 drill and five titanium sheets,
  in the Gearforge's Tools tab after the Mk4; the drill group's hotbar button picks it first.

Usage:  blender --background --factory-startup --python tools/drill/forge_laser_drill.py -- sdkmod/LASER/Assets/LaserDrill
        blender --background --factory-startup --python tools/handhold/make_hold_clips.py
        python tools/drill/make_laser_drill.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]   (after make_ion_cannon.py and
        make_plasma_cannon.py; then tools/handhold/make_holds.py)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from turretbase import FLOATING_CONFIG, GEARFORGE_OUT, MORE_MATERIALS, added, override, type_of  # noqa: E402
from ftblock import MATERIAL_SOURCES  # noqa: E402
import laserfx  # noqa: E402
from handhold import tool_states  # noqa: E402

S = lambda name: stable_id("laser-drill:" + name)   # noqa: E731
NAME = "Mk5 Laser Drill (Future Tech)"
RANGE = 15.0                     # m: how far it drills (the Mk4's 1.8 in first person, 1.25 in third)
SHOULDER = RANGE + 1.5           # m: how far from the shoulder the server takes a drilled point (the Mk4's 3.5)
DRILLING = (0.5, 0.3)            # its drilling times, times the base's: primary, secondary (Mk2 0.8/0.6, Mk3 0.7/0.5, Mk4 0.6/0.4)
COLOUR, CORE = (0.156, 0.352, 1.0), (0.75, 0.86, 1.0)   # the Ion Cannon's blue and its beam's white-hot core (make_ion_cannon.py)
HUM, HIT = "event:/LASER/IonBeam", "event:/LASER/BeamHit"   # its sound while it runs (the Ion Cannon's), on contact
ATOMIZE = "event:/LASER/Atomize"  # each cut's (tools/audio/make_atomize.py)
GLOW = "EmissiveWhite"           # its glowing parts' slot: the Ion Cannon's glow material
GLOW_ID = stable_id("ion-cannon:material:" + GLOW)
TITANIUM_SHEET = "25708e8a-c097-434c-96c2-56641fb0c3d1"   # (what the Mk4's upgrade takes besides the Mk3)
UPGRADE_SHEETS = 5
ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / "LaserDrill"
LAYOUT = ROOT / "tools" / "drill" / "layout.json"
HOLDS = ROOT / "tools" / "handhold" / "holds.json"   # (its own clips: its third-person probe's place)
DRILLS = "CharacterTools/HandDrills"
TILES = "UI/Screens/GScreen/CharacterTools/Drills"
GEARFORGE = "Blocks/Gearforge/250"
TOOLS_LIST = ("ToolItemRecipes.def", "dcbbb116")
GEARFORGE_IN = "4ec2945d-041f-4460-8d93-26e3f3addb50"
TOOLS_CONFIG = "e4de8d3f-b37e-4427-8fff-0e13a28ff3b7"
INVENTORY_CONFIG = "d0ed6c94-7146-4d25-94ff-d12b5745c1de"   # (its EssentialItems: what "deposit all" leaves on the engineer)
DRILL_GROUP = "47d08ec0-bf78-4ca4-8ed8-83a49839f612"        # the drills' hotbar button (it takes the first drill one has)
def unlocked(flags):
    """A model's processor settings unlocking the SDK's limits the forge found it over (layout.json's unlocks), as the game's
    own metas carry them (None: none)."""
    if not flags:
        return None
    materials = "Material" in flags or "HigherLODMaterial" in flags
    return {"VRage:Keen.VRage.ContentPipeline.Models.ModelAssetSettings": {
        "UnlockLOD0TriangleLimits": "LOD0" in flags, "UnlockAllLODTriangleLimits": False,
        "UnlockHigherLODMaterialLimits": "HigherLODMaterial" in flags, "UnlockMaterialLimits": "Material" in flags,
        "UnlockMeshPartLimits": materials, "UnlockColliderLimits": False, "UnlockFracturesLimits": False,
        "UnlockLODCountLimits": "LODCount" in flags}}
# the Mk4's own ids (the copies start from these)
V = dict(Binding="fc489dae-9619-41cd-b86b-8f8138c45c04", ServerPrefab="7569b116-034d-4e1c-8445-fd3e6252ebb4",
         ServerComp="f0ec0b9d-8734-486b-8cb7-7eddf8831b84", ClientPrefab="cf5bbe21-60ee-4715-9923-b9414d6a0446",
         ClientComp="27cc33ce-a035-43f9-b0f2-81e2fb1be20f", ToolComp="b0f248d7-67be-4f6a-bc12-1c443ed07510",
         HandModel="55d70a25-31c1-47df-a904-7a5d3a9a078e", DrillDef="19fa9c4c-d774-4d15-8234-8b04ef9e3f55",
         Effects="d29776a0-7af1-4935-ae81-60c8c32d2a85", Head="14be81cc-df14-40ac-b356-73604bbe71e4",
         Tile="37f078b9-3fed-44db-aeb1-f788db57e597", Item="030fc393-80cb-4afb-bbe6-cbe32d59f5cd",
         Recipe="5751d7d1-4762-49dc-a097-3cdb1548ce4c")
MK4_MODEL = "32cb68a3-63e2-4833-b2b6-0cefb872df17"
COPIES = [("DrillMk4/DrillMk4.partialdef", "LaserDrill.partialdef"), ("DrillMk4/DrillMk4_Server.partialdef", "LaserDrill_Server.partialdef"),
          ("DrillMk4/DrillMk4_ServerComposition.partialdef", "LaserDrill_ServerComposition.partialdef"),
          ("DrillMk4/DrillMk4_ClientComposition.partialdef", "LaserDrill_ClientComposition.partialdef")]
HEAD_FILES = {"composite": "DrillMk1/DrillHead_EntityCompositeDefinition.def", "model": "Shared/SubpartModelComponents/HandDrill_DrillHead_Client_ModelComponentDefinition.def",
              "spin": "Shared/HandDrill_HeadRotation.def"}
HEAD_KEY = "92afe158-9f26-407d-960e-c8ad4f57e569"   # the drill head's place among the drill's children
MINED_EFFECTS = "Templates/BaseDefinitions/OnVoxelMinedEffectAssociations.def"   # (the hand drills' effect per voxel material)
PROBE_KEY = "49fc1b8d-3b3c-4467-a50f-7cb605f36f43"   # the client composition's DrillToolControllableComponent (its probe)
CLIENT_DRILL = "8d2a1381-156e-4a70-8e9d-ed770541897a"   # its drill definition in every hand drill (Shared: reach 1.8 / 1.25)
PENETRATION = (0.35, 0.5)   # m: how far below the surface each click's cut is centred (DrillToolDefinition's own; no drill sets it)
DESCRIPTION = f"A laser drill: it cuts at up to {RANGE:g} m" # (one line in the Gearforge:, the user)


def own(doc):
    v = doc["$Value"]
    return v["Manipulator"]["Guid"] if "Manipulator" in v else v["Guid"]


def bundled(target, kind, manipulator, bundles):
    doc = override(target, kind, manipulator)
    doc["$Bundles"] = bundles
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    drills = vanilla / DRILLS
    if not (drills / "DrillMk4" / "DrillMk4.partialdef").exists():
        raise Fail(f"Mod SDK game data not found under {sdk}")
    if not LAYOUT.exists() or not (ASSETS / "LaserDrill_Body.fbx").exists():
        raise Fail("forge the drill first: blender --background --factory-startup --python tools/drill/forge_laser_drill.py -- " + str(ASSETS))
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "IonCannon" / "IonCannonGlow.def").exists():
        raise Fail("make the Ion Cannon first (its glow is this one's): python tools/ion/make_ion_cannon.py")
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon" / "LaserPlasma.comptex").exists():
        raise Fail("make the Plasma Cannon first (its plasma is this one's): python tools/plasma/make_plasma_cannon.py")
    lay = read_json(LAYOUT)
    if not HOLDS.exists():
        raise Fail("make its clips first: blender --background --factory-startup --python tools/handhold/make_hold_clips.py")
    aim = read_json(HOLDS)["drill"]["probe"]
    for k, guid in (("Binding", "DrillMk4/DrillMk4.partialdef"),):
        if read_json(drills / guid)["$Value"]["Manipulator"]["Guid"] != V[k]:
            raise Fail("the game's Mk4 drill isn't where it was (CharacterTools/HandDrills/DrillMk4)")
    ID = {k: S(k) for k in V} | {"Folder": S("Folder"), "Icon": S("Icon"), "Oculus": S("Oculus"), "ClientDrillDef": S("ClientDrillDef")}
    written = set()

    def put_def(name, doc, guid):
        put(ASSETS / name, to_json(doc))
        meta(ASSETS / name, guid)
        written.update((ASSETS / name, ASSETS / (name + ".meta")))

    def keep(path, guid, settings=None):
        meta(path, guid, settings)
        written.update((path, Path(str(path) + ".meta")))

    keep(ASSETS, ID["Folder"])
    keep(ASSETS / "LaserDrill_800.png", ID["Icon"])
    mapping = {V[k]: ID[k] for k in V}

    # ---- the models: the forged levels' metas, the .model files (the game's materials on their slots)
    materials = {GLOW: GLOW_ID}
    for src in MATERIAL_SOURCES + [DRILLS + "/Shared/Models/BodyMK4/HandDrillMK4.model"]:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            materials.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():
        materials.setdefault(n, ref)
    zero = {"X": 0, "Y": 0, "Z": 0}
    model_ids = {}
    for key in ("body", "barrel", "oculus", "item"):
        stem = "LaserDrill_" + key.title()
        used = lay["materials"][key]
        files = {}
        for f in sorted(ASSETS.iterdir()):
            if f.suffix.lower() in (".fbx", ".gltf") and (f.stem == stem or f.stem.startswith(stem + "_")):
                files[f.name] = S("file:" + f.name)
                keep(f, files[f.name])
        levels = []
        for lod in range(len(used)):
            fbx = stem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"
            if fbx not in files:
                raise Fail(f"{fbx} missing: forge the drill again")
            levels.append({"AssetReference": "{G}" + files[fbx], "UsedMaterials": used[str(lod)],
                           "Transformations": {"Translation": zero, "Rotation": zero, "Scale": 1}})
        assigns = []
        for n in sorted({m for lod in used.values() for m in lod}):
            if n not in materials:
                raise Fail(f"no game material for the forge's slot {n}")
            assigns.append({"MaterialName": n, "MaterialReference": materials[n]})
        model = {"$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
                 "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
                 "$Value": {"MaterialAssignments": assigns, "MaterialStateOverrides": [], "GeometryAssets": levels,
                            "SnapToGrid": False, "SuggestedModelSize": None,
                            "CollisionShapesAsset": {"AssetReference": "{G}" + files[stem + "_collision.gltf"], "GroupsByFracture": [],
                                                     "GeneratePreciseCollider": True}}}
        f = ASSETS / (stem + ".model")
        if not f.exists() or read_json(f) != model:
            put(f, to_json(model))
        model_ids[key] = S("model:" + key)
        keep(f, model_ids[key], unlocked(lay["unlocks"][key]))

    # ---- the drill: the Mk4's binding, prefabs and compositions, ids swapped
    for src, dst in COPIES:
        doc = json.loads(swap(read_text(drills / src), mapping))
        put_def(dst, doc, own(doc))
    for f, wanted in (("LaserDrill_ServerComposition.partialdef", ("ToolComp", "HandModel", "DrillDef")),
                      ("LaserDrill_ClientComposition.partialdef", ("ToolComp", "HandModel", "Effects"))):
        text = read_text(ASSETS / f)
        if any(ID[k] not in text for k in wanted):
            raise Fail(f"the Mk4's compositions no longer name what they did ({f})")
    # the client's probe reads its own drill definition (the hand drills' shared one, which the Mk4 keeps): ours, with our reach
    comp = read_json(ASSETS / "LaserDrill_ClientComposition.partialdef")
    parts = comp["$Value"]["Manipulator"]["Components"]
    if PROBE_KEY not in parts["Keys"] or any(parts["Keys"][c["Index"]] == PROBE_KEY for c in parts["Changed"]):
        raise Fail("the Mk4's client composition no longer keeps the hand drills' probe as it was")
    parts["Changed"] = sorted(parts["Changed"] + [{"Kind": "Update", "Index": parts["Keys"].index(PROBE_KEY),
                                                   "Value": {"Definition": ID["ClientDrillDef"]}}], key=lambda c: c["Index"])
    put_def("LaserDrill_ClientComposition.partialdef", comp, own(comp))
    # its children: where the drill head turned, the barrel; on it, the oculus (the drill head's object builders, moved)
    first = read_json(drills / "DrillMk1" / "DrillMk1_Client.partialdef")
    head_child = None
    for c in first["$Value"]["Manipulator"]["_entity"]["ObjectBuilders"]["Changed"]:
        v = c.get("Value") or {}
        if "Children" in v:
            head_child = v["Children"]["Changed"][0]["Value"]
    client = json.loads(swap(read_text(drills / "DrillMk4" / "DrillMk4_Client.partialdef"), mapping))
    hierarchy = next(c["Value"] for c in client["$Value"]["Manipulator"]["_entity"]["ObjectBuilders"]["Changed"]
                     if isinstance(c.get("Value"), dict) and "Children" in c["Value"])
    kids = hierarchy["Children"]
    if head_child is None or kids.get("Keys") != [HEAD_KEY] or len(kids["Changed"]) != 1:
        raise Fail("the Mk4's drill head isn't as it was (its client prefab's children)")
    position = next(ob["Value"]["TransformWithEulerHint"]["Transform"]["Position"] for ob in head_child["ObjectBuilders"]
                    if isinstance(ob.get("Value"), dict) and "TransformWithEulerHint" in ob["Value"])
    if [round(position[k], 4) for k in "XYZ"] != [round(v, 4) for v in lay["head"]]:
        raise Fail("the drill head isn't where the forge put the barrel (tools/drill/forge_laser_drill.py HEAD)")
    oculus_child = json.loads(json.dumps(head_child))
    oculus_child.update({"$ObjectId": 1, "Definition": S("oculus:Composite"), "DebugName": "Oculus"})
    for ob in oculus_child["ObjectBuilders"]:
        if isinstance(ob.get("Value"), dict) and "TransformWithEulerHint" in ob["Value"]:
            ob["Value"]["TransformWithEulerHint"]["Transform"]["Position"] = dict(zip("XYZ", lay["oculus"]))
    kids.update({"Keys": [HEAD_KEY, S("child:oculus")],
                 "Changed": [{"Kind": "Update", "Index": 0, "Value": {"$ObjectId": 0, "Definition": S("barrel:Composite")}},
                             {"Kind": "Insert", "Index": 1, "Value": oculus_child}]})
    put_def("LaserDrill_Client.partialdef", client, ID["ClientPrefab"])
    # the barrel and the oculus: the drill head's entity, our models, turning (the barrel one way, the oculus the other)
    for part, spin in (("barrel", lay["spin"]), ("oculus", lay["oculus_spin"])):
        mc = read_json(drills / HEAD_FILES["model"])
        mc["$Value"].update({"Guid": S(part + ":ModelComponent"), "Model": "{G}" + model_ids[part]})
        put_def(f"LaserDrill_{part.title()}_ModelComponentDefinition.def", mc, S(part + ":ModelComponent"))
        rot = read_json(drills / HEAD_FILES["spin"])
        rv = rot["$Value"]
        if rv["RotationAxis"] != {"X": 1, "Y": 0, "Z": 0}:
            raise Fail("the drill head doesn't turn about its length any more (HandDrill_HeadRotation)")
        rv.update({"Guid": S(part + ":Spin"), "RotationAxis": {"X": 1 if spin[0] > 0 else -1, "Y": 0, "Z": 0},
                   "AngularSpeed": abs(spin[0]), "AngularSpeedup": spin[1], "AngularSlowdown": spin[2]})
        put_def(f"LaserDrill_{part.title()}_Spin.def", rot, S(part + ":Spin"))
        comp = read_json(drills / HEAD_FILES["composite"])
        cv = comp["$Value"]
        kinds = {c["Value"]["Type"].rsplit(".", 1)[-1]: c for c in cv["Components"]}
        if not {"ModelComponent", "InfiniteRotationAnimationComponent"} <= set(kinds):
            raise Fail("the drill head's entity isn't as it was (DrillHead_EntityCompositeDefinition)")
        cv["Guid"] = S(part + ":Composite")
        kinds["ModelComponent"]["Value"]["Definition"] = S(part + ":ModelComponent")
        kinds["InfiniteRotationAnimationComponent"]["Value"]["Definition"] = S(part + ":Spin")
        put_def(f"LaserDrill_{part.title()}_Composite.def", comp, S(part + ":Composite"))

    # its tool (its own name: its own animations, tools/handhold), its model in the hand (the laser's dummy at the oculus,
    # along the barrel), its drilling (reach, speed, the third-person probe along the beam)
    tool = json.loads(swap(read_text(drills / "DrillMk4" / "DrillMk4_ToolComponentDefinition.partialdef"), mapping))
    tool["$Value"]["Manipulator"].update({"DisplayName": NAME, "Name": tool_states.TOOLS["drill"]["name"]})
    put_def("LaserDrill_ToolComponentDefinition.partialdef", tool, ID["ToolComp"])
    hand = json.loads(swap(read_text(drills / "DrillMk4" / "DrillMk4_HandToolModelComponentDefinition.partialdef"), mapping))
    hm = hand["$Value"]["Manipulator"]
    if hm.get("Model") != "{G}" + MK4_MODEL:
        raise Fail("the Mk4's model in the hand isn't as it was")
    base_hand = read_json(drills / "Shared" / "HandDrill_HandToolModelComponentDefinition.partialdef")["$Value"]["Manipulator"]
    names = [c["Value"]["Name"] for c in base_hand["Dummies"]["Changed"]]
    if names != ["Primary", "Secondary", "Effects"]:
        raise Fail("the hand drill's dummies aren't as they were (Primary, Secondary, Effects)")
    eff = lay["effects"]
    hm["Model"] = "{G}" + model_ids["body"]
    hm["Dummies"] = {"$DeltaEncoded": True, "Keys": base_hand["Dummies"]["Keys"], "Changed": [{"Kind": "Update", "Index": 2, "Value": {
        "Transform": {"Transform": {"Position": dict(zip("XYZ", eff["position"])), "Orientation": dict(zip("XYZW", eff["orientation"]))},
                      "EulerHint": {"X": 0, "Y": 0, "Z": 0}},
        "Scale": {"X": 1, "Y": 1, "Z": 1}}}], "Removed": []}   # (in this order: the SDK reads them so)
    put_def("LaserDrill_HandToolModelComponentDefinition.partialdef", hand, ID["HandModel"])
    drill = json.loads(swap(read_text(drills / "DrillMk4" / "DrillMk4_CharacterDrillToolDefinition.partialdef"), mapping))
    dm = drill["$Value"]["Manipulator"]
    if "PrimaryDrillingTimeModifier" not in dm:
        raise Fail("the Mk4's drilling isn't as it was")
    start = aim["start"]   # (third person: the probe runs along the beam, from a little behind the drill's tip)
    dm.update({"PrimaryDrillingTimeModifier": DRILLING[0], "SecondaryDrillingTimeModifier": DRILLING[1], "MaxCastDistance": RANGE,
               "ThirdPersonMaxCastDistance": RANGE + aim["back"], "MaxShoulderDistance": SHOULDER,
               "ThirdPersonProbeYaw": aim["turn"][0], "ThirdPersonProbePitch": aim["turn"][1],
               "ThirdPersonProbeOffsetRight": start[0], "ThirdPersonProbeOffsetUp": start[1], "ThirdPersonProbeOffsetForward": start[2]})
    put_def("LaserDrill_CharacterDrillToolDefinition.partialdef", drill, ID["DrillDef"])
    probe = read_json(drills / "Shared" / "HandDrill_DrillToolDefinition.partialdef")
    pm = probe["$Value"]["Manipulator"]
    if pm.get("Guid") != CLIENT_DRILL or probe["$Value"].get("DefinitionType") != drill["$Value"].get("DefinitionType"):
        raise Fail("the hand drills' client drill definition isn't as it was (Shared/HandDrill_DrillToolDefinition)")
    probe["$Value"].update({"BaseDefinition": CLIENT_DRILL, "PartialDefinitionKind": "Copy"})
    probe["$Value"]["Manipulator"] = {"Guid": ID["ClientDrillDef"]} | {k: v for k, v in dm.items() if k != "Guid"}
    put_def("LaserDrill_ClientDrillToolDefinition.partialdef", probe, ID["ClientDrillDef"])

    # ---- its laser and sounds: the Mk4's effects, the beam while it runs, no dust or sparks at the oculus; each cut atomized
    shared = read_json(drills / "Shared" / "HandDrill_DrillToolDefinition.partialdef")["$Value"]["Manipulator"]
    shapes = {d["$Value"]["Guid"]: d["$Value"] for d in map(read_json, sorted((drills / "Shared").glob("*VoxelShape.def")))}
    cuts = [(shapes.get(shared[k], {}).get("Radius"), depth) for k, depth in zip(("PrimaryBrushShape", "SecondaryBrushShape"), PENETRATION)]
    if any(r is None for r, _ in cuts) or any(k in d for d in (shared, dm) for k in ("PrimaryBrushPenetration", "SecondaryBrushPenetration")):
        raise Fail("the hand drill's cuts aren't as they were (Shared/HandDrill_DrillToolDefinition: spheres, the code's depths)")
    fx = laserfx.write_effects(vanilla, ASSETS, put_def, lambda k: S("fx:" + k), laserfx.drill_effects(COLOUR, CORE, RANGE, cuts),
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))   # (the Plasma Cannon's)
    base_fx = read_json(drills / "Shared" / "HandDrill_Client_DrillToolEffectDefinition.def")["$Value"]
    mined = read_json(vanilla / MINED_EFFECTS)
    mv = mined["$Value"]
    if mv["Guid"] != base_fx["OnVoxelMinedParticleEffect"]:
        raise Fail("the hand drills' mined-voxel effects aren't where they were (" + MINED_EFFECTS + ")")
    mv.update({"Guid": S("mined:Associations"), "Associations": [
        {"Key": S("mined:" + a["Value"]["Material"]), "Value": {"Material": a["Value"]["Material"], "ParticleEffect": fx["LaserDrillAtomize"]}}
        for a in mv["Associations"]]})
    put_def("LaserDrill_MinedEffects.def", mined, mv["Guid"])
    effects = json.loads(swap(read_text(drills / "Shared" / "HandDrillMK4_Client_DrillToolEffectDefinition.partialdef"), mapping))
    em = effects["$Value"]["Manipulator"]
    dummy = base_fx["OnActivationParticleEffect"]["Dummy"]
    contact = {"ParticleEffect": fx["LaserDrillContact"], "Dummy": dummy, "Scale": 1}   # (looping: the game wants these so)

    def every(dictionary, value):
        return {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": [{"$Key": k, "$Value": value} for k in sorted(dictionary)]}
    em.update({
        "OnActivationParticleEffect": {"ParticleEffect": fx["LaserDrillBeam"], "Dummy": dummy, "Scale": 1},
        "OnUseOnVoxelsParticleEffect": {"MaterialEffects": None, "Dummy": dummy},
        "OnVoxelMinedParticleEffect": mv["Guid"], "OnVoxelMinedEffectScale": 1, "AmountMultiplier": 0, "OnMineVoxelAudio": ATOMIZE,
        "OnUseOnEntitiesParticleEffect": contact, "OnUseOnFloraParticleEffect": contact, "OnUseOnCharacterParticleEffect": contact,
        "PerMaterialFloraParticleEffect": every(base_fx["PerMaterialFloraParticleEffect"], contact),
        "OnDrillAudio": HUM, "PerMaterialDrillAudio": every(base_fx["PerMaterialDrillAudio"], {"Path": HUM}),
        "OnContactImpactAudio": HIT, "PerMaterialContactImpactAudio": every(base_fx["PerMaterialContactImpactAudio"], {"Path": HIT}),
        "DecalPlacementDistance": RANGE + 1, "FirstPersonDecalPlacementDistance": RANGE + 1})
    put_def("LaserDrill_DrillToolEffectDefinition.partialdef", effects, ID["Effects"])

    # ---- its hotbar button, the drill as an item, its recipe (the Mk4's upgrade: the Mk4 and titanium sheets)
    tile = read_json(vanilla / TILES / "DrillMk4ToolTileDefinition.def")
    tv = tile["$Value"]
    if tv["Guid"] != V["Tile"] or tv["ToolPrefab"] != V["ServerPrefab"]:
        raise Fail("the Mk4's hotbar button isn't as it was")
    tv.update({"Guid": ID["Tile"], "Name": NAME, "ToolPrefab": ID["ServerPrefab"], "Icon": "{G}" + ID["Icon"], "Description": DESCRIPTION})
    tv["Subcategories"] = [{"Key": S(f"tile:sub:{i}"), "Value": e["Value"]} for i, e in enumerate(tv["Subcategories"])]
    put_def("LaserDrill_ToolTileDefinition.def", tile, ID["Tile"])
    group = read_json(vanilla / TILES / "DrillsMultiToolTileDefinition.def")
    if group["$Value"]["Guid"] != DRILL_GROUP or group["$Value"]["Tools"][0]["Value"] != V["ServerPrefab"]:
        raise Fail("the drills' hotbar button isn't as it was (the Mk4 first)")
    keys = [e["Key"] for e in group["$Value"]["Tools"]]
    put_def("LaserDrill_DrillGroup_Override.partialdef",
            bundled(DRILL_GROUP, type_of(group), {"Tools": {"$DeltaEncoded": True, "Keys": [S("drill-group")] + keys,
                                                           "Changed": [{"Kind": "Insert", "Index": 0, "Value": ID["ServerPrefab"]}], "Removed": []}},
                    group["$Bundles"]), S("override:drill-group"))
    item = json.loads(swap(read_text(drills / "DrillMk4" / "Items" / "ItemDrillMk4.partialdef"), mapping))
    item["$Value"]["Manipulator"].update({"DisplayName": NAME, "Icon": "{G}" + ID["Icon"], "Description": DESCRIPTION})
    put_def("LaserDrill_Item.partialdef", item, ID["Item"])
    recipe = read_json(drills / "DrillMk4" / "Items" / "DrillMk4ItemRecipeDefinition.def")
    rv = recipe["$Value"]
    have = {e["Value"]["Item"]: e["Value"]["Amount"] for e in rv["Inputs"]}
    if rv["Guid"] != V["Recipe"] or have.get(TITANIUM_SHEET) != UPGRADE_SHEETS or len(have) != 2:
        raise Fail("the Mk4's upgrade isn't as it was (the Mk3 and five titanium sheets)")
    rv.update({"Guid": ID["Recipe"], "Inputs": [{"Key": S("recipe:drill"), "Value": {"Item": V["Item"], "Amount": 1}},
                                                {"Key": S("recipe:titanium"), "Value": {"Item": TITANIUM_SHEET, "Amount": UPGRADE_SHEETS}}],
               "Outputs": [{"Key": S("recipe:output"), "Value": {"Item": ID["Item"], "Amount": 1}}]})
    put_def("LaserDrill_ItemRecipeDefinition.def", recipe, ID["Recipe"])

    # ---- the game's tables and the Gearforge
    configs = vanilla / "System" / "Configurations"
    tools = read_json(configs / "ToolsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    inventory = read_json(configs / "InventoryConfiguration.def")
    if (tools["$Value"]["Guid"], floating["$Value"]["Guid"], inventory["$Value"]["Guid"]) != (TOOLS_CONFIG, FLOATING_CONFIG, INVENTORY_CONFIG):
        raise Fail("the game's tools, dropped-item or inventory tables aren't where they were (System/Configurations)")
    if tools["$Value"]["ItemPrefabs"].get(V["ServerPrefab"]) != V["Item"] or V["Item"] not in inventory["$Value"]["EssentialItems"]:
        raise Fail("the game's tables aren't as they were (the Mk4's entries)")
    put_def("LaserDrill_Tools_Override.partialdef",
            bundled(TOOLS_CONFIG, type_of(tools), {"ItemPrefabs": added([(ID["ServerPrefab"], ID["Item"])])}, tools["$Bundles"]), S("override:tools"))
    put_def("LaserDrill_Essential_Override.partialdef",
            bundled(INVENTORY_CONFIG, type_of(inventory), {"EssentialItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["Item"]]}},
                    inventory["$Bundles"]), S("override:essential"))
    # (dropped: the Mk4's look, our item model)
    looks = drills / "DrillMk4" / "Items"
    names = ("DrillMk4itemPrefab.partialdef", "DrillMk4itemPrefab_Server.partialdef", "DrillMk4itemPrefab_ServerComposition.partialdef",
             "DrillMk4itemPrefab_Client.partialdef", "DrillMk4itemPrefab_ClientComposition.partialdef", "DrillMk4IteemModel.partialdef")
    docs = {n: read_json(looks / n) for n in names}
    swapped = {own(d): S("look:" + n) for n, d in docs.items()}
    model_comp = docs["DrillMk4IteemModel.partialdef"]["$Value"]["Manipulator"]["Model"].replace("{G}", "")
    swapped[model_comp] = model_ids["item"]
    look = floating["$Value"]["ItemPrefabs"].get(V["Item"])
    if look not in swapped:
        raise Fail("the Mk4's dropped look isn't as it was (FloatingObjectPrefabsConfiguration)")
    for n in names:
        doc = json.loads(swap(read_text(looks / n), swapped))
        put_def("LaserDrill_Dropped" + n.replace("DrillMk4itemPrefab", "").replace("DrillMk4IteemModel", "_Model").replace(".partialdef", "") + ".partialdef",
                doc, own(doc))
    put_def("LaserDrill_DroppedLook_Override.partialdef",
            bundled(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["Item"], swapped[look])])}, floating["$Bundles"]),
            S("override:dropped-look"))
    lst = read_json(vanilla / GEARFORGE / TOOLS_LIST[0])
    entries = [(e["Key"], e["Value"]) for e in lst["$Value"]["Recipes"]]
    at = next((i for i, e in enumerate(entries) if e[1] == V["Recipe"]), None)
    if not lst["$Value"]["Guid"].startswith(TOOLS_LIST[1]) or at is None:
        raise Fail("the Gearforge's Tools list isn't as it was (the Mk4's recipe in it)")
    keys = [k for k, _ in entries]
    keys.insert(at + 1, S("gearforge:recipe"))
    put_def("LaserDrill_GearforgeTools_Override.partialdef",
            bundled(lst["$Value"]["Guid"], type_of(lst), {"Recipes": {"$DeltaEncoded": True, "Keys": keys,
                    "Changed": [{"Kind": "Insert", "Index": at + 1, "Value": ID["Recipe"]}], "Removed": []}}, lst["$Bundles"]),
            S("override:gearforge-tools"))
    for name, guid, items in (("Input", GEARFORGE_IN, [V["Item"]]), ("Output", GEARFORGE_OUT, [ID["Item"]])):
        part = read_json(vanilla / GEARFORGE / f"Gearforge250_Inventory{name[:-3] if name == 'Input' else 'Out'}Definition.partialdef")
        if part["$Value"]["Manipulator"]["Guid"] != guid:
            raise Fail(f"the Gearforge's {name.lower()} inventory isn't where it was")
        put_def(f"LaserDrill_Gearforge{name}_Override.partialdef",
                bundled(guid, part["$Value"]["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": items}},
                        part["$Bundles"]), S("override:gearforge-" + name.lower()))

    for f in sorted(ASSETS.iterdir()):   # (definitions this no longer writes; the forge's files stay)
        if f.is_file() and f not in written and f.name.endswith((".def", ".partialdef", ".def.meta", ".partialdef.meta")):
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    print(f"{NAME} written: {ASSETS} (item {ID['Item']}): reach {RANGE:g} m (shoulder {SHOULDER:g}), drilling x{DRILLING[0]}/{DRILLING[1]}; "
          f"recipe: the Mk4 and {UPGRADE_SHEETS} titanium sheets; beam along {lay['beam_dir']} from {eff['position']}; third-person probe "
          f"from {aim['start']} (right, up, ahead of the head point); models {lay['triangles']}")


if __name__ == "__main__":
    run_main(main)
