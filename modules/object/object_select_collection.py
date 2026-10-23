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

from typing import TYPE_CHECKING
from bpy.props import BoolProperty
from bpy.types import Context, Event, Collection, LayerCollection

from ...common.operators import OperatorResult
from ...common.polling import ctx_active_object, poll_with_message, SELECTED_ACTIVE_OBJECT
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator


def _active_object_in_user_collection(context: Context) -> bool:
    scene_collections = {scene.collection for scene in bpy.data.scenes}

    return any(collection not in scene_collections for collection in ctx_active_object(context).users_collection)


class OBJECT_OT_select_pro_select_collection(SelectProOperatorBase):
    bl_idname = "object.select_pro_select_collection"
    bl_label = "Select Collection"
    bl_description = """Select all objects in the active object's collection
ALT — Select the collection root in the outliner and scroll it into view"""

    _properties = {
        "select_collection_root": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Select Collection Root",
                "description": "Select the collection in the outliner and scroll it into view",
                "default": False,
            },
        },
    }

    if TYPE_CHECKING:
        select_collection_root: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(
            cls, context, *SELECTED_ACTIVE_OBJECT,
            (_active_object_in_user_collection, "Active object is not in a user collection"),
        )

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.select_collection_root = event.alt

    def execute(self, context: Context) -> OperatorResult:
        collection = self._get_target_collection(context)
        if collection is None:
            return {"FINISHED"}

        if self.select_collection_root:
            for obj in collection.objects:
                if obj != context.active_object:
                    obj.select_set(False)
            self._select_collection_in_outliner(context, collection)
        else:
            for obj in collection.objects:
                obj.select_set(True)

        return {"FINISHED"}

    def _get_target_collection(self, context: Context) -> Collection | None:
        scene_collections = {scene.collection for scene in bpy.data.scenes}
        obj = ctx_active_object(context)
        user_collections = [collection for collection in obj.users_collection if collection not in scene_collections]

        return user_collections[0] if user_collections else None

    def _find_layer_collection(
        self, layer_collection: LayerCollection, collection: Collection,
    ) -> LayerCollection | None:
        if layer_collection.collection == collection:
            return layer_collection

        for child in layer_collection.children:
            result = self._find_layer_collection(child, collection)
            if result:
                return result

        return None

    def _select_collection_in_outliner(self, context: Context, collection: Collection) -> None:
        assert context.view_layer is not None
        layer_collection = self._find_layer_collection(context.view_layer.layer_collection, collection)
        if layer_collection is None:
            return

        context.view_layer.active_layer_collection = layer_collection

        assert context.screen is not None
        for area in context.screen.areas:
            if area.type == "OUTLINER":
                region = next((candidate for candidate in area.regions if candidate.type == "WINDOW"), None)
                if region is None:
                    break
                with context.temp_override(window=context.window, area=area, region=region):
                    bpy.ops.outliner.show_active()
                break


def register() -> None:
    register_operator(OBJECT_OT_select_pro_select_collection)


def unregister() -> None:
    unregister_operator(OBJECT_OT_select_pro_select_collection)
