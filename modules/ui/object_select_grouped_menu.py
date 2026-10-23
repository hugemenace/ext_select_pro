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


GROUPED_OPERATORS = operator_table.OPERATORS["OBJECT"]["GROUPED"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", GROUPED_OPERATORS["CHILDREN_RECURSIVE"]),
    ("operator", GROUPED_OPERATORS["CHILDREN"]),
    ("operator", GROUPED_OPERATORS["PARENT"]),
    ("operator", GROUPED_OPERATORS["TYPE"]),
    ("operator", GROUPED_OPERATORS["COLLECTION"]),
    ("operator", GROUPED_OPERATORS["HOOK"]),
    ("operator", GROUPED_OPERATORS["PASS"]),
    ("operator", GROUPED_OPERATORS["COLOR"]),
    ("operator", GROUPED_OPERATORS["KEYINGSET"]),
    ("operator", GROUPED_OPERATORS["LIGHT_TYPE"]),
]


class SELECT_PRO_MT_blender_obj_select_grouped(SimpleMenuBase):
    bl_label = "Select Grouped"
    bl_idname = "SELECT_PRO_MT_blender_obj_select_grouped"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_obj_select_grouped)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_obj_select_grouped)
