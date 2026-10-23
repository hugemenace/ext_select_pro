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

from bpy.types import Context, Event
from bmesh.types import BMesh, BMFace
from typing import TYPE_CHECKING, Any
from bpy.props import FloatProperty, IntProperty, BoolProperty

from .. import native
from ...common import meshes
from ...common.caches import ObjectCache
from ...common.operators import OperatorResult
from ..lib.polling import NATIVE_EDIT_MESH_FACES
from ...common.polling import ctx_object, poll_with_message
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator


_cache: ObjectCache[native.FaceIslands] = ObjectCache()


class MESH_OT_select_pro_select_similar_face_islands(SelectProOperatorBase):
    bl_idname = "mesh.select_pro_select_similar_face_islands"
    bl_label = "Select Similar Face Islands"
    bl_description = """Select islands similar to the island containing the active face
SHIFT — Use all selected faces as island candidates instead of just the active face"""

    _properties = {
        "volume_similarity": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Volume Similarity",
                "description": "The bounding box volume",
                "default": 0.0,
                "min": 0.0,
                "max": 100.0,
                "subtype": "PERCENTAGE",
            },
        },
        "max_volume_factor": {
            "type": IntProperty,
            "pinned": True,
            "kwargs": {
                "name": "Maximum Volume Factor",
                "description": (
                    "The maximum factor to consider during similarity checks "
                    "(e.g., 2.0 = maximum 2x bigger or smaller, 0 = no maximum)"
                ),
                "default": 10,
                "min": 0,
                "soft_max": 100,
            },
        },
        "complexity_similarity": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "VEF Similarity",
                "description": "A scalar measure of mesh structural complexity combining vertex, edge, and face counts",
                "default": 100.0,
                "min": 0.0,
                "max": 100.0,
                "subtype": "PERCENTAGE",
            },
        },
        "only_exact_islands": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Only Exact Islands",
                "description": "Only select the mesh islands associated with the active faces",
                "default": False,
            },
        },
        "only_active_face": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Face",
                "description": "Only select islands similar to the island containing the active face",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        volume_similarity: float
        max_volume_factor: int
        complexity_similarity: float
        only_exact_islands: bool
        only_active_face: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH_FACES)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.only_exact_islands:
            main = "Select the mesh island associated with the active face"
        else:
            main = "Select mesh islands similar to the island containing the active face"

        return main + "\nSHIFT — Use all selected faces as island candidates instead of just the active face"

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.only_active_face = self.invoked_via_double_click or not event.shift

    def execute(self, context: Context) -> OperatorResult:
        bm = meshes.edit_bmesh(ctx_object(context))
        active_face = meshes.active_face(bm)

        if not active_face:
            self.report({"WARNING"}, "No active face found")

            return {"FINISHED"}

        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()

        face_islands = self._get_face_islands(context, bm)
        seed_faces = self._get_seed_faces(bm, active_face)

        if not seed_faces:
            self.report({"WARNING"}, "No seed faces found")

            return {"FINISHED"}

        face_indices, edge_indices, vert_indices = face_islands.find_matching(
            seed_faces,
            self.only_exact_islands,
            self.volume_similarity,
            self.max_volume_factor,
            self.complexity_similarity,
        )

        if not face_indices:
            self.report({"WARNING"}, "No matching islands found")

            return {"FINISHED"}

        face_set = set(face_indices)
        edge_set = set(edge_indices)
        vert_set = set(vert_indices)

        for face in bm.faces:
            if face.index in face_set:
                face.select = True
        for edge in bm.edges:
            if edge.index in edge_set:
                edge.select = True
        for vert in bm.verts:
            if vert.index in vert_set:
                vert.select = True

        bm.select_flush_mode()
        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _get_face_islands(self, context: Context, bm: BMesh) -> native.FaceIslands:
        obj_name = ctx_object(context).name

        cached = _cache.get(obj_name)
        if cached is not None:
            return cached

        face_edges = [[edge.index for edge in face.edges] for face in bm.faces]
        edge_faces = [[face.index for face in edge.link_faces] for edge in bm.edges]
        face_verts = [[vert.index for vert in face.verts] for face in bm.faces]
        vert_positions = [[vert.co.x, vert.co.y, vert.co.z] for vert in bm.verts]
        face_hidden = [face.hide for face in bm.faces]
        vert_hidden = [vert.hide for vert in bm.verts]
        edge_hidden = [edge.hide for edge in bm.edges]

        face_islands = native.FaceIslands(
            face_edges, edge_faces, face_verts, vert_positions, face_hidden, vert_hidden, edge_hidden,
        )
        _cache.store(obj_name, face_islands)

        return face_islands

    def _get_seed_faces(self, bm: BMesh, active_face: BMFace) -> list[int]:
        if self.only_active_face:
            return [active_face.index]

        selected_faces = [selected_face for selected_face in bm.faces if selected_face.select]
        candidates: list[int] = []

        for face in selected_faces:
            has_selected_neighbor = any(
                linked_face != face and linked_face.select
                for edge in face.edges
                for linked_face in edge.link_faces
            )
            if not has_selected_neighbor:
                candidates.append(face.index)

        return candidates if candidates else [selected_face.index for selected_face in selected_faces]


def register() -> None:
    register_operator(MESH_OT_select_pro_select_similar_face_islands)
    _cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_similar_face_islands)
    _cache.unregister()
