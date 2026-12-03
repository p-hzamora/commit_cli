"""Identifier of a commit-message rule."""

from enum import StrEnum


class RuleId(StrEnum):
    """One rule of the commit policy. Definition order is the order violations are reported in."""

    R1 = "R1"  # title matches the DevOps regex
    R2 = "R2"  # subject is not empty
    R3 = "R3"  # scope is lowercase letters or a ticket key
    R4 = "R4"  # title is one line; the body starts after a blank line
    R5 = "R5"  # no trailers
    R6 = "R6"  # type is one of the allowed types
    R7 = "R7"  # no banned trailer key at the start of any line after the title
