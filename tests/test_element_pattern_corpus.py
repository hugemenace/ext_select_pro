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
import pytest
import random

from collections import defaultdict
from tests.native_module import native
from collections.abc import Callable, Sequence
from tests.element_pattern_meshes import (
    Disc, Grid, Mesh, Torus, Sphere, Cylinder, WireCircle, TriangleGrid, replay, jitter, stretch,
)


Point = tuple[float, float, float]
Transform = Callable[[Sequence[float]], Point]

# Another reading of a chain: the block it repeats, and the mapping that repeats it.
Reading = tuple[list[int], dict[int, int]]

# Positions are matched after rounding them to this many decimal places.
KEY_DECIMALS = 5


def _key(position: Sequence[float]) -> tuple[float, ...]:
    return tuple(round(component, KEY_DECIMALS) + 0.0 for component in position)


# Maps each vertex, edge and face onto the one `transform` carries it to, leaving out those carried off the mesh.
def _symmetry(mesh: Mesh, transform: Transform) -> dict[str, dict[int, int]]:
    lookup = {_key(position): vert for vert, position in enumerate(mesh.vert_positions)}
    verts: dict[int, int] = {}
    for vert, position in enumerate(mesh.vert_positions):
        image = lookup.get(_key(transform(position)))
        if image is not None:
            verts[vert] = image

    edges: dict[int, int] = {}
    for edge, (a, b) in enumerate(mesh.edge_verts):
        if a in verts and b in verts:
            pair = (min(verts[a], verts[b]), max(verts[a], verts[b]))
            if pair in mesh.edge_lookup:
                edges[edge] = mesh.edge_lookup[pair]

    face_lookup = {frozenset(verts_of_face): face for face, verts_of_face in enumerate(mesh.face_verts)}
    faces: dict[int, int] = {}
    for face, verts_of_face in enumerate(mesh.face_verts):
        if all(vert in verts for vert in verts_of_face):
            image = face_lookup.get(frozenset(verts[vert] for vert in verts_of_face))
            if image is not None:
                faces[face] = image

    return {"vertex": verts, "edge": edges, "face": faces}


def _rotation(angle: float) -> Transform:
    cosine, sine = math.cos(angle), math.sin(angle)

    def rotate(point: Sequence[float]) -> Point:
        return cosine * point[0] - sine * point[1], sine * point[0] + cosine * point[1], point[2]

    return rotate


def _translation(shift_x: float, shift_y: float) -> Transform:
    def translate(point: Sequence[float]) -> Point:
        return point[0] + shift_x, point[1] + shift_y, point[2]

    return translate


def _glide(shift_x: float, mirror_y: float) -> Transform:
    def glide(point: Sequence[float]) -> Point:
        return point[0] + shift_x, 2 * mirror_y - point[1], point[2]

    return glide


def _neighbours(mesh: Mesh, kind: str) -> defaultdict[int, set[int]]:
    shared: defaultdict[int | tuple[int, int], list[int]] = defaultdict(list)
    if kind == "vertex":
        for a, b in mesh.edge_verts:
            shared[(a, b)] = [a, b]
    elif kind == "edge":
        for edge, (a, b) in enumerate(mesh.edge_verts):
            shared[a].append(edge)
            shared[b].append(edge)
    else:
        for face, verts in enumerate(mesh.face_verts):
            for index, vert in enumerate(verts):
                shared[mesh.edge(vert, verts[(index + 1) % len(verts)])].append(face)

    neighbours: defaultdict[int, set[int]] = defaultdict(set)
    for elements in shared.values():
        for element in elements:
            neighbours[element].update(other for other in elements if other != element)

    return neighbours


def _pattern(mesh: Mesh, kind: str) -> native.ElementPattern:
    return {"vertex": mesh.vertex_pattern, "edge": mesh.edge_pattern, "face": mesh.face_pattern}[kind]()


def _element_count(mesh: Mesh, kind: str) -> int:
    return {"vertex": len(mesh.vert_positions), "edge": len(mesh.edge_verts), "face": len(mesh.face_verts)}[kind]


def _random_block(generator: random.Random, neighbours: dict[int, set[int]], count: int, size: int) -> list[int]:
    block = [generator.randrange(count)]
    while len(block) < size:
        frontier = sorted({other for element in block for other in neighbours[element]} - set(block))
        if not frontier:
            break
        block.append(generator.choice(frontier))

    return block


# The copies of `block`, and what of the next copy fits on the mesh when it runs off it.
def _copies(block: list[int], mapping: dict[int, int]) -> tuple[set[int], set[int]]:
    elements = set(block)
    current = list(block)
    while True:
        images = [mapping.get(element) for element in current]
        placed = {element for element in images if element is not None}
        if None in images:
            return elements, placed - elements
        if len(placed) != len(images) or elements & placed:
            return elements, set()
        elements |= placed
        current = [element for element in images if element is not None]


