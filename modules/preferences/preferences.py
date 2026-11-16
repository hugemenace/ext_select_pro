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


from typing import Any
from bpy.types import Context, AddonPreferences
from bpy.props import BoolProperty, EnumProperty

from ... import HOST
from .tabs import TABS
from ...common import ui, keymaps
from ...common.host import package
from ..config import operator_table
from ..config import menu as menu_config
from ...common import predict_preferences
from ..config import modal as modal_config
from ..config import pie_menu as pie_config
from ...common.preferences import get_preferences
from ..config import interface as interface_config
from ...common.polling import SELECT_SIMILAR_TYPES
from ...common.predict_tables import OperatorEntry
from ..config import predictions as prediction_config
from ...common.preference_store import PreferenceStore
from ...common.usage_stats import UsageStatsPreferences
from ..config import double_click as double_click_config
from ...common.preferences import amount_property, choice_property, limit_property, toggle_property


# `mesh.select_similar` and `uv.select_similar` only accept some `type` values in each select
# mode, so a pie for one select mode only offers the entries that set one of those values.
def _works_in_select_mode(operator_entry: OperatorEntry, select_mode: str | None) -> bool:
    types = SELECT_SIMILAR_TYPES.get(operator_entry["operator"])

    if types is None or select_mode is None or "type" not in operator_entry["params"]:
        return True

    return operator_entry["params"]["type"] in types[select_mode]


def _build_pie_slot_items(mode_key: str, select_mode: str | None = None) -> list[tuple[str, str, str]]:
    pinned = [
        ("NONE", "Empty", "Leave this slot empty"),
        ("MAIN_MENU", "Select Pro Menu", "Open the main Select Pro prediction menu"),
        ("MANAGE_SELECTIONS", "Manage Selections", "Open the Manage Selections menu"),
        ("PREDICT_LIST", "Predictions List", "Show predicted operators inline in the pie slot"),
    ]

    operator_items: list[tuple[str, str, str]] = []
    for category, variants in operator_table.OPERATORS[mode_key].items():
        for variant, operator_entry in variants.items():
            if operator_entry is None or not operator_entry.get("pie_menu_option", True):
                continue

            if not _works_in_select_mode(operator_entry, select_mode):
                continue
            text = operator_entry.get("prediction_text", operator_entry["text"])
            operator_items.append((f"{category}__{variant}", text, operator_entry["operator"]))

    operator_items.sort(key=lambda item: item[1])

    return pinned + operator_items


PIE_SLOT_ITEMS = {mode.prefix: _build_pie_slot_items(mode.mode, mode.select_mode) for mode in pie_config.MODES}


def _keymaps_update(self: AddonPreferences, context: Context) -> None:
    keymaps.refresh()


