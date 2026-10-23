# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from typing import Any
from pathlib import Path
from tooling.lib.blender_session import Session, run


# Earlier versions saved selections as `sp_saved_selections`, which Blender 4.5 keeps in the custom properties
# once the property is no longer registered, and Blender 5.0 and later keep in the system properties. A file
# saved in 4.5 and opened in 5.0 or later has them in both. Each case writes the old data where that file
# would have it, saves the file and opens it again, so the migration runs from the `load_post` handler.
# Blender does not store a field at its default value, so the old entries leave those fields out.
SCRIPT = """
import bpy
scenes.clear_scene()
scene = select_pro_scenes
results = {"system properties": bpy.app.version >= (5, 0, 0)}
OLD = "sp_saved_selections"
SCENE_ENTRY = {
    "name": "Objects", "mode": "OBJECT", "active_item": "Grid", "items": [{"value": "Grid"}, {"value": "Cube"}],
}
MESH_ENTRY = {"name": "Corner", "mode": "EDIT_MESH", "mesh_select_mode": "FACE", "slot_id": 3, "timestamp": 1}

def stores(data_block, where):
    custom = [data_block] if where in ("custom", "both") else []
    system = [data_block.bl_system_properties_get(do_create=True)] if where in ("system", "both") else []
    return custom + system

def saved(data_block):
    return [[entry.name, entry.mode, entry.mesh_select_mode, entry.active_item, entry.slot_id, entry.timestamp,
        [item.value for item in entry.items]] for entry in data_block.select_pro.saved_selections]

def migrate(where):
    scenes.clear_scene()
    scenes.CONTEXT.scene.select_pro.saved_selections.clear()
    grid = scene.grid("Grid", 2, 2)
    scene.cube("Cube")
    for store in stores(scenes.CONTEXT.scene, where):
        store[OLD] = [SCENE_ENTRY]
    for store in stores(grid, where):
        store[OLD] = [MESH_ENTRY]
    attribute = grid.data.attributes.new("SP_Selection_3", "INT", "FACE")
    attribute.data.foreach_set("value", [1, 0, 0, 0])
    file = f"{bpy.app.tempdir}/migration_{where}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=file)
    bpy.ops.wm.open_mainfile(filepath=file)
    grid = bpy.data.objects["Grid"]
    left = [[OLD in store for store in stores(data_block, where)] for data_block in (bpy.context.scene, grid)]
    scenes.edit([grid])
    with scenes.view_3d():
        recalled = scenes.call("view3d.select_pro_recall_selection", selection_index=0)
    selection = scene.selection(grid, "FACE")
    scenes.leave_edit()
    results[where] = {
        "scene": saved(bpy.context.scene),
        "object": saved(grid),
        "attributes": sorted(name for name in grid.data.attributes.keys() if name.startswith(("SP_", "select_pro_"))),
        "old data left": left,
        "recalled": [recalled, selection],
    }

for where in ("custom", "system", "both") if bpy.app.version >= (5, 0, 0) else ("custom",):
    migrate(where)
scenes.record("results", results)
"""

MIGRATED: dict[str, Any] = {
    "scene": [["Objects", "OBJECT", "", "Grid", 0, 0, ["Grid", "Cube"]]],
    "object": [["Corner", "EDIT_MESH", "FACE", "", 3, 1, []]],
    "attributes": ["select_pro_selection_3"],
    "recalled": [["FINISHED"], [0]],
}


def test_saved_selections_from_select_pro_1_are_migrated_when_a_file_loads(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    results = outcome.results["results"]
    expected = {"custom": {**MIGRATED, "old data left": [[False], [False]]}}

    if results["system properties"]:
        expected["system"] = {**MIGRATED, "old data left": [[False], [False]]}
        expected["both"] = {**MIGRATED, "old data left": [[False, False], [False, False]]}

    assert outcome.errors == []
    assert {name: value for name, value in results.items() if name != "system properties"} == expected


# If a scene already has saved selections in the new property, the old ones
# are left as they are, so that nothing already migrated is overwritten.
def test_a_file_with_new_saved_selections_is_not_migrated_again(blender: Session, tmp_path: Path) -> None:
    script = """
scenes.clear_scene()
scene_data = scenes.CONTEXT.scene
scene_data["sp_saved_selections"] = [{"name": "Old", "mode": "OBJECT"}]
scene_data.select_pro.saved_selections.add().name = "New"
scenes.addon("modules.properties.saved_selection_migration").migrate_saved_selections()
scenes.record("names", [entry.name for entry in scene_data.select_pro.saved_selections])
scenes.record("old data left", "sp_saved_selections" in scene_data)
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results == {"names": ["New"], "old data left": True}
