"""The git index read through the `git` executable."""

import asyncio
import os
import subprocess
from pathlib import Path

from commit_cli.bounded_context.commits.application.ports.git import IStagedChangesReader
from commit_cli.bounded_context.commits.domain.value_objects import FileStatus, StagedFile
from commit_cli.exceptions import (
    GitCommandFailedError,
    GitNotAvailableError,
    NotAGitRepositoryError,
    UnsupportedStagedChangeError,
)

from .git_runner import tail_lines

_GIT: str = "git"
_STATUSES: dict[str, FileStatus] = {
    "A": FileStatus.ADDED,
    "M": FileStatus.MODIFIED,
    "T": FileStatus.MODIFIED,
    "D": FileStatus.DELETED,
    "R": FileStatus.RENAMED,
    "C": FileStatus.ADDED,
}
_TWO_PATH_LETTERS: frozenset[str] = frozenset({"R", "C"})


class GitStagedChangesReaderAdapter(IStagedChangesReader):
    """Runs `git diff --cached --name-status -M -z` in `repository_path`."""

    def __init__(self, *, repository_path: Path) -> None:
        self._repository_path: Path = repository_path

    async def read_staged(self) -> tuple[StagedFile, ...]:
        return await asyncio.to_thread(self._read_blocking)

    def _read_blocking(self) -> tuple[StagedFile, ...]:
        inside: subprocess.CompletedProcess[bytes] = self._git("rev-parse", "--git-dir")
        if inside.returncode != 0:
            raise NotAGitRepositoryError(
                f"{str(self._repository_path)!r} is not inside a git repository.",
                {"path": str(self._repository_path)},
                next_steps=["Run from inside a git repository."],
            )
        diff: subprocess.CompletedProcess[bytes] = self._git(
            "diff", "--cached", "--name-status", "-M", "-z"
        )
        if diff.returncode != 0:
            raise GitCommandFailedError(
                f"`git diff --cached` failed with exit code {diff.returncode}.",
                {
                    "command": "git diff --cached --name-status -M -z",
                    "returncode": diff.returncode,
                    "stderr_tail": tail_lines(os.fsdecode(diff.stderr)),
                },
                next_steps=[
                    "Fix the git error shown in `stderr_tail`, then run the command again."
                ],
            )
        return self._parse(diff.stdout)

    def _git(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        try:
            return subprocess.run(  # noqa: S603 - fixed argument list starting with git, no shell, no user input
                [_GIT, *args],
                cwd=self._repository_path,
                capture_output=True,
                check=False,
            )
        except FileNotFoundError as error:
            raise GitNotAvailableError(
                "The `git` executable could not be started.",
                {"command": " ".join([_GIT, *args])},
                next_steps=["Install git, or put it on PATH."],
            ) from error

    def _parse(self, raw: bytes) -> tuple[StagedFile, ...]:
        tokens: list[str] = [os.fsdecode(token) for token in raw.split(b"\0") if token]
        files: list[StagedFile] = []
        index: int = 0
        while index < len(tokens):
            status: str = tokens[index]
            letter: str = status[:1]
            width: int = 3 if letter in _TWO_PATH_LETTERS else 2
            paths: list[str] = tokens[index + 1 : index + width]
            if letter not in _STATUSES or len(paths) != width - 1:
                raise UnsupportedStagedChangeError(
                    f"Staged entry with status {status!r} cannot be planned.",
                    {"status": status, "path": paths[-1] if paths else ""},
                    next_steps=["Resolve conflicts or unstage that path, then run `plan` again."],
                )
            files.append(
                StagedFile(
                    path=paths[-1],
                    status=_STATUSES[letter],
                    previous_path=paths[0] if letter == "R" else None,
                )
            )
            index += width
        return tuple(files)
