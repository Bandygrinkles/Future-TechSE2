#!/usr/bin/env python3
"""Writes the Mk5 L.A.S.E.R Drill's and Grinder's own clips' animation assets (tools/handhold/make_hold_clips.py made their
FBXs, in each tool's Animations folder) and the characters' animation controllers' states playing them (tool_states.py:
sdkmod/LASER/Assets/LaserTools). The tools' names (tool_states.TOOLS) are set by make_laser_drill.py and make_laser_grinder.py.

Each clip has the events and reference pose of the game's clip it plays instead of (the drill's contact effects ride on its
DrillingInContact events; a blend's up and down clips are taken from its level one's first frame, as the game's are).

Usage:  blender --background --factory-startup --python tools/handhold/make_hold_clips.py
        python tools/handhold/make_holds.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import ROOT, Fail, find_sdk, meta, put, read_json, run_main, stable_id, to_json  # noqa: E402
import tool_states  # noqa: E402

S = lambda name: stable_id("laser-holds:" + name)   # noqa: E731
HOLDS = ROOT / "tools" / "handhold" / "holds.json"
ASSETS = ROOT / "sdkmod" / "LASER" / "Assets"
STATES = ASSETS / "LaserTools"
CLIPS = {"drill": ASSETS / "LaserDrill" / "Animations", "grinder": ASSETS / "LaserGrinder" / "Animations"}
GAME_CLIPS = ("Characters", "Shared", "Animations", "Male")


def override(target, kind, manipulator, bundles):
    return {"$Bundles": bundles, "$Type": "VRage:Keen.VRage.ContentPipeline.Definitions.PartialDefinitionDiff",
            "$Value": {"BaseDefinition": target, "PartialDefinitionKind": "Override", "Manipulator": manipulator,
                       "DefinitionType": kind, "PriorityOverride": False}}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sdk")
    a = p.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    if not HOLDS.exists():
        raise Fail("make the clips first: blender --background --factory-startup --python tools/handhold/make_hold_clips.py")
    holds = read_json(HOLDS)
    # the game's clips: name -> (its asset's id, its FBX's id)
    game = {}
    for f in vanilla.joinpath(*GAME_CLIPS).rglob("*.animation.meta"):
        name = f.name[:-len(".animation.meta")]
        fbx = f.with_name(name + ".fbx.meta")
        game.setdefault(name, []).append((read_json(f)["$Value"]["AssetID"], read_json(fbx)["$Value"]["AssetID"] if fbx.exists() else None))
    written = set()

    def keep(path, guid):
        meta(path, guid)
        written.update((path, Path(str(path) + ".meta")))

    def put_def(name, doc, guid, folder=STATES):
        put(folder / name, to_json(doc))
        keep(folder / name, guid)

    clipmaps, lines = {}, []
    for tool, info in holds.items():
        folder = CLIPS[tool]
        keep(folder, S(f"{tool}:Folder"))
        clips = info["clips"]
        played = {}   # (the game's clip -> ours: what each plays instead of, and its blends' others)
        for name, c in clips.items():
            played[c["replaces"]] = name
            for other in info["also"].get(name, []):
                played[other] = name
        files = {}   # (the game's clip FBX's id -> ours: a reference pose taken from a clip we play instead of)
        for vname, ours in played.items():
            if len(game.get(vname, [])) != 1:
                raise Fail(f"the game's clip {vname} isn't (only) where it was")
            if game[vname][0][1]:
                files[game[vname][0][1]] = S("clip-file:" + ours)
        clipmaps[tool] = {game[v][0][0]: S("clip:" + ours) for v, ours in played.items()}
        for name, c in clips.items():
            fbx = folder / (name + ".fbx")
            if not fbx.exists():
                raise Fail(f"{fbx.name} missing: make the clips again (tools/handhold/make_hold_clips.py)")
            keep(fbx, S("clip-file:" + name))
            source = c["reference_source"]
            if source:
                g = source[3:] if source.startswith("{G}") else source
                if g not in files:
                    raise Fail(f"{name}'s reference pose is a clip we don't play ({source})")
                source = "{G}" + files[g]
            doc = {"$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.246"},
                   "$Type": "VRage:Keen.VRage.ContentPipeline.Models.Animations.AnimationsAssetData",
                   "$Value": {"AssetInformation": {"AssetReference": "{G}" + S("clip-file:" + name)}, "SkipProcessingMissingBones": False,
                              "Events": c["events"], "ReferencePose": c["reference"], "ReferencePoseSource": source}}
            put_def(name + ".animation", doc, S("clip:" + name), folder)
        lines.append(f"{tool}: {len(clips)} clips")
    STATES.mkdir(exist_ok=True)
    keep(STATES, S("states:Folder"))
    states = tool_states.write(vanilla, put_def, lambda k: S("controllers:" + k), override, clipmaps)
    for folder in [STATES] + list(CLIPS.values()):   # (what this no longer writes; the clips' FBXs are make_hold_clips.py's)
        for f in sorted(folder.iterdir()):
            if f.is_file() and f not in written and f.name.endswith((".partialdef", ".animation", ".partialdef.meta", ".animation.meta",
                                                                     ".fbx.meta")):
                f.unlink()
                print(f"  removed {f.relative_to(ASSETS)} (no longer written)")
    print(f"the L.A.S.E.R tools' holds written: {'; '.join(lines)}; controllers {states}")


if __name__ == "__main__":
    run_main(main)
