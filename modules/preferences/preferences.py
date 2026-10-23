# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from bpy.types import AddonPreferences, Context
from bpy.props import BoolProperty, IntProperty, EnumProperty

from ... import HOST
from .tabs import TABS
from ...common import ui, keymaps
from ...common.host import package
from ..config import operator_table
from ...common.preferences import get_preferences
from ...common.preference_store import PreferenceStore


DOUBLE_CLICK_OBJECT_ITEMS = [
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_SIMILAR_DIMENSION", "Select Similar Dimension", "Run select similar by dimension operator"),
    ("SELECT_SIMILAR_VOLUME", "Select Similar Volume", "Run select similar by volume operator"),
    ("SELECT_SIMILAR_NAME", "Select Similar Name", "Run select similar by name operator"),
    ("SELECT_SIMILAR_TYPE", "Select Similar Type", "Run select similar by type operator"),
    ("SELECT_SIMILAR_MATERIAL", "Select Similar Material", "Run select similar by material operator"),
    ("SELECT_SHARED_DATA", "Select Shared Data", "Run select linked by object data operator"),
]


def _build_pie_slot_items(mode_key: str) -> list[tuple[str, str, str]]:
    pinned = [
        ("NONE", "Empty", "Leave this slot empty"),
        ("MAIN_MENU", "Select Pro Menu", "Open the main Select Pro prediction menu"),
        ("PREDICT_LIST", "Predictions List", "Show predicted operators inline in the pie slot"),
    ]

    operator_items: list[tuple[str, str, str]] = []
    for category, variants in operator_table.OPERATORS[mode_key].items():
        for variant, operator_entry in variants.items():
            if operator_entry is None or not operator_entry.get("pie_menu_option", True):
                continue
            text = operator_entry.get("prediction_text", operator_entry["text"])
            operator_items.append((f"{category}__{variant}", text, operator_entry["operator"]))

    operator_items.sort(key=lambda item: item[1])

    return pinned + operator_items


PIE_OBJECT_SLOT_ITEMS = _build_pie_slot_items("OBJECT")


def _keymaps_update(self: AddonPreferences, context: Context) -> None:
    keymaps.refresh()


class SelectProPreferences(AddonPreferences):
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

    enable_pie_menu: BoolProperty(
        name="Enable pie menu",
        description="Replace the Select Pro main menu with a configurable pie menu.",
        default=False,
        update=_keymaps_update,
    )

    pie_show_object: BoolProperty(name="Object Mode", default=False, options={"SKIP_SAVE"})

    pie_object_slot_1: EnumProperty(name="West", items=PIE_OBJECT_SLOT_ITEMS, default="NONE")
    pie_object_slot_2: EnumProperty(name="East", items=PIE_OBJECT_SLOT_ITEMS, default="SP_SIMILAR_SIZE__DIMENSIONS")
    pie_object_slot_3: EnumProperty(
        name="South", items=PIE_OBJECT_SLOT_ITEMS, default="SP_SMART_SELECT_TOGGLE__DEFAULT",
    )
    pie_object_slot_4: EnumProperty(name="North", items=PIE_OBJECT_SLOT_ITEMS, default="PREDICT_LIST")
    pie_object_slot_5: EnumProperty(name="Northwest", items=PIE_OBJECT_SLOT_ITEMS, default="NONE")
    pie_object_slot_6: EnumProperty(name="Northeast", items=PIE_OBJECT_SLOT_ITEMS, default="NONE")
    pie_object_slot_7: EnumProperty(name="Southwest", items=PIE_OBJECT_SLOT_ITEMS, default="MAIN_MENU")
    pie_object_slot_8: EnumProperty(name="Southeast", items=PIE_OBJECT_SLOT_ITEMS, default="NONE")

    pie_predict_list_limit: IntProperty(name="Predictions List Limit", default=12, min=1, max=12)

    enable_double_click_object_operator: BoolProperty(
        name="Enable Double-Click in Object Mode",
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

    def draw(self, context: Context) -> None:
        ui.draw_preferences(self, HOST, TABS)


# Earlier versions saved the pie slots and the double-click operators in their own sections of the same file.
STORE = PreferenceStore(SelectProPreferences, previous_sections=("pie_slots", "double_click"))


def select_pro_preferences() -> SelectProPreferences:
    return get_preferences(SelectProPreferences)


def register() -> None:
    STORE.register()


def unregister() -> None:
    STORE.unregister()
