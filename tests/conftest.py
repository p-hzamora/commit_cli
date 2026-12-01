"""Shared fixtures: every test runs with isolated XDG folders."""

from pathlib import Path

import pytest
from typer import rich_utils


@pytest.fixture(autouse=True)
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the XDG folders at `tmp_path` so no test reads or writes the real ones."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    return tmp_path


@pytest.fixture(autouse=True)
def plain_help_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep `--help` plain text even when CI sets GITHUB_ACTIONS, FORCE_COLOR or PY_COLORS.

    Typer reads those variables once at import time, so patching the module flag is the
    only way to undo them from a fixture.
    """
    monkeypatch.setattr(rich_utils, "FORCE_TERMINAL", False)
