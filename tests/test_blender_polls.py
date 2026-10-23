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
scenes.clear_scene()
scene = select_pro_scenes
states = {}
disagreements = []

def capture(name, editor=scenes.view_3d):
    with editor():
        states[name] = scenes.poll_messages()
        for idname, message in states[name].items():
            if (message is None) != scenes.polls(idname):
                disagreements.append([name, idname])

capture("object mode, nothing selected")
root = scene.cube("Root")
child = scene.cube("Child", parent=root)
scenes.make_active([root])
capture("object mode, one object with a child")
scenes.make_active([child])
capture("object mode, a child")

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
