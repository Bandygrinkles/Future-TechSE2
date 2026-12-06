"""The Fixed Laser Gatlings' firing loop (the user: the laser gatling's sound "doesn't loop properly... it sounds
like a pulse spaced out by 1 full second before looping a shot from the next barrel, so it sounds like half of them aren't
firing"). Their weapon audio is their turret's, a looped fire sound (FireAudioIsLooped: the game plays one instance and
starts it again only once it has ended), but their sound was the 0.32 s deep photon shot: one shot heard, then a gap.
Now a seamless train of those shots at the guns' own rate (RATE a second: 7200 a minute is a shot every 2 ticks), the
three takes in a shuffled turn, each a little apart in level, its tails wrapped round so the loop has no seam; as loud
(RMS) as the CIWS's loop. make_audio's PhotonFireDeepLoop plays it while they fire and fades it as they stop.

    blender --background --factory-startup --python tools/audio/make_photon_loop.py -- assets/sounds
"""
import os
import sys
import wave

import numpy as np

folder = sys.argv[sys.argv.index("--") + 1]
TAKES = ["photon_deep_shot.wav", "photon_deep_shot2.wav", "photon_deep_shot3.wav"]
RATE = 30                       # shots a second (laserfx.shot_ticks(7200): every 2 ticks)
LENGTH = 2.0                    # s: the loop (a whole number of shots)
SPREAD = 1.5                    # dB: each shot's level, up or down at most this
REFERENCE = "ciws_fire_loop.wav"
OUT = "photon_deep_loop.wav"


def read(name):
    with wave.open(os.path.join(folder, name)) as w:
        if (w.getnchannels(), w.getsampwidth()) != (1, 2):
            raise SystemExit(f"{name}: not 16-bit mono")
        return w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


rate = None
takes = []
for name in TAKES:
    r, x = read(name)
    if rate not in (None, r):
        raise SystemExit("the takes' rates differ")
    rate = r
    takes.append(x)
n = int(round(LENGTH * rate))
shots = int(round(LENGTH * RATE))
step = n / shots
y = np.zeros(n)
rng = np.random.default_rng(7)
order = []
while len(order) < shots:   # (the three in turn, shuffled each round, never the same twice running)
    turn = list(rng.permutation(len(takes)))
    if order and turn[0] == order[-1]:
        turn.append(turn.pop(0))
    order += turn
for k in range(shots):
    x = takes[order[k]] * 10 ** (rng.uniform(-SPREAD, SPREAD) / 20)
    at = int(round(k * step + rng.uniform(-0.002, 0.002) * rate)) % n
    idx = (at + np.arange(len(x))) % n   # (its tail wrapped round to the start: no seam)
    np.add.at(y, idx, x)
_, ref = read(REFERENCE)
y *= np.sqrt((ref ** 2).mean()) / np.sqrt((y ** 2).mean())
peak = np.abs(y).max()
if peak > 0.95:
    y *= 0.95 / peak
with wave.open(os.path.join(folder, OUT), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(rate)
    w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
print(f"PHOTON_LOOP {OUT}: {shots} shots in {LENGTH} s ({RATE} a second), peak {np.abs(y).max():.2f}, "
      f"RMS {np.sqrt((y ** 2).mean()):.3f} (the CIWS loop's {np.sqrt((ref ** 2).mean()):.3f})")
