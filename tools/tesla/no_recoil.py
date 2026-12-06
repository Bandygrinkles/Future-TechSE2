"""The Tesla Gun held and carried as the game's rifle, but without its recoil animation (the user: "I think we can
also take the recoil animation away from the tesla coil gun").

The character's recoil isn't the gun's: the characters' animation controllers (first person and third) play it in the states
of the hand tool named HandRifle whenever a shot is fired (the blackboard's EquippedHandTool and WeaponShotFired). So the gun
has a tool name of its own (its ToolComponentDefinition's), and here the controllers learn it, by Overrides adding to them
(the game's own way: NPC_Controller.partialdef):
- each transition for HandRifle has a twin for the gun's name; each for "not HandRifle" also wants not the gun's;
- in the rifle's layers, each transition into a shooting state ("a shot was fired") wants not the gun's name.
Nothing else of the controllers changes: check() compares what each tool can do before and after, and stops the make if the
rifle or another tool changed, or the gun differs from the rifle by more than those shooting states.
"""
import copy
import json

from modtools import Fail, read_json

TOOL_NAME = "HandTeslaGun"
RIFLE, TOOL_KEY, SHOT_KEY = "HandRifle", "EquippedHandTool", "WeaponShotFired"
FOLDER = ("Characters", "Shared", "AnimationControllers")
CONTROLLERS = {"TeslaGun_FirstPersonController_Override.partialdef": ("ControllerFirstPerson.def", "5830d9d3-8984-45a0-87d4-ecdd3668bbcb"),
               "TeslaGun_ThirdPersonController_Override.partialdef": ("Controller.def", "90c615ee-ede3-4711-aa3a-c9ad6897a5e6")}
STRING = "VRage:Keen.VRage.Animation.Client.Data.StringComparisonConditionObjectBuilder"
FAMILIES = ("Transitions", "AnyNodeTransitions")


def _tool(cond, kind):
    v = cond["Value"]
    return v.get("ValueKey") == TOOL_KEY and v.get("TargetValue") == RIFLE and v.get("EqualityType") == kind


def _shot(cond):
    v = cond["Value"]
    return v.get("ValueKey") == SHOT_KEY and ((v.get("TargetValue") is True) == (v.get("EqualityType", "Equals") == "Equals"))


def changes(layers, sid):
    """The controllers' layers' changes, as a partial definition writes them: {layer index: its value}; and what they make
    of the layers (the same, changed)."""
    out, made, counts = {}, copy.deepcopy(layers), {"twins": 0, "not": 0, "still": 0}

    def not_gun(where):
        return {"$Type": STRING, "Id": sid(where + ":id"), "EqualityType": "NotEquals", "ValueKey": TOOL_KEY, "TargetValue": TOOL_NAME}
    for li, layer in enumerate(layers):
        lv = layer["Value"]
        if RIFLE not in json.dumps(lv):
            continue
        value = {}
        for fam in FAMILIES:
            trs = lv.get(fam) or []
            keys, changed = [t["Key"] for t in trs], []
            for i, t in enumerate(trs):
                conds = t["Value"]["Conditions"]
                no, shot = any(_tool(c, "NotEquals") for c in conds), any(_shot(c) for c in conds)
                if any(_tool(c, "Equals") for c in conds):   # (a twin for the gun's name, at the end)
                    twin = copy.deepcopy(t["Value"])
                    where = f"{layer['Key']}:{t['Key']}"
                    twin["Id"] = sid(where + ":twin:id")
                    for c in twin["Conditions"]:
                        c["Key"], c["Value"]["Id"] = sid(f"{where}:twin:{c['Key']}"), sid(f"{where}:twin:{c['Key']}:id")
                        if _tool(c, "Equals"):
                            c["Value"]["TargetValue"] = TOOL_NAME
                    keys.append(sid(where + ":twin"))
                    changed.append({"Kind": "Insert", "Index": len(keys) - 1, "Value": twin})
                    made[li]["Value"][fam].append({"Key": keys[-1], "Value": copy.deepcopy(twin)})
                    counts["twins"] += 1
                if no or (shot and fam in FAMILIES and _rifles(lv)):   # (and not the gun's)
                    where = f"{layer['Key']}:{t['Key']}:not"
                    cond = {"Key": sid(where), "Value": not_gun(where)}
                    changed.append({"Kind": "Update", "Index": i, "Value": {"Conditions": {
                        "$DeltaEncoded": True, "Keys": [c["Key"] for c in conds] + [cond["Key"]],
                        "Changed": [{"Kind": "Insert", "Index": len(conds), "Value": cond["Value"]}], "Removed": []}}})
                    made[li]["Value"][fam][i]["Value"]["Conditions"].append(copy.deepcopy(cond))
                    counts["not" if no else "still"] += 1
            if changed:
                changed.sort(key=lambda c: c["Index"])
                value[fam] = {"$DeltaEncoded": True, "Keys": keys, "Changed": changed, "Removed": []}
        if value:
            out[li] = value
    return out, made, counts


