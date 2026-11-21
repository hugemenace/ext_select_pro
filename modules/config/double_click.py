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


from enum import Enum
from math import radians
from typing import Any, NamedTuple

from ...common.host import Icon
from ...common.preferences import Choice, Toggle


class DoubleClickMode(NamedTuple):
    heading: str
    icon: Icon
    toggle: Toggle
    choices: tuple[Choice, ...]


# A property value that is only known when the double click happens.
class ClickValue(Enum):
    SHIFT = "SHIFT"
    ACTIVE_OBJECT_TYPE = "ACTIVE_OBJECT_TYPE"


# `undo` is the undo step pushed after one of Blender's own operators, which pushes none
# when the double-click operator runs it. An item without an `idname` does nothing.
class DoubleClickItem(NamedTuple):
    identifier: str
    label: str
    description: str
    idname: str | None = None
    properties: dict[str, Any] = {}
    invoke: bool = False
    undo: str | None = None


# Select Pro's own operators are invoked with `invoked_via_double_click`, so they start from the remembered settings.
def _tool(identifier: str, label: str, description: str, idname: str, **properties: Any) -> DoubleClickItem:
    properties["invoked_via_double_click"] = True

    return DoubleClickItem(identifier, label, description, idname, properties, True)


def _blender(
    identifier: str, label: str, description: str, idname: str, undo: str, invoke: bool = False, **properties: Any,
) -> DoubleClickItem:
    return DoubleClickItem(identifier, label, description, idname, properties, invoke, undo)


DOUBLE_CLICK_FAILED = (
    "Failed to execute double click operator. Likely due to an incompatible context for the selected operator."
)

NOTHING = DoubleClickItem("NOTHING", "Do Nothing", "Do nothing on double-click")

DOUBLE_CLICK_OBJECT_ITEMS = (
    NOTHING,
    _tool(
        "SELECT_SIMILAR_DIMENSION", "Select Similar Dimension", "Run select similar by dimension operator",
        "object.select_pro_select_similar_size", size_method="DIMENSIONS"),
    _tool(
        "SELECT_SIMILAR_VOLUME", "Select Similar Volume", "Run select similar by volume operator",
        "object.select_pro_select_similar_size", size_method="VOLUME"),
    _tool(
        "SELECT_SIMILAR_NAME", "Select Similar Name", "Run select similar by name operator",
        "object.select_pro_select_similar_name"),
    _blender(
        "SELECT_SIMILAR_TYPE", "Select Similar Type", "Run select similar by type operator",
        "object.select_by_type", "Select by Type", type=ClickValue.ACTIVE_OBJECT_TYPE),
    _blender(
        "SELECT_SIMILAR_MATERIAL", "Select Similar Material", "Run select similar by material operator",
        "object.select_linked", "Select Linked", type="MATERIAL"),
    _blender(
        "SELECT_SHARED_DATA", "Select Shared Data", "Run select linked by object data operator",
        "object.select_linked", "Select Linked", type="OBDATA"),
)

GROW_SHRINK = _tool(
    "SELECT_GROW_SHRINK", "Select Grow/Shrink", "Run select grow/shrink operator", "mesh.select_pro_select_grow_shrink",
    face_step=True)


def _mesh_similar_element(label: str) -> DoubleClickItem:
    return _tool(
        "SELECT_SIMILAR_ELEMENT", label, "Run select similar element operator",
        "mesh.select_pro_select_similar_element", check_connected=2)


def _mesh_loop(identifier: str, label: str, description: str) -> DoubleClickItem:
    return _blender(identifier, label, description, "mesh.loop_select", "Select Loop", True, extend=ClickValue.SHIFT)


DOUBLE_CLICK_EDIT_MESH_VERTEX_ITEMS = (
    NOTHING,
    _tool(
        "SELECT_VERTICES_BY_PROXIMITY", "Select Vertices by Proximity", "Run select vertices by proximity operator",
        "mesh.select_pro_select_vertices_by_proximity", connected_only=False),
    GROW_SHRINK,
    _mesh_similar_element("Select Similar Vertices"),
    _mesh_loop("SELECT_VERTEX_LOOP", "Select Vertex Loop", "Run select vertex loop operator"),
)

