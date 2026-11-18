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


import bpy
import bmesh
import blender_scenes as scenes

from typing import Any
from mathutils import Vector
from bmesh.types import BMesh
from collections.abc import Callable, Sequence
from bpy.types import Pose, Curve, Lattice, Object, Armature


Vector3 = tuple[float, float, float]

# A saved selection names the mesh select modes like this, in the order of `mesh_select_mode`.
DOMAINS = ("VERTEX", "EDGE", "FACE")

EDGE_ATTRIBUTES = {"CREASE": "crease_edge", "BEVEL": "bevel_weight_edge"}

# From Blender 5.0, the UV selection is stored on the BMesh loops and faces. Before
# that, it is stored on the UV layer. The 4.5 stubs do not have the 5.0 attributes.
UV_SELECTION_ON_ELEMENTS = bpy.app.version >= (5, 0, 0)


def mesh_object(name: str, vertices: Sequence[Vector3], faces: Sequence[Sequence[int]]) -> Object:
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(list(vertices), [], [list(face) for face in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scenes.CONTEXT.scene.collection.objects.link(obj)

    return obj


# Vertex `row * (columns + 1) + column` is at (`column`, `row`),
# and face `row * columns + column` is to its upper right.
def grid(name: str, columns: int, rows: int) -> Object:
    vertices = [(float(column), float(row), 0.0) for row in range(rows + 1) for column in range(columns + 1)]
    faces = [
        (start, start + 1, start + columns + 2, start + columns + 1)
        for row in range(rows)
        for column in range(columns)
        for start in [row * (columns + 1) + column]
    ]

    return mesh_object(name, vertices, faces)


# Each cuboid adds 8 vertices and 6 faces: the bottom, top, front, right, back and left, in that order.
def cuboids(name: str, corners: Sequence[tuple[Vector3, Vector3]]) -> Object:
    vertices: list[Vector3] = []
    faces: list[tuple[int, ...]] = []

    for (x0, y0, z0), (x1, y1, z1) in corners:
        start = len(vertices)
        vertices += [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        sides = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6))
        faces += [tuple(start + corner for corner in side) for side in sides]

    return mesh_object(name, vertices, faces)


def cube(name: str, size: float = 1.0, parent: Object | None = None) -> Object:
    half = size / 2
    obj = cuboids(name, [((-half, -half, -half), (half, half, half))])
    obj.parent = parent

    return obj


# Each rectangle is a separate quad in the mesh, and its UVs span (x0, y0) to (x1, y1).
def uv_quads(name: str, rectangles: Sequence[tuple[float, float, float, float]]) -> Object:
    vertices: list[Vector3] = []

    for index in range(len(rectangles)):
        x = index * 2.0
        vertices += [(x, 0.0, 0.0), (x + 1.0, 0.0, 0.0), (x + 1.0, 1.0, 0.0), (x, 1.0, 0.0)]

    obj = mesh_object(name, vertices, [range(index * 4, index * 4 + 4) for index in range(len(rectangles))])
    layer = scenes.mesh_of(obj).uv_layers.new(name="UVMap")

    for index, (x0, y0, x1, y1) in enumerate(rectangles):
        for corner, uv in enumerate(((x0, y0), (x1, y0), (x1, y1), (x0, y1))):
            layer.data[index * 4 + corner].uv = uv

    return obj


# Each bone is (name, head, tail, parent, connected).
def armature(name: str, bones: Sequence[tuple[str, Vector3, Vector3, str | None, bool]]) -> Object:
    data = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, data)
    scenes.CONTEXT.scene.collection.objects.link(obj)
    scenes.edit([obj])

    for bone_name, head, tail, parent, connected in bones:
        bone = data.edit_bones.new(bone_name)
        bone.head = head
        bone.tail = tail

        if parent is not None:
            bone.parent = data.edit_bones[parent]
            bone.use_connect = connected

    scenes.leave_edit()

    return obj


def lattice(name: str, points: int) -> Object:
    data = bpy.data.lattices.new(name)
    data.points_u = data.points_v = data.points_w = points
    obj = bpy.data.objects.new(name, data)
    scenes.CONTEXT.scene.collection.objects.link(obj)

    return obj


# The first spline is a poly line with `points` points, and the second is a Bézier curve with `points` points.
def curve(name: str, points: int) -> Object:
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    poly = data.splines.new("POLY")
    poly.points.add(points - 1)

    for index, point in enumerate(poly.points):
        point.co = (float(index), 0.0, 0.0, 1.0)

    data.splines.new("BEZIER").bezier_points.add(points - 1)
    obj = bpy.data.objects.new(name, data)
    scenes.CONTEXT.scene.collection.objects.link(obj)

    return obj


# An edge is named by its two vertices, in either order.
def edge_index(obj: Object, vertices: Sequence[int]) -> int:
    wanted = set(vertices)

    return next(edge.index for edge in scenes.mesh_of(obj).edges if set(edge.vertices) == wanted)


