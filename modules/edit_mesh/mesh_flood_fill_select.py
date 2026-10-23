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

from bpy.types import Context
from bmesh.types import BMesh, BMVert, BMEdge, BMFace

from ...common import meshes
from ...common.edges import other_vert
from ...common.operators import OperatorResult
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator
from ...common.polling import (
    ctx_object, poll_with_message, ctx_is_edit_mesh_edge_mode, ctx_is_edit_mesh_face_mode, ACTIVE_EDIT_MESH,
)


class MESH_OT_select_pro_select_flood_fill(SelectProOperatorBase):
    bl_idname = "mesh.select_pro_select_flood_fill"
    bl_label = "Flood Fill Select"
    bl_description = "Flood-fill select connected elements, stopping at pre-existing selections"

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_EDIT_MESH)

    def execute(self, context: Context) -> OperatorResult:
        bm = meshes.edit_bmesh(ctx_object(context))

        if ctx_is_edit_mesh_face_mode(context):
            self._flood_fill_faces(bm)
        elif ctx_is_edit_mesh_edge_mode(context):
            self._flood_fill_edges(bm)
        else:
            self._flood_fill_verts(bm)

        bm.select_flush_mode()
        bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)

        return {"FINISHED"}

    def _flood_fill_verts(self, bm: BMesh) -> None:
        active = meshes.active_vertex(bm)
        if not active:
            self.report({"WARNING"}, "No active vertex found")

            return

        barriers = {vert.index for vert in bm.verts if vert.select and vert.index != active.index}
        visited = {active.index}
        queue = [active]

        while queue:
            next_queue: list[BMVert] = []
            for vert in queue:
                for edge in vert.link_edges:
                    if edge.hide:
                        continue
                    other = other_vert(edge, vert)
                    if other.hide or other.index in visited or other.index in barriers:
                        continue
                    visited.add(other.index)
                    next_queue.append(other)
            queue = next_queue

        for vert in bm.verts:
            if vert.index in visited:
                vert.select = True

    def _flood_fill_edges(self, bm: BMesh) -> None:
        active = meshes.active_edge(bm)
        if not active:
            self.report({"WARNING"}, "No active edge found")

            return

        barriers = {edge.index for edge in bm.edges if edge.select and edge.index != active.index}
        barrier_verts = {vert.index for edge in bm.edges if edge.index in barriers for vert in edge.verts}
        visited = {active.index}
        queue = [active]

        while queue:
            next_queue: list[BMEdge] = []
            for edge in queue:
                for vert in edge.verts:
                    if vert.index in barrier_verts:
                        continue
                    for linked_edge in vert.link_edges:
                        if linked_edge.hide or linked_edge.index in visited or linked_edge.index in barriers:
                            continue
                        visited.add(linked_edge.index)
                        next_queue.append(linked_edge)
            queue = next_queue

        for edge in bm.edges:
            if edge.index in visited:
                edge.select = True

    def _flood_fill_faces(self, bm: BMesh) -> None:
        active = meshes.active_face(bm)
        if not active:
            self.report({"WARNING"}, "No active face found")

            return

        face_barriers = {face.index for face in bm.faces if face.select and face.index != active.index}
        edge_barriers = {edge.index for edge in bm.edges if edge.select}

        visited_faces = {active.index}
        queue = [active]

        while queue:
            next_queue: list[BMFace] = []
            for face in queue:
                for edge in face.edges:
                    if edge.hide:
                        continue
                    for linked_face in edge.link_faces:
                        if linked_face.hide or linked_face.index in visited_faces or linked_face.index in face_barriers:
                            continue
                        visited_faces.add(linked_face.index)
                        next_queue.append(linked_face)
            queue = next_queue

        for face in bm.faces:
            if face.index in visited_faces:
                face.select = True

        # Wire edges have no faces for the fill to cross, so the wire
        # edges connected to the filled faces are followed separately.
        wire_visited: set[int] = set()
        wire_queue: list[BMEdge] = []

        for face_index in visited_faces:
            for vert in bm.faces[face_index].verts:
                for edge in vert.link_edges:
                    if edge.hide or edge.index in wire_visited or edge.index in edge_barriers:
                        continue
                    if not edge.link_faces:
                        wire_visited.add(edge.index)
                        wire_queue.append(edge)

        while wire_queue:
            next_wire_queue: list[BMEdge] = []
            for edge in wire_queue:
                for vert in edge.verts:
                    for linked_edge in vert.link_edges:
                        if linked_edge.hide or linked_edge.index in wire_visited or linked_edge.index in edge_barriers:
                            continue
                        if not linked_edge.link_faces:
                            wire_visited.add(linked_edge.index)
                            next_wire_queue.append(linked_edge)
            wire_queue = next_wire_queue

        for edge in bm.edges:
            if edge.index in wire_visited:
                edge.select = True


def register() -> None:
    register_operator(MESH_OT_select_pro_select_flood_fill)


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_flood_fill)
