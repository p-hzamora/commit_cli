"""`commit-cli commit --plan` through `run([...])` against throwaway git repositories."""

import io
import json
import stat
import sys
from pathlib import Path

import pytest
from git_repo import Repo

from commit_cli.interfaces.cli import run
from commit_cli.interfaces.cli.commands import commits_commands

pytestmark = pytest.mark.integration

Group = tuple[str | None, str | None, str, list[tuple[str, str]]]


def _write(repo: Repo, relative: str, text: str) -> None:
    path = repo.path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _body(name: str, lines: int = 40) -> str:
    return "".join(f"{name} line {number}\n" for number in range(lines))


def _plan(repo: Repo, groups: list[Group], name: str = "plan.json") -> Path:
    commits = [
        {
            "index": position,
            "type": type_,
            "scope": scope,
            "subject": subject,
            "files": [{"path": path, "status": status} for path, status in files],
            "needs_review": [],
        }
        for position, (type_, scope, subject, files) in enumerate(groups, start=1)
    ]
    path = repo.path.parent / name
    path.write_text(
        json.dumps({"schema_version": 1, "staged_count": 0, "commits": commits}), encoding="utf-8"
    )
    return path


def _body_plan(repo: Repo, body: str | None, name: str = "plan.json") -> Path:
    commit = {
        "index": 1,
        "type": "feat",
        "scope": "core",
        "subject": "add rule",
        "files": [{"path": "src/rule.py", "status": "added"}],
        "needs_review": [],
        "body": body,
    }
    path = repo.path.parent / name
    path.write_text(
        json.dumps({"schema_version": 1, "staged_count": 1, "commits": [commit]}), encoding="utf-8"
    )
    return path


def _install_hook(repo: Path, script: str) -> None:
    hook = repo / ".git" / "hooks" / "commit-msg"
    hook.write_text(script, encoding="utf-8")
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR)


def _two_groups() -> list[Group]:
    return [
        ("feat", "core", "add rule", [("src/rule.py", "added")]),
        ("docs", "readme", "describe rule", [("docs/rule.md", "added")]),
    ]


@pytest.fixture
def initial(repo: Repo, monkeypatch: pytest.MonkeyPatch) -> Repo:
    """A repo with one base commit; cwd is inside it."""
    _write(repo, "base.txt", "base\n")
    repo.git("add", ".")
    repo.git("commit", "-q", "-m", "chore: base")
    monkeypatch.chdir(repo.path)
    return repo


def _titles(repo: Repo, rev_range: str) -> list[str]:
    out = repo.git("log", "--reverse", "--format=%s", rev_range)
    return out.splitlines()


def _files_of(repo: Repo, rev: str) -> list[str]:
    return sorted(repo.git("show", "--name-only", "--format=", rev).splitlines())


def _envelope(capsys: pytest.CaptureFixture[str]) -> dict[str, object]:
    return json.loads(capsys.readouterr().out)


def _error(capsys: pytest.CaptureFixture[str]) -> dict[str, object]:
    error = _envelope(capsys)["error"]
    assert isinstance(error, dict)
    return error