# This runs in object mode only. Seams and sharp edges are flags, and creases and bevel weights are edge attributes.
def mark_edges(obj: Object, mark: str, edges: Sequence[Sequence[int]], value: float = 1.0) -> None:
    mesh = scenes.mesh_of(obj)

    for vertices in edges:
        index = edge_index(obj, vertices)

        if mark == "SEAM":
            mesh.edges[index].use_seam = True
        elif mark == "SHARP":
            mesh.edges[index].use_edge_sharp = True
        else:
            name = EDGE_ATTRIBUTES[mark]
            attribute = mesh.attributes.get(name) or mesh.attributes.new(name, "FLOAT", "EDGE")
            # The stubs type `data` as the base attribute value, which has no `value`.
            attribute.data[index].value = value  # pyright: ignore[reportAttributeAccessIssue]


# This runs in edit mode only. The select mode is set to `domain`, and only the given elements are selected. Edges
# are given as vertex pairs. Each element is added to the selection history in order, so the last one is active.
def select(obj: Object, domain: str, elements: Sequence[Any]) -> None:
    scenes.CONTEXT.tool_settings.mesh_select_mode = [domain == name for name in DOMAINS]
    bm = edit_bmesh(obj)
    bm.select_history.clear()

    for sequence in (bm.verts, bm.edges, bm.faces):
        for item in sequence:
            item.select = False

    for element in elements:
        item = _sequence(bm, domain)[_index(bm, domain, element)]
        item.select_set(True)
        bm.select_history.add(item)

    bmesh.update_edit_mesh(scenes.mesh_of(obj), loop_triangles=False)


# This runs in edit mode only. Edges are returned as sorted vertex pairs.
def selection(obj: Object, domain: str) -> list[Any]:
    bm = edit_bmesh(obj)

    if domain == "EDGE":
        return sorted(sorted(vert.index for vert in edge.verts) for edge in bm.edges if edge.select)

    return [item.index for item in _sequence(bm, domain) if item.select]


def edit_bmesh(obj: Object) -> BMesh:
    bm = bmesh.from_edit_mesh(scenes.mesh_of(obj))
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    return bm


def _sequence(bm: BMesh, domain: str) -> Any:
    return {"VERTEX": bm.verts, "EDGE": bm.edges, "FACE": bm.faces}[domain]


def _index(bm: BMesh, domain: str, element: Any) -> int:
    if domain != "EDGE":
        return int(element)

    wanted = set(element)

    return next(edge.index for edge in bm.edges if {vert.index for vert in edge.verts} == wanted)


# This runs in edit mode only. The elements are selected in `domain`, and the operator runs in the 3D View.
def run(obj: Object, domain: str, elements: Sequence[Any], idname: str, **properties: Any) -> list[Any]:
    select(obj, domain, elements)

    with scenes.view_3d():
        scenes.call(idname, **properties)

    return selection(obj, domain)


def run_in_edit_mode(obj: Object, domain: str, elements: Sequence[Any], idname: str, **properties: Any) -> list[Any]:
    return scenes.in_edit_mode([obj], lambda: run(obj, domain, elements, idname, **properties))


# This runs in edit mode only. The mesh is changed outside the extension,
# and the depsgraph is updated so the extension's handlers run.
def change_mesh(obj: Object, change: Callable[[BMesh], None]) -> None:
    change(edit_bmesh(obj))
    bmesh.update_edit_mesh(scenes.mesh_of(obj))
    scenes.CONTEXT.view_layer.update()


def split_edge(vertices: Sequence[int]) -> Callable[[BMesh], None]:
    def change(bm: BMesh) -> None:
        bmesh.ops.split_edges(bm, edges=[bm.edges[_index(bm, "EDGE", vertices)]])

    return change


def move_vertices(vertices: Sequence[int], offset: Vector3) -> Callable[[BMesh], None]:
    def change(bm: BMesh) -> None:
        for index in vertices:
            bm.verts[index].co += Vector(offset)

    return change


def mark_seams(edges: Sequence[Sequence[int]]) -> Callable[[BMesh], None]:
    def change(bm: BMesh) -> None:
        for vertices in edges:
            bm.edges[_index(bm, "EDGE", vertices)].seam = True

    return change


# This runs in edit mode only, without sync selection. Every face is selected in the mesh,
# so the UV Editor shows it, and only the given faces are selected in the UV Editor.
def select_uvs(obj: Object, faces: Sequence[int]) -> None:
    uv_selection = scenes.addon("common.uv_selection")
    bm = edit_bmesh(obj)
    layer = bm.loops.layers.uv.active

    for face in bm.faces:
        face.select = True

        if UV_SELECTION_ON_ELEMENTS:
            face.uv_select = False  # pyright: ignore[reportAttributeAccessIssue]

        for loop in face.loops:
            if UV_SELECTION_ON_ELEMENTS:
                loop.uv_select_vert = loop.uv_select_edge = False  # pyright: ignore[reportAttributeAccessIssue]
            else:
                loop[layer].select = loop[layer].select_edge = False

    uv_selection.select_uv_faces(bm, [bm.faces[index] for index in faces], layer, False)
    bmesh.update_edit_mesh(scenes.mesh_of(obj))


