"""What the published-version lookup found."""

from commit_cli.utils import FrozenObject


class PublishedVersionDTO(FrozenObject):
    """The published version, or why it could not be read.

    Attributes:
        version: The published version text; `None` when the lookup failed.
        source: Where it was read from.
        reason: Why `version` is `None`; empty otherwise.
    """

    version: str | None
    source: str
    reason: str = ""
