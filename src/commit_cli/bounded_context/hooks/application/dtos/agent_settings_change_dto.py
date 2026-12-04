"""What installing or removing the hook does to an agent's settings."""

from commit_cli.utils import FrozenObject


class AgentSettingsChangeDTO(FrozenObject):
    """Outcome of one install or uninstall, planned or applied.

    Attributes:
        settings_path: The settings file concerned.
        status: `created`, `updated` or `unchanged` (install); `removed` or `absent` (uninstall).
        backup_path: The `.bak-<timestamp>` copy written; `None` when nothing was backed up.
    """

    settings_path: str
    status: str
    backup_path: str | None = None
