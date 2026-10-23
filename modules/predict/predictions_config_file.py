# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from __future__ import annotations

import os
import bpy
import json
import copy

from typing import TYPE_CHECKING, Any

from ...common import host

if TYPE_CHECKING:
    from .operator_tables import OperatorTable


# Earlier versions named the operators differently. A custom file made by Generate Custom Config holds the idname
# of every operator in the table, so the earlier idnames are mapped to the current ones when the file is merged.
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


def _renamed_token(token: str) -> str:
    return RENAMED_TOKENS.get(token, token)


def _renamed_match_tokens(match_tokens: list[Any]) -> list[Any]:
    return [
        _renamed_token(entry) if isinstance(entry, str) else [_renamed_token(token) for token in entry]
        for entry in match_tokens
    ]


def get_config_path(filename: str) -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), filename)


def get_config_files(preferences_filename: str) -> list[str]:
    preferences_path = get_config_path(preferences_filename)
    if not os.path.exists(preferences_path):
        return []

    try:
        with open(preferences_path, "r") as file:
            preferences = json.load(file) or {}
            raw = preferences.get("filepaths", [])
    except json.JSONDecodeError:
        host.log(f"Preferences file is malformed and cannot be decoded: {preferences_path}")

        return []

    filepaths: list[str] = []
    for entry in raw:
        if isinstance(entry, str):
            filepaths.append(entry)
        elif isinstance(entry, dict) and entry.get("enabled", True):
            filepath = entry.get("filepath", "")
            if filepath:
                filepaths.append(filepath)

    return filepaths


def create(base_operators: OperatorTable, filepath: str, version: int = 1) -> None:
    config_dict: dict[str, Any] = {}
    config_dict["__VERSION__"] = version
    for mode, operator_sets in base_operators.items():
        config_dict[mode] = {}
        for operator_set, operators in operator_sets.items():
            config_dict[mode][operator_set] = {}
            for operator_id, operator_data in operators.items():
                if operator_data is None:
                    continue

                parameters = operator_data.get("params", {})
                serializable_params: dict[str, Any] = {}
                for key, value in parameters.items():
                    if isinstance(value, dict):
                        serializable_nested: dict[str, Any] = {}
                        for nested_key, nested_value in value.items():
                            safe_nested_value = nested_value
                            if isinstance(nested_value, set) or isinstance(nested_value, tuple):
                                safe_nested_value = list(nested_value)
                            serializable_nested[nested_key] = (safe_nested_value, type(nested_value).__name__)
                        serializable_params[key] = serializable_nested
                    else:
                        safe_value = value
                        if isinstance(value, set) or isinstance(value, tuple):
                            safe_value = list(value)
                        serializable_params[key] = (safe_value, type(value).__name__)
                config_dict[mode][operator_set][operator_id] = {**operator_data, "params": serializable_params}

    with open(filepath, "w") as file:
        json.dump(config_dict, file, indent=2)


def merge_config(operators: OperatorTable, user_config: dict[str, Any]) -> None:
    for mode, operator_sets in user_config.items():
        if mode in ("__VERSION__", "__NAME__"):
            continue
        if mode not in operators:
            operators[mode] = {}
        for operator_set, entries in operator_sets.items():
            if operator_set not in operators[mode]:
                operators[mode][operator_set] = {}
            for operator_id, operator_data in entries.items():
                if operator_data is None:
                    continue
                if operator_data.get("operator") in RENAMED_OPERATORS:
                    operator_data["operator"] = RENAMED_OPERATORS[operator_data["operator"]]
                if "match_tokens" in operator_data:
                    operator_data["match_tokens"] = _renamed_match_tokens(operator_data["match_tokens"])
                entry = operators[mode][operator_set].get(operator_id)
                if entry is None:
                    operators[mode][operator_set][operator_id] = operator_data
                else:
                    entry.update(operator_data)


