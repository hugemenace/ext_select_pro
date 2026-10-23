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
from ...common.polling import (
    ctx_is_edit_uv_vertex_mode, ctx_is_edit_uv_edge_mode, ctx_is_edit_uv_face_mode, ctx_is_edit_uv_island_mode,
)


SIMILAR_OPERATORS = operator_table.OPERATORS["EDIT_UV"]["SIMILAR"]
EDIT_UV_OPERATORS = operator_table.OPERATORS["EDIT_UV"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", (SIMILAR_OPERATORS["LENGTH"], ctx_is_edit_uv_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["LENGTH_3D"], ctx_is_edit_uv_edge_mode)),
    (
        "operator",
        (
            SIMILAR_OPERATORS["PIN"],
            lambda context: ctx_is_edit_uv_vertex_mode(context) or ctx_is_edit_uv_edge_mode(context),
        ),
    ),
    (
        "operator",
        (
            SIMILAR_OPERATORS["AREA"],
            lambda context: ctx_is_edit_uv_face_mode(context) or ctx_is_edit_uv_island_mode(context),
        ),
    ),
    (
        "operator",
        (
            SIMILAR_OPERATORS["AREA_3D"],
            lambda context: ctx_is_edit_uv_face_mode(context) or ctx_is_edit_uv_island_mode(context),
        ),
    ),
    ("operator", (SIMILAR_OPERATORS["MATERIAL"], ctx_is_edit_uv_face_mode)),
    ("operator", (SIMILAR_OPERATORS["OBJECT"], ctx_is_edit_uv_face_mode)),
    ("operator", (SIMILAR_OPERATORS["SIDES"], ctx_is_edit_uv_face_mode)),
    ("operator", (SIMILAR_OPERATORS["WINDING"], ctx_is_edit_uv_face_mode)),
    ("operator", (SIMILAR_OPERATORS["ISLAND_FACES"], ctx_is_edit_uv_island_mode)),
    ("separator", None),
    ("operator", EDIT_UV_OPERATORS["SP_SIMILAR_ISLAND_SHAPE"]["DEFAULT"]),
]


class SELECT_PRO_MT_blender_edit_uv_select_similar(SimpleMenuBase):
    bl_label = "Select Similar"
    bl_idname = "SELECT_PRO_MT_blender_edit_uv_select_similar"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_uv_select_similar)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_uv_select_similar)
