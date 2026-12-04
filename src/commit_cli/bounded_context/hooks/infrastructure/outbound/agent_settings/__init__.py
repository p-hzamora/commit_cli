"""Adapters over agents' settings files."""

from .claude_code_settings_adapter import ClaudeCodeSettingsAdapter
from .claude_code_settings_merge import (
    has_own_handler,
    is_own_command,
    merge_install,
    merge_uninstall,
)

__all__ = [
    "ClaudeCodeSettingsAdapter",
    "has_own_handler",
    "is_own_command",
    "merge_install",
    "merge_uninstall",
]
