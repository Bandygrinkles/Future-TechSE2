"""The Tesla Coil Turret's definitions helpers and the game's ids it uses (L.A.S.E.R's tools/turretbase.py and ftblock.py, the
parts it takes; copied): a block's mass from its cells, finding a definition by id, block-space places, Override
definitions, the model metas' material unlocks; the game's tables' and the 2.5 m Rocket Turret's ids."""
import base64
import json
import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modtools import Fail, read_json, read_text  # noqa: E402

MIN_BLOCK_MASS = 5.0                                   # CubeBlockMassConfiguration
CELL = 0.25                                            # the block grid
TURRET_SUBCATEGORY = "9b709de8-b870-4dce-bf42-a360b125453d"   # build menu: Weapons, Turrets
ROCKET = "248b2687-a9c6-4806-8c55-d0fe4ba65784"            # the game's rocket item (AmmoRocket)
AMMO_CONFIG = "07ee91a5-d57d-420e-a5e2-7c912cc26120"       # the game's table of which ammo an item is
FLOATING_CONFIG = "f26ed8fd-6e7c-48ee-84ed-1d978040ae54"   # the game's table of what an item looks like dropped
GEARFORGE_OUT = "e5ae1e13-4966-4d98-a0bb-4bf891c6dc86"     # the Gearforge's output inventory (what it may hold)
CAMERA_SYSTEM = "08468404-9b25-4c66-809a-16fa3963e178"     # the game's camera system: which camera a controlled entity gets
GATLING_AMMO = "a74caed5-d6ff-4b3d-9c6b-2f55bfb16c31"      # the game's gatling turret ammo box (its look and cost)
GATLING_RECIPE = "0d9a3337-cd51-4bd0-9eb5-c0c5d3e5d651"
TURRET = "Blocks/RocketTurret/250"
# the game's decal atlases the turrets' shared stand wears (tools/tesla/ftturret.py, its decals tools/tesla/ftdecal.py)
DECAL_MATERIALS = {"AtlasDecal_Parts02": "8affab53-a343-4c9d-b513-2f82180c0326", "AtlasDecal_Stickers01": "2a953884-e538-4bec-a334-1fef9d3712ce",
                   "AtlasDecal_Stickers02": "c3e749ff-35ff-469c-b7ae-84a5a5d829b3", "AtlasDecal_Trims03": "6166bee4-12a2-4d4f-82c8-0b481aa5823f"}
UNLOCK_MATERIALS = {"VRage:Keen.VRage.ContentPipeline.Models.ModelAssetSettings": {
    "UnlockLOD0TriangleLimits": False, "UnlockAllLODTriangleLimits": False, "UnlockHigherLODMaterialLimits": False,
    "UnlockMaterialLimits": True, "UnlockMeshPartLimits": False, "UnlockColliderLimits": False,
    "UnlockFracturesLimits": False, "UnlockLODCountLimits": False}}   # (the game's own metas carry these)
# the game's models whose materials are on ours, and which of them are painted, metal, put in late as the block goes up
MATERIAL_SOURCES = [
    "Blocks/RocketTurret/250/Models/NonFractured/Base/RocketTurret250_Base.model",
    "Blocks/RocketTurret/250/Models/NonFractured/S2/RocketTurret250_S2.model",
    "Blocks/RocketTurret/600/Models/NonFractured/Base/RocketTurret600_Base.model",
    "Blocks/RocketTurret/600/Models/NonFractured/S2/RocketTurret600_S2.model",
    "Blocks/Lights/Interior/50/Models/NonFractured/InteriorLight.model",
    "Blocks/CablesSet/Straight/250/Models/NonFractured/CablesStraight250.model",
    "Blocks/Gyroscopes/Gyroscopes/50/Models/NonFractured/S3 - Sphere/Gyroscope50_S3_Sphere.model",
]
PAINTED = ("PaintedMetalColorable", "PaintedMetalDarker", "PaintedMetalGrey")
METAL = ("Chrome", "Copper", "BrushedMetal")
LATE = ("Terminal", "WindowGlass", "EmissiveColorable", "EmissiveWhite", "GravityGlow", "AtlasDecal_Parts01", "CameraLens", "CameraGlass")   # (put in late as
#                                                                          the block goes up)
# the 2.5 m Rocket Turret's definitions the copies start from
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
    Audio="712586fa-ea11-4dec-a5f2-c99e2a36ee95", TargetAudio="7339fd8e-963a-47d9-8b6a-7566c41afa42",
    WeaponFx="04ea5c4a-510c-4592-a486-1ab2ba626daf",
)


def mass_of(cells: int, curve: float) -> float:
    """A block's mass, as the game works it out from its cells and its density's mass curve."""
    return curve * math.sqrt(cells) * math.log10(cells) + MIN_BLOCK_MASS


def collision_cells(gltf: Path) -> int:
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
    return len(cells)


def by_guid(folder: Path, guid: str) -> dict:
    """The definition with this id among a folder's definitions."""
    for f in list(folder.rglob("*.def")) + list(folder.rglob("*.partialdef")):
        text = read_text(f)
        if f'"Guid": "{guid}"' in text:
            return json.loads(text)
    raise Fail(f"definition {guid} not found under {folder}")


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
