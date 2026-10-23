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

import math
import time
import copy
import traceback

from bpy.types import Object, Context, UILayout
from typing import TYPE_CHECKING, NamedTuple, TypedDict, NotRequired

from .tokens import GLOBAL
from ...common import meshes
from . import prediction_cache
from ...common.host import Icon
from ..native import NATIVE_AVAILABLE
from ...common.lattices import get_object_lattice
from ...common.curves import get_object_curve, control_points
from .predictor_base import PredictorBase, PredictionMetadata
from ...common.bones import get_object_pose, get_object_armature
from .simple_menu_base import MenuItem, SimpleMenuBase, set_operator_properties
from .operator_tables import TokenMatch, OperatorEntry, OperatorTable, ModeOperators
from ...common.polling import (
    ctx_object, get_mode, get_uv_select_mode, ctx_is_edit_mesh_vertex_mode, ctx_is_edit_mesh_edge_mode,
    ctx_is_edit_mesh_face_mode,
)

if TYPE_CHECKING:
    from ..preferences.preferences import SelectProPreferences


# If predictions in a mode take longer than the preference allows, this share of the mode's
# element count at that time becomes its limit, until the prediction cache is reset.
AUTOMATIC_LIMIT_SHARE = 0.75
AUTOMATIC_LIMITS: dict[str, int] = {}
# The prediction list is split into columns of at most this many predictions.
MAX_COLUMN_SIZE = 5

_MODE_TOKENS = {
    "OBJECT": GLOBAL.IS_OBJECT_MODE,
    "EDIT_MESH": GLOBAL.IS_EDIT_MESH_MODE,
    "EDIT_CURVE": GLOBAL.IS_EDIT_CURVE_MODE,
    "EDIT_ARMATURE": GLOBAL.IS_EDIT_ARMATURE_MODE,
    "EDIT_LATTICE": GLOBAL.IS_EDIT_LATTICE_MODE,
    "EDIT_UV": GLOBAL.IS_EDIT_UV_MODE,
    "POSE": GLOBAL.IS_POSE_MODE,
}

_UV_SELECT_MODE_TOKENS = {
    "VERTEX": GLOBAL.IS_EDIT_UV_VERTEX_MODE,
    "EDGE": GLOBAL.IS_EDIT_UV_EDGE_MODE,
    "FACE": GLOBAL.IS_EDIT_UV_FACE_MODE,
    "ISLAND": GLOBAL.IS_EDIT_UV_ISLAND_MODE,
}


# UV editor selection without sync never reaches the depsgraph, so
# the latest registered operator is used to detect changes instead.
def _get_cache_marker(context: Context) -> int | None:
    if get_mode(context) != "EDIT_UV":
        return None

    assert context.window_manager is not None
    operators = context.window_manager.operators

    return operators[-1].as_pointer() if len(operators) else None


def _execute_predictions(context: Context, predictor: PredictorBase) -> None:
    assert context.view_layer is not None
    metadata: PredictionMetadata = {
        "context_object": context.object,
        "active_object": context.active_object if context.active_object in context.selected_objects else None,
        "selected_objects": context.selected_objects,
        "view_layer_objects": list(context.view_layer.objects),
        "bmesh_object": None,
        "curve_data": None,
        "armature_data": None,
        "lattice_data": None,
        "pose_data": None,
    }

    bm = None
    mode = get_mode(context)

    if NATIVE_AVAILABLE:
        if mode in ("EDIT_MESH", "EDIT_UV"):
            bm = meshes.edit_bmesh(ctx_object(context))
            metadata["bmesh_object"] = bm
        elif mode == "EDIT_CURVE":
            metadata["curve_data"] = get_object_curve(ctx_object(context))
        elif mode == "EDIT_ARMATURE":
            metadata["armature_data"] = get_object_armature(ctx_object(context))
        elif mode == "EDIT_LATTICE":
            metadata["lattice_data"] = get_object_lattice(ctx_object(context))
        elif mode == "POSE":
            metadata["pose_data"] = get_object_pose(ctx_object(context))

        predictor.reset()
        predictor.run_predictions(context, metadata)

        # `free` invalidates only this Python wrapper. The edit mesh and its edits are kept.
        if bm is not None:
            bm.free()

    tokens = list(predictor.get_tokens()) if NATIVE_AVAILABLE else []
    tokens.extend(_mode_tokens(context, mode))

    if NATIVE_AVAILABLE:
        tokens.append(GLOBAL.PREDICTIONS_AVAILABLE)
        tokens.append(GLOBAL.PREDICTIONS_EXECUTED)
    else:
        tokens.append(GLOBAL.PREDICTIONS_UNAVAILABLE)

    prediction_cache.update(mode, tokens, context.object, _get_cache_marker(context))


