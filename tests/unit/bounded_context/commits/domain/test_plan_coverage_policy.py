"""PlanCoveragePolicy compares plan paths with staged paths."""

import pytest

from commit_cli.bounded_context.commits.domain.policies import PlanCoveragePolicy
from commit_cli.bounded_context.commits.domain.value_objects import FileStatus, StagedFile

pytestmark = pytest.mark.unit


def _staged(*paths: str) -> list[StagedFile]:
    return [StagedFile(path=path, status=FileStatus.MODIFIED) for path in paths]


def test_exact_match_has_no_differences() -> None:
    coverage = PlanCoveragePolicy().evaluate([["a"], ["b", "c"]], _staged("c", "b", "a"))
    assert (coverage.missing, coverage.extra, coverage.duplicated) == ((), (), ())


def test_reports_missing_extra_and_duplicated_sorted() -> None:
    coverage = PlanCoveragePolicy().evaluate([["a", "z"], ["a", "y"]], _staged("a", "m", "b"))
    assert coverage.missing == ("b", "m")
    assert coverage.extra == ("y", "z")
    assert coverage.duplicated == ("a",)


def test_path_repeated_inside_one_group_is_duplicated() -> None:
    coverage = PlanCoveragePolicy().evaluate([["a", "a"]], _staged("a"))
    assert coverage.duplicated == ("a",)
