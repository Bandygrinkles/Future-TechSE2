"""Each weapon firing as the game plays it, through the game's own FMOD, master bank and mixer, alone and over a ship's
thrust; its loudness (BS.1770 LUFS, momentary 400 ms max and short-term 3 s max), A-weighted max, bass share and octave
bands; over thrust: how much louder the two together are than the thrust alone. Runs in Blender (numpy):

    blender --background --factory-startup --python tools/audio/turret_loudness.py -- <LASER.bank> [only-substrings ...]
        [--dist 10] [--thrust ion|hydro|atmo] [--nothrust] [--seconds 6] [--out <folder for the renders>]

A ship's thrust: the grid's thrust event (ShipMain) at full load, its parameters as the game's GridThrustEffectsComponent sets
them. The game's own turrets, hand weapons and explosions to compare.
"""
import ctypes as C
import math
import os
import sys
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import find_game2  # noqa: E402

G = find_game2()
BANKS = G.parent / "GameData" / "Vanilla" / "Content" / "Audio"
os.add_dll_directory(str(G))
core, studio = C.WinDLL(str(G / "fmod.dll")), C.WinDLL(str(G / "fmodstudio.dll"))
studio.FMOD_Studio_EventInstance_SetParameterByName.argtypes = [C.c_void_p, C.c_char_p, C.c_float, C.c_int]

args = sys.argv[sys.argv.index("--") + 1:]
def opt(name, default):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default
DIST = float(opt("--dist", 10))
THRUST = opt("--thrust", "ion")
SECONDS = float(opt("--seconds", 6))
OUT = Path(opt("--out", str(Path(os.environ.get("TEMP", ".")) / "loud3")))
OUT.mkdir(parents=True, exist_ok=True)
LASER = args[0]
ONLY = args[1:]
L = "event:/LASER/"
W = "event:/SFX/Weapons/"
SHIP = {"ion": 1, "atmo": 2, "hydro": 3}[THRUST]
THRUST_PART = ("-", "event:/SFX/Ship/ShipMain", 5.0, "loop",
               {"ShipType": SHIP, "Load": 1.0, "Mass": 60000.0, "Velocity": 30.0, "OnOff": 0.0})
# (bank, event, metres (None: the scenario's distance), mode: loop | shots a second | once, parameters)
WEAPONS = {
    "game Gatling turret/cannon": [("-", W + "Gatling/GatlingShotLoop", None, "loop", {}), ("-", W + "Gatling/GatlingRotation", None, "loop", {})],
    "game Interior turret": [("-", W + "InteriorTurret/InteriorTurretShotLoop", None, "loop", {}),
                             ("-", W + "InteriorTurret/InteriorTurretRotation", None, "loop", {})],
    "game Rocket turret 1/s": [("-", W + "RocketLauncherBlock/RocketLauncherBlockShot", None, 1.0, {})],
    "game Rocket turret 1.5/s": [("-", W + "RocketLauncherBlock/RocketLauncherBlockShot", None, 1.5, {})],
    "game rifle (hand, 1 m)": [("-", W + "Rifle/RifleShot", 1.0, 8.0, {})],
    "game rocket launcher (hand, 1 m)": [("-", W + "RocketLauncher/RocketLauncherShot", 1.0, "once", {})],
    "Plasma Cannon 1/s": [(LASER, L + "PlasmaFire", None, 61.5 / 60, {})],
    "Plasma Artillery (a shot)": [(LASER, L + "ArtilleryFire", None, "once", {})],
    "Plasma Railgun (a shot)": [(LASER, L + "RailFire", None, "once", {})],
    "Photon Autocannon 4.4/s": [(LASER, L + "AutocannonFire", None, 266.7 / 60, {})],
    "Heavy Photon Autocannon 2/s": [(LASER, L + "HeavyAutocannonFire", None, 2.0, {})],
    "Fixed Photon Autocannon 4/s": [(LASER, L + "FixedPhotonFire", None, 4.0, {})],
    "Laser CIWS (C-RAM loop)": [(LASER, L + "CiwsFire", None, "loop", {})],
    "Dual Heavy Photon Autocannon 4/s": [(LASER, L + "DualHeavyFire", None, 4.0, {})],
    "Heavy Photon Autocannon 4/s": [(LASER, L + "HeavyAutocannonFire", None, 4.0, {})],
    "Laser Gatling 15/s": [(LASER, L + "PhotonFire", None, 15.0, {})],   # (1440 a minute: a shot every 4 ticks)
    "Fixed Laser Gatling 15/s": [(LASER, L + "PhotonFireDeep", None, 15.0, {})],
    "Ion hum (tools)": [(LASER, L + "IonBeam", None, "loop", {})],
    "Ion Cannon": [(LASER, L + "IonCannonBeam", None, "loop", {})],
    "Hand Plasma Cannon (1 m)": [(LASER, L + "HandPlasmaFire", 1.0, "once", {})],
    "6 game Gatlings 10-35 m": [("-", W + "Gatling/GatlingShotLoop", 10.0 + 5 * k, "loop", {}) for k in range(6)],
    "6 game Rocket turrets 10-35 m": [("-", W + "RocketLauncherBlock/RocketLauncherBlockShot", 10.0 + 5 * k, (1.0, 0.13 * k), {}) for k in range(6)],
    "6 Plasma Cannons 10-35 m": [(LASER, L + "PlasmaFire", 10.0 + 5 * k, (61.5 / 60, 0.17 * k), {}) for k in range(6)],
    "6 Photon Autocannons 10-35 m": [(LASER, L + "AutocannonFire", 10.0 + 5 * k, (266.7 / 60, 0.037 * k), {}) for k in range(6)],
    "6 Heavy Photon Autocannons 10-35 m": [(LASER, L + "HeavyAutocannonFire", 10.0 + 5 * k, (2.0, 0.083 * k), {}) for k in range(6)],
    "6 Laser Gatlings 10-35 m": [(LASER, L + "PhotonFire", 10.0 + 5 * k, (15.0, 0.011 * k), {}) for k in range(6)],
    "6 Ion Cannons 10-35 m": [(LASER, L + "IonCannonBeam", 10.0 + 5 * k, "loop", {}) for k in range(6)],
    "game ExpMetalMetal (30 m)": [("-", "event:/SFX/Explosions/ExpMetalMetal", 30.0, "once", {"Distance": 30.0})],
    "plasma orb blast (30 m)": [(LASER, L + "PlasmaBlast", 30.0, "once", {})],
    "railgun hit (30 m)": [(LASER, L + "RailHit", 30.0, "once", {})],
    "beam hit 10/s (10 m)": [(LASER, L + "BeamHit", None, 10.0, {})],
    "game gatling impact metal 10/s": [("-", W + "Gatling/GatlingImpactMetal", None, 10.0, {})],
    "game rocket reload": [("-", W + "RocketLauncherBlock/RocketLauncherBlockReload", None, "once", {})],
    "rail charge (reload)": [(LASER, L + "RailCharge", None, "once", {})],
}


