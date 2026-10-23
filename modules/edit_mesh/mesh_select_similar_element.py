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
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Protocol, TypeVar
from bmesh.types import BMesh, BMVert, BMEdge, BMFace
from bpy.props import FloatProperty, IntProperty, BoolProperty

from .. import native
from ...common import meshes
from ...common.edges import other_vert
from ...common.caches import ObjectCache
from ..lib.polling import NATIVE_EDIT_MESH
from ...common.operators import OperatorResult
from ...common.polling import ctx_object, poll_with_message
from ...common.polling import ctx_is_edit_mesh_edge_mode, ctx_is_edit_mesh_face_mode
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator


CAPPED_RESULTS = (
    "Results may be incomplete: too many possible matches were found. "
    "Try lowering the tolerance or reducing the patch size."
)

Element = TypeVar("Element", BMVert, BMEdge, BMFace)


class _SimilarElement(Protocol):
    def compute(self, seed_index: int, tolerance: float, check_connected: int, use_orientation: bool) -> list[int]: ...

    def compute_patch(
        self, seed_indices: list[int], tolerance: float, check_connected: int, use_orientation: bool,
    ) -> tuple[list[int], bool] | None: ...


_face_cache: ObjectCache[native.FaceSimilarElement] = ObjectCache()
_edge_cache: ObjectCache[native.EdgeSimilarElement] = ObjectCache()
_vert_cache: ObjectCache[native.VertexSimilarElement] = ObjectCache()
_CACHES = (_face_cache, _edge_cache, _vert_cache)


def _linked_faces(face: BMFace) -> Iterable[BMFace]:
    return (linked_face for edge in face.edges for linked_face in edge.link_faces)


def _linked_edges(edge: BMEdge) -> Iterable[BMEdge]:
    return (linked_edge for vert in edge.verts for linked_edge in vert.link_edges)


def _linked_verts(vert: BMVert) -> Iterable[BMVert]:
    return (other_vert(edge, vert) for edge in vert.link_edges)


