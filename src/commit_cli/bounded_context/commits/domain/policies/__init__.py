"""Stateless policies that decide whether a commit message follows the rules."""

from .commit_message_policy import CommitMessagePolicy

__all__ = ["CommitMessagePolicy"]
