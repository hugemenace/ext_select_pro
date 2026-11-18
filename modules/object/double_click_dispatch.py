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
from ...common.polling import ctx_active_object, poll_with_message, IN_OBJECT_MODE


class OBJECT_OT_select_pro_double_click(bpy.types.Operator):
    bl_idname = "object.select_pro_double_click"
    bl_label = "Object Mode Double Click Dispatch (Internal)"
    bl_options = {"INTERNAL", "MACRO"}
    bl_description = "Internal dispatch operator for object mode double click"

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_OBJECT_MODE)

    @reports_errors(HOST)
    def execute(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_object_operator
        try:
            match preference:
                case "NOTHING":
                    return {"PASS_THROUGH"}
                case "SELECT_SIMILAR_DIMENSION":
                    return run_operator(
                        "object.select_pro_select_similar_size", "INVOKE_DEFAULT", size_method="DIMENSIONS",
                        invoked_via_double_click=True,
                    )
                case "SELECT_SIMILAR_VOLUME":
                    return run_operator(
                        "object.select_pro_select_similar_size", "INVOKE_DEFAULT", size_method="VOLUME",
                        invoked_via_double_click=True,
                    )
                case "SELECT_SIMILAR_NAME":
                    return run_operator(
                        "object.select_pro_select_similar_name", "INVOKE_DEFAULT", invoked_via_double_click=True,
                    )
                case "SELECT_SIMILAR_TYPE":
                    result = run_operator("object.select_by_type", type=ctx_active_object(context).type)
                    bpy.ops.ed.undo_push(message="Select by Type")

                    return result
                case "SELECT_SIMILAR_MATERIAL":
                    result = run_operator("object.select_linked", type="MATERIAL")
                    bpy.ops.ed.undo_push(message="Select Linked")

                    return result
                case "SELECT_SHARED_DATA":
                    result = run_operator("object.select_linked", type="OBDATA")
                    bpy.ops.ed.undo_push(message="Select Linked")

                    return result
                case _:
                    return {"PASS_THROUGH"}
        except RuntimeError:
            self.report({"WARNING"}, DOUBLE_CLICK_FAILED)

            return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_select_pro_double_click)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_select_pro_double_click)
