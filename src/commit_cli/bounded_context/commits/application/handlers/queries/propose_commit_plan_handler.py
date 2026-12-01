"""Propose how the staged changes split into commits."""

from commit_cli.bounded_context.commits.application.dtos import (
    CommitFileDTO,
    CommitPlanDTO,
    ProposedCommitDTO,
)
from commit_cli.bounded_context.commits.application.ports.git import IStagedChangesReader
from commit_cli.bounded_context.commits.domain.policies import CommitPlanningPolicy
from commit_cli.bounded_context.commits.domain.value_objects import (
    CommitPlan,
    ProposedCommit,
    StagedFile,
)
from commit_cli.exceptions import NothingStagedError
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject


class ProposeCommitPlanQuery(FrozenObject):
    """Plan the staged changes; it takes no input."""


class ProposeCommitPlanHandler(IHandler[ProposeCommitPlanQuery, CommitPlanDTO]):
    """Reads the index and applies the planning policy."""

    def __init__(
        self, *, reader: IStagedChangesReader, planning_policy: CommitPlanningPolicy
    ) -> None:
        self._reader: IStagedChangesReader = reader
        self._planning_policy: CommitPlanningPolicy = planning_policy

    async def handle(self, action: ProposeCommitPlanQuery) -> CommitPlanDTO:
        """Plan the staged changes.

        Raises:
            NothingStagedError: Nothing is staged.
        """
        staged: tuple[StagedFile, ...] = await self._reader.read_staged()
        if not staged:
            raise NothingStagedError(
                "Nothing is staged.",
                next_steps=["Stage files with `git add`, then run `commit-cli plan` again."],
            )
        plan: CommitPlan = self._planning_policy.plan(staged)
        return CommitPlanDTO(
            commits=tuple(self._to_dto(commit) for commit in plan.commits),
            staged_count=len(staged),
        )

    @staticmethod
    def _to_dto(commit: ProposedCommit) -> ProposedCommitDTO:
        return ProposedCommitDTO(
            type=commit.type.value if commit.type else None,
            scope=commit.scope.value if commit.scope else None,
            files=tuple(
                CommitFileDTO(path=file.path, status=file.status.value) for file in commit.files
            ),
            needs_review=commit.needs_review,
        )
