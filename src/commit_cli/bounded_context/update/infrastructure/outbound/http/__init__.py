"""Adapters over HTTP."""

from .github_pyproject_published_version_adapter import (
    MAIN_PYPROJECT_URL,
    GithubPyprojectPublishedVersionAdapter,
)
from .http_text_transport import HttpTextTransport
from .urllib_text_transport import urllib_text_transport

__all__ = [
    "MAIN_PYPROJECT_URL",
    "GithubPyprojectPublishedVersionAdapter",
    "HttpTextTransport",
    "urllib_text_transport",
]
