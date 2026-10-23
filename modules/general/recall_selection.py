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
import bmesh

from typing import TypeVar
from bpy.types import Context, Event
from bpy.props import IntProperty, EnumProperty

from ... import HOST
from ...common import meshes
from ...common.errors import report_error
from ..lib.polling import SAVED_SELECTION_MODE
from ...common.operators import OperatorResult
from ...common.lattices import get_object_lattice
from ...common.polling import ctx_active_object, poll_with_message
from ..properties.saved_selections import SelectProSavedSelection, saved_selections, selection_attribute_name
from ...common.bones import get_object_pose, get_object_armature, is_pose_bone_selected, set_pose_bone_selected
from ...common.curves import get_object_curve, control_points, is_control_point_selected, set_control_point_selected


Key = TypeVar("Key")


# Replacing the selection and adding to it only need the saved selection, so those two are done separately.
def _combine(operation: str, current: set[Key], saved: set[Key]) -> set[Key]:
    if operation == "DIFFERENCE":
        return current - saved

    if operation == "DIFFERENCE_REVERSED":
        return saved - current

    return current & saved


class VIEW3D_OT_select_pro_recall_selection(bpy.types.Operator):
    bl_idname = "view3d.select_pro_recall_selection"
    bl_label = "Recall Selection"
    bl_description = """Restore the saved selection
SHIFT — Add to current selection (Union)"""
    bl_options = {"REGISTER", "UNDO"}

    selection_index: IntProperty(
        default=0,
        options={"HIDDEN", "SKIP_SAVE"}
    )

    boolean_operation: EnumProperty(
        name="Boolean",
        items=[
            ("NONE", "None", "Replace current selection with saved"),
            ("UNION", "Union", "Add saved to current selection"),
            ("DIFFERENCE", "Difference", "Current selection minus saved"),
            ("DIFFERENCE_REVERSED", "Difference (Reverse)", "Saved selection minus current"),
            ("INTERSECTION", "Intersection", "Items in both current and saved"),
        ],
        default="NONE",
    )

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SAVED_SELECTION_MODE)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        try:
            self.boolean_operation = "UNION" if event.shift else "NONE"

            return self.execute(context)
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}

    def execute(self, context: Context) -> OperatorResult:
        try:
            mode = context.mode
            collection = saved_selections(context)

            if collection is None:
                return {"CANCELLED"}

            if self.selection_index < 0 or self.selection_index >= len(collection):
                self.report({"WARNING"}, "Saved selection index is out of range")

                return {"CANCELLED"}

            saved = collection[self.selection_index]

            if mode == "OBJECT":
                self._recall_object(context, saved)
            elif mode == "EDIT_MESH":
                if not self._recall_edit_mesh(context, saved):
                    collection.remove(self.selection_index)

                    return {"CANCELLED"}
            elif mode == "EDIT_ARMATURE":
                self._recall_edit_armature(context, saved)
            elif mode == "EDIT_CURVE":
                self._recall_edit_curve(context, saved)
            elif mode == "EDIT_LATTICE":
                self._recall_edit_lattice(context, saved)
            elif mode == "POSE":
                self._recall_pose(context, saved)

            if self.boolean_operation == "NONE":
                self._restore_active(context, saved)

            return {"FINISHED"}
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}

    def _restore_active(self, context: Context, saved: SelectProSavedSelection) -> None:
        if not saved.active_item:
            return

        mode = context.mode

        if mode == "OBJECT":
            assert context.view_layer is not None
            obj = context.view_layer.objects.get(saved.active_item)
            if obj:
                context.view_layer.objects.active = obj
        elif mode == "EDIT_ARMATURE":
            armature = get_object_armature(ctx_active_object(context))
            edit_bone = armature.edit_bones.get(saved.active_item)
            if edit_bone:
                armature.edit_bones.active = edit_bone
        elif mode == "POSE":
            armature = get_object_armature(ctx_active_object(context))
            bone = armature.bones.get(saved.active_item)
            if bone:
                armature.bones.active = bone

    def _recall_object(self, context: Context, saved: SelectProSavedSelection) -> None:
        assert context.view_layer is not None
        saved_names = {item.value for item in saved.items}
        available_count = sum(1 for obj in context.view_layer.objects if obj.name in saved_names)

        if self.boolean_operation in {"NONE", "UNION"}:
            if self.boolean_operation == "NONE":
                bpy.ops.object.select_all(action="DESELECT")
            for obj in context.view_layer.objects:
                if obj.name in saved_names:
                    obj.select_set(True)

        else:
            current_names = {obj.name for obj in context.view_layer.objects if obj.select_get()}
            result = _combine(self.boolean_operation, current_names, saved_names)
            for obj in context.view_layer.objects:
                obj.select_set(obj.name in result)

        if available_count < len(saved_names):
            self.report({"WARNING"}, f"Partial recall: {available_count}/{len(saved_names)} objects available")

    def _recall_edit_mesh(self, context: Context, saved: SelectProSavedSelection) -> bool:
        obj = ctx_active_object(context)
        bm = meshes.edit_bmesh(obj, update_normals=False)

        seq = meshes.select_mode_elements(bm, saved.mesh_select_mode)
        layer = seq.layers.int.get(selection_attribute_name(saved))

        if layer is None:
            self.report({"WARNING"}, "Saved selection attribute not found — the mesh attribute may have been removed")

            return False

        if self.boolean_operation in {"NONE", "UNION"}:
            if self.boolean_operation == "NONE":
                for element in seq:
                    element.select = False

            for element in seq:
                if element[layer]:
                    element.select = True

        else:
            current = {element.index for element in seq if element.select}
            saved_set = {element.index for element in seq if element[layer]}
            result = _combine(self.boolean_operation, current, saved_set)

            for element in seq:
                element.select = element.index in result

        bm.select_flush_mode()
        bmesh.update_edit_mesh(meshes.get_object_mesh(obj), loop_triangles=False)

        return True

    def _recall_edit_armature(self, context: Context, saved: SelectProSavedSelection) -> None:
        edit_bones = get_object_armature(ctx_active_object(context)).edit_bones
        saved_names = {item.value for item in saved.items}
        bone_names = {bone.name for bone in edit_bones}
        available_count = sum(1 for name in saved_names if name in bone_names)

        if self.boolean_operation in {"NONE", "UNION"}:
            if self.boolean_operation == "NONE":
                for bone in edit_bones:
                    bone.select = False
                    bone.select_head = False
                    bone.select_tail = False
            for bone in edit_bones:
                if bone.name in saved_names:
                    bone.select = True
                    bone.select_head = True
                    bone.select_tail = True

        else:
            current_names = {bone.name for bone in edit_bones if bone.select}
            result = _combine(self.boolean_operation, current_names, saved_names)
            for bone in edit_bones:
                selected = bone.name in result
                bone.select = selected
                bone.select_head = selected
                bone.select_tail = selected

        if available_count < len(saved_names):
            self.report({"WARNING"}, f"Partial recall: {available_count}/{len(saved_names)} bones available")

    def _recall_edit_curve(self, context: Context, saved: SelectProSavedSelection) -> None:
        curve = get_object_curve(ctx_active_object(context))
        points = {
            f"{spline_index}:{point_index}": point for spline_index, point_index, point in control_points(curve)
        }
        saved_keys = {item.value for item in saved.items}
        available_count = sum(1 for key in saved_keys if key in points)

        if self.boolean_operation in {"NONE", "UNION"}:
            if self.boolean_operation == "NONE":
                for point in points.values():
                    set_control_point_selected(point, False)
            for key in saved_keys:
                if key in points:
                    set_control_point_selected(points[key], True)

        else:
            current_keys = {key for key, point in points.items() if is_control_point_selected(point)}
            result = _combine(self.boolean_operation, current_keys, saved_keys)

            for key, point in points.items():
                set_control_point_selected(point, key in result)

        if available_count < len(saved_keys):
            self.report({"WARNING"}, f"Partial recall: {available_count}/{len(saved_keys)} points available")

    def _recall_edit_lattice(self, context: Context, saved: SelectProSavedSelection) -> None:
        lattice = get_object_lattice(ctx_active_object(context))
        points = lattice.points
        saved_indices = {int(item.value) for item in saved.items}
        available_count = sum(1 for index in saved_indices if index < len(points))

        if self.boolean_operation in {"NONE", "UNION"}:
            if self.boolean_operation == "NONE":
                for point in points:
                    point.select = False
            for index in saved_indices:
                if index < len(points):
                    points[index].select = True

        else:
            current_indices = {point_index for point_index, point in enumerate(points) if point.select}
            result = _combine(self.boolean_operation, current_indices, saved_indices)
            for point_index, point in enumerate(points):
                point.select = point_index in result

        lattice.update_tag()
        assert context.area is not None
        context.area.tag_redraw()

        if available_count < len(saved_indices):
            self.report({"WARNING"}, f"Partial recall: {available_count}/{len(saved_indices)} points available")

    def _recall_pose(self, context: Context, saved: SelectProSavedSelection) -> None:
        pose = get_object_pose(ctx_active_object(context))
        saved_names = {item.value for item in saved.items}
        bone_names = {bone.name for bone in pose.bones}
        available_count = sum(1 for name in saved_names if name in bone_names)

        if self.boolean_operation in {"NONE", "UNION"}:
            if self.boolean_operation == "NONE":
                for bone in pose.bones:
                    set_pose_bone_selected(bone, False)
            for bone in pose.bones:
                if bone.name in saved_names:
                    set_pose_bone_selected(bone, True)

        else:
            current_names = {bone.name for bone in pose.bones if is_pose_bone_selected(bone)}
            result = _combine(self.boolean_operation, current_names, saved_names)
            for bone in pose.bones:
                set_pose_bone_selected(bone, bone.name in result)

        if available_count < len(saved_names):
            self.report({"WARNING"}, f"Partial recall: {available_count}/{len(saved_names)} bones available")


def register() -> None:
    bpy.utils.register_class(VIEW3D_OT_select_pro_recall_selection)


def unregister() -> None:
    bpy.utils.unregister_class(VIEW3D_OT_select_pro_recall_selection)
