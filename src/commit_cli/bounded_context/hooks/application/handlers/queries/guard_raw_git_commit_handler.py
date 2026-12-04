"""Use case: decide whether an agent may run a command."""

from commit_cli.bounded_context.hooks.application.dtos import GuardDecisionDTO
from commit_cli.bounded_context.hooks.domain.policies import RawGitCommitPolicy
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject

DENY_REASON: str = (
    "Raw `git commit` is blocked: commit with the git-commit skill instead. "
    "Run `commit-cli plan --json`, fill in the plan, then `commit-cli commit --plan PATH`."
)


class GuardRawGitCommitQuery(FrozenObject):
    """Ask whether a shell command may run.

    Attributes:
        command: The shell command line the agent wants to run.
    """

    command: str


class GuardRawGitCommitHandler(IHandler[GuardRawGitCommitQuery, GuardDecisionDTO]):
    """Denies commands that run `git commit` and allows everything else.

    Args:
        policy: The rule that spots a raw `git commit`.
    """

    def __init__(self, policy: RawGitCommitPolicy) -> None:
        self._policy: RawGitCommitPolicy = policy

    async def handle(self, action: GuardRawGitCommitQuery) -> GuardDecisionDTO:
        """Decide on one command.

        Args:
            action: The query.

        Returns:
            A denial with the reason, or an allowance.
        """
        if self._policy.is_raw_git_commit(action.command):
            return GuardDecisionDTO(denied=True, reason=DENY_REASON)
        return GuardDecisionDTO(denied=False)
