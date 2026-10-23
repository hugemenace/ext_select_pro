# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import pytest
import random

from tests.element_pattern_meshes import (
    Disc, Grid, Torus, Sphere, CubeBelt, Cylinder, SkewedRing, WireCircle, TriangleGrid, replay, jitter, stretch,
)


class TestFacePattern:
    def test_adjacent_pair_continues_row(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(1, 3), grid.face(2, 3)])

        assert steps == {grid.face(x, 3): max(0, x - 2) for x in range(1, 12)}

    def test_gap_selects_every_second_face(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(0, 3), grid.face(2, 3)])

        assert steps == {grid.face(x, 3): max(0, x // 2 - 1) for x in range(0, 12, 2)}

    def test_diagonal(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(0, 0), grid.face(1, 1)])

        assert steps == {grid.face(step, step): max(0, step - 1) for step in range(8)}

    def test_knight_move(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(0, 0), grid.face(2, 1)])

        assert steps == {grid.face(2 * step, step): max(0, step - 1) for step in range(6)}

    def test_two_on_two_off(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(0, 3), grid.face(1, 3), grid.face(4, 3)])

        assert steps == {
            grid.face(0, 3): 0, grid.face(1, 3): 0, grid.face(4, 3): 0,
            grid.face(5, 3): 1, grid.face(8, 3): 2, grid.face(9, 3): 2,
        }

    def test_zigzag(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(0, 3), grid.face(1, 4), grid.face(2, 3)])

        assert set(steps) == {grid.face(x, 3 + x % 2) for x in range(12)}

    def test_reversed_order_runs_backwards(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(5, 3), grid.face(4, 3)])

        assert steps == {grid.face(x, 3): max(0, 4 - x) for x in range(6)}

    def test_longer_run(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(x, 3) for x in range(1, 5)])

        assert steps == {grid.face(x, 3): max(0, x - 4) for x in range(1, 12)}

    def test_order_within_block_is_free(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(1, 3), grid.face(0, 3), grid.face(5, 3)])

        assert set(steps) == {grid.face(x, 3) for x in (0, 1, 4, 5, 8, 9)}

    def test_partial_last_block(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(x, 3) for x in (0, 1, 4, 5, 8)])

        assert set(steps) == {grid.face(x, 3) for x in (0, 1, 4, 5, 8, 9)}

    def test_vertical_block(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(0, 0), grid.face(0, 1), grid.face(2, 0)])

        assert set(steps) == {grid.face(x, y) for x in range(0, 12, 2) for y in (0, 1)}

    def test_three_on_one_off(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(x, 2) for x in (0, 1, 2, 4)])

        assert set(steps) == {grid.face(x, 2) for x in range(12) if x % 4 != 3}

    # A hole has no faces to walk onto, so the pattern stops at it as it does at a hidden face.
    def test_row_stops_at_hole(self) -> None:
        grid = Grid(12, 8, holes={(6, 3), (6, 4), (7, 3), (7, 4)})
        steps = replay(grid.face_pattern(), [grid.face(1, 3), grid.face(2, 3)])

        assert steps == {grid.face(x, 3): max(0, x - 2) for x in range(1, 6)}

    def test_row_beside_hole_runs_past_it(self) -> None:
        grid = Grid(12, 8, holes={(6, 3), (6, 4), (7, 3), (7, 4)})
        steps = replay(grid.face_pattern(), [grid.face(1, 5), grid.face(2, 5)])

        assert steps == {grid.face(x, 5): max(0, x - 2) for x in range(1, 12)}

    # The pattern ends where it runs off the grid, and does not turn back at the border.
    def test_pair_at_border_stops(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(10, 3), grid.face(11, 3)])

        assert steps == {grid.face(10, 3): 0, grid.face(11, 3): 0}

    # The next pair would run off the grid. That explains the selection, so no guess is made.
    def test_block_clipped_by_border_stops(self) -> None:
        grid = Grid(10, 8)
        order = [grid.face(6, 2), grid.face(7, 2), grid.face(9, 3)]
        steps = replay(grid.face_pattern(), order)

        assert steps == {face: 0 for face in order}

    def test_hidden_face_stops_pattern(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(hidden={grid.face(5, 3)}), [grid.face(1, 3), grid.face(2, 3)])

        assert steps == {grid.face(1, 3): 0, grid.face(2, 3): 0, grid.face(3, 3): 1, grid.face(4, 3): 2}

    def test_seeds_separated_by_hidden_faces_return_selection(self) -> None:
        grid = Grid(12, 8)
        hidden = {grid.face(3, y) for y in range(8)}
        steps = replay(grid.face_pattern(hidden=hidden), [grid.face(1, 3), grid.face(5, 3)])

        assert steps == {grid.face(1, 3): 0, grid.face(5, 3): 0}

    def test_order_drops_repeats_and_unselected(self) -> None:
        grid = Grid(12, 8)
        selected = [grid.face(1, 3), grid.face(2, 3)]
        order = [grid.face(1, 3), grid.face(7, 7), grid.face(1, 3), grid.face(2, 3)]
        steps = dict(grid.face_pattern().compute(selected, order))

        assert steps == {grid.face(x, 3): max(0, x - 2) for x in range(1, 12)}

    def test_order_missing_selection_returns_selection(self) -> None:
        grid = Grid(12, 8)
        selected = [grid.face(1, 3), grid.face(2, 3), grid.face(3, 3)]
        steps = dict(grid.face_pattern().compute(selected, selected[:2]))

        assert steps == {face: 0 for face in selected}

    def test_single_seed_returns_selection(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.face_pattern(), [grid.face(1, 3)])

        assert steps == {grid.face(1, 3): 0}


