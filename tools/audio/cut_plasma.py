"""The plasma guns' shot: a real howitzer's shot, cut from a recording (the user's pick, its 34-35 s).

Source: "BROLL STINGER - ARCHER (UK) and K9 Moukari (Finnish) firing rounds.webm", U.S. Air Force video by Senior Airman
Joshua Fontenot (Wikimedia Commons, public domain: a work of the U.S. federal government), the ARCHER firing at 34.07 s.
Its 33-37 s, as decoded (48 kHz stereo), is assets/sounds/archer_33to37.wav (`--decode <webm>` writes it again).
Changes: the shot from just before its bang to 35.6 s (faded from 35.0), mixed to mono, levelled; three takes a little
apart in pitch, so one a second doesn't repeat. The bang is clipped in the recording itself (kept).

    blender --background --factory-startup --python tools/audio/cut_plasma.py -- assets/sounds/archer_33to37.wav assets/sounds/plasma_shot_archer.wav
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
START, END = 33.0, 37.0          # the excerpt in the clip (s)
BANG, CUT_END, FADE_FROM = 34.065, 35.6, 35.0
PRE = 0.003
PITCHES = (1.0, 0.96, 1.04)      # each take's speed (4%: under a semitone)
LOUD = -24.6                     # dB(A), its loudest 400 ms (the made takes before it)

if ARGS[0] == "--decode":        # (Blender's aud decodes webm)
    import aud
    x = np.clip(aud.Sound(ARGS[1]).limit(START, END).data(), -1, 1)
    with wave.open(ARGS[2], "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sk.RATE)
        w.writeframes(np.round(x * 32767).astype("<i2").tobytes())
    raise SystemExit(0)
SRC, OUT = ARGS[:2]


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
        raise SystemExit(f"cut_plasma: {SRC} isn't {sk.RATE} Hz")
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768
shot = x[int((BANG - PRE - START) * sk.RATE):int((CUT_END - START) * sk.RATE)]
for k, speed in enumerate(PITCHES):
    n = int(len(shot) / speed)
    cut = np.interp(np.arange(n) * speed, np.arange(len(shot)), shot)   # (faster = higher and shorter)
    fade = int((CUT_END - FADE_FROM) / speed * sk.RATE)
    cut[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade)) ** 2
    cut *= 10 ** ((LOUD - aweighted(cut)) / 20)
    cut *= min(1.0, 0.95 / np.abs(cut).max())
    path = OUT if k == 0 else OUT.replace(".wav", f"{k + 1}.wav")
    written = sk.write(path, cut, peak=np.abs(cut).max())
    sk.report(f"CUT_PLASMA {path} (A {aweighted(written):.1f} dB, peak {np.abs(written).max():.2f})", written)
