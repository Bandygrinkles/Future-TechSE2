"""The Plasma Cannon's round, without scripts (the user: "slower firing, like an auto cannon at 1 shot per second
with small explosions ... plasma orbs"): an orb that flies and explodes where it strikes, the game's own rocket copied.

- The round is the rocket's (a simulated projectile: the server flies it, its model's collision swept ahead of it each tick; it
  takes the shooter's own speed with it), without its integrity: it stops at the first thing it touches and explodes there,
  once (a round with integrity bores on); a block's direct hit is then the Block entry of
  its damage table. At the end of its range it explodes too.
- What flies is the rocket's entity: its prefabs copied, with the orb's own model (forge_plasma_orb.py: the game makes no round
  without a collision) and its cruising effect the orb's (laserfx.plasma_effects), silent. (the user: the orbs
  "should be able to be targeted and shot by point defense turrets as well without script") it keeps what makes turrets shoot
  rockets down, as the rocket has it: a priority target, something a shot can hit (it then explodes where it is), and its
  owner (the shooter's grid's: TargetingGridComponent.IsEligibleTarget takes an owned one only when hostile, so a ship's own
  turrets leave its rounds alone). Every hostile turret in reach tries for them first, as for rockets. The CIWS's tracers
  leave it out (targetable=False).
- Its explosion is the rocket's, smaller. How one looks and sounds goes by its material's group and the group of what it
  struck (the game's explosion effects table): a material and a group of its own, with every group the game knows, so it is
  always the green one (a pair the table hasn't got plays the game's orange fireball). Its sound is the mod's own: the
  game keeps 31 of each explosion sound alive, and an explosion's sound from one of its own pooled events (the rocket's
  ExpMetalMetal) is never given back (pooled instances are made without the callback that frees them), so 31 orbs left every
  explosion in the game silent (the log: "ExpMetalMetal was created 31 times").
"""
import json
from pathlib import Path

from fttools import Fail, read_json, read_text, swap
from turretbase import added, override, type_of

ROCKET_FOLDER = "CharacterTools/RocketLauncher"
ROCKET_ROUND = "e080664d-8ad4-4c2a-ace0-6ce53dc503c1"       # Templates/BaseDefinitions/Projecticles/ProjectileRocketLauncher
ROCKET_BLAST = "0c9bc035-c704-4793-b8d1-69f005423604"       # System/Explosions/RocketExplosion
ROCKET_MATERIAL = "cb3c95ed-3d47-4cf7-bd3a-4c845a8a809a"    # System/Explosions/ProjectileMaterial
ROCKET_GROUP = "f57ef8c5-6cd0-418a-91e2-56b7f2cc15e1"       # its ProjectileMaterialGroup
ROCKET_MODEL = "fe873170-ec69-40bb-a56c-40d89047ab76"
BLOCK_DAMAGE = "235c92de-c788-46f2-aab0-972b2e305115"       # System/DamageTypes/Block
REACH_MAX = 15.0   # m: the farthest any shot's blast reaches (radius x blast wave; write_blast)
# m: blasts given their own reach (radius x blast wave), by stem (the user: "change the dual-heavy and plasma
# artillery to have 10m explosion radius; put the super heavy back to 30m, the battleship gun to 25m and the cruiser gun
# back to 20m"); later that day 8 m and the 155 mm shell (Fixed Artillery Cannon, 15m Artillery Gun) 11 m (the user: "just to
# make things a bit more performance friendly when they destroy blocks"); any other is capped at REACH_MAX
# (the user's damage table: Super-Heavy 23, Battleship 20, Cruiser 17, 155 mm 9, 105 mm 7, the Heavy Photon Cell's 8;
# that afternoon the Heavy Photon Cell 5.5 and the Dual Heavy 7)
REACH = {"SuperHeavyTurretBlast": 23.0, "BattleshipTurretBlast": 20.0, "CruiserTurretBlast": 17.0, "PlasmaArtilleryBlast": 8.0,
         "DualHeavyAutocannonCell": 7.0, "ArtilleryShellBlast": 9.0, "ArtilleryShell105Blast": 7.0, "HeavyPhotonOrbBurst": 5.5}


def set_reach(bv: dict, reach: float):
    """A blast's reach (its radius times its blast wave) made this many m: the radius kept if it fits, else made the reach."""
    bv["ExplosionRadius"] = min(bv["ExplosionRadius"], reach)
    bv["BlastWaveCoefficient"] = round(reach / bv["ExplosionRadius"], 4)
