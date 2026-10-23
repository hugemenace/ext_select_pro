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
from ...common.polling import ctx_is_edit_mesh_edge_mode, ctx_is_edit_mesh_face_mode


LINKED_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["LINKED"]
EDIT_MESH_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", LINKED_OPERATORS["DEFAULT"]),
    ("operator", LINKED_OPERATORS["SHORTEST_PATH"]),
    ("operator", LINKED_OPERATORS["FLAT_FACES"]),
    ("separator", None),
    ("operator", EDIT_MESH_OPERATORS["SP_FLOOD_FILL"]["DEFAULT"]),
    ("operator", (EDIT_MESH_OPERATORS["SP_EDGE_CONTIGUOUS_PATH"]["DEFAULT"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_EDGE_BOUNDARY"]["DEFAULT"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_EDGE_CONNECTED_SIMILAR"]["CREASE"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_EDGE_CONNECTED_SIMILAR"]["BEVEL"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_EDGE_CONNECTED_SIMILAR"]["SEAM"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_EDGE_CONNECTED_SIMILAR"]["SHARP"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_FACE_SIMILAR_ISLANDS"]["EXACT"], ctx_is_edit_mesh_face_mode)),
]


class SELECT_PRO_MT_blender_edit_mesh_vertex_select_linked(SimpleMenuBase):
    bl_label = "Select Linked"
    bl_idname = "SELECT_PRO_MT_blender_edit_mesh_vertex_select_linked"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_linked)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_linked)
