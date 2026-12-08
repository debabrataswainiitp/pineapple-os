"""Helper to import apps/exe-runner (hyphenated directory) cleanly in tests."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType


def load_exe_runner_module() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "apps" / "exe-runner" / "pineapple_exe_runner.py"
    spec = importlib.util.spec_from_file_location("pineapple_exe_runner", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
