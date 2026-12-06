"""Makes the Mk5 L.A.S.E.R Grinder's grinding loop, in Blender (numpy is Blender's): the Ion Cannon's beam hum
(make_hum.py's tones, quieter) with what it grinds being ionized over it: a crackling sizzle, a low roar breathing, a faint
electric whine. 4 s and exactly periodic (every part's frequencies multiples of 1/LENGTH, its crackles wrapped round), so it
loops without a seam.

    blender --background --factory-startup --python tools/audio/make_grind.py -- <out.wav>
"""
import sys
import wave

import numpy as np

OUT = sys.argv[sys.argv.index("--") + 1]
RATE, LENGTH = 48000, 4.0
HUM = ((38.0, 0.06), (88.0, 0.38), (88.75, 0.05), (131.75, 0.12), (176.0, 0.07), (263.75, 0.02))   # (make_hum.py's tones)
CRACKLES = 46        # a second, about
PEAK = 0.80

rng = np.random.default_rng(20261124)
n = int(RATE * LENGTH)
t = np.arange(n) / RATE
fr = np.fft.rfftfreq(n, 1 / RATE)


def band(lo, hi, tilt=0.0):
    """Periodic noise between lo and hi Hz (soft edges), its spectrum tilted (dB an octave), at most 1."""
    F = np.exp(1j * rng.uniform(0, 2 * np.pi, len(fr)))
    w = np.clip((fr - lo * 0.7) / (lo * 0.3), 0, 1) * np.clip((hi * 1.3 - fr) / (hi * 0.3), 0, 1)
    F *= w * (np.maximum(fr, 1) / lo) ** (tilt / 6.02)
    x = np.fft.irfft(F, n=n)
    return x / np.abs(x).max()


def sway(rate, depth):
    """A slow periodic wandering about 1 (no faster than rate Hz), depth deep."""
    k = np.arange(1, int(rate * LENGTH) + 1)
    s = sum(np.cos(2 * np.pi * i * t / LENGTH + rng.uniform(0, 2 * np.pi)) / np.sqrt(i) for i in k)
    return 1 + depth * s / np.abs(s).max()


hum = sum(g * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) for f, g in HUM)
roar = band(180, 900, -3) * sway(5, 0.45)
sizzle = band(1800, 7000, -2) * sway(9, 0.35)
# crackles: short bright ticks, each a little burst of the sizzle decaying in a few ms, at random times wrapped round the loop
env = np.zeros(n)
for at in rng.uniform(0, n, int(CRACKLES * LENGTH)).astype(int):
    d = int(rng.uniform(0.0015, 0.007) * RATE)
    k = np.arange(4 * d)
    env[(at + k) % n] += rng.uniform(0.3, 1.0) * np.exp(-k / d)
crackle = band(900, 9000, -1) * np.minimum(env, 1.4)
vib = 1 + 0.004 * np.sin(2 * np.pi * 6.0 * t)   # (6 Hz: 24 a loop)
phase = np.cumsum(vib) / RATE
whine = (np.sin(2 * np.pi * 1650.0 * phase) + 0.5 * np.sin(2 * np.pi * 3300.0 * phase)) * sway(3, 0.5)
sig = 0.55 * hum + 0.16 * roar + 0.13 * sizzle + 0.30 * crackle + 0.012 * whine
sig = np.tanh(sig * 1.3) / 1.3
sig *= PEAK / np.abs(sig).max()
with wave.open(OUT, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(np.round(sig * 32767).astype("<i2").tobytes())
print(f"MAKE_GRIND {OUT}: {LENGTH} s, rms {20 * np.log10(np.sqrt((sig ** 2).mean())):.1f} dB, the wrap's jump {abs(sig[0] - sig[-1]):.4f} "
      f"(largest step {np.abs(np.diff(sig)).max():.4f})")
