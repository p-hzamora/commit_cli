"""Derives and cleans commit scopes from paths."""

import re
from pathlib import PurePosixPath

from commit_cli.bounded_context.commits.domain.value_objects import FileKind, Scope

_NOT_LETTERS: re.Pattern[str] = re.compile(r"[^a-z]")


class ScopePolicy:
    """Scope candidates come from the last directory, then each parent; root files use their name."""

    def derive(self, path: str, kind: FileKind) -> Scope | None:
        """The scope of one file, or `None` when no candidate keeps two letters."""
        parts: tuple[str, ...] = PurePosixPath(path).parts
        if len(parts) > 1:
            candidates: list[str] = list(reversed(parts[:-1]))
        elif kind is FileKind.CONFIG:
            candidates = [parts[0].lstrip(".").split(".")[0]]
        else:
            candidates = [PurePosixPath(path).stem]
        for candidate in candidates:
            cleaned: str = self.sanitise(candidate)
            if len(cleaned) >= 2:
                return Scope(value=cleaned)
        return None

    def sanitise(self, raw: str) -> str:
        """Lowercase `raw` and drop everything but `a-z`."""
        return _NOT_LETTERS.sub("", raw.lower())
