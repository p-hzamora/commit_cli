"""Scope of a commit title."""

import re

from pydantic import field_validator

from commit_cli.exceptions import InvalidScopeError
from commit_cli.utils import FrozenObject

_PATTERN: re.Pattern[str] = re.compile(r"[a-z]{2,}")


class Scope(FrozenObject):
    """At least two lowercase letters, nothing else (the DevOps title regex).

    Attributes:
        value: The scope.
    """

    value: str

    @field_validator("value")
    @classmethod
    def _valid(cls, value: str) -> str:
        if not _PATTERN.fullmatch(value):
            raise InvalidScopeError(
                f"Invalid scope {value!r}.",
                {"scope": value},
                next_steps=["Use two or more lowercase letters a-z."],
            )
        return value

    def __str__(self) -> str:
        return self.value
