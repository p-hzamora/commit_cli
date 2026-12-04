"""Composition root of the CLI: builds the commits, skills, hooks and update handlers with their adapters.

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
from commit_cli.bounded_context.hooks.application.handlers import (
    ApplyAgentHooksHandler,
    GuardRawGitCommitHandler,
    PlanAgentHooksHandler,
)
from commit_cli.bounded_context.hooks.domain.policies import RawGitCommitPolicy
from commit_cli.bounded_context.hooks.infrastructure.inbound import (
    ClaudeCodeHookProtocolAdapter,
    IAgentHookProtocol,
)
from commit_cli.bounded_context.hooks.infrastructure.outbound.agent_settings import (
    ClaudeCodeSettingsAdapter,
)
from commit_cli.bounded_context.skills.application.handlers import (
    GetSkillGuideHandler,
    InstallSkillsHandler,
    ListSkillGuidesHandler,
    UninstallSkillsHandler,
)
from commit_cli.bounded_context.skills.infrastructure.outbound.filesystem import (
    PackagedSkillResourceReaderAdapter,
    SkillsDirectoryAdapter,
)
from commit_cli.bounded_context.update.application.handlers import CheckForUpdateHandler
from commit_cli.bounded_context.update.application.ports import IPublishedVersionReader
from commit_cli.bounded_context.update.domain.policies import UpdateAssessmentPolicy
from commit_cli.bounded_context.update.infrastructure.outbound.http import (
    GithubPyprojectPublishedVersionAdapter,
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
            history=GitCommitHistoryReaderAdapter(working_directory),
            coverage_policy=PlanCoveragePolicy(),
        ),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class SkillsHandlers:
    """The skills use cases, wired.

    Attributes:
        list_guides: Handler behind `commit-cli skills list`.
        get_guide: Handler behind `commit-cli skills get`.
        install: Handler behind `commit-cli skills install`.
        uninstall: Handler behind `commit-cli skills uninstall`.
    """

    list_guides: ListSkillGuidesHandler
    get_guide: GetSkillGuideHandler
    install: InstallSkillsHandler
    uninstall: UninstallSkillsHandler


def build_skills(skills_dir: Path | None = None) -> SkillsHandlers:
    """Wire the skills handlers.

    Args:
        skills_dir: Agent skills folder; Claude Code's user skills folder when `None`.

    Returns:
        The handlers, sharing one resource reader and one target folder.
    """
    resources = PackagedSkillResourceReaderAdapter()
    target = SkillsDirectoryAdapter(skills_dir)
    return SkillsHandlers(
        list_guides=ListSkillGuidesHandler(resources),
        get_guide=GetSkillGuideHandler(resources),
        install=InstallSkillsHandler(resources, target),
        uninstall=UninstallSkillsHandler(resources, target),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class HooksHandlers:
    """The hooks use cases, wired.

    Attributes:
        guard: Handler behind `commit-cli hook claude-code`.
        plan: Handler behind `commit-cli hook install|uninstall` without `--yes`.
        apply: Handler behind `commit-cli hook install|uninstall --yes`.
        protocol: The agent's hook protocol (payload in, reply out).
    """

    guard: GuardRawGitCommitHandler
    plan: PlanAgentHooksHandler
    apply: ApplyAgentHooksHandler
    protocol: IAgentHookProtocol


def build_hooks(settings_path: Path | None = None) -> HooksHandlers:
    """Wire the hooks handlers for Claude Code.

    Args:
        settings_path: Claude Code settings file; its user settings when `None`.

    Returns:
        The handlers, sharing one settings adapter.
    """
    registry = ClaudeCodeSettingsAdapter(settings_path)
    return HooksHandlers(
        guard=GuardRawGitCommitHandler(RawGitCommitPolicy()),
        plan=PlanAgentHooksHandler(registry),
        apply=ApplyAgentHooksHandler(registry),
        protocol=ClaudeCodeHookProtocolAdapter(),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateHandlers:
    """The update use cases, wired.

    Attributes:
        check: Handler behind `commit-cli update check`.
    """

    check: CheckForUpdateHandler


def build_update(reader: IPublishedVersionReader | None = None) -> UpdateHandlers:
    """Wire the update handlers.

    Args:
        reader: Source of the published version; main's `pyproject.toml` on GitHub when `None`.

    Returns:
        The handlers.
    """
    return UpdateHandlers(
        check=CheckForUpdateHandler(
            reader or GithubPyprojectPublishedVersionAdapter(), UpdateAssessmentPolicy()
        )
    )
