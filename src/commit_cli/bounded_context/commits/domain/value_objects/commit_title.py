"""The parts of a commit title, parsed leniently."""

import re

from commit_cli.utils import FrozenObject

_HEAD: re.Pattern[str] = re.compile(r"(?P<type>[^(:\s]*)(?:\((?P<scope>[^)]*)\))?")
_SUBJECT_SEPARATOR: str = ": "


class CommitTitle(FrozenObject):
    """A title split into type, scope and subject. Parsing never fails.

    Attributes:
        type_token: Leading token before the first `(`, `:` or whitespace (may be empty).
        scope: Text inside the parentheses after the type, or `None` when there are none.
        subject: Text after the first `": "`, or `None` when the title has no `": "`.
    """

    type_token: str
    scope: str | None
    subject: str | None

    @staticmethod
    def compose(type_token: str | None, scope: str | None, subject: str) -> str:
        """Join the parts into `type(scope): subject` or `type: subject`.

        A missing type becomes an empty token, so the rules (R1, R6) report it.

        Args:
            type_token: The commit type, or `None` when it was never chosen.
            scope: The scope, or `None` / empty for none.
            subject: The description after `": "`.

        Returns:
            The title, not yet judged.
        """
        head: str = type_token or ""
        if scope:
            head += f"({scope})"
        return f"{head}{_SUBJECT_SEPARATOR}{subject}"

    @classmethod
    def parse(cls, title: str) -> CommitTitle:
        """Split a title without judging it.

        Args:
            title: First line of a commit message.

        Returns:
            The parts that could be found; missing ones are empty or `None`.
        """
        head: re.Match[str] | None = _HEAD.match(title)
        type_token: str = head["type"] if head else ""
        scope: str | None = head["scope"] if head else None
        _, separator, subject = title.partition(_SUBJECT_SEPARATOR)
        return cls(type_token=type_token, scope=scope, subject=subject if separator else None)
