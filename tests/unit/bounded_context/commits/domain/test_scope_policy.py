"""ScopePolicy: derive scope candidates from paths and sanitise them."""

import pytest

from commit_cli.bounded_context.commits.domain.policies import (
    FileClassificationPolicy,
    ScopePolicy,
)

pytestmark = pytest.mark.unit

_POLICY = ScopePolicy()
_CLASSIFY = FileClassificationPolicy().classify


def _derive(path: str) -> str | None:
    scope = _POLICY.derive(path, _CLASSIFY(path))
    return scope.value if scope else None


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        pytest.param("pyproject.toml", "pyproject", id="skill-pyproject"),
        pytest.param(".env.example", "env", id="skill-env-example"),
        pytest.param("uv.lock", "uv", id="skill-uv-lock"),
        pytest.param("app/handlers/rule.py", "handlers", id="skill-handlers"),
        pytest.param("tests/unit/services/test_rule.py", "services", id="skill-services"),
        pytest.param(".github/workflows/test.yml", "workflows", id="skill-workflows"),
        pytest.param("app/interfaces/api/v1/routers/rule_app.py", "routers", id="skill-routers"),
        pytest.param("main.py", "main", id="root-code-uses-stem"),
        pytest.param("README.md", "readme", id="root-docs-uses-stem"),
        pytest.param("conftest.py", "conftest", id="root-test-uses-stem"),
        pytest.param("Makefile", "makefile", id="root-config-lowercased"),
        pytest.param("rule-engine/x.py", "ruleengine", id="hyphen-dropped"),
        pytest.param("src/rule_app/x.py", "ruleapp", id="underscore-dropped"),
        pytest.param("src/v1/x.py", "src", id="short-falls-back-to-parent"),
        pytest.param("core/123/x.py", "core", id="digits-only-falls-back"),
        pytest.param("src/Handlers/x.py", "handlers", id="uppercase-lowered"),
        pytest.param("src/héllo/x.py", "hllo", id="unicode-letters-dropped"),
        pytest.param("app/éé/x.py", "app", id="unicode-only-falls-back"),
        pytest.param("core/a/b1/x.py", "core", id="nested-fallbacks"),
        pytest.param("a/b/x.py", None, id="no-valid-candidate"),
        pytest.param("x.py", None, id="single-letter-root-stem"),
        pytest.param("1.py", None, id="digit-root-stem"),
        pytest.param("a.toml", None, id="single-letter-root-config"),
    ],
)
def test_derive_scope(path: str, expected: str | None) -> None:
    assert _derive(path) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param("rule-engine", "ruleengine", id="hyphen"),
        pytest.param("Rule_App", "ruleapp", id="mixed"),
        pytest.param("v1", "v", id="trailing-digit"),
        pytest.param("2024", "", id="digits-only"),
        pytest.param("üñ", "", id="unicode-only"),
        pytest.param("plain", "plain", id="already-clean"),
    ],
)
def test_sanitise(raw: str, expected: str) -> None:
    assert _POLICY.sanitise(raw) == expected
