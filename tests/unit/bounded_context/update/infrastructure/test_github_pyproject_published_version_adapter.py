"""GithubPyprojectPublishedVersionAdapter over fake transports (no network)."""

import urllib.error

import pytest

from commit_cli.bounded_context.update.infrastructure.outbound.http import (
    GithubPyprojectPublishedVersionAdapter,
)

pytestmark = pytest.mark.unit

URL = "https://example.test/pyproject.toml"


def _adapter(text: str | BaseException) -> tuple[GithubPyprojectPublishedVersionAdapter, list]:
    calls: list[tuple[str, float]] = []

    def transport(url: str, timeout: float) -> str:
        calls.append((url, timeout))
        if isinstance(text, BaseException):
            raise text
        return text

    return GithubPyprojectPublishedVersionAdapter(transport=transport, url=URL, timeout=1.5), calls


def test_reads_project_version() -> None:
    adapter, calls = _adapter('[project]\nname = "x"\nversion = "0.2.0"\n')

    dto = adapter.read()

    assert (dto.version, dto.source, dto.reason) == ("0.2.0", URL, "")
    assert calls == [(URL, 1.5)]


@pytest.mark.parametrize(
    "failure",
    [
        urllib.error.URLError("no route"),
        TimeoutError("slow"),
        UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad"),
    ],
)
def test_transport_failures_are_data(failure: BaseException) -> None:
    adapter, _ = _adapter(failure)

    dto = adapter.read()

    assert dto.version is None
    assert dto.source == URL
    assert dto.reason


@pytest.mark.parametrize(
    "text",
    [
        "not = [toml",
        "[tool]\nx = 1\n",
        "[project]\nname = 'x'\n",
        "[project]\nversion = 2\n",
        "project = 1\n",
    ],
)
def test_bad_documents_are_data(text: str) -> None:
    adapter, _ = _adapter(text)

    dto = adapter.read()

    assert dto.version is None
    assert dto.reason
