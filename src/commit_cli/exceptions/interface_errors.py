"""Errors raised by delivery adapters for invalid input."""

from .base import InterfaceException


class SkillGuideNotFoundError(InterfaceException):
    """`skills get` named a guide this version does not ship."""

    __error_code__ = "INTERFACE_001_SKILL_GUIDE_NOT_FOUND"


class CheckInputMissingError(InterfaceException):
    """`check` got neither a TITLE nor `--file`."""

    __error_code__ = "INTERFACE_010_CHECK_INPUT_MISSING"


class CheckInputConflictError(InterfaceException):
    """`check` got both a TITLE and `--file`."""

    __error_code__ = "INTERFACE_011_CHECK_INPUT_CONFLICT"


class MessageFileUnreadableError(InterfaceException):
    """The file given to `check --file` does not exist or cannot be read."""

    __error_code__ = "INTERFACE_012_MESSAGE_FILE_UNREADABLE"


class OutputPathInvalidError(InterfaceException):
    """`--output` names a directory or a file whose parent folder does not exist."""

    __error_code__ = "INTERFACE_020_OUTPUT_PATH_INVALID"
