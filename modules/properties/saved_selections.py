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

import bpy

from bpy.props import IntProperty, StringProperty, CollectionProperty
from bpy.types import Context, PropertyGroup, bpy_prop_collection_idprop

from ...common.polling import get_mesh_select_mode
from .accessors import object_properties, scene_properties
from ..config.saved_selections import SELECTION_ATTRIBUTE_PREFIX


class SelectProSelectionItem(PropertyGroup):
    value: StringProperty()


class SelectProSavedSelection(PropertyGroup):
    name: StringProperty()
    mode: StringProperty()
    mesh_select_mode: StringProperty()
    active_item: StringProperty()
    items: CollectionProperty(type=SelectProSelectionItem)
    timestamp: IntProperty()
    slot_id: IntProperty()


# Selections saved in object mode belong to the scene, and those saved in an edit mode belong to the edited object.
def saved_selections(context: Context) -> bpy_prop_collection_idprop[SelectProSavedSelection] | None:
    if context.mode == "OBJECT":
        return scene_properties(context.scene).saved_selections

    if context.active_object is None:
        return None

    return object_properties(context.active_object).saved_selections


# A selection saved in edit mesh mode can only be recalled in the mesh select mode it was saved in.
def matching_saved_selections(context: Context, mode: str) -> list[tuple[int, SelectProSavedSelection]]:
    collection = saved_selections(context)

    if collection is None:
        return []

    mesh_select_mode = get_mesh_select_mode(context) if mode == "EDIT_MESH" else ""

    return [
        (index, saved) for index, saved in enumerate(collection)
        if saved.mode == mode and (mode != "EDIT_MESH" or saved.mesh_select_mode == mesh_select_mode)
    ]


def selection_attribute_name(saved: SelectProSavedSelection) -> str:
    return f"{SELECTION_ATTRIBUTE_PREFIX}{saved.slot_id}"


CLASSES: tuple[type[PropertyGroup], ...] = (
    SelectProSelectionItem,
    SelectProSavedSelection,
)


def register() -> None:
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister() -> None:
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
