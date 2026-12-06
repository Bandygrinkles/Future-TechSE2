"""Makes the Plasma Railgun's sounds from nothing (no one else's sound), in Blender (numpy is Blender's):
- shot: an electric crack and a whip over a deep boom, a plasma zap sliding down, the capacitors' buzz ringing out, a hiss of
  plasma and crackle dying away; 1.8 s;
- charge: its reload, as long (5 s): a capacitor charging, a whine rising from a deep hum (55 Hz, 140 before) to
  800 Hz (1450 till then) and pulsing faster, two quick blips as it's ready, then quiet (for a while the load
  below instead, set aside: back to this, slower);
- load: an artillery breech loaded with a new shell (load(), set aside), as long;
- hit: a slug striking: a sharp crack, a ringing clang of struck metal, a thump, molten metal sizzling; 1.1 s.

    blender --background --factory-startup --python tools/audio/make_rail.py -- shot|load|charge|hit <out.wav>
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

KIND, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
RATE = 48000
rng = np.random.default_rng(20261124)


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


def env(t, attack, tau, at=0.0):
    """Rising over attack s from at, then dying away (tau s)."""
    u = np.maximum(t - at, 0)
    return (1 - np.exp(-u / max(attack, 1e-4))) * np.exp(-u / tau) * (t >= at)


def sweep(t, f0, f1, tau):
    """A tone's phase sliding from f0 to f1 Hz (tau s)."""
    return 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / tau)) / RATE


def crackle(n, t, density, tau, lo=1500, hi=9000):
    """Sparse electric clicks, density a second at first, thinning out (tau s)."""
    x = np.zeros(n)
    for i in np.nonzero(rng.random(n) < density / RATE * np.exp(-t / tau))[0]:
        k = min(n - i, int(0.004 * RATE))
        x[i:i + k] += rng.standard_normal(k) * np.exp(-np.arange(k) / (0.0007 * RATE)) * rng.uniform(0.3, 1.0)
    return band(x, lo, hi)


def shot():
    n = int(1.8 * RATE)
    t = np.arange(n) / RATE
    sig = noise(n, 900, 9000) * env(t, 0.0003, 0.006) * 1.0                       # the crack
    sig += np.sin(sweep(t, 3200, 380, 0.012)) * env(t, 0.0004, 0.022) * 0.35      # the whip
    boom = np.sin(sweep(t, 58, 38, 0.18)) + 0.45 * np.sin(1.5 * sweep(t, 58, 38, 0.18))
    sig += boom * env(t, 0.003, 0.26) * 0.95                                      # the boom
    zap = sweep(t, 1500, 105, 0.11)
    sig += (np.sin(zap) + 0.45 * np.sin(2 * zap) + 0.2 * np.sin(3 * zap)) * env(t, 0.002, 0.2, 0.004) * 0.42   # the plasma zap
    buzz = sum(np.sin(k * 2 * np.pi * 118 * t + 0.3 * k) / k for k in range(1, 7)) * (1 + 0.3 * np.sin(2 * np.pi * 6.5 * t))
    sig += buzz * env(t, 0.03, 0.55, 0.01) * 0.14                                 # the capacitors ringing out
    hiss = noise(n, 250, 3200) * (1 + 0.4 * np.sin(2 * np.pi * np.cumsum(8 + 3 * np.sin(2 * np.pi * 1.3 * t)) / RATE))
    sig += hiss * env(t, 0.02, 0.42, 0.01) * 0.32                                 # plasma hissing away
    sig += crackle(n, t, 140, 0.35) * 0.9                                         # and crackling
    sig = band(sig, 28, 7000)
    fade = int(0.3 * RATE)
    sig[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade))
    return sig * 0.85 / np.abs(sig).max()


