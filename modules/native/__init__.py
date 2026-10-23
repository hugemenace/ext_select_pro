# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from pathlib import Path
from typing import TYPE_CHECKING

from ...common.native import load_into, binary_path


# `register()` adds the native module's exports to this module's globals.
# These declarations give them types and have no runtime definition.
if TYPE_CHECKING:
    from typing import Any
    from collections.abc import Sequence

    def version() -> str: ...

    class ContiguousEdgeMesh:
        def __init__(
            self,
            vert_positions: Sequence[Sequence[float]],
            edge_verts: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            face_normals: Sequence[Sequence[float]],
            face_edges: Sequence[Sequence[int]],
            vert_edges: Sequence[Sequence[int]],
            vert_faces: Sequence[Sequence[int]],
            edge_has_marks: Sequence[bool],
            edge_hidden: Sequence[bool],
        ) -> None: ...

        def find_paths(
            self, base_edge_indices: Sequence[int], boundary_angle: float, ignore_marks: bool,
        ) -> list[int]: ...

    class MeshTopology:
        VERTICES: int
        EDGES: int
        FACES: int

        def __init__(
            self,
            vert_edges: Sequence[Sequence[int]],
            vert_faces: Sequence[Sequence[int]],
            edge_verts: Sequence[Sequence[int]],
            face_edges: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            face_verts: Sequence[Sequence[int]],
            vert_hidden: Sequence[bool],
            edge_hidden: Sequence[bool],
            face_hidden: Sequence[bool],
        ) -> None: ...

        # Selected indices, frontier indices, steps taken.
        def compute(
            self,
            selected_indices: Sequence[int],
            frontier_indices: Sequence[int],
            steps: int,
            growing: bool,
            face_step: bool,
            avoid_empty_selection: bool,
            mode: int,
            visual_mode: int,
        ) -> tuple[list[int], list[int], int]: ...

    class FaceIslands:
        def __init__(
            self,
            face_edges: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            face_verts: Sequence[Sequence[int]],
            vert_positions: Sequence[Sequence[float]],
            face_hidden: Sequence[bool],
            vert_hidden: Sequence[bool],
            edge_hidden: Sequence[bool],
        ) -> None: ...

        def find_matching(
            self,
            seed_face_indices: Sequence[int],
            only_exact_islands: bool,
            volume_similarity: float,
            max_volume_factor: int,
            complexity_similarity: float,
        ) -> tuple[list[int], list[int], list[int]]: ...

    class FaceSimilarElement:
        def __init__(
            self,
            vert_positions: Sequence[Sequence[float]],
            face_verts: Sequence[Sequence[int]],
            face_edges: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            face_normals: Sequence[Sequence[float]],
            face_hidden: Sequence[bool],
        ) -> None: ...

        def compute(
            self, seed_index: int, tolerance: float, check_connected: int, use_orientation: bool
        ) -> list[int]: ...

        def compute_patch(
            self, seed_indices: Sequence[int], tolerance: float, check_connected: int, use_orientation: bool
        ) -> tuple[list[int], bool] | None: ...

    class EdgeSimilarElement:
        def __init__(
            self,
            vert_positions: Sequence[Sequence[float]],
            edge_verts: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            vert_edges: Sequence[Sequence[int]],
            edge_dihedrals: Sequence[float],
            face_normals: Sequence[Sequence[float]],
            edge_hidden: Sequence[bool],
        ) -> None: ...

        def compute(
            self, seed_index: int, tolerance: float, check_connected: int, use_orientation: bool
        ) -> list[int]: ...

        def compute_patch(
            self, seed_indices: Sequence[int], tolerance: float, check_connected: int, use_orientation: bool
        ) -> tuple[list[int], bool] | None: ...

    class FaceSurface:
        def __init__(
            self,
            face_edges: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            face_normals: Sequence[Sequence[float]],
            face_areas: Sequence[float],
            face_perimeters: Sequence[float],
            face_average_corner_angles: Sequence[float],
            edge_flags: Sequence[int],
            face_hidden: Sequence[bool],
        ) -> None: ...

        def flood_fill_boundary(self, seed_faces: Sequence[int], boundary_flags: int) -> list[int]: ...

        def flood_fill_predictive(
            self,
            seed_faces: Sequence[int],
            angle_threshold: float,
            area_range: float,
            perimeter_range: float,
            corner_angle_threshold: float,
        ) -> list[int]: ...

        def fill_gaps(self, selected_faces: Sequence[int], angle_threshold: float) -> list[int]: ...

    class VertexProximity:
        def __init__(
            self,
            vert_coords: Sequence[Sequence[float]],
            vert_neighbors: Sequence[Sequence[int]],
            vert_hidden: Sequence[bool],
        ) -> None: ...

        def compute(
            self,
            base_indices: Sequence[int],
            base_coords: Sequence[Sequence[float]],
            radius: float,
            connected_only: bool,
        ) -> list[int]: ...

    class FaceDirection:
        def __init__(
            self,
            face_normals: Sequence[Sequence[float]],
            face_edges: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            face_hidden: Sequence[bool],
        ) -> None: ...

        def compute(
            self,
            seed_indices: Sequence[int],
            angle_tolerance: float,
            mirror_x: bool,
            mirror_y: bool,
            mirror_z: bool,
            connected_only: bool,
        ) -> list[int]: ...

    class VertexSimilarElement:
        def __init__(
            self,
            vert_positions: Sequence[Sequence[float]],
            vert_normals: Sequence[Sequence[float]],
            vert_edges: Sequence[Sequence[int]],
            edge_verts: Sequence[Sequence[int]],
            edge_dihedrals: Sequence[float],
            face_verts: Sequence[Sequence[int]],
            face_normals: Sequence[Sequence[float]],
            vert_faces: Sequence[Sequence[int]],
            vert_hidden: Sequence[bool],
        ) -> None: ...

        def compute(
            self, seed_index: int, tolerance: float, check_connected: int, use_orientation: bool
        ) -> list[int]: ...

        def compute_patch(
            self, seed_indices: Sequence[int], tolerance: float, check_connected: int, use_orientation: bool
        ) -> tuple[list[int], bool] | None: ...

    class UvIslandShape:
        def __init__(
            self,
            loop_verts: Sequence[int],
            loop_uvs: Sequence[Sequence[float]],
            face_loop_offsets: Sequence[int],
        ) -> None: ...

        def compute(
            self,
            seed_faces: Sequence[int],
            tolerance: float,
            use_scale: bool,
            outline_only: bool,
            include_mirrored: bool,
        ) -> list[int]: ...

    class EdgeSimilarQuadLoops:
        def __init__(
            self,
            vert_positions: Sequence[Sequence[float]],
            edge_verts: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            vert_edges: Sequence[Sequence[int]],
            edge_angles: Sequence[float],
            edge_hidden: Sequence[bool],
        ) -> None: ...

        def compute(
            self,
            selected_edges: Sequence[int],
            angle_tolerance: float,
            shape_tolerance: float,
            use_signed_angle: bool,
            match_edge_count: bool,
        ) -> list[int] | None: ...

    class ElementPattern:
        @staticmethod
        def from_vertices(
            vert_positions: Sequence[Sequence[float]],
            vert_normals: Sequence[Sequence[float]],
            vert_edges: Sequence[Sequence[int]],
            edge_verts: Sequence[Sequence[int]],
            vert_face_counts: Sequence[int],
            vert_corners: Sequence[Sequence[Sequence[int]]],
            vert_hidden: Sequence[bool],
            edge_hidden: Sequence[bool],
            use_edges: bool,
        ) -> "ElementPattern": ...

        @staticmethod
        def from_faces(
            vert_positions: Sequence[Sequence[float]],
            edge_verts: Sequence[Sequence[int]],
            edge_faces: Sequence[Sequence[int]],
            face_edges: Sequence[Sequence[int]],
            face_normals: Sequence[Sequence[float]],
            face_hidden: Sequence[bool],
        ) -> "ElementPattern": ...

        def compute(self, selected: Sequence[int], order: Sequence[int]) -> list[tuple[int, int]]: ...

    def strip_common_affixes(name: str) -> str: ...

    def levenshtein_distance(first: str, second: str) -> int: ...

    # Array arguments are NumPy arrays of the dtype named in the Rust signature.
    class ObjectAnalyser:
        FLAG_SELECTED: int

        def set_objects(
            self,
            names: list[str],
            types: list[str],
            flags: Any,
            dimensions_x: Any,
            dimensions_y: Any,
            dimensions_z: Any,
            has_materials: Any,
            has_modifiers: Any,
        ) -> None: ...

        def set_scene(self, has_active_camera: bool) -> None: ...
        def set_active_index(self, index: int) -> None: ...

        def set_active_data(
            self,
            light_type: str,
            has_materials: bool,
            data_users: int,
            dimension_x: float,
            dimension_y: float,
            dimension_z: float,
        ) -> None: ...

        def set_active_hierarchy(
            self,
            children: int,
            children_have_children: bool,
            has_parent: bool,
            parent_has_parent: bool,
            sibling_count: int,
        ) -> None: ...

        def set_active_location(self, x: float, y: float, z: float) -> None: ...
        def set_active_rotation(self, mode: str, w: float, x: float, y: float, z: float) -> None: ...
        def set_active_scale(self, x: float, y: float, z: float) -> None: ...
        def set_active_collection(self, in_collection: bool) -> None: ...
        def set_active_constraints(self, keys: list[str]) -> None: ...
        def set_active_modifiers(self, keys: list[str]) -> None: ...
        def analyse(self) -> list[str]: ...

    class EditMeshAnalyser:
        MODE_VERTEX: int
        MODE_EDGE: int
        MODE_FACE: int

        def set_verts(self, co: Any, select: Any) -> None: ...
        def set_edges(self, verts: Any, select: Any, seam: Any, sharp: Any, crease: Any, bevel: Any) -> None: ...

        def set_faces(
            self,
            select: Any,
            normals: Any,
            loop_offsets: Any,
            loop_edge_indices: Any,
            loop_vert_indices: Any,
        ) -> None: ...

        def set_active(self, vert_index: int, edge_index: int, face_index: int, vert_in_vertex_group: int) -> None: ...
        def set_mode(self, flags: int) -> None: ...
        def analyse(self) -> list[str]: ...

    class EditCurveAnalyser:
        def set_spline_types(self, types: list[str]) -> None: ...

        def set_bezier(
            self, control_point_selection: Any, left_handle_selection: Any, right_handle_selection: Any,
            handle_encodings: Any,
        ) -> None: ...

        def set_nurb_poly(self, select: Any) -> None: ...
        def set_point_properties(self, radii: Any, weights: Any, tilts: Any) -> None: ...
        def set_spline_points(self, point_counts: list[int], cyclic: list[bool]) -> None: ...
        def set_point_geometry(self, positions: Any, left_handles: Any, right_handles: Any) -> None: ...
        def set_point_states(self, hidden: Any, reference_selected: Any, selected: Any) -> None: ...
        def set_object_matrix(self, matrix: Sequence[Sequence[float]]) -> None: ...
        def analyse(self) -> list[str]: ...

    class EditArmatureAnalyser:
        def set_bones(
            self,
            names: list[str],
            select: Any,
            lengths: Any,
            parent_indices: Any,
            child_count: Any,
            colors: list[str],
            shape_ids: list[str],
            collection_keys: list[str],
        ) -> None: ...

        def analyse(self) -> list[str]: ...

    class PoseArmatureAnalyser:
        def set_bones(
            self,
            names: list[str],
            select: Any,
            lengths: Any,
            parent_indices: Any,
            child_count: Any,
            colors: list[str],
            shape_ids: list[str],
            collection_keys: list[str],
        ) -> None: ...

        def set_active_pose(
            self,
            rotation_mode: str,
            rotation_w: float,
            rotation_x: float,
            rotation_y: float,
            rotation_z: float,
            scale_x: float,
            scale_y: float,
            scale_z: float,
        ) -> None: ...

        def analyse(self) -> list[str]: ...

    class EditLatticeAnalyser:
        def set_points(self, select: Any) -> None: ...
        def set_dimensions(self, u: int, v: int, w: int) -> None: ...
        def analyse(self) -> list[str]: ...

    class EditUvAnalyser:
        MODE_VERTEX: int
        MODE_EDGE: int
        MODE_FACE: int
        MODE_ISLAND: int
        MODE_SYNC: int

        def set_loops(
            self,
            vert_indices: Any,
            edge_indices: Any,
            uvs: Any,
            positions: Any,
            vert_select: Any,
            edge_select: Any,
            pins: Any,
        ) -> None: ...

        def set_faces(self, select: Any, loop_offsets: Any) -> None: ...
        def set_mode(self, flags: int) -> None: ...
        def analyse(self) -> list[str]: ...

ORDER = -90

NATIVE_AVAILABLE: bool = False


def native_path() -> Path:
    return binary_path(Path(__file__).parent)


def register() -> None:
    global NATIVE_AVAILABLE

    # Other groups import `NATIVE_AVAILABLE` by name, so it keeps a constant's name although registration sets it.
    NATIVE_AVAILABLE = load_into(globals())  # pyright: ignore[reportConstantRedefinition]
