"""Builds a mod project's game content (definitions, effects, models) with the Space Engineers 2 Mod SDK's own content
builder, and optionally publishes the finished mod (content caches plus the project's scripts) to a folder the game
loads (any project folder and name).

    python tools/build_content.py <project folder> [--publish <folder>] [--sdk <Mod SDK>] [--game <SpaceEngineers2>]

How it works:
- the project is copied to a staging folder (%LOCALAPPDATA%\\LASER\\sdkbuild-<name>), leaving out Content and
  Scripts (the builder would compile scripts without the game's assemblies and reject them; the game compiles them);
- the staging project file lists the SDK's GameData (its Vanilla project), through folder links beside it;
- the builder runs with tools/SdkBuild as a .NET startup hook (it ignores the SDK's loose metafiles);
- processed metas go back to the project; --publish validates, writes the content caches, copies the result there and
  copies the project's Scripts beside it.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import (ROOT, WINDOWS, Fail, compile_cs, find_dotnet, find_game2, find_sdk, link_dir, mirror, put,  # noqa: E402
                     read_text, remove, run_main, tool_cache)


# what the Mod SDK's editor (VRAGE3, its ModHUB) keeps in a published mod's folder: the thumbnail, the mod page's details
# (name, summary, tags) and its caches. Publishing again leaves them be (the mirror would take them away).
SDK_OWNED = ("thumb.jpg", "ModProject.modhub-metadata", ".hashescache", ".referencescache")


def keep_workshop_ids(text: str, old_project: Path) -> str:
    """The freshly built project file's text, with what the editor wrote into the published one kept: its Workshop
    item (ProjectID's ModId and ServiceId, once uploaded: so the next upload updates the same item) and its ModSetup."""
    if not old_project.exists():
        return text
    old, new = json.loads(read_text(old_project)), json.loads(text)
    ov, nv = old.get("$Value", {}), new["$Value"]
    pid = ov.get("ProjectID") or {}
    if pid.get("ModId") or pid.get("ServiceId"):
        nv["ProjectID"] = pid
    if ov.get("ModSetup") is not None:
        nv["ModSetup"] = ov["ModSetup"]
    return json.dumps(new, indent=2)


def build(project: Path, publish=None, sdk=None, game=None) -> int:
    project = Path(project).resolve()
    projs = list(project.glob("*.vrgproj"))
    if len(projs) != 1:
        raise Fail(f"{project}: expected one .vrgproj, found {len(projs)}")
    name = projs[0].stem
    sdk = find_sdk(sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    game = Path(game) if game else find_game2().parent
    stage_root = tool_cache() / f"sdkbuild-{name}"
    stage = stage_root / name
    editor = sdk / "Editor"
    builder_exe = editor / "VRage.ContentPipeline.Builder.exe"
    builder_dll = editor / "VRage.ContentPipeline.Builder.dll"
    if not builder_exe.exists() and not builder_dll.exists():
        raise Fail(f"Mod SDK content builder not found in {editor}")
    dotnet = find_dotnet()
    builder = [str(builder_exe)] if WINDOWS else [dotnet, str(builder_dll)]

    if name == "LASER":   # (the weapons' shot effects' white twins: made afresh)
        subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "make_white_twins.py")] + (["--sdk", str(sdk)] if sdk else []),
                       check=True)
    mirror(project, stage, exclude_dirs=("Content", "Scripts"))
    for x in ("Scripts", "Scripts.meta"):
        remove(stage / x)
    proj_file = stage / f"{name}.vrgproj"

    link = stage_root / "sdk"
    link.mkdir(parents=True, exist_ok=True)
    for rel, target in (("sdk/GameData", sdk / "GameData"), ("sdk/Game2", game / "Game2"),
                        ("sdk/Editor", editor), ("Game2", game / "Game2")):
        link_dir(stage_root / rel, target)
    game_data = json.dumps(str(link / "GameData"))   # (JSON-escaped: its backslashes doubled)
    # (a function as the replacement: re.sub would read a string's backslashes as escapes and undo the JSON escaping)
    text = re.sub(r'"ProjectDirectories":\s*\[[^\]]*\]', lambda _: f'"ProjectDirectories": [ {game_data} ]', read_text(proj_file))
    put(proj_file, text)

    tool = stage_root / "tool" / "SdkBuild.dll"
    tool.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "lib" / "0Harmony.dll", tool.parent / "0Harmony.dll")
    if not compile_cs(dotnet, game / "Game2", ROOT / "tools" / "SdkBuild", tool, "SdkBuild", refs=[ROOT / "lib" / "0Harmony.dll"]):
        raise Fail("could not build tools/SdkBuild")
    env = dict(os.environ, DOTNET_STARTUP_HOOKS=str(tool))
    log = stage_root / "build.log"

    def run_builder(extra=()):
        with open(log, "w", encoding="utf-8", errors="replace") as out, open(str(log) + ".err", "w", encoding="utf-8", errors="replace") as err:
            return subprocess.run(builder + ["-p", str(proj_file), "-v"] + list(extra), cwd=editor, env=env, stdout=out, stderr=err).returncode

    code = run_builder()

    # processed metas go back to the project (the SDK editor keeps them with it)
    for f in stage.rglob("*.meta"):
        dst = project / f.relative_to(stage)
        if dst.parent.exists() and f.read_bytes() != (dst.read_bytes() if dst.exists() else None):
            dst.write_bytes(f.read_bytes())

    if publish and code == 0:
        fresh = stage_root / ("publish-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
        code = run_builder(["--prepareForPublish", str(fresh)])
        if not (fresh / f"{name}.vrgproj").exists():
            for line in [l for l in read_text(log).splitlines() if "Publish preparation" in l or "Validation" in l][-6:]:
                print(line)
            raise Fail(f"publishing failed (log: {log})")
        pf = fresh / f"{name}.vrgproj"
        text = re.sub(r'"ProjectDirectories":\s*\[[^\]]*\]', '"ProjectDirectories": []', read_text(pf))
        put(pf, keep_workshop_ids(text, Path(publish) / f"{name}.vrgproj"))
        for d in [d for n in (".cache", "Build") for d in (fresh / "Assets").glob(f"**/FMODProject/{n}")]:
            remove(d)   # (FMOD Studio's working files, left there by the build)
        mirror(fresh, publish, exclude_dirs=SDK_OWNED)   # (the editor's own files left as they are)
        remove(fresh)
        if (project / "Scripts").exists():   # (the game compiles them from the mod's folder with -loadScripts)
            mirror(project / "Scripts", Path(publish) / "Scripts", exclude_ext=(".meta",))
        print(f"published to {publish}")
        import check_values   # (numbers the game would quietly change as it loads them)
        code = code or check_values.check([Path(publish) / "Content"])
        import check_prefabs   # (prefabs without a part for each component: the game refuses the whole mod)
        code = code or check_prefabs.check([Path(publish) / "Assets"], sdk, sources=[project / "Assets"])
        import check_refs   # (a definition naming one that isn't there: the game refuses the whole mod)
        code = code or check_refs.check([Path(publish) / "Assets"], sdk)
        # (no guide or sound credits in the release: ModHUB uploads only Assets, Content, the project and
        # thumb.jpg; the credits are in assets/sounds/CREDITS.txt)

    keys = ("error", "warn", "problem", "fail", "exception", "Exiting")
    lines = []
    for f in (log, Path(str(log) + ".err")):
        if f.exists():
            lines += [l for l in read_text(f).splitlines() if "loose metafile" not in l and any(k in l for k in keys)]
    for l in lines[:60]:
        print(l)
    print(f"content builder exit code {code} (log: {log})")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", help="the mod project's folder (its .vrgproj, Assets, Scripts)")
    ap.add_argument("--publish", help="copy the finished mod here (content caches and scripts)")
    ap.add_argument("--sdk", help="the Space Engineers 2 Mod SDK's folder (default: found through Steam)")
    ap.add_argument("--game", help="Space Engineers 2's folder (default: found through Steam)")
    a = ap.parse_args()
    return build(Path(a.project), a.publish, a.sdk, a.game)


if __name__ == "__main__":
    run_main(main)
