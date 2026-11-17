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


# Each case runs the toggle twice, from a partial selection, and records the selection after each run. The first
# run selects everything that is visible, and the second deselects it, because everything is then selected.
SCRIPT = """
import bpy
scenes.clear_scene()
scene = select_pro_scenes
cases = {}

def toggle_twice(name, read, editor=scenes.view_3d):
    runs = []
    for _ in range(2):
        with editor():
            scenes.call("view3d.select_pro_toggle_selection")
        runs.append(read())
    cases[name] = runs

first, second = scene.cube("First"), scene.cube("Second")
hidden, unselectable = scene.cube("Hidden"), scene.cube("Unselectable")
hidden.hide_set(True)
unselectable.hide_select = True
scenes.make_active([first])
toggle_twice("objects", scene.selected_objects)
scenes.clear_scene()

grid = scene.grid("Grid", 2, 2)
scenes.edit([grid])
scene.select(grid, "VERTEX", [0])
toggle_twice("mesh vertices", lambda: scene.selection(grid, "VERTEX"))
scenes.leave_edit()

rig = scene.armature("Rig", [("Root", (0, 0, 0), (0, 0, 1), None, False), ("Tip", (0, 0, 1), (0, 0, 2), "Root", True)])
scenes.edit([rig])
scene.select_edit_bones(rig, ["Root"])
rig.data.edit_bones.active = rig.data.edit_bones["Root"]
toggle_twice("edit bones", lambda: [scene.selected_edit_bones(rig), rig.data.edit_bones.active is None])
scenes.leave_edit()

scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")
scene.select_pose_bones(rig, ["Root"])
rig.data.bones.active = rig.data.bones["Root"]
toggle_twice("pose bones", lambda: [scene.selected_pose_bones(rig), rig.data.bones.active is None])
bpy.ops.object.mode_set(mode="OBJECT")

curve = scene.curve("Curve", 2)
scenes.edit([curve])
scene.select_curve_points(curve, ["0:0"])
toggle_twice("curve points", lambda: scene.selected_curve_points(curve))
scenes.leave_edit()

lattice = scene.lattice("Lattice", 2)
scenes.edit([lattice])
scene.select_lattice_points(lattice, [0])
toggle_twice("lattice points", lambda: scene.selected_lattice_points(lattice))
scenes.leave_edit()

quads = scene.uv_quads("Quads", [(0, 0, 0.2, 0.2), (0.5, 0, 0.7, 0.2)])
scenes.edit([quads])
scenes.CONTEXT.tool_settings.use_uv_select_sync = False
scene.select_uvs(quads, [0])
toggle_twice("uv faces", lambda: scene.uv_selection(quads, False), scenes.uv_editor)
scenes.leave_edit()

scenes.record("cases", cases)
"""


def test_smart_select_toggle_selects_everything_then_nothing_in_each_mode(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)

    assert outcome.errors == []
    assert outcome.results["cases"] == {
        "objects": [["First", "Second"], []],
        "mesh vertices": [list(range(9)), []],
        "edit bones": [[["Root", "Tip"], False], [[], True]],
        "pose bones": [[["Root", "Tip"], False], [[], True]],
        "curve points": [["0:0", "0:1", "1:0", "1:1"], []],
        "lattice points": [list(range(8)), []],
        "uv faces": [[0, 1], []],
    }


def test_resetting_the_prediction_cache_clears_tokens_and_thresholds(blender: Session, tmp_path: Path) -> None:
    script = """
cache = scenes.addon("common.predict_cache")
engine = scenes.addon("common.predict_engine")
predictor = scenes.addon("modules.ui.predict_menu").object_mode_predictor
cache.update("OBJECT", predictor, ["SCENE::HAS_CAMERAS"])
engine.AUTOMATIC_LIMITS["OBJECT"] = 10
scenes.call("wm.select_pro_reset_prediction_cache")
tokens, stale = cache.get_tokens("OBJECT", predictor), cache.is_stale("OBJECT", predictor)
scenes.record("reset", [tokens, stale, engine.AUTOMATIC_LIMITS])
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["reset"] == [None, True, {}]


# Each operator, run from a script in each scene where its poll passes, finishes or reports
# a message. Opening the config folder starts the system's file manager, so it is left out.
def test_no_operator_lets_an_exception_escape_when_run_from_a_script(blender: Session, tmp_path: Path) -> None:
    script = 'scenes.record("escaped", scenes.sweep_operators(skipped=["wm.select_pro_open_config_folder"]))\n'

    assert run(blender, script, tmp_path).results["escaped"] == []
