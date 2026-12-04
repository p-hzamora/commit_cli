"""Adapter: Claude Code's PreToolUse hook protocol."""

import json

from commit_cli.bounded_context.hooks.application.dtos import GuardDecisionDTO
from commit_cli.bounded_context.hooks.application.handlers import GuardRawGitCommitQuery
from commit_cli.bounded_context.hooks.infrastructure.inbound.i_agent_hook_protocol import (
    IAgentHookProtocol,
)

from .hook_payload import ClaudeCodeHookPayload


class ClaudeCodeHookProtocolAdapter(IAgentHookProtocol):
    """Reads `PreToolUse` calls of the `Bash` tool and replies with Claude Code's deny JSON."""

    def to_query(self, payload: str) -> GuardRawGitCommitQuery | None:
        parsed: ClaudeCodeHookPayload | None = ClaudeCodeHookPayload.parse(payload)
        if (
            parsed is None
            or parsed.hook_event_name != "PreToolUse"
            or parsed.tool_name != "Bash"
            or not parsed.tool_input.command
        ):
            return None
        return GuardRawGitCommitQuery(command=parsed.tool_input.command)

    def render(self, decision: GuardDecisionDTO) -> str:
        if not decision.denied:
            return ""
        return json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": decision.reason,
                }
            }
        )
