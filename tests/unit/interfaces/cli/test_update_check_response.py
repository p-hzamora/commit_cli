"""UpdateCheckResponse: DTO mapping and the text render."""

import pytest

from commit_cli.bounded_context.update.application.dtos import UpdateCheckDTO
from commit_cli.interfaces.cli.responses import UpdateCheckResponse

pytestmark = pytest.mark.unit


def _response(**fields: object) -> UpdateCheckResponse:
    base: dict[str, object] = {
        "installed": "0.1.1",
        "published": "0.2.0",
        "verdict": "behind",
        "source": "s",
    }
    dto = UpdateCheckDTO.model_validate(base | fields)
    return UpdateCheckResponse.model_validate(dto, from_attributes=True)


def test_behind_renders_next_steps() -> None:
    text = _response(next_steps=("run a", "run b")).render()

    assert text.splitlines() == [
        "commit-cli 0.1.1 is behind the published 0.2.0.",
        "  next: run a",
        "  next: run b",
    ]


def test_up_to_date_and_ahead_are_one_line() -> None:
    assert _response(verdict="up_to_date").render() == "commit-cli 0.1.1 is up to date."
    assert "ahead" in _response(verdict="ahead").render()


def test_unknown_names_the_reason() -> None:
    text = _response(verdict="unknown", published=None, reason="offline").render()

    assert "could not check" in text
    assert "offline" in text
