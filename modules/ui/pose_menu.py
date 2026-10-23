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


MIRROR_OPERATORS = operator_table.OPERATORS["POSE"]["MIRROR"]
LINKED_OPERATORS = operator_table.OPERATORS["POSE"]["LINKED"]
PATTERN_OPERATORS = operator_table.OPERATORS["POSE"]["PATTERN"]
CONSTRAINT_TARGET_OPERATORS = operator_table.OPERATORS["POSE"]["CONSTRAINT_TARGET"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MIRROR_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("menu", {"name": "SELECT_PRO_MT_blender_pose_select_more_less", "text": None, "icon": "FORCE_CHARGE"}),
    ("separator", None),
    ("menu", {"name": "SELECT_PRO_MT_blender_pose_select_grouped", "text": None, "icon": "GROUP_VERTEX"}),
    ("operator", LINKED_OPERATORS["DEFAULT"]),
    ("operator", PATTERN_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("operator", CONSTRAINT_TARGET_OPERATORS["DEFAULT"]),
]


class SELECT_PRO_MT_blender_pose(SimpleMenuBase):
    bl_label = "Pose Select Menu"
    bl_idname = "SELECT_PRO_MT_blender_pose"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_pose)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_pose)