def charge():
    T, READY = 5.0, 4.62   # (its length: the reload's; the blips)
    # Hz: the whine from LOW up to HIGH (from 140 before, the user: "start at a deeper pitch and increase still as the
    # ascending hum like it currently does"; up to 1450 till then, the user: "cut it off a bit sooner around 800ish, so it sounds
    # like the noise is playing slower"); the hum under it at LOW, so it rises out of it (100 Hz till then); its pulsing speeding
    # up to PULSE Hz (24 till then: slower with it)
    LOW, HIGH, PULSE = 55.0, 800.0, 16.0
    n = int(T * RATE)
    t = np.arange(n) / RATE
    u = np.clip(t / READY, 0, 1)
    f = LOW * (HIGH / LOW) ** (u ** 0.85)                     # (the whine rising)
    ph = 2 * np.pi * np.cumsum(f) / RATE
    deep = (1 - u) ** 2                                         # (richer while it's deep: heard on small speakers too)
    whine = (np.sin(ph) + (0.25 + 0.3 * deep) * np.sin(2 * ph) + (0.08 + 0.22 * deep) * np.sin(3 * ph)
             + 0.14 * deep * np.sin(4 * ph) + 0.08 * deep * np.sin(5 * ph))
    pulse = 1 + 0.35 * np.sin(2 * np.pi * np.cumsum(6 + (PULSE - 6) * u ** 1.5) / RATE)   # (pulsing faster as it fills)
    rise = (1 - np.exp(-t / 0.35)) * (0.5 + 0.5 * u ** 1.3)
    stop = np.clip((READY + 0.06 - t) / 0.06, 0, 1)            # (cut off as it's ready)
    sig = whine * pulse * rise * stop
    hum = np.sin(2 * np.pi * LOW * t) + 0.3 * np.sin(2 * np.pi * 2 * LOW * t)
    sig += hum * (1 - np.exp(-t / 0.5)) * (0.12 + 0.1 * u) * stop
    sig += noise(n, 2000, 6000) * 0.04 * u ** 2 * stop          # (a fizz as it nears full)
    for k, (at, fb) in enumerate(((READY + 0.02, 1800.0), (READY + 0.11, 2400.0))):   # (ready: two quick blips)
        sig += np.sin(2 * np.pi * fb * t) * env(t, 0.002, 0.025, at) * 0.5
    sig = band(sig, 30, 4500)
    sig[:int(0.01 * RATE)] *= np.linspace(0, 1, int(0.01 * RATE))
    return sig * 0.6 / np.abs(sig).max()


def load():
    """Its reload (the user: "a chambering slide from an artillery bore being loaded with a new shell"): the breech
    unlocked (a clack, its latch) and slid open (hydraulics hissing, the block sliding to its stop); the shell laid in the
    tray; rammed up the bore (a long metal slide, a motor pushing, its weight rolling); seated (a deep thunk); the breech slid
    shut, closed and locked (a clank, a latch) just before it's ready (4.62 s). Heavy steel: modes damped quickly, a thud of
    mass under each strike."""
    rng2 = np.random.default_rng(20261125)
    n, t = sk.times(5.0)
    # (Hz, gain, decay s) the breech block: heavy, damped; the shell's case: hollow; the bore: a long tube
    block = ((112, 1.0, 0.16), (251, 0.8, 0.12), (433, 0.65, 0.10), (689, 0.5, 0.08), (1003, 0.38, 0.06), (1381, 0.28, 0.05),
             (1822, 0.2, 0.04), (2347, 0.14, 0.03))
    shell = ((296, 1.0, 0.22), (713, 0.7, 0.16), (1251, 0.5, 0.11), (1893, 0.35, 0.08), (2611, 0.2, 0.06))
    bore = tuple((182 * k * (1 + 0.004 * k * k), 0.9 / k ** 0.5, 0.11 / k ** 0.4) for k in range(1, 11))
    irs = {name: sk.modes(rng2, 1.0, table) for name, table in (("block", block), ("shell", shell), ("bore", bore))}

    def strike(at, ir, gain, hard, thud=None, length=0.003):   # (a blow ringing those modes; hard: its brightness, Hz)
        exc = np.zeros(n)
        i, k = int(at * RATE), int(length * RATE)
        exc[i:i + k] = rng2.standard_normal(k) * np.hanning(k)
        ring = sk.convolve(sk.band(exc, None, hard), irs[ir])
        out = ring / np.abs(ring).max()
        if thud:   # (Hz, decay s, gain: the mass behind it)
            f, d, g = thud
            out = out + g * np.sin(2 * np.pi * f * np.maximum(t - at, 0)) * sk.swell(t, at, 0.002, d)
        return gain * out

    def slide(start, end, ir, gain, bright):   # (metal sliding on metal: friction and grit ringing the modes; a resonance
        env = sk.span(t, start, end, 0.12, 0.18)  # moving from bright[0] to bright[1] Hz as it goes)
        fric = sk.noise(rng2, n, 350, 4500) * (1 + 0.35 * sk.drift(rng2, n, 25))
        grit = np.where(rng2.random(n) < 180 / RATE, rng2.uniform(-1.5, 1.5, n), 0.0)
        grit = sk.band(grit, 700, 5000)
        ring = sk.convolve((fric + 2.0 * grit / (grit.std() + 1e-12)) * env, irs[ir])
        ring /= np.abs(ring).max()

        def centre(tc):
            return bright[0] + (bright[1] - bright[0]) * min(1.0, max(0.0, (tc - start) / (end - start)))
        moving = sk.sweep_band(ring, centre, lambda tc: 0.9 * centre(tc))
        return gain * (0.4 * ring + 0.8 * moving / np.abs(moving).max())

    def hiss(start, end, gain):   # (hydraulics)
        return gain * sk.noise(rng2, n, 1200, 4500) * sk.span(t, start, end, 0.06, 0.15) * (1 + 0.1 * sk.drift(rng2, n, 4))
    ram = sk.span(t, 1.80, 3.05, 0.15, 0.10)
    ph = 2 * np.pi * np.cumsum(92 + 38 * np.clip((t - 1.8) / 1.25, 0, 1)) / RATE   # (the rammer's motor, straining up)
    motor = sk.band(sum(g * np.sin(k * ph) for k, g in ((1, 1.0), (2, 0.55), (3, 0.3), (4, 0.18), (5, 0.1))) * ram, 60, 900)
    roll = sum(np.sin(2 * np.pi * f * t + rng2.uniform(0, 6.28)) * (1 + 0.3 * sk.drift(rng2, n, 3)) for f in (47, 63, 88)) / 3
    sig = (strike(0.10, "block", 0.80, 3500, (75, 0.06, 0.5))                        # unlocked: a clack
           + strike(0.17, "block", 0.30, 5000)                                       # its latch
           + slide(0.28, 0.74, "block", 0.40, (900, 600)) + hiss(0.28, 0.70, 0.10)   # slid open
           + strike(0.77, "block", 0.70, 2500, (65, 0.08, 0.7))                      # at its stop
           + strike(1.35, "shell", 0.60, 2000, (85, 0.05, 0.5))                      # the shell laid in the tray
           + strike(1.43, "shell", 0.18, 2500)                                       # (a little bounce)
           + slide(1.85, 3.05, "bore", 1.00, (1600, 650)) + 0.16 * motor + 0.22 * roll * sk.span(t, 1.85, 3.05, 0.2, 0.1)   # rammed
           + strike(3.08, "bore", 0.70, 1500, (58, 0.12, 1.0))                       # seated: a deep thunk
           + slide(3.62, 4.12, "block", 0.40, (600, 900)) + hiss(3.62, 4.08, 0.10)   # the breech slid shut
           + strike(4.25, "block", 0.90, 3000, (62, 0.09, 0.8))                      # closed
           + strike(4.42, "block", 0.45, 6000, (90, 0.03, 0.3)))                     # locked: ready
    sig = sk.band(sk.reverb(rng2, sig, 0.7, 0.18), 35, 7000)
    sig = sk.fade_out(sig, 0.2)
    return sig * 0.85 / np.abs(sig).max()