# The tokens that every prediction in the mode starts from, whether the predictions run or are skipped.
def _mode_tokens(context: Context, mode: str) -> list[str]:
    tokens = [GLOBAL.ALWAYS]

    mode_token = _MODE_TOKENS.get(mode)
    if mode_token:
        tokens.append(mode_token)

    if mode == "EDIT_MESH":
        if ctx_is_edit_mesh_vertex_mode(context):
            tokens.append(GLOBAL.IS_EDIT_MESH_VERTEX_MODE)
        if ctx_is_edit_mesh_edge_mode(context):
            tokens.append(GLOBAL.IS_EDIT_MESH_EDGE_MODE)
        if ctx_is_edit_mesh_face_mode(context):
            tokens.append(GLOBAL.IS_EDIT_MESH_FACE_MODE)

    if mode == "EDIT_UV":
        uv_select_mode = get_uv_select_mode(context)
        assert uv_select_mode is not None
        tokens.append(_UV_SELECT_MODE_TOKENS[uv_select_mode])

    return tokens


def _matches(entry: TokenMatch, token_set: set[str]) -> bool:
    if isinstance(entry, str):
        return entry in token_set

    return all(token in token_set for token in entry)


def _draw_prediction_operator(layout: UILayout, prediction: OperatorEntry) -> None:
    invoke = prediction.get("prediction_invoke", prediction.get("invoke", False))
    layout.operator_context = "INVOKE_DEFAULT" if invoke else "EXEC_DEFAULT"
    operator = layout.operator(
        prediction["operator"],
        text=prediction.get("prediction_text", prediction["text"]),
        icon=prediction.get("icon", "NONE"),
    )
    set_operator_properties(operator, prediction)


# The largest of the vertex, edge and face counts is used as the size of a mesh in the skip thresholds.
def _element_count(obj: Object) -> int:
    bm = meshes.edit_bmesh(obj, update_normals=False, ensure_lookup_tables=False)

    return max(len(bm.faces), len(bm.edges), len(bm.verts))


def _get_mode_count(context: Context) -> int:
    mode = get_mode(context)

    if mode == "OBJECT":
        assert context.view_layer is not None

        return len(context.view_layer.objects)

    if mode in ("EDIT_MESH", "EDIT_UV") and context.object:
        return _element_count(context.object)

    if mode == "EDIT_CURVE" and context.object:
        return sum(1 for _ in control_points(get_object_curve(ctx_object(context))))

    if mode == "EDIT_ARMATURE" and context.object:
        return len(get_object_armature(context.object).edit_bones)

    if mode == "POSE" and context.object:
        return len(get_object_pose(context.object).bones)

    if mode == "EDIT_LATTICE" and context.object:
        return len(get_object_lattice(ctx_object(context)).points)

    return 0


# The preferences group registers after this one. Importing it when this module loads
# would load it before its turn, while the operator table it builds on is incomplete.
def _preferences() -> SelectProPreferences:
    from ..preferences.preferences import select_pro_preferences

    return select_pro_preferences()


# Lattices have no limit of their own, so they use the bone limit.
def _preference_limit(preferences: SelectProPreferences, mode: str) -> int | None:
    limits = {
        "OBJECT": preferences.predict_max_objects,
        "EDIT_MESH": preferences.predict_max_polygons,
        "EDIT_UV": preferences.predict_max_polygons,
        "EDIT_CURVE": preferences.predict_max_curve_points,
        "EDIT_ARMATURE": preferences.predict_max_bones,
        "POSE": preferences.predict_max_bones,
        "EDIT_LATTICE": preferences.predict_max_bones,
    }

    return limits.get(mode)


def _is_heavy_mode(context: Context) -> bool:
    preferences = _preferences()
    mode = get_mode(context)

    if preferences.enable_auto_prediction_threshold:
        limit = AUTOMATIC_LIMITS.get(mode)
    else:
        limit = _preference_limit(preferences, mode)

    return limit is not None and _get_mode_count(context) > limit


