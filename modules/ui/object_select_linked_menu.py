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


LINKED_OPERATORS = operator_table.OPERATORS["OBJECT"]["LINKED"]
COLLECTION_OPERATORS = operator_table.OPERATORS["OBJECT"]["SP_COLLECTION"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", LINKED_OPERATORS["OBDATA"]),
    ("operator", LINKED_OPERATORS["MATERIAL"]),
    ("operator", LINKED_OPERATORS["DUPGROUP"]),
    ("operator", LINKED_OPERATORS["PARTICLE"]),
    ("operator", LINKED_OPERATORS["LIBRARY"]),
    ("operator", LINKED_OPERATORS["LIBRARY_OBDATA"]),
    ("separator", None),
    ("operator", COLLECTION_OPERATORS["DEFAULT"]),
]


class SELECT_PRO_MT_blender_obj_select_linked(SimpleMenuBase):
    bl_label = "Select Linked"
    bl_idname = "SELECT_PRO_MT_blender_obj_select_linked"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_obj_select_linked)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_obj_select_linked)
