"""How a plan's paths relate to the staged paths."""

from commit_cli.utils import FrozenObject


class PlanCoverage(FrozenObject):
    """The differences between a plan and the index.

    Attributes:
        missing: Staged paths no group lists.
        extra: Planned paths that are not staged.
        duplicated: Paths listed more than once.
    """

    missing: tuple[str, ...]
    extra: tuple[str, ...]
    duplicated: tuple[str, ...]
