"""What a file is for."""

from enum import StrEnum


class FileKind(StrEnum):
    """Classification of a staged file."""

    TEST = "test"
    DOCS = "docs"
    CONFIG = "config"
    CODE = "code"
