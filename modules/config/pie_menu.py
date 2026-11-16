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


from typing import NamedTuple

from ...common.host import Icon
from ...common.preferences import Limit, Toggle


class Direction(NamedTuple):
    slot: int
    name: str
    arrow: str


# `defaults` holds the item each slot starts with, in slot order. `select_mode`
# limits the slots' items to the ones that work in that select mode.
class PieMode(NamedTuple):
    heading: str
    prefix: str
    icon: Icon
    mode: str
    select_mode: str | None
    defaults: tuple[str, str, str, str, str, str, str, str]


ENABLED = Toggle(
    "enable_pie_menu", "Pie Menu",
    "Open a pie menu on A, with the tools chosen for its slots, instead of the Select Pro menu",
    False)

PREDICTIONS_LIMIT = Limit(
    "pie_predict_list_limit", "Predictions Listed",
    "The most predictions that a Predictions List slot shows",
    12, 1, 12, 12)

SETTINGS = (ENABLED, PREDICTIONS_LIMIT)

# Blender places a pie menu's items in this order: west, east, south, north, then the diagonals.
WEST = Direction(1, "West", "←")
EAST = Direction(2, "East", "→")
SOUTH = Direction(3, "South", "↓")
NORTH = Direction(4, "North", "↑")
NORTHWEST = Direction(5, "Northwest", "↖")
NORTHEAST = Direction(6, "Northeast", "↗")
SOUTHWEST = Direction(7, "Southwest", "↙")
SOUTHEAST = Direction(8, "Southeast", "↘")

DIRECTIONS = (WEST, EAST, SOUTH, NORTH, NORTHWEST, NORTHEAST, SOUTHWEST, SOUTHEAST)

MODES = (
    PieMode(
        "Object Mode", "object", "OBJECT_DATAMODE", "OBJECT", None,
        (
            "SP_COLLECTION__DEFAULT", "SP_SIMILAR_SIZE__DIMENSIONS", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST",
            "NONE", "NONE", "MAIN_MENU", "MANAGE_SELECTIONS",
        ),
    ),
    PieMode(
        "Edit Mesh Mode — Vertex", "edit_mesh_vertex", "VERTEXSEL", "EDIT_MESH", "VERTEX",
        (
            "SP_SIMILAR_ELEMENT__DEFAULT", "SP_VERTEX_PROXIMITY__ALL", "SP_SMART_SELECT_TOGGLE__DEFAULT",
            "PREDICT_LIST", "NONE", "NONE", "MAIN_MENU", "MANAGE_SELECTIONS",
        ),
    ),
    PieMode(
        "Edit Mesh Mode — Edge", "edit_mesh_edge", "EDGESEL", "EDIT_MESH", "EDGE",
        (
            "SP_SIMILAR_ELEMENT__DEFAULT", "SP_EDGE_BOUNDARY__DEFAULT", "SP_SMART_SELECT_TOGGLE__DEFAULT",
            "PREDICT_LIST", "NONE", "NONE", "MAIN_MENU", "MANAGE_SELECTIONS",
        ),
    ),
    PieMode(
        "Edit Mesh Mode — Face", "edit_mesh_face", "FACESEL", "EDIT_MESH", "FACE",
        (
            "SP_SIMILAR_ELEMENT__DEFAULT", "SP_GROW_SHRINK__DEFAULT", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST",
            "NONE", "NONE", "MAIN_MENU", "MANAGE_SELECTIONS",
        ),
    ),
    PieMode(
        "Edit Curve Mode", "edit_curve", "CURVE_DATA", "EDIT_CURVE", None,
        (
            "SIMILAR__RADIUS", "SIMILAR__WEIGHT", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST", "NONE", "NONE",
            "MAIN_MENU", "MANAGE_SELECTIONS",
        ),
    ),
    PieMode(
        "Edit Armature Mode", "edit_armature", "ARMATURE_DATA", "EDIT_ARMATURE", None,
        (
            "MIRROR__DEFAULT", "SP_SELECT_PARENT_CHILD__DEFAULT", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST",
            "NONE", "NONE", "MAIN_MENU", "MANAGE_SELECTIONS",
        ),
    ),
    PieMode(
        "Edit Lattice Mode", "edit_lattice", "LATTICE_DATA", "EDIT_LATTICE", None,
        (
            "MIRROR__DEFAULT", "MORE__DEFAULT", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST", "NONE", "NONE",
            "MAIN_MENU", "MANAGE_SELECTIONS",
        ),
    ),
    PieMode(
        "Edit UV Mode — Vertex", "edit_uv_vertex", "UV_VERTEXSEL", "EDIT_UV", "VERTEX",
        (
            "LINKED__DEFAULT", "MORE__DEFAULT", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST", "NONE", "NONE",
            "MAIN_MENU", "NONE",
        ),
    ),
    PieMode(
        "Edit UV Mode — Edge", "edit_uv_edge", "UV_EDGESEL", "EDIT_UV", "EDGE",
        (
            "LINKED__DEFAULT", "MORE__DEFAULT", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST", "NONE", "NONE",
            "MAIN_MENU", "NONE",
        ),
    ),
    PieMode(
        "Edit UV Mode — Face", "edit_uv_face", "UV_FACESEL", "EDIT_UV", "FACE",
        (
            "LINKED__DEFAULT", "SIMILAR__AREA", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST", "NONE", "NONE",
            "MAIN_MENU", "NONE",
        ),
    ),
    PieMode(
        "Edit UV Mode — Island", "edit_uv_island", "UV_ISLANDSEL", "EDIT_UV", "ISLAND",
        (
            "SIMILAR__ISLAND_FACES", "SIMILAR__AREA", "SP_SMART_SELECT_TOGGLE__DEFAULT", "PREDICT_LIST", "NONE", "NONE",
            "MAIN_MENU", "NONE",
        ),
    ),
    PieMode(
        "Pose Mode", "pose", "POSE_HLT", "POSE", None,
        (
            "CONSTRAINT_TARGET__DEFAULT", "SP_SELECT_PARENT_CHILD__DEFAULT", "SP_SMART_SELECT_TOGGLE__DEFAULT",
            "PREDICT_LIST", "NONE", "NONE", "MAIN_MENU", "MANAGE_SELECTIONS",
        ),
    ),
)
