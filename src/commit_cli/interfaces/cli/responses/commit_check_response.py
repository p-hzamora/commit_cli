"""`commit-cli check` output."""

from commit_cli.utils import FrozenObject

from .i_renderable_response import IRenderableResponse


class ViolationResponse(FrozenObject):
    """One broken rule.

    Attributes:
        rule: Rule id (`R1`..`R6`).
        message: What is wrong.
        hint: How to fix it.
    """

    rule: str
    message: str
    hint: str

    def render(self) -> str:
        """One line for people."""
        return f"  {self.rule}: {self.message} (hint: {self.hint})"


class CommitCheckResponse(IRenderableResponse):
    """`commit-cli check` when the message follows every rule.

    Attributes:
        title: Title that was checked.
        violations: Always empty here; a violation is reported as an error instead.
    """

    title: str
    violations: tuple[ViolationResponse, ...] = ()

    def render(self) -> str:
        return f"ok: {self.title}"
