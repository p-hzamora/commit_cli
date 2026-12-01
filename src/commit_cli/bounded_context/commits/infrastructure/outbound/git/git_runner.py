"""Run one git command: no shell, bounded time, errors translated."""

import os
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from commit_cli.exceptions import GitCommandFailedError, GitNotAvailableError
from commit_cli.shared_kernel.domain import JsonValue

TIMEOUT_SECONDS: int = 30
STDERR_TAIL_LINES: int = 5


def tail_lines(text: str) -> list[JsonValue]:
    """Last lines of a git stream, for error metadata."""
    return list(text.strip().splitlines()[-STDERR_TAIL_LINES:])


@dataclass(frozen=True, slots=True, kw_only=True)
class GitResult:
    """What a finished git command printed.

    Attributes:
        returncode: Exit status of git.
        stdout: Decoded standard output (invalid UTF-8 is replaced).
        stderr: Decoded standard error.
    """

    returncode: int
    stdout: str
    stderr: str


class GitRunner:
    """Starts `git` with a list of arguments.

    Args:
        working_directory: Directory to run in; the process's own when `None`.
    """

    def __init__(self, working_directory: Path | None = None) -> None:
        self._working_directory: Path | None = working_directory

    @property
    def directory(self) -> Path:
        """Directory git runs in."""
        return self._working_directory or Path.cwd()

    def run(
        self,
        args: list[str],
        *,
        stdin: str | None = None,
        env: Mapping[str, str] | None = None,
        timeout: float = TIMEOUT_SECONDS,
    ) -> GitResult:
        """Run `git <args>`.

        Args:
            args: Arguments after `git`.
            stdin: Text to feed on standard input, if any.
            env: Variables added to the process's own environment, if any.
            timeout: Seconds git may run (hooks can need longer than a read).

        Returns:
            The result, whatever the exit status.

        Raises:
            GitNotAvailableError: `git` could not be started.
            GitCommandFailedError: The command timed out.
        """
        command: list[str] = ["git", *args]
        try:
            completed = subprocess.run(  # noqa: S603 - argv list, no shell
                command,
                input=None if stdin is None else stdin.encode("utf-8"),
                capture_output=True,
                check=False,
                timeout=timeout,
                cwd=self._working_directory,
                env=None if env is None else {**os.environ, **env},
            )
        except FileNotFoundError as error:
            raise GitNotAvailableError(
                "The `git` executable could not be started.",
                {"command": " ".join(command)},
                next_steps=["Install git and make sure it is on PATH."],
            ) from error
        except subprocess.TimeoutExpired as error:
            raise GitCommandFailedError(
                f"git did not finish within {timeout:g} seconds.",
                {"command": " ".join(command), "returncode": None, "stderr_tail": []},
                next_steps=[f"Run `{' '.join(command)}` by hand to see why it hangs."],
            ) from error
        return GitResult(
            returncode=completed.returncode,
            stdout=completed.stdout.decode("utf-8", errors="replace"),
            stderr=completed.stderr.decode("utf-8", errors="replace"),
        )
