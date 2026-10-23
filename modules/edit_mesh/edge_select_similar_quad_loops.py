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

from math import radians
from bmesh.types import BMesh
from bpy.types import Context
from typing import TYPE_CHECKING
from bpy.props import FloatProperty, BoolProperty

from .. import native
from ...common import meshes
from ...common.caches import ObjectCache
from ...common.operators import OperatorResult
from ..lib.polling import NATIVE_EDIT_MESH_EDGES
from ...common.polling import ctx_object, poll_with_message
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator


_cache: ObjectCache[native.EdgeSimilarQuadLoops] = ObjectCache()


class MESH_OT_select_pro_select_similar_quad_loops(SelectProOperatorBase):
    bl_idname = "mesh.select_pro_select_similar_quad_loops"
    bl_label = "Select Similar Edge Loops"
    bl_description = "Select edge loops whose face angles and shape match any selected edge loop"

    _properties = {
        "angle_tolerance": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Angle Tolerance",
                "description": "Maximum face angle difference between loops, compared from smallest to largest angle",
                "default": radians(25.0),
                "min": 0.0,
                "max": radians(180.0),
                "subtype": "ANGLE",
            },
        },
        "shape_tolerance": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Shape Tolerance",
                "description": "How much a loop's outline may differ (0% = same shape, 100% = any shape)",
                "default": 5.0,
                "min": 0.0,
                "max": 100.0,
                "subtype": "PERCENTAGE",
            },
        },
        "use_signed_angle": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Use Signed Angle",
                "description": "Distinguish convex from concave edges instead of only comparing angle magnitude",
                "default": False,
            },
        },
        "match_edge_count": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Match Edge Count",
                "description": "Only match loops with the same number of edges as the selected loop",
                "default": False,
            },
        },
    }

    if TYPE_CHECKING:
        angle_tolerance: float
        shape_tolerance: float
        use_signed_angle: bool
        match_edge_count: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH_EDGES)

    def execute(self, context: Context) -> OperatorResult:
        bm = meshes.edit_bmesh(ctx_object(context))
        selected_edges = [edge.index for edge in bm.edges if edge.select and not edge.hide]
        quad_loops = self._get_quad_loops(context, bm)
        matching = quad_loops.compute(
            selected_edges, self.angle_tolerance, self.shape_tolerance / 100.0, self.use_signed_angle,
            self.match_edge_count,
        )

        if matching is None:
            self.report({"WARNING"}, "No complete edge loops selected")

            return {"FINISHED"}

        for index in matching:
            bm.edges[index].select = True

        bm.select_flush_mode()
        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _get_quad_loops(self, context: Context, bm: BMesh) -> native.EdgeSimilarQuadLoops:
        obj_name = ctx_object(context).name

        cached = _cache.get(obj_name)
        if cached is not None:
            return cached

        vert_positions = [[vert.co.x, vert.co.y, vert.co.z] for vert in bm.verts]
        edge_verts = [[edge.verts[0].index, edge.verts[1].index] for edge in bm.edges]
        edge_faces = [[face.index for face in edge.link_faces] for edge in bm.edges]
        vert_edges = [[edge.index for edge in vert.link_edges] for vert in bm.verts]
        edge_angles = [edge.calc_face_angle_signed(0.0) for edge in bm.edges]
        edge_hidden = [edge.hide for edge in bm.edges]

        quad_loops = native.EdgeSimilarQuadLoops(
            vert_positions, edge_verts, edge_faces, vert_edges, edge_angles, edge_hidden,
        )
        _cache.store(obj_name, quad_loops)

        return quad_loops


def register() -> None:
    register_operator(MESH_OT_select_pro_select_similar_quad_loops)
    _cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_similar_quad_loops)
    _cache.unregister()
