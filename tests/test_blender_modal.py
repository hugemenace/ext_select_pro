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


# Each radial tool is invoked one step distance to the right of its selection, then the mouse moves two and a half
# steps further out. Confirming must leave the selection that running the operator with the tool's final settings
# gives, and cancelling must leave the selection it started with. The dashed line is drawn until the tool finishes.
SCRIPT = """
from mathutils import Vector

scenes.clear_scene()
scene = select_pro_scenes
step = scenes.preferences().modal_step_distance
cases = {}


# The radial tools measure from the middle of the selection's bounds, so the test starts from the same point.
def centre(points):
    axes = list(zip(*points))

    return (Vector([min(axis) for axis in axes]) + Vector([max(axis) for axis in axes])) / 2


def settings(operator, idname):
    names = [prop.identifier for prop in scenes.operator(idname).get_rna_type().properties]

    return {name: getattr(operator, name) for name in names if name != "rna_type"}


def drive(cls, start, final):
    x, y = scenes.region_position(start)
    events = [
        scenes.Event("NONE", position=(x + step, y)),
        scenes.Event("MOUSEMOVE", position=(x + step * 7 // 2, y)),
        scenes.Event(final, "PRESS"),
        scenes.Event(final, "RELEASE"),
    ]

    return scenes.drive_events(cls, events, draw=True)


def case(name, idname, select, selection, points, run_operator):
    cls = scenes.operator_classes()[idname]

    with scenes.view_3d():
        select()
        start = selection()
        confirmed = drive(cls, centre(points()), "LEFTMOUSE")
        selected = selection()
        select()
        expected = run_operator(settings(confirmed.operator, idname))
        select()
        cancelled = drive(cls, centre(points()), "ESC")

    drawn = [[handler for handler in step if isinstance(handler, list)] for step in confirmed.drawn]
    failed = [handler for step in confirmed.drawn + cancelled.drawn for handler in step if isinstance(handler, str)]
    dashed = [any(call[0] == "gpu.shader.create_from_info" for handler in step for call in handler) for step in drawn]
    cases[name] = {
        "results": [confirmed.results, cancelled.results],
        "reports": confirmed.reports + cancelled.reports,
        "draw errors": failed,
        "handlers left": [confirmed.handlers_left, cancelled.handlers_left],
        "dashed line": dashed,
        "changed": selected != start,
        "matches the operator": selected == expected,
        "restored": selection() == start,
        "selected": selected,
    }


def mesh_case(name, idname, obj, domain, elements):
    def select():
        scene.select(obj, domain, elements)

    def points():
        bm = scene.edit_bmesh(obj)

        return [obj.matrix_world @ vert.co for vert in bm.verts if vert.select]

    def run_operator(properties):
        return scene.run(obj, domain, elements, idname, **properties)

    case(name, idname, select, lambda: scene.selection(obj, domain), points, run_operator)


grid = scene.grid("Grid", 4, 4)
scenes.edit([grid])
mesh_case("grow", "mesh.select_pro_select_grow_shrink", grid, "FACE", [5])
mesh_case("proximity", "mesh.select_pro_select_vertices_by_proximity", grid, "VERTEX", [12])
mesh_case("direction", "mesh.select_pro_select_similar_face_direction", grid, "FACE", [5])
strip = scene.grid("Strip", 12, 1)
scenes.edit([strip])
mesh_case("pattern", "mesh.select_pro_select_element_pattern", strip, "FACE", [0, 1])
scenes.leave_edit()

rig = scene.armature("Rig", [
    ("Root", (0, 0, 0), (0, 0, 1), None, False),
    ("A", (0, 0, 1), (0, 0, 2), "Root", True),
    ("B", (0, 0, 2), (0, 0, 3), "A", True),
    ("C", (0, 0, 3), (0, 0, 4), "B", True),
])
scenes.edit([rig])


def select_bone():
    scene.select_edit_bones(rig, ["A"])


def bone_points():
    bones = [bone for bone in rig.data.edit_bones if bone.select]

    return [rig.matrix_world @ point for bone in bones for point in (bone.head, bone.tail)]


def run_bone_operator(properties):
    scenes.call("armature.select_pro_select_parent_child", **properties)

    return scene.selected_edit_bones(rig)


idname = "armature.select_pro_select_parent_child"
case("parent child", idname, select_bone, lambda: scene.selected_edit_bones(rig), bone_points, run_bone_operator)
scenes.leave_edit()
scenes.record("cases", cases)
"""


def test_each_radial_tool_runs_from_its_events_and_draws_its_line(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    cases = outcome.results["cases"]

    assert outcome.errors == []

    for name, case in cases.items():
        assert case["results"] == [[["RUNNING_MODAL"], ["RUNNING_MODAL"], ["FINISHED"]], [
            ["RUNNING_MODAL"],
            ["RUNNING_MODAL"],
            ["CANCELLED"],
        ]], name
        assert (case["reports"], case["draw errors"], case["handlers left"]) == ([], [], [0, 0]), name
        assert case["dashed line"] == [True, True, False], name
        assert case["changed"] and case["matches the operator"] and case["restored"], name

    assert cases["grow"]["selected"] == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]
