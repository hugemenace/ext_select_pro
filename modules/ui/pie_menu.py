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
from ...common.polling import get_mode
from ...common.bootstrap import version_string
from ..preferences.preferences import select_pro_preferences
from ..predict.predict_menu_base import draw_predictions_into
from ..predict.simple_menu_base import set_operator_properties


PIE_SLOTS = 8
MODE_SLOT_PREFIXES = {
    "OBJECT": "pie_object_slot_",
}


def _slot_properties_for_mode(mode: str, context: Context) -> list[str]:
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
