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


# Background Blender has no event to invoke an operator with, so each dispatch runs
# `execute` on a plain copy. The dispatch module's `bpy` is replaced, so every operator
# the dispatch calls is checked against the registered operators instead of run.
SCRIPT = """
import bpy
scenes.clear_scene()
scene = select_pro_scenes
tool_settings = scenes.CONTEXT.tool_settings
preferences = scenes.preferences()
choices = {}

def recording(calls):
    def run_operator(idname, *arguments, **properties):
        category, name = idname.split(".")

        return getattr(getattr(calls.ops, category), name)(*arguments, **properties)

    return run_operator

def dispatch(name, group, idname, preference, editor=scenes.view_3d):
    module = scenes.addon(f"modules.{group}.double_click_dispatch")
    run_operator = module.run_operator
    calls = scenes.OperatorCalls()
    reports = []
    instance = scenes.plain_instance(scenes.operator_classes()[idname])
    instance.report = lambda kinds, text: reports.append(text)
    module.bpy = calls
    module.run_operator = recording(calls)
    try:
        for item in preferences.bl_rna.properties[preference].enum_items:
            setattr(preferences, preference, item.identifier)
            calls.calls.clear()
            reports.clear()
            with editor():
                result = instance.execute(scenes.CONTEXT)
            choices[f"{name} {item.identifier}"] = [sorted(result), list(calls.calls), list(reports)]
    finally:
        module.bpy = bpy
        module.run_operator = run_operator

boxes = [scene.cube(f"Box{index}") for index in range(2)]
scenes.make_active(boxes)
dispatch("object", "object", "object.select_pro_double_click", "double_click_object_operator")

grid = scene.uv_quads("Grid", [(0, 0, 0.2, 0.2), (0.5, 0, 0.7, 0.2)])
scenes.edit([grid])
for domain in scene.DOMAINS:
    scene.select(grid, domain, [(0, 1)] if domain == "EDGE" else [0])
    preference = f"double_click_edit_mesh_{domain.lower()}_operator"
    dispatch(f"mesh {domain}", "edit_mesh", "mesh.select_pro_double_click", preference)
tool_settings.use_uv_select_sync = False
scene.select_uvs(grid, [0])
for mode in ("VERTEX", "EDGE", "FACE", "ISLAND"):
    if bpy.app.version >= (5, 0, 0):
        tool_settings.use_uv_select_island = mode == "ISLAND"
        tool_settings.uv_select_mode = "FACE" if mode == "ISLAND" else mode
    else:
        tool_settings.uv_select_mode = mode
    dispatch(f"uv {mode}", "edit_uv", "uv.select_pro_double_click", f"double_click_edit_uv_{mode.lower()}_operator",
        scenes.uv_editor)
scenes.leave_edit()

curve = scene.curve("Path", 3)
scenes.edit([curve])
scene.select_curve_points(curve, ["0:0"])
dispatch("curve", "edit_curve", "curve.select_pro_double_click", "double_click_edit_curve_operator")
scenes.leave_edit()

lattice = scene.lattice("Lattice", 3)
scenes.edit([lattice])
scene.select_lattice_points(lattice, [13])
dispatch("lattice", "edit_lattice", "lattice.select_pro_double_click", "double_click_edit_lattice_operator")
scenes.leave_edit()

rig = scene.armature("Rig", [("Root", (0, 0, 0), (0, 0, 1), None, False), ("A", (0, 0, 1), (0, 0, 2), "Root", True)])
scenes.edit([rig])
scene.select_edit_bones(rig, ["A"])
dispatch("armature", "edit_armature", "armature.select_pro_double_click", "double_click_edit_armature_operator")
scenes.leave_edit()
scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")
scene.select_pose_bones(rig, ["A"])
dispatch("pose", "pose", "pose.select_pro_double_click", "double_click_pose_operator")
bpy.ops.object.mode_set(mode="OBJECT")

scenes.record("choices", choices)
"""


# Each choice calls one operator that is registered, with properties it has. Doing nothing passes the click through.
def test_every_double_click_choice_calls_an_operator_that_accepts_its_properties(
    blender: Session, tmp_path: Path
) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    choices = outcome.results["choices"]
    modes = ["object", "mesh VERTEX", "mesh EDGE", "mesh FACE", "curve", "lattice", "armature", "pose"]
    modes += ["uv VERTEX", "uv EDGE", "uv FACE", "uv ISLAND"]

    assert outcome.errors == []
    assert {name: choice for name, choice in choices.items() if not is_expected(name, choice)} == {}
    assert {name.rsplit(" ", 1)[0] for name in choices} == set(modes)


# A choice is the dispatch's result, the operators it called with any unknown properties, and its reports.
def is_expected(name: str, choice: list[list[Any]]) -> bool:
    result, calls, reports = choice

    if name.endswith(" NOTHING"):
        return result == ["PASS_THROUGH"] and calls == [] and reports == []

    return len(calls) == 1 and calls[0] == [calls[0][0], []] and reports == []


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
