"""A file in the git index."""

from pydantic import field_validator

from commit_cli.exceptions import InvalidStagedPathError
from commit_cli.utils import FrozenObject

from .file_status import FileStatus


class StagedFile(FrozenObject):
    """One staged change.

    Attributes:
        path: POSIX path relative to the repository root (the new path for renames).
        status: How the file changed.
    """

    path: str
    status: FileStatus

    @field_validator("path")
    @classmethod
    def _valid(cls, value: str) -> str:
        if not value.strip():
            raise InvalidStagedPathError(
                "A staged file path is blank.",
                {"path": value},
                next_steps=["Report this: git returned an empty path."],
            )
        return value
