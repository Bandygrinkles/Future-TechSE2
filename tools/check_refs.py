#!/usr/bin/env python3
"""Checks that every definition id a mod's definitions point at exists: defined in the mod (a .meta's id or a "Guid") or
named anywhere in the game's own files (the Mod SDK's Vanilla assets). One missing id refuses the whole mod ("Cannot locate
value for definition...": the Laser CIWS's old muzzle effect Photon.def kept after its parts were deleted).

Skipped as not definition ids: list keys (Key, Keys, $Key, RemovedKeys, Removed), the animation graphs' node ids (Id,
SourceNodeId, TargetNodeId) and tag slots' values (a component's key, e.g. {"$Key": "DrillAnimatorComponent", "$Value": ...}).

    python tools/check_refs.py <a mod's Assets folder>... [--sdk <Mod SDK folder>]
Exit code 5 if any id is missing.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from modtools import find_sdk, run_main, tool_cache  # noqa: E402
except ImportError:
    from fttools import find_sdk, run_main, tool_cache  # noqa: E402

ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
TEXT = (".def", ".partialdef", ".meta", ".model", ".comptex")
SKIP = {"Key", "Keys", "$Key", "RemovedKeys", "Removed", "Guid", "$Type", "$Bundles", "Id", "SourceNodeId", "TargetNodeId"}


def vanilla_ids(root: Path) -> set:
    cache = tool_cache() / "check_refs" / "vanilla_ids.json"
    stamp = max((f.stat().st_mtime for f in root.rglob("*.meta")), default=0)
    if cache.exists():
        c = json.loads(cache.read_text(encoding="utf-8"))
        if c.get("stamp") == stamp:
            return set(c["ids"])
    ids = set()
    for f in root.rglob("*"):
        if f.is_file() and f.suffix in TEXT:
            ids.update(ID.findall(f.read_text(encoding="utf-8", errors="ignore")))
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"stamp": stamp, "ids": sorted(ids)}), encoding="utf-8")
    return ids


def check(assets_folders, sdk):
    known = vanilla_ids(Path(sdk) / "GameData" / "Vanilla" / "Assets")
    missing, refs = {}, 0
    for folder in assets_folders:
        folder = Path(folder)
        defined, docs = set(), []
        for f in folder.rglob("*"):
            if not f.is_file() or f.suffix not in TEXT:
                continue
            text = f.read_text(encoding="utf-8-sig", errors="ignore")
            if f.suffix == ".meta":
                defined.update(ID.findall(text)[:1])
                continue
            try:
                d = json.loads(text)
            except ValueError:
                continue
            docs.append((f, d))
            v = d.get("$Value") if isinstance(d, dict) else None
            for o in (v, (v or {}).get("Manipulator") if isinstance(v, dict) else None):
                if isinstance(o, dict) and isinstance(o.get("Guid"), str):
                    defined.add(o["Guid"])

        def walk(o, f, tag_slot=False):
            nonlocal refs
            if isinstance(o, dict):
                slot = "$Key" in o and "$Value" in o and isinstance(o["$Value"], str)   # (a tag slot: a component's key)
                for k, x in o.items():
                    if k not in SKIP and not (slot and k == "$Value"):
                        walk(x, f)
            elif isinstance(o, list):
                for x in o:
                    walk(x, f)
            elif isinstance(o, str):
                for g in ID.findall(o):
                    refs += 1
                    if g not in defined and g not in known:
                        missing.setdefault(g, set()).add(str(f.relative_to(folder)))
        for f, d in docs:
            walk(d, f)
    for g, where in sorted(missing.items()):
        print(f"MISSING {g}: named by {', '.join(sorted(where)[:4])}")
    print(f"CHECK_REFS {refs} ids named, {len(missing)} missing")
    return 5 if missing else 0


def main():
    args, sdk = sys.argv[1:], None
    if "--sdk" in args:
        i = args.index("--sdk")
        sdk = args[i + 1]
        del args[i:i + 2]
    sdk = find_sdk(sdk)
    if not args or not sdk:
        print(__doc__)
        return 1
    return check([Path(a) for a in args], sdk)


if __name__ == "__main__":
    run_main(main)
