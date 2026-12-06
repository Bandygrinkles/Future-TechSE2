"""The Plasma Artillery's shot: a real 130 mm coastal gun firing, cut from a recording.

Source: "U.S. Marines From 2nd ANGLICO and the Coastal Brigade, Finnish Navy Conduct Series Fires Using 130mm 53 TK Cannon"
by Lance Cpl. Christian Salazar, U.S. Marine Corps (DVIDS video 913363), Wikimedia Commons,
https://commons.wikimedia.org/wiki/File:913363-U.S._Marines_From_2nd_ANGLICO_and_the_Coastal_Brigade,_Finnish_Navy_Conduct_Series_Fires_Using_130mm_53_TK_Cannon.webm
Public domain (a work of the U.S. federal government). Its 12-18 s as decoded (48 kHz stereo, scaled 0.4533 so its peaks
fit) is assets/sounds/tk130_12to18.wav. The shot (14.58 s) cut out with its 3 s roll, mixed to mono, faded at the end,
levelled; TAKES of it a little apart in pitch (one played at random: identical takes firing together add up in step through
the game's compressor, crunch). The user picked the clip ("from 14 to 16 seconds for the plasma artillery cannon").

    blender --background --factory-startup --python tools/audio/cut_artillery.py -- assets/sounds/tk130_12to18.wav assets/sounds/artillery_shot.wav
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

SRC, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
START = 12.0                 # the excerpt's start in the clip (s)
NEAR, LENGTH = 14.5, 3.0     # the shot: found after NEAR (s, in the clip); how long a cut (s)
PRE, FADE_IN, FADE_OUT = 0.003, 0.002, 0.6
TAKES = (1.0, 0.97, 1.03, 0.985)   # (each take's pitch: played that much faster)
LOUD = -24.5                 # dB(A), its loudest 400 ms (the shot before it)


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
        raise SystemExit(f"cut_artillery: {SRC} isn't {sk.RATE} Hz")
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768
i0 = int((NEAR - START) * sk.RATE)
onset = i0 + int(np.argmax(np.abs(x[i0:]) > 0.1 * np.abs(x).max()))
print(f"CUT_ARTILLERY the shot at {START + onset / sk.RATE:.4f} s")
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
    sk.report(f"CUT_ARTILLERY {path} (A {aweighted(written):.1f} dB, peak {np.abs(written).max():.2f})", written)
