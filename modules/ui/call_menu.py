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

from ...common import usage_stats
from ...common.operators import OperatorResult


class WM_OT_select_pro_call_menu(bpy.types.Operator):
    bl_options = {"INTERNAL"}
    bl_idname = "wm.select_pro_call_menu"
    bl_label = "Open Select Pro Menu"
    bl_description = "Open the named Select Pro menu, or pie menu"

    # This operator only opens a menu, so the menu is counted instead of the operator, to show which menu was used.
    count_usage = False

    name: bpy.props.StringProperty(name="Name")

    # If a keymap item leaves a property unset, Blender uses the value from the operator's last run. The menu binding
    # leaves `pie` unset, so `pie` is not remembered, to stop the menu opening as a pie after the pie binding has run.
    pie: bpy.props.BoolProperty(name="Pie Menu", options={"SKIP_SAVE"})

    def execute(self, context: Context) -> OperatorResult:
        if self.pie:
            bpy.ops.wm.call_menu_pie(name=self.name)
        else:
            bpy.ops.wm.call_menu(name=self.name)

        usage_stats.count_menu(self.name)

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(WM_OT_select_pro_call_menu)


def unregister() -> None:
    bpy.utils.unregister_class(WM_OT_select_pro_call_menu)
