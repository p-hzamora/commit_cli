"""`commit-cli check` and `check-range`: validate commit messages against the team's rules."""

import asyncio
from pathlib import Path
from typing import Annotated

import typer

from commit_cli.bounded_context.commits.application.dtos import (
    CommitMessageCheckDTO,
    CommitRangeCheckDTO,
)
from commit_cli.bounded_context.commits.application.handlers import (
    CheckCommitMessageQuery,
    CheckCommitRangeQuery,
)
from commit_cli.exceptions import (
    CheckInputConflictError,
    CheckInputMissingError,
    ExitCodeEnum,
    MessageFileUnreadableError,
)
from commit_cli.interfaces.cli import output
from commit_cli.interfaces.cli.bootstrap import CommitsHandlers, build_commits
from commit_cli.interfaces.cli.options import JsonOption
from commit_cli.interfaces.cli.responses import (
    CommitCheckResponse,
    CommitRangeCheckResponse,
    CommitRangeItemResponse,
    ViolationResponse,
)


def _read_message_file(path: Path) -> str:
    """Read a commit-msg style file, or raise a usage error naming the reason."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        raise MessageFileUnreadableError(
            f"Cannot read the message file {str(path)!r}.",
            {"path": str(path), "reason": error.strerror or str(error)},
            next_steps=[
                "Check the path and its permissions.",
                'In a commit-msg hook pass the file git gives you: `commit-cli check --file "$1"`.',
            ],
        ) from error


def check(
    title: Annotated[
        str | None, typer.Argument(help="Commit title or message to check (or use --file).")
    ] = None,
    file: Annotated[
        Path | None,
        typer.Option(
            "--file", help="Path of a commit-msg hook file; comments and scissors are ignored."
        ),
    ] = None,
    as_json: JsonOption = False,
) -> None:
    """Check one commit message against rules R1..R6; exit 1 with the violations if it breaks any."""
    if title is None and file is None:
        raise CheckInputMissingError(
            "Pass a TITLE or --file PATH.",
            next_steps=['Run `commit-cli check "feat: add x"` or `commit-cli check --file PATH`.'],
        )
    if title is not None and file is not None:
        raise CheckInputConflictError(
            "Pass either a TITLE or --file PATH, not both.",
            next_steps=["Drop one of them."],
        )
    message: str = title if title is not None else _read_message_file(file) if file else ""
    handlers: CommitsHandlers = build_commits()
    result: CommitMessageCheckDTO = asyncio.run(
        handlers.check_message.handle(CheckCommitMessageQuery(message=message))
    )
    output.emit(CommitCheckResponse(title=result.title))


def check_range(
    rev_range: Annotated[
        str, typer.Argument(metavar="REV-RANGE", help="Revision range, e.g. `origin/main..HEAD`.")
    ],
    as_json: JsonOption = False,
) -> ExitCodeEnum:
    """Check every non-merge commit of a range (for CI); exit 1 when any commit breaks a rule."""
    handlers: CommitsHandlers = build_commits()
    result: CommitRangeCheckDTO = asyncio.run(
        handlers.check_range.handle(CheckCommitRangeQuery(rev_range=rev_range))
    )
    output.emit(
        CommitRangeCheckResponse(
            range=result.range,
            commits=tuple(
                CommitRangeItemResponse(
                    sha=commit.sha,
                    title=commit.title,
                    violations=tuple(
                        ViolationResponse(rule=item.rule, message=item.message, hint=item.hint)
                        for item in commit.violations
                    ),
                )
                for commit in result.commits
            ),
            checked=result.checked,
            violating=result.violating,
        )
    )
    return ExitCodeEnum.FAILURE if result.violating else ExitCodeEnum.OK
