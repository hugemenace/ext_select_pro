# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import numpy as np

from bpy.types import Object, Context

from .. import native
from . import predictor_base
from .predictor_base import PredictionMetadata


# Each constraint target is named by its key in the constraint target operator's `_CONSTRAINT_MAP`.
_ACTIVE_CONSTRAINT_MAP = {
    "FOLLOW_TRACK":       {"camera": "FOLLOW_TRACK_CAMERA", "depth_object": "FOLLOW_TRACK_DEPTH_OBJECT"},
    "OBJECT_SOLVER":      {"camera": "OBJECT_SOLVER_CAMERA"},
    "COPY_LOCATION":      {"target": "COPY_LOCATION_TARGET"},
    "COPY_ROTATION":      {"target": "COPY_ROTATION_TARGET"},
    "COPY_SCALE":         {"target": "COPY_SCALE_TARGET"},
    "COPY_TRANSFORMS":    {"target": "COPY_TRANSFORMS_TARGET"},
    "LIMIT_DISTANCE":     {"target": "LIMIT_DISTANCE_TARGET"},
    "TRANSFORM":          {"target": "TRANSFORM_TARGET"},
    "CLAMP_TO":           {"target": "CLAMP_TO_TARGET"},
    "DAMPED_TRACK":       {"target": "DAMPED_TRACK_TARGET"},
    "LOCKED_TRACK":       {"target": "LOCKED_TRACK_TARGET"},
    "STRETCH_TO":         {"target": "STRETCH_TO_TARGET"},
    "TRACK_TO":           {"target": "TRACK_TO_TARGET"},
    "ACTION":             {"target": "ACTION_TARGET"},
    "CHILD_OF":           {"target": "CHILD_OF_TARGET"},
    "FLOOR":              {"target": "FLOOR_TARGET"},
    "FOLLOW_PATH":        {"target": "FOLLOW_PATH_TARGET"},
    "GEOMETRY_ATTRIBUTE": {"target": "GEOMETRY_ATTRIBUTE_TARGET"},  # New in Blender 5.0.
    "PIVOT":              {"target": "PIVOT_TARGET"},
    "SHRINKWRAP":         {"target": "SHRINKWRAP_TARGET"},
}

# Each modifier object is named by its key in the modifier object operator's `_MODIFIER_MAP`.
_ACTIVE_MODIFIER_MAP = {
    "ARRAY":          {"offset_object": "ARRAY_OFFSET_OBJECT"},
    "BOOLEAN":        {"object": "BOOLEAN_OBJECT"},
    "CAST":           {"object": "CAST_OBJECT"},
    "CURVE":          {"object": "CURVE_OBJECT"},
    "HOOK":           {"object": "HOOK_OBJECT"},
    "LATTICE":        {"object": "LATTICE_OBJECT"},
    "MESH_DEFORM":    {"object": "MESH_DEFORM_OBJECT"},
    "MIRROR":         {"mirror_object": "MIRROR_OBJECT"},
    "NORMAL_EDIT":    {"target": "NORMAL_EDIT_TARGET"},
    "SCREW":          {"object": "SCREW_AXIS_OBJECT"},
    "SHRINKWRAP":     {"target": "SHRINKWRAP_TARGET"},
    "SIMPLE_DEFORM":  {"origin": "SIMPLE_DEFORM_ORIGIN"},
    "SURFACE_DEFORM": {"target": "SURFACE_DEFORM_TARGET"},
    "VOLUME_TO_MESH": {"object": "VOLUME_TO_MESH_OBJECT"},
    "WARP":           {"object_from": "WARP_FROM_OBJECT", "object_to": "WARP_TO_OBJECT"},
    "WAVE":           {"start_position_object": "WAVE_START_OBJECT"},
}


def _is_visible(obj: Object) -> bool:
    return not obj.hide_get() and not obj.hide_viewport


