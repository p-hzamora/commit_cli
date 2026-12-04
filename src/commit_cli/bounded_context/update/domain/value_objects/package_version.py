"""A package version: the PEP 440 subset commit-cli releases use."""

import re
from functools import total_ordering

from commit_cli.utils import FrozenObject

_PATTERN: re.Pattern[str] = re.compile(
    r"^v?(?P<release>\d+(?:\.\d+)*)"
    r"(?:(?P<pre_kind>a|b|rc)(?P<pre_number>\d+))?"
    r"(?:\.post(?P<post>\d+))?"
    r"(?:\.dev(?P<dev>\d+))?"
    r"(?:\+(?P<local>[0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*))?$"
)
_PRE_RANK: dict[str, int] = {"a": 0, "b": 1, "rc": 2}
_UNKNOWN_LOCAL: str = "unknown"


@total_ordering
class PackageVersion(FrozenObject):
    """A parsed version, ordered dev < pre-release < final < post-release.

    The release part is stored without trailing zeros, so `0.2` equals `0.2.0`. The local
    segment (`+abc`) is dropped: it never affects ordering.

    Attributes:
        release: Numeric release segments, trailing zeros removed.
        pre: Pre-release `(kind, number)` with kind `a`, `b` or `rc`, or `None`.
        post: Post-release number, or `None`.
        dev: Development-release number, or `None`.
    """

    release: tuple[int, ...]
    pre: tuple[str, int] | None = None
    post: int | None = None
    dev: int | None = None

    @classmethod
    def parse(cls, text: str) -> PackageVersion | None:
        """Read a version.

        Args:
            text: e.g. `0.2.0`, `v1.0rc1`, `1.2.post1.dev3+local`.

        Returns:
            The version, or `None` when the text is outside the subset or is the
            `0.0.0+unknown` fallback of an uninstalled source tree.
        """
        match: re.Match[str] | None = _PATTERN.match(text.strip())
        if match is None or match["local"] == _UNKNOWN_LOCAL:
            return None
        release: list[int] = [int(part) for part in match["release"].split(".")]
        while len(release) > 1 and release[-1] == 0:
            release.pop()
        pre: tuple[str, int] | None = (
            (match["pre_kind"], int(match["pre_number"])) if match["pre_kind"] else None
        )
        return cls(
            release=tuple(release),
            pre=pre,
            post=int(match["post"]) if match["post"] is not None else None,
            dev=int(match["dev"]) if match["dev"] is not None else None,
        )

    def _key(self) -> tuple[tuple[int, ...], tuple[int, int], int, tuple[int, int]]:
        pre_key: tuple[int, int]
        if self.pre is not None:
            pre_key = (_PRE_RANK[self.pre[0]], self.pre[1])
        elif self.post is None and self.dev is not None:
            pre_key = (-1, 0)  # 1.0.dev1 sorts before 1.0a1
        else:
            pre_key = (3, 0)
        dev_key: tuple[int, int] = (1, 0) if self.dev is None else (0, self.dev)
        return (self.release, pre_key, -1 if self.post is None else self.post, dev_key)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, PackageVersion):
            return NotImplemented
        return self._key() < other._key()
