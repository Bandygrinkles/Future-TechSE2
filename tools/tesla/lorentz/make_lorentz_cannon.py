#!/usr/bin/env python3
"""Writes the Lorentz Cannon's Mod SDK content (sdkmod/LASER/Assets/LorentzCannon) next to its forged model. No scripts.

A fixed 5 m autocannon (the user: "a 5m tall fixed lorentz force auto cannon, which can fire lightning bolts in
much quicker succession in a straight line, that explode like the tesla coil bolts do"):
- underneath it the game's 5 m Rocket Launcher (its definitions copied, ids swapped): fired from the ship's controls along
  its front, its shots bent onto the crosshair as the game's fixed weapons' are (up to 30 degrees), its ammo through its
  one conveyor port, in its back (v4, the user: "only 1 port on the very back face": none underneath), its
  inventory opened round it;
- its bolts: the game's hitscan, RATE a minute out to RANGE m, each stopping at the first thing it meets and doing SCALE
  of a Tesla Coil strike (a rocket's direct hit and blast), a push, a scorch mark, a little soft terrain dug out;
- its straight bolts drawn by the game (tools/tesla/lorentz/lorentzfx.py): each shot's muzzle effect, one of a few at random,
  and its impact, which cuts the bolt off there exactly and bursts as the coil's strike does;
- four barrels round its muzzle, fired in turn as the launcher's tubes are (v2: the game takes a weapon's
  barrel dummies in the order its model lists them);
- its glow in the block's paint colour, its panels and decals not taking it (tools/tesla/paint.py, the user: "lights
  only", as L.A.S.E.R's); its sounds: the Tesla Coil's strike each shot (v2, the user: "the same projectile firing
  noise as the tesla coil"), the mod's own smaller crack where it strikes (tools/tesla/audio/make_lorentz.py);
- in each barrel's hollow an oculus, the Plasma Cannon's lit Flower of Life, spinning while it works, lit in the paint colour
  (tools/tesla/lorentz/oculi.py).
Its ammo, Lorentz Cannon Ammo: the game's gatling ammo box (its icon tinted, its cost), BOLTS bolts each, MAGAZINE boxes
loaded at once, RELOAD s to load; its recipe goes in the Gearforge's Ammo tab after the Tesla Coil's (make_tesla_gun.py
writes the tab: run it after this).

Usage:  blender --background --factory-startup --python tools/tesla/lorentz/forge_lorentz_cannon.py -- sdkmod/LASER/Assets/LorentzCannon
        python tools/tesla/lorentz/make_lorentz_cannon.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]
        python tools/tesla/make_tesla_gun.py
"""
import argparse
import colorsys
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "coil"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from modtools import ROOT, Fail, find_sdk, meta, put, read_json, read_text, run_main, stable_id, swap, to_json  # noqa: E402
from tint_icons import read_png, write_png  # noqa: E402
from turretbase import (AMMO_CONFIG, DECAL_MATERIALS, FLOATING_CONFIG, GATLING_AMMO, GATLING_RECIPE, GEARFORGE_OUT,  # noqa: E402
                        LATE, MATERIAL_SOURCES, METAL, MIN_BLOCK_MASS, PAINTED, ROCKET, added, block_space, by_guid,
                        collision_cells, mass_of, material_unlock, override, type_of, vec)
import lorentzfx  # noqa: E402
import importlib.util  # noqa: E402
sys.path.append(str(Path(__file__).resolve().parents[2]))   # (L.A.S.E.R's tools, after the Tesla tools: its turretbase needs fttools)
_tb = importlib.util.spec_from_file_location("laser_turretbase", Path(__file__).resolve().parents[2] / "turretbase.py")   # (L.A.S.E.R's
laser_turretbase = importlib.util.module_from_spec(_tb)   # turretbase, not the coil's own of that name: the 5 m tier's cost and durability)
_tb.loader.exec_module(laser_turretbase)
emplacement_fragility, tech_parts, with_parts = laser_turretbase.emplacement_fragility, laser_turretbase.tech_parts, laser_turretbase.with_parts
scale_recipe = laser_turretbase.scale_recipe
import fx  # noqa: E402
import oculi  # noqa: E402
import paint  # noqa: E402
import ftglow  # noqa: E402
sys.path.append(str(Path(__file__).resolve().parents[2]))   # (L.A.S.E.R's own tools, after the Tesla tools: the fixed guns' light menu)
from ftblock import GLOW_STRENGTH, light_range, welder_side_ports  # noqa: E402
from ftlight import LIGHT_IDS, graft_light, light_copies, lit_glow  # noqa: E402

