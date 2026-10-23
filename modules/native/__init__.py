# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from pathlib import Path
from typing import TYPE_CHECKING

from ...common.native import load_into, binary_path


# `register()` adds the native module's exports to this module's globals.
# These declarations give them types and have no runtime definition.
if TYPE_CHECKING:
    from typing import Any

    def version() -> str: ...

    def strip_common_affixes(name: str) -> str: ...

    def levenshtein_distance(first: str, second: str) -> int: ...

    # Array arguments are NumPy arrays of the dtype named in the Rust signature.
    class ObjectAnalyser:
        FLAG_SELECTED: int

        def set_objects(
            self,
            names: list[str],
            types: list[str],
            flags: Any,
            dimensions_x: Any,
            dimensions_y: Any,
            dimensions_z: Any,
            has_materials: Any,
            has_modifiers: Any,
        ) -> None: ...

        def set_scene(self, has_active_camera: bool) -> None: ...
        def set_active_index(self, index: int) -> None: ...

        def set_active_data(
            self,
            light_type: str,
            has_materials: bool,
            data_users: int,
            dimension_x: float,
            dimension_y: float,
            dimension_z: float,
        ) -> None: ...

        def set_active_hierarchy(
            self,
            children: int,
            children_have_children: bool,
            has_parent: bool,
            parent_has_parent: bool,
            sibling_count: int,
        ) -> None: ...

        def set_active_location(self, x: float, y: float, z: float) -> None: ...
        def set_active_rotation(self, mode: str, w: float, x: float, y: float, z: float) -> None: ...
        def set_active_scale(self, x: float, y: float, z: float) -> None: ...
        def analyse(self) -> list[str]: ...

ORDER = -90

NATIVE_AVAILABLE: bool = False


def native_path() -> Path:
    return binary_path(Path(__file__).parent)


def register() -> None:
    global NATIVE_AVAILABLE

    # Other groups import `NATIVE_AVAILABLE` by name, so it keeps a constant's name although registration sets it.
    NATIVE_AVAILABLE = load_into(globals())  # pyright: ignore[reportConstantRedefinition]