def _update_automatic_limit(context: Context) -> None:
    mode = get_mode(context)
    AUTOMATIC_LIMITS[mode] = int(_get_mode_count(context) * AUTOMATIC_LIMIT_SHARE)


def _cache_skipped_tokens(context: Context) -> None:
    mode = get_mode(context)
    tokens = [*_mode_tokens(context, mode), GLOBAL.PREDICTIONS_AVAILABLE, GLOBAL.PREDICTIONS_SKIPPED]

    prediction_cache.update(mode, tokens, context.object, _get_cache_marker(context))


class _PredictionRun(NamedTuple):
    skipped: bool
    failed: bool


# The predictions run only if the cached ones are stale. If they run for longer than the preference allows,
# the mode gets an automatic limit, and from then on its predictions are skipped like those of a heavy mode.
def _update_predictions(context: Context, predictor: PredictorBase) -> _PredictionRun:
    preferences = _preferences()
    skipped = NATIVE_AVAILABLE and _is_heavy_mode(context)
    failed = False

    if skipped:
        _cache_skipped_tokens(context)
    elif prediction_cache.is_stale(get_mode(context), context.object, _get_cache_marker(context)):
        try:
            if NATIVE_AVAILABLE and preferences.enable_auto_prediction_threshold:
                start = time.perf_counter()
                _execute_predictions(context, predictor)
                elapsed_ms = (time.perf_counter() - start) * 1000
                if elapsed_ms > preferences.auto_prediction_max_time:
                    _update_automatic_limit(context)
                    skipped = True
                    _cache_skipped_tokens(context)
            else:
                _execute_predictions(context, predictor)
        except Exception:
            failed = True
            traceback.print_exc()

    return _PredictionRun(skipped, failed)


# An entry listed under several token sets of the mode is only included once.
def _matching_entries(mode_operators: ModeOperators, tokens: list[str]) -> list[OperatorEntry]:
    token_set = set(tokens)
    entries: list[OperatorEntry] = []
    seen: set[int] = set()

    for operator_set in mode_operators.values():
        for operator_entry in operator_set.values():
            if operator_entry is None or id(operator_entry) in seen:
                continue
            if any(_matches(entry, token_set) for entry in operator_entry["match_tokens"]):
                entries.append(operator_entry)
                seen.add(id(operator_entry))

    return entries


# A prediction is an operator entry, with the group it is listed in.
class Prediction(OperatorEntry):
    group: int


def _sort_key(prediction: Prediction) -> tuple[int, str, str]:
    return -prediction["score"], prediction["operator"], prediction["prediction_text"]


def _grouped_sort_key(prediction: Prediction) -> tuple[int, int, str, str]:
    return prediction["group"], -prediction["score"], prediction["operator"], prediction["prediction_text"]


class Submenu(TypedDict):
    idname: str
    label: str
    items: list[MenuItem]


# The pinned items depend on a preference, so they are added when the menu registers.
class ModeConfig(TypedDict):
    predictor: PredictorBase
    submenus: list[Submenu]
    pinned_items: NotRequired[list[MenuItem]]


