#!/usr/bin/env python3
"""Checks every prefab a mod defines against its composition, as the game's definition validation does: a prefab's entity
needs one object builder for each component of its composition (the same keys; their order may differ). Otherwise the game
logs "Mismatch in Entity parts OBs:.. IDs:.." and refuses the mod's whole definition set: no world with the mod opens
(L.A.S.E.R's grinder v2). The SDK's builder doesn't check it.

Keyed lists are followed down their "Copy" chains the game's way: a delta's Keys in order (those its base has, not removed,
or it inserts; others are dropped), then its base's keys it neither lists nor removes. Bases are looked up among the mod's own definitions and the game's (the Mod SDK's Vanilla assets).

It also checks that every block model definition (BlockModelComponentDefinition: a block's, or a part drawn in its paint)
names one of the mod's models with a collision shape: without one the game refuses the whole mod too ("BlockModel is
missing any collider", L.A.S.E.R's paintable glow), and that every dummy it writes names a piece of its fractured
model (its FBX's Group values) or none: another model's piece names refuse the whole mod too ("Unrecognized value 'Fracture_04'",
the Material Synthesizer's Smelter dummies).

    python tools/check_prefabs.py <a mod's Assets folder>... [--sdk <Mod SDK folder>]
Exit code 4 if any prefab doesn't match, a block model has no collision shape or a dummy names a piece its model hasn't.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from modtools import Fail, find_sdk, run_main, tool_cache  # noqa: E402
except ImportError:
    from fttools import Fail, find_sdk, run_main, tool_cache  # noqa: E402

GUID = re.compile(r'"Guid":\s*"([0-9a-f-]{36})"')


def index(folders, cache=None):
    """guid -> file, for every definition under the folders (a definition's own Guid: its first)."""
    out = {}
    if cache and cache.exists():
        out.update(json.loads(cache.read_text(encoding="utf-8")))
        return out
    for folder in folders:
        for f in list(Path(folder).rglob("*.def")) + list(Path(folder).rglob("*.partialdef")):
            try:
                text = f.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                continue
            m = GUID.search(text)
            if m:
                out.setdefault(m.group(1), str(f))
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(out), encoding="utf-8")
    return out


class Defs:
    def __init__(self, mod, vanilla):
        self.mod, self.vanilla, self.docs = mod, vanilla, {}

    def get(self, guid):
        if guid not in self.docs:
            f = self.mod.get(guid) or self.vanilla.get(guid)
            if not f:
                self.docs[guid] = None
            else:
                v = json.loads(Path(f).read_text(encoding="utf-8-sig"))["$Value"]
                self.docs[guid] = (f, v, v.get("Manipulator", v) if v.get("PartialDefinitionKind") else v)
        return self.docs[guid]

    def base(self, guid):
        d = self.get(guid)
        if not d:
            return None
        f, v, m = d
        return v.get("BaseDefinition") if v.get("PartialDefinitionKind") == "Copy" else None

    def field(self, guid, path):
        """A field's value down the Copy chain (the nearest definition that sets it)."""
        while guid:
            d = self.get(guid)
            if not d:
                return None
            node = d[2]
            for p in path:
                node = node.get(p) if isinstance(node, dict) else None
            if node is not None:
                return node
            guid = self.base(guid)
        return None

    def keys(self, guid, path):
        """A keyed list's final keys down the Copy chain."""
        d = self.get(guid)
        if not d:
            raise Fail(f"definition {guid} not found (a base of the mod's)")
        node = d[2]
        for p in path:
            node = node.get(p) if isinstance(node, dict) else None
        base = self.base(guid)
        if isinstance(node, list):
            return [e.get("Key", e.get("$Key")) for e in node]
        have = self.keys(base, path) if base else []
        if not isinstance(node, dict) or not node.get("$DeltaEncoded"):
            return have
        listed = list(node.get("Keys", []))
        removed = set(node.get("Removed", []))
        inserted = {listed[c["Index"]] for c in node.get("Changed", []) if c.get("Kind") == "Insert" and c.get("Index", -1) < len(listed)}
        kept = set(have) - removed
        # (a listed key is there if its base has it, not removed, or the delta inserts it; one with neither is dropped)
        return [k for k in listed if k in inserted or k in kept] + [k for k in have if k not in listed and k not in removed]


def model_files(folder):
    """asset id -> .model file, for the mod's own models (their metas carry the id)."""
    out = {}
    for m in Path(folder).rglob("*.model.meta"):
        try:
            out[json.loads(m.read_text(encoding="utf-8-sig"))["$Value"]["AssetID"]] = m.with_suffix("")
        except (OSError, ValueError, KeyError):
            continue
    return out


def gltf_files(folder):
    """asset id -> .gltf file (its meta carries the id; the file itself may be only in the source project)."""
    out = {}
    for m in Path(folder).rglob("*.gltf.meta"):
        try:
            out[json.loads(m.read_text(encoding="utf-8-sig"))["$Value"]["AssetID"]] = m.with_suffix("")
        except (OSError, ValueError, KeyError):
            continue
    return out


def fbx_groups(fbx):
    """The fracture pieces of an FBX the mod's forges wrote: its objects' "Group" string properties (binary FBX: a P record
    "Group", "KString", "", "A+U", the value)."""
    b = Path(fbx).read_bytes()
    out, tag = set(), b"\x05\x00\x00\x00GroupS\x07\x00\x00\x00KString"
    i = b.find(tag)
    while i >= 0:
        j = i + len(tag)
        vals = []
        for _ in range(3):   # ("", "A+U", the value: each 'S', its length, its bytes)
            if b[j:j + 1] != b"S":
                break
            n = int.from_bytes(b[j + 1:j + 5], "little")
            vals.append(b[j + 5:j + 5 + n])
            j += 5 + n
        if len(vals) == 3 and vals[2]:
            out.add(vals[2].decode("utf-8", "replace"))
        i = b.find(tag, j)
    return out


