"""Makes the Ion Cannon's beam (assets/sounds/ion_cannon_beam.wav) from its hum (ion_hum.wav, make_hum.py), in Blender (numpy):
the hum with its own overtones over it, so it's heard over thrusters (the user: weapons "hard to hear while
thrusters are firing"; the hum is all under 300 Hz, where a ship's thrust is loudest). The overtones: the hum driven hard (tanh),
only 300 to 2500 Hz kept, rising TILT dB an octave (tanh's overtones fall away), LAYER dB under the hum. The hum's deep end
cut by LOW_CUT (the user: three firing "vibrates my headset and is louder than everything else"), the rest left
as loud as before. Still 4 s and exactly periodic: it loops without a seam.

    blender --background --factory-startup --python tools/audio/make_ion_beam.py -- <ion_hum.wav> <out.wav>
"""
import sys
import wave

import numpy as np

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
DRIVE = 4.0            # how hard the hum is driven for its overtones
BIAS = 0.15            # (a little off centre: even overtones too)
BAND = (300.0, 2500.0)  # Hz: the overtones kept
TILT = 6.0             # dB an octave they rise by, from BAND's foot
LAYER = -12.0          # dB: their RMS under the hum's
PEAK = 0.85            # (of the mix before LOW_CUT: it isn't raised back after it)
LOW_CUT = (120.0, -10.0)   # Hz, dB: a shelf under the hum (its 38 and 88 Hz), the Ion Cannon's rumble on a headset
HUM_DOWN = (300.0, -4.0) # Hz, dB: the whole hum under its overtones a little quieter (evening, the user: "a little
#   bit more quiet on the bass hum, so they don't overpower everything else when 3 of them are firing"); its overtones as they were

with wave.open(src) as w:
    rate = w.getframerate()
    hum = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
n = len(hum)
x = hum / np.abs(hum).max()
over = np.tanh(DRIVE * (x + BIAS)) - np.tanh(DRIVE * BIAS)
f = np.maximum(np.fft.rfftfreq(n, 1 / rate), 1e-3)
gain = 1 / np.sqrt(1 + (BAND[0] / f) ** 8) / np.sqrt(1 + (f / BAND[1]) ** 6)   # (in the loop's own period: still seamless)
gain *= np.maximum(f / BAND[0], 1) ** (TILT / 6.02)
over = np.fft.irfft(np.fft.rfft(over) * gain, n=n)
over *= np.sqrt((x ** 2).mean()) * 10 ** (LAYER / 20) / np.sqrt((over ** 2).mean())
k = PEAK / np.abs(x + over).max()   # (the level it had before LOW_CUT)
c, r = 10 ** (LOW_CUT[1] / 20), (f / LOW_CUT[0]) ** 4
c2, r2 = 10 ** (HUM_DOWN[1] / 20), (f / HUM_DOWN[0]) ** 4
x = np.fft.irfft(np.fft.rfft(x) * np.sqrt((c * c + r) / (1 + r)) * np.sqrt((c2 * c2 + r2) / (1 + r2)), n=n)
y = k * (x + over)
if np.abs(y).max() > 0.99:
    raise SystemExit("MAKE_ION_BEAM: it clips")
with wave.open(out, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(rate)
    w.writeframes(np.round(y * 32767).astype("<i2").tobytes())
spec = np.abs(np.fft.rfft(y)) ** 2
fr = np.fft.rfftfreq(n, 1 / rate)
share = spec[fr > 300].sum() / spec.sum()
print(f"MAKE_ION_BEAM {out}: {n / rate:.2f} s, overtones {LAYER:g} dB ({share:.1%} of its energy over 300 Hz), "
      f"the wrap's jump {abs(y[0] - y[-1]):.4f} (largest step {np.abs(np.diff(y)).max():.4f})")
