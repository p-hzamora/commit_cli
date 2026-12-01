"""One commit the planner proposes."""

from commit_cli.utils import FrozenObject

from .commit_type import CommitType
from .scope import Scope
from .staged_file import StagedFile


class ProposedCommit(FrozenObject):
    """A group of staged files that belong in one commit.

    Attributes:
        type: Proposed type, or `None` when the agent must choose.
        scope: Proposed scope, or `None` when the agent must choose.
        files: The files, sorted by path.
        needs_review: Reasons the agent has to fill in `type` or `scope`.
    """

    type: CommitType | None
    scope: Scope | None
    files: tuple[StagedFile, ...]
    needs_review: tuple[str, ...]
