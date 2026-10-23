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

from math import pi
from bmesh.types import BMesh
from bpy.types import Context, Event
from typing import TYPE_CHECKING, Any
from bpy.props import BoolProperty, FloatProperty

from .. import native
from ...common import meshes
from ...common.caches import ObjectCache
from ...common.operators import OperatorResult
from ..lib.polling import NATIVE_EDIT_MESH_EDGES
from ...common.polling import ctx_object, poll_with_message
from ...common.edges import selected_edge_groups, group_end_edges, edge_marks
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator


# A boundary angle within this of 180° does not bound the path.
UNBOUNDED_ANGLE_TOLERANCE = 0.001

_cache: ObjectCache[native.ContiguousEdgeMesh] = ObjectCache()


# The path finder only treats exactly 180° as no limit.
def path_boundary_angle(boundary_angle: float) -> float:
    return boundary_angle if boundary_angle < pi - UNBOUNDED_ANGLE_TOLERANCE else pi


class MESH_OT_select_pro_select_contiguous_edge_path(SelectProOperatorBase):
    bl_idname = "mesh.select_pro_select_contiguous_edge_path"
    bl_label = "Select Contiguous Edge Path"
    bl_description = """Select a contiguous edge path based on visual continuity
SHIFT — Use all selected edges as starting points instead of just the active edge"""

    angle_threshold = pi

    _properties = {
        "boundary_angle": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Boundary Angle",
                "description": "The maximum edge-angle cluster the path can traverse through",
                "default": pi,
                "min": 0.0,
                "max": pi,
                "subtype": "ANGLE",
            },
        },
        "ignore_marks": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Ignore Marks",
                "description": "Ignore edge marks (seams, sharps, etc)",
                "default": True,
            },
        },
        "only_active_edge": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Edge",
                "description": "Only select edges connected to the active edge",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        boundary_angle: float
        ignore_marks: bool
        only_active_edge: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH_EDGES)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        base = "Select a contiguous edge path based on visual continuity"
        parts = []

        if not properties.ignore_marks:
            parts.append("stopping at marked edges")
        if path_boundary_angle(properties.boundary_angle) < pi:
            parts.append("bounded by face angle")

        main = (base + ", " + " and ".join(parts)) if parts else base

        return main + "\nSHIFT — Use all selected edges as starting points instead of just the active edge"

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.only_active_edge = self.invoked_via_double_click or not event.shift

    def execute(self, context: Context) -> OperatorResult:
        bm = meshes.edit_bmesh(ctx_object(context))
        active_edge = meshes.active_edge(bm)
        selected_edges = {selected_edge for selected_edge in bm.edges if selected_edge.select}

        if not active_edge:
            self.report({"WARNING"}, "No active edge found")

            return {"FINISHED"}

        base_edges = [active_edge]
        if not self.only_active_edge:
            base_edges = group_end_edges(selected_edge_groups(selected_edges))

        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()

        base_edge_indices = [selected_edge.index for selected_edge in base_edges]
        contiguous_edge_mesh = self._get_contiguous_edge_mesh(context, bm)

        result_indices = contiguous_edge_mesh.find_paths(
            base_edge_indices,
            path_boundary_angle(self.boundary_angle),
            self.ignore_marks,
        )

        result_set = set(result_indices)
        for edge in bm.edges:
            edge.select = edge.select or edge.index in result_set

        self._save_pinned_properties(context)

        bm.select_flush_mode()
        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)

        return {"FINISHED"}

    def _get_contiguous_edge_mesh(self, context: Context, bm: BMesh) -> native.ContiguousEdgeMesh:
        obj_name = ctx_object(context).name

        cached = _cache.get(obj_name)
        if cached is not None:
            return cached

        vert_positions = [vert.co[:] for vert in bm.verts]
        edge_verts = [[edge.verts[0].index, edge.verts[1].index] for edge in bm.edges]
        edge_faces = [[face.index for face in edge.link_faces] for edge in bm.edges]
        face_normals = [face.normal[:] for face in bm.faces]
        face_edges = [[edge.index for edge in face.edges] for face in bm.faces]
        vert_edges = [[edge.index for edge in vert.link_edges] for vert in bm.verts]
        vert_faces = [[face.index for face in vert.link_faces] for vert in bm.verts]
        edge_has_marks = [len(edge_marks(bm, edge)) > 0 for edge in bm.edges]
        edge_hidden = [edge.hide for edge in bm.edges]

        contiguous_edge_mesh = native.ContiguousEdgeMesh(
            vert_positions,
            edge_verts,
            edge_faces,
            face_normals,
            face_edges,
            vert_edges,
            vert_faces,
            edge_has_marks,
            edge_hidden,
        )
        _cache.store(obj_name, contiguous_edge_mesh)

        return contiguous_edge_mesh


def register() -> None:
    register_operator(MESH_OT_select_pro_select_contiguous_edge_path)
    _cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_contiguous_edge_path)
    _cache.unregister()
