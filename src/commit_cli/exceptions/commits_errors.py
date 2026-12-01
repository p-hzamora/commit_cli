"""Errors of the `commits` bounded context."""

from .base import DomainException, InfrastructureException


class CommitMessageRulesViolatedError(DomainException):
    """A commit message breaks at least one rule; `metadata.violations` lists them."""

    __error_code__ = "COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED"


class GitNotAvailableError(InfrastructureException):
    """The `git` executable could not be started."""

    __error_code__ = "COMMITS_201_GIT_NOT_AVAILABLE"


class NotAGitRepositoryError(InfrastructureException):
    """The working directory is not inside a git repository."""

    __error_code__ = "COMMITS_202_NOT_A_GIT_REPOSITORY"


class InvalidRevisionRangeError(InfrastructureException):
    """Git rejected the revision range."""

    __error_code__ = "COMMITS_203_INVALID_REVISION_RANGE"


class GitCommandFailedError(InfrastructureException):
    """A git command failed, timed out or returned output that cannot be read."""

    __error_code__ = "COMMITS_204_GIT_COMMAND_FAILED"
