"""The `--output` file: path checks and write errors."""

import json
from pathlib import Path

import pytest

from commit_cli.bounded_context.commits.application.dtos import (
    CommitFileDTO,
    CommitPlanDTO,
    ProposedCommitDTO,
)
from commit_cli.exceptions import OutputFileWriteError, OutputPathInvalidError
from commit_cli.interfaces.cli.output_file import check_output_path, write_result_file
from commit_cli.interfaces.cli.responses import CommitPlanResponse

pytestmark = pytest.mark.unit


def _response() -> CommitPlanResponse:
    return CommitPlanResponse.from_dto(
        CommitPlanDTO(
            commits=(
                ProposedCommitDTO(
                    type="feat",
                    scope="core",
                    files=(CommitFileDTO(path="core/a.py", status="added"),),
                    needs_review=(),
                ),
            ),
            staged_count=1,
        )
    )


def test_check_output_path_accepts_new_and_existing_files(tmp_path: Path) -> None:
    existing = tmp_path / "old.json"
    existing.write_text("{}")
    check_output_path(tmp_path / "new.json")
    check_output_path(existing)


@pytest.mark.parametrize("kind", ["missing-parent", "directory"])
def test_check_output_path_rejects_unusable_paths(tmp_path: Path, kind: str) -> None:
    path = tmp_path / "missing" / "plan.json" if kind == "missing-parent" else tmp_path
    with pytest.raises(OutputPathInvalidError) as caught:
        check_output_path(path)
    assert caught.value.error_code == "INTERFACE_020_OUTPUT_PATH_INVALID"
    assert caught.value.exit_code == 2
    assert caught.value.metadata == {"output": str(path)}


def test_write_result_file_writes_pretty_bare_result(tmp_path: Path) -> None:
    path = tmp_path / "plan.json"
    response = _response()
    write_result_file(response, path)
    text = path.read_text(encoding="utf-8")
    assert text.endswith("}\n")
    assert text.startswith('{\n  "schema_version": 1,')
    assert json.loads(text) == {
        "schema_version": 1,
        "commits": [
            {
                "index": 1,
                "type": "feat",
                "scope": "core",
                "subject": "",
                "files": [{"path": "core/a.py", "status": "added"}],
                "needs_review": [],
                "body": None,
            }
        ],
        "staged_count": 1,
    }


def test_write_result_file_os_error_is_coded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(self: Path, *_: object, **__: object) -> int:
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "write_text", fail)
    path = tmp_path / "plan.json"
    with pytest.raises(OutputFileWriteError) as caught:
        write_result_file(_response(), path)
    assert caught.value.error_code == "COMMITS_234_OUTPUT_FILE_WRITE_FAILED"
    assert caught.value.exit_code == 1
    assert isinstance(caught.value.__cause__, PermissionError)
