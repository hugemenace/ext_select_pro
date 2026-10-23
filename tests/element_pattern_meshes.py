# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import math
import random

from typing import TypeVar
from tests.native_module import native
from collections.abc import Collection, Sequence


ElementPattern = native.ElementPattern


def replay(pattern: native.ElementPattern, order: list[int]) -> dict[int, int]:
    return dict(pattern.compute(order, order))


def _normal(points: list[list[float]]) -> list[float]:
    x = y = z = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:] + points[:1]):
        x += (y0 - y1) * (z0 + z1)
        y += (z0 - z1) * (x0 + x1)
        z += (x0 - x1) * (y0 + y1)
    length = math.sqrt(x * x + y * y + z * z)

    return [x / length, y / length, z / length]


# Builds the inputs ElementPattern takes from Blender, with face edges in loop order as BMesh gives them.
class Mesh:
    def __init__(self) -> None:
        self.vert_positions: list[list[float]] = []
        self.edge_verts: list[list[int]] = []
        self.face_verts: list[list[int]] = []
        self.edge_lookup: dict[tuple[int, int], int] = {}

    def add_vert(self, position: Sequence[float]) -> int:
        self.vert_positions.append([float(component) for component in position])

        return len(self.vert_positions) - 1

    def add_edge(self, a: int, b: int) -> int:
        key = (min(a, b), max(a, b))
        if key not in self.edge_lookup:
            self.edge_lookup[key] = len(self.edge_verts)
            self.edge_verts.append([a, b])

        return self.edge_lookup[key]

    def add_face(self, verts: Sequence[int]) -> int:
        for index, vert in enumerate(verts):
            self.add_edge(vert, verts[(index + 1) % len(verts)])
        self.face_verts.append(list(verts))

        return len(self.face_verts) - 1

    def edge(self, a: int, b: int) -> int:
        return self.edge_lookup[(min(a, b), max(a, b))]

    def face_pattern(self, hidden: Collection[int] = ()) -> native.ElementPattern:
        face_edges = [
            [self.edge(verts[index], verts[(index + 1) % len(verts)]) for index in range(len(verts))]
            for verts in self.face_verts
        ]
        edge_faces: list[list[int]] = [[] for _ in self.edge_verts]
        for face, edges in enumerate(face_edges):
            for edge in edges:
                edge_faces[edge].append(face)
        face_hidden = [face in hidden for face in range(len(self.face_verts))]

        return ElementPattern.from_faces(
            self.vert_positions, self.edge_verts, edge_faces, face_edges, self._face_normals(), face_hidden,
        )

    def vertex_pattern(self, hidden: Collection[int] = ()) -> native.ElementPattern:
        return self._from_vertices(False, hidden)

    def edge_pattern(self, hidden: Collection[int] = ()) -> native.ElementPattern:
        return self._from_vertices(True, hidden)

    def _face_normals(self) -> list[list[float]]:
        return [_normal([self.vert_positions[vert] for vert in verts]) for verts in self.face_verts]

    def _from_vertices(self, use_edges: bool, hidden: Collection[int]) -> native.ElementPattern:
        vert_count = len(self.vert_positions)
        vert_edges: list[list[int]] = [[] for _ in range(vert_count)]
        for edge, (a, b) in enumerate(self.edge_verts):
            vert_edges[a].append(edge)
            vert_edges[b].append(edge)

        vert_normals = [[0.0, 0.0, 0.0] for _ in range(vert_count)]
        vert_face_counts = [0] * vert_count
        vert_corners: list[list[list[int]]] = [[] for _ in range(vert_count)]
        for verts, normal in zip(self.face_verts, self._face_normals()):
            for index, vert in enumerate(verts):
                vert_face_counts[vert] += 1
                vert_normals[vert] = [sum(pair) for pair in zip(vert_normals[vert], normal)]
                after = self.edge(vert, verts[(index + 1) % len(verts)])
                vert_corners[vert].append([after, self.edge(verts[index - 1], vert), len(verts)])
        for normal in vert_normals:
            length = math.sqrt(sum(component * component for component in normal)) or 1.0
            normal[:] = [component / length for component in normal]

        vert_hidden = [not use_edges and vert in hidden for vert in range(vert_count)]
        edge_hidden = [use_edges and edge in hidden for edge in range(len(self.edge_verts))]

        return ElementPattern.from_vertices(
            self.vert_positions, vert_normals, vert_edges, self.edge_verts, vert_face_counts, vert_corners, vert_hidden,
            edge_hidden, use_edges,
        )


