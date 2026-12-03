"""Errors raised while serving guides and installing or removing the agent skill stub."""

from .base import ApplicationException, InfrastructureException
from .exit_code_enum import ExitCodeEnum


class SkillGuideNotFoundError(ApplicationException):
    """`skills get` named a guide this version does not ship."""

    __error_code__ = (
        "INTERFACE_001_SKILL_GUIDE_NOT_FOUND"  # stable public code, kept from before the move
    )
    __exit_code__ = ExitCodeEnum.USAGE


class SkillPathIsLinkError(InfrastructureException):
    """The skill folder or its `SKILL.md` is a symbolic link, so writing would change its target."""

    __error_code__ = "SKILLS_201_SKILL_PATH_IS_LINK"


class SkillWriteFailedError(InfrastructureException):
    """The skill stub could not be written or removed (permissions, disk)."""

    __error_code__ = "SKILLS_202_SKILL_WRITE_FAILED"
