"""Result of checking one commit of a range."""

from commit_cli.utils import FrozenObject

from .violation_dto import ViolationDTO


class CommitCheckDTO(FrozenObject):
    """What the rules found in one commit.

    Attributes:
        sha: Full commit hash.
        title: Title of the normalised message.
        violations: Broken rules, in the order R1..R6.
    """

    sha: str
    title: str
    violations: tuple[ViolationDTO, ...]
