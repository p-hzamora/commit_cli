"""Detects a raw `git commit` inside a shell command line (fails open on anything unclear)."""

import re
from pathlib import PurePosixPath

from commit_cli.bounded_context.hooks.domain.value_objects import GitInvocation, ShellSegment

_ASSIGNMENT: re.Pattern[str] = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_KEYWORDS: frozenset[str] = frozenset(
    {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "(", "time"}
)
_WRAPPERS: frozenset[str] = frozenset({"sudo", "env", "command", "exec", "nohup", "nice"})
_WRAPPER_OPTIONS_WITH_VALUE: frozenset[str] = frozenset({"-u", "-g", "-C", "-n", "-S"})
_SHELLS: frozenset[str] = frozenset({"sh", "bash", "zsh", "dash"})
_MAX_NESTING: int = 1


class RawGitCommitPolicy:
    """A command line is a raw commit when any of its commands runs `git commit`.

    Looks through `VAR=value` prefixes, `sudo`/`env`-style wrappers, `sh -c "..."` and `eval`.
    Quoted text (`echo "git commit"`), other subcommands (`git commit-tree`), `commit-cli commit`
    and unparseable input are not raw commits. Command substitution, aliases and scripts are
    out of reach by design.
    """

    def is_raw_git_commit(self, command: str) -> bool:
        """Decide whether `command` runs `git commit`, `--amend` included.

        Args:
            command: The shell command line an agent wants to run.

        Returns:
            `True` when some command in it runs `git commit`.
        """
        return self._contains(command, 0)

    def _contains(self, command: str, depth: int) -> bool:
        for text in self._split(command):
            segment: ShellSegment | None = ShellSegment.parse(text)
            if segment is not None and self._is_commit(self._strip(segment.tokens), depth):
                return True
        return False

    def _is_commit(self, tokens: tuple[str, ...], depth: int) -> bool:
        if not tokens:
            return False
        executable: str = PurePosixPath(tokens[0]).name
        if executable == "eval" and depth < _MAX_NESTING:
            return self._contains(" ".join(tokens[1:]), depth + 1)
        if executable in _SHELLS and depth < _MAX_NESTING:
            for index, token in enumerate(tokens[1:], start=1):
                if token.startswith("-") and not token.startswith("--") and "c" in token:
                    return index + 1 < len(tokens) and self._contains(tokens[index + 1], depth + 1)
            return False
        invocation: GitInvocation | None = GitInvocation.parse(tokens)
        return invocation is not None and invocation.is_commit

    def _strip(self, tokens: tuple[str, ...]) -> tuple[str, ...]:
        """Drop shell keywords, `VAR=value` prefixes and wrapper commands before the real one."""
        words: list[str] = list(tokens)
        words[0] = words[0].lstrip("({")
        words = [word for word in words if word]
        index: int = 0
        while index < len(words):
            word: str = words[index]
            if word in _KEYWORDS or _ASSIGNMENT.match(word):
                index += 1
            elif PurePosixPath(word).name in _WRAPPERS:
                index += 1
                while index < len(words) and words[index].startswith("-"):
                    index += 2 if words[index] in _WRAPPER_OPTIONS_WITH_VALUE else 1
            else:
                break
        return tuple(words[index:])

    def _split(self, command: str) -> list[str]:
        """Cut at `&& || | ; &` and newlines outside quotes; comments are dropped."""
        segments: list[str] = []
        buffer: list[str] = []
        quote: str | None = None
        index: int = 0
        size: int = len(command)
        while index < size:
            char: str = command[index]
            if quote is not None:
                buffer.append(char)
                if char == "\\" and quote == '"' and index + 1 < size:
                    buffer.append(command[index + 1])
                    index += 1
                elif char == quote:
                    quote = None
            elif char == "\\" and index + 1 < size:
                buffer.append(char + command[index + 1])
                index += 1
            elif char in "'\"":
                quote = char
                buffer.append(char)
            elif char == "#" and (not buffer or buffer[-1].isspace()):
                while index + 1 < size and command[index + 1] != "\n":
                    index += 1
            elif char in ";|&\n":
                segments.append("".join(buffer))
                buffer = []
                if char in "|&" and index + 1 < size and command[index + 1] == char:
                    index += 1
            else:
                buffer.append(char)
            index += 1
        segments.append("".join(buffer))
        return segments
