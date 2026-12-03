"""`commit-cli commit` output."""

from commit_cli.bounded_context.commits.application.dtos import CommitPlanExecutionDTO
from commit_cli.utils import FrozenObject

from .i_renderable_response import IRenderableResponse

SHORT_SHA_LENGTH: int = 7
DRY_RUN_MARK: str = "(dry-run)"


class ExecutedCommitResponse(FrozenObject):
    """One commit of the plan.

    Attributes:
        index: 1-based position in the plan.
        sha: Full hash of the new commit; `None` in a dry run.
        title: The commit title.
        message: The full commit message (title and body).
        files: Paths the commit contains.
    """

    index: int
    sha: str | None
    title: str
    message: str
    files: tuple[str, ...]

    def render(self) -> str:
        """`<short sha> <title>`, then the body lines indented when there is one."""
        head: str = f"{self.sha[:SHORT_SHA_LENGTH] if self.sha else DRY_RUN_MARK} {self.title}"
        body: list[str] = self.message.split("\n")[1:]
        return "\n".join([head, *(f"    {line}".rstrip() for line in body)])


class CommitExecutionResponse(IRenderableResponse):
    """`commit-cli commit`: the commits created, or previewed with `--dry-run`.

    Attributes:
        dry_run: `True` when nothing was written.
        commits: The commits in plan order.
    """

    dry_run: bool
    commits: tuple[ExecutedCommitResponse, ...]

    @classmethod
    def from_dto(cls, dto: CommitPlanExecutionDTO) -> CommitExecutionResponse:
        """Build the response from the handler's result."""
        return cls.model_validate(dto)

    def render(self) -> str:
        return "\n".join(commit.render() for commit in self.commits)
