# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import pytest

from typing import Any
from pathlib import Path
from tooling.lib.blender_session import Session, run


# The first selection is saved. Before each recall the second selection is made, so each boolean is
# recalled against it. The saved entry is recorded, then every saved selection for the mode is cleared.
HEADER = """
scenes.clear_scene()
scene = select_pro_scenes
results = {}

def save_and_recall(owner, read, first, second):
    first()
    with scenes.view_3d():
        scenes.call("view3d.select_pro_save_selection", name="")
    for operation in ("NONE", "UNION", "DIFFERENCE", "DIFFERENCE_REVERSED", "INTERSECTION"):
        second()
        with scenes.view_3d():
            scenes.call("view3d.select_pro_recall_selection", selection_index=0, boolean_operation=operation)
        results[operation] = read()
    saved = owner.select_pro.saved_selections[0]
    results["saved"] = [saved.name, saved.mode, saved.mesh_select_mode, saved.active_item, [item.value for item in
        saved.items]]
    with scenes.view_3d():
        scenes.call("view3d.select_pro_clear_saved_selections")
    results["left after clearing"] = len(owner.select_pro.saved_selections)
"""

FOOTER = """
scenes.record("results", results)
"""

OBJECTS = """
boxes = [scene.cube(f"Box{index}") for index in range(3)]
save_and_recall(scenes.CONTEXT.scene, scene.selected_objects, lambda: scenes.make_active([boxes[1], boxes[0]]),
    lambda: scenes.make_active([boxes[2], boxes[1]]))
"""

CURVE = """
curve = scene.curve("Path", 4)
scenes.edit([curve])
save_and_recall(curve, lambda: scene.selected_curve_points(curve),
    lambda: scene.select_curve_points(curve, ["0:0", "1:1"]), lambda: scene.select_curve_points(curve, ["1:1", "1:2"]))
"""

ARMATURE = """
rig = scene.armature("Rig", [("Root", (0, 0, 0), (0, 0, 1), None, False), ("A", (0, 0, 1), (0, 0, 2), "Root", True),
    ("B", (0, 0, 2), (0, 0, 3), "A", True)])
scenes.edit([rig])
save_and_recall(rig, lambda: scene.selected_edit_bones(rig), lambda: scene.select_edit_bones(rig, ["Root", "A"]),
    lambda: scene.select_edit_bones(rig, ["A", "B"]))
"""

POSE = """
import bpy
rig = scene.armature("Rig", [("Root", (0, 0, 0), (0, 0, 1), None, False), ("A", (0, 0, 1), (0, 0, 2), "Root", True),
    ("B", (0, 0, 2), (0, 0, 3), "A", True)])
scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")
save_and_recall(rig, lambda: scene.selected_pose_bones(rig), lambda: scene.select_pose_bones(rig, ["Root", "A"]),
    lambda: scene.select_pose_bones(rig, ["A", "B"]))
"""

LATTICE = """
lattice = scene.lattice("Lattice", 3)
scenes.edit([lattice])
save_and_recall(lattice, lambda: scene.selected_lattice_points(lattice),
    lambda: scene.select_lattice_points(lattice, [0, 1]), lambda: scene.select_lattice_points(lattice, [1, 2]))
"""


# The first selection is saved, and the second is current when each boolean is recalled.
def booleans(first: set[Any], second: set[Any]) -> dict[str, list[Any]]:
    return {
        "NONE": as_read(first),
        "UNION": as_read(first | second),
        "DIFFERENCE": as_read(second - first),
        "DIFFERENCE_REVERSED": as_read(first - second),
        "INTERSECTION": as_read(first & second),
    }


# Edges are given as tuples so that they fit in a set, and they are read back as lists.
def as_read(values: set[Any]) -> list[Any]:
    return [list(value) if isinstance(value, tuple) else value for value in sorted(values)]


