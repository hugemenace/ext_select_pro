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
import time

from bpy.types import Context

from ...common.polling import get_mode
from ...common.units import format_time_ago
from ..properties.saved_selections import matching_saved_selections


class SELECT_PRO_MT_manage_selections(bpy.types.Menu):
    bl_idname = "SELECT_PRO_MT_manage_selections"
    bl_label = "Manage Selections"

    def draw(self, context: Context) -> None:
        layout = self.layout
        assert layout is not None
        layout.operator_context = "INVOKE_DEFAULT"

        matching = matching_saved_selections(context, get_mode(context))
        now = int(time.time())

        layout.operator("view3d.select_pro_save_selection", icon="ADD")

        if matching:
            layout.separator()
            for index, saved in reversed(matching):
                label = f"{saved.name} — {format_time_ago(now - saved.timestamp)}" if saved.timestamp else saved.name
                operator = layout.operator("view3d.select_pro_recall_selection", text=label, icon="RECOVER_LAST")
                operator.selection_index = index
            layout.separator()
            layout.operator("view3d.select_pro_clear_saved_selections", icon="TRASH")


def register() -> None:
    bpy.utils.register_class(SELECT_PRO_MT_manage_selections)


def unregister() -> None:
    bpy.utils.unregister_class(SELECT_PRO_MT_manage_selections)
