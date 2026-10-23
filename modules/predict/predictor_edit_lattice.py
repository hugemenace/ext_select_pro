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

from bpy.types import Context

from .. import native
from . import predictor_base
from .predictor_base import PredictionMetadata


class NativeEditLatticePredictor(predictor_base.PredictorBase):
    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        lattice = metadata["lattice_data"]
        assert lattice is not None
        points = lattice.points

        select = np.array([1 if point.select else 0 for point in points], dtype=np.uint8)
        analyser = native.EditLatticeAnalyser()
        analyser.set_points(select)
        analyser.set_dimensions(lattice.points_u, lattice.points_v, lattice.points_w)
        tokens = analyser.analyse()

        self._store_tokens(tokens)
