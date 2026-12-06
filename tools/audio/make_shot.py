"""Makes the turrets' shots that are made here, from nothing (no one else's sound), in Blender (numpy is Blender's). One shot,
played once a round (tools/audio/make_audio.py).
- photon: the Laser Gatling's, fifteen a second: a short soft discharge, low on purpose: a tone sweeping down
  from CHIRP's first to its second frequency over a low thump and a few milliseconds of dulled noise, all through a low-pass.
- orb: the Plasma Cannon's (and the Hand Plasma Cannon's base) before, since then a cut of a free cannon blast
  (make_audio.py PlasmaFire): not played now; one a second (orb()): TAKES of it, <out.wav> and <out>2.wav.. beside it,
  one played at random
  (turrets firing together then don't add up in step: in step, through the game's SFX bus, its compressor squashed them,
  crunchy). before it was the photon's kind, much heavier (a tone sliding 700 to 58 Hz over a thump, a burst of
  noise, a boiling rush): the user, "flat and like its from a 90's pixel shooter", "crunchy and distorted", but "the bass
  ... is good". a cannon's boom under it (BOOM: the Ion Cannon's hum buried its bass).

- photon_deep: the fixed laser gatlings' (the user: "a deeper sounding noise when it fires"): the photon's kind,
  lower and longer (its tone sweeping 380 to 70 Hz over a 44 Hz thump), in three takes (<out.wav>, <out>2.wav, <out>3.wav).

- autocannon: in make_cannon.py.

    blender --background --factory-startup --python tools/audio/make_shot.py -- photon|photon_deep|orb <out.wav>
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

KIND, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
RATE = 48000
SHOTS = {
    # length s; chirp: Hz from, to; its drop: (share of it, how fast (s))...; tone: its attack, decay (s); overtones;
    # thump: Hz, decay, gain; noise: decay, gain; the low-pass (Hz)
    "photon": dict(length=0.20, chirp=(640.0, 150.0), drop=((1.0, 0.020),), tone=(0.0012, 0.040),
                   overtones=((1, 1.0), (2, 0.30), (3, 0.08)), thump=(68.0, 0.050, 0.75), noise=(0.0045, 0.28), cutoff=1900.0),
    "photon_deep": dict(length=0.32, chirp=(380.0, 70.0), drop=((1.0, 0.030),), tone=(0.0015, 0.070),
                        overtones=((1, 1.0), (2, 0.35), (3, 0.12), (4, 0.05)), thump=(44.0, 0.090, 1.1), noise=(0.006, 0.22), cutoff=1200.0),
}
DEEP_TAKES = ((1.0, 1.0), (1.04, 0.97), (0.96, 1.03))   # (photon_deep's takes: its chirp's and thump's pitch, times)


def dulled(x, cutoff):   # (two one-pole low-passes)
    a = 1 - np.exp(-2 * np.pi * cutoff / RATE)
    for _ in range(2):
        y = np.empty_like(x)
        acc = 0.0
        for i, v in enumerate(x):
            acc += a * (v - acc)
            y[i] = acc
        x = y
    return x


def photon(out=None, pitch=1.0, low=1.0, seed=20261121):
    s = SHOTS[KIND]
    out = out or OUT
    rng = np.random.default_rng(seed)
    n = int(s["length"] * RATE)
    t = np.arange(n) / RATE
    f0, f1 = (f * pitch for f in s["chirp"])
    phase = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * sum(share * np.exp(-t / tau) for share, tau in s["drop"])) / RATE
    env = (1 - np.exp(-t / s["tone"][0])) * np.exp(-t / s["tone"][1])
    sig = sum(g * np.sin(k * phase) for k, g in s["overtones"]) * env
    f, tau, g = s["thump"]
    sig += np.sin(2 * np.pi * f * low * t) * np.exp(-t / tau) * (1 - np.exp(-t / 0.002)) * g
    sig += rng.standard_normal(n) * np.exp(-t / s["noise"][0]) * s["noise"][1]
    sig = dulled(sig, s["cutoff"])
    fade = int(0.03 * RATE)
    sig[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade))
    sig *= 0.85 / np.abs(sig).max()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((sig * 32767).astype("<i2").tobytes())
    return sig


# its takes: (the punch's tone from, to; the burst's sweep; the energy tone: shares off the first's)
TAKES = ((0.0, 0.0, 0.0, 0.0), (0.04, 0.025, 0.06, 0.03), (-0.035, -0.02, -0.05, -0.025), (0.02, -0.03, 0.03, 0.045))
# its deep boost (the user: "make the plasma cannons sound less flat when they fire... more of a louder deep
# sounding boost, so it isn't overpowered by the sound of the ion laser firing"; through the game's mixer at 10 m the shot's
# 63 and 125 Hz bands were 2 and 12 dB under the Ion Cannon's steady hum, so only its mids came through): a cannon's boom
# under it, dry (no reverb: a punch, not a rumble), starting a few ms after the shot's own crack (their peaks apart).
# kick: a tone dropping (Hz from, to; how fast, s), dying away (decay s), its octave over it (gain, decay s: the punch heard
# at 120 Hz), driven a little hard (drive; lean: uneven, so even overtones too, warm) so its overtones carry it on small
# speakers; thump: a short push of low noise (Hz from, to; decay s; gain); at: its start (s); peak: its height in the file
BOOM = dict(kick=(170.0, 55.0, 0.05), decay=0.38, octave=(0.5, 0.15), drive=3.0, lean=0.25, thump=(60.0, 200.0, 0.08, 0.5),
            at=0.006, peak=0.9, sub=0.55)   # (sub: the old punch's share now: the boom carries the low end)


def orb(take):
    """The Plasma Cannon's: its punch (the bass as before: a tone dropping to 52 Hz, a knock on it), its weight
    (a whomp of low noise), a burst of plasma (noise through a resonance sweeping down), a dim energy tone of three detuned
    voices sliding down under it, soft crackle, the orb's whoosh as it leaves, all in a space; nothing grainy low down, no
    noise flickering; its layers a few ms apart (their peaks not all at once). 1.6 s."""
    a, b, c, d = TAKES[take]
    rng = np.random.default_rng(20261124 + 101 * take)
    n, t = sk.times(1.6)
    sub = np.sin(sk.glide(t, 96.0 * (1 + a), 52.0 * (1 + b), 0.06) + take * np.pi / 2) * sk.swell(t, 0, 0.003, 0.16)
    knock = np.sin(sk.glide(t, 150.0 * (1 + a), 88.0, 0.02, at=0.004)) * sk.swell(t, 0.004, 0.0015, 0.035)

    def burst_at(tc):
        return 220 + 480 * (1 + c) * np.exp(-max(tc, 0) / 0.09)
    burst = sk.sweep_band(sk.noise(rng, n, 90, 1200), burst_at, lambda tc: 1.0 * burst_at(tc))
    burst = burst / burst.std() * sk.swell(t, 0.002, 0.003, 0.12)
    body = sk.noise(rng, n, 110, 520, 3) * sk.swell(t, 0.007, 0.006, 0.14)   # (its weight: a whomp)
    tone = np.zeros(n)
    for d in (-0.015, 0.0, 0.017):   # (three voices, a little apart: a thick tone, not a pure one)
        ph = sk.glide(t, 520 * (1 + d) * (1 + c), 92 * (1 + d) * (1 + b), 0.05) + rng.uniform(0, 6.28)
        tone += sum(np.sin(k * ph) / k for k in range(1, 7))
    tone = sk.band(tone / 3, None, 1400) * sk.swell(t, 0, 0.002, 0.09)
    crackle = sk.ticks(rng, t, 60, 0.35, 1200, 3500)
    crackle /= np.abs(crackle).max() + 1e-12

    def whoosh_at(tc):
        return 380 + 520 * np.exp(-max(tc, 0) / 0.25)
    whoosh = sk.sweep_band(sk.noise(rng, n, 150, 1800), whoosh_at, lambda tc: 0.8 * whoosh_at(tc))
    whoosh = whoosh / whoosh.std() * sk.swell(t, 0.005, 0.025, 0.28)
    air = sk.noise(rng, n, 2000, 6000) * sk.swell(t, 0, 0.004, 0.05)
    sig = (1.3 * BOOM["sub"] * sub + 0.35 * knock + 0.60 * burst + 0.45 * body + 0.26 * tone + 0.09 * crackle + 0.28 * whoosh
           + 0.03 * air)
    sig = sk.band(sk.reverb(rng, sig, 1.3, 0.22), 28, 6500)
    sig *= 10 ** (-20.0 / 20) / np.sqrt((sig ** 2).mean())   # (the shot as it was, its RMS -20 dBFS: the boost goes on top)
    f0, f1, drop = BOOM["kick"]
    at, (og, od), drive, lean = BOOM["at"], BOOM["octave"], BOOM["drive"], BOOM["lean"]
    ph = sk.glide(t, f0 * (1 + a), f1 * (1 + b), drop, at=at) + take * np.pi / 3
    kick = np.sin(ph) * sk.swell(t, at, 0.004, BOOM["decay"]) + og * np.sin(2 * ph + 0.5) * sk.swell(t, at, 0.004, od)
    kick = (np.tanh(drive * (kick + lean)) - np.tanh(drive * lean)) / np.tanh(drive)
    lo, hi, tau, g = BOOM["thump"]
    thump = sk.noise(rng, n, lo, hi) * sk.swell(t, at + 0.0005, 0.002, tau)
    boom = sk.band(kick + g * thump, 28, 900)
    sig = sig + BOOM["peak"] * boom / np.abs(boom).max()
    path = OUT if take == 0 else OUT.replace(".wav", f"{take + 1}.wav")
    sig = sk.fade_out(sig, 0.3)
    sk.report(f"MAKE_SHOT orb {path}", sk.write(path, sig, peak=min(0.95, np.abs(sig).max())))


if KIND == "orb":
    for k in range(len(TAKES)):
        orb(k)
elif KIND == "photon_deep":
    for k, (pitch, low) in enumerate(DEEP_TAKES):
        path = OUT if k == 0 else OUT.replace(".wav", f"{k + 1}.wav")
        sk.report(f"MAKE_SHOT {KIND} {path}", photon(path, pitch, low, 20261125 + k))
else:
    sk.report(f"MAKE_SHOT {KIND} {OUT}", photon())
