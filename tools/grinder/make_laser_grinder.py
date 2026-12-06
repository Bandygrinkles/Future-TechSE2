#!/usr/bin/env python3
"""Writes the Mk5 L.A.S.E.R Grinder's Mod SDK content (sdkmod/LASER/Assets/LaserGrinder) next to its forged models. No scripts.

The Mk5 L.A.S.E.R Grinder (the user: "a MK5 laser grinder, that shoots a beam that looks like is ionizing and
absorbing the thing it is grinding, similarly to the laser drill effects we did") is the game's Mk4 hand grinder
(CharacterTools/HandGrinders/GrinderMk4): its definitions copied, ids swapped, held and animated as it is but for its own
clips (the user: "held like the drill": its tool's own name, tools/handhold: pointed where the view looks), with
- its reach REACH m (v2, the user: "lets try giving it the 15m reach like the drill"): a hand grinder grinds what
  its interaction provider says (the character's own: its look ray, the game's 5 m for every hand tool). This one carries its
  own (the character's interaction parts on the grinder: a ray detector REACH m long from its effect dummy, along its beam,
  the client's provider that claims what it meets, the server's that checks the line to it from the character's head): it
  grinds what its beam meets. The server takes it within MaxInteractionDistance of the character's shoulder (the Mk4's 1.7
  m): MAX_DISTANCE; and a tier faster (GRINDING);
- its models (tools/grinder/forge_laser_grinder.py): the Mk4's body without its tier mark and blade guard, a mount ring and a
  rail; where its blade turned a barrel turning about its length; ahead of it the Plasma Cannon's oculus, small, turning about
  its upright axle (v2, the user: "a rotating barrel with a bit more fine details; also a glowing plasma turret oculus that
  spins sideways like the grinder wheel"); its glow the Ion Cannon's blue in the Plasma Cannon's painted picture (the
  oculus's petals dimmer than its pupil);
- its laser (tools/laserfx.py grinder_effects): a plasma beam straight out of the oculus along the barrel (its clips point the
  barrel at the crosshair a few metres out), a hot spot where it meets what it grinds, what it grinds drawn up it;
  the beam while the trigger is held (the activation effect) and while it grinds (the primary action: the game stops the
  first as that starts); its sounds the Ion Cannon's hum, and while it grinds the hum with a sizzle (the game's two-sound
  tool audio: contact and no contact);
- its recipe the Mk4's upgrade (as the Mk5 drill's): the Mk4 grinder and five silver rods (what the Mk4 takes besides the Mk3),
  in the Gearforge's Tools tab after the Mk4; the grinder group's hotbar button picks it first.

Usage:  blender --background --factory-startup --python tools/grinder/forge_laser_grinder.py -- sdkmod/LASER/Assets/LaserGrinder
        python tools/grinder/make_laser_grinder.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]   (after make_ion_cannon.py and
        make_plasma_cannon.py; its clips: tools/handhold/make_hold_clips.py, then make_holds.py)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from turretbase import FLOATING_CONFIG, GEARFORGE_OUT, MORE_MATERIALS, added, override, type_of  # noqa: E402
from ftblock import GLOW_STRENGTH, MATERIAL_SOURCES, glow_material  # noqa: E402
import laserfx  # noqa: E402
import ftglow  # noqa: E402
from handhold import tool_states  # noqa: E402

S = lambda name: stable_id("laser-grinder:" + name)   # noqa: E731
NAME = "Mk5 Laser Grinder (Future Tech)"
REACH = 15.0                     # m: its own look ray, from its oculus along its beam (the drill's reach; the character's own 5)
MAX_DISTANCE = 17.0              # m: how far from the character's shoulder it may grind (the Mk4's 1.7): past its ray's end
GRINDING = -3.2                  # its integrity change a second (Mk1 -1.25, Mk2 -1.56, Mk3 -1.95, Mk4 -2.5: x1.28 a tier)
BEAM = REACH                     # m: how far its beam is drawn from the oculus
COLOUR, CORE = (0.156, 0.352, 1.0), (0.75, 0.86, 1.0)   # the Ion Cannon's blue and its beam's white-hot core (make_ion_cannon.py)
HOT = (1.0, 0.55, 0.18)          # what it grinds, glowing hot as it's torn off
HUM, GRIND = "event:/LASER/IonBeam", "event:/LASER/LaserGrind"   # its sound while on (the Ion Cannon's hum), while grinding
GLOW = "EmissiveWhite"           # its glowing parts' slot: its own glow (the Ion Cannon's blue, painted as the Plasma Cannon's)
GLOW_SRGB = (110, 160, 255)      # (the Ion Cannon's glow)
SILVER_ROD = "4fce2b3e-0b52-4dc1-84bb-5d82c0796078"   # (what the Mk4's upgrade takes besides the Mk3)
UPGRADE_RODS = 5
ASSETS = ROOT / "sdkmod" / "LASER" / "Assets" / "LaserGrinder"
LAYOUT = ROOT / "tools" / "grinder" / "layout.json"
GRINDERS = "CharacterTools/HandGrinders"
TILES = "UI/Screens/GScreen/CharacterTools/Grinders"
GEARFORGE = "Blocks/Gearforge/250"
TOOLS_LIST = ("ToolItemRecipes.def", "dcbbb116")
GEARFORGE_IN = "4ec2945d-041f-4460-8d93-26e3f3addb50"
TOOLS_CONFIG = "e4de8d3f-b37e-4427-8fff-0e13a28ff3b7"
INVENTORY_CONFIG = "d0ed6c94-7146-4d25-94ff-d12b5745c1de"   # (its EssentialItems: what "deposit all" leaves on the engineer)
GRINDER_GROUP = "cc1b5e85-df34-4b44-b82c-56de8618426b"      # the grinders' hotbar button (it takes the first grinder one has)
EFFECTS_KEY = "3e9da10d-b550-40ff-b86c-1e5130ba68d8"        # the client composition's IntegrityToolEffectsComponent
EFFECTS_FILE = "CharacterTools/HandWelders/Shared/HandGrinder_Client_IntegrityToolEffectDefinition.def"   # (the hand grinders')
SPIN_FILE = "Shared/HandGrinder_HeadAnimation.def"
BLADE_FILES = ("GrinderMk1/GrinderMk1_Blade.def", "Shared/HandGrinderBladeModelComponentDefinition.def")
BLADE_KEY = "d68a59e2-3eb4-40ec-894b-7b50852ef6d0"          # the blade's place among the grinder's children
# its own reach: the character's interaction parts (Characters/System), on the grinder
TOOL_CONTROLLABLE = "bd976f34-697f-41b6-9f6f-19e4bf42b65b"  # the grinder's ToolControllableComponent (its client provider's
#                                                             "Controllable": the player's when it's held)
DETECTOR_FILE = "Characters/System/DetectorRaycastCharacter.def"           # the character's 5 m look ray
DUMMY_ORIGIN_FILE = "Characters/System/CharacterDummyToolOriginProviderDefinition.def"   # an origin at a dummy of its model
EXTERNAL_ORIGIN_FILE = "Templates/CharacterTools/BaseDefinitions/ExternalToolOriginProviderDefinition.def"   # an origin of its holder's
SERVER_PROVIDER = "d0b87426-7ae1-444f-8076-ee749b7ae6b8"    # the character's server interaction provider's definition
GAME2 = "Game2:Keen.Game2."
REACH_PARTS = {   # (key: type, tags), client then server
    "client": [("origin", GAME2 + "Simulation.WorldObjects.Characters.CharacterDummyToolOriginProviderComponent", ("RaycastOriginProvider",)),
               ("detector", GAME2 + "Simulation.GameSystems.EntityDetection.RaycastEntityDetectorComponent", ("InteractedEntityDetector",)),
               ("provider", GAME2 + "Client.WorldObjects.Tools.InteractedEntityProviderComponent", ("IInteractedEntityProvider",))],
    "server": [("server-origin", GAME2 + "Simulation.WorldObjects.Tools.ExternalToolOriginProviderComponent", ("InteractionOriginProvider",)),
               ("server-provider", GAME2 + "Simulation.WorldObjects.Tools.InteractedEntityProviderServerComponent", ("IInteractedEntityProvider",))]}


def unlocked(flags):
    """A model's processor settings unlocking the SDK's limits the forge found it over (layout.json's unlocks), as the game's
    own metas carry them (None: none)."""
    if not flags:
        return None
    materials = "Material" in flags or "HigherLODMaterial" in flags
    return {"VRage:Keen.VRage.ContentPipeline.Models.ModelAssetSettings": {
        "UnlockLOD0TriangleLimits": "LOD0" in flags, "UnlockAllLODTriangleLimits": "All" in flags,
        "UnlockHigherLODMaterialLimits": "HigherLODMaterial" in flags, "UnlockMaterialLimits": "Material" in flags,
        "UnlockMeshPartLimits": materials, "UnlockColliderLimits": False, "UnlockFracturesLimits": False,
        "UnlockLODCountLimits": "LODCount" in flags}}


# the Mk4's own ids (the copies start from these)
V = dict(Binding="6f2a166e-97bf-4743-8c23-48dbbb3dfacd", ServerPrefab="2b14c152-0fc7-4184-a862-d8aa0672de46",
         ServerComp="b8a27865-1a23-4f7b-8739-ee94c8ff3c65", ClientPrefab="bdc809f6-a6b7-4099-aab7-13725ac8c5fe",
         ClientComp="15348d51-07f8-444d-b945-c981a1bbd109", ToolComp="096d3cc4-ce03-40cb-9513-c05cb40e94af",
         HandModel="cfc03e63-9bfd-48c1-bc3a-28564cc1c2c7", Integrity="d2114c85-3710-4308-a43c-90685d22b336",
         Blade="d92fa014-6fd2-4584-836d-2c244a116e8b", Tile="f9aa7bd7-4d10-4fa6-82df-185f8be5b53e",
         Item="8a34da24-1b6a-497d-b82b-c10813d4f905", Recipe="a511bb9a-c7b6-4570-96f3-fa4650a72cf6")
MK4_MODEL = "561b8cac-9c89-44df-86f1-b2fe2d336701"
COPIES = [("GrinderMk4/GrinderMk4.partialdef", "LaserGrinder.partialdef"), ("GrinderMk4/GrinderMk4_Server.partialdef", "LaserGrinder_Server.partialdef"),
          ("GrinderMk4/GrinderMk4_ServerComposition.partialdef", "LaserGrinder_ServerComposition.partialdef"),
          ("GrinderMk4/GrinderMk4_ClientComposition.partialdef", "LaserGrinder_ClientComposition.partialdef")]
DESCRIPTION = f"A laser grinder: grinds out to {REACH:g} m" # (one line in the Gearforge:, the user)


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
    grinders = vanilla / GRINDERS
    if not (grinders / "GrinderMk4" / "GrinderMk4.partialdef").exists():
        raise Fail(f"Mod SDK game data not found under {sdk}")
    if not LAYOUT.exists() or not (ASSETS / "LaserGrinder_Body.fbx").exists():
        raise Fail("forge the grinder first: blender --background --factory-startup --python tools/grinder/forge_laser_grinder.py -- " + str(ASSETS))
    if not (ROOT / "sdkmod" / "LASER" / "Assets" / "PlasmaCannon" / "LaserPlasma.comptex").exists():
        raise Fail("make the Plasma Cannon first (its plasma is this one's): python tools/plasma/make_plasma_cannon.py")
    lay = read_json(LAYOUT)
    if read_json(grinders / "GrinderMk4" / "GrinderMk4.partialdef")["$Value"]["Manipulator"]["Guid"] != V["Binding"]:
        raise Fail("the game's Mk4 grinder isn't where it was (CharacterTools/HandGrinders/GrinderMk4)")
    ID = {k: S(k) for k in V} | {"Folder": S("Folder"), "Icon": S("Icon"), "Effects": S("Effects"), "Glow": S("material:" + GLOW)}
    written = set()

    def put_def(name, doc, guid):
        put(ASSETS / name, to_json(doc))
        meta(ASSETS / name, guid)
        written.update((ASSETS / name, ASSETS / (name + ".meta")))

    def keep(path, guid, settings=None):
        meta(path, guid, settings)
        written.update((path, Path(str(path) + ".meta")))

    keep(ASSETS, ID["Folder"])
    keep(ASSETS / "LaserGrinder_800.png", ID["Icon"])
    mapping = {V[k]: ID[k] for k in V}

    # ---- its glow: the Ion Cannon's blue, painted as the Plasma Cannon's (ftglow: the oculus's petals dimmer than its pupil, a
    # face's place in the picture says how bright; the barrel's and the ring's glowing parts in its full middle)
    glow_material(vanilla, ASSETS, "LaserGrinderGlow", (S("glow:Image"), S("glow:Texture"), ID["Glow"]), GLOW_SRGB, GLOW_STRENGTH,
                  ftglow.picture(COLOUR))
    written.update((ASSETS / "LaserGrinderGlow.def", ASSETS / "LaserGrinderGlow.def.meta"))
    # ---- the models: the forged levels' metas, the .model files (the game's materials on their slots)
    materials = {GLOW: ID["Glow"]}
    for src in MATERIAL_SOURCES + [GRINDERS + "/Shared/Models/GrinderMK4/GrinderMK4.model"]:
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            materials.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in MORE_MATERIALS.items():
        materials.setdefault(n, ref)
    zero = {"X": 0, "Y": 0, "Z": 0}
    model_ids = {}
    for key in ("body", "barrel", "oculus", "item"):
        stem = "LaserGrinder_" + key.title()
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
                raise Fail(f"{fbx} missing: forge the grinder again")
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

    # ---- the grinder: the Mk4's binding, prefabs and compositions, ids swapped
    for src, dst in COPIES:
        doc = json.loads(swap(read_text(grinders / src), mapping))
        put_def(dst, doc, own(doc))
    for f, wanted in (("LaserGrinder_ServerComposition.partialdef", ("ToolComp", "HandModel", "Integrity")),
                      ("LaserGrinder_ClientComposition.partialdef", ("ToolComp", "HandModel"))):
        text = read_text(ASSETS / f)
        if any(ID[k] not in text for k in wanted):
            raise Fail(f"the Mk4's compositions no longer name what they did ({f})")
    # its effects (the hand grinders' shared ones, which the Mk4 keeps): ours
    comp = read_json(ASSETS / "LaserGrinder_ClientComposition.partialdef")
    parts = comp["$Value"]["Manipulator"]["Components"]
    first = read_json(grinders / "GrinderMk1" / "GrinderMk1_ClientComposition.partialdef")["$Value"]["Manipulator"]["Components"]
    kinds = {first["Keys"][c["Index"]]: (c["Value"] or {}).get("Type", "") for c in first["Changed"] if c["Kind"] == "Insert"}
    if (EFFECTS_KEY not in parts["Keys"] or not kinds.get(EFFECTS_KEY, "").endswith("IntegrityToolEffectsComponent")
            or any(parts["Keys"][c["Index"]] == EFFECTS_KEY for c in parts["Changed"])):
        raise Fail("the Mk4's client composition no longer keeps the hand grinders' effects as it was")
    parts["Changed"] = sorted(parts["Changed"] + [{"Kind": "Update", "Index": parts["Keys"].index(EFFECTS_KEY),
                                                   "Value": {"Definition": ID["Effects"]}}], key=lambda c: c["Index"])
    # its own reach: on the client a ray detector REACH m long from its effect dummy (an origin at that dummy of its model: the
    # oculus's front, along its beam), the provider claiming what it meets for the player holding it; on the server the
    # provider checking the line to it from the character's head (an origin of its holder's: the character's own)
    effects_dummy = read_json(vanilla / EFFECTS_FILE)["$Value"]["OnActivationParticleEffect"]["Dummy"]
    detector = read_json(vanilla / DETECTOR_FILE)
    dummy_origin = read_json(vanilla / DUMMY_ORIGIN_FILE)
    external = read_json(vanilla / EXTERNAL_ORIGIN_FILE)
    if ("MaxLength" not in detector["$Value"] or not {"Dummy", "CrouchedDummy"} <= set(dummy_origin["$Value"])
            or "Tag" not in external["$Value"] or not (vanilla / "Characters" / "System" / "Character_InteractedEntityProviderServerDefinition.def").exists()):
        raise Fail("the character's interaction parts aren't as they were (Characters/System)")
    detector["$Value"].update({"Guid": S("reach:detector-def"), "MaxLength": REACH})
    put_def("LaserGrinder_Reach_DetectorDefinition.def", detector, S("reach:detector-def"))
    dummy_origin["$Value"].update({"Guid": S("reach:origin-def"), "Dummy": effects_dummy, "CrouchedDummy": effects_dummy})
    put_def("LaserGrinder_Reach_OriginDefinition.def", dummy_origin, S("reach:origin-def"))
    external["$Value"].update({"Guid": S("reach:server-origin-def"), "Tag": "InteractionOriginProvider"})
    put_def("LaserGrinder_Reach_ServerOriginDefinition.def", external, S("reach:server-origin-def"))
    reach_defs = {"origin": S("reach:origin-def"), "detector": S("reach:detector-def"), "provider": None,
                  "server-origin": S("reach:server-origin-def"), "server-provider": SERVER_PROVIDER}

    def graft(manipulator, side, extra_tags=()):
        """The reach's parts added to a composition (delta: new keys at its end, inserted; their tags)."""
        cs = manipulator["Components"]
        tags = manipulator.setdefault("TagSlots", {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": []})
        have = {t["$Key"] for t in tags["ModifiedKeys"]}
        for key, kind, names in REACH_PARTS[side]:
            k = S("reach:" + key)
            if k in cs["Keys"]:
                raise Fail("the reach's parts are in the composition already")
            cs["Keys"].append(k)
            cs["Changed"].append({"Kind": "Insert", "Index": len(cs["Keys"]) - 1, "Value": {"Definition": reach_defs[key], "Type": kind}})
            for name in names:
                if name in have:
                    raise Fail(f"the grinder's composition has a {name} of its own now")
                tags["ModifiedKeys"].append({"$Key": name, "$Value": k})
        for name, k in extra_tags:
            tags["ModifiedKeys"].append({"$Key": name, "$Value": k})
    def slots(prefab, side, base_keys=None):
        """The reach's parts' places in a prefab's object builders: one a component of its composition (none to keep: the
        character's own have none either). Without them the game finds a "Mismatch in Entity parts" and refuses the mod's
        whole definition set: no world with it opens."""
        ent = prefab["$Value"]["Manipulator"]["_entity"]
        obs = ent.get("ObjectBuilders")
        if obs is None:
            obs = ent["ObjectBuilders"] = {"$DeltaEncoded": True, "Keys": list(base_keys), "Changed": [], "Removed": []}
        for key, kind, names in REACH_PARTS[side]:
            k = S("reach:" + key)
            if k in obs["Keys"]:
                raise Fail("the reach's parts are in the prefab already")
            obs["Keys"].append(k)
            obs["Changed"].append({"Kind": "Insert", "Index": len(obs["Keys"]) - 1, "Value": None})

    def same_parts(prefab, composition, what):
        """A prefab's object builders and its composition's components: the same keys (their order may differ)."""
        a = set(prefab["$Value"]["Manipulator"]["_entity"]["ObjectBuilders"]["Keys"])
        b = set(composition["$Value"]["Manipulator"]["Components"]["Keys"])
        if a != b:
            raise Fail(f"the grinder's {what} prefab and composition don't have the same parts ({len(a)} and {len(b)}: "
                       f"{sorted(a ^ b)})")
    graft(comp["$Value"]["Manipulator"], "client", (("Controllable", TOOL_CONTROLLABLE),))
    if TOOL_CONTROLLABLE not in parts["Keys"]:
        raise Fail("the grinder's client composition has no tool controllable where it was")
    put_def("LaserGrinder_ClientComposition.partialdef", comp, own(comp))
    server = read_json(ASSETS / "LaserGrinder_ServerComposition.partialdef")
    graft(server["$Value"]["Manipulator"], "server")
    put_def("LaserGrinder_ServerComposition.partialdef", server, own(server))
    srv = read_json(ASSETS / "LaserGrinder_Server.partialdef")
    mk1 = read_json(grinders / "GrinderMk1" / "GrinderMk1_Server.partialdef")["$Value"]["Manipulator"]
    if srv["$Value"]["BaseDefinition"] != mk1["Guid"] or "ObjectBuilders" in srv["$Value"]["Manipulator"]["_entity"]:
        raise Fail("the Mk4's server prefab isn't a plain copy of the Mk1's any more (GrinderMk4_Server)")
    slots(srv, "server", mk1["_entity"]["ObjectBuilders"]["Keys"])
    same_parts(srv, server, "server")
    put_def("LaserGrinder_Server.partialdef", srv, own(srv))
    # its children: where the blade turned (its place and line), the barrel; ahead of it the oculus (the blade's entity, our
    # models, our turning: the barrel about its length, the oculus about its upright axle, as the blade turned)
    client = json.loads(swap(read_text(grinders / "GrinderMk4" / "GrinderMk4_Client.partialdef"), mapping))
    hierarchy = next(c["Value"] for c in client["$Value"]["Manipulator"]["_entity"]["ObjectBuilders"]["Changed"]
                     if isinstance(c.get("Value"), dict) and "Children" in c["Value"])
    kids = hierarchy["Children"]
    if kids.get("Keys") != [BLADE_KEY] or len(kids["Changed"]) != 1 or kids["Changed"][0]["Value"].get("Definition") != ID["Blade"]:
        raise Fail("the Mk4's blade isn't as it was (its client prefab's children)")
    blade_child = None
    for c in read_json(grinders / "GrinderMk1" / "GrinderMk1_Client.partialdef")["$Value"]["Manipulator"]["_entity"]["ObjectBuilders"]["Changed"]:
        v = c.get("Value") or {}
        for kid in (v.get("Children") or {}).get("Changed", []):
            blade_child = kid["Value"]
    obs = [ob for ob in (blade_child or {}).get("ObjectBuilders", []) if isinstance(ob.get("Value"), dict) and "TransformWithEulerHint" in ob["Value"]]
    if len(obs) != 1 or [round(obs[0]["Value"]["TransformWithEulerHint"]["Transform"]["Position"][k], 4) for k in "XYZ"] != [round(v, 4) for v in lay["barrel"]]:
        raise Fail("the grinder's blade isn't where the forge put the barrel (tools/grinder/forge_laser_grinder.py BLADE)")
    oculus_child = json.loads(json.dumps(blade_child))
    oculus_child.update({"$ObjectId": 1, "Definition": S("oculus:Composite"), "DebugName": "Oculus"})
    for ob in oculus_child["ObjectBuilders"]:
        if isinstance(ob.get("Value"), dict) and "TransformWithEulerHint" in ob["Value"]:
            ob["Value"]["TransformWithEulerHint"]["Transform"]["Position"] = dict(zip("XYZ", lay["oculus"]))
    kids.update({"Keys": [BLADE_KEY, S("child:oculus")],
                 "Changed": [{"Kind": "Update", "Index": 0, "Value": {"$ObjectId": 0, "Definition": S("barrel:Composite")}},
                             {"Kind": "Insert", "Index": 1, "Value": oculus_child}]})
    slots(client, "client")
    same_parts(client, comp, "client")
    put_def("LaserGrinder_Client.partialdef", client, ID["ClientPrefab"])
    for part, spin, axis in (("barrel", lay["spin"], {"X": 1, "Y": 0, "Z": 0}), ("oculus", lay["oculus_spin"], {"X": 0, "Y": 1, "Z": 0})):
        mc = read_json(grinders / BLADE_FILES[1])
        mc["$Value"].update({"Guid": S(part + ":ModelComponent"), "Model": "{G}" + model_ids[part]})
        put_def(f"LaserGrinder_{part.title()}_ModelComponentDefinition.def", mc, S(part + ":ModelComponent"))
        rot = read_json(grinders / SPIN_FILE)
        rv = rot["$Value"]
        if rv["RotationAxis"] != {"X": 0, "Y": 1, "Z": 0}:
            raise Fail("the grinder's blade doesn't turn about its up any more (HandGrinder_HeadAnimation)")
        rv.update({"Guid": S(part + ":Spin"), "RotationAxis": axis, "AngularSpeed": spin[0], "AngularSpeedup": spin[1], "AngularSlowdown": spin[2]})
        put_def(f"LaserGrinder_{part.title()}_Spin.def", rot, S(part + ":Spin"))
        comp = read_json(grinders / BLADE_FILES[0])
        cv = comp["$Value"]
        kinds = {c["Value"]["Type"].rsplit(".", 1)[-1]: c for c in cv["Components"]}
        if not {"ModelComponent", "InfiniteRotationAnimationComponent"} <= set(kinds):
            raise Fail("the grinder's blade entity isn't as it was (GrinderMk1_Blade)")
        cv["Guid"] = S(part + ":Composite")
        kinds["ModelComponent"]["Value"]["Definition"] = S(part + ":ModelComponent")
        kinds["InfiniteRotationAnimationComponent"]["Value"]["Definition"] = S(part + ":Spin")
        put_def(f"LaserGrinder_{part.title()}_Composite.def", comp, S(part + ":Composite"))

    # its tool (its own name: its own animations, tools/handhold), its model in the hand (the laser's dummy at the oculus's
    # front, along the barrel: the beam and its reach start there), its grinding (speed, how far from the shoulder)
    tool = json.loads(swap(read_text(grinders / "GrinderMk4" / "GrinderMk4_ToolComponentDefinition.partialdef"), mapping))
    tool["$Value"]["Manipulator"].update({"DisplayName": NAME, "Name": tool_states.TOOLS["grinder"]["name"]})
    put_def("LaserGrinder_ToolComponentDefinition.partialdef", tool, ID["ToolComp"])
    hand = json.loads(swap(read_text(grinders / "GrinderMk4" / "GrinderMk4_HandToolModelComponentDefinition.partialdef"), mapping))
    hm = hand["$Value"]["Manipulator"]
    if hm.get("Model") != "{G}" + MK4_MODEL:
        raise Fail("the Mk4's model in the hand isn't as it was")
    base_hand = read_json(grinders / "Shared" / "HandGrinder_HandToolModelComponentDefinition.partialdef")["$Value"]["Manipulator"]
    dummies = [c["Value"] for c in base_hand["Dummies"]["Changed"]]
    effects_base = read_json(vanilla / EFFECTS_FILE)["$Value"]
    dummy = effects_base["OnActivationParticleEffect"]["Dummy"]
    if [d["Type"] for d in dummies] != [dummy, effects_base["Blade"]] or effects_base["OnPrimaryActionParticleEffect"]["Dummy"] != dummy:
        raise Fail("the hand grinder's dummies aren't as they were (its effects', then its blade's)")
    eff = lay["effects"]
    hm["Model"] = "{G}" + model_ids["body"]
    hm["Dummies"] = {"$DeltaEncoded": True, "Keys": base_hand["Dummies"]["Keys"], "Changed": [{"Kind": "Update", "Index": 0, "Value": {
        "Transform": {"Transform": {"Position": dict(zip("XYZ", eff["position"])), "Orientation": dict(zip("XYZW", eff["orientation"]))},
                      "EulerHint": {"X": 0, "Y": 0, "Z": 0}},
        "Scale": {"X": 1, "Y": 1, "Z": 1}}}], "Removed": []}
    put_def("LaserGrinder_HandToolModelComponentDefinition.partialdef", hand, ID["HandModel"])
    grind = json.loads(swap(read_text(grinders / "GrinderMk4" / "GrinderMk4_HandGrinder_IntegrityToolDefinition.partialdef"), mapping))
    gm = grind["$Value"]["Manipulator"]
    if gm.get("IntegrityChange") != -2.5:
        raise Fail("the Mk4's grinding isn't as it was")
    gm.update({"IntegrityChange": GRINDING, "MaxInteractionDistance": MAX_DISTANCE})
    put_def("LaserGrinder_IntegrityToolDefinition.partialdef", grind, ID["Integrity"])

    # ---- its laser and sounds: the beam while the trigger is held and while it grinds, what it grinds drawn up it; the hum,
    # and the hum with a sizzle while it grinds
    fx = laserfx.write_effects(vanilla, ASSETS, put_def, lambda k: S("fx:" + k), laserfx.grinder_effects(COLOUR, CORE, HOT, BEAM),
                               plasma=laserfx.plasma_ids(lambda k: stable_id("plasma-cannon:fx:" + k)))   # (the Plasma Cannon's)
    effects = read_json(vanilla / EFFECTS_FILE)
    ev = effects["$Value"]
    if ev.get("UseV2Audio") is not False or "ContactAudio" not in ev:
        raise Fail("the hand grinders' effects aren't as they were (" + EFFECTS_FILE + ")")

    def at_dummy(effect):
        return {"ParticleEffect": effect, "Dummy": dummy, "Scale": 1}
    ev.update({
        "Guid": ID["Effects"],
        "OnActivationParticleEffect": at_dummy(fx["LaserGrinderBeam"]), "OnPrimaryActionParticleEffect": at_dummy(fx["LaserGrinderGrind"]),
        "OnPrimaryActionConstructionParticleEffect": at_dummy(fx["LaserGrinderGrind"]),
        "OnDamagingEntityParticleEffect": at_dummy(fx["LaserGrinderContact"]),
        "Blade": None,   # (no blade: its effect stays at the dummy, not swung round a blade's rim toward the contact)
        "OnUseAudio": HUM, "UseV2Audio": True, "NoContactAudio": HUM, "ContactAudio": GRIND,
        "NoContactStartAudio": None, "NoContactStartFromContactAudio": None, "NoContactEndAudio": None,
        "ContactStartAudio": None, "ContactEndAudio": None})   # (no start or end sounds: a hand tool plays its contact's start every tick)
    put_def("LaserGrinder_IntegrityToolEffectDefinition.def", effects, ID["Effects"])

    # ---- its hotbar button, the grinder as an item, its recipe (the Mk4's upgrade: the Mk4 and silver rods)
    tile = read_json(vanilla / TILES / "GrinderMk4ToolTileDefinition.def")
    tv = tile["$Value"]
    if tv["Guid"] != V["Tile"] or tv["ToolPrefab"] != V["ServerPrefab"]:
        raise Fail("the Mk4's hotbar button isn't as it was")
    tv.update({"Guid": ID["Tile"], "Name": NAME, "ToolPrefab": ID["ServerPrefab"], "Icon": "{G}" + ID["Icon"], "Description": DESCRIPTION})
    tv["Subcategories"] = [{"Key": S(f"tile:sub:{i}"), "Value": e["Value"]} for i, e in enumerate(tv["Subcategories"])]
    put_def("LaserGrinder_ToolTileDefinition.def", tile, ID["Tile"])
    group = read_json(vanilla / TILES / "GrindersMultiToolTileDefinition.def")
    if group["$Value"]["Guid"] != GRINDER_GROUP or group["$Value"]["Tools"][0]["Value"] != V["ServerPrefab"]:
        raise Fail("the grinders' hotbar button isn't as it was (the Mk4 first)")
    keys = [e["Key"] for e in group["$Value"]["Tools"]]
    put_def("LaserGrinder_GrinderGroup_Override.partialdef",
            bundled(GRINDER_GROUP, type_of(group), {"Tools": {"$DeltaEncoded": True, "Keys": [S("grinder-group")] + keys,
                                                             "Changed": [{"Kind": "Insert", "Index": 0, "Value": ID["ServerPrefab"]}], "Removed": []}},
                    group["$Bundles"]), S("override:grinder-group"))
    item = json.loads(swap(read_text(grinders / "GrinderMk4" / "Items" / "ItemGrinderMk4.partialdef"), mapping))
    item["$Value"]["Manipulator"].update({"DisplayName": NAME, "Icon": "{G}" + ID["Icon"], "Description": DESCRIPTION})
    put_def("LaserGrinder_Item.partialdef", item, ID["Item"])
    recipe = read_json(grinders / "GrinderMk4" / "Items" / "GrinderMk4ItemRecipeDefinition.def")
    rv = recipe["$Value"]
    have = {e["Value"]["Item"]: e["Value"]["Amount"] for e in rv["Inputs"]}
    if rv["Guid"] != V["Recipe"] or have.get(SILVER_ROD) != UPGRADE_RODS or len(have) != 2:
        raise Fail("the Mk4's upgrade isn't as it was (the Mk3 and five silver rods)")
    rv.update({"Guid": ID["Recipe"], "Inputs": [{"Key": S("recipe:grinder"), "Value": {"Item": V["Item"], "Amount": 1}},
                                                {"Key": S("recipe:silver"), "Value": {"Item": SILVER_ROD, "Amount": UPGRADE_RODS}}],
               "Outputs": [{"Key": S("recipe:output"), "Value": {"Item": ID["Item"], "Amount": 1}}]})
    put_def("LaserGrinder_ItemRecipeDefinition.def", recipe, ID["Recipe"])

    # ---- the game's tables and the Gearforge
    configs = vanilla / "System" / "Configurations"
    tools = read_json(configs / "ToolsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    inventory = read_json(configs / "InventoryConfiguration.def")
    if (tools["$Value"]["Guid"], floating["$Value"]["Guid"], inventory["$Value"]["Guid"]) != (TOOLS_CONFIG, FLOATING_CONFIG, INVENTORY_CONFIG):
        raise Fail("the game's tools, dropped-item or inventory tables aren't where they were (System/Configurations)")
    if tools["$Value"]["ItemPrefabs"].get(V["ServerPrefab"]) != V["Item"] or V["Item"] not in inventory["$Value"]["EssentialItems"]:
        raise Fail("the game's tables aren't as they were (the Mk4's entries)")
    put_def("LaserGrinder_Tools_Override.partialdef",
            bundled(TOOLS_CONFIG, type_of(tools), {"ItemPrefabs": added([(ID["ServerPrefab"], ID["Item"])])}, tools["$Bundles"]), S("override:tools"))
    put_def("LaserGrinder_Essential_Override.partialdef",
            bundled(INVENTORY_CONFIG, type_of(inventory), {"EssentialItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["Item"]]}},
                    inventory["$Bundles"]), S("override:essential"))
    # (dropped: the Mk4's look, our item model)
    looks = grinders / "GrinderMk4" / "Items"
    names = ("GrinderMk4ItemPrefab.partialdef", "GrinderMk4ItemPrefab_Server.partialdef", "GrinderMk4ItemPrefab_ServerComposition.partialdef",
             "GrinderMk4ItemPrefab_Client.partialdef", "GrinderMk4ItemPrefab_ClientComposition.partialdef", "GrinderMk4ItemModel.partialdef")
    docs = {n: read_json(looks / n) for n in names}
    swapped = {own(d): S("look:" + n) for n, d in docs.items()}
    model_comp = docs["GrinderMk4ItemModel.partialdef"]["$Value"]["Manipulator"]["Model"].replace("{G}", "")
    swapped[model_comp] = model_ids["item"]
    look = floating["$Value"]["ItemPrefabs"].get(V["Item"])
    if look not in swapped:
        raise Fail("the Mk4's dropped look isn't as it was (FloatingObjectPrefabsConfiguration)")
    for n in names:
        doc = json.loads(swap(read_text(looks / n), swapped))
        put_def("LaserGrinder_Dropped" + n.replace("GrinderMk4ItemPrefab", "").replace("GrinderMk4ItemModel", "_Model").replace(".partialdef", "") + ".partialdef",
                doc, own(doc))
    put_def("LaserGrinder_DroppedLook_Override.partialdef",
            bundled(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["Item"], swapped[look])])}, floating["$Bundles"]),
            S("override:dropped-look"))
    lst = read_json(vanilla / GEARFORGE / TOOLS_LIST[0])
    entries = [(e["Key"], e["Value"]) for e in lst["$Value"]["Recipes"]]
    at = next((i for i, e in enumerate(entries) if e[1] == V["Recipe"]), None)
    if not lst["$Value"]["Guid"].startswith(TOOLS_LIST[1]) or at is None:
        raise Fail("the Gearforge's Tools list isn't as it was (the Mk4 grinder's recipe in it)")
    keys = [k for k, _ in entries]
    keys.insert(at + 1, S("gearforge:recipe"))
    put_def("LaserGrinder_GearforgeTools_Override.partialdef",
            bundled(lst["$Value"]["Guid"], type_of(lst), {"Recipes": {"$DeltaEncoded": True, "Keys": keys,
                    "Changed": [{"Kind": "Insert", "Index": at + 1, "Value": ID["Recipe"]}], "Removed": []}}, lst["$Bundles"]),
            S("override:gearforge-tools"))
    for name, guid, items in (("Input", GEARFORGE_IN, [V["Item"]]), ("Output", GEARFORGE_OUT, [ID["Item"]])):
        part = read_json(vanilla / GEARFORGE / f"Gearforge250_Inventory{name[:-3] if name == 'Input' else 'Out'}Definition.partialdef")
        if part["$Value"]["Manipulator"]["Guid"] != guid:
            raise Fail(f"the Gearforge's {name.lower()} inventory isn't where it was")
        put_def(f"LaserGrinder_Gearforge{name}_Override.partialdef",
                bundled(guid, part["$Value"]["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": items}},
                        part["$Bundles"]), S("override:gearforge-" + name.lower()))

    for f in sorted(ASSETS.iterdir()):   # (definitions this no longer writes; the forge's files stay)
        if f.is_file() and f not in written and f.name.endswith((".def", ".partialdef", ".def.meta", ".partialdef.meta")):
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    print(f"{NAME} written: {ASSETS} (item {ID['Item']}): grinds what its beam meets out to {REACH:g} m (its own ray; shoulder {MAX_DISTANCE:g}), "
          f"{GRINDING} a second; recipe: the Mk4 and {UPGRADE_RODS} silver rods; beam {BEAM:g} m along {lay['beam_dir']} from "
          f"{eff['position']}; models {lay['triangles']}")


if __name__ == "__main__":
    run_main(main)
