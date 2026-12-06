"""The Mk5 L.A.S.E.R Drill and Grinder held and animated with their own clips (tools/handhold/make_hold_clips.py), by tool
names of their own.

The characters' animation controllers (third person and first) play a hand tool's states by its name (the blackboard's
EquippedHandTool: its ToolComponentDefinition's Name). Our tools have their own names (TOOLS), and the controllers learn
them, by Overrides adding to them (the game's own way; the hand cannon's hand_states.py), for both tools in one Override
each:
- each transition for the game's tool (HandDrill, HandGrinder) has a twin for ours, right after it (a layer takes the first
  transition it can, in their order); each for "not the game's tool" also wants not ours;
- in the layers and states named in a tool's OWN, ours play our clips: the state's twin, its clips (one, or a blend's) ours;
  each transition into it wants not our tool and has a twin into ours that wants it; each out of it has a twin out of ours
  (its tool conditions ours).
- first in each layer, swaps: from each of the game's states ours has a twin of, to the twin while ours is in hand, and back
  while the game's tool is (changing straight from the game's tool to ours kept the game's pose: its unequip and
  equip states, untied to a tool, kept the layer in its states).
Nothing else changes: check() compares what each tool can do before and after, in order, and stops the make if another tool
changed or ours differ from the game's by more than their own states.
"""
import copy
import json
import re

from fttools import Fail, read_json

TOOL_KEY = "EquippedHandTool"
FOLDER = ("Characters", "Shared", "AnimationControllers")
STRING = "VRage:Keen.VRage.Animation.Client.Data.StringComparisonConditionObjectBuilder"
FAMILIES = ("Transitions", "AnyNodeTransitions")
CONTROLLERS = [   # (file, its id, our Override's file)
    ("Controller.def", "90c615ee-ede3-4711-aa3a-c9ad6897a5e6", "LaserTools_ThirdPersonController_Override.partialdef"),
    ("ControllerFirstPerson.def", "5830d9d3-8984-45a0-87d4-ecdd3668bbcb", "LaserTools_FirstPersonController_Override.partialdef"),
]
TOOLS = {   # ours: our name, the game's tool's, our states' names' prefix, our own states {controller: {layer: [states]}}
    "drill": dict(name="LaserDrill", base="HandDrill", prefix="LaserDrill:", own={
        "Controller.def": {"Drill": ["Drill_Idle", "Place_1D", "Drilling_1D ", "Jetpack_Place", "Contactless_1D"],
                           "DrillLowerBody": ["Contactless", "Place_1D (Copy)", "Drilling_1D  (Copy)"],
                           "1P_Camera": ["Drilling", "Drill_Contactless"]},
        "ControllerFirstPerson.def": {"Drill": ["Idle", "Drilling", "Contactless", "Drill_place", "Equip_Drill", "Unequip", "Sprint",
                                                "Sprint_Stop", "Jump", "Landing", "Falling", "HardLanding"]}}),
    "grinder": dict(name="LaserGrinder", base="HandGrinder", prefix="LaserGrinder:", own={
        "Controller.def": {"Grinder": ["Grinder", "Grinding"]},
        "ControllerFirstPerson.def": {"Grinder": ["GrinderMixer2D", "Active", "Grinding", "Equip", "Unequip", "Sprint", "Stop", "Jump",
                                                  "Landing"]}}),
}
GUID = re.compile(r"\{G\}([0-9a-fA-F-]{36})")


def _tool(cond, kind, name):
    v = cond["Value"]
    return v.get("ValueKey") == TOOL_KEY and v.get("TargetValue") == name and v.get("EqualityType") == kind


def _condition(sid, where, kind, name):
    return {"Key": sid(where), "Value": {"$Type": STRING, "Id": sid(where + ":id"), "EqualityType": kind, "ValueKey": TOOL_KEY,
                                        "TargetValue": name}}


