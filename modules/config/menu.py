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


from ...common.preferences import Toggle


PINNED_ITEMS = Toggle(
    "enable_global_pinned_items", "Pinned Items",
    "List Select All, Select None and Invert at the top of the menu",
    True)

SMART_SELECT_TOGGLE = Toggle(
    "enable_smart_select_toggle", "Smart Select Toggle",
    "Replace the pinned Select All and Select None with one Smart Select Toggle",
    True)

COLLAPSE_SUBMENUS = Toggle(
    "collapse_mode_submenu", "Tools in Submenus",
    "List the mode's tools in submenus below the predictions, instead of in the menu itself",
    True)

GROUP_MENUS = Toggle(
    "enable_menu_prediction_grouping", "Menus After Tools",
    "List the predicted menus after the predicted tools, with a separator between them",
    True)

OPTIONS_MENU = Toggle(
    "show_options_menu", "Options Menu",
    "Show the Options menu at the bottom of the menu",
    True)

SAVED_SELECTIONS = Toggle(
    "enable_saved_selections", "Saved Selections",
    "Show the Manage Selections menu, for saving and recalling selections",
    True)

SETTINGS = (PINNED_ITEMS, SMART_SELECT_TOGGLE, COLLAPSE_SUBMENUS, GROUP_MENUS, OPTIONS_MENU, SAVED_SELECTIONS)
