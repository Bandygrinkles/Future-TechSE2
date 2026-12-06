# Makes the Hand Plasma Cannon's own character clips (the user: "a hand-held plasma cannon... sort of like the
# rocket launcher; but with a custom charge and firing animation"), from the game's rocket launcher's (the Mod SDK's FBX
# sources of them): the cannon is held as the launcher is, so its own clips start from the launcher's and change them.
#
#   blender --background --factory-startup --python tools/handcannon/make_hand_clips.py -- <out folder> [--sdk <Mod SDK>]
#
# Fire (third person, first person, first person aiming down the sight): the launcher's shot, slower and half again as
#   big, with a kick of its own: the chest thrown back (the muzzle up), then settling past where it was and back.
# Reload (third and first person, the user: "the character reloads the magazine and pulls on the charging
#   handle", no shaking): the launcher's own reload up to the fresh cell seated (its times kept: the launcher's reload sound
#   plays with it), then the left hand rolls round the tube to the charging handle's knob (forge_hand_cannon.py), pulls it
#   back, lets go and takes the grip again, the body held still meanwhile. The cell in the hand is the game's: its reload
#   moves the magazine to the left hand's weapon pin between the events.
# Each clip keys the bones its source keys, no others (the Mod SDK drops a bone keyed once; the camera and head bones, the
# root, the leaf bones stay the game's own), over its source's own time span (its FBX's animation stack).
# Writes <out>/<clip>.fbx (one clip each, keys from frame 0 at 30 fps: the export the Mod SDK takes) and
# tools/handcannon/clips.json (each clip's length and events, for make_hand_cannon.py).
import bpy, sys, os, json, math, re
from mathutils import Vector, Matrix
from io_scene_fbx import parse_fbx, fbx_utils

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def option(name, default=None):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return default


SDK = option("--sdk", r"D:\SteamLibrary\steamapps\common\Space Engineers 2 - Mod SDK")
OUT = os.path.abspath(argv[0] if argv else ".")
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS_DIR = os.path.join(SDK, "GameData", "Vanilla", "Assets", "Characters", "Shared", "Animations", "Male")
FPS = 30
KTIME = 46186158000             # FBX time units a second
ANIM_OFFSET = 1                 # (Blender's FBX import puts a clip's time 0 at frame 1)
AT_SLOT = (0.76, 2.42)          # when, in the launcher's reload (both views), the left hand's weapon pin is in the cannon's
#                                 cell slot: as the hand takes the spent cell (0.7-0.8 s) and as it seats the fresh one
#                                 (2.4-2.5 s): our events are there, so the cell goes from the cannon to the hand and back
#                                 without a jump (the launcher's own ReloadEnd, 2.33 s, pops it 10 cm)

# the rig (armature space: Y up, the character facing -Z, X across)
CHEST, HEAD = "Chest_M", "Head1_M"
L_SHOULDER, L_ELBOW, L_WRIST, L_PIN = "Shoulder_L", "Elbow_L", "Wrist_L", "SE_RigL_Weapon_pin"
R_PIN = "SE_RigR_Weapon_pin"
ACROSS = Vector((1, 0, 0))      # a turn about it, positive: the chest back and the muzzle up

# ---- the fire
FIRE_STRETCH = 1.3              # the launcher's shot this much slower (0.67 s -> 0.87 s)
FIRE_GAIN = 1.5                 # and its motion this much bigger
KICK = (5.0, 0.045, 0.16, 1.25)   # the kick: degrees back at its peak, s to the peak, s it dies away in, its swings a second
ADS_GAIN, ADS_KICK = 1.3, 2.5   # aiming down the sight: less (the sight stays on what's aimed at)

# ---- the reload (s): the launcher's own to the seated cell, then the charging handle
RL_RELOAD = 3.0                 # the launcher's reload's length
SEATED = 2.45                   # the fresh cell seated: the launcher's reload untouched to here
HELD = 2.47                     # the launcher's time the body stays at while the hand works the handle
REACH, PULLED, LET_GO = 2.68, 2.80, 2.90   # the hand on the knob, the knob pulled back, the hand off it
BACK = 100 / FPS                # the hand on the grip again, the body back to aiming (the launcher's end): the clip's end
RELEASE = (0.035, 0.012)        # m: the hand off the knob as it lets go: outward, up
TOO_FAR = 0.995                 # the left arm stretched more than this (of its length) to the knob: stop