def test_two_groups_make_two_commits_with_the_right_files(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    _write(initial, "docs/rule.md", _body("doc"))
    initial.git("add", ".")
    plan = _plan(initial, _two_groups())

    assert run(["commit", "--plan", str(plan), "--yes", "--json"]) == 0

    result = _envelope(capsys)["result"]
    assert isinstance(result, dict)
    assert result["dry_run"] is False
    commits = result["commits"]
    assert isinstance(commits, list)
    assert [(c["index"], c["title"], c["files"]) for c in commits] == [
        (1, "feat(core): add rule", ["src/rule.py"]),
        (2, "docs(readme): describe rule", ["docs/rule.md"]),
    ]
    assert _titles(initial, "HEAD~2..HEAD") == [
        "feat(core): add rule",
        "docs(readme): describe rule",
    ]
    assert _files_of(initial, "HEAD~1") == ["src/rule.py"]
    assert _files_of(initial, "HEAD") == ["docs/rule.md"]
    assert [c["sha"] for c in commits] == [
        initial.git("rev-parse", "HEAD~1"),
        initial.git("rev-parse", "HEAD"),
    ]
    initial.git("diff", "--cached", "--quiet", "--", "src/rule.py", "docs/rule.md")
    assert initial.git("status", "--porcelain") == ""


def test_text_output_is_short_sha_and_title(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    plan = _plan(initial, [("feat", "core", "add rule", [("src/rule.py", "added")])])

    assert run(["commit", "--plan", str(plan), "--yes"]) == 0

    assert (
        capsys.readouterr().out
        == f"{initial.git('rev-parse', '--short=7', 'HEAD')} feat(core): add rule\n"
    )


def test_unstaged_noise_stays_uncommitted_and_present(initial: Repo) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    _write(initial, "base.txt", "base\nedited but not staged\n")
    _write(initial, "untracked.txt", "untracked\n")
    plan = _plan(initial, [("feat", "core", "add rule", [("src/rule.py", "added")])])

    assert run(["commit", "--plan", str(plan), "--yes"]) == 0

    assert _files_of(initial, "HEAD") == ["src/rule.py"]
    assert (initial.path / "base.txt").read_text() == "base\nedited but not staged\n"
    assert (initial.path / "untracked.txt").exists()
    assert initial.git("status", "--porcelain").splitlines() == [
        "M base.txt",
        "?? untracked.txt",
    ]  # Repo.git strips the leading space


def test_partially_staged_file_commits_staged_hunk_only(initial: Repo) -> None:
    _write(initial, "src/part.py", _body("part"))
    initial.git("add", ".")
    initial.git("commit", "-q", "-m", "chore: part")
    lines = (initial.path / "src/part.py").read_text().splitlines(keepends=True)
    lines[0] = "STAGED HUNK\n"
    _write(initial, "src/part.py", "".join(lines))
    initial.git("add", "src/part.py")
    lines[-1] = "UNSTAGED HUNK\n"
    _write(initial, "src/part.py", "".join(lines))
    plan = _plan(initial, [("fix", "core", "first line", [("src/part.py", "modified")])])

    assert run(["commit", "--plan", str(plan), "--yes"]) == 0

    committed = initial.git("show", "HEAD:src/part.py")
    assert "STAGED HUNK" in committed
    assert "UNSTAGED HUNK" not in committed
    assert "UNSTAGED HUNK" in (initial.path / "src/part.py").read_text()
    assert initial.git("diff", "--cached", "--name-only") == ""
    assert initial.git("diff", "--name-only") == "src/part.py"


def test_add_modify_delete_and_rename(initial: Repo) -> None:
    _write(initial, "mod.py", _body("mod"))
    _write(initial, "del.py", _body("del"))
    _write(initial, "old_name.py", _body("renamed"))
    initial.git("add", ".")
    initial.git("commit", "-q", "-m", "chore: more")
    _write(initial, "mod.py", _body("mod") + "more\n")
    initial.git("rm", "-q", "del.py")
    initial.git("mv", "old_name.py", "new_name.py")
    _write(initial, "added.py", _body("added"))
    initial.git("add", ".")
    plan = _plan(
        initial,
        [
            ("feat", "core", "add and change", [("added.py", "added"), ("mod.py", "modified")]),
            (
                "refactor",
                "core",
                "drop and rename",
                [("del.py", "deleted"), ("new_name.py", "renamed")],
            ),
        ],
    )

    assert run(["commit", "--plan", str(plan), "--yes"]) == 0

    assert _files_of(initial, "HEAD~1") == ["added.py", "mod.py"]
    assert initial.git("show", "--name-status", "-M", "--format=", "HEAD").splitlines() == [
        "D\tdel.py",
        "R100\told_name.py\tnew_name.py",
    ]
    tree = initial.git("ls-tree", "-r", "--name-only", "HEAD").splitlines()
    assert "old_name.py" not in tree
    assert "del.py" not in tree
    assert {"new_name.py", "added.py", "mod.py"} <= set(tree)
    assert initial.git("status", "--porcelain") == ""


def test_initial_commit_without_head(repo: Repo, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(repo.path)
    _write(repo, "src/rule.py", _body("rule"))
    _write(repo, "docs/rule.md", _body("doc"))
    repo.git("add", ".")
    plan = _plan(repo, _two_groups())

    assert run(["commit", "--plan", str(plan), "--yes"]) == 0

    assert _titles(repo, "HEAD") == ["feat(core): add rule", "docs(readme): describe rule"]
    assert _files_of(repo, "HEAD~1") == ["src/rule.py"]
    assert _files_of(repo, "HEAD") == ["docs/rule.md"]
    assert repo.git("status", "--porcelain") == ""


def test_plan_that_no_longer_matches_the_index(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    plan = _plan(
        initial, [("feat", "core", "add rule", [("src/rule.py", "added"), ("ghost.py", "added")])]
    )
    _write(initial, "late.py", _body("late"))
    initial.git("add", "late.py")
    head = initial.git("rev-parse", "HEAD")

    assert run(["commit", "--plan", str(plan), "--yes", "--json"]) == 1

    error = _error(capsys)
    assert error["code"] == "COMMITS_160_PLAN_DOES_NOT_MATCH_STAGED"
    assert error["metadata"] == {"missing": ["late.py"], "extra": ["ghost.py"]}
    assert initial.git("rev-parse", "HEAD") == head


def test_path_listed_in_two_groups(initial: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    both = [("src/rule.py", "added")]
    plan = _plan(initial, [("feat", "core", "one", both), ("feat", "core", "two", both)])

    assert run(["commit", "--plan", str(plan), "--yes", "--json"]) == 1

    error = _error(capsys)
    assert error["code"] == "COMMITS_161_PLAN_PATH_IN_MULTIPLE_GROUPS"
    assert error["metadata"] == {"duplicated": ["src/rule.py"]}


def test_title_violation_creates_no_commit(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    _write(initial, "docs/rule.md", _body("doc"))
    initial.git("add", ".")
    head = initial.git("rev-parse", "HEAD")
    groups = _two_groups()
    groups[1] = (None, "readme", "describe rule", groups[1][3])
    plan = _plan(initial, groups)

    assert run(["commit", "--plan", str(plan), "--yes", "--json"]) == 1

    error = _error(capsys)
    assert error["code"] == "COMMITS_060_PLAN_TITLES_INVALID"
    metadata = error["metadata"]
    assert isinstance(metadata, dict)
    [bad] = metadata["commits"]
    assert bad["index"] == 2
    assert bad["title"] == "(readme): describe rule"
    assert {item["rule"] for item in bad["violations"]} >= {"R1", "R6"}
    assert initial.git("rev-parse", "HEAD") == head
    assert initial.git("diff", "--cached", "--name-only").splitlines() == [
        "docs/rule.md",
        "src/rule.py",
    ]


def test_commit_msg_hook_rejecting_second_commit_keeps_first(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    hook = initial.path / ".git" / "hooks" / "commit-msg"
    hook.write_text(
        '#!/bin/sh\nif grep -q "describe" "$1"; then echo "hook says no" >&2; exit 1; fi\n',
        encoding="utf-8",
    )
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR)
    _write(initial, "src/rule.py", _body("rule"))
    _write(initial, "docs/rule.md", _body("doc"))
    initial.git("add", ".")
    plan = _plan(initial, _two_groups())
    base = initial.git("rev-parse", "HEAD")

    assert run(["commit", "--plan", str(plan), "--yes", "--json"]) == 1

    error = _error(capsys)
    assert error["code"] == "COMMITS_260_COMMIT_FAILED"
    metadata = error["metadata"]
    assert isinstance(metadata, dict)
    assert metadata["failed_index"] == 2
    assert metadata["step"] == "commit"
    assert metadata["stderr_tail"] == ["hook says no"]
    [first] = metadata["committed"]
    assert first == {
        "index": 1,
        "sha": initial.git("rev-parse", "HEAD"),
        "title": "feat(core): add rule",
    }
    assert initial.git("rev-parse", "HEAD~1") == base
    assert initial.git("diff", "--cached", "--name-only") == "docs/rule.md"
    assert (initial.path / "docs/rule.md").exists()
    next_steps = error["next_steps"]
    assert isinstance(next_steps, list)
    assert "stay in the history" in next_steps[0]


def test_dry_run_writes_nothing_and_does_not_prompt(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    _write(initial, "docs/rule.md", _body("doc"))
    initial.git("add", ".")
    plan = _plan(initial, _two_groups())
    head = initial.git("rev-parse", "HEAD")
    index_before = initial.git("ls-files", "-s")

    assert run(["commit", "--plan", str(plan), "--dry-run", "--json"]) == 0

    result = _envelope(capsys)["result"]
    assert isinstance(result, dict)
    assert result["dry_run"] is True
    commits = result["commits"]
    assert isinstance(commits, list)
    assert [(c["sha"], c["title"]) for c in commits] == [
        (None, "feat(core): add rule"),
        (None, "docs(readme): describe rule"),
    ]
    assert initial.git("rev-parse", "HEAD") == head
    assert initial.git("ls-files", "-s") == index_before


def test_confirmation_required_without_a_terminal(
    initial: Repo, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(commits_commands, "is_interactive", lambda: False)
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    plan = _plan(initial, [("feat", "core", "add rule", [("src/rule.py", "added")])])
    head = initial.git("rev-parse", "HEAD")

    assert run(["commit", "--plan", str(plan), "--json"]) == 2

    error = _error(capsys)
    assert error["code"] == "INTERFACE_032_CONFIRMATION_REQUIRED"
    assert initial.git("rev-parse", "HEAD") == head


@pytest.mark.parametrize(("answer", "exit_code", "created"), [("y\n", 0, 1), ("n\n", 1, 0)])
def test_interactive_confirmation(
    initial: Repo,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    answer: str,
    exit_code: int,
    created: int,
) -> None:
    monkeypatch.setattr(commits_commands, "is_interactive", lambda: True)
    monkeypatch.setattr(sys, "stdin", io.StringIO(answer))
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    plan = _plan(initial, [("feat", "core", "add rule", [("src/rule.py", "added")])])

    assert run(["commit", "--plan", str(plan)]) == exit_code

    assert "COMMIT 1: feat(core): add rule" in capsys.readouterr().err
    assert initial.git("rev-list", "--count", "HEAD") == str(1 + created)


@pytest.mark.parametrize(
    ("content", "code"),
    [
        pytest.param(None, "INTERFACE_030_PLAN_FILE_UNREADABLE", id="missing"),
        pytest.param("{nope", "INTERFACE_031_PLAN_FILE_INVALID", id="bad-json"),
        pytest.param(
            '{"schema_version": 2, "commits": []}', "INTERFACE_031_PLAN_FILE_INVALID", id="version"
        ),
        pytest.param('{"schema_version": 1}', "INTERFACE_031_PLAN_FILE_INVALID", id="schema"),
    ],
)
def test_bad_plan_file_is_a_usage_error(
    initial: Repo, capsys: pytest.CaptureFixture[str], content: str | None, code: str
) -> None:
    path = initial.path.parent / "plan.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")

    assert run(["commit", "--plan", str(path), "--yes", "--json"]) == 2

    error = _error(capsys)
    assert error["code"] == code
    assert error["next_steps"]


def test_missing_plan_option_is_a_usage_error(initial: Repo) -> None:
    assert run(["commit", "--yes"]) == 2


def test_nothing_staged(initial: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    plan = _plan(initial, [("feat", "core", "add rule", [("src/rule.py", "added")])])
    assert run(["commit", "--plan", str(plan), "--yes", "--json"]) == 1
    assert _error(capsys)["code"] == "COMMITS_130_NOTHING_STAGED"


def test_is_interactive_needs_a_terminal_and_text_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    class Terminal(io.StringIO):
        def isatty(self) -> bool:
            return True

    monkeypatch.setattr(sys, "stdin", Terminal())
    assert commits_commands.is_interactive() is True
    monkeypatch.setattr(commits_commands.output, "json_mode", lambda: True)
    assert commits_commands.is_interactive() is False


def test_body_is_committed_with_the_title(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    plan = _body_plan(initial, "Why: the rule was missing.\n\nSecond paragraph.")

    assert run(["commit", "--plan", str(plan), "--yes", "--json"]) == 0

    expected = "feat(core): add rule\n\nWhy: the rule was missing.\n\nSecond paragraph."
    assert initial.git("log", "-1", "--format=%B") == expected
    result = _envelope(capsys)["result"]
    assert isinstance(result, dict)
    assert result["commits"][0]["message"] == expected  # type: ignore[index]


def test_dry_run_shows_the_full_message(initial: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    plan = _body_plan(initial, "line one\nline two")

    assert run(["commit", "--plan", str(plan), "--dry-run"]) == 0

    assert (
        capsys.readouterr().out == "(dry-run) feat(core): add rule\n\n    line one\n    line two\n"
    )


def test_banned_trailer_in_body_is_rejected(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    plan = _body_plan(initial, "text\nCo-Authored-By: X <x@y.z>\nmore")
    head = initial.git("rev-parse", "HEAD")

    assert run(["commit", "--plan", str(plan), "--yes", "--json"]) == 1

    error = _error(capsys)
    assert error["code"] == "COMMITS_060_PLAN_TITLES_INVALID"
    assert initial.git("rev-parse", "HEAD") == head


SIGNOFF_HOOK = '#!/bin/sh\nprintf "\\nSigned-off-by: Hook <hook@example.com>\\n" >> "$1"\n'


def test_verify_stored_stops_when_a_hook_changes_the_message(
    initial: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _install_hook(initial.path, SIGNOFF_HOOK)
    _write(initial, "src/rule.py", _body("rule"))
    _write(initial, "docs/rule.md", _body("doc"))
    initial.git("add", ".")
    plan = _plan(initial, _two_groups())

    assert run(["commit", "--plan", str(plan), "--yes", "--verify", "--json"]) == 1

    error = _error(capsys)
    assert error["code"] == "COMMITS_261_STORED_MESSAGE_CHANGED"
    metadata = error["metadata"]
    assert isinstance(metadata, dict)
    assert metadata["committed"] == []
    assert metadata["failed_index"] == 1
    assert metadata["sha"] == initial.git("rev-parse", "HEAD")
    assert metadata["remaining"] == [2]
    assert {item["rule"] for item in metadata["violations"]} == {"R5", "R7"}
    assert initial.git("diff", "--cached", "--name-only") == "docs/rule.md"
    assert initial.git("rev-list", "--count", "HEAD") == "2"


def test_without_verify_stored_the_hooked_commit_succeeds(initial: Repo) -> None:
    _install_hook(initial.path, SIGNOFF_HOOK)
    _write(initial, "src/rule.py", _body("rule"))
    initial.git("add", ".")
    plan = _plan(initial, [("feat", "core", "add rule", [("src/rule.py", "added")])])

    assert run(["commit", "--plan", str(plan), "--yes"]) == 0

    assert "Signed-off-by: Hook" in initial.git("log", "-1", "--format=%B")
