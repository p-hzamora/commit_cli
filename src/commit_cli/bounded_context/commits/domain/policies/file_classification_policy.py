"""Decides what a staged path is for."""

from fnmatch import fnmatchcase
from pathlib import PurePosixPath

from commit_cli.bounded_context.commits.domain.value_objects import FileKind

_TEST_SEGMENTS: frozenset[str] = frozenset({"tests", "test"})
_TEST_PATTERNS: tuple[str, ...] = ("test_*.py", "*_test.py", "conftest.py")
_DOCS_PATTERNS: tuple[str, ...] = ("*.md", "*.rst")
_CONFIG_NAMES: frozenset[str] = frozenset(
    {
        "pyproject.toml",
        "setup.cfg",
        "uv.lock",
        "poetry.lock",
        "Makefile",
        "Dockerfile",
        ".gitignore",
        ".env.example",
        ".pre-commit-config.yaml",
        ".pre-commit-hooks.yaml",
    }
)
_CONFIG_PATTERNS: tuple[str, ...] = (
    "requirements*.txt",
    "*.toml",
    "*.yaml",
    "*.yml",
    "*.ini",
    "*.cfg",
)
_LOCKFILES: frozenset[str] = frozenset({"uv.lock", "poetry.lock"})
_REQUIREMENTS_PATTERN: str = "requirements*.txt"


def _matches(name: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatchcase(name, pattern) for pattern in patterns)


class FileClassificationPolicy:
    """First match wins: test, docs, config, else code. Patterns match the basename at any depth."""

    def classify(self, path: str) -> FileKind:
        """The kind of the file at `path` (POSIX, relative to the repository root)."""
        parts: tuple[str, ...] = PurePosixPath(path).parts
        name: str = parts[-1]
        nested: bool = len(parts) > 1
        if _TEST_SEGMENTS.intersection(parts) or _matches(name, _TEST_PATTERNS):
            return FileKind.TEST
        if _matches(name, _DOCS_PATTERNS) or (nested and parts[0] == "docs"):
            return FileKind.DOCS
        if (
            (nested and parts[0] == ".github")
            or name in _CONFIG_NAMES
            or _matches(name, _CONFIG_PATTERNS)
        ):
            return FileKind.CONFIG
        return FileKind.CODE

    def is_lockfile_or_requirements(self, path: str) -> bool:
        """Whether the basename is `uv.lock`, `poetry.lock` or `requirements*.txt`."""
        name: str = PurePosixPath(path).name
        return name in _LOCKFILES or fnmatchcase(name, _REQUIREMENTS_PATTERN)
