"""ExecuteCommitPlanHandler over fake ports."""

from collections.abc import Sequence

import pytest

from commit_cli.bounded_context.commits.application.handlers import (
    ExecuteCommitPlanCommand,
    ExecuteCommitPlanHandler,
    PlannedGroupInput,
)
from commit_cli.bounded_context.commits.application.ports import ITrailerParser
from commit_cli.bounded_context.commits.application.ports.git import (
    ICommitWriter,
    IStagedChangesReader,
)
from commit_cli.bounded_context.commits.application.services import CommitMessageChecker
from commit_cli.bounded_context.commits.domain.policies import PlanCoveragePolicy
from commit_cli.bounded_context.commits.domain.value_objects import FileStatus, StagedFile
from commit_cli.exceptions import (
    CommitFailedError,
    NothingStagedError,
    PlanDoesNotMatchStagedError,
    PlanPathInMultipleGroupsError,
    PlanTitlesInvalidError,
)

pytestmark = pytest.mark.unit


class FakeTrailerParser(ITrailerParser):
    def parse(self, message: str) -> tuple[str, ...]:
        return ()


class FakeReader(IStagedChangesReader):
    def __init__(self, files: tuple[StagedFile, ...]) -> None:
        self.files = files

    async def read_staged(self) -> tuple[StagedFile, ...]:
        return self.files


class FakeWriter(ICommitWriter):
    def __init__(self, fail_on_call: int | None = None) -> None:
        self.calls: list[tuple[tuple[str, ...], tuple[str, ...], str]] = []
        self._fail_on_call = fail_on_call

    async def commit_group(
        self, *, paths: Sequence[str], removed_paths: Sequence[str], title: str
    ) -> str:
        self.calls.append((tuple(paths), tuple(removed_paths), title))
        if self._fail_on_call == len(self.calls):
            raise CommitFailedError("hook said no", {"step": "commit"}, next_steps=["x"])
        return f"sha{len(self.calls)}"


STAGED = (
    StagedFile(path="a.py", status=FileStatus.MODIFIED),
    StagedFile(path="gone.py", status=FileStatus.DELETED),
    StagedFile(path="new.py", status=FileStatus.RENAMED, previous_path="old.py"),
    StagedFile(path="t.py", status=FileStatus.ADDED),
)


def _group(
    index: int, *paths: str, type_: str | None = "feat", subject: str = "do it"
) -> PlannedGroupInput:
    return PlannedGroupInput(index=index, type=type_, scope="core", subject=subject, paths=paths)


def _handler(
    writer: FakeWriter | None = None, files: tuple[StagedFile, ...] = STAGED
) -> ExecuteCommitPlanHandler:
    return ExecuteCommitPlanHandler(
        reader=FakeReader(files),
        writer=writer or FakeWriter(),
        checker=CommitMessageChecker(FakeTrailerParser()),
        coverage_policy=PlanCoveragePolicy(),
    )


def _command(*groups: PlannedGroupInput, dry_run: bool = False) -> ExecuteCommitPlanCommand:
    return ExecuteCommitPlanCommand(groups=groups, dry_run=dry_run)


ALL_IN_TWO = (_group(1, "a.py", "gone.py"), _group(2, "new.py", "t.py"))


async def test_commits_each_group_with_removed_paths() -> None:
    writer = FakeWriter()
    result = await _handler(writer).handle(_command(*ALL_IN_TWO))

    assert writer.calls == [
        (("a.py", "gone.py"), ("gone.py",), "feat(core): do it"),
        (("new.py", "t.py"), ("old.py",), "feat(core): do it"),
    ]
    assert not result.dry_run
    assert [(item.index, item.sha, item.files) for item in result.commits] == [
        (1, "sha1", ("a.py", "gone.py")),
        (2, "sha2", ("new.py", "t.py")),
    ]


async def test_dry_run_writes_nothing_and_has_no_sha() -> None:
    writer = FakeWriter()
    result = await _handler(writer).handle(_command(*ALL_IN_TWO, dry_run=True))
    assert writer.calls == []
    assert result.dry_run
    assert [item.sha for item in result.commits] == [None, None]
    assert result.commits[0].title == "feat(core): do it"


async def test_invalid_titles_report_every_commit_and_commit_nothing() -> None:
    writer = FakeWriter()
    command = _command(
        _group(1, "a.py", "gone.py", type_=None), _group(2, "new.py", "t.py", subject="")
    )
    with pytest.raises(PlanTitlesInvalidError) as caught:
        await _handler(writer).handle(command)
    error = caught.value
    assert error.error_code == "COMMITS_060_PLAN_TITLES_INVALID"
    commits = error.metadata["commits"]
    assert isinstance(commits, list)
    assert [item["index"] for item in commits if isinstance(item, dict)] == [1, 2]
    assert writer.calls == []


async def test_nothing_staged() -> None:
    with pytest.raises(NothingStagedError):
        await _handler(files=()).handle(_command(_group(1, "a.py")))


async def test_plan_that_differs_from_index_reports_missing_and_extra() -> None:
    writer = FakeWriter()
    with pytest.raises(PlanDoesNotMatchStagedError) as caught:
        await _handler(writer).handle(_command(_group(1, "a.py", "gone.py", "new.py", "zzz.py")))
    assert caught.value.error_code == "COMMITS_160_PLAN_DOES_NOT_MATCH_STAGED"
    assert caught.value.metadata == {"missing": ["t.py"], "extra": ["zzz.py"]}
    assert writer.calls == []


async def test_path_in_two_groups() -> None:
    with pytest.raises(PlanPathInMultipleGroupsError) as caught:
        await _handler().handle(
            _command(_group(1, "a.py", "gone.py", "t.py"), _group(2, "new.py", "t.py"))
        )
    assert caught.value.error_code == "COMMITS_161_PLAN_PATH_IN_MULTIPLE_GROUPS"
    assert caught.value.metadata == {"duplicated": ["t.py"]}


async def test_failure_reports_committed_and_failed_index() -> None:
    writer = FakeWriter(fail_on_call=2)
    with pytest.raises(CommitFailedError) as caught:
        await _handler(writer).handle(_command(*ALL_IN_TWO))
    error = caught.value
    assert error.metadata["committed"] == [
        {"index": 1, "sha": "sha1", "title": "feat(core): do it"}
    ]
    assert error.metadata["failed_index"] == 2
    assert "1 earlier commit(s)" in error.next_steps[0]


async def test_failure_of_first_commit_says_none_created() -> None:
    with pytest.raises(CommitFailedError) as caught:
        await _handler(FakeWriter(fail_on_call=1)).handle(_command(*ALL_IN_TWO))
    assert caught.value.metadata["committed"] == []
    assert caught.value.next_steps[0] == "No commit was created."
