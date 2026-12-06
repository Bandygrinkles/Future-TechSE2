#!/usr/bin/env python3
"""Writes the L.A.S.E.R mod's Mod SDK project files (sdkmod/LASER: LASER.vrgproj, Assets.meta): a World-set mod
depending on the game's own content, as the SDK's editor makes one.

    python tools/make_project.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import ROOT, put, run_main, stable_id  # noqa: E402

NAME = "LASER"
GAME = "56dacb76-e25e-468a-9432-21964a9a0569"   # the game's own content (every mod's project depends on it)
BUNDLES = {"System.Runtime": "1.0.0.0", "VRage": "4.0.0.3165"}


def main():
    project = ROOT / "sdkmod" / NAME
    (project / "Assets").mkdir(parents=True, exist_ok=True)
    proj = project / f"{NAME}.vrgproj"
    if not proj.exists():   # (once: the SDK's editor writes its Workshop ids into it when the mod is uploaded)
        put(proj, json.dumps({"$Bundles": BUNDLES, "$Type": "VRage:Keen.VRage.Core.Project.VRageProjectData", "$Value": {
            "Name": NAME, "Version": None, "Type": "Mod",
            "ProjectID": {"Guid": stable_id("project"), "ModId": None, "ServiceId": ""}, "ModSetup": None,
            "ProjectDependencies": [{"Guid": GAME, "ModId": None, "ServiceId": ""}], "ProjectDirectories": [],
            "UsedBuildStream": "", "DefinitionSetNames": ["World"], "GameExecutable": "SpaceEngineers2.exe",
            "GameExecutableSearchPaths": [], "ReferencedAssemblies": [], "ReferencedAssembliesSearchPaths": [],
            "EditorExtensionAssemblies": [], "EditorExtensionAssembliesSearchPaths": [], "SkipContentMounting": False,
            "EnableIgnoreProcessingErrorFlags": False}}, indent=2))
    put(project / "Assets.meta", json.dumps({"$Bundles": BUNDLES, "$Type": "VRage:Keen.VRage.ContentPipeline.Metafiles.MetaData", "$Value": {
        "AssetID": stable_id("assets"),
        "InternalItems": [{"$Type": "VRage:Keen.VRage.ContentPipeline.Definitions.DefinitionSetItem", "DefinitionSetName": "World"}]}}, indent=2))
    print(f"the project written: {proj}")


if __name__ == "__main__":
    run_main(main)
