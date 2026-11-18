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


import json

from pathlib import Path
from tooling.lib.blender_session import Session, run


PREFERENCES_FILE = "select_pro_preferences.json"

KEYMAPS = ["Object Mode", "Mesh", "Curve", "Armature", "Lattice", "UV Editor", "Pose"]

# Only the extension's own items are listed: the ones that call its menus or its double-click operators.
ACTIVE_BINDINGS = """
def active_bindings():
    bindings = []
    for keymap in scenes.CONTEXT.window_manager.keyconfigs.addon.keymaps:
        for item in keymap.keymap_items:
            menu = getattr(item.properties, "name", "") if item.idname == "wm.select_pro_call_menu" else ""
            ours = menu.startswith("SELECT_PRO_") or item.idname.endswith(".select_pro_double_click")
            if ours and item.active:
                bindings.append([keymap.name, item.idname, menu, item.type, item.value, item.shift])
    return sorted(bindings)
"""


# Earlier versions saved the pie slots and the double-click operators in their own sections of the preferences
# file, beside the paths of custom prediction files. A slot set to an item that no longer exists keeps its default.
def test_preferences_saved_by_earlier_versions_are_restored(blender: Session, tmp_path: Path) -> None:
    earlier = {
        "filepaths": [{"filepath": "/predictions/custom.json", "enabled": True}],
        "pie_slots": {"pie_object_slot_1": "MAIN_MENU", "pie_object_slot_2": "NOT_AN_ITEM"},
        "double_click": {"double_click_object_operator": "SELECT_SIMILAR_NAME"},
    }
    script = """
preferences = scenes.preferences()
names = ("pie_object_slot_1", "pie_object_slot_2", "double_click_object_operator")
scenes.record("restored", [getattr(preferences, name) for name in names])
"""
    outcome = run(blender, script, tmp_path, {PREFERENCES_FILE: json.dumps(earlier)})
    saved = json.loads((blender.profile / "config" / PREFERENCES_FILE).read_text(encoding="utf-8"))

    assert outcome.results["restored"] == ["MAIN_MENU", "SP_SIMILAR_SIZE__DIMENSIONS", "SELECT_SIMILAR_NAME"]
    assert saved["filepaths"] == earlier["filepaths"]
    assert saved["preferences"]["pie_object_slot_1"] == "MAIN_MENU"
    assert saved["preferences"]["double_click_object_operator"] == "SELECT_SIMILAR_NAME"


# A select mode's pie slots only offer the items whose `type` that select mode accepts.
def test_a_slot_saved_with_an_item_its_select_mode_does_not_offer_keeps_its_default(
    blender: Session, tmp_path: Path,
) -> None:
    saved = {
        "pie_edit_mesh_vertex_slot_2": "SIMILAR__FACE_AREA",
        "pie_edit_mesh_face_slot_4": "SIMILAR__FACE_AREA",
        "pie_edit_uv_face_slot_1": "SIMILAR__ISLAND_FACES",
        "pie_edit_uv_island_slot_4": "SIMILAR__ISLAND_FACES",
    }
    script = f"""
scenes.record("slots", {{name: getattr(scenes.preferences(), name) for name in {list(saved)}}})
"""
    outcome = run(blender, script, tmp_path, {PREFERENCES_FILE: json.dumps({"preferences": saved})})

    assert outcome.results["slots"] == {
        "pie_edit_mesh_vertex_slot_2": "SP_VERTEX_PROXIMITY__ALL",
        "pie_edit_mesh_face_slot_4": "SIMILAR__FACE_AREA",
        "pie_edit_uv_face_slot_1": "LINKED__DEFAULT",
        "pie_edit_uv_island_slot_4": "SIMILAR__ISLAND_FACES",
    }


# The menu key opens the pie menu instead of the main menu, the double-click bindings move to the
# mouse button that selects, and a mode's double-click bindings switch off with its preference.
def test_preferences_switch_the_keymap_items(blender: Session, tmp_path: Path) -> None:
    script = ACTIVE_BINDINGS + """
preferences = scenes.preferences()
scenes.record("default", active_bindings())
preferences.enable_pie_menu = True
preferences.right_click_select = True
preferences.enable_double_click_pose_operator = False
scenes.record("switched", active_bindings())
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.results == {
        "default": bindings("SELECT_PRO_MT_predict", "LEFTMOUSE", KEYMAPS),
        "switched": bindings("SELECT_PRO_MT_pie", "RIGHTMOUSE", KEYMAPS[:-1]),
    }


# Each mode's double-click preference switches off that mode's double-click bindings and no others.
def test_each_double_click_preference_switches_off_its_own_bindings(blender: Session, tmp_path: Path) -> None:
    script = ACTIVE_BINDINGS + """
