"""`commit-cli update`: is a newer commit-cli published? Always exits 0."""

import asyncio

import typer

from commit_cli import __version__
from commit_cli.bounded_context.update.application.dtos import UpdateCheckDTO
from commit_cli.bounded_context.update.application.handlers import CheckForUpdateQuery
from commit_cli.interfaces.cli import output
from commit_cli.interfaces.cli.bootstrap import UpdateHandlers, build_update
from commit_cli.interfaces.cli.options import JsonOption
from commit_cli.interfaces.cli.responses import UpdateCheckResponse

update_app: typer.Typer = typer.Typer(
    help="Check whether a newer commit-cli is published.",
    no_args_is_help=True,
)


@update_app.command("check")
def check(as_json: JsonOption = False) -> None:
    """Compare the installed version with the published one (read-only; never fails)."""
    handlers: UpdateHandlers = build_update()
    result: UpdateCheckDTO = asyncio.run(
        handlers.check.handle(CheckForUpdateQuery(installed=__version__))
    )
    output.emit(UpdateCheckResponse.model_validate(result, from_attributes=True))
