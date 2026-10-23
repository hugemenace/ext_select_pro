# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from ..predict.tokens import SELECTION, SCENE, OBJECTS, HIERARCHY
from ..predict.operator_tables import ModePatch, PatchVersion, ModeOperators, make_operator_entry


OBJECT_OPERATORS: ModeOperators = {
    "SELECT_ALL": {
        "ALL": make_operator_entry(
            "object.select_all", "All", "OUTLINER_OB_POINTCLOUD", 0,
            params={"action": "SELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "NONE": make_operator_entry(
            "object.select_all", "None", "POINTCLOUD_DATA", 0,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "INVERT": make_operator_entry(
            "object.select_all", "Invert", "POINTCLOUD_POINT", 0,
            params={"action": "INVERT"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "CAMERA": {
        "DEFAULT": make_operator_entry(
            "object.select_camera", "Select Active Camera", "OUTLINER_OB_CAMERA", 75,
            params={}, prediction_text="Active Camera",
            match_tokens=[SCENE.HAS_ACTIVE_CAMERA],
        ),
    },
    "MIRROR": {
        "DEFAULT": make_operator_entry(
            "object.select_mirror", "Select Mirror", "MOD_MIRROR", 100,
            params={}, prediction_text="L/R Mirror",
            match_tokens=[OBJECTS.TARGET_HAS_MIRROR_AFFIX],
        ),
    },
    "RANDOM": {
        "DEFAULT": make_operator_entry(
            "object.select_random", "Select Random", "OPTIONS", 100,
            params={"action": "SELECT"}, prediction_text="Random",
            match_tokens=[(OBJECTS.HAS_MULTIPLE_OBJECTS, SELECTION.NONE)],
        ),
        "DESELECT": make_operator_entry(
            "object.select_random", "Random Deselect", "OPTIONS", 75,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[(OBJECTS.HAS_MULTIPLE_OBJECTS, SELECTION.ALL)],
        ),
    },
    "PATTERN": {
        "DEFAULT": make_operator_entry(
            "object.select_pattern", "Select Pattern...", "FILTER", 100,
            params={}, prediction_text=None,
            match_tokens=[],
            invoke=True,
        ),
        "HIGH": make_operator_entry(
            "object.select_pattern", "All High LODs", "ANTIALIASED", 100,
            params={"pattern": "*_high*", "extend": False}, prediction_text=None,
            match_tokens=[SCENE.HAS_HIGH_LOW_LODS, OBJECTS.TARGET_HAS_HIGH_LOD_AFFIX],
        ),
        "LOW": make_operator_entry(
            "object.select_pattern", "All Low LODs", "ALIASED", 100,
            params={"pattern": "*_low*", "extend": False}, prediction_text=None,
            match_tokens=[SCENE.HAS_HIGH_LOW_LODS, OBJECTS.TARGET_HAS_LOW_LOD_AFFIX],
        ),
    },
    "BY_TYPE": {
        "ARMATURE": make_operator_entry(
            "object.select_by_type", "Armature", "OUTLINER_OB_ARMATURE", 50,
            params={"type": "ARMATURE"}, prediction_text="All Armatures",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_ARMATURE)],
        ),
        "CAMERA": make_operator_entry(
            "object.select_by_type", "Camera", "OUTLINER_OB_CAMERA", 40,
            params={"type": "CAMERA"}, prediction_text="All Cameras",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_CAMERA), SCENE.HAS_CAMERAS],
        ),
        "CURVE": make_operator_entry(
            "object.select_by_type", "Curve", "OUTLINER_OB_CURVE", 50,
            params={"type": "CURVE"}, prediction_text="All Curves",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_CURVE)],
        ),
        "CURVES": make_operator_entry(
            "object.select_by_type", "Hair Curves", "OUTLINER_OB_CURVES", 50,
            params={"type": "CURVES"}, prediction_text="All Hair Curves",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_CURVES)],
        ),
        "EMPTY": make_operator_entry(
            "object.select_by_type", "Empty", "OUTLINER_OB_EMPTY", 50,
            params={"type": "EMPTY"}, prediction_text="All Empties",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_EMPTY)],
        ),
        "FONT": make_operator_entry(
            "object.select_by_type", "Text", "OUTLINER_OB_FONT", 50,
            params={"type": "FONT"}, prediction_text="All Text Objects",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_FONT)],
        ),
        "GREASEPENCIL": make_operator_entry(
            "object.select_by_type", "Grease Pencil", "OUTLINER_OB_GREASEPENCIL", 50,
            params={"type": "GREASEPENCIL"}, prediction_text="All Grease Pencil Objects",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_GREASEPENCIL)],
        ),
        "LATTICE": make_operator_entry(
            "object.select_by_type", "Lattice", "OUTLINER_OB_LATTICE", 50,
            params={"type": "LATTICE"}, prediction_text="All Lattices",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_LATTICE)],
        ),
        "LIGHT_PROBE": make_operator_entry(
            "object.select_by_type", "Light Probe", "OUTLINER_OB_LIGHTPROBE", 40,
            params={"type": "LIGHT_PROBE"}, prediction_text="All Light Probes",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_LIGHT_PROBE)],
        ),
        "LIGHT": make_operator_entry(
            "object.select_by_type", "Light", "OUTLINER_OB_LIGHT", 40,
            params={"type": "LIGHT"}, prediction_text="All Lights",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_LIGHT), SCENE.HAS_LIGHTS],
        ),
        "MESH": make_operator_entry(
            "object.select_by_type", "Mesh", "OUTLINER_OB_MESH", 50,
            params={"type": "MESH"}, prediction_text="All Meshes",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_MESH)],
        ),
        "META": make_operator_entry(
            "object.select_by_type", "Metaball", "OUTLINER_OB_META", 50,
            params={"type": "META"}, prediction_text="All Metaballs",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_META)],
        ),
        "POINTCLOUD": make_operator_entry(
            "object.select_by_type", "Point Cloud", "OUTLINER_OB_POINTCLOUD", 50,
            params={"type": "POINTCLOUD"}, prediction_text="All Point Clouds",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_POINTCLOUD)],
        ),
        "SPEAKER": make_operator_entry(
            "object.select_by_type", "Speaker", "OUTLINER_OB_SPEAKER", 40,
            params={"type": "SPEAKER"}, prediction_text="All Speakers",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_SPEAKER)],
        ),
        "SURFACE": make_operator_entry(
            "object.select_by_type", "Surface", "OUTLINER_OB_SURFACE", 50,
            params={"type": "SURFACE"}, prediction_text="All Surfaces",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_SURFACE)],
        ),
        "VOLUME": make_operator_entry(
            "object.select_by_type", "Volume", "OUTLINER_OB_VOLUME", 50,
            params={"type": "VOLUME"}, prediction_text="All Volumes",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_IS_TYPE_VOLUME)],
        ),
    },
    "GROUPED": {
        "CHILDREN_RECURSIVE": make_operator_entry(
            "object.select_grouped", "Children", "TRIA_DOWN_BAR", 100,
            params={"type": "CHILDREN_RECURSIVE"}, prediction_text=None,
            match_tokens=[],
            pie_menu_option=False,
        ),
        "CHILDREN": make_operator_entry(
            "object.select_grouped", "Immediate Children", "TRIA_DOWN", 100,
            params={"type": "CHILDREN"}, prediction_text=None,
            match_tokens=[],
            pie_menu_option=False,
        ),
        "COLLECTION": make_operator_entry(
            "object.select_grouped", "Collection", "OUTLINER_COLLECTION", 100,
            params={"type": "COLLECTION"}, prediction_text=None,
            match_tokens=[],
            pie_menu_option=False,
        ),
        "COLOR": make_operator_entry(
            "object.select_grouped", "Color", "COLOR", 100,
            params={"type": "COLOR"}, prediction_text=None,
            match_tokens=[],
        ),
        "HOOK": make_operator_entry(
            "object.select_grouped", "Hook", "HOOK", 100,
            params={"type": "HOOK"}, prediction_text=None,
            match_tokens=[],
        ),
        "KEYINGSET": make_operator_entry(
            "object.select_grouped", "Keying Set", "KEYINGSET", 100,
            params={"type": "KEYINGSET"}, prediction_text=None,
            match_tokens=[],
        ),
        "LIGHT_TYPE_AREA": make_operator_entry(
            "object.select_grouped", "All Area Lights", "LIGHT_AREA", 100,
            params={"type": "LIGHT_TYPE"}, prediction_text=None,
            match_tokens=[OBJECTS.TARGET_IS_TYPE_LIGHT_AREA],
        ),
        "LIGHT_TYPE_POINT": make_operator_entry(
            "object.select_grouped", "All Point Lights", "LIGHT_POINT", 100,
            params={"type": "LIGHT_TYPE"}, prediction_text=None,
            match_tokens=[OBJECTS.TARGET_IS_TYPE_LIGHT_POINT],
        ),
        "LIGHT_TYPE_SPOT": make_operator_entry(
            "object.select_grouped", "All Spot Lights", "LIGHT_SPOT", 100,
            params={"type": "LIGHT_TYPE"}, prediction_text=None,
            match_tokens=[OBJECTS.TARGET_IS_TYPE_LIGHT_SPOT],
        ),
        "LIGHT_TYPE_SUN": make_operator_entry(
            "object.select_grouped", "All Sun Lights", "LIGHT_SUN", 100,
            params={"type": "LIGHT_TYPE"}, prediction_text=None,
            match_tokens=[OBJECTS.TARGET_IS_TYPE_LIGHT_SUN],
        ),
        "LIGHT_TYPE": make_operator_entry(
            "object.select_grouped", "Light Type", "OUTLINER_OB_LIGHT", 100,
            params={"type": "LIGHT_TYPE"}, prediction_text=None,
            match_tokens=[],
        ),
        "PARENT": make_operator_entry(
            "object.select_grouped", "Parent", "TRIA_UP", 100,
            params={"type": "PARENT"}, prediction_text=None,
            match_tokens=[],
            pie_menu_option=False,
        ),
        "PASS": make_operator_entry(
            "object.select_grouped", "Pass", "RESTRICT_RENDER_OFF", 100,
            params={"type": "PASS"}, prediction_text=None,
            match_tokens=[],
        ),
        "TYPE": make_operator_entry(
            "object.select_grouped", "Type", "EYEDROPPER", 100,
            params={"type": "TYPE"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "LINKED": {
        "DUPGROUP": make_operator_entry(
            "object.select_linked", "Instance Collection", "OUTLINER_OB_GROUP_INSTANCE", 75,
            params={"type": "DUPGROUP"}, prediction_text=None,
            match_tokens=[],
        ),
        "LIBRARY_OBDATA": make_operator_entry(
            "object.select_linked", "Library (Object Data)", "LIBRARY_DATA_DIRECT", 75,
            params={"type": "LIBRARY_OBDATA"}, prediction_text=None,
            match_tokens=[],
        ),
        "LIBRARY": make_operator_entry(
            "object.select_linked", "Library", "LIBRARY_DATA_DIRECT", 75,
            params={"type": "LIBRARY"}, prediction_text=None,
            match_tokens=[],
        ),
        "MATERIAL": make_operator_entry(
            "object.select_linked", "Material", "MATERIAL_DATA", 75,
            params={"type": "MATERIAL"}, prediction_text="Same Material",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_HAS_MATERIALS, SCENE.HAS_OBJECT_MATERIALS)],
        ),
        "OBDATA": make_operator_entry(
            "object.select_linked", "Object Data", "OBJECT_DATA", 75,
            params={"type": "OBDATA"}, prediction_text="Shared Data",
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_HAS_SHARED_DATA)],
        ),
        "PARTICLE": make_operator_entry(
            "object.select_linked", "Particle System", "PARTICLE_DATA", 75,
            params={"type": "PARTICLE"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "MORE": {
        "DEFAULT": make_operator_entry(
            "object.select_more", "More", "ADD", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "LESS": {
        "DEFAULT": make_operator_entry(
            "object.select_less", "Less", "REMOVE", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "HIERARCHY": {
        "CHILD": make_operator_entry(
            "object.select_hierarchy", "Child", "TRIA_DOWN", 100,
            params={"direction": "CHILD", "extend": False}, prediction_text=None,
            match_tokens=[],
            pie_menu_option=False,
        ),
        "EXTEND_CHILD": make_operator_entry(
            "object.select_hierarchy", "Extend Child", "TRIA_DOWN", 100,
            params={"direction": "CHILD", "extend": True}, prediction_text=None,
            match_tokens=[],
            pie_menu_option=False,
        ),
        "EXTEND_PARENT": make_operator_entry(
            "object.select_hierarchy", "Extend Parent", "TRIA_UP", 100,
            params={"direction": "PARENT", "extend": True}, prediction_text=None,
            match_tokens=[],
            pie_menu_option=False,
        ),
        "PARENT": make_operator_entry(
            "object.select_hierarchy", "Parent", "TRIA_UP", 100,
            params={"direction": "PARENT", "extend": False}, prediction_text=None,
            match_tokens=[],
            pie_menu_option=False,
        ),
    },
    "SP_HIERARCHY": {
        "ANCESTORS": make_operator_entry(
            "object.select_pro_select_hierarchy", "Ancestors", "TRIA_UP_BAR", 100,
            params={"extend": False, "direction": "ANCESTORS"}, prediction_text=None,
            match_tokens=[HIERARCHY.TARGET_HAS_ANCESTORS],
            invoke=True, prediction_invoke=True,
        ),
        "CHILDREN": make_operator_entry(
            "object.select_pro_select_hierarchy", "Children", "TRIA_DOWN", 200,
            params={"extend": True, "direction": "CHILDREN"}, prediction_text=None,
            match_tokens=[HIERARCHY.TARGET_HAS_CHILDREN],
            invoke=True, prediction_invoke=True,
        ),
        "DESCENDANTS": make_operator_entry(
            "object.select_pro_select_hierarchy", "Descendants", "TRIA_DOWN_BAR", 100,
            params={"extend": True, "direction": "DESCENDANTS"}, prediction_text=None,
            match_tokens=[HIERARCHY.TARGET_HAS_DESCENDANTS],
            invoke=True, prediction_invoke=True,
        ),
        "FAMILY": make_operator_entry(
            "object.select_pro_select_hierarchy", "Family", "GROUP", 100,
            params={"extend": True, "direction": "FAMILY"}, prediction_text=None,
            match_tokens=[HIERARCHY.TARGET_HAS_FAMILY],
            invoke=True, prediction_invoke=True,
        ),
        "PARENT": make_operator_entry(
            "object.select_pro_select_hierarchy", "Parent", "TRIA_UP", 200,
            params={"extend": False, "direction": "PARENT"}, prediction_text=None,
            match_tokens=[HIERARCHY.TARGET_HAS_PARENT],
            invoke=True, prediction_invoke=True,
        ),
        "ROOT": make_operator_entry(
            "object.select_pro_select_hierarchy", "Root", "HOME", 100,
            params={"extend": False, "direction": "ROOT"}, prediction_text=None,
            match_tokens=[HIERARCHY.TARGET_HAS_ROOT],
            invoke=True, prediction_invoke=True,
        ),
        "SIBLINGS": make_operator_entry(
            "object.select_pro_select_hierarchy", "Siblings", "ARROW_LEFTRIGHT", 100,
            params={"extend": True, "direction": "SIBLINGS"}, prediction_text=None,
            match_tokens=[HIERARCHY.TARGET_HAS_SIBLINGS],
            invoke=True, prediction_invoke=True,
        ),
    },
    "SP_SIMILAR_SIZE": {
        "DEFAULT": make_operator_entry(
            "object.select_pro_select_similar_size", "Select Similar Size", "DRIVER_DISTANCE", 100,
            params={}, prediction_text=None,
            match_tokens=[],
            invoke=True, prediction_invoke=True,
        ),
        "VOLUME": make_operator_entry(
            "object.select_pro_select_similar_size", "Similar Volume", "MESH_UVSPHERE", 100,
            params={"size_method": "VOLUME"}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_HAS_VOLUME, SCENE.HAS_OBJECT_VOLUMES)],
            invoke=True, prediction_invoke=True,
        ),
        "DIMENSIONS": make_operator_entry(
            "object.select_pro_select_similar_size", "Similar Dimensions", "DRIVER_DISTANCE", 100,
            params={"size_method": "DIMENSIONS"}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, OBJECTS.TARGET_HAS_DIMENSIONS, SCENE.HAS_OBJECT_DIMENSIONS)],
            invoke=True, prediction_invoke=True,
        ),
    },
    "SP_SIMILAR_NAME": {
        "DEFAULT": make_operator_entry(
            "object.select_pro_select_similar_name", "Select Similar Name", "SORTALPHA", 100,
            params={"ignore_common_affixes": True, "similarity_score": 0}, prediction_text="Similar Name",
            match_tokens=[(SELECTION.SUBSET, SCENE.HAS_SIMILAR_NAMES_TO_TARGET)],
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

OBJECT_PATCHES: dict[PatchVersion, ModePatch] = {}
