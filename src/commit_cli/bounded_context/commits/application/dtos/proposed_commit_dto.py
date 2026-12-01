"""A commit proposed by the planner."""

from commit_cli.utils import FrozenObject

from .commit_file_dto import CommitFileDTO


class ProposedCommitDTO(FrozenObject):
    """One proposed commit.

    Attributes:
        type: Proposed type, or `None` when the agent must choose.
        scope: Proposed scope, or `None` when the agent must choose.
        files: The files, sorted by path.
        needs_review: Reasons the agent has to fill in `type` or `scope`.
    """

    type: str | None
    scope: str | None
    files: tuple[CommitFileDTO, ...]
    needs_review: tuple[str, ...]
