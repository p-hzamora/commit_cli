"""A file inside a proposed commit."""

from commit_cli.utils import FrozenObject


class CommitFileDTO(FrozenObject):
    """One staged file.

    Attributes:
        path: POSIX path relative to the repository root (the new path for renames).
        status: `added`, `modified`, `deleted` or `renamed`.
    """

    path: str
    status: str
