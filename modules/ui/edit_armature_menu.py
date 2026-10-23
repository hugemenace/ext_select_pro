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


MIRROR_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]["MIRROR"]
MORE_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]["MORE"]
LESS_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]["LESS"]
LINKED_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]["LINKED"]
PATTERN_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]["PATTERN"]
HIERARCHY_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]["HIERARCHY"]
PARENT_CHILD_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]["SP_SELECT_PARENT_CHILD"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MIRROR_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("operator", MORE_OPERATORS["DEFAULT"]),
    ("operator", LESS_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("operator", LINKED_OPERATORS["DEFAULT"]),
    ("menu", {"name": "SELECT_PRO_MT_blender_edit_armature_select_similar", "text": None, "icon": "EYEDROPPER"}),
    ("operator", PATTERN_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("operator", HIERARCHY_OPERATORS["PARENT"]),
    ("operator", HIERARCHY_OPERATORS["CHILD"]),
    ("operator", HIERARCHY_OPERATORS["EXTEND_PARENT"]),
    ("operator", HIERARCHY_OPERATORS["EXTEND_CHILD"]),
    ("separator", None),
    ("operator", PARENT_CHILD_OPERATORS["DEFAULT"]),
]


class SELECT_PRO_MT_blender_edit_armature(SimpleMenuBase):
    bl_label = "Edit Armature Select Menu"
    bl_idname = "SELECT_PRO_MT_blender_edit_armature"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_armature)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_armature)
