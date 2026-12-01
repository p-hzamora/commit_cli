"""A throwaway git repository for the integration tests."""

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True, kw_only=True)
class Repo:
    """A throwaway git repository inside `tmp_path`."""

    path: Path

    def git(self, *args: str, message: str | None = None) -> str:
        completed = subprocess.run(
            ["git", *args],
            cwd=self.path,
            input=message,
            capture_output=True,
            text=True,
            check=True,
        )
        return completed.stdout.strip()

    def commit(self, message: str) -> str:
        """Create an empty commit with exactly this message; return its sha."""
        self.git("commit", "--allow-empty", "--cleanup=verbatim", "-F", "-", message=message)
        return self.git("rev-parse", "HEAD")