PIECES = {   # the rocket's entity: (its file, ours): its id
    ("RocketLauncherProjectile.partialdef", "PlasmaOrbRound.partialdef"): "98250fb5-965d-4007-ad16-6164c555d46a",
    ("RocketLauncherProjectile_Server.partialdef", "PlasmaOrbRound_Server.partialdef"): "ef5ceda3-1b20-4aac-b3b4-83456ff6f6be",
    ("RocketLauncherProjectile_ServerComposition.partialdef", "PlasmaOrbRound_ServerComposition.partialdef"): "598494cb-071f-464d-b9b5-58a6adde2c40",
    ("RocketLauncherProjectile_Client.partialdef", "PlasmaOrbRound_Client.partialdef"): "70d50774-dc6a-4e4c-82ea-e40a786d8548",
    ("RocketLauncherProjectile_ClientComposition.partialdef", "PlasmaOrbRound_ClientComposition.partialdef"): "c7a7c348-9d57-41f9-80c4-7316b1ecd5aa",
    ("RocketLauncherProjectile_ModelComponentDefinition.partialdef", "PlasmaOrbRound_ModelComponentDefinition.partialdef"): "67d86cf3-1ca8-4ab7-bf44-5c447164bb75",
    ("RocketLauncherProjectile_Client_RocketEffectComponentDefinition.def", "PlasmaOrbRound_RocketEffectComponentDefinition.def"): "3afe9020-b8f4-4e8d-afd6-4f4902d5765a",
}
# what turrets shoot rockets down by (a target of theirs, something that can be hit): left out of untargetable rounds; its
# sound: always left out
TARGET = {"PriorityTargetComponent": "da55fea3-6de9-4bb1-b724-aaec65d55918", "ProjectileHitReceiverComponent": "9cfc5e24-513a-4f47-ba3b-8ba45969b8d3"}
SOUND = {"LoopingAudioComponent": "b3be3fba-f743-471e-b25a-cfe61cb139e1"}
KEPT = {"ServerComposition": {"OwnershipComponent"}, "ClientComposition": {"RocketEffectComponent", "SpatialAudioComponent", "OwnershipComponent"}}


def without(listing: dict, keys):
    """A partial definition's list (its keys in order, what it changes by their place) without some of its keys."""
    if not listing.get("$DeltaEncoded") or listing.get("Removed"):
        raise Fail("the game's rocket isn't written as it was (its components)")
    for k in keys:
        if k in listing["Keys"]:
            at = listing["Keys"].index(k)
            listing["Keys"].pop(at)
            listing["Changed"] = [dict(c, Index=c["Index"] - (c["Index"] > at)) for c in listing["Changed"] if c["Index"] != at]


BODY = "f1ac175f-b01a-4b31-8120-6d1bd3f246b2"   # the round's physics body (ModelPhysicsEntityComponent: the projectile template's)
BODY_TAGS = ("RigidBodyComponent", "PhysicsColliderProvider", "PhysicsMotionProvider")


