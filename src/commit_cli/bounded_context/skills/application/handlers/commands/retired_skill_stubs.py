"""Skill stubs that earlier versions installed under a name this version no longer ships."""

from commit_cli.bounded_context.skills.application.dtos import SkillInstallDTO
from commit_cli.bounded_context.skills.application.ports import ISkillTargetFilesystem

RETIRED_STUB_NAMES: tuple[str, ...] = ("commit-cli",)  # renamed to `git-commit`


def remove_retired_stubs(target: ISkillTargetFilesystem) -> tuple[SkillInstallDTO, ...]:
    """Remove the retired stubs that are installed and were written by commit-cli.

    A folder with a retired name is ours only when its `SKILL.md` declares that name in its
    front matter; anything else is left alone.

    Args:
        target: Port over the skills folder.

    Returns:
        One `removed` entry per stub removed; absent or foreign ones are not reported.

    Raises:
        SkillPathIsLinkError: A skill path is a symbolic link.
        SkillWriteFailedError: A stub cannot be removed.
    """
    results: list[SkillInstallDTO] = []
    for name in RETIRED_STUB_NAMES:
        content: str | None = target.read(name)
        if content is None or f"\nname: {name}\n" not in content:
            continue
        path: str = target.locate(name)
        if target.remove(name):
            results.append(SkillInstallDTO(name=name, path=path, status="removed"))
    return tuple(results)
