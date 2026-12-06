"""Makes the cannon shots from nothing (no one else's sound), in Blender (numpy is Blender's):
- artillery: the Plasma Artillery's (make_audio.py ArtilleryFire), a tank's main gun, four takes;
- plasma: the other plasma guns' (PlasmaFire: the Plasma Cannon, the fixed plasma cannons; the Hand Plasma Cannon's
  HandPlasmaFire): the artillery's blast with a shorter report after it (the user: the artillery's \"is good\",
  for the others \"a slightly quieter version with the shorter report at the end\"; quieter in make_audio.py);
- autocannon: no longer played (the Photon Autocannon plays real rounds: cut_autocannon.py); a short crack
  measured off anti-aircraft guns (AC_REPORT), and shot() before it, kept for reference.

the user: the two "sound a little bit too similar... like a low floor-tom drum... more aggressive and distinct
... more like real tanks and auto cannons firing and less like electronic drums". The shots before were a pitched sine boom
gliding down over a quarter second (how a tom is made). Now no tone at all: gunfire is noise and pressure.
- the blast: a pressure pulse (Friedlander: up at once, falling through zero into its suction) and its echo off the ground,
  a crack of high noise on its front, the muzzle blast (noise, each band dying at its own rate: highs first), all driven
  hard (tanh: the grit and density of a real recording);
- the weight: a push of low noise (unpitched), the burning gas crackling;
- the autocannon also: the round's supersonic crack (an N-wave) before it, and its bolt slamming home just after (struck
  metal modes): "BANG-chk", higher and much shorter than the tank's;
- the tail: echoes off the ground and terrain (duller each time) and, for the artillery, a long rumble rolling away.
TAKES a little apart (band pitch, echo timing, noise), one played at random: in step several don't add up through the
game's compressor (crunch). Each as loud as the shot before it (its loudest 400 ms, A-weighted: LOUD), its peaks under
0.95 by a soft limit (not turned down).

    blender --background --factory-startup --python tools/audio/make_cannon.py -- artillery|plasma|autocannon <out.wav>   (<out>2.wav.. beside it)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

KIND, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
GUNS = {
}
# The tank guns' report (the user: the artillery and plasma shots still "like an electric drum... too clean and
# not distorted at all", with a Leopard 2 firing in a video to go by). Measured off that clip (numbers only, its sound not
# used): every band jumps up at once, the highs only 13-15 dB under the lows, and all of them hold for about 0.3 s (the
# roar); then the highs drop 10 dB and die within a second while the rumble under 500 Hz rolls on for 1.5-2 s, each band
# wobbling a few dB as it goes. Ours: noise in each band along such a curve (REPORT: band Hz, then (s, dB) points, a
# straight line in dB between them), rough, driven hard; a pressure pulse and crack on its front. No tone, no thump.
REPORT = {
    (40, 100): ((0, 0), (0.03, -3), (0.30, -6), (0.42, -12), (1.2, -20), (1.7, -28), (2.2, -42)),
    (100, 200): ((0, -6), (0.30, -8), (0.42, -15), (1.2, -21), (1.7, -30), (2.2, -44)),
    (200, 500): ((0, -8), (0.30, -10), (0.42, -16), (1.0, -19), (1.5, -28), (2.0, -44)),
    (500, 1500): ((0, -12), (0.04, -16), (0.30, -19), (0.42, -24), (1.0, -26), (1.5, -33), (2.0, -50)),
    (1500, 4000): ((0, -13), (0.25, -15), (0.40, -24), (1.0, -27), (1.5, -38), (2.0, -56)),
    (4000, 12000): ((0, -13), (0.25, -15), (0.40, -26), (0.8, -33), (1.1, -45), (1.5, -62)),
}
TANK_TAKES = ((1.0, 1.0, 20261321), (1.05, 1.06, 20261322), (0.95, 0.95, 20261323), (1.02, 1.1, 20261324))   # (band pitch, time, seed)
# artillery: the whole report; plasma: the same roar, its tail after 0.3 s run half as long (the user: "the shorter report")
GUNS["artillery"] = dict(report=True, length=2.4, loud=-24.5, tail=1.0, takes=TANK_TAKES, drive=4.0, rough=0.35)
GUNS["plasma"] = dict(GUNS["artillery"], length=1.4, tail=0.5)
# The Photon Autocannon's (the user, with NATO anti-aircraft guns firing in a video: "listen to the first 8
# seconds ... to get a better idea for how the auto cannon firing should sound"; measured off it, numbers only): each round a
# broadband crack 20-30 ms long, loudest at 200-500 Hz, its highs a few dB under, its lows (40-100 Hz) dying first; every band
# 20-25 dB down within 35 ms, and only a faint room between rounds (25 dB down); no boom, no echo thumps, no bolt heard.
AC_REPORT = {
    (40, 100): ((0, -8), (0.010, -6), (0.020, -12), (0.030, -20), (0.045, -30), (0.08, -42)),
    (100, 200): ((0, -8), (0.015, -6), (0.025, -9), (0.035, -16), (0.050, -26), (0.09, -38)),
    (200, 500): ((0, -2), (0.012, 0), (0.025, -1), (0.040, -8), (0.060, -20), (0.10, -32)),
    (500, 1500): ((0, -3), (0.010, -2), (0.020, -6), (0.030, -12), (0.045, -20), (0.08, -32)),
    (1500, 4000): ((0, -3), (0.010, -2), (0.020, -8), (0.030, -14), (0.045, -22), (0.08, -34)),
    (4000, 12000): ((0, -6), (0.010, -6), (0.020, -13), (0.030, -20), (0.045, -27), (0.08, -38)),
}
GUNS["autocannon"] = dict(report=True, curves=AC_REPORT, hold=0.0, tail=1.0, length=0.5, loud=-24.0, drive=3.5, rough=0.25,
                          pulse=0.0025, room=(-25, 0.12, 150, 3000),
                          takes=((1.0, 1.0, 20261331), (1.06, 0.95, 20261332), (0.95, 1.05, 20261333)))


def aweighted(x):
    """A-weighted RMS (dB) of x's loudest 400 ms."""
    k = int(0.4 * sk.RATE)
    e = np.convolve(x ** 2, np.ones(k), "valid")
    seg = x[int(np.argmax(e)):][:k]
    f2 = np.maximum(np.fft.rfftfreq(k, 1 / sk.RATE), 1e-3) ** 2
    ra = (12194 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    seg = np.fft.irfft(np.fft.rfft(seg) * ra * 10 ** (2.0 / 20), k)
    return 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12)


