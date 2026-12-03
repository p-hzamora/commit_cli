"""Constants of the commit policy. The DevOps regex is team-mandated: never loosen it."""

import re

DEVOPS_REGEX: str = (
    r"(build|chore|docs|feat|fix|perf|refactor|style|test|update)"
    r"(\(([a-zA-Z]+|([A-Z][A-Z]{1,32}-\d+))\))?: .*(.*\n*)*"
)
ALLOWED_TYPES: tuple[str, ...] = (
    "build",
    "chore",
    "docs",
    "feat",
    "fix",
    "perf",
    "refactor",
    "style",
    "test",
    "update",
)
SCOPE_LOWERCASE: re.Pattern[str] = re.compile(r"[a-z]+")
SCOPE_TICKET: re.Pattern[str] = re.compile(r"[A-Z][A-Z]{1,32}-\d+")
SCISSORS_LINE: str = "# ------------------------ >8 ------------------------"
EXPECTED_SHAPE: str = "type(scope): subject"
TRAILER_KEYS: frozenset[str] = frozenset(
    {
        "Co-Authored-By",
        "Signed-off-by",
        "Reviewed-by",
        "Acked-by",
        "Tested-by",
        "Reported-by",
        "Suggested-by",
        "Helped-by",
        "Closes",
        "Fixes",
        "Resolves",
        "Refs",
        "Change-Id",
    }
)
