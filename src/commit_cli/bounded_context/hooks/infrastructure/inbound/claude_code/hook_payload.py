"""Claude Code's PreToolUse payload, read tolerantly."""

import json

from pydantic import ValidationError

from commit_cli.utils import FrozenObject


class ClaudeCodeToolInput(FrozenObject):
    """The `tool_input` of a tool call (unknown fields are ignored).

    Attributes:
        command: The shell command of a Bash call.
    """

    command: str | None = None


class ClaudeCodeHookPayload(FrozenObject):
    """What Claude Code writes on a hook's stdin (unknown fields are ignored).

    Attributes:
        hook_event_name: The event, e.g. `PreToolUse`.
        tool_name: The tool about to run, e.g. `Bash`.
        tool_input: The tool's arguments.
    """

    hook_event_name: str | None = None
    tool_name: str | None = None
    tool_input: ClaudeCodeToolInput = ClaudeCodeToolInput()

    @classmethod
    def parse(cls, raw: str) -> ClaudeCodeHookPayload | None:
        """Parse stdin.

        Args:
            raw: The stdin text.

        Returns:
            The payload, or `None` when it is not a JSON object of the expected shape.
        """
        try:
            data: object = json.loads(raw)
        except ValueError:
            return None
        if not isinstance(data, dict):
            return None
        try:
            return cls.model_validate(data)
        except ValidationError:
            return None
