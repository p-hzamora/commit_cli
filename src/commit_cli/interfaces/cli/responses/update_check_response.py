"""`commit-cli update check` output."""

from .i_renderable_response import IRenderableResponse


class UpdateCheckResponse(IRenderableResponse):
    """Installed versus published version.

    Attributes:
        installed: Version of the running commit-cli.
        published: Published version; `None` when it could not be read.
        verdict: `up_to_date`, `behind`, `ahead` or `unknown`.
        reason: Why the verdict is `unknown`; empty otherwise.
        next_steps: Upgrade steps; only when `behind`.
        source: Where the published version was read from.
    """

    installed: str
    published: str | None
    verdict: str
    reason: str = ""
    next_steps: tuple[str, ...] = ()
    source: str

    def render(self) -> str:
        lines: list[str]
        match self.verdict:
            case "up_to_date":
                lines = [f"commit-cli {self.installed} is up to date."]
            case "behind":
                lines = [
                    f"commit-cli {self.installed} is behind the published {self.published}.",
                    *(f"  next: {step}" for step in self.next_steps),
                ]
            case "ahead":
                lines = [f"commit-cli {self.installed} is ahead of the published {self.published}."]
            case _:
                lines = [
                    f"commit-cli {self.installed}: could not check for updates ({self.reason})."
                ]
        return "\n".join(lines)
