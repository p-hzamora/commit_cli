"""The result of an update check."""

from commit_cli.utils import FrozenObject


class UpdateCheckDTO(FrozenObject):
    """Installed versus published version.

    Attributes:
        installed: Version of the running commit-cli.
        published: Published version; `None` when it could not be read.
        verdict: `up_to_date`, `behind`, `ahead` or `unknown`.
        reason: Why the verdict is `unknown`; empty otherwise.
        next_steps: What to run to upgrade; only when `behind`.
        source: Where the published version was read from.
    """

    installed: str
    published: str | None
    verdict: str
    reason: str = ""
    next_steps: tuple[str, ...] = ()
    source: str
