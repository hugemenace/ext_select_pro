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


# Each test builds its meshes, runs one operator on several selections, and records the
# selection afterwards. On the 4 by 4 grid, vertex `row * 5 + column` is at (`column`, `row`),
# and face `row * 4 + column` is to its upper right. Edges are named by their two vertices.
HEADER = """
scenes.clear_scene()
scene = select_pro_scenes
cases = {}

def case(name, obj, domain, elements, idname, **properties):
    cases[name] = scene.run_in_edit_mode(obj, domain, elements, idname, **properties)
"""

FOOTER = """
scenes.record("cases", cases)
"""

# The object holds two unit cubes, then a box twice as long. Faces 0 to 5 are the first cube's, 6 to 11 the second's,
# and 12 to 17 the box's. Each cuboid's faces are the bottom, top, front, right, back and left, in that order.
SHAPES = """
shapes = scene.cuboids("Shapes", [((0, 0, 0), (1, 1, 1)), ((3, 0, 0), (4, 1, 1)), ((6, 0, 0), (8, 1, 1))])
"""

CUBE_EDGES = [[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6], [5, 7], [6, 7]]

GRID_BOUNDARY = sorted(
    [[column, column + 1] for column in range(4)]
    + [[20 + column, 21 + column] for column in range(4)]
    + [[row * 5, row * 5 + 5] for row in range(4)]
    + [[row * 5 + 4, row * 5 + 9] for row in range(4)]
)


def run_cases(blender: Session, tmp_path: Path, body: str) -> dict[str, list[object]]:
    outcome = run(blender, HEADER + body + FOOTER, tmp_path)

    assert outcome.errors == []

    return outcome.results["cases"]


