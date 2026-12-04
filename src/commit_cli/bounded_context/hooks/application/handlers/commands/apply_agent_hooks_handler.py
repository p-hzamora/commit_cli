"""Use case: install or remove the agent hook."""

from commit_cli.bounded_context.hooks.application.dtos import AgentSettingsChangeDTO
from commit_cli.bounded_context.hooks.application.ports import IAgentSettingsRegistry
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject


class ApplyAgentHooksCommand(FrozenObject):
    """Ask to install or remove the hook.

    Attributes:
        command: The hook command line to register.
        install: `True` to install, `False` to uninstall.
    """

    command: str
    install: bool = True


class ApplyAgentHooksHandler(IHandler[ApplyAgentHooksCommand, AgentSettingsChangeDTO]):
    """Writes the settings change; safe to repeat.

    Args:
        registry: Port over the agent's settings file.
    """

    def __init__(self, registry: IAgentSettingsRegistry) -> None:
        self._registry: IAgentSettingsRegistry = registry

    async def handle(self, action: ApplyAgentHooksCommand) -> AgentSettingsChangeDTO:
        """Apply the change.

        Args:
            action: The command.

        Returns:
            The status and the backup written, if any.

        Raises:
            HooksSettingsInvalidError: The settings file is not a JSON object.
            HooksSettingsWriteFailedError: The file or its backup cannot be written.
        """
        return self._registry.apply(action.command, install=action.install)
