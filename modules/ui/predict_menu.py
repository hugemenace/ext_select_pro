# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import bpy

from ... import HOST
from ..config import operator_table
from ...common.bootstrap import version_string
from ..predict.simple_menu_base import MenuItem
from .object_menu import MENU_ITEMS as OBJ_MENU_ITEMS
from ..predict.predictor_obj import NativeObjPredictor
from ..predict.predict_menu_base import PredictMenuBase
from ..preferences.preferences import select_pro_preferences
from .edit_mesh_menu import MENU_ITEMS as EDIT_MESH_MENU_ITEMS
from .edit_curve_menu import MENU_ITEMS as EDIT_CURVE_MENU_ITEMS
from ..predict.predictor_edit_mesh import NativeEditMeshPredictor
from ..predict.predictor_edit_curve import NativeEditCurvePredictor


object_mode_predictor = NativeObjPredictor()
edit_mesh_mode_predictor = NativeEditMeshPredictor()
edit_curve_mode_predictor = NativeEditCurvePredictor()


def create_pinned_items(mode: str) -> list[MenuItem]:
    select_all = operator_table.OPERATORS[mode]["SELECT_ALL"]
    pinned_items: list[MenuItem] = [("operator", select_all[variant]) for variant in ("ALL", "NONE", "INVERT")]

    preferences = select_pro_preferences()
    if preferences.enable_smart_select_toggle:
        smart_toggle_operator = operator_table.OPERATORS[mode]["SP_SMART_SELECT_TOGGLE"]["DEFAULT"]

        return [("operator", smart_toggle_operator), pinned_items[2]]

    return pinned_items


class SELECT_PRO_MT_predict(PredictMenuBase):
    bl_label = f"Select Pro — v{version_string(HOST.metadata)}"
    bl_idname = "SELECT_PRO_MT_predict"

    operators = operator_table.OPERATORS

    mode_config = {
        "OBJECT": {
            "predictor": object_mode_predictor,
            "submenus": [
                {"idname": "SELECT_PRO_MT_blender_obj", "label": "Object Selection...", "items": OBJ_MENU_ITEMS},
            ],
        },
        "EDIT_MESH": {
            "predictor": edit_mesh_mode_predictor,
            "submenus": [
                {
                    "idname": "SELECT_PRO_MT_blender_edit_mesh", "label": "Mesh Selection...",
                    "items": EDIT_MESH_MENU_ITEMS,
                },
            ],
        },
        "EDIT_CURVE": {
            "predictor": edit_curve_mode_predictor,
            "submenus": [
                {
                    "idname": "SELECT_PRO_MT_blender_edit_curve", "label": "Curve Selection...",
                    "items": EDIT_CURVE_MENU_ITEMS,
                },
            ],
        },
    }

    options_menu = ("SELECT_PRO_MT_options", "Options...", "TOOL_SETTINGS")


# The pinned items depend on a preference, which only exists once the preferences are registered.
def register() -> None:
    for mode, config in SELECT_PRO_MT_predict.mode_config.items():
        config["pinned_items"] = create_pinned_items(mode)

    bpy.utils.register_class(SELECT_PRO_MT_predict)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_predict)
