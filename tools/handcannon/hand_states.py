"""The Hand Plasma Cannon held and carried as the game's rocket launcher, firing and reloading with its own clips
(tools/handcannon/make_hand_clips.py).

The characters' animation controllers (first person and third) play a hand tool's states by its name (the blackboard's
EquippedHandTool: a tool's ToolComponentDefinition Name). The cannon has a name of its own, and here the controllers learn
it, by Overrides adding to them (the game's own way: NPC_Controller.partialdef; the Tesla Gun's no_recoil.py):
- each transition for HandRocketLauncher has a twin for the cannon's name, right after it (a layer takes the first
  transition it can, in their order: so the cannon's come where the launcher's do); each for "not HandRocketLauncher" also
  wants not the cannon's;
- in the layers named in OWN, the launcher's shoot and reload states have twins playing the cannon's clips: each transition
  into one of them wants not the cannon's name and has a twin into the cannon's that wants it; each out of one has a twin
  out of the cannon's.
Nothing else changes: check() compares what each tool can do before and after, in order, and stops the make if another tool
changed or the cannon differs from the launcher by more than its own states.
"""
import copy
import json

from fttools import Fail, read_json

TOOL_NAME = "HandPlasmaCannon"
LAUNCHER, TOOL_KEY = "HandRocketLauncher", "EquippedHandTool"
FOLDER = ("Characters", "Shared", "AnimationControllers")
STRING = "VRage:Keen.VRage.Animation.Client.Data.StringComparisonConditionObjectBuilder"
FAMILIES = ("Transitions", "AnyNodeTransitions")
PREFIX = "Plasma"   # (the cannon's own states' names: PlasmaShoot, PlasmaReload)
# controller file, its id, our Override's file, and its layers whose states play our clips: {layer: {state: clip}}
CONTROLLERS = [
    ("Controller.def", "90c615ee-ede3-4711-aa3a-c9ad6897a5e6", "HandPlasmaCannon_ThirdPersonController_Override.partialdef",
     {"RocketLauncher": {"Shoot": "HandPlasmaCannon_Fire", "Reload": "HandPlasmaCannon_Reload"},
      "RL_LowerBody": {"Shoot": "HandPlasmaCannon_Fire"}}),
    ("ControllerFirstPerson.def", "5830d9d3-8984-45a0-87d4-ecdd3668bbcb", "HandPlasmaCannon_FirstPersonController_Override.partialdef",
     {"RocketLauncher": {"Shoot": "FPV_HandPlasmaCannon_Fire", "Reload": "FPV_HandPlasmaCannon_Reload"},
      "RocketLauncherADS": {"Shoot": "FPV_HandPlasmaCannon_IronSight_Fire"}}),
]


def _tool(cond, kind, name=LAUNCHER):
    v = cond["Value"]
    return v.get("ValueKey") == TOOL_KEY and v.get("TargetValue") == name and v.get("EqualityType") == kind


def _condition(sid, where, kind):
    return {"Key": sid(where), "Value": {"$Type": STRING, "Id": sid(where + ":id"), "EqualityType": kind, "ValueKey": TOOL_KEY,
                                        "TargetValue": TOOL_NAME}}


def _fresh(conds, sid, where):
    """A transition's conditions copied with keys and ids of their own."""
    out = copy.deepcopy(conds)
    for c in out:
        c["Value"]["Id"] = sid(f"{where}:{c['Key']}:id")
        c["Key"] = sid(f"{where}:{c['Key']}")
    return out


