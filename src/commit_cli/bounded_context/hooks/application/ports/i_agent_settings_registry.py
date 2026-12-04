"""Port: the agent's settings file where the guard hook is registered."""

import abc

from commit_cli.bounded_context.hooks.application.dtos import AgentSettingsChangeDTO


class IAgentSettingsRegistry(abc.ABC):
    """Adds or removes commit-cli's own hook handler, leaving everything else untouched."""

    @abc.abstractmethod
    def plan(self, command: str, *, install: bool) -> AgentSettingsChangeDTO:
        """Report what `apply` would do, without writing.

        Args:
            command: The hook command line to register (ignored when uninstalling).
            install: `True` to register the hook, `False` to remove it.

        Returns:
            The status the change would have.

        Raises:
            HooksSettingsInvalidError: The settings file is not a JSON object.
        """

    @abc.abstractmethod
    def apply(self, command: str, *, install: bool) -> AgentSettingsChangeDTO:
        """Register or remove the hook, backing the file up when it changes.

        Args:
            command: The hook command line to register (ignored when uninstalling).
            install: `True` to register the hook, `False` to remove it.

        Returns:
            The status and the backup written, if any.

        Raises:
            HooksSettingsInvalidError: The settings file is not a JSON object.
            HooksSettingsWriteFailedError: The file or its backup cannot be written.
        """
