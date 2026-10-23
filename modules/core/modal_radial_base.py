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
import gpu
import math

from bpy_extras import view3d_utils
from bpy.types import Context, Event
from typing import TYPE_CHECKING, Any
from gpu_extras.batch import batch_for_shader

from .modal_base import SelectProModalBase
from ..preferences.preferences import select_pro_preferences


# A value changes by the modal speed preference times this for each pixel the mouse moves.
SPEED_SCALE = 0.01
# Holding the slow key divides the speed by this.
SLOW_SPEED_DIVISOR = 10
# Holding the slow key multiplies the mouse distance of one step by this.
SLOW_STEP_FACTOR = 4
DASH_LENGTH = 5.0
DASH_SMALL_GAP = 2.0
DASH_GAP = 3.0


class SelectProRadialModalBase(SelectProModalBase):
    bl_options = {"GRAB_CURSOR", "BLOCKING", "REGISTER", "UNDO"}

    # Each subclass sets this to a `Vector` before the modal state is set up, or to `None` if nothing is selected.
    # The stubs declare `Vector` as a descriptor, so an attribute typed `Vector | None` cannot be assigned `None`.
    if TYPE_CHECKING:
        selection_center: Any

    def _setup_modal_state(self, context: Context, event: Event) -> None:
        region = context.region
        rv3d = context.region_data
        assert region is not None and rv3d is not None and context.preferences is not None
        self.center_screen = (
            view3d_utils.location_3d_to_region_2d(region, rv3d, self.selection_center)
            if self.selection_center else None
        )
        self.base_screen_radius = (
            math.dist((event.mouse_region_x, event.mouse_region_y), self.center_screen[:])
            if self.center_screen else 0.0
        )
        self.mouse_region_x = event.mouse_region_x
        self.mouse_region_y = event.mouse_region_y
        self.last_is_slow = False

        self._cache_preferences()

        preferences = select_pro_preferences()
        self.modal_speed_control_key = preferences.modal_speed_control_key
        self.modal_speed = preferences.modal_speed
        self.modal_step_distance = preferences.modal_step_distance

        theme = context.preferences.themes["Default"].view_3d
        self.line_color = (*theme.view_overlay[:3], 1.0)

        self._setup_line_shader(context)
        self._line_handle = None

        self._handle = None
        self._line_handle = bpy.types.SpaceView3D.draw_handler_add(self._draw_line, (context,), "WINDOW", "POST_PIXEL")
        self._update_status_text(context)

    def _draw_line(self, context: Context) -> None:
        if not self.selection_center:
            return

        region = context.region
        rv3d = context.region_data
        assert region is not None and rv3d is not None and context.preferences is not None

        center_2d = view3d_utils.location_3d_to_region_2d(region, rv3d, self.selection_center)
        if not center_2d:
            return

        mouse_2d = (self.mouse_region_x, self.mouse_region_y)

        delta_x = mouse_2d[0] - center_2d[0]
        delta_y = mouse_2d[1] - center_2d[1]
        length = math.sqrt(delta_x * delta_x + delta_y * delta_y)
        if length < 1.0:
            return

        normal_x = -delta_y / length
        normal_y = delta_x / length
        ui_scale = context.preferences.system.ui_scale
        half_width = 1.0 * ui_scale

        positions = [
            (center_2d[0] + normal_x * half_width, center_2d[1] + normal_y * half_width),
            (center_2d[0] - normal_x * half_width, center_2d[1] - normal_y * half_width),
            (mouse_2d[0] + normal_x * half_width, mouse_2d[1] + normal_y * half_width),
            (mouse_2d[0] - normal_x * half_width, mouse_2d[1] - normal_y * half_width),
        ]
        line_dists = [0.0, 0.0, length, length]
        perp_dists = [half_width, -half_width, half_width, -half_width]

        try:
            gpu.state.blend_set("ALPHA")

            self._line_shader.bind()
            self._line_shader.uniform_float("color", self.line_color)
            self._line_shader.uniform_float("viewportSize", (region.width, region.height))
            self._line_shader.uniform_float("halfWidth", half_width)
            self._line_shader.uniform_float("dashLength", DASH_LENGTH * ui_scale)
            self._line_shader.uniform_float("smallGap", DASH_SMALL_GAP * ui_scale)
            self._line_shader.uniform_float("gapLength", DASH_GAP * ui_scale)
            self._line_shader.uniform_float("totalLength", length)

            batch = batch_for_shader(
                self._line_shader, "TRIS",
                {"pos": positions, "lineDist": line_dists, "perpDist": perp_dists},
                indices=[(0, 1, 2), (1, 3, 2)],
            )
            batch.draw(self._line_shader)

        finally:
            gpu.state.blend_set("NONE")

    def _is_slow(self, event: Event) -> bool:
        return (
            (self.modal_speed_control_key == "SHIFT" and event.shift)
            or (self.modal_speed_control_key == "CTRL" and event.ctrl)
        )

    def _speed(self, is_slow: bool) -> float:
        speed = self.modal_speed * SPEED_SCALE

        return speed / SLOW_SPEED_DIVISOR if is_slow else speed

    def _step_distance(self, is_slow: bool) -> float:
        return self.modal_step_distance * (SLOW_STEP_FACTOR if is_slow else 1)

    def _current_screen_radius(self, event: Event) -> float:
        if self.center_screen:
            return math.dist((event.mouse_region_x, event.mouse_region_y), self.center_screen[:])

        return self.base_screen_radius

    def _cleanup(self, context: Context) -> None:
        if self._line_handle:
            bpy.types.SpaceView3D.draw_handler_remove(self._line_handle, "WINDOW")
            self._line_handle = None
        super()._cleanup(context)
