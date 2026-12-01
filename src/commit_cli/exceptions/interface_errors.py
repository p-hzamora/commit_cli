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


class PlanFileUnreadableError(InterfaceException):
    """The file given to `commit --plan` does not exist or cannot be read."""

    __error_code__ = "INTERFACE_030_PLAN_FILE_UNREADABLE"


class PlanFileInvalidError(InterfaceException):
    """The `commit --plan` file is not valid JSON, does not match the plan schema, or has an unsupported `schema_version`."""

    __error_code__ = "INTERFACE_031_PLAN_FILE_INVALID"


class ConfirmationRequiredError(InterfaceException):
    """`commit` needs `--yes` because it cannot ask a person (no terminal, or `--json`)."""

    __error_code__ = "INTERFACE_032_CONFIRMATION_REQUIRED"
