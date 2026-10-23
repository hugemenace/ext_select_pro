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

from ... import HOST
from ..core import operator_base
from ...common.errors import report_error
from ...common.operators import OperatorResult
from ..properties.accessors import window_manager_properties
from ..core.operator_base import register_operator, unregister_operator


class WM_OT_select_pro_reset_double_click_defaults(bpy.types.Operator):
    bl_idname = "wm.select_pro_reset_double_click_defaults"
    bl_label = "Reset Double-Click Defaults"
    bl_description = "Restore all double-click operator properties to their default values"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context: Context) -> OperatorResult:
        try:
            remembered = window_manager_properties(context.window_manager)

            for initialized_key in operator_base.REMEMBERED_INITIALIZED_KEYS:
                setattr(remembered, initialized_key, False)

            return {"FINISHED"}
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}


def register() -> None:
    register_operator(WM_OT_select_pro_reset_double_click_defaults)


def unregister() -> None:
    unregister_operator(WM_OT_select_pro_reset_double_click_defaults)
