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
from tooling.lib.blender_session import Session, run, snapshot


SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"

# Each state records every operator's poll message, polled in the editor the state names. Each operator is also polled
# through `bpy.ops`, to check that the plain copies `poll_message` calls pass and fail as the registered operators do.
SCRIPT = """
import sys
import bpy
import contextlib
scenes.clear_scene()
scene = select_pro_scenes
tool_settings = scenes.CONTEXT.tool_settings
states = {}
disagreements = []

def capture(name, editor=scenes.view_3d):
    with editor():
        states[name] = scenes.poll_messages()
        for idname, message in states[name].items():
            if (message is None) != scenes.polls(idname):
                disagreements.append([name, idname])

@contextlib.contextmanager
def patched(attribute, value):
    module = scenes.module_name()
    modules = [loaded for name, loaded in sys.modules.items() if name.startswith(module) and hasattr(loaded, attribute)]
    originals = [getattr(loaded, attribute) for loaded in modules]
    for loaded in modules:
        setattr(loaded, attribute, value)
    try:
        yield
    finally:
        for loaded, original in zip(modules, originals):
            setattr(loaded, attribute, original)

capture("object mode, nothing selected")
root = scene.cube("Root")
child = scene.cube("Child", parent=root)
scenes.make_active([root])
capture("object mode, one object with a child")
scenes.make_active([child])
capture("object mode, a child")

grid = scene.uv_quads("Grid", [(0, 0, 0.2, 0.2), (0.5, 0, 0.7, 0.2)])
scenes.edit([grid])
for domain in scene.DOMAINS:
    scene.select(grid, domain, [(0, 1)] if domain == "EDGE" else [0])
    capture(f"edit mesh, {domain.lower()} mode")
with scenes.view_3d():
    scenes.call("view3d.select_pro_save_selection", name="")
capture("edit mesh, a saved selection")
with patched("NATIVE_AVAILABLE", False):
    capture("edit mesh, no native module")
tool_settings.use_uv_select_sync = False
scene.select_uvs(grid, [0])
capture("uv editor", scenes.uv_editor)
scenes.leave_edit()

curve = scene.curve("Path", 3)
scenes.edit([curve])
capture("edit curve")
scenes.leave_edit()
lattice = scene.lattice("Lattice", 3)
scenes.edit([lattice])
capture("edit lattice")
scenes.leave_edit()
rig = scene.armature("Rig", [("Root", (0, 0, 0), (0, 0, 1), None, False)])
scenes.edit([rig])
capture("edit armature")
scenes.leave_edit()
scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")
capture("pose")
bpy.ops.object.mode_set(mode="OBJECT")

scenes.record("states", states)
scenes.record("disagreements", disagreements)
"""


# A poll message is what users read when a button is greyed out, so each one is pinned for every operator in every
# state. A change to a poll that changes any message, or whether any poll passes, appears in the snapshot's diff.
def test_every_poll_message_matches_the_snapshot(blender: Session, tmp_path: Path) -> None:
    results = run(blender, SCRIPT, tmp_path).results
    states = results["states"]

    assert results["disagreements"] == []
    assert states == snapshot(SNAPSHOTS / "polls.json", states)
