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
from bpy.props import FloatProperty, BoolProperty

from .. import native
from ...common import meshes
from ...common.caches import ObjectCache
from ...common.objects import bounds_center
from ...common.operators import OperatorResult
from ..lib.polling import NATIVE_EDIT_MESH_FACES
from ..core.modal_radial_base import SelectProRadialModalBase
from ..core.operator_base import register_operator, unregister_operator
from ...common.polling import ctx_active_object, ctx_object, poll_with_message


_cache: ObjectCache[native.FaceDirection] = ObjectCache()


class MESH_OT_select_pro_select_similar_face_direction(SelectProRadialModalBase):
    bl_idname = "mesh.select_pro_select_similar_face_direction"
    bl_label = "Select Similar Faces by Direction"
    bl_description = """Select faces with similar face-normal directions
SHIFT — Use all selected faces as references instead of just the active face
ALT — Enable mirrored selection across all object axes"""

    _properties = {
        "angle_tolerance": {
            "type": FloatProperty,
            "pinned": False,
            "ui_display": True,
            "ui_format": "angle",
            "kwargs": {
                "name": "Angle Tolerance",
                "description": "Maximum angle deviation from reference direction (cone angle)",
                "default": radians(5.0),
                "min": radians(0.1),
                "max": radians(180.0),
                "subtype": "ANGLE",
            },
        },
        "mirror_x": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "ui_condition": lambda self: not self.connected_only,
            "keybind": "X",
            "kwargs": {
                "name": "Mirror X",
                "description": "Also select faces with normals flipped across the object X axis",
                "default": False,
            },
        },
        "mirror_y": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "ui_condition": lambda self: not self.connected_only,
            "keybind": "Y",
            "kwargs": {
                "name": "Mirror Y",
                "description": "Also select faces with normals flipped across the object Y axis",
                "default": False,
            },
        },
        "mirror_z": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "ui_condition": lambda self: not self.connected_only,
            "keybind": "Z",
            "kwargs": {
                "name": "Mirror Z",
                "description": "Also select faces with normals flipped across the object Z axis",
                "default": False,
            },
        },
        "connected_only": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "keybind": "C",
            "kwargs": {
                "name": "Connected Only",
                "description": "Only select faces connected to the active face/s that match the criteria",
                "default": False,
            },
        },
        "only_active_face": {
            "type": BoolProperty,
            "pinned": False,
            "kwargs": {
                "name": "Only Active Face",
                "description": "Only select faces matching the active face",
                "default": True,
            },
        },
    }

    if TYPE_CHECKING:
        angle_tolerance: float
        mirror_x: bool
        mirror_y: bool
        mirror_z: bool
        connected_only: bool
        only_active_face: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *NATIVE_EDIT_MESH_FACES)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        axes = [
            axis for axis,
            enabled in [("X", properties.mirror_x), ("Y", properties.mirror_y), ("Z", properties.mirror_z)] if enabled
        ]
        if axes:
            main = f"Select faces with similar face-normal directions, including mirrored {'/'.join(axes)} axis"
        else:
            main = "Select faces with similar face-normal directions"

        return (main
            + "\nSHIFT — Use all selected faces as references instead of just the active face"
            + "\nALT — Enable mirrored selection across all object axes")

    def draw(self, context: Context) -> None:
        layout = self.layout
        assert layout is not None

        layout.prop(self, "angle_tolerance")
        layout.separator()
        if not self.connected_only:
            row = layout.row(align=True)
            row.label(text="Mirror")
            row.prop(self, "mirror_x", toggle=True, text="X")
            row.prop(self, "mirror_y", toggle=True, text="Y")
            row.prop(self, "mirror_z", toggle=True, text="Z")
        row = layout.row()
        row.separator()
        row = layout.row()
        row.prop(self, "connected_only")
        row = layout.row()
        row.prop(self, "only_active_face")

    def _on_modal(self, context: Context, event: Event) -> OperatorResult:
        assert context.area is not None
        context.area.tag_redraw()

        if event.type == "MOUSEMOVE":
            self.mouse_region_x = event.mouse_region_x
            self.mouse_region_y = event.mouse_region_y

            current_screen_radius = self._current_screen_radius(event)
            is_slow = self._is_slow(event)
            speed = self._speed(is_slow)

            if is_slow != self.last_is_slow:
                self.base_screen_radius = current_screen_radius - (self.angle_tolerance / speed if speed > 0 else 0.0)
                self.last_is_slow = is_slow

            self.angle_tolerance = self._clamp_value(
                "angle_tolerance", (current_screen_radius - self.base_screen_radius) * speed,
            )
            self._update_selection(context)

        else:
            for property_name in ("mirror_x", "mirror_y", "mirror_z", "connected_only"):
                if self._keybind_pressed(property_name, event):
                    setattr(self, property_name, not getattr(self, property_name))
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

        self.only_active_face = self.invoked_via_double_click or not event.shift
        self.mirror_x = event.alt
        self.mirror_y = event.alt
        self.mirror_z = event.alt
        self._restore_pinned_properties(context)

        if not self._initialize_operator(context):
            self.report({"WARNING"}, "No active face found")

            return {"FINISHED"}

        self._setup_modal_state(context, event)

        self.angle_tolerance = 0.0

        assert context.window_manager is not None
        context.window_manager.modal_handler_add(self)

        return {"RUNNING_MODAL"}

    def execute(self, context: Context) -> OperatorResult:
        if not self._initialize_operator(context):
            self.report({"WARNING"}, "No active face found")

            return {"FINISHED"}

        self._update_selection(context)
        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _initialize_operator(self, context: Context) -> bool:
        self.obj = ctx_active_object(context)
        self.bm = meshes.edit_bmesh(self.obj)

        self.bm.verts.ensure_lookup_table()
        self.bm.edges.ensure_lookup_table()
        self.bm.faces.ensure_lookup_table()

        active_face = meshes.active_face(self.bm)
        if not active_face:
            return False

        self.initial_selection = frozenset(face.index for face in self.bm.faces if face.select)

        if self.only_active_face:
            self.seed_indices = [active_face.index]
        else:
            self.seed_indices = [face.index for face in self.bm.faces if face.select]

        world_matrix = self.obj.matrix_world
        seed_faces = [self.bm.faces[index] for index in self.seed_indices]
        coords = [world_matrix @ vert.co for face in seed_faces for vert in face.verts]

        self.selection_center = bounds_center(coords) if coords else None

        self._face_direction = self._get_face_direction(context, self.bm)
        self._current_selected = set(self.initial_selection)

        return True

    def _update_selection(self, context: Context) -> None:
        fd_selected = set(self._face_direction.compute(
            self.seed_indices, self.angle_tolerance,
            self.mirror_x, self.mirror_y, self.mirror_z, self.connected_only
        ))
        new_selected = self.initial_selection | fd_selected

        if new_selected == self._current_selected:
            return

        to_select = new_selected - self._current_selected
        to_deselect = self._current_selected - new_selected

        for index in to_select:
            self.bm.faces[index].select = True
        for index in to_deselect:
            self.bm.faces[index].select = False

        self._current_selected = new_selected

        self.bm.select_flush_mode()
        _cache.lock()
        bmesh.update_edit_mesh(meshes.get_object_mesh(self.obj), loop_triangles=False)

    def _get_face_direction(self, context: Context, bm: BMesh) -> native.FaceDirection:
        obj_name = ctx_object(context).name

        cached = _cache.get(obj_name)
        if cached is not None:
            return cached

        face_normals = [[face.normal.x, face.normal.y, face.normal.z] for face in bm.faces]
        face_edges = [[edge.index for edge in face.edges] for face in bm.faces]
        edge_faces = [[face.index for face in edge.link_faces] for edge in bm.edges]
        face_hidden = [face.hide for face in bm.faces]
        face_direction = native.FaceDirection(face_normals, face_edges, edge_faces, face_hidden)
        _cache.store(obj_name, face_direction)

        return face_direction

    def _cancel(self, context: Context) -> None:
        self._cleanup(context)
        for face in self.bm.faces:
            face.select = face.index in self.initial_selection
        self.bm.select_flush_mode()
        bmesh.update_edit_mesh(meshes.get_object_mesh(self.obj), loop_triangles=False)


def register() -> None:
    register_operator(MESH_OT_select_pro_select_similar_face_direction)
    _cache.register()


def unregister() -> None:
    unregister_operator(MESH_OT_select_pro_select_similar_face_direction)
    _cache.unregister()
