"""A commit of an executed (or previewed) plan."""

from commit_cli.utils import FrozenObject


class ExecutedCommitDTO(FrozenObject):
    """One planned commit.

    Attributes:
        index: 1-based position in the plan.
        sha: Full hash of the created commit; `None` in a dry run.
        title: The composed title.
        files: Paths the commit contains.
    """

    index: int
    sha: str | None
    title: str
    files: tuple[str, ...]
