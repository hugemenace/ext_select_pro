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
