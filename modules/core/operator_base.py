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

from bpy.types import Context, Event, Operator
from bpy.props import BoolProperty, EnumProperty, StringProperty
from typing import TYPE_CHECKING, Any, Callable, TypedDict, NotRequired

from ... import HOST
from ...common.errors import report_error
from ...common.operators import OperatorResult
from ..preferences.preferences import select_pro_preferences
from ..properties.accessors import window_manager_properties
from ..properties.root_properties import SelectProWindowManagerProperties


# Each operator setting is declared as the property function to call, its arguments, and
# whether its value is remembered between double-click runs. Modal operators show the
# settings marked `ui_display` in the header, and change them with the `keybind` key.
class OperatorSetting(TypedDict):
    type: Callable[..., Any]
    pinned: bool
    kwargs: dict[str, Any]
    keybind: NotRequired[str]
    ui_display: NotRequired[bool]
    ui_condition: NotRequired[Callable[[Any], bool]]
    ui_format: NotRequired[str]


_REMEMBERED_TYPE_OVERRIDES: dict[Callable[..., Any], Callable[..., Any]] = {
    EnumProperty: StringProperty,
}

REMEMBERED_INITIALIZED_KEYS: set[str] = set()


def _remembered_prefix(cls: type[Operator]) -> str:
    return cls.bl_idname.split(".", 1)[1].removeprefix("select_pro_")


def operator_settings(cls: type[Operator]) -> dict[str, OperatorSetting]:
    return getattr(cls, "_properties", {})


def register_operator(cls: type[Operator]) -> None:
    if not hasattr(cls, "__annotations__"):
        cls.__annotations__ = {}

    cls.__annotations__["invoked_via_double_click"] = BoolProperty(
        name="Invoked via Double Click",
        description="Indicates this operator was invoked from the double click dispatch",
        default=False,
        options={"HIDDEN", "SKIP_SAVE"}
    )

    for property_name, config in operator_settings(cls).items():
        cls.__annotations__[property_name] = config["type"](**config["kwargs"])

    bpy.utils.register_class(cls)

    # Each pinned setting is remembered in a window manager property, so a double-click run can start from the last one.
    remembered = SelectProWindowManagerProperties
    prefix = _remembered_prefix(cls)
    pinned = [(name, setting) for name, setting in operator_settings(cls).items() if setting["pinned"]]

    if not pinned:
        return

    # The remembered properties start at their types' defaults, not the operator's. So nothing is
    # restored until a double-click run has saved its settings, and this flag records that it has.
    initialized_key = f"{prefix}_initialized"
    setattr(remembered, initialized_key, BoolProperty(default=False))
    REMEMBERED_INITIALIZED_KEYS.add(initialized_key)
    # The remembered properties are created without the settings' arguments.
    # An enum needs its items, so an enum setting is remembered as a string.
    for property_name, config in pinned:
        setting_type = _REMEMBERED_TYPE_OVERRIDES.get(config["type"], config["type"])
        setattr(remembered, f"{prefix}_{property_name}", setting_type())


def unregister_operator(cls: type[Operator]) -> None:
    bpy.utils.unregister_class(cls)

    remembered = SelectProWindowManagerProperties
    prefix = _remembered_prefix(cls)
    pinned = [(name, config) for name, config in operator_settings(cls).items() if config["pinned"]]

    if not pinned:
        return

    initialized_key = f"{prefix}_initialized"
    delattr(remembered, initialized_key)
    REMEMBERED_INITIALIZED_KEYS.discard(initialized_key)
    for property_name, _ in pinned:
        delattr(remembered, f"{prefix}_{property_name}")


class SelectProOperatorBase(bpy.types.Operator):
    bl_options = {"REGISTER", "UNDO"}

    # Each operator declares `_properties`, and `register_operator` adds
    # `invoked_via_double_click`, so both are declared here only for type checking.
    if TYPE_CHECKING:
        _properties: dict[str, OperatorSetting]
        invoked_via_double_click: bool

    # If an operator called from the double-click dispatch finishes in `invoke`, the dispatch removes its Adjust
    # Last Operation panel. So `invoke` adds a modal handler, and `modal` finishes the operator at the next event.
    def modal(self, context: Context, event: Event) -> OperatorResult:
        return {"FINISHED"}

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        try:
            self._on_invoke(context, event)
            self._restore_pinned_properties(context)
            result = self.execute(context)

            if "CANCELLED" in result:
                return {"CANCELLED"}

            assert context.window_manager is not None
            context.window_manager.modal_handler_add(self)

            return {"RUNNING_MODAL"}
        except Exception as exc:
            report_error(context, HOST, exc)

            return {"CANCELLED"}

    def _on_invoke(self, context: Context, event: Event) -> None:
        pass

    def _restore_pinned_properties(self, context: Context) -> None:
        if not self.invoked_via_double_click:
            return

        preferences = select_pro_preferences()
        if not preferences.remember_double_click_operator_settings:
            return

        if not hasattr(self.__class__, "_properties"):
            return

        remembered = window_manager_properties(context.window_manager)
        prefix = _remembered_prefix(self.__class__)

        if not getattr(remembered, f"{prefix}_initialized", False):
            return

        for property_name, config in self.__class__._properties.items():
            if not config["pinned"]:
                continue
            setting_name = f"{prefix}_{property_name}"
            if hasattr(remembered, setting_name):
                setattr(self, property_name, getattr(remembered, setting_name))

    def _save_pinned_properties(self, context: Context) -> None:
        if not hasattr(self.__class__, "_properties"):
            return

        if not self.invoked_via_double_click:
            return

        preferences = select_pro_preferences()
        if not preferences.remember_double_click_operator_settings:
            return

        pinned = [(name, config) for name, config in self.__class__._properties.items() if config["pinned"]]
        if not pinned:
            return

        remembered = window_manager_properties(context.window_manager)
        prefix = _remembered_prefix(self.__class__)
        setattr(remembered, f"{prefix}_initialized", True)

        for property_name, _ in pinned:
            setattr(remembered, f"{prefix}_{property_name}", getattr(self, property_name))