class PredictMenuBase(SimpleMenuBase):
    operators: OperatorTable = {}

    mode_config: dict[str, ModeConfig] = {}

    manage_selections_menu: tuple[str, str, Icon] | None = None

    options_menu: tuple[str, str, Icon] | None = None

    @classmethod
    def poll(cls, context: Context) -> bool:
        return get_mode(context) in cls.mode_config

    def draw(self, context: Context) -> None:
        assert self.layout is not None
        config = self.mode_config.get(get_mode(context))

        if config is not None:
            self._draw_mode(
                context,
                config["predictor"],
                config.get("submenus", []),
                config.get("pinned_items", []),
            )
        else:
            self.layout.label(text="Unsupported mode...", icon="GHOST_DISABLED")

    def _draw_mode(
        self, context: Context, predictor: PredictorBase, submenus: list[Submenu], pinned_items: list[MenuItem]
    ) -> None:
        assert self.layout is not None
        preferences = _preferences()

        if preferences.enable_global_pinned_items:
            self._draw_items(pinned_items, context)

        heavy_mode = False
        if preferences.enable_predictions:
            heavy_mode, prediction_error = _update_predictions(context, predictor)

            if heavy_mode and preferences.show_predictions_skipped_notice:
                self.layout.separator()
                self.layout.label(text="Predictions Skipped", icon="INFO")

            if prediction_error:
                self.layout.separator()
                self.layout.label(text="Predictions Failed")
                self.layout.operator("wm.console_toggle", text="Open System Console", icon="CONSOLE")

            predictions = self._get_predicted_operators(get_mode(context))
            self._draw_prediction_operators(predictions)

        if submenus:
            self.layout.separator()

        force_submenu_expansion = heavy_mode and preferences.force_mode_submenu_expansion_on_predictions_skip
        for submenu in submenus:
            if not force_submenu_expansion and preferences.collapse_mode_submenu:
                self.layout.menu(submenu["idname"], text=submenu["label"], icon="MENU_PANEL")
            else:
                self._draw_items(submenu["items"], context)

        manage_selections_menu = self.manage_selections_menu if preferences.enable_saved_selections else None
        options_menu = self.options_menu if preferences.show_options_menu else None

        if manage_selections_menu or options_menu:
            self.layout.separator()

        if manage_selections_menu:
            idname, text, icon = manage_selections_menu
            self.layout.menu(idname, text=text, icon=icon)

        if options_menu:
            idname, text, icon = options_menu
            self.layout.menu(idname, text=text, icon=icon)

    def _draw_prediction_operators(self, predictions: list[Prediction]) -> None:
        assert self.layout is not None
        if len(predictions) > 0:
            self.layout.separator()

        group_menus = _preferences().enable_menu_prediction_grouping

        last_group = None
        for prediction in predictions:
            try:
                if group_menus and last_group != prediction["group"]:
                    self.layout.separator()
                    last_group = prediction["group"]

                if prediction["operator"] == "wm.call_menu":
                    menu_idname = prediction.get("params", {}).get("name", None)

                    if not menu_idname:
                        continue

                    self._draw_menu(self.layout, {
                        "name": menu_idname,
                        "text": prediction.get("prediction_text", prediction["text"]),
                        "icon": prediction.get("icon", "NONE"),
                    })
                else:
                    _draw_prediction_operator(self.layout, prediction)
            except Exception:
                continue

    def _get_predicted_operators(self, mode: str) -> list[Prediction]:
        if mode not in self.operators:
            return []

        tokens = prediction_cache.get_tokens(mode)
        if not tokens:
            return []

        predictions: list[Prediction] = [
            {
                **copy.deepcopy(operator_entry),
                "prediction_text": operator_entry.get("prediction_text", operator_entry["text"]),
                "group": 1 if operator_entry["operator"] == "wm.call_menu" else 0,
            }
            for operator_entry in _matching_entries(self.operators[mode], tokens)
        ]

        # Grouping sorts the operators before the menus.
        sort_key = _grouped_sort_key if _preferences().enable_menu_prediction_grouping else _sort_key

        return sorted(predictions, key=sort_key)


def draw_predictions_into(
    layout: UILayout,
    context: Context,
    predictor: PredictorBase,
    mode_operators: ModeOperators,
    limit: int | None = None,
) -> None:
    heavy_mode, prediction_error = _update_predictions(context, predictor)

    if heavy_mode:
        if _preferences().show_predictions_skipped_notice:
            layout.box().label(text="Predictions Skipped", icon="INFO")

        return

    if prediction_error:
        layout.box().label(text="Predictions Failed", icon="ERROR")

        return

    tokens = prediction_cache.get_tokens(get_mode(context))
    if not tokens:
        return

    predictions = [
        copy.deepcopy(operator_entry) for operator_entry in _matching_entries(mode_operators, tokens)
        if operator_entry["operator"] != "wm.call_menu"
    ]

    predictions.sort(key=lambda item: (-item["score"], item.get("prediction_text", item["text"])))

    if limit is not None:
        predictions = predictions[:limit]

    if not predictions:
        layout.box().label(text="No Predictions", icon="INFO")

        return

    column_count = math.ceil(len(predictions) / MAX_COLUMN_SIZE)
    column_size = math.ceil(len(predictions) / column_count) if column_count > 0 else 1
    groups = [predictions[index:index + column_size] for index in range(0, len(predictions), column_size)]

    box = layout.box()
    row = box.row()
    for group in groups:
        col = row.column()
        for prediction in group:
            _draw_prediction_operator(col, prediction)
