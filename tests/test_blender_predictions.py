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
