# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from bpy.types import ID, WindowManager
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from .root_properties import SelectProObjectProperties, SelectProSceneProperties


# Select Pro registers its root properties at runtime, so the stubs do not include them.
# Every read goes through these functions, so that each value has a type. The property
# groups import this module, so this module imports their classes only for type checking.
def scene_properties(scene: ID | None) -> "SelectProSceneProperties":
    assert scene is not None

    return cast(Any, scene).select_pro


def object_properties(obj: ID | None) -> "SelectProObjectProperties":
    assert obj is not None

    return cast(Any, obj).select_pro


# The remembered operator settings are added to this group by name
# when each operator registers, so the group has no fixed type.
def window_manager_properties(window_manager: WindowManager | None) -> Any:
    assert window_manager is not None

    return cast(Any, window_manager).select_pro
