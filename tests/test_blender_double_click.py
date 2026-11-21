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


from typing import Any
from pathlib import Path
from tooling.lib.blender_session import Session, run, snapshot


SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"

# Background Blender has no event to invoke an operator with, so each dispatch runs `execute` on
# a plain copy, with Shift released and then held. The dispatch's `bpy` and `run_operator` are
# replaced, so each operator it calls is recorded, and checked against the registered operators,
# instead of run. A failing operator raises the error Blender raises for a bad context.
SCRIPT = """
import bpy
scenes.clear_scene()
scene = select_pro_scenes
tool_settings = scenes.CONTEXT.tool_settings
preferences = scenes.preferences()
GROUPS = {
    "object": "object", "mesh": "edit_mesh", "uv": "edit_uv", "curve": "edit_curve", "lattice": "edit_lattice",
    "armature": "edit_armature", "pose": "pose",
}
choices = {}

class Recorder:
    def __init__(self):
        self.calls = scenes.OperatorCalls()
        self.log = []
        self.fail = False
        self.ops = self
        self.ed = self

    def __getattr__(self, name):
        return getattr(bpy, name)

    def undo_push(self, message):
        self.log.append(["undo", message])

        return {"FINISHED"}

    def run_operator(self, idname, *arguments, **properties):
        if self.fail:
            raise RuntimeError("Operator bpy.ops.%s.poll() failed, context is incorrect" % idname)
        category, name = idname.split(".")
        getattr(getattr(self.calls.ops, category), name)(*arguments, **properties)
        self.log.append([idname, list(arguments), dict(sorted(properties.items())), self.calls.calls[-1][1]])

        return {"FINISHED"}

def execute(instance, recorder, editor):
    DISPATCH = scenes.addon(f"modules.{GROUPS[instance.bl_idname.split('.')[0]]}.double_click_dispatch")
    reports = []
    instance.report = lambda kinds, text: reports.append(text)
    run_operator = DISPATCH.run_operator
    DISPATCH.bpy = recorder
    DISPATCH.run_operator = recorder.run_operator
    try:
        with editor():
            result = instance.execute(scenes.CONTEXT)
    finally:
        DISPATCH.bpy = bpy
        DISPATCH.run_operator = run_operator

    return [sorted(result), recorder.log, reports]

def dispatch(name, idname, preference, editor=scenes.view_3d):
    instance = scenes.plain_instance(scenes.operator_classes()[idname])
    for item in preferences.bl_rna.properties[preference].enum_items:
        setattr(preferences, preference, item.identifier)
        for shift in (False, True):
            instance._shift = shift
            label = f"{name} {item.identifier}" + (" shift" if shift else "")
            choices[label] = execute(instance, Recorder(), editor)
    instance._shift = False
    failing = Recorder()
    failing.fail = True
    choices[f"{name} failure"] = execute(instance, failing, editor)

boxes = [scene.cube(f"Box{index}") for index in range(2)]
scenes.make_active(boxes)
dispatch("object", "object.select_pro_double_click", "double_click_object_operator")

grid = scene.uv_quads("Grid", [(0, 0, 0.2, 0.2), (0.5, 0, 0.7, 0.2)])
scenes.edit([grid])
for domain in scene.DOMAINS:
    scene.select(grid, domain, [(0, 1)] if domain == "EDGE" else [0])
    preference = f"double_click_edit_mesh_{domain.lower()}_operator"
    dispatch(f"mesh {domain}", "mesh.select_pro_double_click", preference)
tool_settings.use_uv_select_sync = False
scene.select_uvs(grid, [0])
for mode in ("VERTEX", "EDGE", "FACE", "ISLAND"):
    if bpy.app.version >= (5, 0, 0):
        tool_settings.use_uv_select_island = mode == "ISLAND"
        tool_settings.uv_select_mode = "FACE" if mode == "ISLAND" else mode
    else:
        tool_settings.uv_select_mode = mode
    dispatch(f"uv {mode}", "uv.select_pro_double_click", f"double_click_edit_uv_{mode.lower()}_operator",
        scenes.uv_editor)
scenes.leave_edit()

curve = scene.curve("Path", 3)
scenes.edit([curve])
scene.select_curve_points(curve, ["0:0"])
dispatch("curve", "curve.select_pro_double_click", "double_click_edit_curve_operator")
scenes.leave_edit()

lattice = scene.lattice("Lattice", 3)
scenes.edit([lattice])
scene.select_lattice_points(lattice, [13])
dispatch("lattice", "lattice.select_pro_double_click", "double_click_edit_lattice_operator")
scenes.leave_edit()

rig = scene.armature("Rig", [("Root", (0, 0, 0), (0, 0, 1), None, False), ("A", (0, 0, 1), (0, 0, 2), "Root", True)])
scenes.edit([rig])
scene.select_edit_bones(rig, ["A"])
dispatch("armature", "armature.select_pro_double_click", "double_click_edit_armature_operator")
scenes.leave_edit()
scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")
scene.select_pose_bones(rig, ["A"])
dispatch("pose", "pose.select_pro_double_click", "double_click_pose_operator")
bpy.ops.object.mode_set(mode="OBJECT")

scenes.record("choices", choices)
"""


