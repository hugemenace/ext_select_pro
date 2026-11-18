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


import tomllib

from pathlib import Path
from tooling.lib.blender_session import Session, run


MANIFEST = Path(__file__).resolve().parents[1] / "blender_manifest.toml"

# Background Blender cannot draw, so every panel, menu and preference tab is drawn into a recorder
# that checks each property, operator, menu and list the draw names against what is registered.
# The menus run the predictions for the mode, so each mode is drawn with something selected.
SCRIPT = """
import bpy
scenes.clear_scene()
scene = select_pro_scenes
drawn = {}

def draw(name, menu_editor="VIEW_3D"):
    drawn[name] = scenes.draw_everything(menu_editor)

boxes = [scene.cube(f"Box{index}") for index in range(2)]
draw("object mode, nothing selected")
scenes.make_active(boxes)
draw("object mode")

grid = scene.uv_quads("Grid", [(0, 0, 0.2, 0.2), (0.5, 0, 0.7, 0.2)])
scenes.edit([grid])
for domain in scene.DOMAINS:
    scene.select(grid, domain, [(0, 1)] if domain == "EDGE" else [0])
    draw(f"edit mesh, {domain.lower()} mode")
scenes.CONTEXT.tool_settings.use_uv_select_sync = False
scene.select_uvs(grid, [0])
with scenes.uv_editor():
    draw("uv editor", "IMAGE_EDITOR")
scenes.leave_edit()

curve = scene.curve("Path", 3)
scenes.edit([curve])
scene.select_curve_points(curve, ["0:0"])
draw("edit curve")
scenes.leave_edit()
lattice = scene.lattice("Lattice", 3)
scenes.edit([lattice])
scene.select_lattice_points(lattice, [13])
draw("edit lattice")
scenes.leave_edit()
rig = scene.armature("Rig", [("Root", (0, 0, 0), (0, 0, 1), None, False), ("A", (0, 0, 1), (0, 0, 2), "Root", True)])
scenes.edit([rig])
scene.select_edit_bones(rig, ["A"])
draw("edit armature")
scenes.leave_edit()
scenes.make_active([rig])
bpy.ops.object.mode_set(mode="POSE")
scene.select_pose_bones(rig, ["A"])
draw("pose")
bpy.ops.object.mode_set(mode="OBJECT")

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


# Blender raises if `type` is set to a value the select mode does not accept. The pie's stand-in
# layout returns the properties of the operator's last run, so Blender checks each value the pie sets.
SELECT_MODES_SCRIPT = """
pie_menu = scenes.addon("modules.ui.pie_menu")
preferences = scenes.preferences()
tool_settings = scenes.CONTEXT.tool_settings
island_toggle = hasattr(tool_settings, "use_uv_select_island")


class Layout:
    def __init__(self, drawn, enabled=True):
        self.drawn = drawn
        self.enabled = enabled

    def row(self):
        return Layout(self.drawn)

    def separator(self):
        pass

    def operator(self, idname, **options):
        self.drawn.append(self.enabled)

        return scenes.CONTEXT.window_manager.operator_properties_last(idname)


def set_mesh_mode(select_mode):
    tool_settings.mesh_select_mode = [select_mode == name for name in select_pro_scenes.DOMAINS]


def set_uv_mode(select_mode):
    if island_toggle:
        tool_settings.use_uv_select_island = select_mode == "ISLAND"
    tool_settings.uv_select_mode = "VERTEX" if island_toggle and select_mode == "ISLAND" else select_mode


def items(name):
    return [item.identifier for item in preferences.bl_rna.properties[name].enum_items if "__" in item.identifier]


scenes.edit([select_pro_scenes.grid("Grid", 2, 1)])
tool_settings.use_uv_select_sync = False
results = {}
editors = (
    ("EDIT_MESH", "edit_mesh", select_pro_scenes.DOMAINS, set_mesh_mode),
    ("EDIT_UV", "edit_uv", ("VERTEX", "EDGE", "FACE", "ISLAND"), set_uv_mode),
)
for mode, prefix, select_modes, set_mode in editors:
    names = [f"pie_{prefix}_{select_mode.lower()}_slot_1" for select_mode in select_modes]
    every_item = sorted({item for name in names for item in items(name)})
    for select_mode in select_modes:
        set_mode(select_mode)
        offered = items(f"pie_{prefix}_{select_mode.lower()}_slot_1")
        drawn, failed = [], []
        for item in every_item:
            try:
                pie_menu._draw_slot(Layout(drawn), item, mode, scenes.CONTEXT)
            except Exception as error:
                failed.append(f"{item}: {error}")
        disabled = [item for item, enabled in zip(every_item, drawn) if not enabled]
        results[f"{mode} {select_mode}"] = {
            "failed": failed,
            "disabled": disabled,
            "not offered": [item for item in every_item if item not in offered],
        }
