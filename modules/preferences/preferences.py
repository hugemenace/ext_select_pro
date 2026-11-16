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


from bpy.types import AddonPreferences, Context
from bpy.props import BoolProperty, IntProperty, FloatProperty, EnumProperty

from ... import HOST
from .tabs import TABS
from ...common import ui, keymaps
from ...common.host import package
from ..config import operator_table
from ...common.preferences import get_preferences
from ...common.polling import SELECT_SIMILAR_TYPES
from ...common.predict_tables import OperatorEntry
from ...common.preference_store import PreferenceStore
from ...common.predict_engine import PredictionSettings
from ...common.usage_stats import UsageStatsPreferences


DOUBLE_CLICK_OBJECT_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_SIMILAR_DIMENSION", "Select Similar Dimension", "Run select similar by dimension operator"),
    ("SELECT_SIMILAR_VOLUME", "Select Similar Volume", "Run select similar by volume operator"),
    ("SELECT_SIMILAR_NAME", "Select Similar Name", "Run select similar by name operator"),
    ("SELECT_SIMILAR_TYPE", "Select Similar Type", "Run select similar by type operator"),
    ("SELECT_SIMILAR_MATERIAL", "Select Similar Material", "Run select similar by material operator"),
    ("SELECT_SHARED_DATA", "Select Shared Data", "Run select linked by object data operator"),
]

DOUBLE_CLICK_EDIT_MESH_VERTEX_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_VERTICES_BY_PROXIMITY", "Select Vertices by Proximity", "Run select vertices by proximity operator"),
    ("SELECT_GROW_SHRINK", "Select Grow/Shrink", "Run select grow/shrink operator"),
    ("SELECT_SIMILAR_ELEMENT", "Select Similar Vertices", "Run select select similar element operator"),
    ("SELECT_VERTEX_LOOP", "Select Vertex Loop", "Run select vertex loop operator"),
]

DOUBLE_CLICK_EDIT_MESH_EDGE_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_CONTIGUOUS_EDGE_PATH", "Select Contiguous Edge Path", "Run select contiguous edge path operator"),
    ("SELECT_BOUNDED_EDGE_PATH", "Select Bounded Edge Path", "Run select bounded edge path operator"),
    ("SELECT_CONNECTED_SIMILAR_EDGES", "Select Connected Similar Edges", "Run select connected similar edges operator"),
    ("SELECT_EDGE_BOUNDARY", "Select Edge Boundary", "Run select edge boundary operator"),
    ("SELECT_EDGE_STRIP", "Select Edge Strip", "Run select edge strip operator"),
    ("SELECT_GROW_SHRINK", "Select Grow/Shrink", "Run select grow/shrink operator"),
    ("SMART_EDGE_SELECT", "Smart Edge Select", "Run smart edge select operator"),
    ("SELECT_SIMILAR_ELEMENT", "Select Similar Edges", "Run select select similar element operator"),
    ("SELECT_EDGE_LOOP", "Select Edge Loop", "Run select edge loop operator"),
]

DOUBLE_CLICK_EDIT_MESH_FACE_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_FACE_SURFACE_PREDICTIVE", "Select Face Surface (Predictive)", "Run select face surface operator"),
    ("SELECT_FACE_SURFACE_BOUNDED", "Select Face Surface (Bounded)", "Run select face surface operator"),
    ("SELECT_SIMILAR_FACE_ISLANDS", "Select Similar Face Islands", "Run select similar face islands operator"),
    ("SELECT_LINKED_ISLAND", "Select Linked Island", "Run select similar linked island operator"),
    ("SELECT_GROW_SHRINK", "Select Grow/Shrink", "Run select grow/shrink operator"),
    ("SELECT_FACE_DIRECTION", "Select Face Direction", "Run select select face direction operator"),
    ("SELECT_SIMILAR_ELEMENT", "Select Similar Faces", "Run select select similar element operator"),
    ("SELECT_FACE_LOOP", "Select Face Loop", "Run select face loop operator"),
]

DOUBLE_CLICK_EDIT_CURVE_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked Points (Spline)", "Run select linked operator"),
    ("SELECT_SIMILAR_TYPE", "Select Similar Points by Type", "Run select similar operator"),
    ("SELECT_SIMILAR_RADIUS", "Select Similar Points by Radius", "Run select similar operator"),
    ("SELECT_SIMILAR_WEIGHT", "Select Similar Points by Weight", "Run select similar operator"),
    ("SELECT_SIMILAR_DIRECTION", "Select Similar Points by Direction", "Run select similar operator"),
]

