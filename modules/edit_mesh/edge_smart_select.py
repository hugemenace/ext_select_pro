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

from bpy.types import Context, Event
from bmesh.types import BMVert, BMEdge

from ...common import meshes
from ..config.edges import MINIMUM_BOUNDARY_ANGLE
from ...common.operators import OperatorResult, run_operator
from ...common.edges import edge_marks, edge_face_angle, other_vert
from ...common.polling import ctx_object, poll_with_message, ACTIVE_EDIT_MESH_EDGES
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator


# A vertex inside a quad grid has four edges.
QUAD_GRID_VALENCE = 4
# An edge is on a quad loop if the loop continues for this many edges past each of its ends.
QUAD_LOOP_REACH = 2


def _find_quad_continuation(edge: BMEdge, vert: BMVert) -> BMEdge | None:
    if len(vert.link_edges) != QUAD_GRID_VALENCE:
        return None

    edge_faces = set(edge.link_faces)
    other_edges = [other_edge for other_edge in vert.link_edges if other_edge is not edge]

    sides = [other_edge for other_edge in other_edges if set(other_edge.link_faces) & edge_faces]
    continuations = [other_edge for other_edge in other_edges if not (set(other_edge.link_faces) & edge_faces)]

    if len(sides) != 2 or len(continuations) != 1:
        return None

    continuation = continuations[0]
    continuation_faces = set(continuation.link_faces)

    if set(sides[0].link_faces) & continuation_faces and set(sides[1].link_faces) & continuation_faces:
        return continuation

    return None


def _is_quad_loop_edge(active_edge: BMEdge) -> bool:
    for start_vert in active_edge.verts:
        edge = active_edge
        vert = start_vert
        for _ in range(QUAD_LOOP_REACH):
            continuation = _find_quad_continuation(edge, vert)
            if continuation is None:
                return False
            vert = other_vert(continuation, vert)
            edge = continuation

    return True


class MESH_OT_select_pro_smart_select_edges(SelectProOperatorBase):
    bl_idname = "mesh.select_pro_smart_select_edges"
    bl_label = "Smart Edge Select (Internal)"
    bl_description = "Select edges using the best operator for the active edge's context"
    bl_options = {"INTERNAL", "MACRO"}

    _properties = {}

    # If the operator is run without `invoke`, as from a script, there is no event, so Shift counts as released.
    _shift = False

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_EDIT_MESH_EDGES)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self._shift = event.shift

        return self.execute(context)

    def execute(self, context: Context) -> OperatorResult:
        bm = meshes.edit_bmesh(ctx_object(context))
        active_edge = meshes.active_edge(bm)

        if not active_edge:
            self.report({"WARNING"}, "No active edge found")

            return {"FINISHED"}

        if edge_marks(bm, active_edge):
            return run_operator(
                "mesh.select_pro_select_connected_similar_edges", "INVOKE_DEFAULT",
                invoked_via_double_click=self.invoked_via_double_click,
            )

        if len(active_edge.link_faces) < 2:
            return run_operator(
                "mesh.select_pro_select_edge_boundary", "INVOKE_DEFAULT",
                invoked_via_double_click=self.invoked_via_double_click,
            )

        if len(active_edge.link_faces) == 2:
            angle = edge_face_angle(active_edge)
            if angle is not None and abs(angle) >= MINIMUM_BOUNDARY_ANGLE:
                return run_operator(
                    "mesh.select_pro_select_edge_boundary", "INVOKE_DEFAULT",
                    invoked_via_double_click=self.invoked_via_double_click,
                )

            if _is_quad_loop_edge(active_edge):
                result = run_operator("mesh.loop_select", "INVOKE_DEFAULT", extend=self._shift)
                bpy.ops.ed.undo_push(message="Select Loop")

                return result

        return run_operator(
            "mesh.select_pro_select_contiguous_edge_path", "INVOKE_DEFAULT",
            invoked_via_double_click=self.invoked_via_double_click,
        )


def register() -> None:
    register_operator(MESH_OT_select_pro_smart_select_edges)


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_smart_select_edges)
