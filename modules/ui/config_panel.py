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


import os
import bpy
import copy
import json

from typing import Any, cast
from bpy.props import StringProperty
from bpy.types import Panel, UIList, Operator, Context, Event, UILayout

from ... import HOST
from ...common.host import log
from ...common.ui import sidebar_tab
from ...common.errors import reports_errors
from ...common.operators import OperatorResult
from ..lib.polling import CUSTOM_CONFIG_MISSING
from ...common.polling import poll_with_message
from ..config.operator_table import BASE_OPERATORS
from ...common.predict_tables import OperatorTable
from ..properties.accessors import scene_properties
from ..properties.config_paths import save_config_paths
from ..preferences.preferences import select_pro_preferences
from ..predict.predictions_config_file import merge_config, get_config_path
from ..config.prediction_files import CONFIG_CUSTOM_NAME, CONFIG_VERSION, PREFERENCES_NAME
from ...common.predict_files import write as create_config_file, verify as verify_config_file


def _read_display_name(filepath: str) -> str:
    try:
        with open(filepath, "r") as file:
            data = json.load(file)
    except (OSError, ValueError):
        return ""

    if not isinstance(data, dict):
        return ""

    return cast(dict[str, Any], data).get("__NAME__", "") or ""


class VIEW3D_UL_select_pro_config_paths(UIList):
    def draw_item(
        self,
        context: Context,
        layout: UILayout,
        data: Any,
        item: Any,
        icon: int | None,
        active_data: Any,
        active_property: str | None,
        index: int | None = 0,
        flt_flag: int | None = 0,
    ) -> None:
        if self.layout_type in {"DEFAULT", "COMPACT"}:
            collection = data.config_paths
            position = next((position for position, list_item in enumerate(collection) if list_item == item), -1)
            filename = os.path.basename(item.filepath)
            display_name = item.display_name or filename
            display_text = f"{position + 1:02d} - {display_name}"
            row = layout.row(align=True)
            row.prop(item, "enabled", text="")
            row.label(text=display_text)
        elif self.layout_type in {"GRID"}:
            layout.alignment = "CENTER"
            layout.label(text="", icon="FILE")


class ConfigPathOperatorBase(Operator):
    def _build_accumulated_operators(self, context: Context, exclude_index: int | None = None) -> OperatorTable:
        operators = copy.deepcopy(BASE_OPERATORS)
        collection = scene_properties(context.scene).config_paths
        for index, item in enumerate(collection):
            if exclude_index is not None and index == exclude_index:
                continue
            if not item.enabled:
                continue
            if not os.path.exists(item.filepath):
                continue
            try:
                with open(item.filepath, "r") as file:
                    user_config = json.load(file) or {}
            except (OSError, ValueError):
                continue
            merge_config(operators, user_config)

        return operators

    def _validate_file(self, filepath: str, operators: OperatorTable | None = None) -> bool:
        if operators is None:
            operators = BASE_OPERATORS
        result = verify_config_file(operators, filepath=filepath, version=CONFIG_VERSION)
        if result is not None:
            self.report({"WARNING"}, f"File validation error: {result}")

            return False

        return True


class WM_OT_select_pro_add_config_path(ConfigPathOperatorBase):
    bl_idname = "wm.select_pro_add_config_path"
    bl_label = "Add JSON File"
    bl_description = "Add a JSON file to the list"
    bl_options = {"INTERNAL"}

    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context: Context) -> OperatorResult:
        accumulated = self._build_accumulated_operators(context)
        if not self._validate_file(self.filepath, operators=accumulated):
            return {"CANCELLED"}

        properties = scene_properties(context.scene)
        item = properties.config_paths.add()
        item.filepath = self.filepath
        item.display_name = _read_display_name(self.filepath)
        properties.config_path_index = len(properties.config_paths) - 1
        save_config_paths(context.scene)

        return {"FINISHED"}

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        assert context.window_manager is not None
        context.window_manager.fileselect_add(self)

        return {"RUNNING_MODAL"}


