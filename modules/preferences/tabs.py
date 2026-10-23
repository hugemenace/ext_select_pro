# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from bpy.types import UILayout, AddonPreferences

from ... import HOST
from .. import native
from ...common import ui, keymaps
from ..config.keymap import MODES, BINDINGS


PIE_MODE_SECTIONS = (
    ("Object Mode", "object", "pie_show_object"),
    ("Edit Mesh Mode — Vertex", "edit_mesh_vertex", "pie_show_edit_mesh_vertex"),
    ("Edit Mesh Mode — Edge", "edit_mesh_edge", "pie_show_edit_mesh_edge"),
    ("Edit Mesh Mode — Face", "edit_mesh_face", "pie_show_edit_mesh_face"),
    ("Edit Curve Mode", "edit_curve", "pie_show_edit_curve"),
    ("Edit Armature Mode", "edit_armature", "pie_show_edit_armature"),
    ("Edit Lattice Mode", "edit_lattice", "pie_show_edit_lattice"),
    ("Edit UV Mode — Vertex", "edit_uv_vertex", "pie_show_edit_uv_vertex"),
    ("Edit UV Mode — Edge", "edit_uv_edge", "pie_show_edit_uv_edge"),
    ("Edit UV Mode — Face", "edit_uv_face", "pie_show_edit_uv_face"),
    ("Edit UV Mode — Island", "edit_uv_island", "pie_show_edit_uv_island"),
    ("Pose Mode", "pose", "pie_show_pose"),
)

NATIVE_MISSING = (
    "Select Pro's native module failed to load — predictions and the tools that need it are disabled until it does."
)


def draw_native(layout: UILayout) -> None:
    if native.NATIVE_AVAILABLE:
        layout.label(text=f"Native module loaded — v{native.version()}", icon="CHECKMARK")
        layout.separator()

        return

    column = layout.box().column(align=True)
    row = column.row()
    row.alert = True
    row.label(text=NATIVE_MISSING, icon="ERROR")

    # If Blender extensions do not support this platform, there is no binary path to show.
    try:
        column.label(text=f"Expected: {native.native_path()}")
    except ImportError as error:
        column.label(text=str(error))

    layout.separator()


def draw_general(layout: UILayout, preferences: AddonPreferences) -> None:
    draw_native(layout)

    split = layout.split(factor=0.5)
    _draw_predictions_settings(split.column(), preferences)
    right = split.column()
    _draw_menu_settings(right, preferences)
    _draw_modal_settings(right, preferences)


def draw_pie_menu(layout: UILayout, preferences: AddonPreferences) -> None:
    col = layout.column()
    col.prop(preferences, "enable_pie_menu")
    col.separator()
    col.prop(preferences, "pie_predict_list_limit")
    col.separator()

    for mode_label, mode_prefix, show_property in PIE_MODE_SECTIONS:
        box = col.box()
        header = box.row()
        icon = "TRIA_DOWN" if getattr(preferences, show_property) else "TRIA_RIGHT"
        header.prop(preferences, show_property, icon=icon, emboss=False, text="")
        header.label(text=mode_label)

        if getattr(preferences, show_property):
            split = box.split(factor=0.5)

            left = split.column(align=True)
            left.use_property_split = True
            left.use_property_decorate = False
            left.prop(preferences, f"pie_{mode_prefix}_slot_4", text="North ↑")
            left.prop(preferences, f"pie_{mode_prefix}_slot_2", text="East →")
            left.prop(preferences, f"pie_{mode_prefix}_slot_3", text="South ↓")
            left.prop(preferences, f"pie_{mode_prefix}_slot_1", text="West ←")

            right = split.column(align=True)
            right.use_property_split = True
            right.use_property_decorate = False
            right.prop(preferences, f"pie_{mode_prefix}_slot_6", text="Northeast ↗")
            right.prop(preferences, f"pie_{mode_prefix}_slot_8", text="Southeast ↘")
            right.prop(preferences, f"pie_{mode_prefix}_slot_7", text="Southwest ↙")
            right.prop(preferences, f"pie_{mode_prefix}_slot_5", text="Northwest ↖")


def draw_keymap(layout: UILayout, preferences: AddonPreferences) -> None:
    keymaps.draw(layout, MODES, BINDINGS)
    _draw_double_click_settings(layout, preferences)


