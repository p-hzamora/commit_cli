"""Interfaces the application needs from the outside world."""

from .i_commit_history_reader import ICommitHistoryReader
from .i_trailer_parser import ITrailerParser

__all__ = ["ICommitHistoryReader", "ITrailerParser"]
