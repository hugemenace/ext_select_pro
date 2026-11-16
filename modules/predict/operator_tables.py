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


import bpy

from typing import cast

from ...common.host import Icon
from . import predictions_config_file
from ...common.predict_tables import Patches, OperatorTable, apply_patches


EDGE_BEVEL_ICON = cast(Icon, "EDGE_BEVEL")
EDGE_CREASE_ICON = cast(Icon, "EDGE_CREASE")
EDGE_SEAM_ICON = cast(Icon, "EDGE_SEAM")
EDGE_SHARP_ICON = cast(Icon, "EDGE_SHARP")
GEOMETRY_ATTRIBUTE_CONSTRAINT_ICON = cast(Icon, "CON_GEOMETRYATTRIBUTE")


def build_operators(
    base_operators: OperatorTable,
    patches: Patches,
    preferences_name: str,
    config_version: int,
    base_version: tuple[int, ...],
) -> OperatorTable:
    apply_patches(base_operators, patches, base_version, tuple(bpy.app.version))

    return predictions_config_file.load(base_operators, preferences_name, config_version)
