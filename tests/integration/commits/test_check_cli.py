"""`check` and `check-range` through `run([...])`, with real git."""

import json
from pathlib import Path

import pytest
from git_repo import Repo

from commit_cli.interfaces.cli import run

pytestmark = pytest.mark.integration

SCISSORS = "# ------------------------ >8 ------------------------"


def _envelope(capsys: pytest.CaptureFixture[str]) -> dict[str, object]:
    return json.loads(capsys.readouterr().out)


def _dict(value: object) -> dict[str, object]:
    assert isinstance(value, dict)
    return value


def test_check_compliant_title_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["check", "feat(commits): add rules", "--json"]) == 0
    assert _envelope(capsys) == {
        "ok": True,
        "result": {"title": "feat(commits): add rules", "violations": []},
    }


def test_check_compliant_title_text(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["check", "feat: x"]) == 0
    assert capsys.readouterr().out == "ok: feat: x\n"


def test_check_violating_title_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["check", "foo(Bar): ", "--json"]) == 1
    error = _dict(_envelope(capsys)["error"])
    assert error["code"] == "COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED"
    metadata = _dict(error["metadata"])
    assert metadata["title"] == "foo(Bar): "
    violations = metadata["violations"]
    assert isinstance(violations, list)
    assert [_dict(item)["rule"] for item in violations] == ["R1", "R2", "R3", "R6"]
    assert set(_dict(violations[0])) == {"rule", "message", "hint"}
    assert error["next_steps"]


def test_check_violating_title_text_lists_one_violation_per_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert run(["check", "foo: x"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    lines = captured.err.splitlines()
    assert lines[0].startswith("error [COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED]")
    assert sum(line.startswith("  R") for line in lines) == 2
    assert any(line.startswith("  R1: ") and "(hint: " in line for line in lines)
    assert "{'rule'" not in captured.err


def test_check_reports_trailers_with_real_git(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["check", "feat: x\n\nCo-Authored-By: X <x@y.z>", "--json"]) == 1
    metadata = _dict(_dict(_envelope(capsys)["error"])["metadata"])
    violations = metadata["violations"]
    assert isinstance(violations, list)
    assert [_dict(item)["rule"] for item in violations] == ["R5", "R7"]


def test_check_body_without_trailers_passes() -> None:
    assert run(["check", "feat: x\n\nA body, no trailer."]) == 0


def test_check_neither_input_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["check", "--json"]) == 2
    assert _dict(_envelope(capsys)["error"])["code"] == "INTERFACE_010_CHECK_INPUT_MISSING"


def test_check_both_inputs_is_a_usage_error(
    isolated_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = isolated_home / "msg"
    path.write_text("feat: x\n", encoding="utf-8")
    assert run(["check", "feat: x", "--file", str(path), "--json"]) == 2
    assert _dict(_envelope(capsys)["error"])["code"] == "INTERFACE_011_CHECK_INPUT_CONFLICT"


def test_check_file_with_comments_and_scissors_passes(isolated_home: Path) -> None:
    path = isolated_home / "COMMIT_EDITMSG"
    path.write_text(
        f"feat(cli): add check\r\n\r\nBody.\r\n# Please enter the commit message\r\n{SCISSORS}\r\ndiff --git a/x b/x\r\n",
        encoding="utf-8",
    )
    assert run(["check", "--file", str(path)]) == 0


def test_check_file_violation_uses_the_file_title(
    isolated_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = isolated_home / "COMMIT_EDITMSG"
    path.write_text("# comment\nbad title\n", encoding="utf-8")
    assert run(["check", "--file", str(path), "--json"]) == 1
    assert _dict(_dict(_envelope(capsys)["error"])["metadata"])["title"] == "bad title"


def test_check_missing_file_is_a_usage_error(
    isolated_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = isolated_home / "nope"
    assert run(["check", "--file", str(missing), "--json"]) == 2
    error = _dict(_envelope(capsys)["error"])
    assert error["code"] == "INTERFACE_012_MESSAGE_FILE_UNREADABLE"
    assert _dict(error["metadata"])["path"] == str(missing)


def test_check_range_compliant(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    base = repo.commit("chore: base")
    repo.commit("feat: one")
    repo.commit("fix(core): two\n\nbody")
    monkeypatch.chdir(repo.path)
    assert run(["check-range", f"{base}..HEAD", "--json"]) == 0
    result = _dict(_envelope(capsys)["result"])
    assert (result["checked"], result["violating"], result["range"]) == (2, 0, f"{base}..HEAD")


def test_check_range_with_violation_and_merge_exits_1_with_ok_true(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    base = repo.commit("chore: base")
    repo.git("switch", "-q", "-c", "topic")
    repo.commit("feat: good")
    repo.git("switch", "-q", "main")
    bad = repo.commit("bad title")
    repo.git("merge", "--no-ff", "-q", "-m", "Merge branch topic", "topic")
    monkeypatch.chdir(repo.path)
    assert run(["check-range", f"{base}..HEAD", "--json"]) == 1
    envelope = _envelope(capsys)
    assert envelope["ok"] is True
    result = _dict(envelope["result"])
    assert (result["checked"], result["violating"]) == (2, 1)
    commits = result["commits"]
    assert isinstance(commits, list)
    assert sorted(_dict(commit)["title"] for commit in commits) == ["bad title", "feat: good"]
    violating = next(_dict(commit) for commit in commits if _dict(commit)["sha"] == bad)
    violations = violating["violations"]
    assert isinstance(violations, list)
    assert [_dict(item)["rule"] for item in violations] == ["R1", "R2", "R6"]


def test_check_range_text_mode(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    base = repo.commit("chore: base")
    bad = repo.commit("bad title")
    monkeypatch.chdir(repo.path)
    assert run(["check-range", f"{base}..HEAD"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"{bad[:8]} bad title"
    assert lines[1].startswith("  R1: ")
    assert lines[-1] == "checked 1, violating 1"


def test_check_range_flags_trailers_in_history(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    base = repo.commit("chore: base")
    repo.commit("feat: x\n\nCo-Authored-By: X <x@y.z>")
    monkeypatch.chdir(repo.path)
    assert run(["check-range", f"{base}..HEAD", "--json"]) == 1
    commits = _dict(_envelope(capsys)["result"])["commits"]
    assert isinstance(commits, list)
    violations = _dict(commits[0])["violations"]
    assert isinstance(violations, list)
    assert [_dict(item)["rule"] for item in violations] == ["R5", "R7"]


def test_check_range_outside_a_repository(
    outside_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(["check-range", "HEAD", "--json"]) == 1
    error = _dict(_envelope(capsys)["error"])
    assert error["code"] == "COMMITS_202_NOT_A_GIT_REPOSITORY"
    assert error["next_steps"]


def test_check_range_invalid_range(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.commit("feat: a")
    monkeypatch.chdir(repo.path)
    assert run(["check-range", "nope..HEAD", "--json"]) == 1
    error = _dict(_envelope(capsys)["error"])
    assert error["code"] == "COMMITS_203_INVALID_REVISION_RANGE"
    assert _dict(error["metadata"])["range"] == "nope..HEAD"
