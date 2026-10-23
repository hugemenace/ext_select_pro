# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import numpy as np

from typing import cast
from bpy.types import Context
from bmesh.types import BMLoopUV, BMLayerItem

from .. import native
from . import predictor_base
from .predictor_base import PredictionMetadata
from ...common.polling import get_uv_select_mode
from ...common.uv_selection import (
    active_uv_layer, visible_uv_faces, is_uv_vertex_selected, is_uv_edge_selected, is_uv_face_selected,
)


class NativeEditUvPredictor(predictor_base.PredictorBase):
    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        bm = metadata["bmesh_object"]
        assert bm is not None
        active_layer = active_uv_layer(bm)
        assert context.tool_settings is not None
        sync = context.tool_settings.use_uv_select_sync

        bm.verts.index_update()
        bm.edges.index_update()

        faces = visible_uv_faces(bm, sync) if active_layer is not None else []

        # The layer is only read for the loops of `faces`, which is empty without a UV map.
        uv_layer = cast("BMLayerItem[BMLoopUV]", active_layer)
        loops = [loop for face in faces for loop in face.loops]
        loop_count = len(loops)

        loop_offsets = np.zeros(len(faces) + 1, dtype=np.int32)
        np.cumsum([len(face.loops) for face in faces], out=loop_offsets[1:])

        vert_indices = np.fromiter((loop.vert.index for loop in loops), dtype=np.int32, count=loop_count)
        edge_indices = np.fromiter((loop.edge.index for loop in loops), dtype=np.int32, count=loop_count)
        uvs = np.fromiter(
            (coordinate for loop in loops for coordinate in loop[uv_layer].uv), dtype=np.float32, count=loop_count * 2
        )
        positions = np.fromiter(
            (coordinate for loop in loops for coordinate in loop.vert.co), dtype=np.float32, count=loop_count * 3
        )
        vert_select = np.fromiter(
            (is_uv_vertex_selected(loop, uv_layer, sync) for loop in loops), dtype=np.uint8, count=loop_count
        )
        edge_select = np.fromiter(
            (is_uv_edge_selected(loop, uv_layer, sync) for loop in loops), dtype=np.uint8, count=loop_count
        )
        pins = np.fromiter((loop[uv_layer].pin_uv for loop in loops), dtype=np.uint8, count=loop_count)
        face_select = np.fromiter(
            (is_uv_face_selected(face, uv_layer, sync) for face in faces), dtype=np.uint8, count=len(faces)
        )

        analyser = native.EditUvAnalyser()
        analyser.set_loops(
            vert_indices,
            edge_indices,
            uvs.reshape((loop_count, 2)),
            positions.reshape((loop_count, 3)),
            vert_select,
            edge_select,
            pins,
        )
        analyser.set_faces(face_select, loop_offsets)
        uv_select_mode = get_uv_select_mode(context)
        assert uv_select_mode is not None
        mode_flags = {
            "VERTEX": analyser.MODE_VERTEX, "EDGE": analyser.MODE_EDGE, "FACE": analyser.MODE_FACE,
            "ISLAND": analyser.MODE_ISLAND,
        }
        analyser.set_mode(mode_flags[uv_select_mode] | (analyser.MODE_SYNC if sync else 0))
        tokens = analyser.analyse()

        self._store_tokens(tokens)
