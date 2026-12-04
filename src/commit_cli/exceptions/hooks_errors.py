"""Errors raised while installing or removing the agent hook in an agent's settings file."""

from .base import InfrastructureException


class HooksSettingsInvalidError(InfrastructureException):
    """The agent settings file is not a JSON object, so commit-cli will not rewrite it."""

    __error_code__ = "HOOKS_201_SETTINGS_INVALID"


class HooksSettingsWriteFailedError(InfrastructureException):
    """The agent settings file or its backup could not be written (permissions, disk)."""

    __error_code__ = "HOOKS_202_SETTINGS_WRITE_FAILED"
