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
from ...common.polling import poll_with_message, get_uv_select_mode, IN_EDIT_UV_MODE


class UV_OT_select_pro_double_click(SelectProDoubleClickBase):
    bl_idname = "uv.select_pro_double_click"
    bl_description = "Run the tool the preferences choose for a double click in the UV Editor"

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_EDIT_UV_MODE)

    @classmethod
    def choice(cls, context: Context) -> Choice:
        match get_uv_select_mode(context):
            case "VERTEX":
                return double_click.EDIT_UV_VERTEX_OPERATOR
            case "EDGE":
                return double_click.EDIT_UV_EDGE_OPERATOR
            case "FACE":
                return double_click.EDIT_UV_FACE_OPERATOR
            case _:
                return double_click.EDIT_UV_ISLAND_OPERATOR


def register() -> None:
    bpy.utils.register_class(UV_OT_select_pro_double_click)


def unregister() -> None:
    bpy.utils.unregister_class(UV_OT_select_pro_double_click)
