"""Port to the changes staged in a repository."""

import abc

from commit_cli.bounded_context.commits.domain.value_objects import StagedFile


class IStagedChangesReader(abc.ABC):
    """Reads what is in the git index."""

    @abc.abstractmethod
    async def read_staged(self) -> tuple[StagedFile, ...]:
        """The staged files (added, modified, deleted or renamed; renames carry `previous_path`).

        Raises:
            GitNotAvailableError: git cannot be started.
            NotAGitRepositoryError: The working directory is not in a repository.
            GitCommandFailedError: git failed reading the index.
            UnsupportedStagedChangeError: An entry has a status the planner does not handle.
        """
        ...