DOUBLE_CLICK_EDIT_MESH_EDGE_ITEMS = (
    NOTHING,
    _tool(
        "SELECT_CONTIGUOUS_EDGE_PATH", "Select Contiguous Edge Path", "Run select contiguous edge path operator",
        "mesh.select_pro_select_contiguous_edge_path", ignore_marks=True, boundary_angle=radians(180)),
    _tool(
        "SELECT_BOUNDED_EDGE_PATH", "Select Bounded Edge Path", "Run select bounded edge path operator",
        "mesh.select_pro_select_contiguous_edge_path", ignore_marks=False, boundary_angle=radians(30)),
    _tool(
        "SELECT_CONNECTED_SIMILAR_EDGES", "Select Connected Similar Edges",
        "Run select connected similar edges operator", "mesh.select_pro_select_connected_similar_edges"),
    _tool(
        "SELECT_EDGE_BOUNDARY", "Select Edge Boundary", "Run select edge boundary operator",
        "mesh.select_pro_select_edge_boundary"),
    _blender(
        "SELECT_EDGE_STRIP", "Select Edge Strip", "Run select edge strip operator", "mesh.shortest_path_select",
        "Select Shortest Path", edge_mode="SELECT", use_fill=False, use_face_step=True),
    GROW_SHRINK,
    _tool(
        "SMART_EDGE_SELECT", "Smart Edge Select", "Run smart edge select operator",
        "mesh.select_pro_smart_select_edges"),
    _mesh_similar_element("Select Similar Edges"),
    _mesh_loop("SELECT_EDGE_LOOP", "Select Edge Loop", "Run select edge loop operator"),
)

DOUBLE_CLICK_EDIT_MESH_FACE_ITEMS = (
    NOTHING,
    _tool(
        "SELECT_FACE_SURFACE_PREDICTIVE", "Select Face Surface (Predictive)", "Run select face surface operator",
        "mesh.select_pro_select_face_surface", use_prediction=True),
    _tool(
        "SELECT_FACE_SURFACE_BOUNDED", "Select Face Surface (Bounded)", "Run select face surface operator",
        "mesh.select_pro_select_face_surface", use_prediction=False),
    _tool(
        "SELECT_SIMILAR_FACE_ISLANDS", "Select Similar Face Islands", "Run select similar face islands operator",
        "mesh.select_pro_select_similar_face_islands", only_exact_islands=False),
    _tool(
        "SELECT_LINKED_ISLAND", "Select Linked Island", "Run select similar linked island operator",
        "mesh.select_pro_select_similar_face_islands", only_exact_islands=True),
    GROW_SHRINK,
    _tool(
        "SELECT_FACE_DIRECTION", "Select Face Direction", "Run select similar face direction operator",
        "mesh.select_pro_select_similar_face_direction", angle_tolerance=radians(5), connected_only=True,
        mirror_x=False, mirror_y=False, mirror_z=False),
    _mesh_similar_element("Select Similar Faces"),
    _mesh_loop("SELECT_FACE_LOOP", "Select Face Loop", "Run select face loop operator"),
)


def _select_linked(label: str, category: str) -> DoubleClickItem:
    return _blender("SELECT_LINKED", label, "Run select linked operator", f"{category}.select_linked", "Select Linked")


def _select_similar(identifier: str, label: str, category: str, kind: str) -> DoubleClickItem:
    return _blender(
        identifier, label, "Run select similar operator", f"{category}.select_similar", "Select Similar", type=kind)


DOUBLE_CLICK_EDIT_CURVE_ITEMS = (
    NOTHING,
    _select_linked("Select Linked Points (Spline)", "curve"),
    _select_similar("SELECT_SIMILAR_TYPE", "Select Similar Points by Type", "curve", "TYPE"),
    _select_similar("SELECT_SIMILAR_RADIUS", "Select Similar Points by Radius", "curve", "RADIUS"),
    _select_similar("SELECT_SIMILAR_WEIGHT", "Select Similar Points by Weight", "curve", "WEIGHT"),
    _select_similar("SELECT_SIMILAR_DIRECTION", "Select Similar Points by Direction", "curve", "DIRECTION"),
)

PARENT_CHILD = _tool(
    "SELECT_PARENT_CHILD", "Select Parent/Child", "Run parent/child operator",
    "armature.select_pro_select_parent_child")

