"""The plan for the staged changes."""

from commit_cli.utils import FrozenObject

from .proposed_commit_dto import ProposedCommitDTO


class CommitPlanDTO(FrozenObject):
    """What `plan` returns.

    Attributes:
        commits: The proposed commits in the order they should be made.
        staged_count: Staged files the plan covers.
    """

    commits: tuple[ProposedCommitDTO, ...]
    staged_count: int
