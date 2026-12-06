"""Makes the Fixed Photon Autocannon's shot (the user: "a combination of the 3.5m photon cannon and the 2.5m plasma
turret firing sounds"): each take is the Heavy Photon Autocannon's (the M1A2 Abrams', cut_abrams.py) and the Plasma Cannon's (the
ARCHER howitzer's, cut_plasma.py), their onsets lined up and their first 300 ms as loud as each other, blended HEAVY : PLASMA,
cut to LENGTH s with a FADE s fade (it fires 4 a second). Three takes, the sources' takes paired in turn.

    blender --background --factory-startup --python tools/audio/mix_photon_shot.py -- assets/sounds
"""
import os
import sys
import wave

import numpy as np

HEAVY, PLASMA = 0.55, 0.45      # the blend (each source's first 300 ms brought to the same loudness first)
LENGTH, FADE = 0.80, 0.35       # s: each take's length and its fade out
ONSET = 0.12                    # the onset: where it first reaches this much of its peak
PRE = 0.004                     # s kept before the onset
PEAK = 0.89

folder = sys.argv[sys.argv.index("--") + 1]


def read(name):
    with wave.open(os.path.join(folder, name)) as w:
        if (w.getnchannels(), w.getsampwidth()) != (1, 2):
            raise SystemExit(f"{name}: not 16-bit mono")
        return w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def from_onset(x, rate):
    i = int(np.argmax(np.abs(x) >= ONSET * np.abs(x).max()))
    return x[max(0, i - int(PRE * rate)):]


for n, (h, p) in enumerate(zip(("heavy_autocannon_shot.wav", "heavy_autocannon_shot2.wav", "heavy_autocannon_shot3.wav"),
                               ("plasma_shot_archer.wav", "plasma_shot_archer2.wav", "plasma_shot_archer3.wav"))):
    rate, a = read(h)
    rate2, b = read(p)
    if rate != rate2:
        raise SystemExit("the sources' rates differ")
    a, b = from_onset(a, rate), from_onset(b, rate)
    m = int(0.3 * rate)
    a /= np.sqrt((a[:m] ** 2).mean())
    b /= np.sqrt((b[:m] ** 2).mean())
    k = int(LENGTH * rate)
    a, b = np.pad(a, (0, max(0, k - len(a))))[:k], np.pad(b, (0, max(0, k - len(b))))[:k]
    y = HEAVY * a + PLASMA * b
    f = int(FADE * rate)
    y[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    y *= PEAK / np.abs(y).max()
    out = os.path.join(folder, "photon_fixed_shot.wav" if n == 0 else f"photon_fixed_shot{n + 1}.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.round(y * 32767).astype("<i2").tobytes())
    print(f"MIX_PHOTON_SHOT {out}: {k / rate:.2f} s from {h} + {p}")
