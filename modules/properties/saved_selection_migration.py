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

from bpy.types import ID
from typing import Any, cast
from bpy.app.handlers import persistent

from .accessors import object_properties, scene_properties
from ..config.saved_selections import SELECTION_ATTRIBUTE_PREFIX


# Earlier versions saved selections as `sp_saved_selections` on scenes and
# objects, and each mesh selection in a `SP_Selection_<slot>` mesh attribute.
OLD_PROPERTY = "sp_saved_selections"
OLD_ATTRIBUTE_PREFIX = "SP_Selection_"
FIELDS = ("name", "mode", "mesh_select_mode", "active_item", "timestamp", "slot_id")


# If a property is no longer registered, Blender 4.5 keeps its data in the custom properties, and Blender
# 5.0 and later keep it in the system properties. A file saved in 4.5 and opened in 5.0 or later has the
# data in both. The 4.5 stubs do not include `bl_system_properties_get`, so it is called through `Any`.
def _stores(data_block: ID) -> list[Any]:
    stores: list[Any] = [data_block]

    if bpy.app.version >= (5, 0, 0):
        system = cast(Any, data_block).bl_system_properties_get()

        if system is not None:
            stores.append(system)

    return stores


# The old selections are copied only into an empty collection, so that a file migrated before is not changed.
def _migrate(data_block: ID, saved_selections: Any) -> None:
    stores = [store for store in _stores(data_block) if OLD_PROPERTY in store]

    if not stores or len(saved_selections) > 0:
        return

    for entry in stores[0][OLD_PROPERTY]:
        old = entry.to_dict()
        saved = saved_selections.add()

        for field in FIELDS:
            if field in old:
                setattr(saved, field, old[field])

        for item in old.get("items", []):
            saved.items.add().value = item.get("value", "")

    for store in stores:
        del store[OLD_PROPERTY]


def _rename_attributes() -> None:
    for mesh in bpy.data.meshes:
        if not mesh.is_editable:
            continue

        for attribute in list(mesh.attributes):
            new_name = SELECTION_ATTRIBUTE_PREFIX + attribute.name.removeprefix(OLD_ATTRIBUTE_PREFIX)

            if attribute.name.startswith(OLD_ATTRIBUTE_PREFIX) and new_name not in mesh.attributes:
                attribute.name = new_name


def migrate_saved_selections() -> None:
    for scene in bpy.data.scenes:
        if scene.is_editable:
            _migrate(scene, scene_properties(scene).saved_selections)

    for obj in bpy.data.objects:
        if obj.is_editable:
            _migrate(obj, object_properties(obj).saved_selections)

    _rename_attributes()


@persistent
def _on_load_post(*_arguments: Any) -> None:
    migrate_saved_selections()


# Blender restricts `bpy.data` while an add-on registers, so the file that is already open is migrated by a timer.
def register() -> None:
    bpy.app.handlers.load_post.append(_on_load_post)
    bpy.app.timers.register(migrate_saved_selections, first_interval=0.0)


def unregister() -> None:
    if _on_load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load_post)

    if bpy.app.timers.is_registered(migrate_saved_selections):
        bpy.app.timers.unregister(migrate_saved_selections)
