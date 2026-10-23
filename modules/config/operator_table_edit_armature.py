# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from ..predict.tokens import SELECTION, HIERARCHY, BONES
from ..predict.operator_tables import ModePatch, PatchVersion, ModeOperators, make_operator_entry


EDIT_ARMATURE_OPERATORS: ModeOperators = {
    "SELECT_ALL": {
        "ALL": make_operator_entry(
            "armature.select_all", "All", "OUTLINER_OB_POINTCLOUD", 0,
            params={"action": "SELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "NONE": make_operator_entry(
            "armature.select_all", "None", "POINTCLOUD_DATA", 0,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "INVERT": make_operator_entry(
            "armature.select_all", "Invert", "POINTCLOUD_POINT", 0,
            params={"action": "INVERT"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "MIRROR": {
        "DEFAULT": make_operator_entry(
            "armature.select_mirror", "Select Mirror", "MOD_MIRROR", 150,
            params={}, prediction_text=None,
            match_tokens=[BONES.HAS_MIRROR],
        ),
    },
    "MORE": {
        "DEFAULT": make_operator_entry(
            "armature.select_more", "More", "ADD", 25,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "LESS": {
        "DEFAULT": make_operator_entry(
            "armature.select_less", "Less", "REMOVE", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "LINKED": {
        "DEFAULT": make_operator_entry(
            "armature.select_linked", "Select Linked", "LINKED", 100,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
        ),
    },
    "SIMILAR": {
        "CHILDREN": make_operator_entry(
            "armature.select_similar", "Children", "TRIA_DOWN_BAR", 100,
            params={"type": "CHILDREN"}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_CHILDREN],
        ),
        "IMMEDIATE_CHILDREN": make_operator_entry(
            "armature.select_similar", "Immediate Children", "TRIA_DOWN", 100,
            params={"type": "CHILDREN_IMMEDIATE"}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_CHILDREN],
        ),
        "SIBLINGS": make_operator_entry(
            "armature.select_similar", "Siblings", "ARROW_LEFTRIGHT", 100,
            params={"type": "SIBLINGS"}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_SIBLINGS],
        ),
        "LENGTH": make_operator_entry(
            "armature.select_similar", "Length", "DRIVER_DISTANCE", 100,
            params={"type": "LENGTH"}, prediction_text=None,
            match_tokens=[BONES.SELECTION_HAS_SHARED_LENGTHS],
        ),
        "DIRECTION": make_operator_entry(
            "armature.select_similar", "Direction (Y Axis)", "CURVE_PATH", 100,
            params={"type": "DIRECTION"}, prediction_text=None,
            match_tokens=[],
        ),
        "PREFIX": make_operator_entry(
            "armature.select_similar", "Prefix", "SORTALPHA", 100,
            params={"type": "PREFIX"}, prediction_text=None,
            match_tokens=[BONES.SELECTION_HAS_SHARED_PREFIXES],
        ),
        "SUFFIX": make_operator_entry(
            "armature.select_similar", "Suffix", "SORTALPHA", 100,
            params={"type": "SUFFIX"}, prediction_text=None,
            match_tokens=[BONES.SELECTION_HAS_SHARED_SUFFIXES],
        ),
        "BONE_COLLECTION": make_operator_entry(
            "armature.select_similar", "Bone Collection", "GROUP_BONE", 100,
            params={"type": "BONE_COLLECTION"}, prediction_text=None,
            match_tokens=[BONES.SELECTION_HAS_SHARED_BONE_COLLECTIONS],
        ),
        "COLOR": make_operator_entry(
            "armature.select_similar", "Color", "COLOR", 100,
            params={"type": "COLOR"}, prediction_text=None,
            match_tokens=[BONES.SELECTION_HAS_SHARED_COLORS],
        ),
        "SHAPE": make_operator_entry(
            "armature.select_similar", "Shape", "CON_SAMEVOL", 100,
            params={"type": "SHAPE"}, prediction_text=None,
            match_tokens=[BONES.SELECTION_HAS_SHARED_SHAPES],
        ),
    },
    "PATTERN": {
        "DEFAULT": make_operator_entry(
            "object.select_pattern", "Select Pattern...", "SORTALPHA", 100,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.NONE],
            invoke=True,
        ),
    },
    "HIERARCHY": {
        "PARENT": make_operator_entry(
            "armature.select_hierarchy", "Parent", "TRIA_UP", 100,
            params={"direction": "PARENT", "extend": False}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_PARENT],
        ),
        "CHILD": make_operator_entry(
            "armature.select_hierarchy", "Child", "TRIA_DOWN", 100,
            params={"direction": "CHILD", "extend": False}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_CHILDREN],
        ),
        "EXTEND_PARENT": make_operator_entry(
            "armature.select_hierarchy", "Extend Parent", "TRIA_UP", 100,
            params={"direction": "PARENT", "extend": True}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_PARENT],
        ),
        "EXTEND_CHILD": make_operator_entry(
            "armature.select_hierarchy", "Extend Child", "TRIA_DOWN", 100,
            params={"direction": "CHILD", "extend": True}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_CHILDREN],
        ),
    },
    "SP_SELECT_PARENT_CHILD": {
        "DEFAULT": make_operator_entry(
            "armature.select_pro_select_parent_child", "Parent/Child", "CON_CHILDOF", 200,
            params={}, prediction_text=None,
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

EDIT_ARMATURE_PATCHES: dict[PatchVersion, ModePatch] = {}
