"""`commit-cli plan` output (also the contract of the `--output` file)."""

from commit_cli.bounded_context.commits.application.dtos import CommitPlanDTO
from commit_cli.utils import FrozenObject

from .i_renderable_response import IRenderableResponse

SCHEMA_VERSION: int = 1


class PlannedFileResponse(FrozenObject):
    """A file of a planned commit.

    Attributes:
        path: POSIX path relative to the repository root (the new path for renames).
        status: `added`, `modified`, `deleted` or `renamed`.
    """

    path: str
    status: str


class PlannedCommitResponse(FrozenObject):
    """One commit of the plan.

    Attributes:
        index: 1-based position in the plan.
        type: Proposed type, or `None` when the agent must choose.
        scope: Proposed scope, or `None` when the agent must choose.
        subject: Always empty; the agent writes it.
        files: The files, sorted by path.
        needs_review: Reasons the agent has to fill in `type` or `scope`.
        body: Optional free text after the title; `None` until the agent writes one.
    """

    index: int
    type: str | None
    scope: str | None
    subject: str
    files: tuple[PlannedFileResponse, ...]
    needs_review: tuple[str, ...]
    body: str | None = None

    def render(self) -> str:
        """The commit as text."""
        lines: list[str] = [
            f"COMMIT {self.index}: {self.type or '<type>'}({self.scope or '<scope>'}): "
            f"{self.subject or '<subject>'}"
        ]
        lines += [f"    - {file.path}" for file in self.files]
        if self.needs_review:
            lines.append(f"    needs review: {'; '.join(self.needs_review)}")
        return "\n".join(lines)


class CommitPlanResponse(IRenderableResponse):
    """The commits proposed for the staged changes.

    Attributes:
        schema_version: Version of this contract.
        commits: The commits in the order they should be made.
        staged_count: Staged files the plan covers.
    """

    schema_version: int = SCHEMA_VERSION
    commits: tuple[PlannedCommitResponse, ...]
    staged_count: int

    @classmethod
    def from_dto(cls, dto: CommitPlanDTO) -> CommitPlanResponse:
        """Number the commits and leave every subject empty."""
        return cls(
            commits=tuple(
                PlannedCommitResponse(
                    index=position,
                    type=commit.type,
                    scope=commit.scope,
                    subject="",
                    files=tuple(PlannedFileResponse.model_validate(file) for file in commit.files),
                    needs_review=commit.needs_review,
                    body=None,
                )
                for position, commit in enumerate(dto.commits, start=1)
            ),
            staged_count=dto.staged_count,
        )

    def render(self) -> str:
        return "\n\n".join(commit.render() for commit in self.commits)
