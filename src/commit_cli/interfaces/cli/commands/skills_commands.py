"""`commit-cli skills`: version-matched guides that installed agent skills load at run time."""

import asyncio
from pathlib import Path
from typing import Annotated

import typer

from commit_cli.bounded_context.skills.application.dtos import SkillGuideDTO, SkillInstallDTO
from commit_cli.bounded_context.skills.application.handlers import (
    GetSkillGuideQuery,
    InstallSkillsCommand,
    ListSkillGuidesQuery,
    UninstallSkillsCommand,
)
from commit_cli.interfaces.cli import output
from commit_cli.interfaces.cli.bootstrap import SkillsHandlers, build_skills
from commit_cli.interfaces.cli.options import JsonOption
from commit_cli.interfaces.cli.responses import (
    SkillGuideListResponse,
    SkillGuideResponse,
    SkillInstallListResponse,
    SkillInstallResponse,
)

SkillsDirOption = Annotated[
    Path | None,
    typer.Option(
        "--dir",
        file_okay=False,
        help="Agent skills folder (default: $CLAUDE_CONFIG_DIR/skills or ~/.claude/skills).",
    ),
]

skills_app: typer.Typer = typer.Typer(
    help="Agent skill: install the stub, and serve the guide it loads (`commit-cli skills get commit-cli`).",
    no_args_is_help=True,
)


def _install_response(results: tuple[SkillInstallDTO, ...]) -> SkillInstallListResponse:
    return SkillInstallListResponse(
        skills=tuple(
            SkillInstallResponse(name=item.name, path=item.path, status=item.status)
            for item in results
        )
    )


@skills_app.command("list")
def list_guides(as_json: JsonOption = False) -> None:
    """List the guides this commit-cli version ships."""
    handlers: SkillsHandlers = build_skills()
    guides: tuple[SkillGuideDTO, ...] = asyncio.run(
        handlers.list_guides.handle(ListSkillGuidesQuery())
    )
    output.emit(
        SkillGuideListResponse(
            guides=tuple(SkillGuideResponse(name=item.name, title=item.title) for item in guides)
        )
    )


@skills_app.command("get")
def get_guide(
    name: Annotated[str, typer.Argument(help="Guide name, e.g. `commit-cli`.")],
    as_json: JsonOption = False,
) -> None:
    """Print a guide (what an agent reads before using commit-cli)."""
    handlers: SkillsHandlers = build_skills()
    guide: SkillGuideDTO = asyncio.run(handlers.get_guide.handle(GetSkillGuideQuery(name=name)))
    output.emit(SkillGuideResponse(name=guide.name, title=guide.title, content=guide.content))


@skills_app.command("install")
def install_skills(skills_dir: SkillsDirOption = None, as_json: JsonOption = False) -> None:
    """Install or refresh the agent skill stub (safe to re-run; run again after upgrading)."""
    handlers: SkillsHandlers = build_skills(skills_dir)
    output.emit(_install_response(asyncio.run(handlers.install.handle(InstallSkillsCommand()))))


@skills_app.command("uninstall")
def uninstall_skills(skills_dir: SkillsDirOption = None, as_json: JsonOption = False) -> None:
    """Remove the agent skill stub that `skills install` wrote (safe to re-run)."""
    handlers: SkillsHandlers = build_skills(skills_dir)
    output.emit(_install_response(asyncio.run(handlers.uninstall.handle(UninstallSkillsCommand()))))
