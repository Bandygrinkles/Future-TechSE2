"""Blender-side: a first-person tool clip as the game plays it (the user's screenshots: the grinder "still held at
an upward angle and the drill is held outright properly", standing in 1 g).

The game's first-person controller (Characters/Shared/AnimationControllers/ControllerFirstPerson.def) plays a tool's clip in
the tool's own layer, an Override with a bone mask: only the mask's bones come from the clip. The rest come from the base
layer, standing: FPV_Idle. The drill's mask has Chest_M, the grinder's hasn't, so the game's grinder clip's chest (38 degrees
turned from the standing one) never shows. Our grinder clips aimed with that chest pointed 37 degrees left and 18 up in game.
So the clips are made as before (make_hold_clips.py: aimed on their own skeleton), then each bone of the mask whose parent the
game takes from the base layer (the scapulas, the head) is given the local pose that puts it where the clip has it, its
parent posed as the base layer has it (compensate): everything below lands as made.
The rig is then placed by its camera bone's position and turned by the look's pitch only
(CharacterFirstPersonFixedCameraAnimatorStrategyComponent): the blended pose's own turns are what the view sees.
"""
import json
import math
import os

import bpy
from mathutils import Matrix

MASKS = {"drill": "FPV_DrillMask.def", "grinder": "FPV_GrinderMask.def"}   # (the tools' first-person layers' masks)
BASE = ("FPV", "FPV_Idle.fbx")   # the base layer's standing clip (its IdleTurn mixer's)


def mask(sdk: str, tool: str) -> set:
    """The bones a tool's first-person layer takes from its clip."""
    path = os.path.join(sdk, "GameData", "Vanilla", "Assets", "Characters", "Shared", "AnimationControllers", MASKS[tool])
    with open(path, encoding="utf-8-sig") as f:
        return {b["$Key"]["Name"] for b in json.load(f)["$Value"]["Bones"]}


def base_pose(sdk: str) -> dict:
    """The standing clip's first frame: each bone's pose from its parent's ({bone: Matrix}). Resets Blender's scene."""
    path = os.path.join(sdk, "GameData", "Vanilla", "Assets", "Characters", "Shared", "Animations", "Male", *BASE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    bpy.context.scene.frame_set(int(arm.animation_data.action.frame_range[0]))
    bpy.context.view_layer.update()
    out = {}
    for pb in arm.pose.bones:
        out[pb.name] = (pb.parent.matrix.inverted() @ pb.matrix) if pb.parent else pb.matrix.copy()
    return out


def _parents_first(arm):
    out = []

    def walk(pb):
        out.append(pb)
        for c in pb.children:
            walk(c)
    for pb in arm.pose.bones:
        if pb.parent is None:
            walk(pb)
    return out


def _basis(pb, local):
    """A pose bone's own pose (from its rest) for a pose from its parent (local)."""
    rest = pb.bone.matrix_local
    parent_rest = pb.parent.bone.matrix_local if pb.parent else Matrix.Identity(4)
    return rest.inverted() @ parent_rest @ local


def compensate(arm, keep: set, base: dict) -> dict:
    """The armature's pose made to show the same in game: each bone of keep (a tool's mask) whose parent the game takes from
    the base layer is given the pose from its parent that puts it where it is now, its parent (and its parent's) posed as the
    base layer has them. The bones below keep their own. Sets those bones' poses (so this skeleton now shows them turned:
    export it as it is). Returns {bone: how far it was turned (degrees)}."""
    game, new = {}, {}
    for pb in _parents_first(arm):
        parent = game.get(pb.parent.name) if pb.parent else Matrix.Identity(4)
        if pb.name in keep:
            if pb.parent is None or pb.parent.name not in keep:
                new[pb.name] = parent.inverted() @ pb.matrix
            game[pb.name] = pb.matrix.copy()
        else:
            own = base.get(pb.name)
            if own is None:   # (a bone the standing clip hasn't: its own)
                own = (pb.parent.matrix.inverted() @ pb.matrix) if pb.parent else pb.matrix.copy()
            game[pb.name] = parent @ own
    turned = {}
    for name, local in new.items():
        pb = arm.pose.bones[name]
        before = pb.matrix_basis.to_quaternion()
        pb.matrix_basis = _basis(pb, local)
        turned[name] = round(math.degrees(before.rotation_difference(pb.matrix_basis.to_quaternion()).angle), 2)
    bpy.context.view_layer.update()
    return turned


def as_in_game(arm, keep: set, base: dict):
    """The armature's bones outside keep (a tool's mask) posed as the base layer has them, relative to their parents (a
    bone's own pose from its rest: rest^-1 . parent's rest . its pose from its parent)."""
    for pb in arm.pose.bones:
        if pb.name in keep or pb.name not in base:
            continue
        pb.matrix_basis = _basis(pb, base[pb.name])
    bpy.context.view_layer.update()
