"""Result of checking a revision range."""

from commit_cli.utils import FrozenObject

from .commit_check_dto import CommitCheckDTO


class CommitRangeCheckDTO(FrozenObject):
    """What the rules found in every non-merge commit of a range.

    Attributes:
        range: The revision range as given.
        commits: One entry per checked commit, in `git log` order.
        checked: Number of commits checked (merge commits are not counted).
        violating: Number of commits with at least one violation.
    """

    range: str
    commits: tuple[CommitCheckDTO, ...]
    checked: int
    violating: int
