# Makes the Mk5 L.A.S.E.R Drill's and Grinder's own character clips (the user: the beams "a bit off center in
# first and third person", the drill "will swing the drill at the rock", the grinder "angled upwards rather than being held
# out forwards"; "held like the drill"), from the game's drill's and grinder's (the Mod SDK's FBX sources of them).
#
#   blender --background --factory-startup --python tools/handhold/make_hold_clips.py -- [--sdk <Mod SDK>]
#
# Both tools' beams leave straight out of their barrels (their Effects dummies along the barrel), so the clips point the
# barrels where the beam should go:
# - first person: carried as the game holds its own tool (the game's idle, walking, sprinting, jumping, equipping clips, as
#   the game shows them); while working, held still with the barrel's line meeting the middle of the view CONVERGE m ahead
# (TOOLS' carry and fire); a move is worked out at the idle's first frame and made in each frame from the
#   view's camera bone;
# - third person: idle as the game's, moved with the tool as the chest sees it; while working held still; aiming level, the
#   barrel's line meets the camera's view line CONVERGE_TP m out; the drill's up and down too (its blend: the look's limits,
#   80 up and 90 down), turned off the aim as the level one, each barrel's line through the drill's third-person probe's
#   start (the probe runs along the beam: holds.json's probe).
# The hands keep their grips: the right wrist moves with the tool, then each arm reaches its wrist (shoulder, then elbow:
# first person, the elbow where the turned hand has its forearm; third person, kept on its side). Each clip keys the bones its source keys (the replaced clip's), over its length, with its
# events (the drill's contact effects ride on DrillingInContact), from frame 0 at 30 fps.
# Writes each tool's <Assets>/<tool>/Animations/<clip>.fbx and tools/handhold/holds.json (the clips, what they replace, the
# holds: for the makes).
# First person, each frame is then made to show in game as made (fp_blend.compensate): the game takes only the
# tool's mask's bones from it, the rest from the base layer standing, and the grinder's mask hasn't the chest (its game clip's
# is turned 38 degrees from standing: our grinder pointed 37 degrees left and 18 up in game).
import bpy, sys, os, json, math, re
from mathutils import Vector, Matrix
from io_scene_fbx import parse_fbx, fbx_utils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fp_blend  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def option(name, default=None):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return default


SDK = option("--sdk", r"D:\SteamLibrary\steamapps\common\Space Engineers 2 - Mod SDK")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MALE = os.path.join(SDK, "GameData", "Vanilla", "Assets", "Characters", "Shared", "Animations", "Male")
FPS = 30
KTIME = 46186158000             # FBX time units a second
ANIM_OFFSET = 1                 # (Blender's FBX import puts a clip's time 0 at frame 1)

