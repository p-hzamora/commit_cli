"""A commit as read from history."""

from commit_cli.utils import FrozenObject


class RawCommitDTO(FrozenObject):
    """A commit hash and its full, unnormalised message.

    Attributes:
        sha: Full commit hash.
        message: The message exactly as stored.
    """

    sha: str
    message: str
