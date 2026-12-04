"""Hooks handlers over a fake settings registry."""

import asyncio

import pytest

from commit_cli.bounded_context.hooks.application.dtos import AgentSettingsChangeDTO
from commit_cli.bounded_context.hooks.application.handlers import (
    DENY_REASON,
    ApplyAgentHooksCommand,
    ApplyAgentHooksHandler,
    GuardRawGitCommitHandler,
    GuardRawGitCommitQuery,
    PlanAgentHooksHandler,
    PlanAgentHooksQuery,
)
from commit_cli.bounded_context.hooks.application.ports import IAgentSettingsRegistry
from commit_cli.bounded_context.hooks.domain.policies import RawGitCommitPolicy

pytestmark = pytest.mark.unit


class FakeRegistry(IAgentSettingsRegistry):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, bool]] = []

    def plan(self, command: str, *, install: bool) -> AgentSettingsChangeDTO:
        self.calls.append(("plan", command, install))
        return AgentSettingsChangeDTO(settings_path="p", status="created")

    def apply(self, command: str, *, install: bool) -> AgentSettingsChangeDTO:
        self.calls.append(("apply", command, install))
        return AgentSettingsChangeDTO(settings_path="p", status="created", backup_path="b")


def test_guard_denies_a_raw_commit_with_the_reason() -> None:
    handler = GuardRawGitCommitHandler(RawGitCommitPolicy())

    decision = asyncio.run(handler.handle(GuardRawGitCommitQuery(command="git commit -m x")))

    assert decision.denied is True
    assert decision.reason == DENY_REASON
    assert "commit-cli commit --plan" in decision.reason


def test_guard_allows_anything_else() -> None:
    handler = GuardRawGitCommitHandler(RawGitCommitPolicy())

    decision = asyncio.run(handler.handle(GuardRawGitCommitQuery(command="commit-cli commit")))

    assert decision.denied is False
    assert decision.reason == ""


def test_plan_and_apply_delegate_to_the_registry() -> None:
    registry = FakeRegistry()

    planned = asyncio.run(PlanAgentHooksHandler(registry).handle(PlanAgentHooksQuery(command="c")))
    applied = asyncio.run(
        ApplyAgentHooksHandler(registry).handle(ApplyAgentHooksCommand(command="c", install=False))
    )

    assert planned.backup_path is None
    assert applied.backup_path == "b"
    assert registry.calls == [("plan", "c", True), ("apply", "c", False)]
