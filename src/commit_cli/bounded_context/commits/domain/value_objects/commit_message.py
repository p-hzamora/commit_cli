"""A commit message after git-style cleanup."""

from commit_cli.utils import FrozenObject

from ..commit_rules import SCISSORS_LINE


class CommitMessage(FrozenObject):
    """The text of a commit message once comments, scissors and trailing blanks are gone.

    Build it with `from_raw`; the constructor takes already normalised text.

    Attributes:
        text: Normalised message (LF line endings, no comment lines, no trailing blank lines).
    """

    text: str

    @classmethod
    def from_raw(cls, raw: str) -> CommitMessage:
        """Normalise a raw message the way git does before it stores a commit.

        Order: CRLF and CR become LF; everything from the scissors line on is cut; lines
        starting with `#` are dropped; trailing whitespace-only lines are stripped. Leading
        blank lines stay, so a message that starts blank has an empty title.

        Args:
            raw: The message as typed, read from a file, or read from git history.

        Returns:
            The normalised message.
        """
        lines: list[str] = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        for index, line in enumerate(lines):
            if line.rstrip() == SCISSORS_LINE:
                lines = lines[:index]
                break
        kept: list[str] = [line for line in lines if not line.startswith("#")]
        while kept and not kept[-1].strip():
            kept.pop()
        return cls(text="\n".join(kept))

    @staticmethod
    def compose(title: str, body: str | None) -> str:
        """Join a title and an optional body into the raw message to commit.

        Args:
            title: The composed title.
            body: Free text after the title; `None` or blank for none.

        Returns:
            `title` alone without a body, else `title`, a blank line and the stripped body.
        """
        if body is None or not body.strip():
            return title
        return f"{title}\n\n{body.strip()}"

    @property
    def lines(self) -> tuple[str, ...]:
        """Lines of the message; empty for an empty message."""
        return tuple(self.text.split("\n")) if self.text else ()

    @property
    def title(self) -> str:
        """First line, or an empty string for an empty message."""
        return self.lines[0] if self.lines else ""

    @property
    def is_empty(self) -> bool:
        """Whether nothing is left after normalisation."""
        return not self.text
