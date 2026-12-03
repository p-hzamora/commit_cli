"""GitCommitWriterAdapter: git failures become COMMITS_260 (git is stubbed)."""

import subprocess
from pathlib import Path

import pytest

from commit_cli.bounded_context.commits.infrastructure.outbound.git import GitCommitWriterAdapter
from commit_cli.exceptions import CommitFailedError

pytestmark = pytest.mark.unit

_RUN = "commit_cli.bounded_context.commits.infrastructure.outbound.git.git_runner.subprocess.run"


async def test_timeout_becomes_commit_failed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def run(args: list[str], **_: object) -> subprocess.CompletedProcess[bytes]:
        raise subprocess.TimeoutExpired(args, 1)

    monkeypatch.setattr(_RUN, run)
    with pytest.raises(CommitFailedError) as caught:
        await GitCommitWriterAdapter(tmp_path).commit_group(
            paths=["a"], removed_paths=[], message="feat: x"
        )
    assert caught.value.error_code == "COMMITS_260_COMMIT_FAILED"
    assert caught.value.metadata["step"] == "git-path"
    assert isinstance(caught.value.__cause__, Exception)


async def test_failing_step_reports_stdout_when_stderr_is_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def run(args: list[str], **_: object) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(args, 1, b"only stdout\n", b"")

    monkeypatch.setattr(_RUN, run)
    with pytest.raises(CommitFailedError) as caught:
        await GitCommitWriterAdapter(tmp_path).commit_group(
            paths=["a"], removed_paths=[], message="feat: x"
        )
    assert caught.value.metadata == {
        "step": "git-path",
        "returncode": 1,
        "stderr_tail": ["only stdout"],
    }
