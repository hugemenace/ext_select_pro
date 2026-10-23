# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from ..predict.tokens import SELECTION, CURVES
from ..predict.operator_tables import ModePatch, PatchVersion, ModeOperators, make_operator_entry


EDIT_CURVE_OPERATORS: ModeOperators = {
    "SELECT_ALL": {
        "ALL": make_operator_entry(
            "curve.select_all", "All", "OUTLINER_OB_POINTCLOUD", 0,
            params={"action": "SELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "NONE": make_operator_entry(
            "curve.select_all", "None", "POINTCLOUD_DATA", 0,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "INVERT": make_operator_entry(
            "curve.select_all", "Invert", "POINTCLOUD_POINT", 0,
            params={"action": "INVERT"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "RANDOM": {
        "DEFAULT": make_operator_entry(
            "curve.select_random", "Select Random", "OPTIONS", 100,
            params={"action": "SELECT"}, prediction_text="Random",
            match_tokens=[(CURVES.HAS_MULTIPLE_POINTS, SELECTION.NONE)],
        ),
        "DESELECT": make_operator_entry(
            "curve.select_random", "Random Deselect", "OPTIONS", 75,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[(CURVES.HAS_MULTIPLE_POINTS, SELECTION.ALL)],
        ),
    },
    "CHECKER": {
        "DEFAULT": make_operator_entry(
            "curve.select_nth", "Checker Deselect", "TEXTURE", 75,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.MULTIPLE],
        ),
    },
    "MORE": {
        "DEFAULT": make_operator_entry(
            "curve.select_more", "More", "ADD", 25,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "LESS": {
        "DEFAULT": make_operator_entry(
            "curve.select_less", "Less", "REMOVE", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "LINKED": {
        "DEFAULT": make_operator_entry(
            "curve.select_linked", "Select Linked", "LINKED", 100,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "SIMILAR": {
        "TYPE": make_operator_entry(
            "curve.select_similar", "Type", "EYEDROPPER", 100,
            params={"type": "TYPE"}, prediction_text=None,
            match_tokens=[
                (SELECTION.SUBSET, CURVES.HAS_VARIED_SPLINE_TYPES), (SELECTION.SUBSET, CURVES.HAS_VARIED_HANDLE_TYPES),
            ],
        ),
        "RADIUS": make_operator_entry(
            "curve.select_similar", "Radius", "MESH_CIRCLE", 100,
            params={"type": "RADIUS"}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, CURVES.HAS_VARIED_RADII)],
        ),
        "WEIGHT": make_operator_entry(
            "curve.select_similar", "Weight", "MOD_VERTEX_WEIGHT", 100,
            params={"type": "WEIGHT"}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, CURVES.HAS_VARIED_WEIGHTS)],
        ),
        "DIRECTION": make_operator_entry(
            "curve.select_similar", "Direction", "CURVE_PATH", 100,
            params={"type": "DIRECTION"}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, CURVES.HAS_VARIED_DIRECTIONS)],
        ),
    },
    "DE_SELECT": {
        "FIRST": make_operator_entry(
            "curve.de_select_first", "(De)select First", "FRAME_PREV", 100,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.NONE, SELECTION.ANY],
        ),
        "LAST": make_operator_entry(
            "curve.de_select_last", "(De)select Last", "FRAME_NEXT", 100,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.NONE, SELECTION.ANY],
        ),
    },
    "NEXT": {
        "DEFAULT": make_operator_entry(
            "curve.select_next", "Select Next", "PLAY", 100,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "PREVIOUS": {
        "DEFAULT": make_operator_entry(
            "curve.select_previous", "Select Previous", "PLAY_REVERSE", 100,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "SP_SMART_SELECT_TOGGLE": {
        "DEFAULT": make_operator_entry(
            "view3d.select_pro_toggle_selection", "All/None", "RESTRICT_SELECT_OFF", 0,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
}

EDIT_CURVE_PATCHES: dict[PatchVersion, ModePatch] = {}
