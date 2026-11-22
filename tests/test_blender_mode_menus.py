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


from pathlib import Path
from tooling.lib.blender_session import Session, run


# The mode submenus are the only place to find a tool while the predictions are off, skipped or failed, so each of
# Select Pro's tools must be in its mode's submenu or one of the menus inside it. A submenu's entries can depend on the
# select mode, so each mode's menus are drawn in every select mode. The selection toggle is a pinned item, not a tool.
SCRIPT = """
import bpy
scenes.clear_scene()
scene = select_pro_scenes
classes = scenes.addon_classes()
operators = scenes.addon("modules.config.operator_table").OPERATORS
predict_menu = classes["SELECT_PRO_MT_predict"]
toggle = operators["OBJECT"]["SP_SMART_SELECT_TOGGLE"]["DEFAULT"]["operator"]
drawn = {}
tools = {}

def operators_in(menu, editor):
    found = set()
    for item in scenes.record_draw(classes[menu], editor)["items"]:
        if "operator" in item:
            found.add(item["operator"])
        elif "menu" in item and item["menu"] in classes:
            found |= operators_in(item["menu"], editor)
    return found

def capture(mode, editor="VIEW_3D"):
    tools[mode] = sorted({
        entry["operator"]
        for variants in operators[mode].values()
        for entry in variants.values()
        if entry is not None and ".select_pro_" in entry["operator"] and entry["operator"] != toggle
    })
    submenus = predict_menu.mode_config[mode]["submenus"]
    found = drawn.setdefault(mode, set())
    for submenu in submenus:
        found |= operators_in(submenu["idname"], editor)

capture("OBJECT")

grid = scene.grid("Grid", 4, 4)
scenes.edit([grid])
for domain in ("VERTEX", "EDGE", "FACE"):
    scene.select(grid, domain, [])
    capture("EDIT_MESH")
uv_select_modes = scenes.CONTEXT.tool_settings.bl_rna.properties["uv_select_mode"].enum_items.keys()
for mode in uv_select_modes:
    scenes.CONTEXT.tool_settings.uv_select_mode = mode
    with scenes.uv_editor():
        capture("EDIT_UV", "IMAGE_EDITOR")
scenes.leave_edit()

for name, build in (("EDIT_CURVE", scene.curve), ("EDIT_LATTICE", scene.lattice)):
    obj = build(name, 3)
    scenes.edit([obj])
    capture(name)
    scenes.leave_edit()

rig = scene.armature("Rig", [("Root", (0, 0, 0), (0, 0, 1), None, False)])
scenes.edit([rig])
capture("EDIT_ARMATURE")
scenes.leave_edit()
scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")
capture("POSE")
bpy.ops.object.mode_set(mode="OBJECT")

scenes.record("tools", tools)
scenes.record("drawn", {mode: sorted(found) for mode, found in drawn.items()})
"""


def test_every_tool_is_in_its_mode_submenu(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    tools, drawn = outcome.results["tools"], outcome.results["drawn"]
    missing = {mode: sorted(set(idnames) - set(drawn[mode])) for mode, idnames in tools.items()}

    assert outcome.errors == []
    assert {mode: idnames for mode, idnames in missing.items() if idnames} == {}
