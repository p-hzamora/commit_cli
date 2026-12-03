"""`commit-cli plan` end to end against a throwaway git repository."""

import json
import subprocess
from pathlib import Path

import pytest

from commit_cli.interfaces.cli import run

pytestmark = pytest.mark.integration

NO_TYPE = "type: modified files, choose feat/fix/refactor/perf/style"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _body(relative: str) -> str:
    return "".join(f"{relative} line {number}\n" for number in range(40))


def _write(repo: Path, relative: str, text: str | None = None) -> None:
    """Default content is unique per file so git never pairs unrelated renames."""
    path = repo / relative
    text = text if text is not None else _body(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


@pytest.fixture(autouse=True)
def git_env(isolated_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(isolated_home))


@pytest.fixture
def repo(isolated_home: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repo with one commit; cwd is inside it."""
    path = isolated_home / "repo"
    path.mkdir()
    _git(path, "init", "-q")
    _git(path, "config", "user.name", "Test")
    _git(path, "config", "user.email", "test@example.com")
    _git(path, "config", "commit.gpgsign", "false")
    for name in (
        "app/handlers/rule.py",
        "app/services/old_service.py",
        "app/models/legacy_model.py",
        "app/noise.py",
    ):
        _write(path, name)
    _git(path, "add", ".")
    _git(path, "commit", "-q", "-m", "initial")
    monkeypatch.chdir(path)
    return path


@pytest.fixture
def staged_repo(repo: Path) -> Path:
    """Staged: added, modified, deleted, renamed. Unstaged noise on top."""
    _write(repo, "app/handlers/rule.py", _body("app/handlers/rule.py") + "changed\n")
    _write(repo, "app/handlers/rule_handler.py")
    _write(repo, "tests/test_rule.py")
    _write(repo, "pyproject.toml", "[project]\n")
    _write(repo, "docs/guide.md", "# Guide\n")
    _git(repo, "rm", "-q", "app/services/old_service.py")
    _git(repo, "mv", "app/models/legacy_model.py", "app/models/user_model.py")
    _git(
        repo,
        "add",
        "app/handlers/rule.py",
        "app/handlers/rule_handler.py",
        "tests/test_rule.py",
        "pyproject.toml",
        "docs/guide.md",
    )
    _write(repo, "app/noise.py", _body("app/noise.py") + "unstaged edit\n")
    _write(repo, "untracked_noise.py")
    return repo


def _commit(
    index: int,
    type_: str | None,
    scope: str,
    files: list[tuple[str, str]],
    needs_review: list[str],
) -> dict[str, object]:
    return {
        "index": index,
        "type": type_,
        "scope": scope,
        "subject": "",
        "files": [{"path": path, "status": status} for path, status in files],
        "needs_review": needs_review,
        "body": None,
    }


EXPECTED_RESULT: dict[str, object] = {
    "schema_version": 1,
    "commits": [
        _commit(
            1,
            None,
            "handlers",
            [("app/handlers/rule.py", "modified"), ("app/handlers/rule_handler.py", "added")],
            [NO_TYPE],
        ),
        _commit(2, None, "models", [("app/models/user_model.py", "renamed")], [NO_TYPE]),
        _commit(3, None, "services", [("app/services/old_service.py", "deleted")], [NO_TYPE]),
        _commit(4, "test", "tests", [("tests/test_rule.py", "added")], []),
        _commit(5, "chore", "pyproject", [("pyproject.toml", "added")], []),
        _commit(6, "docs", "docs", [("docs/guide.md", "added")], []),
    ],
    "staged_count": 7,
}


def test_plan_json_envelope_lists_staged_changes_only(
    staged_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(["plan", "--json"]) == 0
    out = capsys.readouterr().out
    assert json.loads(out) == {"ok": True, "result": EXPECTED_RESULT}
    assert "noise" not in out


def test_plan_text_output(staged_repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["plan"]) == 0
    assert capsys.readouterr().out == (
        "COMMIT 1: <type>(handlers): <subject>\n"
        "    - app/handlers/rule.py\n"
        "    - app/handlers/rule_handler.py\n"
        f"    needs review: {NO_TYPE}\n"
        "\n"
        "COMMIT 2: <type>(models): <subject>\n"
        "    - app/models/user_model.py\n"
        f"    needs review: {NO_TYPE}\n"
        "\n"
        "COMMIT 3: <type>(services): <subject>\n"
        "    - app/services/old_service.py\n"
        f"    needs review: {NO_TYPE}\n"
        "\n"
        "COMMIT 4: test(tests): <subject>\n"
        "    - tests/test_rule.py\n"
        "\n"
        "COMMIT 5: chore(pyproject): <subject>\n"
        "    - pyproject.toml\n"
        "\n"
        "COMMIT 6: docs(docs): <subject>\n"
        "    - docs/guide.md\n"
    )


def test_plan_of_only_added_code_proposes_feat(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(repo, "app/handlers/brand_new.py")
    _git(repo, "add", "app/handlers/brand_new.py")
    assert run(["plan", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)["result"]
    assert result["commits"] == [
        _commit(1, "feat", "handlers", [("app/handlers/brand_new.py", "added")], [])
    ]
    assert result["staged_count"] == 1


def test_plan_output_file_round_trips_and_stdout_still_emits(
    staged_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = staged_repo.parent / "plan.json"
    assert run(["plan", "--json", "--output", str(target)]) == 0
    envelope = json.loads(capsys.readouterr().out)
    assert json.loads(target.read_text()) == envelope["result"] == EXPECTED_RESULT
    assert target.read_text().endswith("\n")


def test_plan_nothing_staged_fails_and_writes_no_file(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = repo.parent / "plan.json"
    assert run(["plan", "--json", "--output", str(target)]) == 1
    error = json.loads(capsys.readouterr().out)["error"]
    assert error["code"] == "COMMITS_130_NOTHING_STAGED"
    assert not target.exists()


def test_plan_nothing_staged_text_goes_to_stderr(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(["plan"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "error [COMMITS_130_NOTHING_STAGED]" in captured.err


def test_plan_outside_a_repository_is_a_git_error(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plain = isolated_home / "plain"
    plain.mkdir()
    monkeypatch.chdir(plain)
    assert run(["plan", "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["error"]["code"] == (
        "COMMITS_202_NOT_A_GIT_REPOSITORY"
    )


def test_plan_output_with_missing_parent_is_a_usage_error(
    staged_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = staged_repo.parent / "missing" / "plan.json"
    assert run(["plan", "--json", "--output", str(target)]) == 2
    out = capsys.readouterr().out
    assert json.loads(out)["error"]["code"] == "INTERFACE_020_OUTPUT_PATH_INVALID"
    assert not target.exists()


def test_plan_output_write_failure_is_exit_1(
    staged_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = staged_repo.parent / "locked.json"
    target.write_text("")
    target.chmod(0o444)
    try:
        assert run(["plan", "--json", "--output", str(target)]) == 1
    finally:
        target.chmod(0o644)
    assert json.loads(capsys.readouterr().out)["error"]["code"] == (
        "COMMITS_234_OUTPUT_FILE_WRITE_FAILED"
    )


def test_plan_help_works_outside_a_repository(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plain = isolated_home / "plain"
    plain.mkdir()
    monkeypatch.chdir(plain)
    assert run(["plan", "--help"]) == 0
    assert "--output" in capsys.readouterr().out
