"""The turrets' shared definitions helpers and the game's ids they use: a block's mass from its cells, finding a definition by id, block-space places, Override definitions, the
model metas' material unlocks, neon colouring of particles; the game's tables' and the 2.5 m Rocket Turret's ids. And
the mod's own Gearforge tab, where its ammo recipes go (write_ammo_tab), and its weapons' descriptions (weapon_description)."""
import base64
import colorsys
import json
import math
import struct
from pathlib import Path

from fttools import Fail, read_json, read_text

MIN_BLOCK_MASS = 5.0                                   # CubeBlockMassConfiguration
CELL = 0.25                                            # the block grid
TURRET_SUBCATEGORY = "9b709de8-b870-4dce-bf42-a360b125453d"   # build menu: Weapons, Turrets

ROCKET = "248b2687-a9c6-4806-8c55-d0fe4ba65784"            # the game's rocket item (AmmoRocket)
AMMO_CONFIG = "07ee91a5-d57d-420e-a5e2-7c912cc26120"       # the game's table of which ammo an item is
FLOATING_CONFIG = "f26ed8fd-6e7c-48ee-84ed-1d978040ae54"   # the game's table of what an item looks like dropped
GEARFORGE_CONVERTER = "eef494a8-77e2-4bd9-874d-f61089a6a7a5"   # what the Gearforge makes (its recipe lists)
GEARFORGE_OUT = "e5ae1e13-4966-4d98-a0bb-4bf891c6dc86"     # the Gearforge's output inventory (what it may hold)
URANIUM_ORE = "8b4d767c-5970-4fda-9a5d-e7c78a8c1898"       # the game's uranium ore (the Gearforge takes it in)
NEON_HUE = 125 / 360                                       # (neon()'s hue when none is given)
CAMERA_SYSTEM = "08468404-9b25-4c66-809a-16fa3963e178"     # the game's camera system: which camera a controlled entity gets
PLASMA_GLOW = 450                                          # the Plasma Cannon's glow (its material's emissivity; tools/plasma writes it): as
#   bright as the teleporter's glow at the Spotlight's starting brightness (300 x 1.5); the game's own green lights are 80
def mass_of(cells: int, curve: float) -> float:
    """A block's mass, as the game works it out from its cells and its density's mass curve."""
    return curve * math.sqrt(cells) * math.log10(cells) + MIN_BLOCK_MASS


def collision_cells(gltf: Path) -> int:
    """How many cells of the 0.25 m grid a block's collision overlaps (collision_cell_set)."""
    return len(collision_cell_set(gltf))


def cell_islands(cells) -> list:
    """A block's cells in their 6-connected islands, the biggest first. They must be one: the game splits a block whose
    cells form two off its grid, finds two again in the new grid, and splits it again forever (a stack overflow on placing
    one: a lone corner cell; tools/ftforge.py keeps the forges' copy, check_prefabs.py checks every block)."""
    left, out = set(cells), []
    while left:
        seed = left.pop()
        stack, part = [seed], [seed]
        while stack:
            x, y, z = stack.pop()
            for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if q in left:
                    left.remove(q)
                    stack.append(q)
                    part.append(q)
        out.append(part)
    return sorted(out, key=len, reverse=True)


