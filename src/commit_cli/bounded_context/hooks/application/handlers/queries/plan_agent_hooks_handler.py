"""Use case: preview installing or removing the agent hook."""

from commit_cli.bounded_context.hooks.application.dtos import AgentSettingsChangeDTO
from commit_cli.bounded_context.hooks.application.ports import IAgentSettingsRegistry
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject


class PlanAgentHooksQuery(FrozenObject):
    """Ask what installing or removing the hook would change.

    Attributes:
        command: The hook command line to register.
        install: `True` to install, `False` to uninstall.
    """

    command: str
    install: bool = True


class PlanAgentHooksHandler(IHandler[PlanAgentHooksQuery, AgentSettingsChangeDTO]):
    """Reads the settings and reports the change, writing nothing.

    Args:
        registry: Port over the agent's settings file.
    """

    def __init__(self, registry: IAgentSettingsRegistry) -> None:
        self._registry: IAgentSettingsRegistry = registry

    async def handle(self, action: PlanAgentHooksQuery) -> AgentSettingsChangeDTO:
        """Plan the change.

        Args:
            action: The query.

        Returns:
            The status the change would have.

        Raises:
            HooksSettingsInvalidError: The settings file is not a JSON object.
        """
        return self._registry.plan(action.command, install=action.install)
