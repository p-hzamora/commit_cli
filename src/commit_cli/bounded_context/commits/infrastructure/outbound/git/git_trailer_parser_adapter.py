"""Trailer parser backed by `git interpret-trailers`."""

from pathlib import Path

from commit_cli.exceptions import GitCommandFailedError

from ....application.ports import ITrailerParser
from .git_runner import GitResult, GitRunner, tail_lines


class GitTrailerParserAdapter(ITrailerParser):
    """Uses git's own parser, so what counts as a trailer matches what git does.

    Args:
        working_directory: Directory to run git in; the process's own when `None`.
    """

    def __init__(self, working_directory: Path | None = None) -> None:
        self._runner: GitRunner = GitRunner(working_directory)

    def parse(self, message: str) -> tuple[str, ...]:
        """Return the trailer lines git finds in a message.

        Args:
            message: Normalised, non-empty commit message.

        Returns:
            One entry per trailer line; empty when the message has none.

        Raises:
            GitNotAvailableError: `git` could not be started.
            GitCommandFailedError: The command failed or timed out.
        """
        args: list[str] = ["interpret-trailers", "--parse"]
        result: GitResult = self._runner.run(args, stdin=message + "\n")
        if result.returncode != 0:
            raise GitCommandFailedError(
                "`git interpret-trailers` failed.",
                {
                    "command": "git " + " ".join(args),
                    "returncode": result.returncode,
                    "stderr_tail": tail_lines(result.stderr),
                },
                next_steps=["Run `git interpret-trailers --parse` by hand to see the failure."],
            )
        return tuple(line for line in result.stdout.splitlines() if line.strip())
