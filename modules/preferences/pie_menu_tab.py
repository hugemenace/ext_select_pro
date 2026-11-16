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

from ...common import ui
from ..config import pie_menu as pie_config


PIE_MENU_LABEL = "Pie Menu"
PIE_MENU_ICON = "MESH_CIRCLE"

# Each column lists its directions in the order they go round the pie, clockwise from the top.
COLUMNS = (
    (pie_config.NORTH, pie_config.EAST, pie_config.SOUTH, pie_config.WEST),
    (pie_config.NORTHEAST, pie_config.SOUTHEAST, pie_config.SOUTHWEST, pie_config.NORTHWEST),
)


def draw_mode(layout: UILayout, preferences: AddonPreferences, mode: pie_config.PieMode) -> None:
    show_property = f"pie_show_{mode.prefix}"
    shown = bool(getattr(preferences, show_property))
    box = layout.box()
    header = box.row()
    header.prop(preferences, show_property, icon="TRIA_DOWN" if shown else "TRIA_RIGHT", emboss=False, text="")
    header.label(text=mode.heading, icon=mode.icon)

    if not shown:
        return

    split = box.split(factor=0.5)

    for directions in COLUMNS:
        column = split.column(align=True)
        column.use_property_split = True
        column.use_property_decorate = False

        for direction in directions:
            slot = f"pie_{mode.prefix}_slot_{direction.slot}"
            column.prop(preferences, slot, text=f"{direction.name} {direction.arrow}")


# The slots have no effect while the pie menu is off, so they are greyed out.
def draw_pie_menu(layout: UILayout, preferences: AddonPreferences) -> None:
    ui.draw_settings(layout, preferences, PIE_MENU_LABEL, PIE_MENU_ICON, pie_config.SETTINGS)

    modes = layout.column()
    modes.enabled = bool(getattr(preferences, pie_config.ENABLED.attribute))

    for mode in pie_config.MODES:
        draw_mode(modes, preferences, mode)
