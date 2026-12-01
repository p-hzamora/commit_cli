"""Port: read commits from history."""

import abc

from ..dtos import RawCommitDTO


class ICommitHistoryReader(abc.ABC):
    """Reads the non-merge commits of a revision range."""

    @abc.abstractmethod
    def read(self, rev_range: str) -> tuple[RawCommitDTO, ...]:
        """Return the non-merge commits of a range.

        Args:
            rev_range: A revision range such as `origin/main..HEAD`.

        Returns:
            The commits with their full messages; empty when the range selects none.
        """