def _rifles(lv):
    """Whether a layer is the rifle's own (its only named hand tool): its shooting states are the rifle's."""
    named = {c["Value"]["TargetValue"] for fam in FAMILIES for t in lv.get(fam) or [] for c in t["Value"]["Conditions"]
             if c["Value"].get("ValueKey") == TOOL_KEY}
    return named == {RIFLE}


def _can(layers, tool, shots=True):
    """What a layer's states can do with this tool in hand: per layer and list, the transitions its name allows, by what else
    they want (shots False: without those wanting a shot fired)."""
    out = []
    for li, layer in enumerate(layers):
        for fam in FAMILIES:
            for t in layer["Value"].get(fam) or []:
                v, ok, rest = t["Value"], True, []
                for c in v["Conditions"]:
                    cv = c["Value"]
                    if cv.get("ValueKey") == TOOL_KEY:
                        ok &= (cv["TargetValue"] == tool) == (cv["EqualityType"] == "Equals")
                    else:
                        if not shots and _shot(c) and _rifles(layer["Value"]):
                            ok = False
                        rest.append(tuple(sorted((k, str(x)) for k, x in cv.items() if k != "Id")))
                if ok:
                    out.append((li, fam, v.get("SourceNodeId"), v["TargetNodeId"], v.get("Duration"), v.get("MinTime"), v.get("MaxTime"), tuple(sorted(rest))))
    return sorted(map(repr, out))


def check(before, made):
    others = sorted({c["Value"]["TargetValue"] for layer in before for fam in FAMILIES for t in layer["Value"].get(fam) or []
                     for c in t["Value"]["Conditions"] if c["Value"].get("ValueKey") == TOOL_KEY} | {"HandEmpty"})
    for tool in others:
        if _can(before, tool) != _can(made, tool):
            raise Fail(f"the controllers' changes would change {tool} too")
    if _rifle_layers(before, made):
        raise Fail("the gun would not be held as the rifle: " + _rifle_layers(before, made))


def _rifle_layers(before, made):
    want, have = _can(before, RIFLE, shots=False), _can(made, TOOL_NAME)
    if want == have:
        return ""
    return f"{len(set(want) - set(have))} of the rifle's transitions missing, {len(set(have) - set(want))} too many"


def write(vanilla, put_def, sid, override):
    """Writes the two Overrides; returns what they change: {file: counts}."""
    done = {}
    for name, (file, guid) in CONTROLLERS.items():
        doc = read_json(vanilla.joinpath(*FOLDER) / file)
        v = doc["$Value"]
        if v["Guid"] != guid:
            raise Fail(f"the game's animation controller {file} isn't where it was")
        out, made, counts = changes(v["Layers"], lambda k: sid(f"{file}:{k}"))
        if not counts["twins"] or not counts["still"]:
            raise Fail(f"{file} isn't as it was (no rifle states in it: {counts})")
        check(v["Layers"], made)
        delta = {"$DeltaEncoded": True, "Keys": [layer["Key"] for layer in v["Layers"]],
                 "Changed": [{"Kind": "Update", "Index": li, "Value": value} for li, value in sorted(out.items())], "Removed": []}
        kind = doc["$Type"]
        kind = kind[:-len("ObjectBuilder")] if kind.endswith("ObjectBuilder") else kind
        put_def(name, override(guid, kind, {"Layers": delta}, doc["$Bundles"]), sid(name))
        done[file] = counts
    return done