# Each choice calls one registered operator with properties it has, and the snapshot holds every call, its
# properties and its undo push. Doing nothing passes the click through, and a failing operator is reported.
def test_every_double_click_choice_matches_the_snapshot(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    choices = outcome.results["choices"]
    modes = ["object", "mesh VERTEX", "mesh EDGE", "mesh FACE", "curve", "lattice", "armature", "pose"]
    modes += ["uv VERTEX", "uv EDGE", "uv FACE", "uv ISLAND"]

    assert outcome.errors == []
    assert {name: choice for name, choice in choices.items() if not is_expected(name, choice)} == {}
    assert {name.removesuffix(" shift").rsplit(" ", 1)[0] for name in choices} == set(modes)
    assert choices == snapshot(SNAPSHOTS / "double_click.json", choices)


# A choice is the dispatch's result, the operator it called and any undo push, and its reports.
def is_expected(name: str, choice: list[Any]) -> bool:
    result, log, reports = choice
    calls = [entry for entry in log if entry[0] != "undo"]

    if name.endswith(" failure"):
        return result == ["FINISHED"] and calls == [] and len(reports) == 1

    if " NOTHING" in name:
        return result == ["PASS_THROUGH"] and log == [] and reports == []

    return result == ["FINISHED"] and len(calls) == 1 and calls[0][3] == [] and reports == []


# If remembering is on, a double-click run saves its pinned properties for the session,
# and the next double-click run starts from them. Resetting the defaults forgets them.
def test_double_click_runs_remember_their_settings(blender: Session, tmp_path: Path) -> None:
    script = """
scenes.clear_scene()
scene = select_pro_scenes
preferences = scenes.preferences()
operator = scenes.operator_classes()["object.select_pro_select_similar_size"]
boxes = [scene.cube(f"Box{index}") for index in range(2)]
scenes.make_active(boxes)

def restored():
    instance = scenes.plain_instance(operator)
    instance.invoked_via_double_click = True
    instance.size_method = "VOLUME"
    instance.tolerance = 25.0
    instance._restore_pinned_properties(scenes.CONTEXT)
    return [instance.size_method, instance.tolerance]

with scenes.view_3d():
    scenes.call(operator.bl_idname, size_method="DIMENSIONS", tolerance=50.0, invoked_via_double_click=True)
scenes.record("remembered", restored())
scenes.call("wm.select_pro_reset_double_click_defaults")
scenes.record("after reset", restored())
preferences.remember_double_click_operator_settings = False
with scenes.view_3d():
    scenes.call(operator.bl_idname, size_method="DIMENSIONS", tolerance=60.0, invoked_via_double_click=True)
preferences.remember_double_click_operator_settings = True
scenes.record("not remembered", restored())
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results == {
        "remembered": ["DIMENSIONS", 50.0],
        "after reset": ["VOLUME", 25.0],
        "not remembered": ["VOLUME", 25.0],
    }