def mesh(domain: str, first: list[object], second: list[object]) -> str:
    return f"""
grid = scene.grid("Grid", 4, 4)
scenes.edit([grid])
save_and_recall(grid, lambda: scene.selection(grid, {domain!r}), lambda: scene.select(grid, {domain!r}, {first!r}),
    lambda: scene.select(grid, {domain!r}, {second!r}))
"""


@pytest.mark.parametrize(
    ("scene", "expected"),
    [
        (OBJECTS, {**booleans({"Box0", "Box1"}, {"Box1", "Box2"}),
            "saved": ["Selection (2 Objects)", "OBJECT", "", "Box1", ["Box0", "Box1"]]}),
        (mesh("VERTEX", [0, 1], [1, 2]), {**booleans({0, 1}, {1, 2}),
            "saved": ["Selection (2 Vertices)", "EDIT_MESH", "VERTEX", "", []]}),
        (mesh("EDGE", [(0, 1), (1, 2)], [(1, 2), (2, 3)]), {**booleans({(0, 1), (1, 2)}, {(1, 2), (2, 3)}),
            "saved": ["Selection (2 Edges)", "EDIT_MESH", "EDGE", "", []]}),
        (mesh("FACE", [0, 1], [1, 2]), {**booleans({0, 1}, {1, 2}),
            "saved": ["Selection (2 Faces)", "EDIT_MESH", "FACE", "", []]}),
        (CURVE, {**booleans({"0:0", "1:1"}, {"1:1", "1:2"}),
            "saved": ["Selection (2 Points)", "EDIT_CURVE", "", "", ["0:0", "1:1"]]}),
        (ARMATURE, {**booleans({"Root", "A"}, {"A", "B"}),
            "saved": ["Selection (2 Bones)", "EDIT_ARMATURE", "", "A", ["Root", "A"]]}),
        (POSE, {**booleans({"Root", "A"}, {"A", "B"}),
            "saved": ["Selection (2 Bones)", "POSE", "", "A", ["Root", "A"]]}),
        (LATTICE, {**booleans({0, 1}, {1, 2}),
            "saved": ["Selection (2 Points)", "EDIT_LATTICE", "", "", ["0", "1"]]}),
    ],
    ids=["object", "vertices", "edges", "faces", "curve", "armature", "pose", "lattice"],
)
def test_a_saved_selection_is_recalled_with_each_boolean(
    blender: Session, tmp_path: Path, scene: str, expected: dict[str, object]
) -> None:
    outcome = run(blender, HEADER + scene + FOOTER, tmp_path)

    assert outcome.errors == []
    assert outcome.results["results"] == {**expected, "left after clearing": 0}


# A mesh selection is saved as an integer attribute on the mesh, so it outlasts edit
# mode. If the attribute is removed, recalling the selection removes the saved entry too.
def test_a_saved_mesh_selection_is_kept_on_the_mesh(blender: Session, tmp_path: Path) -> None:
    script = HEADER + """
grid = scene.grid("Grid", 4, 4)
scenes.edit([grid])
scene.select(grid, "FACE", [0, 1])
with scenes.view_3d():
    scenes.call("view3d.select_pro_save_selection", name="Kept")
scenes.leave_edit()
results["attributes"] = [
    attribute.name for attribute in grid.data.attributes if attribute.name.startswith("select_pro_")
]
scenes.edit([grid])
scene.select(grid, "FACE", [5])
with scenes.view_3d():
    scenes.call("view3d.select_pro_recall_selection", selection_index=0)
results["recalled"] = scene.selection(grid, "FACE")
scenes.leave_edit()
grid.data.attributes.remove(grid.data.attributes["select_pro_selection_1"])
scenes.edit([grid])
with scenes.view_3d():
    results["without the attribute"] = scenes.call("view3d.select_pro_recall_selection", selection_index=0)
results["left"] = [saved.name for saved in grid.select_pro.saved_selections]
""" + FOOTER
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["results"] == {
        "attributes": ["select_pro_selection_1"],
        "recalled": [0, 1],
        "without the attribute": ["CANCELLED"],
        "left": [],
    }
