"""Use case: check one commit message and fail when it breaks a rule."""

from commit_cli.bounded_context.commits.application.dtos import CommitMessageCheckDTO
from commit_cli.bounded_context.commits.application.services import CommitMessageChecker
from commit_cli.bounded_context.commits.domain.commit_rules import ALLOWED_TYPES, EXPECTED_SHAPE
from commit_cli.exceptions import CommitMessageRulesViolatedError
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.shared_kernel.domain import JsonValue
from commit_cli.utils import FrozenObject


class CheckCommitMessageQuery(FrozenObject):
    """Ask whether a message follows the rules.

    Attributes:
        message: Raw message (a title, or the full text of a commit-msg file).
    """

    message: str


class CheckCommitMessageHandler(IHandler[CheckCommitMessageQuery, CommitMessageCheckDTO]):
    """Returns the check result, or raises when the message breaks a rule.

    Args:
        checker: Shared service that applies the rules.
    """

    def __init__(self, checker: CommitMessageChecker) -> None:
        self._checker: CommitMessageChecker = checker

    async def handle(self, action: CheckCommitMessageQuery) -> CommitMessageCheckDTO:
        """Check one message.

        Args:
            action: The message to check.

        Returns:
            The result, only when there are no violations.

        Raises:
            CommitMessageRulesViolatedError: One or more rules are broken
                (`metadata.title`, `metadata.violations`).
        """
        result: CommitMessageCheckDTO = self._checker.check(action.message)
        if not result.violations:
            return result
        violations: list[JsonValue] = [
            {"rule": item.rule, "message": item.message, "hint": item.hint}
            for item in result.violations
        ]
        rules: str = ", ".join(item.rule for item in result.violations)
        raise CommitMessageRulesViolatedError(
            f"Commit message breaks {len(violations)} rule(s): {rules}.",
            {"title": result.title, "violations": violations},
            next_steps=[
                "Fix each violation using its hint, then run `commit-cli check` again.",
                f"Expected shape: `{EXPECTED_SHAPE}`.",
                "Allowed types: " + ", ".join(ALLOWED_TYPES) + ".",
            ],
        )