def test_grow_and_shrink_step_across_faces_or_edges(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
strip = scene.grid("Strip", 80, 1)
operator = "mesh.select_pro_select_grow_shrink"
case("faces by face", grid, "FACE", [5], operator, step_count=1)
case("faces by edge", grid, "FACE", [5], operator, step_count=1, face_step=False)
case("vertices by face", grid, "VERTEX", [12], operator, step_count=1)
case("vertices by edge", grid, "VERTEX", [12], operator, step_count=1, face_step=False)
case("edges", grid, "EDGE", [(6, 7)], operator, step_count=1, face_step=False)
case("shrink", grid, "FACE", [0, 1, 2, 4, 5, 6, 8, 9, 10], operator, step_count=-1, face_step=False)
case("beyond 32 steps", strip, "FACE", [0], operator, step_count=40, face_step=False)
"""
    cases = run_cases(blender, tmp_path, body)

    assert cases == {
        "faces by face": [0, 1, 2, 4, 5, 6, 8, 9, 10],
        "faces by edge": [1, 4, 5, 6, 9],
        "vertices by face": [6, 7, 8, 11, 12, 13, 16, 17, 18],
        "vertices by edge": [7, 11, 12, 13, 17],
        "edges": [[1, 6], [2, 7], [6, 7], [6, 11], [7, 12]],
        "shrink": [0, 1, 4, 5],
        "beyond 32 steps": list(range(41)),
    }


# In face select mode, growing by vertex selects the edges between the grown vertices.
# Growing face 0 here grows vertices 4 and 5 through two different faces, and neither
# face of the edge between them is grown, so that edge is deselected again.
def test_growing_faces_by_vertex_leaves_no_edge_without_a_selected_face(blender: Session, tmp_path: Path) -> None:
    body = """
import bmesh
fan = scene.mesh_object("Fan", [(0, 0, 0), (2, 0, 0), (1, -1, 0), (1, 1, 0), (0, 3, 0), (2, 3, 0), (1, 2, 0),
    (1, 4, 0)], [(0, 2, 1), (0, 1, 3), (0, 3, 4), (1, 5, 3), (4, 3, 6), (3, 5, 6), (4, 6, 5), (4, 5, 7)])
scenes.edit([fan])
cases["grown faces"] = scene.run(fan, "FACE", [0], "mesh.select_pro_select_grow_shrink", step_count=1)
cases["edges without a selected face"] = [
    sorted(vert.index for vert in edge.verts) for edge in bmesh.from_edit_mesh(fan.data).edges
    if edge.select and not any(face.select for face in edge.link_faces)
]
scenes.leave_edit()
"""

    assert run_cases(blender, tmp_path, body) == {"grown faces": [0, 1, 2, 3], "edges without a selected face": []}


# The last growth is kept, so a larger step count from the same selection continues from it,
# as the modal tool and the redo panel do. The result must be what a fresh grow selects.
def test_a_longer_grow_continues_from_the_last_one(blender: Session, tmp_path: Path) -> None:
    body = """
strip = scene.grid("Strip", 10, 1)
scenes.edit([strip])
scene.run(strip, "FACE", [0], "mesh.select_pro_select_grow_shrink", step_count=2, face_step=False)
cases["continued"] = scene.run(strip, "FACE", [0], "mesh.select_pro_select_grow_shrink", step_count=3, face_step=False)
scenes.leave_edit()
"""

    assert run_cases(blender, tmp_path, body) == {"continued": [0, 1, 2, 3]}


def test_proximity_selects_vertices_within_the_radius(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
pair = scene.mesh_object("Pair", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (1.5, 0, 0), (2.5, 0, 0), (2.5, 1, 0),
    (1.5, 1, 0)], [(0, 1, 2, 3), (4, 5, 6, 7)])
scaled = scene.grid("Scaled", 4, 4)
scaled.scale = (2.0, 2.0, 2.0)
operator = "mesh.select_pro_select_vertices_by_proximity"
case("radius 1", grid, "VERTEX", [12], operator, radius=1.0)
case("radius 1.5", grid, "VERTEX", [12], operator, radius=1.5)
case("across a gap", pair, "VERTEX", [1], operator, radius=0.6)
case("connected only", pair, "VERTEX", [1], operator, radius=0.6, connected_only=True)
case("in world space", scaled, "VERTEX", [12], operator, radius=1.0)
"""

    assert run_cases(blender, tmp_path, body) == {
        "radius 1": [7, 11, 12, 13, 17],
        "radius 1.5": [6, 7, 8, 11, 12, 13, 16, 17, 18],
        "across a gap": [1, 4],
        "connected only": [1],
        "in world space": [12],
    }


def test_similar_elements_match_the_active_elements_shape(blender: Session, tmp_path: Path) -> None:
    body = SHAPES + """
operator = "mesh.select_pro_select_similar_element"
case("faces", shapes, "FACE", [1], operator)
case("faces facing the same way", shapes, "FACE", [1], operator, check_connected=0, use_orientation=True)
case("a patch of faces", shapes, "FACE", [2, 1], operator)
case("edges", shapes, "EDGE", [(0, 1)], operator)
case("vertices", shapes, "VERTEX", [0], operator)
"""
    box_short_edges = [[16, 18], [16, 20], [17, 19], [17, 21], [18, 22], [19, 23], [20, 22], [21, 23]]

    assert run_cases(blender, tmp_path, body) == {
        "faces": [*range(12), 15, 17],
        "faces facing the same way": [1, 7],
        "a patch of faces": list(range(12)),
        "edges": [*CUBE_EDGES, *[[first + 8, second + 8] for first, second in CUBE_EDGES], *box_short_edges],
        "vertices": list(range(16)),
    }


def test_similar_direction_matches_face_normals(blender: Session, tmp_path: Path) -> None:
    body = SHAPES + """
grid = scene.grid("Grid", 4, 4)
operator = "mesh.select_pro_select_similar_face_direction"
case("same direction", shapes, "FACE", [1], operator)
case("mirrored on z", shapes, "FACE", [1], operator, mirror_z=True)
case("connected only", shapes, "FACE", [1], operator, connected_only=True)
case("connected flat faces", grid, "FACE", [0], operator, connected_only=True)
"""

    assert run_cases(blender, tmp_path, body) == {
        "same direction": [1, 7, 13],
        "mirrored on z": [0, 1, 6, 7, 12, 13],
        "connected only": [1],
        "connected flat faces": list(range(16)),
    }


def test_similar_islands_match_whole_islands(blender: Session, tmp_path: Path) -> None:
    body = SHAPES + """
operator = "mesh.select_pro_select_similar_face_islands"
case("similar", shapes, "FACE", [1], operator)
case("own island only", shapes, "FACE", [1], operator, only_exact_islands=True)
"""

    assert run_cases(blender, tmp_path, body) == {"similar": list(range(18)), "own island only": list(range(6))}


# The grid has a seam down the middle and a crease across it, so each kind of boundary splits it differently.
def test_surface_flood_fill_stops_at_the_chosen_boundary(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
scene.mark_edges(grid, "SEAM", [(2, 7), (7, 12), (12, 17), (17, 22)])
scene.mark_edges(grid, "CREASE", [(10, 11), (11, 12), (12, 13), (13, 14)], 0.5)
cube = scene.cube("Cube")
flat = scene.grid("Flat", 4, 4)
operator = "mesh.select_pro_select_face_surface"
for boundary in ("ANY", "SEAM", "CREASE", "SHARP", "BEVEL"):
    case(boundary, grid, "FACE", [0], operator, boundary_type=boundary)
case("predicted on a cube", cube, "FACE", [1], operator, use_prediction=True)
case("predicted on a flat grid", flat, "FACE", [0], operator, use_prediction=True)
"""

    assert run_cases(blender, tmp_path, body) == {
        "ANY": [0, 1, 4, 5],
        "SEAM": [0, 1, 4, 5, 8, 9, 12, 13],
        "CREASE": list(range(8)),
        "SHARP": list(range(16)),
        "BEVEL": list(range(16)),
        "predicted on a cube": [1],
        "predicted on a flat grid": list(range(16)),
    }


# An angle this close to 180° counts as no limit, both in the description and in the angle the path finder is given.
def test_contiguous_path_treats_an_angle_close_to_180_degrees_as_no_limit(blender: Session, tmp_path: Path) -> None:
    script = """
from math import pi
from types import SimpleNamespace
module = scenes.addon("modules.edit_mesh.edge_select_contiguous_path")
operator = scenes.operator_classes()["mesh.select_pro_select_contiguous_edge_path"]
angles = {"180": pi, "within 0.001": pi - 0.0005, "outside 0.001": pi - 0.01}
scenes.record("cases", {
    name: ["bounded by face angle" in operator.description(scenes.CONTEXT, SimpleNamespace(ignore_marks=True,
        boundary_angle=angle)), module.path_boundary_angle(angle) == pi]
    for name, angle in angles.items()
})
"""

    assert run(blender, script, tmp_path).results["cases"] == {
        "180": [False, True],
        "within 0.001": [False, True],
        "outside 0.001": [True, False],
    }


def test_contiguous_path_follows_the_row_and_stops_at_marks(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
marked = scene.grid("Marked", 4, 4)
scene.mark_edges(marked, "CREASE", [(12, 13)])
operator = "mesh.select_pro_select_contiguous_edge_path"
case("row", grid, "EDGE", [(5, 6)], operator)
case("stops at a mark", marked, "EDGE", [(10, 11)], operator, ignore_marks=False)
case("ignores marks", marked, "EDGE", [(10, 11)], operator)
"""

    assert run_cases(blender, tmp_path, body) == {
        "row": [[5, 6], [6, 7], [7, 8], [8, 9]],
        "stops at a mark": [[10, 11], [11, 12]],
        "ignores marks": [[10, 11], [11, 12], [12, 13], [13, 14]],
    }


# Every interior loop of the grid is straight, flat and four edges long, in both
# directions. The loops on the boundary have one face, so they are not similar.
def test_similar_quad_loops_match_the_selected_loop(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
case("loops", grid, "EDGE", [(5, 6), (6, 7), (7, 8), (8, 9)], "mesh.select_pro_select_similar_quad_loops")
"""
    rows = [[row * 5 + column, row * 5 + column + 1] for row in (1, 2, 3) for column in range(4)]
    columns = [[row * 5 + column, row * 5 + column + 5] for row in range(4) for column in (1, 2, 3)]

    assert run_cases(blender, tmp_path, body) == {"loops": sorted(rows + columns)}


def test_boundary_walks_the_open_edge_or_every_sharp_edge(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
cube = scene.cube("Cube")
operator = "mesh.select_pro_select_edge_boundary"
case("open edge", grid, "EDGE", [(0, 1)], operator)
case("all boundaries", cube, "EDGE", [(4, 5)], operator, all_boundaries=True)
case("surface", cube, "EDGE", [(4, 5)], operator)
case("double click without the mouse", cube, "EDGE", [(4, 5)], operator, invoked_via_double_click=True)
"""
    results = run_cases(blender, tmp_path, body)

    # Without a mouse position, a double-click run walks the boundary
    # of the face most aligned with the view, as a normal run does.
    assert results.pop("double click without the mouse") == results["surface"]
    assert len(results["surface"]) > 1
    assert results == {"open edge": GRID_BOUNDARY, "all boundaries": CUBE_EDGES, "surface": results["surface"]}


def test_connected_similar_edges_share_the_active_edges_mark(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
scene.mark_edges(grid, "SEAM", [(10, 11), (11, 12), (12, 13), (13, 14), (0, 1)])
scene.mark_edges(grid, "CREASE", [(15, 16), (16, 17)], 0.5)
scene.mark_edges(grid, "CREASE", [(17, 18)], 0.8)
operator = "mesh.select_pro_select_connected_similar_edges"
case("seam", grid, "EDGE", [(10, 11)], operator)
case("crease of the same value", grid, "EDGE", [(15, 16)], operator)
case("chosen mark", grid, "EDGE", [(10, 11)], operator, auto_detect=False, property_type="SEAM")
case("chosen mark missing", grid, "EDGE", [(10, 11)], operator, auto_detect=False, property_type="BEVEL")
case("unmarked", grid, "EDGE", [(5, 6)], operator)
"""
    seam = [[10, 11], [11, 12], [12, 13], [13, 14]]

    assert run_cases(blender, tmp_path, body) == {
        "seam": seam,
        "crease of the same value": [[15, 16], [16, 17]],
        "chosen mark": seam,
        "chosen mark missing": [[10, 11]],
        "unmarked": [[5, 6]],
    }


# Smart select chooses an operator from the active edge. The loop select it
# uses for a quad loop needs the mouse, so only the other choices are tested.
def test_smart_select_hands_over_to_the_operator_the_edge_needs(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
scene.mark_edges(grid, "SEAM", [(10, 11), (11, 12), (12, 13), (13, 14)])
operator = "mesh.select_pro_smart_select_edges"
case("marked edge", grid, "EDGE", [(10, 11)], operator)
case("open edge", grid, "EDGE", [(0, 1)], operator)
"""

    assert run_cases(blender, tmp_path, body) == {
        "marked edge": [[10, 11], [11, 12], [12, 13], [13, 14]],
        "open edge": GRID_BOUNDARY,
    }


# The selected elements other than the active one are barriers, and they stay selected.
def test_flood_fill_stops_at_the_selection(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
operator = "mesh.select_pro_select_flood_fill"
case("faces", grid, "FACE", [2, 6, 10, 14, 0], operator)
case("vertices", grid, "VERTEX", [2, 7, 12, 17, 22, 0], operator)
case("edges", grid, "EDGE", [(2, 7), (7, 12), (12, 17), (17, 22), (0, 1)], operator)
"""
    left = [[row * 5, row * 5 + 1] for row in range(5)] + [[row * 5 + 1, row * 5 + 2] for row in range(5)]
    left += [[row * 5 + column, row * 5 + column + 5] for row in range(4) for column in (0, 1, 2)]

    assert run_cases(blender, tmp_path, body) == {
        "faces": [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14],
        "vertices": [0, 1, 2, 5, 6, 7, 10, 11, 12, 15, 16, 17, 20, 21, 22],
        "edges": sorted(left),
    }


def test_element_pattern_repeats_the_clicked_steps(blender: Session, tmp_path: Path) -> None:
    body = """
grid = scene.grid("Grid", 4, 4)
strip = scene.grid("Strip", 80, 1)
operator = "mesh.select_pro_select_element_pattern"
case("vertices", grid, "VERTEX", [0, 2], operator)
case("faces", strip, "FACE", [0, 2], operator)
case("half way", grid, "FACE", [0, 1], operator, percentage=50.0)
"""

    assert run_cases(blender, tmp_path, body) == {
        "vertices": [0, 2, 4],
        "faces": list(range(0, 80, 2)),
        "half way": [0, 1, 2],
    }