DOUBLE_CLICK_EDIT_ARMATURE_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked Bones (Chain)", "Run select linked operator"),
    ("SELECT_SIMILAR_PREFIX", "Select Similar Bones by Prefix", "Run select similar operator"),
    ("SELECT_SIMILAR_SUFFIX", "Select Similar Bones by Suffix", "Run select similar operator"),
    ("SELECT_SIMILAR_COLOR", "Select Similar Bones by Color", "Run select similar operator"),
    ("SELECT_SIMILAR_COLLECTION", "Select Similar Bones by Collection", "Run select similar operator"),
    ("SELECT_PARENT_CHILD", "Select Parent/Child", "Run parent/child operator"),
]

DOUBLE_CLICK_EDIT_LATTICE_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_ALONG_AXIS", "Select Along Axis", "Run select along axis operator"),
]

DOUBLE_CLICK_EDIT_UV_VERTEX_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked", "Run select linked operator"),
]

DOUBLE_CLICK_EDIT_UV_EDGE_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked", "Run select linked operator"),
    ("SELECT_SIMILAR_LENGTH", "Select Similar Length", "Run select similar operator"),
    ("SELECT_SIMILAR_LENGTH_3D", "Select Similar Length 3D", "Run select similar operator"),
]

DOUBLE_CLICK_EDIT_UV_FACE_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked", "Run select linked operator"),
    ("SELECT_SIMILAR_AREA", "Select Similar Area", "Run select similar operator"),
    ("SELECT_SIMILAR_AREA_3D", "Select Similar Area 3D", "Run select similar operator"),
    ("SELECT_SIMILAR_MATERIAL", "Select Similar Material", "Run select similar operator"),
    ("SELECT_SIMILAR_OBJECT", "Select Similar Object", "Run select similar operator"),
    ("SELECT_SIMILAR_SIDES", "Select Similar Polygon Sides", "Run select similar operator"),
]

DOUBLE_CLICK_EDIT_UV_ISLAND_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_SIMILAR_ISLAND_SHAPE", "Select Similar Island Shape", "Run select similar island shape operator"),
]

DOUBLE_CLICK_POSE_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked Bones (Chain)", "Run select linked operator"),
    ("SELECT_SIMILAR_COLOR", "Select Similar Bones by Color", "Run select similar operator"),
    ("SELECT_SIMILAR_COLLECTION", "Select Similar Bones by Collection", "Run select similar operator"),
    ("SELECT_PARENT_CHILD", "Select Parent/Child", "Run parent/child operator"),
]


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


PIE_OBJECT_SLOT_ITEMS = _build_pie_slot_items("OBJECT")
PIE_EDIT_MESH_VERTEX_SLOT_ITEMS = _build_pie_slot_items("EDIT_MESH", "VERTEX")
PIE_EDIT_MESH_EDGE_SLOT_ITEMS = _build_pie_slot_items("EDIT_MESH", "EDGE")
PIE_EDIT_MESH_FACE_SLOT_ITEMS = _build_pie_slot_items("EDIT_MESH", "FACE")
PIE_EDIT_CURVE_SLOT_ITEMS = _build_pie_slot_items("EDIT_CURVE")
PIE_EDIT_ARMATURE_SLOT_ITEMS = _build_pie_slot_items("EDIT_ARMATURE")
PIE_EDIT_LATTICE_SLOT_ITEMS = _build_pie_slot_items("EDIT_LATTICE")
PIE_EDIT_UV_VERTEX_SLOT_ITEMS = _build_pie_slot_items("EDIT_UV", "VERTEX")
PIE_EDIT_UV_EDGE_SLOT_ITEMS = _build_pie_slot_items("EDIT_UV", "EDGE")
PIE_EDIT_UV_FACE_SLOT_ITEMS = _build_pie_slot_items("EDIT_UV", "FACE")
PIE_EDIT_UV_ISLAND_SLOT_ITEMS = _build_pie_slot_items("EDIT_UV", "ISLAND")
PIE_POSE_SLOT_ITEMS = _build_pie_slot_items("POSE")


def _keymaps_update(self: AddonPreferences, context: Context) -> None:
    keymaps.refresh()


