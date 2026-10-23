# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import pytest

from types import ModuleType
from tests.module_files import load


@pytest.fixture
def cache() -> ModuleType:
    return load("modules/predict/prediction_cache.py")


def test_every_mode_starts_stale_and_empty(cache: ModuleType) -> None:
    for mode in cache.MODES:
        assert cache.is_stale(mode)
        assert cache.get_tokens(mode) is None


def test_updated_tokens_are_fresh_for_the_same_object_and_marker(cache: ModuleType) -> None:
    obj = object()
    cache.update("EDIT_MESH", ["MESH::IS_VERTEX_MODE"], obj, marker=3)

    assert not cache.is_stale("EDIT_MESH", obj, marker=3)
    assert cache.get_tokens("EDIT_MESH") == ["MESH::IS_VERTEX_MODE"]
    assert cache.is_stale("OBJECT")


# The identity of the object is compared, not its name or its value.
def test_tokens_are_stale_for_another_object_or_marker(cache: ModuleType) -> None:
    obj = object()
    cache.update("EDIT_MESH", ["MESH::IS_VERTEX_MODE"], obj, marker=3)

    assert cache.is_stale("EDIT_MESH", object(), marker=3)
    assert cache.is_stale("EDIT_MESH", obj, marker=4)
    assert not cache.is_stale("EDIT_MESH", None, marker=3)


def test_marking_a_mode_stale_keeps_its_tokens_until_the_next_update(cache: ModuleType) -> None:
    cache.update("POSE", ["BONES::HAS_MIRROR"], marker=1)
    cache.mark_stale("POSE")

    assert cache.is_stale("POSE", marker=1)
    assert cache.get_tokens("POSE") == ["BONES::HAS_MIRROR"]


def test_clearing_drops_every_modes_tokens(cache: ModuleType) -> None:
    cache.update("POSE", ["BONES::HAS_MIRROR"])
    cache.update("OBJECT", ["SELECTION::NONE"])
    cache.mark_all_stale()

    assert cache.is_stale("POSE") and cache.get_tokens("OBJECT") == ["SELECTION::NONE"]

    cache.clear()

    assert cache.get_tokens("POSE") is None and cache.get_tokens("OBJECT") is None


def test_an_unknown_mode_is_always_stale_and_never_stored(cache: ModuleType) -> None:
    cache.update("SCULPT", ["SELECTION::NONE"])
    cache.mark_stale("SCULPT")

    assert cache.is_stale("SCULPT")
    assert cache.get_tokens("SCULPT") is None
