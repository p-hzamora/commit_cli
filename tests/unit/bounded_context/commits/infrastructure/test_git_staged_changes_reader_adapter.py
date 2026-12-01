"""GitStagedChangesReaderAdapter: parsing of `-z` output and error mapping (git is stubbed)."""

import subprocess
from pathlib import Path

import pytest

from commit_cli.bounded_context.commits.domain.value_objects import FileStatus, StagedFile
from commit_cli.bounded_context.commits.infrastructure.outbound.git import (
    GitStagedChangesReaderAdapter,
)
from commit_cli.exceptions import (
    AppException,
    GitCommandFailedError,
    GitNotAvailableError,
    NotAGitRepositoryError,
    UnsupportedStagedChangeError,
)

pytestmark = pytest.mark.unit

_MODULE = "commit_cli.bounded_context.commits.infrastructure.outbound.git"


def _stub_git(
    monkeypatch: pytest.MonkeyPatch,
    *,
    diff: bytes = b"",
    rev_parse_code: int = 0,
    diff_code: int = 0,
    stderr: bytes = b"",
) -> list[list[str]]:
    calls: list[list[str]] = []

    def run(args: list[str], **_: object) -> subprocess.CompletedProcess[bytes]:
        calls.append(args)
        if args[1] == "rev-parse":
            return subprocess.CompletedProcess(args, rev_parse_code, b".git\n", b"fatal")
        return subprocess.CompletedProcess(args, diff_code, diff, stderr)

    monkeypatch.setattr(f"{_MODULE}.git_staged_changes_reader_adapter.subprocess.run", run)
    return calls


def _adapter() -> GitStagedChangesReaderAdapter:
    return GitStagedChangesReaderAdapter(repository_path=Path())


async def test_read_staged_maps_every_supported_letter(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = (
        b"A\0added.py\0M\0modified.py\0T\0typechange.py\0D\0deleted.py\0"
        b"R100\0old.py\0new.py\0C75\0source.py\0copy.py\0"
    )
    calls = _stub_git(monkeypatch, diff=raw)

    files = await _adapter().read_staged()

    assert files == (
        StagedFile(path="added.py", status=FileStatus.ADDED),
        StagedFile(path="modified.py", status=FileStatus.MODIFIED),
        StagedFile(path="typechange.py", status=FileStatus.MODIFIED),
        StagedFile(path="deleted.py", status=FileStatus.DELETED),
        StagedFile(path="new.py", status=FileStatus.RENAMED, previous_path="old.py"),
        StagedFile(path="copy.py", status=FileStatus.ADDED),
    )
    assert calls == [
        ["git", "rev-parse", "--git-dir"],
        ["git", "diff", "--cached", "--name-status", "-M", "-z"],
    ]


async def test_read_staged_empty_index_returns_empty_tuple(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_git(monkeypatch)
    assert await _adapter().read_staged() == ()


async def test_read_staged_decodes_non_ascii_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_git(monkeypatch, diff="A\0café/ü.py\0".encode())
    assert await _adapter().read_staged() == (
        StagedFile(path="café/ü.py", status=FileStatus.ADDED),
    )


@pytest.mark.parametrize(
    ("raw", "status", "path"),
    [
        pytest.param(b"U\0conflict.py\0", "U", "conflict.py", id="unmerged"),
        pytest.param(b"X\0odd.py\0", "X", "odd.py", id="unknown-x"),
        pytest.param(b"B\0odd.py\0", "B", "odd.py", id="broken"),
        pytest.param(b"Z\0odd.py\0", "Z", "odd.py", id="unknown-letter"),
        pytest.param(b"R100\0old.py\0", "R100", "old.py", id="rename-missing-new-path"),
        pytest.param(b"M\0", "M", "", id="missing-path"),
    ],
)
async def test_read_staged_rejects_unsupported_or_malformed_entries(
    monkeypatch: pytest.MonkeyPatch, raw: bytes, status: str, path: str
) -> None:
    _stub_git(monkeypatch, diff=raw)
    with pytest.raises(UnsupportedStagedChangeError) as caught:
        await _adapter().read_staged()
    assert caught.value.error_code == "COMMITS_233_UNSUPPORTED_STAGED_CHANGE"
    assert caught.value.exit_code == 1
    assert caught.value.metadata == {"status": status, "path": path}


async def test_read_staged_missing_git_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    def run(*_: object, **__: object) -> subprocess.CompletedProcess[bytes]:
        raise FileNotFoundError("git")

    monkeypatch.setattr(f"{_MODULE}.git_staged_changes_reader_adapter.subprocess.run", run)
    with pytest.raises(GitNotAvailableError) as caught:
        await _adapter().read_staged()
    assert caught.value.error_code == "COMMITS_201_GIT_NOT_AVAILABLE"
    assert isinstance(caught.value.__cause__, FileNotFoundError)


async def test_read_staged_rev_parse_failure_is_not_a_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _stub_git(monkeypatch, rev_parse_code=128)
    with pytest.raises(NotAGitRepositoryError) as caught:
        await _adapter().read_staged()
    assert caught.value.error_code == "COMMITS_202_NOT_A_GIT_REPOSITORY"
    assert len(calls) == 1


async def test_read_staged_diff_failure_carries_stderr_tail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stderr = "\n".join(f"line {number}" for number in range(1, 8)).encode()
    _stub_git(monkeypatch, diff_code=2, stderr=stderr)
    with pytest.raises(GitCommandFailedError) as caught:
        await _adapter().read_staged()
    error: AppException = caught.value
    assert error.error_code == "COMMITS_204_GIT_COMMAND_FAILED"
    assert error.metadata == {
        "command": "git diff --cached --name-status -M -z",
        "returncode": 2,
        "stderr_tail": ["line 3", "line 4", "line 5", "line 6", "line 7"],
    }
