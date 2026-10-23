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
from ...common.polling import ctx_is_edit_mesh_face_mode
from ..predict.simple_menu_base import MenuItem, SimpleMenuBase


TRAIT_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["TRAIT"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", (TRAIT_OPERATORS["NON_MANIFOLD"], lambda context: not ctx_is_edit_mesh_face_mode(context))),
    ("operator", TRAIT_OPERATORS["LOOSE"]),
    ("operator", TRAIT_OPERATORS["INTERIOR_FACES"]),
    ("operator", TRAIT_OPERATORS["FACES_BY_SIDES"]),
    ("operator", TRAIT_OPERATORS["POLES_BY_COUNT"]),
    ("separator", None),
    ("operator", TRAIT_OPERATORS["UNGROUPED_VERTICES"]),
]


class SELECT_PRO_MT_blender_edit_mesh_vertex_select_all_by_trait(SimpleMenuBase):
    bl_label = "Select All by Trait"
    bl_idname = "SELECT_PRO_MT_blender_edit_mesh_vertex_select_all_by_trait"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_all_by_trait)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_all_by_trait)
