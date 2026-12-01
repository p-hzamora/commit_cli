"""One broken rule, with how to fix it."""

from commit_cli.utils import FrozenObject

from .rule_id import RuleId


class Violation(FrozenObject):
    """A rule a commit message breaks.

    Attributes:
        rule: Which rule was broken.
        message: What is wrong with this message.
        hint: How to fix it.
    """

    rule: RuleId
    message: str
    hint: str