# the rig (armature space: Y up, the character facing -Z, X to its right)
RIGHT, UP, AHEAD = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, -1))
X = Vector((1, 0, 0))           # a tool's barrel: its model's +x (the right hand's weapon pin's own axes are the model's)
PIN, CAMERA, CHEST = "SE_RigR_Weapon_pin", "CameraBoneParent", "Chest_M"
ARMS = {"R": ("Shoulder_R", "Elbow_R", "Wrist_R"), "L": ("Shoulder_L", "Elbow_L", "Wrist_L")}
CONVERGE = 6.0                  # m: first person, the barrel's line meets the view's this far ahead
EYE_BACK = 0.1                  # m: the first-person view sits this far behind the camera bone (the arms are moved 10 cm out:
#                                 CharacterFirstPersonFixedCameraAnimatorStrategyComponent's FirstPersonModelOffset)
CONVERGE_TP = 8.0               # m: third person, aiming level, the barrel's line meets the camera's view line this far out
FOCUS = Vector((0.2, 1.8, -0.2575))   # where the third-person camera's view line starts (CharacterThirdPersonCameraAdapter)
LOOK_UP, LOOK_DOWN = 80.0, -90.0   # degrees: the look's limits (CharacterLookOffsetDefinition), the drill's blend's ends
HEAD_HEIGHT = 1.65              # m: where the game starts the drill's third-person probe's offsets (CharacterHeadHeight)
PROBE_BACK = 0.9                # m: the drill's third-person probe starts this far back along the beam from its tip
TOO_FAR = 1.001                 # an arm stretched more than this (of its length): the clip can't be made
FP_FOLLOW = 1.0                 # first person, the elbows go where the turned hands have their forearms (reach()'s follow)
REACH = 0.97                    # the arms stretched at most this much: a moved frame (an equip's start) takes as much of the move
#                                 as they reach; the drill's up and down beams go as near its probe's line as they reach
TOOLS = {
    # tool: its layout (its beam's start, model space), clips' folder, first-person reference (the idle: its first frame is
    # where the moves are worked out), the tool there carried and working (reference()'s place), third-person reference, and
    # its clips: (ours, kind, the game's clip it plays instead of, where its pose comes from (None: that one))
    #   kinds: fp (first person, carried: moved), fp_still (first person, working: the reference's pose held, moved to fire),
    #   tp (third person, moved), aim (third person, held aiming at a pitch: the number)
    # (the user: the drill "held upwards blocking half the screen... put our drill down lower... while also
    # keeping the beam forward on the reticule when fired", the grinder's left hand "at an awkward angle ... bring it in closer
    # and give it a natural looking pose", "the way the player holds the vanilla drill at a resting position looks natural":
    # both carried as the game's own rest (aim False); working, the drill turned about the view's eye till its beam meets the
    # crosshair (it looks as at rest, lower and further right), the grinder's beam start put low right, the grinder spun about
    # its barrel so the left forearm comes up into the side handle as in the game's grinder hold)
    "drill": dict(layout="tools/drill/layout.json", out="sdkmod/LASER/Assets/LaserDrill/Animations",
                  fp_ref="FPV/FPV_Drill/FPV_Drill.fbx", carry=dict(aim=False), fire=dict(pivot="eye"),
                  tp_ref="Tools/Drill/Idle_Drill.fbx", probe=True,
                  clips=[("FPV_LaserDrill", "fp", "FPV/FPV_Drill/FPV_Drill.fbx", None)]
                  + [(f"FPV_LaserDrill_{k}", "fp", f"FPV/FPV_Drill/FPV_Drill_{k}.fbx", None)
                     for k in ("Equip", "UnEquip", "Sprint", "Sprint_Stop", "Jump", "Landing", "Falling", "HardLanding")]
                  + [("FPV_LaserDrill_Contact", "fp_still", "FPV/FPV_Drill/FPV_Drill_Contact.fbx", None),
                     ("FPV_LaserDrill_Contactless", "fp_still", "FPV/FPV_Drill/FPV_Drill_Contactless.fbx", None),
                     ("FPV_LaserDrill_Place", "fp_still", "FPV/FPV_Drill/FPV_Drill_place.fbx", None),
                     ("LaserDrill_Idle", "tp", "Tools/Drill/Idle_Drill.fbx", None),
                     ("LaserDrill_Aim", 0.0, "Tools/Drill/Drilling.fbx", None),
                     ("LaserDrill_Aim_Quiet", 0.0, "Tools/Drill/Drill_contactless.fbx", "Tools/Drill/Drilling.fbx"),
                     ("LaserDrill_Aim_Up", LOOK_UP, "Tools/Drill/Drilling_Up.fbx", None),
                     ("LaserDrill_Aim_Down", LOOK_DOWN, "Tools/Drill/Drilling_Down.fbx", None)],
                  # (the game's clips these play for too, in our tool's own states: tools/handhold/tool_states.py)
                  also={"LaserDrill_Aim_Quiet": ["Drill_Place", "Drill_Place_Jetpack"], "LaserDrill_Aim_Up": ["Drill_contactless_Up", "Drill_Place_Up"],
                        "LaserDrill_Aim_Down": ["Drill_contactless_Down", "Drill_Place_Down"]}),
    "grinder": dict(layout="tools/grinder/layout.json", out="sdkmod/LASER/Assets/LaserGrinder/Animations",
                    fp_ref="FPV/FPV_Grinder/FPV_Grinder.fbx", carry=dict(aim=False), fire=dict(at=(13.5, 20.5, 0.66), spin=-30.0),
                    tp_ref="Tools/Grinder/A_Austro_Idle_Grinder.fbx", probe=False,
                    clips=[("FPV_LaserGrinder", "fp", "FPV/FPV_Grinder/FPV_Grinder.fbx", None)]
                    + [(f"FPV_LaserGrinder_{k}", "fp", f"FPV/FPV_Grinder/FPV_Grinder_{k}.fbx", None)
                       for k in ("Run_F", "Walk_F", "Equip", "UnEquip", "Sprint", "Sprint_Stop", "Jump", "Landing")]
                    + [("FPV_LaserGrinder_Active", "fp_still", "FPV/FPV_Grinder/FPV_Grinder_Active.fbx", None),
                       ("FPV_LaserGrinder_Grinding", "fp_still", "FPV/FPV_Grinder/FPV_Grinding.fbx", None),
                       ("LaserGrinder_Idle", "tp", "Tools/Grinder/A_Austro_Idle_Grinder.fbx", None),
                       ("LaserGrinder_Grinding", 0.0, "Tools/Grinder/A_Austro_Grinding.fbx", None)],
                    also={}),
}

