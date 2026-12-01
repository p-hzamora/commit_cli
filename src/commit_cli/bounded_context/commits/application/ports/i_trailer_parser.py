"""Port: find trailers in a commit message."""

import abc


class ITrailerParser(abc.ABC):
    """Finds the trailer lines (`Key: value` block at the end) of a message."""

    @abc.abstractmethod
    def parse(self, message: str) -> tuple[str, ...]:
        """Return the trailers of a message.

        Args:
            message: Normalised, non-empty commit message.

        Returns:
            One entry per trailer line; empty when the message has none.
        """
