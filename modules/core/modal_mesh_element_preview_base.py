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


import bpy
import gpu

from bmesh.types import BMEdge
from collections.abc import Iterable
from bpy.types import Object, Context

from ...common import drawing
from .modal_base import SelectProModalBase


# Previewed edges are drawn this many pixels wider than the theme's edge width.
EDGE_WIDTH_PADDING = 2
# Secondary edges are drawn with this share of the edge colour's alpha.
SECONDARY_EDGE_ALPHA = 0.25


class SelectProMeshElementPreviewModalBase(SelectProModalBase):
    def _setup_mesh_element_preview_state(self, context: Context) -> None:
        self._cache_preferences()

        self._preview_edge_coords: list[tuple[float, ...]] = []
        self._preview_secondary_edge_coords: list[tuple[float, ...]] = []
        self._handle = None

        assert context.preferences is not None
        theme = context.preferences.themes[0].view_3d
        self.edge_color = (*theme.edge_mode_select[:3], 1.0)
        self._line_size = float(theme.edge_width)

        self._handle = bpy.types.SpaceView3D.draw_handler_add(self._draw_preview, (context,), "WINDOW", "POST_VIEW")

    def _set_preview_edges(self, edges: Iterable[BMEdge], obj: Object) -> None:
        matrix = obj.matrix_world
        self._preview_edge_coords = []

        for edge in edges:
            self._preview_edge_coords.append((matrix @ edge.verts[0].co)[:])
            self._preview_edge_coords.append((matrix @ edge.verts[1].co)[:])

    def _set_preview_secondary_edges(self, edges: Iterable[BMEdge], obj: Object) -> None:
        matrix = obj.matrix_world
        self._preview_secondary_edge_coords = []

        for edge in edges:
            self._preview_secondary_edge_coords.append((matrix @ edge.verts[0].co)[:])
            self._preview_secondary_edge_coords.append((matrix @ edge.verts[1].co)[:])

    def _draw_preview(self, context: Context) -> None:
        if not self._preview_edge_coords and not self._preview_secondary_edge_coords:
            return

        region = context.region
        assert region is not None

        try:
            gpu.state.blend_set("ALPHA")

            if self._preview_secondary_edge_coords:
                secondary_color = (*self.edge_color[:3], self.edge_color[3] * SECONDARY_EDGE_ALPHA)
                drawing.draw_lines(
                    self._preview_secondary_edge_coords, secondary_color, self._line_size + EDGE_WIDTH_PADDING, region,
                )

            if self._preview_edge_coords:
                drawing.draw_lines(
                    self._preview_edge_coords, self.edge_color, self._line_size + EDGE_WIDTH_PADDING, region,
                )

        finally:
            gpu.state.blend_set("NONE")
