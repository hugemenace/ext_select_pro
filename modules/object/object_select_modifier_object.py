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


_MODIFIER_MAP = {
    "ARRAY_OFFSET_OBJECT": ("ARRAY", "offset_object"),
    "BOOLEAN_OBJECT": ("BOOLEAN", "object"),
    "MIRROR_OBJECT": ("MIRROR", "mirror_object"),
    "SCREW_AXIS_OBJECT": ("SCREW", "object"),
    "VOLUME_TO_MESH_OBJECT": ("VOLUME_TO_MESH", "object"),
    "CAST_OBJECT": ("CAST", "object"),
    "CURVE_OBJECT": ("CURVE", "object"),
    "HOOK_OBJECT": ("HOOK", "object"),
    "LATTICE_OBJECT": ("LATTICE", "object"),
    "MESH_DEFORM_OBJECT": ("MESH_DEFORM", "object"),
    "SHRINKWRAP_TARGET": ("SHRINKWRAP", "target"),
    "SIMPLE_DEFORM_ORIGIN": ("SIMPLE_DEFORM", "origin"),
    "SURFACE_DEFORM_TARGET": ("SURFACE_DEFORM", "target"),
    "WARP_FROM_OBJECT": ("WARP", "object_from"),
    "WARP_TO_OBJECT": ("WARP", "object_to"),
    "WAVE_START_OBJECT": ("WAVE", "start_position_object"),
    "NORMAL_EDIT_TARGET": ("NORMAL_EDIT", "target"),
}


class OBJECT_OT_select_pro_select_modifier_object(SelectProOperatorBase):
    bl_idname = "object.select_pro_select_modifier_object"
    bl_label = "Select Modifier Object"
    bl_description = "Select the object referenced by a modifier on the active object"

    _properties = {
        "modifier_type": {
            "type": EnumProperty,
            "pinned": True,
            "kwargs": {
                "name": "Modifier Type",
                "description": "The modifier object to select",
                "items": [
                    ("ARRAY_OFFSET_OBJECT", "Array Offset Object", "Select the offset object of the Array modifier"),
                    ("BOOLEAN_OBJECT", "Boolean Object", "Select the object of the Boolean modifier"),
                    ("MIRROR_OBJECT", "Mirror Object", "Select the mirror object of the Mirror modifier"),
                    ("SCREW_AXIS_OBJECT", "Screw Axis Object", "Select the axis object of the Screw modifier"),
                    (
                        "VOLUME_TO_MESH_OBJECT", "Volume to Mesh Object",
                        "Select the object of the Volume to Mesh modifier",
                    ),
                    ("CAST_OBJECT", "Cast Object", "Select the object of the Cast modifier"),
                    ("CURVE_OBJECT", "Curve Object", "Select the object of the Curve modifier"),
                    ("HOOK_OBJECT", "Hook Object", "Select the object of the Hook modifier"),
                    ("LATTICE_OBJECT", "Lattice Object", "Select the object of the Lattice modifier"),
                    ("MESH_DEFORM_OBJECT", "Mesh Deform Object", "Select the object of the Mesh Deform modifier"),
                    ("SHRINKWRAP_TARGET", "Shrinkwrap Target", "Select the target of the Shrinkwrap modifier"),
                    ("SIMPLE_DEFORM_ORIGIN", "Simple Deform Origin", "Select the origin of the Simple Deform modifier"),
                    (
                        "SURFACE_DEFORM_TARGET", "Surface Deform Target",
                        "Select the target of the Surface Deform modifier",
                    ),
                    ("WARP_FROM_OBJECT", "Warp From Object", "Select the from-object of the Warp modifier"),
                    ("WARP_TO_OBJECT", "Warp To Object", "Select the to-object of the Warp modifier"),
                    ("WAVE_START_OBJECT", "Wave Start Object", "Select the start position object of the Wave modifier"),
                    ("NORMAL_EDIT_TARGET", "Normal Edit Target", "Select the target of the Normal Edit modifier"),
                ],
                "default": "BOOLEAN_OBJECT",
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
        modifier_type: str
        extend: bool

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        items = cls._properties["modifier_type"]["kwargs"]["items"]
        for identifier, _, tooltip in items:
            if identifier == properties.modifier_type:
                return tooltip

        return cls.bl_description

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_ACTIVE_OBJECT)

    def execute(self, context: Context) -> OperatorResult:
        blender_type, property_name = _MODIFIER_MAP[self.modifier_type]

        assert context.view_layer is not None
        view_layer_objects = context.view_layer.objects
        view_layer_object_names = {obj.name for obj in view_layer_objects}

        target_objects = []
        seen = set()
        for modifier in ctx_active_object(context).modifiers:
            if modifier.type != blender_type:
                continue
            target = getattr(modifier, property_name, None)
            if target is None or target.name in seen:
                continue
            if target.name not in view_layer_object_names or not target.visible_get():
                continue
            seen.add(target.name)
            target_objects.append(view_layer_objects[target.name])

        if not target_objects:
            self.report(
                {"WARNING"},
                f"Active object has no {blender_type.replace('_', ' ').title()} modifier "
                "with a visible object assigned",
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
    register_operator(OBJECT_OT_select_pro_select_modifier_object)


def unregister() -> None:
    unregister_operator(OBJECT_OT_select_pro_select_modifier_object)
