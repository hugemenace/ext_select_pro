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


POSE_OPERATORS: ModeOperators = {
    "SELECT_ALL": {
        "ALL": make_operator_entry(
            "pose.select_all", "All", "OUTLINER_OB_POINTCLOUD", 0,
            params={"action": "SELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "NONE": make_operator_entry(
            "pose.select_all", "None", "POINTCLOUD_DATA", 0,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "INVERT": make_operator_entry(
            "pose.select_all", "Invert", "POINTCLOUD_POINT", 0,
            params={"action": "INVERT"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "MIRROR": {
        "DEFAULT": make_operator_entry(
            "pose.select_mirror", "Select Mirror", "MOD_MIRROR", 150,
            params={}, prediction_text=None,
            match_tokens=[BONES.HAS_MIRROR],
        ),
    },
    "MORE_LESS": {
        "PARENT": make_operator_entry(
            "pose.select_hierarchy", "Parent", "TRIA_UP", 100,
            params={"direction": "PARENT", "extend": False}, prediction_text=None,
            match_tokens=[],
        ),
        "CHILD": make_operator_entry(
            "pose.select_hierarchy", "Child", "TRIA_DOWN", 100,
            params={"direction": "CHILD", "extend": False}, prediction_text=None,
            match_tokens=[],
        ),
        "EXTEND_PARENT": make_operator_entry(
            "pose.select_hierarchy", "Extend Parent", "TRIA_UP", 100,
            params={"direction": "PARENT", "extend": True}, prediction_text=None,
            match_tokens=[],
        ),
        "EXTEND_CHILD": make_operator_entry(
            "pose.select_hierarchy", "Extend Child", "TRIA_DOWN", 100,
            params={"direction": "CHILD", "extend": True}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "GROUPED": {
        "COLLECTION": make_operator_entry(
            "pose.select_grouped", "Collection", "OUTLINER_COLLECTION", 100,
            params={"type": "COLLECTION"}, prediction_text=None,
            match_tokens=[BONES.SELECTION_HAS_SHARED_BONE_COLLECTIONS],
        ),
        "COLOR": make_operator_entry(
            "pose.select_grouped", "Color", "COLOR", 75,
            params={"type": "COLOR"}, prediction_text=None,
            match_tokens=[BONES.SELECTION_HAS_SHARED_COLORS],
        ),
        "KEYINGSET": make_operator_entry(
            "pose.select_grouped", "Keying Set", "KEYINGSET", 100,
            params={"type": "KEYINGSET"}, prediction_text=None,
            match_tokens=[],
        ),
        "CHILDREN": make_operator_entry(
            "pose.select_grouped", "Children", "TRIA_DOWN", 100,
            params={"type": "CHILDREN"}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_CHILDREN],
        ),
        "CHILDREN_IMMEDIATE": make_operator_entry(
            "pose.select_grouped", "Immediate Children", "TRIA_DOWN_BAR", 100,
            params={"type": "CHILDREN_IMMEDIATE"}, prediction_text=None,
            match_tokens=[],
        ),
        "PARENTS": make_operator_entry(
            "pose.select_grouped", "Parents", "TRIA_UP", 100,
            params={"type": "PARENT"}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_PARENT],
        ),
        "SIBLINGS": make_operator_entry(
            "pose.select_grouped", "Siblings", "ARROW_LEFTRIGHT", 100,
            params={"type": "SIBLINGS"}, prediction_text=None,
            match_tokens=[HIERARCHY.SELECTION_HAS_SIBLINGS],
        ),
    },
    "LINKED": {
        "DEFAULT": make_operator_entry(
            "pose.select_linked", "Select Linked", "LINKED", 100,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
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
    "CONSTRAINT_TARGET": {
        "DEFAULT": make_operator_entry(
            "pose.select_constraint_target", "Constraint Target", "CONSTRAINT_BONE", 75,
            params={}, prediction_text=None,
            match_tokens=[SELECTION.SUBSET],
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

POSE_PATCHES: dict[PatchVersion, ModePatch] = {}
