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
from ...common.lattices import get_object_lattice
from ...common.curves import get_object_curve, control_points, is_control_point_selected
from ...common.polling import get_mode, get_uv_select_mode, get_mesh_select_mode, ctx_object, poll_with_message
from ...common.bones import get_object_pose, get_object_armature, is_pose_bone_selected, set_pose_bone_selected
from ...common.uv_selection import (
    active_uv_layer, visible_uv_faces, is_uv_vertex_selected, is_uv_edge_selected, is_uv_face_selected,
)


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

            if mode == "EDIT_ARMATURE":
                return self._execute_edit_armature(context)

            if mode == "EDIT_CURVE":
                return self._execute_edit_curve(context)

            if mode == "EDIT_LATTICE":
                return self._execute_edit_lattice(context)

            if mode == "EDIT_UV":
                return self._execute_edit_uv(context)

            if mode == "POSE":
                return self._execute_pose(context)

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

    def _execute_edit_armature(self, context: Context) -> OperatorResult:
        obj_bones = [
            (obj, [bone for bone in get_object_armature(obj).edit_bones if not bone.hide])
            for obj in context.objects_in_mode
        ]
        all_selected = all(bone.select for _, bones in obj_bones for bone in bones)

        for obj, bones in obj_bones:
            if all_selected:
                for bone in bones:
                    bone.select = False
                    bone.select_head = False
                    bone.select_tail = False
                get_object_armature(obj).edit_bones.active = None
            else:
                for bone in bones:
                    bone.select = True
                    bone.select_head = True
                    bone.select_tail = True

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

    def _execute_edit_lattice(self, context: Context) -> OperatorResult:
        lattice = get_object_lattice(ctx_object(context))
        points = list(lattice.points)
        all_selected = all(point.select for point in points)

        for point in points:
            point.select = not all_selected

        lattice.update_tag()
        assert context.area is not None
        context.area.tag_redraw()

        return {"FINISHED"}

    def _execute_edit_uv(self, context: Context) -> OperatorResult:
        assert context.tool_settings is not None
        sync = context.tool_settings.use_uv_select_sync
        uv_select_mode = get_uv_select_mode(context)
        all_selected = True

        for obj in context.objects_in_mode:
            bm = meshes.edit_bmesh(obj, update_normals=False, ensure_lookup_tables=False)
            uv_layer = active_uv_layer(bm)
            if uv_layer is None:
                continue

            faces = visible_uv_faces(bm, sync)
            if uv_select_mode == "VERTEX":
                selected = all(is_uv_vertex_selected(loop, uv_layer, sync) for face in faces for loop in face.loops)
            elif uv_select_mode == "EDGE":
                selected = all(is_uv_edge_selected(loop, uv_layer, sync) for face in faces for loop in face.loops)
            else:
                selected = all(is_uv_face_selected(face, uv_layer, sync) for face in faces)

            if not selected:
                all_selected = False
                break

        bpy.ops.uv.select_all(action="DESELECT" if all_selected else "SELECT")

        return {"FINISHED"}

    def _execute_pose(self, context: Context) -> OperatorResult:
        obj_bones = [
            (obj, [bone for bone in get_object_pose(obj).bones if not bone.bone.hide])
            for obj in context.objects_in_mode
        ]
        all_selected = all(is_pose_bone_selected(bone) for _, bones in obj_bones for bone in bones)

        for obj, bones in obj_bones:
            for bone in bones:
                set_pose_bone_selected(bone, not all_selected)
            if all_selected:
                get_object_armature(obj).bones.active = None

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(VIEW3D_OT_select_pro_toggle_selection)


def unregister() -> None:
    bpy.utils.unregister_class(VIEW3D_OT_select_pro_toggle_selection)
