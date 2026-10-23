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

from bpy.types import Context

from . import prediction_cache
from . import predict_menu_base
from ...common.operators import OperatorResult


class WM_OT_select_pro_reset_prediction_cache(bpy.types.Operator):
    bl_idname = "wm.select_pro_reset_prediction_cache"
    bl_label = "Reset Prediction Cache"
    bl_description = "Clear the automatic thresholds and cached predictions"
    bl_options = {"REGISTER"}

    def execute(self, context: Context) -> OperatorResult:
        predict_menu_base.AUTOMATIC_LIMITS.clear()
        prediction_cache.clear()

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(WM_OT_select_pro_reset_prediction_cache)


def unregister() -> None:
    bpy.utils.unregister_class(WM_OT_select_pro_reset_prediction_cache)