CLIPS = {   # name: (source clip, kind)
    "HandPlasmaCannon_Fire": ("Tools/RocketLauncher/RocketLauncher_Shoot.fbx", "fire"),
    "FPV_HandPlasmaCannon_Fire": ("FPV/FPV_RocketLauncher/FPV_RocketLauncher_Shoot.fbx", "fire"),
    "FPV_HandPlasmaCannon_IronSight_Fire": ("FPV/FPV_RocketLauncher/FPV_RocketLauncher_IronSight_Shoot.fbx", "ads"),
    "HandPlasmaCannon_Reload": ("Tools/RocketLauncher/RocketLauncher_Reload.fbx", "reload"),
    "FPV_HandPlasmaCannon_Reload": ("FPV/FPV_RocketLauncher/FPV_RocketLauncher_Reload.fbx", "reload"),
}

# ---- the export keys only the bones in KEEP (Blender's FBX exporter, its curves' last step wrapped): every channel of
# theirs, constant ones too (the source keys them so), none of the rest (nor the armature object's own transform)
KEEP = set()
_final_data = fbx_utils.AnimationCurveNodeWrapper.get_final_data


def _kept_only(self, scene, ref_id, force_keep=False):
    key = self.elem_keys[0]   # ("BObject#<armature>|BBone#<bone>" for a bone)
    if "|BBone#" not in key or key.split("|BBone#", 1)[1] not in KEEP:
        return iter(())
    return _final_data(self, scene, ref_id, True)


fbx_utils.AnimationCurveNodeWrapper.get_final_data = _kept_only


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def kick(t, deg, rise, die, swings):
    """A kick's angle at time t (degrees): up fast, then dying away in a swing past zero and back."""
    if t < rise:
        return deg * smooth(t / rise)
    u = t - rise
    return deg * math.exp(-u / die) * math.cos(2 * math.pi * swings * u)


def take(path):
    """A clip's own time span (its FBX's animation stack, as the Mod SDK reads it), in frames from its time 0."""
    root, _ = parse_fbx.parse(path)
    for el in root.elems:
        if el.id != b"Objects":
            continue
        for o in el.elems:
            if o.id != b"AnimationStack":
                continue
            p = {q.props[0].decode(): q.props[4:] for sub in o.elems if sub.id == b"Properties70" for q in sub.elems if q.id == b"P"}
            return (p["LocalStart"][0] if "LocalStart" in p else 0) / KTIME * FPS, p["LocalStop"][0] / KTIME * FPS
    raise SystemExit(f"clips: {path} has no animation stack")


