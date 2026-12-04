"""`commit-cli hook install|uninstall` output."""

from .i_renderable_response import IRenderableResponse


class AgentHooksResponse(IRenderableResponse):
    """What installing or removing an agent's hook does (or would do) to its settings.

    Attributes:
        agent: The agent, e.g. `claude-code`.
        action: `install` or `uninstall`.
        status: `created`, `updated` or `unchanged` (install); `removed` or `absent` (uninstall).
        settings_path: The settings file concerned.
        command: The hook command line (install only; empty when uninstalling).
        preview: `True` when nothing was written because `--yes` was not given.
        backup_path: The `.bak-<timestamp>` copy written, if any.
    """

    agent: str
    action: str
    status: str
    settings_path: str
    command: str = ""
    preview: bool
    backup_path: str | None = None

    def render(self) -> str:
        verb: str = "would be" if self.preview else "is"
        lines: list[str] = [f"{self.agent} {self.action}: {self.status} ({self.settings_path})"]
        if self.command:
            lines.append(f"  command: {self.command}")
        if self.backup_path:
            lines.append(f"  backup: {self.backup_path}")
        if self.preview:
            lines.append(f"  nothing written ({verb} the result); add `--yes` to apply.")
        return "\n".join(lines)
