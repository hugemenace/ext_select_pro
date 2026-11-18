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

from bpy.types import Context

from ... import HOST
from ...common.errors import reports_errors
from ..config.double_click import DOUBLE_CLICK_FAILED
from ...common.operators import OperatorResult, run_operator
from ..preferences.preferences import select_pro_preferences
from ...common.polling import poll_with_message, get_uv_select_mode, IN_EDIT_UV_MODE


class UV_OT_select_pro_double_click(bpy.types.Operator):
    bl_idname = "uv.select_pro_double_click"
    bl_label = "Edit UV Mode Double Click Dispatch (Internal)"
    bl_options = {"INTERNAL", "MACRO"}
    bl_description = "Internal dispatch operator for edit UV mode double click"

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_EDIT_UV_MODE)

    @reports_errors(HOST)
    def execute(self, context: Context) -> OperatorResult:
        uv_select_mode = get_uv_select_mode(context)

        try:
            if uv_select_mode == "VERTEX":
                return self._run_edit_uv_vertex_operator(context)
            elif uv_select_mode == "EDGE":
                return self._run_edit_uv_edge_operator(context)
            elif uv_select_mode == "FACE":
                return self._run_edit_uv_face_operator(context)
            else:
                return self._run_edit_uv_island_operator(context)
        except RuntimeError:
            self.report({"WARNING"}, DOUBLE_CLICK_FAILED)

            return {"FINISHED"}

    def _run_edit_uv_vertex_operator(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_edit_uv_vertex_operator
        match preference:
            case "NOTHING":
                return {"PASS_THROUGH"}
            case "SELECT_LINKED":
                result = run_operator("uv.select_linked")
                bpy.ops.ed.undo_push(message="Select Linked")

                return result
            case _:
                return {"PASS_THROUGH"}

    def _run_edit_uv_edge_operator(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_edit_uv_edge_operator
        match preference:
            case "NOTHING":
                return {"PASS_THROUGH"}
            case "SELECT_LINKED":
                result = run_operator("uv.select_linked")
                bpy.ops.ed.undo_push(message="Select Linked")

                return result
            case "SELECT_SIMILAR_LENGTH":
                result = run_operator("uv.select_similar", type="LENGTH")
                bpy.ops.ed.undo_push(message="Select Similar")

                return result
            case "SELECT_SIMILAR_LENGTH_3D":
                result = run_operator("uv.select_similar", type="LENGTH_3D")
                bpy.ops.ed.undo_push(message="Select Similar")

                return result
            case _:
                return {"PASS_THROUGH"}

    def _run_edit_uv_face_operator(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_edit_uv_face_operator
        match preference:
            case "NOTHING":
                return {"PASS_THROUGH"}
            case "SELECT_LINKED":
                result = run_operator("uv.select_linked")
                bpy.ops.ed.undo_push(message="Select Linked")

                return result
            case "SELECT_SIMILAR_AREA":
                result = run_operator("uv.select_similar", type="AREA")
                bpy.ops.ed.undo_push(message="Select Similar")

                return result
            case "SELECT_SIMILAR_AREA_3D":
                result = run_operator("uv.select_similar", type="AREA_3D")
                bpy.ops.ed.undo_push(message="Select Similar")

                return result
            case "SELECT_SIMILAR_MATERIAL":
                result = run_operator("uv.select_similar", type="MATERIAL")
                bpy.ops.ed.undo_push(message="Select Similar")

                return result
            case "SELECT_SIMILAR_OBJECT":
                result = run_operator("uv.select_similar", type="OBJECT")
                bpy.ops.ed.undo_push(message="Select Similar")

                return result
            case "SELECT_SIMILAR_SIDES":
                result = run_operator("uv.select_similar", type="SIDES")
                bpy.ops.ed.undo_push(message="Select Similar")

                return result
            case _:
                return {"PASS_THROUGH"}

    def _run_edit_uv_island_operator(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_edit_uv_island_operator
        match preference:
            case "NOTHING":
                return {"PASS_THROUGH"}
            case "SELECT_SIMILAR_ISLAND_SHAPE":
                return run_operator(
                    "uv.select_pro_select_similar_island_shape", "INVOKE_DEFAULT", invoked_via_double_click=True,
                )
            case _:
                return {"PASS_THROUGH"}


def register() -> None:
    bpy.utils.register_class(UV_OT_select_pro_double_click)


def unregister() -> None:
    bpy.utils.unregister_class(UV_OT_select_pro_double_click)
