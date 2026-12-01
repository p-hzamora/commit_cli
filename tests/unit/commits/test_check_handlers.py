"""Handlers against fake ports."""

import pytest

from commit_cli.bounded_context.commits.application.dtos import RawCommitDTO
from commit_cli.bounded_context.commits.application.handlers import (
    CheckCommitMessageHandler,
    CheckCommitMessageQuery,
    CheckCommitRangeHandler,
    CheckCommitRangeQuery,
)
from commit_cli.bounded_context.commits.application.ports import (
    ICommitHistoryReader,
    ITrailerParser,
)
from commit_cli.bounded_context.commits.application.services import CommitMessageChecker
from commit_cli.exceptions import CommitMessageRulesViolatedError

pytestmark = pytest.mark.unit


class FakeTrailerParser(ITrailerParser):
    def __init__(self, trailers: tuple[str, ...] = ()) -> None:
        self.trailers = trailers
        self.calls: list[str] = []

    def parse(self, message: str) -> tuple[str, ...]:
        self.calls.append(message)
        return self.trailers


class FakeHistoryReader(ICommitHistoryReader):
    def __init__(self, commits: tuple[RawCommitDTO, ...]) -> None:
        self.commits = commits
        self.ranges: list[str] = []

    def read(self, rev_range: str) -> tuple[RawCommitDTO, ...]:
        self.ranges.append(rev_range)
        return self.commits


async def test_message_handler_returns_result_when_compliant() -> None:
    handler = CheckCommitMessageHandler(CommitMessageChecker(FakeTrailerParser()))
    result = await handler.handle(CheckCommitMessageQuery(message="feat: x"))
    assert result.title == "feat: x"
    assert result.violations == ()


async def test_message_handler_raises_with_title_and_violations() -> None:
    handler = CheckCommitMessageHandler(CommitMessageChecker(FakeTrailerParser()))
    with pytest.raises(CommitMessageRulesViolatedError) as raised:
        await handler.handle(CheckCommitMessageQuery(message="foo: x"))
    error = raised.value
    assert error.error_code == "COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED"
    assert error.metadata["title"] == "foo: x"
    violations = error.metadata["violations"]
    assert isinstance(violations, list)
    assert [item["rule"] for item in violations if isinstance(item, dict)] == ["R1", "R6"]
    assert all(
        set(item) == {"rule", "message", "hint"} for item in violations if isinstance(item, dict)
    )
    assert error.next_steps


async def test_trailers_from_the_port_become_r5() -> None:
    parser = FakeTrailerParser(("Signed-off-by: X <x@y.z>",))
    handler = CheckCommitMessageHandler(CommitMessageChecker(parser))
    with pytest.raises(CommitMessageRulesViolatedError) as raised:
        await handler.handle(CheckCommitMessageQuery(message="feat: x\n\nSigned-off-by: X <x@y.z>"))
    assert "R5" in str(raised.value.metadata["violations"])
    assert parser.calls == ["feat: x\n\nSigned-off-by: X <x@y.z>"]


@pytest.mark.parametrize(
    "message",
    ["", "# only comment", "# ------------------------ >8 ------------------------\nfeat: x"],
)
async def test_empty_message_does_not_call_the_trailer_parser(message: str) -> None:
    parser = FakeTrailerParser()
    handler = CheckCommitMessageHandler(CommitMessageChecker(parser))
    with pytest.raises(CommitMessageRulesViolatedError) as raised:
        await handler.handle(CheckCommitMessageQuery(message=message))
    violations = raised.value.metadata["violations"]
    assert isinstance(violations, list)
    assert [item["rule"] for item in violations if isinstance(item, dict)] == ["R1", "R2", "R6"]
    assert parser.calls == []


async def test_range_handler_reports_without_raising() -> None:
    reader = FakeHistoryReader(
        (
            RawCommitDTO(sha="a" * 40, message="feat: ok\n"),
            RawCommitDTO(sha="b" * 40, message="bad title\n"),
            RawCommitDTO(sha="c" * 40, message="fix(x): ok\n\nbody"),
        )
    )
    handler = CheckCommitRangeHandler(reader, CommitMessageChecker(FakeTrailerParser()))
    result = await handler.handle(CheckCommitRangeQuery(rev_range="main..HEAD"))
    assert reader.ranges == ["main..HEAD"]
    assert (result.range, result.checked, result.violating) == ("main..HEAD", 3, 1)
    assert [commit.title for commit in result.commits] == ["feat: ok", "bad title", "fix(x): ok"]
    assert [item.rule for item in result.commits[1].violations] == ["R1", "R2", "R6"]


async def test_range_handler_with_no_commits() -> None:
    handler = CheckCommitRangeHandler(
        FakeHistoryReader(()), CommitMessageChecker(FakeTrailerParser())
    )
    result = await handler.handle(CheckCommitRangeQuery(rev_range="a..b"))
    assert (result.checked, result.violating, result.commits) == (0, 0, ())
