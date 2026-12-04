"""RawGitCommitPolicy: which command lines are a raw `git commit`."""

import pytest

from commit_cli.bounded_context.hooks.domain.policies import RawGitCommitPolicy

pytestmark = pytest.mark.unit

DENIED = [
    "git commit -m x",
    "git commit --amend",
    "git commit --amend --no-edit",
    "git -C repo commit -m x",
    "git -c user.name=x commit",
    "git --git-dir=.git commit",
    "git --git-dir .git commit",
    "/usr/bin/git commit",
    "git add . && git commit -m x",
    "git add .; git commit -m x",
    "false || git commit -m x",
    "echo hi | git commit -F -",
    "git status\ngit commit -m x",
    "COMMIT_CLI_HOOK=1 git commit -m x",
    "A=1 B=2 git commit",
    "sudo git commit",
    "env GIT_AUTHOR_NAME=x git commit",
    "env -u HOME git commit",
    "command git commit",
    "time git commit",
    "bash -c 'git commit -m x'",
    'sh -c "git commit"',
    "bash -lc 'git add . && git commit'",
    "eval git commit -m x",
    "if true; then git commit; fi",
    "(git commit -m x)",
    "git commit -m 'it is # fine'",
]
ALLOWED = [
    "",
    "   ",
    "ls -la",
    'echo "git commit"',
    "echo 'git commit' && ls",
    "grep 'git commit' file",
    'git log --grep="git commit"',
    "git commit-tree HEAD^{tree}",
    "git status",
    "git -C repo status",
    "commit-cli commit --plan p.json --yes",
    "uv run commit-cli commit --plan p.json",
    "# git commit",
    "ls # git commit",
    'echo "unbalanced git commit',
    "git",
    "git -C",
    "bash -c",
    "bash script.sh",
    "command -v git",
]


@pytest.mark.parametrize("command", DENIED)
def test_denied(command: str) -> None:
    assert RawGitCommitPolicy().is_raw_git_commit(command) is True


@pytest.mark.parametrize("command", ALLOWED)
def test_allowed(command: str) -> None:
    assert RawGitCommitPolicy().is_raw_git_commit(command) is False


def test_nesting_is_limited_to_one_level() -> None:
    assert RawGitCommitPolicy().is_raw_git_commit("bash -c \"bash -c 'git commit'\"") is False
