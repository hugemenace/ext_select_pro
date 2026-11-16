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


import os
import bpy

from typing import Any

from ...common import predict_files
from ...common.predict_files import Renames
from ...common.predict_tables import OperatorTable


RENAMED_OPERATORS = {
    "armature.sp_select_parent_child": "armature.select_pro_select_parent_child",
    "lattice.sp_select_along_axis": "lattice.select_pro_select_along_axis",
    "mesh.sp_edge_select_boundary": "mesh.select_pro_select_edge_boundary",
    "mesh.sp_edge_select_connected_similar": "mesh.select_pro_select_connected_similar_edges",
    "mesh.sp_edge_select_contiguous_path": "mesh.select_pro_select_contiguous_edge_path",
    "mesh.sp_edge_select_similar_quad_loops": "mesh.select_pro_select_similar_quad_loops",
    "mesh.sp_face_select_similar_direction": "mesh.select_pro_select_similar_face_direction",
    "mesh.sp_face_select_similar_islands": "mesh.select_pro_select_similar_face_islands",
    "mesh.sp_face_select_surface": "mesh.select_pro_select_face_surface",
    "mesh.sp_flood_fill_select": "mesh.select_pro_select_flood_fill",
    "mesh.sp_select_element_pattern": "mesh.select_pro_select_element_pattern",
    "mesh.sp_select_grow_shrink": "mesh.select_pro_select_grow_shrink",
    "mesh.sp_select_similar_element": "mesh.select_pro_select_similar_element",
    "mesh.sp_vertex_select_by_proximity": "mesh.select_pro_select_vertices_by_proximity",
    "object.sp_select_collection": "object.select_pro_select_collection",
    "object.sp_select_constraint_target": "object.select_pro_select_constraint_target",
    "object.sp_select_hierarchy": "object.select_pro_select_hierarchy",
    "object.sp_select_modifier_object": "object.select_pro_select_modifier_object",
    "object.sp_select_similar_name": "object.select_pro_select_similar_name",
    "object.sp_select_similar_size": "object.select_pro_select_similar_size",
    "uv.sp_select_similar_island_shape": "uv.select_pro_select_similar_island_shape",
    "view3d.sp_smart_select_toggle": "view3d.select_pro_toggle_selection",
}

# Earlier versions named some tokens differently, so the earlier names in a custom
# file's `match_tokens` are mapped to the current ones when the file is merged.
RENAMED_TOKENS = {
    "BONES::HAS_MULTI_BONES": "BONES::HAS_MULTIPLE_BONES",
    "CURVES::HAS_MULTI_POINTS": "CURVES::HAS_MULTIPLE_POINTS",
    "LATTICE::HAS_MULTI_POINTS": "LATTICE::HAS_MULTIPLE_POINTS",
    "MESH::HAS_MULTI_EDGES": "MESH::HAS_MULTIPLE_EDGES",
    "MESH::HAS_MULTI_FACES": "MESH::HAS_MULTIPLE_FACES",
    "MESH::HAS_MULTI_VERTICES": "MESH::HAS_MULTIPLE_VERTICES",
    "OBJECTS::HAS_MULTI_OBJECTS": "OBJECTS::HAS_MULTIPLE_OBJECTS",
    "OBJECTS::TARGET_HAS_CON_ACTION_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_ACTION_TARGET",
    "OBJECTS::TARGET_HAS_CON_CHILD_OF_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_CHILD_OF_TARGET",
    "OBJECTS::TARGET_HAS_CON_CLAMP_TO_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_CLAMP_TO_TARGET",
    "OBJECTS::TARGET_HAS_CON_COPY_LOCATION_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_COPY_LOCATION_TARGET",
    "OBJECTS::TARGET_HAS_CON_COPY_ROTATION_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_COPY_ROTATION_TARGET",
    "OBJECTS::TARGET_HAS_CON_COPY_SCALE_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_COPY_SCALE_TARGET",
    "OBJECTS::TARGET_HAS_CON_COPY_TRANSFORMS_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_COPY_TRANSFORMS_TARGET",
    "OBJECTS::TARGET_HAS_CON_DAMPED_TRACK_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_DAMPED_TRACK_TARGET",
    "OBJECTS::TARGET_HAS_CON_FLOOR_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_FLOOR_TARGET",
    "OBJECTS::TARGET_HAS_CON_FOLLOW_PATH_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_FOLLOW_PATH_TARGET",
    "OBJECTS::TARGET_HAS_CON_FOLLOW_TRACK_CAMERA": "OBJECTS::TARGET_HAS_CONSTRAINT_FOLLOW_TRACK_CAMERA",
    "OBJECTS::TARGET_HAS_CON_FOLLOW_TRACK_DEPTH_OBJECT": "OBJECTS::TARGET_HAS_CONSTRAINT_FOLLOW_TRACK_DEPTH_OBJECT",
    "OBJECTS::TARGET_HAS_CON_GEOMETRY_ATTRIBUTE_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_GEOMETRY_ATTRIBUTE_TARGET",
    "OBJECTS::TARGET_HAS_CON_LIMIT_DISTANCE_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_LIMIT_DISTANCE_TARGET",
    "OBJECTS::TARGET_HAS_CON_LOCKED_TRACK_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_LOCKED_TRACK_TARGET",
    "OBJECTS::TARGET_HAS_CON_OBJECT_SOLVER_CAMERA": "OBJECTS::TARGET_HAS_CONSTRAINT_OBJECT_SOLVER_CAMERA",
    "OBJECTS::TARGET_HAS_CON_PIVOT_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_PIVOT_TARGET",
    "OBJECTS::TARGET_HAS_CON_SHRINKWRAP_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_SHRINKWRAP_TARGET",
    "OBJECTS::TARGET_HAS_CON_STRETCH_TO_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_STRETCH_TO_TARGET",
    "OBJECTS::TARGET_HAS_CON_TRACK_TO_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_TRACK_TO_TARGET",
    "OBJECTS::TARGET_HAS_CON_TRANSFORM_TARGET": "OBJECTS::TARGET_HAS_CONSTRAINT_TRANSFORM_TARGET",
    "UV::HAS_MULTI_ISLANDS": "UV::HAS_MULTIPLE_ISLANDS",
    "VERTICES::TARGET_IN_VGROUP": "VERTICES::TARGET_IN_VERTEX_GROUP",
}

RENAMES = Renames(RENAMED_OPERATORS, RENAMED_TOKENS)


def get_config_path(filename: str) -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), filename)


def merge_config(operators: OperatorTable, user_config: dict[str, Any]) -> None:
    predict_files.merge(operators, user_config, RENAMES)


def load(base_operators: OperatorTable, preferences_filename: str, version: int) -> OperatorTable:
    return predict_files.load(base_operators, get_config_path(preferences_filename), version, RENAMES)
