"""Use case: is the installed commit-cli behind the published one?"""

from commit_cli.bounded_context.update.application.dtos import (
    PublishedVersionDTO,
    UpdateCheckDTO,
)
from commit_cli.bounded_context.update.application.ports import IPublishedVersionReader
from commit_cli.bounded_context.update.domain.policies import UpdateAssessmentPolicy
from commit_cli.bounded_context.update.domain.value_objects import UpdateAssessment, UpdateVerdict
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject

INSTALL_COMMAND: str = (
    "curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh"
)
SKILLS_COMMAND: str = "commit-cli skills install"


class CheckForUpdateQuery(FrozenObject):
    """Ask whether an update is available.

    Attributes:
        installed: Version of the running commit-cli.
    """

    installed: str


class CheckForUpdateHandler(IHandler[CheckForUpdateQuery, UpdateCheckDTO]):
    """Compares the installed version with the published one; never fails.

    Args:
        reader: Where the published version comes from.
        policy: The rule that compares the two versions.
    """

    def __init__(self, reader: IPublishedVersionReader, policy: UpdateAssessmentPolicy) -> None:
        self._reader: IPublishedVersionReader = reader
        self._policy: UpdateAssessmentPolicy = policy

    async def handle(self, action: CheckForUpdateQuery) -> UpdateCheckDTO:
        """Check once.

        Args:
            action: The query.

        Returns:
            The verdict; upgrade steps only when behind.
        """
        published: PublishedVersionDTO = self._reader.read()
        if published.version is None:
            return UpdateCheckDTO(
                installed=action.installed,
                published=None,
                verdict=UpdateVerdict.UNKNOWN,
                reason=published.reason,
                source=published.source,
            )
        assessment: UpdateAssessment = self._policy.assess(action.installed, published.version)
        steps: tuple[str, ...] = (
            (INSTALL_COMMAND, SKILLS_COMMAND) if assessment.verdict is UpdateVerdict.BEHIND else ()
        )
        return UpdateCheckDTO(
            installed=action.installed,
            published=published.version,
            verdict=assessment.verdict,
            reason=assessment.reason,
            next_steps=steps,
            source=published.source,
        )
