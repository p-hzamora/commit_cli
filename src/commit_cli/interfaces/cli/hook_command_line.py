"""The command line an agent runs as its hook."""

import shlex
import shutil
import sys

HOOK_ARGS: str = "hook claude-code"


def claude_code_hook_command() -> str:
    """Build the hook command Claude Code will run.

    Returns:
        `<commit-cli on PATH> hook claude-code`, or `<python> -m commit_cli hook claude-code`
        when `commit-cli` is not on `PATH`; paths are shell-quoted.
    """
    executable: str | None = shutil.which("commit-cli")
    if executable is not None:
        return f"{shlex.quote(executable)} {HOOK_ARGS}"
    return f"{shlex.quote(sys.executable)} -m commit_cli {HOOK_ARGS}"