def _fresh(conds, sid, where, tools, mine):
    """A transition's conditions for our tool's twin: keys and ids of their own, the game's tool's ours, and "not" any other
    game tool of ours "not" ours too."""
    out = copy.deepcopy(conds)
    for c in out:
        c["Value"]["Id"] = sid(f"{where}:{c['Key']}:id")
        c["Key"] = sid(f"{where}:{c['Key']}")
        if c["Value"].get("ValueKey") == TOOL_KEY and c["Value"].get("TargetValue") == mine["base"]:
            c["Value"]["TargetValue"] = mine["name"]
    for other in tools:
        if other is not mine and any(_tool(c, "NotEquals", other["base"]) for c in conds):
            out.append(_condition(sid, f"{where}:not:{other['name']}", "NotEquals", other["name"]))
    return out


def _renew(value, sid, where):
    """A state's copy's own ids (its blend's clips' nodes and entries have theirs)."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k in ("Id", "Key") and isinstance(v, str) and len(v) == 36:
                value[k] = sid(f"{where}:{v}")
            else:
                _renew(v, sid, where)
    elif isinstance(value, list):
        for v in value:
            _renew(v, sid, where)


SWAP_TIME = 2000000   # (a swap's blend: 0.2 s, in 100 ns ticks as the game's transitions' Durations)


def _swaps(here, mapped, layer_key):
    """Each of the game's states ours has a twin of, to the twin while our tool is in hand, and the twin back to it while the
    game's tool is (the user: the tools' angles "can change based on which previous tool was in the players hand,
    it can retake the default poses if the regular grinder, or the regular drill are held first"). Changing straight from the
    game's tool to ours, the layer stays in its states: its unequip plays, then its equip (both untied to a tool), whose only
    ways out want the game's tool, or neither tool: ours stayed in the game's pose. (source, target, tool, where, name)"""
    out = []
    for t in here:
        for game_id, ours in mapped[t["name"]].items():
            out.append((game_id, ours, t["name"], f"{layer_key}:{game_id}:{t['name']}:swap-in", f"{t['prefix']}swap in"))
            out.append((ours, game_id, t["base"], f"{layer_key}:{game_id}:{t['name']}:swap-out", f"{t['prefix']}swap out"))
    return out


def _own_state(node, sid, where, clipmap, label):
    """Our twin of one of the game's states: its clips ours (every one: a clip we have none for stops the make)."""
    twin = copy.deepcopy(node)
    text = json.dumps(twin)
    for g in sorted(set(GUID.findall(text))):
        if g not in clipmap:
            raise Fail(f"{label} plays a clip ({g}) we have none for")
        text = text.replace("{G}" + g, "{G}" + clipmap[g])
    twin = json.loads(text)
    _renew(twin, sid, where)

    def no_variants(v):   # (our clip only: no random others)
        if isinstance(v, dict):
            if "RandomizationClips" in v:
                v["RandomizationClips"] = []
            for x in v.values():
                no_variants(x)
        elif isinstance(v, list):
            for x in v:
                no_variants(x)
    no_variants(twin)
    return twin


