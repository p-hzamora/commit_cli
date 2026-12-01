"""Normalisation of raw commit messages."""

import pytest

from commit_cli.bounded_context.commits.domain import CommitMessage

pytestmark = pytest.mark.unit

SCISSORS = "# ------------------------ >8 ------------------------"


@pytest.mark.parametrize(
    ("raw", "text"),
    [
        ("feat: x", "feat: x"),
        ("feat: x\n# a comment\n\nbody\n", "feat: x\n\nbody"),
        ("# first\nfeat: x\n", "feat: x"),
        (f"feat: x\n\nbody\n{SCISSORS}\n# Do not modify\ndiff --git a b\n", "feat: x\n\nbody"),
        (f"feat: x\n{SCISSORS}   \nmore", "feat: x"),
        (f"{SCISSORS}\nfeat: x", ""),
        ("feat: x\r\n\r\nbody\r\n", "feat: x\n\nbody"),
        ("feat: x\rbody", "feat: x\nbody"),
        ("feat: x\n\n  \n\t\n", "feat: x"),
        ("\n\nfeat: x", "\n\nfeat: x"),
        ("  # indented is kept\nfeat: x", "  # indented is kept\nfeat: x"),
        ("", ""),
        ("# only\n# comments\n", ""),
    ],
)
def test_from_raw_normalises(raw: str, text: str) -> None:
    assert CommitMessage.from_raw(raw).text == text


def test_title_is_the_first_line() -> None:
    message = CommitMessage.from_raw("feat: x\n\nbody")
    assert message.title == "feat: x"
    assert message.lines == ("feat: x", "", "body")
    assert not message.is_empty


def test_empty_message_has_empty_title_and_no_lines() -> None:
    message = CommitMessage.from_raw("# nothing")
    assert message.is_empty
    assert message.title == ""
    assert message.lines == ()


def test_scissors_wins_over_comment_drop() -> None:
    message = CommitMessage.from_raw(f"feat: x\n{SCISSORS}\nnot a comment\n")
    assert message.text == "feat: x"
