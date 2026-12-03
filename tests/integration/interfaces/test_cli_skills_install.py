"""`skills install|uninstall`: write and remove the agent skill stub."""

import json
from pathlib import Path

import pytest

from commit_cli.interfaces.cli import run

pytestmark = pytest.mark.integration

STUB: Path = Path(__file__).resolve().parents[3] / "skills" / "commit-cli" / "SKILL.md"


def _skills(capsys: pytest.CaptureFixture[str]) -> list[dict[str, str]]:
    envelope = json.loads(capsys.readouterr().out)
    assert envelope["ok"] is True
    skills: list[dict[str, str]] = envelope["result"]["skills"]
    return skills


def test_install_writes_the_stub_then_reports_unchanged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "commit-cli" / "SKILL.md"

    assert run(["skills", "install", "--dir", str(tmp_path), "--json"]) == 0
    assert _skills(capsys) == [{"name": "commit-cli", "path": str(target), "status": "created"}]
    assert target.read_text(encoding="utf-8") == STUB.read_text(encoding="utf-8")

    assert run(["skills", "install", "--dir", str(tmp_path), "--json"]) == 0
    assert _skills(capsys)[0]["status"] == "unchanged"


def test_install_replaces_an_older_stub(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "commit-cli" / "SKILL.md"
    target.parent.mkdir()
    target.write_text("old", encoding="utf-8")

    assert run(["skills", "install", "--dir", str(tmp_path), "--json"]) == 0
    assert _skills(capsys)[0]["status"] == "updated"
    assert target.read_text(encoding="utf-8") == STUB.read_text(encoding="utf-8")


def test_install_defaults_to_the_claude_config_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))

    assert run(["skills", "install", "--json"]) == 0
    assert _skills(capsys)[0]["path"] == str(tmp_path / "skills" / "commit-cli" / "SKILL.md")


def test_install_refuses_a_linked_skill_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    skills = tmp_path / "skills"
    skills.mkdir()
    (skills / "commit-cli").symlink_to(elsewhere)

    assert run(["skills", "install", "--dir", str(skills), "--json"]) == 1
    error = json.loads(capsys.readouterr().out)["error"]
    assert error["code"] == "SKILLS_201_SKILL_PATH_IS_LINK"
    assert not (elsewhere / "SKILL.md").exists()


def test_install_reports_a_write_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("", encoding="utf-8")

    assert run(["skills", "install", "--dir", str(blocker / "sub"), "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "SKILLS_202_SKILL_WRITE_FAILED"


def test_uninstall_removes_the_stub_and_its_empty_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(["skills", "install", "--dir", str(tmp_path)]) == 0
    capsys.readouterr()

    assert run(["skills", "uninstall", "--dir", str(tmp_path), "--json"]) == 0
    assert _skills(capsys)[0]["status"] == "removed"
    assert not (tmp_path / "commit-cli").exists()

    assert run(["skills", "uninstall", "--dir", str(tmp_path), "--json"]) == 0
    assert _skills(capsys)[0]["status"] == "absent"


def test_uninstall_keeps_other_files_in_the_skill_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(["skills", "install", "--dir", str(tmp_path)]) == 0
    (tmp_path / "commit-cli" / "notes.md").write_text("mine", encoding="utf-8")

    assert run(["skills", "uninstall", "--dir", str(tmp_path)]) == 0
    assert (tmp_path / "commit-cli" / "notes.md").exists()
    assert not (tmp_path / "commit-cli" / "SKILL.md").exists()
