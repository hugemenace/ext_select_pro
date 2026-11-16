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
from tooling.lib.blender_session import Session, run, snapshot


SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"
CONSOLE = "no operator wm.console_toggle"

# Each state records the tokens the main menu's predictions give, and everything the main menu and the pie menu draw.
# The first pie slot of every mode shows the predictions list, so the pie's predictions are drawn too. The cache is
# cleared before each state, so a state never shows the tokens of the one before it. Automatic prediction skipping
# depends on how long the predictions take, so it is turned off. In the state that tests automatic skipping, the
# clock moves forward one second each time the clock is read, so every prediction run takes longer than the limit.
SCRIPT = """
import sys
import bpy
import time
import contextlib
scenes.clear_scene()
scene = select_pro_scenes
preferences = scenes.preferences()
cache = scenes.addon("modules.predict.prediction_cache")
engine = scenes.addon("modules.predict.predict_menu_base")
predict_menu = scenes.addon("modules.ui.predict_menu")
classes = scenes.addon_classes()
menu, pie = classes["SELECT_PRO_MT_predict"], classes["SELECT_PRO_MT_pie"]
preferences.enable_auto_prediction_threshold = False
for name in preferences.bl_rna.properties.keys():
    if name.startswith("pie_") and name.endswith("_slot_1"):
        setattr(preferences, name, "PREDICT_LIST")
states = {}

def capture(name, editor="VIEW_3D"):
    cache.clear()
    scenes.CONTEXT.view_layer.update()
    drawn_menu = scenes.record_draw(menu, editor)
    tokens = scene.predicted_tokens(editor)
    drawn_pie = scenes.record_draw(pie, editor)
    states[name] = {"tokens": sorted(tokens), "menu": drawn_menu, "pie": drawn_pie}

@contextlib.contextmanager
def settings(**values):
    originals = {name: getattr(preferences, name) for name in values}
    for name, value in values.items():
        setattr(preferences, name, value)
    try:
        yield
    finally:
        for name, value in originals.items():
            setattr(preferences, name, value)
        engine.AUTOMATIC_LIMITS.clear()

@contextlib.contextmanager
def patched(attribute, value):
    module = scenes.module_name()
    modules = [loaded for name, loaded in sys.modules.items() if name.startswith(module) and hasattr(loaded, attribute)]
    originals = [getattr(loaded, attribute) for loaded in modules]
    for loaded in modules:
        setattr(loaded, attribute, value)
    try:
        yield
    finally:
        for loaded, original in zip(modules, originals):
            setattr(loaded, attribute, original)

class SlowClock:
    def __init__(self):
        self.now = 0.0

    def perf_counter(self):
        self.now += 1.0
        return self.now

def fail(context, metadata):
    raise RuntimeError("The predictor failed")

def deselect_all():
    for obj in scenes.CONTEXT.scene.objects:
        obj.select_set(False)
    scenes.CONTEXT.view_layer.objects.active = None

def link(obj):
    scenes.CONTEXT.scene.collection.objects.link(obj)
    return obj

root = scene.cube("Root")
child = scene.cube("Child", parent=root)
scene.cube("Sibling", parent=root)
left, right = scene.cube("L.Arm"), scene.cube("R.Arm")
suffixed = [scene.cube("Leg.L"), scene.cube("Leg.R")]
high, low = scene.cube("Rock_high"), scene.cube("Rock_low")
target = link(bpy.data.objects.new("Target", None))
rigged = scene.cube("Rigged", size=2.0)
rigged.modifiers.new("Mirror", "MIRROR").mirror_object = target
rigged.constraints.new("COPY_LOCATION").target = target
camera = link(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")))
scenes.CONTEXT.scene.camera = camera
link(bpy.data.objects.new("Light", bpy.data.lights.new("Light", "POINT")))

deselect_all()
capture("object mode, nothing selected")
scenes.make_active([child])
capture("object mode, a child")
scenes.make_active([left])
capture("object mode, a mirrored prefix")
scenes.make_active(suffixed[:1])
capture("object mode, a mirrored suffix")
scenes.make_active([high])
capture("object mode, a high LOD")
scenes.make_active([rigged])
capture("object mode, a modifier and a constraint with a target")
scenes.make_active([camera])
capture("object mode, the camera")
scenes.make_active([root, child, right])
capture("object mode, several objects")
scenes.make_active(list(scenes.CONTEXT.scene.objects))
capture("object mode, everything")

scenes.make_active([child])
with settings(enable_menu_prediction_grouping=False):
    capture("object mode, without grouping")
with settings(collapse_mode_submenu=False):
    capture("object mode, with the mode submenu expanded")
with settings(enable_global_pinned_items=False):
    capture("object mode, without pinned items")
with settings(enable_saved_selections=False, show_options_menu=False):
    capture("object mode, without the saved selections and options menus")
with settings(enable_predictions=False):
    capture("object mode, predictions off")
with settings(predict_max_objects=0):
    capture("object mode, predictions skipped")
with settings(predict_max_objects=0, show_predictions_skipped_notice=False):
    capture("object mode, predictions skipped without the notice")
with settings(predict_max_objects=0, force_mode_submenu_expansion_on_predictions_skip=False):
    capture("object mode, predictions skipped without expanding the mode submenu")
engine.time = SlowClock()
with settings(enable_auto_prediction_threshold=True):
    capture("object mode, predictions skipped automatically")
engine.time = time
with patched("NATIVE_AVAILABLE", False):
    capture("object mode, no native module")
predict_menu.object_mode_predictor.run_predictions = fail
capture("object mode, predictions failed")
del predict_menu.object_mode_predictor.run_predictions
scenes.clear_scene()

grid = scene.grid("Grid", 4, 4)
scene.mark_edges(grid, "SEAM", [(10, 11), (11, 12)])
scenes.edit([grid])
scene.select(grid, "VERTEX", [])
capture("edit mesh, nothing selected")
scene.select(grid, "VERTEX", [12])
capture("edit mesh, a vertex")
scene.select(grid, "VERTEX", [6, 7])
capture("edit mesh, a vertex pair")
scene.select(grid, "EDGE", [(10, 11)])
capture("edit mesh, a seam")
scene.select(grid, "EDGE", [(0, 1)])
capture("edit mesh, a boundary edge")
scene.select(grid, "EDGE", [(15, 16), (16, 17), (17, 18), (18, 19)])
capture("edit mesh, an edge loop")
scene.select(grid, "FACE", [5])
capture("edit mesh, a face")
scene.select(grid, "FACE", [5, 6, 9, 10])
capture("edit mesh, a patch of faces")
scene.select(grid, "FACE", range(16))
capture("edit mesh, every face")
with settings(predict_max_polygons=0):
    capture("edit mesh, predictions skipped")
scenes.leave_edit()
triangles = scene.mesh_object("Triangles", [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)], [(0, 1, 2), (1, 3, 2)])
scenes.edit([triangles])
scene.select(triangles, "FACE", [0, 1])
capture("edit mesh, triangles")
scenes.leave_edit()

quads = scene.uv_quads("Quads", [(0, 0, 0.2, 0.2), (0.5, 0, 0.7, 0.2)])
scenes.edit([quads])
scenes.CONTEXT.tool_settings.use_uv_select_sync = False
scene.select_uvs(quads, [0])
with scenes.uv_editor():
    capture("uv editor, a face", "IMAGE_EDITOR")
scene.select_uvs(quads, [])
with scenes.uv_editor():
    capture("uv editor, nothing selected", "IMAGE_EDITOR")
scenes.leave_edit()

curve = scene.curve("Path", 3)
scenes.edit([curve])
scene.select_curve_points(curve, ["0:0"])
capture("edit curve, a point")
scene.select_curve_points(curve, ["0:0", "0:1", "0:2", "1:0", "1:1", "1:2"])
capture("edit curve, every point")
scenes.leave_edit()

lattice = scene.lattice("Lattice", 3)
scenes.edit([lattice])
scene.select_lattice_points(lattice, [13])
capture("edit lattice, a point")
scenes.leave_edit()

bones = [("Root", (0, 0, 0), (0, 0, 1), None, False), ("Hand.L", (0, 0, 1), (1, 0, 1), "Root", True)]
rig = scene.armature("Rig", [*bones, ("Hand.R", (0, 0, 1), (-1, 0, 1), "Root", True)])
scenes.edit([rig])
scene.select_edit_bones(rig, ["Hand.L"])
capture("edit armature, a mirrored bone")
scenes.leave_edit()
scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")
scene.select_pose_bones(rig, ["Hand.L"])
capture("pose, a mirrored bone")
bpy.ops.object.mode_set(mode="OBJECT")

scenes.record("version", "{}.{}".format(*bpy.app.version))
scenes.record("states", states)
"""


