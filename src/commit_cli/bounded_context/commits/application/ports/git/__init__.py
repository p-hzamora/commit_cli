"""Ports to git."""

from .i_commit_writer import ICommitWriter
from .i_staged_changes_reader import IStagedChangesReader

__all__ = ["ICommitWriter", "IStagedChangesReader"]
