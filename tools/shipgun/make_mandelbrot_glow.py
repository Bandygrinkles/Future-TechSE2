"""The Super-Heavy Turret's oculi's glow picture (the user: "Mandelbrot Set Video 2" by Aokoroko, Wikimedia Commons,
CC0, https://commons.wikimedia.org/wiki/File:Mandelbrot_Set_Video_2.webm: "lets make this effect into moving sub-part that spins
inside the barrel like the oculus did"). One frame of the video (FRAME: an eight-pointed star of rings round a deep middle) made
a glow's brightness: its brightness through a curve (the blue bands dark, the yellow ones and the bright threads lit), at most
PEAK, nothing outside the round picture (the oculus shows a circle of it). Grey (each channel alike), SIZE px square:
assets/textures/mandelbrot_oculus.png, which make_ship_turrets.py puts in the oculi's glow mask.
And the ship turrets' shells' glow (the same day, the user: "use that video as well to make a new plasma orb effect for the
10m, 15m and 20m ship weapons"): the frame in its own colours (a shell takes no paint), its threads' dark lines darker
(SHELL_CURVE on its brightness), SHELL_SIZE px: assets/textures/mandelbrot_shell.png. The whole square frame since the user's
"the mandala pattern for the heavy turret projectile doesn't cover its full model, some corners are left blacked out" (the
same day): a shell shows the picture on each of its six sides, square, and the round cut left their corners black.

    blender --background --factory-startup --python tools/shipgun/make_mandelbrot_glow.py -- <the video> [--frame N]
"""
import os
import sys

import bpy
import numpy as np

FRAME, SIZE = 1500, 1024
LOW, HIGH, CURVE, PEAK = 0.40, 0.95, 1.8, 0.85
EDGE = 0.012                         # (its rim faded over this share of the picture's width)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures", "mandelbrot_oculus.png")
SHELL_OUT = os.path.join(os.path.dirname(OUT), "mandelbrot_shell.png")
SHELL_SIZE, SHELL_CURVE = 512, 1.35

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not args:
    raise SystemExit("make_mandelbrot_glow: give the video (Mandelbrot_Set_Video_2.webm)")
video = args[0]
frame = int(args[args.index("--frame") + 1]) if "--frame" in args else FRAME
scene = bpy.context.scene
ed = scene.sequence_editor_create()
(ed.strips if hasattr(ed, "strips") else ed.sequences).new_movie("video", video, 1, 1)
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.render.use_sequencer = True
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.frame_set(frame)
tmp = os.path.join(bpy.app.tempdir, "mandelbrot_frame.png")
scene.render.filepath = tmp
bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(tmp)
w, h = im.size
px = np.array(im.pixels[:]).reshape(h, w, 4)[:, :, :3]
s = px @ np.array([0.2126, 0.7152, 0.0722])                     # (its brightness as the picture has it)
g = np.clip((s - LOW) / (HIGH - LOW), 0, 1) ** CURVE * PEAK
yy, xx = np.mgrid[0:h, 0:w]
r = np.hypot((xx + 0.5) / w - 0.5, (yy + 0.5) / h - 0.5)
g *= np.clip((0.5 - r) / EDGE, 0, 1)
out = bpy.data.images.new("mandelbrot_oculus", w, h)
out.pixels[:] = np.dstack([g, g, g, np.ones_like(g)]).ravel()
out.filepath_raw = os.path.abspath(OUT)
out.file_format = "PNG"
out.save()
inside = r <= 0.5
print(f"MANDELBROT_GLOW frame {frame}: {w} x {h} -> {os.path.abspath(OUT)}; lit (over half) {float((g[inside] > 0.5 * PEAK).mean()):.2f} of it, "
      f"mean {float(g[inside].mean()):.3f}")

# the shells' picture: the frame's own colours, half size, its dark lines darker, the whole square (each side of a shell shows
# all of it: forge_plasma_orb.py --picture)
k = w // SHELL_SIZE
small = px[: SHELL_SIZE * k, : SHELL_SIZE * k].reshape(SHELL_SIZE, k, SHELL_SIZE, k, 3).mean(axis=(1, 3))
lum = small @ np.array([0.2126, 0.7152, 0.0722])
scale = np.where(lum > 1e-4, np.clip(lum, 0, 1) ** SHELL_CURVE / np.maximum(lum, 1e-4), 0.0)
col = np.clip(small * scale[:, :, None], 0, 1)
shell = bpy.data.images.new("mandelbrot_shell", SHELL_SIZE, SHELL_SIZE)
shell.pixels[:] = np.dstack([col, np.ones((SHELL_SIZE, SHELL_SIZE))]).ravel()
shell.filepath_raw = os.path.abspath(SHELL_OUT)
shell.file_format = "PNG"
shell.save()
print(f"MANDELBROT_SHELL {SHELL_SIZE} x {SHELL_SIZE} -> {os.path.abspath(SHELL_OUT)}; mean brightness {float((col @ np.array([0.2126, 0.7152, 0.0722])).mean()):.3f}, darkest corner {float(min((col[i, j] @ np.array([0.2126, 0.7152, 0.0722])) for i in (0, -1) for j in (0, -1))):.3f}")