# The predictions are what users see first in the menu, so what each state draws is pinned. A change to
# the tokens, the operator table or how the menus draw their predictions appears in the snapshot's diff.
def test_what_each_state_predicts_and_draws_matches_the_snapshot(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    states = outcome.results["states"]
    # Blender only has `wm.console_toggle` on Windows, so it is reported
    # missing when the failed predictions are drawn on any other platform.
    drawn = {
        f"{name}: {menu}": [
            state[menu]["state"], [problem for problem in state[menu]["problems"] if CONSOLE not in problem],
        ]
        for name, state in states.items()
        for menu in ("menu", "pie")
    }
    recorded = {
        name: {"tokens": state["tokens"], "menu": state["menu"]["items"], "pie": state["pie"]["items"]}
        for name, state in states.items()
    }

    assert outcome.errors == []
    assert {name: result for name, result in drawn.items() if result != ["drawn", []]} == {}
    assert "GLOBAL::PREDICTIONS_SKIPPED" in recorded["object mode, predictions skipped automatically"]["tokens"]
    assert "GLOBAL::PREDICTIONS_UNAVAILABLE" in recorded["object mode, no native module"]["tokens"]
    assert recorded["object mode, predictions off"]["tokens"] == []

    # The operator table differs between Blender versions, so each version has its own snapshot.
    assert recorded == snapshot(SNAPSHOTS / f"predictions-{outcome.results['version']}.json", recorded)
