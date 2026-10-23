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

from bpy.types import Context, Event
from bmesh.types import BMesh, BMEdge
from typing import TYPE_CHECKING, Any
from bpy.props import EnumProperty, BoolProperty, FloatProperty

from ...common import meshes
from ...common.operators import OperatorResult
from ...common.polling import ctx_object, poll_with_message, ACTIVE_EDIT_MESH_EDGES
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator
from ...common.edges import (
    EdgeMark, edge_marks, edge_mark_value, selected_edge_groups, group_end_edges, closed_loop_edges,
)


class MESH_OT_select_pro_select_connected_similar_edges(SelectProOperatorBase):
    bl_idname = "mesh.select_pro_select_connected_similar_edges"
    bl_label = "Select Similar Connected Edges"
    bl_description = """Select all connected edges that share a particular mark type
SHIFT — Use all selected edges as starting points instead of just the active edge
ALT — Only select edges which are part of a closed loop"""

    _properties = {
        "property_type": {
            "type": EnumProperty,
            "pinned": True,
            "kwargs": {
                "name": "Property",
                "description": "Edge property to match",
                "items": [
                    ("CREASE", "Crease", "Select edges with same crease value"),
                    ("BEVEL", "Bevel", "Select edges with same bevel weight"),
                    ("SEAM", "Seam", "Select edges marked as seam"),
                    ("SHARP", "Sharp", "Select edges marked as sharp"),
                ],
                "default": "CREASE",
            },
        },
        "auto_detect": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Auto Detect Property",
                "description": "Automatically detect which property to use from the active edge",
                "default": True,
            },
        },
        "only_loops": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Only Loops",
                "description": "Ignore edges which aren't part of a closed loop",
                "default": False,
            },
        },
        "tolerance": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Tolerance",
                "description": "Tolerance for matching float properties (crease/bevel)",
                "default": 0.0001,
                "min": 0.0,
                "max": 1.0,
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
        property_type: EdgeMark
        auto_detect: bool
        only_loops: bool
        tolerance: float
        only_active_edge: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_EDIT_MESH_EDGES)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        property_labels = {
            "CREASE": "crease",
            "BEVEL": "bevel weight",
            "SEAM": "seam",
            "SHARP": "sharp",
        }
        if properties.auto_detect:
            main = "Select all connected edges matching the auto-detected mark type on the active edge"
        else:
            label = property_labels.get(properties.property_type, "marked")
            main = f"Select all connected {label} edges"

        return (main
            + "\nSHIFT — Use all selected edges as starting points instead of just the active edge"
            + "\nALT — Only select edges which are part of a closed loop")

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.only_active_edge = self.invoked_via_double_click or not event.shift
        self.only_loops = event.alt

    def execute(self, context: Context) -> OperatorResult:
        bm = meshes.edit_bmesh(ctx_object(context))

        active_edge = meshes.active_edge(bm)
        if active_edge is None:
            self.report({"INFO"}, "No active edge")

            return {"FINISHED"}

        selected_edges = [selected_edge for selected_edge in bm.edges if selected_edge.select]

        property_to_use = None
        if self.auto_detect:
            property_to_use = self._auto_detect_property(bm, active_edge)
            if not property_to_use:
                self.report({"INFO"}, "Active edge has no detectable property set")

                return {"FINISHED"}

            self.property_type = property_to_use
        else:
            if not self._has_property(bm, active_edge, self.property_type):
                self.report({"INFO"}, f"Active edge has no {self.property_type.lower()} property set")

                return {"FINISHED"}
            property_to_use = self.property_type

        if not active_edge:
            self.report({"WARNING"}, "No active edge found")

            return {"FINISHED"}

        matching_edges: set[BMEdge] = set()
        base_edges = [active_edge]

        if not self.only_active_edge:
            base_edges = group_end_edges(selected_edge_groups(selected_edges))

        for base_edge in base_edges:
            matching_edges.update(self._run_path_detection(bm, base_edge, active_edge))

        for edge in matching_edges:
            edge.select = True

        bm.select_flush_mode()
        bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _has_property(self, bm: BMesh, edge: BMEdge, mark_type: EdgeMark) -> bool:
        return mark_type in edge_marks(bm, edge)

    def _auto_detect_property(self, bm: BMesh, edge: BMEdge) -> EdgeMark | None:
        property_order: list[EdgeMark] = ["SEAM", "SHARP", "CREASE", "BEVEL"]

        for mark_type in property_order:
            if self._has_property(bm, edge, mark_type):
                return mark_type

        return None

    def _edges_match(self, bm: BMesh, edge1: BMEdge, edge2: BMEdge, mark_type: EdgeMark) -> bool:
        if mark_type in ["CREASE", "BEVEL"]:
            val1 = edge_mark_value(bm, edge1, mark_type)
            val2 = edge_mark_value(bm, edge2, mark_type)
            assert val1 is not None and val2 is not None

            return abs(val1 - val2) < self.tolerance
        else:
            val1 = edge_mark_value(bm, edge1, mark_type)
            val2 = edge_mark_value(bm, edge2, mark_type)

            return val1 == val2

    def _run_path_detection(self, bm: BMesh, base_edge: BMEdge, active_edge: BMEdge) -> set[BMEdge]:
        edges_to_process = [base_edge]
        processed_edges: set[BMEdge] = set()
        matching_edges: set[BMEdge] = set()

        while edges_to_process:
            current_edge = edges_to_process.pop()

            if current_edge in processed_edges:
                continue

            processed_edges.add(current_edge)

            if current_edge.hide:
                continue

            if self._edges_match(bm, active_edge, current_edge, self.property_type):
                matching_edges.add(current_edge)

                for vert in current_edge.verts:
                    for connected_edge in vert.link_edges:
                        if connected_edge not in processed_edges:
                            edges_to_process.append(connected_edge)

        if self.only_loops:
            matching_edges = closed_loop_edges(matching_edges)

        return matching_edges


def register() -> None:
    register_operator(MESH_OT_select_pro_select_connected_similar_edges)


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_connected_similar_edges)
