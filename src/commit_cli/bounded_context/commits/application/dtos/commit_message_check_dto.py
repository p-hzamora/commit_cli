"""Result of checking one message."""

from commit_cli.utils import FrozenObject

from .violation_dto import ViolationDTO


class CommitMessageCheckDTO(FrozenObject):
    """What the rules found in one message.

    Attributes:
        title: Title of the normalised message (empty when nothing is left).
        violations: Broken rules, in the order R1..R6.
    """

    title: str
    violations: tuple[ViolationDTO, ...]
