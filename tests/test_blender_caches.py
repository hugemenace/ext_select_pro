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


# The mesh operators keep their analysis of the last mesh, keyed by the object's name, and a depsgraph handler clears
# it when that object's geometry changes. Each case runs an operator, changes the mesh outside the add-on, then runs
# the operator again. The mesh data is named differently from its object, so the handler has to match the object.
SCRIPT = """
scenes.clear_scene()
scene = select_pro_scenes
cases = {}

def case(name, obj, domain, elements, idname, change, **properties):
    obj.data.name = obj.name + " data"
    scenes.edit([obj])
    before = scene.run(obj, domain, elements, idname, **properties)
    scene.change_mesh(obj, change)
    cases[name] = [before, scene.run(obj, domain, elements, idname, **properties)]
    scenes.leave_edit()

grid = lambda name: scene.grid(name, 4, 4)
strip = lambda name, length: scene.grid(name, length, 1)
middle_column = [(2, 7), (7, 12), (12, 17), (17, 22)]

case("grow", strip("Grow", 10), "FACE", [0], "mesh.select_pro_select_grow_shrink", scene.split_edge((2, 13)),
    step_count=3, face_step=False)
case("proximity", grid("Proximity"), "VERTEX", [12], "mesh.select_pro_select_vertices_by_proximity",
    scene.move_vertices([13], (0, 0, 5)), radius=1.0)
case("path", grid("Path"), "EDGE", [(10, 11)], "mesh.select_pro_select_contiguous_edge_path",
    scene.mark_seams([(12, 13)]), ignore_marks=False)
case("surface", grid("Surface"), "FACE", [0], "mesh.select_pro_select_face_surface", scene.mark_seams(middle_column))
case("direction", grid("Direction"), "FACE", [0], "mesh.select_pro_select_similar_face_direction",
    scene.move_vertices([24], (0, 0, 5)))
case("islands", strip("Islands", 4), "FACE", [0], "mesh.select_pro_select_similar_face_islands",
    scene.split_edge((1, 6)))
case("similar", strip("Similar", 4), "FACE", [0], "mesh.select_pro_select_similar_element",
    scene.move_vertices([4, 9], (2, 0, 0)), check_connected=0)
case("pattern", strip("Pattern", 6), "FACE", [0, 1], "mesh.select_pro_select_element_pattern",
    scene.split_edge((3, 10)))
case("quad loops", grid("Loops"), "EDGE", [(5, 6), (6, 7), (7, 8), (8, 9)], "mesh.select_pro_select_similar_quad_loops",
    scene.move_vertices([12], (0, 0, 0.5)))

moved = grid("Moved")
before = scene.run_in_edit_mode(moved, "VERTEX", [12], "mesh.select_pro_select_vertices_by_proximity", radius=1.0)
moved.scale = (2.0, 2.0, 2.0)
scenes.CONTEXT.view_layer.update()
after = scene.run_in_edit_mode(moved, "VERTEX", [12], "mesh.select_pro_select_vertices_by_proximity", radius=1.0)
cases["proximity after scaling the object"] = [before, after]

scenes.record("cases", cases)
"""


def test_each_operator_analyses_the_mesh_again_after_it_changes(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    loops_through_the_middle = {(10, 11), (11, 12), (12, 13), (13, 14), (2, 7), (7, 12), (12, 17), (17, 22)}
    rows = [[row * 5 + column, row * 5 + column + 1] for row in (1, 2, 3) for column in range(4)]
    columns = [[row * 5 + column, row * 5 + column + 5] for row in range(4) for column in (1, 2, 3)]
    loops = sorted(rows + columns)

    assert outcome.errors == []
    assert outcome.results["cases"] == {
        "grow": [[0, 1, 2, 3], [0, 1]],
        "proximity": [[7, 11, 12, 13, 17], [7, 11, 12, 17]],
        "path": [[[10, 11], [11, 12], [12, 13], [13, 14]], [[10, 11], [11, 12]]],
        "surface": [list(range(16)), [0, 1, 4, 5, 8, 9, 12, 13]],
        "direction": [list(range(16)), list(range(15))],
        "islands": [[0, 1, 2, 3], [0]],
        "similar": [[0, 1, 2, 3], [0, 1, 2]],
        "pattern": [list(range(6)), [0, 1, 2]],
        "quad loops": [loops, [edge for edge in loops if tuple(edge) not in loops_through_the_middle]],
        "proximity after scaling the object": [[7, 11, 12, 13, 17], [12]],
    }
