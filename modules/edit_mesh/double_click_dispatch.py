#
#     ▗ ▐▖  ▂▏  ▃▅ ▄▇▛▀▔
#    ▕█▁█▏▟▘▓▌▗▓▀▁ █▙▅▏
#    ▟█▜▓▕█▕█▘▓▘▝▒▏█▒▃▄▖ ▂           ▁  ▂▂▃▅▆▇▛
#    ▟▌▟▌▕█▓▀ ▜▅▆▛ ▀▀▔▔ ▟▓▏  ▅▅   ▄▇█▓▀▐██▛▀▀▔
#    ▔▏▓▘▕▃   ▁▂▂▄▄ ▃  ▗█▛  ▟█▓ ▕██▀▔  ▓█▂▃▖
#   ▗▆▖  ▓█▏▗▇█▒▛▀▔▐█▙ ▟▓▏ ▟█▜█▂▟█▏    ██▀▀▔
#   ███▏▟██▏▟█▒▂▂  ▓██▌█▛▗▆███▒▛▜█▄▂▂▃▃█▙▄▄▄▄▏
#  ▗██▒▓███▏██▓▛▘ ▕█████▌▐█▀▔▐█▙ ▀▜▓▛▀▔▀▀▀▀▔▔
#  ▟█▘██▛▓█▏█▙▂▂▃▃▕██░██▏▝▘  ▕██
#  █▌ ▝▘ ██▏▜▛▛▀▀▔ ▔▔ ▐█▏
#  ▝▏    ▜█▖
#        ▝█▏
#
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import bpy

from math import radians
from bpy.types import Context, Event

from ... import HOST
from ...common.errors import reports_errors
from ..config.double_click import DOUBLE_CLICK_FAILED
from ...common.operators import OperatorResult, run_operator
from ..preferences.preferences import select_pro_preferences
from ...common.polling import poll_with_message, IN_EDIT_MESH_MODE


