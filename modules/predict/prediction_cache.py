# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from bpy.types import Object


MODES = ("OBJECT", "EDIT_MESH", "EDIT_CURVE", "EDIT_ARMATURE", "EDIT_LATTICE", "EDIT_UV", "POSE")


# The tokens are kept until the mode's object or marker changes, or the entry is marked stale.
class CacheEntry(TypedDict):
    tokens: list[str] | None
    stale: bool
    object: Object | None
    marker: int | None


_cache: dict[str, CacheEntry] = {
    mode: {"tokens": None, "stale": True, "object": None, "marker": None} for mode in MODES
}


def is_stale(mode: str, obj: Object | None = None, marker: int | None = None) -> bool:
    entry = _cache.get(mode)
    if entry is None or entry["stale"]:
        return True
    if obj is not None and entry["object"] is not obj:
        return True
    if entry["marker"] != marker:
        return True

    return False


def mark_stale(mode: str) -> None:
    if mode in _cache:
        _cache[mode]["stale"] = True
        _cache[mode]["object"] = None
        _cache[mode]["marker"] = None


def mark_all_stale() -> None:
    for entry in _cache.values():
        entry["stale"] = True
        entry["object"] = None
        entry["marker"] = None


def get_tokens(mode: str) -> list[str] | None:
    entry = _cache.get(mode)

    return entry["tokens"] if entry else None


def update(mode: str, tokens: list[str], obj: Object | None = None, marker: int | None = None) -> None:
    if mode in _cache:
        _cache[mode]["tokens"] = tokens
        _cache[mode]["stale"] = False
        _cache[mode]["object"] = obj
        _cache[mode]["marker"] = marker


def clear() -> None:
    for entry in _cache.values():
        entry["tokens"] = None
        entry["stale"] = True
        entry["object"] = None
        entry["marker"] = None


def register() -> None:
    mark_all_stale()


def unregister() -> None:
    clear()
