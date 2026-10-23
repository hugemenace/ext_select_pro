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

from bmesh.types import BMesh, BMVert, BMEdge, BMFace
from bpy.types import Object, Context, BezierSplinePoint

from ... import HOST
from ...common import meshes
from ...common.errors import report_error
from ..lib.polling import SELECTION_TOGGLE
from ...common.operators import OperatorResult
from ...common.polling import get_mode, get_mesh_select_mode, poll_with_message
from ...common.curves import get_object_curve, control_points, is_control_point_selected


class VIEW3D_OT_select_pro_toggle_selection(bpy.types.Operator):
    bl_idname = "view3d.select_pro_toggle_selection"
    bl_label = "Smart Select Toggle"
    bl_description = "Select all if not all selected, deselect all if all selected"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTION_TOGGLE)

    def execute(self, context: Context) -> OperatorResult:
        try:
            mode = get_mode(context)

            if mode == "OBJECT":
                return self._execute_object(context)

            if mode == "EDIT_MESH":
                return self._execute_edit_mesh(context)

            if mode == "EDIT_CURVE":
                return self._execute_edit_curve(context)

            return {"CANCELLED"}
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}

    def _execute_object(self, context: Context) -> OperatorResult:
        assert context.view_layer is not None
        objects = [obj for obj in context.view_layer.objects if obj.visible_get() and not obj.hide_select]
        all_selected = all(obj.select_get() for obj in objects)

        for obj in objects:
            obj.select_set(not all_selected)

        return {"FINISHED"}

    def _execute_edit_mesh(self, context: Context) -> OperatorResult:
        select_mode = get_mesh_select_mode(context)
        obj_bm_elements: list[tuple[Object, BMesh, list[BMVert | BMEdge | BMFace]]] = []

        for obj in context.objects_in_mode:
            bm = meshes.edit_bmesh(obj, update_normals=False, ensure_lookup_tables=False)
            elements = [element for element in meshes.select_mode_elements(bm, select_mode) if not element.hide]
            obj_bm_elements.append((obj, bm, elements))

        all_selected = all(element.select for _, _, elements in obj_bm_elements for element in elements)

        for obj, bm, elements in obj_bm_elements:
            if all_selected:
                for element in elements:
                    element.select = False
                bm.select_history.clear()
            else:
                for element in elements:
                    element.select = True
            bm.select_flush_mode()
            bmesh.update_edit_mesh(meshes.get_object_mesh(obj), loop_triangles=False)

        return {"FINISHED"}

    def _execute_edit_curve(self, context: Context) -> OperatorResult:
        points = [point for obj in context.objects_in_mode for *_, point in control_points(get_object_curve(obj))]
        all_selected = all(is_control_point_selected(point) for point in points)

        for point in points:
            if isinstance(point, BezierSplinePoint):
                point.select_control_point = not all_selected
                point.select_left_handle = not all_selected
                point.select_right_handle = not all_selected
            else:
                point.select = not all_selected

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(VIEW3D_OT_select_pro_toggle_selection)


def unregister() -> None:
    bpy.utils.unregister_class(VIEW3D_OT_select_pro_toggle_selection)
