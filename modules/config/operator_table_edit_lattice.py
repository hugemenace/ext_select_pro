# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from ..predict.tokens import SELECTION, LATTICE
from ..predict.operator_tables import ModePatch, PatchVersion, ModeOperators, make_operator_entry


EDIT_LATTICE_OPERATORS: ModeOperators = {
    "SELECT_ALL": {
        "ALL": make_operator_entry(
            "lattice.select_all", "All", "OUTLINER_OB_POINTCLOUD", 0,
            params={"action": "SELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "NONE": make_operator_entry(
            "lattice.select_all", "None", "POINTCLOUD_DATA", 0,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "INVERT": make_operator_entry(
            "lattice.select_all", "Invert", "POINTCLOUD_POINT", 0,
            params={"action": "INVERT"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "MIRROR": {
        "DEFAULT": make_operator_entry(
            "lattice.select_mirror", "Select Mirror", "MOD_MIRROR", 100,
            params={}, prediction_text="Mirror",
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "RANDOM": {
        "DEFAULT": make_operator_entry(
            "lattice.select_random", "Select Random", "OPTIONS", 100,
            params={"action": "SELECT"}, prediction_text="Random",
            match_tokens=[(LATTICE.HAS_MULTIPLE_POINTS, SELECTION.NONE)],
        ),
        "DESELECT": make_operator_entry(
            "lattice.select_random", "Random Deselect", "OPTIONS", 75,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[(LATTICE.HAS_MULTIPLE_POINTS, SELECTION.ALL)],
        ),
    },
    "MORE": {
        "DEFAULT": make_operator_entry(
            "lattice.select_more", "More", "ADD", 50,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "LESS": {
        "DEFAULT": make_operator_entry(
            "lattice.select_less", "Less", "REMOVE", 25,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "UNGROUPED": {
        "DEFAULT": make_operator_entry(
            "lattice.select_ungrouped", "Ungrouped Vertices", "STICKY_UVS_DISABLE", 75,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "SP_SMART_SELECT_TOGGLE": {
        "DEFAULT": make_operator_entry(
            "view3d.select_pro_toggle_selection", "All/None", "RESTRICT_SELECT_OFF", 0,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "SP_SELECT_ALONG_AXIS": {
        "DEFAULT": make_operator_entry(
            "lattice.select_pro_select_along_axis", "Select Along Axis", "ORIENTATION_LOCAL", 150,
            params={}, prediction_text="Along Axis",
            match_tokens=[],
            invoke=True, prediction_invoke=True,
        ),
        "X_AXIS": make_operator_entry(
            "lattice.select_pro_select_along_axis", "Select Along Axis", "ORIENTATION_LOCAL", 150,
            params={"axis_x": True, "axis_y": False, "axis_z": False, "direction": "BOTH"},
            prediction_text="Along X Axis",
            match_tokens=[[SELECTION.SINGLE, LATTICE.HAS_DEPTH_U]],
            invoke=True, prediction_invoke=True,
        ),
        "Y_AXIS": make_operator_entry(
            "lattice.select_pro_select_along_axis", "Select Along Axis", "ORIENTATION_LOCAL", 150,
            params={"axis_x": False, "axis_y": True, "axis_z": False, "direction": "BOTH"},
            prediction_text="Along Y Axis",
            match_tokens=[[SELECTION.SINGLE, LATTICE.HAS_DEPTH_V]],
            invoke=True, prediction_invoke=True,
        ),
        "Z_AXIS": make_operator_entry(
            "lattice.select_pro_select_along_axis", "Select Along Axis", "ORIENTATION_LOCAL", 150,
            params={"axis_x": False, "axis_y": False, "axis_z": True, "direction": "BOTH"},
            prediction_text="Along Z Axis",
            match_tokens=[[SELECTION.SINGLE, LATTICE.HAS_DEPTH_W]],
            invoke=True, prediction_invoke=True,
        ),
    },
}

EDIT_LATTICE_PATCHES: dict[PatchVersion, ModePatch] = {}