def write_orb(vanilla: Path, put_def, S, model: str, effect: str, stem: str = "PlasmaOrbRound", body: bool = True,
              targetable: bool = True) -> str:
    """The entity that flies: the rocket's, with our model and effect (its files <stem>*). Returns its prefab's id (the
    server's). body False: no physics body (the Laser CIWS: a turret checks its sight of its target with a ray
    that stops at any body, so its own rounds on the line kept dropping its target. The round's flight and hits don't use
    the body (the projectile system sweeps its model's collision), and nothing else on it needs one: decompiled).
    targetable False: turrets can't target it or shoot it down (the rocket's priority target and hit receiver left out); a
    targetable round needs its body (a shot finds it by it)."""
    if targetable and not body:
        raise Fail(f"{stem}: a round turrets can shoot down needs its body")
    left_out = {**SOUND, **({} if targetable else TARGET)}
    kept = {part: names | ({"PriorityTargetComponent", "ProjectileHitReceiverComponent"} if targetable else set()) for part, names in KEPT.items()}
    mapping = {guid: S("orb:" + ours.replace("PlasmaOrbRound", stem)) for (_, ours), guid in PIECES.items()}
    mapping[ROCKET_MODEL] = model
    for (src, ours), guid in PIECES.items():
        ours = ours.replace("PlasmaOrbRound", stem)
        raw = read_text(vanilla / ROCKET_FOLDER / src)
        if guid not in raw:
            raise Fail(f"the game's rocket isn't as it was ({src})")
        doc = json.loads(swap(raw, mapping))
        v = doc["$Value"]
        m = v.get("Manipulator") or v
        if "_entity" in m:
            without(m["_entity"]["ObjectBuilders"], left_out.values())
            if not body:
                without(m["_entity"]["ObjectBuilders"], [BODY])
                m["_entity"]["ObjectBuilders"]["Removed"] = [BODY]   # (its template's: taken away, not just unlisted)
        if "Components" in m:
            slots = m["TagSlots"]
            slots["ModifiedKeys"] = [k for k in slots["ModifiedKeys"] if k["$Value"] not in left_out.values()]
            want = next(names for part, names in kept.items() if part in ours)
            if {k["$Key"] for k in slots["ModifiedKeys"]} != want:
                raise Fail(f"the game's rocket has other parts than it had ({src})")
            without(m["Components"], left_out.values())
            if not body:
                if BODY not in m["Components"]["Keys"]:
                    raise Fail(f"the game's rocket's physics body isn't where it was ({src})")
                without(m["Components"], [BODY])
                m["Components"]["Removed"] = [BODY]
                slots["RemovedKeys"] = sorted(set(slots.get("RemovedKeys") or []) | set(BODY_TAGS))
        if "Dummies" in m:
            m.pop("Dummies")   # (where the rocket's exhaust is: the orb's effect is where it is)
        if "CruisingEffect" in m:
            if set(m) != {"Guid", "LaunchEffect", "CruisingEffect"}:
                raise Fail(f"the game's rocket's effects aren't as they were ({src})")
            m.update({"LaunchEffect": {"ParticleEffect": None, "Dummy": None, "Scale": 1}, "CruisingEffect": {"ParticleEffect": effect, "Dummy": None, "Scale": 1}})
        left = [k for k in left_out.values() if k in json.dumps(doc)]
        if left:
            raise Fail(f"{ours} still has what it was to leave out: {left}")
        put_def(ours, doc, mapping[guid])
    return mapping["ef5ceda3-1b20-4aac-b3b4-83456ff6f6be"]


