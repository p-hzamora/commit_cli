"""Seam between an agent's hook protocol and the guard use case (anti-corruption layer)."""

import abc

from commit_cli.bounded_context.hooks.application.dtos import GuardDecisionDTO
from commit_cli.bounded_context.hooks.application.handlers import GuardRawGitCommitQuery


class IAgentHookProtocol(abc.ABC):
    """Translates one agent's hook payload into a query, and the decision back into its reply."""

    @abc.abstractmethod
    def to_query(self, payload: str) -> GuardRawGitCommitQuery | None:
        """Read the text the agent sent on stdin.

        Args:
            payload: Raw stdin.

        Returns:
            The query, or `None` when the payload is malformed or concerns no shell command.
        """

    @abc.abstractmethod
    def render(self, decision: GuardDecisionDTO) -> str:
        """Write the agent's reply for a decision.

        Args:
            decision: The guard's verdict.

        Returns:
            The text for stdout; empty when the agent needs no reply.
        """
