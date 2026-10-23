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

from bpy.types import Context
from bpy.props import BoolProperty, EnumProperty

from ...common.operators import OperatorResult
from ...common.lattices import get_object_lattice
from ..core.operator_base import register_operator, unregister_operator
from ...common.polling import ctx_active_object, poll_with_message, ACTIVE_EDIT_LATTICE


class LATTICE_OT_select_pro_select_along_axis(bpy.types.Operator):
    bl_idname = "lattice.select_pro_select_along_axis"
    bl_label = "Select Along Axis"
    bl_description = "Select all connected lattice points along the given axes from the current selection"
    bl_options = {"REGISTER", "UNDO"}

    axis_x: BoolProperty(name="X", default=False)
    axis_y: BoolProperty(name="Y", default=False)
    axis_z: BoolProperty(name="Z", default=True)

    direction: EnumProperty(
        name="Direction",
        items=[
            ("POSITIVE", "Positive", "Select points in the positive axis direction"),
            ("NEGATIVE", "Negative", "Select points in the negative axis direction"),
            ("BOTH", "Both", "Select points in both axis directions"),
        ],
        default="BOTH",
    )

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_EDIT_LATTICE)

    def draw(self, context: Context) -> None:
        layout = self.layout
        assert layout is not None
        row = layout.row(align=True)
        row.label(text="Axis")
        row.prop(self, "axis_x", toggle=True, text="X")
        row.prop(self, "axis_y", toggle=True, text="Y")
        row.prop(self, "axis_z", toggle=True, text="Z")
        layout.prop(self, "direction")

    def execute(self, context: Context) -> OperatorResult:
        lattice = get_object_lattice(ctx_active_object(context))

        points_u = lattice.points_u
        points_v = lattice.points_v
        points_w = lattice.points_w
        points = lattice.points

        seeds = [point_index for point_index, point in enumerate(points) if point.select]

        if not seeds:
            self.report({"WARNING"}, "No lattice points selected")

            return {"FINISHED"}

        to_select: set[int] = set()

        for seed_index in seeds:
            seed_u = seed_index % points_u
            seed_v = (seed_index // points_u) % points_v
            seed_w = seed_index // (points_u * points_v)

            if self.axis_x:
                for u in range(points_u):
                    if self._in_direction(u, seed_u):
                        to_select.add(u + seed_v * points_u + seed_w * points_u * points_v)

            if self.axis_y:
                for v in range(points_v):
                    if self._in_direction(v, seed_v):
                        to_select.add(seed_u + v * points_u + seed_w * points_u * points_v)

            if self.axis_z:
                for w in range(points_w):
                    if self._in_direction(w, seed_w):
                        to_select.add(seed_u + seed_v * points_u + w * points_u * points_v)

        for index in to_select:
            points[index].select = True

        lattice.update_tag()
        assert context.area is not None
        context.area.tag_redraw()

        return {"FINISHED"}

    def _in_direction(self, position: int, seed_position: int) -> bool:
        if self.direction == "POSITIVE":
            return position > seed_position
        elif self.direction == "NEGATIVE":
            return position < seed_position
        else:
            return position != seed_position


def register() -> None:
    register_operator(LATTICE_OT_select_pro_select_along_axis)


def unregister() -> None:
    unregister_operator(LATTICE_OT_select_pro_select_along_axis)
