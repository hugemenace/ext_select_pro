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


# Usage stats never start in a background Blender or from a working copy, so the script lets them
# start, and replaces the send so that nothing leaves the machine. Opening a menu in a background
# Blender crashes it, so the menu operator's `bpy` records the operators it calls instead.
SCRIPT = """
usage_stats = scenes.addon("common.usage_stats")
usage_stats._in_background = lambda: False
usage_stats._packaged = lambda host: True
usage_stats._send = lambda url, beacon, done: done(usage_stats.Outcome.FAILED)
usage_stats.start(scenes.addon().HOST)
scenes.addon("modules.ui.call_menu").bpy = scenes.OperatorCalls()

scenes.call("wm.select_pro_reset_double_click_defaults")
scenes.call("wm.select_pro_call_menu", name="SELECT_PRO_MT_pie", pie=True)

scenes.record("counts", usage_stats._state.counts())
scenes.record("setting", scenes.preferences().send_usage_stats)
usage_stats.stop()
"""


def test_finished_operators_and_opened_menus_are_counted(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)

    assert outcome.errors == []
    assert outcome.results["counts"] == {"wm.select_pro_reset_double_click_defaults": 1, "SELECT_PRO_MT_pie": 1}
    assert outcome.results["setting"] is True
