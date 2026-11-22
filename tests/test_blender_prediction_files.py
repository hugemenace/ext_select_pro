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

from typing import Any
from pathlib import Path
from tooling.lib.blender_session import Session, run


PREFERENCES_FILE = "select_pro_preferences.json"
CONFIG_VERSION = 1

# A custom file changes the score of an existing entry and adds a new entry. It also names an
# operator by its idname in earlier versions, and matches tokens by their names in earlier
# versions, as a file made by Generate Custom Config in those versions does. Its parameters
# are stored as `[value, type name]` pairs, so that sets and tuples can be stored in JSON.
CUSTOM = {
    "__VERSION__": CONFIG_VERSION,
    "__NAME__": "Mine",
    "OBJECT": {
        "CAMERA": {"DEFAULT": {"score": 5}},
        "SP_HIERARCHY": {"PARENT": {"operator": "object.sp_select_hierarchy", "score": 7}},
        "CUSTOM": {
            "MINE": {
                "operator": "object.select_pattern",
                "text": "Mine",
                "prediction_text": "Mine",
                "score": 10,
                "params": {"pattern": ["*_mine", "str"], "extend": [False, "bool"], "flags": [["A"], "set"]},
                "match_tokens": [
                    "OBJECTS::HAS_MULTI_OBJECTS",
                    ["OBJECTS::TARGET_HAS_CON_CHILD_OF_TARGET", "SELECTION::SINGLE"],
                ],
            },
        },
    },
}


def config_path(blender: Session, name: str) -> str:
    return str(blender.profile / "config" / name)


def test_enabled_custom_files_change_the_operator_table_at_startup(blender: Session, tmp_path: Path) -> None:
    entries = [
        {"filepath": config_path(blender, "custom.json"), "enabled": True},
        {"filepath": config_path(blender, "disabled.json"), "enabled": False},
        {"filepath": config_path(blender, "missing.json"), "enabled": True},
        {"filepath": config_path(blender, "malformed.json"), "enabled": True},
    ]
    disabled = {"__VERSION__": CONFIG_VERSION, "OBJECT": {"MIRROR": {"DEFAULT": {"score": 1}}}}
    files = {
        PREFERENCES_FILE: json.dumps({"filepaths": entries}),
        "custom.json": json.dumps(CUSTOM),
        "disabled.json": json.dumps(disabled),
        "malformed.json": "{",
    }
    script = """
import bpy
table = scenes.addon("modules.config.operator_table").OPERATORS["OBJECT"]
mine = table["CUSTOM"]["MINE"]
on_load_post = next(handler for handler in bpy.app.handlers.load_post if handler.__name__ == "on_load_post")
on_load_post()
listed = [[item.filepath.rsplit("/", 1)[-1], item.enabled, item.display_name] for item in
    scenes.CONTEXT.scene.select_pro.config_paths]
scenes.record("loaded", {
    "camera score": table["CAMERA"]["DEFAULT"]["score"],
    "mirror score": table["MIRROR"]["DEFAULT"]["score"],
    "renamed": [table["SP_HIERARCHY"]["PARENT"]["operator"], table["SP_HIERARCHY"]["PARENT"]["score"]],
    "mine": [mine["operator"], mine["score"], sorted((key, type(value).__name__) for key, value in
        mine["params"].items())],
    "mine tokens": mine["match_tokens"],
    "listed": listed,
})
"""
    outcome = run(blender, script, tmp_path, files)

    assert outcome.errors == []
    assert outcome.results["loaded"] == {
        "camera score": 5,
        "mirror score": 100,
        "renamed": ["object.select_pro_select_hierarchy", 7],
        "mine": ["object.select_pattern", 10, [["extend", "bool"], ["flags", "set"], ["pattern", "str"]]],
        "mine tokens": [
            "OBJECTS::HAS_MULTIPLE_OBJECTS",
            ["OBJECTS::TARGET_HAS_CONSTRAINT_CHILD_OF_TARGET", "SELECTION::SINGLE"],
        ],
        "listed": [
            ["custom.json", True, "Mine"],
            ["disabled.json", False, ""],
            ["missing.json", True, ""],
            ["malformed.json", True, ""],
        ],
    }