preferences = scenes.preferences()
switched = {}
for name in sorted(preferences.bl_rna.properties.keys()):
    if name.startswith("enable_double_click_"):
        setattr(preferences, name, False)
        switched[name] = active_bindings()
        setattr(preferences, name, True)
scenes.record("switched", switched)
"""
    outcome = run(blender, script, tmp_path)
    modes = {"object": "Object Mode", "edit_mesh": "Mesh", "edit_curve": "Curve", "edit_armature": "Armature"}
    modes |= {"edit_lattice": "Lattice", "edit_uv": "UV Editor", "pose": "Pose"}

    assert outcome.results["switched"] == {
        f"enable_double_click_{mode}_operator": bindings(
            "SELECT_PRO_MT_predict", "LEFTMOUSE", [keymap for keymap in KEYMAPS if keymap != switched_off],
        )
        for mode, switched_off in modes.items()
    }


# The sidebar panels, the context menu entries and the Smart Select Toggle are read when their modules
# register, so changing them asks for a reload. Every other setting takes effect straight away.
def test_only_the_settings_read_on_registration_ask_for_a_reload(blender: Session, tmp_path: Path) -> None:
    script = """
bootstrap = scenes.addon("common.bootstrap")
preferences = scenes.preferences()
reloads = []
for prop in preferences.bl_rna.properties:
    if prop.type != "BOOLEAN" or prop.is_readonly or prop.is_skip_save:
        continue
    value = getattr(preferences, prop.identifier)
    setattr(preferences, prop.identifier, not value)
    if bootstrap.reload_pending():
        reloads.append(prop.identifier)
    setattr(preferences, prop.identifier, value)
    bootstrap._reload_pending = False
scenes.record("reloads", sorted(reloads))
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.results["reloads"] == [
        "enable_context_menu", "enable_sidebar_configuration", "enable_sidebar_integration",
        "enable_smart_select_toggle",
    ]


# Every saved preference is drawn on one of the tabs, with each of the pie menu's modes expanded.
DRAWN_PREFERENCES_SCRIPT = """
preferences = scenes.preferences()
properties = [prop for prop in preferences.bl_rna.properties if not prop.is_readonly]
for prop in properties:
    if prop.identifier.startswith("pie_show_"):
        setattr(preferences, prop.identifier, True)
drawn, problems = set(), []

def collect(items):
    for item in items:
        if "prop" in item:
            drawn.add(item["prop"])
        collect(item.get("items", []))

for tab in scenes.addon("modules.preferences.tabs").TABS:
    items = []
    tab.draw(scenes.LayoutRecorder(scenes.CONTEXT, problems, tab.key, items), preferences)
    collect(items)
saved = [prop.identifier for prop in properties if not prop.is_skip_save and prop.identifier != "bl_idname"]
scenes.record("not drawn", sorted(set(saved) - drawn))
scenes.record("problems", problems)
"""


def test_every_saved_preference_is_drawn_on_a_tab(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, DRAWN_PREFERENCES_SCRIPT, tmp_path)

    assert outcome.errors == []
    assert outcome.results == {"not drawn": [], "problems": []}


def bindings(menu: str, button: str, double_click_keymaps: list[str]) -> list[list[str | bool]]:
    dispatches = {"Object Mode": "object", "Mesh": "mesh", "Curve": "curve", "Armature": "armature"}
    dispatches |= {"Lattice": "lattice", "UV Editor": "uv", "Pose": "pose"}
    menus = [
        [keymap, "wm.select_pro_call_menu", menu, "A", value, False]
        for keymap in KEYMAPS
        for value in ("PRESS", "DOUBLE_CLICK")
    ]
    double_clicks = [
        [keymap, f"{dispatches[keymap]}.select_pro_double_click", "", button, "DOUBLE_CLICK", shift]
        for keymap in double_click_keymaps
        for shift in (False, True)
    ]

    return sorted(menus + double_clicks)
