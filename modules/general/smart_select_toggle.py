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
from ...common.errors import report_error
from ..lib.polling import SELECTION_TOGGLE
from ...common.operators import OperatorResult
from ...common.polling import get_mode, poll_with_message


class VIEW3D_OT_select_pro_toggle_selection(bpy.types.Operator):
    bl_idname = "view3d.select_pro_toggle_selection"
    bl_label = "Smart Select Toggle"
    bl_description = "Select all if not all selected, deselect all if all selected"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTION_TOGGLE)

    def execute(self, context: Context) -> OperatorResult:
        try:
            mode = get_mode(context)

            if mode == "OBJECT":
                return self._execute_object(context)

            return {"CANCELLED"}
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}

    def _execute_object(self, context: Context) -> OperatorResult:
        assert context.view_layer is not None
        objects = [obj for obj in context.view_layer.objects if obj.visible_get() and not obj.hide_select]
        all_selected = all(obj.select_get() for obj in objects)

        for obj in objects:
            obj.select_set(not all_selected)

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(VIEW3D_OT_select_pro_toggle_selection)


def unregister() -> None:
    bpy.utils.unregister_class(VIEW3D_OT_select_pro_toggle_selection)