def collision_cell_set(gltf: Path) -> set:
    """The cells of the 0.25 m grid a block's collision (convex shapes, glTF) overlaps, as the game counts a block's
    cells (the mount faces, flat, overlap none). A cell counts unless it lies wholly outside a shape's bounds or beyond
    one of its faces."""
    g = read_json(gltf)
    bins = [base64.b64decode(b["uri"].split(",", 1)[1]) if b["uri"].startswith("data:") else (gltf.parent / b["uri"]).read_bytes()
            for b in g["buffers"]]

    def accessor(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        off = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        if a["type"] == "VEC3":
            return [struct.unpack_from("<3f", bins[v["buffer"]], off + 12 * k) for k in range(a["count"])]
        fmt = {5123: "<H", 5125: "<I"}[a["componentType"]]
        return [struct.unpack_from(fmt, bins[v["buffer"]], off + struct.calcsize(fmt) * k)[0] for k in range(a["count"])]

    cells, eps = set(), 1e-4
    for node in g["nodes"]:
        if "mesh" not in node or node.get("name", "").startswith("Mountpoints"):
            continue
        prim = g["meshes"][node["mesh"]]["primitives"][0]
        t = node.get("translation", [0, 0, 0])
        pts = [(p[0] + t[0], p[1] + t[1], p[2] + t[2]) for p in accessor(prim["attributes"]["POSITION"])]
        idx = accessor(prim["indices"])
        centre = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
        planes = []
        for k in range(0, len(idx), 3):
            a, b, c = pts[idx[k]], pts[idx[k + 1]], pts[idx[k + 2]]
            u, w = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
            n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            ln = math.sqrt(sum(x * x for x in n))
            if ln < 1e-9:
                continue
            n = [x / ln for x in n]
            d = sum(n[i] * a[i] for i in range(3))
            if sum(n[i] * centre[i] for i in range(3)) > d:   # (outward)
                n, d = [-x for x in n], -d
            planes.append((n, d))
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
        for ix in range(math.floor(lo[0] / CELL), math.ceil(hi[0] / CELL)):
            for iy in range(math.floor(lo[1] / CELL), math.ceil(hi[1] / CELL)):
                for iz in range(math.floor(lo[2] / CELL), math.ceil(hi[2] / CELL)):
                    c0 = (ix * CELL, iy * CELL, iz * CELL)
                    if any(c0[i] + CELL <= lo[i] + eps or c0[i] >= hi[i] - eps for i in range(3)):
                        continue
                    corners = [(c0[0] + x * CELL, c0[1] + y * CELL, c0[2] + z * CELL) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
                    if any(all(sum(n[i] * p[i] for i in range(3)) - d >= -eps for p in corners) for n, d in planes):
                        continue
                    cells.add((ix, iy, iz))
    return cells


def by_guid(folder: Path, guid: str) -> dict:
    """The definition with this id among a folder's definitions."""
    for f in list(folder.rglob("*.def")) + list(folder.rglob("*.partialdef")):
        text = read_text(f)
        if f'"Guid": "{guid}"' in text:
            return json.loads(text)
    raise Fail(f"definition {guid} not found under {folder}")


# the game's materials the mod's turrets' models use that the Rocket Turret's don't (the turrets' make scripts take it): the camera light's glass and lit bulb (the
# game's window glass; a white glow, as the turret's green one)
MORE_MATERIALS = {"WindowGlass": "646cbd24-5fd8-4b80-9c45-4e3ddee5a79d", "EmissiveWhite": "8ffced10-c911-4a5a-921f-075ee31ca2cc",
                  # the turrets' small camera (tools/ftcamera.py MATERIALS: the game's Gatling Turret's camera lens and its glass)
                  "CameraLens": "755ee8b1-2c5f-4fd3-8e71-12aa028407c3", "CameraGlass": "83c075f5-f177-460d-94a7-8aca19fd4d6f",
                  "BrushedMetal": "0c3be477-8bff-4e2c-8a0e-d7d842905ae9"}   # (the Ion Cannon's oculus's carving)
# the game's decal atlases the turrets' shared stand and yoke wear (tools/ftturret.py, its decals tools/ftdecal.py; they
# were the Ion Cannon's alone before)
DECAL_MATERIALS = {"AtlasDecal_Parts02": "8affab53-a343-4c9d-b513-2f82180c0326", "AtlasDecal_Stickers01": "2a953884-e538-4bec-a334-1fef9d3712ce",
                   "AtlasDecal_Stickers02": "c3e749ff-35ff-469c-b7ae-84a5a5d829b3", "AtlasDecal_Trims03": "6166bee4-12a2-4d4f-82c8-0b481aa5823f"}
MORE_MATERIALS.update(DECAL_MATERIALS)
UNLOCK_MATERIALS = {"VRage:Keen.VRage.ContentPipeline.Models.ModelAssetSettings": {
    "UnlockLOD0TriangleLimits": False, "UnlockAllLODTriangleLimits": False, "UnlockHigherLODMaterialLimits": False,
    "UnlockMaterialLimits": True, "UnlockMeshPartLimits": False, "UnlockColliderLimits": False,
    "UnlockFracturesLimits": False, "UnlockLODCountLimits": False}}   # (the game's own metas carry these)


def material_limit(edge, lod, lods, fractured):
    """The Mod SDK's most materials for a model's level by its longest edge (ModelLimitsChecker.GetMaxMaterialCount,
    decompiled): its last level 1, a fractured model 32, over 2 m 18/18/12/7, 0.5 to 2 m 8/8/6/4, smaller 4/3."""
    if lod == lods - 1:
        return 1
    if fractured:
        return 32
    row = (18, 18, 12, 7, 1) if edge > 2 else (8, 8, 6, 4, 1) if edge >= 0.5 else (4, 3, 1)
    return row[min(lod, len(row) - 1)]


def material_unlock(lay, kind):
    """The model meta's settings unlocking the Mod SDK's material limits when a level of the forged model kind has more
    materials than they allow (the turrets' shared stand with its decals, its terminal and its port has 9 on its first
    level), else None. The forge's layout gives each level's materials and the model's size (plans[kind]["size"]). A kind
    its layout says is "unlocked" (the Ion Cannon's oculus): its triangle and level limits too."""
    if kind in lay.get("unlocked", ()):
        flags = dict(next(iter(UNLOCK_MATERIALS.values())), UnlockLOD0TriangleLimits=True, UnlockAllLODTriangleLimits=True, UnlockLODCountLimits=True)
        return {next(iter(UNLOCK_MATERIALS)): flags}
    used = lay["materials"][kind]
    size = lay.get("plans", {}).get(kind, {}).get("size")
    if size is None:
        return None
    over = any(len(m) > material_limit(max(size), int(lod), len(used), kind in ("fractured", "deformed")) for lod, m in used.items())
    return UNLOCK_MATERIALS if over else None


def vec(x, y, z):
    return {"X": x, "Y": y, "Z": z}


def block_space(p, snap=0.125):
    """Blender (x, y, z) to block space (x, z, -y), on the block grid as the builder snaps the block's model."""
    x, y, z = p
    return vec(round(x + snap, 4), round(z + snap, 4), round(-y + snap, 4))


def override(target: str, definition_type: str, manipulator: dict) -> dict:
    """An Override partial definition: changes to one of the game's own definitions (here, additions to its tables)."""
    return {"$Bundles": {"Game2": "2.3.0.1847", "System.Runtime": "1.0.0.0", "VRage": "2.3.0.1847"},
            "$Type": "VRage:Keen.VRage.ContentPipeline.Definitions.PartialDefinitionDiff",
            "$Value": {"BaseDefinition": target, "PartialDefinitionKind": "Override", "Manipulator": manipulator,
                       "DefinitionType": definition_type, "PriorityOverride": False}}


def added(entries) -> dict:
    """A dictionary's added (or replaced) entries [(key, value)], as a partial definition writes them."""
    return {"$DeltaEncoded": True, "RemovedKeys": [], "ModifiedKeys": [{"$Key": k, "$Value": v} for k, v in entries]}


def type_of(doc):
    t = doc["$Type"]
    return t[:-len("ObjectBuilder")] if t.endswith("ObjectBuilder") else t


def neon(doc, hue=NEON_HUE, white=False, dim=1.0):
    """A particle emitter's or light's colours made plasma: every coloured one (an explosion's orange fire) a neon colour
    (green, unless another hue is given) at its own brightness, or white (white: for fire an effect's
    colour multiplier tints); white, grey and black (the hot core, the smoke) as they are. An additive emitter recoloured so whose texture is coloured itself (the orange fire atlas) takes the texture as
    brightness only (TextureIsMonochromatic: the shader then reads its red as brightness and its green as alpha, which an
    additive emitter doesn't use), so the new colour shows; the others keep their textures as they are (smoke's alpha)."""
    changed = []

    def walk(o, colour=False):
        if isinstance(o, dict):
            if colour and all(isinstance(o.get(k), (int, float)) for k in "XYZ"):
                h, s, v = colorsys.rgb_to_hsv(o["X"], o["Y"], o["Z"])
                if s >= 0.18:
                    o["X"], o["Y"], o["Z"] = (round(c, 6) for c in colorsys.hsv_to_rgb(hue, 0.0 if white else max(s, 0.85), v * (dim if white else 1.0)))
                    changed.append(True)
                elif white and dim != 1.0 and v > 0.5:   # (white fire dimmed: its white-hot core too; its smoke as it is)
                    o["X"], o["Y"], o["Z"] = (round(c * dim, 6) for c in (o["X"], o["Y"], o["Z"]))
                return
            for k, x in o.items():
                walk(x, colour or k == "Color")
        elif isinstance(o, list):
            for x in o:
                walk(x, colour)
    walk(doc)
    params = doc.get("$Value", {}).get("AnimationParameters")
    if changed and isinstance(params, dict) and params.get("TextureIsAdditive") and params.get("TextureIsMonochromatic") is False:
        params["TextureIsMonochromatic"] = True

# the 2.5 m Rocket Turret (the cannons' base) and the game's items and lights they take
RELOAD_TIME = 20_000_000           # ticks: 2 s to load an ammo item
GATLING_AMMO = "a74caed5-d6ff-4b3d-9c6b-2f55bfb16c31"   # the game's gatling turret ammo box (its look and cost)
GATLING_RECIPE = "0d9a3337-cd51-4bd0-9eb5-c0c5d3e5d651"
TURRET = "Blocks/RocketTurret/250"
LIGHT = "Blocks/Lights/Interior/50"
V = dict(
    Binding="87875344-91c3-4897-9c09-407fbfbb5106", BlockModel="1a489087-6eff-4251-b65c-df0d252c981d",
    Breakable="47bccf67-2f96-4b8f-af4b-66279d313f0b", ClientPrefab="75639aea-4a96-4976-9f8d-94069eec2186",
    ClientComp="32fb591d-e39c-4151-b571-31304f243739", Conditional="b4560a6d-358c-4b1d-9505-aab6ae7936d4",
    DirectControl="b95e9c96-cff9-40f7-a407-2032daf9f619", Powerable="2702abbf-7ab4-41cf-a33d-f5fd21ab2aa9",
    AutoTargeting="1ef1d220-c832-4965-961e-12dcdfd90404", Weapon="d0825e62-5a94-4c41-aa2f-d1da79d4764c",
    Inventory="3384a246-44b3-4903-9918-5087697dc106", ServerPrefab="2ba30adf-86c2-47ac-b51f-31cc019c6ac8",
    ServerComp="6d0982c3-008c-4c07-af1f-24d89525c805", S1ModelComp="a5c2c3c6-58d2-4890-ad61-13230d517efa",
    S1Prefab="4e8198e9-6ff6-443b-8fb6-8da16bd2b28d", S2ModelComp="c4d06104-46fa-4461-a07a-d5b7a4f52739",
    S1Comp="3193eb8f-69d2-4b1f-841f-dc58300e3a7d", S2Comp="984eb6f2-a1e7-40dc-b7f2-61d42088bebb",
    BaseModel="c42c660f-fadd-4b8d-a459-04aa4b595fd1", FracturedModel="75feb3cf-e2a6-4904-a148-a0144897c8fb",
    DeformedModel="e000c295-86f5-4eee-a299-aac7727b5bb0", S1Model="c0daef10-ed78-4f5e-8dd7-4a8313ccaeaf",
    S2Model="29f4df34-367c-4d56-bd70-3a33848fdbe7", Icon="dbc16305-173f-4e2c-8330-d1fa520381ea",
    PointLight="43dbdec4-ab9c-49ff-847d-e228680f85f3", Swapper="624382bd-d060-4294-ae0c-977f48e3d797",
    Audio="712586fa-ea11-4dec-a5f2-c99e2a36ee95", TargetAudio="7339fd8e-963a-47d9-8b6a-7566c41afa42",
    WeaponFx="04ea5c4a-510c-4592-a486-1ab2ba626daf",
)

# a silent "shooting" sound (the mod's own: tools/audio/make_audio.py): with one, the game stops a looped fire sound as the
# trigger is let go (ProjectileWeaponAudioComponent.OnShootingChanged returns early without it; the Rocket Turret, the
# cannons' base, has none)
PRESS_SOUND = "event:/LASER/TriggerPress"
# the cannons' targeting (the user: "the ion and the plasma turret also struggle to find targets at range, when the
# point defense turret seems to shooting targets fine"): the Rocket Turret's, under them, looks for a target only every 2 s
# while idle and gives one up (back to idle) at the first line of sight that fails, so in a fight it spent most of its time
# idle. The Point Defense Turret (the game's Interior Turret) looks every 0.1 s; so do they now, they wait 0.2 s once
# aligned before firing (0.5) and turn faster (180 degrees a second, 120)
# (the user, again: "our ion and plasma turrets still have a hard time finding targets and shooting, when the
# smaller point defense and tesla have no problem"; decompiled AutoTargetingComponent): a turret re-checks its line of sight
# every TargetCheckDelay while it turns (0.1 s) and every AlignedTargetCheckDelay once on target (0.25 s), and ONE blocked
# check drops the target (back to idle; that target skipped for FailedLosCacheTime). The ray runs from the muzzle to the aim
# point and counts anything else first as blocked: debris, split-off pieces, the Plasma's own orbs flying down that very line.
# The Tesla Coil (1440 degrees a second, fires within 3 degrees after 0.05 s) is firing before a check can fail; these took
# a second or more (180 degrees a second, 1 degree, 0.2 s), so a check failed first. Now they turn at 480 degrees a second,
# fire within 1.5 degrees after 0.05 s, re-check every 0.25 s while turning and every 1.5 s while on target
QUICK_TARGETING = {"IdleTargetCheckDelay": 1_000_000, "TargetCheckDelay": 2_500_000, "AlignedTargetCheckDelay": 15_000_000,
                   "FailedLosCacheTime": 5_000_000, "ShootDelayOnTargetAlign": 500_000, "AlignmentPrecisionThreshold": 1.5,
                   "AzimuthSpeed": 480, "ElevationSpeed": 480}
# the lowest they aim (the user: they "sat stationary and didn't fire" until walked in front of): a target only seen
# through its own grid (a railing, the deck) is kept and never fired at, and no other is looked for (the game's AutoTargeting).
# Below its horizon a deck turret sees most targets so. The Laser Gatling's (0), which never stuck
LOWEST_AIM = 0


def quiet_turret_audio(docs: dict):
    """No idle hum and no turning sound (the user: with many turrets placed "unable to hear my footsteps... the
    jetpack was cutting out"): the game's turret idle and move events (Turret250lIdle/Turret250Move, InteriorTurretIdle/Move)
    are FMOD priority 4 with no voice cap, and FMOD gives real channels by priority first, so a field of turrets, even far
    off and unheard, starved the footsteps and jetpack (priority 2). docs: a make's copies {file: (doc, key)}; its turret
    audio (key "TargetAudio") gets OnIdleAudio and OnAlignAudio empty, as the Tesla Coil's and Camera Turret's have."""
    # (and the block effects' OnUseAudio, the same hums: quiet copies, tools/quiet_turret.py)
    import quiet_turret
    from fttools import ROOT, find_sdk, meta, put, stable_id, to_json
    sdk = find_sdk(None)
    if not sdk:
        raise Fail("Mod SDK not found (the game's turret block effects are read from it)")
    if not quiet_turret.quiet_effects(docs, sdk / "GameData" / "Vanilla" / "Assets", ROOT, put, meta, stable_id, to_json):
        raise Fail("no copy names the game's turret block effects (Interior or Rocket Turret's) any more")
    found = [d for d, k in docs.values() if k == "TargetAudio"]
    if len(found) != 1:
        raise Fail(f"no turret audio copy (key TargetAudio) among the copies: {len(found)}")
    v = found[0]["$Value"]
    (v.get("Manipulator") or v).update({"OnIdleAudio": "", "OnAlignAudio": ""})

# the Gearforge and its Ammo tab (the game's; the mod's ammo went in it, after the Gatling ammo, before)
GEARFORGE = "Blocks/Gearforge/250"
GEARFORGE_AMMO_TAB = "96f6314c-b889-42cb-95d7-c2109b57324c"
GEARFORGE_AMMO_LIST = "22665bc0-5f58-4fbe-9ac1-493e08da4300"


# the mod's ammo recipes (their stable ids: tools/plasma, tools/ion, ...), in its own Gearforge tab in this order
AMMO_RECIPES = ("plasma-cannon:ammo:Recipe", "large-ammo:plasma:AmmoRecipe", "hand-cannon:AmmoRecipe", "ion-cannon:AmmoRecipe",
                "large-ammo:ion:AmmoRecipe", "laser-gatling:AmmoRecipe", "photon-cell:AmmoRecipe", "photon-cell:large:AmmoRecipe", "dual-heavy-autocannon:AmmoRecipe", "photon-autocannon:AmmoRecipe",
                "heavy-autocannon:AmmoRecipe", "plasma-railgun:AmmoRecipe", "large-ammo:rail:AmmoRecipe",
                "plasma-artillery:AmmoRecipe", "cruiser-turret:AmmoRecipe", "battleship-turret:AmmoRecipe", "super-heavy-turret:AmmoRecipe",
                "fixed-artillery:shell:AmmoRecipe", "fixed-artillery5:shell:AmmoRecipe", "fixed-artillery2:shell:AmmoRecipe",
                "tesla-gun:AmmoRecipe", "tesla-coil:AmmoRecipe", "lorentz-cannon:AmmoRecipe")
#   (large-ammo: the 5 m fixed guns', tools/fixed/large_ammo.py; fixed-artillery:shell: the Fixed Artillery Cannon's 155 mm Shell,
#   fixed-artillery5 and 2: its 5 m and 2 m sizes' 105 mm and 40 mm Shells, tools/fixed/artillery_shell.py; tesla-gun, tesla-coil, lorentz-cannon: the Tesla Cell, the Tesla Coil Ammo and the Laser
#   Cannon Ammo, tools/tesla)


AMMO_TAB_NAME = "Future Tech Ammo" # the Gearforge tab of the mod's own (the user: "its own future tech ammo tab")
OLD_AMMO_TAB = "LASER_GearforgeAmmoTab_Override.partialdef"   # (till then the ammo went in the game's Ammo tab)


# The game's advanced parts (item ids, Components/Complex, Hi-Tech and Refined), on top of each weapon's cost (the
# user): what each kind of weapon takes, a few as the game's own blocks take them (1 to 4: an ion thruster 3 ion chambers, a
# gyroscope 2 lasers, the gravity generator 1 gravity core). TECH_AMOUNT: how many of each, by size
PART = dict(IonChamber="1a7feb54-b4e3-4f5e-b850-2639f33ce251", IonAccelerator="47c67c0d-e811-4cd5-836f-d038bbd6335a",
            Superconductor="396fb13b-d437-41dc-92ad-2578656e1f6b", UltraResistantPlate="62bca1f8-0804-4b60-bc36-86b7ee574162",
            PlatinumElectrode="a97511dc-b3a9-4761-8249-7a48ab329e53", Laser="6349a444-c59e-4478-9f0c-bac84690feb8",
            GravityCore="9acbe3d1-5f4f-498c-a9d2-b6dad770eae1", AdvancedCompressor="b9597c67-6f50-46c4-97ae-82d545c1e94e",
            EnrichedUranium="677cc316-b5d8-4967-ad1e-712cf56295a6", ReactorCore="34ccd0d7-e9be-4154-ac93-5c6a0fa63733",
            GoldThread="d92a5083-ff39-4fd9-a876-fef754d08c13", Mainframe="bfe7e4fb-0d2e-4ab7-9eab-da62414828ca",
            PermanentMagnet="bbf8a94d-da71-407f-9910-335a3591cad5")
TECH = {"ion": ("IonChamber", "IonAccelerator"), "plasma": ("Superconductor", "UltraResistantPlate"),
        "laser": ("PlatinumElectrode", "Laser")}
TECH_AMOUNT = {"hand": 1, "small": 1, "turret": 2, "large": 4}   # (a hand weapon, a small fixed gun, a 2.5 m turret, a 5 m gun)
# and on top of each ammo item's (the user; the plasma ammo already takes uranium ore): a Large one takes twice its
# small one's (tools/fixed/large_ammo.py doubles the recipe)
AMMO_TECH = {"ion": [("IonChamber", 1), ("Superconductor", 1)], "laser": [("GoldThread", 1), ("Superconductor", 1)],
             "autocannon": [("GravityCore", 1)]}


# ---- emplacements' durability (the user: "at least 2 direct hits should disable the 3.5m ones, 3 direct hits for the
# 5m ones and 1 direct hit for the 2.5m ones"). Decompiled (Game2.Simulation, VRage.Game): a block's health is its mass x its
# fragility's MaxHPMassMultiplier, shared out over its fracture pieces by their collision volume (critical ones x2). An
# explosion's damage on a block (no line) goes to its damaged pieces, then its pieces in order; a dead critical piece stops it
# working, and so does its health falling under DestructionThreshold 0.3 + 0.7 x what its critical parts build (its optional
# plates the rest: about 18% of its health lost). The game's rocket on a direct hit: 700 Block damage (RocketExplosion, its
# round's own 15 under the armor's flat 20), x3 on the game's heavy weapon fragility = 2100. So these take N hits: their
# health per kg (their own copies of the heavy weapon fragility) puts the damage that stops them between N-1 and N hits.
HEAVY_WEAPON = "bddfcba6-9f25-4b6f-8cd8-d5329d13a3c0"   # (the game's guns' fragility: health 2 x mass, explosions x3)
EMPLACEMENT_HP = {"5m": 5.5, "3.5m": 4.5,             # (health per kg: 3 hits for the 5 m ones (5317 kg), 2 for the 3.5 m (3987 kg))
                  # the ship turrets (the user: "1 rocket does 1% damage to the battleship gun currently, lets make it do
                  # at least 2% damage per rocket"; a rocket's direct hit 2100): the Cruiser (21267 kg) 3% a rocket, the Battleship
                  # (47850 kg) 2.5%, the Super-Heavy (85067 kg) 2%
                  "cruiser": 3.29, "battleship": 1.75, "superheavy": 1.23}


def emplacement_fragility(vanilla: Path, put_def, guid: str, file: str, tier: str) -> str:
    """Its own copy of the game's heavy weapon fragility, its health per kg the tier's (EMPLACEMENT_HP): written as file, its id."""
    doc = read_json(vanilla / "Blocks" / "Shared" / "Fragility" / "HeavyWeapon.partialdef")
    m = doc["$Value"]["Manipulator"]
    if m.get("Guid") != HEAVY_WEAPON or "MaxHPMassMultiplier" not in m:
        raise Fail("the game's heavy weapon fragility isn't as it was (Blocks/Shared/Fragility/HeavyWeapon.partialdef)")
    m.update({"Guid": guid, "MaxHPMassMultiplier": EMPLACEMENT_HP[tier]})
    put_def(file, doc, guid)
    return guid


# Each weapon's whole cost (its parts and the advanced ones) this many times on top (the user: "bring the material cost
# of all the weapons up more ... they should be more costly because they are more armored, except for the small weapons and
# the 2.5m turrets, they should be a bit cheap, but not too cheap"; asked, they chose x2 for the big ones, x1.25 for the rest).
# The blocks' masses (and so their durability) don't follow it.
COST_SCALE = {"small": 1.25, "turret": 1.25, "heavy": 2.0, "large": 2.0}   # (small: the small fixed guns and the CIWS; turret: the
#   2.5 m turrets; heavy: the 3.5 m one; large: the 5 m guns and turrets)


def scale_recipe(value: dict, size: str) -> dict:
    """A block recipe's $Value (or manipulator) with every item's amount COST_SCALE[size] times (rounded, at least 1)."""
    k = COST_SCALE[size]
    for key in ("CriticalItems", "OptionalItems"):
        for it in value.get(key) or []:
            it["Value"]["Amount"] = max(1, int(it["Value"]["Amount"] * k + 0.5))
    return value


def tech_parts(kind: str, size: str) -> list:
    """The advanced parts a weapon of this kind (TECH) and size (TECH_AMOUNT) takes: [(part, amount)]."""
    return [(p, TECH_AMOUNT[size]) for p in TECH[kind]]


def with_parts(items, parts, key) -> list:
    """A recipe's item list (Key/Value entries) with parts added after it: parts [(PART name, amount)], key(name) each one's
    key. Recipes for blocks and items alike."""
    return list(items or []) + [{"Key": key(name), "Value": {"Item": PART[name], "Amount": n}} for name, n in parts]


def weapon_description(range_m: float, ammo_name: str) -> str:
    """A weapon block's description in the game's own turrets' style (the user: "just list the ammo they fire
    and the range they have, similarly to the games gatling and rocket turrets"): its reach and its ammo, a line each."""
    return f" • Max Firing Range - {range_m:g}m\n • Ammo Type - {ammo_name.replace(' (Future Tech)', '')}"


def write_ammo_tab(vanilla: Path) -> list:
    """The mod's ammo in a Gearforge tab of its own (AMMO_TAB_NAME; sdkmod/LASER/Assets/Gearforge), which each make script
    writes whole: the tab (a recipe category, as the game's Ammo), its recipe list (AMMO_RECIPES' order) and an Override
    giving the Gearforge that tab (a new key: no other mod's tab is replaced). Returns the recipes' ids."""
    from fttools import ROOT, meta, put, stable_id, to_json
    folder = ROOT / "sdkmod" / "LASER" / "Assets" / "Gearforge"
    folder.mkdir(parents=True, exist_ok=True)
    meta(folder, stable_id("gearforge:Folder"))
    for f in (folder / OLD_AMMO_TAB, folder / (OLD_AMMO_TAB + ".meta")):
        if f.exists():
            f.unlink()
    category = read_json(vanilla / "System" / "ItemConverters" / "Ammo.def")
    lst = read_json(vanilla / GEARFORGE / "AmmoItemRecipes.def")
    converter = read_json(vanilla / GEARFORGE / "Gearforge250_ItemConverterDefinition.partialdef")
    cv = converter["$Value"]
    tabs = {e["$Key"]: e["$Value"] for e in cv["Manipulator"]["RecipeDefinitions"]["ModifiedKeys"]}
    if (category["$Value"]["Guid"] != GEARFORGE_AMMO_TAB or cv["Manipulator"]["Guid"] != GEARFORGE_CONVERTER
            or tabs.get(GEARFORGE_AMMO_TAB) != [GEARFORGE_AMMO_LIST] or lst["$Value"]["Guid"] != GEARFORGE_AMMO_LIST):
        raise Fail("the Gearforge's tabs aren't as they were (System/ItemConverters/Ammo.def, Blocks/Gearforge/250)")
    tab, recipes = stable_id("gearforge:future-tech-tab"), stable_id("gearforge:future-tech-recipes")
    ids = [stable_id(r) for r in AMMO_RECIPES]
    for name, doc, guid in (
            ("FutureTech_GearforgeTab.def", {"$Bundles": category["$Bundles"], "$Type": category["$Type"],
                                             "$Value": {"Guid": tab, "DisplayName": AMMO_TAB_NAME}}, tab),
            ("FutureTech_AmmoRecipes.def", {"$Bundles": lst["$Bundles"], "$Type": lst["$Type"], "$Value": {
                "Guid": recipes, "Recipes": [{"Key": stable_id("gearforge:ammo-tab:" + r), "Value": i} for r, i in zip(AMMO_RECIPES, ids)]}}, recipes),
            ("FutureTech_GearforgeRecipes_Override.partialdef",
             override(GEARFORGE_CONVERTER, cv["DefinitionType"], {"RecipeDefinitions": added([(tab, [recipes])])}),
             stable_id("override:gearforge-future-tech-tab"))):
        put(folder / name, to_json(doc))
        meta(folder / name, guid)
    return ids


def find_blender():
    """Blender: BLENDER (the environment), on the PATH, or Steam's (its default library)."""
    import os
    import shutil
    for c in (os.environ.get("BLENDER"), shutil.which("blender"),
              r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"):
        if c and Path(c).exists():
            return c
    return None


FIXED_MODELS = ("_Base", "_Fractured", "_Deformed")   # the block's own models (the game's swap lights them)
NOT_PARTS = ("Orb", "Round", "Shell", "Bolt", "Slug", "Icon")   # its shots' models, not parts of the turret


def glow_split(assets: Path) -> tuple:
    """A turret's forged glow mesh parts (tools/glow_parts.py reads them with Blender): (its moving parts' glow: every
    forged model in its folder but its own block models and its shots', without any part its block's own models have too;
    its block models' own glow, without the head pieces their broken models carry, "..._Subpart")."""
    import json
    import subprocess
    import tempfile
    blender = find_blender()
    if not blender:
        raise Fail("Blender not found (set BLENDER): it reads the turret's glow parts for its light menu")
    fbx = sorted(f for f in assets.glob("*.fbx") if "_LOD" not in f.stem)
    moving = [f for f in fbx if not any(k in f.stem for k in FIXED_MODELS + NOT_PARTS)]
    fixed = [f for f in fbx if any(k in f.stem for k in FIXED_MODELS)]
    out = Path(tempfile.gettempdir()) / f"glow_parts_{assets.name}.json"
    subprocess.run([blender, "--background", "--factory-startup", "--python", str(Path(__file__).resolve().parent / "glow_parts.py"),
                    "--", str(out)] + [str(f) for f in moving + fixed], check=True, capture_output=True)
    found = json.loads(out.read_text(encoding="utf-8"))
    on_block = {p for f in fixed for p in found.get(f.name, [])}
    parts = sorted({p for f in moving for p in found.get(f.name, [])} - on_block)
    return parts, sorted(p for p in on_block if not p.endswith("_Subpart"))


def moving_glow(assets: Path) -> list:
    """The glowing mesh parts of a turret's moving parts (glow_split's first)."""
    return glow_split(assets)[0]


def block_glow(assets: Path, slot: str = "EmissiveColorable") -> list:
    """Its block models' own glow parts in the light swap's slot, each "{group}-{slot}" (the swap lists only
    the slot's bare name, so grouped ones, the Tesla Coil's windings, never took the menu's colour)."""
    return [p for p in glow_split(assets)[1] if p.endswith("-" + slot)]


def light_menu(vanilla: Path, docs: dict, stem: str, ids: dict, model_ids: dict, colour: tuple, assets: Path = None) -> dict:
    """The game's light menu on a turret (the user: every L.A.S.E.R turret with lights gets it): its colour picker and brightness slider, the light synced to every player.
    On its own it lights nothing (the turret's glow rides its turning parts, which the game's lit-material swap never
    touches: they keep the block's paint colour). The block
    needs ftlight.light_copies(stem) in its COPIES and the light's ids (PointLight, Swapper) in its ids. No toggle with the
    grid's lights (a turret would go dark with them). assets: the turret's forged models' folder: its moving parts' glow
    (moving_glow) is listed in the light's swap too (the game's swap finds none of them on the block's own models)."""
    from ftlight import graft_light
    light = graft_light(vanilla, docs, stem, ids, model_ids, block_glow(assets) if assets is not None else [], colour, toggle=False)
    if assets is not None:
        add_moving_glow(docs, stem, moving_glow(assets))
        from ftmandel import lit_mandel   # (a Mandelbrot oculus: lit in its own picture, not the light bulb's flat glow)
        d = docs[f"{stem}_ColoringMaterialSwapperDefinition.partialdef"][0]["$Value"]
        lit_mandel(d["Manipulator"] if "Manipulator" in d else d, assets, stem)
    return light


def add_moving_glow(docs: dict, stem: str, parts: list):
    """The light's swap lists these mesh parts too (each lit with the swap's own lit material)."""
    d = docs[f"{stem}_ColoringMaterialSwapperDefinition.partialdef"][0]["$Value"]
    sw = d["Manipulator"] if "Manipulator" in d else d
    keys = sw["WorkingReplacementsMeshParts"]["ModifiedKeys"]
    lit = keys[0]["$Value"]
    have = {k["$Key"] for k in keys}
    keys += [{"$Key": p, "$Value": lit} for p in parts if p not in have]
