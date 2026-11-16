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


from typing import NamedTuple

from ...common.host import Icon
from ...common.preferences import Choice, Toggle


class DoubleClickMode(NamedTuple):
    heading: str
    icon: Icon
    toggle: Toggle
    choices: tuple[Choice, ...]


DOUBLE_CLICK_FAILED = (
    "Failed to execute double click operator. Likely due to an incompatible context for the selected operator."
)

DOUBLE_CLICK_OBJECT_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_SIMILAR_DIMENSION", "Select Similar Dimension", "Run select similar by dimension operator"),
    ("SELECT_SIMILAR_VOLUME", "Select Similar Volume", "Run select similar by volume operator"),
    ("SELECT_SIMILAR_NAME", "Select Similar Name", "Run select similar by name operator"),
    ("SELECT_SIMILAR_TYPE", "Select Similar Type", "Run select similar by type operator"),
    ("SELECT_SIMILAR_MATERIAL", "Select Similar Material", "Run select similar by material operator"),
    ("SELECT_SHARED_DATA", "Select Shared Data", "Run select linked by object data operator"),
)

DOUBLE_CLICK_EDIT_MESH_VERTEX_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_VERTICES_BY_PROXIMITY", "Select Vertices by Proximity", "Run select vertices by proximity operator"),
    ("SELECT_GROW_SHRINK", "Select Grow/Shrink", "Run select grow/shrink operator"),
    ("SELECT_SIMILAR_ELEMENT", "Select Similar Vertices", "Run select select similar element operator"),
    ("SELECT_VERTEX_LOOP", "Select Vertex Loop", "Run select vertex loop operator"),
)

DOUBLE_CLICK_EDIT_MESH_EDGE_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_CONTIGUOUS_EDGE_PATH", "Select Contiguous Edge Path", "Run select contiguous edge path operator"),
    ("SELECT_BOUNDED_EDGE_PATH", "Select Bounded Edge Path", "Run select bounded edge path operator"),
    ("SELECT_CONNECTED_SIMILAR_EDGES", "Select Connected Similar Edges", "Run select connected similar edges operator"),
    ("SELECT_EDGE_BOUNDARY", "Select Edge Boundary", "Run select edge boundary operator"),
    ("SELECT_EDGE_STRIP", "Select Edge Strip", "Run select edge strip operator"),
    ("SELECT_GROW_SHRINK", "Select Grow/Shrink", "Run select grow/shrink operator"),
    ("SMART_EDGE_SELECT", "Smart Edge Select", "Run smart edge select operator"),
    ("SELECT_SIMILAR_ELEMENT", "Select Similar Edges", "Run select select similar element operator"),
    ("SELECT_EDGE_LOOP", "Select Edge Loop", "Run select edge loop operator"),
)

DOUBLE_CLICK_EDIT_MESH_FACE_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_FACE_SURFACE_PREDICTIVE", "Select Face Surface (Predictive)", "Run select face surface operator"),
    ("SELECT_FACE_SURFACE_BOUNDED", "Select Face Surface (Bounded)", "Run select face surface operator"),
    ("SELECT_SIMILAR_FACE_ISLANDS", "Select Similar Face Islands", "Run select similar face islands operator"),
    ("SELECT_LINKED_ISLAND", "Select Linked Island", "Run select similar linked island operator"),
    ("SELECT_GROW_SHRINK", "Select Grow/Shrink", "Run select grow/shrink operator"),
    ("SELECT_FACE_DIRECTION", "Select Face Direction", "Run select select face direction operator"),
    ("SELECT_SIMILAR_ELEMENT", "Select Similar Faces", "Run select select similar element operator"),
    ("SELECT_FACE_LOOP", "Select Face Loop", "Run select face loop operator"),
)

DOUBLE_CLICK_EDIT_CURVE_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked Points (Spline)", "Run select linked operator"),
    ("SELECT_SIMILAR_TYPE", "Select Similar Points by Type", "Run select similar operator"),
    ("SELECT_SIMILAR_RADIUS", "Select Similar Points by Radius", "Run select similar operator"),
    ("SELECT_SIMILAR_WEIGHT", "Select Similar Points by Weight", "Run select similar operator"),
    ("SELECT_SIMILAR_DIRECTION", "Select Similar Points by Direction", "Run select similar operator"),
)

DOUBLE_CLICK_EDIT_ARMATURE_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked Bones (Chain)", "Run select linked operator"),
    ("SELECT_SIMILAR_PREFIX", "Select Similar Bones by Prefix", "Run select similar operator"),
    ("SELECT_SIMILAR_SUFFIX", "Select Similar Bones by Suffix", "Run select similar operator"),
    ("SELECT_SIMILAR_COLOR", "Select Similar Bones by Color", "Run select similar operator"),
    ("SELECT_SIMILAR_COLLECTION", "Select Similar Bones by Collection", "Run select similar operator"),
    ("SELECT_PARENT_CHILD", "Select Parent/Child", "Run parent/child operator"),
)

DOUBLE_CLICK_EDIT_LATTICE_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_ALONG_AXIS", "Select Along Axis", "Run select along axis operator"),
)

DOUBLE_CLICK_EDIT_UV_VERTEX_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked", "Run select linked operator"),
)

DOUBLE_CLICK_EDIT_UV_EDGE_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked", "Run select linked operator"),
    ("SELECT_SIMILAR_LENGTH", "Select Similar Length", "Run select similar operator"),
    ("SELECT_SIMILAR_LENGTH_3D", "Select Similar Length 3D", "Run select similar operator"),
)

DOUBLE_CLICK_EDIT_UV_FACE_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked", "Run select linked operator"),
    ("SELECT_SIMILAR_AREA", "Select Similar Area", "Run select similar operator"),
    ("SELECT_SIMILAR_AREA_3D", "Select Similar Area 3D", "Run select similar operator"),
    ("SELECT_SIMILAR_MATERIAL", "Select Similar Material", "Run select similar operator"),
    ("SELECT_SIMILAR_OBJECT", "Select Similar Object", "Run select similar operator"),
    ("SELECT_SIMILAR_SIDES", "Select Similar Polygon Sides", "Run select similar operator"),
)

DOUBLE_CLICK_EDIT_UV_ISLAND_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_SIMILAR_ISLAND_SHAPE", "Select Similar Island Shape", "Run select similar island shape operator"),
)

DOUBLE_CLICK_POSE_ITEMS = (
    ("NOTHING", "Do Nothing", "Do nothing on double-click"),
    ("SELECT_LINKED", "Select Linked Bones (Chain)", "Run select linked operator"),
    ("SELECT_SIMILAR_COLOR", "Select Similar Bones by Color", "Run select similar operator"),
    ("SELECT_SIMILAR_COLLECTION", "Select Similar Bones by Collection", "Run select similar operator"),
    ("SELECT_PARENT_CHILD", "Select Parent/Child", "Run parent/child operator"),
)


def _toggle(mode: str, label: str) -> Toggle:
    description = f"Run a tool when an element is double-clicked in {label}"

    return Toggle(f"enable_double_click_{mode}_operator", "Double Click", description, True)


def _choice(attribute: str, label: str, element: str, items: tuple[tuple[str, str, str], ...], default: str) -> Choice:
    return Choice(attribute, label, f"The tool run when {element} is double-clicked", items, default)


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
