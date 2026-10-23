# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import numpy as np

from bpy.types import Context

from .. import native
from . import predictor_base
from .predictor_base import PredictionMetadata
from ...common.bones import is_pose_bone_selected
from .bone_analysis_helpers import build_name_to_index, build_parent_indices, build_child_counts


class NativePosePredictor(predictor_base.PredictorBase):
    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        pose = metadata["pose_data"]
        assert pose is not None
        pose_bones = pose.bones

        if not pose_bones:
            self._store_tokens([])

            return

        name_to_index = build_name_to_index(pose_bones)

        bone_names = []
        bone_select = []
        bone_lengths = []
        bone_colors = []
        bone_shape_ids = []
        bone_collection_keys = []

        for bone in pose_bones:
            bone_names.append(bone.name)
            bone_select.append(1 if is_pose_bone_selected(bone) else 0)
            bone_lengths.append(bone.bone.length)
            # A pose bone's colour overrides its bone's colour, unless the pose bone's palette is `DEFAULT`.
            color = bone.color if bone.color is not None and bone.color.palette != "DEFAULT" else bone.bone.color
            bone_colors.append(color.palette if color is not None else "")
            bone_shape_ids.append(bone.custom_shape.name if bone.custom_shape is not None else "")
            bone_collection_keys.append(",".join(sorted(collection.name for collection in bone.bone.collections)))

        active_bone = context.active_pose_bone
        active_rotation_mode = "XYZ"
        active_rotation_w = active_rotation_x = active_rotation_y = active_rotation_z = 0.0
        active_scale_x = active_scale_y = active_scale_z = 1.0

        if active_bone is not None:
            active_rotation_mode = active_bone.rotation_mode
            if active_rotation_mode == "QUATERNION":
                active_rotation_w, active_rotation_x, active_rotation_y, active_rotation_z = (
                    float(value) for value in active_bone.rotation_quaternion
                )
            elif active_rotation_mode == "AXIS_ANGLE":
                active_rotation_w, active_rotation_x, active_rotation_y, active_rotation_z = (
                    float(value) for value in active_bone.rotation_axis_angle
                )
            else:
                active_rotation_x, active_rotation_y, active_rotation_z = (
                    float(value) for value in active_bone.rotation_euler
                )

            scale = active_bone.scale
            active_scale_x = float(scale[0])
            active_scale_y = float(scale[1])
            active_scale_z = float(scale[2])

        analyser = native.PoseArmatureAnalyser()
        analyser.set_bones(
            bone_names,
            np.array(bone_select, dtype=np.uint8),
            np.array(bone_lengths, dtype=np.float32),
            build_parent_indices(pose_bones, name_to_index),
            build_child_counts(pose_bones),
            bone_colors,
            bone_shape_ids,
            bone_collection_keys,
        )
        analyser.set_active_pose(
            active_rotation_mode,
            active_rotation_w, active_rotation_x, active_rotation_y, active_rotation_z,
            active_scale_x, active_scale_y, active_scale_z,
        )
        tokens = analyser.analyse()

        self._store_tokens(tokens)
