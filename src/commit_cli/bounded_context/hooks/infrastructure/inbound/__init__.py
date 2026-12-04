"""Adapters for agents calling commit-cli's hook."""

from .claude_code import ClaudeCodeHookPayload, ClaudeCodeHookProtocolAdapter
from .i_agent_hook_protocol import IAgentHookProtocol

__all__ = ["ClaudeCodeHookPayload", "ClaudeCodeHookProtocolAdapter", "IAgentHookProtocol"]
