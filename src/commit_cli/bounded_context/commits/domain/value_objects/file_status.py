"""How a staged file changed."""

from enum import StrEnum


class FileStatus(StrEnum):
    """Change of a file in the index."""

    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    RENAMED = "renamed"
