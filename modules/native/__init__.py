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


from typing import TYPE_CHECKING

from ...common.native import load_into


# `register()` adds the native module's exports to this module's globals.
# These declarations give them types and have no runtime definition.
if TYPE_CHECKING:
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

    # Each name is imported as itself, so the type checker treats it as this module's own.
    from ...common.predict_analysers import ObjectAnalyser as ObjectAnalyser
    from ...common.predict_analysers import EditUvAnalyser as EditUvAnalyser
    from ...common.predict_analysers import EditMeshAnalyser as EditMeshAnalyser
    from ...common.predict_analysers import EditCurveAnalyser as EditCurveAnalyser
    from ...common.predict_analysers import EditLatticeAnalyser as EditLatticeAnalyser
    from ...common.predict_analysers import PoseArmatureAnalyser as PoseArmatureAnalyser
    from ...common.predict_analysers import EditArmatureAnalyser as EditArmatureAnalyser
    from ...common.predict_analysers import MeshShapeAnalyser as MeshShapeAnalyser
    from ...common.predict_analysers import MeshIntersectionAnalyser as MeshIntersectionAnalyser
    from ...common.predict_analysers import levenshtein_distance as levenshtein_distance
    from ...common.predict_analysers import strip_common_affixes as strip_common_affixes

ORDER = -90

NATIVE_AVAILABLE: bool = False


def register() -> None:
    global NATIVE_AVAILABLE

    # Other groups import `NATIVE_AVAILABLE` by name, so it keeps a constant's name although registration sets it.
    NATIVE_AVAILABLE = load_into(globals())  # pyright: ignore[reportConstantRedefinition]
