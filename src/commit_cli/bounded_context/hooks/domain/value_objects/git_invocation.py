"""A `git` call: its subcommand once global options are skipped."""

import re
from pathlib import PurePosixPath

from commit_cli.utils import FrozenObject

_GLOBAL_OPTIONS_WITH_VALUE: frozenset[str] = frozenset(
    {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}
)
_NOT_A_NAME: re.Pattern[str] = re.compile(r"^-")


class GitInvocation(FrozenObject):
    """What a command that runs `git` asks it to do.

    Attributes:
        subcommand: First non-option word after `git` (`commit`, `log`), `None` when absent.
    """

    subcommand: str | None

    @classmethod
    def parse(cls, tokens: tuple[str, ...]) -> GitInvocation | None:
        """Read `git [global options] <subcommand> ...`.

        Args:
            tokens: The words of one command, wrappers already removed.

        Returns:
            The invocation, or `None` when the executable is not `git`.
        """
        if not tokens or PurePosixPath(tokens[0]).name != "git":
            return None
        index: int = 1
        while index < len(tokens):
            token: str = tokens[index]
            if token in _GLOBAL_OPTIONS_WITH_VALUE:
                index += 2
            elif _NOT_A_NAME.match(token):
                index += 1
            else:
                return cls(subcommand=token)
        return cls(subcommand=None)

    @property
    def is_commit(self) -> bool:
        """Whether this creates a commit (`git commit`, not `git commit-tree`)."""
        return self.subcommand == "commit"