def changes(layers, sid, file, tools):
    """The controller's layers' changes for our tools, as a partial definition writes them ({layer index: its value}), what
    they make of the layers, and counts. tools: TOOLS' entries, each with its clipmap (the game's clips' ids -> ours)."""
    out, made = {}, copy.deepcopy(layers)
    counts = {t["name"]: {"twins": 0, "not": 0, "states": 0, "into": 0, "out": 0} for t in tools}
    for li, layer in enumerate(layers):
        lv = layer["Value"]
        text = json.dumps(lv)
        here = [t for t in tools if t["base"] in text]
        if not here:
            continue
        value = {}
        by_name = {n["Value"].get("Name"): n for n in lv.get("Nodes") or []}
        mapped = {t["name"]: {} for t in here}   # (the game's state's id -> our twin's, by tool)
        node_keys, node_changes = [n["Key"] for n in lv.get("Nodes") or []], []
        for t in here:
            for state in t["own"].get(file, {}).get(lv.get("Name"), []):
                node = by_name.get(state)
                if node is None:
                    raise Fail(f"the game's {file} has no {state!r} state in its {lv.get('Name')} layer any more")
                where = f"{layer['Key']}:{node['Key']}:{t['name']}"
                twin = _own_state(node["Value"], sid, where, t["clipmap"], f"{file} {lv.get('Name')}/{state}")
                twin.update({"Id": sid(where + ":id"), "Name": t["prefix"] + state})
                mapped[t["name"]][node["Value"]["Id"]] = twin["Id"]
                node_keys.append(sid(where))
                node_changes.append({"Kind": "Insert", "Index": len(node_keys) - 1, "Value": twin})
                made[li]["Value"]["Nodes"].append({"Key": node_keys[-1], "Value": copy.deepcopy(twin)})
                counts[t["name"]]["states"] += 1
        if node_changes:
            value["Nodes"] = {"$DeltaEncoded": True, "Keys": node_keys, "Changed": node_changes, "Removed": []}
        for fam in FAMILIES:
            keys, changed, merged = [], [], []   # (merged: the list as the game's merge makes it, the twins after theirs)
            if fam == "Transitions":   # (first of all: swaps between each of the game's states and our twin of it)
                for k, (src_id, dst_id, tool_name, where, label) in enumerate(_swaps(here, mapped, layer["Key"])):
                    swap = {"Id": sid(where + ":id"), "Name": label, "SourceNodeId": src_id, "TargetNodeId": dst_id,
                            "Conditions": [_condition(sid, where + ":is", "Equals", tool_name)], "Duration": SWAP_TIME,
                            "MinTime": 0, "MaxTime": None}
                    keys.append(sid(where))
                    changed.append({"Kind": "Insert", "Index": k, "Value": swap})
                    merged.append({"Key": keys[-1], "Value": copy.deepcopy(swap)})
            for tr in lv.get(fam) or []:
                keys.append(tr["Key"])
                at = len(keys) - 1
                mine = copy.deepcopy(tr)
                merged.append(mine)
                tv = tr["Value"]
                conds = tv["Conditions"]
                src, dst = tv.get("SourceNodeId"), tv.get("TargetNodeId")
                nots, twins = [], []
                for t in here:
                    own = mapped[t["name"]]
                    where = f"{layer['Key']}:{tr['Key']}:{t['name']}"
                    c = counts[t["name"]]
                    if any(_tool(x, "Equals", t["base"]) for x in conds):   # (the game's tool's: a twin for ours, to our states)
                        twin = copy.deepcopy(tv)
                        twin.update({"Id": sid(where + ":twin:id"), "Conditions": _fresh(conds, sid, where + ":twin", here, t)})
                        twin["SourceNodeId"] = own.get(src, src)
                        twin["TargetNodeId"] = own.get(dst, dst)
                        twins.append((twin, where + ":twin"))
                        c["twins"] += 1
                        continue
                    if any(_tool(x, "NotEquals", t["base"]) for x in conds):   # (not the game's tool: not ours either)
                        nots.append(t)
                        c["not"] += 1
                    if src in own or dst in own:   # (into or out of a state ours has its own of)
                        twin = copy.deepcopy(tv)
                        twin.update({"Id": sid(where + ":own:id"), "Conditions": _fresh(conds, sid, where + ":own", here, t),
                                     "Name": t["prefix"] + (tv.get("Name") or "")})
                        twin["SourceNodeId"] = own.get(src, src)
                        twin["TargetNodeId"] = own.get(dst, dst)
                        if dst in own and src not in own:
                            twin["Conditions"].append(_condition(sid, where + ":own:is", "Equals", t["name"]))
                            if t not in nots:
                                nots.append(t)
                            c["into"] += 1
                        else:
                            c["out"] += 1
                        twins.append((twin, where + ":own"))
                if nots:   # (one change to the original: "not" each of ours it must not take)
                    new = [_condition(sid, f"{layer['Key']}:{tr['Key']}:not:{t['name']}", "NotEquals", t["name"]) for t in nots]
                    changed.append({"Kind": "Update", "Index": at, "Value": {"Conditions": {
                        "$DeltaEncoded": True, "Keys": [x["Key"] for x in conds] + [n["Key"] for n in new],
                        "Changed": [{"Kind": "Insert", "Index": len(conds) + i, "Value": n["Value"]} for i, n in enumerate(new)],
                        "Removed": []}}})
                    mine["Value"]["Conditions"].extend(copy.deepcopy(new))
                for twin, where in twins:
                    keys.append(sid(where))
                    changed.append({"Kind": "Insert", "Index": len(keys) - 1, "Value": twin})
                    merged.append({"Key": keys[-1], "Value": copy.deepcopy(twin)})
            if changed:
                changed.sort(key=lambda x: x["Index"])
                value[fam] = {"$DeltaEncoded": True, "Keys": keys, "Changed": changed, "Removed": []}
                made[li]["Value"][fam] = merged
        if value:
            out[li] = value
    return out, made, counts


