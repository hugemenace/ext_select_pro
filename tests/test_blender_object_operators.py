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


# Each case makes the first object active and selects the others with it, runs the
# operator in the 3D View, and records the selected objects. Where the operator
# selects one object, it also makes that object active, so that is recorded too.
HEADER = """
scenes.clear_scene()
scene = select_pro_scenes
cases = {}

def case(name, active, others, idname, **properties):
    scenes.make_active([active, *others])
    with scenes.view_3d():
        scenes.call(idname, **properties)
    selected = scene.selected_objects()
    cases[name] = [selected, scene.active_object()] if len(selected) == 1 else selected
"""

FOOTER = """
scenes.record("cases", cases)
"""


def run_cases(blender: Session, tmp_path: Path, body: str) -> dict[str, object]:
    outcome = run(blender, HEADER + body + FOOTER, tmp_path)

    assert outcome.errors == []

    return outcome.results["cases"]


def test_hierarchy_selects_relatives_of_the_active_object(blender: Session, tmp_path: Path) -> None:
    body = """
root = scene.cube("Root")
first = scene.cube("A", parent=root)
second = scene.cube("B", parent=root)
scene.cube("Grandchild", parent=first)
for direction in ("CHILDREN", "SIBLINGS", "DESCENDANTS", "PARENT", "ANCESTORS", "ROOT", "FAMILY"):
    case(direction, first, [], "object.select_pro_select_hierarchy", direction=direction, extend=False)
case("extended", root, [], "object.select_pro_select_hierarchy", direction="CHILDREN")
case("from every selected object", first, [second], "object.select_pro_select_hierarchy", direction="CHILDREN",
    only_active_object=False, extend=False)
"""

    assert run_cases(blender, tmp_path, body) == {
        "CHILDREN": [["Grandchild"], "Grandchild"],
        "SIBLINGS": [["B"], "B"],
        "DESCENDANTS": [["Grandchild"], "Grandchild"],
        "PARENT": [["Root"], "Root"],
        "ANCESTORS": [["Root"], "Root"],
        "ROOT": [["Root"], "Root"],
        "FAMILY": ["A", "B", "Grandchild", "Root"],
        "extended": ["A", "B", "Root"],
        "from every selected object": [["Grandchild"], "Grandchild"],
    }


def test_hierarchy_keeps_the_active_object_or_makes_the_first_found_active(blender: Session, tmp_path: Path) -> None:
    body = """
root = scene.cube("Root")
children = [scene.cube(f"Child{index}", parent=root) for index in range(8)]
case("children", root, [], "object.select_pro_select_hierarchy", direction="CHILDREN", extend=False)
cases["children active"] = scene.active_object()
case("family", children[5], [], "object.select_pro_select_hierarchy", direction="FAMILY", extend=False)
cases["family active"] = scene.active_object()
"""

    results = run_cases(blender, tmp_path, body)

    assert results["children active"] == "Child0"
    assert results["family active"] == "Child5"


def test_similar_name_ignores_common_affixes(blender: Session, tmp_path: Path) -> None:
    body = """
for name in ("Bolt", "Bolt.001", "Bolt_high", "Boot", "Nut"):
    scene.cube(name)
bolt = scenes.CONTEXT.scene.objects["Bolt"]
case("without affixes", bolt, [], "object.select_pro_select_similar_name")
case("exact", bolt, [], "object.select_pro_select_similar_name", ignore_common_affixes=False)
case("one edit away", bolt, [], "object.select_pro_select_similar_name", similarity_score=1)
"""

    assert run_cases(blender, tmp_path, body) == {
        "without affixes": ["Bolt", "Bolt.001", "Bolt_high"],
        "exact": [["Bolt"], "Bolt"],
        "one edit away": ["Bolt", "Bolt.001", "Bolt_high", "Boot"],
    }


# Flat has the same volume as the unit cubes in other proportions. Scaled is a unit cube scaled to the size of Big.
def test_similar_size_compares_volume_or_dimensions(blender: Session, tmp_path: Path) -> None:
    body = """
small, same, big, scaled, flat = (scene.cube(name, size) for name, size in
    (("Small", 1.0), ("Same", 1.0), ("Big", 2.0), ("Scaled", 1.0), ("Flat", 1.0)))
scaled.scale = (2, 2, 2)
flat.scale = (2, 2, 0.25)
import bpy
lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "POINT"))
scenes.CONTEXT.scene.collection.objects.link(lamp)
scenes.CONTEXT.view_layer.update()
case("volume", small, [], "object.select_pro_select_similar_size")
case("dimensions", small, [], "object.select_pro_select_similar_size", size_method="DIMENSIONS")
case("without scale", small, [], "object.select_pro_select_similar_size", ignore_scale=True)
case("from every selected object", small, [big, lamp], "object.select_pro_select_similar_size",
    only_active_object=False)
"""

    assert run_cases(blender, tmp_path, body) == {
        "volume": ["Flat", "Same", "Small"],
        "dimensions": ["Same", "Small"],
        "without scale": ["Flat", "Same", "Scaled", "Small"],
        "from every selected object": ["Big", "Flat", "Lamp", "Same", "Scaled", "Small"],
    }
