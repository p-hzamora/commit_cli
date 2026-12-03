"""Unit tests for the SkillGuide value object."""

import pytest

from commit_cli.bounded_context.skills.domain import SkillGuide


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ("# Title\nbody", "Title"),
        ("intro\n## Second level\n", "Second level"),
        ("", ""),
        ("no heading here\nat all", ""),
        ("text # not a heading", ""),
        ("#   Spaced   \n", "Spaced"),
    ],
)
def test_title_is_first_heading(content: str, expected: str) -> None:
    assert SkillGuide(name="g", content=content).title == expected
