"""Makes the Mk5 L.A.S.E.R Drill's atomize (assets/sounds/atomize.wav), in Blender (numpy is Blender's): each cut's sound, in
step with its effect (laserfx.drill_effects LaserDrillAtomize; the user: "a low-pitched atomize sound"): the rock
breaking up (a soft low rush, a crackle of grains thinning and falling in pitch), drawn in (a low breath swelling and darkening
over a rising undertone) and collapsing (a deep whump as the motes meet), then silent by GONE: the next cut stops it dead
(DrillToolEffectsComponent.OnMined), as soon as 0.54 s on (a right-click cut in the softest rock). Nothing much over 1.6 kHz.

    blender --background --factory-startup --python tools/audio/make_atomize.py -- <out.wav>
"""
import sys
import wave

import numpy as np

OUT = sys.argv[sys.argv.index("--") + 1]
RATE, LENGTH = 48000, 0.56
COLLAPSE = 0.38          # s: the whump (the effect's motes meet at 0.42 s; the ear likes it a touch early)
GONE = 0.50              # s: silent from here
TOP = (1600.0, 3200.0)   # Hz: full up to, nothing from
PEAK = 0.85

rng = np.random.default_rng(20261123)
n = int(RATE * LENGTH)
t = np.arange(n) / RATE


def band(x, lo, hi, order=2):
    """x through a band, lo to hi Hz (gentle slopes)."""
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / RATE), 1e-3)
    g = 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        g = g / np.sqrt(1 + (lo / f) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def noise(lo, hi):
    x = band(rng.standard_normal(n), lo, hi)
    return x / x.std()


def darkening(x, cutoff):
    """Two one-pole low-passes whose cutoff (Hz, one a sample) moves."""
    a = np.exp(-2 * np.pi * cutoff / RATE)
    for _ in range(2):
        y = np.empty_like(x)
        acc = 0.0
        for i, v in enumerate(x):
            acc = (1 - a[i]) * v + a[i] * acc
            y[i] = acc
        x = y
    return x


def glide(f):
    """A tone along a pitch (Hz, one a sample) and its 2nd and 3rd (small speakers hear those)."""
    p = 2 * np.pi * np.cumsum(f) / RATE
    return np.sin(p) + 0.42 * np.sin(2 * p + 0.5) + 0.18 * np.sin(3 * p + 1.1)


# the rock breaking up: a soft low rush, and grains crackling, fewer and lower as they're drawn in
rush = noise(40, 320) * (1 - np.exp(-t / 0.010)) * np.exp(-t / 0.11)
crackle = np.zeros(n)
for _ in range(280):
    at = 0.34 * rng.random() ** 1.7
    i = int(at * RATE)
    m = int(rng.uniform(0.002, 0.008) * RATE)
    f = rng.uniform(110, 520) * (1 - 0.5 * at / 0.34)
    tt = np.arange(m) / RATE
    crackle[i:i + m] += np.sin(2 * np.pi * f * tt + rng.uniform(0, 6.3)) * np.hanning(m) * rng.uniform(0.25, 1.0)
crackle = band(crackle, 80, 900)
crackle /= crackle.std() + 1e-12

# drawn in: a breath of low noise swelling to the collapse, darker as it goes, over an undertone rising 34 -> 50 Hz
x = np.clip(t / COLLAPSE, 0, 1)
swell = np.where(t < COLLAPSE, x ** 2.4, np.exp(-(t - COLLAPSE) / 0.012))
breath = darkening(noise(35, 1500), 800 - 650 * x) * swell
breath /= np.abs(breath).max() + 1e-12
under = glide(34 + 16 * x) * (0.25 + 0.75 * x ** 1.5) * np.where(t < COLLAPSE, 1.0, np.exp(-(t - COLLAPSE) / 0.03)) * (1 - np.exp(-t / 0.02))

# the collapse: a deep whump, 78 Hz falling to 40, and a puff of low air with it
after = np.maximum(t - COLLAPSE, 0)
on = (t >= COLLAPSE) * (1 - np.exp(-after / 0.004))
whump = glide(40 + 38 * np.exp(-after / 0.05)) * np.exp(-after / 0.075) * on
puff = noise(50, 500) * np.exp(-after / 0.022) * on

sig = 0.40 * rush + 0.16 * crackle * np.exp(-t / 0.2) + 0.50 * breath + 0.42 * under + 1.0 * whump + 0.38 * puff

F = np.fft.rfft(sig)
fr = np.fft.rfftfreq(n, 1 / RATE)
F *= np.cos(np.clip((fr - TOP[0]) / (TOP[1] - TOP[0]), 0, 1) * np.pi / 2) ** 2
F[fr < 28] = 0
sig = np.fft.irfft(F, n=n)
sig *= np.clip(t / 0.003, 0, 1) * np.cos(np.clip((t - (GONE - 0.05)) / 0.05, 0, 1) * np.pi / 2) ** 2
sig *= PEAK / np.abs(sig).max()
with wave.open(OUT, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(np.round(sig * 32767).astype("<i2").tobytes())
spec = np.abs(np.fft.rfft(sig)) ** 2
over = 10 * np.log10(spec[fr > TOP[0]].sum() / spec.sum() + 1e-12)
loudest = max(np.sqrt((sig[i:i + RATE // 50] ** 2).mean()) for i in range(0, n - RATE // 50, RATE // 200))
peak_at = np.argmax(np.abs(sig)) / RATE
print(f"MAKE_ATOMIZE {OUT}: {LENGTH} s, rms {20 * np.log10(np.sqrt((sig ** 2).mean())):.1f} dB, loudest 20 ms {20 * np.log10(loudest):.1f} dB, "
      f"peak at {peak_at:.3f} s, over {TOP[0]:.0f} Hz {over:.0f} dB of it all, below 150 Hz {10 * np.log10(spec[fr < 150].sum() / spec.sum()):.1f} dB")