# A custom file only changes the fields it gives, so the score change keeps the entry's settings. A new entry
# takes the built-in entries' defaults for the fields it leaves out, and its `text` as its `prediction_text`.
def test_a_custom_file_keeps_the_fields_it_leaves_out(blender: Session, tmp_path: Path) -> None:
    custom = {
        "__VERSION__": CONFIG_VERSION,
        "OBJECT": {"CUSTOM": {"MINE": {"operator": "object.select_pattern", "text": "Mine", "score": 10}}},
        "EDIT_MESH": {"TRAIT": {"TRIANGLES": {"score": 300}}},
    }
    files = {
        PREFERENCES_FILE: json.dumps(
            {"filepaths": [{"filepath": config_path(blender, "custom.json"), "enabled": True}]},
        ),
        "custom.json": json.dumps(custom),
    }
    script = """
table = scenes.addon("modules.config.operator_table")
triangles = table.OPERATORS["EDIT_MESH"]["TRAIT"]["TRIANGLES"]
base = table.BASE_OPERATORS["EDIT_MESH"]["TRAIT"]["TRIANGLES"]
items = scenes.addon("modules.preferences.preferences").PIE_SLOT_ITEMS["object"]
scenes.record("loaded", {
    "triangles": [triangles["score"], triangles == {**base, "score": 300}],
    "mine": table.OPERATORS["OBJECT"]["CUSTOM"]["MINE"],
    "pie item": [list(item) for item in items if item[0] == "CUSTOM__MINE"],
})
"""
    outcome = run(blender, script, tmp_path, files)

    assert outcome.errors == []
    assert outcome.results["loaded"] == {
        "triangles": [300, True],
        "mine": {
            "operator": "object.select_pattern",
            "text": "Mine",
            "icon": "NONE",
            "score": 10,
            "params": {},
            "prediction_text": "Mine",
            "match_tokens": [],
            "invoke": False,
            "prediction_invoke": False,
            "pie_menu_option": True,
        },
        "pie item": [["CUSTOM__MINE", "Mine", "object.select_pattern"]],
    }


VERIFY_CASES: dict[str, Any] = {
    "valid": CUSTOM,
    "not an object": [1],
    "no version": {"OBJECT": {}},
    "another version": {"__VERSION__": 2},
    "unknown mode": {"__VERSION__": 1, "SCULPT": {}},
    "op sets not an object": {"__VERSION__": 1, "OBJECT": []},
    "ops not an object": {"__VERSION__": 1, "OBJECT": {"CAMERA": []}},
    "null operator": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": None}}},
    "operator not an object": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": 1}}},
    "new entry without a score": {"__VERSION__": 1, "OBJECT": {"NEW": {"DEFAULT": {"operator": "a.b", "text": "B"}}}},
    "score not a number": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": {"score": "high"}}}},
    "param not a pair": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": {"params": {"action": "SELECT"}}}}},
    "param with three items": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": {"params": {"a": [1, "int", 2]}}}}},
    "param of an unknown type": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": {"params": {"a": [1, "dict"]}}}}},
    "sub-param not a pair": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": {"params": {"a": {"b": 1}}}}}},
    "match token not a string": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": {"match_tokens": [1]}}}},
    "nested match token not a string": {"__VERSION__": 1, "OBJECT": {"CAMERA": {"DEFAULT": {"match_tokens": [[1]]}}}},
}


