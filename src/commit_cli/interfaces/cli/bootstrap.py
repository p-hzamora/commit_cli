"""Composition root of the CLI: builds the commits handlers with their git adapters.

Called inside each command, so `--help` and `skills` never touch git.
"""

from dataclasses import dataclass
from pathlib import Path

from commit_cli.bounded_context.commits.application.handlers import (
    CheckCommitMessageHandler,
    CheckCommitRangeHandler,
    ExecuteCommitPlanHandler,
    ProposeCommitPlanHandler,
)
from commit_cli.bounded_context.commits.application.services import CommitMessageChecker
from commit_cli.bounded_context.commits.domain.policies import (
    CommitPlanningPolicy,
    PlanCoveragePolicy,
)
from commit_cli.bounded_context.commits.infrastructure.outbound.git import (
    GitCommitHistoryReaderAdapter,
    GitCommitWriterAdapter,
    GitStagedChangesReaderAdapter,
    GitTrailerParserAdapter,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class CommitsHandlers:
    """The commits use cases, wired.

    Attributes:
        check_message: Handler behind `commit-cli check`.
        check_range: Handler behind `commit-cli check-range`.
        plan: Handler behind `commit-cli plan`.
        commit: Handler behind `commit-cli commit`.
    """

    check_message: CheckCommitMessageHandler
    check_range: CheckCommitRangeHandler
    plan: ProposeCommitPlanHandler
    commit: ExecuteCommitPlanHandler


def build_commits(working_directory: Path | None = None) -> CommitsHandlers:
    """Wire the commits handlers.

    Args:
        working_directory: Directory git runs in; the process's own when `None`.

    Returns:
        The handlers, sharing one checker and one trailer parser.
    """
    checker = CommitMessageChecker(GitTrailerParserAdapter(working_directory))
    staged_reader = GitStagedChangesReaderAdapter(repository_path=working_directory or Path.cwd())
    return CommitsHandlers(
        check_message=CheckCommitMessageHandler(checker),
        check_range=CheckCommitRangeHandler(
            GitCommitHistoryReaderAdapter(working_directory), checker
        ),
        plan=ProposeCommitPlanHandler(reader=staged_reader, planning_policy=CommitPlanningPolicy()),
        commit=ExecuteCommitPlanHandler(
            reader=staged_reader,
            writer=GitCommitWriterAdapter(working_directory),
            checker=checker,
            coverage_policy=PlanCoveragePolicy(),
        ),
    )
