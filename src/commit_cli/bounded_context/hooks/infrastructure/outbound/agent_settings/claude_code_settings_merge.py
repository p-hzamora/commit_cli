"""Pure merge of commit-cli's hook handler into Claude Code's settings (no I/O)."""

import copy
import shlex
from pathlib import PurePosixPath
from typing import Any

EVENT: str = "PreToolUse"
MATCHER: str = "Bash"
HOOK_ARGS: tuple[str, str] = ("hook", "claude-code")

type Settings = dict[str, Any]


def is_own_command(command: object) -> bool:
    """Whether a handler's command line is commit-cli's own hook.

    Args:
        command: The `command` of a handler (any JSON value).

    Returns:
        `True` for `<...>/commit-cli hook claude-code` or `<python> -m commit_cli hook claude-code`.
    """
    if not isinstance(command, str):
        return False
    try:
        tokens: list[str] = shlex.split(command)
    except ValueError:
        return False
    if len(tokens) < 3 or tuple(tokens[-2:]) != HOOK_ARGS:
        return False
    return PurePosixPath(tokens[0]).name == "commit-cli" or (
        len(tokens) == 5 and tokens[1:3] == ["-m", "commit_cli"]
    )


def _is_own_handler(handler: object) -> bool:
    return isinstance(handler, dict) and is_own_command(handler.get("command"))


def _groups(settings: Settings) -> list[Any] | None:
    """The `hooks.PreToolUse` list, or `None` when absent or not shaped like one."""
    hooks: object = settings.get("hooks")
    groups: object = hooks.get(EVENT) if isinstance(hooks, dict) else None
    return groups if isinstance(groups, list) else None


def _own_positions(groups: list[Any]) -> list[tuple[int, int]]:
    return [
        (group_index, handler_index)
        for group_index, group in enumerate(groups)
        if isinstance(group, dict) and isinstance(group.get("hooks"), list)
        for handler_index, handler in enumerate(group["hooks"])
        if _is_own_handler(handler)
    ]


def _remove(groups: list[Any], positions: list[tuple[int, int]]) -> None:
    """Delete handlers in place, then the groups those deletions left empty."""
    emptied: set[int] = set()
    for group_index, handler_index in sorted(positions, reverse=True):
        handlers: list[Any] = groups[group_index]["hooks"]
        del handlers[handler_index]
        if not handlers:
            emptied.add(group_index)
    for group_index in sorted(emptied, reverse=True):
        del groups[group_index]


def merge_install(settings: Settings, command: str) -> Settings:
    """Register the hook once, keeping foreign content and key order.

    The first existing own handler is updated in place and duplicates are dropped; with none,
    the handler joins an existing `Bash` group or a new one at the end.

    Args:
        settings: Parsed settings (not modified).
        command: The hook command line.

    Returns:
        New settings; equal to `settings` when the hook is already registered as asked.
    """
    merged: Settings = copy.deepcopy(settings)
    hooks: object = merged.get("hooks")
    if not isinstance(hooks, dict):
        hooks = {}
        merged["hooks"] = hooks
    groups: object = hooks.get(EVENT)
    if not isinstance(groups, list):
        groups = []
        hooks[EVENT] = groups
    positions: list[tuple[int, int]] = _own_positions(groups)
    if positions:
        first_group, first_handler = positions[0]
        handler: dict[str, Any] = groups[first_group]["hooks"][first_handler]
        handler.update({"type": "command", "command": command})
        _remove(groups, positions[1:])
        return merged
    entry: dict[str, Any] = {"type": "command", "command": command}
    for group in groups:
        if (
            isinstance(group, dict)
            and group.get("matcher") == MATCHER
            and isinstance(group.get("hooks"), list)
        ):
            group["hooks"].append(entry)
            return merged
    groups.append({"matcher": MATCHER, "hooks": [entry]})
    return merged


def merge_uninstall(settings: Settings) -> Settings:
    """Remove every own handler, pruning only the containers that removal emptied.

    Args:
        settings: Parsed settings (not modified).

    Returns:
        New settings; equal to `settings` when no own handler exists.
    """
    merged: Settings = copy.deepcopy(settings)
    groups: list[Any] | None = _groups(merged)
    if groups is None:
        return merged
    positions: list[tuple[int, int]] = _own_positions(groups)
    if not positions:
        return merged
    _remove(groups, positions)
    hooks: dict[str, Any] = merged["hooks"]
    if not groups:
        del hooks[EVENT]
    if not hooks:
        del merged["hooks"]
    return merged


def has_own_handler(settings: Settings) -> bool:
    """Whether any own handler is registered."""
    groups: list[Any] | None = _groups(settings)
    return groups is not None and bool(_own_positions(groups))
