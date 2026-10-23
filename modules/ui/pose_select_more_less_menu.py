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


MORE_LESS_OPERATORS = operator_table.OPERATORS["POSE"]["MORE_LESS"]
PARENT_CHILD_OPERATORS = operator_table.OPERATORS["POSE"]["SP_SELECT_PARENT_CHILD"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MORE_LESS_OPERATORS["PARENT"]),
    ("operator", MORE_LESS_OPERATORS["CHILD"]),
    ("operator", MORE_LESS_OPERATORS["EXTEND_PARENT"]),
    ("operator", MORE_LESS_OPERATORS["EXTEND_CHILD"]),
    ("separator", None),
    ("operator", PARENT_CHILD_OPERATORS["DEFAULT"]),
]


class SELECT_PRO_MT_blender_pose_select_more_less(SimpleMenuBase):
    bl_label = "More/Less"
    bl_idname = "SELECT_PRO_MT_blender_pose_select_more_less"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_pose_select_more_less)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_pose_select_more_less)
