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


# Drawing the main menu runs the predictions for the mode, and leaves their tokens in the prediction cache.
# The menu then offers each operator that a token matches. The cache is kept until a depsgraph update marks
# it stale, so each state updates the depsgraph first, as Blender does after every change in the UI.
SCRIPT = """
import bpy
scenes.clear_scene()
scene = select_pro_scenes
cache = scenes.addon("modules.predict.prediction_cache")
menu = scenes.addon_classes()["SELECT_PRO_MT_predict"]
predictions = {}

def predict(name, mode):
    scenes.CONTEXT.view_layer.update()
    scenes.draw_everything()
    operators = scenes.plain_instance(menu)._get_predicted_operators(mode)
    predictions[name] = {"tokens": sorted(cache.get_tokens(mode)), "operators": sorted({entry["operator"] for entry in
        operators})}

root = scene.cube("Root")
child = scene.cube("Child", parent=root)
loose = scene.cube("Loose")
scenes.make_active([child])
predict("a child", "OBJECT")
scenes.make_active([loose])
predict("a loose object", "OBJECT")
scenes.clear_scene()

grid = scene.grid("Grid", 4, 4)
scene.mark_edges(grid, "SEAM", [(10, 11), (11, 12)])
scenes.edit([grid])
scene.select(grid, "EDGE", [(10, 11)])
predict("a seam", "EDIT_MESH")
scene.select(grid, "EDGE", [(0, 1)])
predict("an open edge", "EDIT_MESH")
scenes.leave_edit()

plain = scene.grid("Plain", 2, 2)
triangles = scene.mesh_object("Triangles", [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)], [(0, 1, 2), (1, 3, 2)])
scenes.edit([plain])
scene.select(plain, "FACE", [0])
predict("a quad without marks", "EDIT_MESH")
scenes.leave_edit()
scenes.edit([triangles])
scene.select(triangles, "FACE", [0, 1])
predict("triangles", "EDIT_MESH")
scenes.leave_edit()

rig = scene.armature("Rig", [(name, (index, 0, 0), (index, 0, 1), None, False) for index, name in enumerate("ABC")])
scenes.leave_edit()
shapes = [scene.cube("Round"), scene.cube("Square")]
for name, shape in zip("ABC", (shapes[0], shapes[0], shapes[1])):
    rig.pose.bones[name].custom_shape = shape
scenes.make_active([rig])
scenes.edit([rig])
scene.select_edit_bones(rig, ["A"])
predict("a bone sharing its shape", "EDIT_ARMATURE")
scenes.leave_edit()
collection = rig.data.collections.new("Arms")
for name in "AB":
    rig.pose.bones[name].color.palette = "THEME01"
    collection.assign(rig.data.bones[name])
rig.pose.bones["C"].color.palette = "THEME02"
bpy.ops.object.mode_set(mode="POSE")
scene.select_pose_bones(rig, ["A"])
predict("a pose bone sharing its shape, colour and collection", "POSE")
bpy.ops.object.mode_set(mode="OBJECT")

for bone in rig.pose.bones:
    bone.color.palette = "DEFAULT"
rig.data.bones["A"].color.palette = "THEME03"
rig.pose.bones["B"].color.palette = "THEME03"
rig.pose.bones["C"].color.palette = "THEME02"
bpy.ops.object.mode_set(mode="POSE")
scene.select_pose_bones(rig, ["A"])
predict("a pose bone with the bone colour of an overridden one", "POSE")
bpy.ops.object.mode_set(mode="OBJECT")

scenes.record("predictions", predictions)
"""


