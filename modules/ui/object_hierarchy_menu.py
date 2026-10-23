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


HIERARCHY_OPERATORS = operator_table.OPERATORS["OBJECT"]["SP_HIERARCHY"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", HIERARCHY_OPERATORS["PARENT"]),
    ("operator", HIERARCHY_OPERATORS["CHILDREN"]),
    ("operator", HIERARCHY_OPERATORS["SIBLINGS"]),
    ("operator", HIERARCHY_OPERATORS["ANCESTORS"]),
    ("operator", HIERARCHY_OPERATORS["DESCENDANTS"]),
    ("operator", HIERARCHY_OPERATORS["ROOT"]),
    ("operator", HIERARCHY_OPERATORS["FAMILY"]),
]


class SELECT_PRO_MT_obj_hierarchy(SimpleMenuBase):
    bl_label = "Hierarchy"
    bl_idname = "SELECT_PRO_MT_obj_hierarchy"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_obj_hierarchy)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_obj_hierarchy)