class V(C.Structure):
    _fields_ = [("x", C.c_float), ("y", C.c_float), ("z", C.c_float)]


class A(C.Structure):
    _fields_ = [("position", V), ("velocity", V), ("forward", V), ("up", V)]


def render(parts, out):
    system, low = C.c_void_p(), C.c_void_p()
    studio.FMOD_Studio_System_Create(C.byref(system), C.c_uint(0x00020311))
    studio.FMOD_Studio_System_GetCoreSystem(system, C.byref(low))
    core.FMOD_System_SetOutput(low, 5)
    core.FMOD_System_SetSoftwareFormat(low, 48000, 3, 0)
    core.FMOD_System_SetSoftwareChannels(low, 256)
    r = studio.FMOD_Studio_System_Initialize(system, 1024, 0x4, 0, C.c_char_p(str(Path(out).resolve()).encode()))
    if r:
        raise SystemExit(f"init {r}")
    files = [BANKS / "Master.bank", BANKS / "Master.strings.bank", BANKS / "SFX.bank"]
    for b in sorted({p[0] for p in parts if p[0] != "-"}):
        files += [Path(b), Path(b.replace(".bank", ".strings.bank"))]
    for f in files:
        r = studio.FMOD_Studio_System_LoadBankFile(system, C.c_char_p(str(f).encode()), 0, C.byref(C.c_void_p()))
        if r:
            raise SystemExit(f"bank {f}: {r}")
    descs = []
    for k, (_, ev, metres, mode, params) in enumerate(parts):
        d = C.c_void_p()
        r = studio.FMOD_Studio_System_GetEvent(system, C.c_char_p(ev.encode()), C.byref(d))
        if r:
            raise SystemExit(f"event {ev}: {r}")
        studio.FMOD_Studio_EventDescription_LoadSampleData(d)
        m = DIST if metres is None else metres
        side = 0.5 * k
        descs.append((d, A(V(side, 0, m), V(0, 0, 0), V(0, 0, 1), V(0, 1, 0)), mode, params))
    for _ in range(2000):
        studio.FMOD_Studio_System_Update(system)
        done = True
        for d, _, _, _ in descs:
            st = C.c_int()
            studio.FMOD_Studio_EventDescription_GetSampleLoadingState(d, C.byref(st))
            done &= st.value == 3
        if done:
            break
        time.sleep(0.002)
    me = A(V(0, 0, 0), V(0, 0, 0), V(0, 0, 1), V(0, 1, 0))
    studio.FMOD_Studio_System_SetListenerAttributes(system, 0, C.byref(me), None)
    blk, n = C.c_uint(), C.c_int()
    core.FMOD_System_GetDSPBufferSize(low, C.byref(blk), C.byref(n))

    def start(d, at, params):
        e = C.c_void_p()
        studio.FMOD_Studio_EventDescription_CreateInstance(d, C.byref(e))
        studio.FMOD_Studio_EventInstance_Set3DAttributes(e, C.byref(at))
        for name, value in params.items():
            r = studio.FMOD_Studio_EventInstance_SetParameterByName(e, name.encode(), float(value), 1)
            if r:
                print(f"  (parameter {name}: FMOD {r})")
        studio.FMOD_Studio_EventInstance_Start(e)
        return e
    held = [start(d, at, p) for d, at, mode, p in descs if mode == "loop"]
    fired = [0] * len(descs)
    t = 0.0
    step = blk.value / 48000
    while t < SECONDS:
        for i, (d, at, mode, p) in enumerate(descs):
            if mode == "once":
                if fired[i] == 0 and t >= 0.5:
                    studio.FMOD_Studio_EventInstance_Release(start(d, at, p))
                    fired[i] = 1
            elif isinstance(mode, tuple) and t >= 0.5 + mode[1] + fired[i] / mode[0]:
                studio.FMOD_Studio_EventInstance_Release(start(d, at, p))
                fired[i] += 1
            elif isinstance(mode, float) and t >= 0.5 + fired[i] / mode:
                studio.FMOD_Studio_EventInstance_Release(start(d, at, p))
                fired[i] += 1
        studio.FMOD_Studio_System_Update(system)
        t += step
    for e in held:
        studio.FMOD_Studio_EventInstance_Stop(e, 1)
    studio.FMOD_Studio_System_Release(system)
    with wave.open(str(out)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
        ch = w.getnchannels()
    return x.reshape(-1, ch).T   # (channels, samples)


FS = 48000


def biquad_mag(b, a, f):
    z = np.exp(-1j * 2 * np.pi * f / FS)
    return np.abs((b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z))


def weigh(x, kind):
    n = x.shape[1]
    f = np.fft.rfftfreq(n, 1 / FS)
    if kind == "K":
        g = biquad_mag((1.53512485958697, -2.69169618940638, 1.19839281085285), (1, -1.69065929318241, 0.73248077421585), f) * \
            biquad_mag((1.0, -2.0, 1.0), (1, -1.99004745483398, 0.99007225036621), f)
    else:
        f2 = np.maximum(f, 1e-3) ** 2
        g = (12194 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2)) * 10 ** 0.1
    return np.fft.irfft(np.fft.rfft(x, axis=1) * g, n=n, axis=1)


