"""Published version = `project.version` in main's `pyproject.toml` on GitHub."""

import tomllib

from commit_cli.bounded_context.update.application.dtos import PublishedVersionDTO
from commit_cli.bounded_context.update.application.ports import IPublishedVersionReader

from .http_text_transport import HttpTextTransport
from .urllib_text_transport import urllib_text_transport

MAIN_PYPROJECT_URL: str = (
    "https://raw.githubusercontent.com/p-hzamora/commit_cli/main/pyproject.toml"
)


class GithubPyprojectPublishedVersionAdapter(IPublishedVersionReader):
    """Reads main's `pyproject.toml` and returns failures as data.

    Args:
        transport: Fetches the URL's text.
        url: The raw `pyproject.toml` URL.
        timeout: Seconds before the lookup gives up.
    """

    def __init__(
        self,
        transport: HttpTextTransport = urllib_text_transport,
        url: str = MAIN_PYPROJECT_URL,
        timeout: float = 3.0,
    ) -> None:
        self._transport: HttpTextTransport = transport
        self._url: str = url
        self._timeout: float = timeout

    def read(self) -> PublishedVersionDTO:
        try:
            document: dict[str, object] = tomllib.loads(self._transport(self._url, self._timeout))
        except OSError as error:
            return self._failure(f"could not reach {self._url}: {error}")
        except UnicodeDecodeError as error:
            return self._failure(f"response is not UTF-8: {error}")
        except tomllib.TOMLDecodeError as error:
            return self._failure(f"response is not valid TOML: {error}")
        project: object = document.get("project")
        version: object = project.get("version") if isinstance(project, dict) else None
        if not isinstance(version, str):
            return self._failure("pyproject.toml has no string `project.version`")
        return PublishedVersionDTO(version=version, source=self._url)

    def _failure(self, reason: str) -> PublishedVersionDTO:
        return PublishedVersionDTO(version=None, source=self._url, reason=reason)
