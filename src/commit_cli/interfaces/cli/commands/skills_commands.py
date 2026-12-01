"""`commit-cli skills`: version-matched guides that installed agent skills load at run time."""

from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Annotated

import typer

from commit_cli.exceptions import (
    SkillGuideNotFoundError,
)
from commit_cli.interfaces.cli import output
from commit_cli.interfaces.cli.options import JsonOption
from commit_cli.interfaces.cli.responses import SkillGuideListResponse, SkillGuideResponse
from commit_cli.shared_kernel.domain import (
    JsonValue,
)

GUIDES_FOLDER: str = "skill_guides"
GUIDES_ROOT: Path = (
    Path(__file__).resolve().parents[5] / GUIDES_FOLDER
)  # commands/cli/interfaces/commit_cli/src/<root>
GUIDE_SUFFIX: str = ".md"

skills_app: typer.Typer = typer.Typer(
    help="Guides for agent skills; the installed skill stub runs `commit-cli skills get commit-cli`.",
    no_args_is_help=True,
)


def _guides() -> dict[str, Traversable]:
    """The guides of the installed package (hatch `force-include`), else those of the source tree."""
    packaged: Traversable = files("commit_cli").joinpath(GUIDES_FOLDER)
    folder: Traversable | Path = packaged if packaged.is_dir() else GUIDES_ROOT
    return {
        item.name.removesuffix(GUIDE_SUFFIX): item
        for item in folder.iterdir()
        if item.name.endswith(GUIDE_SUFFIX)
    }


def _title(content: str) -> str:
    return next(
        (line.lstrip("# ").strip() for line in content.splitlines() if line.startswith("#")), ""
    )


@skills_app.command("list")
def list_guides(as_json: JsonOption = False) -> None:
    """List the guides this commit-cli version ships."""
    guides: tuple[SkillGuideResponse, ...] = tuple(
        SkillGuideResponse(name=name, title=_title(item.read_text(encoding="utf-8")))
        for name, item in sorted(_guides().items())
    )
    output.emit(SkillGuideListResponse(guides=guides))


@skills_app.command("get")
def get_guide(
    name: Annotated[str, typer.Argument(help="Guide name, e.g. `commit-cli`.")],
    as_json: JsonOption = False,
) -> None:
    """Print a guide (what an agent reads before using commit-cli)."""
    guides: dict[str, Traversable] = _guides()
    if name not in guides:
        available: list[JsonValue] = []
        available.extend(sorted(guides))  # list[str] is not a list[JsonValue]; extend is covariant
        raise SkillGuideNotFoundError(
            f"No guide named {name!r}.",
            {"available": available},
            next_steps=["Run `commit-cli skills list`."],
        )
    content: str = guides[name].read_text(encoding="utf-8")
    output.emit(SkillGuideResponse(name=name, title=_title(content), content=content))