def changes(layers, sid, own):
    """The controller's layers' changes, as a partial definition writes them ({layer index: its value}), what they make of
    the layers, and counts."""
    out, made = {}, copy.deepcopy(layers)
    counts = {"twins": 0, "not": 0, "states": 0, "into": 0, "out": 0}
    clips = {}
    for li, layer in enumerate(layers):
        lv = layer["Value"]
        if LAUNCHER not in json.dumps(lv):
            continue
        value = {}
        mine = own.get(lv.get("Name"), {})
        nodes = {n["Value"]["Id"]: n for n in lv.get("Nodes") or []}
        by_name = {n["Value"].get("Name"): n for n in nodes.values()}
        mapped = {}
        if mine:   # (the cannon's own states: the launcher's, its clip ours)
            keys, changed = [n["Key"] for n in lv["Nodes"]], []
            for state, clip in mine.items():
                node = by_name.get(state)
                if node is None or "Clip" not in node["Value"]:
                    raise Fail(f"the game's controller has no {state} state in its {lv.get('Name')} layer any more")
                twin = copy.deepcopy(node["Value"])
                where = f"{layer['Key']}:{node['Key']}:state"
                twin.update({"Id": sid(where + ":id"), "Name": PREFIX + state, "Clip": "{G}" + clip, "RandomizationClips": None})
                mapped[node["Value"]["Id"]] = twin["Id"]
                clips[twin["Id"]] = (state, clip)
                keys.append(sid(where))
                changed.append({"Kind": "Insert", "Index": len(keys) - 1, "Value": twin})
                made[li]["Value"]["Nodes"].append({"Key": keys[-1], "Value": copy.deepcopy(twin)})
                counts["states"] += 1
            value["Nodes"] = {"$DeltaEncoded": True, "Keys": keys, "Changed": changed, "Removed": []}
        for fam in FAMILIES:
            trs = lv.get(fam) or []
            keys, changed, merged = [], [], []   # (merged: the list as the game's merge makes it, the twins after theirs)

            def add(twin, where):
                keys.append(sid(where))
                changed.append({"Kind": "Insert", "Index": len(keys) - 1, "Value": twin})
                merged.append({"Key": keys[-1], "Value": copy.deepcopy(twin)})

            def also_not(i, t, mine, where):
                conds = t["Value"]["Conditions"]
                cond = _condition(sid, where, "NotEquals")
                changed.append({"Kind": "Update", "Index": i, "Value": {"Conditions": {
                    "$DeltaEncoded": True, "Keys": [c["Key"] for c in conds] + [cond["Key"]],
                    "Changed": [{"Kind": "Insert", "Index": len(conds), "Value": cond["Value"]}], "Removed": []}}})
                mine["Value"]["Conditions"].append(copy.deepcopy(cond))

            for t in trs:
                keys.append(t["Key"])
                here = len(keys) - 1
                mine = copy.deepcopy(t)
                merged.append(mine)
                tv = t["Value"]
                conds = tv["Conditions"]
                src, dst = tv.get("SourceNodeId"), tv.get("TargetNodeId")
                where = f"{layer['Key']}:{t['Key']}"
                if any(_tool(c, "Equals") for c in conds):   # (the launcher's: a twin for the cannon, to its own states)
                    twin = copy.deepcopy(tv)
                    twin.update({"Id": sid(where + ":twin:id"), "Conditions": _fresh(conds, sid, where + ":twin")})
                    for c in twin["Conditions"]:
                        if _tool(c, "Equals"):
                            c["Value"]["TargetValue"] = TOOL_NAME
                    if src in mapped:
                        twin["SourceNodeId"] = mapped[src]
                    if dst in mapped:
                        twin["TargetNodeId"] = mapped[dst]
                    add(twin, where + ":twin")
                    counts["twins"] += 1
                    continue
                if any(_tool(c, "NotEquals") for c in conds):   # (not the launcher's: not the cannon's either)
                    also_not(here, t, mine, where + ":not")
                    counts["not"] += 1
                if src in mapped or dst in mapped:   # (into or out of a state the cannon has its own of)
                    twin = copy.deepcopy(tv)
                    twin.update({"Id": sid(where + ":own:id"), "Conditions": _fresh(conds, sid, where + ":own"),
                                 "Name": PREFIX + ":" + (tv.get("Name") or "")})
                    if src in mapped:
                        twin["SourceNodeId"] = mapped[src]
                    if dst in mapped:
                        twin["TargetNodeId"] = mapped[dst]
                    if dst in mapped and src not in mapped:
                        twin["Conditions"].append(_condition(sid, where + ":own:is", "Equals"))
                        counts["into"] += 1
                    else:
                        counts["out"] += 1
                    if dst in mapped:
                        also_not(here, t, mine, where + ":isnt")
                    add(twin, where + ":own")
            if changed:
                changed.sort(key=lambda c: c["Index"])
                value[fam] = {"$DeltaEncoded": True, "Keys": keys, "Changed": changed, "Removed": []}
                made[li]["Value"][fam] = merged
        if value:
            out[li] = value
    return out, made, counts, clips


