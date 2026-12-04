"""Claude Code's hook payload parsing and deny rendering."""

import json

import pytest

from commit_cli.bounded_context.hooks.application.dtos import GuardDecisionDTO
from commit_cli.bounded_context.hooks.infrastructure.inbound import ClaudeCodeHookProtocolAdapter

pytestmark = pytest.mark.unit

PROTOCOL = ClaudeCodeHookProtocolAdapter()


def _payload(**overrides: object) -> str:
    data: dict[str, object] = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "git commit -m x"},
        "session_id": "s",
        "unknown": [1],
    }
    data.update(overrides)
    return json.dumps(data)


def test_a_bash_pre_tool_use_becomes_a_query_ignoring_unknown_fields() -> None:
    query = PROTOCOL.to_query(_payload())

    assert query is not None
    assert query.command == "git commit -m x"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "not json",
        "[]",
        "null",
        "42",
        "{}",
        _payload(hook_event_name="PostToolUse"),
        _payload(hook_event_name=None),
        _payload(tool_name="Edit"),
        _payload(tool_input={}),
        _payload(tool_input={"command": ""}),
        _payload(tool_input={"command": 3}),
        _payload(tool_input="git commit"),
        _payload(tool_input=None),
    ],
)
def test_malformed_or_other_events_give_no_query(raw: str) -> None:
    assert PROTOCOL.to_query(raw) is None


def test_render_deny_is_claude_codes_exact_json() -> None:
    reply = PROTOCOL.render(GuardDecisionDTO(denied=True, reason="why"))

    assert json.loads(reply) == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "why",
        }
    }


def test_render_allow_is_empty() -> None:
    assert PROTOCOL.render(GuardDecisionDTO(denied=False)) == ""
