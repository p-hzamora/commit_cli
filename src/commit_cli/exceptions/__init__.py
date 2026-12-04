"""Application-wide exception hierarchy and exit codes."""

from .base import (
    AppException,
    ApplicationException,
    DomainException,
    InfrastructureException,
    InterfaceException,
)
from .commits_errors import (
    CommitFailedError,
    CommitMessageRulesViolatedError,
    GitCommandFailedError,
    GitNotAvailableError,
    InvalidRevisionRangeError,
    InvalidScopeError,
    InvalidStagedPathError,
    NotAGitRepositoryError,
    NothingStagedError,
    OutputFileWriteError,
    PlanDoesNotMatchStagedError,
    PlanPathInMultipleGroupsError,
    PlanTitlesInvalidError,
    StoredMessageChangedError,
    UnsupportedStagedChangeError,
)
from .exit_code_enum import ExitCodeEnum
from .hooks_errors import HooksSettingsInvalidError, HooksSettingsWriteFailedError
from .interface_errors import (
    CheckInputConflictError,
    CheckInputMissingError,
    ConfirmationRequiredError,
    MessageFileUnreadableError,
    OutputPathInvalidError,
    PlanFileInvalidError,
    PlanFileUnreadableError,
)
from .skills_errors import SkillGuideNotFoundError, SkillPathIsLinkError, SkillWriteFailedError

__all__ = [
    "AppException",
    "ApplicationException",
    "CheckInputConflictError",
    "CheckInputMissingError",
    "CommitFailedError",
    "CommitMessageRulesViolatedError",
    "ConfirmationRequiredError",
    "DomainException",
    "ExitCodeEnum",
    "GitCommandFailedError",
    "GitNotAvailableError",
    "HooksSettingsInvalidError",
    "HooksSettingsWriteFailedError",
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
    "PlanDoesNotMatchStagedError",
    "PlanFileInvalidError",
    "PlanFileUnreadableError",
    "PlanPathInMultipleGroupsError",
    "PlanTitlesInvalidError",
    "StoredMessageChangedError",
    "SkillGuideNotFoundError",
    "SkillPathIsLinkError",
    "SkillWriteFailedError",
    "UnsupportedStagedChangeError",
]