def written_dummies(doc):
    """(name, its SupportingFracture's Id) for every dummy a definition writes (whole lists and a delta's Changed values)."""
    out = []

    def walk(o):
        if isinstance(o, dict):
            if "SupportingFracture" in o and "Name" in o:
                sf = o["SupportingFracture"]
                out.append((o["Name"], sf.get("Id") if isinstance(sf, dict) else None))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(doc)
    return out


def is_block_model(text):
    """A block model definition (whole, or a partial copy of one)."""
    doc = json.loads(text)
    kind = doc.get("$Type", "")
    if kind.endswith("PartialDefinitionDiff"):
        kind = doc["$Value"].get("DefinitionType", "")
    return kind.split(":")[-1].endswith(".BlockModelComponentDefinition") or kind.endswith(".BlockModelComponentDefinitionObjectBuilder")


def check(assets_folders, sdk, sources=()):
    vanilla_root = Path(sdk) / "GameData" / "Vanilla" / "Assets"
    vanilla = index([vanilla_root], tool_cache() / "check_prefabs" / "vanilla_index.json")
    bad = total = bare = models_seen = wrong_pieces = split = 0
    from turretbase import cell_islands, collision_cell_set   # (a block's cells must be one island: turretbase.cell_islands)
    users = {}   # (each composite: the prefabs that name it; the game maps a composite to ONE prefab, BindingsBasedClientServerInfo:
    # two give "An item with the same key has already been added" and every world refuses to load)
    for folder in assets_folders:
        mod = index([folder])
        defs = Defs(mod, vanilla)
        models = model_files(folder)
        gltfs = gltf_files(folder)
        for guid, f in sorted(mod.items(), key=lambda kv: kv[1]):
            d = defs.get(guid)
            text = Path(f).read_text(encoding="utf-8-sig")
            if is_block_model(text):
                model = (defs.field(guid, ("Model",)) or "").replace("{G}", "")
                mf = models.get(model)
                if mf is not None:   # (the game's own models have theirs)
                    models_seen += 1
                    shapes = json.loads(mf.read_text(encoding="utf-8-sig"))["$Value"].get("CollisionShapesAsset") or {}
                    if not shapes.get("AssetReference"):
                        bare += 1
                        print(f"NO COLLIDER {Path(f).relative_to(folder)}: its model {mf.name} has no collision shape")
                    g = gltfs.get(shapes.get("AssetReference", "").replace("{G}", ""))
                    if g is not None and not g.exists():   # (published without it: the source project's)
                        g = next((Path(s) / g.relative_to(folder) for s in sources if (Path(s) / g.relative_to(folder)).exists()), g)
                    if g is not None and g.exists():
                        parts = cell_islands(collision_cell_set(g))
                        if len(parts) > 1:
                            split += 1
                            print(f"SPLIT CELLS {Path(f).relative_to(folder)}: {g.name}'s cells form {len(parts)} islands "
                                  f"({[len(p) for p in parts]}): the game splits such a block off its grid forever (a crash)")
                fm = models.get((defs.field(guid, ("FractureModel",)) or "").replace("{G}", ""))
                fbx = fm.with_suffix(".fbx") if fm is not None else None
                if fbx is not None and fbx.exists():   # (the game's own fractured models: their own pieces)
                    pieces = fbx_groups(fbx)
                    for name, piece in written_dummies(json.loads(text)):
                        if piece and piece not in pieces:
                            wrong_pieces += 1
                            print(f"WRONG PIECE {Path(f).relative_to(folder)}: dummy {name} names {piece}, not one of "
                                  f"{fbx.name}'s pieces {sorted(pieces)}")
                continue
            if "PrefabDefinition" not in text or '"_entity"' not in text:
                continue
            comp = defs.field(guid, ("_entity", "Definition"))
            if not comp or not defs.get(comp):
                continue
            total += 1
            users.setdefault(comp, []).append(str(Path(f).relative_to(folder)))
            obs = defs.keys(guid, ("_entity", "ObjectBuilders"))
            parts = defs.keys(comp, ("Components",))
            if set(obs) != set(parts) or len(obs) != len(parts):
                bad += 1
                print(f"MISMATCH {Path(f).relative_to(folder)}: OBs {len(obs)}, its composition's components {len(parts)} "
                      f"(only in the prefab: {sorted(set(obs) - set(parts))}; only in the composition: {sorted(set(parts) - set(obs))})")
    shared = {c: fs for c, fs in users.items() if len(fs) > 1}
    for c, fs in sorted(shared.items()):
        print(f"SHARED COMPOSITE {c}: named by {len(fs)} prefabs {fs} (the game maps a composite to one prefab: no world loads)")
    print(f"CHECK_PREFABS {total} prefabs, {bad} not matching their compositions; {models_seen} block models, {bare} without a collision shape, "
          f"{wrong_pieces} dummies naming a piece their fractured model hasn't, {len(shared)} composites named by more than one prefab, "
          f"{split} with their cells in more than one island")
    return 4 if bad or bare or wrong_pieces or shared or split else 0


def main():
    args = sys.argv[1:]
    sdk = None
    if "--sdk" in args:
        i = args.index("--sdk")
        sdk = args[i + 1]
        del args[i:i + 2]
    if not args:
        raise Fail(__doc__)
    sdk = find_sdk(sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    return check(args, sdk)


if __name__ == "__main__":
    run_main(main)