class SelectProPreferences(UsageStatsPreferences, AddonPreferences):
    bl_idname = package()

    tab: ui.tab_property(TABS)

    enable_predictions: toggle_property(predict_preferences.ENABLED)
    enable_auto_prediction_threshold: toggle_property(predict_preferences.AUTOMATIC_SKIPPING)
    auto_prediction_max_time: limit_property(predict_preferences.MAX_TIME)
    show_predictions_skipped_notice: toggle_property(prediction_config.SKIPPED_NOTICE)
    force_mode_submenu_expansion_on_predictions_skip: toggle_property(prediction_config.EXPAND_WHEN_SKIPPED)
    predict_max_objects: limit_property(prediction_config.OBJECTS_LIMIT)
    predict_max_polygons: limit_property(prediction_config.MESH_LIMIT)
    predict_max_curve_points: limit_property(prediction_config.CURVE_LIMIT)
    predict_max_bones: limit_property(prediction_config.BONES_LIMIT)

    enable_global_pinned_items: toggle_property(menu_config.PINNED_ITEMS)
    enable_smart_select_toggle: toggle_property(menu_config.SMART_SELECT_TOGGLE, update=ui.require_reload)
    collapse_mode_submenu: toggle_property(menu_config.COLLAPSE_SUBMENUS)
    enable_menu_prediction_grouping: toggle_property(menu_config.GROUP_MENUS)
    show_options_menu: toggle_property(menu_config.OPTIONS_MENU)
    enable_saved_selections: toggle_property(menu_config.SAVED_SELECTIONS)

    enable_context_menu: toggle_property(interface_config.CONTEXT_MENU, update=ui.require_reload)
    enable_sidebar_integration: toggle_property(interface_config.SIDEBAR, update=ui.require_reload)
    enable_sidebar_configuration: toggle_property(interface_config.SIDEBAR_CONFIG, update=ui.require_reload)

    modal_speed_control_key: choice_property(modal_config.SLOW_KEY)
    modal_speed: amount_property(modal_config.SENSITIVITY)
    modal_step_distance: limit_property(modal_config.STEP_DISTANCE)
    complete_on_mouse_release: toggle_property(modal_config.FINISH_ON_RELEASE)

    enable_pie_menu: toggle_property(pie_config.ENABLED, update=_keymaps_update)
    pie_predict_list_limit: limit_property(pie_config.PREDICTIONS_LIMIT)

    enable_double_click_object_operator: toggle_property(double_click_config.OBJECT.toggle, update=_keymaps_update)
    enable_double_click_edit_mesh_operator: toggle_property(
        double_click_config.EDIT_MESH.toggle, update=_keymaps_update,
    )
    enable_double_click_edit_curve_operator: toggle_property(
        double_click_config.EDIT_CURVE.toggle, update=_keymaps_update,
    )
    enable_double_click_edit_armature_operator: toggle_property(
        double_click_config.EDIT_ARMATURE.toggle, update=_keymaps_update,
    )
    enable_double_click_edit_lattice_operator: toggle_property(
        double_click_config.EDIT_LATTICE.toggle, update=_keymaps_update,
    )
    enable_double_click_edit_uv_operator: toggle_property(double_click_config.EDIT_UV.toggle, update=_keymaps_update)
    enable_double_click_pose_operator: toggle_property(double_click_config.POSE.toggle, update=_keymaps_update)

    double_click_object_operator: choice_property(double_click_config.OBJECT_OPERATOR)
    double_click_edit_mesh_vertex_operator: choice_property(double_click_config.EDIT_MESH_VERTEX_OPERATOR)
    double_click_edit_mesh_edge_operator: choice_property(double_click_config.EDIT_MESH_EDGE_OPERATOR)
    double_click_edit_mesh_face_operator: choice_property(double_click_config.EDIT_MESH_FACE_OPERATOR)
    double_click_edit_curve_operator: choice_property(double_click_config.EDIT_CURVE_OPERATOR)
    double_click_edit_armature_operator: choice_property(double_click_config.EDIT_ARMATURE_OPERATOR)
    double_click_edit_lattice_operator: choice_property(double_click_config.EDIT_LATTICE_OPERATOR)
    double_click_edit_uv_vertex_operator: choice_property(double_click_config.EDIT_UV_VERTEX_OPERATOR)
    double_click_edit_uv_edge_operator: choice_property(double_click_config.EDIT_UV_EDGE_OPERATOR)
    double_click_edit_uv_face_operator: choice_property(double_click_config.EDIT_UV_FACE_OPERATOR)
    double_click_edit_uv_island_operator: choice_property(double_click_config.EDIT_UV_ISLAND_OPERATOR)
    double_click_pose_operator: choice_property(double_click_config.POSE_OPERATOR)

    remember_double_click_operator_settings: toggle_property(double_click_config.REMEMBER_SETTINGS)
    right_click_select: toggle_property(double_click_config.RIGHT_CLICK_SELECT, update=_keymaps_update)

    def draw(self, context: Context) -> None:
        ui.draw_preferences(self, HOST, TABS)


# Earlier versions saved the pie slots and the double-click operators in their own sections of the same file.
STORE = PreferenceStore(SelectProPreferences, previous_sections=("pie_slots", "double_click"))


def select_pro_preferences() -> SelectProPreferences:
    return get_preferences(SelectProPreferences)


def pie_slot_properties() -> dict[str, Any]:
    properties: dict[str, Any] = {}

    for mode in pie_config.MODES:
        properties[f"pie_show_{mode.prefix}"] = BoolProperty(name=mode.heading, default=False, options={"SKIP_SAVE"})

        for direction, default in zip(pie_config.DIRECTIONS, mode.defaults, strict=True):
            properties[f"pie_{mode.prefix}_slot_{direction.slot}"] = EnumProperty(
                name=direction.name, items=PIE_SLOT_ITEMS[mode.prefix], default=default,
            )

    return properties


# Blender only registers the properties in a class's annotations. The pie slot properties are built
# from their config table, so they are added to the annotations before the store registers the class.
def register() -> None:
    annotations = dict(getattr(SelectProPreferences, "__annotations__", {}))
    annotations.update(pie_slot_properties())
    SelectProPreferences.__annotations__ = annotations

    STORE.register()


def unregister() -> None:
    STORE.unregister()
