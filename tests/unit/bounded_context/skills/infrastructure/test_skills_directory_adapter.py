"""SkillsDirectoryAdapter and the packaged resource reader over real files."""

from pathlib import Path

import pytest
import yaml

from commit_cli.bounded_context.skills.infrastructure.outbound.filesystem import (
    PackagedSkillResourceReaderAdapter,
    SkillsDirectoryAdapter,
)
from commit_cli.exceptions import SkillPathIsLinkError, SkillWriteFailedError

pytestmark = pytest.mark.unit


def test_write_read_and_remove_clean_up_the_empty_folder(tmp_path: Path) -> None:
    adapter = SkillsDirectoryAdapter(tmp_path)

    assert adapter.read("x") is None
    adapter.write("x", "body")
    assert adapter.read("x") == "body"
    assert adapter.locate("x") == str(tmp_path / "x" / "SKILL.md")
    assert adapter.remove("x") is True
    assert not (tmp_path / "x").exists()
    assert adapter.remove("x") is False


def test_default_root_follows_claude_config_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))

    assert SkillsDirectoryAdapter().locate("x") == str(tmp_path / "skills" / "x" / "SKILL.md")


def test_linked_folder_is_refused(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    (tmp_path / "x").symlink_to(tmp_path / "real")

    with pytest.raises(SkillPathIsLinkError) as caught:
        SkillsDirectoryAdapter(tmp_path).write("x", "body")

    assert caught.value.error_code == "SKILLS_201_SKILL_PATH_IS_LINK"


def test_unwritable_target_raises_write_failed(tmp_path: Path) -> None:
    (tmp_path / "x").write_text("a file where the folder should be", encoding="utf-8")

    with pytest.raises(SkillWriteFailedError) as caught:
        SkillsDirectoryAdapter(tmp_path).write("x", "body")

    assert caught.value.error_code == "SKILLS_202_SKILL_WRITE_FAILED"


def test_packaged_reader_finds_the_shipped_guide_and_stub() -> None:
    reader = PackagedSkillResourceReaderAdapter()

    assert "git-commit" in reader.read_guides()
    assert "git-commit" in reader.read_stubs()


def test_every_shipped_stub_has_parseable_front_matter_naming_its_folder() -> None:
    for name, content in PackagedSkillResourceReaderAdapter().read_stubs().items():
        front_matter = yaml.safe_load(content.split("---\n")[1])

        assert front_matter["name"] == name
        assert isinstance(front_matter["description"], str)
        assert isinstance(front_matter["when_to_use"], str)
