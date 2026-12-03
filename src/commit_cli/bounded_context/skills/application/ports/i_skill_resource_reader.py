"""Port: read the guides and skill stubs this version ships."""

import abc


class ISkillResourceReader(abc.ABC):
    """Reads the packaged skill resources."""

    @abc.abstractmethod
    def read_guides(self) -> dict[str, str]:
        """Return the guides.

        Returns:
            Markdown content by guide name.
        """

    @abc.abstractmethod
    def read_stubs(self) -> dict[str, str]:
        """Return the skill stubs.

        Returns:
            `SKILL.md` content by skill name.
        """
