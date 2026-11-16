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


from bpy.types import UILayout, AddonPreferences

from ... import HOST
from .. import native
from ...common import ui
from ..config import menu as menu_config
from ...common import predict_preferences
from ..config import modal as modal_config
from ..config import interface as interface_config
from ..config import predictions as prediction_config


PREDICTIONS_LABEL = "Predictions"
PREDICTIONS_ICON = "SHADERFX"

LIMITS_LABEL = "Heavy Scene Limits"
LIMITS_ICON = "MEMORY"

MENU_LABEL = "Menu"
MENU_ICON = "COLLAPSEMENU"

INTERFACE_LABEL = "Interface"
INTERFACE_ICON = "WINDOW"

INPUT_LABEL = "Input"
INPUT_ICON = "MOUSE_LMB_DRAG"

NATIVE_UNAVAILABLE = "predictions and the tools that need it are disabled"

PREDICTIONS = (
    predict_preferences.ENABLED, predict_preferences.AUTOMATIC_SKIPPING, predict_preferences.MAX_TIME,
    prediction_config.SKIPPED_NOTICE, prediction_config.EXPAND_WHEN_SKIPPED,
)


# The time limit only applies while automatic skipping is on, and the fixed limits only apply while it is off.
def draw_general(layout: UILayout, preferences: AddonPreferences) -> None:
    automatic = bool(getattr(preferences, predict_preferences.AUTOMATIC_SKIPPING.attribute))

    ui.draw_native_state(layout, HOST, native, NATIVE_UNAVAILABLE)
    ui.draw_settings(
        layout, preferences, PREDICTIONS_LABEL, PREDICTIONS_ICON, PREDICTIONS,
        () if automatic else (predict_preferences.MAX_TIME,),
    )
    ui.draw_settings(
        layout, preferences, LIMITS_LABEL, LIMITS_ICON, prediction_config.LIMITS,
        prediction_config.LIMITS if automatic else (),
    )
    ui.draw_settings(layout, preferences, MENU_LABEL, MENU_ICON, menu_config.SETTINGS)
    ui.draw_settings(layout, preferences, INTERFACE_LABEL, INTERFACE_ICON, interface_config.SETTINGS)
    ui.draw_settings(layout, preferences, INPUT_LABEL, INPUT_ICON, modal_config.SETTINGS)
