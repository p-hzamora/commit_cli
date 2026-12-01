"""CommitPlanResponse: DTO mapping and the text render."""

import pytest

from commit_cli.bounded_context.commits.application.dtos import (
    CommitFileDTO,
    CommitPlanDTO,
    ProposedCommitDTO,
)
from commit_cli.interfaces.cli.responses import CommitPlanResponse

pytestmark = pytest.mark.unit


def _dto() -> CommitPlanDTO:
    return CommitPlanDTO(
        commits=(
            ProposedCommitDTO(
                type="feat",
                scope="handlers",
                files=(
                    CommitFileDTO(path="app/handlers/a.py", status="added"),
                    CommitFileDTO(path="app/handlers/b.py", status="added"),
                ),
                needs_review=(),
            ),
            ProposedCommitDTO(
                type=None,
                scope=None,
                files=(CommitFileDTO(path="x.py", status="modified"),),
                needs_review=(
                    "type: modified files, choose feat/fix/refactor/perf/style",
                    "scope: no valid scope derived, choose one",
                ),
            ),
        ),
        staged_count=3,
    )


def test_from_dto_numbers_commits_from_one_and_blanks_subject() -> None:
    response = CommitPlanResponse.from_dto(_dto())
    assert response.schema_version == 1
    assert response.staged_count == 3
    assert [commit.index for commit in response.commits] == [1, 2]
    assert [commit.subject for commit in response.commits] == ["", ""]
    assert response.commits[0].files[1].path == "app/handlers/b.py"


def test_render_uses_placeholders_and_blank_line_between_commits() -> None:
    assert CommitPlanResponse.from_dto(_dto()).render() == (
        "COMMIT 1: feat(handlers): <subject>\n"
        "    - app/handlers/a.py\n"
        "    - app/handlers/b.py\n"
        "\n"
        "COMMIT 2: <type>(<scope>): <subject>\n"
        "    - x.py\n"
        "    needs review: type: modified files, choose feat/fix/refactor/perf/style; "
        "scope: no valid scope derived, choose one"
    )
