"""Rules for spotting a raw `git commit`, free of any agent, process or file."""

from .policies import RawGitCommitPolicy
from .value_objects import GitInvocation, ShellSegment

__all__ = ["GitInvocation", "RawGitCommitPolicy", "ShellSegment"]
