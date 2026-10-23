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


# Point `u + v * 3 + w * 9` of the 3 by 3 by 3 lattice is at (`u`, `v`, `w`), so point 13 is the middle one.
def test_along_axis_selects_the_points_in_line_with_the_selection(blender: Session, tmp_path: Path) -> None:
    script = """
scenes.clear_scene()
scene = select_pro_scenes
cases = {}
lattice = scene.lattice("Lattice", 3)
scenes.edit([lattice])

def case(name, points, **properties):
    scene.select_lattice_points(lattice, points)
    with scenes.view_3d():
        scenes.call("lattice.select_pro_select_along_axis", **properties)
    cases[name] = scene.selected_lattice_points(lattice)

case("nothing selected", [])
case("x, positive", [12], axis_x=True, axis_z=False, direction="POSITIVE")
case("x and y, negative", [26], axis_x=True, axis_y=True, axis_z=False, direction="NEGATIVE")
case("z", [13])
scenes.leave_edit()
cases["kept in object mode"] = scene.selected_lattice_points(lattice)
scenes.record("cases", cases)
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["cases"] == {
        "nothing selected": [],
        "x, positive": [12, 13, 14],
        "x and y, negative": [20, 23, 24, 25, 26],
        "z": [4, 13, 22],
        "kept in object mode": [4, 13, 22],
    }