scenes.record("select modes", results)
"""


def test_each_select_mode_offers_and_draws_only_the_items_it_accepts(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SELECT_MODES_SCRIPT, tmp_path)
    results = outcome.results["select modes"]

    assert outcome.errors == []
    assert len(results) == 7
    assert {name: result["failed"] for name, result in results.items() if result["failed"]} == {}
    assert all(result["not offered"] for result in results.values())
    assert {name: result["disabled"] for name, result in results.items()} == {
        name: result["not offered"] for name, result in results.items()
    }


# Opening a menu in a background Blender crashes it, so the `bpy` of `common.menus`,
# where the operator opens the menu, records the operators it calls instead.
CALL_MENU_SCRIPT = """
calls = scenes.OperatorCalls()
scenes.addon("common.menus").bpy = calls
scenes.call("wm.select_pro_call_menu", name="SELECT_PRO_MT_predict")
scenes.call("wm.select_pro_call_menu", name="SELECT_PRO_MT_pie", pie=True)
scenes.record("calls", calls.calls)
pie = scenes.operator("wm.select_pro_call_menu").get_rna_type().properties["pie"]
scenes.record("pie remembered", not pie.is_skip_save)
"""


def test_the_menu_operator_opens_the_menu_or_the_pie_menu(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, CALL_MENU_SCRIPT, tmp_path)

    assert outcome.errors == []
    assert outcome.results["calls"] == [["wm.call_menu", []], ["wm.call_menu_pie", []]]
    assert outcome.results["pie remembered"] is False


# The `bpy` of the config panel records the operators it calls, so that the folder is not opened in a file browser.
OPEN_CONFIG_FOLDER_SCRIPT = """
calls = scenes.OperatorCalls()
scenes.addon("modules.ui.config_panel").bpy = calls
scenes.call("wm.select_pro_open_config_folder")
scenes.record("calls", calls.calls)
"""


def test_open_config_folder_opens_the_folder_through_blender(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, OPEN_CONFIG_FOLDER_SCRIPT, tmp_path)

    assert outcome.errors == []
    assert outcome.results["calls"] == [["wm.path_open", []]]


# The General tab starts with the native module's state, up to the first separator. Without
# the module, it names the binary it expected, so a user can report what is missing.
NATIVE_STATE_SCRIPT = """
from pathlib import Path
native = scenes.addon("modules.native")
tabs = scenes.addon("modules.preferences.tabs")
binary = scenes.addon("common.native").binary_path(Path(native.__file__).parent)
loaded = native.NATIVE_AVAILABLE
states = {}

def capture(name):
    items, problems = [], []
    tabs.draw_general(scenes.LayoutRecorder(scenes.CONTEXT, problems, name, items), scenes.preferences())
    end = next(index for index, item in enumerate(items) if item.get("item") == "separator")
    states[name] = {"items": items[: end + 1], "problems": problems}

capture("loaded")
native.NATIVE_AVAILABLE = False
capture("missing")
native.NATIVE_AVAILABLE = loaded
scenes.record("states", states)
scenes.record("binary", str(binary))
"""


def label(text: str, **options: object) -> dict[str, object]:
    return {"item": "label", "text": text, **options}


def test_the_general_tab_shows_whether_the_native_module_loaded(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, NATIVE_STATE_SCRIPT, tmp_path)
    states, binary = outcome.results["states"], outcome.results["binary"]
    version = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    missing = (
        "Select Pro's native module failed to load — predictions and the tools that need it are disabled until it does."
    )
    row = {"layout": "row", "settings": {"alert": True}, "items": [label(missing, icon="ERROR")]}
    column = {"layout": "column", "align": True, "settings": {}, "items": [row, label(f"Expected: {binary}")]}

    assert outcome.errors == []
    assert {name: state["problems"] for name, state in states.items()} == {"loaded": [], "missing": []}
    assert states["loaded"]["items"] == [
        label(f"Native module loaded — v{version}", icon="CHECKMARK"), {"item": "separator"},
    ]
    assert states["missing"]["items"] == [
        {"layout": "box", "settings": {}, "items": [column]},
        {"item": "separator"},
    ]
