# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from ..predict.tokens import SELECTION, UV
from ..predict.operator_tables import ModePatch, PatchVersion, ModeOperators, make_operator_entry


EDIT_UV_OPERATORS: ModeOperators = {
    "SELECT_ALL": {
        "ALL": make_operator_entry(
            "uv.select_all", "All", "OUTLINER_OB_POINTCLOUD", 0,
            params={"action": "SELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "NONE": make_operator_entry(
            "uv.select_all", "None", "POINTCLOUD_DATA", 0,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "INVERT": make_operator_entry(
            "uv.select_all", "Invert", "POINTCLOUD_POINT", 0,
            params={"action": "INVERT"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "MORE": {
        "DEFAULT": make_operator_entry(
            "uv.select_more", "More", "ADD", 100,
            params={}, prediction_text=None,
            match_tokens=[UV.SELECTION_HAS_PARTIAL_ISLANDS],
        ),
    },
    "LESS": {
        "DEFAULT": make_operator_entry(
            "uv.select_less", "Less", "REMOVE", 75,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "SIMILAR": {
        "PIN": make_operator_entry(
            "uv.select_similar", "Pinned", "PINNED", 50,
            params={"type": "PIN"}, prediction_text="Similar Pinned",
            match_tokens=[(UV.SELECTION_HAS_PINNED, UV.HAS_UNSELECTED_PINS)],
        ),
        "LENGTH": make_operator_entry(
            "uv.select_similar", "Length", "DRIVER_DISTANCE", 50,
            params={"type": "LENGTH"}, prediction_text="Similar Length",
            match_tokens=[UV.SELECTION_HAS_SIMILAR_LENGTH],
        ),
        "LENGTH_3D": make_operator_entry(
            "uv.select_similar", "Length 3D", "CON_DISTLIMIT", 40,
            params={"type": "LENGTH_3D"}, prediction_text="Similar Length 3D",
            match_tokens=[UV.SELECTION_HAS_SIMILAR_LENGTH_3D],
        ),
        "AREA": make_operator_entry(
            "uv.select_similar", "Area", "FULLSCREEN_ENTER", 50,
            params={"type": "AREA"}, prediction_text="Similar Area",
            match_tokens=[UV.SELECTION_HAS_SIMILAR_AREA],
        ),
        "AREA_3D": make_operator_entry(
            "uv.select_similar", "Area 3D", "SNAP_FACE", 40,
            params={"type": "AREA_3D"}, prediction_text="Similar Area 3D",
            match_tokens=[UV.SELECTION_HAS_SIMILAR_AREA_3D],
        ),
        "ISLAND_FACES": make_operator_entry(
            "uv.select_similar", "Amount of Faces in Island", "MOD_EXPLODE", 50,
            params={"type": "FACE"}, prediction_text="Similar Face Count",
            match_tokens=[UV.SELECTION_HAS_SIMILAR_ISLAND_FACE_COUNT],
        ),
        "MATERIAL": make_operator_entry(
            "uv.select_similar", "Material", "MATERIAL", 50,
            params={"type": "MATERIAL"}, prediction_text=None,
            match_tokens=[],
        ),
        "OBJECT": make_operator_entry(
            "uv.select_similar", "Object", "OBJECT_DATA", 50,
            params={"type": "OBJECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "SIDES": make_operator_entry(
            "uv.select_similar", "Polygon Sides", "AREA_SWAP", 50,
            params={"type": "SIDES"}, prediction_text=None,
            match_tokens=[],
        ),
        "WINDING": make_operator_entry(
            "uv.select_similar", "Winding", "FILE_REFRESH", 50,
            params={"type": "WINDING"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "LINKED": {
        "DEFAULT": make_operator_entry(
            "uv.select_linked", "Linked", "LINKED", 100,
            params={}, prediction_text=None,
            match_tokens=[UV.SELECTION_HAS_PARTIAL_ISLANDS],
        ),
        "SHORTEST_PATH": make_operator_entry(
            "uv.shortest_path_select", "Shortest Path", "TRACKING_FORWARDS_SINGLE", 100,
            params={}, prediction_text=None,
            match_tokens=[UV.SELECTION_IS_ISOLATED_PAIR],
        ),
    },
    "SPLIT": {
        "DEFAULT": make_operator_entry(
            "uv.select_split", "Select Split", "MOD_EDGESPLIT", 100,
            params={}, prediction_text="Split",
            match_tokens=[UV.SELECTION_IS_SPLITTABLE],
        ),
    },
    "TRAIT": {
        "PINNED": make_operator_entry(
            "uv.select_pinned", "Pinned", "PINNED", 100,
            params={}, prediction_text="All Pinned",
            match_tokens=[UV.HAS_UNSELECTED_PINS],
        ),
        "OVERLAP": make_operator_entry(
            "uv.select_overlap", "Overlap", "MOD_BOOLEAN", 100,
            params={}, prediction_text="All Overlapping",
            match_tokens=[UV.HAS_OVERLAPPING_FACES],
        ),
    },
    "SP_SIMILAR_ISLAND_SHAPE": {
        "DEFAULT": make_operator_entry(
            "uv.select_pro_select_similar_island_shape", "Island Shape", "UV_ISLANDSEL", 150,
            params={"tolerance": 0.001}, prediction_text="Similar Island Shape",
            match_tokens=[SELECTION.SUBSET],
            invoke=True, prediction_invoke=True,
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

EDIT_UV_PATCHES: dict[PatchVersion, ModePatch] = {
    4: {
        "SIMILAR": {
            "SIDES": {"icon": "MOD_ARRAY"},
        },
    },
    (5, 1): {
        "TRAIT": {
            "TILE": make_operator_entry(
                "uv.select_tile", "Tile", "IMAGE_DATA", 100,
                params={}, prediction_text=None,
                match_tokens=[UV.HAS_MULTIPLE_TILES],
                invoke=True, prediction_invoke=True,
            ),
        },
    },
    (5, 2): {
        "TRAIT": {
            "WINDING": make_operator_entry(
                "uv.select_by_winding", "Winding", "FILE_REFRESH", 100,
                params={}, prediction_text=None,
                match_tokens=[],
                invoke=True,
            ),
            "FLIPPED": make_operator_entry(
                "uv.select_by_winding", "Flipped Faces", "ARROW_LEFTRIGHT", 100,
                params={"winding": "NEGATIVE"}, prediction_text="All Flipped",
                match_tokens=[UV.HAS_FLIPPED_FACES],
            ),
        },
    },
}
