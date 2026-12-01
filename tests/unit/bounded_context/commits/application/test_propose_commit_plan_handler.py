"""ProposeCommitPlanHandler over a fake staged-changes reader."""

import pytest

from commit_cli.bounded_context.commits.application.dtos import CommitFileDTO
from commit_cli.bounded_context.commits.application.handlers.queries import (
    ProposeCommitPlanHandler,
    ProposeCommitPlanQuery,
)
from commit_cli.bounded_context.commits.application.ports.git import IStagedChangesReader
from commit_cli.bounded_context.commits.domain.policies import (
    NO_TYPE_REASON,
    CommitPlanningPolicy,
)
from commit_cli.bounded_context.commits.domain.value_objects import FileStatus, StagedFile
from commit_cli.exceptions import NothingStagedError

pytestmark = pytest.mark.unit


class FakeStagedChangesReader(IStagedChangesReader):
    """In-memory index."""

    def __init__(self, files: tuple[StagedFile, ...]) -> None:
        self._files: tuple[StagedFile, ...] = files

    async def read_staged(self) -> tuple[StagedFile, ...]:
        return self._files


def _handler(*files: StagedFile) -> ProposeCommitPlanHandler:
    return ProposeCommitPlanHandler(
        reader=FakeStagedChangesReader(files), planning_policy=CommitPlanningPolicy()
    )


async def test_handle_with_nothing_staged_raises_coded_error() -> None:
    with pytest.raises(NothingStagedError) as caught:
        await _handler().handle(ProposeCommitPlanQuery())
    assert caught.value.error_code == "COMMITS_130_NOTHING_STAGED"
    assert caught.value.exit_code == 1
    assert caught.value.next_steps == (
        "Stage files with `git add`, then run `commit-cli plan` again.",
    )


async def test_handle_maps_plan_to_dto_with_staged_count() -> None:
    dto = await _handler(
        StagedFile(path="app/core/rule.py", status=FileStatus.MODIFIED),
        StagedFile(path="app/core/rule_two.py", status=FileStatus.ADDED),
        StagedFile(path="docs/a.md", status=FileStatus.DELETED),
    ).handle(ProposeCommitPlanQuery())

    assert dto.staged_count == 3
    code, docs = dto.commits
    assert (code.type, code.scope, code.needs_review) == (None, "core", (NO_TYPE_REASON,))
    assert code.files == (
        CommitFileDTO(path="app/core/rule.py", status="modified"),
        CommitFileDTO(path="app/core/rule_two.py", status="added"),
    )
    assert (docs.type, docs.scope, docs.needs_review) == ("docs", "docs", ())
    assert docs.files == (CommitFileDTO(path="docs/a.md", status="deleted"),)