def load(base_operators: OperatorTable, preferences_filename: str, version: int) -> OperatorTable:
    operators = copy.deepcopy(base_operators)

    config_files = get_config_files(preferences_filename)

    for filepath in config_files:
        user_config: dict[str, Any] = {}
        if not os.path.exists(filepath):
            host.log(f"Predictions config file does not exist on disk: {filepath}")
            continue
        try:
            with open(filepath, "r") as file:
                user_config = json.load(file) or {}
        except json.JSONDecodeError:
            host.log(f"Predictions config file is malformed and cannot be decoded: {filepath}")
            continue

        verification_result = verify(operators, filepath=filepath, version=version)
        if verification_result is not None:
            host.log(
                f"Predictions config file failed verification and will be skipped: {filepath} - {verification_result}",
            )
            continue

        for mode, operator_sets in user_config.items():
            if mode in ("__VERSION__", "__NAME__"):
                continue
            for entries in operator_sets.values():
                for operator_data in entries.values():
                    if operator_data is None:
                        continue
                    parameters = operator_data.get("params", {})
                    deserialized_params: dict[str, Any] = {}
                    for key, value in parameters.items():
                        if isinstance(value, dict):
                            deserialized_nested: dict[str, Any] = {}
                            for nested_key, nested_value in value.items():
                                deserialized_value = nested_value[0]
                                value_type = nested_value[1]
                                if value_type == "set":
                                    deserialized_value = set(deserialized_value)
                                elif value_type == "tuple":
                                    deserialized_value = tuple(deserialized_value)
                                deserialized_nested[nested_key] = deserialized_value
                            deserialized_params[key] = deserialized_nested
                        else:
                            deserialized_value = value[0]
                            value_type = value[1]
                            if value_type == "set":
                                deserialized_value = set(deserialized_value)
                            elif value_type == "tuple":
                                deserialized_value = tuple(deserialized_value)
                            deserialized_params[key] = deserialized_value
                    operator_data["params"] = deserialized_params

        merge_config(operators, user_config)

    return operators


