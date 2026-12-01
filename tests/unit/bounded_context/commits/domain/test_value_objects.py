"""Value object validation: Scope and StagedFile reject bad values with coded errors."""

import pytest

from commit_cli.bounded_context.commits.domain.value_objects import (
    FileStatus,
    Scope,
    StagedFile,
)
from commit_cli.exceptions import InvalidScopeError, InvalidStagedPathError

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("", id="empty"),
        pytest.param("a", id="one-letter"),
        pytest.param("Ab", id="uppercase"),
        pytest.param("ab1", id="digit"),
        pytest.param("a-b", id="hyphen"),
        pytest.param("ab ", id="trailing-space"),
        pytest.param("ab\n", id="trailing-newline"),
    ],
)
def test_scope_rejects_invalid_value(value: str) -> None:
    with pytest.raises(InvalidScopeError) as caught:
        Scope(value=value)
    assert caught.value.error_code == "COMMITS_030_INVALID_SCOPE"
    assert caught.value.exit_code == 1
    assert caught.value.metadata == {"scope": value}


def test_scope_accepts_two_lowercase_letters() -> None:
    assert str(Scope(value="ab")) == "ab"


@pytest.mark.parametrize("path", [pytest.param("", id="empty"), pytest.param("  ", id="blank")])
def test_staged_file_rejects_blank_path(path: str) -> None:
    with pytest.raises(InvalidStagedPathError) as caught:
        StagedFile(path=path, status=FileStatus.ADDED)
    assert caught.value.error_code == "COMMITS_031_INVALID_STAGED_PATH"
    assert caught.value.exit_code == 1


def test_staged_file_keeps_path_and_status() -> None:
    file = StagedFile(path="a/b.py", status=FileStatus.RENAMED)
    assert (file.path, file.status) == ("a/b.py", FileStatus.RENAMED)
