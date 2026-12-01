"""History reader backed by `git log`."""

from pathlib import Path

from commit_cli.exceptions import (
    GitCommandFailedError,
    InvalidRevisionRangeError,
    NotAGitRepositoryError,
)

from ....application.dtos import RawCommitDTO
from ....application.ports import ICommitHistoryReader
from .git_runner import GitResult, GitRunner


class GitCommitHistoryReaderAdapter(ICommitHistoryReader):
    """Reads non-merge commits and their full messages with `git log`.

    Args:
        working_directory: Directory to run git in; the process's own when `None`.
    """

    def __init__(self, working_directory: Path | None = None) -> None:
        self._runner: GitRunner = GitRunner(working_directory)

    def read(self, rev_range: str) -> tuple[RawCommitDTO, ...]:
        """Read the non-merge commits of a range, in `git log` order.

        Args:
            rev_range: A revision range such as `origin/main..HEAD`.

        Returns:
            The commits with their full messages; empty when the range selects none.

        Raises:
            GitNotAvailableError: `git` could not be started.
            NotAGitRepositoryError: The working directory is not inside a repository.
            InvalidRevisionRangeError: Git rejected the range.
            GitCommandFailedError: The output could not be read or git timed out.
        """
        self._require_repository()
        args: list[str] = [
            "log",
            "--no-merges",
            "-z",
            "--format=%H%x00%B",
            "--end-of-options",
            rev_range,
            "--",
        ]
        result: GitResult = self._runner.run(args)
        if result.returncode != 0:
            raise InvalidRevisionRangeError(
                f"Git does not accept the revision range {rev_range!r}.",
                {"range": rev_range, "git_error": result.stderr.strip()},
                next_steps=[
                    "Check the spelling of the range, for example `origin/main..HEAD`.",
                    "Run `git fetch` if the base branch is not available locally.",
                ],
            )
        fields: list[str] = result.stdout.split("\0")
        if fields and fields[-1] == "":
            fields.pop()
        if len(fields) % 2:
            raise GitCommandFailedError(
                "`git log` printed output that could not be paired into commits.",
                {"command": "git " + " ".join(args), "returncode": 0, "stderr_tail": []},
                next_steps=["Run the command by hand and check for unusual commit messages."],
            )
        return tuple(
            RawCommitDTO(sha=fields[index], message=fields[index + 1])
            for index in range(0, len(fields), 2)
        )

    def _require_repository(self) -> None:
        result: GitResult = self._runner.run(["rev-parse", "--git-dir"])
        if result.returncode != 0:
            directory: Path = self._runner.directory
            raise NotAGitRepositoryError(
                f"{directory} is not inside a git repository.",
                {"directory": str(directory)},
                next_steps=["Run commit-cli from inside a git repository."],
            )
