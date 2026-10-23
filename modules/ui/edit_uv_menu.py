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


MORE_OPERATORS = operator_table.OPERATORS["EDIT_UV"]["MORE"]
LESS_OPERATORS = operator_table.OPERATORS["EDIT_UV"]["LESS"]
SPLIT_OPERATORS = operator_table.OPERATORS["EDIT_UV"]["SPLIT"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MORE_OPERATORS["DEFAULT"]),
    ("operator", LESS_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_uv_select_similar", "text": None, "icon": "EYEDROPPER"}),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_uv_select_linked", "text": None, "icon": "LINKED"}),
    ("separator", None),
    ("operator", SPLIT_OPERATORS["DEFAULT"]),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_uv_select_all_by_trait", "text": None, "icon": "EYEDROPPER"}),
]


class SELECT_PRO_MT_blender_edit_uv(SimpleMenuBase):
    bl_label = "Edit UV Select Menu"
    bl_idname = "SELECT_PRO_MT_blender_edit_uv"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_uv)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_uv)
