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


CONSTRAINT_TARGET_OPERATORS = operator_table.OPERATORS["OBJECT"]["SP_CONSTRAINT_TARGET"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", CONSTRAINT_TARGET_OPERATORS["FOLLOW_TRACK_CAMERA"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["FOLLOW_TRACK_DEPTH_OBJECT"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["OBJECT_SOLVER_CAMERA"]),
    ("separator", None),
    ("operator", CONSTRAINT_TARGET_OPERATORS["COPY_LOCATION_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["COPY_ROTATION_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["COPY_SCALE_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["COPY_TRANSFORMS_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["LIMIT_DISTANCE_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["TRANSFORM_TARGET"]),
    ("separator", None),
    ("operator", CONSTRAINT_TARGET_OPERATORS["CLAMP_TO_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["DAMPED_TRACK_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["LOCKED_TRACK_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["STRETCH_TO_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["TRACK_TO_TARGET"]),
    ("separator", None),
    ("operator", CONSTRAINT_TARGET_OPERATORS["ACTION_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["CHILD_OF_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["FLOOR_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["FOLLOW_PATH_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["GEOMETRY_ATTRIBUTE_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["PIVOT_TARGET"]),
    ("operator", CONSTRAINT_TARGET_OPERATORS["SHRINKWRAP_TARGET"]),
]


class SELECT_PRO_MT_obj_constraint_target(SimpleMenuBase):
    bl_label = "Select Constraint Target"
    bl_idname = "SELECT_PRO_MT_obj_constraint_target"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_obj_constraint_target)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_obj_constraint_target)
