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

from ..config import operator_table
from ...common.polling import ctx_is_edit_mesh_vertex_mode
from ..predict.simple_menu_base import MenuItem, SimpleMenuBase


MORE_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["MORE"]
LESS_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["LESS"]
ACTIVE_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["ACTIVE"]
BY_PROXIMITY_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["SP_VERTEX_PROXIMITY"]
GROW_SHRINK_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["SP_GROW_SHRINK"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MORE_OPERATORS["DEFAULT"]),
    ("operator", LESS_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("operator", ACTIVE_OPERATORS["NEXT"]),
    ("operator", ACTIVE_OPERATORS["PREVIOUS"]),
    ("separator", None),
    ("operator", GROW_SHRINK_OPERATORS["DEFAULT"]),
    ("operator", (BY_PROXIMITY_OPERATORS["DEFAULT"], ctx_is_edit_mesh_vertex_mode)),
]


class SELECT_PRO_MT_blender_edit_mesh_vertex_select_more_less(SimpleMenuBase):
    bl_label = "More/Less"
    bl_idname = "SELECT_PRO_MT_blender_edit_mesh_vertex_select_more_less"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_more_less)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_more_less)
