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


MIRROR_OPERATORS = operator_table.OPERATORS["OBJECT"]["MORE"]
LESS_OPERATORS = operator_table.OPERATORS["OBJECT"]["LESS"]
HIERARCHY_OPERATORS = operator_table.OPERATORS["OBJECT"]["HIERARCHY"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MIRROR_OPERATORS["DEFAULT"]),
    ("operator", LESS_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("operator", HIERARCHY_OPERATORS["PARENT"]),
    ("operator", HIERARCHY_OPERATORS["CHILD"]),
    ("separator", None),
    ("operator", HIERARCHY_OPERATORS["EXTEND_PARENT"]),
    ("operator", HIERARCHY_OPERATORS["EXTEND_CHILD"]),
]


class SELECT_PRO_MT_blender_obj_select_more_less(SimpleMenuBase):
    bl_label = "More/Less"
    bl_idname = "SELECT_PRO_MT_blender_obj_select_more_less"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_obj_select_more_less)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_obj_select_more_less)
