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

from ..config import double_click
from ...common.preferences import Choice
from ..core.double_click_base import SelectProDoubleClickBase
from ...common.polling import poll_with_message, IN_EDIT_MESH_MODE


class MESH_OT_select_pro_double_click(SelectProDoubleClickBase):
    bl_idname = "mesh.select_pro_double_click"
    bl_description = "Run the tool the preferences choose for a double click in edit mesh mode"

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_EDIT_MESH_MODE)

    @classmethod
    def choice(cls, context: Context) -> Choice | None:
        assert context.tool_settings is not None
        vertex_mode, edge_mode, face_mode = list(context.tool_settings.mesh_select_mode)

        if vertex_mode:
            return double_click.EDIT_MESH_VERTEX_OPERATOR
        elif edge_mode:
            return double_click.EDIT_MESH_EDGE_OPERATOR
        elif face_mode:
            return double_click.EDIT_MESH_FACE_OPERATOR

        return None


def register() -> None:
    bpy.utils.register_class(MESH_OT_select_pro_double_click)


def unregister() -> None:
    bpy.utils.unregister_class(MESH_OT_select_pro_double_click)