def write_blast(vanilla: Path, put_def, S, effect: str, radius: float, block: float, hardness: int, sound: str, stem: str = "PlasmaBlast",
                group_name: str = "LaserPlasmaMaterialGroup", decal: bool = True, wave: float = None) -> str:
    """Its explosion: the rocket's, this big, this much damage to a block (and as much less to everything else; 0: none, nor
    any push), drawn with our effect and our sound whatever it strikes (its files <stem>_*; decal: the rocket's scorch;
    wave: its push's reach, times the radius). Returns the explosion's id."""
    effects, explosions = vanilla / "System" / "Configurations" / "Effects", vanilla / "System" / "Explosions"
    table = read_json(effects / "ExplosionEffectsConfiguration.def")
    groups = {read_json(f)["$Value"]["Guid"] for f in (effects / "MaterialGroups").glob("*.def")}
    groups |= {e["$Key"][k] for e in table["$Value"]["MaterialEffectList"] for k in ("MaterialA", "MaterialB")}
    groups |= set(read_json(vanilla / ROCKET_FOLDER / "ProjectileRocketLauncher_ProjectileVisualsDefinition.def")["$Value"]["ImpactMaterialEffectList"])
    looks = {}
    for f in (effects / "AudioVisualEffects").glob("*.def"):
        d = read_json(f)
        looks[d["$Value"]["Guid"]] = d
    of_rocket = {e["$Key"]["MaterialB"]: e["$Value"] for e in table["$Value"]["MaterialEffectList"] if e["$Key"]["MaterialA"] == ROCKET_GROUP}
    if not of_rocket or ROCKET_GROUP not in groups or not set(of_rocket.values()) <= set(looks):
        raise Fail("the game's explosion effects table isn't as it was (its rocket's entries)")
    used = {}
    for group in sorted(groups):
        look = of_rocket.get(group) or of_rocket[ROCKET_GROUP]
        if look not in used:
            d = json.loads(json.dumps(looks[look]))
            used[look] = S(f"blast:look:{look}")
            d["$Value"].update({"Guid": used[look], "ParticleEffectDefinition": effect, "AudioEffect": sound})
            put_def(f"{stem}_AudioVisualEffect{len(used)}.def", d, used[look])
    material = read_json(explosions / "ProjectileMaterial.def")
    group = read_json(effects / "MaterialGroups" / "ProjectileMaterialGroup.def")
    blast = read_json(explosions / "RocketExplosion.def")
    for d, guid, what in ((material, ROCKET_MATERIAL, "material"), (group, ROCKET_GROUP, "material group"), (blast, ROCKET_BLAST, "explosion")):
        if d["$Value"]["Guid"] != guid:
            raise Fail(f"the game's rocket's {what} isn't where it was")
    material["$Value"]["Guid"] = S("blast:Material")
    put_def(f"{stem}_PhysicsMaterial.def", material, S("blast:Material"))
    group["$Value"].update({"Guid": S("blast:Group"), "Name": group_name,
                            "PhysicsMaterials": [{"Key": S("blast:group:material"), "Value": S("blast:Material")}]})
    put_def(f"{stem}_MaterialGroup.def", group, S("blast:Group"))
    own = S("blast:Group")
    pairs = [({"MaterialA": own, "MaterialB": g}, used[of_rocket.get(g) or of_rocket[ROCKET_GROUP]]) for g in sorted(groups)]
    pairs.append(({"MaterialA": own, "MaterialB": own}, used[of_rocket[ROCKET_GROUP]]))
    put_def(f"{stem}_ExplosionEffects_Override.partialdef", override(table["$Value"]["Guid"], type_of(table), {"MaterialEffectList": added(pairs)}),
            S("override:explosion-effects"))
    damage = blast["$Value"]["DamageTypeToDamage"]
    k = block / damage[BLOCK_DAMAGE]
    blast["$Value"].update({"Guid": S("blast:Explosion"), "CollisionMaterial": S("blast:Material"), "ExplosionRadius": radius,
                            "MaximumVoxelHardnessAffected": hardness, "DamageTypeToDamage": {t: round(d * k, 2) for t, d in damage.items()}})
    if not decal:
        blast["$Value"]["ExplosionDecal"] = None
    if wave is not None:
        blast["$Value"]["BlastWaveCoefficient"] = wave
    # a blast reaches its radius times its blast wave; capped at REACH_MAX (the user, after turrets' shells
    # stuttered the game: "Cap reach at 15 m"; the Super-Heavy's reached 45 m, a large warhead's every shot). The burst's
    # look is drawn at no more than 5 m whatever the radius, so only the area it damages shrinks.
    bv = blast["$Value"]
    if stem in REACH:
        set_reach(bv, REACH[stem])
    elif bv["ExplosionRadius"] * bv.get("BlastWaveCoefficient", 1.0) > REACH_MAX:
        set_reach(bv, REACH_MAX)
    put_def(f"{stem}_ExplosionDefinition.def", blast, S("blast:Explosion"))
    return S("blast:Explosion")


def write_round(vanilla: Path, put_def, guid: str, prefab: str, blast: str, icons: dict, speed: float, reach: float, block: float, hardness: int,
                file: str = "PlasmaCell_ProjectileDefinition.def", damage: dict = None, impulse: float = None, extra: dict = None):
    """The round itself: the rocket's, at this speed (its push the rocket's, or impulse), to this reach, a direct hit this
    much damage to a block (damage: its whole table instead); extra: more of its values."""
    rnd = read_json(vanilla / "Templates" / "BaseDefinitions" / "Projecticles" / "ProjectileRocketLauncher.def")
    rv = rnd["$Value"]
    if rv["Guid"] != ROCKET_ROUND or rv["ExplosionDefinition"] != ROCKET_BLAST or not rv["Integrity"] > 0 or "ProjectilePrefab" not in rv:
        raise Fail("the game's rocket isn't as it was (Templates/BaseDefinitions/Projecticles/ProjectileRocketLauncher.def)")
    if read_json(vanilla / "System" / "DamageTypes" / "Block.def")["$Value"]["Guid"] != BLOCK_DAMAGE:
        raise Fail("the game's Block damage type isn't as it was (System/DamageTypes/Block.def)")
    mass = round(impulse / speed, 5) if impulse else round(rv["Mass"] * rv["Velocity"] / speed, 4)
    rv.update({"Guid": guid, **icons, "Range": reach, "Velocity": speed, "Mass": mass, "Visuals": None,
               "ProjectilePrefab": prefab, "ExplosionDefinition": blast, "Integrity": 0, "MaximumVoxelHardnessAffected": hardness,
               "DamageTypeToDamage": dict(damage) if damage else dict(rv["DamageTypeToDamage"], **{BLOCK_DAMAGE: block})})
    rv.update(extra or {})
    put_def(file, rnd, guid)
