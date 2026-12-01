"""The outcome of `commit --plan`."""

from commit_cli.utils import FrozenObject

from .executed_commit_dto import ExecutedCommitDTO


class CommitPlanExecutionDTO(FrozenObject):
    """What `commit` returns.

    Attributes:
        dry_run: `True` when nothing was written.
        commits: The commits, in plan order.
    """

    dry_run: bool
    commits: tuple[ExecutedCommitDTO, ...]
