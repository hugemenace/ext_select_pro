# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import re
import ast

from tests.module_files import ROOT, load


# The Rust tokens are string constants, found by their `GROUP::NAME` form. Python code names
# tokens through their groups, such as `GLOBAL.ALWAYS`, so those are found as `GROUP.NAME`.
TOKEN_LITERAL = re.compile(r'"([A-Z_]+::[A-Z0-9_]+)"')
TOKEN_ATTRIBUTE = re.compile(r"\b([A-Z_]+)\.([A-Z][A-Z0-9_]+)\b")

RUST_TOKENS = "modules/native/src/predict/tokens.rs"

tokens = load("modules/predict/tokens.py")
GROUPS = [
    value
    for value in vars(tokens).values()
    if isinstance(value, type) and issubclass(value, tokens.TokenBase) and value is not tokens.TokenBase
]
DEFINED = [token for group in GROUPS for token in group.get_tokens()]


# The mapping imports `bpy`, so it is read from the source.
def _renamed_tokens() -> dict[str, str]:
    tree = ast.parse((ROOT / "modules/predict/predictions_config_file.py").read_text(encoding="utf-8"))

    for statement in tree.body:
        if isinstance(statement, ast.Assign) and ast.unparse(statement.targets[0]) == "RENAMED_TOKENS":
            return ast.literal_eval(statement.value)

    raise AssertionError("`predictions_config_file.py` has no `RENAMED_TOKENS`")


RENAMED_TOKENS = _renamed_tokens()


def _literals(folder: str, pattern: str) -> set[str]:
    return {
        literal
        for path in (ROOT / folder).rglob(pattern)
        if path.name != "tokens.py" and "target" not in path.parts
        for literal in TOKEN_LITERAL.findall(path.read_text(encoding="utf-8"))
    }


def _attributes(folder: str) -> set[str]:
    return {
        f"{group}::{name}"
        for path in (ROOT / folder).rglob("*.py")
        if path.name != "tokens.py"
        for group, name in TOKEN_ATTRIBUTE.findall(path.read_text(encoding="utf-8"))
    }


def test_each_token_is_named_after_its_group_and_attribute() -> None:
    for group in GROUPS:
        for name, value in vars(group).items():
            if isinstance(value, str) and not name.startswith("_"):
                assert value == f"{group.__name__}::{name}"


def test_each_token_is_defined_once() -> None:
    assert len(DEFINED) == len(set(DEFINED))


def test_every_token_the_analysers_produce_is_defined() -> None:
    assert _literals("modules/native/src", "*.rs") <= set(DEFINED)
    assert _literals("modules", "*.py") - set(RENAMED_TOKENS) <= set(DEFINED)


def test_each_earlier_token_name_maps_to_a_defined_token() -> None:
    assert not set(RENAMED_TOKENS) & set(DEFINED)
    assert set(RENAMED_TOKENS.values()) <= set(DEFINED)


# The operator tables in `config` name tokens as `GROUP.NAME` to
# match them, so only `modules/predict` is searched for those.
def test_every_defined_token_is_produced() -> None:
    produced = _literals("modules/native/src", "*.rs") | _literals("modules", "*.py") | _attributes("modules/predict")

    assert set(DEFINED) <= produced


def test_each_rust_token_is_named_after_its_group_and_name() -> None:
    constants = re.findall(r'pub const (\w+): &str = "(\w+)::(\w+)";', (ROOT / RUST_TOKENS).read_text(encoding="utf-8"))

    assert constants
    for constant, group, name in constants:
        assert constant == f"{group}_{name}"