def window_max(power, win):   # power: per-sample summed power; the loudest win-sample mean, and where
    c = np.concatenate([[0.0], np.cumsum(power)])
    e = (c[win:] - c[:-win]) / win
    i = int(np.argmax(e))
    return 10 * np.log10(max(e[i], 1e-15)), i


BANDS = (31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000)


def measure(x):
    k = weigh(x, "K")
    pk = (k ** 2).sum(axis=0)
    m, i = window_max(pk, int(0.4 * FS))
    s, _ = window_max(pk, int(3.0 * FS))
    a = weigh(x, "A")
    am, _ = window_max((a ** 2).mean(axis=0), int(0.4 * FS))
    seg = x[:, i:i + int(0.4 * FS)].mean(axis=0)
    win = np.hanning(len(seg))
    spec = np.abs(np.fft.rfft(seg * win)) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / FS)
    norm = (win ** 2).sum() * len(seg) / 2
    tot = spec.sum() / norm
    bands = [10 * np.log10(max(spec[(f >= c / 2 ** 0.5) & (f < c * 2 ** 0.5)].sum() / norm, 1e-15)) for c in BANDS]
    low = spec[f < 150].sum() / norm / max(tot, 1e-15)
    peak = 20 * np.log10(np.abs(x).max() + 1e-12)
    return dict(M=m - 0.691, S=s - 0.691, A=am, low=low, bands=bands, peak=peak, at=i / FS)


def row(name, r):
    return (f"{name:34s} M {r['M']:6.1f}  S {r['S']:6.1f}  A {r['A']:6.1f}  pk {r['peak']:5.1f}  <150 {r['low']:4.0%} | "
            + " ".join(f"{v:6.1f}" for v in r["bands"]))


print(f"at {DIST:g} m (LUFS: M = loudest 400 ms, S = loudest 3 s; A-weighted loudest 400 ms; octave bands "
      + " ".join(f"{b:g}" for b in BANDS) + ")")
thrust = None
if "--nothrust" not in sys.argv:
    tx = render([THRUST_PART], OUT / "thrust.wav")
    thrust = measure(tx)
    print(row(f"ship thrust ({THRUST}, 5 m)", thrust), flush=True)
for name, parts in WEAPONS.items():
    if ONLY and not any(o.lower() in name.lower() for o in ONLY):
        continue
    safe = "".join(c if c.isalnum() else "_" for c in name)
    r = measure(render(parts, OUT / f"{safe}.wav"))
    line = row(name, r)
    if thrust is not None:
        both = measure(render(parts + [THRUST_PART], OUT / f"{safe}_thrust.wav"))
        line += f" || over thrust: +{both['M'] - thrust['M']:4.1f} M, bands " + " ".join(
            f"{b - t:+5.1f}" for b, t in zip(both["bands"], thrust["bands"]))
    print(line, flush=True)
