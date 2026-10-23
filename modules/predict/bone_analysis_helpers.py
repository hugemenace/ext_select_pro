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

from numpy.typing import NDArray
from collections.abc import Iterable
from bpy.types import EditBone, PoseBone


def build_name_to_index(bones: Iterable[EditBone | PoseBone]) -> dict[str, int]:
    return {bone.name: index for index, bone in enumerate(bones)}


def build_parent_indices(bones: Iterable[EditBone | PoseBone], name_to_index: dict[str, int]) -> NDArray[np.int32]:
    return np.array(
        [name_to_index[bone.parent.name] if bone.parent else -1 for bone in bones],
        dtype=np.int32
    )


def build_child_counts(bones: Iterable[EditBone | PoseBone]) -> NDArray[np.int32]:
    return np.array([len(bone.children) for bone in bones], dtype=np.int32)
