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


BY_TYPE_OPERATORS = operator_table.OPERATORS["OBJECT"]["BY_TYPE"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", BY_TYPE_OPERATORS["MESH"]),
    ("operator", BY_TYPE_OPERATORS["CURVE"]),
    ("operator", BY_TYPE_OPERATORS["SURFACE"]),
    ("operator", BY_TYPE_OPERATORS["META"]),
    ("operator", BY_TYPE_OPERATORS["FONT"]),
    ("operator", BY_TYPE_OPERATORS["CURVES"]),
    ("operator", BY_TYPE_OPERATORS["POINTCLOUD"]),
    ("operator", BY_TYPE_OPERATORS["VOLUME"]),
    ("operator", BY_TYPE_OPERATORS["GREASEPENCIL"]),
    ("separator", None),
    ("operator", BY_TYPE_OPERATORS["ARMATURE"]),
    ("operator", BY_TYPE_OPERATORS["LATTICE"]),
    ("separator", None),
    ("operator", BY_TYPE_OPERATORS["EMPTY"]),
    ("separator", None),
    ("operator", BY_TYPE_OPERATORS["LIGHT"]),
    ("operator", BY_TYPE_OPERATORS["LIGHT_PROBE"]),
    ("separator", None),
    ("operator", BY_TYPE_OPERATORS["CAMERA"]),
    ("separator", None),
    ("operator", BY_TYPE_OPERATORS["SPEAKER"]),
]


class SELECT_PRO_MT_blender_obj_select_all_by_type(SimpleMenuBase):
    bl_label = "Select All by Type"
    bl_idname = "SELECT_PRO_MT_blender_obj_select_all_by_type"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_obj_select_all_by_type)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_obj_select_all_by_type)
