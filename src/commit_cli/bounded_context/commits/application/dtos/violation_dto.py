"""A broken rule as the outer layers see it."""

from commit_cli.utils import FrozenObject


class ViolationDTO(FrozenObject):
    """One rule a message breaks.

    Attributes:
        rule: Rule id (`R1`..`R6`).
        message: What is wrong.
        hint: How to fix it.
    """

    rule: str
    message: str
    hint: str
