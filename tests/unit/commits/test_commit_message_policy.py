"""Rules R1..R7: each positive and negative, the edge-case table, and the output order."""

import pytest

from commit_cli.bounded_context.commits.domain import CommitMessage, CommitMessagePolicy, RuleId
from commit_cli.bounded_context.commits.domain.commit_rules import DEVOPS_REGEX

pytestmark = pytest.mark.unit

TRAILER = "Co-Authored-By: X <x@y.z>"


def rules(raw: str, trailers: tuple[str, ...] = ()) -> list[str]:
    violations = CommitMessagePolicy().evaluate(CommitMessage.from_raw(raw), trailers)
    return [str(item.rule) for item in violations]


def test_devops_regex_is_verbatim() -> None:
    assert DEVOPS_REGEX == (
        r"(build|chore|docs|feat|fix|perf|refactor|style|test|update)"
        r"(\(([a-zA-Z]+|([A-Z][A-Z]{1,32}-\d+))\))?: .*(.*\n*)*"
    )


@pytest.mark.parametrize("title", ["feat: x", "fix(auth): x", "chore(EVA-123): x", "update: y"])
def test_r1_passes_for_matching_titles(title: str) -> None:
    assert rules(title) == []


@pytest.mark.parametrize("title", ["x", "feat x", "feat:x", "feat(a-b): x", "Feat: x"])
def test_r1_fails_for_other_titles(title: str) -> None:
    assert "R1" in rules(title)


def test_r2_positive_and_negative() -> None:
    assert "R2" not in rules("feat: x")
    assert "R2" in rules("feat: ")
    assert "R2" in rules("feat:   ")
    assert "R2" in rules("feat")


def test_r3_positive_and_negative() -> None:
    assert rules("feat(auth): x") == []
    assert rules("feat(EVA-1): x") == []
    assert rules("feat(Auth): x") == ["R3"]
    assert "R3" in rules("feat(): x")


def test_r4_positive_and_negative() -> None:
    assert rules("feat: x\n\nbody") == []
    assert rules("feat: x\nbody") == ["R4"]
    assert rules("feat: x\n  \nbody") == []


def test_r5_positive_and_negative() -> None:
    assert rules("feat: x\n\nbody") == []
    violations = CommitMessagePolicy().evaluate(
        CommitMessage.from_raw(f"feat: x\n\n{TRAILER}"), (TRAILER,)
    )
    assert [item.rule for item in violations] == [RuleId.R5, RuleId.R7]
    assert TRAILER in violations[0].message


def test_r6_positive_and_negative() -> None:
    assert "R6" not in rules("refactor: x")
    assert "R6" in rules("foo: x")
    assert "R6" in rules("Feat: x")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", ["R1", "R2", "R6"]),
        ("# only a comment", ["R1", "R2", "R6"]),
        ("# ------------------------ >8 ------------------------\nfeat: x", ["R1", "R2", "R6"]),
        ("foo: x", ["R1", "R6"]),
        ("foo(Bar): ", ["R1", "R2", "R3", "R6"]),
        ("feat(Auth): x", ["R3"]),
        ("feat: ", ["R2"]),
        ("feat(auth): x\r\n\r\nbody\r\n", []),
        ("feat: x\r\nbody", ["R4"]),
        ("\n\nfeat: x", ["R1", "R2", "R6"]),
        ("feat: x\nbody", ["R4"]),
        ("feat: x\n\nbody", []),
        ("Closes: #1", ["R1", "R6"]),
    ],
)
def test_edge_case_table(raw: str, expected: list[str]) -> None:
    assert rules(raw) == expected


def test_edge_case_trailer_after_blank_line() -> None:
    assert rules(f"feat: x\n\n{TRAILER}", (TRAILER,)) == ["R5", "R7"]


def test_violations_come_in_rule_order() -> None:
    result = rules("foo(Bar): \nbody", (TRAILER,))
    assert result == ["R1", "R2", "R3", "R4", "R5", "R6"]
    assert result == sorted(result)


def test_every_violation_has_message_and_hint() -> None:
    violations = CommitMessagePolicy().evaluate(CommitMessage.from_raw("foo(Bar): \nx"), (TRAILER,))
    assert all(item.message and item.hint for item in violations)
