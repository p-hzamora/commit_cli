"""One simple command of a shell command line."""

import shlex

from commit_cli.utils import FrozenObject


class ShellSegment(FrozenObject):
    """The words of one command between shell separators (`&&`, `|`, `;`, newline).

    Attributes:
        tokens: The words after shell quoting is resolved.
    """

    tokens: tuple[str, ...]

    @classmethod
    def parse(cls, text: str) -> ShellSegment | None:
        """Split `text` into words.

        Args:
            text: One command, without separators.

        Returns:
            The segment, or `None` when the text is empty or cannot be parsed (unbalanced quote).
        """
        try:
            tokens: list[str] = shlex.split(text)
        except ValueError:
            return None
        return cls(tokens=tuple(tokens)) if tokens else None
