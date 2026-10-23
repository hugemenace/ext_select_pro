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


# Background Blender cannot draw, so every panel, menu and preference tab is drawn into a recorder
# that checks each property, operator, menu and list the draw names against what is registered.
# The menus run the predictions for the mode, so each mode is drawn with something selected.
SCRIPT = """
scenes.clear_scene()
scene = select_pro_scenes
drawn = {}

def draw(name, menu_editor="VIEW_3D"):
    drawn[name] = scenes.draw_everything(menu_editor)

boxes = [scene.cube(f"Box{index}") for index in range(2)]
draw("object mode, nothing selected")
scenes.make_active(boxes)
draw("object mode")

scenes.record("drawn", drawn)
"""


def test_everything_draws_in_every_mode(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    drawn = outcome.results["drawn"]
    failures = {
        f"{mode}: {name}": state
        for mode, result in drawn.items()
        for name, state in result["drawn"].items()
        if state not in ("drawn", "hidden")
    }

    assert outcome.errors == []
    assert {mode: result["problems"] for mode, result in drawn.items() if result["problems"]} == {}
    assert failures == {}
