"""CommitExecutionResponse: DTO mapping and the `<short sha> <title>` text."""

import pytest

from commit_cli.bounded_context.commits.application.dtos import (
    CommitPlanExecutionDTO,
    ExecutedCommitDTO,
)
from commit_cli.interfaces.cli.responses import CommitExecutionResponse

pytestmark = pytest.mark.unit


def test_render_uses_short_sha_and_title() -> None:
    dto = CommitPlanExecutionDTO(
        dry_run=False,
        commits=(
            ExecutedCommitDTO(
                index=1, sha="0123456789abcdef", title="feat: x", message="feat: x", files=("a",)
            ),
        ),
    )
    assert CommitExecutionResponse.from_dto(dto).render() == "0123456 feat: x"


def test_dry_run_marks_missing_sha() -> None:
    dto = CommitPlanExecutionDTO(
        dry_run=True,
        commits=(
            ExecutedCommitDTO(index=1, sha=None, title="fix: y", message="fix: y", files=("a",)),
        ),
    )
    response = CommitExecutionResponse.from_dto(dto)
    assert response.render() == "(dry-run) fix: y"
    assert response.model_dump(mode="json")["commits"][0]["sha"] is None
