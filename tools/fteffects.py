"""Particle effects built from the game's own emitters (a beam's own texture, white emitters an effect's colour
multiplier tints): the cannons' make scripts and tools/laserfx.py use them."""
import colorsys
import copy
import math
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fttools import Fail, meta, read_json, stable_id  # noqa: E402

SOFT_DOT = "6e5854ae-5747-4634-80ae-c2529420cc23"   # the game's soft dot (Dot_C_Variant_A: the welder's weld uses it)
PARTICLES = ("System", "Particles")
EMITTER_TEMPLATE = PARTICLES + ("Generic", "Smoke", "V1", "ParticleEmitter_Smoke_V1_Smoke_A.def")   # a current emitter: every field
EFFECT_TEMPLATE = PARTICLES + ("Generic", "Smoke", "V1", "SmokeLarge_V1_ParticleEffect.def")
ION_FLAME = PARTICLES + ("Blocks", "Thrusters", "IonThruster")   # the game's ion thruster exhaust flame
ION_FLAME_GLOW = "51655612-e035-47c0-9b8f-555338fcc106"     # its glow's texture (ThrusterFlame_A; make_ion_cannon.py ION_GLOW)
ION_FLAME_STREAM = "8041eb1e-29b3-48e8-9b09-6e4dcff7c6b3"   # its dense stream's (ThrusterFlame_B)
TEXTURE_TEMPLATE = PARTICLES + ("Textures", "Monochrome", "Dot_C_Variant_A.comptex")   # its texture settings (monochrome)
BEAM_LOOP = 2.0      # s: each effect's loop (its emitters run the whole loop)
# The emitters (write_effects): a beam particle is an axis-oriented billboard (the welder's rays are): a quad from where it is born,
# along the emitter's direction (the beam: the effect's forward, -Z), turned about that line to face the camera. Its
# length is twice its radius; its width is twice its radius times its thickness. Born where the gun is and moved
# with it (local space), they never lag behind the barrel. Colours are linear RGB and alpha over each particle's life
# (alpha fades it: the textures are additive); emissivity as the welder's (its soft glow 50, its thin rays 1000).
# soft: the game's soft-particle fade (ParticleRenderingPixel.hlsl): a particle fades where something stands less than
# 0.3 x soft x the effect's scale behind it. So beams keep it small: at 20 (the old values) they faded out near the ground
# and whatever they touched, which the first-person flag had hidden until it was removed.
def beam_texture(width=64, height=256, along=None) -> bytes:
    """The beam's texture, a grey PNG: across it (u) a bright narrow core in a soft glow, black at the edges; along it
    (v: the beam's length, the barrel at the top) even, but for a short fade at each end; or along(v) (0 at the barrel,
    1 at the far end: its brightness there)."""
    def smooth(a, b, x):
        t = min(1.0, max(0.0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)
    across = []
    for x in range(width):
        s = abs(2 * (x + 0.5) / width - 1)
        across.append(min(1.0, math.exp(-(s / 0.13) ** 2) + 0.4 * math.exp(-(s / 0.42) ** 2)) * (1 - smooth(0.85, 1.0, s)))
    rows = []
    for y in range(height):
        v = (y + 0.5) / height
        level = along(v) if along else smooth(0, 0.035, v) * smooth(0, 0.035, 1 - v)
        rows.append(bytes(round(255 * a * level) for a in across))
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def write_texture(vanilla: Path, assets: Path, put_doc, written: set, idf, name: str, along=None) -> str:
    """A beam's texture of its own (beam_texture: even along it, a bright core across), as the game's soft dot's settings
    have it: <name>.png and <name>.comptex, its ids idf("Image") and idf("Texture"). Returns the texture's id."""
    tex_doc = read_json(vanilla.joinpath(*TEXTURE_TEMPLATE))
    sources = tex_doc["$Value"]["PresetModel"]["TextureSourceModels"]
    if not sources or not str(sources[0].get("Texture", "")).startswith("{G}"):
        raise Fail("the game's soft dot texture isn't as it was (its comptex)")
    png = beam_texture(along=along)
    path = assets / f"{name}.png"
    if not path.exists() or path.read_bytes() != png:
        path.write_bytes(png)
    meta(path, idf("Image"))
    written.update((f"{name}.png", f"{name}.png.meta"))
    sources[0]["Texture"] = "{G}" + idf("Image")
    put_doc(f"{name}.comptex", tex_doc, idf("Texture"))
    return idf("Texture")


def whiten(emitters: dict) -> dict:
    """Emitters (as the emitters' note above describes them) with their colours white at each key's brightness (its brightest
    channel), their alpha kept: an effect its colour multiplier tints (the lightning bolt, the ion beam)."""
    out = {}
    for name, e in emitters.items():
        e = dict(e)
        e["color"] = [(at, (max(c[:3]),) * 3 + (c[3],)) for at, c in e["color"]]
        out[name] = e
    return out


def write_effects(vanilla: Path, put_doc, idf, prefix: str, effects: dict, textures: dict, once: dict | None = None) -> dict:
    """Particle effects: {name: emitters} (emitters as the emitters' note above describes them; and
    burst: particles all at once, no pps; streak: stretched along their flight, this much; inherit: how much of the
    effect's own motion they take, 1 unless said) on textures {key: id}, each effect and emitter <prefix>_<name>.def, their
    ids idf(name). Looping, unless `once` gives an effect's name its time (s): played once then (a burst, left to fade).
    Returns {name: id}."""
    template = read_json(vanilla.joinpath(*EMITTER_TEMPLATE))
    tv = template["$Value"]
    want = {"AccelerationFactor", "ParticlesPerSecond", "ParticleLifeSpan", "EmitterSize", "EmitterShellThickness", "ConeAngle",
            "ConeInnerAngle", "LinearVelocity", "LinearVelocityVariance", "Color", "ScatteringIntensity", "Emissivity",
            "ParticleSize", "ParticleThickness", "Offset"}
    flags = {"EnableAxisOrientedBillboard", "EnableLocalSpaceSimulation", "AlwaysVisibleInFirstPersonView", "EnhanceVisibility",
             "EnableLighting", "EnableRandomRotation"}
    if not want <= set(tv["TimeLines"]) or not flags <= set(tv["EmitterFlags"]) or "AtlasTexture" not in tv["AnimationParameters"]:
        raise Fail("the game's particle emitters aren't as they were (" + "/".join(EMITTER_TEMPLATE) + ")")

    def vec(*c):
        return dict(zip("XYZW", c))

    def emitter(name, e):
        doc = copy.deepcopy(template)
        v = doc["$Value"]
        v["Guid"] = idf(name)
        tl = v["TimeLines"]
        n = 0

        def key():
            nonlocal n
            n += 1
            return idf(f"{name}:key:{n}")

        def frame(at, value):
            return {"Key": key(), "Value": {"Value": value, "Key": at}}

        def one(t, value):   # the same all the emitter's life
            tl[t] = {"KeyFrames": {"_data": [frame(0, value)]}}

        def life(t, points):   # over each particle's life
            tl[t] = {"KeyFrames": {"_data": [frame(0, {"KeyFrames": {"_data": [frame(at, value) for at, value in points]}})]}}
        one("ParticlesPerSecond", e["pps"])
        one("ParticleLifeSpan", e["life"])
        one("EmitterSize", vec(0, 0, 0))
        one("EmitterShellThickness", 1)
        one("ConeAngle", e.get("cone", 0))
        one("ConeInnerAngle", 0)
        one("LinearVelocity", e.get("speed", 0))
        one("LinearVelocityVariance", e.get("speed_var", 0))
        one("Offset", vec(0, 0, 0))
        life("AccelerationFactor", [(0, 0), (1, 0)])
        life("ScatteringIntensity", [(0, 0), (1, 0)])
        life("Color", [(at, vec(*c)) for at, c in e["color"]])
        life("Emissivity", e["emissivity"])
        life("ParticleSize", e["radius"])
        life("ParticleThickness", e["thickness"])
        # (not AlwaysVisibleInFirstPersonView: in first person that flag squashes the particles' depth to just in front of
        # the camera, for a hand tool's own effects, so a beam drew over whatever stood between it and the player;
        #, the user's screenshot. Without it the game's depth test hides them behind things, at no cost)
        on = {"EnableLighting"}
        on |= {"EnableAxisOrientedBillboard"} if e.get("axis") else set()
        on |= {"EnableLocalSpaceSimulation"} if e.get("local") else set()
        on |= {"EnhanceVisibility"} if e.get("sharpen") else set()
        on |= {"EnableRandomRotation"} if e.get("spin") else set()
        on |= {"EnableStreaks"} if e.get("streak") else set()
        v["EmitterFlags"] = {k: k in on for k in v["EmitterFlags"]}
        v["EmissionParameters"].update({"ParticleBurst": e.get("burst", 0), "ParticleLifeSpanVariance": e["life_var"], "Direction": vec(0, 0, -1),
                                        "AngularVelocity": 0, "AngularVelocityVariance": 0,
                                        "RotationAngle": vec(0, 0, 0), "RotationAngleVariance": vec(0, 0, 0)})
        v["EmissionParameters"].pop("IsParameterDriven", None)
        v["SimulationParameters"].update({"Bounciness": 0, "AngularVelocityCollisionMultiplier": 0, "CollisionCountToKill": 0,
                                          "EmitterMotionInheritance": e.get("inherit", 1)})
        v["RenderingParameters"].update({"AmbientMultiplier": 10, "HueColorVariance": 0, "SaturationColorVariance": 0,
                                         "ValueColorVariance": 0, "SoftParticleDistanceScale": e["soft"],
                                         "ShadowParticleAlphaMultiplier": 0, "StreakMultiplier": e.get("streak", 0), "OITWeightFactor": e["oit"],
                                         "CameraSoftRadius": 0, "CameraBias": 0, "ParticleSizeVariance": 0,
                                         "DistanceScalingFactor": 0, "MaxDistanceScale": 1})
        anim = v["AnimationParameters"]
        for k in ("FlowMapTexture", "FlowMapStrength"):
            anim.pop(k, None)
        anim.update({"NumFramesInAtlas": {"X": 1, "Y": 1}, "FirstFrameIndex": 0, "NumFramesInAnimation": 1,
                     "AnimationFramerate": 1, "AnimationStartTimeVariance": 0, "AtlasTexture": "{G}" + textures[e["texture"]],
                     "TextureIsMonochromatic": True, "TextureIsAdditive": True})
        put_doc(f"{prefix}_{name}.def", doc, v["Guid"])
        return v["Guid"]

    effect_template = read_json(vanilla.joinpath(*EFFECT_TEMPLATE))
    params = effect_template["$Value"]["ParticleEmitters"][0]["Value"]["Parameters"]
    if set(params) != {"GlobalScaleFactor", "EmitterLifeTime", "EmitterStartTime", "GravityMultiplier", "WindMultiplier"}:
        raise Fail("the game's particle effects aren't as they were (" + "/".join(EFFECT_TEMPLATE) + ")")

    def effect(name, emitters):
        doc = copy.deepcopy(effect_template)
        v = doc["$Value"]
        run = (once or {}).get(name)
        v.update({"Guid": idf(name), "EffectDuration": run or BEAM_LOOP, "EffectDurationVariation": 0, "EffectMaxDistance": 400,
                  "IsLooping": run is None, "IsParameterDriven": False, "ParticleAudio": None, "ParticleLight": []})
        v["ParticleEmitters"] = [{"Key": idf(f"{name}:{k}"),
                                  "Value": {"Definition": emitter(k, e),
                                            "Parameters": {"GlobalScaleFactor": 1, "EmitterLifeTime": run or BEAM_LOOP, "EmitterStartTime": 0,
                                                           "GravityMultiplier": 0, "WindMultiplier": 0}}}
                                 for k, e in emitters.items()]
        put_doc(f"{prefix}_{name}.def", doc, v["Guid"])
        return v["Guid"]
    return {name: effect(name, emitters) for name, emitters in effects.items()}


ION = ("System", "Particles", "Blocks", "Thrusters", "IonThruster")   # the game's ion thruster flame (with tint_textured)


def tint_textured(doc, hue):
    """An additive emitter whose colour is its texture's own (its colour keyframes white or grey: the meteor explosion's
    fire, an orange fire atlas) takes the texture as brightness only (TextureIsMonochromatic) and the hue from its
    keyframes, a bright tint at each one's own brightness. Others are left as they are."""
    p = doc.get("$Value", {}).get("AnimationParameters")
    if not (isinstance(p, dict) and p.get("TextureIsAdditive") and p.get("TextureIsMonochromatic") is False):
        return
    p["TextureIsMonochromatic"] = True

    def walk(o, colour=False):
        if isinstance(o, dict):
            if colour and all(isinstance(o.get(k), (int, float)) for k in "XYZ"):
                v = max(o["X"], o["Y"], o["Z"])
                o["X"], o["Y"], o["Z"] = (round(c, 6) for c in colorsys.hsv_to_rgb(hue, 0.75, v))
                return
            for k, x in o.items():
                walk(x, colour or k == "Color")
        elif isinstance(o, list):
            for x in o:
                walk(x, colour)
    walk(doc["$Value"].get("TimeLines", {}))