def uv_selection(obj: Object, sync: bool) -> list[int]:
    uv_selection = scenes.addon("common.uv_selection")
    bm = edit_bmesh(obj)
    layer = bm.loops.layers.uv.active

    return [face.index for face in bm.faces if uv_selection.is_uv_face_selected(face, layer, sync)]


def select_edit_bones(obj: Object, names: Sequence[str]) -> None:
    bones = _armature(obj).edit_bones

    for bone in bones:
        bone.select = bone.select_head = bone.select_tail = bone.name in names

    bones.active = bones[names[-1]] if names else None


def selected_edit_bones(obj: Object) -> list[str]:
    return sorted(bone.name for bone in _armature(obj).edit_bones if bone.select)


def select_pose_bones(obj: Object, names: Sequence[str]) -> None:
    bones = scenes.addon("common.bones")
    data = _armature(obj)

    for pose_bone in _pose(obj).bones:
        bones.set_pose_bone_selected(pose_bone, pose_bone.name in names)

    data.bones.active = data.bones[names[-1]] if names else None


def selected_pose_bones(obj: Object) -> list[str]:
    bones = scenes.addon("common.bones")

    return sorted(bone.name for bone in _pose(obj).bones if bones.is_pose_bone_selected(bone))


def _pose(obj: Object) -> Pose:
    assert obj.pose is not None

    return obj.pose


def _armature(obj: Object) -> Armature:
    data = obj.data
    assert isinstance(data, Armature)

    return data


def select_lattice_points(obj: Object, indices: Sequence[int]) -> None:
    for index, point in enumerate(_lattice(obj).points):
        point.select = index in indices


def selected_lattice_points(obj: Object) -> list[int]:
    return [index for index, point in enumerate(_lattice(obj).points) if point.select]


def _lattice(obj: Object) -> Lattice:
    data = obj.data
    assert isinstance(data, Lattice)

    return data


# A curve point is named `<spline>:<point>`, as a saved selection names it.
def select_curve_points(obj: Object, keys: Sequence[str]) -> None:
    for spline_index, spline in enumerate(_curve(obj).splines):
        if spline.type == "BEZIER":
            for point_index, point in enumerate(spline.bezier_points):
                point.select_control_point = f"{spline_index}:{point_index}" in keys
                point.select_left_handle = point.select_right_handle = False
        else:
            for point_index, point in enumerate(spline.points):
                point.select = f"{spline_index}:{point_index}" in keys


def selected_curve_points(obj: Object) -> list[str]:
    keys: list[str] = []

    for spline_index, spline in enumerate(_curve(obj).splines):
        if spline.type == "BEZIER":
            points = [point.select_control_point for point in spline.bezier_points]
        else:
            points = [point.select for point in spline.points]

        keys += [f"{spline_index}:{point_index}" for point_index, selected in enumerate(points) if selected]

    return keys


def _curve(obj: Object) -> Curve:
    data = obj.data
    assert isinstance(data, Curve)

    return data


def selected_objects() -> list[str]:
    return sorted(obj.name for obj in scenes.CONTEXT.view_layer.objects if obj.select_get())


def active_object() -> str:
    return scenes.CONTEXT.view_layer.objects.active.name


# The predictor's tokens are cached, so after the main menu is drawn, this returns the tokens it used without running
# the predictor again. The main menu runs no predictions while they are turned off, so then there are no tokens.
def predicted_tokens(editor: str = "VIEW_3D") -> list[str]:
    settings = scenes.addon("modules.preferences.predictions").prediction_settings()

    if not settings.enabled:
        return []

    menu = scenes.addon_classes()["SELECT_PRO_MT_predict"]
    context = scenes.ContextProxy(editor)
    mode = scenes.addon("common.polling").get_mode(context)
    groups = scenes.addon("common.predict_menus").mode_groups(menu.groups, mode)
    families = scenes.addon("common.predict_tables").referenced_families(groups)
    prediction_run = scenes.addon("common.predict_engine").run(
        context, menu.mode_config[mode]["predictors"], settings, families,
    )

    return prediction_run.tokens or []


def predicted_operators(tokens: Sequence[str], editor: str = "VIEW_3D") -> list[str]:
    menu = scenes.addon_classes()["SELECT_PRO_MT_predict"]
    mode = scenes.addon("common.polling").get_mode(scenes.ContextProxy(editor))
    groups = scenes.addon("common.predict_menus").mode_groups(menu.groups, mode)
    predictions = scenes.addon("common.predict_tables").menu_predictions(groups, tokens, False)

    return sorted({prediction["operator"] for prediction in predictions})
