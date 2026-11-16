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


from ...common.preferences import Limit, Toggle


SKIPPED_NOTICE = Toggle(
    "show_predictions_skipped_notice", "Skipped Notice",
    "Show a notice at the top of the menu when the predictions are skipped",
    True)

EXPAND_WHEN_SKIPPED = Toggle(
    "force_mode_submenu_expansion_on_predictions_skip", "List Tools When Skipped",
    "List the mode's tools in the menu, instead of in submenus, when the predictions are skipped",
    True)

OBJECTS_LIMIT = Limit(
    "predict_max_objects", "Objects",
    "Skip the predictions in object mode if the view layer has more objects than this",
    10000, 1, 1000000)

MESH_LIMIT = Limit(
    "predict_max_polygons", "Mesh Elements",
    "Skip the predictions in edit mesh mode and the UV Editor if the mesh has more vertices, edges or faces than this",
    10000, 1, 1000000)

CURVE_LIMIT = Limit(
    "predict_max_curve_points", "Curve Points",
    "Skip the predictions in edit curve mode if the curve has more control points than this",
    10000, 1, 1000000)

BONES_LIMIT = Limit(
    "predict_max_bones", "Bones and Lattice Points",
    "Skip the predictions in edit armature and pose mode if the armature has more bones than this, and in edit lattice "
    "mode if the lattice has more points than this",
    1000, 1, 1000000)

LIMITS = (OBJECTS_LIMIT, MESH_LIMIT, CURVE_LIMIT, BONES_LIMIT)
