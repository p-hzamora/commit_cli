"""Use case: remove the skill stubs."""

from commit_cli.bounded_context.skills.application.dtos import SkillInstallDTO
from commit_cli.bounded_context.skills.application.ports import (
    ISkillResourceReader,
    ISkillTargetFilesystem,
)
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject

from .retired_skill_stubs import remove_retired_stubs


class UninstallSkillsCommand(FrozenObject):
    """Ask to remove every skill stub this version ships."""


class UninstallSkillsHandler(IHandler[UninstallSkillsCommand, tuple[SkillInstallDTO, ...]]):
    """Removes each stub that is installed, retired ones included.

    Args:
        resources: Port that reads the packaged stubs (their names).
        target: Port over the skills folder.
    """

    def __init__(self, resources: ISkillResourceReader, target: ISkillTargetFilesystem) -> None:
        self._resources: ISkillResourceReader = resources
        self._target: ISkillTargetFilesystem = target

    async def handle(self, action: UninstallSkillsCommand) -> tuple[SkillInstallDTO, ...]:
        """Remove the stubs.

        Args:
            action: The command.

        Returns:
            One entry per stub, `removed` or `absent`, then one `removed` entry per
            retired stub removed.

        Raises:
            SkillPathIsLinkError: A skill path is a symbolic link.
            SkillWriteFailedError: A stub cannot be removed.
        """
        results: list[SkillInstallDTO] = []
        for name in sorted(self._resources.read_stubs()):
            path: str = self._target.locate(name)
            status: str = "removed" if self._target.remove(name) else "absent"
            results.append(SkillInstallDTO(name=name, path=path, status=status))
        return (*results, *remove_retired_stubs(self._target))
