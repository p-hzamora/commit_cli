"""`commit-cli hook`: the agent guard against raw `git commit`, and its installer."""

import asyncio
import os
import sys
from pathlib import Path
from typing import Annotated

import typer

from commit_cli.bounded_context.hooks.application.dtos import AgentSettingsChangeDTO
from commit_cli.bounded_context.hooks.application.handlers import (
    ApplyAgentHooksCommand,
    PlanAgentHooksQuery,
)
from commit_cli.interfaces.cli import output
from commit_cli.interfaces.cli.bootstrap import HooksHandlers, build_hooks
from commit_cli.interfaces.cli.hook_command_line import claude_code_hook_command
from commit_cli.interfaces.cli.hook_error_log import log_hook_error
from commit_cli.interfaces.cli.options import JsonOption
from commit_cli.interfaces.cli.responses import AgentHooksResponse

AGENT: str = "claude-code"
RECURSION_GUARD: str = "COMMIT_CLI_HOOK"

SettingsOption = Annotated[
    Path | None,
    typer.Option(
        "--settings",
        dir_okay=False,
        help="Settings file (default: $CLAUDE_CONFIG_DIR/settings.json or ~/.claude/settings.json).",
    ),
]
YesOption = Annotated[bool, typer.Option("--yes", help="Write the change (default: preview).")]

hook_app: typer.Typer = typer.Typer(
    help="Guard agents from raw `git commit` (`hook claude-code`) and install that guard.",
    no_args_is_help=True,
)
install_app: typer.Typer = typer.Typer(
    help="Register the guard in an agent's settings (preview; `--yes` writes).",
    no_args_is_help=True,
)
uninstall_app: typer.Typer = typer.Typer(
    help="Remove the guard from an agent's settings (preview; `--yes` writes).",
    no_args_is_help=True,
)
hook_app.add_typer(install_app, name="install")
hook_app.add_typer(uninstall_app, name="uninstall")


@hook_app.command("claude-code")
def claude_code() -> None:
    """Claude Code PreToolUse hook: reads the call on stdin, denies a raw `git commit`.

    Prints nothing unless it denies, and always exits 0: a failure is logged to
    `$XDG_STATE_HOME/commit-cli/hook-errors.log` and the command is allowed.
    """
    if os.environ.get(RECURSION_GUARD) == "1":
        return
    try:
        handlers: HooksHandlers = build_hooks()
        query = handlers.protocol.to_query(sys.stdin.read())
        if query is None:
            return
        decision = asyncio.run(handlers.guard.handle(query))
        reply: str = handlers.protocol.render(decision)
        if reply:
            sys.stdout.write(reply + "\n")
    except Exception as error:  # fail open: a broken guard must never block the agent
        log_hook_error(error)


def _settings_change(*, install: bool, settings: Path | None, yes: bool) -> None:
    """Preview or apply one install or uninstall, then print it."""
    handlers: HooksHandlers = build_hooks(settings)
    command: str = claude_code_hook_command()
    change: AgentSettingsChangeDTO
    if yes:
        change = asyncio.run(
            handlers.apply.handle(ApplyAgentHooksCommand(command=command, install=install))
        )
    else:
        change = asyncio.run(
            handlers.plan.handle(PlanAgentHooksQuery(command=command, install=install))
        )
    output.emit(
        AgentHooksResponse(
            agent=AGENT,
            action="install" if install else "uninstall",
            status=change.status,
            settings_path=change.settings_path,
            command=command if install else "",
            preview=not yes,
            backup_path=change.backup_path,
        )
    )


@install_app.command("claude-code")
def install_claude_code(
    yes: YesOption = False, settings: SettingsOption = None, as_json: JsonOption = False
) -> None:
    """Register the guard in Claude Code's settings (safe to re-run)."""
    _settings_change(install=True, settings=settings, yes=yes)


@uninstall_app.command("claude-code")
def uninstall_claude_code(
    yes: YesOption = False, settings: SettingsOption = None, as_json: JsonOption = False
) -> None:
    """Remove commit-cli's guard from Claude Code's settings; other hooks stay."""
    _settings_change(install=False, settings=settings, yes=yes)