DOUBLE_CLICK_EDIT_ARMATURE_ITEMS = (
    NOTHING,
    _select_linked("Select Linked Bones (Chain)", "armature"),
    _select_similar("SELECT_SIMILAR_PREFIX", "Select Similar Bones by Prefix", "armature", "PREFIX"),
    _select_similar("SELECT_SIMILAR_SUFFIX", "Select Similar Bones by Suffix", "armature", "SUFFIX"),
    _select_similar("SELECT_SIMILAR_COLOR", "Select Similar Bones by Color", "armature", "COLOR"),
    _select_similar("SELECT_SIMILAR_COLLECTION", "Select Similar Bones by Collection", "armature", "BONE_COLLECTION"),
    PARENT_CHILD,
)

DOUBLE_CLICK_EDIT_LATTICE_ITEMS = (
    NOTHING,
    _tool(
        "SELECT_ALONG_AXIS", "Select Along Axis", "Run select along axis operator",
        "lattice.select_pro_select_along_axis"),
)

UV_SELECT_LINKED = _select_linked("Select Linked", "uv")

DOUBLE_CLICK_EDIT_UV_VERTEX_ITEMS = (
    NOTHING,
    UV_SELECT_LINKED,
)

DOUBLE_CLICK_EDIT_UV_EDGE_ITEMS = (
    NOTHING,
    UV_SELECT_LINKED,
    _select_similar("SELECT_SIMILAR_LENGTH", "Select Similar Length", "uv", "LENGTH"),
    _select_similar("SELECT_SIMILAR_LENGTH_3D", "Select Similar Length 3D", "uv", "LENGTH_3D"),
)

DOUBLE_CLICK_EDIT_UV_FACE_ITEMS = (
    NOTHING,
    UV_SELECT_LINKED,
    _select_similar("SELECT_SIMILAR_AREA", "Select Similar Area", "uv", "AREA"),
    _select_similar("SELECT_SIMILAR_AREA_3D", "Select Similar Area 3D", "uv", "AREA_3D"),
    _select_similar("SELECT_SIMILAR_MATERIAL", "Select Similar Material", "uv", "MATERIAL"),
    _select_similar("SELECT_SIMILAR_OBJECT", "Select Similar Object", "uv", "OBJECT"),
    _select_similar("SELECT_SIMILAR_SIDES", "Select Similar Polygon Sides", "uv", "SIDES"),
)

DOUBLE_CLICK_EDIT_UV_ISLAND_ITEMS = (
    NOTHING,
    _tool(
        "SELECT_SIMILAR_ISLAND_SHAPE", "Select Similar Island Shape", "Run select similar island shape operator",
        "uv.select_pro_select_similar_island_shape"),
)

DOUBLE_CLICK_POSE_ITEMS = (
    NOTHING,
    _blender("SELECT_LINKED", "Select Linked Bones (Chain)", "Run select linked operator", "pose.select_linked",
        "Select Linked"),
    _blender(
        "SELECT_SIMILAR_COLOR", "Select Similar Bones by Color", "Run select similar operator", "pose.select_grouped",
        "Select Grouped", type="COLOR"),
    _blender(
        "SELECT_SIMILAR_COLLECTION", "Select Similar Bones by Collection", "Run select similar operator",
        "pose.select_grouped", "Select Grouped", type="COLLECTION"),
    PARENT_CHILD,
)

# Each choice's items by identifier, under the attribute of the preference that holds the choice.
ITEMS: dict[str, dict[str, DoubleClickItem]] = {}


def _toggle(mode: str, label: str) -> Toggle:
    description = f"Run a tool when an element is double-clicked in {label}"

    return Toggle(f"enable_double_click_{mode}_operator", "Double Click", description, True)


def _choice(attribute: str, label: str, element: str, items: tuple[DoubleClickItem, ...], default: str) -> Choice:
    ITEMS[attribute] = {item.identifier: item for item in items}
    enum_items = tuple((item.identifier, item.label, item.description) for item in items)

    return Choice(attribute, label, f"The tool run when {element} is double-clicked", enum_items, default)


OBJECT_OPERATOR = _choice(
    "double_click_object_operator", "Object", "an object", DOUBLE_CLICK_OBJECT_ITEMS, "SELECT_SIMILAR_DIMENSION")

EDIT_MESH_VERTEX_OPERATOR = _choice(
    "double_click_edit_mesh_vertex_operator", "Vertex", "a vertex", DOUBLE_CLICK_EDIT_MESH_VERTEX_ITEMS,
    "SELECT_VERTICES_BY_PROXIMITY")

EDIT_MESH_EDGE_OPERATOR = _choice(
    "double_click_edit_mesh_edge_operator", "Edge", "an edge", DOUBLE_CLICK_EDIT_MESH_EDGE_ITEMS, "SMART_EDGE_SELECT")

