"""Use case: read one packaged guide."""

from commit_cli.bounded_context.skills.application.dtos import SkillGuideDTO
from commit_cli.bounded_context.skills.application.ports import ISkillResourceReader
from commit_cli.bounded_context.skills.domain import SkillGuide
from commit_cli.exceptions import SkillGuideNotFoundError
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.shared_kernel.domain import JsonValue
from commit_cli.utils import FrozenObject


class GetSkillGuideQuery(FrozenObject):
    """Ask for one guide.

    Attributes:
        name: Guide name, e.g. `commit-cli`.
    """

    name: str


class GetSkillGuideHandler(IHandler[GetSkillGuideQuery, SkillGuideDTO]):
    """Returns a guide with its content.

    Args:
        resources: Port that reads the packaged guides.
    """

    def __init__(self, resources: ISkillResourceReader) -> None:
        self._resources: ISkillResourceReader = resources

    async def handle(self, action: GetSkillGuideQuery) -> SkillGuideDTO:
        """Read a guide.

        Args:
            action: The guide to read.

        Returns:
            The guide.

        Raises:
            SkillGuideNotFoundError: This version ships no guide of that name.
        """
        guides: dict[str, str] = self._resources.read_guides()
        if action.name not in guides:
            available: list[JsonValue] = []
            available.extend(
                sorted(guides)
            )  # list[str] is not a list[JsonValue]; extend is covariant
            raise SkillGuideNotFoundError(
                f"No guide named {action.name!r}.",
                {"available": available},
                next_steps=["Run `commit-cli skills list`."],
            )
        guide: SkillGuide = SkillGuide(name=action.name, content=guides[action.name])
        return SkillGuideDTO(name=guide.name, title=guide.title, content=guide.content)
