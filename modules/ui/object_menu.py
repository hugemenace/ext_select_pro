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


CAMERA_OPERATORS = operator_table.OPERATORS["OBJECT"]["CAMERA"]
MIRROR_OPERATORS = operator_table.OPERATORS["OBJECT"]["MIRROR"]
RANDOM_OPERATORS = operator_table.OPERATORS["OBJECT"]["RANDOM"]
PATTERN_OPERATORS = operator_table.OPERATORS["OBJECT"]["PATTERN"]

MENU_ITEMS: list[MenuItem] = [
    ("menu", {"name": "SELECT_PRO_MT_obj_hierarchy", "text": None, "icon": "OUTLINER_OB_GROUP_INSTANCE"}),
    ("separator", None),
    ("operator", CAMERA_OPERATORS["DEFAULT"]),
    ("operator", MIRROR_OPERATORS["DEFAULT"]),
    ("operator", RANDOM_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("menu", {"name": "SELECT_PRO_MT_blender_obj_select_more_less", "text": None, "icon": "FORCE_CHARGE"}),
    ("separator", None),
    ("menu", {"name": "SELECT_PRO_MT_blender_obj_select_all_by_type", "text": None, "icon": "EYEDROPPER"}),
    ("menu", {"name": "SELECT_PRO_MT_blender_obj_select_grouped", "text": None, "icon": "GROUP_VERTEX"}),
    ("menu", {"name": "SELECT_PRO_MT_blender_obj_select_linked", "text": None, "icon": "LINKED"}),
    ("menu", {"name": "SELECT_PRO_MT_obj_select_similar", "text": None, "icon": "SELECT_SUBTRACT"}),
    ("menu", {"name": "SELECT_PRO_MT_obj_constraint_target", "text": None, "icon": "CONSTRAINT"}),
    ("menu", {"name": "SELECT_PRO_MT_obj_modifier_object", "text": None, "icon": "MODIFIER"}),
    ("separator", None),
    ("operator", PATTERN_OPERATORS["DEFAULT"]),
]


class SELECT_PRO_MT_blender_obj(SimpleMenuBase):
    bl_label = "Object Select Menu"
    bl_idname = "SELECT_PRO_MT_blender_obj"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_obj)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_obj)
