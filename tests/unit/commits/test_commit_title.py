"""Lenient title parsing."""

import pytest

from commit_cli.bounded_context.commits.domain import CommitTitle

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("title", "type_token", "scope", "subject"),
    [
        ("feat: x", "feat", None, "x"),
        ("feat(auth): x: y", "feat", "auth", "x: y"),
        ("foo(Bar): ", "foo", "Bar", ""),
        ("feat(): x", "feat", "", "x"),
        ("feat:x", "feat", None, None),
        ("feat", "feat", None, None),
        ("", "", None, None),
        ("Closes: #1", "Closes", None, "#1"),
        ("feat (x): y", "feat", None, "y"),
    ],
)
def test_parse(title: str, type_token: str, scope: str | None, subject: str | None) -> None:
    parsed = CommitTitle.parse(title)
    assert (parsed.type_token, parsed.scope, parsed.subject) == (type_token, scope, subject)
