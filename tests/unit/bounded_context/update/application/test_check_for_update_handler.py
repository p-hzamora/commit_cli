"""CheckForUpdateHandler over a fake reader."""

import asyncio

import pytest

from commit_cli.bounded_context.update.application.dtos import PublishedVersionDTO
from commit_cli.bounded_context.update.application.handlers import (
    INSTALL_COMMAND,
    SKILLS_COMMAND,
    CheckForUpdateHandler,
    CheckForUpdateQuery,
)
from commit_cli.bounded_context.update.application.ports import IPublishedVersionReader
from commit_cli.bounded_context.update.domain.policies import UpdateAssessmentPolicy

pytestmark = pytest.mark.unit


class FakeReader(IPublishedVersionReader):
    def __init__(self, dto: PublishedVersionDTO) -> None:
        self._dto: PublishedVersionDTO = dto

    def read(self) -> PublishedVersionDTO:
        return self._dto


def _check(installed: str, dto: PublishedVersionDTO):
    handler = CheckForUpdateHandler(FakeReader(dto), UpdateAssessmentPolicy())
    return asyncio.run(handler.handle(CheckForUpdateQuery(installed=installed)))


def test_behind_lists_the_upgrade_steps() -> None:
    result = _check("0.1.1", PublishedVersionDTO(version="0.2.0", source="s"))

    assert result.verdict == "behind"
    assert result.published == "0.2.0"
    assert result.next_steps == (INSTALL_COMMAND, SKILLS_COMMAND)
    assert result.source == "s"
    assert "uv " not in " ".join(result.next_steps)


@pytest.mark.parametrize(("installed", "verdict"), [("0.2.0", "up_to_date"), ("0.3.0", "ahead")])
def test_other_verdicts_have_no_next_steps(installed: str, verdict: str) -> None:
    result = _check(installed, PublishedVersionDTO(version="0.2.0", source="s"))

    assert result.verdict == verdict
    assert result.next_steps == ()


def test_failed_lookup_is_unknown_with_the_port_reason() -> None:
    result = _check("0.2.0", PublishedVersionDTO(version=None, source="s", reason="offline"))

    assert result.verdict == "unknown"
    assert result.published is None
    assert result.reason == "offline"
    assert result.next_steps == ()


def test_unparseable_installed_is_unknown() -> None:
    result = _check("0.0.0+unknown", PublishedVersionDTO(version="0.2.0", source="s"))

    assert result.verdict == "unknown"
    assert "0.0.0+unknown" in result.reason
