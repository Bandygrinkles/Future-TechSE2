"""Helpers for the mod's own sounds, made from nothing. Run in Blender (numpy is Blender's); mono, 48 kHz.

Smooth by design: no clipping, no random flicker on noise, rounded attacks. Grainy low noise and noise flickering at
random read as crunch and distortion (the user, on the Plasma Cannon: "crunchy and distorted"), so low weight comes from
tones, body from mid noise under slow envelopes, and space from a reverb tail.
"""
import wave

import numpy as np

RATE = 48000


def times(seconds):
    n = int(round(seconds * RATE))
    return n, np.arange(n) / RATE


def band(x, lo, hi, order=2):
    """x through a band, lo to hi Hz (Butterworth-shaped, no phase shift); None: no edge there."""
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / RATE), 1e-3)
    g = np.ones_like(f)
    if hi:
        g = g / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        g = g / np.sqrt(1 + (lo / f) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def noise(rng, n, lo, hi, order=2):
    """Noise in a band, its RMS 1."""
    x = band(rng.standard_normal(n), lo, hi, order)
    return x / (x.std() + 1e-12)


def drift(rng, n, hz):
    """A smooth random curve about 0 (RMS 1), wandering about hz times a second."""
    x = band(rng.standard_normal(n), None, hz, 4)
    return x / (x.std() + 1e-12)


def swell(t, at, attack, decay):
    """Nothing before at s, rising over attack s (rounded), then dying away (decay s)."""
    u = t - at
    up = 0.5 - 0.5 * np.cos(np.pi * np.clip(u / max(attack, 1e-6), 0, 1))
    return np.where(u < 0, 0.0, up * np.exp(-np.maximum(u - attack, 0) / decay))


def span(t, start, end, rise, fall):
    """Between start and end s, rising over rise s and falling over fall s (rounded)."""
    up = 0.5 - 0.5 * np.cos(np.pi * np.clip((t - start) / rise, 0, 1))
    down = 0.5 - 0.5 * np.cos(np.pi * np.clip((end - t) / fall, 0, 1))
    return up * down


def glide(t, f0, f1, tau, at=0.0):
    """A tone's phase gliding from f0 to f1 Hz (tau s), from at s."""
    u = np.maximum(t - at, 0)
    return 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-u / tau)) / RATE


def convolve(x, ir):
    """x through an impulse response (x's length)."""
    m = len(x) + len(ir) - 1
    k = 1 << int(np.ceil(np.log2(m)))
    return np.fft.irfft(np.fft.rfft(x, k) * np.fft.rfft(ir, k), k)[:len(x)]


def modes(rng, seconds, table):
    """An impulse response: modes (Hz, gain, decay s) ringing together, each from its own phase."""
    n, t = times(seconds)
    ir = np.zeros(n)
    for f, g, d in table:
        ir += g * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / d)
    return ir


def reverb(rng, x, decay, wet, damp=(1.0, 0.65, 0.35), pre=0.010, early=((0.008, 0.45), (0.015, -0.32), (0.026, 0.24), (0.039, -0.16))):
    """x in a space: a diffuse tail decay s to -60 dB in its lows (mids and highs damp times that), after pre s, with a
    few early echoes; wet of it added (the tail's energy as x's at 1)."""
    n, t = times(pre + decay * 1.2)
    tail = np.zeros(n)
    for (lo, hi), k in zip(((None, 600), (600, 3000), (3000, None)), damp):
        tail += noise(rng, n, lo, hi) * np.exp(-6.9 * t / (decay * k))
    tail *= np.clip((t - pre) / 0.012, 0, 1)
    ir = tail / np.sqrt((tail ** 2).sum())
    for at, g in early:
        ir[int(at * RATE)] += g
    return x + wet * convolve(x, ir)


def sweep_band(x, centre, width, frame=2048, hop=256):
    """x through a resonance moving with time: centre(t) Hz, width(t) Hz (between its half-power points), frame by frame."""
    n = len(x)
    win = np.hanning(frame + 1)[:-1]
    pad = np.concatenate([np.zeros(frame), x, np.zeros(frame)])
    out, norm = np.zeros_like(pad), np.zeros_like(pad)
    f = np.maximum(np.fft.rfftfreq(frame, 1 / RATE), 1.0)
    for start in range(0, len(pad) - frame + 1, hop):
        tc = (start + frame / 2 - frame) / RATE
        c, w = centre(tc), width(tc)
        g = 1 / np.sqrt(1 + (c / w) ** 2 * (f / c - c / f) ** 2)   # (a two-pole band-pass's shape)
        seg = pad[start:start + frame] * win
        out[start:start + frame] += np.fft.irfft(np.fft.rfft(seg) * g, frame) * win
        norm[start:start + frame] += win ** 2
    return (out / np.maximum(norm, 1e-6))[frame:frame + n]


def ticks(rng, t, count, over, lo, hi, length=(0.0015, 0.004), at=0.0, bias=1.8):
    """Soft ticks (rounded bursts of noise in a band), count of them over over s from at, most at first."""
    n = len(t)
    x = np.zeros(n)
    for _ in range(count):
        i = int((at + over * rng.random() ** bias) * RATE)
        k = int(rng.uniform(*length) * RATE)
        if 0 <= i and i + k < n:
            x[i:i + k] += rng.standard_normal(k) * np.hanning(k) * rng.uniform(0.3, 1.0)
    return band(x, lo, hi)


def fade_out(x, seconds):
    k = int(seconds * RATE)
    x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
    return x


def write(path, x, peak=0.85, rms=None):
    """16-bit mono WAV, its peak at peak, or its RMS at rms dBFS (its peak no more than 0.95: takes of a sound alike in
    loudness), a rounded 2 ms start. Returns what was written."""
    x = x.copy()
    k = int(0.002 * RATE)
    x[:k] *= np.linspace(0, 1, k)
    if rms is None:
        x *= peak / np.abs(x).max()
    else:
        x *= 10 ** (rms / 20) / np.sqrt((x ** 2).mean())
        x *= min(1.0, 0.95 / np.abs(x).max())
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(np.round(x * 32767).astype("<i2").tobytes())
    return x


def report(tag, x):
    """Where its energy is, by band; its low end's level; how peaky it is."""
    spec = np.abs(np.fft.rfft(x)) ** 2
    fr = np.fft.rfftfreq(len(x), 1 / RATE)
    part = lambda lo, hi: spec[(fr >= lo) & (fr < hi)].sum() / spec.sum()   # noqa: E731
    low = band(x, None, 150, 4)
    rms = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-12)   # noqa: E731
    print(f"{tag}: {len(x) / RATE:.2f} s; under 200 Hz {part(0, 200):.0%}, 200-800 {part(200, 800):.0%}, 800-2500 {part(800, 2500):.1%}, "
          f"over 2500 {part(2500, 24000):.2%}; rms {rms(x):.1f} dB, under 150 Hz {rms(low):.1f} dB, peak/rms {20 * np.log10(np.abs(x).max()) - rms(x):.1f} dB")
