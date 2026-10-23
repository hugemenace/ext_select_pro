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

from bpy.types import ID, PropertyGroup
from bpy.props import IntProperty, PointerProperty, CollectionProperty

from .config_paths import SelectProConfigPath
from .saved_selections import SelectProSavedSelection


class SelectProSceneProperties(PropertyGroup):
    saved_selections: CollectionProperty(type=SelectProSavedSelection)
    config_paths: CollectionProperty(type=SelectProConfigPath)
    config_path_index: IntProperty(default=0)


class SelectProObjectProperties(PropertyGroup):
    saved_selections: CollectionProperty(type=SelectProSavedSelection)


# Each operator that remembers its settings adds its own properties to this group when it registers.
class SelectProWindowManagerProperties(PropertyGroup):
    pass


CLASSES: tuple[type[PropertyGroup], ...] = (
    SelectProSceneProperties,
    SelectProObjectProperties,
    SelectProWindowManagerProperties,
)

ROOTS: tuple[tuple[type[ID], type[PropertyGroup]], ...] = (
    (bpy.types.Scene, SelectProSceneProperties),
    (bpy.types.Object, SelectProObjectProperties),
    (bpy.types.WindowManager, SelectProWindowManagerProperties),
)


def register() -> None:
    for cls in CLASSES:
        bpy.utils.register_class(cls)

    for owner, group in ROOTS:
        setattr(owner, "select_pro", PointerProperty(type=group))


def unregister() -> None:
    for owner, _ in reversed(ROOTS):
        delattr(owner, "select_pro")

    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