class WM_OT_select_pro_remove_config_path(Operator):
    bl_idname = "wm.select_pro_remove_config_path"
    bl_label = "Remove File Path"
    bl_description = "Remove the selected file path from the list"
    bl_options = {"INTERNAL"}

    def execute(self, context: Context) -> OperatorResult:
        properties = scene_properties(context.scene)
        collection = properties.config_paths
        index = properties.config_path_index

        if 0 <= index < len(collection):
            collection.remove(index)
            if index > 0:
                properties.config_path_index = index - 1
            save_config_paths(context.scene)

        return {"FINISHED"}


class WM_OT_select_pro_edit_config_path(ConfigPathOperatorBase):
    bl_idname = "wm.select_pro_edit_config_path"
    bl_label = "Edit JSON File"
    bl_description = "Edit the selected file path"
    bl_options = {"INTERNAL"}

    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context: Context) -> OperatorResult:
        properties = scene_properties(context.scene)
        collection = properties.config_paths
        index = properties.config_path_index

        if 0 <= index < len(collection):
            accumulated = self._build_accumulated_operators(context, exclude_index=index)
            if not self._validate_file(self.filepath, operators=accumulated):
                return {"CANCELLED"}

            collection[index].filepath = self.filepath
            collection[index].display_name = _read_display_name(self.filepath)
            save_config_paths(context.scene)

        return {"FINISHED"}

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        properties = scene_properties(context.scene)
        collection = properties.config_paths
        index = properties.config_path_index

        if 0 <= index < len(collection):
            self.filepath = collection[index].filepath
        assert context.window_manager is not None
        context.window_manager.fileselect_add(self)

        return {"RUNNING_MODAL"}


class WM_OT_select_pro_move_config_path_up(Operator):
    bl_idname = "wm.select_pro_move_config_path_up"
    bl_label = "Move Up"
    bl_description = "Move the selected item up in the list"
    bl_options = {"INTERNAL"}

    def execute(self, context: Context) -> OperatorResult:
        properties = scene_properties(context.scene)
        index = properties.config_path_index

        if index > 0:
            properties.config_paths.move(index, index - 1)
            properties.config_path_index = index - 1
            save_config_paths(context.scene)

        return {"FINISHED"}


class WM_OT_select_pro_move_config_path_down(Operator):
    bl_idname = "wm.select_pro_move_config_path_down"
    bl_label = "Move Down"
    bl_description = "Move the selected item down in the list"
    bl_options = {"INTERNAL"}

    def execute(self, context: Context) -> OperatorResult:
        properties = scene_properties(context.scene)
        index = properties.config_path_index

        if index < len(properties.config_paths) - 1:
            properties.config_paths.move(index, index + 1)
            properties.config_path_index = index + 1
            save_config_paths(context.scene)

        return {"FINISHED"}


class WM_OT_select_pro_open_config_folder(Operator):
    bl_idname = "wm.select_pro_open_config_folder"
    bl_label = "Open Config Folder"
    bl_description = "Open the configuration folder in file explorer"
    bl_options = {"INTERNAL"}

    def execute(self, context: Context) -> OperatorResult:
        config_directory = bpy.utils.user_resource("CONFIG")
        os.makedirs(config_directory, exist_ok=True)

        try:
            bpy.ops.wm.path_open(filepath=config_directory)
        except RuntimeError as error:
            self.report({"ERROR"}, f"Failed to open folder: {error}")

            return {"CANCELLED"}

        self.report({"INFO"}, f"Opened: {config_directory}")

        return {"FINISHED"}


class WM_OT_select_pro_generate_custom_config(Operator):
    bl_idname = "wm.select_pro_generate_custom_config"
    bl_label = "Generate Custom Config"
    bl_description = "Generate a custom config file using the default prediction set"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *CUSTOM_CONFIG_MISSING)

    @reports_errors(HOST)
    def execute(self, context: Context) -> OperatorResult:
        custom_filepath = get_config_path(CONFIG_CUSTOM_NAME)

        try:
            create_config_file(BASE_OPERATORS, filepath=custom_filepath, version=CONFIG_VERSION)

            properties = scene_properties(context.scene)
            collection = properties.config_paths

            if not any(item.filepath == custom_filepath for item in collection):
                item = collection.add()
                item.filepath = custom_filepath
                item.display_name = _read_display_name(custom_filepath)
                properties.config_path_index = len(collection) - 1
                save_config_paths(context.scene)

            self.report({"INFO"}, f"Custom config generated: {CONFIG_CUSTOM_NAME}")

            return {"FINISHED"}
        except OSError as error:
            self.report({"ERROR"}, f"Failed to generate custom config: {error}")

            return {"CANCELLED"}


