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


MODIFIER_OBJECT_OPERATORS = operator_table.OPERATORS["OBJECT"]["SP_MODIFIER_OBJECT"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MODIFIER_OBJECT_OPERATORS["ARRAY_OFFSET_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["BOOLEAN_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["MIRROR_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["SCREW_AXIS_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["VOLUME_TO_MESH_OBJECT"]),
    ("separator", None),
    ("operator", MODIFIER_OBJECT_OPERATORS["CAST_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["CURVE_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["HOOK_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["LATTICE_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["MESH_DEFORM_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["SHRINKWRAP_TARGET"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["SIMPLE_DEFORM_ORIGIN"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["SURFACE_DEFORM_TARGET"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["WARP_FROM_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["WARP_TO_OBJECT"]),
    ("operator", MODIFIER_OBJECT_OPERATORS["WAVE_START_OBJECT"]),
    ("separator", None),
    ("operator", MODIFIER_OBJECT_OPERATORS["NORMAL_EDIT_TARGET"]),
]


class SELECT_PRO_MT_obj_modifier_object(SimpleMenuBase):
    bl_label = "Select Modifier Object"
    bl_idname = "SELECT_PRO_MT_obj_modifier_object"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_obj_modifier_object)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_obj_modifier_object)
