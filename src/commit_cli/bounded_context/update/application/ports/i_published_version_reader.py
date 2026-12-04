"""Port: the version commit-cli publishes upstream."""

import abc

from commit_cli.bounded_context.update.application.dtos import PublishedVersionDTO


class IPublishedVersionReader(abc.ABC):
    """Reads the published version; failures come back as data, never as exceptions."""

    @abc.abstractmethod
    def read(self) -> PublishedVersionDTO:
        """Look up the published version.

        Returns:
            The version, or `version=None` with a reason when the network, the response or
            its contents failed.
        """
