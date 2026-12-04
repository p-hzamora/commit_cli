"""Adapter: Claude Code's `settings.json` on disk."""

import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from commit_cli.bounded_context.hooks.application.dtos import AgentSettingsChangeDTO
from commit_cli.bounded_context.hooks.application.ports import IAgentSettingsRegistry
from commit_cli.exceptions import HooksSettingsInvalidError, HooksSettingsWriteFailedError

from .claude_code_settings_merge import (
    Settings,
    has_own_handler,
    merge_install,
    merge_uninstall,
)


class ClaudeCodeSettingsAdapter(IAgentSettingsRegistry):
    """Registers the guard in Claude Code's settings without disturbing anything else.

    A symbolic link is followed so the real file is replaced atomically; the file is backed up
    as `<name>.bak-<timestamp>` only when its content changes; an invalid file is never
    overwritten.

    Args:
        settings_path: The settings file; `$CLAUDE_CONFIG_DIR/settings.json`, else
            `~/.claude/settings.json`, when `None`.
    """

    def __init__(self, settings_path: Path | None = None) -> None:
        self._path: Path = (
            settings_path.expanduser()
            if settings_path is not None
            else Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser()
            / "settings.json"
        )

    def plan(self, command: str, *, install: bool) -> AgentSettingsChangeDTO:
        current: Settings | None = self._read()
        _, status = self._change(current, command, install)
        return AgentSettingsChangeDTO(settings_path=str(self._path), status=status)

    def apply(self, command: str, *, install: bool) -> AgentSettingsChangeDTO:
        current: Settings | None = self._read()
        updated, status = self._change(current, command, install)
        backup: str | None = None
        if status not in {"unchanged", "absent"}:
            backup = self._write(updated, existed=current is not None)
        return AgentSettingsChangeDTO(
            settings_path=str(self._path), status=status, backup_path=backup
        )

    def _change(
        self, current: Settings | None, command: str, install: bool
    ) -> tuple[Settings, str]:
        settings: Settings = current or {}
        if install:
            updated: Settings = merge_install(settings, command)
            if current is None:
                return updated, "created"
            return updated, "unchanged" if updated == settings else "updated"
        if not has_own_handler(settings):
            return settings, "absent"
        return merge_uninstall(settings), "removed"

    def _read(self) -> Settings | None:
        """The parsed settings, or `None` when the file does not exist."""
        target: Path = self._path.resolve()
        if not target.exists():
            return None
        try:
            data: object = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise self._invalid(target, str(error)) from error
        if not isinstance(data, dict):
            raise self._invalid(target, "the top level is not a JSON object")
        return data

    def _invalid(self, target: Path, reason: str) -> HooksSettingsInvalidError:
        return HooksSettingsInvalidError(
            f"{str(target)!r} is not valid Claude Code settings: {reason}.",
            {"path": str(target)},
            next_steps=[
                "Fix the file by hand (it must be a JSON object), or pass `--settings` with"
                " another file. commit-cli never overwrites it."
            ],
        )

    def _write(self, settings: Settings, *, existed: bool) -> str | None:
        """Back up (when the file exists) and atomically replace; return the backup path."""
        target: Path = self._path.resolve()
        backup: Path | None = None
        temporary: str | None = None
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            if existed:
                stamp: str = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                backup = target.with_name(f"{target.name}.bak-{stamp}")
                shutil.copy2(target, backup)
            descriptor, temporary = tempfile.mkstemp(
                dir=target.parent, prefix=f".{target.name}.", suffix=".tmp"
            )
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                stream.write(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
            if existed:
                shutil.copymode(target, temporary)
            Path(temporary).replace(target)
        except OSError as error:
            if temporary is not None:
                Path(temporary).unlink(missing_ok=True)
            raise HooksSettingsWriteFailedError(
                f"Cannot write {str(target)!r}: {error}",
                {"path": str(target)},
                next_steps=["Check permissions, or pass `--settings` with a writable file."],
            ) from error
        return str(backup) if backup is not None else None
