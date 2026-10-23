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

from bpy.types import Context, UILayout
from typing import Any, Literal, TypedDict
from collections.abc import Callable, Sequence

from ...common.host import Icon, log
from .operator_tables import OperatorEntry


# A condition decides whether an item is drawn in the current context.
Condition = Callable[[Context], bool]


class MenuLink(TypedDict):
    name: str
    text: str | None
    icon: Icon


MenuItem = (
    tuple[Literal["separator"], Condition | None]
    | tuple[Literal["menu"], MenuLink]
    | tuple[Literal["operator"], OperatorEntry | None | tuple[OperatorEntry | None, Condition]]
)


# A parameter that cannot be set, such as an enum value that depends on the context, is skipped so
# the rest of the menu is still drawn. A dictionary value sets the properties of a pointer property.
def set_operator_properties(operator: Any, entry: OperatorEntry) -> None:
    for parameter, value in entry.get("params", {}).items():
        try:
            if isinstance(value, dict):
                pointer = getattr(operator, parameter)
                for nested_parameter, nested_value in value.items():
                    setattr(pointer, nested_parameter, nested_value)
            else:
                setattr(operator, parameter, value)
        except (AttributeError, TypeError, ValueError) as error:
            log(f"Failed to set {entry['operator']} parameter '{parameter}': {error}")


class SimpleMenuBase(bpy.types.Menu):
    def _draw_operator(
        self, context: Context, layout: UILayout, data: OperatorEntry | None | tuple[OperatorEntry | None, Condition]
    ) -> None:
        if isinstance(data, tuple):
            operator_data, condition = data
            if not condition(context):
                return
        else:
            operator_data = data

        if operator_data is None:
            return

        if operator_data["invoke"]:
            layout.operator_context = "INVOKE_DEFAULT"
        else:
            layout.operator_context = "EXEC_DEFAULT"

        operator = layout.operator(operator_data["operator"], text=operator_data["text"], icon=operator_data["icon"])
        set_operator_properties(operator, operator_data)

    def _draw_menu(self, layout: UILayout, data: MenuLink) -> None:
        layout.menu(data["name"], text=data["text"], icon=data["icon"])

    def _draw_items(self, items: Sequence[MenuItem], context: Context) -> None:
        layout = self.layout
        assert layout is not None

        for item in items:
            match item:
                case ("separator", cond):
                    if cond is not None and not cond(context):
                        continue
                    layout.separator()
                case ("menu", link):
                    self._draw_menu(layout, link)
                case ("operator", data):
                    self._draw_operator(context, layout, data)
