# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from typing import TypedDict
from collections.abc import Iterable
from bpy.types import Object, Context


class PredictionMetadata(TypedDict):
    context_object: Object | None
    active_object: Object | None
    selected_objects: list[Object]
    view_layer_objects: list[Object]


class PredictorBase:
    def __init__(self) -> None:
        self.tokens: list[str] = []

    def reset(self) -> None:
        self.tokens = []

    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        pass

    def get_tokens(self) -> list[str]:
        return self.tokens

    def _store_tokens(self, tokens: Iterable[str]) -> None:
        for token in tokens:
            self.tokens.append(token.upper())