def test_predictions_follow_the_scene(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    predictions = outcome.results["predictions"]

    def tokens(name: str) -> set[str]:
        return set(predictions[name]["tokens"])

    assert outcome.errors == []
    assert {"GLOBAL::PREDICTIONS_EXECUTED", "HIERARCHY::TARGET_HAS_PARENT"} <= tokens("a child")
    assert "HIERARCHY::TARGET_HAS_PARENT" not in tokens("a loose object")
    assert {"MESH::HAS_EDGE_SEAMS", "EDGES::TARGET_HAS_SEAM", "GLOBAL::IS_EDIT_MESH_EDGE_MODE"} <= tokens("a seam")
    assert "mesh.select_pro_select_connected_similar_edges" in predictions["a seam"]["operators"]
    assert "EDGES::TARGET_IS_BOUNDARY_EDGE" in tokens("an open edge")
    assert "EDGES::TARGET_HAS_SEAM" not in tokens("an open edge")
    assert "MESH::HAS_EDGE_SEAMS" not in tokens("a quad without marks")
    assert "FACES::SELECTION_HAS_TRIANGLES" in tokens("triangles")
    assert "FACES::SELECTION_HAS_TRIANGLES" not in tokens("a quad without marks")
    assert "BONES::SELECTION_HAS_SHARED_SHAPES" in tokens("a bone sharing its shape")
    assert {
        "BONES::SELECTION_HAS_SHARED_SHAPES", "BONES::SELECTION_HAS_SHARED_COLORS",
        "BONES::SELECTION_HAS_SHARED_BONE_COLLECTIONS",
    } <= tokens("a pose bone sharing its shape, colour and collection")
    assert "BONES::SELECTION_HAS_SHARED_COLORS" in tokens("a pose bone with the bone colour of an overridden one")


# The varied directions token is given if Blender's Select Similar Direction, run on the selection,
# would leave a visible point unselected. Curves of every spline type that wobble more and more
# about a straight line, on objects rotated and scaled at random, with some points hidden, are
# compared with the operator itself. So are two curves whose points all point the same way.
CURVE_SCRIPT = """
import bpy
import random
from mathutils import Vector
scenes.clear_scene()
cache = scenes.addon("modules.predict.prediction_cache")
menu = scenes.addon_classes()["SELECT_PRO_MT_predict"]
outcomes = []

def points_of(spline):
    return spline.bezier_points if spline.type == "BEZIER" else spline.points

def random_vector(size):
    return Vector([random.uniform(-size, size) for _ in range(3)])

def wobbly_curve(wobble):
    def fill(data):
        for kind in ("BEZIER", "POLY", "NURBS"):
            spline = data.splines.new(kind)
            spline.use_cyclic_u = random.random() < 0.2
            points = points_of(spline)
            points.add(random.randint(1, 6))
            for index, point in enumerate(points):
                co = Vector((index * 2, 0, 0)) + random_vector(wobble)
                if kind == "BEZIER":
                    point.co = co
                    point.handle_left_type = point.handle_right_type = "FREE"
                    point.handle_left = co - Vector((1, 0, 0)) + random_vector(wobble)
                    point.handle_right = co + Vector((1, 0, 0)) + random_vector(wobble)
                else:
                    point.co = (*co, 1)

    return fill

def straight_curve(data, kind):
    spline = data.splines.new(kind)
    points = points_of(spline)
    points.add(3)
    for index, point in enumerate(points):
        if kind == "BEZIER":
            point.co = (index * 2, 0, 0)
            point.handle_left_type = point.handle_right_type = "FREE"
            point.handle_left = (index * 2 - 1, 0, 0)
            point.handle_right = (index * 2 + 1, 0, 0)
        else:
            point.co = (index, 0, 0, 1)

def select_some(obj):
    for spline in obj.data.splines:
        for index, point in enumerate(points_of(spline)):
            selected = random.random() < 0.3 or index == 0
            if spline.type == "BEZIER":
                point.select_control_point = point.select_left_handle = point.select_right_handle = selected
            else:
                point.select = selected
            point.hide = not selected and random.random() < 0.1

def compare(name, fill):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    fill(data)
    obj = bpy.data.objects.new(name, data)
    obj.rotation_euler = random_vector(3)
    obj.scale = [random.uniform(0.3, 3) for _ in range(3)]
    scenes.CONTEXT.scene.collection.objects.link(obj)
    scenes.make_active([obj])
    bpy.ops.object.mode_set(mode="EDIT")
    select_some(obj)
    scenes.CONTEXT.view_layer.update()
    scenes.draw_everything()
    scenes.plain_instance(menu)._get_predicted_operators("EDIT_CURVE")
    varied = "CURVES::HAS_VARIED_DIRECTIONS" in cache.get_tokens("EDIT_CURVE")
    bpy.ops.curve.select_similar(type="DIRECTION")
    unselected = any(
        not point.hide and not (point.select_control_point if spline.type == "BEZIER" else point.select)
        for spline in obj.data.splines for point in points_of(spline)
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    outcomes.append([name, varied, unselected])

for seed in range(40):
    random.seed(seed)
    compare(f"Wobbly{seed}", wobbly_curve(seed / 40))
random.seed(0)
compare("Straight poly", lambda data: straight_curve(data, "POLY"))
compare("Straight Bezier", lambda data: straight_curve(data, "BEZIER"))
scenes.record("outcomes", outcomes)
"""


def test_varied_directions_match_what_select_similar_direction_leaves_unselected(
    blender: Session, tmp_path: Path,
) -> None:
    outcome = run(blender, CURVE_SCRIPT, tmp_path)
    outcomes = outcome.results["outcomes"]

    assert outcome.errors == []
    assert [[name, varied] for name, varied, unselected in outcomes if varied != unselected] == []
    assert sum(varied for _name, varied, _unselected in outcomes) in range(10, len(outcomes) - 10)
