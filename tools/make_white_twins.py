#!/usr/bin/env python3
"""White twins of the weapons' shot effects: white copies a shot can be recoloured with, in its turret's light
menu colour (a coloured effect can't be recoloured by a tint, only darkened). The game itself plays the originals, so
every shot keeps its own colours.

- Which: every particle effect and effect set named (at any depth) by the definitions of a block with a light menu (every
  asset folder whose definitions have a LightComponent: the turrets, the fixed guns, the Laser Cannon, the warhead, the
  ship welder), their rounds, hits, muzzles and blasts. Followed through.def and.partialdef files alike (the
  user: "make sure there is white twins for all the weapons effects": a flying round's effects are named from its
  .partialdef composition, which the .def-only walk missed: the 5 m plasma guns' Large Plasma Orb, the photon orbs in
  flight). A round's prefab binding names its server and client prefabs but nothing names it (the game finds it from
  the server side), so a binding is followed from any id it names that the walk reaches; and a blast's effect is picked by
  its material in the game's explosion effects list (our overrides of it), so an entry is followed from its materials,
  and a material group from the physics materials it names.
- A twin: the effect copied, its emitters and lights copied and whitened at their own brightness (turretbase.neon white),
  every id a fixed derivative of the original's: MD5("white:" + the original's id, lower case), as .NET's
  new Guid(MD5 bytes). An effect set's twin names its effects' twins.
- Written to sdkmod/LASER/Assets/WhiteTwins/<the original's folder> (rewritten whole each run): two weapons may name
  their effects alike (the Photon and Heavy Photon Autocannons' PhotonOrb), so one folder would let one overwrite the other.

    python tools/make_white_twins.py [--sdk <Mod SDK>]
"""
import argparse
import copy
import hashlib
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import ROOT, Fail, find_sdk, meta, put, read_text, run_main, stable_id, to_json  # noqa: E402
from turretbase import neon  # noqa: E402

ASSETS = ROOT / "sdkmod" / "LASER" / "Assets"
OUT = ASSETS / "WhiteTwins"
GUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
EFFECT = "ParticleEffectDefinitionObjectBuilder"
SET = "ParticleEffectSetDefinitionObjectBuilder"
PARTS = ("ParticleEmitterDefinitionObjectBuilder", "ParticleLightDefinitionObjectBuilder")


def white_id(g: str) -> str:
    """A twin's id: .NET new Guid(MD5(UTF-8 "white:" + id))."""
    return str(uuid.UUID(bytes_le=hashlib.md5(("white:" + g.lower()).encode("utf-8")).digest()))


def definitions(folder: Path):
    """Its definition files (.def and .partialdef), at any depth."""
    return [f for f in folder.rglob("*") if f.suffix in (".def", ".partialdef") and f.is_file()]


def light_menu_folders() -> list:
    """The asset folders of blocks with a light menu (a LightComponent in their definitions)."""
    return sorted(d.name for d in ASSETS.iterdir() if d.is_dir() and d != OUT
                  and any("LightComponent" in read_text(f) for f in definitions(d)))


def index(folder: Path, skip: Path = None) -> dict:
    """Every definition under a folder by its id: (file, its JSON text)."""
    found = {}
    for f in definitions(folder):
        if skip and skip in f.parents:
            continue
        t = read_text(f)
        m = re.search(r'"Guid"\s*:\s*"([0-9a-f-]{36})"', t)
        if m:
            found[m.group(1)] = (f, t)
    return found