EDIT_MESH_FACE_OPERATOR = _choice(
    "double_click_edit_mesh_face_operator", "Face", "a face", DOUBLE_CLICK_EDIT_MESH_FACE_ITEMS,
    "SELECT_FACE_SURFACE_PREDICTIVE")

EDIT_CURVE_OPERATOR = _choice(
    "double_click_edit_curve_operator", "Point", "a control point", DOUBLE_CLICK_EDIT_CURVE_ITEMS, "SELECT_LINKED")

EDIT_ARMATURE_OPERATOR = _choice(
    "double_click_edit_armature_operator", "Bone", "a bone", DOUBLE_CLICK_EDIT_ARMATURE_ITEMS, "SELECT_LINKED")

EDIT_LATTICE_OPERATOR = _choice(
    "double_click_edit_lattice_operator", "Point", "a lattice point", DOUBLE_CLICK_EDIT_LATTICE_ITEMS, "NOTHING")

EDIT_UV_VERTEX_OPERATOR = _choice(
    "double_click_edit_uv_vertex_operator", "Vertex", "a UV vertex", DOUBLE_CLICK_EDIT_UV_VERTEX_ITEMS, "SELECT_LINKED")

EDIT_UV_EDGE_OPERATOR = _choice(
    "double_click_edit_uv_edge_operator", "Edge", "a UV edge", DOUBLE_CLICK_EDIT_UV_EDGE_ITEMS, "SELECT_LINKED")

EDIT_UV_FACE_OPERATOR = _choice(
    "double_click_edit_uv_face_operator", "Face", "a UV face", DOUBLE_CLICK_EDIT_UV_FACE_ITEMS, "SELECT_LINKED")

EDIT_UV_ISLAND_OPERATOR = _choice(
    "double_click_edit_uv_island_operator", "Island", "a UV island", DOUBLE_CLICK_EDIT_UV_ISLAND_ITEMS,
    "SELECT_SIMILAR_ISLAND_SHAPE")

POSE_OPERATOR = _choice(
    "double_click_pose_operator", "Bone", "a bone", DOUBLE_CLICK_POSE_ITEMS, "SELECT_LINKED")

OBJECT = DoubleClickMode("Object Mode", "OBJECT_DATAMODE", _toggle("object", "object mode"), (OBJECT_OPERATOR,))

EDIT_MESH = DoubleClickMode(
    "Edit Mesh Mode", "EDITMODE_HLT", _toggle("edit_mesh", "edit mesh mode"),
    (EDIT_MESH_VERTEX_OPERATOR, EDIT_MESH_EDGE_OPERATOR, EDIT_MESH_FACE_OPERATOR))

EDIT_CURVE = DoubleClickMode(
    "Edit Curve Mode", "CURVE_DATA", _toggle("edit_curve", "edit curve mode"), (EDIT_CURVE_OPERATOR,))

EDIT_ARMATURE = DoubleClickMode(
    "Edit Armature Mode", "ARMATURE_DATA", _toggle("edit_armature", "edit armature mode"), (EDIT_ARMATURE_OPERATOR,))

EDIT_LATTICE = DoubleClickMode(
    "Edit Lattice Mode", "LATTICE_DATA", _toggle("edit_lattice", "edit lattice mode"), (EDIT_LATTICE_OPERATOR,))

EDIT_UV = DoubleClickMode(
    "Edit UV Mode", "UV", _toggle("edit_uv", "the UV Editor"),
    (EDIT_UV_VERTEX_OPERATOR, EDIT_UV_EDGE_OPERATOR, EDIT_UV_FACE_OPERATOR, EDIT_UV_ISLAND_OPERATOR))

POSE = DoubleClickMode("Pose Mode", "POSE_HLT", _toggle("pose", "pose mode"), (POSE_OPERATOR,))

MODES = (OBJECT, EDIT_MESH, EDIT_CURVE, EDIT_ARMATURE, EDIT_LATTICE, EDIT_UV, POSE)

REMEMBER_SETTINGS = Toggle(
    "remember_double_click_operator_settings", "Remember Settings",
    "Start each double-click run from the settings of the last one, for the rest of the session",
    True)

RIGHT_CLICK_SELECT = Toggle(
    "right_click_select", "Right Click Select",
    "Bind the double clicks to the right mouse button, to match Blender's right click select keymap",
    False)

SETTINGS = (REMEMBER_SETTINGS, RIGHT_CLICK_SELECT)