def unit(x):
    return x / (np.abs(x).max() + 1e-12)


def delayed(x, s):
    d = int(s * sk.RATE)
    y = np.zeros_like(x)
    y[d:] = x[:len(x) - d]
    return y


def shot(g, take):
    pitch, spacing, seed = g["takes"][take]
    rng = np.random.default_rng(seed)
    n, t = sk.times(g["length"])

    tp, b = g["shock"]
    u = t / tp
    pulse = np.where(u < 6, (1 - u) * np.exp(-b * u), 0.0)
    at, share = g["ground"]
    shock = pulse + share * delayed(sk.band(pulse, None, 4000), at)
    lo, hi, dec = g["crack"]
    crack = sk.noise(rng, n, lo, hi) * sk.swell(t, 0, 0.0001, dec)
    blast = sum(gain * sk.noise(rng, n, lo * pitch, hi * pitch) * sk.swell(t, 0, att, dec)
                for lo, hi, att, dec, gain in g["blast"])
    front = 0.9 * unit(shock) + 0.9 * unit(crack) + unit(blast)
    if g.get("nwave"):   # (the round's crack: an N-wave, before the muzzle's blast reaches)
        w = g["nwave"]
        nw = np.where(t < w, 1 - 2 * t / w, 0.0)
        front = delayed(front, 0.0012) + 0.8 * sk.band(nw, None, 14000) / np.abs(nw).max()
    d = g["drive"]
    blast = np.tanh(d * unit(front)) / np.tanh(d)   # (driven hard: dense and gritty, as a real recording)
    plo, phi, patt, pdec = g["push"]
    push = sk.noise(rng, n, plo, phi, 3) * sk.swell(t, 0.001, patt, pdec)
    count, over = g["gas"]
    gas = sk.ticks(rng, t, count, over, 800, 7000, length=(0.0004, 0.002), at=0.002, bias=2.5)
    layers = dict(blast=blast, push=push, gas=gas)
    if g.get("bolt"):   # (the bolt slamming home: metal struck by a short knock)
        when, table = g["bolt"]
        knock = sk.noise(rng, n, 200, 6000) * sk.swell(t, when, 0.0002, 0.0015)
        layers["bolt"] = sk.convolve(knock, sk.modes(rng, 0.15, [(f * pitch, a, dk) for f, a, dk in table]))
    dry = sum(g["mix"][k] * unit(x) for k, x in layers.items())

    early = dry * (t < 0.25)
    tail = np.zeros(n)
    for when, gain, top in g["echoes"]:   # (off the ground and terrain, each later, fainter and duller)
        m, tt = sk.times(0.04 + 0.06 * when)
        ir = rng.standard_normal(m) * np.exp(-tt / (0.01 + 0.025 * when))
        tail += gain * sk.convolve(sk.band(delayed(early, when * spacing), 40, top), ir / np.sqrt((ir ** 2).sum()))
    if g["roll"]:   # (the rumble rolling away: low noise swelling and fading, slowly uneven)
        rise, dec, gain = g["roll"]
        env = sk.swell(t, 0.04, rise, dec) * np.clip(1 + 0.35 * sk.drift(rng, n, 2.5), 0.2, None)
        tail += gain * sk.noise(rng, n, 45, 450, 3) * env * np.abs(dry).max()
    decay, wet = g["reverb"]
    sig = sk.reverb(rng, dry + tail, decay, wet, damp=(1.0, 0.5, 0.25), pre=0.010)
    sig = sk.fade_out(sk.band(sig, 30, 14000), 0.3 * g["length"] / 2.8 + 0.15)
    for _ in range(6):   # (to its loudness, its peaks held under 0.95 by a soft limit)
        sig *= 10 ** ((g["loud"] - aweighted(sig)) / 20)
        sig = 0.95 * np.tanh(sig / 0.95)
    path = OUT if take == 0 else OUT.replace(".wav", f"{take + 1}.wav")
    written = sk.write(path, sig, peak=np.abs(sig).max())
    sk.report(f"MAKE_CANNON {KIND} {path} (A {aweighted(written):.1f} dB, peak {np.abs(written).max():.2f})", written)


