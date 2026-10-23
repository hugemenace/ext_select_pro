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

from typing import Any
from bpy.types import Context
from numpy.typing import NDArray

from .. import native
from . import predictor_base
from ...common.polling import ctx_object
from .predictor_base import PredictionMetadata


_HANDLE_TYPE_MAP = {"FREE": 0, "AUTO": 1, "VECTOR": 2, "ALIGNED": 3, "AUTO_CLAMPED": 4}


class NativeEditCurvePredictor(predictor_base.PredictorBase):
    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        curve = metadata["curve_data"]
        assert curve is not None

        spline_types = [curve_spline.type for curve_spline in curve.splines]

        bezier_control_point_selection_parts   = []
        bezier_left_handle_selection_parts   = []
        bezier_right_handle_selection_parts   = []
        nurbs_poly_selection_parts   = []
        all_radii_parts       = []
        all_weights_parts     = []
        all_tilts_parts       = []
        bezier_handle_code_parts = []
        point_counts: list[int] = []
        position_parts = []
        left_handle_parts = []
        right_handle_parts = []
        hidden_parts = []
        reference_selection_parts = []
        selection_parts = []

        for spline in curve.splines:
            if spline.type == "BEZIER":
                points = spline.bezier_points
                count = len(points)
                point_counts.append(count)
                if count == 0:
                    continue

                control_point_selection  = np.empty(count, dtype=np.uint8)
                left_handle_selection  = np.empty(count, dtype=np.uint8)
                right_handle_selection  = np.empty(count, dtype=np.uint8)
                radii   = np.empty(count, dtype=np.float32)
                weights = np.empty(count, dtype=np.float32)
                tilts   = np.empty(count, dtype=np.float32)

                points.foreach_get("select_control_point", control_point_selection)
                points.foreach_get("select_left_handle",   left_handle_selection)
                points.foreach_get("select_right_handle",  right_handle_selection)
                points.foreach_get("radius",               radii)
                points.foreach_get("weight_softbody",      weights)
                points.foreach_get("tilt",                 tilts)

                positions = np.empty(count * 3, dtype=np.float32)
                left_handles = np.empty(count * 3, dtype=np.float32)
                right_handles = np.empty(count * 3, dtype=np.float32)
                hidden = np.empty(count, dtype=np.uint8)
                points.foreach_get("co", positions)
                points.foreach_get("handle_left", left_handles)
                points.foreach_get("handle_right", right_handles)
                points.foreach_get("hide", hidden)

                position_parts.append(positions)
                left_handle_parts.append(left_handles)
                right_handle_parts.append(right_handles)
                hidden_parts.append(hidden)
                # Blender's Select Similar takes a Bezier point as selected only if its left handle is selected.
                reference_selection_parts.append(left_handle_selection)
                selection_parts.append(control_point_selection)

                # The stubs only accept number sequences, but `foreach_get` also fills a list of strings.
                left_handle_types = [""] * count
                right_handle_types = [""] * count
                points.foreach_get("handle_left_type",  left_handle_types)  # pyright: ignore[reportArgumentType]
                points.foreach_get("handle_right_type", right_handle_types)  # pyright: ignore[reportArgumentType]

                left_handle_codes = np.fromiter(
                    (_HANDLE_TYPE_MAP.get(handle_type, 0) for handle_type in left_handle_types),
                    dtype=np.int32,
                    count=count,
                )
                right_handle_codes = np.fromiter(
                    (_HANDLE_TYPE_MAP.get(handle_type, 0) for handle_type in right_handle_types),
                    dtype=np.int32,
                    count=count,
                )

                bezier_control_point_selection_parts.append(control_point_selection)
                bezier_left_handle_selection_parts.append(left_handle_selection)
                bezier_right_handle_selection_parts.append(right_handle_selection)
                all_radii_parts.append(radii)
                all_weights_parts.append(weights)
                all_tilts_parts.append(tilts)
                # Each pair of handle types has its own code, so a point's two handle types compare as one value.
                bezier_handle_code_parts.append(left_handle_codes * len(_HANDLE_TYPE_MAP) + right_handle_codes)
            else:
                points = spline.points
                count = len(points)
                point_counts.append(count)
                if count == 0:
                    continue

                selected     = np.empty(count, dtype=np.uint8)
                radii   = np.empty(count, dtype=np.float32)
                weights = np.empty(count, dtype=np.float32)
                tilts   = np.empty(count, dtype=np.float32)

                points.foreach_get("select", selected)
                points.foreach_get("radius", radii)
                points.foreach_get("weight", weights)
                points.foreach_get("tilt",   tilts)

                # Each point's position has a fourth value, its NURBS weight.
                coordinates = np.empty(count * 4, dtype=np.float32)
                hidden = np.empty(count, dtype=np.uint8)
                points.foreach_get("co", coordinates)
                points.foreach_get("hide", hidden)

                position_parts.append(coordinates.reshape(count, 4)[:, :3].ravel())
                left_handle_parts.append(np.zeros(count * 3, dtype=np.float32))
                right_handle_parts.append(np.zeros(count * 3, dtype=np.float32))
                hidden_parts.append(hidden)
                reference_selection_parts.append(selected)
                selection_parts.append(selected)

                nurbs_poly_selection_parts.append(selected)
                all_radii_parts.append(radii)
                all_weights_parts.append(weights)
                all_tilts_parts.append(tilts)

        def _concat(parts: list[NDArray[Any]], dtype: type[np.generic]) -> NDArray[Any]:
            return (
                np.concatenate(parts).astype(dtype, copy=False)
                if parts
                else np.array([], dtype=dtype)
            )

        analyser = native.EditCurveAnalyser()
        analyser.set_spline_types(spline_types)
        analyser.set_bezier(
            _concat(bezier_control_point_selection_parts,     np.uint8),
            _concat(bezier_left_handle_selection_parts,     np.uint8),
            _concat(bezier_right_handle_selection_parts,     np.uint8),
            _concat(bezier_handle_code_parts, np.int32),
        )
        analyser.set_nurb_poly(_concat(nurbs_poly_selection_parts, np.uint8))
        analyser.set_point_properties(
            _concat(all_radii_parts,   np.float32),
            _concat(all_weights_parts, np.float32),
            _concat(all_tilts_parts,   np.float32),
        )
        analyser.set_spline_points(point_counts, [spline.use_cyclic_u for spline in curve.splines])
        analyser.set_point_geometry(
            _concat(position_parts, np.float32),
            _concat(left_handle_parts, np.float32),
            _concat(right_handle_parts, np.float32),
        )
        analyser.set_point_states(
            _concat(hidden_parts, np.uint8),
            _concat(reference_selection_parts, np.uint8),
            _concat(selection_parts, np.uint8),
        )
        analyser.set_object_matrix([row[:] for row in ctx_object(context).matrix_world.to_3x3()])
        tokens = analyser.analyse()

        self._store_tokens(tokens)
