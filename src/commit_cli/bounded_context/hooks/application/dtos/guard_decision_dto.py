"""The guard's verdict on one command."""

from commit_cli.utils import FrozenObject


class GuardDecisionDTO(FrozenObject):
    """Whether an agent may run a command.

    Attributes:
        denied: `True` when the command must not run.
        reason: What to do instead; empty when allowed.
    """

    denied: bool
    reason: str = ""
