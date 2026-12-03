"""Rule R7: banned trailer keys at the start of any line after the title."""

import pytest

from commit_cli.bounded_context.commits.domain import CommitMessage, CommitMessagePolicy
from commit_cli.bounded_context.commits.domain.commit_rules import TRAILER_KEYS

pytestmark = pytest.mark.unit


def violations(raw: str) -> list[str]:
    result = CommitMessagePolicy().evaluate(CommitMessage.from_raw(raw), ())
    return [item.message for item in result if str(item.rule) == "R7"]


def test_the_thirteen_keys() -> None:
    assert len(TRAILER_KEYS) == 13


@pytest.mark.parametrize("key", sorted(TRAILER_KEYS))
def test_fires_anywhere_in_the_body(key: str) -> None:
    found = violations(f"feat: x\n\nfirst paragraph\n{key}: value\nmore text")
    assert found == [f"Message has banned trailer lines: {key}: value."]


@pytest.mark.parametrize("key", sorted(TRAILER_KEYS))
def test_is_case_insensitive_and_allows_leading_whitespace(key: str) -> None:
    assert violations(f"feat: x\n\ntext\n  {key.upper()}: v")
    assert violations(f"feat: x\n\ntext\n{key.lower()}: v")


def test_lists_every_offending_line_and_hints() -> None:
    raw = "feat: x\n\nFixes: 1\ntext\nCloses: 2"
    [item] = [
        i for i in CommitMessagePolicy().evaluate(CommitMessage.from_raw(raw), ()) if i.rule == "R7"
    ]
    assert "Fixes: 1; Closes: 2" in item.message
    assert item.hint == "Remove the line; trailers are not allowed anywhere in the message."


@pytest.mark.parametrize(
    "line",
    ["this closes: nothing", "Note: something", "Closes #3", "Fixesx: 1", "Reviewed-by-x: y"],
)
def test_does_not_fire_on_other_lines(line: str) -> None:
    assert violations(f"feat: x\n\n{line}") == []


def test_does_not_fire_on_the_title() -> None:
    assert violations("Fixes: nothing") == []


def test_ignores_comment_lines_after_normalisation() -> None:
    assert violations("feat: x\n\ntext\n# Fixes: 1") == []


def test_other_key_value_lines_are_allowed() -> None:
    assert violations("feat: x\n\nWhy: because\nImpact: low\ntext") == []
