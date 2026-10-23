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
import bmesh

from bpy.types import Context, Event

from ... import HOST
from ...common import meshes
from ...common.errors import report_error
from ..lib.polling import SAVED_SELECTIONS
from ...common.operators import OperatorResult
from ...common.polling import ctx_active_object, poll_with_message
from ..properties.saved_selections import saved_selections, matching_saved_selections, selection_attribute_name


def _has_saved_selections_for_mode(context: Context) -> bool:
    return bool(matching_saved_selections(context, context.mode))


class VIEW3D_OT_select_pro_clear_saved_selections(bpy.types.Operator):
    bl_idname = "view3d.select_pro_clear_saved_selections"
    bl_label = "Clear Saved Selections"
    bl_description = "Clear all saved selections for the current mode"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(
            cls, context, *SAVED_SELECTIONS, (_has_saved_selections_for_mode, "No saved selections for current mode"),
        )

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        try:
            assert context.window_manager is not None

            return context.window_manager.invoke_confirm(self, event)
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}

    def execute(self, context: Context) -> OperatorResult:
        try:
            collection = saved_selections(context)

            if collection is None:
                return {"CANCELLED"}

            matching = matching_saved_selections(context, context.mode)

            if context.mode == "EDIT_MESH":
                obj = ctx_active_object(context)
                bm = meshes.edit_bmesh(obj, update_normals=False, ensure_lookup_tables=False)

                for _, saved in matching:
                    layers = meshes.select_mode_elements(bm, saved.mesh_select_mode).layers.int
                    layer = layers.get(selection_attribute_name(saved))
                    if layer:
                        layers.remove(layer)

                bmesh.update_edit_mesh(meshes.get_object_mesh(obj), loop_triangles=False)

            for index, _ in reversed(matching):
                collection.remove(index)

            return {"FINISHED"}
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}


def register() -> None:
    bpy.utils.register_class(VIEW3D_OT_select_pro_clear_saved_selections)


def unregister() -> None:
    bpy.utils.unregister_class(VIEW3D_OT_select_pro_clear_saved_selections)
