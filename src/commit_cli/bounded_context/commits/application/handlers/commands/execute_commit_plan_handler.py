"""Use case: create the commits of a plan, one per group, from the staged changes."""

from collections.abc import Sequence

from commit_cli.bounded_context.commits.application.dtos import (
    CommitMessageCheckDTO,
    CommitPlanExecutionDTO,
    ExecutedCommitDTO,
    RawCommitDTO,
)
from commit_cli.bounded_context.commits.application.ports import ICommitHistoryReader
from commit_cli.bounded_context.commits.application.ports.git import (
    ICommitWriter,
    IStagedChangesReader,
)
from commit_cli.bounded_context.commits.application.services import CommitMessageChecker
from commit_cli.bounded_context.commits.domain.policies import PlanCoveragePolicy
from commit_cli.bounded_context.commits.domain.value_objects import (
    CommitMessage,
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
    StoredMessageChangedError,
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
        body: Free text after the title, or `None` for none.
    """

    index: int
    type: str | None
    scope: str | None
    subject: str
    paths: tuple[str, ...]
    body: str | None = None


class ExecuteCommitPlanCommand(FrozenObject):
    """Create the commits of a plan.

    Attributes:
        groups: The commits, in the order to create them.
        dry_run: Validate everything and write nothing.
        verify_stored: Re-check each commit's stored message and stop if a hook changed it.
    """

    groups: tuple[PlannedGroupInput, ...]
    dry_run: bool
    verify_stored: bool = False


class ExecuteCommitPlanHandler(IHandler[ExecuteCommitPlanCommand, CommitPlanExecutionDTO]):
    """Checks the messages and the coverage, then commits group by group.

    Args:
        reader: Port to the staged changes.
        writer: Port that creates one commit.
        checker: Applies the message rules R1 to R7.
        history: Port that reads a stored commit back, for `verify_stored`.
        coverage_policy: Compares the plan with the index.
    """

    def __init__(
        self,
        *,
        reader: IStagedChangesReader,
        writer: ICommitWriter,
        checker: CommitMessageChecker,
        history: ICommitHistoryReader,
        coverage_policy: PlanCoveragePolicy,
    ) -> None:
        self._reader: IStagedChangesReader = reader
        self._writer: ICommitWriter = writer
        self._checker: CommitMessageChecker = checker
        self._history: ICommitHistoryReader = history
        self._coverage_policy: PlanCoveragePolicy = coverage_policy

    async def handle(self, action: ExecuteCommitPlanCommand) -> CommitPlanExecutionDTO:
        """Validate the plan and, unless `dry_run`, create its commits.

        Args:
            action: The plan and whether to write.

        Returns:
            The commits; their `sha` is `None` in a dry run.

        Raises:
            PlanTitlesInvalidError: A message breaks a rule (nothing was committed).
            NothingStagedError: Nothing is staged.
            PlanPathInMultipleGroupsError: A path appears more than once.
            PlanDoesNotMatchStagedError: The plan and the index list different files.
            CommitFailedError: A commit failed; `metadata.committed` lists the earlier ones.
            StoredMessageChangedError: With `verify_stored`, a stored message breaks a rule.
        """
        titles: list[str] = self._check_messages(action.groups)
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
                    ExecutedCommitDTO(
                        index=group.index,
                        sha=None,
                        title=title,
                        message=CommitMessage.compose(title, group.body),
                        files=group.paths,
                    )
                    for group, title in zip(action.groups, titles, strict=True)
                ),
            )
        by_path: dict[str, StagedFile] = {file.path: file for file in staged}
        done: list[ExecutedCommitDTO] = []
        for position, (group, title) in enumerate(zip(action.groups, titles, strict=True)):
            message: str = CommitMessage.compose(title, group.body)
            try:
                sha: str = await self._writer.commit_group(
                    paths=group.paths,
                    removed_paths=self._removed_paths(group.paths, by_path),
                    message=message,
                )
            except CommitFailedError as error:
                self._explain_partial_failure(error, group.index, done)
                raise
            if action.verify_stored:
                self._verify_stored(sha, group.index, action.groups[position + 1 :], done)
            done.append(
                ExecutedCommitDTO(
                    index=group.index, sha=sha, title=title, message=message, files=group.paths
                )
            )
        return CommitPlanExecutionDTO(dry_run=False, commits=tuple(done))

    def _check_messages(self, groups: Sequence[PlannedGroupInput]) -> list[str]:
        titles: list[str] = []
        invalid: list[JsonValue] = []
        for group in groups:
            title: str = CommitTitle.compose(group.type, group.scope, group.subject)
            message: str = CommitMessage.compose(title, group.body)
            titles.append(title)
            result: CommitMessageCheckDTO = self._checker.check(message)
            if result.violations:
                invalid.append(
                    {
                        "index": group.index,
                        "title": title,
                        "message": message,
                        "violations": self._violations_json(result),
                    }
                )
        if invalid:
            raise PlanTitlesInvalidError(
                f"{len(invalid)} planned commit message(s) break the rules; nothing was committed.",
                {"commits": invalid},
                next_steps=[
                    "Fix `type`, `scope`, `subject` and `body` of the listed commits in the plan file.",
                    "Expected shape: `type(scope): subject`; run `commit-cli commit --plan` again.",
                ],
            )
        return titles

    @staticmethod
    def _violations_json(result: CommitMessageCheckDTO) -> list[JsonValue]:
        return [
            {"rule": item.rule, "message": item.message, "hint": item.hint}
            for item in result.violations
        ]

    def _verify_stored(
        self,
        sha: str,
        failed_index: int,
        remaining: Sequence[PlannedGroupInput],
        done: Sequence[ExecutedCommitDTO],
    ) -> None:
        stored: tuple[RawCommitDTO, ...] = self._history.read(f"{sha}^!")
        result: CommitMessageCheckDTO = self._checker.check(stored[0].message if stored else "")
        if not result.violations:
            return
        raise StoredMessageChangedError(
            f"The stored message of commit {failed_index} ({sha[:7]}) breaks the rules; "
            "a hook changed it.",
            {
                "committed": [
                    {"index": item.index, "sha": item.sha, "title": item.title} for item in done
                ],
                "failed_index": failed_index,
                "sha": sha,
                "violations": self._violations_json(result),
                "remaining": [group.index for group in remaining],
            },
            next_steps=[
                f"Commit {failed_index} stays in the history as stored; nothing was amended or reset.",
                "Commits after it are still staged. Fix the hook that rewrote the message.",
                "Run `commit-cli plan --output PLAN.json` again for what remains, then `commit`.",
            ],
        )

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
