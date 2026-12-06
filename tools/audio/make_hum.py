"""Makes the Ion Cannon's beam hum (assets/sounds/ion_beam_loop.wav), in Blender (numpy is Blender's): a steady deep hum at the
pitches of the free beam sound used before (assets/sounds/CREDITS.txt: its 88 Hz hum and its sidebands, its 38 Hz rumble),
4 s long and exactly periodic, so it loops without a seam (the user: "a bit of a snapping noise when the ion
cannon loops near the end": the 0.41 s cut of that sound swelled and dropped 20 dB every time round, and its peaks clipped).
Each tone breathes slowly (AM of a few dB, no faster than SWAY Hz); a little saturation joins them; nothing over TOP Hz.

    blender --background --factory-startup --python tools/audio/make_hum.py -- <out.wav>
"""
import sys
import wave

import numpy as np

OUT = sys.argv[sys.argv.index("--") + 1]
RATE, LENGTH = 48000, 4.0
# Hz (multiples of 1/LENGTH), gain, how much it breathes (its AM's depth). (the user: the turrets "overpower everything
# else"): its 38 Hz rumble a fifth (it was most of its energy: deep bass covers every other sound), the 44 Hz gone
TONES = ((38.0, 0.06, 0.20), (88.0, 0.38, 0.14), (88.75, 0.05, 0.0), (131.75, 0.12, 0.22), (176.0, 0.07, 0.22), (263.75, 0.02, 0.25))
SWAY = 2.5          # Hz: the fastest it breathes
DRIVE = 1.15        # the saturation
TOP = (220.0, 340.0)   # Hz: full up to, nothing from
PEAK = 0.80

rng = np.random.default_rng(20261122)
n = int(RATE * LENGTH)
t = np.arange(n) / RATE


def sway(depth):
    """A slow wandering, periodic over the loop, at most 1 in size, times depth."""
    k = np.arange(1, int(SWAY * LENGTH) + 1)
    s = sum(np.cos(2 * np.pi * i * t / LENGTH + rng.uniform(0, 2 * np.pi)) / np.sqrt(i) for i in k)
    return 1 + depth * s / np.abs(s).max()


sig = sum(g * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * sway(d) for f, g, d in TONES)
sig = np.tanh(sig * DRIVE) / DRIVE
F = np.fft.rfft(sig)
fr = np.fft.rfftfreq(n, 1 / RATE)
F *= np.cos(np.clip((fr - TOP[0]) / (TOP[1] - TOP[0]), 0, 1) * np.pi / 2) ** 2
F[0] = 0
sig = np.fft.irfft(F, n=n)
sig *= PEAK / np.abs(sig).max()
# (it starts where it passes zero going up, so its very first sample is quiet)
z = np.where((sig[:-1] <= 0) & (sig[1:] > 0))[0]
sig = np.roll(sig, -int(z[np.argmin(np.abs(sig[z + 1]))] + 1))
with wave.open(OUT, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(np.round(sig * 32767).astype("<i2").tobytes())
s = int(0.05 * RATE)
level = 20 * np.log10(np.sqrt(np.convolve(np.tile(sig, 2) ** 2, np.ones(s) / s, "same")[n // 2:n // 2 + n]))
print(f"MAKE_HUM {OUT}: {LENGTH} s, rms {20 * np.log10(np.sqrt((sig ** 2).mean())):.1f} dB, its level (over 50 ms) within "
      f"{level.max() - level.min():.1f} dB all round, the wrap's jump {abs(sig[0] - sig[-1]):.4f} (largest step "
      f"{np.abs(np.diff(sig)).max():.4f}), over 400 Hz {20 * np.log10(np.sqrt((np.abs(np.fft.rfft(sig))[fr > 400] ** 2).sum() * 2) / n + 1e-12):.0f} dB")
