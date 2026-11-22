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
from ...common.polling import ctx_is_edit_mesh_vertex_mode, ctx_is_edit_mesh_edge_mode, ctx_is_edit_mesh_face_mode


SIMILAR_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]["SIMILAR"]
EDIT_MESH_OPERATORS = operator_table.OPERATORS["EDIT_MESH"]

MENU_ITEMS: list[MenuItem] = [
    ("operator", (SIMILAR_OPERATORS["VERTEX_NORMAL"], ctx_is_edit_mesh_vertex_mode)),
    ("operator", (SIMILAR_OPERATORS["VERTEX_ADJACENT_FACES"], ctx_is_edit_mesh_vertex_mode)),
    ("operator", (SIMILAR_OPERATORS["VERTEX_GROUPS"], ctx_is_edit_mesh_vertex_mode)),
    ("operator", (SIMILAR_OPERATORS["VERTEX_CONNECTING_EDGES"], ctx_is_edit_mesh_vertex_mode)),
    ("operator", (SIMILAR_OPERATORS["VERTEX_CREASE"], ctx_is_edit_mesh_vertex_mode)),
    ("operator", (SIMILAR_OPERATORS["EDGE_LENGTH"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["EDGE_DIRECTION"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["FACES_AROUND_EDGE"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["EDGE_FACE_ANGLE"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["EDGE_CREASE"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["EDGE_BEVEL"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["EDGE_SEAM"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["EDGE_SHARP"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["EDGE_FREESTYLE"], ctx_is_edit_mesh_edge_mode)),
    ("operator", (SIMILAR_OPERATORS["FACE_MATERIAL"], ctx_is_edit_mesh_face_mode)),
    ("operator", (SIMILAR_OPERATORS["FACE_AREA"], ctx_is_edit_mesh_face_mode)),
    ("operator", (SIMILAR_OPERATORS["FACE_POLYGON_SIDES"], ctx_is_edit_mesh_face_mode)),
    ("operator", (SIMILAR_OPERATORS["FACE_PERIMETER"], ctx_is_edit_mesh_face_mode)),
    ("operator", (SIMILAR_OPERATORS["FACE_NORMAL"], ctx_is_edit_mesh_face_mode)),
    ("operator", (SIMILAR_OPERATORS["FACE_COPLANAR"], ctx_is_edit_mesh_face_mode)),
    ("operator", (SIMILAR_OPERATORS["FACE_FLAT_SMOOTH"], ctx_is_edit_mesh_face_mode)),
    ("operator", (SIMILAR_OPERATORS["FACE_FREESTYLE"], ctx_is_edit_mesh_face_mode)),
    ("separator", None),
    ("operator", SIMILAR_OPERATORS["FACE_REGIONS"]),
    ("operator", EDIT_MESH_OPERATORS["SP_SIMILAR_ELEMENT"]["DEFAULT"]),
    ("operator", EDIT_MESH_OPERATORS["SP_ELEMENT_PATTERN"]["DEFAULT"]),
    ("operator", (EDIT_MESH_OPERATORS["SP_SIMILAR_QUAD_EDGE_LOOPS"]["DEFAULT"], ctx_is_edit_mesh_edge_mode)),
    ("separator", ctx_is_edit_mesh_face_mode),
    ("operator", (EDIT_MESH_OPERATORS["SP_FACE_SURFACE"]["PREDICTIVE"], ctx_is_edit_mesh_face_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_FACE_SURFACE"]["BOUNDED"], ctx_is_edit_mesh_face_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_FACE_SIMILAR_ISLANDS"]["DEFAULT"], ctx_is_edit_mesh_face_mode)),
    ("operator", (EDIT_MESH_OPERATORS["SP_FACE_SIMILAR_DIRECTION"]["DEFAULT"], ctx_is_edit_mesh_face_mode)),
]


class SELECT_PRO_MT_blender_edit_mesh_vertex_select_similar(SimpleMenuBase):
    bl_label = "Select Similar"
    bl_idname = "SELECT_PRO_MT_blender_edit_mesh_vertex_select_similar"

    def draw(self, context: Context) -> None:
        self._draw_items(MENU_ITEMS, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_similar)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_blender_edit_mesh_vertex_select_similar)
