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
from typing import TYPE_CHECKING, Any
from bpy.props import BoolProperty, EnumProperty

from ...common.operators import OperatorResult
from ...common.polling import ctx_active_object, poll_with_message, SELECTED_ACTIVE_OBJECT
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator


_CONSTRAINT_MAP = {
    "FOLLOW_TRACK_CAMERA": ("FOLLOW_TRACK", "camera"),
    "FOLLOW_TRACK_DEPTH_OBJECT": ("FOLLOW_TRACK", "depth_object"),
    "OBJECT_SOLVER_CAMERA": ("OBJECT_SOLVER", "camera"),
    "COPY_LOCATION_TARGET": ("COPY_LOCATION", "target"),
    "COPY_ROTATION_TARGET": ("COPY_ROTATION", "target"),
    "COPY_SCALE_TARGET": ("COPY_SCALE", "target"),
    "COPY_TRANSFORMS_TARGET": ("COPY_TRANSFORMS", "target"),
    "LIMIT_DISTANCE_TARGET": ("LIMIT_DISTANCE", "target"),
    "TRANSFORM_TARGET": ("TRANSFORM", "target"),
    "CLAMP_TO_TARGET": ("CLAMP_TO", "target"),
    "DAMPED_TRACK_TARGET": ("DAMPED_TRACK", "target"),
    "LOCKED_TRACK_TARGET": ("LOCKED_TRACK", "target"),
    "STRETCH_TO_TARGET": ("STRETCH_TO", "target"),
    "TRACK_TO_TARGET": ("TRACK_TO", "target"),
    "ACTION_TARGET": ("ACTION", "target"),
    "CHILD_OF_TARGET": ("CHILD_OF", "target"),
    "FLOOR_TARGET": ("FLOOR", "target"),
    "FOLLOW_PATH_TARGET": ("FOLLOW_PATH", "target"),
    "GEOMETRY_ATTRIBUTE_TARGET": ("GEOMETRY_ATTRIBUTE", "target"),
    "PIVOT_TARGET": ("PIVOT", "target"),
    "SHRINKWRAP_TARGET": ("SHRINKWRAP", "target"),
}


class OBJECT_OT_select_pro_select_constraint_target(SelectProOperatorBase):
    bl_idname = "object.select_pro_select_constraint_target"
    bl_label = "Select Constraint Target"
    bl_description = "Select the target object of a constraint on the active object"

    _properties = {
        "constraint_type": {
            "type": EnumProperty,
            "pinned": True,
            "kwargs": {
                "name": "Constraint Type",
                "description": "The constraint target to select",
                "items": [
                    ("FOLLOW_TRACK_CAMERA", "Follow Track Camera", "Select the camera of the Follow Track constraint"),
                    (
                        "FOLLOW_TRACK_DEPTH_OBJECT", "Follow Track Depth Object",
                        "Select the depth object of the Follow Track constraint",
                    ),
                    (
                        "OBJECT_SOLVER_CAMERA", "Object Solver Camera",
                        "Select the camera of the Object Solver constraint",
                    ),
                    (
                        "COPY_LOCATION_TARGET", "Copy Location Target",
                        "Select the target of the Copy Location constraint",
                    ),
                    (
                        "COPY_ROTATION_TARGET", "Copy Rotation Target",
                        "Select the target of the Copy Rotation constraint",
                    ),
                    ("COPY_SCALE_TARGET", "Copy Scale Target", "Select the target of the Copy Scale constraint"),
                    (
                        "COPY_TRANSFORMS_TARGET", "Copy Transforms Target",
                        "Select the target of the Copy Transforms constraint",
                    ),
                    (
                        "LIMIT_DISTANCE_TARGET", "Limit Distance Target",
                        "Select the target of the Limit Distance constraint",
                    ),
                    ("TRANSFORM_TARGET", "Transform Target", "Select the target of the Transform constraint"),
                    ("CLAMP_TO_TARGET", "Clamp To Target", "Select the target of the Clamp To constraint"),
                    ("DAMPED_TRACK_TARGET", "Damped Track Target", "Select the target of the Damped Track constraint"),
                    ("LOCKED_TRACK_TARGET", "Locked Track Target", "Select the target of the Locked Track constraint"),
                    ("STRETCH_TO_TARGET", "Stretch To Target", "Select the target of the Stretch To constraint"),
                    ("TRACK_TO_TARGET", "Track To Target", "Select the target of the Track To constraint"),
                    ("ACTION_TARGET", "Action Target", "Select the target of the Action constraint"),
                    ("CHILD_OF_TARGET", "Child Of Target", "Select the target of the Child Of constraint"),
                    ("FLOOR_TARGET", "Floor Target", "Select the target of the Floor constraint"),
                    ("FOLLOW_PATH_TARGET", "Follow Path Target", "Select the target of the Follow Path constraint"),
                    (
                        "GEOMETRY_ATTRIBUTE_TARGET", "Geometry Attribute Target",
                        "Select the target of the Geometry Attribute constraint",
                    ),
                    ("PIVOT_TARGET", "Pivot Target", "Select the target of the Pivot constraint"),
                    ("SHRINKWRAP_TARGET", "Shrinkwrap Target", "Select the target of the Shrinkwrap constraint"),
                ],
                "default": "COPY_ROTATION_TARGET",
            },
        },
        "only_enabled": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Only Enabled",
                "description": "Only consider constraints that are enabled",
                "default": True,
            },
        },
        "extend": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Extend Selection",
                "description": "Extend the current selection instead of replacing it",
                "default": False,
            },
        },
    }

    if TYPE_CHECKING:
        constraint_type: str
        only_enabled: bool
        extend: bool

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        items = cls._properties["constraint_type"]["kwargs"]["items"]
        for identifier, _, tooltip in items:
            if identifier == properties.constraint_type:
                return tooltip

        return cls.bl_description

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_ACTIVE_OBJECT)

    def execute(self, context: Context) -> OperatorResult:
        blender_type, property_name = _CONSTRAINT_MAP[self.constraint_type]

        assert context.view_layer is not None
        view_layer_objects = context.view_layer.objects
        view_layer_object_names = {obj.name for obj in view_layer_objects}

        target_objects = []
        seen = set()
        for constraint in ctx_active_object(context).constraints:
            if constraint.type != blender_type or (self.only_enabled and not constraint.enabled):
                continue
            target = getattr(constraint, property_name, None)
            if target is None or target.name in seen:
                continue
            if target.name not in view_layer_object_names or not target.visible_get():
                continue
            seen.add(target.name)
            target_objects.append(view_layer_objects[target.name])

        if not target_objects:
            self.report(
                {"WARNING"},
                f"Active object has no {blender_type.replace('_', ' ').title()} constraint "
                "with a visible target assigned",
            )

            return {"FINISHED"}

        if not self.extend:
            bpy.ops.object.select_all(action="DESELECT")

        for target_object in target_objects:
            target_object.select_set(True)

        context.view_layer.objects.active = target_objects[0]

        self._save_pinned_properties(context)

        return {"FINISHED"}


def register() -> None:
    register_operator(OBJECT_OT_select_pro_select_constraint_target)


def unregister() -> None:
    unregister_operator(OBJECT_OT_select_pro_select_constraint_target)
