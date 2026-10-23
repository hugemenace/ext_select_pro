# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from __future__ import annotations

import bmesh

from typing import TYPE_CHECKING
from bpy.props import FloatProperty
from bpy.types import Context, Event
from bmesh.types import BMVert, BMEdge, BMFace

from .. import native
from ...common import meshes
from ...common.caches import ObjectCache
from ..lib.polling import NATIVE_EDIT_MESH
from ...common.objects import bounds_center
from ...common.operators import OperatorResult
from ..core.modal_radial_base import SelectProRadialModalBase
from ...common.polling import ctx_active_object, poll_with_message
from ..core.operator_base import register_operator, unregister_operator
from ...common.polling import ctx_is_edit_mesh_edge_mode, ctx_is_edit_mesh_face_mode


_cache: ObjectCache[native.ElementPattern] = ObjectCache()


class MESH_OT_select_pro_select_element_pattern(SelectProRadialModalBase):
    bl_idname = "mesh.select_pro_select_element_pattern"
    bl_label = "Select Element Pattern"
    bl_description = "Continue the pattern formed by the selected vertices, edges, or faces across the mesh"

    _properties = {
        "percentage": {
            "type": FloatProperty,
            "pinned": False,
            "ui_display": True,
            "kwargs": {
                "name": "Percentage",
                "description": "How far to continue the pattern (0% = selection only, 100% = as far as it continues)",
                "default": 100.0,
                "min": 0.0,
                "max": 100.0,
                "subtype": "PERCENTAGE",
            },
        },
    }

    if TYPE_CHECKING:
        percentage: float

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH)

    def _on_modal(self, context: Context, event: Event) -> OperatorResult:
        assert context.area is not None
        context.area.tag_redraw()

        if event.type == "MOUSEMOVE":
            self.mouse_region_x = event.mouse_region_x
            self.mouse_region_y = event.mouse_region_y

            current_screen_radius = self._current_screen_radius(event)
            is_slow = self._is_slow(event)
            step_distance = self._step_distance(is_slow)

            if is_slow != self.last_is_slow:
                self.base_screen_radius = current_screen_radius - self.step * step_distance
                self.last_is_slow = is_slow

            desired_step = int((current_screen_radius - self.base_screen_radius) / step_distance)
            desired_step = max(0, min(self.max_step, desired_step))

            if desired_step != self.step:
                self.step = desired_step
                self.percentage = 100.0 * desired_step / self.max_step
                self._update_selection()

        else:
            result = self._handle_confirm_cancel(context, event)
            if result == {"FINISHED"}:
                self.bm.select_history.clear()
            if result:
                return result

        return {"RUNNING_MODAL"}

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if context.space_data is None or context.space_data.type != "VIEW_3D":
            self.report({"WARNING"}, "Active space must be a View3d")

            return {"FINISHED"}

        if not self._initialize_operator(context):
            return {"FINISHED"}

        self._setup_modal_state(context, event)

        self.step = 0
        self.percentage = 0.0

        assert context.window_manager is not None
        context.window_manager.modal_handler_add(self)

        return {"RUNNING_MODAL"}

    def execute(self, context: Context) -> OperatorResult:
        if not self._initialize_operator(context):
            return {"FINISHED"}

        self.step = round(self.percentage / 100.0 * self.max_step)
        self.bm.select_history.clear()
        self._update_selection()

        return {"FINISHED"}

    def _initialize_operator(self, context: Context) -> bool:
        self.obj = ctx_active_object(context)
        self.bm = meshes.edit_bmesh(self.obj)

        self.bm.verts.ensure_lookup_table()
        self.bm.edges.ensure_lookup_table()
        self.bm.faces.ensure_lookup_table()

        if ctx_is_edit_mesh_face_mode(context):
            self.mode = "FACE"
            self.elements = self.bm.faces
            element_type = BMFace
        elif ctx_is_edit_mesh_edge_mode(context):
            self.mode = "EDGE"
            self.elements = self.bm.edges
            element_type = BMEdge
        else:
            self.mode = "VERT"
            self.elements = self.bm.verts
            element_type = BMVert

        # The stubs do not declare iteration over `select_history`, which Blender supports.
        self.order = [
            element.index for element in self.bm.select_history  # pyright: ignore[reportGeneralTypeIssues]
            if isinstance(element, element_type) and element.select and not element.hide
        ]

        if len(self.order) < 2:
            self.report({"WARNING"}, "Click at least two elements in order to define a pattern")

            return False

        # Selected elements that are not in the select history, such as an earlier pattern, stay selected.
        selected = {element.index for element in self.elements if element.select and not element.hide}
        self.background = selected - set(self.order)

        self._compute_steps()

        if self.max_step == 0:
            self.report({"WARNING"}, "No continuation of the selected pattern was found")

            return False

        self.step = 0
        self._previous_selected = {index for index, step in self.steps if step == 0}

        if self.mode == "FACE":
            verts = [vert for index in self.order for vert in self.bm.faces[index].verts]
        elif self.mode == "EDGE":
            verts = [vert for index in self.order for vert in self.bm.edges[index].verts]
        else:
            verts = [self.bm.verts[index] for index in self.order]

        world_matrix = self.obj.matrix_world
        coords = [world_matrix @ vert.co for vert in verts]
        self.selection_center = bounds_center(coords)

        return True

    def _compute_steps(self) -> None:
        self.steps = self._get_pattern().compute(self.order, self.order)
        self.max_step = max(step for _, step in self.steps)

    def _get_pattern(self) -> native.ElementPattern:
        obj_name = self.obj.name
        cached = _cache.get(obj_name, key=self.mode)

        if cached is not None:
            return cached

        bm = self.bm
        vert_positions = [[vert.co.x, vert.co.y, vert.co.z] for vert in bm.verts]
        edge_verts = [[edge.verts[0].index, edge.verts[1].index] for edge in bm.edges]

        if self.mode == "FACE":
            edge_faces = [[face.index for face in edge.link_faces] for edge in bm.edges]
            face_edges = [[edge.index for edge in face.edges] for face in bm.faces]
            face_normals = [[face.normal.x, face.normal.y, face.normal.z] for face in bm.faces]
            face_hidden = [face.hide for face in bm.faces]

            pattern = native.ElementPattern.from_faces(
                vert_positions, edge_verts, edge_faces, face_edges, face_normals, face_hidden,
            )
        else:
            vert_normals = [[vert.normal.x, vert.normal.y, vert.normal.z] for vert in bm.verts]
            vert_edges = [[edge.index for edge in vert.link_edges] for vert in bm.verts]
            vert_face_counts = [len(vert.link_faces) for vert in bm.verts]
            # Each face corner at a vertex: the edge the face leaves it
            # along, the edge it arrives along, and the face's side count.
            vert_corners = [
                [[loop.edge.index, loop.link_loop_prev.edge.index, len(loop.face.verts)] for loop in vert.link_loops]
                for vert in bm.verts
            ]
            vert_hidden = [vert.hide for vert in bm.verts]
            edge_hidden = [edge.hide for edge in bm.edges]

            pattern = native.ElementPattern.from_vertices(
                vert_positions, vert_normals, vert_edges, edge_verts, vert_face_counts, vert_corners, vert_hidden,
                edge_hidden, self.mode == "EDGE",
            )

        _cache.store(obj_name, pattern, key=self.mode)

        return pattern

    def _update_selection(self) -> None:
        selected = {index for index, step in self.steps if step <= self.step}

        for index in self._previous_selected - selected - self.background:
            self.elements[index].select = False
        for index in selected - self._previous_selected:
            self.elements[index].select = True
        self._previous_selected = selected

        if self.mode == "VERT":
            self.bm.select_flush(False)
            self.bm.select_flush(True)
        else:
            self.bm.select_flush_mode()

        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(self.obj), loop_triangles=False)

    def _cancel(self, context: Context) -> None:
        self._cleanup(context)
        self.step = 0
        self._update_selection()


def register() -> None:
    register_operator(MESH_OT_select_pro_select_element_pattern)
    _cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_element_pattern)
    _cache.unregister()
