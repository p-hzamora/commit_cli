"""Errors of the `commits` bounded context. Codes: 0xx domain, 1xx application, 2xx infrastructure."""

from .base import ApplicationException, DomainException, InfrastructureException


class CommitMessageRulesViolatedError(DomainException):
    """A commit message breaks at least one rule; `metadata.violations` lists them."""

    __error_code__ = "COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED"


class InvalidScopeError(DomainException):
    """A commit scope is not made of at least two lowercase letters."""

    __error_code__ = "COMMITS_030_INVALID_SCOPE"


class InvalidStagedPathError(DomainException):
    """A staged file path is blank."""

    __error_code__ = "COMMITS_031_INVALID_STAGED_PATH"


class PlanTitlesInvalidError(DomainException):
    """At least one planned commit title breaks a rule; `metadata.commits` lists them."""

    __error_code__ = "COMMITS_060_PLAN_TITLES_INVALID"


class NothingStagedError(ApplicationException):
    """The index holds no staged change to plan."""

    __error_code__ = "COMMITS_130_NOTHING_STAGED"


class PlanDoesNotMatchStagedError(ApplicationException):
    """The plan's files and the staged files differ; `metadata.missing` and `metadata.extra`."""

    __error_code__ = "COMMITS_160_PLAN_DOES_NOT_MATCH_STAGED"


class PlanPathInMultipleGroupsError(ApplicationException):
    """A path appears more than once in the plan; `metadata.duplicated` lists them."""

    __error_code__ = "COMMITS_161_PLAN_PATH_IN_MULTIPLE_GROUPS"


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


class UnsupportedStagedChangeError(InfrastructureException):
    """A staged entry has a status commit-cli does not plan (unmerged, unknown, broken pairing)."""

    __error_code__ = "COMMITS_233_UNSUPPORTED_STAGED_CHANGE"


class OutputFileWriteError(InfrastructureException):
    """The `--output` file could not be written."""

    __error_code__ = "COMMITS_234_OUTPUT_FILE_WRITE_FAILED"


class CommitFailedError(InfrastructureException):
    """Creating a commit failed (a git step or a hook); earlier commits of the plan stay."""

    __error_code__ = "COMMITS_260_COMMIT_FAILED"


class StoredMessageChangedError(InfrastructureException):
    """A commit's stored message breaks the rules (a hook changed it); later groups stay staged."""

    __error_code__ = "COMMITS_261_STORED_MESSAGE_CHANGED"
