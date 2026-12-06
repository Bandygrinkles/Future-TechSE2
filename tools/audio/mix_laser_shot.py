"""Makes the Laser Cannon's shot. Each take blends three shots, their onsets lined up and their first 300 ms as loud as each
other, COIL : HEAVY : IFV:
- a Tesla Coil strike (coil_zap*, which the Laser Cannon fired before; event CoilZap, kept for the coil);
- the Heavy Photon Autocannon's shot (the M1A2 Abrams', cut_abrams.py);
-, the IFV Photon Autocannon's (the Fixed Photon Autocannon's, mix_photon_shot.py).
Five takes: each one strike, the other two's takes in turn.

the user: "a new remix of the tesla coil shot, with the 3.5m photon autocannon shot noise mix"., the user:
"a bit of a static crackle to the laser cannon shot sounds still, lets remix it with the IFV photon autocannon shot sound as well
as smooth out the crackle at the end". The crackle was the strike's: its tail (0.55 to 0.75 s) a quarter over 3 kHz, sparks of
it to the end. So the strike turns smooth after its crack (from SMOOTH_FROM it fades over to itself under SMOOTH_HZ) and fades
out early (COIL_FADE), and the whole take's tail goes the same way (TAIL_HZ from TAIL_FROM).

The blend is cut to LENGTH s, faded in over 3 ms (no click at its start) and out over FADE s, and levelled to LOUD dB(A): its
loudest 400 ms, as the first mix was, so the event's volume holds.

    blender --background --factory-startup --python tools/audio/mix_laser_shot.py -- assets/sounds
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

COIL, HEAVY, IFV = 0.35, 0.30, 0.35   # the blend (each source's first 300 ms brought to the same loudness first)
LENGTH, FADE, FADE_IN = 1.00, 0.45, 0.003   # s: each take's length, its fade out, its fade in
SMOOTH_FROM, SMOOTH_TO, SMOOTH_HZ = 0.12, 0.30, 1500.0   # the strike turning smooth: from, to (s), its top then
COIL_FADE = (0.35, 0.65)             # s: the strike faded out between these
TAIL_FROM, TAIL_TO, TAIL_HZ = 0.35, 0.60, 2500.0   # the whole take's tail the same way
LOUD = -23.3 # dB(A): the first mix's (its loudest 400 ms, the takes' mean)
ONSET = 0.12                         # the onset: where it first reaches this much of its peak
PRE = 0.004                          # s kept before the onset
PEAK = 0.89                          # (its peaks under this: a soft limit)
HEAVY_TAKES = ("heavy_autocannon_shot.wav", "heavy_autocannon_shot2.wav", "heavy_autocannon_shot3.wav")
IFV_TAKES = ("photon_fixed_shot.wav", "photon_fixed_shot2.wav", "photon_fixed_shot3.wav")
SOURCES = [(f"coil_zap{i}.wav", HEAVY_TAKES[(i - 1) % 3], IFV_TAKES[i % 3]) for i in range(1, 6)]
OUTS = ["laser_cannon_shot.wav"] + [f"laser_cannon_shot{i}.wav" for i in range(2, 6)]


def read(folder, name):
    with wave.open(os.path.join(folder, name)) as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, sk.RATE):
            raise SystemExit(f"{name}: not 16-bit mono at {sk.RATE} Hz")
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def from_onset(x):
    i = int(np.argmax(np.abs(x) >= ONSET * np.abs(x).max()))
    return x[max(0, i - int(PRE * sk.RATE)):]


def ramp(t, t0, t1):
    """0 before t0, 1 after t1, a smooth (cosine) rise between."""
    u = np.clip((t - t0) / (t1 - t0), 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * u)


def aweighted(x):
    k = min(len(x), int(0.4 * sk.RATE))
    e = np.convolve(x ** 2, np.ones(k), "valid")
    seg = x[int(np.argmax(e)):][:k]
    f2 = np.maximum(np.fft.rfftfreq(k, 1 / sk.RATE), 1e-3) ** 2
    ra = (12194 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    seg = np.fft.irfft(np.fft.rfft(seg) * ra * 10 ** (2.0 / 20), k)
    return 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12)


def main(folder):
    k = int(LENGTH * sk.RATE)
    t = np.arange(k) / sk.RATE
    for (c, h, f), out in zip(SOURCES, OUTS):
        parts = []
        for name in (c, h, f):
            x = from_onset(read(folder, name))
            x = x / np.sqrt((x[:int(0.3 * sk.RATE)] ** 2).mean())
            parts.append(np.pad(x, (0, max(0, k - len(x))))[:k])
        coil, heavy, ifv = parts
        w = ramp(t, SMOOTH_FROM, SMOOTH_TO)   # (the strike: its crack whole, then only what's under SMOOTH_HZ, then gone)
        coil = (1 - w) * coil + w * sk.band(coil, None, SMOOTH_HZ, 2)
        coil *= 1 - ramp(t, *COIL_FADE)
        y = COIL * coil + HEAVY * heavy + IFV * ifv
        w = ramp(t, TAIL_FROM, TAIL_TO)       # (the take's tail: smooth too)
        y = (1 - w) * y + w * sk.band(y, None, TAIL_HZ, 2)
        y *= ramp(t, 0.0, FADE_IN)
        f_ = int(FADE * sk.RATE)
        y[-f_:] *= np.cos(np.linspace(0, np.pi / 2, f_)) ** 2
        y *= 10 ** ((LOUD - aweighted(y)) / 20)   # (to its loudness; its crack's peaks then held under PEAK by a soft
        y = PEAK * np.tanh(y / PEAK)               # limit, once (again and again it wore the crack down), and back up)
        y *= 10 ** ((LOUD - aweighted(y)) / 20)
        y *= min(1.0, PEAK / np.abs(y).max())
        path = os.path.join(folder, out)
        with wave.open(path, "wb") as wv:
            wv.setnchannels(1)
            wv.setsampwidth(2)
            wv.setframerate(sk.RATE)
            wv.writeframes(np.round(y * 32767).astype("<i2").tobytes())
        print(f"MIX_LASER_SHOT {out}: {LENGTH:.2f} s from {c} + {h} + {f}: A {aweighted(y):.1f} dB, peak {np.abs(y).max():.2f}")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
