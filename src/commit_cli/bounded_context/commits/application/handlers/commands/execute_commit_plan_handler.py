"""Use case: create the commits of a plan, one per group, from the staged changes."""

from collections.abc import Sequence

from commit_cli.bounded_context.commits.application.dtos import (
    CommitMessageCheckDTO,
    CommitPlanExecutionDTO,
    ExecutedCommitDTO,
)
from commit_cli.bounded_context.commits.application.ports.git import (
    ICommitWriter,
    IStagedChangesReader,
)
from commit_cli.bounded_context.commits.application.services import CommitMessageChecker
from commit_cli.bounded_context.commits.domain.policies import PlanCoveragePolicy
from commit_cli.bounded_context.commits.domain.value_objects import (
    CommitTitle,
    FileStatus,
    PlanCoverage,
    StagedFile,
)
from commit_cli.exceptions import (
    CommitFailedError,
    NothingStagedError,
    PlanDoesNotMatchStagedError,
    PlanPathInMultipleGroupsError,
    PlanTitlesInvalidError,
)
from commit_cli.shared_kernel.application.handlers import IHandler
from commit_cli.shared_kernel.domain import JsonValue
from commit_cli.utils import FrozenObject

_REPLAN: str = "Run `commit-cli plan --output PLAN.json` again and fill in the new plan."


class PlannedGroupInput(FrozenObject):
    """One commit of the plan as the caller filled it in.

    Attributes:
        index: 1-based position in the plan.
        type: Commit type, or `None` when it was never chosen.
        scope: Commit scope, or `None` for none.
        subject: Description after `": "`.
        paths: Paths of the commit.
    """

    index: int
    type: str | None
    scope: str | None
    subject: str
    paths: tuple[str, ...]


class ExecuteCommitPlanCommand(FrozenObject):
    """Create the commits of a plan.

    Attributes:
        groups: The commits, in the order to create them.
        dry_run: Validate everything and write nothing.
    """

    groups: tuple[PlannedGroupInput, ...]
    dry_run: bool


