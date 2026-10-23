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
from tooling.lib.blender_session import Session, run


# Each case runs the toggle twice, from a partial selection, and records the selection after each run. The first
# run selects everything that is visible, and the second deselects it, because everything is then selected.
SCRIPT = """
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

curve = scene.curve("Curve", 2)
scenes.edit([curve])
scene.select_curve_points(curve, ["0:0"])
toggle_twice("curve points", lambda: scene.selected_curve_points(curve))
scenes.leave_edit()

scenes.record("cases", cases)
"""


def test_smart_select_toggle_selects_everything_then_nothing_in_each_mode(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)

    assert outcome.errors == []
    assert outcome.results["cases"] == {
        "objects": [["First", "Second"], []],
        "mesh vertices": [list(range(9)), []],
        "curve points": [["0:0", "0:1", "1:0", "1:1"], []],
    }


def test_resetting_the_prediction_cache_clears_tokens_and_thresholds(blender: Session, tmp_path: Path) -> None:
    script = """
cache = scenes.addon("modules.predict.prediction_cache")
menu_base = scenes.addon("modules.predict.predict_menu_base")
cache.update("OBJECT", ["SCENE::HAS_CAMERAS"])
menu_base.AUTOMATIC_LIMITS["OBJECT"] = 10
scenes.call("wm.select_pro_reset_prediction_cache")
scenes.record("reset", [cache.get_tokens("OBJECT"), cache.is_stale("OBJECT"), menu_base.AUTOMATIC_LIMITS])
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["reset"] == [None, True, {}]
