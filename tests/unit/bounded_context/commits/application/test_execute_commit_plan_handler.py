"""ExecuteCommitPlanHandler over fake ports."""

from collections.abc import Sequence

import pytest

from commit_cli.bounded_context.commits.application.dtos import RawCommitDTO
from commit_cli.bounded_context.commits.application.handlers import (
    ExecuteCommitPlanCommand,
    ExecuteCommitPlanHandler,
    PlannedGroupInput,
)
from commit_cli.bounded_context.commits.application.ports import (
    ICommitHistoryReader,
    ITrailerParser,
)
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
    StoredMessageChangedError,
)

pytestmark = pytest.mark.unit


class FakeTrailerParser(ITrailerParser):
    def parse(self, message: str) -> tuple[str, ...]:
        return ()


class FakeHistory(ICommitHistoryReader):
    def __init__(self, altered: dict[str, str] | None = None) -> None:
        self.altered = altered or {}
        self.ranges: list[str] = []

    def read(self, rev_range: str) -> tuple[RawCommitDTO, ...]:
        self.ranges.append(rev_range)
        sha = rev_range.removesuffix("^!")
        return (RawCommitDTO(sha=sha, message=self.altered.get(sha, "feat(core): do it\n")),)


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
        self, *, paths: Sequence[str], removed_paths: Sequence[str], message: str
    ) -> str:
        self.calls.append((tuple(paths), tuple(removed_paths), message))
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
    index: int,
    *paths: str,
    type_: str | None = "feat",
    subject: str = "do it",
    body: str | None = None,
) -> PlannedGroupInput:
    return PlannedGroupInput(
        index=index, type=type_, scope="core", subject=subject, paths=paths, body=body
    )


def _handler(
    writer: FakeWriter | None = None,
    files: tuple[StagedFile, ...] = STAGED,
    history: FakeHistory | None = None,
) -> ExecuteCommitPlanHandler:
    return ExecuteCommitPlanHandler(
        reader=FakeReader(files),
        writer=writer or FakeWriter(),
        checker=CommitMessageChecker(FakeTrailerParser()),
        history=history or FakeHistory(),
        coverage_policy=PlanCoveragePolicy(),
    )


def _command(
    *groups: PlannedGroupInput, dry_run: bool = False, verify_stored: bool = False
) -> ExecuteCommitPlanCommand:
    return ExecuteCommitPlanCommand(groups=groups, dry_run=dry_run, verify_stored=verify_stored)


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


async def test_body_is_committed_with_the_title() -> None:
    writer = FakeWriter()
    groups = (_group(1, "a.py", "gone.py", body="  why it changed\n"), _group(2, "new.py", "t.py"))
    result = await _handler(writer).handle(_command(*groups))
    assert [call[2] for call in writer.calls] == [
        "feat(core): do it\n\nwhy it changed",
        "feat(core): do it",
    ]
    assert result.commits[0].message == "feat(core): do it\n\nwhy it changed"
    assert result.commits[0].title == "feat(core): do it"


async def test_banned_trailer_in_body_commits_nothing() -> None:
    writer = FakeWriter()
    body = "why\nCo-Authored-By: X <x@y.z>\nmore text"
    with pytest.raises(PlanTitlesInvalidError) as caught:
        await _handler(writer).handle(
            _command(_group(1, "a.py", "gone.py", body=body), _group(2, "new.py", "t.py"))
        )
    assert caught.value.error_code == "COMMITS_060_PLAN_TITLES_INVALID"
    [bad] = caught.value.metadata["commits"]
    assert isinstance(bad, dict)
    assert bad["index"] == 1
    assert bad["message"] == f"feat(core): do it\n\n{body}"
    assert [v["rule"] for v in bad["violations"] if isinstance(v, dict)] == ["R7"]
    assert writer.calls == []


async def test_verify_stored_stops_on_altered_message() -> None:
    writer = FakeWriter()
    history = FakeHistory({"sha2": "feat(core): do it\n\nSigned-off-by: Hook <h@x.y>\n"})
    three = (
        _group(1, "a.py", "gone.py"),
        _group(2, "new.py"),
        _group(3, "t.py"),
    )
    with pytest.raises(StoredMessageChangedError) as caught:
        await _handler(writer, history=history).handle(_command(*three, verify_stored=True))
    error = caught.value
    assert error.error_code == "COMMITS_261_STORED_MESSAGE_CHANGED"
    metadata = error.metadata
    assert metadata["committed"] == [{"index": 1, "sha": "sha1", "title": "feat(core): do it"}]
    assert metadata["failed_index"] == 2
    assert metadata["sha"] == "sha2"
    assert metadata["remaining"] == [3]
    [violation] = metadata["violations"]
    assert isinstance(violation, dict)
    assert violation["rule"] == "R7"
    assert history.ranges == ["sha1^!", "sha2^!"]
    assert len(writer.calls) == 2


async def test_verify_stored_passes_when_message_is_unchanged() -> None:
    history = FakeHistory()
    result = await _handler(history=history).handle(_command(*ALL_IN_TWO, verify_stored=True))
    assert [item.sha for item in result.commits] == ["sha1", "sha2"]


async def test_without_verify_stored_history_is_not_read() -> None:
    history = FakeHistory({"sha1": "garbage"})
    await _handler(history=history).handle(_command(*ALL_IN_TWO))
    assert history.ranges == []
