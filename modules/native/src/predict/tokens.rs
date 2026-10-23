// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

pub const SELECTION_NONE: &str = "SELECTION::NONE";
pub const SELECTION_ANY: &str = "SELECTION::ANY";
pub const SELECTION_SINGLE: &str = "SELECTION::SINGLE";
pub const SELECTION_MULTIPLE: &str = "SELECTION::MULTIPLE";
pub const SELECTION_ALL: &str = "SELECTION::ALL";
pub const SELECTION_SUBSET: &str = "SELECTION::SUBSET";

pub const SCENE_HAS_CAMERAS: &str = "SCENE::HAS_CAMERAS";
pub const SCENE_HAS_ACTIVE_CAMERA: &str = "SCENE::HAS_ACTIVE_CAMERA";
pub const SCENE_HAS_LIGHTS: &str = "SCENE::HAS_LIGHTS";
// There is no active object, and the name of an object contains `_high` or `_low`, in any case.
pub const SCENE_HAS_HIGH_LOW_LODS: &str = "SCENE::HAS_HIGH_LOW_LODS";
// Another object's name is similar to the active object's, once their affixes are stripped.
pub const SCENE_HAS_SIMILAR_NAMES_TO_TARGET: &str = "SCENE::HAS_SIMILAR_NAMES_TO_TARGET";
// An object other than the active one has a size on at least one axis.
pub const SCENE_HAS_OBJECT_DIMENSIONS: &str = "SCENE::HAS_OBJECT_DIMENSIONS";
// An object other than the active one has a size on all three axes.
pub const SCENE_HAS_OBJECT_VOLUMES: &str = "SCENE::HAS_OBJECT_VOLUMES";
// An object other than the active one has a material slot.
pub const SCENE_HAS_OBJECT_MATERIALS: &str = "SCENE::HAS_OBJECT_MATERIALS";

// The object counts are of the objects visible in the view layer.
pub const OBJECTS_HAS_SINGLE_OBJECT: &str = "OBJECTS::HAS_SINGLE_OBJECT";
pub const OBJECTS_HAS_MULTIPLE_OBJECTS: &str = "OBJECTS::HAS_MULTIPLE_OBJECTS";

pub const OBJECTS_TARGET_HAS_MATERIALS: &str = "OBJECTS::TARGET_HAS_MATERIALS";
// Another object also uses the active object's data.
pub const OBJECTS_TARGET_HAS_SHARED_DATA: &str = "OBJECTS::TARGET_HAS_SHARED_DATA";
// The active object has a size on at least one axis.
pub const OBJECTS_TARGET_HAS_DIMENSIONS: &str = "OBJECTS::TARGET_HAS_DIMENSIONS";
// The active object has a size on all three axes.
pub const OBJECTS_TARGET_HAS_VOLUME: &str = "OBJECTS::TARGET_HAS_VOLUME";
// The active object's name starts with `L.` or `R.`, in either case.
pub const OBJECTS_TARGET_HAS_MIRROR_AFFIX: &str = "OBJECTS::TARGET_HAS_MIRROR_AFFIX";
// The active object's name contains `_high`, in any case.
pub const OBJECTS_TARGET_HAS_HIGH_LOD_AFFIX: &str = "OBJECTS::TARGET_HAS_HIGH_LOD_AFFIX";
// The active object's name contains `_low`, in any case.
pub const OBJECTS_TARGET_HAS_LOW_LOD_AFFIX: &str = "OBJECTS::TARGET_HAS_LOW_LOD_AFFIX";
// The active object's location is not zero.
pub const OBJECTS_TARGET_HAS_TRANSLATION: &str = "OBJECTS::TARGET_HAS_TRANSLATION";
pub const OBJECTS_TARGET_HAS_ROTATION: &str = "OBJECTS::TARGET_HAS_ROTATION";
pub const OBJECTS_TARGET_HAS_SCALE: &str = "OBJECTS::TARGET_HAS_SCALE";
pub const OBJECTS_SELECTION_HAS_MODIFIERS: &str = "OBJECTS::SELECTION_HAS_MODIFIERS";

