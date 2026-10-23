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
from ...common.polling import ctx_object
from ...common.bones import get_object_pose
from .predictor_base import PredictionMetadata
from .bone_analysis_helpers import build_name_to_index, build_parent_indices, build_child_counts


class NativeEditArmaturePredictor(predictor_base.PredictorBase):
    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        armature = metadata["armature_data"]
        assert armature is not None
        edit_bones = armature.edit_bones

        if not edit_bones:
            self._store_tokens([])

            return

        name_to_index = build_name_to_index(edit_bones)
        pose_bones = get_object_pose(ctx_object(context)).bones

        bone_names = []
        bone_select = []
        bone_lengths = []
        bone_colors = []
        bone_shape_ids = []
        bone_collection_keys = []

        for bone in edit_bones:
            bone_names.append(bone.name)
            bone_select.append(1 if (bone.select or bone.select_head or bone.select_tail) else 0)
            bone_lengths.append(bone.length)
            bone_colors.append(bone.color.palette if bone.color is not None else "")

            # A bone added in edit mode has no pose bone until edit mode is left.
            pose_bone = pose_bones.get(bone.name)
            custom_shape = pose_bone.custom_shape if pose_bone is not None else None
            bone_shape_ids.append(custom_shape.name if custom_shape is not None else "")

            bone_collection_keys.append(",".join(sorted(collection.name for collection in bone.collections)))

        analyser = native.EditArmatureAnalyser()
        analyser.set_bones(
            bone_names,
            np.array(bone_select, dtype=np.uint8),
            np.array(bone_lengths, dtype=np.float32),
            build_parent_indices(edit_bones, name_to_index),
            build_child_counts(edit_bones),
            bone_colors,
            bone_shape_ids,
            bone_collection_keys,
        )
        tokens = analyser.analyse()

        self._store_tokens(tokens)