AnyMesh = TypeVar("AnyMesh", bound=Mesh)


# A flat grid of unit quads in the XY plane, facing +Z, with no faces at `holes`.
class Grid(Mesh):
    def __init__(self, columns: int, rows: int, holes: Collection[tuple[int, int]] = ()) -> None:
        super().__init__()
        self.columns = columns
        self._faces: dict[tuple[int, int], int] = {}

        for y in range(rows + 1):
            for x in range(columns + 1):
                self.add_vert((x, y, 0))
        for y in range(rows):
            for x in range(columns):
                if (x, y) not in holes:
                    verts = [self.vert(x, y), self.vert(x + 1, y), self.vert(x + 1, y + 1), self.vert(x, y + 1)]
                    self._faces[(x, y)] = self.add_face(verts)

    def vert(self, x: int, y: int) -> int:
        return y * (self.columns + 1) + x

    def face(self, x: int, y: int) -> int:
        return self._faces[(x, y)]

    def horizontal_edge(self, x: int, y: int) -> int:
        return self.edge(self.vert(x, y), self.vert(x + 1, y))

    def vertical_edge(self, x: int, y: int) -> int:
        return self.edge(self.vert(x, y), self.vert(x, y + 1))


# A unit-radius cylinder with ngon caps. Rows are as tall as the segments are wide, so the side faces are square.
class Cylinder(Mesh):
    def __init__(self, segments: int, rows: int) -> None:
        super().__init__()
        self.segments = segments
        height = 2 * math.sin(math.pi / segments)

        for row in range(rows + 1):
            for index in range(segments):
                angle = 2 * math.pi * index / segments
                self.add_vert((math.cos(angle), math.sin(angle), row * height))
        for row in range(rows):
            for index in range(segments):
                self.add_face([
                    self.vert(index, row), self.vert(index + 1, row), self.vert(index + 1, row + 1),
                    self.vert(index, row + 1),
                ])
        self.bottom = self.add_face([self.vert(index, 0) for index in reversed(range(segments))])
        self.top = self.add_face([self.vert(index, rows) for index in range(segments)])

    def vert(self, index: int, row: int) -> int:
        return row * self.segments + index % self.segments

    def side(self, index: int, row: int) -> int:
        return row * self.segments + index % self.segments

    def rim_edge(self, index: int, row: int) -> int:
        return self.edge(self.vert(index, row), self.vert(index + 1, row))


# A flat annulus of quads, row 0 outermost. Odd rows of vertices are shifted round the ring by a
# wave, so the quads on either side of them are skewed by varying amounts, some with sharp corners.
class SkewedRing(Mesh):
    def __init__(self, segments: int, rows: int, wobble: float, waves: int) -> None:
        super().__init__()
        self.segments = segments

        for row in range(rows + 1):
            radius = 1.0 - 0.15 * row
            for index in range(segments):
                shift = (row % 2) * wobble * math.sin(waves * 2 * math.pi * index / segments)
                angle = 2 * math.pi * (index + shift) / segments
                self.add_vert((radius * math.cos(angle), radius * math.sin(angle), 0))
        for row in range(rows):
            for index in range(segments):
                self.add_face([
                    self.vert(index, row), self.vert(index, row + 1), self.vert(index + 1, row + 1),
                    self.vert(index + 1, row),
                ])

    def vert(self, index: int, row: int) -> int:
        return row * self.segments + index % self.segments

    def face(self, index: int, row: int) -> int:
        return row * self.segments + index % self.segments