def keyed(act):
    """The bones the source keys at two times or more (a bone keyed once the Mod SDK leaves out of a clip)."""
    fc = getattr(act, "fcurves", None)
    if fc is None or not len(fc):
        fc = [c for layer in act.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
    times = {}
    for c in fc:
        m = re.match(r'pose\.bones\["([^"]+)"\]', c.data_path)
        if m:
            times.setdefault(m.group(1), set()).update(round(k.co.x, 3) for k in c.keyframe_points)
    return {b for b, ts in times.items() if len(ts) >= 2}


def import_clip(rel):
    path = os.path.join(CLIPS_DIR, *rel.split("/"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o is not arm:
            bpy.data.objects.remove(o)
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    act = arm.animation_data.action
    bpy.context.scene.render.fps = FPS
    start, stop = take(path)
    return arm, act, ANIM_OFFSET + start, ANIM_OFFSET + stop, keyed(act)


def pose_at(frame):
    f = int(math.floor(frame))
    bpy.context.scene.frame_set(f, subframe=frame - f)
    bpy.context.view_layer.update()


def turn_about(arm, name, rot: Matrix, pivot: Vector = None):
    """Turn a bone (and so all under it) by rot (armature space) about its head (or pivot)."""
    pb = arm.pose.bones[name]
    m = pb.matrix.copy()
    p = m.to_translation() if pivot is None else pivot
    pb.matrix = Matrix.Translation(p) @ rot.to_4x4() @ Matrix.Translation(-p) @ m
    bpy.context.view_layer.update()


def keep_world(arm, name, matrix: Matrix):
    arm.pose.bones[name].matrix = matrix
    bpy.context.view_layer.update()


def in_cannon(arm, name):
    """A bone's matrix seen from the right hand's weapon pin: in the cannon's own (model) space."""
    return arm.pose.bones[R_PIN].matrix.inverted() @ arm.pose.bones[name].matrix


def hold_grip(arm, want: Matrix):
    """The left arm turned (shoulder, then elbow: two bones, its elbow kept on its side) so the left wrist is where want
    puts it, in the cannon's space. Returns how stretched the arm is (its reach over its length)."""
    target = arm.pose.bones[R_PIN].matrix @ want
    s = arm.pose.bones[L_SHOULDER].matrix.to_translation()
    e = arm.pose.bones[L_ELBOW].matrix.to_translation()
    w = arm.pose.bones[L_WRIST].matrix.to_translation()
    tp = target.to_translation()
    a, b = (e - s).length, (w - e).length
    stretch = (tp - s).length / (a + b)
    d = min(max((tp - s).length, abs(a - b) + 1e-4), a + b - 1e-4)
    u = (tp - s).normalized()
    v = (e - s) - u * (e - s).dot(u)
    if v.length > 1e-6:
        v.normalize()
        cos_a = (a * a + d * d - b * b) / (2 * a * d)
        e2 = s + a * (cos_a * u + math.sqrt(max(0.0, 1 - cos_a * cos_a)) * v)
        turn_about(arm, L_SHOULDER, (e - s).normalized().rotation_difference((e2 - s).normalized()).to_matrix())
        e = arm.pose.bones[L_ELBOW].matrix.to_translation()
        w = arm.pose.bones[L_WRIST].matrix.to_translation()
        turn_about(arm, L_ELBOW, (w - e).normalized().rotation_difference((tp - e).normalized()).to_matrix())
    keep_world(arm, L_WRIST, target)
    return stretch


def amplified(base, now, gain):
    """A bone's local pose its source's first pose plus gain times how far it has moved from it."""
    (l0, q0, s0), (l, q, s) = base, now
    d = q0.rotation_difference(q)
    if d.w < 0:
        d.negate()
    d = d.__class__(d.axis, d.angle * gain) if d.angle > 1e-7 else d.__class__()
    return (l0 + (l - l0) * gain, q0 @ d, s)


def blend(a: Matrix, b: Matrix, u):
    """Between two placements (u 0 to 1): the way straight, the turn the shortest."""
    return Matrix.Translation(a.to_translation().lerp(b.to_translation(), u)) @ a.to_quaternion().slerp(b.to_quaternion(), u).to_matrix().to_4x4()


def body_time(t):
    """The launcher's reload time the body is at, at our time t: its own to the seated cell, held while the hand works the
    handle, then on to its end (back to aiming)."""
    if t <= SEATED:
        return t
    if t <= LET_GO:
        return SEATED + (HELD - SEATED) * smooth((t - SEATED) / (LET_GO - SEATED))
    return HELD + (RL_RELOAD - HELD) * smooth((t - LET_GO) / (BACK - LET_GO))


def handle_moves(seat_wrist: Matrix, seat_pin: Vector):
    """The left wrist's places for the charging handle (the cannon's space), from where it seated the cell: rolled round the
    tube (as it held the cell on top, so it holds the knob at the side) and along it to the knob; pulled back; let go."""
    lay = json.load(open(os.path.join(HERE, "layout.json")))
    h = lay["handle"]
    knob, out = Vector(h["knob"]), Vector(h["out"])
    line = Vector((0.0, 0.0, lay["barrel"][2]))            # the tube's line (along x, at the barrel's height)
    up = Vector((0.0, 0.0, -1.0))

    def rolled(u):
        turn = up.rotation_difference(out)
        turn = turn.__class__(turn.axis, turn.angle * u) if turn.angle > 1e-7 else turn.__class__()
        along = Matrix.Translation(Vector((knob.x - seat_pin.x, 0, 0)) * u)
        return along @ Matrix.Translation(line) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-line) @ seat_wrist

    grab = rolled(1.0)
    pulled = Matrix.Translation(Vector((-h["pull"], 0, 0))) @ grab
    let_go = Matrix.Translation(out * RELEASE[0] + up * RELEASE[1]) @ pulled
    return rolled, grab, pulled, let_go, knob


def build(name, rel, kind):
    global KEEP
    arm, act, lo, hi, keep = import_clip(rel)
    KEEP = keep
    src_len = (hi - lo) / FPS
    bones = [pb.name for pb in arm.pose.bones]
    if kind == "reload":
        if abs(src_len - RL_RELOAD) > 1e-6:
            raise SystemExit(f"clips: the launcher's reload isn't {RL_RELOAD} s any more ({rel}: {src_len:.3f} s): look at SEATED and on")
        length = BACK
        when = body_time
    else:
        length = src_len * (FIRE_STRETCH if kind == "fire" else 1.0)
        when = lambda t: t * src_len / length   # noqa: E731
    frames = int(round(length * FPS))

    def local(b):
        pb = arm.pose.bones[b]
        return (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())
    # first the source's poses at the new times (its action on); then, its action off, the changes on them
    pose_at(lo)
    base = {b: local(b) for b in bones}
    sampled, grips = [], []
    for f in range(frames + 1):
        pose_at(lo + when(f / FPS) * FPS)
        grips.append(in_cannon(arm, L_WRIST))
        pose = {b: local(b) for b in bones}
        if kind in ("fire", "ads"):
            gain = FIRE_GAIN if kind == "fire" else ADS_GAIN
            pose = {b: (v if b == "CameraBoneParent" else amplified(base[b], v, gain)) for b, v in pose.items()}
        sampled.append(pose)
    if kind == "reload":
        pose_at(lo + SEATED * FPS)
        moves = handle_moves(in_cannon(arm, L_WRIST), in_cannon(arm, L_PIN).to_translation())
    arm.animation_data.action = None
    drift = stretch = 0.0
    samples = []
    for f, pose in enumerate(sampled):
        t = f / FPS
        for b, (l, q, s_) in pose.items():
            pb = arm.pose.bones[b]
            pb.location, pb.rotation_quaternion, pb.scale = l, q, s_
        bpy.context.view_layer.update()
        if kind in ("fire", "ads"):
            a = kick(t, KICK[0] if kind == "fire" else ADS_KICK, *KICK[1:])
            head = arm.pose.bones[HEAD].matrix.copy()
            turn_about(arm, CHEST, Matrix.Rotation(math.radians(a), 3, ACROSS))
            if name.startswith("FPV"):
                keep_world(arm, HEAD, head)   # (the view stays where it is: the gun kicks in it)
            hold_grip(arm, grips[f])          # (the bigger motion moved the left hand on the grip: back where the source had it)
            drift = max(drift, (in_cannon(arm, L_WRIST).to_translation() - grips[f].to_translation()).length)
        elif t > SEATED:
            rolled, grab, pulled, let_go, knob = moves
            if t <= REACH:
                want = rolled(smooth((t - SEATED) / (REACH - SEATED)))
            elif t <= PULLED:
                want = blend(grab, pulled, smooth((t - REACH) / (PULLED - REACH)))
            elif t <= LET_GO:
                want = blend(pulled, let_go, smooth((t - PULLED) / (LET_GO - PULLED)))
            else:   # (straight to the grip: the launcher's own way back starts from the cell on top)
                want = blend(let_go, grips[-1], smooth((t - LET_GO) / (BACK - LET_GO)))
            stretch = max(stretch, hold_grip(arm, want))
        samples.append({b: local(b) for b in bones})
    if stretch > TOO_FAR:
        raise SystemExit(f"clips: {name}: the left arm can't reach the charging handle ({stretch:.3f} of its length): look at the knob")
    # the new clip: every bone set every frame, from frame 0; the export keys the source's own (KEEP)
    new = bpy.data.actions.new(name)
    arm.animation_data.action = new
    for f, pose in enumerate(samples):
        for b, (l, q, s) in pose.items():
            pb = arm.pose.bones[b]
            pb.location, pb.rotation_quaternion, pb.scale = l, q, s
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("scale", frame=f)
    bpy.data.actions.remove(act)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, frames
    path = os.path.join(OUT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={"ARMATURE"}, add_leaf_bones=False,
                             bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
                             bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
    events = []
    if kind == "reload" and not name.startswith("FPV"):   # (the game's own: only the third-person reload carries them)
        events = [{"Time": AT_SLOT[0], "EventName": "ReloadStart"}, {"Time": AT_SLOT[1], "EventName": "ReloadEnd"}]
    info = {"length": round(frames / FPS, 4), "frames": frames, "source": rel, "source_frames": [lo, hi], "events": events,
            "bones": len(KEEP)}
    if kind in ("fire", "ads"):
        info["grip_drift_cm"] = round(drift * 100, 2)
    else:
        info["handle"] = {"times": [SEATED, REACH, PULLED, LET_GO, round(BACK, 4)], "stretch": round(stretch, 3)}
    print("CLIP", name, json.dumps(info))
    return info


done = {}
for name, (rel, kind) in CLIPS.items():
    done[name] = build(name, rel, kind)
for f in sorted(os.listdir(OUT)):   # (clips no longer made)
    if f.endswith((".fbx", ".fbx.meta")) and f.split(".fbx")[0] not in CLIPS:
        os.remove(os.path.join(OUT, f))
        print("CLIP removed", f)
with open(os.path.join(HERE, "clips.json"), "w", encoding="utf-8") as fh:
    json.dump(done, fh, indent=2)
print("CLIPS written:", OUT)
