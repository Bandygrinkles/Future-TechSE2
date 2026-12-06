"""Makes the Plasma Cannon's explosion and the beams' hit, from nothing (no one else's sound), in Blender (numpy is Blender's)
(the game's own explosion and impact sounds were used before; the game keeps only 31 of an explosion sound alive
and never frees those an explosion plays, so the orbs' blasts silenced every explosion in the game after 31).
- blast: a plasma orb bursting (blast()); 1.9 s; TAKES of it, <out.wav> and <out>2.wav.. beside it, one played at random
  (several bursting together then don't add up in step: through the game's SFX bus, its compressor squashed them).
- hit: a beam or photon striking: a short soft sizzle with a tick; 0.16 s.

    blender --background --factory-startup --python tools/audio/make_blast.py -- blast|hit <out.wav>
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

KIND, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
RATE = 48000
rng = np.random.default_rng(20261122)


def band(x, lo, hi, order=2):
    """x through a band, lo to hi Hz (gentle slopes)."""
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / RATE), 1e-3)
    g = 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        g = g / np.sqrt(1 + (lo / f) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def noise(n, lo, hi):
    x = band(rng.standard_normal(n), lo, hi)
    return x / x.std()


# its takes: (the thump's low end, its drop, the boom's sweep: shares off the first's)
TAKES = ((0.0, 0.0, 0.0), (0.045, -0.05, 0.07), (-0.04, 0.06, -0.06), (0.025, 0.03, 0.04))


def blast(take):
    """A plasma orb bursting (the user: "the bass on the... explosion... is good; but the... explosion sounds
    crunchy and distorted"): its thump and rumble as before (a tone dropping 108 to 38 Hz, low noise), a cleaner crack, a
    boom (noise through a resonance sweeping down), the roar without its 5-8 Hz wobble (a sputter), a smooth sizzle (it was
    noise flickering at random, clipped), a few soft pops of debris, all in a space."""
    a, b, c = TAKES[take]
    r = np.random.default_rng(20261124 + 101 * take)
    n, t = sk.times(1.9)
    thump = np.sin(2 * np.pi * np.cumsum(38 * (1 + a) + 70 * (1 + b) * np.exp(-t / 0.05)) / RATE + take * np.pi / 2) * sk.swell(t, 0, 0.002, 0.20)
    tail = np.sin(2 * np.pi * 36 * t + 0.4 * sk.drift(r, n, 1.0)) * sk.swell(t, 0.01, 0.03, 0.45)
    crack = (0.45 * sk.noise(r, n, 700, 4500) * sk.swell(t, 0, 0.0006, 0.006)
             + 0.38 * sk.noise(r, n, 250, 1800) * sk.swell(t, 0, 0.001, 0.016))

    def boom_at(tc):
        return 160 + 450 * (1 + c) * np.exp(-max(tc, 0) / 0.12)
    boom = sk.sweep_band(sk.noise(r, n, 60, 900, 3), boom_at, lambda tc: 1.2 * boom_at(tc))
    boom = boom / boom.std() * sk.swell(t, 0.002, 0.006, 0.16)
    roar = sk.noise(r, n, 70, 900, 3) * sk.swell(t, 0.01, 0.03, 0.42) * (1 + 0.08 * sk.drift(r, n, 2.0))
    rumble = sk.noise(r, n, 30, 200, 3) * sk.swell(t, 0.02, 0.06, 0.75)   # (as before, its wobble gone)
    sizzle = sk.noise(r, n, 1500, 4200) * sk.swell(t, 0.02, 0.03, 0.30) * (1 + 0.2 * np.sin(2 * np.pi * 13 * t))
    debris = sk.ticks(r, t, 28, 0.9, 300, 2500, length=(0.003, 0.008), at=0.08, bias=1.5)
    debris /= np.abs(debris).max() + 1e-12
    sig = 1.0 * thump + 0.30 * tail + crack + 0.45 * boom + 0.40 * roar + 0.45 * rumble + 0.06 * sizzle + 0.12 * debris
    sig = sk.band(sk.reverb(r, sig, 2.2, 0.28, damp=(1.0, 0.6, 0.35)), 25, 8000)
    path = OUT if take == 0 else OUT.replace(".wav", f"{take + 1}.wav")
    sk.report(f"MAKE_BLAST blast {path}", sk.write(path, sk.fade_out(sig, 0.4), rms=-18.0))


def hit():
    n = int(0.16 * RATE)
    t = np.arange(n) / RATE
    attack = 1 - np.exp(-t / 0.0008)
    sizzle = noise(n, 1200, 3800) * np.exp(-t / 0.035) * attack * np.clip(1 + 0.9 * noise(n, 0, 120), 0, None)
    tick = noise(n, 400, 1800) * np.exp(-t / 0.004) * attack
    f = 300 + 500 * np.exp(-t / 0.01)
    tone = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t / 0.02) * attack
    sig = 0.5 * sizzle + 0.6 * tick + 0.35 * tone
    fade = int(0.05 * RATE)
    sig[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade))
    sig *= 0.85 / np.abs(sig).max()
    with wave.open(OUT, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((sig * 32767).astype("<i2").tobytes())
    return sig


if KIND == "blast":
    for k in range(len(TAKES)):
        blast(k)
else:
    sk.report(f"MAKE_BLAST {KIND} {OUT}", hit())
