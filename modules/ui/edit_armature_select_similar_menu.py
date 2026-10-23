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


SIMILAR_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]["SIMILAR"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", SIMILAR_OPERATORS["CHILDREN"]),
    ("operator", SIMILAR_OPERATORS["IMMEDIATE_CHILDREN"]),
    ("operator", SIMILAR_OPERATORS["SIBLINGS"]),
    ("operator", SIMILAR_OPERATORS["LENGTH"]),
    ("operator", SIMILAR_OPERATORS["DIRECTION"]),
    ("operator", SIMILAR_OPERATORS["PREFIX"]),
    ("operator", SIMILAR_OPERATORS["SUFFIX"]),
    ("operator", SIMILAR_OPERATORS["BONE_COLLECTION"]),
    ("operator", SIMILAR_OPERATORS["COLOR"]),
    ("operator", SIMILAR_OPERATORS["SHAPE"]),
]


class SELECT_PRO_MT_blender_edit_armature_select_similar(SimpleMenuBase):
    bl_label = "Select Similar"
    bl_idname = "SELECT_PRO_MT_blender_edit_armature_select_similar"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_armature_select_similar)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_armature_select_similar)
