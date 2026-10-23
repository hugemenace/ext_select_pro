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


MIRROR_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["MIRROR"]
RANDOM_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["RANDOM"]
CHECKER_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["CHECKER"]
ATTRIBUTE_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["ATTRIBUTE"]
SHARP_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["SHARP_EDGES"]
SIDES_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["SIDE_OF_ACTIVE"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MIRROR_OPERATORS["DEFAULT"]),
    ("operator", RANDOM_OPERATORS["DEFAULT"]),
    ("operator", CHECKER_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_mesh_vertex_select_more_less", "text": None, "icon": "FORCE_CHARGE"}),
    ("separator", None),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_mesh_vertex_select_similar", "text": None, "icon": "EYEDROPPER"}),
    (
        "menu",
        {"name": "SELECT_PRO_MT_blender_edit_mesh_vertex_select_all_by_trait", "text": None, "icon": "EYEDROPPER"},
    ),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_mesh_vertex_select_linked", "text": None, "icon": "LINKED"}),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_mesh_vertex_select_loops", "text": None, "icon": "MESH_CAPSULE"}),
    ("separator", None),
    ("operator", SHARP_OPERATORS["DEFAULT"]),
    ("operator", (SIDES_OPERATORS["DEFAULT"], ctx_is_edit_mesh_vertex_mode)),
    ("separator", None),
    ("operator", ATTRIBUTE_OPERATORS["DEFAULT"]),
]


class SELECT_PRO_MT_blender_edit_mesh(SimpleMenuBase):
    bl_label = "Edit Mesh Select Menu"
    bl_idname = "SELECT_PRO_MT_blender_edit_mesh"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_mesh)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_mesh)
