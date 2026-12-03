"""What happened to one skill stub."""

from commit_cli.utils import FrozenObject


class SkillInstallDTO(FrozenObject):
    """Outcome for one skill stub.

    Attributes:
        name: Skill name (its folder under the skills directory).
        path: The `SKILL.md` written or removed.
        status: `created`, `updated` or `unchanged` (install); `removed` or `absent` (uninstall).
            Both report a retired stub they delete as `removed`.
    """

    name: str
    path: str
    status: str
