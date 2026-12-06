"""Lightless copies of the mod's tank-gun turrets and fixed guns (/12-01, the user: "a copy of the 5m artillery turret
without any lights ... a placeable separate version of itself ... by cycling R" (in the same build-menu card); "keep the
oculus in the barrel as is ... make the barrel a paintable armor texture"; "fill in the regions between the chrome metal
plates with paintable armor, then ... lightless versions of the rest of the turrets that look like tank guns, as well as the
fixed guns that look like tank turrets").

write(assets, stem, name, ids) runs at the end of a block's make script, once its own files are written:
- its models' glass and glow slots (GLASSY, GLOWING, and their _Subpart copies) on its paintable armor (the material its
  own models give PaintedMetalColorable), as copies; its oculi, orbs and shells (KEEP) as they are;
- the definitions that name those models, then those that name them, ... up to the block (and those with the light menu's
  parts, and its block definition, renamed name), copied on their own ids (ids + the lit id), the light menu left out
  (unlit); the rest (ammo, effects, cost, weight, its build-menu card) shared, so it's cycled to in its card.
"""
import json

from fttools import Fail, meta, put, read_json, stable_id, to_json

GLASSY = ("WindowGlass",)
GLOWING = ("PlasmaGlow", "EmissiveWhite", "EmissiveColorable")
KEEP = ("Oculus", "_Eye", "_Orb", "_Shell")   # (models kept as they are: the oculi lit, the shots their own)
PAINT = "PaintedMetalColorable"


def unlit(o):
    """A copied definition without the light menu's parts (ftlight.graft_light: its light, toggle, render and swap in the
    compositions' components and the prefabs' object builders; their tag slots)."""
    from ftblock import LIGHT_KEY, RENDER_KEY, SWAPPER_KEY, TOGGLE_KEY
    gone = {LIGHT_KEY, RENDER_KEY, SWAPPER_KEY, TOGGLE_KEY}
    if isinstance(o, list):
        for x in o:
            unlit(x)
        return
    if not isinstance(o, dict):
        return
    keys = o.get("Keys")
    if isinstance(keys, list) and isinstance(o.get("Changed"), list):
        for k in [k for k in keys if k in gone]:
            i = o["Keys"].index(k)
            o["Keys"].pop(i)
            o["Changed"] = [(dict(c, Index=c["Index"] - (c["Index"] > i)) if "Index" in c else c) for c in o["Changed"] if c.get("Index") != i]
    slots = o.get("TagSlots")
    if isinstance(slots, dict) and isinstance(slots.get("ModifiedKeys"), list):
        slots["ModifiedKeys"] = [s for s in slots["ModifiedKeys"] if s.get("$Value") not in gone]
    for v in o.values():
        unlit(v)


