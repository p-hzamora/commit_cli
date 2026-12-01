"""The git adapters against real git."""

from pathlib import Path

import pytest
from git_repo import Repo

from commit_cli.bounded_context.commits.infrastructure.outbound.git import (
    GitCommitHistoryReaderAdapter,
    GitRunner,
    GitTrailerParserAdapter,
)
from commit_cli.exceptions import (
    GitNotAvailableError,
    InvalidRevisionRangeError,
    NotAGitRepositoryError,
)

pytestmark = pytest.mark.integration


def test_trailer_after_blank_line_is_found(isolated_home: Path) -> None:
    parser = GitTrailerParserAdapter(isolated_home)
    assert parser.parse("feat: x\n\nCo-Authored-By: X <x@y.z>\n") == ("Co-Authored-By: X <x@y.z>",)


def test_body_without_trailers_has_none(isolated_home: Path) -> None:
    parser = GitTrailerParserAdapter(isolated_home)
    assert parser.parse("feat: x\n\nJust a body.\nSecond line.") == ()


def test_title_only_message_has_no_trailers(isolated_home: Path) -> None:
    assert GitTrailerParserAdapter(isolated_home).parse("Closes: #1") == ()


def test_signed_off_by_is_a_trailer(isolated_home: Path) -> None:
    parser = GitTrailerParserAdapter(isolated_home)
    assert parser.parse("feat: x\n\nbody\n\nSigned-off-by: A <a@b.c>") == (
        "Signed-off-by: A <a@b.c>",
    )


def test_history_reader_returns_non_merge_commits_with_full_messages(repo: Repo) -> None:
    base = repo.commit("chore: base")
    repo.git("switch", "-q", "-c", "topic")
    first = repo.commit("feat: topic\n\nbody line")
    repo.git("switch", "-q", "main")
    repo.commit("fix: main side")
    repo.git("merge", "--no-ff", "-q", "-m", "Merge branch topic", "topic")
    commits = GitCommitHistoryReaderAdapter(repo.path).read(f"{base}..HEAD")
    titles = [commit.message.splitlines()[0] for commit in commits]
    assert sorted(titles) == ["feat: topic", "fix: main side"]
    by_sha = {commit.sha: commit.message for commit in commits}
    assert by_sha[first].strip() == "feat: topic\n\nbody line"


def test_empty_range_returns_nothing(repo: Repo) -> None:
    repo.commit("feat: a")
    assert GitCommitHistoryReaderAdapter(repo.path).read("HEAD..HEAD") == ()


def test_not_a_repository(outside_repo: Path) -> None:
    with pytest.raises(NotAGitRepositoryError) as raised:
        GitCommitHistoryReaderAdapter().read("HEAD")
    assert raised.value.error_code == "COMMITS_202_NOT_A_GIT_REPOSITORY"
    assert raised.value.metadata["directory"] == str(outside_repo)


@pytest.mark.parametrize("rev_range", ["nope..HEAD", "--all"])
def test_invalid_range(repo: Repo, rev_range: str) -> None:
    repo.commit("feat: a")
    with pytest.raises(InvalidRevisionRangeError) as raised:
        GitCommitHistoryReaderAdapter(repo.path).read(rev_range)
    assert raised.value.error_code == "COMMITS_203_INVALID_REVISION_RANGE"
    assert raised.value.metadata["range"] == rev_range


def test_git_missing_from_path(isolated_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(isolated_home))
    with pytest.raises(GitNotAvailableError) as raised:
        GitRunner(isolated_home).run(["--version"])
    assert raised.value.error_code == "COMMITS_201_GIT_NOT_AVAILABLE"