# Runs `trials` generated selections, each `blocks` copies of a block of one of `sizes`, and
# returns those whose continuation is not one of the expected ones. Blocks that touch are skipped,
# since they also read as a pattern with a shorter period, and so are blocks that `skip` rules
# out. `alternatives` gives other readings of a chain, as blocks and the mappings repeating them.
def _failures(
    mesh: Mesh,
    kind: str,
    mapping: dict[int, int],
    seed: str,
    trials: int,
    sizes: Sequence[int],
    blocks: int = 2,
    shuffle: bool = False,
    alternatives: Callable[[list[list[int]]], list[Reading]] | None = None,
    skip: Callable[[list[list[int]]], bool] | None = None,
    on: Mesh | None = None,
    may_stop: bool = False,
) -> list[list[int]]:
    generator = random.Random(seed)
    neighbours = _neighbours(mesh, kind)
    pattern = _pattern(on or mesh, kind)
    count = _element_count(mesh, kind)

    failures: list[list[int]] = []
    for _ in range(trials):
        block = _random_block(generator, neighbours, count, generator.choice(sizes))
        chain = [block]
        while len(chain) < blocks:
            images = [mapping.get(element) for element in chain[-1]]
            link = [element for element in images if element is not None]
            if len(link) != len(images):
                break
            chain.append(link)
        order = [element for link in chain for element in link]
        if len(chain) < blocks or len(set(order)) != len(order):
            continue
        if any(
            other in later
            for earlier, later in zip(chain, chain[1:])
            for element in earlier
            for other in neighbours[element]
        ):
            continue
        if skip and skip(chain):
            continue

        expected = [_copies(block, mapping)]
        if alternatives:
            expected.extend(_copies(elements, other) for elements, other in alternatives(chain))
        if all(len(continuation) <= len(order) for continuation, _ in expected):
            continue
        if shuffle:
            order = [element for link in chain for element in generator.sample(link, len(link))]
        selected = set(replay(pattern, order))
        if may_stop and len(block) == 1 and selected == set(order):
            continue
        # The selection may also read as a pattern of smaller blocks, such as a pair of edges read as one edge and its
        # mirror image. That pattern ends with as much of the next copy as fits on the mesh, so that part is allowed.
        if not any(continuation <= selected <= continuation | partial for continuation, partial in expected):
            failures.append(order)

    return failures


# Each family draws its selections from several seeds, so that a change cannot pass by fitting the few one seed draws.
@pytest.fixture(params=range(8), ids=lambda index: f"seed{index}")
def draw(request: pytest.FixtureRequest) -> str:
    return f"#{request.param}" if request.param else ""


ROTATIONS: list[tuple[str, Callable[[], Mesh], int, int]] = [
    ("disc6", lambda: Disc(6, 3), 6, 1),
    ("disc8", lambda: Disc(8, 3), 8, 1),
    ("disc12", lambda: Disc(12, 3), 12, 1),
    ("disc6", lambda: Disc(6, 3), 6, 2),
    ("disc8", lambda: Disc(8, 3), 8, 2),
    ("disc12", lambda: Disc(12, 3), 12, 2),
    ("disc12", lambda: Disc(12, 3), 12, 3),
    ("disc16", lambda: Disc(16, 3), 16, 1),
    ("disc16", lambda: Disc(16, 3), 16, 2),
    ("disc16", lambda: Disc(16, 3), 16, 4),
    ("cylinder12", lambda: Cylinder(12, 4), 12, 1),
    ("cylinder12", lambda: Cylinder(12, 4), 12, 2),
    ("cylinder16", lambda: Cylinder(16, 4), 16, 1),
    ("cylinder16", lambda: Cylinder(16, 4), 16, 2),
    ("torus", lambda: Torus(16, 8), 16, 1),
    ("torus", lambda: Torus(16, 8), 16, 2),
    ("sphere", lambda: Sphere(16, 8), 16, 1),
    ("sphere", lambda: Sphere(16, 8), 16, 2),
]


@pytest.mark.parametrize("kind", ["vertex", "edge", "face"])
@pytest.mark.parametrize(
    "name, build, segments, step", ROTATIONS, ids=[f"{rotation[0]}-step{rotation[3]}" for rotation in ROTATIONS]
)
def test_rotation(name: str, build: Callable[[], Mesh], segments: int, step: int, kind: str, draw: str) -> None:
    mesh = build()
    mapping = _symmetry(mesh, _rotation(2 * math.pi * step / segments))[kind]
    # Two lone elements turned far apart round a pole read as well as two on a grid's border, which stop.
    may_stop = 2 * math.pi * step / segments >= math.pi / 3

    assert _failures(
        mesh, kind, mapping, f"{name}-{step}-{kind}{draw}", trials=40, sizes=(1, 2, 3, 4), may_stop=may_stop,
    ) == []


@pytest.mark.parametrize("kind", ["vertex", "edge"])
@pytest.mark.parametrize("step", [1, 2, 3])
def test_wire_circle_rotation(step: int, kind: str, draw: str) -> None:
    circle = WireCircle(24)
    mapping = _symmetry(circle, _rotation(2 * math.pi * step / 24))[kind]

    assert _failures(circle, kind, mapping, f"wire-{step}-{kind}{draw}", trials=30, sizes=(1, 2, 3)) == []