class TestCylinderFacePattern:
    def test_adjacent_pair_fills_cap_ring(self) -> None:
        cylinder = Cylinder(32, 4)
        steps = replay(cylinder.face_pattern(), [cylinder.side(0, 3), cylinder.side(1, 3)])

        assert steps == {cylinder.side(index, 3): max(0, index - 1) for index in range(32)}

    def test_gap_stops_before_overlapping_start(self) -> None:
        cylinder = Cylinder(32, 4)
        steps = replay(cylinder.face_pattern(), [cylinder.side(0, 2), cylinder.side(2, 2)])

        assert steps == {cylinder.side(2 * step, 2): max(0, step - 1) for step in range(16)}

    def test_helix_beside_cap_climbs_sides(self) -> None:
        cylinder = Cylinder(12, 5)
        steps = replay(cylinder.face_pattern(), [cylinder.side(3, 0), cylinder.side(1, 1)])

        assert steps == {cylinder.side(3 - 2 * step, step): max(0, step - 1) for step in range(5)}

    @pytest.mark.parametrize("offset", [-1, 0, 1])
    def test_climb_stops_below_cap(self, offset: int) -> None:
        cylinder = Cylinder(12, 5)
        steps = replay(cylinder.face_pattern(), [cylinder.side(0, 0), cylinder.side(offset, 1)])

        assert steps == {cylinder.side(offset * step, step): max(0, step - 1) for step in range(5)}

    # The shortest path between the seeds crosses the cap, but the path round the sides replays the same way.
    @pytest.mark.parametrize("offset", [3, 4, 5])
    def test_helix_from_beside_cap(self, offset: int) -> None:
        cylinder = Cylinder(16, 4)
        steps = replay(cylinder.face_pattern(), [cylinder.side(0, 0), cylinder.side(offset, 1)])

        assert steps == {cylinder.side(offset * step, step): max(0, step - 1) for step in range(4)}

    def test_step_into_cap_doesnt_cross_it(self) -> None:
        cylinder = Cylinder(12, 5)
        steps = replay(cylinder.face_pattern(), [cylinder.side(0, 1), cylinder.side(-2, 0)])

        assert steps == {cylinder.side(0, 1): 0, cylinder.side(-2, 0): 0}

    # A seed's frame carried across a cap ngon is turned by the arc crossed.
    @pytest.mark.parametrize("segments", [16, 24, 32])
    @pytest.mark.parametrize("rows, row", [(4, 3), (4, 0), (5, 2)])
    def test_two_on_two_off(self, segments: int, rows: int, row: int) -> None:
        cylinder = Cylinder(segments, rows)
        order = [cylinder.side(0, row), cylinder.side(1, row), cylinder.side(4, row)]
        steps = replay(cylinder.face_pattern(), order)

        expected = {cylinder.side(4 * step + offset, row): step for step in range(segments // 4) for offset in (0, 1)}
        expected[cylinder.side(4, row)] = 0
        assert steps == expected


class TestSkewedRingFacePattern:
    # On the skewed quads, a turn replayed by angle is too far from any link to snap to it.
    @pytest.mark.parametrize("waves", [1, 2, 3])
    def test_zigzag_between_rows(self, waves: int) -> None:
        ring = SkewedRing(24, 3, 0.5, waves)
        steps = replay(ring.face_pattern(), [ring.face(0, 0), ring.face(1, 1), ring.face(2, 0)])

        assert set(steps) == {ring.face(index, index % 2) for index in range(24)}

    def test_adjacent_pair_fills_skewed_row(self) -> None:
        ring = SkewedRing(24, 3, 0.5, 3)
        steps = replay(ring.face_pattern(), [ring.face(0, 1), ring.face(1, 1)])

        assert set(steps) == {ring.face(index, 1) for index in range(24)}


class TestEdgePattern:
    def test_row_continues_line(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.edge_pattern(), [grid.horizontal_edge(1, 3), grid.horizontal_edge(2, 3)])

        assert steps == {grid.horizontal_edge(x, 3): max(0, x - 2) for x in range(1, 12)}

    def test_parallel_pair_continues_ring(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.edge_pattern(), [grid.vertical_edge(1, 3), grid.vertical_edge(2, 3)])

        assert steps == {grid.vertical_edge(x, 3): max(0, x - 2) for x in range(1, 13)}

    def test_staircase(self) -> None:
        grid = Grid(6, 6)
        order = [grid.horizontal_edge(0, 0), grid.vertical_edge(1, 0), grid.horizontal_edge(1, 1)]
        steps = replay(grid.edge_pattern(), order)

        expected = {grid.horizontal_edge(step, step) for step in range(6)} | {
            grid.vertical_edge(step + 1, step) for step in range(6)
        }
        assert set(steps) == expected

    # One period of the meander is traced as a single path: up two edges, across, down two edges and across.
    def test_meander(self) -> None:
        grid = Grid(12, 4)
        order = [
            grid.vertical_edge(0, 0), grid.vertical_edge(0, 1), grid.horizontal_edge(0, 2),
            grid.vertical_edge(1, 1), grid.vertical_edge(1, 0), grid.horizontal_edge(1, 0),
        ]
        steps = replay(grid.edge_pattern(), order)

        expected = set()
        for x in range(0, 12, 2):
            expected |= {
                grid.vertical_edge(x, 0), grid.vertical_edge(x, 1), grid.horizontal_edge(x, 2),
                grid.vertical_edge(x + 1, 1), grid.vertical_edge(x + 1, 0), grid.horizontal_edge(x + 1, 0),
            }
        assert set(steps) == expected

    def test_wire_circle_fills(self) -> None:
        circle = WireCircle(16)
        steps = replay(circle.edge_pattern(), [circle.segment(0), circle.segment(1)])

        assert steps == {circle.segment(step): max(0, step - 1) for step in range(16)}

    def test_cap_rim_gap(self) -> None:
        cylinder = Cylinder(32, 4)
        steps = replay(cylinder.edge_pattern(), [cylinder.rim_edge(0, 4), cylinder.rim_edge(2, 4)])

        assert steps == {cylinder.rim_edge(2 * step, 4): max(0, step - 1) for step in range(16)}

    # Read one edge at a time, the stairs end with a last tread along the
    # top border. Read a step at a time, they end on the last whole step.
    def test_staircase_of_two_steps(self) -> None:
        grid = Grid(12, 8)
        order = [
            grid.horizontal_edge(0, 0), grid.vertical_edge(1, 0), grid.horizontal_edge(1, 1), grid.vertical_edge(2, 1),
        ]
        steps = replay(grid.edge_pattern(), order)

        expected = {grid.horizontal_edge(step, step) for step in range(8)} | {
            grid.vertical_edge(step + 1, step) for step in range(8)
        }
        assert set(steps) in (expected, expected | {grid.horizontal_edge(8, 8)})

    def test_l_shaped_blocks(self) -> None:
        grid = Grid(12, 8)
        def corner(x: int) -> list[int]:
            return [grid.horizontal_edge(x, 2), grid.vertical_edge(x + 1, 2)]
        steps = replay(grid.edge_pattern(), corner(0) + corner(3)[:1])

        assert set(steps) == {edge for x in range(0, 12, 3) for edge in corner(x)}

    # From the corner, the bottom and right borders look the same a quarter turn apart, but the blocks only go up.
    def test_corner_l_blocks_climb_border(self) -> None:
        grid = Grid(12, 8)
        def corner(y: int) -> list[int]:
            return [grid.vertical_edge(12, y), grid.horizontal_edge(11, y)]
        steps = replay(grid.edge_pattern(), corner(0) + corner(2) + corner(4))

        assert set(steps) == {edge for y in range(0, 8, 2) for edge in corner(y)}

    def test_ladder(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.edge_pattern(), [grid.vertical_edge(0, 4), grid.vertical_edge(2, 4)])

        assert steps == {grid.vertical_edge(x, 4): max(0, x // 2 - 1) for x in range(0, 13, 2)}

    def test_column(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.edge_pattern(), [grid.vertical_edge(5, 0), grid.vertical_edge(5, 1)])

        assert steps == {grid.vertical_edge(5, y): max(0, y - 1) for y in range(8)}

    def test_column_gap(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.edge_pattern(), [grid.horizontal_edge(5, 0), grid.horizontal_edge(5, 2)])

        assert steps == {grid.horizontal_edge(5, y): max(0, y // 2 - 1) for y in range(0, 9, 2)}

    def test_wire_circle_every_third(self) -> None:
        circle = WireCircle(18)
        steps = replay(circle.edge_pattern(), [circle.segment(0), circle.segment(3)])

        assert steps == {circle.segment(step): max(0, step // 3 - 1) for step in range(0, 18, 3)}

    def test_wire_circle_two_on_one_off(self) -> None:
        circle = WireCircle(18)
        steps = replay(circle.edge_pattern(), [circle.segment(0), circle.segment(1), circle.segment(3)])

        assert set(steps) == {circle.segment(step) for step in range(18) if step % 3 != 2}

    def test_cylinder_side_ring(self) -> None:
        cylinder = Cylinder(16, 4)
        def side(index: int) -> int:
            return cylinder.edge(cylinder.vert(index, 1), cylinder.vert(index, 2))
        steps = replay(cylinder.edge_pattern(), [side(0), side(1)])

        assert steps == {side(index): max(0, index - 1) for index in range(16)}

    def test_hidden_edge_stops_pattern(self) -> None:
        grid = Grid(12, 8)
        hidden = {grid.horizontal_edge(5, 3)}
        steps = replay(grid.edge_pattern(hidden=hidden), [grid.horizontal_edge(1, 3), grid.horizontal_edge(2, 3)])

        assert steps == {
            grid.horizontal_edge(1, 3): 0, grid.horizontal_edge(2, 3): 0,
            grid.horizontal_edge(3, 3): 1, grid.horizontal_edge(4, 3): 2,
        }


class TestVertexPattern:
    def test_gap_in_row(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.vertex_pattern(), [grid.vert(0, 3), grid.vert(2, 3)])

        assert steps == {grid.vert(x, 3): max(0, x // 2 - 1) for x in range(0, 13, 2)}

    def test_diagonal(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.vertex_pattern(), [grid.vert(0, 0), grid.vert(1, 1)])

        assert steps == {grid.vert(step, step): max(0, step - 1) for step in range(9)}

    def test_wire_circle_fills(self) -> None:
        circle = WireCircle(16)
        steps = replay(circle.vertex_pattern(), [circle.vert(0), circle.vert(1)])

        assert steps == {circle.vert(step): max(0, step - 1) for step in range(16)}

    def test_cap_rim_two_on_two_off(self) -> None:
        cylinder = Cylinder(32, 4)
        order = [cylinder.vert(0, 4), cylinder.vert(1, 4), cylinder.vert(4, 4)]
        steps = replay(cylinder.vertex_pattern(), order)

        expected = {cylinder.vert(4 * step + offset, 4): step for step in range(8) for offset in (0, 1)}
        expected[cylinder.vert(4, 4)] = 0
        assert steps == expected

    def test_block(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.vertex_pattern(), [grid.vert(0, 2), grid.vert(1, 2), grid.vert(4, 2)])

        assert set(steps) == {grid.vert(x, 2) for x in (0, 1, 4, 5, 8, 9)}

    def test_block_on_diagonal(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.vertex_pattern(), [grid.vert(0, 0), grid.vert(0, 1), grid.vert(2, 2)])

        assert set(steps) == {grid.vert(2 * step, 2 * step + rise) for step in range(4) for rise in (0, 1)}

    def test_wire_circle_every_third(self) -> None:
        circle = WireCircle(18)
        steps = replay(circle.vertex_pattern(), [circle.vert(0), circle.vert(3)])

        assert steps == {circle.vert(step): max(0, step // 3 - 1) for step in range(0, 18, 3)}

    # The vertices on the two rims have the same links, mirrored, with the cap on opposite sides.
    def test_cylinder_helix_stops_at_rim(self) -> None:
        cylinder = Cylinder(16, 4)
        steps = replay(cylinder.vertex_pattern(), [cylinder.vert(0, 0), cylinder.vert(1, 1)])

        assert steps == {cylinder.vert(step, step): max(0, step - 1) for step in range(5)}

    # Border vertices on two sides of the grid are shaped alike, but they are not a step round a curve.
    def test_border_vertices_on_two_sides_translate(self) -> None:
        grid = Grid(10, 8)
        steps = replay(grid.vertex_pattern(), [grid.vert(3, 8), grid.vert(0, 5)])

        assert steps == {grid.vert(3, 8): 0, grid.vert(0, 5): 0}

    def test_hidden_vertex_stops_pattern(self) -> None:
        grid = Grid(12, 8)
        steps = replay(grid.vertex_pattern(hidden={grid.vert(5, 3)}), [grid.vert(1, 3), grid.vert(2, 3)])

        assert steps == {grid.vert(1, 3): 0, grid.vert(2, 3): 0, grid.vert(3, 3): 1, grid.vert(4, 3): 2}


class TestIrregularGridPattern:
    @pytest.mark.parametrize("seed", range(5))
    def test_jittered_face_patterns(self, seed: int) -> None:
        grid = jitter(Grid(12, 8), amount=0.2, seed=seed)
        pattern = grid.face_pattern()

        assert set(replay(pattern, [grid.face(1, 3), grid.face(2, 3)])) == {grid.face(x, 3) for x in range(1, 12)}
        assert set(
            replay(pattern, [grid.face(0, 0), grid.face(2, 1)]),
        ) == {grid.face(2 * step, step) for step in range(6)}
        order = [grid.face(0, 3), grid.face(1, 3), grid.face(4, 3)]
        assert set(replay(pattern, order)) == {grid.face(x, 3) for x in (0, 1, 4, 5, 8, 9)}

    @pytest.mark.parametrize("seed", range(5))
    def test_jittered_vertex_and_edge_patterns(self, seed: int) -> None:
        grid = jitter(Grid(12, 8), amount=0.2, seed=seed)
        vertices = replay(grid.vertex_pattern(), [grid.vert(0, 3), grid.vert(2, 3)])
        edges = replay(grid.edge_pattern(), [grid.vertical_edge(1, 3), grid.vertical_edge(2, 3)])

        assert set(vertices) == {grid.vert(x, 3) for x in range(0, 13, 2)}
        assert set(edges) == {grid.vertical_edge(x, 3) for x in range(1, 13)}

    # Quads this irregular can look more alike after a quarter turn than without one.
    def test_jittered_diagonal_face_pairs(self) -> None:
        grid = jitter(Grid(12, 8), amount=0.15, seed=3)
        steps = replay(grid.face_pattern(), [grid.face(5, 1), grid.face(6, 1), grid.face(7, 3), grid.face(8, 3)])

        assert set(steps) == {grid.face(x + 2 * step, 1 + 2 * step) for step in range(3) for x in (5, 6)}

    # The last copy is on the far border. On a mesh this irregular,
    # the angle alone cannot tell the walk to go straight on along it.
    def test_jittered_edges_reach_far_border(self) -> None:
        grid = jitter(Grid(12, 8), amount=0.15, seed=3)
        def column(x: int) -> list[int]:
            return [grid.vertical_edge(x, y) for y in (4, 3, 5)]
        steps = replay(grid.edge_pattern(), column(0) + column(2)[::-1])

        assert set(steps) == {edge for x in range(0, 13, 2) for edge in column(x)}

    def test_jittered_vertex_rows_climb_to_top_border(self) -> None:
        grid = jitter(Grid(12, 8), amount=0.15, seed=3)
        def row(y: int) -> list[int]:
            return [grid.vert(x, y) for x in (9, 8, 7)]
        steps = replay(grid.vertex_pattern(), row(0) + row(2) + row(4))

        assert set(steps) == {vert for y in range(0, 9, 2) for vert in row(y)}

    # From the corner, the bottom and left borders look the same a quarter turn apart, but the blocks only translate.
    def test_stretched_corner_l_blocks(self) -> None:
        grid = stretch(Grid(12, 8), 1.15)
        def along(x: int) -> list[int]:
            return [grid.vertical_edge(x, 0), grid.horizontal_edge(x, 0)]
        def up(y: int) -> list[int]:
            return [grid.horizontal_edge(0, y), grid.vertical_edge(0, y)]

        assert set(replay(grid.edge_pattern(), along(0) + along(2))) == {
            edge for x in range(0, 12, 2) for edge in along(x)
        }
        assert set(replay(grid.edge_pattern(), up(0) + up(2))) == {edge for y in range(0, 8, 2) for edge in up(y)}

    # Each column is a quarter wider than the last.
    def test_stretched_columns(self) -> None:
        grid = stretch(Grid(10, 4), 1.25)
        pattern = grid.face_pattern()

        assert set(replay(pattern, [grid.face(0, 1), grid.face(1, 1)])) == {grid.face(x, 1) for x in range(10)}
        assert set(replay(pattern, [grid.face(0, 1), grid.face(2, 1)])) == {grid.face(x, 1) for x in range(0, 10, 2)}
        assert set(replay(pattern, [grid.face(0, 0), grid.face(1, 1)])) == {grid.face(step, step) for step in range(4)}


# Blocks round a disc's pole repeat by turning. The vertices between them alternate
# in shape, so only the other edges of the second block confirm the turn.
class TestDiscPattern:
    def test_v_blocks_every_second_sector(self) -> None:
        disc = Disc(16, 3)
        def block(index: int) -> list[int]:
            return [
            disc.edge(disc.ring(2 * index + 1), disc.middle(index)),
            disc.edge(disc.middle(index), disc.spoke(index + 1)),
            disc.edge(disc.spoke(index + 1), disc.middle(index + 1)),
            disc.edge(disc.middle(index + 1), disc.ring(2 * index + 3)),
        ]
        steps = replay(disc.edge_pattern(), block(0) + block(2))

        assert set(steps) == {edge for index in range(0, 16, 2) for edge in block(index)}

    # If the walk to the second vertex does not turn, it leads off the disc's
    # rim. If it turns to match the first vertex, it leads all the way round.
    def test_lone_vertices_between_spokes(self) -> None:
        disc = Disc(16, 3)
        steps = replay(disc.vertex_pattern(), [disc.middle(13), disc.middle(15)])

        assert set(steps) == {disc.middle(index) for index in range(1, 16, 2)}

    @pytest.mark.parametrize("sectors", [1, 2])
    def test_zigzag_blocks(self, sectors: int) -> None:
        disc = Disc(16, 3)
        def block(index: int) -> list[int]:
            return [
            disc.edge(disc.ring(2 * index), disc.spoke(index)),
            disc.edge(disc.spoke(index), disc.middle(index)),
            disc.edge(disc.middle(index), disc.ring(2 * index + 1)),
        ]
        steps = replay(disc.edge_pattern(), block(0) + block(sectors))

        assert set(steps) == {edge for index in range(0, 16, sectors) for edge in block(index)}


class TestTorusPattern:
    def test_face_rows_rings_and_diagonals_wrap(self) -> None:
        torus = Torus(16, 8)
        pattern = torus.face_pattern()

        assert set(
            replay(pattern, [torus.face(0, 2), torus.face(1, 2)]),
        ) == {torus.face(index, 2) for index in range(16)}
        assert set(
            replay(pattern, [torus.face(3, 0), torus.face(3, 1)]),
        ) == {torus.face(3, ring_index) for ring_index in range(8)}
        assert set(
            replay(pattern, [torus.face(0, 0), torus.face(1, 1)]),
        ) == {torus.face(step, step) for step in range(16)}

    def test_inner_row_gap(self) -> None:
        torus = Torus(16, 8)
        steps = replay(torus.face_pattern(), [torus.face(0, 4), torus.face(2, 4)])

        assert set(steps) == {torus.face(index, 4) for index in range(0, 16, 2)}

    def test_vertex_ring_gap(self) -> None:
        torus = Torus(16, 8)
        steps = replay(torus.vertex_pattern(), [torus.vert(0, 1), torus.vert(0, 3)])

        assert set(steps) == {torus.vert(0, ring_index) for ring_index in range(1, 8, 2)}

    def test_edge_loop_and_ring(self) -> None:
        torus = Torus(16, 8)
        pattern = torus.edge_pattern()
        loop = replay(pattern, [torus.loop_edge(0, 3), torus.loop_edge(1, 3)])
        ring = replay(pattern, [torus.ring_edge(0, 5), torus.ring_edge(1, 5)])

        assert set(loop) == {torus.loop_edge(index, 3) for index in range(16)}
        assert set(ring) == {torus.ring_edge(index, 5) for index in range(16)}


class TestCubeBeltPattern:
    @pytest.mark.parametrize("start", [0, 1, 3])
    def test_row_wraps_round_corners(self, start: int) -> None:
        belt = CubeBelt(4, 3)
        steps = replay(belt.face_pattern(), [belt.face(start, 1), belt.face(start + 1, 1)])

        assert set(steps) == {belt.face(index, 1) for index in range(16)}

    def test_gap(self) -> None:
        belt = CubeBelt(4, 3)
        steps = replay(belt.face_pattern(), [belt.face(0, 1), belt.face(2, 1)])

        assert set(steps) == {belt.face(index, 1) for index in range(0, 16, 2)}

    def test_diagonal(self) -> None:
        belt = CubeBelt(4, 3)
        steps = replay(belt.face_pattern(), [belt.face(0, 0), belt.face(1, 1)])

        assert steps == {belt.face(step, step): max(0, step - 1) for step in range(3)}

    def test_vertex_row_and_corner_column(self) -> None:
        belt = CubeBelt(4, 3)
        pattern = belt.vertex_pattern()

        assert set(replay(pattern, [belt.vert(0, 1), belt.vert(1, 1)])) == {belt.vert(index, 1) for index in range(16)}
        assert set(replay(pattern, [belt.vert(4, 0), belt.vert(4, 1)])) == {belt.vert(4, y) for y in range(4)}


class TestSpherePattern:
    def test_latitude(self) -> None:
        sphere = Sphere(16, 8)
        steps = replay(sphere.face_pattern(), [sphere.face(0, 2), sphere.face(1, 2)])

        assert set(steps) == {sphere.face(index, 2) for index in range(16)}

    # The pole's triangle is the next face along, and the operator's percentage can stop before it.
    def test_meridian_ends_on_pole_triangle(self) -> None:
        sphere = Sphere(16, 8)
        steps = replay(sphere.face_pattern(), [sphere.face(0, 2), sphere.face(0, 3)])

        assert set(steps) == {sphere.face(0, band) for band in range(2, 6)} | {sphere.bottom_fan[0]}

    def test_vertex_meridian_stops_before_pole(self) -> None:
        sphere = Sphere(16, 8)
        steps = replay(sphere.vertex_pattern(), [sphere.vert(0, 3), sphere.vert(0, 4)])

        assert set(steps) == {sphere.vert(0, latitude) for latitude in range(3, 8)}

    def test_vertex_latitude_gap(self) -> None:
        sphere = Sphere(16, 8)
        steps = replay(sphere.vertex_pattern(), [sphere.vert(0, 4), sphere.vert(2, 4)])

        assert set(steps) == {sphere.vert(index, 4) for index in range(0, 16, 2)}


class TestTrianglePattern:
    def test_row_of_alike_triangles(self) -> None:
        grid = TriangleGrid(10, 6)
        steps = replay(grid.face_pattern(), [grid.face(1, 2, False), grid.face(2, 2, False)])

        assert set(steps) == {grid.face(x, 2, False) for x in range(1, 10)}

    def test_zigzag_strip(self) -> None:
        grid = TriangleGrid(10, 6)
        order = [grid.face(1, 2, False), grid.face(1, 2, True), grid.face(2, 2, False)]
        steps = replay(grid.face_pattern(), order)

        assert set(steps) == {grid.face(x, 2, upper) for x in range(1, 10) for upper in (False, True)}

    def test_diagonal(self) -> None:
        grid = TriangleGrid(10, 6)
        steps = replay(grid.face_pattern(), [grid.face(0, 0, True), grid.face(1, 1, True)])

        assert steps == {grid.face(step, step, True): max(0, step - 1) for step in range(6)}

    def test_vertex_row_and_diagonal(self) -> None:
        grid = TriangleGrid(10, 6)
        pattern = grid.vertex_pattern()

        assert set(replay(pattern, [grid.vert(1, 3), grid.vert(2, 3)])) == {grid.vert(x, 3) for x in range(1, 11)}
        assert set(
            replay(pattern, [grid.vert(1, 1), grid.vert(2, 2)]),
        ) == {grid.vert(step, step) for step in range(1, 7)}


# A selection that is not a pattern must still give a sound result,
# with the selection at step 0 and everything else after it.
class TestRestraint:
    @pytest.mark.parametrize("kind", ["face", "vertex", "edge"])
    def test_random_selections(self, kind: str) -> None:
        grid = jitter(Grid(8, 6), amount=0.25, seed=7)
        pattern = {"face": grid.face_pattern, "vertex": grid.vertex_pattern, "edge": grid.edge_pattern}[kind]()
        count = {"face": 48, "vertex": 63, "edge": len(grid.edge_verts)}[kind]
        generator = random.Random(kind)

        for _ in range(200):
            order = generator.sample(range(count), generator.randint(2, 5))
            steps = replay(pattern, order)

            assert all(steps.get(element) == 0 for element in order)
            assert all(0 <= element < count and step > 0 for element, step in steps.items() if element not in order)


# Every pair of elements a short offset apart on a grid continues by that offset until it leaves the grid.
class TestTranslationCorpus:
    @pytest.mark.parametrize("kind", ["face", "vertex", "horizontal_edge", "vertical_edge"])
    def test_pairs_translate(self, kind: str) -> None:
        columns, rows = 8, 6
        grid = Grid(columns, rows)
        pattern, index, width, height = {
            "face": (grid.face_pattern(), grid.face, columns, rows),
            "vertex": (grid.vertex_pattern(), grid.vert, columns + 1, rows + 1),
            "horizontal_edge": (grid.edge_pattern(), grid.horizontal_edge, columns, rows + 1),
            "vertical_edge": (grid.edge_pattern(), grid.vertical_edge, columns + 1, rows),
        }[kind]

        failures: list[tuple[tuple[int, int], tuple[int, int]]] = []
        for shift_x in range(-2, 3):
            for shift_y in range(-2, 3):
                for x in range(width):
                    for y in range(height):
                        run: list[int] = []
                        while (
                            (shift_x, shift_y) != (0, 0)
                            and 0 <= x + len(run) * shift_x < width
                            and 0 <= y + len(run) * shift_y < height
                        ):
                            run.append(index(x + len(run) * shift_x, y + len(run) * shift_y))
                        if len(run) < 2:
                            continue
                        steps = replay(pattern, run[:2])
                        if steps != {element: max(0, step - 1) for step, element in enumerate(run)}:
                            failures.append(((x, y), (shift_x, shift_y)))

        assert failures == []

    # Pairs a short `shift_x` apart round a cylinder's sides continue until they leave the sides or come back round.
    def test_cylinder_pairs_translate(self) -> None:
        segments, rows = 16, 5
        cylinder = Cylinder(segments, rows)
        pattern = cylinder.face_pattern()

        failures = []
        for shift_x in range(-5, 6):
            for shift_y in range(-1, 2):
                for x in range(0, segments, 3):
                    for y in range(rows):
                        run = []
                        while (shift_x, shift_y) != (0, 0) and 0 <= y + len(run) * shift_y < rows:
                            face = cylinder.side(x + len(run) * shift_x, y + len(run) * shift_y)
                            if face in run:
                                break
                            run.append(face)
                        if len(run) < 2:
                            continue
                        if replay(pattern, run[:2]) != {face: max(0, step - 1) for step, face in enumerate(run)}:
                            failures.append(((x, y), (shift_x, shift_y)))

        assert failures == []