# A torus of quads, `segments` round its main ring and `rings` round its tube, wrapping both ways.
class Torus(Mesh):
    def __init__(self, segments: int, rings: int) -> None:
        super().__init__()
        self.segments = segments
        self.rings = rings

        for ring in range(rings):
            for index in range(segments):
                around, tube = 2 * math.pi * index / segments, 2 * math.pi * ring / rings
                radius = 2 + 0.6 * math.cos(tube)
                self.add_vert((radius * math.cos(around), radius * math.sin(around), 0.6 * math.sin(tube)))
        for ring in range(rings):
            for index in range(segments):
                self.add_face([
                    self.vert(index, ring), self.vert(index + 1, ring), self.vert(index + 1, ring + 1),
                    self.vert(index, ring + 1),
                ])

    def vert(self, index: int, ring: int) -> int:
        return (ring % self.rings) * self.segments + index % self.segments

    def face(self, index: int, ring: int) -> int:
        return (ring % self.rings) * self.segments + index % self.segments

    def loop_edge(self, index: int, ring: int) -> int:
        return self.edge(self.vert(index, ring), self.vert(index + 1, ring))

    def ring_edge(self, index: int, ring: int) -> int:
        return self.edge(self.vert(index, ring), self.vert(index, ring + 1))


# A unit UV sphere: bands of quads between `rings` latitudes, closed by fans of triangles at the poles.
class Sphere(Mesh):
    def __init__(self, segments: int, rings: int) -> None:
        super().__init__()
        self.segments = segments

        for latitude in range(1, rings):
            polar = math.pi * latitude / rings
            for index in range(segments):
                around = 2 * math.pi * index / segments
                self.add_vert((math.sin(polar) * math.cos(around), math.sin(polar) * math.sin(around), math.cos(polar)))
        top = self.add_vert((0, 0, 1))
        bottom = self.add_vert((0, 0, -1))
        for band in range(rings - 2):
            for index in range(segments):
                self.add_face([
                    self.vert(index, band + 1), self.vert(index, band + 2), self.vert(index + 1, band + 2),
                    self.vert(index + 1, band + 1),
                ])
        self.top_fan = [self.add_face([top, self.vert(index, 1), self.vert(index + 1, 1)]) for index in range(segments)]
        self.bottom_fan = [
            self.add_face([bottom, self.vert(index + 1, rings - 1), self.vert(index, rings - 1)])
            for index in range(segments)
        ]

    def vert(self, index: int, latitude: int) -> int:
        return (latitude - 1) * self.segments + index % self.segments

    def face(self, index: int, band: int) -> int:
        return band * self.segments + index % self.segments


# A flat grid with each unit square split along its rising diagonal into a lower and an upper triangle.
class TriangleGrid(Mesh):
    def __init__(self, columns: int, rows: int) -> None:
        super().__init__()
        self.columns = columns

        for y in range(rows + 1):
            for x in range(columns + 1):
                self.add_vert((x, y, 0))
        for y in range(rows):
            for x in range(columns):
                self.add_face([self.vert(x, y), self.vert(x + 1, y), self.vert(x + 1, y + 1)])
                self.add_face([self.vert(x, y), self.vert(x + 1, y + 1), self.vert(x, y + 1)])

    def vert(self, x: int, y: int) -> int:
        return y * (self.columns + 1) + x

    def face(self, x: int, y: int, upper: bool) -> int:
        return 2 * (y * self.columns + x) + int(upper)


