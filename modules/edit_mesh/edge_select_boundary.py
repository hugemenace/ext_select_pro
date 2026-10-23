# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import bmesh

from math import inf, pi
from mathutils import Vector
from typing import TYPE_CHECKING
from bpy.props import BoolProperty
from bpy_extras import view3d_utils
from mathutils.bvhtree import BVHTree
from bpy.types import Object, Context, Event
from bmesh.types import BMesh, BMVert, BMEdge, BMFace

from ...common import meshes
from ...common.picking import bvh_tree
from ...common.operators import OperatorResult
from ..config.edges import MINIMUM_BOUNDARY_ANGLE
from ...common.edges import edge_face_angle, other_vert
from ..core.operator_base import register_operator, unregister_operator
from ...common.polling import ctx_object, poll_with_message, ACTIVE_EDIT_MESH_EDGES
from ..core.modal_mesh_element_preview_base import SelectProMeshElementPreviewModalBase


# A candidate's alignment with the reference face counts this many times more than its change in face angle.
ALIGNMENT_WEIGHT = 3.0
# An edge shorter than this many pixels on screen has no direction to compare.
MINIMUM_SCREEN_LENGTH = 1e-4


class MESH_OT_select_pro_select_edge_boundary(SelectProMeshElementPreviewModalBase):
    bl_idname = "mesh.select_pro_select_edge_boundary"
    bl_label = "Select Edge Boundary"
    bl_description = "Select boundary edges connected to the active edge based on face angle"

    _properties = {
        "all_boundaries": {
            "type": BoolProperty,
            "pinned": False,
            "ui_display": True,
            "keybind": "A",
            "kwargs": {
                "name": "All Boundaries",
                "description": "Select all connected boundary edges rather than just the surface boundary",
                "default": False,
                "options": {"HIDDEN", "SKIP_SAVE"},
            },
        },
    }

    if TYPE_CHECKING:
        all_boundaries: bool

    # If the operator is run without `invoke`, as from a script, there is no mouse position.
    _mouse: tuple[int, int] | None = None

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_EDIT_MESH_EDGES)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self._mouse = (event.mouse_region_x, event.mouse_region_y)
        self._restore_pinned_properties(context)

        if self.invoked_via_double_click:
            result = self.execute(context)
            if "CANCELLED" in result:
                return {"CANCELLED"}
            assert context.window_manager is not None
            context.window_manager.modal_handler_add(self)

            return {"RUNNING_MODAL"}

        bm = meshes.edit_bmesh(ctx_object(context))
        active_edge = meshes.active_edge(bm)

        if not active_edge:
            self.report({"WARNING"}, "No active edge found")

            return {"CANCELLED"}

        if len(self._visible_faces(active_edge)) > 2:
            self.report({"WARNING"}, "Active edge is non-manifold")

            return {"CANCELLED"}

        if len(self._visible_faces(active_edge)) != 2:
            matching_edges = set(self._walk_boundary(active_edge))
            for edge in matching_edges:
                edge.select = True
            bm.select_flush_mode()
            bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)
            self._save_pinned_properties(context)

            return {"FINISHED"}

        self._bm = bm
        self._active_edge = active_edge
        self._preview_edges: set[BMEdge] = set()

        self._full_boundary = set(self._walk_boundary(active_edge))
        self._full_boundary.add(active_edge)

        self._surface_boundaries: dict[BMFace, set[BMEdge]] = {}
        self._view_aligned_surface_boundary: set[BMEdge] | None = None
        if len(self._visible_faces(active_edge)) == 2:
            for face in self._visible_faces(active_edge):
                boundary = set(self._walk_surface_boundary(active_edge, face, None))
                boundary.add(active_edge)
                self._surface_boundaries[face] = boundary
            view_direction = self._get_local_view_direction(context, ctx_object(context))
            assert view_direction is not None
            view_aligned_face, _ = self._best_aligned_face(active_edge, view_direction)
            if view_aligned_face is not None:
                self._view_aligned_surface_boundary = self._surface_boundaries.get(view_aligned_face)

        self._setup_mesh_element_preview_state(context)
        self._update_preview(context)
        assert context.area is not None and context.window_manager is not None
        context.area.tag_redraw()

        context.window_manager.modal_handler_add(self)

        return {"RUNNING_MODAL"}

    def _on_modal(self, context: Context, event: Event) -> OperatorResult:
        if self.invoked_via_double_click:
            return {"FINISHED"}

        assert context.area is not None

        if event.type == "MOUSEMOVE":
            self._mouse = (event.mouse_region_x, event.mouse_region_y)
            self._update_preview(context)
            context.area.tag_redraw()

            return {"RUNNING_MODAL"}

        if self._keybind_pressed("all_boundaries", event):
            self.all_boundaries = not self.all_boundaries
            self._update_preview(context)
            context.area.tag_redraw()

            return {"RUNNING_MODAL"}

        result = self._handle_confirm_cancel(context, event)
        if result is not None:
            if "FINISHED" in result:
                for edge in self._preview_edges:
                    edge.select = True
                self._bm.select_flush_mode()
                bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)

            return result

        return {"RUNNING_MODAL"}

    def execute(self, context: Context) -> OperatorResult:
        bm = meshes.edit_bmesh(ctx_object(context))
        active_edge = meshes.active_edge(bm)

        if not active_edge:
            self.report({"WARNING"}, "No active edge found")

            return {"FINISHED"}

        if len(self._visible_faces(active_edge)) > 2:
            self.report({"WARNING"}, "Active edge is non-manifold")

            return {"CANCELLED"}

        matching_edges: set[BMEdge] = set()
        obj = ctx_object(context)

        if self.invoked_via_double_click:
            if len(self._visible_faces(active_edge)) == 2:
                cursor_face = self._get_face_under_cursor(context, bm, bvh_tree(bm), obj)
                view_direction = self._get_local_view_direction(context, obj)
                assert view_direction is not None
                view_aligned_face, _ = self._best_aligned_face(active_edge, view_direction)
                matching_edges.update(self._walk_surface_boundary(active_edge, cursor_face, view_aligned_face))
            else:
                matching_edges.update(self._walk_boundary(active_edge))
        elif self.all_boundaries or len(self._visible_faces(active_edge)) != 2:
            matching_edges.update(self._walk_boundary(active_edge))
        else:
            view_direction = self._get_local_view_direction(context, obj)
            assert view_direction is not None
            view_aligned_face, _ = self._best_aligned_face(active_edge, view_direction)
            matching_edges.update(self._walk_surface_boundary(active_edge, view_aligned_face, view_aligned_face))

        for edge in matching_edges:
            edge.select = True

        bm.select_flush_mode()
        bmesh.update_edit_mesh(meshes.get_object_mesh(obj), loop_triangles=False)

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _update_preview(self, context: Context) -> None:
        active_edge = self._active_edge
        obj = ctx_object(context)

        if self.all_boundaries:
            self._preview_edges = self._full_boundary
            self._set_preview_edges(self._preview_edges, obj)
            self._set_preview_secondary_edges(set(), obj)

            return

        cursor_face = self._get_face_by_cursor_side(context, active_edge)

        if cursor_face is not None and cursor_face in self._surface_boundaries:
            active_boundary = self._surface_boundaries[cursor_face]
            other_face = next((face for face in active_edge.link_faces if face != cursor_face), None)
            inactive_boundary = self._surface_boundaries.get(other_face, set()) if other_face is not None else set()
        elif self._view_aligned_surface_boundary is not None:
            active_boundary = self._view_aligned_surface_boundary
            inactive_boundary = next(
                (boundary for boundary in self._surface_boundaries.values() if boundary is not active_boundary),
                set()
            )
        else:
            active_boundary = self._full_boundary
            inactive_boundary = set()

        self._preview_edges = active_boundary
        self._set_preview_edges(active_boundary, obj)
        self._set_preview_secondary_edges(inactive_boundary - active_boundary, obj)

    def _walk_boundary(self, base_edge: BMEdge) -> set[BMEdge]:
        face_count = len(self._visible_faces(base_edge))

        if face_count == 2:
            base_face_angle = edge_face_angle(base_edge, absolute=True)
            if base_face_angle is None or base_face_angle < MINIMUM_BOUNDARY_ANGLE:
                return set()

        matching_edges: set[BMEdge] = set()
        seen_edges = {base_edge}
        queue: list[tuple[BMEdge, BMVert]] = []

        for vert in base_edge.verts:
            queue.append((base_edge, vert))

        while queue:
            _, current_vert = queue.pop(0)

            for linked_edge in current_vert.link_edges:
                linked_face_count = len(self._visible_faces(linked_edge))
                valid_face_count = linked_face_count in (1, 2) if face_count == 2 else linked_face_count == face_count
                if linked_edge in seen_edges or linked_edge.hide or not valid_face_count:
                    continue

                if face_count == 2 and linked_face_count == 2:
                    face_angle = edge_face_angle(linked_edge, absolute=True)
                    if face_angle is None or face_angle < MINIMUM_BOUNDARY_ANGLE:
                        continue

                seen_edges.add(linked_edge)
                matching_edges.add(linked_edge)
                queue.append((linked_edge, other_vert(linked_edge, current_vert)))

        return matching_edges

    def _walk_surface_boundary(
        self, base_edge: BMEdge, cursor_face: BMFace | None, view_aligned_face: BMFace | None
    ) -> set[BMEdge]:
        matching_edges: set[BMEdge] = set()
        seen_verts: set[BMVert] = set()

        reference_face = cursor_face if cursor_face is not None else view_aligned_face

        base_face_angle = edge_face_angle(base_edge, absolute=True)
        if base_face_angle is None or base_face_angle < MINIMUM_BOUNDARY_ANGLE:
            return set()

        def score_candidate(edge: BMEdge, current_face_angle: float | None) -> float | None:
            assert reference_face is not None
            visible = self._visible_faces(edge)
            if len(visible) == 1:
                best_dot = visible[0].normal.dot(reference_face.normal)
                dot_cost = (1.0 - best_dot) / 2.0

                return dot_cost * ALIGNMENT_WEIGHT

            edge_angle = edge_face_angle(edge, absolute=True)
            if edge_angle is None or edge_angle < MINIMUM_BOUNDARY_ANGLE:
                return None
            best_dot = max(face.normal.dot(reference_face.normal) for face in visible)
            dot_cost = (1.0 - best_dot) / 2.0
            if current_face_angle is None:
                return dot_cost * ALIGNMENT_WEIGHT

            angle_cost = abs(edge_angle - current_face_angle) / pi

            return angle_cost + dot_cost * ALIGNMENT_WEIGHT

        def walk_direction(start_vert: BMVert) -> None:
            current_edge = base_edge
            current_vert = start_vert
            current_face_angle = base_face_angle

            while True:
                scores: dict[BMEdge, float] = {}
                for linked_edge in current_vert.link_edges:
                    if (
                        linked_edge == current_edge or linked_edge.hide
                        or len(self._visible_faces(linked_edge)) not in (1, 2)
                    ):
                        continue
                    score = score_candidate(linked_edge, current_face_angle)
                    if score is not None:
                        scores[linked_edge] = score

                if not scores:
                    break

                matching_edge = min(scores, key=scores.__getitem__)

                matching_edges.add(matching_edge)
                current_edge = matching_edge

                current_face_angle = edge_face_angle(matching_edge, absolute=True)

                seen_verts.add(current_vert)
                current_vert = other_vert(matching_edge, current_vert)
                if current_vert in seen_verts:
                    break

        walk_direction(base_edge.verts[0])
        walk_direction(base_edge.verts[1])

        return matching_edges

    def _get_face_by_cursor_side(self, context: Context, edge: BMEdge) -> BMFace | None:
        region = context.region
        rv3d = context.region_data
        if not region or not rv3d:
            return None

        obj = ctx_object(context)
        matrix = obj.matrix_world

        vert0_2d = view3d_utils.location_3d_to_region_2d(region, rv3d, matrix @ edge.verts[0].co)
        vert1_2d = view3d_utils.location_3d_to_region_2d(region, rv3d, matrix @ edge.verts[1].co)

        if vert0_2d is None or vert1_2d is None:
            return None

        edge_direction = vert1_2d - vert0_2d
        view_direction = self._get_local_view_direction(context, obj)

        if edge_direction.length < MINIMUM_SCREEN_LENGTH:
            if view_direction is not None:
                best_face, _ = self._best_aligned_face(edge, view_direction)

                return best_face

            return None

        assert self._mouse is not None
        cursor = Vector(self._mouse)

        def side_sign(point: Vector) -> float:
            offset = point - vert0_2d

            return edge_direction.x * offset.y - edge_direction.y * offset.x

        cursor_sign = side_sign(cursor)

        faces = self._visible_faces(edge)
        if view_direction is not None:
            faces.sort(key=lambda face: face.normal.dot(view_direction), reverse=True)
        face_a, face_b = faces[0], faces[1]

        edge_verts = set(edge.verts)
        other_verts = [vert for vert in face_a.verts if vert not in edge_verts]
        if not other_verts:
            return face_a

        local_reference = sum((vert.co for vert in other_verts), Vector((0, 0, 0))) / len(other_verts)
        reference_2d = view3d_utils.location_3d_to_region_2d(region, rv3d, matrix @ local_reference)
        if reference_2d is None:
            return face_a

        return face_a if cursor_sign * side_sign(reference_2d) > 0 else face_b

    def _get_face_under_cursor(self, context: Context, bm: BMesh, bvh: BVHTree, obj: Object) -> BMFace | None:
        region = context.region
        rv3d = context.region_data
        if not region or not rv3d or self._mouse is None:
            return None

        ray_origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, self._mouse)
        ray_direction = view3d_utils.region_2d_to_vector_3d(region, rv3d, self._mouse)

        matrix_inverse = obj.matrix_world.inverted()
        ray_origin_local = matrix_inverse @ ray_origin
        local_ray_direction = (matrix_inverse.to_3x3() @ ray_direction).normalized()

        _, _, index, _ = bvh.ray_cast(ray_origin_local, local_ray_direction)

        if index is None:
            return None

        return bm.faces[index]

    def _get_local_view_direction(self, context: Context, obj: Object) -> Vector | None:
        if not context.region_data:
            return None
        toward_cam = context.region_data.view_matrix.inverted().to_3x3() @ Vector((0.0, 0.0, 1.0))
        toward_cam.normalize()
        local_direction = obj.matrix_world.inverted().to_3x3() @ toward_cam
        local_direction.normalize()

        return local_direction

    def _visible_faces(self, edge: BMEdge) -> list[BMFace]:
        return [face for face in edge.link_faces if not face.hide]

    def _best_aligned_face(self, edge: BMEdge, reference_normal: Vector) -> tuple[BMFace | None, float]:
        best_face = None
        best_dot = -inf

        for face in self._visible_faces(edge):
            dot = face.normal.dot(reference_normal)
            if dot > best_dot:
                best_dot = dot
                best_face = face

        return best_face, best_dot


def register() -> None:
    register_operator(MESH_OT_select_pro_select_edge_boundary)


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_edge_boundary)
