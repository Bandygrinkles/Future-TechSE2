"""Turrets with no idle hum (the user: with many turrets placed "I stopped being able to hear anything at all").

The game's turrets hum while powered in two places:
- the turret audio (AutoTargetingAudioDefinition OnIdleAudio/OnAlignAudio): turretbase.quiet_turret_audio blanks those;
- the block effects (BlockEffectsComponentDefinition OnUseAudio): the Interior Turret's plays InteriorTurretIdle, the Rocket
  Turret's Turret250lIdle.
Both events are FMOD priority 4 with no voice cap. FMOD gives real channels by priority first, so a field of turrets (even
far off and unheard) took every channel from the footsteps, the jetpack and everything else.

This writes quiet copies of the two block-effects definitions (sdkmod/LASER/Assets/QuietTurret, OnUseAudio empty) and
points a make's copies at them. Standard library only: the Tesla Coil's tools (their own module copies) load it by path.
"""
import json
from pathlib import Path

GAME = {   # the game's turret block effects: (file under Vanilla/Assets, our copy's stem)
    "a549e269-96a4-4f76-bbfd-28c567ced299": ("Blocks/InteriorTurret/150/InteriorTurret150_Weapons(Hitscan)_BlockEffectsComponentDefinition.partialdef",
                                             "QuietInteriorTurret_BlockEffects"),
    "f77d3447-153d-40e4-be91-ad5089e48008": ("Blocks/RocketTurret/250/RocketTurret250_Weapons(Hitscan)_BlockEffectsComponentDefinition.partialdef",
                                             "QuietRocketTurret_BlockEffects"),
}


def quiet_effects(docs: dict, vanilla: Path, root: Path, put, meta, stable_id, to_json) -> int:
    """Writes the quiet copies (once a run is enough; rewriting is harmless) and swaps the game's ids for ours in every doc
    of docs {file: (doc, key)}. Returns how many docs it changed."""
    folder = Path(root) / "sdkmod" / "LASER" / "Assets" / "QuietTurret"
    folder.mkdir(parents=True, exist_ok=True)
    meta(folder, stable_id("quiet-turret:Folder"))
    ours = {}
    for guid, (rel, stem) in GAME.items():
        doc = json.loads((Path(vanilla) / rel).read_text(encoding="utf-8-sig"))
        m = doc["$Value"]["Manipulator"]
        if m.get("Guid") != guid or "OnUseAudio" not in m:
            raise SystemExit(f"quiet_turret: the game's turret block effects aren't as they were ({rel})")
        ours[guid] = stable_id("quiet-turret:" + stem)
        m["Guid"] = ours[guid]
        m["OnUseAudio"] = ""
        put(folder / f"{stem}.partialdef", to_json(doc))
        meta(folder / f"{stem}.partialdef", ours[guid])
    changed = 0
    for name, (doc, key) in list(docs.items()):
        text = json.dumps(doc)
        new = text
        for guid, mine in ours.items():
            new = new.replace(guid, mine)
        if new != text:
            docs[name] = (json.loads(new), key)
            changed += 1
    return changed