S = lambda name: stable_id("lorentz-cannon:" + name)   # noqa: E731
NAME, AMMO_NAME = "Laser Cannon (Future Tech)", "Laser Cannon Ammo (Future Tech)" # (the Lorentz Cannon before, the
#   user: "rename the lorentz cannon to the \"Laser Cannon\"")
RANGE = 800 # m: its bolts' reach (the user: "800m"; 400 before) (lorentzfx.REACH draws them a little farther)
RATE = fx.rpm_for(10)                # bolts a minute: one every 10 ticks, 6 a second
SCALE = 0.25                         # a bolt's damage, push: this much of a Tesla Coil strike's (a rocket's hit and blast)
BOLTS = 24 # bolts an ammo box (50 before, the user: "24 shots per clip")
MAGAZINE = 1                         # boxes loaded at once
RELOAD = 30_000_000                  # ticks (100 ns): 3 s to load
CRATER = 0.9                         # m: the radius it digs in soft terrain
COST = 6                             # it costs and weighs the 5 m tier's: the game's 2.5 m Rocket Turret's parts (and mass) this many
# times, the laser weapons' tech parts on top, 3 direct rockets to stop it (the user:
#                                      "Yes, match the 5 m guns"; the 5 m Rocket Launcher's cost and weight before)
POWER = 500 # what it draws (a 5 m fixed gun's:, the user's power draws by size)
COLOUR = (0.30, 0.55, 1.0)           # its lightning's glow (the Tesla Gun's)
CORE = (0.85, 0.92, 1.0)
AMMO_HUE = 0.53                      # its ammo's icon: tinted cyan (the coil's: electric blue)
GLOW = "EmissiveColorable"           # its glow's slot (the forge's): the Tesla Gun's glow in the paint (paint.tesla_glow)
FIRE_SOUND = "event:/LASER/LaserCannonFire" # (its own: a coil strike and the Heavy's shot blended,
#                                                tools/audio/mix_laser_shot.py; the Tesla Coil's strike, CoilZap, before)
HIT_SOUND = "event:/LASER/LorentzHit"
STATIC_SUBCATEGORY = "930ce8dc-efb9-478a-bcc5-25359d9cb6f6"   # build menu: Weapons, Static (the game's fixed weapons)
LAUNCHER = "Blocks/RocketLauncher/500"
# the game's damage types
BLOCK, FLOATING_OBJECT, FLORA = ("235c92de-c788-46f2-aab0-972b2e305115", "1a83ac16-b2e3-4fa5-869f-fa1cd63b290e",
                                 "9fc2643b-1e26-4aa6-957d-e72b7292d505")
CRITICAL = {"086749bf-91d2-4089-b62e-71764eb54fc2": "a28e367b-9919-4601-99f6-d333fcbdb0ba",
            "b10eb750-79e5-4393-84d7-55a535184fa2": "798fe06a-94c8-4b50-9732-c7e957941646"}
# the 5 m Rocket Launcher's definitions the copies start from (its own ids)
V = dict(
    Binding="f655e7ec-0a1a-4921-8eb0-1ad9709ff56f", ServerPrefab="2ea3922f-f6a9-4538-9d43-1fdfb577e73a",
    ServerComp="14390e89-26e5-40aa-bca2-6d92127e1bd8", ClientPrefab="44aa7ecf-f88c-456d-9406-06b05439d644",
    ClientComp="6e87b3bf-9b7b-493b-9f4c-eac41bb5aeb5", Powerable="7ba8c315-0add-426c-974a-fb9cd7f63b19",
    BlockModel="5df13d7c-e490-4caf-9989-a9c6d9083db6", Breakable="5cb450e4-b498-43fd-adab-bc6c4c09bfd8",
    Weapon="4bcbf558-ad89-4e5c-b914-1989195fd302", Inventory="df82587f-0cae-42cd-b3bc-20dd8dbaad7d",
    Recipe="68540399-5720-4e64-a62a-7b6803812667", WeaponFx="a4649097-63f4-4e1d-a053-d6fa7605ac4c",
    Audio="3b1e2079-c250-407b-a4b5-722c03fa63fe", BlockFx="97648ae4-0ea2-4e00-941a-86e70887cc53",
    BaseModel="50293214-4131-4e60-8f9e-1541cee3669d", FracturedModel="035933e7-df2a-494a-accf-8c0487e92135",
    DeformedModel="e10f1664-8d40-4ef2-a6cb-50064b908fd2", Icon="4770db5f-b5c7-4bb3-9e71-1977b232716b",
)
COPIES = [   # (the launcher's file, ours, its own id's key)
    ("RockerLauncher500.partialdef", "LorentzCannon.partialdef", "Binding"),
    ("RockerLauncher500_Server.partialdef", "LorentzCannon_Server.partialdef", "ServerPrefab"),
    ("RockerLauncher500_ServerComposition.partialdef", "LorentzCannon_ServerComposition.partialdef", "ServerComp"),
    ("RockerLauncher500_Client.partialdef", "LorentzCannon_Client.partialdef", "ClientPrefab"),
    ("RockerLauncher500_ClientComposition.partialdef", "LorentzCannon_ClientComposition.partialdef", "ClientComp"),
    ("RockerLauncher500_RocketLauncherPowerableBlockDefinition.partialdef", "LorentzCannon_PowerableBlockDefinition.partialdef", "Powerable"),
    ("RockerLauncher500_BlockModelDefinition.partialdef", "LorentzCannon_BlockModelDefinition.partialdef", "BlockModel"),
    ("RockerLauncher500_BreakableBlockDefinition.partialdef", "LorentzCannon_BreakableBlockDefinition.partialdef", "Breakable"),
    ("RockerLauncher500_RocketTurret_ProjectileWeaponDefinition.partialdef", "LorentzCannon_ProjectileWeaponDefinition.partialdef", "Weapon"),
    ("RockerLauncher500_Rocket_InventoryDefinition.partialdef", "LorentzCannon_InventoryDefinition.partialdef", "Inventory"),
    ("RockerLauncher500_RecipeDefinition.partialdef", "LorentzCannon_RecipeDefinition.partialdef", "Recipe"),
    ("RockerLauncher500_ProjectileWeaponEffectsDefinition.partialdef", "LorentzCannon_ProjectileWeaponEffectsDefinition.partialdef", "WeaponFx"),
    ("RockerLauncher500_ProjectileWeaponAudioDefinition.partialdef", "LorentzCannon_ProjectileWeaponAudioDefinition.partialdef", "Audio"),
    ("RockerLauncher500_Weapons(Hitscan)_BlockEffectsComponentDefinition.partialdef", "LorentzCannon_BlockEffectsComponentDefinition.partialdef", "BlockFx"),
]
MODELS = {"BaseModel": ("LorentzCannon_Base", "base"), "FracturedModel": ("LorentzCannon_Fractured", "fractured"),
          "DeformedModel": ("LorentzCannon_Deformed", "deformed")}
