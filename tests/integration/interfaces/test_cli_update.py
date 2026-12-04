"""`update check` through `run(argv)` with a fake published-version reader."""

import json

import pytest

from commit_cli.bounded_context.update.application.dtos import PublishedVersionDTO
from commit_cli.bounded_context.update.application.ports import IPublishedVersionReader
from commit_cli.interfaces.cli import bootstrap, commands, run
from commit_cli.interfaces.cli.commands import update_commands

pytestmark = pytest.mark.integration


class FakeReader(IPublishedVersionReader):
    def __init__(self, dto: PublishedVersionDTO) -> None:
        self._dto: PublishedVersionDTO = dto

    def read(self) -> PublishedVersionDTO:
        return self._dto


def _use(monkeypatch: pytest.MonkeyPatch, installed: str, dto: PublishedVersionDTO) -> None:
    monkeypatch.setattr(update_commands, "__version__", installed)
    monkeypatch.setattr(
        update_commands, "build_update", lambda: bootstrap.build_update(FakeReader(dto))
    )


@pytest.mark.parametrize(
    ("installed", "published", "verdict"),
    [
        ("0.1.1", "0.2.0", "behind"),
        ("0.2.0", "0.2.0", "up_to_date"),
        ("0.3.0", "0.2.0", "ahead"),
        ("0.0.0+unknown", "0.2.0", "unknown"),
    ],
)
def test_json_envelope_for_each_verdict(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    installed: str,
    published: str,
    verdict: str,
) -> None:
    _use(monkeypatch, installed, PublishedVersionDTO(version=published, source="s"))

    assert run(["update", "check", "--json"]) == 0

    envelope = json.loads(capsys.readouterr().out)
    assert envelope["ok"] is True
    assert set(envelope["result"]) == {
        "installed",
        "published",
        "verdict",
        "reason",
        "next_steps",
        "source",
    }
    assert envelope["result"]["verdict"] == verdict
    assert bool(envelope["result"]["next_steps"]) is (verdict == "behind")


def test_failed_lookup_is_unknown_and_exits_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _use(monkeypatch, "0.2.0", PublishedVersionDTO(version=None, source="s", reason="offline"))

    assert run(["update", "check", "--json"]) == 0

    result = json.loads(capsys.readouterr().out)["result"]
    assert result["verdict"] == "unknown"
    assert result["published"] is None
    assert result["reason"] == "offline"


def test_text_mode_prints_next_steps(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _use(monkeypatch, "0.1.1", PublishedVersionDTO(version="0.2.0", source="s"))

    assert run(["update", "check"]) == 0

    out = capsys.readouterr().out
    assert "behind" in out
    assert "  next: curl" in out
    assert "  next: commit-cli skills install" in out


def test_update_without_subcommand_shows_help(capsys: pytest.CaptureFixture[str]) -> None:
    assert commands.update_app is not None
    assert run(["update"]) in {0, 2}
    assert "check" in capsys.readouterr().out
