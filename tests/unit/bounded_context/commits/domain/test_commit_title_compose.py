"""CommitTitle.compose joins the parts without judging them."""

import pytest

from commit_cli.bounded_context.commits.domain.value_objects import CommitTitle

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("type_token", "scope", "subject", "expected"),
    [
        pytest.param("feat", "commits", "add rules", "feat(commits): add rules", id="scope"),
        pytest.param("fix", None, "typo", "fix: typo", id="no-scope"),
        pytest.param("fix", "", "typo", "fix: typo", id="empty-scope"),
        pytest.param(None, None, "typo", ": typo", id="no-type"),
        pytest.param(None, "core", "typo", "(core): typo", id="no-type-with-scope"),
        pytest.param("feat", "core", "", "feat(core): ", id="empty-subject"),
    ],
)
def test_compose(type_token: str | None, scope: str | None, subject: str, expected: str) -> None:
    assert CommitTitle.compose(type_token, scope, subject) == expected