# ---- the export keys only the bones in KEEP (Blender's FBX exporter, its curves' last step wrapped): every channel of
# theirs, none of the rest (nor the armature object's own transform)
KEEP = set()
_final_data = fbx_utils.AnimationCurveNodeWrapper.get_final_data


def _kept_only(self, scene, ref_id, force_keep=False):
    key = self.elem_keys[0]   # ("BObject#<armature>|BBone#<bone>" for a bone)
    if "|BBone#" not in key or key.split("|BBone#", 1)[1] not in KEEP:
        return iter(())
    return _final_data(self, scene, ref_id, True)


fbx_utils.AnimationCurveNodeWrapper.get_final_data = _kept_only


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
    raise SystemExit(f"holds: {path} has no animation stack")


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


def game_clip(rel):
    p = os.path.join(MALE, *rel.split("/"))
    if not os.path.exists(p):
        raise SystemExit(f"holds: {p} isn't there (the Mod SDK's copy of the game's clips)")
    return p


def import_clip(rel):
    path = game_clip(rel)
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


def asset(rel):
    """The game's .animation beside a clip: its events and reference pose."""
    with open(game_clip(rel)[:-len(".fbx")] + ".animation", encoding="utf-8-sig") as f:
        return json.load(f)["$Value"]


def pose_at(frame):
    f = int(math.floor(frame))
    bpy.context.scene.frame_set(f, subframe=frame - f)
    bpy.context.view_layer.update()


def m(arm, name):
    return arm.pose.bones[name].matrix.copy()


def keep_world(arm, name, matrix: Matrix):
    arm.pose.bones[name].matrix = matrix
    bpy.context.view_layer.update()


def turn_about(arm, name, rot: Matrix):
    pb = arm.pose.bones[name]
    mm = pb.matrix.copy()
    p = mm.to_translation()
    pb.matrix = Matrix.Translation(p) @ rot.to_4x4() @ Matrix.Translation(-p) @ mm
    bpy.context.view_layer.update()