def _names(layer):
    return {n["Value"]["Id"]: n["Value"].get("Name") for n in layer["Value"].get("Nodes") or []}


def _can(layers, tool, rename=None, own_out=True, skip=None):
    """What each layer's states can do with this tool in hand: the transitions its name allows (layer, list, from, to, times,
    what else they want), in their order (a layer takes the first it can). rename: the cannon's own states seen as the
    launcher's; own_out False: without those out of the cannon's own states (no other tool gets into them); skip: {layer:
    states} not to start from (the launcher's that the cannon has its own of: it never gets into them)."""
    out = []
    for li, layer in enumerate(layers):
        names = _names(layer)
        for fam in FAMILIES:
            for t in layer["Value"].get(fam) or []:
                v, ok, rest = t["Value"], True, []
                for c in v["Conditions"]:
                    cv = c["Value"]
                    if cv.get("ValueKey") == TOOL_KEY:
                        ok &= (cv["TargetValue"] == tool) == (cv["EqualityType"] == "Equals")
                    else:
                        rest.append(tuple(sorted((k, str(x)) for k, x in cv.items() if k != "Id")))
                src = names.get(v.get("SourceNodeId"), "ANY")
                if skip and src in skip.get(li, ()):
                    continue
                if ok and (own_out or not (src or "").startswith(PREFIX)):
                    dst = names.get(v["TargetNodeId"])
                    if rename:
                        src, dst = rename(src), rename(dst)
                    out.append((li, fam, src, dst, v.get("Duration"), v.get("MinTime"), v.get("MaxTime"), tuple(sorted(rest))))
    return list(map(repr, out))


def check(before, made):
    others = sorted({c["Value"]["TargetValue"] for layer in before for fam in FAMILIES for t in layer["Value"].get(fam) or []
                     for c in t["Value"]["Conditions"] if c["Value"].get("ValueKey") == TOOL_KEY} | {"HandEmpty"})
    for tool in others:
        if _can(before, tool) != _can(made, tool, own_out=False):
            raise Fail(f"the controllers' changes would change {tool} too")
    want = _can(before, LAUNCHER)
    replaced = {li: {n[len(PREFIX):] for n in _names(layer).values() if n and n.startswith(PREFIX)} for li, layer in enumerate(made)}
    have = _can(made, TOOL_NAME, rename=lambda n: n[len(PREFIX):] if n and n.startswith(PREFIX) else n, skip=replaced)
    if want != have:
        order = "the same ones in another order" if sorted(want) == sorted(have) else "others"
        raise Fail(f"the cannon would not be held as the launcher: {len(set(want) - set(have))} of its transitions missing, "
                   f"{len(set(have) - set(want))} too many ({order})")


def write(vanilla, put_def, sid, override, clip_ids):
    """Writes the two Overrides (clip_ids: our clips' names -> their animation assets' ids); returns what they change."""
    done = {}
    for file, guid, name, own in CONTROLLERS:
        doc = read_json(vanilla.joinpath(*FOLDER) / file)
        v = doc["$Value"]
        if v["Guid"] != guid:
            raise Fail(f"the game's animation controller {file} isn't where it was")
        layer_names = {layer["Value"].get("Name") for layer in v["Layers"]}
        if not set(own) <= layer_names:
            raise Fail(f"{file} has no {sorted(set(own) - layer_names)} layer any more")
        own_ids = {layer: {state: clip_ids[clip] for state, clip in states.items()} for layer, states in own.items()}
        out, made, counts, clips = changes(v["Layers"], lambda k: sid(f"{file}:{k}"), own_ids)
        if not counts["twins"] or counts["states"] != sum(len(s) for s in own.values()) or not counts["into"]:
            raise Fail(f"{file} isn't as it was (its rocket launcher states: {counts})")
        check(v["Layers"], made)
        delta = {"$DeltaEncoded": True, "Keys": [layer["Key"] for layer in v["Layers"]],
                 "Changed": [{"Kind": "Update", "Index": li, "Value": value} for li, value in sorted(out.items())], "Removed": []}
        kind = doc["$Type"]
        kind = kind[:-len("ObjectBuilder")] if kind.endswith("ObjectBuilder") else kind
        put_def(name, override(guid, kind, {"Layers": delta}, doc["$Bundles"]), sid(name))
        done[file] = counts
    return done
