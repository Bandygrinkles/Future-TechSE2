"""Not played (the user: the hand cannon's shot "the same as the plasma cannon turret", without this
"high-pitches whirring noise": it plays the turret's takes now).

Makes the Hand Plasma Cannon's shot (assets/sounds/hand_plasma_shot.wav), in Blender (numpy is Blender's): the Plasma
Cannon's shot with the charge let go in it (the user: no "electric charge sound when it reloads just when it
fires"): the charge's whine at its height falling away, throbbing, its deep hum and a crackle thinning out, all at the shot.
Nothing much over 2.4 kHz (the user's ears: "a high pitched treble sound" was a fault before). Its shot: the turret's,
assets/sounds/plasma_cannon_shot.wav: the mod's own tank-gun report (make_cannon.py), banging at 0 s with
the discharge; a cut of a downloaded cannon blast; plasma_orb.wav before. Any rate (read at 48 kHz).

    blender --background --factory-startup --python tools/audio/make_hand_shot.py -- <plasma_cannon_shot.wav> <out.wav>
"""
import sys
import wave

import numpy as np

SHOT, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
RATE = 48000
WHINE = (760.0, 120.0, 0.16)   # its pitch: from (the charge's height), to, how fast it falls (s)
THROB = 15.0                   # its throb (Hz: the old charge's)
ZAP = (0.004, 0.30)            # the discharge's attack and decay (s)
HUM = (55.0, 0.22)             # Hz, decay (s)
CRACKLE = (90, 0.70)           # ticks, over (s): most of them at first
LEVEL = 0.55                   # the discharge under the shot
TOP = (2400.0, 4200.0)         # Hz: full up to, nothing from
PEAK = 0.85

with wave.open(SHOT) as w:
    if (w.getnchannels(), w.getsampwidth()) != (1, 2):
        raise SystemExit(f"{SHOT}: not 16-bit mono")
    rate = w.getframerate()
    shot = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32767
if rate != RATE:   # (read at the discharge's rate)
    shot = np.interp(np.arange(0, len(shot) - 1, rate / RATE), np.arange(len(shot)), shot)
n = len(shot)
t = np.arange(n) / RATE
rng = np.random.default_rng(20261123)


def dulled(x, cutoff):
    """Two one-pole low-passes."""
    a = np.exp(-2 * np.pi * cutoff / RATE)
    for _ in range(2):
        y = np.empty_like(x)
        acc = 0.0
        for i, v in enumerate(x):
            acc = (1 - a) * v + a * acc
            y[i] = acc
        x = y
    return x


# the whine: from the charge's height falling away (its phase the integral of its pitch), its harmonics, throbbing
pitch = WHINE[1] + (WHINE[0] - WHINE[1]) * np.exp(-t / WHINE[2])
phase = 2 * np.pi * np.cumsum(pitch) / RATE
env = (1 - np.exp(-t / ZAP[0])) * np.exp(-t / ZAP[1])
throb = 1 - 0.3 * (0.5 + 0.5 * np.sin(2 * np.pi * THROB * t))
zap = (np.sin(phase) + 0.38 * np.sin(2 * phase + 0.6) + 0.16 * np.sin(3 * phase + 1.1)) * env * throb
zap += 0.8 * (np.sin(2 * np.pi * HUM[0] * t) + 0.5 * np.sin(4 * np.pi * HUM[0] * t + 0.4)) * (1 - np.exp(-t / ZAP[0])) * np.exp(-t / HUM[1])
# the crackle: short dulled ticks, thick at first, thinning out
crackle = np.zeros(n)
count, over = CRACKLE
for _ in range(count):
    i = int(over * rng.random() ** 1.8 * RATE)
    k = int(rng.uniform(0.002, 0.006) * RATE)
    if i + k < n:
        crackle[i:i + k] += rng.standard_normal(k) * np.hanning(k) * rng.uniform(0.3, 1.0)
zap += 0.9 * dulled(crackle, 2200)
F = np.fft.rfft(zap)
fr = np.fft.rfftfreq(n, 1 / RATE)
F *= np.cos(np.clip((fr - TOP[0]) / (TOP[1] - TOP[0]), 0, 1) * np.pi / 2) ** 2
F[fr < 30] = 0
zap = np.fft.irfft(F, n=n)
sig = shot / np.abs(shot).max() + LEVEL * zap / np.abs(zap).max()
sig *= np.clip(t / 0.002, 0, 1) * np.clip((t[-1] - t) / 0.02, 0, 1)
sig *= PEAK / np.abs(sig).max()
with wave.open(OUT, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(np.round(sig * 32767).astype("<i2").tobytes())
spec = np.abs(np.fft.rfft(sig)) ** 2
over_top = 10 * np.log10(spec[fr > TOP[0]].sum() / spec.sum() + 1e-12)
print(f"MAKE_HAND_SHOT {OUT}: {n / RATE:.2f} s, rms {20 * np.log10(np.sqrt((sig ** 2).mean())):.1f} dB, over 2.4 kHz {over_top:.0f} dB of it all")
