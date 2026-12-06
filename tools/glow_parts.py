# The glowing mesh parts of forged models, as the Mod SDK names them ("{Group}-{material}", or the material's own name when
# the object has no Group): every part whose material slot is a glow (its name has "Glow" in it or starts "Emissive").
# turretbase.light_menu lists a turret's moving parts' glow in its light's swap with them (the game's swap lights
# only the block's own models).
#   blender --background --factory-startup --python tools/glow_parts.py -- <out.json> <model.fbx>...
# Writes {fbx file name: [part, ...]} to out.json.
import json
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
out, files = argv[0], argv[1:]


def glow(name):
    return "glow" in name.lower() or name.lower().startswith("emissive")


found = {}
for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    parts = set()
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        group = o.get("Group")
        for slot in o.material_slots:
            m = slot.material
            if m is None or not glow(m.name):
                continue
            name = m.name.split(".")[0]   # (Blender's ".001" copies are the same material)
            parts.add(f"{group}-{name}" if group else name)
    found[os.path.basename(f)] = sorted(parts)
with open(out, "w", encoding="utf-8") as fh:
    json.dump(found, fh, indent=1)
print("glow_parts:", {k: len(v) for k, v in found.items()})
