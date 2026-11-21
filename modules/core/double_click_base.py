#
#     ▗ ▐▖  ▂▏  ▃▅ ▄▇▛▀▔
#    ▕█▁█▏▟▘▓▌▗▓▀▁ █▙▅▏
#    ▟█▜▓▕█▕█▘▓▘▝▒▏█▒▃▄▖ ▂           ▁  ▂▂▃▅▆▇▛
#    ▟▌▟▌▕█▓▀ ▜▅▆▛ ▀▀▔▔ ▟▓▏  ▅▅   ▄▇█▓▀▐██▛▀▀▔
#    ▔▏▓▘▕▃   ▁▂▂▄▄ ▃  ▗█▛  ▟█▓ ▕██▀▔  ▓█▂▃▖
#   ▗▆▖  ▓█▏▗▇█▒▛▀▔▐█▙ ▟▓▏ ▟█▜█▂▟█▏    ██▀▀▔
#   ███▏▟██▏▟█▒▂▂  ▓██▌█▛▗▆███▒▛▜█▄▂▂▃▃█▙▄▄▄▄▏
#  ▗██▒▓███▏██▓▛▘ ▕█████▌▐█▀▔▐█▙ ▀▜▓▛▀▔▀▀▀▀▔▔
#  ▟█▘██▛▓█▏█▙▂▂▃▃▕██░██▏▝▘  ▕██
#  █▌ ▝▘ ██▏▜▛▛▀▀▔ ▔▔ ▐█▏
#  ▝▏    ▜█▖
#        ▝█▏
#
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import bpy

from typing import Any
from bpy.types import Context, Event, Operator

from ... import HOST
from ...common.preferences import Choice
from ...common.errors import reports_errors
from ...common.polling import ctx_active_object
from ...common.operators import OperatorResult, run_operator
from ..preferences.preferences import select_pro_preferences
from ..config.double_click import DOUBLE_CLICK_FAILED, ITEMS, ClickValue, DoubleClickItem


class SelectProDoubleClickBase(Operator):
    bl_label = "Double-Click Tool"
    bl_options = {"INTERNAL", "MACRO"}

    # If the operator is run without `invoke`, as from a script, there is no event, so Shift counts as released.
    _shift = False

    # The choice for the current select mode, or `None` if the double click passes through.
    @classmethod
    def choice(cls, context: Context) -> Choice | None:
        raise NotImplementedError

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self._shift = event.shift

        return self.execute(context)

    @reports_errors(HOST)
    def execute(self, context: Context) -> OperatorResult:
        choice = self.choice(context)

        if choice is None:
            return {"PASS_THROUGH"}

        item = ITEMS[choice.attribute][getattr(select_pro_preferences(), choice.attribute)]

        try:
            return self._run(context, item)
        except RuntimeError:
            self.report({"WARNING"}, DOUBLE_CLICK_FAILED)

            return {"FINISHED"}

    def _run(self, context: Context, item: DoubleClickItem) -> OperatorResult:
        if item.idname is None:
            return {"PASS_THROUGH"}

        properties = {name: self._click_value(context, value) for name, value in item.properties.items()}
        result = run_operator(item.idname, *(["INVOKE_DEFAULT"] if item.invoke else []), **properties)

        if item.undo is not None:
            bpy.ops.ed.undo_push(message=item.undo)

        return result

    def _click_value(self, context: Context, value: Any) -> Any:
        match value:
            case ClickValue.SHIFT:
                return self._shift
            case ClickValue.ACTIVE_OBJECT_TYPE:
                return ctx_active_object(context).type
            case _:
                return value
