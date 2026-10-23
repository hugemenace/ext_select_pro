# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from math import radians

from ..predict.tokens import SELECTION, MESH, VERTICES, EDGES, FACES
from ..predict.operator_tables import (
    EDGE_BEVEL_ICON, EDGE_CREASE_ICON, EDGE_SEAM_ICON, EDGE_SHARP_ICON, ModePatch, PatchVersion, ModeOperators,
    make_operator_entry,
)


EDIT_MESH_OPERATORS: ModeOperators = {
    "SELECT_ALL": {
        "ALL": make_operator_entry(
            "mesh.select_all", "All", "OUTLINER_OB_POINTCLOUD", 0,
            params={"action": "SELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "NONE": make_operator_entry(
            "mesh.select_all", "None", "POINTCLOUD_DATA", 0,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[],
        ),
        "INVERT": make_operator_entry(
            "mesh.select_all", "Invert", "POINTCLOUD_POINT", 0,
            params={"action": "INVERT"}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "MIRROR": {
        "DEFAULT": make_operator_entry(
            "mesh.select_mirror", "Select Mirror", "MOD_MIRROR", 50,
            params={}, prediction_text=None,
        ),
        "X_AXIS": make_operator_entry(
            "mesh.select_mirror", "Select Mirror (X)", "MOD_MIRROR", 50,
            params={"axis": {"X"}}, prediction_text=None,
            match_tokens=[
                (SELECTION.SUBSET, VERTICES.TARGET_HAS_MIRROR_X), (SELECTION.SUBSET, EDGES.TARGET_HAS_MIRROR_X),
                (SELECTION.SUBSET, FACES.TARGET_HAS_MIRROR_X),
            ],
        ),
        "Y_AXIS": make_operator_entry(
            "mesh.select_mirror", "Select Mirror (Y)", "MOD_MIRROR", 50,
            params={"axis": {"Y"}}, prediction_text=None,
            match_tokens=[
                (SELECTION.SUBSET, VERTICES.TARGET_HAS_MIRROR_Y), (SELECTION.SUBSET, EDGES.TARGET_HAS_MIRROR_Y),
                (SELECTION.SUBSET, FACES.TARGET_HAS_MIRROR_Y),
            ],
        ),
        "Z_AXIS": make_operator_entry(
            "mesh.select_mirror", "Select Mirror (Z)", "MOD_MIRROR", 50,
            params={"axis": {"Z"}}, prediction_text=None,
            match_tokens=[
                (SELECTION.SUBSET, VERTICES.TARGET_HAS_MIRROR_Z), (SELECTION.SUBSET, EDGES.TARGET_HAS_MIRROR_Z),
                (SELECTION.SUBSET, FACES.TARGET_HAS_MIRROR_Z),
            ],
        ),
    },
    "RANDOM": {
        "DEFAULT": make_operator_entry(
            "mesh.select_random", "Select Random", "OPTIONS", 100,
            params={"action": "SELECT"}, prediction_text="Random",
            match_tokens=[
                (SELECTION.NONE, MESH.IS_VERTEX_MODE, MESH.HAS_MULTIPLE_VERTICES),
                (SELECTION.NONE, MESH.IS_EDGE_MODE, MESH.HAS_MULTIPLE_EDGES),
                (SELECTION.NONE, MESH.IS_FACE_MODE, MESH.HAS_MULTIPLE_FACES),
            ],
        ),
        "DESELECT": make_operator_entry(
            "mesh.select_random", "Random Deselect", "OPTIONS", 75,
            params={"action": "DESELECT"}, prediction_text=None,
            match_tokens=[
                (SELECTION.ALL, MESH.IS_VERTEX_MODE, MESH.HAS_MULTIPLE_VERTICES),
                (SELECTION.ALL, MESH.IS_EDGE_MODE, MESH.HAS_MULTIPLE_EDGES),
                (SELECTION.ALL, MESH.IS_FACE_MODE, MESH.HAS_MULTIPLE_FACES),
            ],
        ),
    },
    "CHECKER": {
        "DEFAULT": make_operator_entry(
            "mesh.select_nth", "Checker Deselect", "TEXTURE", 75,
            params={}, prediction_text=None,
            match_tokens=[
                VERTICES.SELECTION_HAS_CONNECTED_VERTICES, EDGES.SELECTION_HAS_CONNECTED_EDGES,
                FACES.SELECTION_HAS_CONNECTED_FACES,
            ],
        ),
    },
    "MORE": {
        "DEFAULT": make_operator_entry(
            "mesh.select_more", "More", "ADD", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "LESS": {
        "DEFAULT": make_operator_entry(
            "mesh.select_less", "Less", "REMOVE", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "ACTIVE": {
        "NEXT": make_operator_entry(
            "mesh.select_next_item", "Next Active", "FORWARD", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
        "PREVIOUS": make_operator_entry(
            "mesh.select_prev_item", "Next Previous", "BACK", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "SIMILAR": {
        "EDGE_BEVEL": make_operator_entry(
            "mesh.select_similar", "Bevel", EDGE_BEVEL_ICON, 50,
            params={"type": "EDGE_BEVEL"}, prediction_text="All Weighted",
            match_tokens=[EDGES.TARGET_HAS_BEVEL],
        ),
        "EDGE_CREASE": make_operator_entry(
            "mesh.select_similar", "Crease", EDGE_CREASE_ICON, 50,
            params={"type": "EDGE_CREASE"}, prediction_text="All Creased",
            match_tokens=[EDGES.TARGET_HAS_CREASE],
        ),
        "EDGE_DIRECTION": make_operator_entry(
            "mesh.select_similar", "Direction", "ORIENTATION_GLOBAL", 50,
            params={"type": "EDGE_DIR"}, prediction_text=None,
            match_tokens=[],
        ),
        "EDGE_FACE_ANGLE": make_operator_entry(
            "mesh.select_similar", "Face Angles", "DRIVER_ROTATIONAL_DIFFERENCE", 50,
            params={"type": "EDGE_FACE_ANGLE"}, prediction_text=None,
            match_tokens=[],
        ),
        "EDGE_FREESTYLE": make_operator_entry(
            "mesh.select_similar", "Freestyle Edge Marks", "META_CUBE", 50,
            params={"type": "EDGE_FREESTYLE"}, prediction_text=None,
            match_tokens=[],
        ),
        "EDGE_LENGTH": make_operator_entry(
            "mesh.select_similar", "Length", "DRIVER_DISTANCE", 50,
            params={"type": "EDGE_LENGTH"}, prediction_text=None,
            match_tokens=[],
        ),
        "EDGE_SEAM": make_operator_entry(
            "mesh.select_similar", "Seam", EDGE_SEAM_ICON, 50,
            params={"type": "EDGE_SEAM"}, prediction_text="All Seams",
            match_tokens=[EDGES.TARGET_HAS_SEAM],
        ),
        "EDGE_SHARP": make_operator_entry(
            "mesh.select_similar", "Sharp", EDGE_SHARP_ICON, 50,
            params={"type": "EDGE_SHARP"}, prediction_text="All Sharps",
            match_tokens=[EDGES.TARGET_HAS_SHARP],
        ),
        "FACE_AREA": make_operator_entry(
            "mesh.select_similar", "Area", "FULLSCREEN_ENTER", 50,
            params={"type": "FACE_AREA", "threshold": 0.0001}, prediction_text="Similar Area",
            match_tokens=[],
        ),
        "FACE_COPLANAR": make_operator_entry(
            "mesh.select_similar", "Coplanar", "VIEW_PERSPECTIVE", 50,
            params={"type": "FACE_COPLANAR"}, prediction_text=None,
            match_tokens=[],
        ),
        "FACE_FLAT_SMOOTH": make_operator_entry(
            "mesh.select_similar", "Flat/Smooth", "MOD_SMOOTH", 50,
            params={"type": "FACE_SMOOTH"}, prediction_text=None,
            match_tokens=[],
        ),
        "FACE_FREESTYLE": make_operator_entry(
            "mesh.select_similar", "Freestyle Face Marks", "META_PLANE", 50,
            params={"type": "FACE_FREESTYLE"}, prediction_text=None,
            match_tokens=[],
        ),
        "FACE_MATERIAL": make_operator_entry(
            "mesh.select_similar", "Material", "UV_DATA", 50,
            params={"type": "FACE_MATERIAL"}, prediction_text=None,
            match_tokens=[],
        ),
        "FACE_NORMAL": make_operator_entry(
            "mesh.select_similar", "Normal", "NORMALS_FACE", 50,
            params={"type": "FACE_NORMAL"}, prediction_text="Face Normal",
            match_tokens=[],
        ),
        "FACE_PERIMETER": make_operator_entry(
            "mesh.select_similar", "Perimeter", "MOD_SOLIDIFY", 50,
            params={"type": "FACE_PERIMETER"}, prediction_text=None,
            match_tokens=[],
        ),
        "FACE_POLYGON_SIDES": make_operator_entry(
            "mesh.select_similar", "Polygon Sides", "AREA_SWAP", 50,
            params={"type": "FACE_SIDES"}, prediction_text=None,
            match_tokens=[],
        ),
        "FACE_REGIONS": make_operator_entry(
            "mesh.select_similar_region", "Face Regions", "CON_SAMEVOL", 50,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
        "FACES_AROUND_EDGE": make_operator_entry(
            "mesh.select_similar", "Amount of Faces Around an Edge", "UV_EDGESEL", 50,
            params={"type": "EDGE_FACES"}, prediction_text=None,
            match_tokens=[],
        ),
        "VERTEX_ADJACENT_FACES": make_operator_entry(
            "mesh.select_similar", "Amount of Adjacent Faces", "UV_VERTEXSEL", 50,
            params={"type": "VERT_FACES"}, prediction_text=None,
            match_tokens=[],
        ),
        "VERTEX_CONNECTING_EDGES": make_operator_entry(
            "mesh.select_similar", "Amount of Connecting Edges", "MOD_PARTICLES", 50,
            params={"type": "VERT_EDGES"}, prediction_text=None,
            match_tokens=[],
        ),
        "VERTEX_CREASE": make_operator_entry(
            "mesh.select_similar", "Vertex Crease", "MOD_NORMALEDIT", 50,
            params={"type": "VERT_CREASE"}, prediction_text=None,
            match_tokens=[],
        ),
        "VERTEX_GROUPS": make_operator_entry(
            "mesh.select_similar", "Vertex Groups", "GROUP_VERTEX", 50,
            params={"type": "VERT_GROUPS"}, prediction_text="Shared Vertex Groups",
            match_tokens=[VERTICES.TARGET_IN_VERTEX_GROUP],
        ),
        "VERTEX_NORMAL": make_operator_entry(
            "mesh.select_similar", "Normal", "NORMALS_VERTEX", 50,
            params={"type": "VERT_NORMAL"}, prediction_text="Vertex Normal",
            match_tokens=[],
        ),
    },
    "TRAIT": {
        "FACES_BY_SIDES": make_operator_entry(
            "mesh.select_face_by_sides", "Faces by Sides", "MOD_TRIANGULATE", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
        "TRIANGLES": make_operator_entry(
            "mesh.select_face_by_sides", "All Triangles", "MARKER", 50,
            params={"number": 3, "type": "EQUAL"}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, FACES.TARGET_IS_TRIANGLE), (SELECTION.NONE, MESH.HAS_TRIANGLES)],
        ),
        "QUADS": make_operator_entry(
            "mesh.select_face_by_sides", "All Quads", "KEYFRAME", 25,
            params={"number": 4, "type": "EQUAL"}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, FACES.TARGET_IS_QUAD), (SELECTION.NONE, MESH.HAS_QUADS)],
        ),
        "NGONS": make_operator_entry(
            "mesh.select_face_by_sides", "All Ngons", "SOLO_OFF", 50,
            params={"number": 4, "type": "GREATER"}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, FACES.TARGET_IS_NGON), (SELECTION.NONE, MESH.HAS_NGONS)],
        ),
        "INTERIOR_FACES": make_operator_entry(
            "mesh.select_interior_faces", "Interior Faces", "MOD_OPACITY", 100,
            params={}, prediction_text=None,
            match_tokens=[(SELECTION.NONE, MESH.HAS_INTERIOR_FACES)],
        ),
        "LOOSE": make_operator_entry(
            "mesh.select_loose", "Loose Geometry", "TRASH", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
        "LOOSE_VERTICES": make_operator_entry(
            "mesh.select_loose", "Loose Vertices", "TRASH", 100,
            params={}, prediction_text=None,
            match_tokens=[(SELECTION.NONE, MESH.HAS_LOOSE_VERTICES)],
        ),
        "LOOSE_EDGES": make_operator_entry(
            "mesh.select_loose", "Loose Edges", "TRASH", 100,
            params={}, prediction_text=None,
            match_tokens=[(SELECTION.NONE, MESH.HAS_LOOSE_EDGES)],
        ),
        "LOOSE_FACES": make_operator_entry(
            "mesh.select_loose", "Loose Faces", "TRASH", 100,
            params={}, prediction_text=None,
            match_tokens=[(SELECTION.NONE, MESH.HAS_LOOSE_FACES)],
        ),
        "NON_MANIFOLD": make_operator_entry(
            "mesh.select_non_manifold", "Non Manifold", "RESTRICT_INSTANCED_ON", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
        "NAKED_EDGES": make_operator_entry(
            "mesh.select_non_manifold", "All Naked Edges", "RESTRICT_INSTANCED_ON", 50,
            params={
                "extend": False, "use_wire": False, "use_boundary": True, "use_multi_face": False,
                "use_non_contiguous": False, "use_verts": False,
            },
            prediction_text=None,
            match_tokens=[(SELECTION.NONE, MESH.HAS_NAKED_EDGES)],
        ),
        "POLES_BY_COUNT": make_operator_entry(
            "mesh.select_by_pole_count", "Poles by Count", "PARTICLE_DATA", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
        "UNGROUPED_VERTICES": make_operator_entry(
            "mesh.select_ungrouped", "Ungrouped Vertices", "STICKY_UVS_DISABLE", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "LINKED": {
        "DEFAULT": make_operator_entry(
            "mesh.select_linked", "Linked", "LINKED", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
        "EDGE_FACELESS": make_operator_entry(
            "mesh.select_linked", "Linked Edges", "LINKED", 100,
            params={}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, EDGES.TARGET_IS_FACELESS_EDGE)],
        ),
        "FLAT_FACES": make_operator_entry(
            "mesh.faces_select_linked_flat", "Linked Flat Faces", "FACESEL", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
        "SHORTEST_PATH": make_operator_entry(
            "mesh.shortest_path_select", "Shortest Path", "TRACKING_FORWARDS_SINGLE", 100,
            params={"edge_mode": "SELECT", "use_fill": False, "use_face_step": False}, prediction_text=None,
            match_tokens=[(SELECTION.MULTIPLE, SELECTION.ISOLATED_TARGET)],
        ),
        "EDGE_STRIP": make_operator_entry(
            "mesh.shortest_path_select", "Edge Strip", "MOD_INSTANCE", 100,
            params={"edge_mode": "SELECT", "use_fill": False, "use_face_step": True}, prediction_text=None,
            match_tokens=[(MESH.IS_EDGE_MODE, SELECTION.MULTIPLE, SELECTION.ISOLATED_TARGET)],
        ),
        "UV_ISLAND": make_operator_entry(
            "mesh.select_linked", "UV Island", "UV_DATA", 100,
            params={"delimit": {"SEAM"}}, prediction_text=None,
            match_tokens=[(MESH.IS_FACE_MODE, SELECTION.SUBSET, MESH.HAS_EDGE_SEAMS)],
            prediction_invoke=True,
        ),
    },
    "LOOPS": {
        "BOUNDARY": make_operator_entry(
            "mesh.region_to_loop", "Select Boundary Loop", "KEY_WINDOWS_FILLED", 200,
            params={}, prediction_text="Boundary Loop",
            match_tokens=[(SELECTION.SUBSET, MESH.HAS_SELECTED_FACES)],
        ),
        "EDGE_LOOPS": make_operator_entry(
            "mesh.loop_multi_select", "Edge Loops", "IPO_EASE_IN_OUT", 100,
            params={"ring": False}, prediction_text=None,
            match_tokens=[(MESH.IS_EDGE_MODE, EDGES.TARGET_INSIDE_QUAD_EDGE_LOOP)],
        ),
        "EDGE_RINGS": make_operator_entry(
            "mesh.loop_multi_select", "Edge Rings", "MOD_INSTANCE", 100,
            params={"ring": True}, prediction_text=None,
            match_tokens=[(MESH.IS_EDGE_MODE, EDGES.TARGET_INSIDE_EDGE_RING)],
        ),
        "INNER_REGION": make_operator_entry(
            "mesh.loop_to_region", "Select Loop Inner-Region", "KEY_WINDOWS", 200,
            params={}, prediction_text="Loop Inner-Region",
            match_tokens=[EDGES.SELECTION_HAS_EDGE_LOOPS],
        ),
    },
    "SHARP_EDGES": {
        "DEFAULT": make_operator_entry(
            "mesh.edges_select_sharp", "Sharp Edges", "LINCURVE", 75,
            params={}, prediction_text="All Sharp Edges",
            match_tokens=[(MESH.IS_EDGE_MODE, SELECTION.NONE), (EDGES.TARGET_IS_FAUX_SHARP_EDGE, SELECTION.SUBSET)],
        ),
    },
    "SIDE_OF_ACTIVE": {
        "DEFAULT": make_operator_entry(
            "mesh.select_axis", "Side of Active", "EMPTY_ARROWS", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "ATTRIBUTE": {
        "DEFAULT": make_operator_entry(
            "mesh.select_by_attribute", "By Attribute", "SORTBYEXT", 100,
            params={}, prediction_text=None,
            match_tokens=[],
        ),
    },
    "SP_EDGE_BOUNDARY": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_edge_boundary", "Boundary", "SNAP_VOLUME", 150,
            params={}, prediction_text="Edge Boundary",
            match_tokens=[
                (EDGES.TARGET_IS_FACELESS_EDGE, SELECTION.SUBSET), (EDGES.TARGET_IS_NAKED_EDGE, SELECTION.SUBSET),
                (EDGES.TARGET_IS_BOUNDARY_EDGE, SELECTION.SUBSET),
            ],
            invoke=True, prediction_invoke=True,
        ),
    },
    "SP_EDGE_CONTIGUOUS_PATH": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_contiguous_edge_path", "Contiguous Path", "ANIM", 150,
            params={}, prediction_text=None,
            match_tokens=[],
            prediction_invoke=True, pie_menu_option=False,
        ),
        "IGNORE_MARKS": make_operator_entry(
            "mesh.select_pro_select_contiguous_edge_path", "Contiguous Path", "ANIM", 150,
            params={"ignore_marks": True, "boundary_angle": radians(180)}, prediction_text=None,
            match_tokens=[(MESH.IS_EDGE_MODE, SELECTION.SUBSET)],
            prediction_invoke=True,
        ),
        "USE_MARKS": make_operator_entry(
            "mesh.select_pro_select_contiguous_edge_path", "Bounded Path", "ANIM", 150,
            params={"ignore_marks": False, "boundary_angle": radians(180)}, prediction_text=None,
            match_tokens=[(MESH.IS_EDGE_MODE, MESH.HAS_EDGE_MARKS, SELECTION.SUBSET)],
            prediction_invoke=True,
        ),
    },
    "SP_EDGE_CONNECTED_SIMILAR": {
        "BEVEL": make_operator_entry(
            "mesh.select_pro_select_connected_similar_edges", "Bevel", EDGE_BEVEL_ICON, 150,
            params={"property_type": "BEVEL", "auto_detect": False}, prediction_text="Bevel (Connected)",
            match_tokens=[EDGES.TARGET_HAS_BEVEL],
            prediction_invoke=True,
        ),
        "CREASE": make_operator_entry(
            "mesh.select_pro_select_connected_similar_edges", "Crease", EDGE_CREASE_ICON, 150,
            params={"property_type": "CREASE", "auto_detect": False}, prediction_text="Crease (Connected)",
            match_tokens=[EDGES.TARGET_HAS_CREASE],
            prediction_invoke=True,
        ),
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_connected_similar_edges", "Similar", "EDGESEL", 150,
            params={}, prediction_text=None,
            match_tokens=[],
            prediction_invoke=True,
        ),
        "SEAM": make_operator_entry(
            "mesh.select_pro_select_connected_similar_edges", "Seam", EDGE_SEAM_ICON, 150,
            params={"property_type": "SEAM", "auto_detect": False}, prediction_text="Seam (Connected)",
            match_tokens=[EDGES.TARGET_HAS_SEAM],
            prediction_invoke=True,
        ),
        "SHARP": make_operator_entry(
            "mesh.select_pro_select_connected_similar_edges", "Sharp", EDGE_SHARP_ICON, 150,
            params={"property_type": "SHARP", "auto_detect": False}, prediction_text="Sharp (Connected)",
            match_tokens=[EDGES.TARGET_HAS_SHARP],
            prediction_invoke=True,
        ),
    },
    "SP_FACE_SURFACE": {
        "PREDICTIVE": make_operator_entry(
            "mesh.select_pro_select_face_surface", "Surface (Predictive)", "GP_SELECT_STROKES", 160,
            params={"use_prediction": True}, prediction_text=None,
            match_tokens=[(MESH.IS_FACE_MODE, SELECTION.SUBSET)],
            prediction_invoke=True,
        ),
        "BOUNDED": make_operator_entry(
            "mesh.select_pro_select_face_surface", "Surface (Bounded)", "GP_SELECT_BETWEEN_STROKES", 160,
            params={"use_prediction": False}, prediction_text=None,
            match_tokens=[(MESH.IS_FACE_MODE, MESH.HAS_EDGE_MARKS)],
            prediction_invoke=True,
        ),
    },
    "SP_FACE_SIMILAR_ISLANDS": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_similar_face_islands", "Islands", "MOD_EXPLODE", 150,
            params={"only_exact_islands": False}, prediction_text="Similar Islands",
            match_tokens=[(SELECTION.SUBSET, FACES.SELECTION_HAS_FACE_ISLANDS)],
            prediction_invoke=True,
        ),
        "EXACT": make_operator_entry(
            "mesh.select_pro_select_similar_face_islands", "Island", "MOD_EXPLODE", 150,
            params={"only_exact_islands": True}, prediction_text="Linked Island",
            match_tokens=[(SELECTION.SUBSET, FACES.SELECTION_HAS_FACE_ISLANDS)],
            prediction_invoke=True,
        ),
    },
    "SP_VERTEX_PROXIMITY": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_vertices_by_proximity", "Proximity", "PHYSICS", 100,
            params={}, prediction_text=None,
            match_tokens=[],
            invoke=True,
        ),
        "CONNECTED": make_operator_entry(
            "mesh.select_pro_select_vertices_by_proximity", "By Proximity (Connected)", "PHYSICS", 150,
            params={"connected_only": True}, prediction_text=None,
            match_tokens=[(MESH.IS_VERTEX_MODE, SELECTION.ISOLATED_TARGET)],
            invoke=True, prediction_invoke=True,
        ),
        "ALL": make_operator_entry(
            "mesh.select_pro_select_vertices_by_proximity", "By Proximity (All)", "PHYSICS", 150,
            params={"connected_only": False}, prediction_text=None,
            match_tokens=[(MESH.IS_VERTEX_MODE, SELECTION.ISOLATED_TARGET)],
            invoke=True, prediction_invoke=True,
        ),
    },
    "SP_FACE_SIMILAR_DIRECTION": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_similar_face_direction", "Direction", "ORIENTATION_NORMAL", 100,
            params={
                "angle_tolerance": radians(5), "connected_only": False, "mirror_x": False, "mirror_y": False,
                "mirror_z": False,
            },
            prediction_text="Similar Direction",
            match_tokens=[(MESH.IS_FACE_MODE, SELECTION.SUBSET)],
            prediction_invoke=True,
        ),
    },
    "SP_GROW_SHRINK": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_grow_shrink", "Grow/Shrink", "SELECT_INTERSECT", 90,
            params={"face_step": True, "avoid_empty_selection": True}, prediction_text=None,
            match_tokens=[
                (SELECTION.SUBSET, VERTICES.TARGET_IS_MANIFOLD_VERTEX), (SELECTION.SUBSET, EDGES.TARGET_IS_SHARED_EDGE),
                (SELECTION.SUBSET, MESH.IS_FACE_MODE),
            ],
            invoke=True, prediction_invoke=True,
        ),
        "EDGE_NAKED_FACELESS": make_operator_entry(
            "mesh.select_pro_select_grow_shrink", "Grow/Shrink", "SELECT_INTERSECT", 90,
            params={"face_step": False, "avoid_empty_selection": True}, prediction_text=None,
            match_tokens=[
                (SELECTION.SUBSET, EDGES.TARGET_IS_NAKED_EDGE), (SELECTION.SUBSET, EDGES.TARGET_IS_FACELESS_EDGE),
            ],
            invoke=True, prediction_invoke=True, pie_menu_option=False,
        ),
        "VERTEX_NAKED": make_operator_entry(
            "mesh.select_pro_select_grow_shrink", "Grow/Shrink", "SELECT_INTERSECT", 90,
            params={"face_step": False, "avoid_empty_selection": True}, prediction_text=None,
            match_tokens=[
                (SELECTION.SUBSET, VERTICES.TARGET_IS_NAKED_VERTEX), (SELECTION.SUBSET, VERTICES.TARGET_HAS_WIRE_EDGES),
            ],
            invoke=True, prediction_invoke=True, pie_menu_option=False,
        ),
    },
    "SP_SIMILAR_ELEMENT": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_similar_element", "Similar Element", "ZOOM_SELECTED", 100,
            params={"tolerance": 0.001, "check_connected": 2}, prediction_text=None,
            match_tokens=[],
            invoke=True, prediction_invoke=True,
        ),
        "VERTICES": make_operator_entry(
            "mesh.select_pro_select_similar_element", "Similar Vertices", "VERTEXSEL", 150,
            params={"tolerance": 0.001, "check_connected": 2}, prediction_text=None,
            match_tokens=[[MESH.IS_VERTEX_MODE, SELECTION.SINGLE]],
            invoke=True, prediction_invoke=True, pie_menu_option=False,
        ),
        "EDGES": make_operator_entry(
            "mesh.select_pro_select_similar_element", "Similar Edges", "EDGESEL", 150,
            params={"tolerance": 0.001, "check_connected": 2}, prediction_text=None,
            match_tokens=[[MESH.IS_EDGE_MODE, SELECTION.SINGLE]],
            invoke=True, prediction_invoke=True, pie_menu_option=False,
        ),
        "FACES": make_operator_entry(
            "mesh.select_pro_select_similar_element", "Similar Faces", "FACESEL", 150,
            params={"tolerance": 0.001, "check_connected": 2}, prediction_text=None,
            match_tokens=[[MESH.IS_FACE_MODE, SELECTION.SINGLE]],
            invoke=True, prediction_invoke=True, pie_menu_option=False,
        ),
        "VERTEX_PATCH": make_operator_entry(
            "mesh.select_pro_select_similar_element", "Similar Vertex Patches", "VERTEXSEL", 200,
            params={"tolerance": 0.001, "check_connected": 2}, prediction_text=None,
            match_tokens=[[MESH.IS_VERTEX_MODE, SELECTION.SUBSET, SELECTION.MULTIPLE]],
            invoke=True, prediction_invoke=True, pie_menu_option=False,
        ),
        "EDGE_PATCH": make_operator_entry(
            "mesh.select_pro_select_similar_element", "Similar Edge Patches", "EDGESEL", 200,
            params={"tolerance": 0.001, "check_connected": 2}, prediction_text=None,
            match_tokens=[[MESH.IS_EDGE_MODE, SELECTION.SUBSET, SELECTION.MULTIPLE]],
            invoke=True, prediction_invoke=True, pie_menu_option=False,
        ),
        "FACE_PATCH": make_operator_entry(
            "mesh.select_pro_select_similar_element", "Similar Face Patches", "FACESEL", 200,
            params={"tolerance": 0.001, "check_connected": 2}, prediction_text=None,
            match_tokens=[[MESH.IS_FACE_MODE, SELECTION.SUBSET, SELECTION.MULTIPLE]],
            invoke=True, prediction_invoke=True, pie_menu_option=False,
        ),
    },
    "SP_SIMILAR_QUAD_EDGE_LOOPS": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_similar_quad_loops", "Similar Edge Loops", "IPO_EASE_IN_OUT", 250,
            params={
                "angle_tolerance": radians(25), "shape_tolerance": 5.0, "use_signed_angle": False,
                "match_edge_count": False,
            },
            prediction_text=None,
            match_tokens=[(MESH.IS_EDGE_MODE, EDGES.SELECTION_IS_QUAD_EDGE_LOOPS)],
            invoke=True, prediction_invoke=True,
        ),
    },
    "SP_FLOOD_FILL": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_flood_fill", "Flood Fill", "IMAGE", 150,
            params={}, prediction_text=None,
            match_tokens=[(SELECTION.MULTIPLE, SELECTION.ISOLATED_TARGET)],
        ),
    },
    "SP_ELEMENT_PATTERN": {
        "DEFAULT": make_operator_entry(
            "mesh.select_pro_select_element_pattern", "Element Pattern", "MOD_ARRAY", 150,
            params={}, prediction_text=None,
            match_tokens=[(SELECTION.SUBSET, SELECTION.MULTIPLE)],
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

EDIT_MESH_PATCHES: dict[PatchVersion, ModePatch] = {
    4: {
        "SIMILAR": {
            "EDGE_BEVEL": {"icon": "EDGESEL"},
            "EDGE_CREASE": {"icon": "EDGESEL"},
            "EDGE_SEAM": {"icon": "EDGESEL"},
            "EDGE_SHARP": {"icon": "EDGESEL"},
            "FACE_POLYGON_SIDES": {"icon": "MOD_ARRAY"},
        },
        "SP_EDGE_CONNECTED_SIMILAR": {
            "BEVEL": {"icon": "EDGESEL"},
            "CREASE": {"icon": "EDGESEL"},
            "SEAM": {"icon": "EDGESEL"},
            "SHARP": {"icon": "EDGESEL"},
        },
    },
    (5, 1): {
        "LOOPS": {
            "EDGE_LOOPS": {
                "operator": "mesh.select_edge_loop_multi",
                "params": {},
            },
            "EDGE_RINGS": {
                "operator": "mesh.select_edge_ring_multi",
                "params": {},
            },
        },
    },
}
