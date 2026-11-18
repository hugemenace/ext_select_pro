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
from ...common.polling import poll_with_message, IN_POSE_MODE


class POSE_OT_select_pro_double_click(bpy.types.Operator):
    bl_idname = "pose.select_pro_double_click"
    bl_label = "Pose Mode Double Click Dispatch (Internal)"
    bl_options = {"INTERNAL", "MACRO"}
    bl_description = "Internal dispatch operator for pose mode double click"

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_POSE_MODE)

    @reports_errors(HOST)
    def execute(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_pose_operator
        try:
            match preference:
                case "NOTHING":
                    return {"PASS_THROUGH"}
                case "SELECT_LINKED":
                    result = run_operator("pose.select_linked")
                    bpy.ops.ed.undo_push(message="Select Linked")

                    return result
                case "SELECT_SIMILAR_COLOR":
                    result = run_operator("pose.select_grouped", type="COLOR")
                    bpy.ops.ed.undo_push(message="Select Grouped")

                    return result
                case "SELECT_SIMILAR_COLLECTION":
                    result = run_operator("pose.select_grouped", type="COLLECTION")
                    bpy.ops.ed.undo_push(message="Select Grouped")

                    return result
                case "SELECT_PARENT_CHILD":
                    return run_operator(
                        "armature.select_pro_select_parent_child", "INVOKE_DEFAULT", invoked_via_double_click=True,
                    )
                case _:
                    return {"PASS_THROUGH"}
        except RuntimeError:
            self.report({"WARNING"}, DOUBLE_CLICK_FAILED)

            return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(POSE_OT_select_pro_double_click)


def unregister() -> None:
    bpy.utils.unregister_class(POSE_OT_select_pro_double_click)
