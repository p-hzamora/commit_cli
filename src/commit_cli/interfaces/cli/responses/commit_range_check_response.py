"""`commit-cli check-range` output."""

from commit_cli.utils import FrozenObject

from .commit_check_response import ViolationResponse
from .i_renderable_response import IRenderableResponse

SHORT_SHA_LENGTH: int = 8


class CommitRangeItemResponse(FrozenObject):
    """One checked commit.

    Attributes:
        sha: Full commit hash.
        title: Title of the normalised message.
        violations: Broken rules; empty when the commit is compliant.
    """

    sha: str
    title: str
    violations: tuple[ViolationResponse, ...]


class CommitRangeCheckResponse(IRenderableResponse):
    """`commit-cli check-range`: every non-merge commit of a range, checked.

    Attributes:
        range: The revision range as given.
        commits: One entry per checked commit.
        checked: Number of commits checked (merge commits are skipped).
        violating: Number of commits with at least one violation.
    """

    range: str
    commits: tuple[CommitRangeItemResponse, ...]
    checked: int
    violating: int

    def render(self) -> str:
        blocks: list[str] = []
        for commit in self.commits:
            if commit.violations:
                lines = [f"{commit.sha[:SHORT_SHA_LENGTH]} {commit.title}"]
                lines += [item.render() for item in commit.violations]
                blocks.append("\n".join(lines))
        blocks.append(f"checked {self.checked}, violating {self.violating}")
        return "\n".join(blocks)
