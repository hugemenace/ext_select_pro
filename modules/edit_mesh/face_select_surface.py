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
from bpy.types import Context, Event
from typing import TYPE_CHECKING, Any
from bpy.props import FloatProperty, BoolProperty, EnumProperty

from .. import native
from ...common import meshes
from ...common.caches import ObjectCache
from ...common.operators import OperatorResult
from ..lib.polling import NATIVE_EDIT_MESH_FACES
from ...common.edges import EdgeMark, edge_marks
from ...common.polling import ctx_object, poll_with_message
from ..core.operator_base import SelectProOperatorBase, register_operator, unregister_operator


# The native module reads each edge's marks as one set of bit flags.
_MARK_FLAGS: dict[EdgeMark, int] = {"CREASE": 1, "BEVEL": 2, "SEAM": 4, "SHARP": 8}

_cache: ObjectCache[native.FaceSurface] = ObjectCache()


class MESH_OT_select_pro_select_face_surface(SelectProOperatorBase):
    bl_idname = "mesh.select_pro_select_face_surface"
    bl_label = "Select Face Surface"
    bl_description = """Select surface based on face property similarity
SHIFT — Use all selected faces as starting points instead of just the active face"""

    _properties = {
        "boundary_type": {
            "type": EnumProperty,
            "pinned": True,
            "kwargs": {
                "name": "Boundary Type",
                "description": "Surface-edge boundary type to stop at",
                "items": [
                    ("ANY", "Any", "Any marked edge"),
                    ("CREASE", "Crease", "Edges marked as creases"),
                    ("BEVEL", "Bevel", "Edges with bevel weight"),
                    ("SEAM", "Seam", "Edges marked as seams"),
                    ("SHARP", "Sharp", "Edges marked as sharp"),
                ],
                "default": "ANY",
            },
        },
        "use_prediction": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Use Prediction",
                "description": (
                    "Ignore edge boundary type and use face attributes "
                    "to determine the extent of the surface"
                ),
                "default": False,
            },
        },
        "angle_threshold": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Normal Angle Threshold",
                "description": "Maximum normal angle difference between faces",
                "default": radians(20.0),
                "min": 0.0,
                "max": radians(180.0),
                "subtype": "ANGLE",
            },
        },
        "area_range": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Area Range",
                "description": "Area multiplier range (1.0 = identical, 2.0 = 2x bigger/smaller)",
                "default": 10.0,
                "min": 1.0,
            },
        },
        "perimeter_range": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Perimeter Range",
                "description": "Perimeter multiplier range (1.0 = identical, 2.0 = 2x bigger/smaller)",
                "default": 10.0,
                "min": 1.0,
            },
        },
        "corner_angle_threshold": {
            "type": FloatProperty,
            "pinned": True,
            "kwargs": {
                "name": "Corner Angle Threshold",
                "description": "Maximum average internal corner angle difference",
                "default": radians(65.0),
                "min": 0.0,
                "max": radians(180.0),
                "subtype": "ANGLE",
            },
        },
        "fill_gaps": {
            "type": BoolProperty,
            "pinned": True,
            "kwargs": {
                "name": "Fill Gaps",
                "description": (
                    "After the predictive flood fill, select any unselected faces "
                    "that are surrounded on 2 or more sides by selected faces "
                    "and are within the normal angle threshold"
                ),
                "default": True,
            },
        },
        "only_active_face": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Face",
                "description": "Only select surfaces associated with the active face",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        boundary_type: str
        use_prediction: bool
        angle_threshold: float
        area_range: float
        perimeter_range: float
        corner_angle_threshold: float
        fill_gaps: bool
        only_active_face: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH_FACES)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        boundary_labels = {
            "ANY": "any marked",
            "CREASE": "creased",
            "BEVEL": "bevel weighted",
            "SEAM": "seam",
            "SHARP": "sharp",
        }
        if properties.use_prediction:
            main = "Select surface based on face property similarity using prediction"
        else:
            label = boundary_labels.get(properties.boundary_type, "any marked")
            main = f"Select surface based on face property similarity, stopping at {label} edges"

        return main + "\nSHIFT — Use all selected faces as starting points instead of just the active face"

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

        seed_faces = [active_face.index]
        if not self.only_active_face:
            seed_faces = [face.index for face in bm.faces if face.select]

        face_surface = self._get_face_surface(context, bm)

        if self.use_prediction:
            face_indices = face_surface.flood_fill_predictive(
                seed_faces,
                self.angle_threshold,
                self.area_range,
                self.perimeter_range,
                self.corner_angle_threshold,
            )
            if self.fill_gaps:
                face_indices = face_surface.fill_gaps(face_indices, self.angle_threshold)
        else:
            boundary_flags = sum(flag for mark, flag in _MARK_FLAGS.items() if self.boundary_type in ("ANY", mark))
            face_indices = face_surface.flood_fill_boundary(seed_faces, boundary_flags)

        face_set = set(face_indices)
        for face in bm.faces:
            if face.index in face_set:
                face.select = True

        bm.select_flush_mode()
        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(ctx_object(context)), loop_triangles=False)

        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _get_face_surface(self, context: Context, bm: BMesh) -> native.FaceSurface:
        obj_name = ctx_object(context).name

        cached = _cache.get(obj_name)
        if cached is not None:
            return cached

        face_edges = [[edge.index for edge in face.edges] for face in bm.faces]
        edge_faces = [[face.index for face in edge.link_faces] for edge in bm.edges]
        face_normals = [[face.normal.x, face.normal.y, face.normal.z] for face in bm.faces]
        face_areas = [face.calc_area() for face in bm.faces]
        face_perimeters = [sum(edge.calc_length() for edge in face.edges) for face in bm.faces]
        face_average_corner_angles = [
            sum(loop.calc_angle() for loop in face.loops) / max(len(face.loops), 1)
            for face in bm.faces
        ]

        edge_flags = [sum(_MARK_FLAGS[mark] for mark in edge_marks(bm, edge)) for edge in bm.edges]

        face_hidden = [face.hide for face in bm.faces]

        face_surface = native.FaceSurface(
            face_edges, edge_faces, face_normals, face_areas,
            face_perimeters, face_average_corner_angles, edge_flags, face_hidden,
        )
        _cache.store(obj_name, face_surface)

        return face_surface


def register() -> None:
    register_operator(MESH_OT_select_pro_select_face_surface)
    _cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_face_surface)
    _cache.unregister()
