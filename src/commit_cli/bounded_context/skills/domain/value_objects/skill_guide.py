"""A packaged guide: its name and Markdown content."""

from commit_cli.utils import FrozenObject


class SkillGuide(FrozenObject):
    """One packaged guide.

    Attributes:
        name: Guide name, e.g. `commit-cli`.
        content: Full Markdown of the guide.
    """

    name: str
    content: str

    @property
    def title(self) -> str:
        """Text of the first Markdown heading, or an empty string when there is none."""
        return next(
            (
                line.lstrip("# ").strip()
                for line in self.content.splitlines()
                if line.startswith("#")
            ),
            "",
        )