class NativeObjPredictor(predictor_base.PredictorBase):
    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        view_layer_objects = [obj for obj in metadata["view_layer_objects"] if _is_visible(obj)]
        active_obj = metadata["active_object"]
        selected_set = set(metadata["selected_objects"])
        assert context.scene is not None
        scene_camera = context.scene.camera

        count = len(view_layer_objects)
        obj_names  = []
        obj_types  = []
        obj_flags         = np.zeros(count, dtype=np.int32)
        obj_dimensions_x        = np.zeros(count, dtype=np.float32)
        obj_dimensions_y        = np.zeros(count, dtype=np.float32)
        obj_dimensions_z        = np.zeros(count, dtype=np.float32)
        obj_has_materials = np.zeros(count, dtype=np.int32)
        obj_has_modifiers = np.zeros(count, dtype=np.int32)
        active_index = -1
        has_active_camera = False

        for index, obj in enumerate(view_layer_objects):
            obj_names.append(obj.name)
            obj_types.append(obj.type)
            if obj in selected_set:
                obj_flags[index] = native.ObjectAnalyser.FLAG_SELECTED
            if obj is active_obj:
                active_index = index
            if obj is scene_camera:
                has_active_camera = True
            dimensions = obj.dimensions
            obj_dimensions_x[index] = float(dimensions[0])
            obj_dimensions_y[index] = float(dimensions[1])
            obj_dimensions_z[index] = float(dimensions[2])
            if len(getattr(obj.data, "materials", [])) > 0:
                obj_has_materials[index] = 1
            if len(obj.modifiers) > 0:
                obj_has_modifiers[index] = 1

        active_light_type = ""
        active_has_materials = False
        active_data_users = 1
        active_dimension_x = active_dimension_y = active_dimension_z = 0.0
        active_children_count = 0
        active_children_have_children = False
        active_has_parent = False
        active_parent_has_parent = False
        active_sibling_count = 0
        active_location_x = active_location_y = active_location_z = 0.0
        active_rotation_mode = "XYZ"
        active_rotation_w = active_rotation_x = active_rotation_y = active_rotation_z = 0.0
        active_scale_x = active_scale_y = active_scale_z = 1.0

        active_in_collection = False
        active_constraint_keys = []
        active_modifier_keys = []
        if active_obj is not None:
            scene_collection = context.scene.collection
            active_in_collection = any(child != scene_collection for child in active_obj.users_collection)

            assert context.view_layer is not None
            view_layer_object_names = {obj.name for obj in context.view_layer.objects}
            for constraint in active_obj.constraints:
                property_map = _ACTIVE_CONSTRAINT_MAP.get(constraint.type)
                if property_map is None:
                    continue
                for property_name, key in property_map.items():
                    target = getattr(constraint, property_name, None)
                    if target is not None and target.name in view_layer_object_names and target.visible_get():
                        active_constraint_keys.append(key)

            for modifier in active_obj.modifiers:
                property_map = _ACTIVE_MODIFIER_MAP.get(modifier.type)
                if property_map is None:
                    continue
                for property_name, key in property_map.items():
                    target = getattr(modifier, property_name, None)
                    if target is not None and target.name in view_layer_object_names and target.visible_get():
                        active_modifier_keys.append(key)

        if active_obj is not None:
            data = active_obj.data
            if active_obj.type == "LIGHT":
                active_light_type = getattr(data, "type", "")
            active_has_materials = len(getattr(data, "materials", [])) > 0
            active_data_users = getattr(data, "users", 1)

            dimensions = active_obj.dimensions
            active_dimension_x = float(dimensions[0])
            active_dimension_y = float(dimensions[1])
            active_dimension_z = float(dimensions[2])

            children = [child for child in active_obj.children if _is_visible(child)]
            active_children_count = len(children)
            active_children_have_children = any(
                grandchild for child in children for grandchild in child.children if _is_visible(grandchild)
            )
            parent = active_obj.parent
            active_has_parent = parent is not None and _is_visible(parent)
            if parent is not None and active_has_parent:
                parent_parent = parent.parent
                active_parent_has_parent = parent_parent is not None and _is_visible(parent_parent)
                active_sibling_count = len([child for child in parent.children if _is_visible(child)])

            location = active_obj.location
            active_location_x = float(location[0])
            active_location_y = float(location[1])
            active_location_z = float(location[2])

            active_rotation_mode = active_obj.rotation_mode
            if active_rotation_mode == "QUATERNION":
                active_rotation_w, active_rotation_x, active_rotation_y, active_rotation_z = (
                    float(value) for value in active_obj.rotation_quaternion
                )
            elif active_rotation_mode == "AXIS_ANGLE":
                active_rotation_w, active_rotation_x, active_rotation_y, active_rotation_z = (
                    float(value) for value in active_obj.rotation_axis_angle
                )
            else:
                active_rotation_x, active_rotation_y, active_rotation_z = (
                    float(value) for value in active_obj.rotation_euler
                )

            scale = active_obj.scale
            active_scale_x = float(scale[0])
            active_scale_y = float(scale[1])
            active_scale_z = float(scale[2])

        analyser = native.ObjectAnalyser()
        analyser.set_objects(
            obj_names, obj_types, obj_flags, obj_dimensions_x, obj_dimensions_y, obj_dimensions_z, obj_has_materials,
            obj_has_modifiers,
        )
        analyser.set_scene(has_active_camera)
        analyser.set_active_index(active_index)
        analyser.set_active_data(
            active_light_type, active_has_materials, active_data_users, active_dimension_x, active_dimension_y,
            active_dimension_z,
        )
        analyser.set_active_hierarchy(
            active_children_count, active_children_have_children, active_has_parent, active_parent_has_parent,
            active_sibling_count,
        )
        analyser.set_active_location(active_location_x, active_location_y, active_location_z)
        analyser.set_active_rotation(
            active_rotation_mode, active_rotation_w, active_rotation_x, active_rotation_y, active_rotation_z,
        )
        analyser.set_active_scale(active_scale_x, active_scale_y, active_scale_z)
        analyser.set_active_collection(active_in_collection)
        analyser.set_active_constraints(active_constraint_keys)
        analyser.set_active_modifiers(active_modifier_keys)
        tokens = analyser.analyse()

        self._store_tokens(tokens)
