"""FileClassificationPolicy: first match wins, patterns match the basename at any depth."""

import pytest

from commit_cli.bounded_context.commits.domain.policies import FileClassificationPolicy
from commit_cli.bounded_context.commits.domain.value_objects import FileKind

pytestmark = pytest.mark.unit

_POLICY = FileClassificationPolicy()


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        pytest.param("tests/unit/foo.py", FileKind.TEST, id="tests-segment"),
        pytest.param("src/test/foo.py", FileKind.TEST, id="test-segment"),
        pytest.param("tests/docs/readme.md", FileKind.TEST, id="test-beats-docs"),
        pytest.param("tests/pyproject.toml", FileKind.TEST, id="test-beats-config"),
        pytest.param("conftest.py", FileKind.TEST, id="conftest-root"),
        pytest.param("app/conftest.py", FileKind.TEST, id="conftest-nested"),
        pytest.param("app/foo_test.py", FileKind.TEST, id="suffix-test"),
        pytest.param("app/test_x.py", FileKind.TEST, id="prefix-test"),
        pytest.param("README.md", FileKind.DOCS, id="markdown"),
        pytest.param("guide/intro.rst", FileKind.DOCS, id="rst"),
        pytest.param("docs/conf.yaml", FileKind.DOCS, id="docs-beats-config"),
        pytest.param("docs/x.py", FileKind.DOCS, id="docs-folder-code"),
        pytest.param("a/docs/x.py", FileKind.CODE, id="docs-not-first-segment"),
        pytest.param(".github/workflows/test.yml", FileKind.CONFIG, id="github-folder"),
        pytest.param(".github/scripts/run.py", FileKind.CONFIG, id="github-folder-code"),
        pytest.param("pyproject.toml", FileKind.CONFIG, id="pyproject"),
        pytest.param("uv.lock", FileKind.CONFIG, id="uv-lock"),
        pytest.param("poetry.lock", FileKind.CONFIG, id="poetry-lock"),
        pytest.param("requirements.txt", FileKind.CONFIG, id="requirements"),
        pytest.param("requirements-dev.txt", FileKind.CONFIG, id="requirements-dev"),
        pytest.param("Makefile", FileKind.CONFIG, id="makefile"),
        pytest.param("Dockerfile", FileKind.CONFIG, id="dockerfile"),
        pytest.param(".gitignore", FileKind.CONFIG, id="gitignore"),
        pytest.param(".env.example", FileKind.CONFIG, id="env-example"),
        pytest.param(".pre-commit-config.yaml", FileKind.CONFIG, id="pre-commit-config"),
        pytest.param(".pre-commit-hooks.yaml", FileKind.CONFIG, id="pre-commit-hooks"),
        pytest.param("tox.ini", FileKind.CONFIG, id="ini"),
        pytest.param("a/b.cfg", FileKind.CONFIG, id="cfg"),
        pytest.param("a/b.toml", FileKind.CONFIG, id="toml"),
        pytest.param("ci.yml", FileKind.CONFIG, id="yml"),
        pytest.param("a/ci.yaml", FileKind.CONFIG, id="yaml"),
        pytest.param("notes.txt", FileKind.CODE, id="other-txt"),
        pytest.param("app/handlers/rule.py", FileKind.CODE, id="plain-code"),
        pytest.param("main.py", FileKind.CODE, id="root-code"),
    ],
)
def test_classify_applies_rules_in_order(path: str, expected: FileKind) -> None:
    assert _POLICY.classify(path) is expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        pytest.param("uv.lock", True, id="uv-lock"),
        pytest.param("sub/poetry.lock", True, id="poetry-lock-nested"),
        pytest.param("requirements.txt", True, id="requirements"),
        pytest.param("deps/requirements-dev.txt", True, id="requirements-dev"),
        pytest.param("pyproject.toml", False, id="pyproject"),
        pytest.param("Makefile", False, id="makefile"),
        pytest.param("requirements.md", False, id="wrong-extension"),
    ],
)
def test_is_lockfile_or_requirements(path: str, expected: bool) -> None:
    assert _POLICY.is_lockfile_or_requirements(path) is expected
