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

from functools import cache
from gpu.types import GPUShader
from bpy.types import Context, Event
from bpy.props import BoolProperty, IntProperty, FloatProperty

from ... import HOST
from ...common.errors import report_error
from ...common.operators import OperatorResult
from ...common.units import format_angle, format_length
from ..preferences.preferences import select_pro_preferences
from .operator_base import SelectProOperatorBase, operator_settings


_DASHED_LINE_VERT = """
void main() {
    gl_Position = vec4(
        (pos.x / viewportSize.x) * 2.0 - 1.0,
        (pos.y / viewportSize.y) * 2.0 - 1.0,
        0.0, 1.0
    );
    lineDistOut = lineDist;
    perpDistOut = perpDist;
}
"""

_DASHED_LINE_FRAG = """
void main() {
    float perp_alpha = 1.0 - smoothstep(halfWidth - 1.0, halfWidth, abs(perpDistOut));
    float period = dashLength * 2.0 + smallGap + gapLength;
    float t = mod(totalLength - lineDistOut, period);
    float dash1 = smoothstep(0.0, 1.0, t) * smoothstep(dashLength, dashLength - 1.0, t);
    float t2 = t - (dashLength + smallGap);
    float dash2 = smoothstep(0.0, 1.0, t2) * smoothstep(dashLength, dashLength - 1.0, t2);
    float dash_alpha = max(dash1, dash2);
    fragColor = vec4(color.rgb, color.a * perp_alpha * dash_alpha);
}
"""


# `create_from_info` needs an active GPU context, so the shader is built on its first draw instead
# of in `invoke`. The shader holds no state, so one cached instance is used for every draw.
@cache
def dashed_line_shader() -> GPUShader:
    # The stubs declare no arguments, but Blender requires the interface's name.
    vert_out = gpu.types.GPUStageInterfaceInfo("dashed_line_iface")  # pyright: ignore[reportCallIssue]
    vert_out.smooth("FLOAT", "lineDistOut")
    vert_out.smooth("FLOAT", "perpDistOut")

    shader_info = gpu.types.GPUShaderCreateInfo()
    shader_info.vertex_in(0, "VEC2", "pos")
    shader_info.vertex_in(1, "FLOAT", "lineDist")
    shader_info.vertex_in(2, "FLOAT", "perpDist")
    shader_info.push_constant("VEC4", "color")
    shader_info.push_constant("VEC2", "viewportSize")
    shader_info.push_constant("FLOAT", "halfWidth")
    shader_info.push_constant("FLOAT", "dashLength")
    shader_info.push_constant("FLOAT", "smallGap")
    shader_info.push_constant("FLOAT", "gapLength")
    shader_info.push_constant("FLOAT", "totalLength")
    shader_info.vertex_out(vert_out)
    shader_info.fragment_out(0, "VEC4", "fragColor")
    shader_info.vertex_source(_DASHED_LINE_VERT)
    shader_info.fragment_source(_DASHED_LINE_FRAG)

    return gpu.shader.create_from_info(shader_info)


_KEYBIND_SYMBOLS = {
    "A": "🄰", "B": "🄱", "C": "🄲", "D": "🄳", "E": "🄴", "F": "🄵", "G": "🄶",
    "H": "🄷", "I": "🄸", "J": "🄹", "K": "🄺", "L": "🄻", "M": "🄼", "N": "🄽",
    "O": "🄾", "P": "🄿", "Q": "🅀", "R": "🅁", "S": "🅂", "T": "🅃", "U": "🅄",
    "V": "🅅", "W": "🅆", "X": "🅇", "Y": "🅈", "Z": "🅉",
}
# The status text lists numbers before toggles, and any other property after them.
STATUS_ORDER = (IntProperty, FloatProperty, BoolProperty)


def _status_order(property_type: object) -> int:
    return STATUS_ORDER.index(property_type) if property_type in STATUS_ORDER else len(STATUS_ORDER)


class SelectProModalBase(SelectProOperatorBase):
    bl_options = {"BLOCKING", "REGISTER", "UNDO"}

    def modal(self, context: Context, event: Event) -> OperatorResult:
        try:
            result = self._on_modal(context, event)
            if "RUNNING_MODAL" in result:
                self._update_status_text(context)

            return result
        except Exception as exc:
            try:
                self._cleanup(context)
            except Exception:
                pass
            report_error(context, HOST, exc)

            return {"CANCELLED"}

    def _cache_preferences(self) -> None:
        preferences = select_pro_preferences()
        self.complete_on_mouse_release = preferences.complete_on_mouse_release

    def _on_modal(self, context: Context, event: Event) -> OperatorResult:
        return {"RUNNING_MODAL"}

    def _handle_confirm_cancel(self, context: Context, event: Event) -> OperatorResult | None:
        if event.type == "LEFTMOUSE" and event.value == ("RELEASE" if self.complete_on_mouse_release else "PRESS"):
            self._save_pinned_properties(context)
            self._cleanup(context)

            return {"FINISHED"}

        if event.type in {"RIGHTMOUSE", "ESC"}:
            self._cancel(context)

            return {"CANCELLED"}

        return None

    def _keybind_pressed(self, property_name: str, event: Event) -> bool:
        setting = operator_settings(self.__class__).get(property_name)
        keybind = setting.get("keybind", "") if setting is not None else ""

        return bool(keybind) and event.type == keybind and event.value == "PRESS"

    def _clamp_value(
        self, property_name: str, value: float, fallback_min: float = -math.inf, fallback_max: float = math.inf
    ) -> float:
        setting = operator_settings(self.__class__).get(property_name)
        kwargs = setting["kwargs"] if setting is not None else {}
        low = kwargs.get("min", fallback_min)
        high = kwargs.get("max", fallback_max)

        return max(low, min(high, value))

    def _update_status_text(self, context: Context) -> None:
        assert context.area is not None and context.workspace is not None

        if not hasattr(self.__class__, "_properties"):
            context.area.header_text_set(self.bl_label)
            context.workspace.status_text_set(None)

            return

        visible = [
            (key, setting) for key, setting in self.__class__._properties.items()
            if setting.get("ui_display") and ("ui_condition" not in setting or setting["ui_condition"](self))
        ]
        visible.sort(key=lambda item: _status_order(item[1]["type"]))

        parts: list[str] = []
        for property_name, config in visible:
            property_type = config["type"]
            name = config["kwargs"].get("name", property_name)
            value = getattr(self, property_name)
            symbol = _KEYBIND_SYMBOLS.get(config.get("keybind", ""), "")
            ui_format = config.get("ui_format")

            if property_type is BoolProperty:
                entry = f"{name} ({'On' if value else 'Off'})"
            elif ui_format == "length":
                entry = f"{name}: {format_length(value)}"
            elif ui_format == "angle":
                entry = f"{name}: {format_angle(value)}"
            elif property_type is FloatProperty:
                entry = f"{name}: {value:.2f}"
            else:
                entry = f"{name}: {value}"

            if symbol:
                entry = f"{symbol} {entry}"

            parts.append(entry)

        status_text = "   ".join(parts)
        header_text = f"{self.bl_label}  |  {status_text}" if parts else self.bl_label
        context.area.header_text_set(header_text)
        context.workspace.status_text_set(status_text)

    def _cancel(self, context: Context) -> None:
        self._cleanup(context)

    def _cleanup(self, context: Context) -> None:
        if self._handle:
            bpy.types.SpaceView3D.draw_handler_remove(self._handle, "WINDOW")
            self._handle = None
        assert context.area is not None and context.workspace is not None
        context.area.header_text_set(None)
        context.workspace.status_text_set(None)
        context.area.tag_redraw()
