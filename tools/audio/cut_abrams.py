"""The Heavy Photon Autocannon's shot: a real M1A2 Abrams main gun firing, cut from a recording.

Source: "1st Infantry Division Performs M1A2 Abrams Live Fire in Bulgaria (984396)" by Sgt. 1st Class Richard Perez, U.S.
Army 107th MPAD (DVIDS video 984396), Wikimedia Commons,
https://commons.wikimedia.org/wiki/File:1st_Infantry_Division_Performs_M1A2_Abrams_Live_Fire_in_Bulgaria_(984396).webm
Public domain (a work of the U.S. federal government). Its first 2 s as decoded (48 kHz stereo) is assets/sounds/abrams_0to2.wav
(the user: "listen to the first 2 seconds of this video"; after them someone speaks). The shot at 1.2 s, its echo 0.35 s on.
Changes: mixed to mono; the steady wind and engines under it taken out (their spectrum measured before the shot, NOISE, taken
away frame by frame, no deeper than FLOOR); cut from the shot with its echo; its crack softened and its boom lifted (the
camera's mic: HIGH_SHELF, LOW_SHELF); faded, levelled; TAKES a little apart in pitch.

    blender --background --factory-startup --python tools/audio/cut_abrams.py -- assets/sounds/abrams_0to2.wav assets/sounds/heavy_autocannon_shot.wav
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soundkit as sk  # noqa: E402

SRC, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
NOISE = (0.50, 1.15)         # s: just the wind and the engines (before the shot)
NEAR = (1.15, 1.35)          # s: the shot is in here
OVER, FLOOR = 2.0, 0.1       # the noise taken away this many times over, nothing turned down more than FLOOR (-20 dB)
N, HOP = 1024, 256           # its frames (21 ms: short, so the shot's start isn't smeared)
PRE, FADE_IN, LENGTH, FADE_OUT = 0.004, 0.002, 0.78, 0.35
TAKES = (1.0, 0.97, 1.03)    # (each take's pitch: played that much faster; one at random each shot)
LOUD = -24.0                 # dB(A), its loudest 400 ms (the other shots')
# its tone: the camera's mic caught the crack (43% of it over 2.5 kHz) and little of the boom (15% under 200 Hz); the mod's
# other shots are 3-5% and 22-48% (a crack that bright played as a snare drum in game, the autocannon's v76). A shelf down
# over the crack, one up under the boom: (dB, Hz) each
HIGH_SHELF, LOW_SHELF = (-15.0, 2000.0), (9.0, 200.0)


def aweighted(x):
    k = min(len(x), int(0.4 * sk.RATE))
    e = np.convolve(x ** 2, np.ones(k), "valid")
    seg = x[int(np.argmax(e)):][:k]
    f2 = np.maximum(np.fft.rfftfreq(k, 1 / sk.RATE), 1e-3) ** 2
    ra = (12194 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    seg = np.fft.irfft(np.fft.rfft(seg) * ra * 10 ** (2.0 / 20), k)
    return 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12)


def denoised(x):
    """x with the noise measured over NOISE taken away (spectral subtraction, overlap-added Hann frames)."""
    win = np.hanning(N)
    pad = np.concatenate([np.zeros(N), x, np.zeros(N)])
    starts = range(0, len(pad) - N, HOP)
    spec = np.array([np.fft.rfft(pad[i:i + N] * win) for i in starts])
    t = (np.array(list(starts)) + N / 2 - N) / sk.RATE
    noise = (np.abs(spec[(t >= NOISE[0]) & (t <= NOISE[1])]) ** 2).mean(0)
    power = np.abs(spec) ** 2
    gain = np.sqrt(np.clip(1 - OVER * noise / np.maximum(power, 1e-20), FLOOR ** 2, 1))
    gain = np.apply_along_axis(lambda g: np.convolve(g, np.ones(3) / 3, "same"), 1, gain)   # (smoothed across: no warbling)
    for k in range(1, len(gain)):   # (and in time, letting it rise at once: the shot's start kept sharp)
        gain[k] = np.maximum(gain[k], 0.6 * gain[k - 1] + 0.4 * gain[k])
    out = np.zeros(len(pad))
    norm = np.zeros(len(pad))
    for k, i in enumerate(starts):
        out[i:i + N] += np.fft.irfft(spec[k] * gain[k], N) * win
        norm[i:i + N] += win ** 2
    return (out / np.maximum(norm, 1e-6))[N:N + len(x)]


def toned(x):
    """x through the two shelves (smooth, no phase shift)."""
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / sk.RATE), 1e-3)
    hi = (f / HIGH_SHELF[1]) ** 2
    db = HIGH_SHELF[0] * hi / (1 + hi) + LOW_SHELF[0] / (1 + (f / LOW_SHELF[1]) ** 2)
    return np.fft.irfft(np.fft.rfft(x) * 10 ** (db / 20), len(x))


with wave.open(SRC) as w:
    if w.getframerate() != sk.RATE:
        raise SystemExit(f"cut_abrams: {SRC} isn't {sk.RATE} Hz")
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768
rms = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-12)   # noqa: E731
clean = denoised(x)
a0, a1 = (int(t * sk.RATE) for t in NOISE)
print(f"CUT_ABRAMS noise {rms(x[a0:a1]):.1f} -> {rms(clean[a0:a1]):.1f} dB; the shot's 0.4 s {rms(x[int(1.18 * sk.RATE):int(1.58 * sk.RATE)]):.1f} -> "
      f"{rms(clean[int(1.18 * sk.RATE):int(1.58 * sk.RATE)]):.1f} dB")
n0, n1 = (int(t * sk.RATE) for t in NEAR)
peak = np.abs(clean[n0:n1]).max()
onset = n0 + int(np.argmax(np.abs(clean[n0:n1]) > 0.35 * peak))
print(f"CUT_ABRAMS the shot at {onset / sk.RATE:.4f} s")
a = onset - int(PRE * sk.RATE)
base = toned(clean[a:a + int((PRE + LENGTH + 0.1) * sk.RATE)])
for k, pitch in enumerate(TAKES):
    n = int((PRE + LENGTH) * sk.RATE)
    cut = np.interp(np.arange(n) * pitch, np.arange(len(base)), base)   # (played pitch times as fast)
    cut[:int(FADE_IN * sk.RATE)] *= np.linspace(0, 1, int(FADE_IN * sk.RATE))
    cut = sk.fade_out(cut, FADE_OUT)
    cut *= 10 ** ((LOUD - aweighted(cut)) / 20)
    cut *= min(1.0, 0.95 / np.abs(cut).max())   # (turned down if its peak would pass 0.95, not clipped)
    path = OUT if k == 0 else OUT.replace(".wav", f"{k + 1}.wav")
    written = sk.write(path, cut, peak=np.abs(cut).max())
    sk.report(f"CUT_ABRAMS {path} (A {aweighted(written):.1f} dB, peak {np.abs(written).max():.2f})", written)
