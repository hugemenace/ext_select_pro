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


import re
import ast

from tests.module_files import ROOT, load


TOKEN_LITERAL = re.compile(r'"([A-Z_]+::[A-Z0-9_]+)"')

tokens = load("common/predict_tokens.py")
GROUPS = [
    value
    for value in vars(tokens).values()
    if isinstance(value, type) and issubclass(value, tokens.TokenBase) and value is not tokens.TokenBase
]
DEFINED = [token for group in GROUPS for token in group.get_tokens()]


def _renamed_tokens() -> dict[str, str]:
    tree = ast.parse((ROOT / "modules/predict/predictions_config_file.py").read_text(encoding="utf-8"))

    for statement in tree.body:
        if isinstance(statement, ast.Assign) and ast.unparse(statement.targets[0]) == "RENAMED_TOKENS":
            return ast.literal_eval(statement.value)

    raise AssertionError("`predictions_config_file.py` has no `RENAMED_TOKENS`")


RENAMED_TOKENS = _renamed_tokens()


def _literals(folder: str) -> set[str]:
    return {
        literal
        for path in (ROOT / folder).rglob("*.py")
        for literal in TOKEN_LITERAL.findall(path.read_text(encoding="utf-8"))
    }


# The tokens themselves, and the analysers that produce them, are in `common`, which checks that the two agree.
def test_every_token_the_modules_name_is_defined() -> None:
    assert _literals("modules") - set(RENAMED_TOKENS) <= set(DEFINED)


def test_each_earlier_token_name_maps_to_a_defined_token() -> None:
    assert not set(RENAMED_TOKENS) & set(DEFINED)
    assert set(RENAMED_TOKENS.values()) <= set(DEFINED)
