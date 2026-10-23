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
from ..predict.operator_tables import (
    GEOMETRY_ATTRIBUTE_CONSTRAINT_ICON, ModePatch, PatchVersion, ModeOperators, make_operator_entry,
)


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
    "SP_COLLECTION": {
        "DEFAULT": make_operator_entry(
            "object.select_pro_select_collection", "Collection", "OUTLINER_COLLECTION", 75,
            params={}, prediction_text="Objects in Collection",
            match_tokens=[OBJECTS.TARGET_IN_COLLECTION],
            invoke=True, prediction_invoke=True,
        ),
    },
    "SP_CONSTRAINT_TARGET": {
        "DEFAULT": make_operator_entry(
            "object.select_pro_select_constraint_target", "Select Constraint Target", "CONSTRAINT", 100,
            params={}, prediction_text="Constraint Target",
            match_tokens=[],
            invoke=True, prediction_invoke=True,
        ),
        "FOLLOW_TRACK_CAMERA": make_operator_entry(
            "object.select_pro_select_constraint_target", "Follow Track Camera", "CON_FOLLOWTRACK", 75,
            params={"constraint_type": "FOLLOW_TRACK_CAMERA"}, prediction_text="Select Follow Track Camera",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_FOLLOW_TRACK_CAMERA],
            invoke=True, prediction_invoke=True,
        ),
        "FOLLOW_TRACK_DEPTH_OBJECT": make_operator_entry(
            "object.select_pro_select_constraint_target", "Follow Track Depth Object", "CON_FOLLOWTRACK", 75,
            params={"constraint_type": "FOLLOW_TRACK_DEPTH_OBJECT"}, prediction_text="Select Follow Track Depth Object",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_FOLLOW_TRACK_DEPTH_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "OBJECT_SOLVER_CAMERA": make_operator_entry(
            "object.select_pro_select_constraint_target", "Object Solver Camera", "CON_OBJECTSOLVER", 75,
            params={"constraint_type": "OBJECT_SOLVER_CAMERA"}, prediction_text="Select Object Solver Camera",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_OBJECT_SOLVER_CAMERA],
            invoke=True, prediction_invoke=True,
        ),
        "COPY_LOCATION_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Copy Location Target", "CON_LOCLIKE", 75,
            params={"constraint_type": "COPY_LOCATION_TARGET"}, prediction_text="Select Copy Location Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_COPY_LOCATION_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "COPY_ROTATION_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Copy Rotation Target", "CON_ROTLIKE", 75,
            params={"constraint_type": "COPY_ROTATION_TARGET"}, prediction_text="Select Copy Rotation Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_COPY_ROTATION_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "COPY_SCALE_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Copy Scale Target", "CON_SIZELIKE", 75,
            params={"constraint_type": "COPY_SCALE_TARGET"}, prediction_text="Select Copy Scale Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_COPY_SCALE_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "COPY_TRANSFORMS_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Copy Transforms Target", "CON_TRANSLIKE", 75,
            params={"constraint_type": "COPY_TRANSFORMS_TARGET"}, prediction_text="Select Copy Transforms Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_COPY_TRANSFORMS_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "LIMIT_DISTANCE_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Limit Distance Target", "CON_DISTLIMIT", 75,
            params={"constraint_type": "LIMIT_DISTANCE_TARGET"}, prediction_text="Select Limit Distance Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_LIMIT_DISTANCE_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "TRANSFORM_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Transform Target", "CON_TRANSFORM", 75,
            params={"constraint_type": "TRANSFORM_TARGET"}, prediction_text="Select Transform Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_TRANSFORM_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "CLAMP_TO_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Clamp To Target", "CON_CLAMPTO", 75,
            params={"constraint_type": "CLAMP_TO_TARGET"}, prediction_text="Select Clamp To Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_CLAMP_TO_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "DAMPED_TRACK_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Damped Track Target", "CON_TRACKTO", 75,
            params={"constraint_type": "DAMPED_TRACK_TARGET"}, prediction_text="Select Damped Track Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_DAMPED_TRACK_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "LOCKED_TRACK_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Locked Track Target", "CON_LOCKTRACK", 75,
            params={"constraint_type": "LOCKED_TRACK_TARGET"}, prediction_text="Select Locked Track Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_LOCKED_TRACK_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "STRETCH_TO_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Stretch To Target", "CON_STRETCHTO", 75,
            params={"constraint_type": "STRETCH_TO_TARGET"}, prediction_text="Select Stretch To Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_STRETCH_TO_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "TRACK_TO_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Track To Target", "CON_TRACKTO", 75,
            params={"constraint_type": "TRACK_TO_TARGET"}, prediction_text="Select Track To Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_TRACK_TO_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "ACTION_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Action Target", "CON_ACTION", 75,
            params={"constraint_type": "ACTION_TARGET"}, prediction_text="Select Action Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_ACTION_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "CHILD_OF_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Child Of Target", "CON_CHILDOF", 75,
            params={"constraint_type": "CHILD_OF_TARGET"}, prediction_text="Select Child Of Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_CHILD_OF_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "FLOOR_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Floor Target", "CON_FLOOR", 75,
            params={"constraint_type": "FLOOR_TARGET"}, prediction_text="Select Floor Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_FLOOR_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "FOLLOW_PATH_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Follow Path Target", "CON_FOLLOWPATH", 75,
            params={"constraint_type": "FOLLOW_PATH_TARGET"}, prediction_text="Select Follow Path Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_FOLLOW_PATH_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "GEOMETRY_ATTRIBUTE_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Geometry Attribute Target",
            GEOMETRY_ATTRIBUTE_CONSTRAINT_ICON, 75,
            params={"constraint_type": "GEOMETRY_ATTRIBUTE_TARGET"}, prediction_text="Select Geometry Attribute Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_GEOMETRY_ATTRIBUTE_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "PIVOT_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Pivot Target", "CON_PIVOT", 75,
            params={"constraint_type": "PIVOT_TARGET"}, prediction_text="Select Pivot Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_PIVOT_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "SHRINKWRAP_TARGET": make_operator_entry(
            "object.select_pro_select_constraint_target", "Shrinkwrap Target", "CON_SHRINKWRAP", 75,
            params={"constraint_type": "SHRINKWRAP_TARGET"}, prediction_text="Select Shrinkwrap Target",
            match_tokens=[OBJECTS.TARGET_HAS_CONSTRAINT_SHRINKWRAP_TARGET],
            invoke=True, prediction_invoke=True,
        ),
    },
    "SP_MODIFIER_OBJECT": {
        "DEFAULT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Select Modifier Object", "MODIFIER", 100,
            params={}, prediction_text="Modifier Object",
            match_tokens=[],
            invoke=True, prediction_invoke=True,
        ),
        "ARRAY_OFFSET_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Array Offset Object", "MOD_ARRAY", 75,
            params={"modifier_type": "ARRAY_OFFSET_OBJECT"}, prediction_text="Select Array Offset Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_ARRAY_OFFSET_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "BOOLEAN_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Boolean Object", "MOD_BOOLEAN", 75,
            params={"modifier_type": "BOOLEAN_OBJECT"}, prediction_text="Select Boolean Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_BOOLEAN_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "MIRROR_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Mirror Object", "MOD_MIRROR", 75,
            params={"modifier_type": "MIRROR_OBJECT"}, prediction_text="Select Mirror Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_MIRROR_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "SCREW_AXIS_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Screw Axis Object", "MOD_SCREW", 75,
            params={"modifier_type": "SCREW_AXIS_OBJECT"}, prediction_text="Select Screw Axis Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_SCREW_AXIS_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "VOLUME_TO_MESH_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Volume to Mesh Object", "MOD_FLUID", 75,
            params={"modifier_type": "VOLUME_TO_MESH_OBJECT"}, prediction_text="Select Volume to Mesh Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_VOLUME_TO_MESH_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "CAST_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Cast Object", "MOD_CAST", 75,
            params={"modifier_type": "CAST_OBJECT"}, prediction_text="Select Cast Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_CAST_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "CURVE_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Curve Object", "MOD_CURVE", 75,
            params={"modifier_type": "CURVE_OBJECT"}, prediction_text="Select Curve Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_CURVE_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "HOOK_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Hook Object", "HOOK", 75,
            params={"modifier_type": "HOOK_OBJECT"}, prediction_text="Select Hook Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_HOOK_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "LATTICE_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Lattice Object", "MOD_LATTICE", 75,
            params={"modifier_type": "LATTICE_OBJECT"}, prediction_text="Select Lattice Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_LATTICE_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "MESH_DEFORM_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Mesh Deform Object", "MOD_MESHDEFORM", 75,
            params={"modifier_type": "MESH_DEFORM_OBJECT"}, prediction_text="Select Mesh Deform Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_MESH_DEFORM_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "SHRINKWRAP_TARGET": make_operator_entry(
            "object.select_pro_select_modifier_object", "Shrinkwrap Target", "MOD_SHRINKWRAP", 75,
            params={"modifier_type": "SHRINKWRAP_TARGET"}, prediction_text="Select Shrinkwrap Target",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_SHRINKWRAP_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "SIMPLE_DEFORM_ORIGIN": make_operator_entry(
            "object.select_pro_select_modifier_object", "Simple Deform Origin", "MOD_SIMPLEDEFORM", 75,
            params={"modifier_type": "SIMPLE_DEFORM_ORIGIN"}, prediction_text="Select Simple Deform Origin",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_SIMPLE_DEFORM_ORIGIN],
            invoke=True, prediction_invoke=True,
        ),
        "SURFACE_DEFORM_TARGET": make_operator_entry(
            "object.select_pro_select_modifier_object", "Surface Deform Target", "MOD_MESHDEFORM", 75,
            params={"modifier_type": "SURFACE_DEFORM_TARGET"}, prediction_text="Select Surface Deform Target",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_SURFACE_DEFORM_TARGET],
            invoke=True, prediction_invoke=True,
        ),
        "WARP_FROM_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Warp From Object", "MOD_WARP", 75,
            params={"modifier_type": "WARP_FROM_OBJECT"}, prediction_text="Select Warp From Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_WARP_FROM_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "WARP_TO_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Warp To Object", "MOD_WARP", 75,
            params={"modifier_type": "WARP_TO_OBJECT"}, prediction_text="Select Warp To Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_WARP_TO_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "WAVE_START_OBJECT": make_operator_entry(
            "object.select_pro_select_modifier_object", "Wave Start Object", "MOD_WAVE", 75,
            params={"modifier_type": "WAVE_START_OBJECT"}, prediction_text="Select Wave Start Object",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_WAVE_START_OBJECT],
            invoke=True, prediction_invoke=True,
        ),
        "NORMAL_EDIT_TARGET": make_operator_entry(
            "object.select_pro_select_modifier_object", "Normal Edit Target", "MOD_NORMALEDIT", 75,
            params={"modifier_type": "NORMAL_EDIT_TARGET"}, prediction_text="Select Normal Edit Target",
            match_tokens=[OBJECTS.TARGET_HAS_MOD_NORMAL_EDIT_TARGET],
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

OBJECT_PATCHES: dict[PatchVersion, ModePatch] = {
    4: {
        "SP_CONSTRAINT_TARGET": {
            "GEOMETRY_ATTRIBUTE_TARGET": None,
        },
    },
}
