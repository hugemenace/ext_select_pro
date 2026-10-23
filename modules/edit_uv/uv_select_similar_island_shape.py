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

from typing import TYPE_CHECKING
from bpy.types import Context, Event
from bpy.props import FloatProperty, BoolProperty

from .. import native
from ...common import meshes
from ..lib.polling import NATIVE_EDIT_UV
from ...common.operators import OperatorResult
from ...common.polling import poll_with_message
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator
from ...common.uv_selection import active_uv_layer, visible_uv_faces, is_uv_vertex_selected, select_uv_faces


class UV_OT_select_pro_select_similar_island_shape(SelectProOperatorBase):
    bl_idname = "uv.select_pro_select_similar_island_shape"
    bl_label = "Select Similar Island Shape"
    bl_description = """Select UV islands with the same shape as the active island
SHIFT — Use all selected islands instead of just the active island"""

    _properties = {
        "tolerance": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Tolerance",
                "description": "Maximum allowed deviation when comparing island shapes",
                "default": 0.001,
                "min": 0.001,
                "max": 1.0,
            },
        },
        "use_scale": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Use Scale",
                "description": "Only match islands whose size matches the seed's within tolerance",
                "default": False,
            },
        },
        "outline_only": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Outline Only",
                "description": (
                    "Only compare the outer boundary, "
                    "so islands with different faces inside the same outline also match"
                ),
                "default": False,
            },
        },
        "include_mirrored": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Include Mirrored Islands",
                "description": (
                    "Also match islands that are mirror images of the seed, "
                    "which can't be stacked on it without flipping"
                ),
                "default": False,
            },
        },
        "only_active_island": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Island",
                "description": "Only use the island containing the active face as the seed",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        tolerance: float
        use_scale: bool
        outline_only: bool
        include_mirrored: bool
        only_active_island: bool

    def _on_invoke(self, context: Context, event: Event) -> None:
        self.only_active_island = self.invoked_via_double_click or not event.shift

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_UV)

    def execute(self, context: Context) -> OperatorResult:
        assert context.tool_settings is not None
        sync = context.tool_settings.use_uv_select_sync
        objects = []
        faces = []
        loop_verts = []
        loop_uvs = []
        face_loop_offsets = [0]
        face_seeds = []
        vertex_seeds = []
        active_face_index = None
        vert_offset = 0

        assert context.objects_in_mode is not None

        # Faces from every object are passed together, with vertex indices offset so islands never span objects.
        for obj in context.objects_in_mode:
            bm = meshes.edit_bmesh(obj, update_normals=False, ensure_lookup_tables=False)
            uv_layer = active_uv_layer(bm)
            if uv_layer is None:
                continue

            bm.verts.index_update()
            bm.faces.index_update()
            object_index = len(objects)
            objects.append((obj, bm, uv_layer))
            active_face = bm.faces.active if obj == context.object else None

            for face in visible_uv_faces(bm, sync):
                if active_face is not None and face.index == active_face.index:
                    active_face_index = len(faces)
                if sync and face.select:
                    face_seeds.append(len(faces))
                if any(is_uv_vertex_selected(loop, uv_layer, sync) for loop in face.loops):
                    vertex_seeds.append(len(faces))
                for loop in face.loops:
                    loop_verts.append(loop.vert.index + vert_offset)
                    loop_uvs.append(loop[uv_layer].uv[:])
                face_loop_offsets.append(len(loop_verts))
                faces.append((object_index, face))

            vert_offset += len(bm.verts)

        # With sync selection, a selected vertex on a seam also belongs to the island across the seam.
        # So the selected faces are used, and the selected vertices only if no face is selected.
        selected_faces = face_seeds or vertex_seeds

        if not selected_faces:
            self.report({"WARNING"}, "No selected UV islands found")

            return {"FINISHED"}

        # If the active face is not selected, every selected island is used.
        seeds = selected_faces
        if self.only_active_island and active_face_index is not None and active_face_index in selected_faces:
            seeds = [active_face_index]

        island_shape = native.UvIslandShape(loop_verts, loop_uvs, face_loop_offsets)
        matching = island_shape.compute(seeds, self.tolerance, self.use_scale, self.outline_only, self.include_mirrored)

        object_faces = [[] for _ in objects]
        for index in matching:
            object_index, face = faces[index]
            object_faces[object_index].append(face)

        for (obj, bm, uv_layer), matched_faces in zip(objects, object_faces):
            if not matched_faces:
                continue
            select_uv_faces(bm, matched_faces, uv_layer, sync)
            bmesh.update_edit_mesh(meshes.get_object_mesh(obj), loop_triangles=False)

        self._save_pinned_properties(context)

        return {"FINISHED"}


def register() -> None:
    register_operator(UV_OT_select_pro_select_similar_island_shape)


def unregister() -> None:
    unregister_operator(UV_OT_select_pro_select_similar_island_shape)