def verify(base_operators: OperatorTable, filepath: str, version: int | None = None) -> str | None:
    user_config: Any = {}

    host.log(f"Verifying predictions config file: {filepath}")

    try:
        with open(filepath, "r") as file:
            user_config = json.load(file) or {}
    except json.JSONDecodeError:
        return "Predictions config file is malformed and cannot be decoded"
    except FileNotFoundError:
        return "Predictions config file not found"
    except Exception as e:
        return f"Error reading predictions config file: {str(e)}"

    if not isinstance(user_config, dict):
        return "Predictions config file does not contain a root JSON object"

    if "__VERSION__" not in user_config:
        return "Predictions config file is missing the required __VERSION__ key"

    if version is not None and user_config.get("__VERSION__") != version:
        return f"Predictions config file version mismatch: expected [{version}], got [{user_config.get('__VERSION__')}]"

    for mode, operator_sets in user_config.items():
        if mode in ("__VERSION__", "__NAME__"):
            continue

        if not isinstance(mode, str):
            return f"Predictions config file contains an invalid mode type: [{mode}] (requires STRING)"

        mode_config = base_operators.get(mode, None)
        if mode_config is None:
            return f"Predictions config file contains an invalid mode: [{mode}]"

        if not isinstance(operator_sets, dict):
            return f"Predictions config file contains invalid op_sets type for mode [{mode}] (requires OBJECT)"

        for operator_set, operators in operator_sets.items():
            if not isinstance(operator_set, str):
                return (
                    "Predictions config file contains an invalid op_set type: "
                    f"[{mode}/{operator_set}] (requires STRING)"
                )

            if not isinstance(operators, dict):
                return (
                    "Predictions config file contains invalid ops type for "
                    f"[{mode}/{operator_set}] (requires OBJECT)"
                )

            for operator_id, operator_data in operators.items():
                if not isinstance(operator_id, str):
                    return (
                        "Predictions config file contains an invalid operator ID type: "
                        f"[{mode}/{operator_set}/{operator_id}] (requires STRING)"
                    )

                if operator_data is None:
                    return f"Predictions config file contains a null operator: [{mode}/{operator_set}/{operator_id}]"

                if not isinstance(operator_data, dict):
                    return (
                        "Predictions config file contains an invalid operator data type: "
                        f"[{mode}/{operator_set}/{operator_id}] (requires OBJECT)"
                    )

                is_new_entry = (
                    operator_set not in mode_config or
                    operator_id not in mode_config.get(operator_set, {})
                )

                required_fields = {
                    "operator": str,
                    "text": str,
                    "score": int,
                }

                optional_fields = {
                    "icon": str,
                    "params": dict,
                    "prediction_text": str,
                    "match_tokens": list,
                    "invoke": bool,
                    "prediction_invoke": bool,
                    "pie_menu_option": bool,
                }

                all_known_fields = {**required_fields, **optional_fields}

                if is_new_entry:
                    for field in required_fields:
                        if field not in operator_data:
                            return (
                                "Predictions config file is missing a required key for new entry: "
                                f"[{mode}/{operator_set}/{operator_id}/{field.upper()}]"
                            )

                # An unknown field is allowed, so that a file written by a later version still loads.
                for field, value in operator_data.items():
                    if field in all_known_fields:
                        expected_type = all_known_fields[field]
                        if not isinstance(value, expected_type):
                            return (
                                "Predictions config file contains an invalid key type: "
                                f"[{mode}/{operator_set}/{operator_id}/{field.upper()}] "
                                f"(requires {expected_type.__name__.upper()})"
                            )

                if "params" in operator_data:
                    parameters = operator_data["params"]
                    for parameter_key, parameter_value in parameters.items():
                        if not isinstance(parameter_key, str):
                            return (
                                "Predictions config file contains an invalid param key type: "
                                f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}] (requires STRING)"
                            )

                        if isinstance(parameter_value, dict):
                            for nested_key, nested_value in parameter_value.items():
                                if not isinstance(nested_key, str):
                                    return (
                                        "Predictions config file contains an invalid sub-param key type: "
                                        f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}/{nested_key}] "
                                        "(requires STRING)"
                                    )

                                if not isinstance(nested_value, list):
                                    return (
                                        "Predictions config file contains an invalid sub-param value type: "
                                        f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}/{nested_key}] "
                                        "(requires ARRAY)"
                                    )

                                if len(nested_value) != 2:
                                    return (
                                        "Predictions config file contains an invalid sub-param value length: "
                                        f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}/{nested_key}] "
                                        "(requires length 2)"
                                    )

                                _, nested_type = nested_value
                                if not isinstance(nested_type, str):
                                    return (
                                        "Predictions config file contains an invalid sub-param type descriptor: "
                                        f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}/{nested_key}] "
                                        "(requires STRING)"
                                    )

                                valid_types = {"str", "int", "float", "bool", "list", "set", "tuple"}
                                if nested_type not in valid_types:
                                    return (
                                        "Predictions config file contains an unknown sub-param type: "
                                        f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}/{nested_key}] "
                                        f"(type: {nested_type})"
                                    )
                            continue

                        if not isinstance(parameter_value, list):
                            return (
                                "Predictions config file contains an invalid param value type: "
                                f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}] "
                                "(requires ARRAY or OBJECT)"
                            )

                        if len(parameter_value) != 2:
                            return (
                                "Predictions config file contains an invalid param value length: "
                                f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}] (requires length 2)"
                            )

                        value, value_type = parameter_value
                        if not isinstance(value_type, str):
                            return (
                                "Predictions config file contains an invalid param type descriptor: "
                                f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}] (requires STRING)"
                            )

                        valid_types = {"str", "int", "float", "bool", "list", "set", "tuple"}
                        if value_type not in valid_types:
                            return (
                                "Predictions config file contains an unknown param type: "
                                f"[{mode}/{operator_set}/{operator_id}/PARAMS/{parameter_key}] (type: {value_type})"
                            )

                if "match_tokens" in operator_data:
                    match_tokens = operator_data["match_tokens"]
                    for index, token in enumerate(match_tokens):
                        if isinstance(token, str):
                            continue
                        elif isinstance(token, list):
                            if not all(isinstance(part, str) for part in token):
                                return (
                                    "Predictions config file contains invalid match_tokens nested array: "
                                    f"[{mode}/{operator_set}/{operator_id}/MATCH_TOKENS[{index}]] "
                                    "(requires all STRING elements)"
                                )
                        else:
                            return (
                                "Predictions config file contains invalid match_tokens element type: "
                                f"[{mode}/{operator_set}/{operator_id}/MATCH_TOKENS[{index}]] "
                                "(requires STRING or ARRAY)"
                            )

    return None
