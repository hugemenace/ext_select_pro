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

from bpy.types import Context


class SELECT_PRO_MT_options(bpy.types.Menu):
    bl_label = "Options"
    bl_idname = "SELECT_PRO_MT_options"

    def draw(self, context: Context) -> None:
        assert self.layout is not None
        self.layout.operator("wm.select_pro_reset_double_click_defaults", icon="LOOP_BACK")
        self.layout.operator("wm.select_pro_reset_prediction_cache", icon="TEMP")


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_options)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_options)
