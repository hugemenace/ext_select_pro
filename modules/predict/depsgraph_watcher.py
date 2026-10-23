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

from bpy.types import Scene, Depsgraph

from . import prediction_cache


# In object mode, an update to any object or to the scene marks the predictions stale. In the other modes, only
# an update to the type of data being edited does, so that an unrelated change such as a moving light keeps them.
_RELEVANT_TYPES = {
    "OBJECT":        (bpy.types.Object, bpy.types.Scene),
    "EDIT_MESH":     (bpy.types.Mesh,),
    "EDIT_CURVE":    (bpy.types.Curve,),
    "EDIT_ARMATURE": (bpy.types.Armature,),
    "EDIT_LATTICE":  (bpy.types.Lattice,),
    "POSE":          (bpy.types.Armature,),
}


@bpy.app.handlers.persistent
def _on_depsgraph_update(scene: Scene, depsgraph: Depsgraph) -> None:
    context = bpy.context
    mode = getattr(context, "mode", None)

    if mode not in _RELEVANT_TYPES:
        return

    relevant_types = _RELEVANT_TYPES[mode]

    for update in depsgraph.updates:
        if isinstance(update.id, relevant_types):
            prediction_cache.mark_stale(mode)
            # The UV Editor is also in edit mesh mode, and the handler's context cannot
            # tell which editor is in use, so the UV predictions are marked stale too.
            if mode == "EDIT_MESH":
                prediction_cache.mark_stale("EDIT_UV")

            return


def register() -> None:
    if _on_depsgraph_update not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph_update)


def unregister() -> None:
    if _on_depsgraph_update in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_on_depsgraph_update)
