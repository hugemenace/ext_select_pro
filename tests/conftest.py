# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import os
import pytest

from pathlib import Path
from tooling.lib.blender_session import BLENDERS, SKIP_REASON, Session, install


ROOT = Path(__file__).resolve().parents[1]
HELPERS = [ROOT / "tests" / "select_pro_scenes.py"]
SKIPPED = [pytest.param(None, marks=pytest.mark.skip(reason=SKIP_REASON))]


@pytest.fixture(scope="session", params=BLENDERS or SKIPPED)
def blender(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Session:
    variable = str(request.param)

    return install(ROOT, os.environ[variable], tmp_path_factory.mktemp(variable.lower()), HELPERS)
