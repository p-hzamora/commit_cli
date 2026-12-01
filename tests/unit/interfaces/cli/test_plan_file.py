"""read_plan_file: the file contract of `commit --plan`."""

import json
from pathlib import Path

import pytest

from commit_cli.exceptions import PlanFileInvalidError, PlanFileUnreadableError
from commit_cli.interfaces.cli.plan_file import read_plan_file

pytestmark = pytest.mark.unit

PLAN = {
    "schema_version": 1,
    "staged_count": 1,
    "commits": [
        {
            "index": 1,
            "type": "feat",
            "scope": None,
            "subject": "x",
            "files": [{"path": "a.py", "status": "added"}],
            "needs_review": [],
        }
    ],
}


def _write(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "plan.json"
    path.write_text(content, encoding="utf-8")
    return path


def test_reads_a_valid_plan(tmp_path: Path) -> None:
    plan = read_plan_file(_write(tmp_path, json.dumps(PLAN)))
    assert plan.commits[0].files[0].path == "a.py"
    assert plan.commits[0].subject == "x"


def test_missing_file_is_unreadable(tmp_path: Path) -> None:
    with pytest.raises(PlanFileUnreadableError) as caught:
        read_plan_file(tmp_path / "nope.json")
    assert caught.value.error_code == "INTERFACE_030_PLAN_FILE_UNREADABLE"
    assert caught.value.exit_code == 2
    assert "commit-cli plan --output" in caught.value.next_steps[0]


def test_not_utf8_is_unreadable(tmp_path: Path) -> None:
    path = tmp_path / "plan.json"
    path.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(PlanFileUnreadableError):
        read_plan_file(path)


@pytest.mark.parametrize(
    "content",
    [
        pytest.param("{not json", id="not-json"),
        pytest.param("[]", id="not-an-object"),
        pytest.param(json.dumps({**PLAN, "schema_version": 2}), id="wrong-version"),
        pytest.param(json.dumps({"commits": []}), id="no-version"),
        pytest.param(json.dumps({"schema_version": 1, "commits": "x"}), id="wrong-shape"),
    ],
)
def test_invalid_content(tmp_path: Path, content: str) -> None:
    with pytest.raises(PlanFileInvalidError) as caught:
        read_plan_file(_write(tmp_path, content))
    assert caught.value.error_code == "INTERFACE_031_PLAN_FILE_INVALID"
    assert caught.value.exit_code == 2