def _draw_menu_settings(layout: UILayout, preferences: AddonPreferences) -> None:
    box = layout.box()
    col = box.column(align=True)
    col.label(text="Menu Settings:")
    col.separator(factor=0.5)
    col.prop(preferences, "enable_global_pinned_items")
    col.prop(preferences, "enable_smart_select_toggle")
    col.prop(preferences, "collapse_mode_submenu")
    col.prop(preferences, "enable_menu_prediction_grouping")
    col.prop(preferences, "show_options_menu")
    col.prop(preferences, "enable_saved_selections")
    col.prop(preferences, "enable_context_menu")
    col.prop(preferences, "enable_sidebar_integration")
    col.prop(preferences, "enable_sidebar_configuration")


def _draw_predictions_settings(layout: UILayout, preferences: AddonPreferences) -> None:
    box = layout.box()
    col = box.column(align=True)
    col.label(text="Prediction Settings:")
    col.separator(factor=0.5)
    col.prop(preferences, "enable_predictions")
    col.prop(preferences, "enable_auto_prediction_threshold")
    col.prop(preferences, "auto_prediction_max_time")
    col.separator()
    col.prop(preferences, "show_predictions_skipped_notice")
    col.prop(preferences, "force_mode_submenu_expansion_on_predictions_skip")
    col.separator()
    col.label(text="Skip Thresholds (ignored if automatic skipping is enabled):")
    col.prop(preferences, "predict_max_objects")
    col.prop(preferences, "predict_max_polygons")
    col.prop(preferences, "predict_max_curve_points")
    col.prop(preferences, "predict_max_bones")


def _draw_double_click_settings(layout: UILayout, preferences: AddonPreferences) -> None:
    box = layout.box()
    col = box.column(align=True)
    col.label(text="Double Click Operators:")
    col.separator(factor=0.5)

    split = col.split(factor=0.5)

    left = split.column(align=True)
    left.use_property_split = True
    left.use_property_decorate = False
    left.prop(preferences, "enable_double_click_object_operator")
    left.prop(preferences, "double_click_object_operator")
    left.separator()
    left.prop(preferences, "enable_double_click_edit_mesh_operator")
    left.prop(preferences, "double_click_edit_mesh_vertex_operator")
    left.prop(preferences, "double_click_edit_mesh_edge_operator")
    left.prop(preferences, "double_click_edit_mesh_face_operator")
    left.separator()
    left.prop(preferences, "enable_double_click_edit_lattice_operator")
    left.prop(preferences, "double_click_edit_lattice_operator")

    right = split.column(align=True)
    right.use_property_split = True
    right.use_property_decorate = False
    right.prop(preferences, "enable_double_click_edit_curve_operator")
    right.prop(preferences, "double_click_edit_curve_operator")
    right.separator()
    right.prop(preferences, "enable_double_click_edit_armature_operator")
    right.prop(preferences, "double_click_edit_armature_operator")
    right.separator()
    right.prop(preferences, "enable_double_click_pose_operator")
    right.prop(preferences, "double_click_pose_operator")
    right.separator()
    right.prop(preferences, "enable_double_click_edit_uv_operator")
    right.prop(preferences, "double_click_edit_uv_vertex_operator")
    right.prop(preferences, "double_click_edit_uv_edge_operator")
    right.prop(preferences, "double_click_edit_uv_face_operator")
    right.prop(preferences, "double_click_edit_uv_island_operator")

    col.separator()
    col.prop(preferences, "remember_double_click_operator_settings")
    col.prop(preferences, "right_click_select")


def _draw_modal_settings(layout: UILayout, preferences: AddonPreferences) -> None:
    box = layout.box()
    col = box.column(align=True)
    col.label(text="Modal Settings:")
    col.separator(factor=0.5)
    col.prop(preferences, "modal_speed_control_key")
    col.prop(preferences, "complete_on_mouse_release")
    col.separator()
    col.prop(preferences, "modal_speed")
    col.prop(preferences, "modal_step_distance")


TABS = (
    ui.Tab("GENERAL", "General", "PREFERENCES", "Prediction, menu and modal settings", draw_general),
    ui.Tab("PIE_MENU", "Pie Menu", "MESH_CIRCLE", "The pie menu and its slots", draw_pie_menu),
    ui.Tab(
        "KEYMAP", "Keymap", "KEY_OPTION", "The shortcuts Select Pro binds, and the double-click operators", draw_keymap,
    ),
    ui.about_tab(HOST),
)
