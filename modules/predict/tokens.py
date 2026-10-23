# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


def _token(prefix: str, name: str) -> str:
    return f"{prefix}::{name}"


class TokenBase:
    @classmethod
    def get_tokens(cls) -> list[str]:
        return [value for key, value in vars(cls).items() if not key.startswith("_") and isinstance(value, str)]


class GLOBAL(TokenBase):
    ALWAYS = _token("GLOBAL", "ALWAYS")
    IS_OBJECT_MODE = _token("GLOBAL", "IS_OBJECT_MODE")
    PREDICTIONS_AVAILABLE = _token("GLOBAL", "PREDICTIONS_AVAILABLE")
    PREDICTIONS_EXECUTED = _token("GLOBAL", "PREDICTIONS_EXECUTED")
    PREDICTIONS_SKIPPED = _token("GLOBAL", "PREDICTIONS_SKIPPED")
    PREDICTIONS_UNAVAILABLE = _token("GLOBAL", "PREDICTIONS_UNAVAILABLE")


class SELECTION(TokenBase):
    ALL = _token("SELECTION", "ALL")
    ANY = _token("SELECTION", "ANY")
    MULTIPLE = _token("SELECTION", "MULTIPLE")
    NONE = _token("SELECTION", "NONE")
    SINGLE = _token("SELECTION", "SINGLE")
    SUBSET = _token("SELECTION", "SUBSET")


class SCENE(TokenBase):
    HAS_ACTIVE_CAMERA = _token("SCENE", "HAS_ACTIVE_CAMERA")
    HAS_CAMERAS = _token("SCENE", "HAS_CAMERAS")
    HAS_HIGH_LOW_LODS = _token("SCENE", "HAS_HIGH_LOW_LODS")
    HAS_LIGHTS = _token("SCENE", "HAS_LIGHTS")
    HAS_OBJECT_DIMENSIONS = _token("SCENE", "HAS_OBJECT_DIMENSIONS")
    HAS_OBJECT_MATERIALS = _token("SCENE", "HAS_OBJECT_MATERIALS")
    HAS_OBJECT_VOLUMES = _token("SCENE", "HAS_OBJECT_VOLUMES")
    HAS_SIMILAR_NAMES_TO_TARGET = _token("SCENE", "HAS_SIMILAR_NAMES_TO_TARGET")


class OBJECTS(TokenBase):
    HAS_MULTIPLE_OBJECTS = _token("OBJECTS", "HAS_MULTIPLE_OBJECTS")
    HAS_SINGLE_OBJECT = _token("OBJECTS", "HAS_SINGLE_OBJECT")
    SELECTION_HAS_MODIFIERS = _token("OBJECTS", "SELECTION_HAS_MODIFIERS")
    TARGET_HAS_DIMENSIONS = _token("OBJECTS", "TARGET_HAS_DIMENSIONS")
    TARGET_HAS_HIGH_LOD_AFFIX = _token("OBJECTS", "TARGET_HAS_HIGH_LOD_AFFIX")
    TARGET_HAS_LOW_LOD_AFFIX = _token("OBJECTS", "TARGET_HAS_LOW_LOD_AFFIX")
    TARGET_HAS_MATERIALS = _token("OBJECTS", "TARGET_HAS_MATERIALS")
    TARGET_HAS_MIRROR_AFFIX = _token("OBJECTS", "TARGET_HAS_MIRROR_AFFIX")
    TARGET_HAS_ROTATION = _token("OBJECTS", "TARGET_HAS_ROTATION")
    TARGET_HAS_SCALE = _token("OBJECTS", "TARGET_HAS_SCALE")
    TARGET_HAS_SHARED_DATA = _token("OBJECTS", "TARGET_HAS_SHARED_DATA")
    TARGET_HAS_TRANSLATION = _token("OBJECTS", "TARGET_HAS_TRANSLATION")
    TARGET_HAS_VOLUME = _token("OBJECTS", "TARGET_HAS_VOLUME")
    TARGET_IS_TYPE_ARMATURE = _token("OBJECTS", "TARGET_IS_TYPE_ARMATURE")
    TARGET_IS_TYPE_CAMERA = _token("OBJECTS", "TARGET_IS_TYPE_CAMERA")
    TARGET_IS_TYPE_CURVE = _token("OBJECTS", "TARGET_IS_TYPE_CURVE")
    TARGET_IS_TYPE_CURVES = _token("OBJECTS", "TARGET_IS_TYPE_CURVES")
    TARGET_IS_TYPE_EMPTY = _token("OBJECTS", "TARGET_IS_TYPE_EMPTY")
    TARGET_IS_TYPE_FONT = _token("OBJECTS", "TARGET_IS_TYPE_FONT")
    TARGET_IS_TYPE_GREASEPENCIL = _token("OBJECTS", "TARGET_IS_TYPE_GREASEPENCIL")
    TARGET_IS_TYPE_LATTICE = _token("OBJECTS", "TARGET_IS_TYPE_LATTICE")
    TARGET_IS_TYPE_LIGHT = _token("OBJECTS", "TARGET_IS_TYPE_LIGHT")
    TARGET_IS_TYPE_LIGHT_AREA = _token("OBJECTS", "TARGET_IS_TYPE_LIGHT_AREA")
    TARGET_IS_TYPE_LIGHT_POINT = _token("OBJECTS", "TARGET_IS_TYPE_LIGHT_POINT")
    TARGET_IS_TYPE_LIGHT_PROBE = _token("OBJECTS", "TARGET_IS_TYPE_LIGHT_PROBE")
    TARGET_IS_TYPE_LIGHT_SPOT = _token("OBJECTS", "TARGET_IS_TYPE_LIGHT_SPOT")
    TARGET_IS_TYPE_LIGHT_SUN = _token("OBJECTS", "TARGET_IS_TYPE_LIGHT_SUN")
    TARGET_IS_TYPE_MESH = _token("OBJECTS", "TARGET_IS_TYPE_MESH")
    TARGET_IS_TYPE_META = _token("OBJECTS", "TARGET_IS_TYPE_META")
    TARGET_IS_TYPE_POINTCLOUD = _token("OBJECTS", "TARGET_IS_TYPE_POINTCLOUD")
    TARGET_IS_TYPE_SPEAKER = _token("OBJECTS", "TARGET_IS_TYPE_SPEAKER")
    TARGET_IS_TYPE_SURFACE = _token("OBJECTS", "TARGET_IS_TYPE_SURFACE")
    TARGET_IS_TYPE_VOLUME = _token("OBJECTS", "TARGET_IS_TYPE_VOLUME")


class HIERARCHY(TokenBase):
    TARGET_HAS_ANCESTORS = _token("HIERARCHY", "TARGET_HAS_ANCESTORS")
    TARGET_HAS_CHILDREN = _token("HIERARCHY", "TARGET_HAS_CHILDREN")
    TARGET_HAS_DESCENDANTS = _token("HIERARCHY", "TARGET_HAS_DESCENDANTS")
    TARGET_HAS_FAMILY = _token("HIERARCHY", "TARGET_HAS_FAMILY")
    TARGET_HAS_PARENT = _token("HIERARCHY", "TARGET_HAS_PARENT")
    TARGET_HAS_ROOT = _token("HIERARCHY", "TARGET_HAS_ROOT")
    TARGET_HAS_SIBLINGS = _token("HIERARCHY", "TARGET_HAS_SIBLINGS")