pub const OBJECTS_TARGET_IS_TYPE_ARMATURE: &str = "OBJECTS::TARGET_IS_TYPE_ARMATURE";
pub const OBJECTS_TARGET_IS_TYPE_CAMERA: &str = "OBJECTS::TARGET_IS_TYPE_CAMERA";
pub const OBJECTS_TARGET_IS_TYPE_CURVE: &str = "OBJECTS::TARGET_IS_TYPE_CURVE";
pub const OBJECTS_TARGET_IS_TYPE_CURVES: &str = "OBJECTS::TARGET_IS_TYPE_CURVES";
pub const OBJECTS_TARGET_IS_TYPE_EMPTY: &str = "OBJECTS::TARGET_IS_TYPE_EMPTY";
pub const OBJECTS_TARGET_IS_TYPE_FONT: &str = "OBJECTS::TARGET_IS_TYPE_FONT";
pub const OBJECTS_TARGET_IS_TYPE_GREASEPENCIL: &str = "OBJECTS::TARGET_IS_TYPE_GREASEPENCIL";
pub const OBJECTS_TARGET_IS_TYPE_LATTICE: &str = "OBJECTS::TARGET_IS_TYPE_LATTICE";
pub const OBJECTS_TARGET_IS_TYPE_LIGHT: &str = "OBJECTS::TARGET_IS_TYPE_LIGHT";
pub const OBJECTS_TARGET_IS_TYPE_LIGHT_PROBE: &str = "OBJECTS::TARGET_IS_TYPE_LIGHT_PROBE";
pub const OBJECTS_TARGET_IS_TYPE_MESH: &str = "OBJECTS::TARGET_IS_TYPE_MESH";
pub const OBJECTS_TARGET_IS_TYPE_META: &str = "OBJECTS::TARGET_IS_TYPE_META";
pub const OBJECTS_TARGET_IS_TYPE_POINTCLOUD: &str = "OBJECTS::TARGET_IS_TYPE_POINTCLOUD";
pub const OBJECTS_TARGET_IS_TYPE_SPEAKER: &str = "OBJECTS::TARGET_IS_TYPE_SPEAKER";
pub const OBJECTS_TARGET_IS_TYPE_SURFACE: &str = "OBJECTS::TARGET_IS_TYPE_SURFACE";
pub const OBJECTS_TARGET_IS_TYPE_VOLUME: &str = "OBJECTS::TARGET_IS_TYPE_VOLUME";

pub const OBJECTS_TARGET_IS_TYPE_LIGHT_AREA: &str = "OBJECTS::TARGET_IS_TYPE_LIGHT_AREA";
pub const OBJECTS_TARGET_IS_TYPE_LIGHT_POINT: &str = "OBJECTS::TARGET_IS_TYPE_LIGHT_POINT";
pub const OBJECTS_TARGET_IS_TYPE_LIGHT_SPOT: &str = "OBJECTS::TARGET_IS_TYPE_LIGHT_SPOT";
pub const OBJECTS_TARGET_IS_TYPE_LIGHT_SUN: &str = "OBJECTS::TARGET_IS_TYPE_LIGHT_SUN";

pub const HIERARCHY_TARGET_HAS_CHILDREN: &str = "HIERARCHY::TARGET_HAS_CHILDREN";
// The active object has grandchildren.
pub const HIERARCHY_TARGET_HAS_DESCENDANTS: &str = "HIERARCHY::TARGET_HAS_DESCENDANTS";
pub const HIERARCHY_TARGET_HAS_SIBLINGS: &str = "HIERARCHY::TARGET_HAS_SIBLINGS";
pub const HIERARCHY_TARGET_HAS_PARENT: &str = "HIERARCHY::TARGET_HAS_PARENT";
// The active object has a grandparent.
pub const HIERARCHY_TARGET_HAS_ANCESTORS: &str = "HIERARCHY::TARGET_HAS_ANCESTORS";
// Given with `HIERARCHY_TARGET_HAS_ANCESTORS`, since only then is the root of the hierarchy above the parent.
pub const HIERARCHY_TARGET_HAS_ROOT: &str = "HIERARCHY::TARGET_HAS_ROOT";
// The active object has siblings, ancestors, grandchildren, or both a parent and children.
pub const HIERARCHY_TARGET_HAS_FAMILY: &str = "HIERARCHY::TARGET_HAS_FAMILY";
