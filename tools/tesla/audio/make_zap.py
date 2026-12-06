"""Makes the Tesla Coil's strikes, from nothing (no one else's sound), in Blender (numpy is Blender's): a crack of a few return
strokes over a low thump, then the arc's buzz, ragged pulses a hundred times a second, and crackle dying away. Played once a
strike (tools/audio/make_audio.py), one of several at random, so a row of coils doesn't sound like one sample. With --strike,
the crack where it strikes instead (coil_strike<n>.wav): the return strokes over a thump and a short rumble, a little crackle
(the game's explosion sound played there before rang over everything, and the game frees those badly).

    blender --background --factory-startup --python tools/tesla/audio/make_zap.py -- <out folder> [<how many>] [--strike]
"""
import sys
import wave
from pathlib import Path

import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
STRIKE = "--strike" in args
args = [a for a in args if a != "--strike"]
OUT, COUNT = Path(args[0]), int(args[1]) if len(args) > 1 else 5
RATE = 48000
LENGTH = 1.15           # s
MAINS = 100.0           # the arc's pulses a second (the game's own electricity buzzes at 50 and 100 Hz)
PEAK = 0.89


def band(x, lo, hi, order=2):
    """x through a band, lo to hi Hz (gentle slopes, no ringing to speak of)."""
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


def slow(rng, n, hz):
    """A slow wander about 0, as fast as hz."""
    k = max(4, int(n / RATE * hz) + 3)
    return np.interp(np.arange(n), np.linspace(0, n, k), rng.standard_normal(k))


def zap(seed):
    rng = np.random.default_rng(seed)
    n = int(LENGTH * RATE)
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n + RATE)
    mid, high, low = band(noise, 280, 1500), band(noise, 1400, 5200), band(rng.standard_normal(n + RATE), 55, 210)
    mid, high, low = mid / mid.std(), high / high.std(), low / low.std()

    def burst(tau, length, kind, attack=0.00012):
        """Some noise, dying away in tau."""
        m = int(length * RATE)
        i = rng.integers(0, RATE)
        u = np.arange(m) / RATE
        return kind[i:i + m] * np.exp(-u / tau) * (1 - np.exp(-u / attack))

    # the crack: return strokes
    crack = np.zeros(n)
    at = 0.0
    for gain, tau in ((1.0, 0.0050), (0.62, 0.0034), (0.80, 0.0046), (0.45, 0.0030), (0.30, 0.0030)):
        put(crack, at, 0.62 * burst(tau, 0.05, mid) + 0.55 * burst(0.6 * tau, 0.05, high), gain)
        at += rng.uniform(0.007, 0.020)
    # the thump under it
    f = 44 + 120 * np.exp(-t / 0.022)
    thump = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t / 0.085) * (1 - np.exp(-t / 0.0015))
    rumble = low[:n] * np.exp(-t / 0.20) * (1 - np.exp(-t / 0.004))
    # the arc: ragged pulses, every other one weaker, some missing, all wandering
    env = (0.52 * np.exp(-t / 0.12) + 0.48 * np.exp(-t / 0.55)) * (1 - np.exp(-t / 0.006))
    env = env * np.clip(1 + 0.45 * slow(rng, n, 13), 0.12, 2.0)
    arc = np.zeros(n)
    at, k = 0.004, 0
    while at < LENGTH - 0.05:
        g = env[int(at * RATE)] * np.exp(rng.normal(0, 0.38)) * (0.72 if k % 2 else 1.0) * (rng.random() > 0.07)
        tau = rng.uniform(0.0009, 0.0024)
        u = np.arange(int(0.012 * RATE)) / RATE
        body = np.sin(2 * np.pi * rng.uniform(150, 230) * u) * np.exp(-u / 0.0034)
        put(arc, at, 0.60 * burst(tau, 0.012, mid) + 0.34 * burst(0.7 * tau, 0.012, high) + 0.85 * body, g)
        at += (1 + rng.normal(0, 0.035)) / MAINS
        k += 1
    # the crackle: sharp ticks, fewer and fewer
    tick = np.zeros(n)
    at = 0.01
    while at < LENGTH - 0.03:
        rate = 260 * np.exp(-at / 0.22) + 46 * np.exp(-at / 0.9)
        at += rng.exponential(1 / rate)
        g = np.exp(rng.normal(-0.4, 0.75)) * (0.6 * np.exp(-at / 0.28) + 0.4 * np.exp(-at / 0.9))
        put(tick, at, burst(rng.uniform(0.00018, 0.0007), 0.006, high, 0.00004) + 0.5 * burst(0.0009, 0.006, mid), min(g, 1.2))

    sig = 1.00 * crack + 0.95 * thump + 0.16 * rumble + 0.90 * arc + 0.46 * tick
    if STRIKE:   # (where it strikes: no arc, more rumble, the crackle short)
        sig = 1.00 * crack + 1.05 * thump + 0.55 * rumble + 0.30 * tick * np.exp(-t / 0.15)
    sig = band(sig, 32, 6800)
    sig = np.tanh(1.15 * sig / np.abs(sig).max() * 1.5)   # (rounded off a little: it holds together)
    fade = int(0.12 * RATE)
    sig[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade)) ** 2
    sig[:24] *= np.linspace(0, 1, 24)
    return sig * PEAK / np.abs(sig).max()


OUT.mkdir(parents=True, exist_ok=True)
for i in range(COUNT):
    s = zap(20261122 + 7 * i + (1000 if STRIKE else 0))
    f = OUT / (f"coil_strike{i + 1}.wav" if STRIKE else f"coil_zap{i + 1}.wav")
    with wave.open(str(f), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((s * 32767).astype("<i2").tobytes())
    spec = np.abs(np.fft.rfft(s)) ** 2
    fr = np.fft.rfftfreq(len(s), 1 / RATE)
    part = lambda lo, hi: spec[(fr >= lo) & (fr < hi)].sum() / spec.sum()   # noqa: E731
    print(f"MAKE_ZAP {f.name}: {LENGTH} s, energy under 120 Hz {part(0, 120):.0%}, 120-800 {part(120, 800):.0%}, 800-3000 {part(800, 3000):.1%}, "
          f"over 3000 {part(3000, 24000):.1%}; rms {20 * np.log10(np.sqrt((s ** 2).mean())):.1f} dB")
