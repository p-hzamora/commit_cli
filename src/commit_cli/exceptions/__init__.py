"""Application-wide exception hierarchy and exit codes."""

from .base import (
    AppException,
    ApplicationException,
    DomainException,
    InfrastructureException,
    InterfaceException,
)
from .commits_errors import (
    CommitMessageRulesViolatedError,
    GitCommandFailedError,
    GitNotAvailableError,
    GitUnavailableError,
    InvalidRevisionRangeError,
    InvalidScopeError,
    InvalidStagedPathError,
    NotAGitRepositoryError,
    NothingStagedError,
    OutputFileWriteError,
    StagingGitCommandFailedError,
    StagingNotAGitRepositoryError,
    UnsupportedStagedChangeError,
)
from .exit_code_enum import ExitCodeEnum
from .interface_errors import (
    CheckInputConflictError,
    CheckInputMissingError,
    MessageFileUnreadableError,
    OutputPathInvalidError,
    SkillGuideNotFoundError,
)

__all__ = [
    "AppException",
    "ApplicationException",
    "CheckInputConflictError",
    "CheckInputMissingError",
    "CommitMessageRulesViolatedError",
    "DomainException",
    "ExitCodeEnum",
    "GitCommandFailedError",
    "GitNotAvailableError",
    "GitUnavailableError",
    "InfrastructureException",
    "InterfaceException",
    "InvalidRevisionRangeError",
    "InvalidScopeError",
    "InvalidStagedPathError",
    "MessageFileUnreadableError",
    "NotAGitRepositoryError",
    "NothingStagedError",
    "OutputFileWriteError",
    "OutputPathInvalidError",
    "SkillGuideNotFoundError",
    "StagingGitCommandFailedError",
    "StagingNotAGitRepositoryError",
    "UnsupportedStagedChangeError",
]