def kind(text: str) -> str:
    m = re.search(r'"\$Type"\s*:\s*"[^"]*?([A-Za-z]+ObjectBuilder)"', text)
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    ours = index(ASSETS, skip=OUT)
    vanilla = None   # (read when an effect names one of the game's emitters)

    # the effects and sets the weapons' definitions name, followed through every definition they name
    todo = []
    weapons = light_menu_folders()
    for w in weapons:
        for f in definitions(ASSETS / w):
            todo += GUID.findall(read_text(f))
    back = {}   # (links nothing names forwards: an id -> what to follow from it)
    for g, (f, t) in ours.items():
        if "PrefabBindingDefinition" in t or "MaterialEffectGroup" in kind(t):   # (a round's prefab binding, from the
            #   prefabs it binds; a blast's material group, from the physics material its explosion names)
            for n in GUID.findall(t):
                if n != g:
                    back.setdefault(n, []).append(g)
    for f in definitions(ASSETS):   # (an explosion effects list entry, from its materials)
        if OUT in f.parents or "MaterialEffectList" not in (t := read_text(f)):
            continue
        for entry in json.loads(t)["$Value"].get("Manipulator", {}).get("MaterialEffectList", {}).get("ModifiedKeys", []):
            key, value = entry.get("$Key"), entry.get("$Value")
            if isinstance(key, dict) and isinstance(value, str):
                for m in ("MaterialA", "MaterialB"):
                    if isinstance(key.get(m), str):
                        back.setdefault(key[m], []).append(value)
    seen, effects, sets = set(), set(), set()
    while todo:
        g = todo.pop()
        if g in seen or g not in ours:
            continue
        seen.add(g)
        todo += back.get(g, [])
        k = kind(ours[g][1])
        if k == EFFECT:
            effects.add(g)
        elif k == SET:
            sets.add(g)
        if k in PARTS:
            continue   # (an emitter or light: twinned with its effect)
        todo += GUID.findall(ours[g][1])

    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    meta(OUT, stable_id("white-twins:folder"))
    written = 0
    taken = {}

    def out(src: Path, own: bool, g: str) -> Path:
        """Where a twin goes: a folder per original folder (the game's: Vanilla_<its folder>)."""
        sub = src.parent.name if own else "Vanilla_" + src.parent.name
        d = OUT / sub
        if not d.exists():
            d.mkdir()
            meta(d, stable_id("white-twins:folder:" + sub))
        f = d / f"{src.stem}_White{src.suffix}"
        if taken.setdefault(f, g) != g:
            raise Fail(f"two white twins would share {f.relative_to(OUT)}")
        return f

    def part(g: str) -> str:
        """A twin of an emitter or light (ours or the game's): written, its id."""
        nonlocal vanilla, written
        src = ours.get(g)
        own = src is not None
        if src is None:
            if vanilla is None:
                vanilla = index(sdk / "GameData" / "Vanilla" / "Assets")
            src = vanilla.get(g)
        if src is None:
            return g   # (not found: the original kept)
        doc = json.loads(src[1])
        if kind(src[1]) not in PARTS:
            return g
        w = white_id(g)
        doc["$Value"]["Guid"] = w
        neon(doc, white=True)
        f = out(src[0], own, g)
        put(f, to_json(doc))
        meta(f, w)
        written += 1
        return w

    for g in sorted(effects):
        f, text = ours[g]
        doc = json.loads(text)
        v = doc["$Value"]
        v["Guid"] = white_id(g)
        for e in v.get("ParticleEmitters") or []:
            e["Value"]["Definition"] = part(e["Value"]["Definition"])
            e["Key"] = white_id(e["Key"])   # (its slot's key: unique in the effect, as the original's; the same emitter may fill two)
        lights = v.get("ParticleLight")
        if isinstance(lights, list):
            for i, l in enumerate(lights):
                if isinstance(l, str) and GUID.fullmatch(l):
                    lights[i] = part(l)
                elif isinstance(l, dict):
                    for k in ("Definition", "Value"):
                        if isinstance(l.get(k), str) and GUID.fullmatch(l[k]):
                            l[k] = part(l[k])
        neon(doc, white=True)   # (any colour on the effect itself)
        o = out(f, True, g)
        put(o, to_json(doc))
        meta(o, v["Guid"])
        written += 1
    for g in sorted(sets):
        f, text = ours[g]
        # its effects' ids for their twins'; its own id for its twin's
        twin = GUID.sub(lambda m: white_id(m.group(0)) if m.group(0) in effects or m.group(0) == g else m.group(0), text)
        o = out(f, True, g)
        put(o, twin)
        meta(o, white_id(g))
        written += 1
    print(f"white twins: {len(effects)} effects and {len(sets)} sets of the shots of {len(weapons)} light-menu blocks "
          f"({', '.join(weapons)}), {written} files in {OUT}")


if __name__ == "__main__":
    run_main(main)
