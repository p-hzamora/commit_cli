"""Where the hook records its own failures, since it must never print or fail."""

import os
import traceback
from datetime import datetime
from pathlib import Path


def hook_error_log_path() -> Path:
    """`$XDG_STATE_HOME/commit-cli/hook-errors.log` (default `~/.local/state`)."""
    state: Path = Path(os.environ.get("XDG_STATE_HOME") or "~/.local/state").expanduser()
    return state / "commit-cli" / "hook-errors.log"


def log_hook_error(error: BaseException) -> None:
    """Append one failure to the log; silent when the log itself cannot be written.

    Args:
        error: What the hook hit.
    """
    path: Path = hook_error_log_path()
    trace: str = "".join(traceback.format_exception(error))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(f"{datetime.now().isoformat(timespec='seconds')}\n{trace}\n")
    except OSError:
        return
