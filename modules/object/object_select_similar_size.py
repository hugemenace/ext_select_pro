# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from mathutils import Vector
from typing import TYPE_CHECKING, Any
from bpy.types import Object, Context, Event
from bpy.props import EnumProperty, BoolProperty, FloatProperty

from ...common.operators import OperatorResult
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator
from ...common.polling import ctx_active_object, poll_with_message, ACTIVE_SIZED_AMONG_OBJECTS


# Scales and sizes are raised to at least this before being divided by. A dimension smaller than this counts as flat.
MINIMUM_SIZE = 0.0001
# If the tolerance is zero, sizes still match within this relative difference, to allow for floating-point error.
EXACT_TOLERANCE = 1e-5


class OBJECT_OT_select_pro_select_similar_size(SelectProOperatorBase):
    bl_idname = "object.select_pro_select_similar_size"
    bl_label = "Select Similar Size"
    bl_description = """Select objects with similar sizes
SHIFT — Use all selected objects instead of just the active object"""

    _properties = {
        "size_method": {
            "type": EnumProperty,
            "pinned": True,
            "kwargs": {
                "name": "Size Method",
                "description": "Method to compare object sizes",
                "items": [
                    ("VOLUME", "Volume", "Select objects with similar volume"),
                    ("DIMENSIONS", "Dimensions", "Select objects with similar dimensions"),
                ],
                "default": "VOLUME",
            },
        },
        "compare_x": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Compare X",
                "description": "Consider the X dimension when comparing sizes",
                "default": True,
            },
        },
        "compare_y": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Compare Y",
                "description": "Consider the Y dimension when comparing sizes",
                "default": True,
            },
        },
        "compare_z": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Compare Z",
                "description": "Consider the Z dimension when comparing sizes",
                "default": True,
            },
        },
        "tolerance": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Tolerance",
                "description": "Tolerance for size comparison (percentage difference)",
                "default": 25.0,
                "min": 0.0,
                "soft_max": 500.0,
                "subtype": "PERCENTAGE",
            },
        },
        "ignore_scale": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Ignore Unapplied Scale",
                "description": "Ignore unapplied object scale when comparing sizes",
                "default": False,
            },
        },
        "only_active_object": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Object",
                "description": "Only consider the active object for size comparison",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        size_method: str
        compare_x: bool
        compare_y: bool
        compare_z: bool
        tolerance: float
        ignore_scale: bool
        only_active_object: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_SIZED_AMONG_OBJECTS)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.size_method == "VOLUME":
            main = "Select objects with a similar volume compared to the active object"
        else:
            main = "Select objects with similar dimensions compared to the active object"

        return main + "\nSHIFT — Use all selected objects instead of just the active object"

    def draw(self, context: Context) -> None:
        layout = self.layout
        assert layout is not None

        layout.prop(self, "size_method")
        layout.separator()

        if self.size_method == "DIMENSIONS":
            row = layout.row(align=True)
            row.label(text="Compare")
            row.prop(self, "compare_x", toggle=True, text="X")
            row.prop(self, "compare_y", toggle=True, text="Y")
            row.prop(self, "compare_z", toggle=True, text="Z")

        row = layout.row()
        row.prop(self, "tolerance")

        column = layout.column()
        column.separator()
        column.prop(self, "ignore_scale")
        column.prop(self, "only_active_object")

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.only_active_object = self.invoked_via_double_click or not event.shift

    def execute(self, context: Context) -> OperatorResult:
        depsgraph = context.evaluated_depsgraph_get()
        tolerance_factor = self.tolerance / 100

        active_obj = ctx_active_object(context)
        targets = (
            [active_obj] if self.only_active_object
            else context.selected_objects or []
        )

        matching_objects = set()

        assert context.view_layer is not None

        for target_obj in targets:
            active_obj = target_obj.evaluated_get(depsgraph)
            target_dimensions = self._get_effective_dimensions(active_obj)
            target_volume = target_dimensions.x * target_dimensions.y * target_dimensions.z

            candidates = [obj for obj in context.view_layer.objects if obj != target_obj]

            for obj in candidates:
                evaluated_obj = obj.evaluated_get(depsgraph)
                obj_dimensions = self._get_effective_dimensions(evaluated_obj)

                if self._is_size_match(obj_dimensions, target_dimensions, target_volume, tolerance_factor):
                    matching_objects.add(obj)

        for obj in matching_objects:
            obj.select_set(True)

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _get_effective_dimensions(self, obj: Object) -> Vector:
        if not self.ignore_scale:
            return obj.dimensions.copy()

        scale = Vector((
            max(abs(obj.scale.x), MINIMUM_SIZE),
            max(abs(obj.scale.y), MINIMUM_SIZE),
            max(abs(obj.scale.z), MINIMUM_SIZE)
        ))

        return Vector((
            obj.dimensions.x / scale.x,
            obj.dimensions.y / scale.y,
            obj.dimensions.z / scale.z
        ))

    def _is_volume_match(
        self, obj_dimensions: Vector, target_dimensions: Vector, target_volume: float, tolerance_factor: float
    ) -> bool:
        obj_volume = obj_dimensions.x * obj_dimensions.y * obj_dimensions.z

        if obj_volume == 0 or target_volume == 0:
            return False

        volume_difference = abs(obj_volume - target_volume) / max(target_volume, MINIMUM_SIZE)

        if tolerance_factor == 0:
            return volume_difference < EXACT_TOLERANCE

        return volume_difference <= tolerance_factor

    def _is_dimensional_match(self, obj_dimensions: Vector, target_dimensions: Vector, tolerance_factor: float) -> bool:
        axes_to_check = [
            (obj_dimensions[index], target_dimensions[index])
            for index, check in enumerate([self.compare_x, self.compare_y, self.compare_z])
            if check
        ]

        if all(obj_size == 0 for obj_size, _ in axes_to_check):
            return False

        if all(target_size == 0 for _, target_size in axes_to_check):
            return False

        for obj_size, target_size in axes_to_check:
            if target_size < MINIMUM_SIZE and obj_size > MINIMUM_SIZE:
                return False
            else:
                size_difference = abs(obj_size - target_size) / max(target_size, MINIMUM_SIZE)

                if tolerance_factor == 0:
                    if size_difference >= EXACT_TOLERANCE:
                        return False
                else:
                    if size_difference > tolerance_factor:
                        return False

        return True

    def _is_size_match(
        self, obj_dimensions: Vector, target_dimensions: Vector, target_volume: float, tolerance_factor: float
    ) -> bool:
        match self.size_method:
            case "VOLUME":
                return self._is_volume_match(obj_dimensions, target_dimensions, target_volume, tolerance_factor)
            case "DIMENSIONS":
                return self._is_dimensional_match(obj_dimensions, target_dimensions, tolerance_factor)
            case _:
                return False


def register() -> None:
    register_operator(OBJECT_OT_select_pro_select_similar_size)


def unregister() -> None:
    unregister_operator(OBJECT_OT_select_pro_select_similar_size)