def _names(layer):
    return {n["Value"]["Id"]: n["Value"].get("Name") for n in layer["Value"].get("Nodes") or []}


def _can(layers, tool, prefixes, rename=None, mine=None, skip=None):
    """What each layer's states can do with this tool in hand: the transitions its name allows (layer, list, from, to, times,
    what else they want), in their order (a layer takes the first it can). prefixes: our tools' states' (never entered by
    another tool: not started from, but for mine's); rename: our states seen as the game's; skip: {layer: the game's states
    not to start from} (those ours has its own of: it never gets into them)."""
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
                if any((src or "").startswith(p) for p in prefixes if p != mine):
                    continue
                if skip and src in skip.get(li, ()):
                    continue
                if ok:
                    dst = names.get(v["TargetNodeId"])
                    if rename:
                        src, dst = rename(src), rename(dst)
                    out.append((li, fam, src, dst, v.get("Duration"), v.get("MinTime"), v.get("MaxTime"), tuple(sorted(rest))))
    return list(map(repr, out))


def check(before, made, tools):
    prefixes = [t["prefix"] for t in tools]
    others = sorted({c["Value"]["TargetValue"] for layer in before for fam in FAMILIES for t in layer["Value"].get(fam) or []
                     for c in t["Value"]["Conditions"] if c["Value"].get("ValueKey") == TOOL_KEY} | {"HandEmpty"})
    for tool in others:
        if _can(before, tool, prefixes) != _can(made, tool, prefixes):
            raise Fail(f"the controllers' changes would change {tool} too")
    for t in tools:
        p = t["prefix"]
        want = _can(before, t["base"], [])
        replaced = {li: {n[len(p):] for n in _names(layer).values() if n and n.startswith(p)} for li, layer in enumerate(made)}
        have = _can(made, t["name"], prefixes, rename=lambda n: n[len(p):] if n and n.startswith(p) else n, mine=p, skip=replaced)
        if want != have:
            order = "the same ones in another order" if sorted(want) == sorted(have) else "others"
            missing, extra = sorted(set(want) - set(have)), sorted(set(have) - set(want))
            raise Fail(f"{t['name']} would not be held as {t['base']}: {len(missing)} of its transitions missing, {len(extra)} too many "
                       f"({order}; first missing {missing[:1]}, first extra {extra[:1]})")


def write(vanilla, put_def, sid, override, clipmaps):
    """Writes the two Overrides (clipmaps: tool -> {the game's clip's asset id: ours}); returns what they change."""
    tools = [dict(TOOLS[k], clipmap=clipmaps[k]) for k in TOOLS]
    done = {}
    for file, guid, name in CONTROLLERS:
        doc = read_json(vanilla.joinpath(*FOLDER) / file)
        v = doc["$Value"]
        if v["Guid"] != guid:
            raise Fail(f"the game's animation controller {file} isn't where it was")
        out, made, counts = changes(v["Layers"], lambda k: sid(f"{file}:{k}"), file, tools)
        for t in tools:
            want = sum(len(s) for s in t["own"].get(file, {}).values())
            got = counts[t["name"]]
            if not got["twins"] or got["states"] != want:
                raise Fail(f"{file} isn't as it was (its {t['base']} states: {got})")
        check(v["Layers"], made, tools)
        delta = {"$DeltaEncoded": True, "Keys": [layer["Key"] for layer in v["Layers"]],
                 "Changed": [{"Kind": "Update", "Index": li, "Value": value} for li, value in sorted(out.items())], "Removed": []}
        kind = doc["$Type"]
        kind = kind[:-len("ObjectBuilder")] if kind.endswith("ObjectBuilder") else kind
        put_def(name, override(guid, kind, {"Layers": delta}, doc["$Bundles"]), sid(name))
        done[file] = counts
    return done
