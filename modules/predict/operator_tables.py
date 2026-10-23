# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import bpy

from typing import Any, TypedDict, cast

from ...common.host import Icon
from . import predictions_config_file


# A token, or a list or tuple of tokens that must all be present.
TokenMatch = str | list[str] | tuple[str, ...]

# Icons added in Blender 5.0, which the 4.5 stubs do not have. Below 5.0,
# version patches replace these icons or remove the entries that use them.
EDGE_BEVEL_ICON = cast(Icon, "EDGE_BEVEL")
EDGE_CREASE_ICON = cast(Icon, "EDGE_CREASE")
EDGE_SEAM_ICON = cast(Icon, "EDGE_SEAM")
EDGE_SHARP_ICON = cast(Icon, "EDGE_SHARP")
GEOMETRY_ATTRIBUTE_CONSTRAINT_ICON = cast(Icon, "CON_GEOMETRYATTRIBUTE")

VERSION_PARTS = 3
# Higher than any part of a real Blender version.
LATEST_PART = 999


class OperatorEntry(TypedDict):
    operator: str
    text: str
    icon: Icon
    score: int
    params: dict[str, Any]
    prediction_text: str
    match_tokens: list[TokenMatch]
    invoke: bool
    prediction_invoke: bool
    pie_menu_option: bool


# A version patch changes some fields of an entry.
class OperatorChanges(TypedDict, total=False):
    operator: str
    text: str
    icon: Icon
    score: int
    params: dict[str, Any]
    prediction_text: str
    match_tokens: list[TokenMatch]
    invoke: bool
    prediction_invoke: bool
    pie_menu_option: bool


# Each mode's operators, by operator set and then by variant. `None` is an operator removed by a patch or a custom file.
ModeOperators = dict[str, dict[str, OperatorEntry | None]]
OperatorTable = dict[str, ModeOperators]

# A patch changes an entry, adds one with a whole entry, or removes one with `None`.
ModePatch = dict[str, dict[str, OperatorChanges | OperatorEntry | None]]

# A major version on its own, such as `4`, or a version tuple, such as `(5, 1)`.
PatchVersion = int | tuple[int, ...]
Patches = dict[PatchVersion, dict[str, ModePatch]]


def make_operator_entry(
    operator_name: str,
    text: str,
    icon: Icon,
    score: int,
    params: dict[str, Any] | None = None,
    prediction_text: str | None = None,
    match_tokens: list[TokenMatch] | None = None,
    invoke: bool = False,
    prediction_invoke: bool = False,
    pie_menu_option: bool = True,
) -> OperatorEntry:
    return {
        "operator": operator_name,
        "text": text,
        "icon": icon,
        "score": score,
        "params": params if params is not None else {},
        "prediction_text": prediction_text if prediction_text is not None else text,
        "match_tokens": match_tokens if match_tokens is not None else [],
        "invoke": invoke,
        "prediction_invoke": prediction_invoke,
        "pie_menu_option": pie_menu_option,
    }


def build_operators(
    base_operators: OperatorTable,
    patches: Patches,
    preferences_name: str,
    config_version: int,
    base_version: tuple[int, ...],
) -> OperatorTable:
    running = tuple(bpy.app.version)

    below: list[tuple[int, ...]] = []
    above: list[tuple[int, ...]] = []
    for key in patches:
        version = key if isinstance(key, tuple) else (key,)
        if version < base_version and running[:len(version)] <= version:
            below.append(version)
        elif version > base_version and running[:len(version)] >= version:
            above.append(version)

    # The patches are applied from the base version outwards, so the patch nearest to the running version is applied
    # last. A patch for a shorter version such as `(4,)` covers every release in it, so it sorts as the latest of them.
    below.sort(key=lambda version: version + (LATEST_PART,) * (VERSION_PARTS - len(version)), reverse=True)
    above.sort()

    for version in below + above:
        key = version if version in patches else version[0]

        for mode, operator_sets in patches[key].items():
            for operator_set, operators in operator_sets.items():
                for operator_id, changes in operators.items():
                    if mode not in base_operators:
                        continue
                    if operator_set not in base_operators[mode]:
                        continue
                    if operator_id not in base_operators[mode][operator_set]:
                        # A patch for a later version can add an operator that is
                        # new in that version, so the patch holds the whole entry.
                        if version > base_version and changes is not None:
                            base_operators[mode][operator_set][operator_id] = cast(OperatorEntry, changes)
                        continue
                    entry = base_operators[mode][operator_set][operator_id]
                    if entry is None:
                        continue

                    if changes is not None:
                        entry.update(changes)
                    else:
                        base_operators[mode][operator_set][operator_id] = None

    preferences_filename = predictions_config_file.get_config_path(preferences_name)

    return predictions_config_file.load(
        base_operators, preferences_filename=preferences_filename, version=config_version,
    )
