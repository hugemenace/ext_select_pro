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


# Tiles has two square UV islands and one rectangular one, and More has one square island of the
# same size. Both objects are in edit mode together, so the operator compares islands across them.
SCENE = """
scenes.clear_scene()
scene = select_pro_scenes
tool_settings = scenes.CONTEXT.tool_settings
tiles = scene.uv_quads("Tiles", [(0, 0, 0.2, 0.2), (0.5, 0, 0.7, 0.2), (0, 0.5, 0.4, 0.7)])
more = scene.uv_quads("More", [(0.5, 0.5, 0.7, 0.7)])
scenes.edit([tiles, more])
"""


def test_island_shape_matches_islands_in_every_object(blender: Session, tmp_path: Path) -> None:
    script = SCENE + """
tool_settings.use_uv_select_sync = False
scene.select_uvs(tiles, [0])
scene.select_uvs(more, [])
with scenes.uv_editor():
    scenes.call("uv.select_pro_select_similar_island_shape")
scenes.record("selected", [scene.uv_selection(tiles, False), scene.uv_selection(more, False)])
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["selected"] == [[0, 1], [0]]


# With sync selection, the UV selection is the mesh selection.
def test_island_shape_with_sync_selection_selects_mesh_faces(blender: Session, tmp_path: Path) -> None:
    script = SCENE + """
tool_settings.use_uv_select_sync = True
scene.select(tiles, "FACE", [0])
scene.select(more, "FACE", [])
with scenes.uv_editor():
    scenes.call("uv.select_pro_select_similar_island_shape")
scenes.record("selected", [scene.selection(tiles, "FACE"), scene.selection(more, "FACE")])
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["selected"] == [[0, 1], [0]]
