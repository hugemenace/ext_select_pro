# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import os

from bpy.types import Context

from ..native import NATIVE_AVAILABLE
from ..config.prediction_files import CONFIG_CUSTOM_NAME
from ..config.saved_selections import SAVED_SELECTION_MODES
from ..predict.predictions_config_file import get_config_path
from ...common.polling import (
    Check, get_mode, ACTIVE_EDIT_UV, ACTIVE_EDIT_MESH, ACTIVE_EDIT_MESH_EDGES, ACTIVE_EDIT_MESH_FACES,
    ACTIVE_EDIT_MESH_VERTICES, ctx_has_active_object_outside_object_mode,
)


SELECTION_TOGGLE_MODES = {"OBJECT", "EDIT_MESH", "EDIT_CURVE", "EDIT_ARMATURE", "EDIT_LATTICE", "EDIT_UV", "POSE"}


def ctx_native_available(context: Context) -> bool:
    return NATIVE_AVAILABLE


def ctx_is_selection_toggle_mode(context: Context) -> bool:
    return get_mode(context) in SELECTION_TOGGLE_MODES


def ctx_custom_config_is_missing(context: Context) -> bool:
    return not os.path.exists(get_config_path(CONFIG_CUSTOM_NAME))


def ctx_is_saved_selection_mode(context: Context) -> bool:
    return get_mode(context) in SAVED_SELECTION_MODES


NATIVE: tuple[Check, ...] = ((ctx_native_available, "Select Pro native module is not available"),)

NATIVE_EDIT_MESH: tuple[Check, ...] = (*NATIVE, *ACTIVE_EDIT_MESH)
NATIVE_EDIT_MESH_VERTICES: tuple[Check, ...] = (*NATIVE, *ACTIVE_EDIT_MESH_VERTICES)
NATIVE_EDIT_MESH_EDGES: tuple[Check, ...] = (*NATIVE, *ACTIVE_EDIT_MESH_EDGES)
NATIVE_EDIT_MESH_FACES: tuple[Check, ...] = (*NATIVE, *ACTIVE_EDIT_MESH_FACES)
NATIVE_EDIT_UV: tuple[Check, ...] = (*NATIVE, *ACTIVE_EDIT_UV)

SAVED_SELECTION_MODE: tuple[Check, ...] = ((ctx_is_saved_selection_mode, "Not available in this mode"),)

SAVED_SELECTIONS: tuple[Check, ...] = (
    *SAVED_SELECTION_MODE,
    (ctx_has_active_object_outside_object_mode, "No active object"),
)

SELECTION_TOGGLE: tuple[Check, ...] = (
    (ctx_is_selection_toggle_mode, "Not available in this mode"),
    (ctx_has_active_object_outside_object_mode, "No active object"),
)

CUSTOM_CONFIG_MISSING: tuple[Check, ...] = ((ctx_custom_config_is_missing, "The custom config file already exists"),)
