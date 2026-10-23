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

from typing import TypedDict
from bpy.types import Panel, Context

from ... import HOST
from ..config import operator_table
from ...common.bootstrap import version_string
from ..predict.operator_tables import OperatorEntry
from ..preferences.preferences import select_pro_preferences


LABEL = f"Operators — Select Pro v{version_string(HOST.metadata)}"
OPERATOR_BUTTON_SCALE = 1.2

OBJ_OPERATORS = operator_table.OPERATORS["OBJECT"]
MESH_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]
ARMATURE_OPERATORS = operator_table.OPERATORS["EDIT_ARMATURE"]
LATTICE_OPERATORS = operator_table.OPERATORS["EDIT_LATTICE"]


class Subgroup(TypedDict):
    label: str
    operators: list[OperatorEntry | None]


class Group(TypedDict):
    label: str
    subgroups: list[Subgroup]


GROUPS: list[Group] = [
    {
        "label": "Object Mode",
        "subgroups": [
            {
                "label": "Hierarchy",
                "operators": [
                    OBJ_OPERATORS["SP_HIERARCHY"]["ANCESTORS"],
                    OBJ_OPERATORS["SP_HIERARCHY"]["CHILDREN"],
                    OBJ_OPERATORS["SP_HIERARCHY"]["DESCENDANTS"],
                    OBJ_OPERATORS["SP_HIERARCHY"]["FAMILY"],
                    OBJ_OPERATORS["SP_HIERARCHY"]["PARENT"],
                    OBJ_OPERATORS["SP_HIERARCHY"]["ROOT"],
                    OBJ_OPERATORS["SP_HIERARCHY"]["SIBLINGS"],
                ],
            },
            {
                "label": "Similar Properties",
                "operators": [
                    OBJ_OPERATORS["SP_SIMILAR_NAME"]["DEFAULT"],
                    OBJ_OPERATORS["SP_SIMILAR_SIZE"]["DIMENSIONS"],
                    OBJ_OPERATORS["SP_SIMILAR_SIZE"]["VOLUME"],
                ],
            },
            {
                "label": "Modifiers & Constraints",
                "operators": [
                    OBJ_OPERATORS["SP_MODIFIER_OBJECT"]["DEFAULT"],
                    OBJ_OPERATORS["SP_CONSTRAINT_TARGET"]["DEFAULT"],
                ],
            },
        ],
    },
    {
        "label": "Edit Mesh Mode",
        "subgroups": [
            {
                "label": "General",
                "operators": [
                    MESH_OPERATORS["SP_GROW_SHRINK"]["DEFAULT"],
                    MESH_OPERATORS["SP_SIMILAR_ELEMENT"]["DEFAULT"],
                    MESH_OPERATORS["SP_FLOOD_FILL"]["DEFAULT"],
                    MESH_OPERATORS["SP_ELEMENT_PATTERN"]["DEFAULT"],
                ],
            },
            {
                "label": "Vertices",
                "operators": [
                    MESH_OPERATORS["SP_VERTEX_PROXIMITY"]["CONNECTED"],
                    MESH_OPERATORS["SP_VERTEX_PROXIMITY"]["ALL"],
                ],
            },
            {
                "label": "Edges",
                "operators": [
                    MESH_OPERATORS["SP_EDGE_BOUNDARY"]["DEFAULT"],
                    MESH_OPERATORS["SP_EDGE_CONTIGUOUS_PATH"]["IGNORE_MARKS"],
                    MESH_OPERATORS["SP_EDGE_CONTIGUOUS_PATH"]["USE_MARKS"],
                    MESH_OPERATORS["SP_EDGE_CONNECTED_SIMILAR"]["BEVEL"],
                    MESH_OPERATORS["SP_EDGE_CONNECTED_SIMILAR"]["CREASE"],
                    MESH_OPERATORS["SP_EDGE_CONNECTED_SIMILAR"]["SEAM"],
                    MESH_OPERATORS["SP_EDGE_CONNECTED_SIMILAR"]["SHARP"],
                    MESH_OPERATORS["SP_SIMILAR_QUAD_EDGE_LOOPS"]["DEFAULT"],
                ],
            },
            {
                "label": "Faces",
                "operators": [
                    MESH_OPERATORS["SP_FACE_SURFACE"]["PREDICTIVE"],
                    MESH_OPERATORS["SP_FACE_SURFACE"]["BOUNDED"],
                    MESH_OPERATORS["SP_FACE_SIMILAR_DIRECTION"]["DEFAULT"],
                    MESH_OPERATORS["SP_FACE_SIMILAR_ISLANDS"]["DEFAULT"],
                    MESH_OPERATORS["SP_FACE_SIMILAR_ISLANDS"]["EXACT"],
                ],
            },
        ],
    },
    {
        "label": "Armature/Pose Mode",
        "subgroups": [
            {
                "label": "General",
                "operators": [
                    ARMATURE_OPERATORS["SP_SELECT_PARENT_CHILD"]["DEFAULT"],
                ],
            },
        ],
    },
    {
        "label": "Edit Lattice Mode",
        "subgroups": [
            {
                "label": "General",
                "operators": [
                    LATTICE_OPERATORS["SP_SELECT_ALONG_AXIS"]["DEFAULT"],
                ],
            },
        ],
    },
]


class VIEW3D_PT_select_pro_operator(Panel):
    bl_label = LABEL
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "HugeMenace"

    def draw(self, context: Context) -> None:
        layout = self.layout
        assert layout is not None

        for index, group in enumerate(GROUPS):
            if index > 0:
                layout.separator()

            layout.label(text=group["label"])

            for subgroup in group["subgroups"]:
                box = layout.box()
                box.label(text=subgroup["label"])
                col = box.column()
                col.scale_y = OPERATOR_BUTTON_SCALE

                for operator_entry in subgroup["operators"]:
                    if operator_entry is None:
                        continue

                    text = operator_entry.get("prediction_text", operator_entry["text"])
                    operator = col.operator(operator_entry["operator"], text=text, icon=operator_entry["icon"])

                    for key, value in operator_entry.get("params", {}).items():
                        setattr(operator, key, value)


def register() -> None:
    preferences = select_pro_preferences()
    if not preferences.enable_sidebar_integration:
        return

    bpy.utils.register_class(VIEW3D_PT_select_pro_operator)


def unregister() -> None:
    try:
        bpy.utils.unregister_class(VIEW3D_PT_select_pro_operator)
    except RuntimeError:
        pass
