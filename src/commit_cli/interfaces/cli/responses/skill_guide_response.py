"""`commit-cli skills` output."""

from .i_renderable_response import IRenderableResponse


class SkillGuideResponse(IRenderableResponse):
    """`commit-cli skills get`: one packaged guide (also an entry of the listing).

    Attributes:
        name: Guide name (what `skills get` takes).
        title: First heading of the guide.
        content: Full Markdown (empty in listings).
    """

    name: str
    title: str
    content: str = ""

    def render(self) -> str:
        return self.content


class SkillGuideListResponse(IRenderableResponse):
    """`commit-cli skills list`: every packaged guide.

    Attributes:
        guides: The guides, by name.
    """

    guides: tuple[SkillGuideResponse, ...]

    def render(self) -> str:
        return "\n".join(f"{guide.name}  {guide.title}" for guide in self.guides)


class SkillInstallResponse(IRenderableResponse):
    """`commit-cli skills install|uninstall`: what happened to one agent skill stub.

    Attributes:
        name: Skill name (its folder under the skills directory).
        path: The `SKILL.md` written or removed.
        status: `created`, `updated` or `unchanged` (install); `removed` or `absent` (uninstall).
    """

    name: str
    path: str
    status: str

    def render(self) -> str:
        return f"{self.name}  {self.status}  {self.path}"


class SkillInstallListResponse(IRenderableResponse):
    """`commit-cli skills install|uninstall`: every skill stub this version ships.

    Attributes:
        skills: One entry per skill.
    """

    skills: tuple[SkillInstallResponse, ...]

    def render(self) -> str:
        return "\n".join(skill.render() for skill in self.skills)
