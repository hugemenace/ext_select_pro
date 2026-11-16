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


from ..config import menu as menu_config
from ...common import predict_preferences
from .preferences import select_pro_preferences
from ..config import predictions as prediction_config
from ...common.predict_engine import PredictionSettings


# Lattices have no limit of their own, so they use the limit on bones.
def prediction_settings() -> PredictionSettings:
    preferences = select_pro_preferences()
    bones = int(getattr(preferences, prediction_config.BONES_LIMIT.attribute))
    mesh = int(getattr(preferences, prediction_config.MESH_LIMIT.attribute))

    return PredictionSettings(
        enabled=bool(getattr(preferences, predict_preferences.ENABLED.attribute)),
        show_pinned_items=bool(getattr(preferences, menu_config.PINNED_ITEMS.attribute)),
        group_menus=bool(getattr(preferences, menu_config.GROUP_MENUS.attribute)),
        collapse_submenus=bool(getattr(preferences, menu_config.COLLAPSE_SUBMENUS.attribute)),
        show_skipped_notice=bool(getattr(preferences, prediction_config.SKIPPED_NOTICE.attribute)),
        expand_submenus_when_skipped=bool(getattr(preferences, prediction_config.EXPAND_WHEN_SKIPPED.attribute)),
        automatic_limits=bool(getattr(preferences, predict_preferences.AUTOMATIC_SKIPPING.attribute)),
        max_time=int(getattr(preferences, predict_preferences.MAX_TIME.attribute)),
        limits={
            "OBJECT": int(getattr(preferences, prediction_config.OBJECTS_LIMIT.attribute)),
            "EDIT_MESH": mesh,
            "EDIT_UV": mesh,
            "EDIT_CURVE": int(getattr(preferences, prediction_config.CURVE_LIMIT.attribute)),
            "EDIT_ARMATURE": bones,
            "POSE": bones,
            "EDIT_LATTICE": bones,
        },
    )