def reach(arm, side, target: Matrix, follow=0.0):
    """An arm turned (shoulder, then elbow: two bones) so its wrist is at target (armature space), its elbow kept on its
    side, or (follow: so much of the way) where the forearm comes into the hand as it did before (the wrist's bend kept as
    the hand turns:, the grinder's left wrist bent sharply once the tool was turned). Returns how stretched it is
    (its reach over its length)."""
    sh, el, wr = ARMS[side]
    s, e, w = (m(arm, b).to_translation() for b in (sh, el, wr))
    tp = target.to_translation()
    a, b = (e - s).length, (w - e).length
    stretch = (tp - s).length / (a + b)
    d = min(max((tp - s).length, abs(a - b) + 1e-4), a + b - 1e-4)
    u = (tp - s).normalized()
    want = e
    if follow:   # (the elbow where the hand, turned to target, has its forearm)
        back = m(arm, wr).to_quaternion().to_matrix().inverted() @ (e - w)
        want = e.lerp(tp + target.to_quaternion().to_matrix() @ back, follow)
    v = (want - s) - u * (want - s).dot(u)
    if v.length > 1e-6:
        v.normalize()
        cos_a = (a * a + d * d - b * b) / (2 * a * d)
        e2 = s + a * (cos_a * u + math.sqrt(max(0.0, 1 - cos_a * cos_a)) * v)
        turn_about(arm, sh, (e - s).normalized().rotation_difference((e2 - s).normalized()).to_matrix())
        e, w = m(arm, el).to_translation(), m(arm, wr).to_translation()
        turn_about(arm, el, (w - e).normalized().rotation_difference((tp - e).normalized()).to_matrix())
    keep_world(arm, wr, target)
    return stretch


def stretch_of(arm, pin: Matrix, pin_target: Matrix):
    """How stretched the arms would be holding the tool at pin_target (their reach over their length), the pose untouched."""
    worst = 0.0
    for side, (sh, el, wr) in ARMS.items():
        s, e, w = (m(arm, b).to_translation() for b in (sh, el, wr))
        t = (pin_target @ pin.inverted() @ m(arm, wr)).to_translation()
        worst = max(worst, (t - s).length / ((e - s).length + (w - e).length))
    return worst


def hold(arm, pin_target: Matrix, follow=0.0):
    """The tool (the right hand's weapon pin) to pin_target, both hands keeping their grips on it (reach()'s follow).
    Returns the arms' stretch."""
    pin = m(arm, PIN)
    grips = {side: pin.inverted() @ m(arm, ARMS[side][2]) for side in ARMS}
    stretch = reach(arm, "R", pin_target @ grips["R"], follow)
    return max(stretch, reach(arm, "L", pin_target @ grips["L"], follow))


def aim_fp(pin: Matrix, cam: Vector, tip: Vector, place):
    """First person: the tool (the pin) where place has it. aim False: where it was. at (right, down: degrees, how far): its
    beam's start there from the view's eye, its barrel's line through the view's middle CONVERGE m ahead of the camera bone,
    turned the least from where it was, then spun so many degrees about the barrel (spin). Else turned the least till its
    barrel's line meets that, about what stays put (pivot): "pin" the right hand, "eye" the view's eye (the tool looks as it
    did, moved across the view:, turned about the hand the drill's body swung up into the view)."""
    p, r = pin.to_translation(), pin.to_3x3()
    if not place.get("aim", True):
        return pin.copy()
    goal = cam + AHEAD * CONVERGE
    eye = cam - AHEAD * EYE_BACK
    if place.get("at"):
        right, down, far = place["at"]
        t0 = eye + far * (AHEAD + RIGHT * math.tan(math.radians(right)) - UP * math.tan(math.radians(down))).normalized()
        d = (goal - t0).normalized()
        r = Matrix.Rotation(math.radians(place.get("spin", 0.0)), 3, d) @ (r @ X).normalized().rotation_difference(d).to_matrix() @ r
        return Matrix.Translation(t0 - r @ tip) @ r.to_4x4()
    if place.get("pivot", "pin") == "pin":
        for _ in range(6):
            line = p + r @ Vector((0, tip.y, tip.z))   # (the barrel's line: through here, along r @ X)
            r = (r @ X).normalized().rotation_difference((goal - line).normalized()).to_matrix() @ r
        return Matrix.Translation(p) @ r.to_4x4()
    t = pin.copy()
    for _ in range(12):   # (about the eye: the beam's start moves as it turns)
        q = (t.to_3x3() @ X).normalized().rotation_difference((goal - t @ tip).normalized())
        t = Matrix.Translation(eye) @ q.to_matrix().to_4x4() @ Matrix.Translation(-eye) @ t
    return t


