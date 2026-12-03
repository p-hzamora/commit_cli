"""The commit-message policy: rules R1 to R7."""

import re
from collections.abc import Sequence

from ..commit_rules import (
    ALLOWED_TYPES,
    DEVOPS_REGEX,
    EXPECTED_SHAPE,
    SCOPE_LOWERCASE,
    SCOPE_TICKET,
    TRAILER_KEYS,
)
from ..value_objects import CommitMessage, CommitTitle, RuleId, Violation

_BANNED_TRAILER_LINE: re.Pattern[str] = re.compile(
    r"\s*(?:" + "|".join(re.escape(key) for key in sorted(TRAILER_KEYS)) + r"):", re.IGNORECASE
)


class CommitMessagePolicy:
    """Decides which rules a message breaks. Pure: trailers arrive already parsed."""

    def evaluate(self, message: CommitMessage, trailers: Sequence[str]) -> tuple[Violation, ...]:
        """Run every rule and report every violation, in the order R1 to R7.

        Args:
            message: The normalised message.
            trailers: Trailer lines found in it by the trailer parser (empty when none).

        Returns:
            One violation per broken rule; empty when the message is compliant.
        """
        title: str = message.title
        parts: CommitTitle = CommitTitle.parse(title)
        checks: tuple[Violation | None, ...] = (
            self._r1(title),
            self._r2(parts),
            self._r3(parts),
            self._r4(message),
            self._r5(trailers),
            self._r6(parts),
            self._r7(message),
        )
        return tuple(violation for violation in checks if violation is not None)

    @staticmethod
    def _r1(title: str) -> Violation | None:
        if re.fullmatch(DEVOPS_REGEX, title):
            return None
        return Violation(
            rule=RuleId.R1,
            message=f"Title does not match the DevOps format: {title!r}.",
            hint=f"Write the title as `{EXPECTED_SHAPE}`.",
        )

    @staticmethod
    def _r2(parts: CommitTitle) -> Violation | None:
        if parts.subject is not None and parts.subject.strip():
            return None
        return Violation(
            rule=RuleId.R2,
            message="Subject is empty.",
            hint="Add a short description after `: `.",
        )

    @staticmethod
    def _r3(parts: CommitTitle) -> Violation | None:
        scope: str | None = parts.scope
        if scope is None or SCOPE_LOWERCASE.fullmatch(scope) or SCOPE_TICKET.fullmatch(scope):
            return None
        return Violation(
            rule=RuleId.R3,
            message=f"Scope {scope!r} is not lowercase letters or a ticket key.",
            hint="Use lowercase letters (`auth`) or a ticket key (`EVA-123`).",
        )

    @staticmethod
    def _r4(message: CommitMessage) -> Violation | None:
        lines: tuple[str, ...] = message.lines
        if len(lines) < 2 or not lines[1].strip():
            return None
        return Violation(
            rule=RuleId.R4,
            message="Line 2 is not empty: the title must be one line.",
            hint="Leave a blank line between the title and the body.",
        )

    @staticmethod
    def _r5(trailers: Sequence[str]) -> Violation | None:
        if not trailers:
            return None
        return Violation(
            rule=RuleId.R5,
            message="Message has trailers: " + "; ".join(trailers) + ".",
            hint="Remove these lines (Co-Authored-By, Signed-off-by, Closes, ...).",
        )

    @staticmethod
    def _r6(parts: CommitTitle) -> Violation | None:
        if parts.type_token in ALLOWED_TYPES:
            return None
        return Violation(
            rule=RuleId.R6,
            message=f"Type {parts.type_token!r} is not allowed.",
            hint="Use one of: " + ", ".join(ALLOWED_TYPES) + ".",
        )

    @staticmethod
    def _r7(message: CommitMessage) -> Violation | None:
        offending: list[str] = [
            line for line in message.lines[1:] if _BANNED_TRAILER_LINE.match(line)
        ]
        if not offending:
            return None
        return Violation(
            rule=RuleId.R7,
            message="Message has banned trailer lines: " + "; ".join(offending) + ".",
            hint="Remove the line; trailers are not allowed anywhere in the message.",
        )