class ExecuteCommitPlanHandler(IHandler[ExecuteCommitPlanCommand, CommitPlanExecutionDTO]):
    """Checks the titles and the coverage, then commits group by group.

    Args:
        reader: Port to the staged changes.
        writer: Port that creates one commit.
        checker: Applies the title rules R1 to R6.
        coverage_policy: Compares the plan with the index.
    """

    def __init__(
        self,
        *,
        reader: IStagedChangesReader,
        writer: ICommitWriter,
        checker: CommitMessageChecker,
        coverage_policy: PlanCoveragePolicy,
    ) -> None:
        self._reader: IStagedChangesReader = reader
        self._writer: ICommitWriter = writer
        self._checker: CommitMessageChecker = checker
        self._coverage_policy: PlanCoveragePolicy = coverage_policy

    async def handle(self, action: ExecuteCommitPlanCommand) -> CommitPlanExecutionDTO:
        """Validate the plan and, unless `dry_run`, create its commits.

        Args:
            action: The plan and whether to write.

        Returns:
            The commits; their `sha` is `None` in a dry run.

        Raises:
            PlanTitlesInvalidError: A title breaks a rule (nothing was committed).
            NothingStagedError: Nothing is staged.
            PlanPathInMultipleGroupsError: A path appears more than once.
            PlanDoesNotMatchStagedError: The plan and the index list different files.
            CommitFailedError: A commit failed; `metadata.committed` lists the earlier ones.
        """
        titles: list[str] = self._check_titles(action.groups)
        staged: tuple[StagedFile, ...] = await self._reader.read_staged()
        if not staged:
            raise NothingStagedError(
                "Nothing is staged.",
                next_steps=["Stage files with `git add`, then run `commit-cli plan` again."],
            )
        self._check_coverage(action.groups, staged)
        if action.dry_run:
            return CommitPlanExecutionDTO(
                dry_run=True,
                commits=tuple(
                    ExecutedCommitDTO(index=group.index, sha=None, title=title, files=group.paths)
                    for group, title in zip(action.groups, titles, strict=True)
                ),
            )
        by_path: dict[str, StagedFile] = {file.path: file for file in staged}
        done: list[ExecutedCommitDTO] = []
        for group, title in zip(action.groups, titles, strict=True):
            try:
                sha: str = await self._writer.commit_group(
                    paths=group.paths,
                    removed_paths=self._removed_paths(group.paths, by_path),
                    title=title,
                )
            except CommitFailedError as error:
                self._explain_partial_failure(error, group.index, done)
                raise
            done.append(
                ExecutedCommitDTO(index=group.index, sha=sha, title=title, files=group.paths)
            )
        return CommitPlanExecutionDTO(dry_run=False, commits=tuple(done))

    def _check_titles(self, groups: Sequence[PlannedGroupInput]) -> list[str]:
        titles: list[str] = []
        invalid: list[JsonValue] = []
        for group in groups:
            title: str = CommitTitle.compose(group.type, group.scope, group.subject)
            titles.append(title)
            result: CommitMessageCheckDTO = self._checker.check(title)
            if result.violations:
                violations: list[JsonValue] = [
                    {"rule": item.rule, "message": item.message, "hint": item.hint}
                    for item in result.violations
                ]
                invalid.append({"index": group.index, "title": title, "violations": violations})
        if invalid:
            raise PlanTitlesInvalidError(
                f"{len(invalid)} planned commit title(s) break the rules; nothing was committed.",
                {"commits": invalid},
                next_steps=[
                    "Fix `type`, `scope` and `subject` of the listed commits in the plan file.",
                    "Expected shape: `type(scope): subject`; run `commit-cli commit --plan` again.",
                ],
            )
        return titles

    def _check_coverage(
        self, groups: Sequence[PlannedGroupInput], staged: Sequence[StagedFile]
    ) -> None:
        coverage: PlanCoverage = self._coverage_policy.evaluate(
            [group.paths for group in groups], staged
        )
        if coverage.duplicated:
            raise PlanPathInMultipleGroupsError(
                f"{len(coverage.duplicated)} path(s) are listed more than once in the plan.",
                {"duplicated": list(coverage.duplicated)},
                next_steps=["List each file in exactly one commit of the plan file."],
            )
        if coverage.missing or coverage.extra:
            raise PlanDoesNotMatchStagedError(
                "The plan does not list the same files as the index: "
                f"{len(coverage.missing)} staged but missing, {len(coverage.extra)} planned but not staged.",
                {"missing": list(coverage.missing), "extra": list(coverage.extra)},
                next_steps=[
                    "The index changed after the plan was made.",
                    _REPLAN,
                ],
            )

    @staticmethod
    def _removed_paths(paths: Sequence[str], by_path: dict[str, StagedFile]) -> tuple[str, ...]:
        removed: list[str] = []
        for path in paths:
            file: StagedFile = by_path[path]
            if file.status is FileStatus.DELETED:
                removed.append(file.path)
            elif file.previous_path is not None:
                removed.append(file.previous_path)
        return tuple(removed)

    @staticmethod
    def _explain_partial_failure(
        error: CommitFailedError, failed_index: int, done: Sequence[ExecutedCommitDTO]
    ) -> None:
        error.metadata["committed"] = [
            {"index": item.index, "sha": item.sha, "title": item.title} for item in done
        ]
        error.metadata["failed_index"] = failed_index
        kept: str = (
            f"The {len(done)} earlier commit(s) were created and stay in the history."
            if done
            else "No commit was created."
        )
        error.next_steps = (
            kept,
            f"Commit {failed_index} and the later ones are still staged; fix the cause shown in "
            "`stderr_tail` (a hook, usually).",
            "Run `commit-cli plan --output PLAN.json` again for what remains, then `commit`.",
        )
