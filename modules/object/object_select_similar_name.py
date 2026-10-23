# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from bpy.types import Context, Event
from typing import TYPE_CHECKING, Any
from bpy.props import BoolProperty, IntProperty

from ...common.operators import OperatorResult
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator
from ...common.polling import ctx_active_object, poll_with_message, ctx_active_object_is_selected, ACTIVE_AMONG_OBJECTS


def _levenshtein_distance_fallback(first: str, second: str) -> int:
    if first == second:
        return 0
    if not first:
        return len(second)
    if not second:
        return len(first)
    previous = list(range(len(second) + 1))
    for first_index, first_character in enumerate(first, 1):
        current = [first_index] + [0] * len(second)
        for second_index, second_character in enumerate(second, 1):
            current[second_index] = min(
                previous[second_index] + 1, current[second_index - 1] + 1,
                previous[second_index - 1] + (first_character != second_character),
            )
        previous = current

    return previous[-1]


def _strip_common_affixes_fallback(name: str) -> str:
    return name


try:
    from ..native import strip_common_affixes, levenshtein_distance
except ImportError:
    strip_common_affixes = _strip_common_affixes_fallback
    levenshtein_distance = _levenshtein_distance_fallback


class OBJECT_OT_select_pro_select_similar_name(SelectProOperatorBase):
    bl_idname = "object.select_pro_select_similar_name"
    bl_label = "Select Similar Name"
    bl_description = """Select objects with similar names
SHIFT — Use all selected objects instead of just the active object"""

    _properties = {
        "ignore_common_affixes": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Ignore Common Affixes",
                "description": "Ignore common naming conventions for duplicate objects (L./R., .001, _high/_low, etc)",
                "default": True,
            },
        },
        "similarity_score": {
            "type": IntProperty,
            "pinned": True,
            "kwargs": {
                "name": "Similarity Score",
                "description": "Maximum Levenshtein distance (0 = exact match only)",
                "default": 0,
                "min": 0,
                "soft_max": 10,
            },
        },
        "only_active_object": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Object",
                "description": "Only consider the active object for name comparison",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        ignore_common_affixes: bool
        similarity_score: int
        only_active_object: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_AMONG_OBJECTS)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.similarity_score == 0:
            if properties.ignore_common_affixes:
                main = (
                    "Select objects with names that exactly match the active object, "
                    "ignoring common affixes (.001, _high/_low, etc.)"
                )
            else:
                main = "Select objects with names that exactly match the active object"
        else:
            if properties.ignore_common_affixes:
                main = (
                    "Select objects with similar names using fuzzy matching "
                    f"(distance <= {properties.similarity_score}), ignoring common affixes"
                )
            else:
                main = (
                    "Select objects with similar names using fuzzy matching "
                    f"(distance <= {properties.similarity_score})"
                )

        return main + "\nSHIFT — Use all selected objects instead of just the active object"

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.only_active_object = self.invoked_via_double_click or not event.shift

    def execute(self, context: Context) -> OperatorResult:
        if not ctx_active_object_is_selected(context):
            return {"FINISHED"}

        active_obj = ctx_active_object(context)
        targets = [active_obj] if self.only_active_object else context.selected_objects or []

        matching_objects = set()

        assert context.view_layer is not None

        for target_obj in targets:
            target_name = target_obj.name

            candidates = [
                obj for obj in context.view_layer.objects
                if obj != target_obj
            ]

            for obj in candidates:
                if self._is_name_match(obj.name, target_name):
                    matching_objects.add(obj)

        for obj in matching_objects:
            obj.select_set(True)

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _is_name_match(self, obj_name: str, target_name: str) -> bool:
        if self.ignore_common_affixes:
            obj_name = strip_common_affixes(obj_name)
            target_name = strip_common_affixes(target_name)

        if self.similarity_score == 0:
            return obj_name == target_name
        else:
            distance = levenshtein_distance(obj_name, target_name)

            return distance <= self.similarity_score


def register() -> None:
    register_operator(OBJECT_OT_select_pro_select_similar_name)


def unregister() -> None:
    unregister_operator(OBJECT_OT_select_pro_select_similar_name)
