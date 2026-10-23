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


TRAIT_OPERATORS = operator_table.OPERATORS["EDIT_UV"]["TRAIT"]

# The patch for Blender 5.1 adds the tile entry, and the patch for 5.2 adds the winding and flipped entries.
MENU_ITEMS: list[MenuItem] = [
    ("operator", TRAIT_OPERATORS.get("TILE")),
    ("operator", TRAIT_OPERATORS["PINNED"]),
    ("operator", TRAIT_OPERATORS["OVERLAP"]),
    ("operator", TRAIT_OPERATORS.get("WINDING")),
    ("operator", TRAIT_OPERATORS.get("FLIPPED")),
]


class SELECT_PRO_MT_blender_edit_uv_select_all_by_trait(SimpleMenuBase):
    bl_label = "Select All by Trait"
    bl_idname = "SELECT_PRO_MT_blender_edit_uv_select_all_by_trait"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_uv_select_all_by_trait)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_uv_select_all_by_trait)