# The four sides of a cube `size` quads wide, `rows` quads tall: a closed
# band bending a quarter turn at each of the cube's vertical edges.
class CubeBelt(Mesh):
    def __init__(self, size: int, rows: int) -> None:
        super().__init__()
        self.perimeter = 4 * size

        for y in range(rows + 1):
            for index in range(self.perimeter):
                side, offset = divmod(index, size)
                x, z = [(offset, 0), (size, offset), (size - offset, size), (0, size - offset)][side]
                self.add_vert((x, z, y))
        for y in range(rows):
            for index in range(self.perimeter):
                self.add_face([
                    self.vert(index, y), self.vert(index + 1, y), self.vert(index + 1, y + 1), self.vert(index, y + 1),
                ])

    def vert(self, index: int, y: int) -> int:
        return y * self.perimeter + index % self.perimeter

    def face(self, index: int, y: int) -> int:
        return y * self.perimeter + index % self.perimeter


# A flat disc of quads round a pole: a fan of `sectors` quads, each closed by a vertex between two
# spokes, so the first ring's vertices alternate in shape, then `rings` rings of twice as many vertices.
class Disc(Mesh):
    def __init__(self, sectors: int, rings: int) -> None:
        super().__init__()
        self.sectors = sectors
        def polar(radius: float, angle: float) -> tuple[float, float, float]:
            return radius * math.cos(angle), radius * math.sin(angle), 0

        pole = self.add_vert((0, 0, 0))
        self.spokes = [self.add_vert(polar(1.0, 2 * math.pi * index / sectors)) for index in range(sectors)]
        self.between = [self.add_vert(polar(1.3, 2 * math.pi * (index + 0.5) / sectors)) for index in range(sectors)]
        self.rings = [
            [self.add_vert(polar(1.7 + 0.5 * ring, math.pi * index / sectors)) for index in range(2 * sectors)]
            for ring in range(rings)
        ]
        for index in range(sectors):
            self.add_face([pole, self.spoke(index), self.middle(index), self.spoke(index + 1)])
            self.add_face([self.spoke(index), self.ring(2 * index), self.ring(2 * index + 1), self.middle(index)])
            self.add_face([
                self.middle(index), self.ring(2 * index + 1), self.ring(2 * index + 2), self.spoke(index + 1),
            ])
        for ring in range(rings - 1):
            for index in range(2 * sectors):
                self.add_face([
                    self.ring(index, ring), self.ring(index, ring + 1), self.ring(index + 1, ring + 1),
                    self.ring(index + 1, ring),
                ])

    def spoke(self, index: int) -> int:
        return self.spokes[index % self.sectors]

    def middle(self, index: int) -> int:
        return self.between[index % self.sectors]

    def ring(self, index: int, ring: int = 0) -> int:
        return self.rings[ring][index % (2 * self.sectors)]


AnyGrid = TypeVar("AnyGrid", bound=Grid)


# Moves every vertex of a flat mesh by up to `amount` in X and Y, the same way for the same `seed`.
def jitter(mesh: AnyMesh, amount: float, seed: int) -> AnyMesh:
    generator = random.Random(seed)
    for position in mesh.vert_positions:
        position[0] += generator.uniform(-amount, amount)
        position[1] += generator.uniform(-amount, amount)

    return mesh


# Widens each column of a grid by `growth` times the one before it.
def stretch(grid: AnyGrid, growth: float) -> AnyGrid:
    for position in grid.vert_positions:
        position[0] = sum(growth ** column for column in range(round(position[0])))

    return grid


# A closed loop of wire edges with no faces.
class WireCircle(Mesh):
    def __init__(self, segments: int) -> None:
        super().__init__()
        self.segments = segments

        for index in range(segments):
            angle = 2 * math.pi * index / segments
            self.add_vert((math.cos(angle), math.sin(angle), 0))
        for index in range(segments):
            self.add_edge(self.vert(index), self.vert(index + 1))

    def vert(self, index: int) -> int:
        return index % self.segments

    def segment(self, index: int) -> int:
        return self.edge(self.vert(index), self.vert(index + 1))