def test_verification_names_the_first_problem_in_a_file(blender: Session, tmp_path: Path) -> None:
    folder = tmp_path / "files"
    folder.mkdir()

    for index, content in enumerate(VERIFY_CASES.values()):
        (folder / f"{index}.json").write_text(json.dumps(content), encoding="utf-8")

    (folder / "malformed.json").write_text("{", encoding="utf-8")
    script = f"""
from pathlib import Path
files = scenes.addon("modules.predict.predictions_config_file")
verify = scenes.addon("common.predict_files").verify
base = scenes.addon("modules.config.operator_table").BASE_OPERATORS
folder = Path({str(folder)!r})
names = sorted(folder.glob("*.json"), key=lambda path: path.stem)
scenes.record("messages", {{path.stem: verify(base, str(path), 1) for path in names}})
scenes.record("missing", verify(base, str(folder / "absent.json"), 1))
"""
    outcome = run(blender, script, tmp_path)
    messages = outcome.results["messages"]
    by_case = {name: messages[str(index)] for index, name in enumerate(VERIFY_CASES)}
    prefix = "Predictions config file"

    assert outcome.errors == []
    assert by_case == {
        "valid": None,
        "not an object": f"{prefix} does not contain a root JSON object",
        "no version": f"{prefix} is missing the required __VERSION__ key",
        "another version": f"{prefix} version mismatch: expected [1], got [2]",
        "unknown mode": f"{prefix} contains an invalid mode: [SCULPT]",
        "op sets not an object": f"{prefix} contains invalid op_sets type for mode [OBJECT] (requires OBJECT)",
        "ops not an object": f"{prefix} contains invalid ops type for [OBJECT/CAMERA] (requires OBJECT)",
        "null operator": f"{prefix} contains a null operator: [OBJECT/CAMERA/DEFAULT]",
        "operator not an object": f"{prefix} contains an invalid operator data type: [OBJECT/CAMERA/DEFAULT] "
        "(requires OBJECT)",
        "new entry without a score": f"{prefix} is missing a required key for new entry: [OBJECT/NEW/DEFAULT/SCORE]",
        "score not a number": f"{prefix} contains an invalid key type: [OBJECT/CAMERA/DEFAULT/SCORE] (requires INT)",
        "param not a pair": f"{prefix} contains an invalid param value type: [OBJECT/CAMERA/DEFAULT/PARAMS/action] "
        "(requires ARRAY or OBJECT)",
        "param with three items": f"{prefix} contains an invalid param value length: [OBJECT/CAMERA/DEFAULT/PARAMS/a] "
        "(requires length 2)",
        "param of an unknown type": f"{prefix} contains an unknown param type: [OBJECT/CAMERA/DEFAULT/PARAMS/a] "
        "(type: dict)",
        "sub-param not a pair": f"{prefix} contains an invalid sub-param value type: "
        "[OBJECT/CAMERA/DEFAULT/PARAMS/a/b] (requires ARRAY)",
        "match token not a string": f"{prefix} contains invalid match_tokens element type: "
        "[OBJECT/CAMERA/DEFAULT/MATCH_TOKENS[0]] (requires STRING or ARRAY)",
        "nested match token not a string": f"{prefix} contains invalid match_tokens nested array: "
        "[OBJECT/CAMERA/DEFAULT/MATCH_TOKENS[0]] (requires all STRING elements)",
    }
    assert messages["malformed"] == f"{prefix} is malformed and cannot be decoded"
    assert outcome.results["missing"] == f"{prefix} not found"


# The generated file holds the whole operator table, so loading it gives back the same table. The table is copied
# before generating, to check that generating leaves it unchanged. JSON has no tuples, so a group of match tokens
# is loaded as a list. The menus match a list and a tuple in the same way, so the groups are compared as tuples.
def test_generating_a_custom_config_lists_a_file_that_loads_back_unchanged(blender: Session, tmp_path: Path) -> None:
    script = """
import copy
import json
from pathlib import Path
files = scenes.addon("modules.predict.predictions_config_file")
verify = scenes.addon("common.predict_files").verify
table = scenes.addon("modules.config.operator_table")
config = Path(scenes.addon("modules.predict.predictions_config_file").get_config_path(""))
original = copy.deepcopy(table.BASE_OPERATORS)
idname = "wm.select_pro_generate_custom_config"
before = scenes.polls(idname)
result = scenes.call(idname)
custom = config / "select_pro_custom_predictions.json"
preferences = json.loads((config / "select_pro_preferences.json").read_text())
loaded = files.load(copy.deepcopy(original), "select_pro_preferences.json", 1)

def grouped_as_tuples(table):
    for sets in table.values():
        for operators in sets.values():
            for operator in operators.values():
                if operator is not None:
                    operator["match_tokens"] = [token if isinstance(token, str) else tuple(token) for token in
                        operator["match_tokens"]]
    return table

scenes.record("generated", {
    "polls before": before,
    "result": result,
    "polls after": scenes.polls(idname),
    "listed": [item.filepath == str(custom) for item in scenes.CONTEXT.scene.select_pro.config_paths],
    "saved": preferences["filepaths"] == [{"filepath": str(custom), "enabled": True}],
    "verified": verify(original, str(custom), 1),
    "table unchanged": table.BASE_OPERATORS == original,
    "loads back unchanged": grouped_as_tuples(loaded) == grouped_as_tuples(original),
})
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["generated"] == {
        "polls before": True,
        "result": ["FINISHED"],
        "polls after": False,
        "listed": [True],
        "saved": True,
        "verified": None,
        "table unchanged": True,
        "loads back unchanged": True,
    }


# Each step records the operator's result, the listed file names, the active index and the
# file names saved in the preferences file. A file that fails verification is not added.
def test_the_config_list_operators_keep_the_preferences_file_in_step(blender: Session, tmp_path: Path) -> None:
    folder = tmp_path / "files"
    folder.mkdir()

    for name in ("a", "b", "c"):
        (folder / f"{name}.json").write_text(json.dumps({"__VERSION__": CONFIG_VERSION, "__NAME__": name}), "utf-8")

    (folder / "bad.json").write_text(json.dumps({"OBJECT": {}}), encoding="utf-8")
    script = f"""
