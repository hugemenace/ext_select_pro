# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from pathlib import Path
from tooling.lib.blender_session import Session, run, snapshot


SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"

SCRIPT = """
import bpy
registered = scenes.registration_snapshot()
registered["types"] = {
    name: {
        identifier: entry
        for identifier, entry in scenes.struct_properties(getattr(bpy.types, name).bl_rna).items()
        if identifier == "select_pro"
    }
    for name in ("Scene", "Object", "WindowManager")
}
items = [
    [keymap.name, item.idname, getattr(item.properties, "name", ""), item.type, item.value, item.shift, item.active]
    for keymap in scenes.CONTEXT.window_manager.keyconfigs.addon.keymaps
    for item in keymap.keymap_items
]
registered["keymap items"] = sorted(
    item for item in items if item[2].startswith("SELECT_PRO_") or item[1].endswith(".select_pro_double_click")
)
menus = [bpy.types.VIEW3D_MT_object_context_menu, bpy.types.VIEW3D_MT_edit_mesh_context_menu]
registered["appended"] = {menu.__name__: scenes.appended_draws(menu) for menu in menus}
scenes.record("version", "{}.{}".format(*bpy.app.version))
scenes.record("registered", registered)
"""


# Idnames and property identifiers are what keymaps, scripts and saved files refer to. If either changes
# by accident, users lose settings or bindings, so every change has to appear in the snapshot's diff.
def test_what_the_add_on_registers_matches_the_snapshot(blender: Session, tmp_path: Path) -> None:
    results = run(blender, SCRIPT, tmp_path).results
    registered = results["registered"]

    # The pie slots offer the operators of the operator table, and the table
    # differs between Blender versions, so each version has its own snapshot.
    assert registered == snapshot(SNAPSHOTS / f"registration-{results['version']}.json", registered)


# The context menu entries are added on registration, so turning the preference on takes effect after a reload.
def test_the_context_menu_entries_follow_the_preference(blender: Session, tmp_path: Path) -> None:
    script = """
import bpy
import addon_utils
menus = [bpy.types.VIEW3D_MT_object_context_menu, bpy.types.VIEW3D_MT_edit_mesh_context_menu]
appended = lambda: [len(scenes.appended_draws(menu)) for menu in menus]
scenes.preferences().enable_context_menu = True
scenes.record("before reloading", appended())
addon_utils.disable(scenes.module_name(), default_set=True)
addon_utils.enable(scenes.module_name(), default_set=True)
scenes.record("after reloading", appended())
scenes.record("drawn", scenes.draw_everything(appended_to=menus))
addon_utils.disable(scenes.module_name(), default_set=True)
scenes.record("disabled", appended())
"""
    results = run(blender, script, tmp_path).results
    drawn = results["drawn"]

    assert [results["before reloading"], results["after reloading"], results["disabled"]] == [[0, 0], [1, 1], [0, 0]]
    assert drawn["problems"] == []
    assert {name: state for name, state in drawn["drawn"].items() if name.startswith("VIEW3D_MT_")} == {
        "VIEW3D_MT_object_context_menu context_menu": "drawn",
        "VIEW3D_MT_edit_mesh_context_menu context_menu": "drawn",
    }


def test_each_operator_class_is_named_after_its_idname(blender: Session, tmp_path: Path) -> None:
    script = """
import bpy
package = scenes.module_name()
def subclasses(cls):
    for subclass in cls.__subclasses__():
        yield subclass
        yield from subclasses(subclass)

operators = [
    cls for cls in subclasses(bpy.types.Operator)
    if cls.__module__.startswith(package) and getattr(cls, "is_registered", False)
]
scenes.record("names", [[cls.__name__, cls.bl_idname] for cls in operators])
"""
    names = run(blender, script, tmp_path).results["names"]
    mismatched = [
        [class_name, idname] for class_name, idname in names
        if class_name != "{}_OT_{}".format(idname.split(".")[0].upper(), idname.split(".")[1])
    ]

    assert len(names) > 0
    assert mismatched == []
