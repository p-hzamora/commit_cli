"""Port that creates commits."""

import abc
from collections.abc import Sequence


class ICommitWriter(abc.ABC):
    """Creates one commit from part of the index."""

    @abc.abstractmethod
    async def commit_group(
        self, *, paths: Sequence[str], removed_paths: Sequence[str], message: str
    ) -> str:
        """Commit only `paths`, leaving every other staged change staged.

        Hooks run. Afterwards the index of the committed paths matches the new `HEAD` and
        the working tree is untouched.

        Args:
            paths: Paths to commit, as staged now.
            removed_paths: Paths that disappear in this commit (deletions, old rename paths).
            message: The full commit message (title and optional body).

        Returns:
            Full sha of the new commit.

        Raises:
            CommitFailedError: A git step or a hook failed.
            GitNotAvailableError: git cannot be started.
        """
        ...
