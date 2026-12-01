"""Commit types this tool proposes."""

from enum import StrEnum


class CommitType(StrEnum):
    """Types the planner can propose; the agent chooses the others."""

    FEAT = "feat"
    CHORE = "chore"
    DOCS = "docs"
    TEST = "test"
    UPDATE = "update"