OFFSETS: list[tuple[int, int]] = [(1, 0), (2, 0), (3, 0), (0, 2), (2, 1), (3, -1), (2, 2)]

# Irregular grids keep a regular twin's layout, whose symmetry says where each copy should land.
GRIDS: list[tuple[str, Callable[[], Mesh], Callable[[], Mesh] | None]] = [
    ("grid", lambda: Grid(12, 8), None),
    ("jittered", lambda: Grid(12, 8), lambda: jitter(Grid(12, 8), amount=0.15, seed=3)),
    ("stretched", lambda: Grid(12, 8), lambda: stretch(Grid(12, 8), 1.15)),
    ("triangles", lambda: TriangleGrid(10, 6), None),
]


@pytest.mark.parametrize("kind", ["vertex", "edge", "face"])
@pytest.mark.parametrize("offset", OFFSETS, ids=[f"{shift_x},{shift_y}" for shift_x, shift_y in OFFSETS])
@pytest.mark.parametrize("name, build, irregular", GRIDS, ids=[grid[0] for grid in GRIDS])
def test_translation(
    name: str,
    build: Callable[[], Mesh],
    irregular: Callable[[], Mesh] | None,
    offset: tuple[int, int],
    kind: str,
    draw: str,
) -> None:
    mesh = build()
    on = irregular() if irregular else None
    mapping = _symmetry(mesh, _translation(*offset))[kind]
    seed = f"{name}-{offset}-{kind}{draw}"

    assert _failures(mesh, kind, mapping, seed, trials=25, sizes=(1, 2, 3, 4), on=on) == []
    assert _failures(mesh, kind, mapping, seed + "-three", trials=10, sizes=(2, 3), blocks=3, on=on) == []
    assert _failures(mesh, kind, mapping, seed + "-shuffled", trials=10, sizes=(2, 3, 4), shuffle=True, on=on) == []


GLIDES = [(shift_x, mirror_y) for shift_x in (1, 2, 3) for mirror_y in (3.5, 4.0)]


# A block followed by its mirror image, shifted along the mirror. Mirroring twice is a translation, so pairs of
# blocks repeated by that translation are as good a reading, and differ only in how much of a copy clipped by the
# grid's border is kept. A block whose image is also a translation of it reads as that translation. A block that
# is its own half turn, such as a step of a staircase, has the same mirror image across the perpendicular axis.
# So where that mirror moves each block onto the next, the selection also reads as a glide along that axis.
@pytest.mark.parametrize("kind", ["vertex", "edge", "face"])
@pytest.mark.parametrize("shift_x, mirror_y", GLIDES, ids=[f"{shift_x},{mirror_y}" for shift_x, mirror_y in GLIDES])
def test_mirrored_steps(shift_x: int, mirror_y: float, kind: str, draw: str) -> None:
    grid = Grid(12, 8)
    glide = _glide(shift_x, mirror_y)
    mapping = _symmetry(grid, glide)[kind]
    twice = _symmetry(grid, lambda point: glide(glide(point)))[kind]

    def centre(block: list[int], axis: int) -> float:
        return _centre(grid, kind, block, axis)

    def translated(chain: list[list[int]]) -> bool:
        shift = [centre(chain[1], axis) - centre(chain[0], axis) for axis in (0, 1)]
        translation = _symmetry(grid, _translation(*shift))[kind]

        return {translation.get(element) for element in chain[0]} == set(chain[1])

    def readings(chain: list[list[int]]) -> list[Reading]:
        alternatives = [(chain[0] + chain[1], twice)]
        middle = [centre(chain[0], axis) for axis in (0, 1)]

        def turn(point: Sequence[float]) -> Point:
            return 2 * middle[0] - point[0], 2 * middle[1] - point[1], point[2]

        across = _symmetry(grid, lambda point: glide(turn(point)))[kind]
        if all({across.get(element) for element in earlier} == set(later) for earlier, later in zip(chain, chain[1:])):
            twice_across = _symmetry(grid, lambda point: glide(turn(glide(turn(point)))))[kind]
            alternatives += [(chain[0], across), (chain[0] + chain[1], twice_across)]

        return alternatives

    seed = f"glide-{shift_x}-{mirror_y}-{kind}{draw}"
    assert _failures(
        grid, kind, mapping, seed, trials=20, sizes=(1, 2, 3), blocks=3, alternatives=readings, skip=translated,
    ) == []
    assert _failures(
        grid, kind, mapping, seed + "-two", trials=20, sizes=(2, 3, 4), alternatives=readings, skip=translated,
    ) == []


def _verts(mesh: Mesh, kind: str, element: int) -> list[int]:
    if kind == "vertex":
        return [element]
    if kind == "edge":
        return mesh.edge_verts[element]

    return mesh.face_verts[element]


def _centre(mesh: Mesh, kind: str, block: list[int], axis: int) -> float:
    points = [mesh.vert_positions[vert] for element in block for vert in _verts(mesh, kind, element)]

    return sum(point[axis] for point in points) / len(points)
