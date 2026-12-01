"""The ordered commits proposed for the index."""

from commit_cli.utils import FrozenObject

from .proposed_commit import ProposedCommit


class CommitPlan(FrozenObject):
    """What `plan` proposes.

    Attributes:
        commits: The proposed commits in the order they should be made.
    """

    commits: tuple[ProposedCommit, ...]
