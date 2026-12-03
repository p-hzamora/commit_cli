"""Commit part of the index through a temporary index file, so hooks run and nothing else moves."""

import asyncio
import tempfile
from collections.abc import Sequence
from pathlib import Path

from commit_cli.bounded_context.commits.application.ports.git import ICommitWriter
from commit_cli.exceptions import CommitFailedError, GitCommandFailedError
from commit_cli.shared_kernel.domain import JsonValue

from .git_runner import GitResult, GitRunner, tail_lines

COMMIT_TIMEOUT_SECONDS: int = 600
_BATCH: int = 500
_LITERAL: dict[str, str] = {"GIT_LITERAL_PATHSPECS": "1"}


class GitCommitWriterAdapter(ICommitWriter):
    """Builds the commit in a throwaway index, then moves `HEAD` with a plain `git commit`.

    The steps: copy `HEAD` into a temporary index, copy the group's entries from the real
    index, drop deleted and renamed-away paths, run `git commit -m` against that index (hooks
    apply; never `-a`, `--no-verify` or `-- paths`), then reset the committed paths in the
    real index to the new `HEAD`. The working tree is never touched.

    Paths are exchanged as UTF-8; a path that is not valid UTF-8 is not supported.

    Args:
        working_directory: Directory to run git in; the process's own when `None`.
    """

    def __init__(self, working_directory: Path | None = None) -> None:
        self._runner: GitRunner = GitRunner(working_directory)

    async def commit_group(
        self, *, paths: Sequence[str], removed_paths: Sequence[str], message: str
    ) -> str:
        return await asyncio.to_thread(
            self._commit_blocking, tuple(paths), tuple(removed_paths), message
        )

    def _commit_blocking(
        self, paths: tuple[str, ...], removed: tuple[str, ...], message: str
    ) -> str:
        step: str = "git-path"
        try:
            index_path: Path = self._real_index_path()
            with tempfile.TemporaryDirectory(prefix="commit-cli-", dir=index_path.parent) as folder:
                env: dict[str, str] = {"GIT_INDEX_FILE": str(Path(folder) / "index")}
                step = "read-tree"
                self._seed_index(env)
                step = "copy-entries"
                self._copy_entries(paths, env)
                step = "remove-paths"
                self._remove_paths(removed, env)
                step = "commit"
                self._ok(
                    step,
                    self._runner.run(
                        ["commit", "-q", "-m", message], env=env, timeout=COMMIT_TIMEOUT_SECONDS
                    ),
                )
            step = "rev-parse"
            sha: str = self._ok(step, self._runner.run(["rev-parse", "HEAD"])).stdout.strip()
            step = "sync-index"
            self._sync_real_index((*paths, *removed))
        except GitCommandFailedError as error:
            raise self._failure(step, None, error.message, []) from error
        return sha

    def _real_index_path(self) -> Path:
        out: str = self._ok(
            "git-path", self._runner.run(["rev-parse", "--git-path", "index"])
        ).stdout.strip()
        path: Path = Path(out)
        return path if path.is_absolute() else self._runner.directory / path

    def _seed_index(self, env: dict[str, str]) -> None:
        has_head: bool = self._runner.run(["rev-parse", "--verify", "-q", "HEAD"]).returncode == 0
        args: list[str] = ["read-tree", "HEAD"] if has_head else ["read-tree", "--empty"]
        self._ok("read-tree", self._runner.run(args, env=env))

    def _copy_entries(self, paths: Sequence[str], env: dict[str, str]) -> None:
        for start in range(0, len(paths), _BATCH):
            batch: Sequence[str] = paths[start : start + _BATCH]
            listed: GitResult = self._ok(
                "copy-entries",
                self._runner.run(["ls-files", "-s", "-z", "--", *batch], env=_LITERAL),
            )
            if listed.stdout:
                self._ok(
                    "copy-entries",
                    self._runner.run(
                        ["update-index", "-z", "--index-info"], stdin=listed.stdout, env=env
                    ),
                )

    def _remove_paths(self, removed: Sequence[str], env: dict[str, str]) -> None:
        if removed:
            self._ok(
                "remove-paths",
                self._runner.run(
                    ["update-index", "--force-remove", "-z", "--stdin"],
                    stdin="".join(f"{path}\0" for path in removed),
                    env=env,
                ),
            )

    def _sync_real_index(self, paths: Sequence[str]) -> None:
        self._ok(
            "sync-index",
            self._runner.run(
                ["reset", "-q", "--pathspec-from-file=-", "--pathspec-file-nul"],
                stdin="".join(f"{path}\0" for path in paths),
                env=_LITERAL,
            ),
        )

    def _ok(self, step: str, result: GitResult) -> GitResult:
        if result.returncode != 0:
            raise self._failure(
                step,
                result.returncode,
                f"git failed at step `{step}` with exit code {result.returncode}.",
                tail_lines(result.stderr) or tail_lines(result.stdout),
            )
        return result

    @staticmethod
    def _failure(
        step: str, returncode: int | None, message: str, stderr_tail: list[JsonValue]
    ) -> CommitFailedError:
        return CommitFailedError(
            message,
            {"step": step, "returncode": returncode, "stderr_tail": stderr_tail},
            next_steps=["Fix the cause shown in `stderr_tail`, then run `commit` again."],
        )