class MESH_OT_select_pro_select_similar_element(SelectProOperatorBase):
    bl_idname = "mesh.select_pro_select_similar_element"
    bl_label = "Select Similar Element"
    bl_description = """Select elements with the same shape as the active element
SHIFT — Run on all selected components instead of just the active element's component"""

    _properties = {
        "tolerance": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Tolerance",
                "description": "Maximum allowed deviation when comparing elements",
                "default": 0.001,
                "min": 0.001,
                "max": 1.0,
            },
        },
        "check_connected": {
            "type": IntProperty,
            "pinned": True,
            "kwargs": {
                "name": "Check Connected",
                "description": (
                    "How many steps outward to check for similarity "
                    "(0 = off, 1 = immediate neighbours, 2+ = expanding rings)"
                ),
                "default": 2,
                "min": 0,
                "max": 5,
            },
        },
        "use_orientation": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Use Orientation",
                "description": "Only match elements whose average normal direction matches the seed's within tolerance",
                "default": False,
            },
        },
        "only_active_element": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Element",
                "description": "Only use the active element's component as the seed",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        tolerance: float
        check_connected: int
        use_orientation: bool
        only_active_element: bool

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.only_active_element = self.invoked_via_double_click or not event.shift

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH)

    def execute(self, context: Context) -> OperatorResult:
        bm = meshes.edit_bmesh(ctx_object(context))

        if ctx_is_edit_mesh_face_mode(context):
            return self._select_similar(
                context, bm, bm.faces, meshes.active_face(bm), "face", _linked_faces, self._get_face_similar,
            )

        if ctx_is_edit_mesh_edge_mode(context):
            return self._select_similar(
                context, bm, bm.edges, meshes.active_edge(bm), "edge", _linked_edges, self._get_edge_similar,
            )

        return self._select_similar(
            context, bm, bm.verts, meshes.active_vertex(bm), "vertex", _linked_verts, self._get_vertex_similar,
        )

    def _select_similar(
        self,
        context: Context,
        bm: BMesh,
        elements: Iterable[Element],
        active: Element | None,
        element_name: str,
        linked: Callable[[Element], Iterable[Element]],
        get_similar: Callable[[Context, BMesh], _SimilarElement],
    ) -> OperatorResult:
        if active is None:
            self.report({"WARNING"}, f"No active {element_name} found")

            return {"FINISHED"}

        elements = list(elements)
        selected = [element for element in elements if element.select and not element.hide]
        components = [[element.index for element in group] for group in meshes.linked_groups(selected, linked)]
        active_component = next((component for component in components if active.index in component), None)

        if active_component is None:
            seeds = [[active.index]]
        elif self.only_active_element or len(components) <= 1:
            seeds = [active_component]
        else:
            seeds = components

        similar = get_similar(context, bm)
        matching: set[int] = set()
        capped = False

        for seed in seeds:
            if len(seed) == 1:
                matching.update(similar.compute(seed[0], self.tolerance, self.check_connected, self.use_orientation))
            else:
                result = similar.compute_patch(seed, self.tolerance, self.check_connected, self.use_orientation)
                if result is not None:
                    indices, seed_capped = result
                    matching.update(indices)
                    capped = capped or seed_capped

        for element in elements:
            if element.index in matching:
                element.select = True

        bm.select_flush_mode()
        for cache in _CACHES:
            cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)

        if capped:
            self.report({"WARNING"}, CAPPED_RESULTS)

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _get_face_similar(self, context: Context, bm: BMesh) -> native.FaceSimilarElement:
        obj_name = ctx_object(context).name
        cached = _face_cache.get(obj_name)

        if cached is not None:
            return cached

        vert_positions = [[vert.co.x, vert.co.y, vert.co.z] for vert in bm.verts]
        face_verts = [[vert.index for vert in face.verts] for face in bm.faces]
        face_edges = [[edge.index for edge in face.edges] for face in bm.faces]
        edge_faces = [[face.index for face in edge.link_faces] for edge in bm.edges]
        face_normals = [[face.normal.x, face.normal.y, face.normal.z] for face in bm.faces]
        face_hidden = [face.hide for face in bm.faces]

        return _face_cache.store(
            obj_name,
            native.FaceSimilarElement(vert_positions, face_verts, face_edges, edge_faces, face_normals, face_hidden),
        )

    def _get_edge_similar(self, context: Context, bm: BMesh) -> native.EdgeSimilarElement:
        obj_name = ctx_object(context).name
        cached = _edge_cache.get(obj_name)

        if cached is not None:
            return cached

        vert_positions = [[vert.co.x, vert.co.y, vert.co.z] for vert in bm.verts]
        edge_verts = [[edge.verts[0].index, edge.verts[1].index] for edge in bm.edges]
        edge_faces = [[face.index for face in edge.link_faces] for edge in bm.edges]
        vert_edges = [[edge.index for edge in vert.link_edges] for vert in bm.verts]
        edge_dihedrals = [edge.calc_face_angle_signed(0.0) for edge in bm.edges]
        face_normals = [[face.normal.x, face.normal.y, face.normal.z] for face in bm.faces]
        edge_hidden = [edge.hide for edge in bm.edges]

        return _edge_cache.store(
            obj_name,
            native.EdgeSimilarElement(
                vert_positions, edge_verts, edge_faces, vert_edges, edge_dihedrals, face_normals, edge_hidden,
            ),
        )

    def _get_vertex_similar(self, context: Context, bm: BMesh) -> native.VertexSimilarElement:
        obj_name = ctx_object(context).name
        cached = _vert_cache.get(obj_name)

        if cached is not None:
            return cached

        vert_positions = [[vert.co.x, vert.co.y, vert.co.z] for vert in bm.verts]
        vert_normals = [[vert.normal.x, vert.normal.y, vert.normal.z] for vert in bm.verts]
        vert_edges = [[edge.index for edge in vert.link_edges] for vert in bm.verts]
        edge_verts = [[edge.verts[0].index, edge.verts[1].index] for edge in bm.edges]
        edge_dihedrals = [edge.calc_face_angle_signed(0.0) for edge in bm.edges]
        face_verts = [[vert.index for vert in face.verts] for face in bm.faces]
        face_normals = [[face.normal.x, face.normal.y, face.normal.z] for face in bm.faces]
        vert_faces = [[face.index for face in vert.link_faces] for vert in bm.verts]
        vert_hidden = [vert.hide for vert in bm.verts]

        return _vert_cache.store(
            obj_name,
            native.VertexSimilarElement(
                vert_positions, vert_normals, vert_edges, edge_verts, edge_dihedrals, face_verts, face_normals,
                vert_faces, vert_hidden,
            ),
        )


def register() -> None:
    register_operator(MESH_OT_select_pro_select_similar_element)
    for cache in _CACHES:
        cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_similar_element)
    for cache in _CACHES:
        cache.unregister()
