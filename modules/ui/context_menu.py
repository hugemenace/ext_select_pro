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

from bpy.types import Menu, Context

from ..preferences.preferences import select_pro_preferences


CONTEXT_MENUS = (bpy.types.VIEW3D_MT_object_context_menu, bpy.types.VIEW3D_MT_edit_mesh_context_menu)


def context_menu(self: Menu, context: Context) -> None:
    assert self.layout is not None
    self.layout.separator()
    self.layout.menu("SELECT_PRO_MT_predict", icon="SHADERFX", text="Select Pro")


def register() -> None:
    if select_pro_preferences().enable_context_menu:
        for menu in CONTEXT_MENUS:
            menu.append(context_menu)


def unregister() -> None:
    for menu in CONTEXT_MENUS:
        menu.remove(context_menu)
