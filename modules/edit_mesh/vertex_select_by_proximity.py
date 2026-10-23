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

from mathutils import Matrix
from bpy.types import Context, Event
from typing import TYPE_CHECKING, Any
from bmesh.types import BMVert, BMEdge
from bpy.props import FloatProperty, BoolProperty

from .. import native
from ...common import meshes
from ...common.edges import other_vert
from ...common.caches import ObjectCache
from ...common.objects import bounds_center
from ...common.operators import OperatorResult
from ..lib.polling import NATIVE_EDIT_MESH_VERTICES
from ..core.modal_radial_base import SelectProRadialModalBase
from ...common.polling import ctx_active_object, poll_with_message
from ..core.operator_base import register_operator, unregister_operator


# For each pixel the mouse moves, the radius changes by the speed times this many average edge lengths.
RADIUS_SPEED_SCALE = 15.0
# The average edge length is taken from the edges within this many steps of the base vertices.
NEIGHBOR_RINGS = 2

# The proximity search is built in world space, so the object's world matrix is kept with it.
_cache: ObjectCache[tuple[native.VertexProximity, Matrix]] = ObjectCache()

_VP_LOCAL_STEPS = 64


class MESH_OT_select_pro_select_vertices_by_proximity(SelectProRadialModalBase):
    bl_idname = "mesh.select_pro_select_vertices_by_proximity"
    bl_label = "Select Vertices by Proximity"
    bl_description = """Select vertices within a proximity radius of the active vertex
SHIFT — Use all selected vertices as starting points instead of just the active vertex"""

    _properties = {
        "radius": {
            "type": FloatProperty,
            "pinned": False,
            "ui_display": True,
            "ui_format": "length",
            "kwargs": {
                "name": "Radius",
                "description": "Selection radius",
                "default": 0.0,
                "min": 0.0,
                "soft_max": 10.0,
                "unit": "LENGTH",
            },
        },
        "connected_only": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "keybind": "C",
            "kwargs": {
                "name": "Only Connected",
                "description": "Select only connected vertices within radius",
                "default": False,
            },
        },
        "only_active_vertex": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Vertex",
                "description": "Only select vertices within proximity of the active vertex",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        radius: float
        connected_only: bool
        only_active_vertex: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH_VERTICES)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.connected_only:
            main = "Select connected vertices within a proximity radius of the active vertex"
        else:
            main = "Select all vertices within a proximity radius of the active vertex"

        return main + "\nSHIFT — Use all selected vertices as starting points instead of just the active vertex"

    def _on_modal(self, context: Context, event: Event) -> OperatorResult:
        assert context.area is not None
        context.area.tag_redraw()

        if event.type == "MOUSEMOVE":
            self.mouse_region_x = event.mouse_region_x
            self.mouse_region_y = event.mouse_region_y

            current_screen_radius = self._current_screen_radius(event)
            is_slow = self._is_slow(event)
            speed = self._speed(is_slow) * self.neighbor_scale * RADIUS_SPEED_SCALE

            if is_slow != self.last_is_slow:
                self.base_screen_radius = current_screen_radius - (self.radius / speed if speed > 0 else 0.0)
                self.last_is_slow = is_slow

            self.radius = self._clamp_value("radius", (current_screen_radius - self.base_screen_radius) * speed)
            self._update_selection(context)

        else:
            if self._keybind_pressed("connected_only", event):
                self.connected_only = not self.connected_only
                self._update_selection(context)

                return {"RUNNING_MODAL"}

            result = self._handle_confirm_cancel(context, event)
            if result:
                return result

        return {"RUNNING_MODAL"}

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if context.space_data is None or context.space_data.type != "VIEW_3D":
            self.report({"WARNING"}, "Active space must be a View3d")

            return {"FINISHED"}

        self.only_active_vertex = self.invoked_via_double_click or not event.shift
        self._restore_pinned_properties(context)

        if not self._initialize_operator(context):
            self.report({"WARNING"}, "No active vertex found")

            return {"FINISHED"}

        self._setup_modal_state(context, event)

        self.radius = 0.0

        assert context.window_manager is not None
        context.window_manager.modal_handler_add(self)

        return {"RUNNING_MODAL"}

    def execute(self, context: Context) -> OperatorResult:
        if not self._initialize_operator(context):
            self.report({"WARNING"}, "No active vertex found")

            return {"FINISHED"}

        self._update_selection(context)
        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _initialize_operator(self, context: Context) -> bool:
        self.obj = ctx_active_object(context)
        self.bm = meshes.edit_bmesh(self.obj)
        self.origin_vert = meshes.active_vertex(self.bm)

        if not self.origin_vert:
            return False

        self.world_matrix = self.obj.matrix_world
        self.initial_selection = {vert.index for vert in self.bm.verts if vert.select}

        if self.only_active_vertex:
            base_verts = [self.origin_vert]
        else:
            base_verts = [vert for vert in self.bm.verts if vert.select]

        if not base_verts:
            return False

        self.base_indices = [vert.index for vert in base_verts]

        self.selection_center = bounds_center([self.world_matrix @ vert.co for vert in base_verts])

        self.bm.verts.ensure_lookup_table()
        self._previous_proximity_global = set()
        self.neighbor_scale = self._compute_neighbor_scale(base_verts)
        self._build_local_topology(_VP_LOCAL_STEPS)
        self._proximity = self._get_vertex_proximity(context)

        # The base positions must be in the same world space as the proximity search. If the search is cached,
        # `_get_vertex_proximity` sets `world_matrix` to the matrix it was built with, so this comes after that call.
        self.base_coords = [(self.world_matrix @ vert.co)[:] for vert in base_verts]

        return True

    def _compute_neighbor_scale(self, base_verts: list[BMVert]) -> float:
        edges_seen: set[BMEdge] = set()
        frontier = set(base_verts)

        for _ in range(NEIGHBOR_RINGS):
            next_frontier: set[BMVert] = set()
            for vert in frontier:
                for edge in vert.link_edges:
                    edges_seen.add(edge)
                    next_frontier.add(other_vert(edge, vert))
            frontier = next_frontier

        if not edges_seen:
            return 1.0

        total = sum(
            (self.world_matrix @ edge.verts[0].co - self.world_matrix @ edge.verts[1].co).length for edge in edges_seen
        )

        return total / len(edges_seen)

    def _build_local_topology(self, max_steps: int) -> None:
        self._local_max_steps = max_steps

        seed_verts = set(self.initial_selection)
        seed_verts.update(self.base_indices)

        local_verts = set(seed_verts)
        frontier = list(seed_verts)

        for _ in range(max_steps + 1):
            next_frontier = []
            for vert_index in frontier:
                vert = self.bm.verts[vert_index]
                for edge in vert.link_edges:
                    other = other_vert(edge, vert)
                    if other.index not in local_verts:
                        local_verts.add(other.index)
                        next_frontier.append(other.index)
            if not next_frontier:
                break
            frontier = next_frontier

        self._vert_local_to_global = sorted(local_verts)

    def _get_vertex_proximity(self, context: Context) -> native.VertexProximity:
        obj_name = self.obj.name
        cached = _cache.get(obj_name)

        if cached is not None:
            proximity, self.world_matrix = cached

            return proximity

        vert_coords = [(self.world_matrix @ vert.co)[:] for vert in self.bm.verts]
        vert_neighbors = [[other_vert(edge, vert).index for edge in vert.link_edges] for vert in self.bm.verts]
        vert_hidden = [vert.hide for vert in self.bm.verts]
        proximity = native.VertexProximity(vert_coords, vert_neighbors, vert_hidden)
        _cache.store(obj_name, (proximity, self.world_matrix.copy()))

        return proximity

    def _update_selection(self, context: Context) -> None:
        for global_index in self._previous_proximity_global:
            self.bm.verts[global_index].select = global_index in self.initial_selection
        for global_index in self._vert_local_to_global:
            self.bm.verts[global_index].select = global_index in self.initial_selection

        if self.radius > 0:
            selected = set(
                self._proximity.compute(self.base_indices, self.base_coords, self.radius, self.connected_only),
            )
            for global_index in selected:
                self.bm.verts[global_index].select = True
            self._previous_proximity_global = selected

            self.bm.select_flush_mode()
        else:
            self._previous_proximity_global = set()

        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(self.obj))

    def _cancel(self, context: Context) -> None:
        self._cleanup(context)
        for global_index in self._previous_proximity_global:
            self.bm.verts[global_index].select = global_index in self.initial_selection
        for global_index in self._vert_local_to_global:
            self.bm.verts[global_index].select = global_index in self.initial_selection
        self.bm.select_flush_mode()
        bmesh.update_edit_mesh(meshes.get_object_mesh(self.obj))


def register() -> None:
    register_operator(MESH_OT_select_pro_select_vertices_by_proximity)
    _cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_vertices_by_proximity)
    _cache.unregister()
