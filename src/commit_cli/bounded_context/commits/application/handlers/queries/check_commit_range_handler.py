"""Use case: check every non-merge commit of a revision range."""

from commit_cli.bounded_context.commits.application.dtos import (
    CommitCheckDTO,
    CommitMessageCheckDTO,
    CommitRangeCheckDTO,
    RawCommitDTO,
)
from commit_cli.bounded_context.commits.application.ports import ICommitHistoryReader
from commit_cli.bounded_context.commits.application.services import CommitMessageChecker
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.utils import FrozenObject


class CheckCommitRangeQuery(FrozenObject):
    """Ask for the rule check of a revision range.

    Attributes:
        rev_range: Revision range such as `origin/main..HEAD`.
    """

    rev_range: str


class CheckCommitRangeHandler(IHandler[CheckCommitRangeQuery, CommitRangeCheckDTO]):
    """Checks each commit of a range; violations are data in the result, never an error.

    Args:
        reader: Port that reads the commits.
        checker: Shared service that applies the rules.
    """

    def __init__(self, reader: ICommitHistoryReader, checker: CommitMessageChecker) -> None:
        self._reader: ICommitHistoryReader = reader
        self._checker: CommitMessageChecker = checker

    async def handle(self, action: CheckCommitRangeQuery) -> CommitRangeCheckDTO:
        """Check a range.

        Args:
            action: The range to check.

        Returns:
            Per-commit results and the counts of checked and violating commits.
        """
        commits: list[CommitCheckDTO] = []
        for raw in self._reader.read(action.rev_range):
            commits.append(self._check_commit(raw))
        return CommitRangeCheckDTO(
            range=action.rev_range,
            commits=tuple(commits),
            checked=len(commits),
            violating=sum(1 for commit in commits if commit.violations),
        )

    def _check_commit(self, raw: RawCommitDTO) -> CommitCheckDTO:
        result: CommitMessageCheckDTO = self._checker.check(raw.message)
        return CommitCheckDTO(sha=raw.sha, title=result.title, violations=result.violations)
