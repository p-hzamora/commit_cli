"""Adapters over the `git` executable: the only code that starts a subprocess."""

from .git_commit_history_reader_adapter import GitCommitHistoryReaderAdapter
from .git_commit_writer_adapter import GitCommitWriterAdapter
from .git_runner import GitResult, GitRunner
from .git_staged_changes_reader_adapter import GitStagedChangesReaderAdapter
from .git_trailer_parser_adapter import GitTrailerParserAdapter

__all__ = [
    "GitCommitWriterAdapter",
    "GitCommitHistoryReaderAdapter",
    "GitResult",
    "GitRunner",
    "GitStagedChangesReaderAdapter",
    "GitTrailerParserAdapter",
]
