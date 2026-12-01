"""CommitPlanningPolicy: grouping, type, scope, reasons and ordering."""

import pytest

from commit_cli.bounded_context.commits.domain.policies import (
    NO_SCOPE_REASON,
    NO_TYPE_REASON,
    CommitPlanningPolicy,
)
from commit_cli.bounded_context.commits.domain.value_objects import (
    FileStatus,
    StagedFile,
)

pytestmark = pytest.mark.unit

_POLICY = CommitPlanningPolicy()
_NO_TYPE = "type: modified files, choose feat/fix/refactor/perf/style"
_NO_SCOPE = "scope: no valid scope derived, choose one"


def _added(*paths: str) -> list[StagedFile]:
    return [StagedFile(path=path, status=FileStatus.ADDED) for path in paths]


def _summary(files: list[StagedFile]) -> list[tuple[str | None, str | None, list[str]]]:
    plan = _POLICY.plan(files)
    return [
        (
            commit.type.value if commit.type else None,
            commit.scope.value if commit.scope else None,
            [file.path for file in commit.files],
        )
        for commit in plan.commits
    ]


def test_reason_constants_match_the_spec() -> None:
    assert NO_TYPE_REASON == _NO_TYPE
    assert NO_SCOPE_REASON == _NO_SCOPE


def test_plan_of_nothing_is_empty() -> None:
    assert _POLICY.plan([]).commits == ()


def test_test_files_form_one_test_commit() -> None:
    files = _added("tests/test_b.py", "tests/unit/test_c.py", "tests/unit/test_a.py")
    assert _summary(files) == [
        (
            "test",
            "unit",
            ["tests/test_b.py", "tests/unit/test_a.py", "tests/unit/test_c.py"],
        )
    ]


def test_docs_files_form_one_docs_commit_with_alphabetical_scope_tie() -> None:
    assert _summary(_added("README.md", "docs/guide.md")) == [
        ("docs", "docs", ["README.md", "docs/guide.md"])
    ]


@pytest.mark.parametrize(
    "paths",
    [
        pytest.param(["uv.lock", "requirements.txt"], id="lock-and-requirements"),
        pytest.param(["requirements-dev.txt"], id="requirements-only"),
        pytest.param(["requirements.txt"], id="plain-requirements-only"),
        pytest.param(["requirements-dev.txt", "uv.lock"], id="dev-requirements-and-lock"),
        pytest.param(["poetry.lock"], id="poetry-lock-only"),
    ],
)
def test_dependency_config_is_an_update_commit(paths: list[str]) -> None:
    plan = _POLICY.plan(_added(*paths))
    (commit,) = plan.commits
    assert commit.type is not None
    assert commit.type.value == "update"
    assert commit.scope is not None
    assert commit.scope.value == "dependencies"
    assert commit.needs_review == ()


def test_requirements_with_other_config_is_a_chore() -> None:
    (commit,) = _POLICY.plan(_added("requirements.txt", "pyproject.toml")).commits
    assert commit.type is not None
    assert commit.type.value == "chore"


def test_mixed_config_is_a_chore_with_majority_scope() -> None:
    files = _added("uv.lock", "Makefile", "Dockerfile")
    assert _summary(files) == [("chore", "dockerfile", ["Dockerfile", "Makefile", "uv.lock"])]


def test_config_without_scope_asks_for_review() -> None:
    (commit,) = _POLICY.plan(_added("a.toml")).commits
    assert commit.scope is None
    assert commit.needs_review == (_NO_SCOPE,)


def test_code_clusters_by_token_across_directories() -> None:
    files = _added(
        "app/models/rule.py",
        "app/services/rule_service.py",
        "app/handlers/rule_handler.py",
        "app/users/user.py",
    )
    assert _summary(files) == [
        (
            "feat",
            "handlers",
            [
                "app/handlers/rule_handler.py",
                "app/models/rule.py",
                "app/services/rule_service.py",
            ],
        ),
        ("feat", "users", ["app/users/user.py"]),
    ]


def test_token_ignores_leading_underscores() -> None:
    files = _added("app/core/_rule_helper.py", "app/core/rule.py")
    assert len(_POLICY.plan(files).commits) == 1