def _reload_scripts() -> None:
    bpy.ops.script.reload()


class WM_OT_select_pro_reload_predictions(Operator):
    bl_idname = "wm.select_pro_reload_predictions"
    bl_label = "Reload Predictions"
    bl_description = "Reload all predictions"
    bl_options = {"INTERNAL"}

    def execute(self, context: Context) -> OperatorResult:
        bpy.app.timers.register(_reload_scripts, first_interval=0.0)
        self.report({"INFO"}, "Predictions reloading...")

        return {"FINISHED"}


class VIEW3D_PT_select_pro_config(Panel):
    bl_label = "Config"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = sidebar_tab(HOST)

    def draw(self, context: Context) -> None:
        layout = self.layout
        assert layout is not None

        row = layout.row()
        row.template_list(
            "VIEW3D_UL_select_pro_config_paths", "", scene_properties(context.scene), "config_paths",
            scene_properties(context.scene), "config_path_index",
        )

        col = row.column(align=True)
        col.operator("wm.select_pro_add_config_path", icon="ADD", text="")
        col.operator("wm.select_pro_remove_config_path", icon="REMOVE", text="")
        col.operator("wm.select_pro_edit_config_path", icon="GREASEPENCIL", text="")

        layout.separator()
        row = layout.row(align=True)
        row.operator("wm.select_pro_move_config_path_up", icon="TRIA_UP")
        row.operator("wm.select_pro_move_config_path_down", icon="TRIA_DOWN")

        layout.separator()
        layout.row().operator("wm.select_pro_generate_custom_config", icon="FILE_NEW")
        layout.row().operator("wm.select_pro_open_config_folder", icon="FILE_FOLDER")
        layout.row().operator("wm.select_pro_reload_predictions", icon="FILE_REFRESH")


def load_config() -> None:
    if not bpy.context or not bpy.context.scene:
        return
    config_path = get_config_path(PREFERENCES_NAME)

    # The preferences file can be edited by hand, so if any part of it cannot
    # be read, the error is logged and the list keeps the files read before it.
    if os.path.exists(config_path):
        try:
            with open(config_path, "r") as file:
                data = json.load(file)
                filepaths = data.get("filepaths", [])

                properties = scene_properties(bpy.context.scene)
                collection = properties.config_paths
                collection.clear()

                for entry in filepaths:
                    if isinstance(entry, str):
                        filepath = entry
                        enabled = True
                    else:
                        filepath = entry.get("filepath", "")
                        enabled = entry.get("enabled", True)
                    item = collection.add()
                    item.filepath = filepath
                    item.enabled = enabled
                    item.display_name = _read_display_name(filepath)

                if len(collection) > 0:
                    properties.config_path_index = 0

        except Exception as error:  # noqa: BLE001
            log(f"Error loading config: {error}")


@bpy.app.handlers.persistent
def on_load_post(*args: Any) -> None:
    load_config()


CLASSES = (
    VIEW3D_UL_select_pro_config_paths,
    WM_OT_select_pro_add_config_path,
    WM_OT_select_pro_remove_config_path,
    WM_OT_select_pro_edit_config_path,
    WM_OT_select_pro_move_config_path_up,
    WM_OT_select_pro_move_config_path_down,
    WM_OT_select_pro_open_config_folder,
    WM_OT_select_pro_generate_custom_config,
    WM_OT_select_pro_reload_predictions,
    VIEW3D_PT_select_pro_config,
)


def register() -> None:
    preferences = select_pro_preferences()
    if not preferences.enable_sidebar_integration:
        return
    if not preferences.enable_sidebar_configuration:
        return

    for cls in CLASSES:
        bpy.utils.register_class(cls)

    bpy.app.timers.register(load_config, first_interval=0.0)
    if on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load_post)


def unregister() -> None:
    if on_load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_load_post)

    for cls in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass
