"""Makes the plasma guns' shot (the user: "remix a new sound for the plasma cannon 2.5m turret as well as the plasma
cannon fixed 5m gun and small fixed gun; use the existing shot sound for the plasma cannon, remix the new one with the 3.5m photon
auto cannon sound ... a mix between the two"): each take is the Plasma Cannon's shot till then (the ARCHER howitzer's,
cut_plasma.py; kept as it was, event PlasmaFireArcher) and the Heavy Photon Autocannon's (the M1A2 Abrams', cut_abrams.py),
their onsets lined up and their first 300 ms as loud as each other, blended PLASMA : HEAVY, cut to LENGTH s with a FADE s fade
(they fire about once a second). Three takes, the sources' takes paired in turn. mix_photon_shot.py's way, longer.

    blender --background --factory-startup --python tools/audio/mix_plasma_shot.py -- assets/sounds
"""
import os
import sys
import wave

import numpy as np

PLASMA, HEAVY = 0.5, 0.5        # the blend (each source's first 300 ms brought to the same loudness first)
LENGTH, FADE = 1.50, 0.60       # s: each take's length and its fade out (the ARCHER takes run 1.5 s; one a second)
ONSET = 0.12                    # the onset: where it first reaches this much of its peak
PRE = 0.004                     # s kept before the onset
PEAK = 0.89
SOURCES = list(zip(("plasma_shot_archer.wav", "plasma_shot_archer2.wav", "plasma_shot_archer3.wav"),
                   ("heavy_autocannon_shot.wav", "heavy_autocannon_shot2.wav", "heavy_autocannon_shot3.wav")))
OUTS = ["plasma_mix_shot.wav", "plasma_mix_shot2.wav", "plasma_mix_shot3.wav"]


def read(folder, name):
    with wave.open(os.path.join(folder, name)) as w:
        if (w.getnchannels(), w.getsampwidth()) != (1, 2):
            raise SystemExit(f"{name}: not 16-bit mono")
        return w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def from_onset(x, rate):
    i = int(np.argmax(np.abs(x) >= ONSET * np.abs(x).max()))
    return x[max(0, i - int(PRE * rate)):]


def main(folder):
    for (p, h), out in zip(SOURCES, OUTS):
        rate, a = read(folder, p)
        rate2, b = read(folder, h)
        if rate != rate2:
            raise SystemExit("the sources' rates differ")
        a, b = from_onset(a, rate), from_onset(b, rate)
        m = int(0.3 * rate)
        a /= np.sqrt((a[:m] ** 2).mean())
        b /= np.sqrt((b[:m] ** 2).mean())
        k = int(LENGTH * rate)
        a, b = np.pad(a, (0, max(0, k - len(a))))[:k], np.pad(b, (0, max(0, k - len(b))))[:k]
        y = PLASMA * a + HEAVY * b
        f = int(FADE * rate)
        y[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
        y *= PEAK / np.abs(y).max()
        path = os.path.join(folder, out)
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(np.round(y * 32767).astype("<i2").tobytes())
        print(f"MIX_PLASMA_SHOT {path}: {k / rate:.2f} s from {p} + {h}")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "assets/sounds")
