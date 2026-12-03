"""Skills handlers over fake resource and target ports."""

import pytest

from commit_cli.bounded_context.skills.application.dtos import SkillGuideDTO, SkillInstallDTO
from commit_cli.bounded_context.skills.application.handlers import (
    GetSkillGuideHandler,
    GetSkillGuideQuery,
    InstallSkillsCommand,
    InstallSkillsHandler,
    ListSkillGuidesHandler,
    ListSkillGuidesQuery,
    UninstallSkillsCommand,
    UninstallSkillsHandler,
)
from commit_cli.bounded_context.skills.application.ports import (
    ISkillResourceReader,
    ISkillTargetFilesystem,
)
from commit_cli.exceptions import SkillGuideNotFoundError

pytestmark = pytest.mark.unit


class FakeResources(ISkillResourceReader):
    def read_guides(self) -> dict[str, str]:
        return {"zeta": "# Zeta guide\nbody", "alpha": "no heading"}

    def read_stubs(self) -> dict[str, str]:
        return {"b": "stub-b", "a": "stub-a"}


class FakeTarget(ISkillTargetFilesystem):
    def __init__(self, files: dict[str, str] | None = None) -> None:
        self.files: dict[str, str] = dict(files or {})

    def locate(self, name: str) -> str:
        return f"/skills/{name}/SKILL.md"

    def read(self, name: str) -> str | None:
        return self.files.get(name)

    def write(self, name: str, content: str) -> None:
        self.files[name] = content

    def remove(self, name: str) -> bool:
        return self.files.pop(name, None) is not None


async def test_list_returns_sorted_guides_with_titles_and_no_content() -> None:
    result = await ListSkillGuidesHandler(FakeResources()).handle(ListSkillGuidesQuery())

    assert result == (
        SkillGuideDTO(name="alpha", title=""),
        SkillGuideDTO(name="zeta", title="Zeta guide"),
    )


async def test_get_returns_the_guide_with_its_content() -> None:
    result = await GetSkillGuideHandler(FakeResources()).handle(GetSkillGuideQuery(name="zeta"))

    assert result == SkillGuideDTO(name="zeta", title="Zeta guide", content="# Zeta guide\nbody")


async def test_get_unknown_guide_raises_coded_error_listing_the_available() -> None:
    with pytest.raises(SkillGuideNotFoundError) as caught:
        await GetSkillGuideHandler(FakeResources()).handle(GetSkillGuideQuery(name="nope"))

    assert caught.value.error_code == "INTERFACE_001_SKILL_GUIDE_NOT_FOUND"
    assert caught.value.exit_code == 2
    assert caught.value.message == "No guide named 'nope'."
    assert caught.value.metadata == {"available": ["alpha", "zeta"]}


async def test_install_creates_updates_and_leaves_unchanged() -> None:
    target = FakeTarget({"a": "old", "b": "stub-b"})

    result = await InstallSkillsHandler(FakeResources(), target).handle(InstallSkillsCommand())

    assert result == (
        SkillInstallDTO(name="a", path="/skills/a/SKILL.md", status="updated"),
        SkillInstallDTO(name="b", path="/skills/b/SKILL.md", status="unchanged"),
    )
    assert target.files == {"a": "stub-a", "b": "stub-b"}


async def test_install_into_an_empty_target_reports_created() -> None:
    result = await InstallSkillsHandler(FakeResources(), FakeTarget()).handle(
        InstallSkillsCommand()
    )

    assert [item.status for item in result] == ["created", "created"]


async def test_uninstall_reports_removed_and_absent() -> None:
    target = FakeTarget({"a": "stub-a"})

    result = await UninstallSkillsHandler(FakeResources(), target).handle(UninstallSkillsCommand())

    assert [(item.name, item.status) for item in result] == [("a", "removed"), ("b", "absent")]
    assert target.files == {}


RETIRED_STUB: str = "---\nname: commit-cli\ndescription: old\n---\n"


async def test_install_removes_the_retired_stub_written_by_commit_cli() -> None:
    target = FakeTarget({"commit-cli": RETIRED_STUB})

    result = await InstallSkillsHandler(FakeResources(), target).handle(InstallSkillsCommand())

    assert result[-1] == SkillInstallDTO(
        name="commit-cli", path="/skills/commit-cli/SKILL.md", status="removed"
    )
    assert target.files == {"a": "stub-a", "b": "stub-b"}


async def test_install_leaves_a_foreign_skill_with_a_retired_name() -> None:
    target = FakeTarget({"commit-cli": "---\nname: something-else\n---\n"})

    result = await InstallSkillsHandler(FakeResources(), target).handle(InstallSkillsCommand())

    assert [item.name for item in result] == ["a", "b"]
    assert "commit-cli" in target.files


async def test_uninstall_also_removes_the_retired_stub() -> None:
    target = FakeTarget({"a": "stub-a", "commit-cli": RETIRED_STUB})

    result = await UninstallSkillsHandler(FakeResources(), target).handle(UninstallSkillsCommand())

    assert [(item.name, item.status) for item in result] == [
        ("a", "removed"),
        ("b", "absent"),
        ("commit-cli", "removed"),
    ]
    assert target.files == {}
