"""Hermetic git for the integration tests: a repo helper and git config that ignores the host's."""

from pathlib import Path

import pytest
from git_repo import Repo


@pytest.fixture(autouse=True)
def hermetic_git(isolated_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Make git ignore the user's and the system's configuration."""
    empty = isolated_home / "empty-gitconfig"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def repo(isolated_home: Path) -> Repo:
    """An initialised repository with a local identity and signing off."""
    path = isolated_home / "repo"
    path.mkdir()
    created = Repo(path=path)
    created.git("init", "-q", "-b", "main")
    created.git("config", "user.name", "Test User")
    created.git("config", "user.email", "test@example.com")
    created.git("config", "commit.gpgsign", "false")
    return created


@pytest.fixture
def outside_repo(isolated_home: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Change into a directory that is not inside any git repository."""
    path = isolated_home / "plain"
    path.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(isolated_home))
    monkeypatch.chdir(path)
    return path
