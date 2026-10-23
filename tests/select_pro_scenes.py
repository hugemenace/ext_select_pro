# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import bpy
import blender_scenes as scenes

from bpy.types import Object
from collections.abc import Sequence


Vector3 = tuple[float, float, float]


def mesh_object(name: str, vertices: Sequence[Vector3], faces: Sequence[Sequence[int]]) -> Object:
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(list(vertices), [], [list(face) for face in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scenes.CONTEXT.scene.collection.objects.link(obj)

    return obj


# Each cuboid adds 8 vertices and 6 faces: the bottom, top, front, right, back and left, in that order.
def cuboids(name: str, corners: Sequence[tuple[Vector3, Vector3]]) -> Object:
    vertices: list[Vector3] = []
    faces: list[tuple[int, ...]] = []

    for (x0, y0, z0), (x1, y1, z1) in corners:
        start = len(vertices)
        vertices += [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        sides = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6))
        faces += [tuple(start + corner for corner in side) for side in sides]

    return mesh_object(name, vertices, faces)


def cube(name: str, size: float = 1.0, parent: Object | None = None) -> Object:
    half = size / 2
    obj = cuboids(name, [((-half, -half, -half), (half, half, half))])
    obj.parent = parent

    return obj


def selected_objects() -> list[str]:
    return sorted(obj.name for obj in scenes.CONTEXT.view_layer.objects if obj.select_get())


def active_object() -> str:
    return scenes.CONTEXT.view_layer.objects.active.name
