"""Makes the Laser CIWS's firing loop (the user: "a better audio for the laser CIWS", from two real C-RAM firings,
both public domain: the U.S. Air Force's "C-RAM Test Fire" (DVIDS 580796) 9-14 s, and the U.S. Army's PACFIRE B-roll (DVIDS
977360) 19-23 s, saved as cram_9to14.wav and pacfire_19to23.wav). A steady stretch of each burst (the Phalanx's ~4300 rounds a
minute), each brought to the same loudness, blended CRAM : PACFIRE (the PACFIRE's body under the test's mid-range roar),
shelved (the test's clipped camera mic is harsh up top), then made a seamless loop: its last XFADE s crossfaded into its first.
It plays while the gun fires and fades as it stops (make_audio's IonBeam-style loop event, CiwsFire).

    blender --background --factory-startup --python tools/audio/cut_ciws.py -- assets/sounds
"""
import os
import sys
import wave

import numpy as np

folder = sys.argv[sys.argv.index("--") + 1]
CRAM = ("cram_9to14.wav", 0.80, 2.80)        # s: the test's steady stretch (its burst runs 0.25-3.75 s of the window)
PACFIRE = ("pacfire_19to23.wav", 0.40, 2.40)  # s: the PACFIRE's (it varies; its loudest 0.25 s at 1.25-2.0)
MIX = (0.6, 0.4)                              # CRAM : PACFIRE, after both are as loud (RMS)
HIGH_SHELF, LOW_SHELF = (-6.0, 3000.0), (3.0, 180.0)   # dB, Hz
XFADE = 0.15                                  # s: the loop's crossfade
PEAK = 0.85
OUT = "ciws_fire_loop.wav"


def read(name):
    with wave.open(os.path.join(folder, name)) as w:
        rate = w.getframerate()
        return rate, np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def shelves(x, rate):
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / rate), 1e-3)
    g = 10 ** ((HIGH_SHELF[0] / 20) / (1 + (HIGH_SHELF[1] / f) ** 2)) * 10 ** ((LOW_SHELF[0] / 20) / (1 + (f / LOW_SHELF[1]) ** 2))
    return np.fft.irfft(np.fft.rfft(x) * g, n=len(x))


parts = []
for name, a, b in (CRAM, PACFIRE):
    rate, x = read(name)
    seg = x[int(a * rate):int(b * rate)]
    parts.append(seg / np.sqrt((seg ** 2).mean()))
n = min(len(p) for p in parts)
y = shelves(MIX[0] * parts[0][:n] + MIX[1] * parts[1][:n], rate)
f = int(XFADE * rate)
t = np.linspace(0, np.pi / 2, f)
loop = y[:n - f].copy()
loop[:f] = y[:f] * np.sin(t) + y[n - f:] * np.cos(t)   # (equal power: the end flows into the start)
loop *= PEAK / np.abs(loop).max()
with wave.open(os.path.join(folder, OUT), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(rate)
    w.writeframes(np.round(loop * 32767).astype("<i2").tobytes())
spec = np.abs(np.fft.rfft(loop)) ** 2
fr = np.fft.rfftfreq(len(loop), 1 / rate)
print(f"CUT_CIWS {OUT}: {len(loop) / rate:.2f} s loop, the wrap's jump {abs(loop[-1] - loop[0]):.4f}, "
      f"{spec[fr > 2500].sum() / spec.sum():.0%} of its energy over 2.5 kHz, {spec[fr < 150].sum() / spec.sum():.0%} under 150 Hz")
