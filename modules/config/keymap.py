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


from typing import Any
from collections.abc import Callable, Iterator

from . import double_click
from . import pie_menu as pie_config
from ...common.keymaps import Key, Mode, Value, Binding


MODES = (
    Mode("Object Mode", "Object Mode", "OBJECT_DATAMODE"),
    Mode("Mesh", "Edit Mesh Mode", "EDITMODE_HLT"),
    Mode("Curve", "Edit Curve Mode", "CURVE_DATA"),
    Mode("Armature", "Edit Armature Mode", "ARMATURE_DATA"),
    Mode("Lattice", "Edit Lattice Mode", "LATTICE_DATA"),
    Mode("UV Editor", "Edit UV Mode", "UV"),
    Mode("Pose", "Pose Mode", "POSE_HLT"),
)

# Each keymap's double-click operator, and the preference that switches it on.
DOUBLE_CLICK_OPERATORS = (
    ("Object Mode", "object.select_pro_double_click", double_click.OBJECT.toggle.attribute),
    ("Mesh", "mesh.select_pro_double_click", double_click.EDIT_MESH.toggle.attribute),
    ("Curve", "curve.select_pro_double_click", double_click.EDIT_CURVE.toggle.attribute),
    ("Armature", "armature.select_pro_double_click", double_click.EDIT_ARMATURE.toggle.attribute),
    ("Lattice", "lattice.select_pro_double_click", double_click.EDIT_LATTICE.toggle.attribute),
    ("UV Editor", "uv.select_pro_double_click", double_click.EDIT_UV.toggle.attribute),
    ("Pose", "pose.select_pro_double_click", double_click.POSE.toggle.attribute),
)


# The preferences group registers after this one, so it is imported when a check first runs.
def _preference(name: str) -> Any:
    from ..preferences.preferences import select_pro_preferences

    return getattr(select_pro_preferences(), name)


def _uses_pie_menu(pie_menu: bool) -> Callable[[], bool]:
    return lambda: _preference(pie_config.ENABLED.attribute) == pie_menu


def _uses_double_click(enable_attribute: str, right_click: bool) -> Callable[[], bool]:
    right_click_attribute = double_click.RIGHT_CLICK_SELECT.attribute

    return lambda: bool(_preference(enable_attribute)) and _preference(right_click_attribute) == right_click


# Pressing A twice quickly sends a double click instead of a second press, so each menu is bound to both.
MENU_VALUES: tuple[tuple[Value, str], ...] = (("PRESS", ""), ("DOUBLE_CLICK", " (Double Tap)"))

# Both mouse buttons are bound, and the right-click select preference switches on the one that selects.
DOUBLE_CLICK_BUTTONS: tuple[tuple[Key, bool], ...] = (("LEFTMOUSE", False), ("RIGHTMOUSE", True))


def _menu_bindings() -> Iterator[Binding]:
    menu, pie = {"name": "SELECT_PRO_MT_predict"}, {"name": "SELECT_PRO_MT_pie", "pie": True}

    uses_menu, uses_pie = _uses_pie_menu(False), _uses_pie_menu(True)

    for mode in MODES:
        for value, suffix in MENU_VALUES:
            yield Binding(f"Menu{suffix}", "wm.select_pro_call_menu", mode.keymap, "A", value, {}, menu, uses_menu)
            yield Binding(f"Pie Menu{suffix}", "wm.select_pro_call_menu", mode.keymap, "A", value, {}, pie, uses_pie)


def _double_click_bindings() -> Iterator[Binding]:
    for keymap, idname, enable_attribute in DOUBLE_CLICK_OPERATORS:
        for button, right_click in DOUBLE_CLICK_BUTTONS:
            active = _uses_double_click(enable_attribute, right_click)

            for shift, suffix in ((False, ""), (True, " (Shift)")):
                label = f"Double-Click Operator{suffix}"
                yield Binding(label, idname, keymap, button, "DOUBLE_CLICK", {"shift": shift}, active=active)


BINDINGS = (*_menu_bindings(), *_double_click_bindings())
