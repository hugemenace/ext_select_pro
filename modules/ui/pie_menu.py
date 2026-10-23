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

from bpy.types import Context, UILayout

from ... import HOST
from . import predict_menu
from ..config import operator_table
from ...common.bootstrap import version_string
from ..preferences.preferences import select_pro_preferences
from ..predict.predict_menu_base import draw_predictions_into
from ..predict.simple_menu_base import set_operator_properties
from ...common.polling import (
    get_mode, get_uv_select_mode, select_similar_types, ctx_is_edit_mesh_edge_mode, ctx_is_edit_mesh_face_mode,
)


PIE_SLOTS = 8
MODE_SLOT_PREFIXES = {
    "OBJECT": "pie_object_slot_",
    "EDIT_CURVE": "pie_edit_curve_slot_",
    "EDIT_ARMATURE": "pie_edit_armature_slot_",
    "EDIT_LATTICE": "pie_edit_lattice_slot_",
    "POSE": "pie_pose_slot_",
}


def _slot_properties_for_mode(mode: str, context: Context) -> list[str]:
    if mode == "EDIT_MESH":
        if ctx_is_edit_mesh_face_mode(context):
            prefix = "pie_edit_mesh_face_slot_"
        elif ctx_is_edit_mesh_edge_mode(context):
            prefix = "pie_edit_mesh_edge_slot_"
        else:
            prefix = "pie_edit_mesh_vertex_slot_"

        return [f"{prefix}{index}" for index in range(1, PIE_SLOTS + 1)]

    uv_select_mode = get_uv_select_mode(context)
    if mode == "EDIT_UV" and uv_select_mode is not None:
        prefix = f"pie_edit_uv_{uv_select_mode.lower()}_slot_"

        return [f"{prefix}{index}" for index in range(1, PIE_SLOTS + 1)]

    prefix = MODE_SLOT_PREFIXES.get(mode)
    if prefix is None:
        return ["NONE"] * PIE_SLOTS

    return [f"{prefix}{index}" for index in range(1, PIE_SLOTS + 1)]


def _draw_slot(pie: UILayout, value: str, mode: str, context: Context) -> None:
    if value == "NONE":
        pie.separator()

        return

    if value == "MAIN_MENU":
        pie.operator("wm.call_menu", text="Select Pro", icon="MENU_PANEL").name = "SELECT_PRO_MT_predict"

        return

    if value == "MANAGE_SELECTIONS":
        pie.operator(
            "wm.call_menu", text="Manage Selections", icon="BOOKMARKS",
        ).name = "SELECT_PRO_MT_manage_selections"

        return

    if value == "PREDICT_LIST":
        mode_config = predict_menu.SELECT_PRO_MT_predict.mode_config.get(mode)
        if mode_config is None:
            pie.separator()

            return
        preferences = select_pro_preferences()
        limit = preferences.pie_predict_list_limit
        col = pie.column()
        draw_predictions_into(col, context, mode_config["predictor"], operator_table.OPERATORS.get(mode, {}), limit)

        return

    parts = value.split("__", 1)
    if len(parts) != 2:
        pie.separator()

        return

    category, variant = parts
    mode_operators = operator_table.OPERATORS.get(mode)
    if mode_operators is None:
        pie.separator()

        return

    category_operators = mode_operators.get(category)
    if category_operators is None:
        pie.separator()

        return

    operator_entry = category_operators.get(variant)
    if operator_entry is None:
        pie.separator()

        return

    # Blender raises if `type` is set to a value the select mode does not accept, so that slot is drawn
    # disabled. Disabling a layout disables every button in it, so the slot is drawn in a row of its own.
    types = select_similar_types(context, operator_entry["operator"])
    setting = operator_entry.get("params", {}).get("type")
    if types is not None and setting is not None and setting not in types:
        row = pie.row()
        row.enabled = False
        row.operator(operator_entry["operator"], text=operator_entry["text"], icon=operator_entry["icon"])

        return

    pie.operator_context = "INVOKE_DEFAULT" if operator_entry.get("invoke", False) else "EXEC_DEFAULT"
    operator = pie.operator(operator_entry["operator"], text=operator_entry["text"], icon=operator_entry["icon"])
    set_operator_properties(operator, operator_entry)


class SELECT_PRO_MT_pie(bpy.types.Menu):
    bl_idname = "SELECT_PRO_MT_pie"
    bl_label = f"Select Pro — v{version_string(HOST.metadata)}"

    @classmethod
    def poll(cls, context: Context) -> bool:
        return get_mode(context) in predict_menu.SELECT_PRO_MT_predict.mode_config

    def draw(self, context: Context) -> None:
        assert self.layout is not None
        mode = get_mode(context)
        pie = self.layout.menu_pie()
        preferences = select_pro_preferences()
        slot_properties = _slot_properties_for_mode(mode, context)

        for attribute in slot_properties:
            value = getattr(preferences, attribute, "NONE")
            _draw_slot(pie, value, mode, context)


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_pie)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_pie)
