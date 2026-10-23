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


# Root, A, B and C form a connected chain, and D is a child of Root that is not connected to it.
RIG = """
scenes.clear_scene()
scene = select_pro_scenes
cases = {}
rig = scene.armature("Rig", [
    ("Root", (0, 0, 0), (0, 0, 1), None, False),
    ("A", (0, 0, 1), (0, 0, 2), "Root", True),
    ("B", (0, 0, 2), (0, 0, 3), "A", True),
    ("C", (0, 0, 3), (0, 0, 4), "B", True),
    ("D", (1, 0, 0), (1, 0, 1), "Root", False),
])
"""


def test_parent_child_steps_along_the_chain_in_edit_mode(blender: Session, tmp_path: Path) -> None:
    script = RIG + """
scenes.edit([rig])

def case(name, bones, **properties):
    scene.select_edit_bones(rig, bones)
    with scenes.view_3d():
        scenes.call("armature.select_pro_select_parent_child", **properties)
    cases[name] = scene.selected_edit_bones(rig)

case("down", ["A"], step_count=1)
case("down, extended", ["A"], step_count=2, extend_selection=True)
case("up", ["B"], step_count=-1)
case("up from a bone that is not connected", ["D"], step_count=-1)
case("flipped", ["B"], step_count=1, flip_direction=True)
case("every child", ["Root"], step_count=1, all_descendants=True)
case("past the end of the chain", ["A"], step_count=5)
cases["active"] = rig.data.edit_bones.active.name
scenes.leave_edit()
scenes.record("cases", cases)
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["cases"] == {
        "down": ["B"],
        "down, extended": ["A", "B", "C"],
        "up": ["A"],
        "up from a bone that is not connected": ["D"],
        "flipped": ["A"],
        "every child": ["A", "D"],
        "past the end of the chain": ["C"],
        "active": "C",
    }


# From Blender 5.0, a pose bone stores its own selection, so this runs the same steps in pose mode.
def test_parent_child_steps_along_the_chain_in_pose_mode(blender: Session, tmp_path: Path) -> None:
    script = RIG + """
import bpy
scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")

def case(name, bones, **properties):
    scene.select_pose_bones(rig, bones)
    with scenes.view_3d():
        scenes.call("armature.select_pro_select_parent_child", **properties)
    cases[name] = scene.selected_pose_bones(rig)

case("down", ["A"], step_count=1)
case("up, extended", ["B"], step_count=-2, extend_selection=True)
bpy.ops.object.mode_set(mode="OBJECT")
scenes.record("cases", cases)
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["cases"] == {"down": ["B"], "up, extended": ["A", "B", "Root"]}
