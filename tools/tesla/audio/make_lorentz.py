"""Makes the Lorentz Cannon's impact sound from nothing (no one else's sound), in Blender (numpy is Blender's):
where a bolt strikes, a few return strokes over a thump and a short rumble, a little crackle (lorentz_hit<n>.wav), several,
one at random a time (tools/audio/make_audio.py). Its shots sound as the Tesla Coil's strikes (v2, the user's choice; until
then a shorter crack of its own, made here).

    blender --background --factory-startup --python tools/tesla/audio/make_lorentz.py -- <out folder> [<how many>]
"""
import sys
import wave
from pathlib import Path

import numpy as np

args = [a for a in sys.argv[sys.argv.index("--") + 1:] if a != "--hit"]   # (--hit: what it once took to make these)
OUT, COUNT = Path(args[0]), int(args[1]) if len(args) > 1 else 3
RATE = 48000
LENGTH = 0.62   # s
MAINS = 100.0
PEAK = 0.89


def band(x, lo, hi, order=2):
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / RATE), 1e-3)
    g = 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        g = g / np.sqrt(1 + (lo / f) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def put(sig, at, piece, gain):
    i = int(at * RATE)
    n = min(len(piece), len(sig) - i)
    if n > 0:
        sig[i:i + n] += gain * piece[:n]


def sound(seed):
    rng = np.random.default_rng(seed)
    n = int(LENGTH * RATE)
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n + RATE)
    mid, high, low = band(noise, 300, 1600), band(noise, 1500, 6000), band(rng.standard_normal(n + RATE), 50, 220)
    mid, high, low = mid / mid.std(), high / high.std(), low / low.std()

    def burst(tau, length, kind, attack=0.0001):
        m = int(length * RATE)
        i = rng.integers(0, RATE)
        u = np.arange(m) / RATE
        return kind[i:i + m] * np.exp(-u / tau) * (1 - np.exp(-u / attack))

    # the crack: return strokes
    crack = np.zeros(n)
    at = 0.0
    for gain, tau in ((1.0, 0.0042), (0.7, 0.0030), (0.55, 0.0036), (0.35, 0.0026)):
        put(crack, at, 0.6 * burst(tau, 0.04, mid) + 0.6 * burst(0.6 * tau, 0.04, high), gain)
        at += rng.uniform(0.005, 0.013)
    # the thump under it
    f = 38 + 140 * np.exp(-t / 0.02)
    thump = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t / 0.11) * (1 - np.exp(-t / 0.0012))
    rumble = low[:n] * np.exp(-t / 0.16) * (1 - np.exp(-t / 0.004))
    # the crackle: sharp ticks, fewer and fewer
    tick = np.zeros(n)
    at = 0.01
    while at < LENGTH - 0.03:
        r = 320 * np.exp(-at / 0.08) + 30 * np.exp(-at / 0.3)
        at += rng.exponential(1 / r)
        g = np.exp(rng.normal(-0.4, 0.7)) * np.exp(-at / 0.14)
        put(tick, at, burst(rng.uniform(0.00015, 0.0006), 0.005, high, 0.00004) + 0.4 * burst(0.0008, 0.005, mid), min(g, 1.2))

    sig = 1.0 * crack + 1.1 * thump + 0.6 * rumble + 0.35 * tick
    sig = band(sig, 35, 7500)
    sig = np.tanh(1.2 * sig / np.abs(sig).max() * 1.5)
    fade = int(0.08 * RATE)
    sig[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade)) ** 2
    sig[:24] *= np.linspace(0, 1, 24)
    return sig * PEAK / np.abs(sig).max()


OUT.mkdir(parents=True, exist_ok=True)
for i in range(COUNT):
    s = sound(20261124 + 11 * i + 500)
    f = OUT / f"lorentz_hit{i + 1}.wav"
    with wave.open(str(f), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((s * 32767).astype("<i2").tobytes())
    spec = np.abs(np.fft.rfft(s)) ** 2
    fr = np.fft.rfftfreq(len(s), 1 / RATE)
    part = lambda lo, hi: spec[(fr >= lo) & (fr < hi)].sum() / spec.sum()   # noqa: E731
    print(f"MAKE_LORENTZ {f.name}: {LENGTH} s, under 120 Hz {part(0, 120):.0%}, 120-800 {part(120, 800):.0%}, 800-3000 {part(800, 3000):.1%}, "
          f"over 3000 {part(3000, 24000):.1%}; rms {20 * np.log10(np.sqrt((s ** 2).mean())):.1f} dB")
