#
#     ▗ ▐▖  ▂▏  ▃▅ ▄▇▛▀▔
#    ▕█▁█▏▟▘▓▌▗▓▀▁ █▙▅▏
#    ▟█▜▓▕█▕█▘▓▘▝▒▏█▒▃▄▖ ▂           ▁  ▂▂▃▅▆▇▛
#    ▟▌▟▌▕█▓▀ ▜▅▆▛ ▀▀▔▔ ▟▓▏  ▅▅   ▄▇█▓▀▐██▛▀▀▔
#    ▔▏▓▘▕▃   ▁▂▂▄▄ ▃  ▗█▛  ▟█▓ ▕██▀▔  ▓█▂▃▖
#   ▗▆▖  ▓█▏▗▇█▒▛▀▔▐█▙ ▟▓▏ ▟█▜█▂▟█▏    ██▀▀▔
#   ███▏▟██▏▟█▒▂▂  ▓██▌█▛▗▆███▒▛▜█▄▂▂▃▃█▙▄▄▄▄▏
#  ▗██▒▓███▏██▓▛▘ ▕█████▌▐█▀▔▐█▙ ▀▜▓▛▀▔▀▀▀▀▔▔
#  ▟█▘██▛▓█▏█▙▂▂▃▃▕██░██▏▝▘  ▕██
#  █▌ ▝▘ ██▏▜▛▛▀▀▔ ▔▔ ▐█▏
#  ▝▏    ▜█▖
#        ▝█▏
#
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import bpy

from ... import HOST
from ..config import operator_table
from ...common.ui import menu_title
from ...common import predict_cache
from .pose_menu import MENU_ITEMS as POSE_MENU_ITEMS
from .object_menu import MENU_ITEMS as OBJ_MENU_ITEMS
from ..predict.predictor_obj import NativeObjPredictor
from ...common.predict_engine import PredictionSettings
from ..predict.predictor_pose import NativePosePredictor
from ..preferences.predictions import prediction_settings
from .edit_uv_menu import MENU_ITEMS as EDIT_UV_MENU_ITEMS
from ..preferences.preferences import select_pro_preferences
from ..predict.predictor_edit_uv import NativeEditUvPredictor
from .edit_mesh_menu import MENU_ITEMS as EDIT_MESH_MENU_ITEMS
from .edit_curve_menu import MENU_ITEMS as EDIT_CURVE_MENU_ITEMS
from ..predict.predictor_edit_mesh import NativeEditMeshPredictor
from ..predict.predictor_edit_curve import NativeEditCurvePredictor
from .edit_lattice_menu import MENU_ITEMS as EDIT_LATTICE_MENU_ITEMS
from .edit_armature_menu import MENU_ITEMS as EDIT_ARMATURE_MENU_ITEMS
from ..predict.predictor_edit_lattice import NativeEditLatticePredictor
from ...common.predict_menus import MenuItem, FooterMenu, PredictMenuBase
from ..predict.predictor_edit_armature import NativeEditArmaturePredictor


object_mode_predictor = NativeObjPredictor()
edit_mesh_mode_predictor = NativeEditMeshPredictor()
edit_curve_mode_predictor = NativeEditCurvePredictor()
edit_armature_mode_predictor = NativeEditArmaturePredictor()
edit_lattice_mode_predictor = NativeEditLatticePredictor()
edit_uv_mode_predictor = NativeEditUvPredictor()
pose_mode_predictor = NativePosePredictor()


def _shows_saved_selections() -> bool:
    return bool(select_pro_preferences().enable_saved_selections)


def _shows_options_menu() -> bool:
    return bool(select_pro_preferences().show_options_menu)


def create_pinned_items(mode: str) -> list[MenuItem]:
    select_all = operator_table.OPERATORS[mode]["SELECT_ALL"]
    pinned_items: list[MenuItem] = [("operator", select_all[variant]) for variant in ("ALL", "NONE", "INVERT")]

    preferences = select_pro_preferences()
    if preferences.enable_smart_select_toggle:
        smart_toggle_operator = operator_table.OPERATORS[mode]["SP_SMART_SELECT_TOGGLE"]["DEFAULT"]

        return [("operator", smart_toggle_operator), pinned_items[2]]

    return pinned_items


class SELECT_PRO_MT_predict(PredictMenuBase):
    bl_label = menu_title(HOST)
    bl_idname = "SELECT_PRO_MT_predict"

    groups = [operator_table.OPERATORS]

    mode_config = {
        "OBJECT": {
            "predictors": [object_mode_predictor],
            "submenus": [
                {"idname": "SELECT_PRO_MT_blender_obj", "label": "Object Selection...", "items": OBJ_MENU_ITEMS},
            ],
        },
        "EDIT_MESH": {
            "predictors": [edit_mesh_mode_predictor],
            "submenus": [
                {
                    "idname": "SELECT_PRO_MT_blender_edit_mesh", "label": "Mesh Selection...",
                    "items": EDIT_MESH_MENU_ITEMS,
                },
            ],
        },
        "EDIT_CURVE": {
            "predictors": [edit_curve_mode_predictor],
            "submenus": [
                {
                    "idname": "SELECT_PRO_MT_blender_edit_curve", "label": "Curve Selection...",
                    "items": EDIT_CURVE_MENU_ITEMS,
                },
            ],
        },
        "EDIT_ARMATURE": {
            "predictors": [edit_armature_mode_predictor],
            "submenus": [
                {
                    "idname": "SELECT_PRO_MT_blender_edit_armature", "label": "Armature Selection...",
                    "items": EDIT_ARMATURE_MENU_ITEMS,
                },
            ],
        },
        "EDIT_LATTICE": {
            "predictors": [edit_lattice_mode_predictor],
            "submenus": [
                {
                    "idname": "SELECT_PRO_MT_blender_edit_lattice", "label": "Lattice Selection...",
                    "items": EDIT_LATTICE_MENU_ITEMS,
                },
            ],
        },
        "EDIT_UV": {
            "predictors": [edit_uv_mode_predictor],
            "submenus": [
                {"idname": "SELECT_PRO_MT_blender_edit_uv", "label": "UV Selection...", "items": EDIT_UV_MENU_ITEMS},
            ],
        },
        "POSE": {
            "predictors": [pose_mode_predictor],
            "submenus": [
                {"idname": "SELECT_PRO_MT_blender_pose", "label": "Pose Selection...", "items": POSE_MENU_ITEMS},
            ],
        },
    }

    footer_menus = [
        FooterMenu("SELECT_PRO_MT_manage_selections", "Manage Selections...", "BOOKMARKS", _shows_saved_selections),
        FooterMenu("SELECT_PRO_MT_options", "Options...", "TOOL_SETTINGS", _shows_options_menu),
    ]

    @classmethod
    def _settings(cls) -> PredictionSettings:
        return prediction_settings()


# The pinned items depend on a preference, which only exists once the preferences are registered.
def register() -> None:
    for mode, config in SELECT_PRO_MT_predict.mode_config.items():
        config["pinned_items"] = create_pinned_items(mode)

    bpy.utils.register_class(SELECT_PRO_MT_predict)
    predict_cache.register()


def unregister() -> None:
    predict_cache.unregister()
    bpy.utils.unregister_class(SELECT_PRO_MT_predict)
