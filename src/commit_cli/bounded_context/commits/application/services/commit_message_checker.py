"""Check one raw message against the policy."""

from ...domain import CommitMessage, CommitMessagePolicy, Violation
from ..dtos import CommitMessageCheckDTO, ViolationDTO
from ..ports import ITrailerParser


class CommitMessageChecker:
    """Normalises a message, finds its trailers and applies the policy.

    Args:
        trailer_parser: Port that finds trailers with git's own parser.
    """

    def __init__(self, trailer_parser: ITrailerParser) -> None:
        self._trailer_parser: ITrailerParser = trailer_parser
        self._policy: CommitMessagePolicy = CommitMessagePolicy()

    def check(self, raw: str) -> CommitMessageCheckDTO:
        """Check a raw message.

        Args:
            raw: The message as typed, read from a file or from history.

        Returns:
            The title and every violation found.
        """
        message: CommitMessage = CommitMessage.from_raw(raw)
        trailers: tuple[str, ...] = (
            () if message.is_empty else self._trailer_parser.parse(message.text)
        )
        violations: tuple[Violation, ...] = self._policy.evaluate(message, trailers)
        return CommitMessageCheckDTO(
            title=message.title,
            violations=tuple(
                ViolationDTO(rule=str(item.rule), message=item.message, hint=item.hint)
                for item in violations
            ),
        )
