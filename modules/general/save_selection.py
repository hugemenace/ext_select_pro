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
import time
import bmesh

from bpy.props import StringProperty
from bpy.types import Context, Event

from ... import HOST
from ...common import meshes
from ...common.errors import report_error
from ..lib.polling import SAVED_SELECTIONS
from ...common.operators import OperatorResult
from ...common.lattices import get_object_lattice
from ..properties.saved_selections import saved_selections, selection_attribute_name
from ...common.bones import get_object_pose, get_object_armature, is_pose_bone_selected
from ...common.curves import get_object_curve, control_points, is_control_point_selected
from ...common.polling import ctx_active_object, poll_with_message, get_mesh_select_mode


# The singular and plural names of what a selection holds, by mode, or by mesh select mode in edit mesh mode.
ITEM_NAMES = {
    "OBJECT": ("Object", "Objects"),
    "VERTEX": ("Vertex", "Vertices"),
    "EDGE": ("Edge", "Edges"),
    "FACE": ("Face", "Faces"),
    "EDIT_ARMATURE": ("Bone", "Bones"),
    "EDIT_CURVE": ("Point", "Points"),
    "EDIT_LATTICE": ("Point", "Points"),
    "POSE": ("Bone", "Bones"),
}


def _get_default_name(context: Context) -> str:
    names = ITEM_NAMES.get(get_mesh_select_mode(context) if context.mode == "EDIT_MESH" else context.mode)

    if names is None:
        return "Selection"

    count = len(_collect_items(context))
    singular, plural = names

    return f"Selection ({count} {singular if count == 1 else plural})"


def _collect_items(context: Context) -> list[str]:
    mode = context.mode

    if mode == "OBJECT":
        return [obj.name for obj in context.selected_objects]

    if mode == "EDIT_MESH":
        bm = meshes.edit_bmesh(ctx_active_object(context), update_normals=False, ensure_lookup_tables=False)
        elements = meshes.select_mode_elements(bm, get_mesh_select_mode(context))

        return [str(element.index) for element in elements if element.select]

    if mode == "EDIT_ARMATURE":
        return [bone.name for bone in get_object_armature(ctx_active_object(context)).edit_bones if bone.select]

    if mode == "EDIT_CURVE":
        return [
            f"{spline_index}:{point_index}"
            for spline_index, point_index, point in control_points(get_object_curve(ctx_active_object(context)))
            if is_control_point_selected(point)
        ]

    if mode == "EDIT_LATTICE":
        points = get_object_lattice(ctx_active_object(context)).points

        return [str(index) for index, point in enumerate(points) if point.select]

    if mode == "POSE":
        return [bone.name for bone in get_object_pose(ctx_active_object(context)).bones if is_pose_bone_selected(bone)]

    return []


def _get_active_item(context: Context) -> str:
    mode = context.mode

    if mode == "OBJECT":
        active = context.active_object
        if active and active in context.selected_objects:
            return active.name
    elif mode == "EDIT_MESH":
        bm = meshes.edit_bmesh(ctx_active_object(context), update_normals=False, ensure_lookup_tables=False)
        active_element = {
            "VERTEX": meshes.active_vertex, "EDGE": meshes.active_edge, "FACE": meshes.active_face,
        }[get_mesh_select_mode(context)]
        active = active_element(bm)

        if active is not None:
            return str(active.index)
    elif mode == "EDIT_ARMATURE":
        active = get_object_armature(ctx_active_object(context)).edit_bones.active
        if active:
            return active.name
    elif mode == "POSE":
        active = context.active_pose_bone
        if active:
            return active.name

    return ""


# The message names what is missing in the current mode, so the check and the message share this
# function. The empty message is for any other mode, which the saved selection checks rule out first.
def _missing_selection(context: Context) -> str | None:
    if context.mode == "OBJECT":
        return None if context.selected_objects else "No objects selected"

    active = ctx_active_object(context)

    if context.mode == "EDIT_MESH":
        mesh = meshes.get_object_mesh(active)
        select_mode = get_mesh_select_mode(context)
        if select_mode == "VERTEX":
            return None if mesh.total_vert_sel > 0 else "No vertices selected"
        if select_mode == "EDGE":
            return None if mesh.total_edge_sel > 0 else "No edges selected"

        return None if mesh.total_face_sel > 0 else "No faces selected"

    if context.mode == "EDIT_ARMATURE":
        return None if any(bone.select for bone in get_object_armature(active).edit_bones) else "No bones selected"

    if context.mode == "EDIT_CURVE":
        points = control_points(get_object_curve(active))

        return None if any(is_control_point_selected(point) for *_, point in points) else "No points selected"

    if context.mode == "EDIT_LATTICE":
        return None if any(point.select for point in get_object_lattice(active).points) else "No points selected"

    if context.mode == "POSE":
        pose_bones = get_object_pose(active).bones

        return None if any(is_pose_bone_selected(bone) for bone in pose_bones) else "No bones selected"

    return ""


def _has_selection(context: Context) -> bool:
    return _missing_selection(context) is None


def _no_selection_message(context: Context) -> str:
    return _missing_selection(context) or ""


class VIEW3D_OT_select_pro_save_selection(bpy.types.Operator):
    bl_idname = "view3d.select_pro_save_selection"
    bl_label = "Save Current Selection"
    bl_description = "Save the current selection"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(
        name="Name",
        default=""
    )

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SAVED_SELECTIONS, (_has_selection, _no_selection_message))

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        try:
            self.name = _get_default_name(context)

            assert context.window_manager is not None

            return context.window_manager.invoke_props_dialog(self)
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}

    def draw(self, context: Context) -> None:
        assert self.layout is not None
        self.layout.prop(self, "name")

    def execute(self, context: Context) -> OperatorResult:
        try:
            mode = context.mode
            collection = saved_selections(context)
            assert collection is not None

            saved = collection.add()
            saved.name = self.name.strip() or _get_default_name(context)
            saved.mode = mode
            saved.mesh_select_mode = get_mesh_select_mode(context) if mode == "EDIT_MESH" else ""
            saved.timestamp = int(time.time())

            if mode == "EDIT_MESH":
                saved.slot_id = max((other.slot_id for other in collection if other != saved), default=0) + 1

                obj = ctx_active_object(context)
                bm = meshes.edit_bmesh(obj, update_normals=False, ensure_lookup_tables=False)
                elements = meshes.select_mode_elements(bm, saved.mesh_select_mode)
                layer = elements.layers.int.new(selection_attribute_name(saved))

                for element in elements:
                    element[layer] = 1 if element.select else 0

                bmesh.update_edit_mesh(meshes.get_object_mesh(obj), loop_triangles=False)
            else:
                saved.active_item = _get_active_item(context)

                for value in _collect_items(context):
                    item = saved.items.add()
                    item.value = value

            return {"FINISHED"}
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}


def register() -> None:
    bpy.utils.register_class(VIEW3D_OT_select_pro_save_selection)


def unregister() -> None:
    bpy.utils.unregister_class(VIEW3D_OT_select_pro_save_selection)
