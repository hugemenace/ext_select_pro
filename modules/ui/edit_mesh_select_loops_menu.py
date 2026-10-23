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
from ..predict.simple_menu_base import MenuItem, SimpleMenuBase


LOOPS_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["LOOPS"]
LINKED_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["LINKED"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", LOOPS_OPERATORS["EDGE_LOOPS"]),
    ("operator", LOOPS_OPERATORS["EDGE_RINGS"]),
    ("operator", LINKED_OPERATORS["EDGE_STRIP"]),
    ("separator", None),
    ("operator", LOOPS_OPERATORS["INNER_REGION"]),
    ("operator", LOOPS_OPERATORS["BOUNDARY"]),
]


class SELECT_PRO_MT_blender_edit_mesh_vertex_select_loops(SimpleMenuBase):
    bl_label = "Select Loops"
    bl_idname = "SELECT_PRO_MT_blender_edit_mesh_vertex_select_loops"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_loops)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_loops)
