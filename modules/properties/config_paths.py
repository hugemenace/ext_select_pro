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
import json

from typing import Any
from bpy.props import BoolProperty, StringProperty
from bpy.types import Scene, Context, PropertyGroup

from ...common.host import log
from .accessors import scene_properties
from ..config.prediction_files import PREFERENCES_NAME
from ..predict.predictions_config_file import get_config_path


# The list of prediction files is kept in the `filepaths` section of the preferences file, which also
# holds the preference store's section. So the file is read first, and only that section is replaced.
def save_config_paths(scene: Scene | None) -> None:
    config_path = get_config_path(PREFERENCES_NAME)
    entries = [{"filepath": item.filepath, "enabled": item.enabled} for item in scene_properties(scene).config_paths]

    try:
        with open(config_path, "r") as file:
            data: dict[str, Any] = json.load(file)
    except Exception:
        data = {}

    data["filepaths"] = entries

    try:
        with open(config_path, "w") as file:
            json.dump(data, file, indent=2)
    except Exception as error:
        log(f"Error saving config: {error}")


def _save_on_change(self: "SelectProConfigPath", context: Context) -> None:
    save_config_paths(context.scene)


class SelectProConfigPath(PropertyGroup):
    filepath: StringProperty(name="File Path", description="Path to a JSON file", default="", subtype="FILE_PATH")
    display_name: StringProperty(name="Display Name", default="")
    enabled: BoolProperty(name="Enabled", default=True, update=_save_on_change)


def register() -> None:
    bpy.utils.register_class(SelectProConfigPath)


def unregister() -> None:
    bpy.utils.unregister_class(SelectProConfigPath)