def aim_tp(pin: Matrix, tip: Vector, pitch, left: Matrix, through=None, turn=(0.0, 0.0)):
    """Third person: the tool turned (the least) about the left hand's grip (the right arm, bent nearer the body, has the
    slack). Aiming level (pitch 0): its barrel's line meets the camera's view line CONVERGE_TP m out. Else its barrel along
    the aim at pitch (degrees up) turned as the level one is (turn: tangents right and up of the aim, as the game turns the
    drill's probe), its line through `through` if given (the tool slid along it to where the left grip comes nearest its
    place)."""
    grip = left.to_translation()
    b0, r0, p0 = (pin.to_3x3() @ X).normalized(), pin.to_3x3(), pin.to_translation()

    def turned(d):
        q = b0.rotation_difference(d).to_matrix()
        return q @ r0, grip + q @ (p0 - grip)
    if pitch == 0:
        goal = FOCUS + AHEAD * CONVERGE_TP
        d = AHEAD
        for _ in range(8):
            r, p = turned(d)
            d = (goal - (p + r @ Vector((0, tip.y, tip.z)))).normalized()
        r, p = turned(d)
        return Matrix.Translation(p) @ r.to_4x4()
    a = math.radians(pitch)
    ahead, up = AHEAD * math.cos(a) + UP * math.sin(a), UP * math.cos(a) - AHEAD * math.sin(a)
    d = (ahead + RIGHT * turn[0] + up * turn[1]).normalized()
    r, p = turned(d)
    if through is not None:
        g = pin.inverted() @ grip                     # (the left grip in the tool's own space)
        base = through - r @ Vector((0, tip.y, tip.z))
        p = base + d * (grip - base - r @ g).dot(d)
    return Matrix.Translation(p) @ r.to_4x4()


def barrel_report(arm, tip, cam=None):
    pin = m(arm, PIN)
    b = (pin.to_3x3() @ X).normalized()
    yaw = math.degrees(math.atan2(b.dot(RIGHT), b.dot(AHEAD)))
    pitch = math.degrees(math.asin(max(-1, min(1, b.dot(UP)))))
    out = {"yaw": round(yaw, 2), "pitch": round(pitch, 2)}
    t = pin @ tip
    if cam is not None:
        rel = t - cam
        out["tip_right_deg"] = round(math.degrees(math.atan2(rel.dot(RIGHT), rel.dot(AHEAD))), 1)
        out["tip_down_deg"] = round(-math.degrees(math.atan2(rel.dot(UP), rel.dot(AHEAD))), 1)
        out["tip_from_camera"] = [round(rel.dot(RIGHT), 3), round(rel.dot(AHEAD), 3), round(rel.dot(UP), 3)]
    return out, t


def reference(rel, kind, tip, place=None, game=None):
    """The move worked out at a reference clip's first frame: (the pin there, where it goes). First person relative to the
    camera bone, from the pose as the game shows it (fp_blend.as_in_game: game, (the mask, the base pose)), to where place
    has it (aim_fp); third person relative to the chest."""
    arm, act, lo, hi, _ = import_clip(rel)
    pose_at(lo)
    pin = m(arm, PIN)
    if kind == "fp":
        cam = m(arm, CAMERA).to_translation()
        base = pin
        if game is not None:   # (the view too as the game shows it: its camera bone 9 cm further ahead and 3 cm lower)
            fp_blend.as_in_game(arm, *game)
            base = m(arm, PIN)
        goal = aim_fp(base, m(arm, CAMERA).to_translation(), tip, place or {})
        return Matrix.Translation(-cam) @ goal @ (Matrix.Translation(-cam) @ pin).inverted()
    chest = m(arm, CHEST)
    goal = aim_tp(pin, tip, 0.0, m(arm, ARMS["L"][2]))
    return (chest.inverted() @ goal) @ (chest.inverted() @ pin).inverted()


def build(tool, cfg, name, kind, replaces, pose_from, move, tip, through, turn, game=None):
    """One clip: its poses frame by frame, exported (first person made to show as made where the game blends it with the base
    layer: game, (the mask, the base pose)). Returns its record."""
    global KEEP
    # the replaced clip: its bones, length, events
    arm, act, lo, hi, keep = import_clip(replaces)
    frames = int(round(hi - lo))
    still = kind not in ("fp", "tp")
    if still:   # (held still: the pose from its own source's first frame)
        src = cfg["fp_ref"] if kind == "fp_still" else (pose_from or replaces)
        arm, act, plo, _, _ = import_clip(src)
    else:
        plo = lo
    KEEP = keep
    bones = [pb.name for pb in arm.pose.bones]

    def local(b):
        pb = arm.pose.bones[b]
        return (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())

    sampled = []
    for f in range(frames + 1):
        pose_at(plo if still else lo + f)
        sampled.append(({b: local(b) for b in bones}))
        if still:
            break
    arm.animation_data.action = None
    poses, worst, report, cut = [], 0.0, None, 0.0
    for f, pose in enumerate(sampled):
        for b, (l, q, s_) in pose.items():
            pb = arm.pose.bones[b]
            pb.location, pb.rotation_quaternion, pb.scale = l, q, s_
        bpy.context.view_layer.update()
        pin = m(arm, PIN)
        if kind in ("fp", "fp_still"):   # (carried: "fp"; working, held still: "fire")
            cam = m(arm, CAMERA).to_translation()
            goal = Matrix.Translation(cam) @ move["fp" if kind == "fp" else "fire"] @ Matrix.Translation(-cam) @ pin
        elif kind == "tp":
            chest = m(arm, CHEST)
            goal = chest @ move["tp"] @ chest.inverted() @ pin
        if kind in ("fp", "tp") and stretch_of(arm, pin, goal) > REACH:   # (a frame the arms can't take the whole move in,
            full = goal                                                    # as an equip's start: as much of it as they can)
            for k in range(9, -1, -1):
                t = k / 10
                goal = (Matrix.Translation(pin.to_translation().lerp(full.to_translation(), t))
                        @ pin.to_quaternion().slerp(full.to_quaternion(), t).to_matrix().to_4x4())
                if stretch_of(arm, pin, goal) <= REACH:
                    break
            cut = max(cut, round(1 - t, 1))
        if kind not in ("fp", "fp_still", "tp"):   # (its line through the probe's start where the arms reach that far, else as near it as they reach)
            left = m(arm, ARMS["L"][2])
            free = aim_tp(pin, tip, kind, left, turn=turn)
            goal, share = free, 0.0
            if through is not None:
                lined = aim_tp(pin, tip, kind, left, through, turn)
                for k in range(10, -1, -1):
                    t = k / 10
                    cand = Matrix.Translation(free.to_translation().lerp(lined.to_translation(), t)) @ free.to_3x3().to_4x4()
                    if stretch_of(arm, pin, cand) <= REACH:
                        goal, share = cand, t
                        break
        worst = max(worst, hold(arm, goal, FP_FOLLOW if kind in ("fp", "fp_still") else 0.0))
        if f == 0:
            report, _ = barrel_report(arm, tip, m(arm, CAMERA).to_translation() if kind in ("fp", "fp_still") else None)
            if kind not in ("fp", "fp_still", "tp"):
                report["on_probe_line"] = share
                if through is not None:   # (how far its beam's line passes from the probe's start)
                    pn = m(arm, PIN)
                    d = (pn.to_3x3() @ X).normalized()
                    o = pn @ Vector((0, tip.y, tip.z))
                    report["probe_miss_m"] = round(((through - o) - d * (through - o).dot(d)).length, 3)
        if kind in ("fp", "fp_still") and game:   # (shown in game as made: fp_blend)
            turned = fp_blend.compensate(arm, *game)
            if f == 0:
                report["in_game_turned"] = turned
        poses.append({b: local(b) for b in bones})
    if worst > TOO_FAR:
        raise SystemExit(f"holds: {name}: an arm can't reach its grip ({worst:.3f} of its length): look at the shift")
    if still:
        poses = poses * (frames + 1)
    new = bpy.data.actions.new(name)
    arm.animation_data.action = new
    for f, pose in enumerate(poses):
        for b, (l, q, s_) in pose.items():
            pb = arm.pose.bones[b]
            pb.location, pb.rotation_quaternion, pb.scale = l, q, s_
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("scale", frame=f)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, frames
    out = os.path.join(ROOT, cfg["out"])
    os.makedirs(out, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, name + ".fbx"), use_selection=False, object_types={"ARMATURE"},
                             add_leaf_bones=False, bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
                             bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_step=1.0,
                             bake_anim_simplify_factor=0.0)
    a = asset(replaces)
    record = {"length": round(frames / FPS, 4), "frames": frames, "replaces": os.path.basename(replaces)[:-len(".fbx")],
              "events": a.get("Events") or [], "reference": a.get("ReferencePose") or "FirstKeyframe",
              "reference_source": a.get("ReferencePoseSource"), "bones": len(KEEP), "stretch": round(worst, 3), "move_cut": cut,
              "barrel": report}
    print("CLIP", tool, name, json.dumps(record))
    return record


BASE_FP = fp_blend.base_pose(SDK)   # (the first-person base layer's standing pose)
done = {}
for tool, cfg in TOOLS.items():
    with open(os.path.join(ROOT, cfg["layout"])) as f:
        lay = json.load(f)
    tip = Vector(lay["effects"]["position"])
    game = (fp_blend.mask(SDK, tool), BASE_FP)
    move = {"fp": reference(cfg["fp_ref"], "fp", tip, cfg["carry"], game), "fire": reference(cfg["fp_ref"], "fp", tip, cfg["fire"], game),
            "tp": reference(cfg["tp_ref"], "tp", tip)}
    clips, through, probe, turn = {}, None, None, (0.0, 0.0)
    for name, kind, replaces, pose_from in cfg["clips"]:
        if kind == LOOK_UP or kind == LOOK_DOWN:   # (the drill's up and down: their lines through the level one's probe start)
            if through is None:
                raise SystemExit("holds: the level aim comes before the up and down ones")
        clips[name] = build(tool, cfg, name, kind, replaces, pose_from, move, tip, through, turn, game)
        if name.endswith("_Aim") and cfg["probe"]:   # (the level aim: the probe starts PROBE_BACK behind its tip)
            arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
            pose_at(0)
            pin = m(arm, PIN)
            d = (pin.to_3x3() @ X).normalized()
            through = pin @ tip - d * PROBE_BACK
            turn = (d.dot(RIGHT) / d.dot(AHEAD), d.dot(UP) / d.dot(AHEAD))   # (its turn off the aim: tangents right, up)
            start = through - UP * HEAD_HEIGHT   # (from the head point: the character's root, HEAD_HEIGHT up)
            probe = {"start": [round(start.dot(RIGHT), 4), round(start.dot(UP), 4), round(start.dot(AHEAD), 4)], "back": PROBE_BACK,
                     "turn": [round(math.atan(turn[0]), 5), round(math.atan(turn[1]), 5)]}
    for f in sorted(os.listdir(os.path.join(ROOT, cfg["out"]))):   # (clips no longer made)
        if f.endswith((".fbx", ".fbx.meta", ".animation", ".animation.meta")) and f.split(".")[0] not in clips:
            os.remove(os.path.join(ROOT, cfg["out"], f))
            print("CLIP removed", f)
    done[tool] = {"clips": clips, "also": cfg["also"], "probe": probe, "converge": CONVERGE, "carry": cfg["carry"], "fire": cfg["fire"]}
with open(os.path.join(HERE, "holds.json"), "w", encoding="utf-8") as fh:
    json.dump(done, fh, indent=1)
print("HOLDS written")
