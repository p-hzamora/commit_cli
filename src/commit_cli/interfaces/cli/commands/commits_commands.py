"""`commit-cli plan`: propose how the staged changes split into commits (read-only)."""

import asyncio
from pathlib import Path
from typing import Annotated

import typer

from commit_cli.bounded_context.commits.application.dtos import CommitPlanDTO
from commit_cli.bounded_context.commits.application.handlers.queries import ProposeCommitPlanQuery
from commit_cli.interfaces.cli import bootstrap, output
from commit_cli.interfaces.cli.options import JsonOption
from commit_cli.interfaces.cli.output_file import check_output_path, write_result_file
from commit_cli.interfaces.cli.responses import CommitPlanResponse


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
