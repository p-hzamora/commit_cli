"""Interfaces the application needs from the outside world."""

from .i_skill_resource_reader import ISkillResourceReader
from .i_skill_target_filesystem import ISkillTargetFilesystem

__all__ = ["ISkillResourceReader", "ISkillTargetFilesystem"]