def report(g, take):
    """A tank gun's report: REPORT's band curves filled with noise, rough, driven hard."""
    pitch, stretch, seed = g["takes"][take]
    rng = np.random.default_rng(seed)
    n, t = sk.times(g["length"])
    hold = g.get("hold", 0.30) * stretch

    def when(s_):   # (a curve's time: the roar held as measured, the tail after it run tail times as long)
        s_ = s_ * stretch
        return s_ if s_ <= hold else hold + (s_ - hold) * g["tail"]
    sig = np.zeros(n)
    for (lo, hi), points in g.get("curves", REPORT).items():
        ts = [when(a) for a, _ in points] + [g["length"] + 1]
        dbs = [d for _, d in points] + [points[-1][1] - 30]
        env = 10 ** (np.interp(t, ts, dbs) / 20) * np.clip((t - 0.0005) / 0.002, 0, 1)
        env *= np.clip(1 + g["rough"] * sk.drift(rng, n, 9 if lo < 500 else 18), 0.15, None)   # (each band uneven)
        sig += sk.noise(rng, n, lo * pitch, hi * pitch, 3) * env
    u = t / g.get("pulse", 0.0075)   # (its front: the pressure pulse, up at once, through zero into its suction; a crack)
    pulse = np.where(u < 6, (1 - u) * np.exp(-1.4 * u), 0.0)
    crack = sk.noise(rng, n, 1500, 12000) * sk.swell(t, 0, 0.0001, 0.006)
    peak = np.abs(sig).max()
    sig += peak * (0.8 * pulse + 0.35 * crack / np.abs(crack).max())
    if g.get("room"):   # (what's left between rounds: a faint room, mids only)
        level, decay, lo, hi = g["room"]
        sig += peak * 10 ** (level / 20) * sk.noise(rng, n, lo, hi) * sk.swell(t, 0.01, 0.01, decay) / 3
    d = g["drive"]
    sig = np.tanh(d * sig / np.abs(sig).max()) / np.tanh(d)   # (driven hard: a real recording's grit)
    sig = sk.fade_out(sk.band(sig, 30, 14000), 0.25)
    for _ in range(6):   # (to its loudness, its peaks held under 0.95 by a soft limit)
        sig *= 10 ** ((g["loud"] - aweighted(sig)) / 20)
        sig = 0.95 * np.tanh(sig / 0.95)
    path = OUT if take == 0 else OUT.replace(".wav", f"{take + 1}.wav")
    written = sk.write(path, sig, peak=np.abs(sig).max())
    sk.report(f"MAKE_CANNON {KIND} {path} (A {aweighted(written):.1f} dB, peak {np.abs(written).max():.2f})", written)


for k in range(len(GUNS[KIND]["takes"])):
    (report if GUNS[KIND].get("report") else shot)(GUNS[KIND], k)
