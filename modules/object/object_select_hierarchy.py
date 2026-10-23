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

from typing import TYPE_CHECKING, Any
from bpy.types import Object, Context, Event
from bpy.props import EnumProperty, BoolProperty

from ...common.operators import OperatorResult
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator
from ...common.polling import (
    ctx_active_object, poll_with_message, ctx_active_object_is_selected, ACTIVE_OBJECT_HIERARCHY,
)


class OBJECT_OT_select_pro_select_hierarchy(SelectProOperatorBase):
    bl_idname = "object.select_pro_select_hierarchy"
    bl_label = "Select Hierarchy"
    bl_description = """Select related objects in the hierarchy based on the active selection
SHIFT — Use all selected objects instead of just the active object"""

    _properties = {
        "extend": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Extend Selection",
                "description": "Extend the current selection instead of replacing it",
                "default": True,
            },
        },
        "direction": {
            "type": EnumProperty,
            "pinned": True,
            "kwargs": {
                "name": "Direction",
                "description": "Hierarchy direction to select",
                "items": [
                    ("CHILDREN", "Children", "Select child objects"),
                    ("SIBLINGS", "Siblings", "Select sibling objects"),
                    ("DESCENDANTS", "Descendants", "Select all descendant objects"),
                    ("PARENT", "Parent", "Select parent objects"),
                    ("ANCESTORS", "Ancestors", "Select all ancestor objects"),
                    ("ROOT", "Root", "Select the root object of the hierarchy"),
                    ("FAMILY", "Family", "Select all related objects in the hierarchy"),
                ],
                "default": "CHILDREN",
            },
        },
        "only_active_object": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Object",
                "description": "Only consider the active object for hierarchy selection",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        extend: bool
        direction: str
        only_active_object: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_OBJECT_HIERARCHY)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        direction_descriptions = {
            "CHILDREN": "Select the direct children of the active object in the hierarchy",
            "SIBLINGS": "Select sibling objects sharing the same parent as the active object",
            "DESCENDANTS": "Select all descendant objects below the active object in the hierarchy",
            "PARENT": "Select the parent of the active object in the hierarchy",
            "ANCESTORS": "Select all ancestor objects above the active object in the hierarchy",
            "ROOT": "Select the root object of the hierarchy containing the active object",
            "FAMILY": "Select all related objects in the same hierarchy as the active object",
        }
        main = direction_descriptions.get(
            properties.direction, "Select related objects in the hierarchy based on the active selection",
        )

        return main + "\nSHIFT — Use all selected objects instead of just the active object"

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.only_active_object = self.invoked_via_double_click or not event.shift

    def execute(self, context: Context) -> OperatorResult:
        if not ctx_active_object_is_selected(context):
            return {"FINISHED"}

        active_obj = ctx_active_object(context)
        targets = [active_obj] if self.only_active_object else context.selected_objects or []

        # A dict keeps the objects in the order they were found, so the first one can be made active.
        objects_to_select: dict[Object, None] = {}
        for obj in targets:
            match self.direction:
                case "CHILDREN":
                    found = self._handle_direction_children(obj)
                case "SIBLINGS":
                    found = self._handle_direction_siblings(obj)
                case "DESCENDANTS":
                    found = self._handle_direction_descendants(obj)
                case "PARENT":
                    found = self._handle_direction_parent(obj)
                case "ANCESTORS":
                    found = self._handle_direction_ancestors(obj)
                case "ROOT":
                    found = self._handle_direction_root(obj)
                case "FAMILY":
                    found = self._handle_direction_family(obj)
                case _:
                    self.report({"ERROR"}, "Invalid direction option")

                    return {"FINISHED"}

            objects_to_select.update(dict.fromkeys(found))

        if len(objects_to_select) == 0:
            return {"FINISHED"}

        if not self.extend:
            bpy.ops.object.select_all(action="DESELECT")

        for obj in objects_to_select:
            obj.select_set(True)

        if not self.extend and objects_to_select:
            assert context.view_layer is not None
            if active_obj not in objects_to_select:
                context.view_layer.objects.active = next(iter(objects_to_select))

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _handle_direction_children(self, obj: Object) -> list[Object]:
        return list(obj.children)

    def _handle_direction_siblings(self, obj: Object) -> list[Object]:
        if obj.parent is None:
            return []

        return [child for child in obj.parent.children if child != obj]

    def _handle_direction_descendants(self, obj: Object) -> list[Object]:
        descendants: list[Object] = []

        def get_descendants(obj: Object) -> None:
            for child in obj.children:
                descendants.append(child)
                get_descendants(child)

        get_descendants(obj)

        return descendants

    def _handle_direction_parent(self, obj: Object) -> list[Object]:
        return [obj.parent] if obj.parent is not None else []

    def _handle_direction_ancestors(self, obj: Object) -> list[Object]:
        ancestors: list[Object] = []

        current = obj.parent
        while current:
            ancestors.append(current)
            current = current.parent

        return ancestors

    def _handle_direction_root(self, obj: Object) -> list[Object]:
        current = obj
        while current.parent:
            current = current.parent

        return [current]

    def _handle_direction_family(self, obj: Object) -> list[Object]:
        family: list[Object] = []
        objects_seen: set[Object] = set()

        def get_full_hierarchy(obj: Object) -> None:
            if obj in objects_seen:
                return
            objects_seen.add(obj)
            family.append(obj)
            for child in obj.children:
                get_full_hierarchy(child)
            if obj.parent:
                get_full_hierarchy(obj.parent)

        get_full_hierarchy(obj)

        return family


def register() -> None:
    register_operator(OBJECT_OT_select_pro_select_hierarchy)


def unregister() -> None:
    unregister_operator(OBJECT_OT_select_pro_select_hierarchy)
