"""How loud an event is at a distance, through the game's own FMOD, master bank and mixer (the modding copy's): its peak, its
loudest 400 ms (RMS) and the same A-weighted, dBFS; the game's own events to compare (the Ion's hum carried
250 m, the game's turret fire 90; the master volume does reach mod sounds: the template's buses are the game's, by id).

    python tools/audio/loudness.py <m> <seconds> <bank or -> event:/... [<bank or -> event:/... ...]
"""
import array
import ctypes as C
import math
import os
import struct
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import find_game2  # noqa: E402

G = find_game2()
BANKS = G.parent / "GameData" / "Vanilla" / "Content" / "Audio"
os.add_dll_directory(str(G))
core, studio = C.WinDLL(str(G / "fmod.dll")), C.WinDLL(str(G / "fmodstudio.dll"))
dist, seconds = float(sys.argv[1]), float(sys.argv[2])
items = sys.argv[3:]
class V(C.Structure): _fields_ = [("x", C.c_float), ("y", C.c_float), ("z", C.c_float)]
class A(C.Structure): _fields_ = [("position", V), ("velocity", V), ("forward", V), ("up", V)]

def biquad(x, b, a):
    y = [0.0] * len(x); x1 = x2 = y1 = y2 = 0.0
    b0, b1, b2 = b; a1, a2 = a
    for i, v in enumerate(x):
        o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, o
        y[i] = o
    return y

def aweight(x, fs):
    # A-weighting as 2 high-passes at 20.6 Hz, 1 at 107.7, 1 at 737.9 and 2 low-passes at 12194 Hz (bilinear, one-pole sections)
    def hp1(x, f):
        k = math.tan(math.pi * f / fs); n = 1 / (1 + k)
        out = [0.0] * len(x); px = py = 0.0
        for i, v in enumerate(x):
            o = n * (v - px) + (1 - k) * n * py
            px, py = v, o; out[i] = o
        return out
    def lp1(x, f):
        k = math.tan(math.pi * f / fs); n = 1 / (1 + k)
        out = [0.0] * len(x); px = py = 0.0
        for i, v in enumerate(x):
            o = k * n * (v + px) + (1 - k) * n * py
            px, py = v, o; out[i] = o
        return out
    for f in (20.6, 20.6, 107.7, 737.9):
        x = hp1(x, f)
    for f in (12194, 12194):
        x = lp1(x, f)
    return [v * 1.2589 for v in x]   # +2 dB: 0 dB at 1 kHz

def render(bank, event, out):
    system, low = C.c_void_p(), C.c_void_p()
    studio.FMOD_Studio_System_Create(C.byref(system), C.c_uint(0x00020311))
    studio.FMOD_Studio_System_GetCoreSystem(system, C.byref(low))
    core.FMOD_System_SetOutput(low, 5); core.FMOD_System_SetSoftwareFormat(low, 48000, 3, 0)
    core.FMOD_System_SetSoftwareChannels(low, 256)
    studio.FMOD_Studio_System_Initialize(system, 512, 0x4, 0, C.c_char_p(str(Path(out).resolve()).encode()))
    files = [BANKS / "Master.bank", BANKS / "Master.strings.bank", BANKS / "SFX.bank"]
    if bank != "-":
        files += [Path(bank), Path(bank.replace(".bank", ".strings.bank"))]
    for f in files:
        r = studio.FMOD_Studio_System_LoadBankFile(system, C.c_char_p(str(f).encode()), 0, C.byref(C.c_void_p()))
        if r: raise SystemExit(f"bank {f}: {r}")
    d = C.c_void_p()
    r = studio.FMOD_Studio_System_GetEvent(system, C.c_char_p(event.encode()), C.byref(d))
    if r: raise SystemExit(f"event {event}: {r}")
    studio.FMOD_Studio_EventDescription_LoadSampleData(d)
    import time
    for _ in range(600):
        studio.FMOD_Studio_System_Update(system); st = C.c_int()
        studio.FMOD_Studio_EventDescription_GetSampleLoadingState(d, C.byref(st))
        if st.value == 3: break
        time.sleep(0.002)
    me = A(V(0, 0, 0), V(0, 0, 0), V(0, 0, 1), V(0, 1, 0))
    studio.FMOD_Studio_System_SetListenerAttributes(system, 0, C.byref(me), None)
    src = A(V(0, 0, dist), V(0, 0, 0), V(0, 0, 1), V(0, 1, 0))
    blk, n = C.c_uint(), C.c_int(); core.FMOD_System_GetDSPBufferSize(low, C.byref(blk), C.byref(n))
    e = C.c_void_p(); studio.FMOD_Studio_EventDescription_CreateInstance(d, C.byref(e))
    studio.FMOD_Studio_EventInstance_Set3DAttributes(e, C.byref(src)); studio.FMOD_Studio_EventInstance_Start(e)
    t = 0.0
    while t < seconds:
        studio.FMOD_Studio_System_Update(system); t += blk.value / 48000
    studio.FMOD_Studio_EventInstance_Stop(e, 1)
    studio.FMOD_Studio_System_Release(system)
    raw = Path(out).read_bytes(); fmt = raw.find(b"fmt ")
    tag, ch, rate, _, _, bits = struct.unpack("<HHIIHH", raw[fmt + 8:fmt + 24])
    data = raw.find(b"data"); size = struct.unpack("<I", raw[data + 4:data + 8])[0]
    s = array.array("h", raw[data + 8:data + 8 + size])
    mono = [(s[i] + s[i + 1]) / 65536 for i in range(0, len(s) - 1, 2)]
    return mono, rate

def level(x, rate):
    win = int(0.4 * rate); best = 0.0
    sq = [v * v for v in x]
    acc = sum(sq[:win]); best = acc
    for i in range(win, len(sq), 1):
        acc += sq[i] - sq[i - win]
        if acc > best: best = acc
    return 10 * math.log10(max(best / win, 1e-12))

bank = "-"
for it in items:
    if it.endswith(".bank") or it == "-":
        bank = it; continue
    x, rate = render(bank, it, str(Path(os.environ.get("TEMP", ".")) / "loudness_tmp.wav"))
    pk = 20 * math.log10(max(max(abs(v) for v in x), 1e-9))
    print(f"{it:58} @{dist:g} m: peak {pk:6.1f}  rms400 {level(x, rate):6.1f}  A-wtd {level(aweight(x, rate), rate):6.1f} dBFS", flush=True)
