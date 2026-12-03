"""The CLI contract: JSON envelope, text output and exit codes."""

import json

import pytest

from commit_cli.interfaces.cli import run

pytestmark = pytest.mark.integration


def _json(capsys: pytest.CaptureFixture[str]) -> dict[str, object]:
    return json.loads(capsys.readouterr().out)


def test_version_prints_program_name(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["--version"]) == 0
    assert capsys.readouterr().out.startswith("commit-cli ")


def test_unknown_command_is_a_usage_error() -> None:
    assert run(["nope"]) == 2


def test_skills_list_names_the_git_commit_guide(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["skills", "list"]) == 0
    assert capsys.readouterr().out.startswith("git-commit  git-commit: guide for agents")


def test_skills_get_returns_the_git_commit_guide(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["skills", "get", "git-commit", "--json"]) == 0
    result = _json(capsys)["result"]
    assert isinstance(result, dict)
    assert result["title"] == "git-commit: guide for agents"


def test_skills_get_unknown_guide_is_a_usage_error_with_next_steps(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert run(["skills", "get", "missing", "--json"]) == 2
    envelope = _json(capsys)
    assert envelope["ok"] is False
    error = envelope["error"]
    assert isinstance(error, dict)
    assert error["code"] == "INTERFACE_001_SKILL_GUIDE_NOT_FOUND"
    assert error["metadata"] == {"available": ["git-commit"]}


def test_skills_get_unknown_guide_prints_text_on_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert run(["skills", "get", "missing"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "error [INTERFACE_001_SKILL_GUIDE_NOT_FOUND]" in captured.err
