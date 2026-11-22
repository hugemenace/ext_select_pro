#
#     ▗ ▐▖  ▂▏  ▃▅ ▄▇▛▀▔
#    ▕█▁█▏▟▘▓▌▗▓▀▁ █▙▅▏
#    ▟█▜▓▕█▕█▘▓▘▝▒▏█▒▃▄▖ ▂           ▁  ▂▂▃▅▆▇▛
#    ▟▌▟▌▕█▓▀ ▜▅▆▛ ▀▀▔▔ ▟▓▏  ▅▅   ▄▇█▓▀▐██▛▀▀▔
#    ▔▏▓▘▕▃   ▁▂▂▄▄ ▃  ▗█▛  ▟█▓ ▕██▀▔  ▓█▂▃▖
#   ▗▆▖  ▓█▏▗▇█▒▛▀▔▐█▙ ▟▓▏ ▟█▜█▂▟█▏    ██▀▀▔
#   ███▏▟██▏▟█▒▂▂  ▓██▌█▛▗▆███▒▛▜█▄▂▂▃▃█▙▄▄▄▄▏
#  ▗██▒▓███▏██▓▛▘ ▕█████▌▐█▀▔▐█▙ ▀▜▓▛▀▔▀▀▀▀▔▔
#  ▟█▘██▛▓█▏█▙▂▂▃▃▕██░██▏▝▘  ▕██
#  █▌ ▝▘ ██▏▜▛▛▀▀▔ ▔▔ ▐█▏
#  ▝▏    ▜█▖
#        ▝█▏
#
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import bpy

from bpy.types import Context

from ..config import operator_table
from ...common.predict_menus import MenuItem, SimpleMenuBase


MIRROR_OPERATORS = operator_table.OPERATORS["EDIT_LATTICE"]["MIRROR"]
RANDOM_OPERATORS = operator_table.OPERATORS["EDIT_LATTICE"]["RANDOM"]
MORE_OPERATORS = operator_table.OPERATORS["EDIT_LATTICE"]["MORE"]
LESS_OPERATORS = operator_table.OPERATORS["EDIT_LATTICE"]["LESS"]
UNGROUPED_OPERATORS = operator_table.OPERATORS["EDIT_LATTICE"]["UNGROUPED"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", MIRROR_OPERATORS["DEFAULT"]),
    ("operator", RANDOM_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("operator", MORE_OPERATORS["DEFAULT"]),
    ("operator", LESS_OPERATORS["DEFAULT"]),
    ("separator", None),
    ("menu", {"name": "SELECT_PRO_MT_edit_lattice_along_axis", "text": None, "icon": "ORIENTATION_LOCAL"}),
    ("separator", None),
    ("operator", UNGROUPED_OPERATORS["DEFAULT"]),
]


class SELECT_PRO_MT_blender_edit_lattice(SimpleMenuBase):
    bl_label = "Edit Lattice Select Menu"
    bl_idname = "SELECT_PRO_MT_blender_edit_lattice"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_lattice)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_lattice)
