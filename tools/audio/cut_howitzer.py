"""The Cruiser Turret's shot: a real field artillery piece firing, cut from a recording; the Battleship Turret's
mixes it with the Plasma Artillery's (tools/audio/mix_ship_shot.py).

Source: "1-5 Field Artillery complete Table VI certification (984477).webm", Wikimedia Commons,
https://commons.wikimedia.org/wiki/File:1-5_Field_Artillery_complete_Table_VI_certification_(984477).webm
(see assets/sounds/CREDITS.txt for its author and licence). Its 45-54 s as decoded (48 kHz stereo, not scaled: its peak
0.76) is assets/sounds/fa15_45to54.wav. The shot (48.63 s) cut out with its 2.2 s roll, mixed to mono, faded at the end,
levelled as the artillery's; TAKES of it a little apart in pitch (one played at random). The user picked the clip ("firing
from 48 to 51 seconds into the video, lets use that as the firing noise for the 10m guns").

    blender --background --factory-startup --python tools/audio/cut_howitzer.py -- assets/sounds/fa15_45to54.wav assets/sounds/howitzer_shot.wav
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

SRC, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
START = 45.0                 # the excerpt's start in the clip (s)
NEAR, LENGTH = 48.5, 2.6     # the shot: found after NEAR (s, in the clip); how long a cut (s)
PRE, FADE_IN, FADE_OUT = 0.003, 0.002, 0.8
TAKES = (1.0, 0.97, 1.03, 0.985)   # (each take's pitch: played that much faster)
LOUD = -24.5                 # dB(A), its loudest 400 ms (the Plasma Artillery's)


def aweighted(x):
    k = min(len(x), int(0.4 * sk.RATE))
    e = np.convolve(x ** 2, np.ones(k), "valid")
    seg = x[int(np.argmax(e)):][:k]
    f2 = np.maximum(np.fft.rfftfreq(k, 1 / sk.RATE), 1e-3) ** 2
    ra = (12194 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    seg = np.fft.irfft(np.fft.rfft(seg) * ra * 10 ** (2.0 / 20), k)
    return 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12)


with wave.open(SRC) as w:
    if w.getframerate() != sk.RATE:
        raise SystemExit(f"cut_howitzer: {SRC} isn't {sk.RATE} Hz")
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768
i0 = int((NEAR - START) * sk.RATE)
onset = i0 + int(np.argmax(np.abs(x[i0:]) > 0.1 * np.abs(x).max()))
print(f"CUT_HOWITZER the shot at {START + onset / sk.RATE:.4f} s")
a = onset - int(PRE * sk.RATE)
base = x[a:a + int((PRE + LENGTH + 0.2) * sk.RATE)]
for k, pitch in enumerate(TAKES):
    n = int(LENGTH * sk.RATE)
    cut = np.interp(np.arange(n) * pitch, np.arange(len(base)), base)   # (played pitch times as fast)
    cut[:int(FADE_IN * sk.RATE)] *= np.linspace(0, 1, int(FADE_IN * sk.RATE))
    cut = sk.fade_out(cut, FADE_OUT)
    cut *= 10 ** ((LOUD - aweighted(cut)) / 20)
    cut *= min(1.0, 0.95 / np.abs(cut).max())   # (turned down if its peak would pass 0.95, not clipped)
    path = OUT if k == 0 else OUT.replace(".wav", f"{k + 1}.wav")
    written = sk.write(path, cut, peak=np.abs(cut).max())
    sk.report(f"CUT_HOWITZER {path} (A {aweighted(written):.1f} dB, peak {np.abs(written).max():.2f})", written)
