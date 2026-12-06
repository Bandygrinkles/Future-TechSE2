"""Makes the naval turrets' shots (the Cruiser's, the Battleship's, the Super-Heavy's).

the user: "not enough kick/bass... remix using the current shot sound... along with the 5m dual-heavy photon
autocannon shot sound as well as the 3.5m autocannon sound"; then the same day: it "sounds a bit metallic and like tin ... with
too much treble ... a bit more bass and less treble, use cuts from the 5m artillery and 3.5m photon autocannon".

The first mix's bass sat under 45 Hz (its boom slid to 43-50 Hz), which most speakers can't play, so what was heard was the
field artillery piece's upper mids: tinny. Now each take is mostly the Plasma Artillery's 130 mm shot (cut_artillery.py) and the
Heavy Photon Autocannon's Abrams shot (cut_abrams.py: its weight at 125 Hz, next to no treble), with a little of the turret's
own (the Cruiser's field artillery piece, cut_howitzer.py; the Battleship's blend, mix_ship_shot.py), onsets lined up, their
first 300 ms as loud as each other, blended BLEND. Then:
- nothing under 45 Hz (a steep high pass);
- its punch lifted (60-160 Hz, PUNCH) and a short kick under it (a tone sliding F0 to F1 Hz, dying over DECAY s): the bass
  one hears and feels;
- its treble turned down: everything over 1.5 kHz to TREBLE of itself, over 4 kHz half that again (the metal and the hiss);
- levelled as the cuts are (LOUD dB(A), its loudest 400 ms; peaks held under 0.95 by a soft limit).
The Super-Heavy's is the Battleship's sources played PITCH lower and longer: the biggest gun the deepest. Four takes each.
(the user: "make the shot sounds a little more distinct from each other, blend the archer shot with the 10m
turret shot noise keeping its existing report ... do the same with the abrams shot sound and the 15m turret shot sound") a
fourth source joins the blend (EXTRA, its own share, the rest as they were): the Cruiser's the ARCHER howitzer's shot
(cut_plasma.py), the Battleship's a second Abrams take (another than the one already in it, so the two thicken, not just
louder); the Super-Heavy's none.
The Fixed Artillery Cannon's (an M198 howitzer's look: tools/fixed/forge_fixed_artillery.py) is mostly the field
artillery piece's own report (cut_howitzer.py) with the ARCHER howitzer's (EXTRA) and a little of the 130 mm, no Abrams: a
howitzer's crack over its boom, a little lower and longer, its treble less cut than the turrets'. Remixed the same day (the
user: "so it has less of a high-pitched initial report and more bass, layer in the 20m super heavy turret shot sound for it"):
the Super-Heavy's finished takes (SUPERHEAVY, made first) its main layer, the field piece's and the ARCHER's cracks turned well
down, its first moments' treble softened further (SOFT), more punch, a deeper and longer kick, less treble. Remixed again that
evening (the user: "remix the 15m fixed artillery with the 20m super turret, so the 15m sounds a bit louder"): the Super-Heavy's
share 1.00 (0.80), levelled 2.5 dB louder (-21.5 dB(A), the Super-Heavy's own -23).
Its 5 m and 2 m sizes' (night, the user: "the sound can be more high-pitched versions of the 15m fixed artillery shot
for the smaller version"): PITCHED, its finished takes played faster (higher and shorter: the smaller the gun, the higher), a
little quieter.

    blender --background --factory-startup --python tools/audio/mix_naval_shot.py -- assets/sounds [kinds ...]
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

KINDS = {
    # out, own shot, blend (own, artillery, Abrams), punch gain, kick (F0, F1, tau, DECAY, share), treble, LOUD dB(A), LENGTH s, PITCH;
    # soft: (share, hold s, back s): its treble over 1.2 kHz that much of itself at its onset, for hold, all of it again by back
    "cruiser": dict(out="cruiser_shot", own="howitzer_shot", blend=(0.20, 0.45, 0.35), punch=0.9, kick=(115, 62, 0.05, 0.16, 0.8),
                    treble=0.45, loud=-24.5, length=3.0, pitch=1.0),
    "battleship": dict(out="battleship_heavy_shot", own="battleship_shot", blend=(0.20, 0.45, 0.35), punch=1.1, kick=(105, 56, 0.06, 0.20, 0.95),
                       treble=0.40, loud=-23.5, length=3.0, pitch=1.0),
    "superheavy": dict(out="superheavy_shot", own="battleship_shot", blend=(0.20, 0.45, 0.35), punch=1.3, kick=(95, 52, 0.07, 0.24, 1.1),
                       treble=0.36, loud=-23.0, length=3.6, pitch=0.90),
    "artillery": dict(out="artillery_cannon_shot", own="howitzer_shot", blend=(0.15, 0.25, 0.20), punch=1.4, kick=(90, 48, 0.07, 0.28, 1.2),
                      treble=0.48, loud=-21.5, length=3.6, pitch=0.96, soft=(0.45, 0.04, 0.25)),
}
ONSET, PRE = 0.12, 0.004        # the onset: where it first reaches this much of its peak; s kept before it
FADE = 0.9                      # s: each take's fade out
ARTILLERY = ["artillery_shot.wav"] + [f"artillery_shot{k}.wav" for k in (2, 3, 4)]
ABRAMS = ["heavy_autocannon_shot.wav", "heavy_autocannon_shot2.wav", "heavy_autocannon_shot3.wav"]
ARCHER = ["plasma_shot_archer.wav", "plasma_shot_archer2.wav", "plasma_shot_archer3.wav"]
SUPERHEAVY = ["superheavy_shot.wav"] + [f"superheavy_shot{k}.wav" for k in (2, 3, 4)]   # (this script's own, made before the artillery's)
EXTRA = {   # a kind's further sources: their takes (take n plays the n-th, in turn) and their shares in the blend
    "cruiser": [(ARCHER, 0.45)],
    "battleship": [(ABRAMS[1:] + ABRAMS[:1], 0.40)],   # (take n: the Abrams take after the one in its blend)
    "artillery": [(ARCHER[1:] + ARCHER[:1], 0.10),     # (another ARCHER take than the Cruiser's at each n)
                  (SUPERHEAVY[1:] + SUPERHEAVY[:1], 1.00)],
}

PITCHED = {   # a kind made from another's finished takes (made first): played pitch times as fast, levelled to loud dB(A)
    "artillery5": dict(out="artillery_cannon5_shot", src="artillery_cannon_shot", pitch=1.30, loud=-22.5, length=2.8),
    "artillery2": dict(out="artillery_cannon2_shot", src="artillery_cannon_shot", pitch=1.75, loud=-23.5, length=2.0),
}

folder = sys.argv[sys.argv.index("--") + 1]
only = sys.argv[sys.argv.index("--") + 2:]   # (just these kinds; all without)


def read(name):
    with wave.open(os.path.join(folder, name)) as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, sk.RATE):
            raise SystemExit(f"{name}: not 16-bit mono at {sk.RATE} Hz")
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def from_onset(x):
    i = int(np.argmax(np.abs(x) >= ONSET * np.abs(x).max()))
    return x[max(0, i - int(PRE * sk.RATE)):]


def lowered(x, pitch):
    """x played pitch times as fast (below 1: lower and longer)."""
    if pitch == 1.0:
        return x
    src = np.arange(0, len(x) - 1, pitch)
    return np.interp(src, np.arange(len(x)), x)


def aweighted(x):
    k = min(len(x), int(0.4 * sk.RATE))
    e = np.convolve(x ** 2, np.ones(k), "valid")
    seg = x[int(np.argmax(e)):][:k]
    f2 = np.maximum(np.fft.rfftfreq(k, 1 / sk.RATE), 1e-3) ** 2
    ra = (12194 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    seg = np.fft.irfft(np.fft.rfft(seg) * ra * 10 ** (2.0 / 20), k)
    return 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12)


def bands(x):
    """Its loudest 400 ms by octave (31.5 Hz to 8 kHz), dB of its whole."""
    k = int(0.4 * sk.RATE)
    e = np.convolve(x ** 2, np.ones(k), "valid")
    seg = x[int(np.argmax(e)):][:k]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / sk.RATE)
    return [round(10 * np.log10(spec[(f >= lo) & (f < 2 * lo)].sum() / spec.sum() + 1e-12), 1) for lo in (31, 63, 125, 250, 500, 1000, 2000, 4000, 8000)]


def softened(y, share, hold, back):
    """Its treble (over 1.2 kHz) share of itself for its first hold s, all of it again by back s."""
    t = np.arange(len(y)) / sk.RATE
    w = share + (1 - share) * np.clip((t - hold) / (back - hold), 0, 1)
    low = sk.band(y, None, 1200, 2)
    return low + w * (y - low)


def tilt(y, treble):
    """Everything over 1.5 kHz to treble of itself, over 4 kHz half that again."""
    low = sk.band(y, None, 1500, 2)
    y = low + treble * (y - low)
    low4 = sk.band(y, None, 4000, 2)
    return low4 + 0.5 * (y - low4)


for kind, g in KINDS.items():
    if only and kind not in only:
        continue
    for n in range(4):
        own = g["own"] + ("" if n == 0 else str(n + 1)) + ".wav"
        parts = [own, ARTILLERY[n % 4], ABRAMS[n % 3]]
        shares = list(g["blend"])
        for takes, share in EXTRA.get(kind, []):
            parts.append(takes[n % len(takes)])
            shares.append(share)
        k = int(g["length"] * sk.RATE)
        y = np.zeros(k)
        for share, name in zip(shares, parts):
            x = lowered(from_onset(read(name)), g["pitch"])
            x = x / np.sqrt((x[:int(0.3 * sk.RATE)] ** 2).mean())
            y += share * np.pad(x, (0, max(0, k - len(x))))[:k]
        y = sk.band(y, 45, None, 4)                      # (nothing under 45 Hz)
        y = y + g["punch"] * sk.band(y, 60, 160, 2)      # (its punch)
        f0, f1, tau, decay, share = g["kick"]
        _, t = sk.times(g["length"])
        rng = np.random.default_rng(1000 * n + len(kind))
        f0 *= 1 + 0.03 * (rng.random() - 0.5)   # (each take's kick a little apart in pitch: takes in step don't pile up)
        kick = np.sin(sk.glide(t, f0, f1, tau) + rng.random() * np.pi / 2) * sk.swell(t, 0.002, 0.004, decay)
        y = y + share * np.sqrt((y[:int(0.3 * sk.RATE)] ** 2).mean()) * kick * np.sqrt(2)
        if "soft" in g:
            y = softened(y, *g["soft"])
        y = tilt(y, g["treble"])
        y = sk.band(y, 45, None, 2)
        y = sk.fade_out(y, FADE)
        for _ in range(6):   # (to its loudness, its peaks held under 0.95 by a soft limit)
            y *= 10 ** ((g["loud"] - aweighted(y)) / 20)
            y = 0.95 * np.tanh(y / 0.95)
        out = os.path.join(folder, g["out"] + ("" if n == 0 else str(n + 1)) + ".wav")
        written = sk.write(out, y, peak=np.abs(y).max())
        print(f"MIX_NAVAL_SHOT {kind} {os.path.basename(out)} from {' + '.join(parts)}: A {aweighted(written):.1f} dB, "
              f"peak {np.abs(written).max():.2f}, octaves 31..8k {bands(written)}")


for kind, g in PITCHED.items():   # (after KINDS: their sources' takes made first)
    if only and kind not in only:
        continue
    for n in range(4):
        name = g["src"] + ("" if n == 0 else str(n + 1)) + ".wav"
        y = lowered(read(name), g["pitch"])[:int(g["length"] * sk.RATE)]
        y = sk.band(y, 45, None, 2)
        y = sk.fade_out(y, FADE * min(1.0, g["length"] / 3.0))
        for _ in range(6):
            y *= 10 ** ((g["loud"] - aweighted(y)) / 20)
            y = 0.95 * np.tanh(y / 0.95)
        out = os.path.join(folder, g["out"] + ("" if n == 0 else str(n + 1)) + ".wav")
        written = sk.write(out, y, peak=np.abs(y).max())
        print(f"MIX_NAVAL_SHOT {kind} {os.path.basename(out)} from {name} x{g['pitch']:g}: A {aweighted(written):.1f} dB, "
              f"peak {np.abs(written).max():.2f}, {len(written) / sk.RATE:.2f} s, octaves 31..8k {bands(written)}")