import json
from pathlib import Path
folder = Path({str(folder)!r})
files = scenes.addon("modules.predict.predictions_config_file")
scene = scenes.CONTEXT.scene
steps = {{}}

def step(name, idname, **properties):
    result = scenes.call(f"wm.select_pro_{{idname}}", **properties)
    saved = json.loads(Path(files.get_config_path("select_pro_preferences.json")).read_text())
    steps[name] = [
        result,
        [Path(item.filepath).stem for item in scene.select_pro.config_paths],
        scene.select_pro.config_path_index,
        [[Path(entry["filepath"]).stem, entry["enabled"]] for entry in saved["filepaths"]],
    ]

for name in ("a", "b", "c"):
    step(f"add {{name}}", "add_config_path", filepath=str(folder / f"{{name}}.json"))
step("add a file that fails verification", "add_config_path", filepath=str(folder / "bad.json"))
step("move c up", "move_config_path_up")
step("move c down", "move_config_path_down")
step("move the last file down", "move_config_path_down")
scene.select_pro.config_path_index = 0
step("move the first file up", "move_config_path_up")
step("edit a to c", "edit_config_path", filepath=str(folder / "c.json"))
step("edit a to a file that fails verification", "edit_config_path", filepath=str(folder / "bad.json"))
scene.select_pro.config_paths[1].enabled = False
step("remove the first file", "remove_config_path")
scenes.record("steps", steps)
"""
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []
    assert outcome.results["steps"] == {
        "add a": [["FINISHED"], ["a"], 0, [["a", True]]],
        "add b": [["FINISHED"], ["a", "b"], 1, [["a", True], ["b", True]]],
        "add c": [["FINISHED"], ["a", "b", "c"], 2, [["a", True], ["b", True], ["c", True]]],
        "add a file that fails verification": [
            ["CANCELLED"], ["a", "b", "c"], 2, [["a", True], ["b", True], ["c", True]],
        ],
        "move c up": [["FINISHED"], ["a", "c", "b"], 1, [["a", True], ["c", True], ["b", True]]],
        "move c down": [["FINISHED"], ["a", "b", "c"], 2, [["a", True], ["b", True], ["c", True]]],
        "move the last file down": [["FINISHED"], ["a", "b", "c"], 2, [["a", True], ["b", True], ["c", True]]],
        "move the first file up": [["FINISHED"], ["a", "b", "c"], 0, [["a", True], ["b", True], ["c", True]]],
        "edit a to c": [["FINISHED"], ["c", "b", "c"], 0, [["c", True], ["b", True], ["c", True]]],
        "edit a to a file that fails verification": [
            ["CANCELLED"], ["c", "b", "c"], 0, [["c", True], ["b", True], ["c", True]],
        ],
        "remove the first file": [["FINISHED"], ["b", "c"], 0, [["b", False], ["c", True]]],
    }
