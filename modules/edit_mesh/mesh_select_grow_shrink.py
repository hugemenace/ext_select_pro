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
from bpy.props import BoolProperty, IntProperty
from typing import TYPE_CHECKING, Any, NamedTuple

from .. import native
from ...common import meshes
from ...common.edges import other_vert
from ...common.caches import ObjectCache
from ..lib.polling import NATIVE_EDIT_MESH
from ...common.objects import bounds_center
from ...common.operators import OperatorResult
from ..core.modal_radial_base import SelectProRadialModalBase
from ...common.polling import ctx_active_object, poll_with_message
from ..core.operator_base import register_operator, unregister_operator
from ...common.polling import ctx_is_edit_mesh_edge_mode, ctx_is_edit_mesh_face_mode


# The hash of the starting selection, the mode and whether steps go by faces.
_CacheKey = tuple[int, int, bool]


# The steps last taken from a starting selection, so the next step can continue from them.
class _Steps(NamedTuple):
    step_count: int
    selected: list[int]
    frontier: list[int]


_cache: ObjectCache[_Steps] = ObjectCache()

_LOCAL_STEPS = 32


class MESH_OT_select_pro_select_grow_shrink(SelectProRadialModalBase):
    bl_idname = "mesh.select_pro_select_grow_shrink"
    bl_label = "Grow/Shrink Selection"
    bl_description = "Grow or shrink the current vertex, edge, or face selection"

    _properties = {
        "face_step": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "keybind": "F",
            "kwargs": {
                "name": "Face Step",
                "description": "Grow and shrink through face connections instead of edge connections",
                "default": True,
            },
        },
        "step_count": {
            "type": IntProperty,
            "pinned": False,
            "ui_display": True,
            "kwargs": {
                "name": "Steps",
                "description": "Number of steps applied (positive = more, negative = less)",
                "default": 0,
            },
        },
        "avoid_empty_selection": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "keybind": "A",
            "kwargs": {
                "name": "Avoid Empty Selections",
                "description": "Prevent shrinking the selection to zero elements",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        face_step: bool
        step_count: int
        avoid_empty_selection: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.face_step:
            return "Grow or shrink the current selection through face connections"

        return "Grow or shrink the current selection through edge connections"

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
                self.base_screen_radius = current_screen_radius - self.step_count * step_distance
                self.last_requested_steps = self.step_count
                self.last_is_slow = is_slow

            desired_steps = int((current_screen_radius - self.base_screen_radius) / step_distance)

            if desired_steps != self.last_requested_steps:
                self.last_requested_steps = desired_steps
                self.step_count = desired_steps
                self._update_selection(context)

        else:
            if self._keybind_pressed("face_step", event):
                self.face_step = not self.face_step
                self._update_selection(context)

                return {"RUNNING_MODAL"}

            if self._keybind_pressed("avoid_empty_selection", event):
                self.avoid_empty_selection = not self.avoid_empty_selection
                self._update_selection(context)

                return {"RUNNING_MODAL"}

            result = self._handle_confirm_cancel(context, event)
            if result:
                return result

        return {"RUNNING_MODAL"}

    def _has_selection(self, context: Context) -> bool:
        bm = meshes.edit_bmesh(ctx_active_object(context))
        if ctx_is_edit_mesh_face_mode(context):
            return any(face.select for face in bm.faces)
        if ctx_is_edit_mesh_edge_mode(context):
            return any(edge.select for edge in bm.edges)

        return any(vert.select for vert in bm.verts)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if context.space_data is None or context.space_data.type != "VIEW_3D":
            self.report({"WARNING"}, "Active space must be a View3d")

            return {"FINISHED"}

        if not self._has_selection(context):
            self.report({"WARNING"}, "No elements selected")

            return {"FINISHED"}

        self._restore_pinned_properties(context)
        self._initialize_operator(context)
        self._setup_modal_state(context, event)

        self.step_count = 0
        self.last_requested_steps = 0

        assert context.window_manager is not None
        context.window_manager.modal_handler_add(self)

        return {"RUNNING_MODAL"}

    def execute(self, context: Context) -> OperatorResult:
        if not self._has_selection(context):
            self.report({"WARNING"}, "No elements selected")

            return {"FINISHED"}

        self._initialize_operator(context)
        self._update_selection(context)
        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _initialize_operator(self, context: Context) -> None:
        self.obj = ctx_active_object(context)
        self.bm = meshes.edit_bmesh(self.obj)

        self.is_edge_mode = ctx_is_edit_mesh_edge_mode(context)
        self.is_face_mode = ctx_is_edit_mesh_face_mode(context)

        self.initial_verts = frozenset(vert.index for vert in self.bm.verts if vert.select)
        self.initial_edges = frozenset(edge.index for edge in self.bm.edges if edge.select)
        self.initial_faces = frozenset(face.index for face in self.bm.faces if face.select)

        self._initial_verts_hash = hash(self.initial_verts)
        self._initial_edges_hash = hash(self.initial_edges)
        self._initial_faces_hash = hash(self.initial_faces)
        self._mesh_fingerprint = (len(self.bm.verts), len(self.bm.edges), len(self.bm.faces))

        if self.is_face_mode:
            self.initial_active = meshes.active_face(self.bm)
        elif self.is_edge_mode:
            self.initial_active = meshes.active_edge(self.bm)
        else:
            self.initial_active = meshes.active_vertex(self.bm)

        world_matrix = self.obj.matrix_world

        if self.is_face_mode:
            coords = [world_matrix @ vert.co for face in self.bm.faces if face.select for vert in face.verts]
        elif self.is_edge_mode:
            coords = [world_matrix @ vert.co for edge in self.bm.edges if edge.select for vert in edge.verts]
        else:
            coords = [world_matrix @ vert.co for vert in self.bm.verts if vert.select]

        self.selection_center = bounds_center(coords) if coords else None

        self.bm.verts.ensure_lookup_table()
        self.bm.edges.ensure_lookup_table()
        self.bm.faces.ensure_lookup_table()

        self._previous_mode: int | None = None
        self._previous_selected_set: set[int] | None = None
        self._build_local_topology(_LOCAL_STEPS)

    def _build_local_topology(self, max_steps: int) -> None:
        self._local_max_steps = max_steps

        if self.is_face_mode:
            seed_verts = {vert.index for face_index in self.initial_faces for vert in self.bm.faces[face_index].verts}
        elif self.is_edge_mode:
            seed_verts = {vert.index for edge_index in self.initial_edges for vert in self.bm.edges[edge_index].verts}
        else:
            seed_verts = set(self.initial_verts)

        local_verts = set(seed_verts)
        frontier = list(seed_verts)

        for _ in range(max_steps + 1):
            next_frontier: list[int] = []
            for vert_index in frontier:
                vert = self.bm.verts[vert_index]
                for edge in vert.link_edges:
                    other = other_vert(edge, vert)
                    if other.index not in local_verts:
                        local_verts.add(other.index)
                        next_frontier.append(other.index)
                for face in vert.link_faces:
                    for face_vert in face.verts:
                        if face_vert.index not in local_verts:
                            local_verts.add(face_vert.index)
                            next_frontier.append(face_vert.index)
            if not next_frontier:
                break
            frontier = next_frontier

        local_edges: set[int] = set()
        local_faces: set[int] = set()
        for vert_index in local_verts:
            vert = self.bm.verts[vert_index]
            for edge in vert.link_edges:
                if edge.verts[0].index in local_verts and edge.verts[1].index in local_verts:
                    local_edges.add(edge.index)
            for face in vert.link_faces:
                if all(face_vert.index in local_verts for face_vert in face.verts):
                    local_faces.add(face.index)

        vert_local_to_global = sorted(local_verts)
        edge_local_to_global = sorted(local_edges)
        face_local_to_global = sorted(local_faces)

        vert_global_to_local = {
            global_index: local_index for local_index, global_index in enumerate(vert_local_to_global)
        }
        edge_global_to_local = {
            global_index: local_index for local_index, global_index in enumerate(edge_local_to_global)
        }
        face_global_to_local = {
            global_index: local_index for local_index, global_index in enumerate(face_local_to_global)
        }

        self._vert_local_to_global = vert_local_to_global
        self._edge_local_to_global = edge_local_to_global
        self._face_local_to_global = face_local_to_global
        self._vert_global_to_local = vert_global_to_local
        self._edge_global_to_local = edge_global_to_local
        self._face_global_to_local = face_global_to_local

        local_vert_edges = [
            [
                edge_global_to_local[edge.index]
                for edge in self.bm.verts[global_index].link_edges
                if edge.index in edge_global_to_local
            ]
            for global_index in vert_local_to_global
        ]
        local_vert_faces = [
            [
                face_global_to_local[face.index]
                for face in self.bm.verts[global_index].link_faces
                if face.index in face_global_to_local
            ]
            for global_index in vert_local_to_global
        ]
        local_edge_verts = [
            [
                vert_global_to_local[self.bm.edges[global_index].verts[0].index],
                vert_global_to_local[self.bm.edges[global_index].verts[1].index],
            ]
            for global_index in edge_local_to_global
        ]
        local_face_edges = [
            [
                edge_global_to_local[edge.index]
                for edge in self.bm.faces[global_index].edges
                if edge.index in edge_global_to_local
            ]
            for global_index in face_local_to_global
        ]
        local_edge_faces = [
            [
                face_global_to_local[face.index]
                for face in self.bm.edges[global_index].link_faces
                if face.index in face_global_to_local
            ]
            for global_index in edge_local_to_global
        ]
        local_face_verts = [
            [vert_global_to_local[vert.index] for vert in self.bm.faces[global_index].verts]
            for global_index in face_local_to_global
        ]
        local_vert_hidden = [self.bm.verts[global_index].hide for global_index in vert_local_to_global]
        local_edge_hidden = [self.bm.edges[global_index].hide for global_index in edge_local_to_global]
        local_face_hidden = [self.bm.faces[global_index].hide for global_index in face_local_to_global]

        self._topology = native.MeshTopology(
            local_vert_edges, local_vert_faces, local_edge_verts, local_face_edges, local_edge_faces, local_face_verts,
            local_vert_hidden, local_edge_hidden, local_face_hidden,
        )

    def _cache_key(self, mode: int, initial_hash: int) -> _CacheKey:
        return (initial_hash, mode, self.face_step)

    def _restore_initial_selection(self) -> None:
        if self.is_edge_mode and not self.face_step:
            for global_edge in self._edge_local_to_global:
                self.bm.edges[global_edge].select = global_edge in self.initial_edges
        elif self.is_face_mode and not self.face_step:
            for global_face in self._face_local_to_global:
                self.bm.faces[global_face].select = global_face in self.initial_faces
        else:
            for global_vert in self._vert_local_to_global:
                self.bm.verts[global_vert].select = global_vert in self.initial_verts

        self.bm.select_flush(False)
        self.bm.select_flush(True)
        self._previous_mode = None
        self._previous_selected_set = None
        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(self.obj))

    def _update_selection(self, context: Context) -> None:
        if self.step_count == 0:
            self._restore_initial_selection()

            return

        topology = native.MeshTopology
        visual_mode = (
            topology.FACES if self.is_face_mode else topology.EDGES if self.is_edge_mode else topology.VERTICES
        )
        growing = self.step_count > 0
        abs_steps = abs(self.step_count)

        if self.is_edge_mode and not self.face_step:
            initial = list(self.initial_edges)
            mode = topology.EDGES
            initial_hash = self._initial_edges_hash
        elif self.is_face_mode and not self.face_step:
            initial = list(self.initial_faces)
            mode = topology.FACES
            initial_hash = self._initial_faces_hash
        else:
            initial = list(self.initial_verts)
            mode = topology.VERTICES
            initial_hash = self._initial_verts_hash

        if abs_steps >= self._local_max_steps:
            self._build_local_topology(self._local_max_steps * 2)

        if mode == topology.EDGES:
            global_to_local, local_to_global = self._edge_global_to_local, self._edge_local_to_global
        elif mode == topology.FACES:
            global_to_local, local_to_global = self._face_global_to_local, self._face_local_to_global
        else:
            global_to_local, local_to_global = self._vert_global_to_local, self._vert_local_to_global

        initial_local = [global_to_local[index] for index in initial]

        key = self._cache_key(mode, initial_hash)
        base_step = 0
        selected_local = frontier_local = effective = None

        cached = _cache.get(self.obj.name, key=key)

        if cached is not None:
            cached_growing = cached.step_count > 0
            cached_abs_steps = abs(cached.step_count)

            if cached_growing == growing and cached_abs_steps < abs_steps:
                delta = abs_steps - cached_abs_steps
                base_step = cached.step_count
                cached_selected_local = [
                    global_to_local[index] for index in cached.selected if index in global_to_local
                ]
                cached_frontier_local = [
                    global_to_local[index] for index in cached.frontier if index in global_to_local
                ]
                selected_local, frontier_local, effective = self._topology.compute(
                    cached_selected_local, cached_frontier_local, delta, growing,
                    self.face_step, self.avoid_empty_selection, mode, visual_mode,
                )

        if selected_local is None:
            selected_local, frontier_local, effective = self._topology.compute(
                initial_local, [], abs_steps, growing,
                self.face_step, self.avoid_empty_selection, mode, visual_mode,
            )

        assert frontier_local is not None and effective is not None

        actual_effective = base_step + effective
        if abs(actual_effective) < abs_steps:
            self.step_count = actual_effective
            self.last_requested_steps = actual_effective

        selected_indices = [local_to_global[index] for index in selected_local]
        frontier_indices = [local_to_global[index] for index in frontier_local]

        _cache.store(self.obj.name, _Steps(self.step_count, selected_indices, frontier_indices), key=key)

        selected_set = set(selected_indices)
        previous_selected_set = self._previous_selected_set if self._previous_mode == mode else None
        if previous_selected_set is not None:
            if mode == topology.EDGES:
                for global_edge in (previous_selected_set - selected_set):
                    self.bm.edges[global_edge].select = False
                for global_edge in (selected_set - previous_selected_set):
                    self.bm.edges[global_edge].select = True
            elif mode == topology.FACES:
                for global_face in (previous_selected_set - selected_set):
                    self.bm.faces[global_face].select = False
                for global_face in (selected_set - previous_selected_set):
                    self.bm.faces[global_face].select = True
            else:
                for global_vert in (previous_selected_set - selected_set):
                    self.bm.verts[global_vert].select = False
                for global_vert in (selected_set - previous_selected_set):
                    self.bm.verts[global_vert].select = True
        else:
            if mode == topology.EDGES:
                for global_edge in self._edge_local_to_global:
                    self.bm.edges[global_edge].select = global_edge in selected_set
            elif mode == topology.FACES:
                for global_face in self._face_local_to_global:
                    self.bm.faces[global_face].select = global_face in selected_set
            else:
                for global_vert in self._vert_local_to_global:
                    self.bm.verts[global_vert].select = global_vert in selected_set
        self._previous_mode = mode
        self._previous_selected_set = selected_set

        if mode == topology.VERTICES:
            self.bm.select_flush(False)
            self.bm.select_flush(True)
            if self.is_face_mode:
                if growing and previous_selected_set is not None:
                    edges_to_fixup = {}
                    for global_vert in (selected_set - previous_selected_set):
                        for edge in self.bm.verts[global_vert].link_edges:
                            if edge.select and edge.index not in edges_to_fixup:
                                edges_to_fixup[edge.index] = edge
                    for edge in edges_to_fixup.values():
                        visible_faces = [face for face in edge.link_faces if not face.hide]
                        if visible_faces and not any(face.select for face in visible_faces):
                            edge.select = False
                else:
                    for global_edge in self._edge_local_to_global:
                        edge = self.bm.edges[global_edge]
                        if edge.select:
                            visible_faces = [face for face in edge.link_faces if not face.hide]
                            if visible_faces and not any(face.select for face in visible_faces):
                                edge.select = False
        else:
            self.bm.select_flush_mode()
        self._restore_active_element()

        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(self.obj))

    def _restore_active_element(self) -> None:
        if self.initial_active is None:
            return

        if self.is_face_mode:
            is_empty = not any(self.bm.faces[global_face].select for global_face in self._face_local_to_global)
        elif self.is_edge_mode:
            is_empty = not any(self.bm.edges[global_edge].select for global_edge in self._edge_local_to_global)
        else:
            is_empty = not any(self.bm.verts[global_vert].select for global_vert in self._vert_local_to_global)

        if is_empty:
            return

        if self.initial_active.select:
            # The stubs do not declare `in` for `select_history`, which Blender supports.
            if self.initial_active in self.bm.select_history:  # pyright: ignore[reportOperatorIssue]
                self.bm.select_history.remove(self.initial_active)
            self.bm.select_history.add(self.initial_active)

    def _cancel(self, context: Context) -> None:
        self._cleanup(context)
        self._restore_initial_selection()


def register() -> None:
    register_operator(MESH_OT_select_pro_select_grow_shrink)
    _cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_grow_shrink)
    _cache.unregister()
