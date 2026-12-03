"""Use case: install or refresh the skill stubs."""

from commit_cli.bounded_context.skills.application.dtos import SkillInstallDTO
from commit_cli.bounded_context.skills.application.ports import (
    ISkillResourceReader,
    ISkillTargetFilesystem,
)
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject

from .retired_skill_stubs import remove_retired_stubs


class InstallSkillsCommand(FrozenObject):
    """Ask to install every skill stub this version ships."""


class InstallSkillsHandler(IHandler[InstallSkillsCommand, tuple[SkillInstallDTO, ...]]):
    """Writes each stub, skipping those already up to date, and removes retired ones.

    Args:
        resources: Port that reads the packaged stubs.
        target: Port over the skills folder.
    """

    def __init__(self, resources: ISkillResourceReader, target: ISkillTargetFilesystem) -> None:
        self._resources: ISkillResourceReader = resources
        self._target: ISkillTargetFilesystem = target

    async def handle(self, action: InstallSkillsCommand) -> tuple[SkillInstallDTO, ...]:
        """Install the stubs.

        Args:
            action: The command.

        Returns:
            One entry per stub, `created`, `updated` or `unchanged`, then one `removed`
            entry per retired stub removed.

        Raises:
            SkillPathIsLinkError: A skill path is a symbolic link.
            SkillWriteFailedError: A stub cannot be written.
        """
        results: list[SkillInstallDTO] = []
        for name, content in sorted(self._resources.read_stubs().items()):
            path: str = self._target.locate(name)
            previous: str | None = self._target.read(name)
            status: str = (
                "created" if previous is None else "unchanged" if previous == content else "updated"
            )
            if status != "unchanged":
                self._target.write(name, content)
            results.append(SkillInstallDTO(name=name, path=path, status=status))
        return (*results, *remove_retired_stubs(self._target))
