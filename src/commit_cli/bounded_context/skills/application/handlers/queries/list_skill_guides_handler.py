"""Use case: list the packaged guides."""

from commit_cli.bounded_context.skills.application.dtos import SkillGuideDTO
from commit_cli.bounded_context.skills.application.ports import ISkillResourceReader
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject

from .guide_title import guide_title


class ListSkillGuidesQuery(FrozenObject):
    """Ask for every guide this version ships."""


class ListSkillGuidesHandler(IHandler[ListSkillGuidesQuery, tuple[SkillGuideDTO, ...]]):
    """Lists the guides by name, without their content.

    Args:
        resources: Port that reads the packaged guides.
    """

    def __init__(self, resources: ISkillResourceReader) -> None:
        self._resources: ISkillResourceReader = resources

    async def handle(self, action: ListSkillGuidesQuery) -> tuple[SkillGuideDTO, ...]:
        """List the guides.

        Args:
            action: The query.

        Returns:
            Name and title of each guide, sorted by name.
        """
        return tuple(
            SkillGuideDTO(name=name, title=guide_title(content))
            for name, content in sorted(self._resources.read_guides().items())
        )
