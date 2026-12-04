"""How the installed version compares with the published one."""

from enum import StrEnum


class UpdateVerdict(StrEnum):
    """Outcome of an update check."""

    UP_TO_DATE = "up_to_date"
    BEHIND = "behind"
    AHEAD = "ahead"
    UNKNOWN = "unknown"
