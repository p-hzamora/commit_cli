"""ClaudeCodeSettingsAdapter over real files."""

import json
from pathlib import Path

import pytest

from commit_cli.bounded_context.hooks.infrastructure.outbound.agent_settings import (
    ClaudeCodeSettingsAdapter,
)
from commit_cli.exceptions import HooksSettingsInvalidError, HooksSettingsWriteFailedError

pytestmark = pytest.mark.unit

CMD = "/bin/commit-cli hook claude-code"


def _backups(path: Path) -> list[Path]:
    return sorted(path.parent.glob(f"{path.name}.bak-*"))


def test_install_creates_missing_file_without_backup(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "settings.json"

    change = ClaudeCodeSettingsAdapter(path).apply(CMD, install=True)

    assert (change.status, change.backup_path) == ("created", None)
    assert json.loads(path.read_text())["hooks"]["PreToolUse"][0]["hooks"][0]["command"] == CMD


def test_plan_writes_nothing(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"

    assert ClaudeCodeSettingsAdapter(path).plan(CMD, install=True).status == "created"
    assert not path.exists()


def test_install_is_idempotent_and_backs_up_only_when_changed(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"theme": "dark"}', encoding="utf-8")
    adapter = ClaudeCodeSettingsAdapter(path)

    first = adapter.apply(CMD, install=True)
    second = adapter.apply(CMD, install=True)

    assert first.status == "updated"
    assert first.backup_path is not None
    assert Path(first.backup_path).read_text() == '{"theme": "dark"}'
    assert second.status == "unchanged"
    assert second.backup_path is None
    assert len(_backups(path)) == 1
    assert json.loads(path.read_text())["theme"] == "dark"


def test_update_replaces_the_command(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    adapter = ClaudeCodeSettingsAdapter(path)
    adapter.apply("/old/commit-cli hook claude-code", install=True)

    change = adapter.apply(CMD, install=True)

    assert change.status == "updated"
    handlers = json.loads(path.read_text())["hooks"]["PreToolUse"][0]["hooks"]
    assert [h["command"] for h in handlers] == [CMD]


def test_unformatted_but_equal_file_is_not_rewritten(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    adapter = ClaudeCodeSettingsAdapter(path)
    adapter.apply(CMD, install=True)
    compact = json.dumps(json.loads(path.read_text()))
    path.write_text(compact, encoding="utf-8")

    assert adapter.apply(CMD, install=True).status == "unchanged"
    assert path.read_text() == compact
    assert _backups(path) == []


@pytest.mark.parametrize("content", ["{not json", "[]", '"x"', ""])
def test_invalid_settings_are_refused_and_untouched(tmp_path: Path, content: str) -> None:
    path = tmp_path / "settings.json"
    path.write_text(content, encoding="utf-8")

    for install in (True, False):
        with pytest.raises(HooksSettingsInvalidError):
            ClaudeCodeSettingsAdapter(path).apply(CMD, install=install)
        with pytest.raises(HooksSettingsInvalidError):
            ClaudeCodeSettingsAdapter(path).plan(CMD, install=install)
    assert path.read_text() == content
    assert _backups(path) == []


def test_symlinked_settings_are_followed_and_the_link_survives(tmp_path: Path) -> None:
    real = tmp_path / "dotfiles" / "settings.json"
    real.parent.mkdir()
    real.write_text('{"a": 1}', encoding="utf-8")
    link = tmp_path / "settings.json"
    link.symlink_to(real)

    change = ClaudeCodeSettingsAdapter(link).apply(CMD, install=True)

    assert link.is_symlink()
    assert json.loads(real.read_text())["a"] == 1
    assert "hooks" in json.loads(real.read_text())
    assert change.backup_path is not None
    assert Path(change.backup_path).parent == real.parent


def test_install_keeps_file_mode(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text("{}", encoding="utf-8")
    path.chmod(0o640)

    ClaudeCodeSettingsAdapter(path).apply(CMD, install=True)

    assert path.stat().st_mode & 0o777 == 0o640


def test_uninstall_removes_own_handler_keeps_the_rest(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"theme": "dark"}', encoding="utf-8")
    adapter = ClaudeCodeSettingsAdapter(path)
    adapter.apply(CMD, install=True)

    plan = adapter.plan(CMD, install=False)
    change = adapter.apply(CMD, install=False)

    assert plan.status == "removed"
    assert change.status == "removed"
    assert change.backup_path is not None
    assert json.loads(path.read_text()) == {"theme": "dark"}


def test_uninstall_when_absent_writes_nothing(tmp_path: Path) -> None:
    missing = tmp_path / "none.json"
    present = tmp_path / "settings.json"
    present.write_text("{}", encoding="utf-8")

    assert ClaudeCodeSettingsAdapter(missing).apply(CMD, install=False).status == "absent"
    assert not missing.exists()
    assert ClaudeCodeSettingsAdapter(present).apply(CMD, install=False).status == "absent"
    assert _backups(present) == []


def test_default_path_follows_claude_config_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))

    ClaudeCodeSettingsAdapter().apply(CMD, install=True)

    assert (tmp_path / "settings.json").is_file()


def test_write_failure_is_reported(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("", encoding="utf-8")

    with pytest.raises(HooksSettingsWriteFailedError):
        ClaudeCodeSettingsAdapter(blocker / "settings.json").apply(CMD, install=True)
