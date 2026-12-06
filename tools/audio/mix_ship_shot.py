"""Makes the Battleship Turret's shot (the user: "mix the new 10m shot noise with the shot sound for the 5m plasma
artillery for the 15m turret, so the 10m and 15m turrets sound different from each other"): each take is the Cruiser Turret's
(the field artillery piece's, cut_howitzer.py) and the Plasma Artillery's (the 130 mm M-46's, cut_artillery.py), their onsets
lined up and their first 300 ms as loud as each other, blended HOWITZER : ARTILLERY, cut to LENGTH s with a FADE s fade, then
levelled as the cuts are (LOUD dB(A), its loudest 400 ms). Four takes, the sources' takes paired in turn.

    blender --background --factory-startup --python tools/audio/mix_ship_shot.py -- assets/sounds
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

HOWITZER, ARTILLERY = 0.5, 0.5  # the blend (each source's first 300 ms brought to the same loudness first)
LENGTH, FADE = 3.0, 0.9         # s: each take's length and its fade out
ONSET = 0.12                    # the onset: where it first reaches this much of its peak
PRE = 0.004                     # s kept before the onset
LOUD = -23.5                    # dB(A), its loudest 400 ms (1 dB over the cuts': the bigger gun)

folder = sys.argv[sys.argv.index("--") + 1]


def read(name):
    with wave.open(os.path.join(folder, name)) as w:
        if (w.getnchannels(), w.getsampwidth()) != (1, 2):
            raise SystemExit(f"{name}: not 16-bit mono")
        return w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def from_onset(x, rate):
    i = int(np.argmax(np.abs(x) >= ONSET * np.abs(x).max()))
    return x[max(0, i - int(PRE * rate)):]


def aweighted(x, rate):
    k = min(len(x), int(0.4 * rate))
    e = np.convolve(x ** 2, np.ones(k), "valid")
    seg = x[int(np.argmax(e)):][:k]
    f2 = np.maximum(np.fft.rfftfreq(k, 1 / rate), 1e-3) ** 2
    ra = (12194 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    seg = np.fft.irfft(np.fft.rfft(seg) * ra * 10 ** (2.0 / 20), k)
    return 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12)


for n in range(4):
    h = "howitzer_shot.wav" if n == 0 else f"howitzer_shot{n + 1}.wav"
    p = "artillery_shot.wav" if n == 0 else f"artillery_shot{n + 1}.wav"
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
    y = HOWITZER * a + ARTILLERY * b
    f = int(FADE * rate)
    y[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    y *= 10 ** ((LOUD - aweighted(y, rate)) / 20)
    y *= min(1.0, 0.95 / np.abs(y).max())   # (turned down if its peak would pass 0.95, not clipped)
    out = os.path.join(folder, "battleship_shot.wav" if n == 0 else f"battleship_shot{n + 1}.wav")
    written = sk.write(out, y, peak=np.abs(y).max())
    sk.report(f"MIX_SHIP_SHOT {out}: {k / rate:.2f} s from {h} + {p} (A {aweighted(written, rate):.1f} dB, peak {np.abs(written).max():.2f})", written)
