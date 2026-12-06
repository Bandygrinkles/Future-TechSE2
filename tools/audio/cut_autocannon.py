"""The Photon Autocannon's shot: single rounds of a real 40 mm autocannon, cut from a recording.

Source: "Strf 90.webm" by Jorchr, Wikimedia Commons (https://commons.wikimedia.org/wiki/File:Strf_90.webm), a Stridsfordon 90
(CV90) firing on Revingehed, 2016, licensed CC BY-SA 3.0 (https://creativecommons.org/licenses/by-sa/3.0/). Its 5-10 s,
as decoded (48 kHz stereo), is assets/sounds/strf90_5to10.wav. Changes: three rounds of its 7-8.5 s burst cut out (each from
its crack to just before the next round), mixed to mono, faded at the ends, levelled. The cuts are CC BY-SA 3.0 too.
(The user, after two made-from-nothing shots sounded like "an electric snare drum".)
(the user: blend it "partially with the ARCHER artillery noise from the plasma cannon, so the auto cannon
doesn't sound as flat"): under each round, the plasma guns' ARCHER shot (cut_plasma.py's source, archer_33to37.wav beside
SRC; public domain) sped up (smaller and quicker), softened at the top, cut short, MIX dB(A) under the round.

    blender --background --factory-startup --python tools/audio/cut_autocannon.py -- assets/sounds/strf90_5to10.wav assets/sounds/autocannon_shot.wav
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

SRC, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
START = 5.0                  # the excerpt's start in the clip (s)
ROUNDS = ((7.6625, 0.222), (7.8875, 0.45), (8.3775, 0.31))   # (each round's crack in the clip, s; how long a cut)
PRE, FADE_IN, FADE_OUT = 0.003, 0.002, 0.03
LOUD = -24.0                 # dB(A), its loudest 400 ms (the shots before it)
ARCHER = "archer_33to37.wav"  # (beside SRC: its 33-37 s; cut_plasma.py's)
ARCHER_START, ARCHER_BANG = 33.0, 34.065
SPEEDS = (1.25, 1.2, 1.3)    # the ARCHER layer's speed under each round (faster = smaller, higher, shorter)
LAYER = 0.65                 # s: the layer's length (at its speed), faded out from LAYER_FADE
LAYER_FADE = 0.2
LAYER_TOP = 3500.0           # Hz: its top rolled off (its clipped bang's fizz)
MIX = -3.0                   # dB(A): the layer under the round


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
        raise SystemExit(f"cut_autocannon: {SRC} isn't {sk.RATE} Hz")
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768
with wave.open(os.path.join(os.path.dirname(SRC), ARCHER)) as w:
    y = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768
y = y[int((ARCHER_BANG - PRE - ARCHER_START) * sk.RATE):]
for k, (at, length) in enumerate(ROUNDS):
    a = int((at - PRE - START) * sk.RATE)
    cut = x[a:a + int((PRE + length) * sk.RATE)].copy()
    cut[:int(FADE_IN * sk.RATE)] *= np.linspace(0, 1, int(FADE_IN * sk.RATE))
    cut = sk.fade_out(cut, FADE_OUT)
    n = int(LAYER * sk.RATE)
    layer = sk.band(np.interp(np.arange(n) * SPEEDS[k], np.arange(len(y)), y), None, LAYER_TOP)
    f = n - int(LAYER_FADE * sk.RATE)
    layer[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    layer[:int(FADE_IN * sk.RATE)] *= np.linspace(0, 1, int(FADE_IN * sk.RATE))
    layer *= 10 ** ((aweighted(cut) + MIX - aweighted(layer)) / 20)
    cut = np.concatenate([cut, np.zeros(max(0, n - len(cut)))])
    cut[:n] += layer
    cut *= 10 ** ((LOUD - aweighted(cut)) / 20)
    cut *= min(1.0, 0.95 / np.abs(cut).max())   # (no louder than 0.95 at its peak: turned down if need be, not clipped)
    path = OUT if k == 0 else OUT.replace(".wav", f"{k + 1}.wav")
    written = sk.write(path, cut, peak=np.abs(cut).max())
    sk.report(f"CUT_AUTOCANNON {path} (A {aweighted(written):.1f} dB, peak {np.abs(written).max():.2f})", written)
