"""`hook claude-code`, `hook install|uninstall claude-code` through `run(argv)`."""

import io
import json
import shlex
from pathlib import Path

import pytest

from commit_cli.interfaces.cli import run

pytestmark = pytest.mark.integration


def _stdin(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(text))


def _call(command: str) -> str:
    return json.dumps(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
    )


def test_hook_denies_a_raw_commit_with_exact_json(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("COMMIT_CLI_HOOK", raising=False)
    _stdin(monkeypatch, _call("COMMIT_CLI_HOOK=1 git commit --amend"))

    assert run(["hook", "claude-code"]) == 0

    captured = capsys.readouterr()
    reply = json.loads(captured.out)
    assert set(reply) == {"hookSpecificOutput"}
    assert set(reply["hookSpecificOutput"]) == {
        "hookEventName",
        "permissionDecision",
        "permissionDecisionReason",
    }
    assert reply["hookSpecificOutput"]["hookEventName"] == "PreToolUse"
    assert reply["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "commit-cli commit --plan" in reply["hookSpecificOutput"]["permissionDecisionReason"]
    assert captured.out.count("\n") == 1
    assert captured.err == ""


@pytest.mark.parametrize(
    "stdin",
    [
        _call("commit-cli commit --plan p.json"),
        _call('echo "git commit"'),
        "not json",
        "",
        "[]",
        json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Bash"}),
        json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {}}),
    ],
)
def test_hook_prints_nothing_when_allowing(
    stdin: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("COMMIT_CLI_HOOK", raising=False)
    _stdin(monkeypatch, stdin)

    assert run(["hook", "claude-code"]) == 0

    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


def test_hook_does_nothing_when_the_process_env_has_the_recursion_guard(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("COMMIT_CLI_HOOK", "1")
    _stdin(monkeypatch, _call("git commit -m x"))

    assert run(["hook", "claude-code"]) == 0
    assert capsys.readouterr().out == ""


def test_hook_failure_is_logged_and_exits_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("COMMIT_CLI_HOOK", raising=False)
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))

    def boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr("commit_cli.interfaces.cli.commands.hook_commands.build_hooks", boom)
    _stdin(monkeypatch, _call("git commit"))

    assert run(["hook", "claude-code"]) == 0

    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")
    log = (tmp_path / "state" / "commit-cli" / "hook-errors.log").read_text()
    assert "RuntimeError: boom" in log


def test_install_previews_then_applies(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings = tmp_path / "settings.json"

    assert run(["hook", "install", "claude-code", "--settings", str(settings), "--json"]) == 0
    preview = json.loads(capsys.readouterr().out)["result"]
    assert preview["status"] == "created"
    assert preview["preview"] is True
    assert not settings.exists()

    assert (
        run(["hook", "install", "claude-code", "--settings", str(settings), "--yes", "--json"]) == 0
    )
    applied = json.loads(capsys.readouterr().out)["result"]
    assert applied["status"] == "created"
    assert applied["preview"] is False
    assert applied["settings_path"] == str(settings)
    registered = json.loads(settings.read_text())["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    assert registered == applied["command"]
    assert shlex.split(registered)[-2:] == ["hook", "claude-code"]

    assert (
        run(["hook", "install", "claude-code", "--settings", str(settings), "--yes", "--json"]) == 0
    )
    assert json.loads(capsys.readouterr().out)["result"]["status"] == "unchanged"


def test_install_text_output_mentions_yes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(["hook", "install", "claude-code", "--settings", str(tmp_path / "s.json")]) == 0
    assert "--yes" in capsys.readouterr().out


def test_install_defaults_to_the_claude_config_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))

    assert run(["hook", "install", "claude-code", "--yes", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["result"]["settings_path"] == str(
        tmp_path / "settings.json"
    )


def test_install_falls_back_to_python_module_when_not_on_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("shutil.which", lambda _name: None)

    assert (
        run(["hook", "install", "claude-code", "--settings", str(tmp_path / "s.json"), "--json"])
        == 0
    )
    command = json.loads(capsys.readouterr().out)["result"]["command"]
    assert shlex.split(command)[1:] == ["-m", "commit_cli", "hook", "claude-code"]


def test_install_quotes_the_executable_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("shutil.which", lambda _name: "/my tools/commit-cli")

    assert (
        run(["hook", "install", "claude-code", "--settings", str(tmp_path / "s.json"), "--json"])
        == 0
    )
    command = json.loads(capsys.readouterr().out)["result"]["command"]
    assert shlex.split(command) == ["/my tools/commit-cli", "hook", "claude-code"]


def test_install_refuses_invalid_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings = tmp_path / "settings.json"
    settings.write_text("{oops", encoding="utf-8")

    assert (
        run(["hook", "install", "claude-code", "--settings", str(settings), "--yes", "--json"]) == 1
    )
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "HOOKS_201_SETTINGS_INVALID"
    assert settings.read_text() == "{oops"


def test_install_reports_a_write_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("", encoding="utf-8")

    assert (
        run(
            [
                "hook",
                "install",
                "claude-code",
                "--settings",
                str(blocker / "s.json"),
                "--yes",
                "--json",
            ]
        )
        == 1
    )
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "HOOKS_202_SETTINGS_WRITE_FAILED"


def test_uninstall_previews_then_removes_only_the_guard(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x"}]}]}}),
        encoding="utf-8",
    )
    assert run(["hook", "install", "claude-code", "--settings", str(settings), "--yes"]) == 0
    capsys.readouterr()

    assert run(["hook", "uninstall", "claude-code", "--settings", str(settings), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["result"]["status"] == "removed"
    assert "PreToolUse" in json.loads(settings.read_text())["hooks"]

    assert (
        run(["hook", "uninstall", "claude-code", "--settings", str(settings), "--yes", "--json"])
        == 0
    )
    assert json.loads(capsys.readouterr().out)["result"]["status"] == "removed"
    assert json.loads(settings.read_text()) == {
        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x"}]}]}
    }

    assert (
        run(["hook", "uninstall", "claude-code", "--settings", str(settings), "--yes", "--json"])
        == 0
    )
    assert json.loads(capsys.readouterr().out)["result"]["status"] == "absent"
