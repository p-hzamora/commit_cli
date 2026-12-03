"""`commit-cli plan` (read-only) and `commit-cli commit` (creates the planned commits)."""

import asyncio
import sys
from pathlib import Path
from typing import Annotated

import typer

from commit_cli.bounded_context.commits.application.dtos import (
    CommitPlanDTO,
    CommitPlanExecutionDTO,
)
from commit_cli.bounded_context.commits.application.handlers import (
    ExecuteCommitPlanCommand,
    PlannedGroupInput,
)
from commit_cli.bounded_context.commits.application.handlers.queries import ProposeCommitPlanQuery
from commit_cli.exceptions import ConfirmationRequiredError
from commit_cli.interfaces.cli import bootstrap, output
from commit_cli.interfaces.cli.options import JsonOption
from commit_cli.interfaces.cli.output_file import check_output_path, write_result_file
from commit_cli.interfaces.cli.plan_file import read_plan_file
from commit_cli.interfaces.cli.responses import CommitExecutionResponse, CommitPlanResponse


def plan(
    output_path: Annotated[
        Path | None,
        typer.Option("--output", help="Also write the plan to this file as pretty JSON."),
    ] = None,
    as_json: JsonOption = False,
) -> None:
    """Propose commits for the staged changes; never writes to git."""
    if output_path is not None:
        check_output_path(output_path)
    result: CommitPlanDTO = asyncio.run(
        bootstrap.build_commits().plan.handle(ProposeCommitPlanQuery())
    )
    response: CommitPlanResponse = CommitPlanResponse.from_dto(result)
    if output_path is not None:
        write_result_file(response, output_path)
    output.emit(response)


def is_interactive() -> bool:
    """Whether a person can be asked: stdin is a terminal and stdout is not a JSON stream."""
    return sys.stdin.isatty() and not output.json_mode()


def _command_from(
    plan_response: CommitPlanResponse, *, dry_run: bool, verify_stored: bool
) -> ExecuteCommitPlanCommand:
    return ExecuteCommitPlanCommand(
        groups=tuple(
            PlannedGroupInput(
                index=commit.index,
                type=commit.type,
                scope=commit.scope,
                subject=commit.subject,
                paths=tuple(file.path for file in commit.files),
                body=commit.body,
            )
            for commit in plan_response.commits
        ),
        dry_run=dry_run,
        verify_stored=verify_stored,
    )


def _confirm(plan_response: CommitPlanResponse) -> None:
    """Show the planned commits on stderr and ask; abort on "no"."""
    shown: CommitPlanResponse = plan_response.model_copy(
        update={
            "commits": tuple(
                commit.model_copy(update={"needs_review": ()}) for commit in plan_response.commits
            )
        }
    )
    typer.echo(shown.render(), err=True)
    typer.confirm(f"Create {len(shown.commits)} commit(s)?", abort=True, err=True)


def commit(
    plan_path: Annotated[
        Path,
        typer.Option(
            "--plan", help="Plan file written by `plan --output`, with subjects filled in."
        ),
    ],
    yes: Annotated[bool, typer.Option("--yes", help="Create the commits without asking.")] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Validate the plan and show the commits; write nothing."),
    ] = False,
    verify: Annotated[
        bool,
        typer.Option(
            "--verify",
            help="Re-check each commit's stored message; stop if a hook changed it.",
        ),
    ] = False,
    as_json: JsonOption = False,
) -> None:
    """Create one commit per plan group from the staged changes; hooks run."""
    plan_response: CommitPlanResponse = read_plan_file(plan_path)
    handler = bootstrap.build_commits().commit
    preview: CommitPlanExecutionDTO = asyncio.run(
        handler.handle(_command_from(plan_response, dry_run=True, verify_stored=False))
    )
    if dry_run:
        output.emit(CommitExecutionResponse.from_dto(preview))
        return
    if not yes:
        if not is_interactive():
            raise ConfirmationRequiredError(
                "Creating commits needs confirmation, and there is no terminal to ask on.",
                {"plan": str(plan_path)},
                next_steps=[
                    "Run `commit-cli commit --plan PLAN.json --dry-run` to preview.",
                    "Add `--yes` to create the commits without asking.",
                ],
            )
        _confirm(plan_response)
    result: CommitPlanExecutionDTO = asyncio.run(
        handler.handle(_command_from(plan_response, dry_run=False, verify_stored=verify))
    )
    output.emit(CommitExecutionResponse.from_dto(result))