def write(assets, stem, name, ids, overrides=None, models_from=None, edit=None, force=()):
    """The lightless copy of the block whose files in assets start with stem; its name; its ids' prefix (stable_id(ids +
    the lit id)). overrides: {model file: {slot: the slot whose material it takes}} besides the paint (the artillery's trims
    dark). models_from: {lit model file: another .model file in assets (a stem of its own) its copy is made from}: the
    lightless one's own shape (the railguns: a bell for their claws), kept models (oculi) copied as they are.
    edit(file, body): changes to a copied definition (by its lit file's name) after its ids are swapped (its dummies, its
    effects). force: lit definition files copied whatever they name (for edit: a weapon's effects). Returns (definitions,
    models) written."""
    from ftblock import LIGHT_KEY, RENDER_KEY, SWAPPER_KEY, TOGGLE_KEY
    lights = (LIGHT_KEY, RENDER_KEY, SWAPPER_KEY, TOGGLE_KEY)
    out = stem + "Lightless"
    for f in assets.iterdir():   # (an earlier copy's files: written again)
        if f.name.startswith(out):
            f.unlink()
    L = lambda old: stable_id(ids + old)   # noqa: E731
    named = lambda f: out + f[len(stem):]   # noqa: E731
    guid_of = lambda f: read_json(assets / (f + ".meta"))["$Value"]["AssetID"]   # noqa: E731
    mine = sorted(f.name for f in assets.iterdir() if f.name.startswith(stem) and not f.name.startswith(out)
                  and f.suffix in (".model", ".def", ".partialdef"))
    models = [f for f in mine if f.endswith(".model")]
    defs = [f for f in mine if not f.endswith(".model")]

    # its paint (the material its own models give the paintable armor), whole and in the broken models
    paint = {}
    for f in models:
        for a in read_json(assets / f)["$Value"]["MaterialAssignments"]:
            n = a["MaterialName"]
            if n in (PAINT, PAINT + "_Subpart") and ("Look" in f or n not in paint):
                paint[n] = a["MaterialReference"]
    remap, changed = {}, 0
    models_from = models_from or {}
    for f in models:
        src = models_from.get(f)
        keep = any(k in f for k in KEEP)
        if keep and not src:
            continue
        model = read_json(assets / (src or f))
        assigns = model["$Value"]["MaterialAssignments"] if not keep else []
        refs = {a["MaterialName"]: a["MaterialReference"] for a in assigns}
        moved = False
        for a in assigns:
            n = a["MaterialName"]
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n
            like = (overrides or {}).get(f, {}).get(n)
            if like:
                ref = refs.get(like) or paint.get(like)
                if not ref:
                    ref = next((r for g in models for x in read_json(assets / g)["$Value"]["MaterialAssignments"]
                                if x["MaterialName"] == like for r in [x["MaterialReference"]]), None)
            elif base in GLASSY + GLOWING:
                ref = paint.get(PAINT + ("_Subpart" if n.endswith("_Subpart") else "")) or paint.get(PAINT)
            else:
                continue
            if not ref:
                raise Fail(f"{f}: no paintable armor for its {n} (none of {stem}'s models has {PAINT})")
            a["MaterialReference"] = ref
            moved = True
        if not moved and not src:
            continue
        old = guid_of(f)
        remap[old] = L(old)
        put(assets / named(f), to_json(model))
        items = read_json(assets / ((src or f) + ".meta"))["$Value"]["InternalItems"]   # (its limits unlocked as its source's)
        unlock = next((i["Settings"] for i in items if "Settings" in i), None)
        meta(assets / named(f), remap[old], {k: {n: x for n, x in v.items() if n != "$Type"} for k, v in unlock.items()} if unlock else None)
        changed += 1

    # the definitions to copy: those naming what's copied, up to the block; those with the light menu; the block itself
    text = {f: (assets / f).read_text(encoding="utf-8") for f in defs}
    block = [f for f in defs if '"UIData"' in text[f] and '"Name"' in text[f]]
    if len(block) != 1:
        raise Fail(f"{stem}: its block definition isn't the one with a UIData name ({block})")
    copy = set(block) | {f for f in defs if any(k in text[f] for k in lights)} | set(force)
    file_of = {guid_of(f): f for f in defs}
    grow = True
    while grow:
        names = set(remap) | {guid_of(f) for f in copy}
        more = {f for f in defs if f not in copy and any(g in text[f] for g in names if g != guid_of(f))}
        # a copied prefab's own composite too: the game maps a composite to ONE prefab (BindingsBasedClientServerInfo: two
        # prefabs on one composite and no world loads)
        for f in copy:
            if '"_entity"' in text[f]:
                doc = json.loads(text[f])["$Value"]
                comp = (doc.get("Manipulator", doc).get("_entity") or {}).get("Definition")
                if comp in file_of and file_of[comp] not in copy:
                    more.add(file_of[comp])
        copy |= more
        grow = bool(more)
    for f in copy:
        remap[guid_of(f)] = L(guid_of(f))
    for f in sorted(copy):
        t = text[f]
        for old, new in remap.items():
            t = t.replace(old, new)
        doc = json.loads(t)
        body = doc["$Value"].get("Manipulator", doc["$Value"])
        unlit(body)
        if f in block:
            body["UIData"]["Name"] = name
        if edit:
            edit(f, body)
        put(assets / named(f), to_json(doc))
        meta(assets / named(f), remap[guid_of(f)])
    print(f"{name} written: {len(copy)} definitions and {changed} models of its own, in {stem}'s build-menu card")
    return len(copy), changed
