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

from collections.abc import Set
from typing import TYPE_CHECKING
from bpy.props import BoolProperty, IntProperty
from bpy.types import Context, EditBone, Event, PoseBone, bpy_prop_collection

from ...common.objects import bounds_center
from ...common.operators import OperatorResult
from ..core.modal_radial_base import SelectProRadialModalBase
from ..core.operator_base import register_operator, unregister_operator
from ...common.polling import ctx_active_object, ctx_is_pose_mode, poll_with_message, ARMATURE_BONES
from ...common.bones import get_object_pose, get_object_armature, is_pose_bone_selected, set_pose_bone_selected


# A step through the bone hierarchy takes this many times the usual mouse distance.
HIERARCHY_STEP_SCALE = 2


def _use_connect(bone: PoseBone | EditBone) -> bool:
    return bone.bone.use_connect if isinstance(bone, PoseBone) else bone.use_connect


class ARMATURE_OT_select_pro_select_parent_child(SelectProRadialModalBase):
    bl_idname = "armature.select_pro_select_parent_child"
    bl_label = "Parent/Child"
    bl_description = "Walk up or down the bone hierarchy from the current selection"

    _properties = {
        "step_count": {
            "type": IntProperty,
            "pinned": False,
            "ui_display": True,
            "kwargs": {
                "name": "Steps",
                "description": "Number of steps (positive = children, negative = parents)",
                "default": 0,
            },
        },
        "extend_selection": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "keybind": "E",
            "kwargs": {
                "name": "Extend Selection",
                "description": "Select the full chain from the starting bone to the destination",
                "default": False,
            },
        },
        "all_descendants": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "keybind": "A",
            "kwargs": {
                "name": "All Descendants",
                "description": (
                    "Follow all child branches instead of only the first "
                    "(no effect when walking to parents)"
                ),
                "default": False,
            },
        },
        "flip_direction": {
            "type": BoolProperty,
            "pinned": True,
            "ui_display": True,
            "keybind": "F",
            "kwargs": {
                "name": "Flip Direction",
                "description": "Flip the walk direction so positive steps walk to parents instead of children",
                "default": False,
            },
        },
    }

    if TYPE_CHECKING:
        step_count: int
        extend_selection: bool
        all_descendants: bool
        flip_direction: bool

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ARMATURE_BONES)

    def _on_modal(self, context: Context, event: Event) -> OperatorResult:
        assert context.area is not None
        context.area.tag_redraw()

        if event.type == "MOUSEMOVE":
            self.mouse_region_x = event.mouse_region_x
            self.mouse_region_y = event.mouse_region_y

            current_screen_radius = self._current_screen_radius(event)
            is_slow = self._is_slow(event)
            step_distance = self._step_distance(is_slow) * HIERARCHY_STEP_SCALE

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
            if self._keybind_pressed("extend_selection", event):
                self.extend_selection = not self.extend_selection
                self._update_selection(context)

                return {"RUNNING_MODAL"}

            if self._keybind_pressed("all_descendants", event):
                self.all_descendants = not self.all_descendants
                self._update_selection(context)

                return {"RUNNING_MODAL"}

            if self._keybind_pressed("flip_direction", event):
                self.flip_direction = not self.flip_direction
                self._update_selection(context)

                return {"RUNNING_MODAL"}

            result = self._handle_confirm_cancel(context, event)
            if result:
                return result

        return {"RUNNING_MODAL"}

    def _has_selection(self, context: Context) -> bool:
        obj = ctx_active_object(context)

        if self._is_pose_mode:
            return any(is_pose_bone_selected(bone) for bone in get_object_pose(obj).bones)

        return any(bone.select for bone in get_object_armature(obj).edit_bones)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if context.space_data is None or context.space_data.type != "VIEW_3D":
            self.report({"WARNING"}, "Active space must be a View3d")

            return {"FINISHED"}

        self._is_pose_mode = ctx_is_pose_mode(context)

        if not self._has_selection(context):
            self.report({"WARNING"}, "No bones selected")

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
        self._is_pose_mode = ctx_is_pose_mode(context)

        if not self._has_selection(context):
            self.report({"WARNING"}, "No bones selected")

            return {"FINISHED"}

        self._initialize_operator(context)
        self._update_selection(context)
        self._save_pinned_properties(context)

        return {"FINISHED"}

    def _initialize_operator(self, context: Context) -> None:
        self.obj = ctx_active_object(context)
        self.armature = get_object_armature(self.obj)
        selected: list[PoseBone] | list[EditBone]

        if self._is_pose_mode:
            selected = [bone for bone in get_object_pose(self.obj).bones if is_pose_bone_selected(bone)]
        else:
            selected = [bone for bone in self.armature.edit_bones if bone.select]

        self._initial_bone_names = frozenset(bone.name for bone in selected)

        if self._is_pose_mode:
            active = self.armature.bones.active
        else:
            active = self.armature.edit_bones.active

        if active is not None and active.name in self._initial_bone_names:
            self._initial_active_name = active.name
        elif self._initial_bone_names:
            self._initial_active_name = next(iter(sorted(self._initial_bone_names)))
        else:
            self._initial_active_name: str | None = None

        world_matrix = self.obj.matrix_world
        coords = [world_matrix @ bone.head for bone in selected] + [world_matrix @ bone.tail for bone in selected]

        self.selection_center = bounds_center(coords) if coords else None

    def _bones(self) -> bpy_prop_collection[PoseBone] | bpy_prop_collection[EditBone]:
        if self._is_pose_mode:
            return get_object_pose(self.obj).bones

        return self.armature.edit_bones

    def _walk_bone(self, start_name: str, steps: int) -> tuple[set[str], set[str], int]:
        bones = self._bones()

        if start_name not in bones:
            return {start_name}, {start_name}, 0

        start = bones[start_name]
        visited = {start.name}

        if steps < 0:
            current = start
            actual_steps = 0
            for _ in range(abs(steps)):
                if current.parent is None or not _use_connect(current):
                    break
                current = current.parent
                visited.add(current.name)
                actual_steps += 1

            return visited, {current.name}, actual_steps

        if not self.all_descendants:
            current = start
            actual_steps = 0
            for _ in range(steps):
                all_children = list(current.children)
                if not all_children:
                    break
                if len(all_children) == 1:
                    current = all_children[0]
                else:
                    connected = [child_bone for child_bone in all_children if _use_connect(child_bone)]
                    current = connected[0] if connected else all_children[0]
                visited.add(current.name)
                actual_steps += 1

            return visited, {current.name}, actual_steps

        current_frontier = [start]
        saturated: set[str] = set()
        actual_steps = 0

        for step in range(steps):
            next_frontier: list[PoseBone | EditBone] = []
            for bone in current_frontier:
                children = [child_bone for child_bone in bone.children if child_bone.name not in visited]
                if children:
                    for child in children:
                        visited.add(child.name)
                        next_frontier.append(child)
                else:
                    saturated.add(bone.name)
            if not next_frontier:
                break
            current_frontier = next_frontier
            actual_steps = step + 1

        frontier = {frontier_bone.name for frontier_bone in current_frontier} | saturated

        return visited, frontier, actual_steps

    def _chain_endpoint(self, start_name: str | None, steps: int) -> str | None:
        bones = self._bones()

        if start_name is None or start_name not in bones:
            return None

        current = bones[start_name]

        if steps < 0:
            for _ in range(abs(steps)):
                if current.parent is None or not _use_connect(current):
                    break
                current = current.parent
        else:
            for _ in range(steps):
                all_children = list(current.children)
                if not all_children:
                    break
                if len(all_children) == 1:
                    current = all_children[0]
                else:
                    connected = [child for child in all_children if _use_connect(child)]
                    current = connected[0] if connected else all_children[0]

        return current.name

    def _set_active(self, name: str | None) -> None:
        if name is None:
            return

        if self._is_pose_mode:
            bone = self.armature.bones.get(name)
            if bone is not None:
                self.armature.bones.active = bone
        else:
            edit_bone = self.armature.edit_bones.get(name)
            if edit_bone is not None:
                self.armature.edit_bones.active = edit_bone

    def _apply_selection(self, target_names: Set[str]) -> None:
        if self._is_pose_mode:
            for bone in get_object_pose(self.obj).bones:
                set_pose_bone_selected(bone, bone.name in target_names)
        else:
            for bone in self.armature.edit_bones:
                is_selected = bone.name in target_names
                bone.select = is_selected
                bone.select_head = is_selected
                bone.select_tail = is_selected

    def _update_selection(self, context: Context) -> None:
        if self.step_count == 0:
            self._steps_saturated = False
            self._apply_selection(self._initial_bone_names)
            self._set_active(self._initial_active_name)

            return

        effective_steps = -self.step_count if self.flip_direction else self.step_count

        result: set[str] = set()
        effective = 0

        for bone_name in self._initial_bone_names:
            visited, frontier, actual_steps = self._walk_bone(bone_name, effective_steps)
            effective = max(effective, actual_steps)
            if self.extend_selection:
                result.update(visited)
            else:
                result.update(frontier)

        self._steps_saturated = effective < abs(self.step_count)
        if self._steps_saturated:
            sign = 1 if self.step_count > 0 else -1
            self.step_count = sign * effective

        self._apply_selection(result)
        if self.extend_selection:
            self._set_active(self._initial_active_name)
        else:
            self._set_active(self._chain_endpoint(self._initial_active_name, effective_steps))

    def _cancel(self, context: Context) -> None:
        self._cleanup(context)
        self._apply_selection(self._initial_bone_names)
        self._set_active(self._initial_active_name)


def register() -> None:
    register_operator(ARMATURE_OT_select_pro_select_parent_child)


def unregister() -> None:
    unregister_operator(ARMATURE_OT_select_pro_select_parent_child)