class MESH_OT_select_pro_double_click(bpy.types.Operator):
    bl_idname = "mesh.select_pro_double_click"
    bl_label = "Edit Mode Double Click Dispatch (Internal)"
    bl_options = {"INTERNAL", "MACRO"}
    bl_description = "Internal dispatch operator for edit mode double click"

    # If the operator is run without `invoke`, as from a script, there is no event, so Shift counts as released.
    _shift = False

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_EDIT_MESH_MODE)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self._shift = event.shift

        return self.execute(context)

    @reports_errors(HOST)
    def execute(self, context: Context) -> OperatorResult:
        assert context.tool_settings is not None
        vertex_mode, edge_mode, face_mode = list(context.tool_settings.mesh_select_mode)

        try:
            if vertex_mode:
                return self._run_edit_mode_vertex_operator(context)
            elif edge_mode:
                return self._run_edit_mode_edge_operator(context)
            elif face_mode:
                return self._run_edit_mode_face_operator(context)

            return {"PASS_THROUGH"}
        except RuntimeError:
            self.report({"WARNING"}, DOUBLE_CLICK_FAILED)

            return {"FINISHED"}

    def _run_edit_mode_vertex_operator(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_edit_mesh_vertex_operator
        match preference:
            case "NOTHING":
                return {"PASS_THROUGH"}
            case "SELECT_VERTICES_BY_PROXIMITY":
                return run_operator(
                    "mesh.select_pro_select_vertices_by_proximity", "INVOKE_DEFAULT", connected_only=False,
                    invoked_via_double_click=True,
                )
            case "SELECT_GROW_SHRINK":
                return run_operator(
                    "mesh.select_pro_select_grow_shrink", "INVOKE_DEFAULT", face_step=True,
                    invoked_via_double_click=True,
                )
            case "SELECT_SIMILAR_ELEMENT":
                return run_operator(
                    "mesh.select_pro_select_similar_element", "INVOKE_DEFAULT", check_connected=2,
                    invoked_via_double_click=True,
                )
            case "SELECT_VERTEX_LOOP":
                result = run_operator("mesh.loop_select", "INVOKE_DEFAULT", extend=self._shift)
                bpy.ops.ed.undo_push(message="Select Loop")

                return result
            case _:
                return {"PASS_THROUGH"}

    def _run_edit_mode_edge_operator(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_edit_mesh_edge_operator
        match preference:
            case "NOTHING":
                return {"PASS_THROUGH"}
            case "SELECT_CONTIGUOUS_EDGE_PATH":
                return run_operator(
                    "mesh.select_pro_select_contiguous_edge_path", "INVOKE_DEFAULT", ignore_marks=True,
                    boundary_angle=radians(180), invoked_via_double_click=True,
                )
            case "SELECT_BOUNDED_EDGE_PATH":
                return run_operator(
                    "mesh.select_pro_select_contiguous_edge_path", "INVOKE_DEFAULT", ignore_marks=False,
                    boundary_angle=radians(30), invoked_via_double_click=True,
                )
            case "SELECT_CONNECTED_SIMILAR_EDGES":
                return run_operator(
                    "mesh.select_pro_select_connected_similar_edges", "INVOKE_DEFAULT", invoked_via_double_click=True,
                )
            case "SELECT_EDGE_BOUNDARY":
                return run_operator(
                    "mesh.select_pro_select_edge_boundary", "INVOKE_DEFAULT", invoked_via_double_click=True,
                )
            case "SELECT_EDGE_STRIP":
                result = run_operator(
                    "mesh.shortest_path_select", edge_mode="SELECT", use_fill=False, use_face_step=True,
                )
                bpy.ops.ed.undo_push(message="Select Shortest Path")

                return result
            case "SELECT_GROW_SHRINK":
                return run_operator(
                    "mesh.select_pro_select_grow_shrink", "INVOKE_DEFAULT", face_step=True,
                    invoked_via_double_click=True,
                )
            case "SMART_EDGE_SELECT":
                return run_operator(
                    "mesh.select_pro_smart_select_edges", "INVOKE_DEFAULT", invoked_via_double_click=True,
                )
            case "SELECT_SIMILAR_ELEMENT":
                return run_operator(
                    "mesh.select_pro_select_similar_element", "INVOKE_DEFAULT", check_connected=2,
                    invoked_via_double_click=True,
                )
            case "SELECT_EDGE_LOOP":
                result = run_operator("mesh.loop_select", "INVOKE_DEFAULT", extend=self._shift)
                bpy.ops.ed.undo_push(message="Select Loop")

                return result
            case _:
                return {"PASS_THROUGH"}

    def _run_edit_mode_face_operator(self, context: Context) -> OperatorResult:
        preference = select_pro_preferences().double_click_edit_mesh_face_operator
        match preference:
            case "NOTHING":
                return {"PASS_THROUGH"}
            case "SELECT_FACE_SURFACE_PREDICTIVE":
                return run_operator(
                    "mesh.select_pro_select_face_surface", "INVOKE_DEFAULT", use_prediction=True,
                    invoked_via_double_click=True,
                )
            case "SELECT_FACE_SURFACE_BOUNDED":
                return run_operator(
                    "mesh.select_pro_select_face_surface", "INVOKE_DEFAULT", use_prediction=False,
                    invoked_via_double_click=True,
                )
            case "SELECT_SIMILAR_FACE_ISLANDS":
                return run_operator(
                    "mesh.select_pro_select_similar_face_islands", "INVOKE_DEFAULT", only_exact_islands=False,
                    invoked_via_double_click=True,
                )
            case "SELECT_LINKED_ISLAND":
                return run_operator(
                    "mesh.select_pro_select_similar_face_islands", "INVOKE_DEFAULT", only_exact_islands=True,
                    invoked_via_double_click=True,
                )
            case "SELECT_GROW_SHRINK":
                return run_operator(
                    "mesh.select_pro_select_grow_shrink", "INVOKE_DEFAULT", face_step=True,
                    invoked_via_double_click=True,
                )
            case "SELECT_FACE_DIRECTION":
                return run_operator(
                    "mesh.select_pro_select_similar_face_direction", "INVOKE_DEFAULT", angle_tolerance=radians(5),
                    connected_only=True, mirror_x=False, mirror_y=False, mirror_z=False, invoked_via_double_click=True,
                )
            case "SELECT_SIMILAR_ELEMENT":
                return run_operator(
                    "mesh.select_pro_select_similar_element", "INVOKE_DEFAULT", check_connected=2,
                    invoked_via_double_click=True,
                )
            case "SELECT_FACE_LOOP":
                result = run_operator("mesh.loop_select", "INVOKE_DEFAULT", extend=self._shift)
                bpy.ops.ed.undo_push(message="Select Loop")

                return result
            case _:
                return {"PASS_THROUGH"}


def register() -> None:
    bpy.utils.register_class(MESH_OT_select_pro_double_click)


def unregister() -> None:
    bpy.utils.unregister_class(MESH_OT_select_pro_double_click)
