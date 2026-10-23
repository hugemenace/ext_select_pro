# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from .operator_table_pose import POSE_OPERATORS, POSE_PATCHES
from .prediction_files import CONFIG_VERSION, PREFERENCES_NAME
from .operator_table_object import OBJECT_OPERATORS, OBJECT_PATCHES
from .operator_table_edit_uv import EDIT_UV_OPERATORS, EDIT_UV_PATCHES
from .operator_table_edit_mesh import EDIT_MESH_OPERATORS, EDIT_MESH_PATCHES
from .operator_table_edit_curve import EDIT_CURVE_OPERATORS, EDIT_CURVE_PATCHES
from .operator_table_edit_lattice import EDIT_LATTICE_OPERATORS, EDIT_LATTICE_PATCHES
from .operator_table_edit_armature import EDIT_ARMATURE_OPERATORS, EDIT_ARMATURE_PATCHES
from ..predict.operator_tables import Patches, ModePatch, PatchVersion, OperatorTable, build_operators


BASE_OPERATORS: OperatorTable = {
    "OBJECT": OBJECT_OPERATORS,
    "EDIT_MESH": EDIT_MESH_OPERATORS,
    "EDIT_CURVE": EDIT_CURVE_OPERATORS,
    "EDIT_ARMATURE": EDIT_ARMATURE_OPERATORS,
    "EDIT_LATTICE": EDIT_LATTICE_OPERATORS,
    "EDIT_UV": EDIT_UV_OPERATORS,
    "POSE": POSE_OPERATORS,
}

# The operator table is written for Blender 5.0. A patch for an earlier version also applies to every version before
# it, and a patch for a later version also applies to every version after it. So each change is patched once, at the
# version nearest to 5.0 where it applies. A patch for a later version can also add an operator that 5.0 does not have.
MODE_PATCHES: dict[str, dict[PatchVersion, ModePatch]] = {
    "OBJECT": OBJECT_PATCHES,
    "EDIT_MESH": EDIT_MESH_PATCHES,
    "EDIT_CURVE": EDIT_CURVE_PATCHES,
    "EDIT_ARMATURE": EDIT_ARMATURE_PATCHES,
    "EDIT_LATTICE": EDIT_LATTICE_PATCHES,
    "EDIT_UV": EDIT_UV_PATCHES,
    "POSE": POSE_PATCHES,
}


def _patches_by_version() -> Patches:
    patches: Patches = {}

    for mode, mode_patches in MODE_PATCHES.items():
        for version, changes in mode_patches.items():
            patches.setdefault(version, {})[mode] = changes

    return patches


PATCHES = _patches_by_version()

OPERATORS = build_operators(BASE_OPERATORS, PATCHES, PREFERENCES_NAME, CONFIG_VERSION, (5, 0))
