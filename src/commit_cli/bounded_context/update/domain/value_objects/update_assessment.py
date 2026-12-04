"""A verdict with the reason behind it."""

from commit_cli.utils import FrozenObject

from .update_verdict import UpdateVerdict


class UpdateAssessment(FrozenObject):
    """The result of comparing two versions.

    Attributes:
        verdict: How installed compares with published.
        reason: Why the verdict is `unknown`; empty otherwise.
    """

    verdict: UpdateVerdict
    reason: str = ""
