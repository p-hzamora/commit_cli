"""A packaged guide as the outer layers see it."""

from commit_cli.utils import FrozenObject


class SkillGuideDTO(FrozenObject):
    """One packaged guide.

    Attributes:
        name: Guide name (what `get` takes).
        title: First heading of the guide.
        content: Full Markdown (empty in listings).
    """

    name: str
    title: str
    content: str = ""