EYE = ("LorentzCannon_Eye", "eye")   # (the oculus: a part of its own, not one of the launcher's models)
GYRO_DUMMY = ("Blocks/Gyroscopes/Gyroscopes/50/Gyroscope50_BlockModelDefinition.partialdef", "RotatingSubparts")   # (its part's dummy)


def mat_of(part):
    return part.split("-", 1)[1]


def tint_ammo(rgba):
    """The gatling ammo box's icon in cyan: its greys a cool blue, anything coloured cyan."""
    r, g, b, a = rgba
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    out = (v * 0.72, v * 0.95, min(1.0, v * 1.18)) if s < 0.15 else colorsys.hsv_to_rgb(AMMO_HUE, max(s, 0.6), min(1.0, v * 1.15))
    return tuple(round(c * 255) for c in out) + (a,)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    vanilla = sdk / "GameData" / "Vanilla" / "Assets"
    rl = vanilla / LAUNCHER
    if not (rl / "RockerLauncher500.partialdef").exists():
        raise Fail(f"the game's 5 m Rocket Launcher isn't where it was ({rl})")
    for key, file in (("Binding", "RockerLauncher500.partialdef"), ("BlockModel", "RockerLauncher500_BlockModelDefinition.partialdef"),
                      ("Weapon", "RockerLauncher500_RocketTurret_ProjectileWeaponDefinition.partialdef")):
        if read_json(rl / file)["$Value"]["Manipulator"]["Guid"] != V[key]:
            raise Fail(f"the game's 5 m Rocket Launcher isn't as it was ({file})")
    assets = ROOT / "sdkmod" / "LASER" / "Assets" / "LorentzCannon"
    layout_file = ROOT / "tools" / "tesla" / "lorentz" / "layout.json"
    if not (assets / "LorentzCannon_Base.fbx").exists() or not layout_file.exists():
        raise Fail("forge it first: blender --background --factory-startup --python tools/tesla/lorentz/forge_lorentz_cannon.py -- " + str(assets))
    lay = read_json(layout_file)
    ID = {k: S(k) for k in V}
    ID.update(Density=S("Density"), Group=S("BlockGroup"), Kind=S("BlockKind"), Folder=S("Folder"), AmmoItem=S("AmmoItem"),
              AmmoRecipe=S("AmmoRecipe"), Ammo=S("Ammo"), Projectile=S("Projectile"), AmmoIcon=S("AmmoIcon"))
    ID.update({k: S(k) for k in LIGHT_IDS})   # (its light's: the light menu)
    meta(assets, ID["Folder"])
    written = {"LorentzAmmo_Icon.png", "LorentzAmmo_Icon.png.meta"}

    def put_def(name, doc, guid):
        put(assets / name, to_json(doc))
        meta(assets / name, guid)
        written.update((name, name + ".meta"))

    # ---- the models: the forged files' metas, the .model files (the game's materials on our slots; the glow the Tesla Gun's)
    files = {}
    for f in sorted(assets.iterdir()):
        if f.suffix.lower() in (".fbx", ".gltf") or f.name == "LorentzCannon_200.png":
            files[f.name] = S(f.name)
            meta(f, files[f.name])
            written.update((f.name, f.name + ".meta"))
    # its glows in the block's paint, its panels and decals not (paint.py); the oculi's glow the Plasma Cannon's way: one
    # picture, a spot as bright as its place across it says (tools/tesla/ftglow.py), white (the paint gives its colour)
    shared = paint.write(vanilla, assets)
    # its body's lights (the user: the other 5 m fixed guns' theme, "with the light menu"): the fixed guns' own
    # lit glow (shared, the same ids), unlit while it's off, lit in the light's colour while it works (graft_light below)
    lights = lit_glow(vanilla, assets.parent / paint.SHARED,
                      tuple(stable_id("laser-light:" + k) for k in ("off:Image", "off:Texture", "off:Material", "lit:Material")))
    image, texture = S("eye-glow:Image"), S("eye-glow:Texture")
    w, h, px = ftglow.picture((1.0, 1.0, 1.0))
    write_png(assets / "LorentzEyeGlow.png", w, h, px)
    meta(assets / "LorentzEyeGlow.png", image)
    cm = read_json(vanilla / "BlockMaterials" / "EmissiveGreen" / "EmissiveGreen_cm.comptex")
    picture = next((s["Texture"] for s in cm["$Value"]["PresetModel"]["TextureSourceModels"] if s.get("Texture")), None)
    if not picture:
        raise Fail("the game's green glow isn't as it was (BlockMaterials/EmissiveGreen: its colour texture)")
    for s in cm["$Value"]["PresetModel"]["TextureSourceModels"]:
        if s.get("Texture") == picture:
            s["Texture"] = "{G}" + image
    put_def("LorentzEyeGlow_cm.comptex", cm, texture)
    ids = {GLOW: paint.tesla_glow(vanilla, assets),
           lay["eye_glow"]: paint.glow_material(vanilla, assets, "LorentzEyeGlow", S("eye-glow:Material"), texture, paint.TESLA_GLOW_EMISSIVITY)}
    written.update(("LorentzEyeGlow.png", "LorentzEyeGlow.png.meta", "LorentzEyeGlow.def", "LorentzEyeGlow.def.meta"))
    for src in MATERIAL_SOURCES + [LAUNCHER + "/Models/NonFractured/RocketLauncher500.model", "Blocks/Welder/350/Models/NonFractured/Welder350.model"]: # (the 5 m stands' welder body)
        for m in read_json(vanilla / src)["$Value"]["MaterialAssignments"]:
            ids.setdefault(m["MaterialName"], m["MaterialReference"])
    for n, ref in DECAL_MATERIALS.items():
        ids.setdefault(n, ref)
    ids.update(shared["unpainted"])
    zero = vec(0, 0, 0)
    model_ids = {}
    for key, (stem, kind) in {**MODELS, "EyeModel": EYE}.items():
        used = lay["materials"][kind]
        assigns = []
        for n in sorted(set(m for lod in used.values() for m in lod)):
            base = n[:-len("_Subpart")] if n.endswith("_Subpart") else n   # (the broken models' still oculi: the same materials)
            ref = ids.get(n) or ids.get(base)
            if not ref and (vanilla / "BlockMaterials" / f"{base}.def").exists():
                ref = ids[base] = read_json(vanilla / "BlockMaterials" / f"{base}.def")["$Value"]["Guid"]
            if not ref:
                raise Fail(f"no game material for slot {n}")
            if n == GLOW and kind in paint.BLOCK_KINDS:   # (its body's and barrels' glow: the light menu's; the oculi keep the paint)
                ref = lights["off"]
            assigns.append({"MaterialName": n, "MaterialReference": paint.panel(n, kind, ref, shared)})   # (the block's own panels take paint)
        part = kind == "eye"   # (a part of its own: no place on the grid, no precise collider, the shared collision box)
        collision = shared["collider"] if part else files.get(stem + "_collision.gltf")
        model = {
            "$Bundles": {"System.Runtime": "1.0.0.0", "VRage": "2.3.0.2610"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Models.ModelAssetData",
            "$Value": {
                "MaterialAssignments": assigns,
                "MaterialStateOverrides": [],
                "GeometryAssets": [
                    {"AssetReference": "{G}" + files[stem + ("" if lod == 0 else f"_LOD{lod}") + ".fbx"],
                     "UsedMaterials": used[str(lod)],
                     "Transformations": {"Translation": vec(0.125, 0.125, 0.125) if lod == 0 and not part else zero, "Rotation": zero, "Scale": 1}}
                    for lod in range(len(used))],
                "SnapToGrid": False,
                "SuggestedModelSize": None,
                "CollisionShapesAsset": {"AssetReference": "{G}" + collision if collision else None, "GroupsByFracture": [],
                                         "GeneratePreciseCollider": not part},
            },
        }
        f = assets / (stem + ".model")
        if not f.exists() or read_json(f) != model:
            put(f, to_json(model))
        model_ids[key] = S(key)
        meta(f, model_ids[key], material_unlock(lay, kind))
        written.update((f.name, f.name + ".meta"))

    # ---- its ammo's icon: the gatling ammo box's, cyan
    w, h, px = read_png(vanilla / "Items" / "Ammo" / "GatlingAmmo" / "GatlingAmmo_Icon.png")
    write_png(assets / "LorentzAmmo_Icon.png", w, h, [tint_ammo(p) for p in px])
    meta(assets / "LorentzAmmo_Icon.png", ID["AmmoIcon"])

    # ---- the definitions: the launcher's, ids swapped
    icon = files["LorentzCannon_200.png"]
    mapping = {V[k]: ID[k] for k in V if k not in MODELS and k != "Icon"}
    mapping[V["Icon"]] = icon
    for key in MODELS:
        mapping[V[key]] = model_ids[key]
    mapping.update({LIGHT_IDS[k]: ID[k] for k in LIGHT_IDS})
    docs = {dst: (json.loads(swap(read_text(rl / src), mapping)), key) for src, dst, key in COPIES}
    docs.update({dst: (json.loads(swap(read_text(vanilla / folder / src), mapping)), key) for folder, src, dst, key in light_copies("LorentzCannon")})

    def manip(name):
        d = docs[name][0]["$Value"]
        return d["Manipulator"] if "Manipulator" in d else d

    # the block: its name, icon, recipe (the launcher's), density, menu entry, power
    manip("LorentzCannon_PowerableBlockDefinition.partialdef").update(
        {"UIData": {"Name": NAME, "Icon": "{G}" + icon}, "Recipe": ID["Recipe"], "Density": ID["Density"], "BlockKind": ID["Kind"],
         "ConsumedResource": {"Amount": POWER}})

    # its model: whole, damaged, broken; its dummies: the launcher's, moved (its inventory over its back face, first, so the
    # conveyor port's comes before it where it's looked at; its back port where the launcher's is, none underneath; its four
    # barrels, in firing order, each just ahead of its mouth); its build stages
    bm = manip("LorentzCannon_BlockModelDefinition.partialdef")
    bm["Model"] = "{G}" + model_ids["BaseModel"]
    bm["FractureModel"] = "{G}" + model_ids["FracturedModel"]
    bm["DamagedModel"] = "{G}" + model_ids["DeformedModel"]
    launcher = read_json(rl / "RockerLauncher500_BlockModelDefinition.partialdef")["$Value"]["Manipulator"]
    theirs = {c["Value"]["Name"]: c["Value"] for c in launcher["Dummies"]["Changed"]}
    for n in ("Barrel1", "InventoryAccess", "ConveyorBack", "ParticleEffects"):
        if n not in theirs:
            raise Fail(f"the game's 5 m Rocket Launcher has no {n} dummy any more")

    def moved(d, pos=None, fracture=None, section=None, scale=None):
        d = json.loads(json.dumps(d))
        if pos is not None:
            d["Transform"]["Transform"]["Position"] = block_space(pos)
        if fracture is not None:
            d["SupportingFracture"] = {"Id": fracture} if fracture else None
        if section is not None:
            d["HighlightSection"] = {"Id": section} if section else None
        if scale is not None:
            d["Scale"] = vec(*scale)
        return d
    inv = lay["inventory"]
    sx, sy, sz = inv["size"]
    # its oculi (oculi.py): the part the game adds once it works, at the block's middle (the oculi placed from there), the
    # gyroscope's dummy for its part with our type
    eyes = oculi.write(vanilla, docs, put_def, S, lay, model_ids["EyeModel"])
    gyro_dummy = next((c["Value"] for c in read_json(vanilla / GYRO_DUMMY[0])["$Value"]["Manipulator"]["Dummies"]["Changed"]
                       if c["Value"].get("Name") == GYRO_DUMMY[1]), None)
    if gyro_dummy is None or "Type" not in gyro_dummy:
        raise Fail(f"the game's gyroscope has no {GYRO_DUMMY[1]} dummy any more ({GYRO_DUMMY[0]})")
    # (its stand's small side ports: the welder's own dummies where the forge put its port meshes; night, the user:
    # "lets give the sides of all the fixed 5m weapons, their small conveyor ports here from the welder model as well")
    sides = [dict(d, SupportingFracture={"Id": lay["side_port_pieces"][n]}) for n, d in welder_side_ports(vanilla, lay["side_ports"], moved)]
    dummies = [
        moved(theirs["InventoryAccess"], tuple(inv["at"]), fracture=inv["piece"], section="InventoryAccess", scale=(sx, sz, sy)),
        moved(theirs["ConveyorBack"], fracture=lay["port_pieces"]["back"]),
        *sides,
        *[dict(moved(theirs["Barrel1"], tuple(b)), Name=f"Barrel{k + 1}") for k, b in enumerate(lay["barrels"])],
        moved(theirs["ParticleEffects"]),
        dict(moved(gyro_dummy, (0, 0, 0), fracture=False, scale=(1, 1, 1)), Name="Oculi", Type=eyes["dummy"]),
    ]
    # (its bolts start at the oculi's pupils: lorentzfx.BACK behind the shots' origins)
    back = lay["barrels"][0][1] - lay["pupil"]
    if abs(back - lorentzfx.BACK) > 0.003:
        raise Fail(f"its bolts start {lorentzfx.BACK} m behind the shots' origins, the oculi's pupils are {back:.4f} m (lorentzfx.BACK)")
    bm["Dummies"] = {"$DeltaEncoded": True, "Keys": [S("dummy:" + d["Name"]) for d in dummies],
                     "Changed": [{"Kind": "Insert", "Index": i, "Value": d} for i, d in enumerate(dummies)], "Removed": []}
    stage_mats = {}
    for kv in launcher["BuildProgressModels"]:
        for ch in kv["Value"]["PartChanges"]["_data"]:
            m = ch["Value"]["SetMaterial"]
            if m:
                stage_mats[m[:8]] = m
    need = ("2a8225c1", "4050183d", "d5d7f641", "9f97552e", "857c023a", "0c3be477", "f49fee87", "851d4d6e")
    missing = [k for k in need if k not in stage_mats]
    if missing:
        raise Fail(f"the game's 5 m Rocket Launcher's build stages aren't as they were (no stage materials {missing}; it has {sorted(stage_mats)})")
    parts = lay["parts"]["fractured"]
    painted = [x for x in parts if mat_of(x) in PAINTED]
    metal = [x for x in parts if mat_of(x) in METAL]
    late = [x for x in parts if mat_of(x) in LATE]

    def change(part, show=None, material=None):
        return {"Key": S(f"stage-change:{part}:{show}:{material}"),
                "Value": {"MeshPart": part, "ShowPart": show, "SetMaterial": material, "ResetToSkinMaterial": False, "ApplyOnlyWhenDamaged": False}}
    stages = [
        (0.0, "{G}" + model_ids["FracturedModel"], [change(x, material=stage_mats["2a8225c1"]) for x in painted] +
                                                   [change(x, material=stage_mats["4050183d"]) for x in metal] +
                                                   [change(x, show=False) for x in late]),
        (0.1, None, [change(x, material=stage_mats["d5d7f641"]) for x in painted]),
        (0.2, None, [change(x, material=stage_mats["9f97552e"]) for x in painted]),
        (0.3, None, [change(x, material=stage_mats["857c023a"]) for x in painted] +
                    [change(x, material=stage_mats["0c3be477"]) for x in metal]),
        (0.5333, None, [change(x, material=stage_mats["f49fee87"]) for x in painted] + [change(x, show=True) for x in late]),
        (0.7667, None, [change(x, material=stage_mats["851d4d6e"]) for x in painted]),
        (1.0, "{G}" + model_ids["BaseModel"], []),
    ]
    bm["BuildProgressModels"] = [{"Key": S(f"stage:{r}"), "Value": {"BuildRatioLowerBound": r, "Model": model, "PartChanges": {"_data": ch}}}
                                 for r, model, ch in stages]
    for k in ("DamagedReplacementModels", "FractureReplacementModels"):
        bm.pop(k, None)

    # breaking: losing a half of its housing, its coil or its rails wrecks it
    manip("LorentzCannon_BreakableBlockDefinition.partialdef")["CriticalFractures"] = {
        "$DeltaEncoded": True, "Removed": [], "Added": [{"Id": x} for x in lay["critical"]]}

    # its weapon: Lorentz Cannon Ammo where the launcher took rockets; bolts a minute; boxes a load
    base_weapon = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurret_ProjectileWeaponDefinition.def")
    keys = [e["Key"] for e in base_weapon["$Value"]["AmmoTypes"]]
    slot = next(i for i, e in enumerate(base_weapon["$Value"]["AmmoTypes"]) if e["Value"] == ROCKET)
    manip("LorentzCannon_ProjectileWeaponDefinition.partialdef").update(
        {"RoundsPerMinute": RATE, "ReloadTime": RELOAD, "MaxCapacity": MAGAZINE, "MaxAngleDeviation": 0,
         "AmmoTypes": {"$DeltaEncoded": True, "Keys": keys, "Changed": [{"Kind": "Update", "Index": slot, "Value": ID["AmmoItem"]}], "Removed": []}})
    inventory = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "Rocket_InventoryDefinition.def")["$Value"]
    if inventory.get("WhitelistedItems") != [ROCKET]:
        raise Fail("the game's rocket launchers' inventory isn't as it was (Rocket_InventoryDefinition: rockets only)")
    manip("LorentzCannon_InventoryDefinition.partialdef")["WhitelistedItems"] = {"$DeltaEncoded": True, "Removed": [ROCKET], "Added": [ID["AmmoItem"]]}
    # its sounds: its crack each bolt (whole, not looped); the launcher's loading and dry click
    manip("LorentzCannon_ProjectileWeaponAudioDefinition.partialdef").update({"OnFireAudio": FIRE_SOUND, "FireAudioIsLooped": False})

    # ---- its lightning (tools/tesla/lorentz/lorentzfx.py): each bolt's muzzle effect at the shot's own origin, facing along it;
    # where it strikes the impact, facing back along the shot, at its own size
    spec = lorentzfx.lorentz_effects(COLOUR, CORE)
    reach = RANGE + 4
    if not reach - 2 < lorentzfx.REACH <= reach:
        raise Fail(f"its lightning is drawn {lorentzfx.REACH:g} m long, its round reaches {reach} m (lorentzfx.REACH)")
    effects = fx.write_effects(vanilla, assets, put_def, lambda key: S("fx:" + key), spec)
    bolts = ["LorentzBolt" + v for v in lorentzfx.VARIANTS]
    kept = fx.slots(RATE / 60, max(fx.longest_life(spec[b]) for b in bolts))
    manip("LorentzCannon_ProjectileWeaponEffectsDefinition.partialdef").update(
        {"OnFireParticle": {"ParticleEffect": fx.write_set(vanilla, put_def, lambda key: S("fx:" + key), "LorentzBolts",
                                                           [effects[b] for b in bolts])},
         "BarrelOrientationOffsetEuler": vec(0, 0, 0), "BarrelOrientationOffset": {"X": 0, "Y": 0, "Z": 0, "W": 1}, "BarrelOffset": vec(0, 0, 0),
         "MaxMuzzleEffectsAtTheSameTime": kept, "AlwaysSpawnEffectAtDummy": False})
    visuals = fx.write_visuals(vanilla, put_def, lambda key: S("round:" + key), "LorentzBolt", effects["LorentzImpact"],
                               facing="IncidentDirection", scale=1, sound=HIT_SOUND, everything=True)

    # its lights: the game's light menu (colour and brightness, its lightning's blue to start with), as on the other 5 m fixed
    # guns: its housing's and barrels' glow lit in them while it works (the game's swap of its own models); no point light, no toggle
    lit_parts = sorted({x for k in paint.BLOCK_KINDS for x in lay["parts"][k] if x.endswith("-" + GLOW)})
    if not lit_parts:
        raise Fail(f"its forged body has no glow ({GLOW}) for its light to light")
    glow_x = light_range(vanilla)[2]
    graft_light(vanilla, docs, "LorentzCannon", ID, model_ids, lit_parts, COLOUR, glow=glow_x, brightness=GLOW_STRENGTH / glow_x,
                slot=GLOW, lit_material=lights["lit"], toggle=False)

    # its cost: the 5 m tier's (the Rocket Turret's parts COST times, the laser weapons' tech parts on top); its durability: the
    # 5 m tier's (turretbase.emplacement_fragility: 3 direct rockets)
    rt = read_json(vanilla / "Templates" / "Blocks" / "BaseDefinitions" / "RocketTurretPowerableBlockDefinition.partialdef")["$Value"]["Manipulator"]
    mix = by_guid(vanilla / "Blocks" / "RocketTurret", rt["Recipe"])["$Value"]
    mix = mix.get("Manipulator") or mix
    rec = manip("LorentzCannon_RecipeDefinition.partialdef")
    rec["CriticalItems"] = with_parts([{"Key": S(f"recipe:critical:{i}"), "Value": dict(it["Value"], Amount=it["Value"]["Amount"] * COST)}
                                       for i, it in enumerate(mix["CriticalItems"])], tech_parts("laser", "large") + [("IonAccelerator", 4)],
                                      lambda q: S("recipe:part:" + q)) # (ion accelerators too, the user)
    rec["OptionalItems"] = [{"Key": S(f"recipe:optional:{i}"), "Value": dict(it["Value"], Amount=it["Value"]["Amount"] * COST)}
                            for i, it in enumerate(mix.get("OptionalItems") or [])]
    scale_recipe(rec, "large") # (x2, turretbase.COST_SCALE)
    manip("LorentzCannon_PowerableBlockDefinition.partialdef")["Fragility"] = emplacement_fragility(
        vanilla, put_def, S("fragility"), "LorentzCannon_Fragility.partialdef", "5m")
    for dst, (doc, key) in docs.items():
        put_def(dst, doc, ID[key])

    # ---- its round: the game's gatling round (hitscan), no integrity (it stops at the first thing it meets); SCALE of a
    # Tesla Coil strike (a rocket's damage, push), the rocket blast's scorch
    rounds = vanilla / "Templates" / "BaseDefinitions" / "Projecticles"
    gat_doc = read_json(rounds / "ProjectileGatling.def")
    gat = gat_doc["$Value"]
    rocket = read_json(rounds / "ProjectileRocketLauncher.def")["$Value"]
    blast = read_json(vanilla / "System" / "Explosions" / "RocketExplosion.def")["$Value"]
    if "HitscanProjectileDefinition" not in gat_doc["$Type"] or not {"Integrity", "Impulse", "AreaEffectsRadius"} <= set(gat):
        raise Fail("the game's gatling round isn't as it was (Templates/BaseDefinitions/Projecticles/ProjectileGatling.def)")
    if rocket["ExplosionDefinition"] != blast["Guid"] or not rocket["Integrity"] > 0:
        raise Fail("the game's rocket isn't as it was (ProjectileRocketLauncher.def, RocketExplosion.def)")
    direct, burst = rocket["DamageTypeToDamage"], blast["DamageTypeToDamage"]
    if not {BLOCK, FLOATING_OBJECT, FLORA} | set(CRITICAL.values()) <= set(burst):
        raise Fail("the game's rocket blast isn't as it was (its damage by kind of target)")
    damage = {t: round(SCALE * (direct.get(t, 0) + burst.get(CRITICAL.get(t, t), 0)), 2) for t in {**direct, **burst}}
    damage[BLOCK] = round(SCALE * (rocket["Integrity"] + burst[BLOCK]))
    gat.update({"Guid": ID["Projectile"], "Range": reach, "DamageTypeToDamage": dict(sorted(damage.items())), "Integrity": 0,
                "MaximumVoxelHardnessAffected": blast["MaximumVoxelHardnessAffected"], "AreaEffectsRadius": CRATER,
                "DefaultDecal": blast["ExplosionDecal"], "DeformationCoefficient": rocket["DeformationCoefficient"] * SCALE,
                "Visuals": visuals, "Impulse": SCALE * rocket["Mass"] * rocket["Velocity"]})
    put_def("LorentzBolt_ProjectileDefinition.def", gat_doc, ID["Projectile"])

    # ---- its ammo: the gatling ammo box's look and cost
    ammo_def = read_json(rounds / "AmmoGatling.def")
    ammo_def["$Value"].update({"Guid": ID["Ammo"], "Capacity": BOLTS, "ProjectileDefinition": ID["Projectile"]})
    put_def("LorentzAmmo_AmmoDefinition.def", ammo_def, ID["Ammo"])
    box = vanilla / "Items" / "Ammo" / "GatlingAmmoItem"
    item = read_json(box / "ItemGatlingAmmo.def")
    if item["$Value"]["Guid"] != GATLING_AMMO:
        raise Fail("the game's gatling ammo box isn't where it was (Items/Ammo/GatlingAmmoItem)")
    item["$Value"].update({"Guid": ID["AmmoItem"], "DisplayName": AMMO_NAME, "Icon": "{G}" + ID["AmmoIcon"],
                           "Description": f"{BOLTS} Shots For Laser Cannon"})
    put_def("LorentzAmmo.def", item, ID["AmmoItem"])
    recipe = read_json(box / "GatlingAmmoItemRecipeDefinition.def")
    if recipe["$Value"]["Guid"] != GATLING_RECIPE:
        raise Fail("the game's gatling ammo recipe isn't where it was")
    recipe["$Value"]["Guid"] = ID["AmmoRecipe"]
    recipe["$Value"]["Inputs"] = [{"Key": S(f"ammo:input:{i}"), "Value": dict(e["Value"])} for i, e in enumerate(recipe["$Value"]["Inputs"])]
    recipe["$Value"]["Outputs"] = [{"Key": S("ammo:output"), "Value": {"Item": ID["AmmoItem"], "Amount": 1}}]
    put_def("LorentzAmmo_ItemRecipeDefinition.def", recipe, ID["AmmoRecipe"])
    configs = vanilla / "System" / "Configurations"
    ammo_cfg = read_json(configs / "AmmoDefinitionsConfiguration.def")
    floating = read_json(configs / "FloatingObjectPrefabsConfiguration.def")
    if ammo_cfg["$Value"]["Guid"] != AMMO_CONFIG or floating["$Value"]["Guid"] != FLOATING_CONFIG:
        raise Fail("the game's ammo or dropped-item tables aren't where they were (System/Configurations)")
    put_def("LorentzAmmo_AmmoTypes_Override.partialdef",
            override(AMMO_CONFIG, type_of(ammo_cfg), {"AmmoTypes": added([(ID["AmmoItem"], ID["Ammo"])])}), S("override:ammo-types"))
    put_def("LorentzAmmo_DroppedLook_Override.partialdef",
            override(FLOATING_CONFIG, type_of(floating), {"ItemPrefabs": added([(ID["AmmoItem"], floating["$Value"]["ItemPrefabs"][GATLING_AMMO])])}),
            S("override:dropped-look"))
    out = read_json(vanilla / "Blocks" / "Gearforge" / "250" / "Gearforge250_InventoryOutDefinition.partialdef")["$Value"]
    if out["Manipulator"]["Guid"] != GEARFORGE_OUT:
        raise Fail("the Gearforge's output inventory isn't where it was")
    put_def("LorentzAmmo_GearforgeOutput_Override.partialdef",
            override(GEARFORGE_OUT, out["DefinitionType"], {"WhitelistedItems": {"$DeltaEncoded": True, "Removed": [], "Added": [ID["AmmoItem"]]}}),
            S("override:gearforge-output"))

    # ---- weight: the 5 m tier's, COST times the 2.5 m Rocket Turret's (its mass from its density's curve and its collision's
    # cells, as the game counts them)
    curve = by_guid(vanilla / "Blocks" / "Shared" / "Density", rt["Density"])["$Value"]["MassCurveModifier"]
    turret_mass = mass_of(collision_cells(vanilla / "Blocks" / "RocketTurret" / "250" / "Models" / "NonFractured" / "Base" / "RocketTurret250_Base_collision.gltf"), curve)
    n = collision_cells(assets / "LorentzCannon_Base_collision.gltf")
    dk = (COST * turret_mass - MIN_BLOCK_MASS) / (math.sqrt(n) * math.log10(n))
    put_def("LorentzCannon_Density.def", {
        "$Bundles": {"Game2": "2.0.1.1811", "System.Runtime": "1.0.0.0", "VRage": "2.0.1.1811"},
        "$Type": "Game2:Keen.Game2.Simulation.WorldObjects.CubeBlocks.CubeBlockDensityDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Density"], "MassCurveModifier": round(dk, 4)}}, ID["Density"])

    # ---- build menu: Weapons, Static (beside the game's fixed weapons), its own group
    put_def("LorentzCannonBlockGroupDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockGroupDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Group"], "Name": NAME, "Order": 2,
                   "Subcategories": [{"Key": S("group:subcategory"), "Value": STATIC_SUBCATEGORY}], "BlockKinds": []}}, ID["Group"])
    put_def("LorentzCannonBlockKindDefinition.def", {
        "$Bundles": {"Game2": "2.3.0.826", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.826"},
        "$Type": "Game2:Keen.Game2.Simulation.StreamedUI.Categories.BlockKindDefinitionObjectBuilder",
        "$Value": {"Guid": ID["Kind"], "Name": NAME,
                   "Description": f" • Max Firing Range - {RANGE:g}m\n • Ammo Type - {AMMO_NAME.replace(' (Future Tech)', '')}",   # (L.A.S.E.R's
                   #   weapons' style, turretbase.weapon_description)
                   "OrderingPriority": 0, "BlockGroups": [{"Key": S("kind:group"), "Value": ID["Group"]}]}}, ID["Kind"])

    for f in sorted(assets.iterdir()):   # (what this no longer writes; a particle texture's picture stays with its settings)
        if f.is_file() and f.name not in written and f.name.split(".")[0] + ".comptex" not in written:
            f.unlink()
            print(f"  removed {f.name} (no longer written)")
    gun = ROOT / "sdkmod" / "LASER" / "Assets" / "TeslaGun"
    tab = ROOT / "sdkmod" / "LASER" / "Assets" / "Gearforge" / "FutureTech_AmmoRecipes.def"   # (L.A.S.E.R's Future Tech Ammo tab:
    #   tools/turretbase.py AMMO_RECIPES, written by L.A.S.E.R's make scripts)
    if not tab.exists() or ID["AmmoRecipe"] not in read_text(tab):
        print("  NOW run python tools/tesla/make_tesla_gun.py and a L.A.S.E.R make script (it writes the Future Tech Ammo tab)")
    per_second = 60 / fx.shot_ticks(RATE)
    sustained = BOLTS * MAGAZINE / (BOLTS * MAGAZINE / per_second + RELOAD / 1e7)
    import lightless   # (L.A.S.E.R's tools: on the path since the top)
    # (the user; its glowing rings chrome, not paintable armor: "change that from recolorable armor to chrome metal
    # texture for the rings")
    lightless.write(assets, "LorentzCannon", NAME.replace(" (Future Tech)", " Lightless (Future Tech)"), "lorentz-cannon-lightless:",
                    overrides={f"LorentzCannon_{k}.model": {"EmissiveColorable": "Chrome", "EmissiveColorable_Subpart": "Chrome_Subpart"}
                               for k in ("Base", "Fractured", "Deformed")})
    print(f"{NAME} written: {assets} (block {ID['Powerable']}, weapon {ID['Weapon']}): {n} cells -> {mass_of(n, dk):.0f} kg "
          f"(the 2.5 m Rocket Turret's {turret_mass:.0f} x {COST}); {RATE} bolts a minute (one every {fx.shot_ticks(RATE)} "
          f"ticks), {BOLTS * MAGAZINE} a load, {RELOAD / 1e7:g} s to reload ({sustained:.2f} a second sustained), {RANGE} m, "
          f"damage {dict(sorted(damage.items()))}, push {gat['Impulse']:g}, a crater of {CRATER:g} m; {kept} muzzle effects kept; "
          f"{AMMO_NAME} {ID['AmmoItem']}")


if __name__ == "__main__":
    run_main(main)