def test_init_joins_largest_cluster_in_its_directory() -> None:
    files = _added(
        "pkg/foo/__init__.py", "pkg/foo/beta.py", "pkg/foo/alpha.py", "pkg/foo/alpha_two.py"
    )
    assert _summary(files) == [
        (
            "feat",
            "foo",
            ["pkg/foo/__init__.py", "pkg/foo/alpha.py", "pkg/foo/alpha_two.py"],
        ),
        ("feat", "foo", ["pkg/foo/beta.py"]),
    ]


def test_init_tie_between_clusters_goes_to_alphabetical_token() -> None:
    files = _added("pkg/foo/__init__.py", "pkg/foo/beta.py", "pkg/foo/alpha.py")
    assert _summary(files) == [
        ("feat", "foo", ["pkg/foo/__init__.py", "pkg/foo/alpha.py"]),
        ("feat", "foo", ["pkg/foo/beta.py"]),
    ]


def test_init_without_siblings_is_its_own_group() -> None:
    files = _added("pkg/zzz/__init__.py", "pkg/foo/alpha.py")
    assert _summary(files) == [
        ("feat", "foo", ["pkg/foo/alpha.py"]),
        ("feat", "zzz", ["pkg/zzz/__init__.py"]),
    ]


def test_code_and_tests_never_share_a_group() -> None:
    files = _added("src/rule.py", "tests/test_rule.py")
    assert _summary(files) == [
        ("feat", "src", ["src/rule.py"]),
        ("test", "tests", ["tests/test_rule.py"]),
    ]


@pytest.mark.parametrize(
    "status",
    [
        pytest.param(FileStatus.MODIFIED, id="modified"),
        pytest.param(FileStatus.DELETED, id="deleted"),
        pytest.param(FileStatus.RENAMED, id="renamed"),
    ],
)
def test_non_added_code_has_no_type_and_a_reason(status: FileStatus) -> None:
    (commit,) = _POLICY.plan([StagedFile(path="app/core/x.py", status=status)]).commits
    assert commit.type is None
    assert commit.needs_review == (_NO_TYPE,)


def test_one_modified_file_removes_feat_for_the_whole_group() -> None:
    files = [
        StagedFile(path="app/core/rule.py", status=FileStatus.ADDED),
        StagedFile(path="app/core/rule_two.py", status=FileStatus.MODIFIED),
    ]
    (commit,) = _POLICY.plan(files).commits
    assert commit.type is None


def test_code_without_scope_asks_for_review() -> None:
    (commit,) = _POLICY.plan(_added("x.py")).commits
    assert commit.type is not None
    assert commit.type.value == "feat"
    assert commit.scope is None
    assert commit.needs_review == (_NO_SCOPE,)


def test_type_reason_comes_before_scope_reason() -> None:
    files = [StagedFile(path="x.py", status=FileStatus.MODIFIED)]
    (commit,) = _POLICY.plan(files).commits
    assert commit.needs_review == (_NO_TYPE, _NO_SCOPE)


def test_group_scope_is_the_most_frequent() -> None:
    files = _added("a/zeta/rule.py", "a/alpha/rule_a.py", "a/zeta/rule_b.py")
    (commit,) = _POLICY.plan(files).commits
    assert commit.scope is not None
    assert commit.scope.value == "zeta"


def test_subject_is_never_proposed_and_plan_is_input_order_independent() -> None:
    files = _added("b/core/x.py", "a/core/y.py", "tests/test_x.py", "docs/a.md")
    assert _POLICY.plan(files) == _POLICY.plan(list(reversed(files)))


def test_ordering_code_by_scope_null_last_then_test_config_docs() -> None:
    files = _added(
        "docs/guide.md",
        "pyproject.toml",
        "tests/test_a.py",
        "x.py",
        "app/zeta/zeta.py",
        "app/alpha/alpha.py",
    )
    assert _summary(files) == [
        ("feat", "alpha", ["app/alpha/alpha.py"]),
        ("feat", "zeta", ["app/zeta/zeta.py"]),
        ("feat", None, ["x.py"]),
        ("test", "tests", ["tests/test_a.py"]),
        ("chore", "pyproject", ["pyproject.toml"]),
        ("docs", "docs", ["docs/guide.md"]),
    ]


def test_code_groups_with_same_scope_order_by_first_path() -> None:
    files = _added("core/zeta.py", "core/alpha.py")
    assert _summary(files) == [
        ("feat", "core", ["core/alpha.py"]),
        ("feat", "core", ["core/zeta.py"]),
    ]