def hit():
    n = int(1.1 * RATE)
    t = np.arange(n) / RATE
    sig = noise(n, 700, 9000) * env(t, 0.0003, 0.007) * 1.0                       # the crack
    for fq, tau, g in ((311, 0.28, 0.30), (467, 0.22, 0.22), (733, 0.16, 0.16), (1103, 0.11, 0.12), (1580, 0.07, 0.08)):
        sig += np.sin(2 * np.pi * fq * t + rng.uniform(0, 6.28)) * env(t, 0.001, tau) * g   # the clang
    sig += np.sin(sweep(t, 80, 55, 0.05)) * env(t, 0.002, 0.11) * 0.8           # the thump
    sizzle = noise(n, 2200, 8500) * (1 + 0.5 * np.sin(2 * np.pi * 23 * t))
    sig += sizzle * env(t, 0.03, 0.35, 0.02) * 0.22                              # molten metal sizzling
    sig += crackle(n, t, 90, 0.3) * 0.6
    sig = band(sig, 35, 8000)
    fade = int(0.2 * RATE)
    sig[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade))
    return sig * 0.85 / np.abs(sig).max()


sig = {"shot": shot, "load": load, "charge": charge, "hit": hit}[KIND]()
with wave.open(OUT, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes((np.clip(sig, -1, 1) * 32767).astype("<i2").tobytes())
spec = np.abs(np.fft.rfft(sig)) ** 2
fr = np.fft.rfftfreq(len(sig), 1 / RATE)
part = lambda lo, hi: spec[(fr >= lo) & (fr < hi)].sum() / spec.sum()   # noqa: E731
print(f"MAKE_RAIL {KIND} {OUT}: {len(sig) / RATE:.2f} s, energy under 200 Hz {part(0, 200):.0%}, 200-800 {part(200, 800):.0%}, "
      f"800-2500 {part(800, 2500):.1%}, over 2500 {part(2500, 24000):.2%}")
