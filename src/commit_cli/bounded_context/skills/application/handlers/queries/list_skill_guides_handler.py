"""Use case: list the packaged guides."""

from commit_cli.bounded_context.skills.application.dtos import SkillGuideDTO
from commit_cli.bounded_context.skills.application.ports import ISkillResourceReader
from commit_cli.bounded_context.skills.domain import SkillGuide
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject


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
        guides: tuple[SkillGuide, ...] = tuple(
            SkillGuide(name=name, content=content)
            for name, content in sorted(self._resources.read_guides().items())
        )
        return tuple(SkillGuideDTO(name=guide.name, title=guide.title) for guide in guides)
