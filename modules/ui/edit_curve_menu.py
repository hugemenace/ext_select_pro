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


MORE_OPERATORS = operator_table.OPERATORS["EDIT_CURVE"]["MORE"]
LESS_OPERATORS = operator_table.OPERATORS["EDIT_CURVE"]["LESS"]
LINKED_OPERATORS = operator_table.OPERATORS["EDIT_CURVE"]["LINKED"]
DE_SELECT_OPERATORS = operator_table.OPERATORS["EDIT_CURVE"]["DE_SELECT"]
NEXT_OPERATORS = operator_table.OPERATORS["EDIT_CURVE"]["NEXT"]
PREVIOUS_OPERATORS = operator_table.OPERATORS["EDIT_CURVE"]["PREVIOUS"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MORE_OPERATORS["DEFAULT"]),
    ("operator", LESS_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("operator", LINKED_OPERATORS["DEFAULT"]),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_curve_select_similar", "text": None, "icon": "EYEDROPPER"}),
    ("separator", None),
    ("operator", DE_SELECT_OPERATORS["FIRST"]),
    ("operator", DE_SELECT_OPERATORS["LAST"]),
    ("operator", NEXT_OPERATORS["DEFAULT"]),
    ("operator", PREVIOUS_OPERATORS["DEFAULT"]),
]


class SELECT_PRO_MT_blender_edit_curve(SimpleMenuBase):
    bl_label = "Edit Curve Select Menu"
    bl_idname = "SELECT_PRO_MT_blender_edit_curve"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_curve)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_curve)