class SelectProPreferences(UsageStatsPreferences, AddonPreferences):
    bl_idname = package()

    tab: ui.tab_property(TABS)

    right_click_select: BoolProperty(
        name="Use Right Mouse Double-Click Select",
        description="Whether right-click select is enabled in Blender",
        default=False,
        update=_keymaps_update,
    )

    enable_global_pinned_items: BoolProperty(
        name="Enable global pinned items",
        description="When enabled, pinned operators (all, none, and invert) will be shown at the top of the menu",
        default=True,
    )

    enable_smart_select_toggle: BoolProperty(
        name="Enable Smart Select Toggle (requires reload)",
        description="Replace the pinned All and None operators with a single Smart Select Toggle operator",
        default=True,
        update=ui.require_reload,
    )

    collapse_mode_submenu: BoolProperty(
        name="Keep all mode specific selection tools in a submenu",
        default=True,
    )

    show_options_menu: BoolProperty(
        name="Show options menu",
        default=True,
    )

    enable_saved_selections: BoolProperty(
        name="Enable saved selections",
        description="Show the Manage Selections menu for saving and recalling selections",
        default=True,
    )

    enable_predictions: BoolProperty(
        name="Enable context-aware predictions",
        default=True,
    )

    enable_menu_prediction_grouping: BoolProperty(
        name="Enable menu prediction grouping",
        description="Group together all menus that appear in the list of predictions",
        default=True,
    )

    enable_sidebar_integration: BoolProperty(
        name="Enable the sidebar / N-panel (requires reload)",
        description="Enable the sidebar / N-panel for adjusting prediction settings and other preferences",
        default=True,
        update=ui.require_reload,
    )

    enable_sidebar_configuration: BoolProperty(
        name="Enable the sidebar configuration panel (requires reload)",
        description="Enable the configuration panel in the sidebar / N-panel",
        default=True,
        update=ui.require_reload,
    )

    show_predictions_skipped_notice: BoolProperty(
        name="Show predictions skipped notice",
        description="Show a notice in the main menu when predictions have been skipped",
        default=True,
    )

    force_mode_submenu_expansion_on_predictions_skip: BoolProperty(
        name="Force mode submenu expansion on predictions skip",
        description="Force the expansion of the mode submenu when predictions are skipped",
        default=True,
    )

    predict_max_objects: IntProperty(
        name="Max objects before skipping predictions",
        description="Predictions are skipped in Object Mode when the view layer exceeds this number of objects",
        default=10000,
        min=1,
        soft_max=1000000,
    )

    predict_max_polygons: IntProperty(
        name="Max polygons before skipping predictions",
        description="Predictions are skipped in Edit Mesh Mode when the active mesh exceeds this polygon count",
        default=10000,
        min=1,
        soft_max=1000000,
    )

    predict_max_curve_points: IntProperty(
        name="Max curve points before skipping predictions",
        description="Predictions are skipped in Edit Curve Mode when the total control point count exceeds this value",
        default=10000,
        min=1,
        soft_max=1000000,
    )

    predict_max_bones: IntProperty(
        name="Max bones before skipping predictions",
        description="Predictions are skipped in Edit Armature and Pose Mode when the bone count exceeds this value",
        default=1000,
        min=1,
        soft_max=1000000,
    )

    enable_auto_prediction_threshold: BoolProperty(
        name="Enable automatic prediction skipping",
        description="Automatically reduce prediction thresholds when predictions take too long to run",
        default=True,
    )

    auto_prediction_max_time: IntProperty(
        name="Max prediction time (ms)",
        description=(
            "If predictions take longer than this value (in milliseconds), "
            "the threshold for the current mode is automatically reduced to avoid long menu wait times."
        ),
        default=250,
        min=50,
        soft_max=5000,
    )

    enable_context_menu: BoolProperty(
        name="Enable right-click context menu integration (requires reload)",
        default=False,
        update=ui.require_reload,
    )

    modal_speed: FloatProperty(
        name="Modal Operator Sensitivity",
        description="Adjust the sensitivity of modal operator functions (higher values = more sensitive/faster)",
        default=0.1,
        min=0.001,
        max=10.0,
    )

    modal_step_distance: IntProperty(
        name="Modal Step Distance",
        description="Mouse distance in pixels required to trigger one selection step in modal operators",
        default=50,
        min=1,
        soft_max=200,
    )

    modal_speed_control_key: EnumProperty(
        name="Modal Speed Control Key",
        description="Modifier key that slows down modal operators when held",
        items=[
            ("SHIFT", "Shift", ""),
            ("CTRL", "Ctrl", ""),
        ],
        default="SHIFT",
    )

    complete_on_mouse_release: BoolProperty(
        name="Complete on Mouse Release",
        description="Finish modal operations when the left mouse button is released instead of when it is pressed",
        default=False,
    )

    enable_pie_menu: BoolProperty(
        name="Enable pie menu",
        description="Replace the Select Pro main menu with a configurable pie menu.",
        default=False,
        update=_keymaps_update,
    )

    pie_show_object: BoolProperty(name="Object Mode", default=False, options={"SKIP_SAVE"})
    pie_show_edit_mesh_vertex: BoolProperty(name="Edit Mesh Mode — Vertex", default=False, options={"SKIP_SAVE"})
    pie_show_edit_mesh_edge: BoolProperty(name="Edit Mesh Mode — Edge", default=False, options={"SKIP_SAVE"})
    pie_show_edit_mesh_face: BoolProperty(name="Edit Mesh Mode — Face", default=False, options={"SKIP_SAVE"})
    pie_show_edit_curve: BoolProperty(name="Edit Curve Mode", default=False, options={"SKIP_SAVE"})
    pie_show_edit_armature: BoolProperty(name="Edit Armature Mode", default=False, options={"SKIP_SAVE"})
    pie_show_edit_lattice: BoolProperty(name="Edit Lattice Mode", default=False, options={"SKIP_SAVE"})
    pie_show_edit_uv_vertex: BoolProperty(name="Edit UV Mode — Vertex", default=False, options={"SKIP_SAVE"})
    pie_show_edit_uv_edge: BoolProperty(name="Edit UV Mode — Edge", default=False, options={"SKIP_SAVE"})
    pie_show_edit_uv_face: BoolProperty(name="Edit UV Mode — Face", default=False, options={"SKIP_SAVE"})
    pie_show_edit_uv_island: BoolProperty(name="Edit UV Mode — Island", default=False, options={"SKIP_SAVE"})
    pie_show_pose: BoolProperty(name="Pose Mode", default=False, options={"SKIP_SAVE"})

    pie_object_slot_1: EnumProperty(name="West", items=PIE_OBJECT_SLOT_ITEMS, default="SP_COLLECTION__DEFAULT")
    pie_object_slot_2: EnumProperty(name="East", items=PIE_OBJECT_SLOT_ITEMS, default="SP_SIMILAR_SIZE__DIMENSIONS")
    pie_object_slot_3: EnumProperty(
        name="South", items=PIE_OBJECT_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_object_slot_4: EnumProperty(name="North", items=PIE_OBJECT_SLOT_ITEMS, default="PREDICT_LIST")
    pie_object_slot_5: EnumProperty(name="Northwest", items=PIE_OBJECT_SLOT_ITEMS, default="NONE")
    pie_object_slot_6: EnumProperty(name="Northeast", items=PIE_OBJECT_SLOT_ITEMS, default="NONE")
    pie_object_slot_7: EnumProperty(name="Southwest", items=PIE_OBJECT_SLOT_ITEMS, default="MAIN_MENU")
    pie_object_slot_8: EnumProperty(name="Southeast", items=PIE_OBJECT_SLOT_ITEMS, default="MANAGE_SELECTIONS")

    pie_edit_mesh_vertex_slot_1: EnumProperty(
        name="West", items=PIE_EDIT_MESH_VERTEX_SLOT_ITEMS, default="SP_SIMILAR_ELEMENT__DEFAULT",
    )
    pie_edit_mesh_vertex_slot_2: EnumProperty(
        name="East", items=PIE_EDIT_MESH_VERTEX_SLOT_ITEMS, default="SP_VERTEX_PROXIMITY__ALL",
    )
    pie_edit_mesh_vertex_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_MESH_VERTEX_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_mesh_vertex_slot_4: EnumProperty(
        name="North", items=PIE_EDIT_MESH_VERTEX_SLOT_ITEMS, default="PREDICT_LIST",
    )
    pie_edit_mesh_vertex_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_MESH_VERTEX_SLOT_ITEMS, default="NONE")
    pie_edit_mesh_vertex_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_MESH_VERTEX_SLOT_ITEMS, default="NONE")
    pie_edit_mesh_vertex_slot_7: EnumProperty(
        name="Southwest", items=PIE_EDIT_MESH_VERTEX_SLOT_ITEMS, default="MAIN_MENU",
    )
    pie_edit_mesh_vertex_slot_8: EnumProperty(
        name="Southeast", items=PIE_EDIT_MESH_VERTEX_SLOT_ITEMS, default="MANAGE_SELECTIONS",
    )

    pie_edit_mesh_edge_slot_1: EnumProperty(
        name="West", items=PIE_EDIT_MESH_EDGE_SLOT_ITEMS, default="SP_SIMILAR_ELEMENT__DEFAULT",
    )
    pie_edit_mesh_edge_slot_2: EnumProperty(
        name="East", items=PIE_EDIT_MESH_EDGE_SLOT_ITEMS, default="SP_EDGE_BOUNDARY__DEFAULT",
    )
    pie_edit_mesh_edge_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_MESH_EDGE_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_mesh_edge_slot_4: EnumProperty(name="North", items=PIE_EDIT_MESH_EDGE_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_mesh_edge_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_MESH_EDGE_SLOT_ITEMS, default="NONE")
    pie_edit_mesh_edge_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_MESH_EDGE_SLOT_ITEMS, default="NONE")
    pie_edit_mesh_edge_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_MESH_EDGE_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_mesh_edge_slot_8: EnumProperty(
        name="Southeast", items=PIE_EDIT_MESH_EDGE_SLOT_ITEMS, default="MANAGE_SELECTIONS",
    )

    pie_edit_mesh_face_slot_1: EnumProperty(
        name="West", items=PIE_EDIT_MESH_FACE_SLOT_ITEMS, default="SP_SIMILAR_ELEMENT__DEFAULT",
    )
    pie_edit_mesh_face_slot_2: EnumProperty(
        name="East", items=PIE_EDIT_MESH_FACE_SLOT_ITEMS, default="SP_GROW_SHRINK__DEFAULT",
    )
    pie_edit_mesh_face_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_MESH_FACE_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_mesh_face_slot_4: EnumProperty(name="North", items=PIE_EDIT_MESH_FACE_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_mesh_face_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_MESH_FACE_SLOT_ITEMS, default="NONE")
    pie_edit_mesh_face_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_MESH_FACE_SLOT_ITEMS, default="NONE")
    pie_edit_mesh_face_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_MESH_FACE_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_mesh_face_slot_8: EnumProperty(
        name="Southeast", items=PIE_EDIT_MESH_FACE_SLOT_ITEMS, default="MANAGE_SELECTIONS",
    )

    pie_edit_curve_slot_1: EnumProperty(name="West", items=PIE_EDIT_CURVE_SLOT_ITEMS, default="SIMILAR__RADIUS")
    pie_edit_curve_slot_2: EnumProperty(name="East", items=PIE_EDIT_CURVE_SLOT_ITEMS, default="SIMILAR__WEIGHT")
    pie_edit_curve_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_CURVE_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_curve_slot_4: EnumProperty(name="North", items=PIE_EDIT_CURVE_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_curve_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_CURVE_SLOT_ITEMS, default="NONE")
    pie_edit_curve_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_CURVE_SLOT_ITEMS, default="NONE")
    pie_edit_curve_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_CURVE_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_curve_slot_8: EnumProperty(name="Southeast", items=PIE_EDIT_CURVE_SLOT_ITEMS, default="MANAGE_SELECTIONS")

    pie_edit_armature_slot_1: EnumProperty(name="West", items=PIE_EDIT_ARMATURE_SLOT_ITEMS, default="MIRROR__DEFAULT")
    pie_edit_armature_slot_2: EnumProperty(
        name="East", items=PIE_EDIT_ARMATURE_SLOT_ITEMS, default="SP_SELECT_PARENT_CHILD__DEFAULT",
    )
    pie_edit_armature_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_ARMATURE_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_armature_slot_4: EnumProperty(name="North", items=PIE_EDIT_ARMATURE_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_armature_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_ARMATURE_SLOT_ITEMS, default="NONE")
    pie_edit_armature_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_ARMATURE_SLOT_ITEMS, default="NONE")
    pie_edit_armature_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_ARMATURE_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_armature_slot_8: EnumProperty(
        name="Southeast", items=PIE_EDIT_ARMATURE_SLOT_ITEMS, default="MANAGE_SELECTIONS",
    )

    pie_edit_lattice_slot_1: EnumProperty(name="West", items=PIE_EDIT_LATTICE_SLOT_ITEMS, default="MIRROR__DEFAULT")
    pie_edit_lattice_slot_2: EnumProperty(name="East", items=PIE_EDIT_LATTICE_SLOT_ITEMS, default="MORE__DEFAULT")
    pie_edit_lattice_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_LATTICE_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_lattice_slot_4: EnumProperty(name="North", items=PIE_EDIT_LATTICE_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_lattice_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_LATTICE_SLOT_ITEMS, default="NONE")
    pie_edit_lattice_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_LATTICE_SLOT_ITEMS, default="NONE")
    pie_edit_lattice_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_LATTICE_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_lattice_slot_8: EnumProperty(
        name="Southeast", items=PIE_EDIT_LATTICE_SLOT_ITEMS, default="MANAGE_SELECTIONS",
    )

    pie_edit_uv_vertex_slot_1: EnumProperty(name="West", items=PIE_EDIT_UV_VERTEX_SLOT_ITEMS, default="LINKED__DEFAULT")
    pie_edit_uv_vertex_slot_2: EnumProperty(name="East", items=PIE_EDIT_UV_VERTEX_SLOT_ITEMS, default="MORE__DEFAULT")
    pie_edit_uv_vertex_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_UV_VERTEX_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_uv_vertex_slot_4: EnumProperty(name="North", items=PIE_EDIT_UV_VERTEX_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_uv_vertex_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_UV_VERTEX_SLOT_ITEMS, default="NONE")
    pie_edit_uv_vertex_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_UV_VERTEX_SLOT_ITEMS, default="NONE")
    pie_edit_uv_vertex_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_UV_VERTEX_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_uv_vertex_slot_8: EnumProperty(name="Southeast", items=PIE_EDIT_UV_VERTEX_SLOT_ITEMS, default="NONE")

    pie_edit_uv_edge_slot_1: EnumProperty(name="West", items=PIE_EDIT_UV_EDGE_SLOT_ITEMS, default="LINKED__DEFAULT")
    pie_edit_uv_edge_slot_2: EnumProperty(name="East", items=PIE_EDIT_UV_EDGE_SLOT_ITEMS, default="MORE__DEFAULT")
    pie_edit_uv_edge_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_UV_EDGE_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_uv_edge_slot_4: EnumProperty(name="North", items=PIE_EDIT_UV_EDGE_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_uv_edge_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_UV_EDGE_SLOT_ITEMS, default="NONE")
    pie_edit_uv_edge_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_UV_EDGE_SLOT_ITEMS, default="NONE")
    pie_edit_uv_edge_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_UV_EDGE_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_uv_edge_slot_8: EnumProperty(name="Southeast", items=PIE_EDIT_UV_EDGE_SLOT_ITEMS, default="NONE")

    pie_edit_uv_face_slot_1: EnumProperty(name="West", items=PIE_EDIT_UV_FACE_SLOT_ITEMS, default="LINKED__DEFAULT")
    pie_edit_uv_face_slot_2: EnumProperty(name="East", items=PIE_EDIT_UV_FACE_SLOT_ITEMS, default="SIMILAR__AREA")
    pie_edit_uv_face_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_UV_FACE_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_uv_face_slot_4: EnumProperty(name="North", items=PIE_EDIT_UV_FACE_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_uv_face_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_UV_FACE_SLOT_ITEMS, default="NONE")
    pie_edit_uv_face_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_UV_FACE_SLOT_ITEMS, default="NONE")
    pie_edit_uv_face_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_UV_FACE_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_uv_face_slot_8: EnumProperty(name="Southeast", items=PIE_EDIT_UV_FACE_SLOT_ITEMS, default="NONE")

    pie_edit_uv_island_slot_1: EnumProperty(
        name="West", items=PIE_EDIT_UV_ISLAND_SLOT_ITEMS, default="SIMILAR__ISLAND_FACES",
    )
    pie_edit_uv_island_slot_2: EnumProperty(name="East", items=PIE_EDIT_UV_ISLAND_SLOT_ITEMS, default="SIMILAR__AREA")
    pie_edit_uv_island_slot_3: EnumProperty(
        name="South", items=PIE_EDIT_UV_ISLAND_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_edit_uv_island_slot_4: EnumProperty(name="North", items=PIE_EDIT_UV_ISLAND_SLOT_ITEMS, default="PREDICT_LIST")
    pie_edit_uv_island_slot_5: EnumProperty(name="Northwest", items=PIE_EDIT_UV_ISLAND_SLOT_ITEMS, default="NONE")
    pie_edit_uv_island_slot_6: EnumProperty(name="Northeast", items=PIE_EDIT_UV_ISLAND_SLOT_ITEMS, default="NONE")
    pie_edit_uv_island_slot_7: EnumProperty(name="Southwest", items=PIE_EDIT_UV_ISLAND_SLOT_ITEMS, default="MAIN_MENU")
    pie_edit_uv_island_slot_8: EnumProperty(name="Southeast", items=PIE_EDIT_UV_ISLAND_SLOT_ITEMS, default="NONE")

    pie_pose_slot_1: EnumProperty(name="West", items=PIE_POSE_SLOT_ITEMS, default="CONSTRAINT_TARGET__DEFAULT")
    pie_pose_slot_2: EnumProperty(name="East", items=PIE_POSE_SLOT_ITEMS, default="SP_SELECT_PARENT_CHILD__DEFAULT")
    pie_pose_slot_3: EnumProperty(name="South", items=PIE_POSE_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT")
    pie_pose_slot_4: EnumProperty(name="North", items=PIE_POSE_SLOT_ITEMS, default="PREDICT_LIST")
    pie_pose_slot_5: EnumProperty(name="Northwest", items=PIE_POSE_SLOT_ITEMS, default="NONE")
    pie_pose_slot_6: EnumProperty(name="Northeast", items=PIE_POSE_SLOT_ITEMS, default="NONE")
    pie_pose_slot_7: EnumProperty(name="Southwest", items=PIE_POSE_SLOT_ITEMS, default="MAIN_MENU")
    pie_pose_slot_8: EnumProperty(name="Southeast", items=PIE_POSE_SLOT_ITEMS, default="MANAGE_SELECTIONS")

    pie_predict_list_limit: IntProperty(name="Predictions List Limit", default=12, min=1, max=12)

    enable_double_click_object_operator: BoolProperty(
        name="Enable Double-Click in Object Mode",
        default=True,
        update=_keymaps_update,
    )

    enable_double_click_edit_mesh_operator: BoolProperty(
        name="Enable Double-Click in Edit Mesh Mode",
        default=True,
        update=_keymaps_update,
    )

    enable_double_click_edit_curve_operator: BoolProperty(
        name="Enable Double-Click in Edit Curve Mode",
        default=True,
        update=_keymaps_update,
    )

    enable_double_click_edit_armature_operator: BoolProperty(
        name="Enable Double-Click in Edit Armature Mode",
        default=True,
        update=_keymaps_update,
    )

    enable_double_click_edit_lattice_operator: BoolProperty(
        name="Enable Double-Click in Edit Lattice Mode",
        default=True,
        update=_keymaps_update,
    )

    enable_double_click_edit_uv_operator: BoolProperty(
        name="Enable Double-Click in Edit UV Mode",
        default=True,
        update=_keymaps_update,
    )

    enable_double_click_pose_operator: BoolProperty(
        name="Enable Double-Click in Pose Mode",
        default=True,
        update=_keymaps_update,
    )

    remember_double_click_operator_settings: BoolProperty(
        name="Remember Double-Click operator settings",
        description="When enabled, double-click operator settings will be remembered for the current session",
        default=True,
    )

    double_click_object_operator: EnumProperty(
        name="Object",
        description="Operator to execute when double-clicking an object in object mode",
        items=DOUBLE_CLICK_OBJECT_ITEMS,
        default="SELECT_SIMILAR_DIMENSION",
    )

    double_click_edit_mesh_vertex_operator: EnumProperty(
        name="Vertex",
        description="Operator to execute when double-clicking a vertex in edit mode",
        items=DOUBLE_CLICK_EDIT_MESH_VERTEX_ITEMS,
        default="SELECT_VERTICES_BY_PROXIMITY",
    )

    double_click_edit_mesh_edge_operator: EnumProperty(
        name="Edge",
        description="Operator to execute when double-clicking an edge in edit mode",
        items=DOUBLE_CLICK_EDIT_MESH_EDGE_ITEMS,
        default="SMART_EDGE_SELECT",
    )

    double_click_edit_mesh_face_operator: EnumProperty(
        name="Face",
        description="Operator to execute when double-clicking a face in edit mode",
        items=DOUBLE_CLICK_EDIT_MESH_FACE_ITEMS,
        default="SELECT_FACE_SURFACE_PREDICTIVE",
    )

    double_click_edit_curve_operator: EnumProperty(
        name="Curve",
        description="Operator to execute when double-clicking a point in edit curve mode",
        items=DOUBLE_CLICK_EDIT_CURVE_ITEMS,
        default="SELECT_LINKED",
    )

    double_click_edit_armature_operator: EnumProperty(
        name="Armature",
        description="Operator to execute when double-clicking a bone in edit armature mode",
        items=DOUBLE_CLICK_EDIT_ARMATURE_ITEMS,
        default="SELECT_LINKED",
    )

    double_click_edit_lattice_operator: EnumProperty(
        name="Lattice",
        description="Operator to execute when double-clicking a point in edit lattice mode",
        items=DOUBLE_CLICK_EDIT_LATTICE_ITEMS,
        default="NOTHING",
    )

    double_click_edit_uv_vertex_operator: EnumProperty(
        name="UV Vertex",
        description="Operator to execute when double-clicking a UV vertex in edit UV mode",
        items=DOUBLE_CLICK_EDIT_UV_VERTEX_ITEMS,
        default="SELECT_LINKED",
    )

    double_click_edit_uv_edge_operator: EnumProperty(
        name="UV Edge",
        description="Operator to execute when double-clicking a UV edge in edit UV mode",
        items=DOUBLE_CLICK_EDIT_UV_EDGE_ITEMS,
        default="SELECT_LINKED",
    )

    double_click_edit_uv_face_operator: EnumProperty(
        name="UV Face",
        description="Operator to execute when double-clicking a UV face in edit UV mode",
        items=DOUBLE_CLICK_EDIT_UV_FACE_ITEMS,
        default="SELECT_LINKED",
    )

    double_click_edit_uv_island_operator: EnumProperty(
        name="UV Island",
        description="Operator to execute when double-clicking a UV island in edit UV mode",
        items=DOUBLE_CLICK_EDIT_UV_ISLAND_ITEMS,
        default="SELECT_SIMILAR_ISLAND_SHAPE",
    )

    double_click_pose_operator: EnumProperty(
        name="Pose",
        description="Operator to execute when double-clicking a bone in pose mode",
        items=DOUBLE_CLICK_POSE_ITEMS,
        default="SELECT_LINKED",
    )

    def draw(self, context: Context) -> None:
        ui.draw_preferences(self, HOST, TABS)


# Earlier versions saved the pie slots and the double-click operators in their own sections of the same file.
STORE = PreferenceStore(SelectProPreferences, previous_sections=("pie_slots", "double_click"))


def select_pro_preferences() -> SelectProPreferences:
    return get_preferences(SelectProPreferences)


# Lattices have no limit of their own, so they use the limit on bones.
def prediction_settings() -> PredictionSettings:
    preferences = select_pro_preferences()

    return PredictionSettings(
        enabled=preferences.enable_predictions,
        show_pinned_items=preferences.enable_global_pinned_items,
        group_menus=preferences.enable_menu_prediction_grouping,
        collapse_submenus=preferences.collapse_mode_submenu,
        show_skipped_notice=preferences.show_predictions_skipped_notice,
        expand_submenus_when_skipped=preferences.force_mode_submenu_expansion_on_predictions_skip,
        automatic_limits=preferences.enable_auto_prediction_threshold,
        max_time=preferences.auto_prediction_max_time,
        limits={
            "OBJECT": preferences.predict_max_objects,
            "EDIT_MESH": preferences.predict_max_polygons,
            "EDIT_UV": preferences.predict_max_polygons,
            "EDIT_CURVE": preferences.predict_max_curve_points,
            "EDIT_ARMATURE": preferences.predict_max_bones,
            "POSE": preferences.predict_max_bones,
            "EDIT_LATTICE": preferences.predict_max_bones,
        },
    )


def register() -> None:
    STORE.register()


def unregister() -> None:
    STORE.unregister()
